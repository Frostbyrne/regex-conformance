#!/bin/sh
# Builds the rust-go-py harnesses with pinned versions (see impls.json "pinned"):
#   Rust regex 1.13.2 / fancy-regex 0.21.0 (regex-automata 0.4.19, regex-syntax 0.8.12; Cargo.lock, --locked)
#   Go regexp from the system Go toolchain (expected go1.26.5; GOTOOLCHAIN=local, no module deps)
#   CPython re from system python3 (expected 3.14.6) and mrab regex==2026.12.6 in a local venv.
# Single core, nice 19. Intermediate Go build cache is deleted afterwards.
set -eu
cd "$(dirname "$0")"
H=$(pwd)

python3 -c 'import sys; assert sys.version_info[:3] == (3, 14, 6), sys.version' \
  || echo "WARNING: python3 is not 3.14.6; update impls.json pinned/unicode_version" >&2
[ -x .venv/bin/python ] || nice -n 19 python3 -m venv .venv
nice -n 19 .venv/bin/pip install -q 'regex==2026.12.6'

(cd rust && CARGO_BUILD_JOBS=1 nice -n 19 cargo build --release --locked -j1)

go version | grep -q 'go1\.26\.5' || echo "WARNING: go is not 1.26.5; update impls.json" >&2
(cd go && GOTOOLCHAIN=local GOFLAGS=-trimpath GOMAXPROCS=1 GOCACHE="$H/go/.gocache" \
   nice -n 19 go build -p 1 -o rx_go . && rm -rf "$H/go/.gocache")

for a in "rust/target/release/rx_harness regex" "rust/target/release/rx_harness fancy" "go/rx_go go" \
         "python3 -I py_harness.py re" ".venv/bin/python -I py_harness.py regex 18.0.0" \
         ".venv/bin/python -I py_harness.py regex-fullcase 18.0.0"; do
  echo '{"op":"info"}' | $a
done
