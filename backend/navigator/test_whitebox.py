"""Unit and integration tests for navigator_optimize."""
from __future__ import annotations

import unittest
import numpy as np

from .camera import PinholeCamera, VLMObjectDepthPrior, enforce_occlusion_order
from .optimizer import JointTrajectoryOptimizer, auto_segment_stroke
from .primitives import (
    FollowPrimitive,
    OrbitPrimitive,
    SpiralPrimitive,
    TransitionPrimitive,
    WeavePrimitive,
)
from .run_demo import run_eiffel_disambiguation_demo, run_les_lanternes_demo
from .scene_builder import (
    CylinderProxy,
    PortalFrameProxy,
    RoadRibbonProxy,
    WallSlabProxy,
    build_scene_from_surveyor,
)


class TestNavigatorOptimize(unittest.TestCase):
    def test_camera_project_unproject_roundtrip(self) -> None:
        cam = PinholeCamera(width=1024, height=682)
        p3 = cam.unproject(0.32, 0.74, 9.5)
        uv, d = cam.project(p3)
        self.assertAlmostEqual(float(uv[0]), 0.32, places=4)
        self.assertAlmostEqual(float(uv[1]), 0.74, places=4)
        self.assertAlmostEqual(float(d), 9.5, places=4)

    def test_occlusion_order_projection(self) -> None:
        depths = {"O1": 10.0, "O2": 6.0, "O3": 5.0}
        edges = [
            {"source": "O1", "target": "O2", "relation": "Occlusion"},
            {"source": "O2", "target": "O3", "relation": "Occlusion"},
        ]
        enforce_occlusion_order(depths, edges, margin=1.0)
        self.assertGreaterEqual(depths["O2"], depths["O1"] + 1.0)
        self.assertGreaterEqual(depths["O3"], depths["O2"] + 1.0)

    def test_vlm_depth_prior_respects_occlusion(self) -> None:
        scene = build_scene_from_surveyor("1", depth_mode="ground")
        fake_vlm = {
            "objects": {
                "O8": {"depth_m": 6.0, "radius_m": 1.1, "height_m": 1.8},
                "O5": {"depth_m": 14.0, "radius_m": 0.35, "height_m": 4.5},
            }
        }
        prior = VLMObjectDepthPrior(scene.camera, scene.raw_g_scene, fake_vlm)
        self.assertEqual(prior.mode, "vlm")
        self.assertAlmostEqual(prior.object_scale("O5")["height_m"], 4.5, places=3)

    def test_whitebox_analytic_sdfs(self) -> None:
        cyl = CylinderProxy("O1", "cart", "Isolated Volume", np.array([0.0, 0.0, -8.0]), radius=1.0, height=2.0)
        self.assertLess(float(cyl.sdf(np.array([[0.0, 1.0, -8.0]]))[0]), 0.0)  # inside
        self.assertAlmostEqual(float(cyl.sdf(np.array([[1.0, 1.0, -8.0]]))[0]), 0.0, places=5)  # surface
        self.assertAlmostEqual(float(cyl.sdf(np.array([[2.0, 1.0, -8.0]]))[0]), 1.0, places=5)  # outside

        portal = PortalFrameProxy(
            "P1", "arch", "Aperture / Gap",
            portal_center=np.array([0.0, 0.0, -10.0]),
            n_pass=np.array([0.0, 0.0, -1.0]),
            b_span=np.array([1.0, 0.0, 0.0]),
            width=3.0, height=3.0, pillar_radius=0.3,
        )
        # Center of opening must be clearly positive (free space)
        self.assertGreater(float(portal.sdf(np.array([[0.0, 1.5, -10.0]]))[0]), 1.0)
        # Inside left pillar must be negative
        self.assertLess(float(portal.sdf(np.array([[-1.8, 1.5, -10.0]]))[0]), 0.0)

        wall = WallSlabProxy(
            "W1", "facade", "Solid Boundary / Facade",
            p1=np.array([-4.0, 0.0, -5.0]), p2=np.array([-4.0, 0.0, -15.0]),
            n_safe=np.array([1.0, 0.0, 0.0]), height=6.0,
        )
        self.assertGreater(float(wall.sdf(np.array([[-2.0, 1.5, -10.0]]))[0]), 1.5)
        self.assertLess(float(wall.sdf(np.array([[-4.15, 1.5, -10.0]]))[0]), 0.0)

    def test_primitives_dimensions_and_bounds(self) -> None:
        cyl = CylinderProxy("O1", "cart", "Isolated Volume", np.array([0.0, 0.0, -8.0]), radius=1.0, height=2.0)
        orb = OrbitPrimitive(cyl)
        self.assertEqual(orb.dim, 4)
        spi = SpiralPrimitive(cyl)
        self.assertEqual(spi.dim, 6)

        pts = np.array([[0.0, 0.0, -5.0], [0.0, 0.0, -10.0], [2.0, 0.0, -15.0]])
        arc = np.array([0.0, 5.0, 5.0 + np.hypot(2.0, 5.0)])
        rib = RoadRibbonProxy("R1", "road", "Path / Corridor", pts, arc)
        fol = FollowPrimitive(rib)
        self.assertEqual(fol.dim, 4)

        portal = PortalFrameProxy(
            "P1", "arch", "Aperture / Gap",
            np.array([0.0, 0.0, -10.0]), np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0]),
            width=3.0, height=3.0,
        )
        wea = WeavePrimitive(portal)
        self.assertEqual(wea.dim, 6)
        lb, ub = wea.bounds()
        self.assertLessEqual(ub[3], 0.5 * portal.width - wea.delta_safe + 1e-6)

        tr = TransitionPrimitive(np.array([-1.0, 1.5, -6.0]), np.array([1.0, 1.5, -10.0]))
        self.assertEqual(tr.dim, 3)

    def test_les_lanternes_demo_and_preserve(self) -> None:
        rep = run_les_lanternes_demo("ground")
        self.assertGreaterEqual(rep["r1_min_clearance_m"], 0.1)
        self.assertLess(rep["r2_max_unedited_drift"], 0.02)

    def test_eiffel_disambiguation(self) -> None:
        rep = run_eiffel_disambiguation_demo("ground")
        self.assertGreaterEqual(rep["min_clearance_m"], 0.05)


if __name__ == "__main__":
    unittest.main()
