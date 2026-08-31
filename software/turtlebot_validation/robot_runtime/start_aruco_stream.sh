#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec .venv/bin/python aruco_stream.py --config aruco_config.json
