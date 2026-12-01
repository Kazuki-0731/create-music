#!/usr/bin/env bash
# tracks/* を全部まとめてレンダリング
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
for t in "$DIR"/tracks/*/; do
  [ -f "$t/config.yml" ] || continue
  "$DIR/scripts/render.sh" "$t" "$@"
done
