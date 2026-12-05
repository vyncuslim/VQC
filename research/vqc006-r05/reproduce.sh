#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
for d in ../vqc006-r0[1-4]; do (cd "$d" && sha256sum -c SHA256SUMS && python -m unittest discover -v); done
for pair in 'matrix_tensor.py matrix-raw.json' 'hash_screen.py hash-raw.json' 'signature_stateless.py sig-raw.json' 'quantum_compare.py q-raw.json'; do
  set -- $pair
  t=$(mktemp)
  if ! python "$1" > "$t" || ! cmp "$2" "$t"; then rm -f "$t"; exit 1; fi
  rm -f "$t"
done
python -m unittest -v test_r05.py
