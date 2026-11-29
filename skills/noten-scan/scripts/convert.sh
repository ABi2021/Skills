#!/usr/bin/env bash
# Sheet music (PDF / photos) -> ABC + MusicXML + preview PNG.
# Usage: convert.sh --title "Name" --out OUTDIR input1.pdf|jpg|png [input2 ...]
# Pages are processed in the order given; PDFs are split into pages.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CACHE="${NOTEN_SCAN_CACHE:-$HOME/.cache/noten-scan}"
TITLE="Untitled"; OUT=""; INPUTS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --title) TITLE="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    *) INPUTS+=("$1"); shift;;
  esac
done
[ -n "$OUT" ] && [ ${#INPUTS[@]} -gt 0 ] || { echo "usage: convert.sh --title NAME --out DIR files..." >&2; exit 2; }
bash "$HERE/setup.sh"
mkdir -p "$OUT/pages"
SAFE="$(echo "$TITLE" | tr -c 'A-Za-z0-9äöüÄÖÜß_-' '_' | sed 's/_*$//')"

# 1) collect page images
n=0
for f in "${INPUTS[@]}"; do
  case "${f,,}" in
    *.pdf)
      tmp="$(mktemp -d)"
      # embedded scans: extract at native resolution if there is exactly one image per page
      pages=$(pdfinfo "$f" | awk '/^Pages:/{print $2}')
      imgs=$(pdfimages -list "$f" | awk 'NR>2 && $3=="image"' | wc -l)
      if [ "$imgs" = "$pages" ]; then pdfimages -j "$f" "$tmp/p"; else pdftoppm -r 300 -jpeg "$f" "$tmp/p"; fi
      for img in $(ls "$tmp"/p* | sort -V); do
        n=$((n+1)); ext="${img##*.}"; [ "$ext" = "ppm" ] && { "$CACHE/venv/bin/python" -c "from PIL import Image;import sys;Image.open(sys.argv[1]).save(sys.argv[2])" "$img" "$img.jpg"; img="$img.jpg"; ext=jpg; }
        cp "$img" "$OUT/pages/page-$(printf %02d $n).$ext"
      done
      rm -rf "$tmp";;
    *.jpg|*.jpeg|*.png)
      n=$((n+1)); ext="${f##*.}"; cp "$f" "$OUT/pages/page-$(printf %02d $n).${ext,,}";;
    *) echo "skipping unsupported file: $f" >&2;;
  esac
done
echo "pages: $n"

# 2) recognize each page with homr
XMLS=()
for img in $(ls "$OUT"/pages/page-*.* | grep -vE '_teaser|musicxml' | sort -V); do
  start=$(date +%s)
  ( cd "$OUT/pages" && "$CACHE/venv/bin/homr" --no-title "$(basename "$img")" > "${img%.*}.log" 2>&1 ) \
    || { echo "homr failed on $img, see ${img%.*}.log" >&2; tail -5 "${img%.*}.log" >&2; exit 1; }
  echo "$(basename "$img"): $(( $(date +%s) - start ))s, $(grep -o 'Found [0-9]* staffs' "${img%.*}.log" | head -1)"
  XMLS+=("${img%.*}.musicxml")
done

# 3) merge + convert
"$CACHE/venv/bin/python" -I "$HERE/mx2abc.py" --title="$TITLE" --abc="$OUT/$SAFE.abc" --musicxml="$OUT/$SAFE.musicxml" "${XMLS[@]}"

echo "ABC:      $OUT/$SAFE.abc"
echo "MusicXML: $OUT/$SAFE.musicxml"

# 4) optional: render preview with abcjs in headless Chromium (also validates the ABC)
ABCJS="$CACHE/abcjs/node_modules/abcjs/dist/abcjs-basic-min.js"
if [ -f "$ABCJS" ] && command -v node >/dev/null && \
   NODE_PATH="$(npm root -g 2>/dev/null)" node "$HERE/render_abc.js" "$OUT/$SAFE.abc" "$ABCJS" "$OUT/$SAFE.png" 2>/dev/null; then
  echo "Preview:  $OUT/$SAFE.png"
else
  echo "Preview:  skipped (needs node, playwright/chromium and abcjs)"
fi
