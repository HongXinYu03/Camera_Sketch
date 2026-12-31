"""Global joint energy optimization E(Theta) with 4+1 primitives & multi-round E_preserve."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import least_squares

from .primitives import (
    DELTA_SAFE_DEFAULT,
    FollowPrimitive,
    MotionPrimitive,
    OrbitPrimitive,
    SpiralPrimitive,
    TransitionPrimitive,
    WeavePrimitive,
)
from .scene_builder import (
    CylinderProxy,
    PortalFrameProxy,
    RoadRibbonProxy,
    SlenderPoleProxy,
    WhiteBoxProxy,
    WhiteBoxScene,
)


@dataclass
class SegmentSpec:
    """One semantic segment bound to a 3D white-box proxy and its target 2D sub-stroke."""

    kind: str  # 'Orbit' | 'Spiral' | 'Follow' | 'Weave' | 'Transition'
    proxy_node_id: str | None
    sub_stroke_2d: np.ndarray  # (M, 2) normalized [0, 1]
    primitive: MotionPrimitive
    occlusion_tags: list[tuple[int, str, int]] = field(default_factory=list)  # (sample_idx, node_id, sigma=+1 front/-1 back)


@dataclass
class OptimizationResult:
    scene_id: str
    depth_mode: str
    segments: list[dict[str, Any]]
    params_flat: list[float]
    params_by_segment: list[list[float]]
    trajectory_3d: np.ndarray  # (N_total, 3)
    energy_breakdown: dict[str, float]
    total_energy: float
    min_clearance_m: float
    elapsed_ms: float
    round_index: int
    edited_indices: list[int] | None


def resample_polyline_2d(pts: np.ndarray, n_samples: int) -> np.ndarray:
    """Arc-length uniform resampling of a 2D polyline."""
    arr = np.asarray(pts, dtype=np.float64)
    if len(arr) == 0:
        return np.zeros((n_samples, 2), dtype=np.float64)
    if len(arr) == 1:
        return np.repeat(arr, n_samples, axis=0)
    diffs = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(diffs)])
    total = float(s[-1])
    if total < 1e-8:
        return np.repeat(arr[:1], n_samples, axis=0)
    target_s = np.linspace(0.0, total, n_samples)
    out = np.stack([np.interp(target_s, s, arr[:, 0]), np.interp(target_s, s, arr[:, 1])], axis=-1)
    return out


def _project_substroke_to_ribbon_range(
    scene: WhiteBoxScene,
    proxy: RoadRibbonProxy,
    sub_stroke_2d: np.ndarray | None,
) -> tuple[float | None, float | None]:
    """Project 2D sub-stroke start & end onto the 2D-projected road ribbon to get accurate [s0, s1] init."""
    if sub_stroke_2d is None or len(sub_stroke_2d) < 2:
        return None, None
    L = proxy.total_length()
    if L < 1e-4:
        return None, None
    s_grid = np.linspace(0.0, L, 128)
    pts3, _, _ = proxy.sample_frame(s_grid)
    uv_grid, _ = scene.camera.project(pts3)
    d0 = np.linalg.norm(uv_grid - sub_stroke_2d[0][None, :], axis=1)
    d1 = np.linalg.norm(uv_grid - sub_stroke_2d[-1][None, :], axis=1)
    s0 = float(s_grid[int(np.argmin(d0))])
    s1 = float(s_grid[int(np.argmin(d1))])
    return s0, s1


def _convert_2d_scale_to_3d(
    scene: WhiteBoxScene | None,
    proxy: WhiteBoxProxy | None,
    radius_2d_hint: float | None,
    rise_2d_hint: float | None,
) -> tuple[float | None, float | None]:
    """Convert normalized 2D rx / rise into physical 3D radius & height at the proxy's depth."""
    if scene is None or proxy is None:
        return None, None
    _, depth = scene.camera.project(proxy.center_3d())
    depth = max(1.0, float(depth))
    r_3d = (
        max(0.2, (float(radius_2d_hint) * scene.camera.width / max(1.0, scene.camera.fx)) * depth)
        if radius_2d_hint is not None and float(radius_2d_hint) > 1e-4
        else None
    )
    rise_3d = (
        max(0.3, (float(rise_2d_hint) * scene.camera.height / max(1.0, scene.camera.fy)) * depth)
        if rise_2d_hint is not None and float(rise_2d_hint) > 1e-4
        else None
    )
    return r_3d, rise_3d


def _build_primitive_for_proxy(
    kind: str,
    proxy: WhiteBoxProxy | None,
    p_start_hint: np.ndarray | None = None,
    p_end_hint: np.ndarray | None = None,
    sigma_hint: int = 1,
    turns_hint: float | None = None,
    radius_2d_hint: float | None = None,
    rise_2d_hint: float | None = None,
    offset_2d_hint: float | None = None,
    scene: WhiteBoxScene | None = None,
    sub_stroke_2d: np.ndarray | None = None,
) -> MotionPrimitive:
    r_3d, rise_3d = _convert_2d_scale_to_3d(scene, proxy, radius_2d_hint, rise_2d_hint)
    if kind == "Orbit" and isinstance(proxy, (CylinderProxy, SlenderPoleProxy)):
        t_hint = float(np.clip(turns_hint, 0.25, 6.0)) if turns_hint is not None else None
        return OrbitPrimitive(proxy=proxy, clockwise_hint=sigma_hint, turns_hint=t_hint, radius_hint=r_3d)
    if kind == "Spiral" and isinstance(proxy, (SlenderPoleProxy, CylinderProxy)):
        t_hint = float(np.clip(turns_hint, 0.5, 6.0)) if turns_hint is not None else 1.25
        return SpiralPrimitive(
            proxy=proxy,
            turns_hint=t_hint,
            sigma_hint=sigma_hint,
            radius_hint=r_3d,
            rise_hint=rise_3d,
        )
    if kind == "Follow" and isinstance(proxy, RoadRibbonProxy):
        d_prior = 0.9 if proxy.source_prototype == "Perimeter Edge" else 0.0
        d_explicit = False
        if offset_2d_hint is not None and scene is not None:
            _, depth = scene.camera.project(proxy.center_3d())
            depth = max(1.0, float(depth))
            d_prior = float(np.clip((float(offset_2d_hint) * scene.camera.width / max(1.0, scene.camera.fx)) * depth, -6.0, 6.0))
            d_explicit = True
        s0_init, s1_init = (
            _project_substroke_to_ribbon_range(scene, proxy, sub_stroke_2d)
            if scene is not None
            else (None, None)
        )
        return FollowPrimitive(proxy=proxy, d_prior=d_prior, s0_init=s0_init, s1_init=s1_init, d_explicit=d_explicit)
    if kind == "Weave" and isinstance(proxy, PortalFrameProxy):
        return WeavePrimitive(proxy=proxy)
    p0 = p_start_hint if p_start_hint is not None else np.array([-1.0, 1.5, -8.0])
    p1 = p_end_hint if p_end_hint is not None else np.array([1.0, 1.5, -10.0])
    return TransitionPrimitive(p_start_init=p0, p_end_init=p1)


def auto_segment_stroke(
    scene: WhiteBoxScene,
    stroke_2d: np.ndarray,
    segments_hint: list[dict[str, Any]] | None = None,
) -> list[SegmentSpec]:
    """Bind a 2D stroke to 4+1 primitives on the scene's 3D white-box proxies.

    If `segments_hint` is provided (e.g. from VLM/Navigator or user selection), use it directly;
    otherwise run a fast geometric proximity + curvature heuristic against the 2D proxy projections.
    """
    pts = resample_polyline_2d(stroke_2d, 96)

    if segments_hint:
        specs: list[SegmentSpec] = []
        n_seg = len(segments_hint)
        for idx, hint in enumerate(segments_hint):
            kind = str(hint.get("kind", "Transition"))
            nid = hint.get("proxy_node_id")
            if "sub_stroke_2d" in hint and len(hint["sub_stroke_2d"]) >= 2:
                sub = resample_polyline_2d(np.asarray(hint["sub_stroke_2d"], dtype=np.float64), 24)
            else:
                i0 = int(round(idx * (len(pts) - 1) / max(1, n_seg)))
                i1 = int(round((idx + 1) * (len(pts) - 1) / max(1, n_seg)))
                sub = resample_polyline_2d(pts[i0 : max(i0 + 2, i1 + 1)], 24)
            proxy = _resolve_proxy(scene, kind, nid, sub_stroke_2d=sub)
            p0 = scene.camera.unproject_to_ground(sub[0, 0], sub[0, 1]) + np.array([0.0, 1.4, 0.0])
            p1 = scene.camera.unproject_to_ground(sub[-1, 0], sub[-1, 1]) + np.array([0.0, 1.4, 0.0])
            turns_raw = hint.get("turns_hint")
            rad_raw = hint.get("radius_2d_hint")
            rise_raw = hint.get("rise_2d_hint")
            off_raw = hint.get("offset_2d_hint")
            prim = _build_primitive_for_proxy(
                kind,
                proxy,
                p0,
                p1,
                sigma_hint=int(hint.get("sigma_hint", 1)),
                turns_hint=float(turns_raw) if turns_raw is not None else None,
                radius_2d_hint=float(rad_raw) if rad_raw is not None else None,
                rise_2d_hint=float(rise_raw) if rise_raw is not None else None,
                offset_2d_hint=float(off_raw) if off_raw is not None else None,
                scene=scene,
                sub_stroke_2d=sub,
            )
            specs.append(
                SegmentSpec(
                    kind=prim.kind,
                    proxy_node_id=proxy.node_id if proxy is not None else None,
                    sub_stroke_2d=sub,
                    primitive=prim,
                )
            )
        return _insert_transitions(specs)

    # Heuristic auto-binding: match stroke chunks to nearest white-box proxy in 2D
    candidates: list[tuple[WhiteBoxProxy, np.ndarray]] = []
    for p in scene.proxies:
        if p.proxy_type == "wall":
            continue
        uv_c, _ = scene.camera.project(p.center_3d())
        candidates.append((p, uv_c))

    if not candidates:
        p0 = scene.camera.unproject_to_ground(pts[0, 0], pts[0, 1]) + np.array([0.0, 1.4, 0.0])
        p1 = scene.camera.unproject_to_ground(pts[-1, 0], pts[-1, 1]) + np.array([0.0, 1.4, 0.0])
        return [SegmentSpec("Transition", None, pts, TransitionPrimitive(p0, p1))]

    # Split stroke into 2 or 3 chunks if long, else 1 chunk
    stroke_len = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    n_chunks = 3 if stroke_len > 0.85 else (2 if stroke_len > 0.45 else 1)
    used_nodes: set[str] = set()
    raw_specs: list[SegmentSpec] = []

    for c_idx in range(n_chunks):
        i0 = int(round(c_idx * (len(pts) - 1) / n_chunks))
        i1 = int(round((c_idx + 1) * (len(pts) - 1) / n_chunks))
        sub = resample_polyline_2d(pts[i0 : max(i0 + 2, i1 + 1)], 24)
        mid_uv = np.mean(sub, axis=0)

        # Measure winding/looping of sub-stroke around each proxy
        best_score = 1e9
        best_choice: tuple[str, WhiteBoxProxy] | None = None
        dy_span = float(sub[0, 1] - sub[-1, 1])
        for p, uv_c in candidates:
            if p.node_id in used_nodes and len(candidates) > n_chunks:
                continue
            dists = np.linalg.norm(sub - uv_c[None, :], axis=1)
            min_d = float(np.min(dists))
            mean_d = float(np.linalg.norm(mid_uv - uv_c))
            # Check vertical climb for Spiral on poles
            if p.proxy_type == "pole":
                kind = "Spiral" if abs(dy_span) > 0.10 else "Orbit"
                score = 0.6 * min_d + 0.4 * mean_d
            elif p.proxy_type == "portal":
                kind = "Weave"
                score = 0.7 * min_d + 0.3 * mean_d
            elif p.proxy_type == "ribbon":
                uv_r, _ = scene.camera.project(p.points_3d)
                d_mat = np.linalg.norm(sub[:, None, :] - uv_r[None, :, :], axis=-1)
                score = float(np.mean(np.min(d_mat, axis=1))) + 0.03
                kind = "Follow"
            else:
                kind = "Orbit"
                score = 0.6 * min_d + 0.4 * mean_d
            if score < best_score:
                best_score = score
                best_choice = (kind, p)

        if best_choice is not None and best_score < 0.32:
            kind, proxy = best_choice
            used_nodes.add(proxy.node_id)
            prim = _build_primitive_for_proxy(kind, proxy, scene=scene, sub_stroke_2d=sub)
            raw_specs.append(SegmentSpec(prim.kind, proxy.node_id, sub, prim))
        else:
            p0 = scene.camera.unproject_to_ground(sub[0, 0], sub[0, 1]) + np.array([0.0, 1.4, 0.0])
            p1 = scene.camera.unproject_to_ground(sub[-1, 0], sub[-1, 1]) + np.array([0.0, 1.4, 0.0])
            raw_specs.append(SegmentSpec("Transition", None, sub, TransitionPrimitive(p0, p1)))

    return _insert_transitions(raw_specs)


def _resolve_proxy(
    scene: WhiteBoxScene,
    kind: str,
    node_id: str | None,
    sub_stroke_2d: np.ndarray | None = None,
) -> WhiteBoxProxy | None:
    type_map = {
        "Orbit": ("cylinder", "pole"),
        "Spiral": ("pole", "cylinder"),
        "Follow": ("ribbon",),
        "Weave": ("portal",),
    }
    wanted = type_map.get(kind, ())
    if node_id:
        for t in wanted:
            p = scene.find_by_node(node_id, t)
            if p is not None:
                return p
        p = scene.find_by_node(node_id)
        if p is not None:
            return p
    # Fallback: pick the compatible proxy whose 2D projection is closest to sub_stroke_2d (never blindly ps[0])
    candidates: list[WhiteBoxProxy] = []
    for t in wanted:
        candidates.extend(scene.get_proxies(t))
    if not candidates:
        return None
    if sub_stroke_2d is not None and len(sub_stroke_2d) >= 1:
        mid_uv = np.mean(sub_stroke_2d, axis=0)
        best_p = candidates[0]
        best_d = 1e9
        for p in candidates:
            uv_c, depth = scene.camera.project(p.center_3d())
            if depth <= 0.1:
                continue
            d = float(np.linalg.norm(uv_c - mid_uv))
            if d < best_d:
                best_d = d
                best_p = p
        return best_p
    return candidates[0]


def _insert_transitions(specs: list[SegmentSpec]) -> list[SegmentSpec]:
    """Insert an explicit Transition segment J_{k,k+1} between any two consecutive non-Transition segments."""
    if len(specs) <= 1:
        return specs
    out: list[SegmentSpec] = []
    for i, sp in enumerate(specs):
        out.append(sp)
        if i + 1 < len(specs):
            nxt = specs[i + 1]
            if sp.kind != "Transition" and nxt.kind != "Transition":
                # Bridge sub-stroke between endpoints
                p_a = sp.primitive.evaluate(np.array([1.0]), sp.primitive.default_init())[0]
                p_b = nxt.primitive.evaluate(np.array([0.0]), nxt.primitive.default_init())[0]
                sub_bridge = resample_polyline_2d(
                    np.stack([sp.sub_stroke_2d[-1], nxt.sub_stroke_2d[0]], axis=0), 12
                )
                out.append(
                    SegmentSpec(
                        kind="Transition",
                        proxy_node_id=None,
                        sub_stroke_2d=sub_bridge,
                        primitive=TransitionPrimitive(p_a, p_b),
                    )
                )
    return out


class JointTrajectoryOptimizer:
    """Global joint energy solver for Doc 14 E(Theta) using scipy.optimize.least_squares (TRF + soft_l1)."""

    def __init__(
        self,
        scene: WhiteBoxScene,
        n_samples_per_seg: int = 24,
        delta_safe: float = DELTA_SAFE_DEFAULT,
    ) -> None:
        self.scene = scene
        self.n_samples = n_samples_per_seg
        self.delta_safe = delta_safe
        self.weights = {
            "sketch": 6.0,
            "interaction": 0.45,
            "occlusion": 6.0,
            "clearance": 45.0,
            "continuity": 2.2,
            "geom": 0.35,
            "preserve": 90.0,
        }

    def _unpack_and_eval(
        self,
        theta_flat: np.ndarray,
        specs: list[SegmentSpec],
        slices: list[slice],
        u_bar: np.ndarray,
    ) -> list[np.ndarray]:
        """Evaluate 3D points for every segment, wiring Transition anchors to adjacent segments."""
        n = len(specs)
        seg_pts: list[np.ndarray | None] = [None] * n
        # Pass 1: evaluate all non-Transition segments
        for i, sp in enumerate(specs):
            if sp.kind != "Transition":
                seg_pts[i] = sp.primitive.evaluate(u_bar, theta_flat[slices[i]])
        # Pass 2: evaluate Transition segments with live G1/G2 endpoint anchors
        for i, sp in enumerate(specs):
            if sp.kind == "Transition":
                tr = sp.primitive
                assert isinstance(tr, TransitionPrimitive)
                if i > 0 and specs[i - 1].kind != "Transition":
                    p0, t0, _ = specs[i - 1].primitive.endpoint_g2(theta_flat[slices[i - 1]], at_end=True)
                else:
                    p0 = tr.p_start_init
                    t0 = np.array([0.0, 0.0, -1.0])
                if i + 1 < n and specs[i + 1].kind != "Transition":
                    p3, t3, _ = specs[i + 1].primitive.endpoint_g2(theta_flat[slices[i + 1]], at_end=False)
                else:
                    p3 = tr.p_end_init
                    t3 = np.array([0.0, 0.0, -1.0])
                seg_pts[i] = tr.evaluate_with_anchors(u_bar, theta_flat[slices[i]], p0, t0, p3, t3)
        return [p for p in seg_pts if p is not None]

    def _compute_residuals(
        self,
        theta_flat: np.ndarray,
        specs: list[SegmentSpec],
        slices: list[slice],
        u_bar: np.ndarray,
        prev_params: np.ndarray | None,
        edited_set: set[int] | None,
    ) -> tuple[np.ndarray, dict[str, float]]:
        seg_pts = self._unpack_and_eval(theta_flat, specs, slices, u_bar)
        w = self.weights

        # 1. E_sketch: 2D reprojection alignment (arc-length resampled per segment)
        res_sk_list = []
        for i, (sp, pts3) in enumerate(zip(specs, seg_pts)):
            if prev_params is not None and edited_set is not None and i not in edited_set:
                continue
            uv_pred, depth_pred = self.scene.camera.project(pts3)
            target_uv = resample_polyline_2d(sp.sub_stroke_2d, len(u_bar))
            # Soft depth validity penalty if behind camera
            behind = np.maximum(0.0, 0.8 - depth_pred)
            is_edited = prev_params is not None and edited_set is not None and i in edited_set
            seg_weight = (
                (2.4 * w["sketch"] if is_edited else w["sketch"])
                if sp.kind != "Transition"
                else (0.35 * w["sketch"])
            )
            diff = (uv_pred - target_uv).reshape(-1)
            # Explicit Huber / Soft-L1 robust loss on sketch term only (so clearance stays a hard quadratic barrier)
            delta = 0.25 if is_edited else 0.08
            abs_d = np.abs(diff)
            huber_d = np.where(
                abs_d <= delta,
                diff,
                np.sign(diff) * np.sqrt(np.maximum(0.0, 2.0 * delta * abs_d - delta * delta)),
            )
            res_sk_list.append(seg_weight * huber_d)
            res_sk_list.append(5.0 * behind)
        r_sketch = np.concatenate(res_sk_list) if res_sk_list else np.zeros(1)

        # 2. E_interaction: parameter shape priors
        r_int = np.concatenate(
            [w["interaction"] * sp.primitive.prior_residuals(theta_flat[slices[i]]) for i, sp in enumerate(specs)]
        )

        # 3. E_occlusion: enforce front/back depth ordering when tagged
        r_occ_list = []
        for sp, pts3 in zip(specs, seg_pts):
            for s_idx, nid, sigma in sp.occlusion_tags:
                proxy = self.scene.find_by_node(nid)
                if proxy is None:
                    continue
                _, d_cam = self.scene.camera.project(pts3[min(s_idx, len(pts3) - 1)])
                _, d_obj = self.scene.camera.project(proxy.center_3d())
                # sigma=+1 -> front (d_cam < d_obj - eps); sigma=-1 -> back (d_cam > d_obj + eps)
                viol = max(0.0, sigma * (d_cam - d_obj) + 0.35)
                r_occ_list.append(w["occlusion"] * viol)
        r_occ = np.array(r_occ_list, dtype=np.float64) if r_occ_list else np.zeros(1)

        # 4. E_clearance: strong quadratic barrier against all solid white-box proxies (0 penetration)
        all_pts = np.concatenate(seg_pts, axis=0)
        min_sdf = self.scene.min_clearance(all_pts)
        viol = np.maximum(0.0, self.delta_safe - min_sdf)
        r_clr = w["clearance"] * (viol + 4.0 * viol * viol)

        # 5. E_continuity: arc-length normalized G2 geometric continuity across segment junctions
        r_cont_list = []
        for i in range(len(specs) - 1):
            pts_a, pts_b = seg_pts[i], seg_pts[i + 1]
            # Position continuity
            r_cont_list.append(w["continuity"] * (pts_a[-1] - pts_b[0]))
            # Unit tangent T continuity
            da = pts_a[-1] - pts_a[-2]
            db = pts_b[1] - pts_b[0]
            na, nb = float(np.linalg.norm(da)), float(np.linalg.norm(db))
            if na > 1e-5 and nb > 1e-5:
                ta, tb = da / na, db / nb
                r_cont_list.append(0.8 * w["continuity"] * (ta - tb))
            # Curvature kappa continuity
            if len(pts_a) >= 3 and len(pts_b) >= 3 and na > 1e-5 and nb > 1e-5:
                d2a = (pts_a[-1] - 2 * pts_a[-2] + pts_a[-3]) / (na * na)
                d2b = (pts_b[2] - 2 * pts_b[1] + pts_b[0]) / (nb * nb)
                ka = d2a - np.dot(d2a, ta) * ta
                kb = d2b - np.dot(d2b, tb) * tb
                r_cont_list.append(0.25 * w["continuity"] * np.clip(ka - kb, -2.0, 2.0))
        r_cont = np.concatenate(r_cont_list) if r_cont_list else np.zeros(1)

        # 6. E_geom: pure geometric smoothness (2nd & 3rd finite differences)
        d2 = np.diff(all_pts, n=2, axis=0)
        d3 = np.diff(all_pts, n=3, axis=0) if len(all_pts) >= 4 else np.zeros((1, 3))
        r_geom = w["geom"] * np.concatenate([d2.reshape(-1), 0.5 * d3.reshape(-1)])

        # 7. E_preserve: lock unedited segments at t >= 2
        if prev_params is not None and edited_set is not None:
            r_pre_list = [
                w["preserve"] * (theta_flat[slices[i]] - prev_params[slices[i]])
                for i in range(len(specs))
                if i not in edited_set
            ]
            r_pre = np.concatenate(r_pre_list) if r_pre_list else np.zeros(1)
        else:
            r_pre = np.zeros(1)

        breakdown = {
            "E_sketch": float(0.5 * np.sum(r_sketch ** 2)),
            "E_interaction": float(0.5 * np.sum(r_int ** 2)),
            "E_occlusion": float(0.5 * np.sum(r_occ ** 2)),
            "E_clearance": float(0.5 * np.sum(r_clr ** 2)),
            "E_continuity": float(0.5 * np.sum(r_cont ** 2)),
            "E_geom": float(0.5 * np.sum(r_geom ** 2)),
            "E_preserve": float(0.5 * np.sum(r_pre ** 2)),
        }
        full = np.concatenate([r_sketch, r_int, r_occ, r_clr, r_cont, r_geom, r_pre])
        return full, breakdown

    def optimize(
        self,
        specs: list[SegmentSpec],
        prev_params: list[float] | None = None,
        edited_indices: list[int] | None = None,
        round_index: int = 1,
        max_nfev: int = 160,
    ) -> OptimizationResult:
        t0 = time.perf_counter()
        u_bar = np.linspace(0.0, 1.0, self.n_samples)

        slices: list[slice] = []
        lbs, ubs, x0s = [], [], []
        offset = 0
        for sp in specs:
            lb, ub = sp.primitive.bounds()
            x0 = np.clip(sp.primitive.default_init(), lb + 1e-4, ub - 1e-4)
            slices.append(slice(offset, offset + sp.primitive.dim))
            lbs.append(lb)
            ubs.append(ub)
            x0s.append(x0)
            offset += sp.primitive.dim

        lb_all = np.concatenate(lbs)
        ub_all = np.concatenate(ubs)
        x0_all = np.concatenate(x0s)

        prev_arr: np.ndarray | None = None
        edited_set: set[int] | None = None
        if prev_params is not None and len(prev_params) == len(x0_all):
            prev_arr = np.clip(np.asarray(prev_params, dtype=np.float64), lb_all + 1e-4, ub_all - 1e-4)
            x0_all = prev_arr.copy()
            edited_set = set(edited_indices) if edited_indices is not None else set(range(len(specs)))
            # Unlock adjacent Transition bridges so they flex smoothly with the edited segment
            # instead of pulling the edited segment back to its old endpoints.
            expanded = set(edited_set)
            for idx in edited_set:
                if idx - 1 >= 0 and specs[idx - 1].kind == "Transition":
                    expanded.add(idx - 1)
                if idx + 1 < len(specs) and specs[idx + 1].kind == "Transition":
                    expanded.add(idx + 1)
            edited_set = expanded
            # Re-warm-start edited Follow, Orbit & Spiral segments from the newly edited 2D params
            for idx in edited_set:
                if 0 <= idx < len(specs) and specs[idx].kind == "Follow":
                    sl = slices[idx]
                    fresh = np.clip(specs[idx].primitive.default_init(), lb_all[sl] + 1e-4, ub_all[sl] - 1e-4)
                    x0_all[sl.start : sl.start + 3] = fresh[:3]
                elif 0 <= idx < len(specs) and specs[idx].kind in ("Orbit", "Spiral"):
                    sl = slices[idx]
                    fresh = np.clip(specs[idx].primitive.default_init(), lb_all[sl] + 1e-4, ub_all[sl] - 1e-4)
                    x0_all[sl] = fresh

        def residual_fn(x: np.ndarray) -> np.ndarray:
            r, _ = self._compute_residuals(x, specs, slices, u_bar, prev_arr, edited_set)
            return r

        sol = least_squares(
            residual_fn,
            x0_all,
            bounds=(lb_all, ub_all),
            method="trf",
            loss="linear",
            max_nfev=max_nfev,
        )
        _, breakdown = self._compute_residuals(sol.x, specs, slices, u_bar, prev_arr, edited_set)
        seg_pts = self._unpack_and_eval(sol.x, specs, slices, u_bar)
        traj_3d = np.concatenate(seg_pts, axis=0)
        min_clr = float(np.min(self.scene.min_clearance(traj_3d)))
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        seg_summaries = []
        params_by_seg = []
        for i, (sp, pts3) in enumerate(zip(specs, seg_pts)):
            theta_seg = sol.x[slices[i]]
            p_list = [round(float(v), 4) for v in theta_seg]
            params_by_seg.append(p_list)
            # Adaptive dense sampling for multi-turn Spiral/Orbit so 3D tubes render smoothly
            if sp.kind == "Spiral":
                turns_est = abs(float(theta_seg[3])) / (2.0 * math.pi)
                n_render = max(self.n_samples, min(144, int(math.ceil(turns_est * 24))))
                render_pts = sp.primitive.evaluate(np.linspace(0.0, 1.0, n_render), theta_seg)
            elif sp.kind == "Orbit":
                turns_est = abs(float(theta_seg[2] - theta_seg[1])) / (2.0 * math.pi)
                n_render = max(self.n_samples, min(144, int(math.ceil(turns_est * 24))))
                render_pts = sp.primitive.evaluate(np.linspace(0.0, 1.0, n_render), theta_seg)
            else:
                render_pts = pts3
            seg_summaries.append(
                {
                    "index": i,
                    "kind": sp.kind,
                    "proxy_node_id": sp.proxy_node_id,
                    "dim": sp.primitive.dim,
                    "params": p_list,
                    "points_3d": render_pts.tolist(),
                }
            )

        return OptimizationResult(
            scene_id=self.scene.scene_id,
            depth_mode=self.scene.depth_mode,
            segments=seg_summaries,
            params_flat=[round(float(v), 5) for v in sol.x],
            params_by_segment=params_by_seg,
            trajectory_3d=traj_3d,
            energy_breakdown={k: round(v, 5) for k, v in breakdown.items()},
            total_energy=round(sum(breakdown.values()), 5),
            min_clearance_m=round(min_clr, 4),
            elapsed_ms=round(elapsed_ms, 2),
            round_index=round_index,
            edited_indices=edited_indices,
        )

    def optimize_with_discrete_search(
        self,
        candidate_spec_lists: list[tuple[str, list[SegmentSpec]]],
        max_nfev: int = 80,
    ) -> tuple[str, OptimizationResult]:
        """Outer discrete candidate search (e.g. Orbit CW vs CCW, or Orbit vs Weave on Eiffel Tower)."""
        best_name = ""
        best_res: OptimizationResult | None = None
        for name, specs in candidate_spec_lists:
            res = self.optimize(specs, max_nfev=max_nfev)
            if best_res is None or res.total_energy < best_res.total_energy:
                best_name = name
                best_res = res
        assert best_res is not None
        return best_name, best_res
