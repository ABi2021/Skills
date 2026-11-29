#!/usr/bin/env bash
# Idempotent setup: homr (OMR engine, CPU) + models + abcjs for preview rendering.
set -euo pipefail
CACHE="${NOTEN_SCAN_CACHE:-$HOME/.cache/noten-scan}"
HOMR_VERSION="0.7.1"
mkdir -p "$CACHE"
if [ ! -x "$CACHE/venv/bin/homr" ]; then
  echo "installing homr $HOMR_VERSION ..." >&2
  python3 -m venv "$CACHE/venv"
  "$CACHE/venv/bin/pip" install -q "homr[cpu]==$HOMR_VERSION" >&2
fi
if [ ! -f "$CACHE/.models-ok" ]; then
  echo "downloading recognition models (~140 MB, once) ..." >&2
  "$CACHE/venv/bin/homr" --init > "$CACHE/init.log" 2>&1 || { tail -5 "$CACHE/init.log" >&2; exit 1; }
  touch "$CACHE/.models-ok"
fi
# abcjs is only needed for the optional preview image
if [ ! -f "$CACHE/abcjs/node_modules/abcjs/dist/abcjs-basic-min.js" ] && command -v npm >/dev/null; then
  mkdir -p "$CACHE/abcjs"
  (cd "$CACHE/abcjs" && npm init -y >/dev/null && npm install -s abcjs@6.4.4 >&2) \
    || echo "abcjs not installed - preview image will be skipped" >&2
fi
