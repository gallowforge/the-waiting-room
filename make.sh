#!/usr/bin/env bash
# Rebuilds the paper from the raw records (or, without them, from the released rows): bash make.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
KIT=${KIT:-$PWD/paper-kit}
[ -x "$KIT/.venv/bin/python" ] || "$KIT/paper" setup
P=paper/the-waiting-room
[ -d raw/repos ] && python3 src/release.py
cp src/estimate.py $P/estimate.py
"$KIT/.venv/bin/python" -m pytest -q -p no:cacheprovider tests
"$KIT/.venv/bin/python" paper/build.py all $P --strict
mkdir -p public; cp -r "$KIT/out/the-waiting-room/." public/
