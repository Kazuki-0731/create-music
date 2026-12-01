#!/usr/bin/env bash
# tracks/<slug>/config.yml を見て 1 曲ぶんレンダリングする
#   usage: scripts/render.sh tracks/my-song-05 [--preview 10]
set -euo pipefail

TRACK_DIR="${1:?usage: $0 tracks/<slug> [extra flags]}"
shift || true

CONFIG="$TRACK_DIR/config.yml"
SOURCE="$TRACK_DIR/source.wav"
OUT_DIR="$TRACK_DIR/out"
mkdir -p "$OUT_DIR"

# config.yml から値を抜く（PyYAML がある前提。なければ sed などでも可）
python - <<PY "$CONFIG" "$SOURCE" "$OUT_DIR/final.mp4" "$@"
import sys, subprocess, yaml, pathlib
cfg_path, src, out, *extra = sys.argv[1:]
cfg = yaml.safe_load(pathlib.Path(cfg_path).read_text()) or {}
cmd = ["python", "-m", "create_music", src, "-o", out]
for k, v in cfg.items():
    cmd.extend([f"--{k.replace('_','-')}", str(v)])
cmd.extend(extra)
print("+", " ".join(cmd))
subprocess.run(cmd, check=True)
PY
