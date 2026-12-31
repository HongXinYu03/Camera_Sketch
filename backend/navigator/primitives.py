"""Upgraded 4 + 1 low-dimensional camera motion primitives (Doc 14 Sec. 4).

- Orbit (4D):      {r, theta0, theta1, h0}
- Spiral (6D):     {r0, r1, theta0, dtheta, h0, h1}
- Follow (4D):     {s0, s1, d, h}
- Weave (6D):      {l_in, l_out, delta_in, delta_mid, delta_out, h} (3-pt quadratic Bezier)
- Transition (3D): {qx, qy, qz} free interior control point Q_mid (cubic B-Spline / Bezier)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .scene_builder import (
    CylinderProxy,
    PortalFrameProxy,
    RoadRibbonProxy,
    SlenderPoleProxy,
    WhiteBoxProxy,
    _orthonormal_basis_from_axis,
)


DELTA_SAFE_DEFAULT = 0.35


class MotionPrimitive:
    kind: str
    dim: int
    proxy: WhiteBoxProxy | None

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        raise NotImplementedError

    def default_init(self) -> np.ndarray:
        raise NotImplementedError

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        return np.zeros(1, dtype=np.float64)

    def endpoint_g2(self, theta: np.ndarray, at_end: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (position, unit_tangent T, geometric_curvature_vector kappa) at u=0 or u=1."""
        eps = 1e-3
        if at_end:
            u = np.array([1.0 - 2 * eps, 1.0 - eps, 1.0])
            pts = self.evaluate(u, theta)
            p = pts[2]
            d1 = (pts[2] - pts[1]) / eps
            d2 = (pts[2] - 2.0 * pts[1] + pts[0]) / (eps * eps)
        else:
            u = np.array([0.0, eps, 2 * eps])
            pts = self.evaluate(u, theta)
            p = pts[0]
            d1 = (pts[1] - pts[0]) / eps
            d2 = (pts[2] - 2.0 * pts[1] + pts[0]) / (eps * eps)
        speed = float(np.linalg.norm(d1))
        if speed < 1e-6:
            return p, np.array([0.0, 0.0, -1.0]), np.zeros(3)
        T = d1 / speed
        # Curvature vector kappa = (d2 - (d2 . T) T) / speed^2
        kappa = (d2 - np.dot(d2, T) * T) / (speed * speed)
        return p, T, kappa


@dataclass
class OrbitPrimitive(MotionPrimitive):
    """4D circular level orbit: Theta = {r, theta0, theta1, h0}."""

    proxy: CylinderProxy | SlenderPoleProxy
    delta_safe: float = DELTA_SAFE_DEFAULT
    clockwise_hint: int = 1  # +1 CCW, -1 CW
    turns_hint: float | None = None
    radius_hint: float | None = None
    kind: str = "Orbit"
    dim: int = 4

    def __post_init__(self) -> None:
        self.e1, self.e2 = _orthonormal_basis_from_axis(self.proxy.axis)
        r_min = self.proxy.radius + self.delta_safe
        default_r = max(r_min + 0.8, self.proxy.radius * 1.8)
        self.r_prior = max(r_min + 0.05, float(self.radius_hint)) if self.radius_hint is not None else default_r
        self.h_prior = max(0.8, min(self.proxy.height * 0.65, 3.2))

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        r, th0, th1, h0 = float(theta[0]), float(theta[1]), float(theta[2]), float(theta[3])
        ang = th0 + (th1 - th0) * u_bar
        return (
            self.proxy.base_center[None, :]
            + r * np.cos(ang)[:, None] * self.e1[None, :]
            + r * np.sin(ang)[:, None] * self.e2[None, :]
            + h0 * self.proxy.axis[None, :]
        )

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        r_min = self.proxy.radius + self.delta_safe
        r_max = max(r_min + 8.0, r_min * 4.0, self.r_prior * 2.0)
        max_turns = max(3.0, float(self.turns_hint or 1.0) + 1.5)
        th_lim = 2.0 * math.pi * max_turns
        lb = np.array([r_min, -2.0 * math.pi, -th_lim, 0.4], dtype=np.float64)
        ub = np.array([r_max, 2.0 * math.pi, th_lim, max(self.proxy.height + 3.0, 6.0)], dtype=np.float64)
        return lb, ub

    def default_init(self) -> np.ndarray:
        span = (
            self.clockwise_hint * 2.0 * math.pi * float(self.turns_hint)
            if self.turns_hint is not None
            else self.clockwise_hint * math.pi * 1.1
        )
        return np.array([self.r_prior, -0.5 * span, 0.5 * span, self.h_prior], dtype=np.float64)

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        r, th0, th1, h0 = theta
        res = [
            (3.5 if self.radius_hint is not None else 0.25) * (r - self.r_prior),
            0.15 * (h0 - self.h_prior),
        ]
        if self.turns_hint is not None:
            target_span = self.clockwise_hint * 2.0 * math.pi * float(self.turns_hint)
            res.append(16.0 * (((th1 - th0) - target_span) / (2.0 * math.pi)))
        return np.array(res, dtype=np.float64)


@dataclass
class SpiralPrimitive(MotionPrimitive):
    """6D ascending/descending spiral: Theta = {r0, r1, theta0, dtheta, h0, h1}."""

    proxy: SlenderPoleProxy | CylinderProxy
    delta_safe: float = DELTA_SAFE_DEFAULT
    turns_hint: float = 1.25
    sigma_hint: int = 1  # +1 CCW, -1 CW
    radius_hint: float | None = None
    rise_hint: float | None = None
    kind: str = "Spiral"
    dim: int = 6

    def __post_init__(self) -> None:
        self.e1, self.e2 = _orthonormal_basis_from_axis(self.proxy.axis)
        r_min = self.proxy.radius + self.delta_safe
        default_r = max(r_min + 0.9, self.proxy.radius * 2.2)
        self.r_prior = max(r_min + 0.05, float(self.radius_hint)) if self.radius_hint is not None else default_r
        self.h0_init = max(0.7, self.proxy.height * 0.2)
        self.rise_target = (
            max(0.3, float(self.rise_hint))
            if self.rise_hint is not None
            else max(1.2, self.proxy.height * 0.75)
        )

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        r0, r1, th0, dth, h0, h1 = [float(x) for x in theta]
        r_u = r0 + (r1 - r0) * u_bar
        ang = th0 + dth * u_bar
        h_u = h0 + (h1 - h0) * u_bar
        return (
            self.proxy.base_center[None, :]
            + (r_u * np.cos(ang))[:, None] * self.e1[None, :]
            + (r_u * np.sin(ang))[:, None] * self.e2[None, :]
            + h_u[:, None] * self.proxy.axis[None, :]
        )

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        r_min = self.proxy.radius + self.delta_safe
        r_max = max(r_min + 8.0, r_min * 5.0, self.r_prior * 2.0)
        h_max = max(self.proxy.height + 3.0, 8.0, self.h0_init + self.rise_target * 2.0)
        max_turns = max(4.5, float(self.turns_hint) + 1.5)
        if self.sigma_hint >= 0:
            dth_lo, dth_hi = math.pi * 0.8, 2.0 * math.pi * max_turns
        else:
            dth_lo, dth_hi = -2.0 * math.pi * max_turns, -math.pi * 0.8
        lb = np.array([r_min, r_min, -2.0 * math.pi, dth_lo, 0.4, 0.6], dtype=np.float64)
        ub = np.array([r_max, r_max, 2.0 * math.pi, dth_hi, h_max, h_max], dtype=np.float64)
        return lb, ub

    def default_init(self) -> np.ndarray:
        dth = self.sigma_hint * 2.0 * math.pi * self.turns_hint
        h0 = self.h0_init
        h1 = h0 + self.rise_target
        return np.array([self.r_prior, self.r_prior * 0.92, 0.0, dth, h0, h1], dtype=np.float64)

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        r0, r1, _, dth, h0, h1 = theta
        target_dth = self.sigma_hint * 2.0 * math.pi * self.turns_hint
        r_w = 3.5 if self.radius_hint is not None else 0.2
        res = [
            r_w * (r0 - self.r_prior),
            r_w * (r1 - self.r_prior),
            0.15 * (r1 - r0),
            16.0 * ((dth - target_dth) / (2.0 * math.pi)),
        ]
        if self.rise_hint is not None:
            res.append(2.5 * ((h1 - h0) - self.rise_target))
        return np.array(res, dtype=np.float64)


@dataclass
class FollowPrimitive(MotionPrimitive):
    """4D fixed-offset follow along curve Gamma(s): Theta = {s0, s1, d, h}."""

    proxy: RoadRibbonProxy
    d_prior: float = 0.0
    h_prior: float = 1.4
    s0_init: float | None = None
    s1_init: float | None = None
    d_explicit: bool = False
    kind: str = "Follow"
    dim: int = 4

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        s0, s1, d, h = [float(x) for x in theta]
        s_u = s0 + (s1 - s0) * u_bar
        pts, _, normals = self.proxy.sample_frame(s_u)
        return pts + d * normals + h * self.proxy.up[None, :]

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        L = self.proxy.total_length()
        d_lim = max(4.0, abs(self.d_prior) * 1.8)
        lb = np.array([0.0, 0.0, -d_lim, 0.4], dtype=np.float64)
        ub = np.array([L, L, d_lim, 6.0], dtype=np.float64)
        return lb, ub

    def default_init(self) -> np.ndarray:
        L = self.proxy.total_length()
        s0 = float(np.clip(self.s0_init, 0.02 * L, 0.98 * L)) if self.s0_init is not None else 0.1 * L
        s1 = float(np.clip(self.s1_init, 0.02 * L, 0.98 * L)) if self.s1_init is not None else 0.9 * L
        if abs(s1 - s0) < 0.04 * L:
            s1 = float(np.clip(s0 + 0.12 * L, 0.02 * L, 0.98 * L))
        return np.array([s0, s1, self.d_prior, self.h_prior], dtype=np.float64)

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        _, _, d, h = theta
        dw = 2.8 if self.d_explicit else 0.25
        return np.array([dw * (d - self.d_prior), 0.15 * (h - self.h_prior)], dtype=np.float64)


@dataclass
class WeavePrimitive(MotionPrimitive):
    """6D 3-control-point quadratic Bezier weave through a portal frame.

    Theta = {l_in, l_out, delta_in, delta_mid, delta_out, h}
    Guarantees |delta_mid| <= w_p/2 - delta_safe and 0 < h <= H_p - delta_safe.
    """

    proxy: PortalFrameProxy
    delta_safe: float = DELTA_SAFE_DEFAULT
    kind: str = "Weave"
    dim: int = 6

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        l_in, l_out, d_in, d_mid, d_out, h = [float(x) for x in theta]
        up = self.proxy.up
        base_c = self.proxy.portal_center - (0.5 * self.proxy.height * up if self.proxy.origin_is_center else 0.0)
        p_in = base_c - l_in * self.proxy.n_pass + d_in * self.proxy.b_span + h * up
        p_mid = base_c + d_mid * self.proxy.b_span + h * up
        p_out = base_c + l_out * self.proxy.n_pass + d_out * self.proxy.b_span + h * up
        w0 = (1.0 - u_bar) ** 2
        w1 = 2.0 * (1.0 - u_bar) * u_bar
        w2 = u_bar ** 2
        return w0[:, None] * p_in[None, :] + w1[:, None] * p_mid[None, :] + w2[:, None] * p_out[None, :]

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        half_clear = max(0.05, 0.5 * self.proxy.width - self.delta_safe)
        h_max = max(0.8, self.proxy.height - self.delta_safe)
        lb = np.array([0.8, 0.8, -5.0, -half_clear, -5.0, 0.45], dtype=np.float64)
        ub = np.array([10.0, 10.0, 5.0, half_clear, 5.0, h_max], dtype=np.float64)
        return lb, ub

    def default_init(self) -> np.ndarray:
        h_mid = min(1.5, max(0.6, 0.5 * self.proxy.height))
        return np.array([2.5, 2.5, 0.0, 0.0, 0.0, h_mid], dtype=np.float64)

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        _, _, _, d_mid, _, _ = theta
        return np.array([0.4 * d_mid], dtype=np.float64)


@dataclass
class TransitionPrimitive(MotionPrimitive):
    """3D free interior control point Q_mid for C2/G2 cubic spline transition J_{k,k+1}.

    Endpoints (p_start, t_start) and (p_end, t_end) are dynamically supplied from adjacent segments
    during joint evaluation so the transition always stays watertight with 3 free obstacle-avoidance DOFs.
    """

    p_start_init: np.ndarray
    p_end_init: np.ndarray
    proxy: WhiteBoxProxy | None = None
    kind: str = "Transition"
    dim: int = 3

    def evaluate_with_anchors(
        self,
        u_bar: np.ndarray,
        theta: np.ndarray,
        p0: np.ndarray,
        t0: np.ndarray,
        p3: np.ndarray,
        t3: np.ndarray,
    ) -> np.ndarray:
        """Quartic Bezier with tangent-aligned handles + free midpoint Q_mid (3 DOF)."""
        q_mid = np.asarray(theta, dtype=np.float64)
        chord = float(np.linalg.norm(p3 - p0))
        handle_len = max(0.3, 0.28 * chord)
        p1 = p0 + handle_len * t0
        p2 = p3 - handle_len * t3
        # 5-point Bezier (P0, P1, Q_mid, P2, P3): strictly matches endpoints & unit tangents while Q_mid steers freely!
        om = 1.0 - u_bar
        b0 = om ** 4
        b1 = 4.0 * (om ** 3) * u_bar
        b2 = 6.0 * (om ** 2) * (u_bar ** 2)
        b3 = 4.0 * om * (u_bar ** 3)
        b4 = u_bar ** 4
        return (
            b0[:, None] * p0[None, :]
            + b1[:, None] * p1[None, :]
            + b2[:, None] * q_mid[None, :]
            + b3[:, None] * p2[None, :]
            + b4[:, None] * p3[None, :]
        )

    def evaluate(self, u_bar: np.ndarray, theta: np.ndarray) -> np.ndarray:
        t = self.p_end_init - self.p_start_init
        n = float(np.linalg.norm(t))
        t_unit = t / n if n > 1e-6 else np.array([0.0, 0.0, -1.0])
        return self.evaluate_with_anchors(u_bar, theta, self.p_start_init, t_unit, self.p_end_init, t_unit)

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        mid = 0.5 * (self.p_start_init + self.p_end_init)
        lb = np.array([mid[0] - 15.0, mid[1] - 12.0, mid[2] - 18.0], dtype=np.float64)
        ub = np.array([mid[0] + 15.0, mid[1] + 12.0, mid[2] + 18.0], dtype=np.float64)
        return lb, ub

    def default_init(self) -> np.ndarray:
        return 0.5 * (self.p_start_init + self.p_end_init)

    def prior_residuals(self, theta: np.ndarray) -> np.ndarray:
        mid = 0.5 * (self.p_start_init + self.p_end_init)
        return 0.08 * (theta - mid)
