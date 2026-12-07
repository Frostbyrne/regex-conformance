#!/bin/sh
# Self-test harness: CPython re (system python3) and the mrab `regex` module (pinned) in a local venv.
set -eu
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || nice -n 19 python3 -m venv .venv
nice -n 19 .venv/bin/pip install -q 'regex==2026.12.2'
python3 -c 'import sys; assert sys.version_info[:2] == (3, 14), sys.version'
echo '{"op":"info"}' | python3 -I harness.py re
echo '{"op":"info"}' | .venv/bin/python -I harness.py regex
