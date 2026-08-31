# Read-only fleet observation poller

`poll_fleet.py` reads each configured robot's HTTP detection/status endpoint and
appends timestamped samples to JSONL. It never opens SSH, a serial port, OpenCR,
or a motor API.

Copy `fleet_config.example.json` to a local ignored file and replace the example
host aliases with endpoints reachable on the trusted test network. Runtime
output intentionally records only car IDs, tag IDs, and neutral labels; it does
not repeat configured network addresses.

Run one sample:

```sh
python3 poll_fleet.py \
  --config fleet_config.local.json \
  --output fleet_observations.jsonl \
  --interval 0 \
  --stdout
```

The sanitized endpoints match `aruco_video_stream.py`'s `/status.json` route.
The video service binds to `127.0.0.1` by default; exposing it to a trusted LAN
must be an explicit deployment decision, with network access controls applied.
