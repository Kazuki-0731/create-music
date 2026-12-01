"""描画ループ + ffmpeg への生フレームパイプ"""
from __future__ import annotations

import subprocess
import sys

import cv2
import numpy as np

from .audio import SR, analyze, envelope, load_audio


def _load_bg(path: str, W: int, H: int, dim: float):
    img = cv2.imread(path)
    if img is None:
        sys.exit(f"背景画像を読めません: {path}")
    s = max(W / img.shape[1], H / img.shape[0])
    img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    y0, x0 = (img.shape[0] - H) // 2, (img.shape[1] - W) // 2
    return (img[y0:y0 + H, x0:x0 + W] * dim).astype(np.uint8)


def render(args, style) -> None:
    W, H, fps = style.W, style.H, style.fps

    print("音源を読み込み中...", file=sys.stderr)
    audio = load_audio(args.input)
    if args.preview:
        audio = audio[: int(args.preview * SR)]

    print("スペクトラム解析中...", file=sys.stderr)
    spec, bass, rms = analyze(audio, fps, args.bands or type(style).default_bands)
    spec = envelope(spec, attack=0.7, decay=0.18)
    bass = envelope(bass, attack=0.8, decay=0.12)
    n_frames = len(spec)

    bg = _load_bg(args.bg, W, H, args.bg_dim) if args.bg else style.bg

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-i", args.input, *(["-t", str(args.preview)] if args.preview else []),
         "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", args.output],
        stdin=subprocess.PIPE)

    gs = (W // 4, H // 4)
    for f in range(n_frames):
        fg, glow_gain = style.draw(f, spec[f], float(bass[f]), float(rms[f]))
        if args.glow > 0:
            small = cv2.GaussianBlur(cv2.resize(fg, gs, interpolation=cv2.INTER_AREA), (0, 0), 6)
            glow = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
            fg = cv2.addWeighted(fg, 1.0, glow, glow_gain * args.glow, 0)
        ff.stdin.write(cv2.add(bg, fg).tobytes())
        if f % (fps * 5) == 0:
            print(f"\r描画中 {f / n_frames * 100:5.1f}%", end="", file=sys.stderr)

    ff.stdin.close()
    ff.wait()
    print(f"\r完了: {args.output}            ", file=sys.stderr)
