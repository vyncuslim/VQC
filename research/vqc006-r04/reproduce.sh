#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
for d in ../vqc006-r01 ../vqc006-r02 ../vqc006-r03; do
    (cd "$d" && sha256sum -c SHA256SUMS && python -m unittest -v)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
for spec in coupled_mq:mq rs_trapdoor:rs hash_degree:hash mq_quantum:q; do
    script=${spec%:*}; name=${spec#*:}
    python "$script.py" > "$tmp/$name.json"
    cmp "$tmp/$name.json" "$name-raw.json"
    echo "$script: exact reproduction PASS"
done
python -m unittest -v
