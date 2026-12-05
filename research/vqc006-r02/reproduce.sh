#!/bin/sh
# All workloads synthetic; standard reference keys are temporary and not archived.
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
(cd ../vqc006-r01 && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
for pair in 'math_boundary math' 'code_kem code' 'hash_screen hash' 'signature_reference sig' 'signature_anchor anchor' 'quantum_oracle q'; do
    set -- $pair
    python3 "$1.py" > "$tmp/$2.json"
    cmp "$2-raw.json" "$tmp/$2.json"
    printf '%s: byte-identical outcome JSON\n' "$1"
done
python3 -m unittest -v test_r02.py
