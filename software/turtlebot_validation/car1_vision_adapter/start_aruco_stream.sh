#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python3 aruco_stream_v4l2.py
