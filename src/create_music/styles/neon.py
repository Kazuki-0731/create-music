"""neon スタイル: シアン単色、内側リング + 外側ギザギザ + 中央バー + パーティクル"""
from __future__ import annotations

import cv2
import numpy as np

from ..audio import circ_smooth, mirror
from .base import hex_to_bgr, make_title_layer, polar


class NeonStyle:
    default_bands = 72

    def __init__(self, W, H, fps, args):
        self.W, self.H, self.fps, self.args = W, H, fps, args
        self.col = hex_to_bgr(args.color)
        self.dim = tuple(int(c * 0.55) for c in self.col)
        self.U = min(W, H) / 1080
        rng = np.random.default_rng(7)
        self.NP = 0 if args.no_particles else 140
        self.p_ang = rng.uniform(0, 2 * np.pi, self.NP)
        self.p_dist = rng.uniform(0, 1, self.NP)
        self.p_spd = rng.uniform(0.6, 1.6, self.NP)
        self.p_size = rng.uniform(1.0, 2.6, self.NP)
        self.title = make_title_layer(W, H, args.title, self.col, args.font) if args.title else None
        self.bg = np.zeros((H, W, 3), np.uint8)

    def draw(self, f, v, b, rms):
        W, H, U, col, dim = self.W, self.H, self.U, self.col, self.dim
        cx, cy = W / 2, H / 2
        pulse = 1 + 0.05 * b
        R_in, A_in, R_out, A_out, N = 250 * U, 90 * U, 360 * U, 70 * U, 720
        fg = np.zeros((H, W, 3), np.uint8)

        vo = mirror(circ_smooth(v, 0.6), N)
        cv2.polylines(fg, [polar(cx, cy, R_out * pulse + A_out * vo ** 1.3, rot=f / self.fps * 0.08)],
                      True, dim, max(1, int(2 * U)), cv2.LINE_AA, shift=4)

        vi = mirror(circ_smooth(v, 2.5), N)
        outer = polar(cx, cy, R_in * pulse + A_in * vi ** 1.6)
        inner = polar(cx, cy, np.full(N, R_in * pulse - 10 * U))[::-1]
        cv2.fillPoly(fg, [outer, inner], col, cv2.LINE_AA, shift=4)

        nb = 64
        idx = np.abs(np.linspace(-1, 1, nb))
        bv = np.interp(idx * (len(v) - 1), np.arange(len(v)), v)
        for x, a in zip(np.linspace(W * 0.08, W * 0.92, nb), bv):
            hh = (4 + 38 * a ** 1.8) * U
            cv2.line(fg, (int(x), int(cy - hh)), (int(x), int(cy + hh)),
                     col if a > 0.45 else dim, max(2, int(4 * U)), cv2.LINE_AA)

        if self.NP:
            self.p_dist[:] = (self.p_dist + self.p_spd * (0.0015 + 0.006 * rms)) % 1.0
            pr = R_out + self.p_dist * (max(W, H) * 0.6)
            px, py = cx + pr * np.cos(self.p_ang), cy + pr * np.sin(self.p_ang)
            alpha = np.sin(self.p_dist * np.pi) * (0.35 + 0.65 * min(1.0, rms))
            for x, y, s_, a in zip(px, py, self.p_size, alpha):
                cv2.circle(fg, (int(x * 16), int(y * 16)), int(s_ * U * 16),
                           tuple(int(c * a) for c in col), -1, cv2.LINE_AA, shift=4)

        if self.title is not None:
            fg = cv2.add(fg, self.title)
        return fg, 0.9
