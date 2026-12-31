"""Offline end-to-end demo for navigator_optimize (Doc 14 Phase A/B verification)."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from .optimizer import JointTrajectoryOptimizer, SegmentSpec, auto_segment_stroke
from .primitives import OrbitPrimitive, WeavePrimitive
from .reproject_viz import render_2d_reprojection_overlay, render_3d_topdown_view
from .scene_builder import CylinderProxy, PortalFrameProxy, build_scene_from_surveyor


OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "outputs"


def _synthetic_les_lanternes_stroke(scene) -> tuple[np.ndarray, list[dict]]:
    """Create a realistic multi-segment user sketch on Scene 1 (Les Lanternes):
    Orbit(O8 handcart) -> Follow(O4 plaza curb) -> Weave(twin trees gap) -> Spiral(O5 lamp post).
    """
    hints = []
    stroke_parts = []
    # 1. Orbit around vendor handcart (or first cylinder)
    cyls = scene.get_proxies("cylinder")
    p_cart = scene.find_by_node("O16", "cylinder") or scene.find_by_node("O8", "cylinder") or (cyls[0] if cyls else None)
    if p_cart is not None:
        uv_c, _ = scene.camera.project(p_cart.center_3d())
        ang = np.linspace(-math.pi * 0.65, math.pi * 0.55, 24)
        sub = np.stack([uv_c[0] + 0.085 * np.cos(ang), uv_c[1] + 0.042 * np.sin(ang)], axis=-1)
        hints.append({"kind": "Orbit", "proxy_node_id": p_cart.node_id, "sub_stroke_2d": sub.tolist()})
        stroke_parts.append(sub)
    # 2. Follow along plaza roadway / curb (or first ribbon)
    ribbons = scene.get_proxies("ribbon")
    p_curb = scene.find_by_node("O8", "ribbon") or scene.find_by_node("O4", "ribbon") or (ribbons[0] if ribbons else None)
    if p_curb is not None:
        uv_r, _ = scene.camera.project(p_curb.points_3d)
        sub = uv_r[: max(6, len(uv_r) // 2)] + np.array([0.0, -0.025])
        hints.append({"kind": "Follow", "proxy_node_id": p_curb.node_id, "sub_stroke_2d": sub.tolist()})
        stroke_parts.append(sub)
    # 3. Weave through synthesized twin-tree portal
    portals = scene.get_proxies("portal")
    if portals:
        p_gap = portals[0]
        uv_g, _ = scene.camera.project(p_gap.center_3d())
        t = np.linspace(0.0, 1.0, 20)
        sub = np.stack([uv_g[0] - 0.06 + 0.12 * t, uv_g[1] + 0.05 - 0.09 * t], axis=-1)
        hints.append({"kind": "Weave", "proxy_node_id": p_gap.node_id, "sub_stroke_2d": sub.tolist()})
        stroke_parts.append(sub)
    # 4. Spiral up central lamp post (or first pole)
    poles = scene.get_proxies("pole")
    p_lamp = scene.find_by_node("O1", "pole") or scene.find_by_node("O5", "pole") or (poles[0] if poles else None)
    if p_lamp is not None:
        uv_b, _ = scene.camera.project(p_lamp.base_center)
        uv_t, _ = scene.camera.project(p_lamp.base_center + p_lamp.height * p_lamp.axis)
        t = np.linspace(0.0, 1.0, 28)
        ang = 2.0 * math.pi * 1.25 * t
        sub = np.stack(
            [uv_b[0] + 0.05 * np.cos(ang), uv_b[1] + (uv_t[1] - uv_b[1]) * t + 0.015 * np.sin(ang)],
            axis=-1,
        )
        hints.append({"kind": "Spiral", "proxy_node_id": p_lamp.node_id, "sub_stroke_2d": sub.tolist()})
        stroke_parts.append(sub)

    full_stroke = np.concatenate(stroke_parts, axis=0)
    return full_stroke, hints


def run_les_lanternes_demo(depth_mode: str = "auto") -> dict:
    scene = build_scene_from_surveyor("1", depth_mode=depth_mode)
    stroke_2d, hints = _synthetic_les_lanternes_stroke(scene)
    specs = auto_segment_stroke(scene, stroke_2d, hints)
    opt = JointTrajectoryOptimizer(scene)

    # Round 1: initial optimization
    res1 = opt.optimize(specs, round_index=1)
    render_2d_reprojection_overlay(scene, res1, stroke_2d, OUT_DIR / "scene1_r1_2d_reprojection.png")
    render_3d_topdown_view(scene, res1, OUT_DIR / "scene1_r1_3d_views.png")

    # Round 2: simulate user locally dragging Segment 0 (Orbit) wider while locking all other segments
    hints_r2 = json.loads(json.dumps(hints))
    sub0 = np.asarray(hints_r2[0]["sub_stroke_2d"], dtype=np.float64)
    c0 = np.mean(sub0, axis=0)
    hints_r2[0]["sub_stroke_2d"] = (c0 + 1.35 * (sub0 - c0)).tolist()
    specs_r2 = auto_segment_stroke(scene, stroke_2d, hints_r2)
    res2 = opt.optimize(
        specs_r2,
        prev_params=res1.params_flat,
        edited_indices=[0],
        round_index=2,
    )
    render_2d_reprojection_overlay(scene, res2, np.asarray(hints_r2[0]["sub_stroke_2d"]), OUT_DIR / "scene1_r2_local_edit.png")

    # Measure drift on unedited segments (indices >= 2, skipping segment 0 and its adjacent transition 1)
    max_unedited_drift = max(
        float(np.max(np.abs(np.array(res2.params_by_segment[i]) - np.array(res1.params_by_segment[i]))))
        for i in range(2, len(res1.params_by_segment))
    )
    return {
        "scene": "1 (Les Lanternes)",
        "depth_mode": scene.depth_mode,
        "proxies": len(scene.proxies),
        "r1_total_energy": res1.total_energy,
        "r1_min_clearance_m": res1.min_clearance_m,
        "r1_elapsed_ms": res1.elapsed_ms,
        "r2_total_energy": res2.total_energy,
        "r2_max_unedited_drift": round(max_unedited_drift, 6),
        "r2_elapsed_ms": res2.elapsed_ms,
    }


def run_eiffel_disambiguation_demo(depth_mode: str = "auto") -> dict:
    """Scene 3 (Eiffel Tower): discrete outer search between Orbit vs Weave through the arch."""
    scene = build_scene_from_surveyor("3", depth_mode=depth_mode)
    portal = scene.get_proxies("portal")[0]
    tower = scene.find_by_node("O1", "cylinder") or scene.find_by_node("O1", "pole")
    assert isinstance(portal, PortalFrameProxy) and isinstance(tower, CylinderProxy)

    # User draws a diagonal stroke passing directly through the tower's arch
    uv_p, _ = scene.camera.project(portal.center_3d())
    t = np.linspace(0.0, 1.0, 24)
    stroke_arch = np.stack([uv_p[0] - 0.08 + 0.16 * t, uv_p[1] + 0.12 - 0.16 * t], axis=-1)

    opt = JointTrajectoryOptimizer(scene)
    cand_orbit = [SegmentSpec("Orbit", tower.node_id, stroke_arch, OrbitPrimitive(tower))]
    cand_weave = [SegmentSpec("Weave", portal.node_id, stroke_arch, WeavePrimitive(portal))]
    winner, best_res = opt.optimize_with_discrete_search([("Orbit_around_tower", cand_orbit), ("Weave_through_arch", cand_weave)])
    render_2d_reprojection_overlay(scene, best_res, stroke_arch, OUT_DIR / "scene3_eiffel_disambig_2d.png")
    render_3d_topdown_view(scene, best_res, OUT_DIR / "scene3_eiffel_disambig_3d.png")
    return {
        "scene": "3 (Eiffel Tower)",
        "winner": winner,
        "total_energy": best_res.total_energy,
        "min_clearance_m": best_res.min_clearance_m,
        "elapsed_ms": best_res.elapsed_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run navigator_optimize offline demos.")
    parser.add_argument("--depth-mode", default="auto", choices=["auto", "vlm", "ground", "npy"])
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "les_lanternes": run_les_lanternes_demo(args.depth_mode),
        "eiffel_tower": run_eiffel_disambiguation_demo(args.depth_mode),
    }
    (OUT_DIR / "demo_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
