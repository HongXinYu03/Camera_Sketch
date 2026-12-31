"""VLM object-level depth & physical scale prior generator with local caching."""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT / "Camera_Trajectory" / ".env.local"
CACHE_DIR = Path(__file__).resolve().parents[1] / "data" / "cache"


def _load_env() -> dict[str, str]:
    env = dict(os.environ)
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def build_vlm_depth_prompt(g_scene: dict[str, Any]) -> str:
    """Construct a compact structured prompt asking the VLM for object-level depth & scale."""
    items = []
    for node in g_scene.get("nodes", []):
        items.append(
            {
                "id": node["id"],
                "label": node["label"],
                "prototypes": node.get("geometry_prototypes", []),
                "box_norm": [round(float(x), 3) for x in node.get("prompt_box", [0, 0, 1, 1])],
            }
        )
    occ = [
        {"front": e["source"], "back": e["target"]}
        for e in g_scene.get("edges", [])
        if str(e.get("relation", "")).lower() == "occlusion"
    ]
    return (
        "You are a 3D scene layout surveyor. Given the image and the detected scene objects below, "
        "estimate EACH object's approximate camera distance `depth_m` (in meters, positive) and "
        "approximate physical scale (`radius_m` for horizontal half-width, `height_m` for vertical height, "
        "`gap_width_m` if it is an Aperture/Gap).\n"
        "Respect the occlusion ordering (front.depth_m < back.depth_m).\n"
        f"Viewpoint regime: {g_scene.get('viewpoint_regime', 'eye_level')}\n"
        f"Objects: {json.dumps(items, ensure_ascii=False)}\n"
        f"Occlusion pairs: {json.dumps(occ, ensure_ascii=False)}\n"
        "Return ONLY valid JSON with schema:\n"
        '{"objects": {"O1": {"depth_m": 8.0, "radius_m": 1.2, "height_m": 3.5}, ...}}'
    )


def infer_vlm_depth_prior(
    scene_id: str,
    image_path: Path,
    g_scene: dict[str, Any],
    model: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Call OpenAI-compatible VLM API (configured in Camera_Trajectory/.env.local) and cache JSON."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{scene_id}_vlm_depth.json"
    if cache_path.is_file() and not force:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    env = _load_env()
    api_base = (env.get("API_BASE_URL") or "").rstrip("/")
    api_key = env.get("API_KEY") or ""
    models_raw = env.get("API_MODELS") or env.get("API_MODEL") or "qwen-vl-max"
    chosen_model = model or models_raw.split(",")[0].strip()
    if not api_base or not api_key:
        raise RuntimeError("API_BASE_URL / API_KEY not configured in Camera_Trajectory/.env.local")

    img_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    mime = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
    payload = {
        "model": chosen_model,
        "temperature": 0.1,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": build_vlm_depth_prompt(g_scene)},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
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
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    content = raw["choices"][0]["message"]["content"]
    match = re.search(r"\{[\s\S]*\}", content)
    if not match:
        raise ValueError(f"VLM response did not contain JSON: {content[:200]}")
    parsed = json.loads(match.group(0))
    parsed["_meta"] = {"scene_id": scene_id, "model": chosen_model}
    cache_path.write_text(json.dumps(parsed, indent=2, ensure_ascii=False), encoding="utf-8")
    return parsed
