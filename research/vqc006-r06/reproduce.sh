#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
for d in ../vqc006-r0[1-5]; do (cd "$d" && sha256sum -c SHA256SUMS && python -m unittest discover -v); done
for pair in 'math_screen.py math-raw.json' 'hash_crosscheck.py hash-raw.json' 'quadratic_screen.py quadratic-raw.json' 'trapdoor_control.py trapdoor-raw.json' 'few_time.py sig-raw.json' 'quantum_subset.py q-raw.json'; do
  set -- $pair
  t=$(mktemp)
  if ! python "$1" > "$t" || ! cmp "$2" "$t"; then rm -f "$t"; exit 1; fi
  rm -f "$t"
  echo "$1: byte-identical"
done
python -m unittest -v test_r06.py
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT HUP INT TERM
gcc -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -fno-omit-frame-pointer hash_ref.c hash_smoke.c -lcrypto -o "$b/smoke"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$b/smoke"
