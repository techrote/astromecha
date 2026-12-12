#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
exec python3 tools/physical/run_lab.py --engine 4.7.2-stable "$@" -- res://scenes/laboratories/physical/spacecraft_lab.tscn
