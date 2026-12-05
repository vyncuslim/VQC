#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
(cd ../vqc006-r01 && sha256sum -c SHA256SUMS)
(cd ../vqc006-r02 && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python bias_projection.py > "$tmp/math.json"
cmp "$tmp/math.json" math-raw.json
printf '%s\n' 'Math JSON byte-for-byte identical.'
python integral_column.py > "$tmp/integral.json"
cmp "$tmp/integral.json" integral-raw.json
printf '%s\n' 'Integral JSON byte-for-byte identical.'
python -m unittest -v test_r03.py
