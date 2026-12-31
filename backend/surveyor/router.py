"""Surveyor HTTP routes: list and fetch pre-lifted 2D+3D Proxy stages."""
from __future__ import annotations

from typing import Any

from .stage_loader import STAGE_REGISTRY


def handle_get(path: str) -> tuple[int, dict[str, Any]] | None:
    if path in ("/surveyor/scenes", "/scenes"):
        scenes = []
        for sid in STAGE_REGISTRY.list_scenes():
            sc = STAGE_REGISTRY.get(sid, "auto")
            scenes.append(
                {
                    "scene_id": sid,
                    "depth_mode": sc.depth_mode,
                    "proxy_count": len(sc.proxies),
                    "scene_3d": sc.to_three_dict(),
                    "wireframes_2d": sc.wireframes_2d(),
                }
            )
        return 200, {"ok": True, "scenes": scenes}

    if path.startswith("/surveyor/scene/"):
        sid = path.removeprefix("/surveyor/scene/").strip("/")
        try:
            sc = STAGE_REGISTRY.get(sid, "auto")
            return 200, {
                "ok": True,
                "scene_id": sid,
                "depth_mode": sc.depth_mode,
                "proxy_count": len(sc.proxies),
                "scene_3d": sc.to_three_dict(),
                "wireframes_2d": sc.wireframes_2d(),
            }
        except FileNotFoundError as err:
            return 404, {"error": str(err)}

    return None
