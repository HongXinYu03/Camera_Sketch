"""Pinhole camera model (Three.js-native Y-up, -Z forward) and 3-tier DepthProvider."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np


@dataclass
class PinholeCamera:
    """Right-handed Y-up pinhole camera matching Three.js convention.

    Camera sits at (0, cam_height, 0), pitched down by `pitch_deg` (>= 0),
    looking toward -Z. Ground plane is Y = 0.
    Normalized image coords: u in [0, 1] (left->right), v in [0, 1] (top->bottom).
    """

    width: int = 1024
    height: int = 682
    fov_y_deg: float = 46.0
    cam_height: float = 1.8
    pitch_deg: float = 8.0

    def __post_init__(self) -> None:
        self.fy = 0.5 * self.height / math.tan(math.radians(self.fov_y_deg) * 0.5)
        self.fx = self.fy
        self.cx = 0.5 * self.width
        self.cy = 0.5 * self.height
        self.pos = np.array([0.0, self.cam_height, 0.0], dtype=np.float64)
        # Camera-to-world rotation: pitch down around +X by -pitch_deg
        rad = math.radians(-self.pitch_deg)
        c, s = math.cos(rad), math.sin(rad)
        self.R_c2w = np.array(
            [
                [1.0, 0.0, 0.0],
                [0.0, c, -s],
                [0.0, s, c],
            ],
            dtype=np.float64,
        )
        self.R_w2c = self.R_c2w.T

    @classmethod
    def from_threejs_meta(cls, image_meta: dict[str, Any]) -> "PinholeCamera":
        """Build exact camera-space pinhole matching output-antigravity (pos=[0,0,0], R=I)."""
        w = int(image_meta.get("width", 1024))
        h = int(image_meta.get("height", 682))
        cam_cfg = image_meta.get("camera_threejs") or {}
        fov = float(cam_cfg.get("fov_y_deg", 48.0))
        cam = cls(width=w, height=h, fov_y_deg=fov, cam_height=0.0, pitch_deg=0.0)
        cam.pos = np.array(cam_cfg.get("position", [0.0, 0.0, 0.0]), dtype=np.float64)
        cam.R_c2w = np.eye(3, dtype=np.float64)
        cam.R_w2c = np.eye(3, dtype=np.float64)
        K = image_meta.get("camera_K")
        if isinstance(K, list) and len(K) == 3:
            cam.fx = float(K[0][0])
            cam.fy = float(K[1][1])
            cam.cx = float(K[0][2])
            cam.cy = float(K[1][2])
        return cam

    def ray_world(self, u: float, v: float) -> np.ndarray:
        """Unit ray direction in world coordinates for normalized (u, v)."""
        px = u * self.width
        py = v * self.height
        ray_cam = np.array(
            [(px - self.cx) / self.fx, (self.cy - py) / self.fy, -1.0],
            dtype=np.float64,
        )
        ray_cam /= np.linalg.norm(ray_cam)
        return self.R_c2w @ ray_cam

    def unproject(self, u: float, v: float, depth: float) -> np.ndarray:
        """Unproject normalized (u, v) at camera-axis depth (> 0) to 3D world point."""
        px = u * self.width
        py = v * self.height
        p_cam = np.array(
            [
                ((px - self.cx) / self.fx) * depth,
                ((self.cy - py) / self.fy) * depth,
                -depth,
            ],
            dtype=np.float64,
        )
        return self.pos + self.R_c2w @ p_cam

    def unproject_to_ground(self, u: float, v: float, min_depth: float = 2.5, max_depth: float = 45.0) -> np.ndarray:
        """Intersect camera ray with ground plane Y = 0; clamp to [min_depth, max_depth]."""
        if abs(self.pos[1]) < 1e-4:
            # Camera-space mode (output-antigravity): estimate mid-scene depth ~18m
            return self.unproject(u, v, 18.0)
        d_vec = self.ray_world(u, v)
        if d_vec[1] < -1e-4:
            t = -self.pos[1] / d_vec[1]
            p = self.pos + t * d_vec
            depth = float(-(self.R_w2c @ (p - self.pos))[2])
            depth = max(min_depth, min(max_depth, depth))
            pt = self.unproject(u, v, depth)
            pt[1] = 0.0
            return pt
        pt = self.unproject(u, v, max_depth)
        pt[1] = 0.0
        return pt

    def project(self, pts_3d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Project (N, 3) or (3,) world points -> (uv [N, 2] in [0,1], depth [N] > 0)."""
        arr = np.asarray(pts_3d, dtype=np.float64)
        single = arr.ndim == 1
        if single:
            arr = arr[None, :]
        p_cam = (arr - self.pos[None, :]) @ self.R_w2c.T
        depth = -p_cam[:, 2]
        safe_d = np.where(np.abs(depth) < 1e-4, 1e-4, depth)
        px = self.fx * (p_cam[:, 0] / safe_d) + self.cx
        py = self.cy - self.fy * (p_cam[:, 1] / safe_d)
        uv = np.stack([px / self.width, py / self.height], axis=-1)
        if single:
            return uv[0], float(depth[0])
        return uv, depth

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "aspect": round(self.width / max(1, self.height), 4),
            "fov_y_deg": self.fov_y_deg,
            "cam_height": self.cam_height,
            "pitch_deg": self.pitch_deg,
            "pos": self.pos.tolist(),
        }


class DepthProvider(Protocol):
    """3-tier pluggable depth prior interface."""

    mode: str

    def object_depth(self, node_id: str, u: float, v: float) -> float: ...
    def object_scale(self, node_id: str) -> dict[str, float]: ...
    def point_depth(self, u: float, v: float) -> float: ...


class GroundPlaneCalibratedDepth:
    """Tier 2: Instant zero-API perspective ground-plane + Occlusion topology depth."""

    mode = "ground"

    def __init__(self, camera: PinholeCamera, g_scene: dict[str, Any]) -> None:
        self.camera = camera
        self._node_depths: dict[str, float] = {}
        self._calibrate(g_scene)

    def _calibrate(self, g_scene: dict[str, Any]) -> None:
        for node in g_scene.get("nodes", []):
            nid = node["id"]
            u, v = _node_ground_uv(node)
            p_g = self.camera.unproject_to_ground(u, v)
            _, d = self.camera.project(p_g)
            self._node_depths[nid] = float(np.clip(d, 3.0, 38.0))
        enforce_occlusion_order(self._node_depths, g_scene.get("edges", []))

    def object_depth(self, node_id: str, u: float, v: float) -> float:
        if node_id in self._node_depths:
            return self._node_depths[node_id]
        return self.point_depth(u, v)

    def object_scale(self, node_id: str) -> dict[str, float]:
        return {}

    def point_depth(self, u: float, v: float) -> float:
        p_g = self.camera.unproject_to_ground(u, v)
        _, d = self.camera.project(p_g)
        return float(np.clip(d, 2.5, 42.0))


class VLMObjectDepthPrior:
    """Tier 1: VLM object-level depth & physical scale prior + occlusion sanity check."""

    mode = "vlm"

    def __init__(
        self,
        camera: PinholeCamera,
        g_scene: dict[str, Any],
        vlm_prior: dict[str, Any],
    ) -> None:
        self.camera = camera
        self.fallback = GroundPlaneCalibratedDepth(camera, g_scene)
        self._node_depths: dict[str, float] = {}
        self._node_scales: dict[str, dict[str, float]] = {}

        objects = vlm_prior.get("objects", vlm_prior)
        for node in g_scene.get("nodes", []):
            nid = node["id"]
            u, v = _node_ground_uv(node)
            fb_d = self.fallback.object_depth(nid, u, v)
            entry = objects.get(nid, {}) if isinstance(objects, dict) else {}
            raw_d = entry.get("depth_m")
            if isinstance(raw_d, (int, float)) and 1.5 <= float(raw_d) <= 80.0:
                # Blend gently with perspective prior to prevent extreme outliers
                self._node_depths[nid] = float(0.75 * float(raw_d) + 0.25 * fb_d)
            else:
                self._node_depths[nid] = fb_d
            scale: dict[str, float] = {}
            for key in ("radius_m", "height_m", "gap_width_m"):
                val = entry.get(key)
                if isinstance(val, (int, float)) and float(val) > 0.05:
                    scale[key] = float(val)
            if scale:
                self._node_scales[nid] = scale

        enforce_occlusion_order(self._node_depths, g_scene.get("edges", []))

    def object_depth(self, node_id: str, u: float, v: float) -> float:
        if node_id in self._node_depths:
            return self._node_depths[node_id]
        return self.fallback.point_depth(u, v)

    def object_scale(self, node_id: str) -> dict[str, float]:
        return self._node_scales.get(node_id, {})

    def point_depth(self, u: float, v: float) -> float:
        return self.fallback.point_depth(u, v)


class NumpyDepthMap:
    """Tier 3: Drop-in dense monocular depth map (.npy) from Depth Anything V2 / UniDepth."""

    mode = "npy"

    def __init__(self, camera: PinholeCamera, npy_path: Path, g_scene: dict[str, Any]) -> None:
        self.camera = camera
        raw = np.load(str(npy_path)).astype(np.float64)
        if raw.ndim == 3:
            raw = raw[..., 0]
        # Normalize positive metric or relative depth into [2.5, 35.0] if unitless
        if np.nanmax(raw) <= 1.05:
            raw = 2.5 + 32.5 * np.clip(raw, 0.0, 1.0)
        self.depth_map = np.clip(np.nan_to_num(raw, nan=12.0), 1.5, 60.0)
        self._node_depths: dict[str, float] = {}
        for node in g_scene.get("nodes", []):
            u, v = _node_ground_uv(node)
            self._node_depths[node["id"]] = self.point_depth(u, v)
        enforce_occlusion_order(self._node_depths, g_scene.get("edges", []))

    def object_depth(self, node_id: str, u: float, v: float) -> float:
        return self._node_depths.get(node_id, self.point_depth(u, v))

    def object_scale(self, node_id: str) -> dict[str, float]:
        return {}

    def point_depth(self, u: float, v: float) -> float:
        h, w = self.depth_map.shape
        x = int(np.clip(round(u * (w - 1)), 0, w - 1))
        y = int(np.clip(round(v * (h - 1)), 0, h - 1))
        return float(self.depth_map[y, x])


def _node_ground_uv(node: dict[str, Any]) -> tuple[float, float]:
    eg = node.get("extracted_geometry") or {}
    for proto in ("Isolated Volume", "Landmark"):
        h = eg.get(proto)
        if isinstance(h, dict) and "base_pt" in h:
            return float(h["base_pt"][0]), float(h["base_pt"][1])
    if isinstance(eg.get("Solid Boundary / Facade"), dict):
        h = eg["Solid Boundary / Facade"]
        if "p1" in h and "p2" in h:
            return 0.5 * (h["p1"][0] + h["p2"][0]), 0.5 * (h["p1"][1] + h["p2"][1])
    if isinstance(eg.get("Aperture / Gap"), dict):
        h = eg["Aperture / Gap"]
        if "portal_center" in h:
            return float(h["portal_center"][0]), float(h["portal_center"][1])
    box = node.get("prompt_box", [0.4, 0.4, 0.6, 0.8])
    return 0.5 * (float(box[0]) + float(box[2])), float(box[3])


def enforce_occlusion_order(
    node_depths: dict[str, float],
    edges: list[dict[str, Any]],
    margin: float = 0.8,
) -> None:
    """Project object depths onto Occlusion DAG constraints: z(front) + margin <= z(back)."""
    occ_edges = [
        (e["source"], e["target"])
        for e in edges
        if str(e.get("relation", "")).lower() == "occlusion"
        and e.get("source") in node_depths
        and e.get("target") in node_depths
    ]
    for _ in range(max(1, len(occ_edges) * 2)):
        changed = False
        for front_id, back_id in occ_edges:
            if node_depths[back_id] < node_depths[front_id] + margin:
                node_depths[back_id] = node_depths[front_id] + margin
                changed = True
        if not changed:
            break


def camera_for_scene(g_scene: dict[str, Any], width: int, height: int) -> PinholeCamera:
    """Create a regime-appropriate pinhole camera from Surveyor's viewpoint_regime."""
    regime = str(g_scene.get("viewpoint_regime", "eye_level")).lower()
    if "elevated" in regime or "isometric" in regime:
        return PinholeCamera(width=width, height=height, fov_y_deg=45.0, cam_height=5.0, pitch_deg=18.0)
    if "top" in regime or "bird" in regime:
        return PinholeCamera(width=width, height=height, fov_y_deg=50.0, cam_height=14.0, pitch_deg=55.0)
    return PinholeCamera(width=width, height=height, fov_y_deg=46.0, cam_height=1.7, pitch_deg=7.5)


def load_depth_provider(
    scene_id: str,
    camera: PinholeCamera,
    g_scene: dict[str, Any],
    mode: str = "auto",
    cache_dir: Path | None = None,
) -> DepthProvider:
    """Load the best available DepthProvider according to mode (auto|vlm|ground|npy)."""
    cdir = cache_dir or (Path(__file__).resolve().parent / "cache")
    npy_path = cdir / f"{scene_id}_depth.npy"
    vlm_path = cdir / f"{scene_id}_vlm_depth.json"

    if mode == "npy" and npy_path.is_file():
        return NumpyDepthMap(camera, npy_path, g_scene)
    if mode in ("vlm", "auto") and vlm_path.is_file():
        data = json.loads(vlm_path.read_text(encoding="utf-8"))
        return VLMObjectDepthPrior(camera, g_scene, data)
    if mode == "auto" and npy_path.is_file():
        return NumpyDepthMap(camera, npy_path, g_scene)
    return GroundPlaneCalibratedDepth(camera, g_scene)
