"""Occlusion-aware 3D->2D reprojection (solid front / dashed back) and offline visualizers."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .optimizer import OptimizationResult
from .scene_builder import (
    CylinderProxy,
    PortalFrameProxy,
    RoadRibbonProxy,
    WallSlabProxy,
    WhiteBoxScene,
)


KIND_COLORS_HEX = {
    "Orbit": "#EA580C",
    "Spiral": "#2563EB",
    "Follow": "#16A34A",
    "Weave": "#0891B2",
    "Transition": "#64748B",
}

KIND_COLORS_BGR = {
    "Orbit": (12, 88, 234),
    "Spiral": (235, 99, 37),
    "Follow": (74, 163, 22),
    "Weave": (178, 145, 8),
    "Transition": (139, 116, 100),
}


def compute_reprojected_spans(
    scene: WhiteBoxScene,
    result: OptimizationResult,
) -> list[dict[str, Any]]:
    """Project each optimized 3D segment to 2D and split into visible (solid) / occluded (dashed) runs."""
    spans: list[dict[str, Any]] = []
    for seg in result.segments:
        pts_3d = np.asarray(seg["points_3d"], dtype=np.float64)
        uv, depths = scene.camera.project(pts_3d)
        occluded = []
        for pt in pts_3d:
            is_occ = any(
                proxy.occludes_point(pt, scene.camera)
                for proxy in scene.proxies
                if proxy.proxy_type in ("cylinder", "pole", "portal")
            )
            occluded.append(bool(is_occ))

        # Group consecutive points with identical visibility (overlap boundary point for continuity)
        runs: list[dict[str, Any]] = []
        start = 0
        for i in range(1, len(occluded) + 1):
            if i == len(occluded) or occluded[i] != occluded[start]:
                end = min(len(occluded), i + 1) if i < len(occluded) else i
                runs.append(
                    {
                        "occluded": occluded[start],
                        "points_2d": [[round(float(u), 5), round(float(v), 5)] for u, v in uv[start:end]],
                    }
                )
                start = i

        spans.append(
            {
                "index": seg["index"],
                "kind": seg["kind"],
                "proxy_node_id": seg["proxy_node_id"],
                "color": KIND_COLORS_HEX.get(seg["kind"], "#EF4444"),
                "runs": runs,
            }
        )
    return spans


def _draw_dashed_polyline(
    img: np.ndarray,
    pts_px: np.ndarray,
    color: tuple[int, int, int],
    thickness: int = 3,
    dash_px: int = 10,
    gap_px: int = 8,
) -> None:
    if len(pts_px) < 2:
        return
    accum = 0.0
    for i in range(len(pts_px) - 1):
        p0 = pts_px[i].astype(np.float64)
        p1 = pts_px[i + 1].astype(np.float64)
        seg_len = float(np.linalg.norm(p1 - p0))
        if seg_len < 1e-4:
            continue
        d = (p1 - p0) / seg_len
        pos = 0.0
        while pos < seg_len:
            cycle = (accum + pos) % (dash_px + gap_px)
            if cycle < dash_px:
                step = min(dash_px - cycle, seg_len - pos)
                a = tuple(np.round(p0 + pos * d).astype(int))
                b = tuple(np.round(p0 + (pos + step) * d).astype(int))
                cv2.line(img, a, b, color, thickness, cv2.LINE_AA)
                pos += step
            else:
                pos += min((dash_px + gap_px) - cycle, seg_len - pos)
        accum += seg_len


def render_2d_reprojection_overlay(
    scene: WhiteBoxScene,
    result: OptimizationResult,
    raw_stroke_2d: np.ndarray | None,
    out_path: Path,
) -> None:
    """Save 2D overlay: original image + translucent white-box wireframes + raw sketch + solid/dashed reprojection."""
    if scene.image_path.is_file():
        img = cv2.imread(str(scene.image_path))
    else:
        img = np.full((scene.camera.height, scene.camera.width, 3), 245, dtype=np.uint8)
    h, w = img.shape[:2]

    # 1. Translucent cyan 3D white-box wireframes
    overlay = img.copy()
    for wf in scene.wireframes_2d():
        col = (210, 180, 40) if wf["proxy_type"] != "portal" else (220, 120, 180)
        for line in wf["lines"]:
            arr = np.asarray(line, dtype=np.float64)
            px = np.stack([arr[:, 0] * w, arr[:, 1] * h], axis=-1).astype(np.int32)
            cv2.polylines(overlay, [px], False, col, 2, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.55, img, 0.45, 0.0, img)

    # 2. Raw user 2D sketch in faint translucent red
    if raw_stroke_2d is not None and len(raw_stroke_2d) >= 2:
        raw_px = np.stack([raw_stroke_2d[:, 0] * w, raw_stroke_2d[:, 1] * h], axis=-1).astype(np.int32)
        faint = img.copy()
        cv2.polylines(faint, [raw_px], False, (80, 80, 240), 5, cv2.LINE_AA)
        cv2.addWeighted(faint, 0.38, img, 0.62, 0.0, img)

    # 3. Occlusion-aware 3D->2D reprojected trajectory (solid visible / dashed occluded)
    spans = compute_reprojected_spans(scene, result)
    for sp in spans:
        bgr = KIND_COLORS_BGR.get(sp["kind"], (60, 60, 230))
        for run in sp["runs"]:
            arr = np.asarray(run["points_2d"], dtype=np.float64)
            if len(arr) < 2:
                continue
            px = np.stack([arr[:, 0] * w, arr[:, 1] * h], axis=-1).astype(np.int32)
            if run["occluded"]:
                _draw_dashed_polyline(img, px, bgr, thickness=3)
            else:
                cv2.polylines(img, [px], False, (255, 255, 255), 6, cv2.LINE_AA)
                cv2.polylines(img, [px], False, bgr, 3, cv2.LINE_AA)

    # 4. Top-left HUD badge
    hud = (
        f"Scene {scene.scene_id} ({scene.depth_mode}) | E={result.total_energy:.3f} | "
        f"minSDF={result.min_clearance_m:.2f}m | {result.elapsed_ms:.0f}ms"
    )
    cv2.rectangle(img, (14, 14), (min(w - 14, 720), 48), (20, 24, 34), -1)
    cv2.putText(img, hud, (24, 37), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (240, 245, 255), 2, cv2.LINE_AA)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), img)


def render_3d_topdown_view(
    scene: WhiteBoxScene,
    result: OptimizationResult,
    out_path: Path,
) -> None:
    """Render a crisp 2-panel (Top-Down XZ + Side YZ) 3D white-box & trajectory diagnostic diagram."""
    W, H = 1120, 520
    canvas = Image.new("RGB", (W, H), (248, 250, 252))
    draw = ImageDraw.Draw(canvas)

    # Compute world XZ bounds
    all_pts = [result.trajectory_3d, scene.camera.pos[None, :]]
    for p in scene.proxies:
        all_pts.append(p.center_3d()[None, :])
    pts_cat = np.concatenate(all_pts, axis=0)
    x_min, x_max = float(np.min(pts_cat[:, 0]) - 2.5), float(np.max(pts_cat[:, 0]) + 2.5)
    z_min, z_max = float(np.min(pts_cat[:, 2]) - 2.5), float(np.max(pts_cat[:, 2]) + 1.5)
    y_max = max(6.0, float(np.max(pts_cat[:, 1]) + 2.0))

    # Left panel: Top-Down XZ
    def to_top(x: float, z: float) -> tuple[int, int]:
        u = (x - x_min) / max(1e-3, x_max - x_min)
        v = (z - z_min) / max(1e-3, z_max - z_min)
        return int(40 + u * 490), int(55 + v * 425)

    # Right panel: Side (-Z horizontal, +Y vertical)
    def to_side(z: float, y: float) -> tuple[int, int]:
        u = (z_max - z) / max(1e-3, z_max - z_min)
        v = 1.0 - (y / y_max)
        return int(590 + u * 490), int(55 + v * 425)

    draw.rectangle([30, 45, 540, 490], fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    draw.rectangle([580, 45, 1090, 490], fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    draw.text((40, 18), f"Top-Down 3D White-Box Map (X-Z) | Scene {scene.scene_id}", fill=(15, 23, 42))
    draw.text((590, 18), f"Side Elevation Profile (Depth vs Height Y) | minSDF={result.min_clearance_m:.2f}m", fill=(15, 23, 42))

    # Draw proxies
    scale_x = 490.0 / max(1e-3, x_max - x_min)
    for p in scene.proxies:
        if isinstance(p, CylinderProxy):
            cx, cz = to_top(p.base_center[0], p.base_center[2])
            rr = max(4, int(p.radius * scale_x))
            fill = (219, 234, 254) if p.proxy_type == "cylinder" else (255, 237, 213)
            outl = (37, 99, 235) if p.proxy_type == "cylinder" else (234, 88, 12)
            draw.ellipse([cx - rr, cz - rr, cx + rr, cz + rr], fill=fill, outline=outl, width=2)
            draw.text((cx + rr + 3, cz - 6), p.node_id, fill=(51, 65, 85))
            sx0, sy0 = to_side(p.base_center[2] + p.radius, p.height)
            sx1, sy1 = to_side(p.base_center[2] - p.radius, 0.0)
            draw.rectangle([min(sx0, sx1), min(sy0, sy1), max(sx0, sx1), max(sy0, sy1)], fill=fill, outline=outl, width=2)
        elif isinstance(p, PortalFrameProxy):
            lc, rc = p._pillar_centers()
            for pc in (lc, rc):
                cx, cz = to_top(pc[0], pc[2])
                draw.ellipse([cx - 5, cz - 5, cx + 5, cz + 5], fill=(237, 233, 254), outline=(124, 58, 237), width=2)
            draw.line([to_top(lc[0], lc[2]), to_top(rc[0], rc[2])], fill=(124, 58, 237), width=2)
        elif isinstance(p, RoadRibbonProxy):
            poly = [to_top(pt[0], pt[2]) for pt in p.points_3d]
            if len(poly) >= 2:
                draw.line(poly, fill=(148, 163, 184), width=4)
        elif isinstance(p, WallSlabProxy):
            draw.line([to_top(p.p1[0], p.p1[2]), to_top(p.p2[0], p.p2[2])], fill=(100, 116, 139), width=4)

    # Draw camera marker
    cam_t = to_top(scene.camera.pos[0], scene.camera.pos[2])
    draw.polygon([(cam_t[0], cam_t[1] - 7), (cam_t[0] - 6, cam_t[1] + 6), (cam_t[0] + 6, cam_t[1] + 6)], fill=(15, 23, 42))
    cam_s = to_side(scene.camera.pos[2], scene.camera.pos[1])
    draw.ellipse([cam_s[0] - 5, cam_s[1] - 5, cam_s[0] + 5, cam_s[1] + 5], fill=(15, 23, 42))

    # Draw optimized 3D segments
    for seg in result.segments:
        pts3 = np.asarray(seg["points_3d"], dtype=np.float64)
        hex_c = KIND_COLORS_HEX.get(seg["kind"], "#2563EB").lstrip("#")
        rgb = tuple(int(hex_c[i : i + 2], 16) for i in (0, 2, 4))
        top_poly = [to_top(pt[0], pt[2]) for pt in pts3]
        side_poly = [to_side(pt[2], pt[1]) for pt in pts3]
        if len(top_poly) >= 2:
            draw.line(top_poly, fill=rgb, width=4)
            draw.line(side_poly, fill=rgb, width=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_path))
