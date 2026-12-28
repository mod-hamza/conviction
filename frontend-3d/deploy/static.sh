#!/usr/bin/env bash
# Collects the finished build into a folder of plain files for nginx. Run `npm run build` first.
#   bash deploy/static.sh <new folder>
set -euo pipefail
OUT="${1:?Give the folder to create}"
if [ -e "$OUT" ]; then echo "$OUT already exists" >&2; exit 1; fi
mkdir -p "$OUT/_next"
OUT="$(cd "$OUT" && pwd)"
cd "$(dirname "$0")/.."
APP=.next-vic/server/app
cp -r public/. "$OUT/"
cp -r .next-vic/static "$OUT/_next/static"
for page in index video lab proof; do cp "$APP/$page.html" "$APP/$page.rsc" "$OUT/"; done
cp "$APP/_not-found.html" "$OUT/404.html"
cp "$APP/icon.svg.body" "$OUT/icon.svg"
