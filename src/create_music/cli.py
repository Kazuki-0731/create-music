"""コマンドラインエントリポイント"""
from __future__ import annotations

import argparse

from .render import render
from .styles import STYLES


def main():
    ap = argparse.ArgumentParser(description="円形オーディオスペクトラム動画ジェネレーター")
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default="spectrum.mp4")
    ap.add_argument("--style", choices=STYLES.keys(), default="neon", help="neon / rainbow")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--color", default="#7ff6ff", help="[neon] メインカラー")
    ap.add_argument("--hue-speed", type=float, default=8.0, help="[rainbow] 色の回転速度（0 で固定）")
    ap.add_argument("--trail", type=float, default=0.55, help="[rainbow] 残像の強さ 0..0.9")
    ap.add_argument("--bg", help="背景画像（任意）")
    ap.add_argument("--bg-dim", type=float, default=0.45, help="背景の明るさ 0..1")
    ap.add_argument("--title", help="曲名テキスト（日本語可）")
    ap.add_argument("--font", help="タイトル用フォントファイル(.ttf/.ttc/.otf)")
    ap.add_argument("--glow", type=float, default=1.0, help="発光の強さ 0..2")
    ap.add_argument("--bands", type=int, help="周波数バンド数（省略時はスタイル既定）")
    ap.add_argument("--no-particles", action="store_true", help="[neon] パーティクルを消す")
    ap.add_argument("--preview", type=float, help="先頭 N 秒だけ書き出す")
    ap.add_argument("--crf", type=int, default=18)
    args = ap.parse_args()

    W, H = map(int, args.size.lower().split("x"))
    Style = STYLES[args.style]
    style = Style(W, H, args.fps, args)
    render(args, style)


if __name__ == "__main__":
    main()
