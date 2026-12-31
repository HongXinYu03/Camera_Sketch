"""Central cached loader for Surveyor 2D+3D Proxy stages (output-antigravity/{1..5}/g_scene.json)."""
from __future__ import annotations

from ..navigator.scene_builder import (
    WhiteBoxScene,
    build_scene_from_surveyor,
    list_available_scenes,
)


class StageRegistry:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], WhiteBoxScene] = {}

    def list_scenes(self) -> list[str]:
        return list_available_scenes()

    def get(self, scene_id: str, depth_mode: str = "auto") -> WhiteBoxScene:
        key = (str(scene_id), depth_mode)
        if key not in self._cache:
            self._cache[key] = build_scene_from_surveyor(str(scene_id), depth_mode=depth_mode)
        return self._cache[key]

    def invalidate(self, scene_id: str) -> None:
        for k in [k for k in self._cache if k[0] == str(scene_id)]:
            del self._cache[k]


STAGE_REGISTRY = StageRegistry()
