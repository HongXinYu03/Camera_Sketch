"""Navigator HTTP routes: VLM stroke segmentation, 4+1 joint optimization & VLM depth prior."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from ..surveyor.stage_loader import STAGE_REGISTRY
from .optimizer import JointTrajectoryOptimizer, auto_segment_stroke
from .reproject_viz import compute_reprojected_spans
from .vlm_depth import infer_vlm_depth_prior
from .vlm_segmenter import infer_vlm_segments


SKETCHES_DIR = Path(__file__).resolve().parents[1] / "data" / "sketches"


def handle_post(path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]] | None:
    if path in ("/navigator/vlm_depth", "/vlm_depth"):
        scene_id = str(body.get("scene_id", "1"))
        try:
            sc = STAGE_REGISTRY.get(scene_id, "ground")
            prior = infer_vlm_depth_prior(
                scene_id=scene_id,
                image_path=sc.image_path,
                g_scene=sc.raw_g_scene,
                model=body.get("model"),
                force=bool(body.get("force", False)),
            )
            STAGE_REGISTRY.invalidate(scene_id)
            return 200, {"ok": True, "scene_id": scene_id, "vlm_depth": prior}
        except Exception as err:
            return 500, {"error": str(err)}

    if path in ("/navigator/optimize", "/optimize"):
        try:
            scene_id = str(body.get("scene_id", "1"))
            depth_mode = str(body.get("depth_mode", "auto"))
            round_index = int(body.get("round_index", 1))
            use_vlm = bool(body.get("use_vlm", True))
            stroke_raw = body.get("stroke_2d", [])
            if not isinstance(stroke_raw, list) or len(stroke_raw) < 2:
                return 400, {"error": "stroke_2d must have at least 2 [u, v] points"}
            stroke_2d = np.asarray(stroke_raw, dtype=np.float64)
            if round_index == 1:
                SKETCHES_DIR.mkdir(parents=True, exist_ok=True)
                (SKETCHES_DIR / f"scene_{scene_id}_raw_stroke.json").write_text(
                    json.dumps({"scene_id": scene_id, "stroke_2d": stroke_raw}, indent=2),
                    encoding="utf-8",
                )

            scene = STAGE_REGISTRY.get(scene_id, depth_mode)
            segments_hint = body.get("segments_hint")
            segmenter_used = "client_edit"
            vlm_model: str | None = None
            vlm_segments: list[dict[str, Any]] | None = None
            vlm_error: str | None = None
            vlm_elapsed_ms = 0.0

            if not segments_hint:
                if use_vlm:
                    t_vlm = time.perf_counter()
                    try:
                        segments_hint, vlm_meta = infer_vlm_segments(
                            scene, stroke_2d, model=body.get("model")
                        )
                        vlm_elapsed_ms = (time.perf_counter() - t_vlm) * 1000.0
                        segmenter_used = "vlm"
                        vlm_model = vlm_meta.get("model")
                        vlm_segments = vlm_meta.get("vlm_segments")
                    except Exception as err:
                        vlm_elapsed_ms = (time.perf_counter() - t_vlm) * 1000.0
                        segmenter_used = "heuristic_fallback"
                        vlm_error = str(err)
                else:
                    segmenter_used = "heuristic"

            specs = auto_segment_stroke(scene, stroke_2d, segments_hint)
            opt = JointTrajectoryOptimizer(scene)
            res = opt.optimize(
                specs,
                prev_params=body.get("prev_params"),
                edited_indices=body.get("edited_indices"),
                round_index=round_index,
            )
            spans = compute_reprojected_spans(scene, res)
            return 200, {
                "ok": True,
                "scene_id": scene_id,
                "depth_mode": scene.depth_mode,
                "segmenter": segmenter_used,
                "vlm_model": vlm_model,
                "vlm_elapsed_ms": round(vlm_elapsed_ms, 1),
                "vlm_segments": vlm_segments,
                "vlm_error": vlm_error,
                "round_index": res.round_index,
                "elapsed_ms": res.elapsed_ms,
                "total_energy": res.total_energy,
                "min_clearance_m": res.min_clearance_m,
                "energy_breakdown": res.energy_breakdown,
                "params_flat": res.params_flat,
                "segments": res.segments,
                "reprojected_spans": spans,
                "wireframes_2d": scene.wireframes_2d(),
                "scene_3d": scene.to_three_dict(),
            }
        except Exception as err:
            return 500, {"error": str(err)}

    return None
