"""rainbow スタイル: 虹色の放射状バー + 内側の揺れる多重リング + 残像 + 中央タイトル"""
from __future__ import annotations

import cv2
import numpy as np

from ..audio import circ_smooth, mirror
from .base import make_title_layer, polar, radial_gradient


class RainbowStyle:
    default_bands = 120

    def __init__(self, W, H, fps, args):
        self.W, self.H, self.fps, self.args = W, H, fps, args
        self.U = min(W, H) / 1080
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ang = np.arctan2(xx - W / 2, -(yy - H / 2))
        self.hue_base = (ang / (2 * np.pi) * 180) % 180
        self.sat = np.full((H, W), 235, np.uint8)
        self.val = np.full((H, W), 255, np.uint8)
        self.prev = np.zeros((H, W), np.uint8)
        self.title = (make_title_layer(W, H, args.title, (255, 255, 255), args.font,
                                       center=True, spacing=0.12) if args.title else None)
        self.bg = radial_gradient(W, H, (40, 34, 30), (8, 8, 10))

    def hue_layer(self, f):
        off = f / self.fps * self.args.hue_speed
        h = ((self.hue_base + off) % 180).astype(np.uint8)
        return cv2.cvtColor(cv2.merge([h, self.sat, self.val]), cv2.COLOR_HSV2BGR)

    def draw(self, f, v, b, rms):
        W, H, U = self.W, self.H, self.U
        cx, cy = W / 2, H / 2
        pulse = 1 + 0.04 * b
        R = 255 * U * pulse
        mask = np.zeros((H, W), np.uint8)

        NB = 240
        vb = mirror(circ_smooth(v, 0.8), NB)
        th = np.linspace(0, 2 * np.pi, NB, endpoint=False) - np.pi / 2
        r0 = R + 8 * U
        r1 = r0 + 6 * U + 230 * U * vb ** 2.6
        c, s = np.cos(th), np.sin(th)
        segs = np.stack([np.stack([cx + r0 * c, cy + r0 * s], 1),
                         np.stack([cx + r1 * c, cy + r1 * s], 1)], 1)
        cv2.polylines(mask, list((segs * 16).astype(np.int32)), False, 255,
                      max(2, int(3 * U)), cv2.LINE_AA, shift=4)

        N = 720
        for k, (inten, sm, amp, rot) in enumerate([(255, 1.2, 26, 0.0), (190, 2.0, 20, 0.35),
                                                   (130, 3.0, 16, -0.6)]):
            vr = mirror(circ_smooth(v, sm), N)
            wob = 4 * U * np.sin(np.linspace(0, 2 * np.pi * 7, N, endpoint=False) + f / self.fps * (1.5 + k))
            rr = R - (6 + 16 * k) * U + amp * U * vr * 1.4 + wob
            cv2.polylines(mask, [polar(cx, cy, rr, rot=rot * vr.mean())], True, inten,
                          max(1, int(2 * U)), cv2.LINE_AA, shift=4)

        trail = self.args.trail
        if trail > 0:
            mask = cv2.max(mask, cv2.convertScaleAbs(self.prev, alpha=trail))
        self.prev = mask

        fg = cv2.multiply(self.hue_layer(f), cv2.merge([mask, mask, mask]), scale=1 / 255)
        if self.title is not None:
            fg = cv2.add(fg, self.title)
        return fg, 1.2
