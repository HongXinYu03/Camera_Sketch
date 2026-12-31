"""Navigator Step 1: VLM semantic stroke segmentation & 3D Proxy binding (4+1 primitives)."""
from __future__ import annotations

import base64
import io
import json
import re
import urllib.request
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .scene_builder import WhiteBoxScene
from .vlm_depth import _load_env


ALLOWED_PRIMITIVES_BY_PROXY_TYPE: dict[str, list[str]] = {
    "cylinder": ["Orbit", "Spiral"],
    "pole": ["Spiral", "Orbit"],
    "ribbon": ["Follow"],
    "portal": ["Weave"],
    "wall": ["Follow"],
}

PROXY_TAG_COLORS: dict[str, tuple[int, int, int]] = {
    "cylinder": (234, 88, 12),
    "pole": (37, 99, 235),
    "ribbon": (22, 163, 74),
    "portal": (8, 145, 178),
    "wall": (220, 38, 38),
}

VALID_KINDS = {"Orbit", "Spiral", "Follow", "Weave", "Transition"}


def _polyline_arclen(pts: np.ndarray) -> tuple[np.ndarray, float]:
    if len(pts) < 2:
        return np.zeros((len(pts),), dtype=np.float64), 0.0
    diffs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(diffs)])
    return s, float(s[-1])


def _point_at_t(pts: np.ndarray, t: float) -> tuple[float, float]:
    s, total = _polyline_arclen(pts)
    if total < 1e-8 or len(pts) == 0:
        return (0.5, 0.5) if len(pts) == 0 else (float(pts[0, 0]), float(pts[0, 1]))
    target = float(np.clip(t, 0.0, 1.0)) * total
    u = float(np.interp(target, s, pts[:, 0]))
    v = float(np.interp(target, s, pts[:, 1]))
    return u, v


def _slice_stroke_by_t(pts: np.ndarray, t0: float, t1: float, n_out: int = 24) -> list[list[float]]:
    s, total = _polyline_arclen(pts)
    t0c = float(np.clip(t0, 0.0, 1.0))
    t1c = float(np.clip(t1, 0.0, 1.0))
    if t1c <= t0c + 1e-4:
        t1c = min(1.0, t0c + 0.02)
    if total < 1e-8 or len(pts) < 2:
        base = pts[0] if len(pts) else np.array([0.5, 0.5])
        return [[float(base[0]), float(base[1])] for _ in range(n_out)]
    ts = np.linspace(t0c * total, t1c * total, n_out)
    us = np.interp(ts, s, pts[:, 0])
    vs = np.interp(ts, s, pts[:, 1])
    return [[round(float(u), 5), round(float(v), 5)] for u, v in zip(us, vs)]


def render_vlm_grounding_image(scene: WhiteBoxScene, stroke_2d: np.ndarray, max_side: int = 1024) -> bytes:
    """Render scene + red user stroke + numbered t=0..10 ticks + Surveyor proxy ID tags (Set-of-Mark)."""
    img = Image.open(scene.image_path).convert("RGB")
    w0, h0 = img.size
    scale = min(1.0, max_side / max(1, w0, h0))
    if scale < 1.0:
        img = img.resize((max(1, int(round(w0 * scale))), max(1, int(round(h0 * scale)))), Image.Resampling.LANCZOS)
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")

    # 1. Draw compact Set-of-Mark tags at each Surveyor 3D Proxy's projected 2D center
    for proxy in scene.proxies:
        uv, depth = scene.camera.project(proxy.center_3d())
        if depth <= 0.1:
            continue
        u, v = float(uv[0]), float(uv[1])
        if not (-0.05 <= u <= 1.05 and -0.05 <= v <= 1.05):
            continue
        px = int(np.clip(u, 0.02, 0.98) * w)
        py = int(np.clip(v, 0.02, 0.98) * h)
        col = PROXY_TAG_COLORS.get(proxy.proxy_type, (100, 116, 139))
        tag = proxy.node_id
        tw = max(18, len(tag) * 7 + 8)
        th = 15
        draw.rounded_rectangle(
            [px - tw // 2, py - th // 2, px + tw // 2, py + th // 2],
            radius=4,
            fill=(col[0], col[1], col[2], 195),
            outline=(255, 255, 255, 230),
            width=1,
        )
        draw.text((px - tw // 2 + 4, py - th // 2 + 2), tag, fill=(255, 255, 255, 255))

    # 2. Draw user's red stroke with white casing
    pts_px = [(float(p[0]) * w, float(p[1]) * h) for p in stroke_2d]
    if len(pts_px) >= 2:
        lw = max(3, int(round(min(w, h) * 0.006)))
        draw.line(pts_px, fill=(255, 255, 255, 225), width=lw + 4, joint="curve")
        draw.line(pts_px, fill=(226, 59, 59, 255), width=lw, joint="curve")

    # 3. Draw normalized arc-length tick marks 0..10 (t = 0.0 .. 1.0) along the stroke
    r_tick = max(8, int(round(min(w, h) * 0.012)))
    for k in range(11):
        t = k / 10.0
        u, v = _point_at_t(stroke_2d, t)
        px, py = int(round(u * w)), int(round(v * h))
        if k == 0:
            bg, label = (22, 163, 74, 240), "S0"
        elif k == 10:
            bg, label = (37, 99, 235, 240), "E10"
        else:
            bg, label = (15, 23, 42, 220), str(k)
        rx = r_tick + (4 if len(label) > 1 else 0)
        draw.rounded_rectangle(
            [px - rx, py - r_tick, px + rx, py + r_tick],
            radius=r_tick,
            fill=bg,
            outline=(255, 255, 255, 245),
            width=2,
        )
        draw.text((px - len(label) * 3, py - 5), label, fill=(255, 255, 255, 255))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def build_vlm_segmentation_prompt(scene: WhiteBoxScene) -> str:
    """Build Navigator Step 1 prompt for 4+1 segmentation & Surveyor Proxy binding."""
    proxy_catalog = []
    for p in scene.proxies:
        uv, _ = scene.camera.project(p.center_3d())
        proxy_catalog.append(
            {
                "node_id": p.node_id,
                "label": p.label,
                "proxy_type": p.proxy_type,
                "allowed_primitives": ALLOWED_PRIMITIVES_BY_PROXY_TYPE.get(p.proxy_type, ["Transition"]),
                "center_2d": [round(float(uv[0]), 3), round(float(uv[1]), 3)],
            }
        )

    return (
        "You are the Navigator Agent of a 3D cinematic camera trajectory system.\n"
        "In the image, the user drew a RED camera-path sketch from start S0 (t=0.0) to end E10 (t=1.0), "
        "marked with numbered ticks 0, 1, 2, ..., 10 along the stroke (tick k = t = k/10).\n"
        "Colored badges on objects show the exact Surveyor 3D Proxy `node_id`s "
        "(orange=cylinder, blue=pole, green=ribbon/road, cyan=portal/gap, red=wall).\n\n"
        "Your task: partition the entire red stroke from t=0.0 to t=1.0 into an ordered, contiguous sequence "
        "of semantically distinct camera motion segments (as many as the sketch actually performs — do NOT artificially "
        "merge distinct interactions just to reduce segment count), using ONLY these 4+1 primitives:\n"
        "1. `Orbit` (planar arc/circle around a `cylinder` or `pole` proxy)\n"
        "2. `Spiral` (helical/multi-turn ascending or descending coils around a `pole` or `cylinder` proxy)\n"
        "3. `Follow` (tracking along a `ribbon` road/curb/path or `wall` edge)\n"
        "4. `Weave` (passing through a cyan `portal` gap/arch/tree-opening — pay close attention whenever the red stroke crosses through a gap between trees, pillars, or arches!)\n"
        "5. `Transition` (smooth free-space bridge connecting two primitives; `proxy_node_id` MUST be null)\n\n"
        "Rules:\n"
        "- Segments must strictly cover [0.0, 1.0] contiguously (first t_start=0.0, last t_end=1.0, next.t_start == prev.t_end).\n"
        "- Every non-Transition segment MUST bind to a valid `node_id` from the catalog below whose `allowed_primitives` includes that `kind`.\n"
        "- Look closely at the red curve geometry AND the numbered ticks (0..10) to place accurate `t_start` and `t_end` boundaries.\n"
        "- Only avoid tiny noise jitters (<0.05 length); otherwise faithfully capture every distinct interaction in the user's sketch.\n\n"
        f"Surveyor 3D Proxy Catalog:\n{json.dumps(proxy_catalog, ensure_ascii=False)}\n\n"
        "Return ONLY valid JSON with this exact schema (no markdown fences):\n"
        '{"segments": [{"t_start": 0.0, "t_end": 0.2, "kind": "Orbit", "proxy_node_id": "O16", '
        '"direction": "ccw", "rationale": "brief reason"}]}'
    )


def _normalize_vlm_segments(
    scene: WhiteBoxScene,
    stroke_2d: np.ndarray,
    raw_segments: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Validate & repair VLM JSON segments into clean `segments_hint` payloads."""
    proxy_map = {p.node_id: p for p in scene.proxies}
    cleaned: list[dict[str, Any]] = []
    for item in raw_segments:
        if not isinstance(item, dict):
            continue
        try:
            t0 = float(item.get("t_start", 0.0))
            t1 = float(item.get("t_end", 1.0))
        except (TypeError, ValueError):
            continue
        if t1 <= t0 + 0.02:
            continue
        kind = str(item.get("kind", "Transition")).strip()
        if kind not in VALID_KINDS:
            kind = "Transition"
        nid_raw = item.get("proxy_node_id")
        nid = str(nid_raw).strip() if nid_raw is not None and str(nid_raw).strip() else None
        if kind == "Transition":
            nid = None
        else:
            proxy = proxy_map.get(nid or "")
            if proxy is None:
                kind = "Transition"
                nid = None
            else:
                allowed = ALLOWED_PRIMITIVES_BY_PROXY_TYPE.get(proxy.proxy_type, [])
                if kind not in allowed:
                    if allowed:
                        kind = allowed[0]
                    else:
                        kind = "Transition"
                        nid = None
        cleaned.append(
            {
                "t_start": float(np.clip(t0, 0.0, 1.0)),
                "t_end": float(np.clip(t1, 0.0, 1.0)),
                "kind": kind,
                "proxy_node_id": nid,
                "direction": str(item.get("direction", "cw")).lower(),
                "rationale": str(item.get("rationale", "")),
            }
        )

    if not cleaned:
        raise ValueError("VLM returned zero valid segments")

    cleaned.sort(key=lambda x: x["t_start"])
    cleaned[0]["t_start"] = 0.0
    for i in range(1, len(cleaned)):
        mid = 0.5 * (cleaned[i - 1]["t_end"] + cleaned[i]["t_start"])
        cleaned[i - 1]["t_end"] = mid
        cleaned[i]["t_start"] = mid
    cleaned[-1]["t_end"] = 1.0

    # Filter out any collapsed segments after snapping
    cleaned = [c for c in cleaned if c["t_end"] - c["t_start"] >= 0.02]
    if not cleaned:
        raise ValueError("All VLM segments collapsed after boundary normalization")
    cleaned[0]["t_start"] = 0.0
    cleaned[-1]["t_end"] = 1.0

    hints: list[dict[str, Any]] = []
    for c in cleaned:
        hints.append(
            {
                "kind": c["kind"],
                "proxy_node_id": c["proxy_node_id"],
                "sub_stroke_2d": _slice_stroke_by_t(stroke_2d, c["t_start"], c["t_end"], n_out=24),
            }
        )
    return hints, cleaned


def infer_vlm_segments(
    scene: WhiteBoxScene,
    stroke_2d: np.ndarray,
    model: str | None = None,
    timeout_s: int = 60,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Call OpenAI-compatible VLM API to segment a 2D stroke and bind it to Surveyor 3D Proxies."""
    env = _load_env()
    api_base = (env.get("API_BASE_URL") or "").rstrip("/")
    api_key = env.get("API_KEY") or ""
    models_raw = env.get("API_MODELS") or env.get("API_MODEL") or "qwen4-max"
    available_models = [m.strip() for m in models_raw.split(",") if m.strip()]
    chosen_model = (model or (available_models[0] if available_models else "qwen4-max")).strip()
    if not api_base or not api_key:
        raise RuntimeError("API_BASE_URL / API_KEY not configured in Camera_Trajectory/.env.local")

    img_bytes = render_vlm_grounding_image(scene, stroke_2d)
    img_b64 = base64.b64encode(img_bytes).decode("ascii")
    prompt = build_vlm_segmentation_prompt(scene)

    payload = {
        "model": chosen_model,
        "temperature": 0.1,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        f"{api_base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    content = raw["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    match = re.search(r"\{[\s\S]*\}", str(content))
    if not match:
        raise ValueError(f"VLM response did not contain JSON: {str(content)[:240]}")
    parsed = json.loads(match.group(0))
    raw_segments = parsed.get("segments", [])
    if not isinstance(raw_segments, list):
        raise ValueError("VLM JSON missing 'segments' list")

    hints, cleaned = _normalize_vlm_segments(scene, stroke_2d, raw_segments)
    meta = {
        "model": chosen_model,
        "vlm_segments": cleaned,
        "raw_response": str(content),
    }
    return hints, meta
