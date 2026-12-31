"""Scene lifting: instantiate 5 parametric 3D white-box proxies from Surveyor g_scene.json."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .camera import DepthProvider, PinholeCamera, camera_for_scene, load_depth_provider


ROOT = Path(__file__).resolve().parents[2]
SURVEYOR_DIR = ROOT / "experiments" / "surveyor_eval" / "output-antigravity"
IMAGES_DIR = ROOT / "experiments" / "surveyor_eval" / "images"


def _normalize(v: np.ndarray, fallback: np.ndarray | None = None) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n < 1e-8:
        return np.array([1.0, 0.0, 0.0] if fallback is None else fallback, dtype=np.float64)
    return v / n


def _orthonormal_basis_from_axis(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a = _normalize(axis, np.array([0.0, 1.0, 0.0]))
    ref = np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.85 else np.array([0.0, 0.0, 1.0])
    e1 = _normalize(ref - np.dot(ref, a) * a)
    e2 = _normalize(np.cross(a, e1))
    return e1, e2


class WhiteBoxProxy:
    """Base class for all 5 analytic 3D white-box proxies."""

    proxy_type: str = "base"
    node_id: str
    label: str
    source_prototype: str

    def sdf(self, pts_3d: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def center_3d(self) -> np.ndarray:
        raise NotImplementedError

    def occludes_point(self, pt_3d: np.ndarray, camera: PinholeCamera) -> bool:
        return False

    def wireframe_2d(self, camera: PinholeCamera) -> list[list[list[float]]]:
        return []

    def to_three_dict(self) -> dict[str, Any]:
        raise NotImplementedError


@dataclass
class CylinderProxy(WhiteBoxProxy):
    """Isolated Volume -> Vertical Cylinder {O, u, r_min, H}."""

    node_id: str
    label: str
    source_prototype: str
    base_center: np.ndarray  # (3,) O
    radius: float  # r_min
    height: float  # H
    axis: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    proxy_type: str = "cylinder"

    def center_3d(self) -> np.ndarray:
        return self.base_center + 0.5 * self.height * self.axis

    def sdf(self, pts_3d: np.ndarray) -> np.ndarray:
        pts = np.atleast_2d(pts_3d)
        rel = pts - self.base_center[None, :]
        h_proj = rel @ self.axis
        radial_vec = rel - np.outer(h_proj, self.axis)
        radial_d = np.linalg.norm(radial_vec, axis=1) - self.radius
        vert_d = np.maximum(-h_proj, h_proj - self.height)
        outside = np.linalg.norm(np.stack([np.maximum(radial_d, 0.0), np.maximum(vert_d, 0.0)], axis=-1), axis=1)
        inside = np.minimum(np.maximum(radial_d, vert_d), 0.0)
        return outside + inside

    def occludes_point(self, pt_3d: np.ndarray, camera: PinholeCamera) -> bool:
        uv, d_pt = camera.project(pt_3d)
        # Cast ray from camera through pt_3d and test intersection with cylinder
        ray_dir = _normalize(pt_3d - camera.pos)
        # Approximate using 2D horizontal & vertical bounds at cylinder depth
        c_uv, d_cyl = camera.project(self.center_3d())
        if d_pt <= d_cyl + 0.15:
            return False
        # Analytical ray-infinite-cylinder test in XZ around base_center
        oc = camera.pos - self.base_center
        dx, dz = ray_dir[0], ray_dir[2]
        ox, oz = oc[0], oc[2]
        a = dx * dx + dz * dz
        if a < 1e-8:
            return False
        b = 2.0 * (ox * dx + oz * dz)
        c = ox * ox + oz * oz - (self.radius * 0.96) ** 2
        disc = b * b - 4.0 * a * c
        if disc < 0.0:
            return False
        t_hit = (-b - math.sqrt(disc)) / (2.0 * a)
        t_pt = float(np.linalg.norm(pt_3d - camera.pos))
        if 0.1 < t_hit < t_pt - 0.15:
            hit_p = camera.pos + t_hit * ray_dir
            y_rel = float(np.dot(hit_p - self.base_center, self.axis))
            if -0.05 <= y_rel <= self.height + 0.05:
                return True
        return False

    def wireframe_2d(self, camera: PinholeCamera) -> list[list[list[float]]]:
        e1, e2 = _orthonormal_basis_from_axis(self.axis)
        angles = np.linspace(0.0, 2.0 * math.pi, 25)
        bottom = np.array([self.base_center + self.radius * (math.cos(a) * e1 + math.sin(a) * e2) for a in angles])
        top = bottom + self.height * self.axis[None, :]
        uv_b, _ = camera.project(bottom)
        uv_t, _ = camera.project(top)
        lines = [uv_b.tolist(), uv_t.tolist()]
        for idx in (0, 6, 12, 18):
            lines.append([uv_b[idx].tolist(), uv_t[idx].tolist()])
        return lines

    def to_three_dict(self) -> dict[str, Any]:
        return {
            "proxy_type": self.proxy_type,
            "node_id": self.node_id,
            "label": self.label,
            "source_prototype": self.source_prototype,
            "base_center": self.base_center.tolist(),
            "axis": self.axis.tolist(),
            "radius": float(self.radius),
            "height": float(self.height),
        }


@dataclass
class SlenderPoleProxy(CylinderProxy):
    """Landmark -> Slender Vertical/Tilted Pole {O, a, r_min, H}."""

    proxy_type: str = "pole"


@dataclass
class RoadRibbonProxy(WhiteBoxProxy):
    """Perimeter Edge / Path -> 3D Ground Curve {Gamma(s), t(s), n(s), u}."""

    node_id: str
    label: str
    source_prototype: str
    points_3d: np.ndarray  # (M, 3) arc-length ordered
    arc_s: np.ndarray  # (M,) cumulative arc length
    half_width: float = 0.6
    subtype: str = "corridor"  # 'corridor' | 'curb'
    closed: bool = False
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    proxy_type: str = "ribbon"

    def total_length(self) -> float:
        return float(self.arc_s[-1]) if len(self.arc_s) > 1 else 1.0

    def sample_frame(self, s_vals: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Evaluate (Gamma(s), t(s), n(s)) at arc-length array s_vals."""
        s_clamped = np.clip(s_vals, 0.0, self.total_length())
        pts = np.stack(
            [np.interp(s_clamped, self.arc_s, self.points_3d[:, k]) for k in range(3)],
            axis=-1,
        )
        eps = max(1e-3, 0.01 * self.total_length())
        s_p = np.clip(s_clamped + eps, 0.0, self.total_length())
        s_m = np.clip(s_clamped - eps, 0.0, self.total_length())
        p_p = np.stack([np.interp(s_p, self.arc_s, self.points_3d[:, k]) for k in range(3)], axis=-1)
        p_m = np.stack([np.interp(s_m, self.arc_s, self.points_3d[:, k]) for k in range(3)], axis=-1)
        tangents = p_p - p_m
        norms = np.linalg.norm(tangents, axis=1, keepdims=True)
        tangents = np.where(norms > 1e-6, tangents / np.maximum(norms, 1e-6), np.array([[0.0, 0.0, -1.0]]))
        up = np.array([0.0, 1.0, 0.0])
        normals = np.cross(up[None, :], tangents)
        n_norms = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.where(n_norms > 1e-6, normals / np.maximum(n_norms, 1e-6), np.array([[1.0, 0.0, 0.0]]))
        return pts, tangents, normals

    def center_3d(self) -> np.ndarray:
        return np.mean(self.points_3d, axis=0)

    def sdf(self, pts_3d: np.ndarray) -> np.ndarray:
        # Road is ground surface (non-blocking above y=0, only prevents going underground)
        pts = np.atleast_2d(pts_3d)
        return pts[:, 1]

    def wireframe_2d(self, camera: PinholeCamera) -> list[list[list[float]]]:
        uv, _ = camera.project(self.points_3d)
        return [uv.tolist()]

    def to_three_dict(self) -> dict[str, Any]:
        return {
            "proxy_type": self.proxy_type,
            "node_id": self.node_id,
            "label": self.label,
            "source_prototype": self.source_prototype,
            "subtype": self.subtype,
            "closed": bool(self.closed),
            "points_3d": self.points_3d.tolist(),
            "half_width": float(self.half_width),
        }


@dataclass
class PortalFrameProxy(WhiteBoxProxy):
    """Aperture / Gap -> Twin Pillars + Top Lintel {O_p, n_pass, b_span, u, w_p, H_p}."""

    node_id: str
    label: str
    source_prototype: str
    portal_center: np.ndarray  # O_p (3D pass-through opening center)
    n_pass: np.ndarray  # unit pass-through normal
    b_span: np.ndarray  # unit left->right span vector
    width: float  # w_p clear opening width
    height: float  # H_p clear opening height
    pillar_radius: float = 0.25
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    origin_is_center: bool = False
    proxy_type: str = "portal"

    def center_3d(self) -> np.ndarray:
        if self.origin_is_center:
            return self.portal_center.copy()
        return self.portal_center + 0.5 * self.height * self.up

    def _pillar_centers(self) -> tuple[np.ndarray, np.ndarray]:
        half = 0.5 * self.width + self.pillar_radius
        base_c = self.portal_center - (0.5 * self.height * self.up if self.origin_is_center else 0.0)
        return (
            base_c - half * self.b_span,
            base_c + half * self.b_span,
        )

    def sdf(self, pts_3d: np.ndarray) -> np.ndarray:
        pts = np.atleast_2d(pts_3d)
        left_c, right_c = self._pillar_centers()
        cyl_l = CylinderProxy(self.node_id, self.label, self.source_prototype, left_c, self.pillar_radius, self.height + 0.4, axis=self.up)
        cyl_r = CylinderProxy(self.node_id, self.label, self.source_prototype, right_c, self.pillar_radius, self.height + 0.4, axis=self.up)
        d_pillars = np.minimum(cyl_l.sdf(pts), cyl_r.sdf(pts))
        # Top lintel bar
        base_c = self.portal_center - (0.5 * self.height * self.up if self.origin_is_center else 0.0)
        rel = pts - (base_c + (self.height + 0.2) * self.up)[None, :]
        q_span = np.abs(rel @ self.b_span) - (0.5 * self.width + self.pillar_radius * 2.0)
        q_pass = np.abs(rel @ self.n_pass) - self.pillar_radius
        q_y = np.abs(rel @ self.up) - 0.2
        q = np.stack([q_span, q_pass, q_y], axis=-1)
        d_lintel = np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(np.max(q, axis=1), 0.0)
        return np.minimum(d_pillars, d_lintel)

    def occludes_point(self, pt_3d: np.ndarray, camera: PinholeCamera) -> bool:
        left_c, right_c = self._pillar_centers()
        cyl_l = CylinderProxy(self.node_id, self.label, self.source_prototype, left_c, self.pillar_radius, self.height + 0.4, axis=self.up)
        cyl_r = CylinderProxy(self.node_id, self.label, self.source_prototype, right_c, self.pillar_radius, self.height + 0.4, axis=self.up)
        return cyl_l.occludes_point(pt_3d, camera) or cyl_r.occludes_point(pt_3d, camera)

    def wireframe_2d(self, camera: PinholeCamera) -> list[list[list[float]]]:
        half = 0.5 * self.width
        base_c = self.portal_center - (0.5 * self.height * self.up if self.origin_is_center else 0.0)
        bl = base_c - half * self.b_span
        br = base_c + half * self.b_span
        tl = bl + self.height * self.up
        tr = br + self.height * self.up
        frame = np.stack([bl, tl, tr, br], axis=0)
        uv, _ = camera.project(frame)
        return [uv.tolist()]

    def to_three_dict(self) -> dict[str, Any]:
        return {
            "proxy_type": self.proxy_type,
            "node_id": self.node_id,
            "label": self.label,
            "source_prototype": self.source_prototype,
            "portal_center": self.center_3d().tolist(),
            "n_pass": self.n_pass.tolist(),
            "b_span": self.b_span.tolist(),
            "up": self.up.tolist(),
            "width": float(self.width),
            "height": float(self.height),
            "pillar_radius": float(self.pillar_radius),
        }


@dataclass
class WallSlabProxy(WhiteBoxProxy):
    """Solid Boundary / Facade -> Vertical Wall Slab {p1, p2, n_safe, u, H}."""

    node_id: str
    label: str
    source_prototype: str
    p1: np.ndarray  # (3,) ground start
    p2: np.ndarray  # (3,) ground end
    n_safe: np.ndarray  # unit horizontal normal pointing to safe navigable side
    height: float = 5.0
    thickness: float = 0.35
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    proxy_type: str = "wall"

    def center_3d(self) -> np.ndarray:
        return 0.5 * (self.p1 + self.p2) + 0.5 * self.height * self.up

    def sdf(self, pts_3d: np.ndarray) -> np.ndarray:
        pts = np.atleast_2d(pts_3d)
        seg = self.p2 - self.p1
        seg_len = float(np.linalg.norm(seg))
        if seg_len < 1e-6:
            return np.full(len(pts), 10.0)
        t_dir = seg / seg_len
        mid = 0.5 * (self.p1 + self.p2) - 0.5 * self.thickness * self.n_safe + 0.5 * self.height * self.up
        rel = pts - mid[None, :]
        q_t = np.abs(rel @ t_dir) - 0.5 * seg_len
        q_n = np.abs(rel @ self.n_safe) - 0.5 * self.thickness
        q_y = np.abs(rel @ self.up) - 0.5 * self.height
        q = np.stack([q_t, q_n, q_y], axis=-1)
        return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(np.max(q, axis=1), 0.0)

    def wireframe_2d(self, camera: PinholeCamera) -> list[list[list[float]]]:
        t1 = self.p1 + self.height * self.up
        t2 = self.p2 + self.height * self.up
        quad = np.stack([self.p1, self.p2, t2, t1, self.p1], axis=0)
        uv, _ = camera.project(quad)
        return [uv.tolist()]

    def to_three_dict(self) -> dict[str, Any]:
        return {
            "proxy_type": self.proxy_type,
            "node_id": self.node_id,
            "label": self.label,
            "source_prototype": self.source_prototype,
            "p1": self.p1.tolist(),
            "p2": self.p2.tolist(),
            "n_safe": self.n_safe.tolist(),
            "up": self.up.tolist(),
            "height": float(self.height),
            "thickness": float(self.thickness),
        }


@dataclass
class WhiteBoxScene:
    scene_id: str
    image_path: Path
    camera: PinholeCamera
    depth_mode: str
    proxies: list[WhiteBoxProxy]
    edges: list[dict[str, Any]]
    raw_g_scene: dict[str, Any]

    def get_proxies(self, proxy_type: str | None = None) -> list[WhiteBoxProxy]:
        if proxy_type is None:
            return self.proxies
        return [p for p in self.proxies if p.proxy_type == proxy_type]

    def find_by_node(self, node_id: str, proxy_type: str | None = None) -> WhiteBoxProxy | None:
        for p in self.proxies:
            if p.node_id == node_id and (proxy_type is None or p.proxy_type == proxy_type):
                return p
        return None

    def min_clearance(self, pts_3d: np.ndarray, ignore_types: tuple[str, ...] = ("ribbon",)) -> np.ndarray:
        pts = np.atleast_2d(pts_3d)
        portals = [p for p in self.proxies if isinstance(p, PortalFrameProxy)]
        best = np.full(len(pts), 1e6, dtype=np.float64)
        for proxy in self.proxies:
            if proxy.proxy_type in ignore_types:
                continue
            d = proxy.sdf(pts)
            # CSG carving: if a PortalFrameProxy belongs to this same node (e.g. Eiffel Tower arch),
            # carve the portal's hollow opening out of the parent solid pole/cylinder.
            if proxy.proxy_type in ("cylinder", "pole"):
                for portal in portals:
                    if proxy.node_id in portal.node_id.split("_"):
                        rel = pts - portal.portal_center[None, :]
                        in_w = np.abs(rel @ portal.b_span) <= (0.5 * portal.width)
                        in_h = (pts[:, 1] >= 0.0) & (pts[:, 1] <= portal.height)
                        in_opening = in_w & in_h
                        d = np.where(in_opening, np.maximum(d, portal.sdf(pts)), d)
            best = np.minimum(best, d)
        return best

    def wireframes_2d(self) -> list[dict[str, Any]]:
        out = []
        for p in self.proxies:
            lines = p.wireframe_2d(self.camera)
            if lines:
                out.append(
                    {
                        "node_id": p.node_id,
                        "label": p.label,
                        "proxy_type": p.proxy_type,
                        "lines": lines,
                    }
                )
        return out

    def to_three_dict(self) -> dict[str, Any]:
        proxy_dicts = []
        for p in self.proxies:
            d = p.to_three_dict()
            uv, depth = self.camera.project(p.center_3d())
            if depth > 0.1:
                d["center_2d"] = [round(float(uv[0]), 4), round(float(uv[1]), 4)]
            proxy_dicts.append(d)
        return {
            "scene_id": self.scene_id,
            "depth_mode": self.depth_mode,
            "camera": self.camera.to_dict(),
            "proxies": proxy_dicts,
        }


def _build_arc_length(pts: np.ndarray) -> np.ndarray:
    if len(pts) < 2:
        return np.zeros(len(pts), dtype=np.float64)
    diffs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(diffs)])


def build_scene_from_surveyor(
    scene_id: str,
    depth_mode: str = "auto",
    surveyor_dir: Path | None = None,
    images_dir: Path | None = None,
) -> WhiteBoxScene:
    """Lift a Surveyor g_scene.json into a WhiteBoxScene of 5 parametric proxy types."""
    s_dir = (surveyor_dir or SURVEYOR_DIR) / str(scene_id)
    g_path = s_dir / "g_scene.json"
    if not g_path.is_file():
        raise FileNotFoundError(f"g_scene.json not found for scene '{scene_id}': {g_path}")

    img_dir = images_dir or IMAGES_DIR
    img_path = img_dir / f"{scene_id}.png"
    if not img_path.is_file():
        for ext in (".jpg", ".jpeg", ".webp"):
            cand = img_dir / f"{scene_id}{ext}"
            if cand.is_file():
                img_path = cand
                break
    width, height = (1024, 682)
    if img_path.is_file():
        with Image.open(img_path) as im:
            width, height = im.size

    g_scene = json.loads(g_path.read_text(encoding="utf-8"))

    # Fast path: pre-lifted output-antigravity 3D Proxy stage (exact camera_threejs + proxy_3d)
    if "image_meta" in g_scene and "camera_threejs" in (g_scene.get("image_meta") or {}):
        return _load_prelifted_antigravity_scene(str(scene_id), img_path, g_scene)

    camera = camera_for_scene(g_scene, width=width, height=height)
    depth_provider = load_depth_provider(str(scene_id), camera, g_scene, mode=depth_mode)

    proxies: list[WhiteBoxProxy] = []
    landmark_nodes: dict[str, SlenderPoleProxy] = {}

    for node in g_scene.get("nodes", []):
        nid = node["id"]
        label = node["label"]
        eg = node.get("extracted_geometry") or {}
        scale = depth_provider.object_scale(nid)

        # 1. Isolated Volume -> CylinderProxy (skip if Landmark already models it as a SlenderPole)
        if "Isolated Volume" in eg and isinstance(eg["Isolated Volume"], dict) and "Landmark" not in eg:
            h = eg["Isolated Volume"]
            bu, bv = map(float, h.get("base_pt", h.get("center", [0.5, 0.7])))
            tu, tv = map(float, h.get("top_pt", [bu, max(0.05, bv - 0.15)]))
            d = depth_provider.object_depth(nid, bu, bv)
            base_3d = camera.unproject(bu, bv, d)
            base_3d[1] = 0.0
            top_3d = camera.unproject(tu, tv, d)
            est_h = float(np.clip(top_3d[1] - base_3d[1], 0.6, 18.0))
            ell = h.get("bounding_ellipse") or {}
            axes = ell.get("axes", [0.06, 0.08])
            w_norm = float(min(axes[0], axes[1]) if len(axes) == 2 else 0.06)
            est_r = float(np.clip(0.5 * w_norm * width * d / camera.fx, 0.35, 4.5))
            proxies.append(
                CylinderProxy(
                    node_id=nid,
                    label=label,
                    source_prototype="Isolated Volume",
                    base_center=base_3d,
                    radius=scale.get("radius_m", est_r),
                    height=scale.get("height_m", est_h),
                )
            )

        # 2. Landmark -> SlenderPoleProxy (skip if already added as large building wall only)
        if "Landmark" in eg and isinstance(eg["Landmark"], dict) and "Solid Boundary / Facade" not in eg:
            h = eg["Landmark"]
            bu, bv = map(float, h.get("base_pt", [0.5, 0.75]))
            tu, tv = map(float, h.get("top_pt", [bu, max(0.05, bv - 0.25)]))
            d = depth_provider.object_depth(nid, bu, bv)
            base_3d = camera.unproject(bu, bv, d)
            base_3d[1] = 0.0
            top_3d = camera.unproject(tu, tv, d)
            axis_vec = top_3d - base_3d
            est_h = float(np.clip(np.linalg.norm(axis_vec), 1.2, 24.0))
            axis_unit = _normalize(np.array([axis_vec[0] * 0.2, max(axis_vec[1], 0.5), 0.0]), np.array([0.0, 1.0, 0.0]))
            ell = h.get("bounding_ellipse") or {}
            axes = ell.get("axes", [0.03, 0.12])
            w_norm = float(min(axes[0], axes[1]) if len(axes) == 2 else 0.03)
            est_r = float(np.clip(0.45 * w_norm * width * d / camera.fx, 0.22, 2.2))
            pole = SlenderPoleProxy(
                node_id=nid,
                label=label,
                source_prototype="Landmark",
                base_center=base_3d,
                radius=scale.get("radius_m", est_r),
                height=scale.get("height_m", est_h),
                axis=axis_unit,
            )
            proxies.append(pole)
            landmark_nodes[nid] = pole

        # 3. Path / Corridor & Perimeter Edge -> RoadRibbonProxy
        for proto in ("Path / Corridor", "Perimeter Edge"):
            if proto in eg and isinstance(eg[proto], dict):
                pts_2d = eg[proto].get("points", [])
                if len(pts_2d) >= 3:
                    pts_3d = np.array([camera.unproject_to_ground(float(u), float(v)) for u, v in pts_2d], dtype=np.float64)
                    # Lightly smooth 3D ground polyline
                    if len(pts_3d) >= 5:
                        kernel = np.array([0.2, 0.6, 0.2])
                        for k in (0, 2):
                            pts_3d[1:-1, k] = np.convolve(pts_3d[:, k], kernel, mode="valid")
                    arc_s = _build_arc_length(pts_3d)
                    if arc_s[-1] > 0.4:
                        proxies.append(
                            RoadRibbonProxy(
                                node_id=nid,
                                label=label,
                                source_prototype=proto,
                                points_3d=pts_3d,
                                arc_s=arc_s,
                                half_width=0.8 if proto == "Path / Corridor" else 0.4,
                            )
                        )

        # 4. Aperture / Gap -> PortalFrameProxy
        if "Aperture / Gap" in eg and isinstance(eg["Aperture / Gap"], dict):
            h = eg["Aperture / Gap"]
            portals = h.get("portals") if isinstance(h.get("portals"), list) else [h]
            for idx, portal in enumerate(portals):
                if "portal_center" not in portal:
                    continue
                cu, cv = map(float, portal["portal_center"])
                lu, lv = map(float, portal.get("left_jamb", [cu - 0.04, cv]))
                ru, rv = map(float, portal.get("right_jamb", [cu + 0.04, cv]))
                d = depth_provider.object_depth(nid, cu, cv)
                p_l = camera.unproject(lu, lv, d)
                p_r = camera.unproject(ru, rv, d)
                p_c = 0.5 * (p_l + p_r)
                p_c[1] = 0.0
                span_vec = p_r - p_l
                span_vec[1] = 0.0
                est_w = float(np.clip(np.linalg.norm(span_vec), 1.4, 8.0))
                b_span = _normalize(span_vec, np.array([1.0, 0.0, 0.0]))
                n_pass = _normalize(np.cross(np.array([0.0, 1.0, 0.0]), b_span), np.array([0.0, 0.0, -1.0]))
                if n_pass[2] > 0:
                    n_pass = -n_pass  # Point away from camera (-Z)
                proxies.append(
                    PortalFrameProxy(
                        node_id=f"{nid}" if idx == 0 else f"{nid}_arch{idx+1}",
                        label=f"{label}_portal{idx+1}" if len(portals) > 1 else label,
                        source_prototype="Aperture / Gap",
                        portal_center=p_c,
                        n_pass=n_pass,
                        b_span=b_span,
                        width=scale.get("gap_width_m", est_w),
                        height=scale.get("height_m", max(2.6, est_w * 0.9)),
                        pillar_radius=max(0.22, est_w * 0.09),
                    )
                )

        # 5. Solid Boundary / Facade -> WallSlabProxy
        if "Solid Boundary / Facade" in eg and isinstance(eg["Solid Boundary / Facade"], dict):
            h = eg["Solid Boundary / Facade"]
            if "p1" in h and "p2" in h:
                u1, v1 = map(float, h["p1"])
                u2, v2 = map(float, h["p2"])
                p1 = camera.unproject_to_ground(u1, v1)
                p2 = camera.unproject_to_ground(u2, v2)
                seg = p2 - p1
                seg[1] = 0.0
                if np.linalg.norm(seg) > 0.5:
                    # Pick horizontal normal pointing toward image center (x=0)
                    cand = _normalize(np.array([-seg[2], 0.0, seg[0]]))
                    mid = 0.5 * (p1 + p2)
                    if np.dot(cand, -mid) < 0:
                        cand = -cand
                    proxies.append(
                        WallSlabProxy(
                            node_id=nid,
                            label=label,
                            source_prototype="Solid Boundary / Facade",
                            p1=p1,
                            p2=p2,
                            n_safe=cand,
                            height=scale.get("height_m", 6.0),
                        )
                    )

    # Synthesize a PortalFrameProxy for twin trees / separated landmarks if no explicit Aperture exists
    if not any(p.proxy_type == "portal" for p in proxies) and len(landmark_nodes) >= 2:
        tree_poles = [p for p in landmark_nodes.values() if "tree" in p.label.lower()]
        if len(tree_poles) >= 2:
            p_l, p_r = sorted(tree_poles[:2], key=lambda p: p.base_center[0])
            c_mid = 0.5 * (p_l.base_center + p_r.base_center)
            c_mid[1] = 0.0
            span_v = p_r.base_center - p_l.base_center
            span_v[1] = 0.0
            gap_w = float(np.clip(np.linalg.norm(span_v) - (p_l.radius + p_r.radius), 1.6, 8.0))
            b_span = _normalize(span_v, np.array([1.0, 0.0, 0.0]))
            n_pass = _normalize(np.cross(np.array([0.0, 1.0, 0.0]), b_span), np.array([0.0, 0.0, -1.0]))
            if n_pass[2] > 0:
                n_pass = -n_pass
            proxies.append(
                PortalFrameProxy(
                    node_id=f"{p_l.node_id}_{p_r.node_id}_gap",
                    label=f"gap({p_l.label},{p_r.label})",
                    source_prototype="Aperture / Gap",
                    portal_center=c_mid,
                    n_pass=n_pass,
                    b_span=b_span,
                    width=gap_w,
                    height=min(p_l.height, p_r.height) * 0.85,
                    pillar_radius=0.25,
                )
            )

    return WhiteBoxScene(
        scene_id=str(scene_id),
        image_path=img_path,
        camera=camera,
        depth_mode=depth_provider.mode,
        proxies=proxies,
        edges=g_scene.get("edges", []),
        raw_g_scene=g_scene,
    )


def _load_prelifted_antigravity_scene(
    scene_id: str,
    img_path: Path,
    g_scene: dict[str, Any],
) -> WhiteBoxScene:
    """Directly load pre-lifted 3D proxies & exact Three.js camera from output-antigravity g_scene.json."""
    meta = g_scene["image_meta"]
    camera = PinholeCamera.from_threejs_meta(meta)
    scene_up = _normalize(np.asarray(meta.get("up_vector", [0.0, 1.0, 0.0]), dtype=np.float64), np.array([0.0, 1.0, 0.0]))
    proxies: list[WhiteBoxProxy] = []

    for node in g_scene.get("nodes", []):
        nid = node["id"]
        label = node["label"]
        p3 = node.get("proxy_3d") or {}

        # Prefer Pillar over duplicate Cylinder when both exist on the same Landmark node
        if isinstance(p3.get("pillar"), dict):
            c = p3["pillar"]
            proxies.append(
                SlenderPoleProxy(
                    node_id=nid,
                    label=label,
                    source_prototype="Landmark",
                    base_center=np.asarray(c["origin"], dtype=np.float64),
                    radius=float(c.get("radius_min", 0.4)),
                    height=float(c.get("height", 3.0)),
                    axis=_normalize(np.asarray(c.get("axis", c.get("up", scene_up)), dtype=np.float64), scene_up),
                )
            )
        elif isinstance(p3.get("cylinder"), dict):
            c = p3["cylinder"]
            proxies.append(
                CylinderProxy(
                    node_id=nid,
                    label=label,
                    source_prototype="Isolated Volume",
                    base_center=np.asarray(c["origin"], dtype=np.float64),
                    radius=float(c.get("radius_min", 0.5)),
                    height=float(c.get("height", 2.0)),
                    axis=_normalize(np.asarray(c.get("up", c.get("axis", scene_up)), dtype=np.float64), scene_up),
                )
            )

        rbs = p3.get("ribbons") if isinstance(p3.get("ribbons"), list) else ([p3["ribbon"]] if isinstance(p3.get("ribbon"), dict) else [])
        for rb in rbs:
            pts_raw = rb.get("control_points_3d") or []
            if len(pts_raw) >= 2:
                pts_3d = np.asarray(pts_raw, dtype=np.float64)
                arc_s = _build_arc_length(pts_3d)
                if arc_s[-1] > 0.2:
                    subtype = str(rb.get("subtype", "corridor"))
                    proxies.append(
                        RoadRibbonProxy(
                            node_id=nid,
                            label=label,
                            source_prototype="Perimeter Edge" if subtype == "curb" else "Path / Corridor",
                            points_3d=pts_3d,
                            arc_s=arc_s,
                            half_width=0.45 if subtype == "curb" else 0.85,
                            subtype=subtype,
                            closed=bool(rb.get("closed", False)),
                            up=scene_up,
                        )
                    )

        if isinstance(p3.get("slab"), dict):
            s = p3["slab"]
            p1 = np.asarray(s["p1_3d"], dtype=np.float64)
            p2 = np.asarray(s["p2_3d"], dtype=np.float64)
            if float(np.linalg.norm(p2 - p1)) > 0.2:
                proxies.append(
                    WallSlabProxy(
                        node_id=nid,
                        label=label,
                        source_prototype="Solid Boundary / Facade",
                        p1=p1,
                        p2=p2,
                        n_safe=_normalize(np.asarray(s.get("n_safe", [0.0, 0.0, 1.0]), dtype=np.float64)),
                        height=float(s.get("height", 6.0)),
                        thickness=max(0.25, float(s.get("length_3d", 4.0)) * 0.02),
                        up=_normalize(np.asarray(s.get("up", scene_up), dtype=np.float64), scene_up),
                    )
                )

        pts_list = p3.get("portals") if isinstance(p3.get("portals"), list) else ([p3["portal"]] if isinstance(p3.get("portal"), dict) else [])
        for idx, pt in enumerate(pts_list):
            proxies.append(
                PortalFrameProxy(
                    node_id=nid if idx == 0 else f"{nid}_p{idx+1}",
                    label=label,
                    source_prototype="Aperture / Gap",
                    portal_center=np.asarray(pt["origin"], dtype=np.float64),
                    n_pass=_normalize(np.asarray(pt.get("n_pass", [0.0, 0.0, -1.0]), dtype=np.float64)),
                    b_span=_normalize(np.asarray(pt.get("b_span", [1.0, 0.0, 0.0]), dtype=np.float64)),
                    width=max(0.6, float(pt.get("width", 2.0))),
                    height=max(1.2, float(pt.get("height", 3.0))),
                    pillar_radius=max(0.15, float(pt.get("width", 2.0)) * 0.08),
                    up=_normalize(np.asarray(pt.get("up", scene_up), dtype=np.float64), scene_up),
                    origin_is_center=True,
                )
            )

    for rp in g_scene.get("relational_portals", []):
        pt = (rp.get("proxy_3d") or {}).get("portal")
        if isinstance(pt, dict):
            proxies.append(
                PortalFrameProxy(
                    node_id=str(rp.get("id", "G")),
                    label=str(rp.get("label", "relational_portal")),
                    source_prototype="Aperture / Gap",
                    portal_center=np.asarray(pt["origin"], dtype=np.float64),
                    n_pass=_normalize(np.asarray(pt.get("n_pass", [0.0, 0.0, -1.0]), dtype=np.float64)),
                    b_span=_normalize(np.asarray(pt.get("b_span", [1.0, 0.0, 0.0]), dtype=np.float64)),
                    width=max(0.6, float(pt.get("width", 2.0))),
                    height=max(1.2, float(pt.get("height", 3.0))),
                    pillar_radius=max(0.15, float(pt.get("width", 2.0)) * 0.08),
                    up=_normalize(np.asarray(pt.get("up", scene_up), dtype=np.float64), scene_up),
                    origin_is_center=True,
                )
            )

    return WhiteBoxScene(
        scene_id=scene_id,
        image_path=img_path,
        camera=camera,
        depth_mode=str(meta.get("depth_source", "antigravity_prelifted")),
        proxies=proxies,
        edges=g_scene.get("edges", []),
        raw_g_scene=g_scene,
    )


def list_available_scenes(surveyor_dir: Path | None = None) -> list[str]:
    base = surveyor_dir or SURVEYOR_DIR
    if not base.is_dir():
        return []
    return sorted([p.name for p in base.iterdir() if p.is_dir() and (p / "g_scene.json").is_file()])
