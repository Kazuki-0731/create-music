"""スタイル共通の描画ユーティリティ"""
from __future__ import annotations

import sys

import cv2
import numpy as np


def hex_to_bgr(h: str):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)


def polar(cx, cy, radii, rot: float = 0.0):
    n = len(radii)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False) - np.pi / 2 + rot
    pts = np.stack([cx + radii * np.cos(th), cy + radii * np.sin(th)], 1)
    return (pts * 16).astype(np.int32)  # shift=4 でサブピクセル描画


def load_font(font_path, size):
    from PIL import ImageFont
    candidates = [font_path] if font_path else [
        "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/meiryo.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "NotoSansCJK-Regular.ttc",
    ]
    for p in candidates:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    print("日本語フォントが見つかりません。--font で指定してください", file=sys.stderr)
    return ImageFont.load_default(size)


def make_title_layer(w, h, title, color_bgr, font_path, center: bool = False, spacing: float = 0.0):
    """タイトル文字レイヤー（黒背景・加算合成用）"""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    size = int(h * 0.045)
    font = load_font(font_path, size)
    b, g, r = color_bgr
    gap = size * spacing
    widths = [d.textlength(ch, font=font) for ch in title]
    tw = sum(widths) + gap * (len(title) - 1)
    x = (w - tw) / 2
    y = (h - size) / 2 - size * 0.15 if center else h * 0.86
    for ch, cw in zip(title, widths):
        d.text((x, y), ch, font=font, fill=(r, g, b))
        x += cw + gap
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def radial_gradient(W, H, inner_bgr, outer_bgr):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.2
    d = np.clip(d, 0, 1)[..., None] ** 1.2
    a, b = np.array(inner_bgr, np.float32), np.array(outer_bgr, np.float32)
    return (a * (1 - d) + b * d).astype(np.uint8)
