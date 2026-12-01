"""YouTube 向け再エンコードのプリセット。

使い方:
  python -m create_music.compress input.mp4 -o out.mp4 --preset youtube-1080p

プリセット:
  youtube-1080p   : 1080p, 8 Mbps, YouTube 推奨ビットレート
  youtube-4k      : 2160p, 45 Mbps
  compact-720p    : 720p, 3 Mbps（サイズ優先）
"""
from __future__ import annotations

import argparse
import subprocess
import sys


PRESETS = {
    "youtube-1080p": {"size": "1920x1080", "vb": "8M", "maxrate": "10M", "bufsize": "16M", "fps": 30},
    "youtube-4k":    {"size": "3840x2160", "vb": "45M", "maxrate": "60M", "bufsize": "90M", "fps": 30},
    "compact-720p":  {"size": "1280x720",  "vb": "3M",  "maxrate": "4M",  "bufsize": "8M",  "fps": 30},
}


def compress(input_path: str, output_path: str, preset: str) -> None:
    if preset not in PRESETS:
        sys.exit(f"不明なプリセット: {preset}（{', '.join(PRESETS)}）")
    p = PRESETS[preset]
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", f"scale={p['size'].replace('x', ':')}:flags=lanczos",
        "-r", str(p["fps"]),
        "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-level", "4.2",
        "-b:v", p["vb"], "-maxrate", p["maxrate"], "-bufsize", p["bufsize"],
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "384k", "-ar", "48000",
        "-movflags", "+faststart",
        output_path,
    ]
    subprocess.run(cmd, check=True)
    print(f"完了: {output_path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="YouTube 向け再エンコード")
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--preset", default="youtube-1080p", choices=PRESETS.keys())
    args = ap.parse_args()
    compress(args.input, args.output, args.preset)


if __name__ == "__main__":
    main()
