# Three-TurtleBot validation prototype

This folder preserves the reusable perception, low-speed control, scanning,
relative-geometry, and observation/reveal code from the three-TurtleBot
validation work.

## Validation boundary

The code is an **experimental prototype**, not a validated autonomous docking
system. The fleet coordinator only performs a conservative observation/reveal
sequence: one designated scanner rotates while the other vehicles remain still,
then at most one target vehicle turns at a time to expose its rear marker. It
does not execute planned paths, close the loop on localisation error, perform
physical docking, or control six robots.

Hardware-dependent modules require supervised, low-speed testing on the exact
robot firmware and camera configuration. Time-based turns and drives are
testbed-specific and can drift because of wheel slip, floor conditions, battery
state, and robot-to-robot differences.

## Contents

- `capture_tag_observations.py`: ArUco detection and per-frame relative measurements.
- `aruco_video_stream.py`: optional HTTP MJPEG/status service; binds to localhost by default.
- `scan_agent.py`: bounded staged scan with JSON checkpoints and a required motion confirmation.
- `analyze_relative_map.py`: converts a stationary-scanner scan into approximate target poses.
- `fleet_geometry.py`: pure planar geometry, slot assignment, and waypoint prototypes.
- `dxl_motors.py`, `rosserial_motors.py`: hardware-specific base adapters with stop/watchdog behavior.
- `turn_agent.py`, `move_agent.py`, `dxl_teleop.py`: supervised low-speed motion tools.
- `fleet_coordinator.py`: plan-first experimental observation/reveal coordinator.
- `fleet_readonly/`: HTTP-only observation polling with no SSH, serial, or motor access.
- `configs/`: sanitized examples only; no site IP addresses, usernames, keys, or calibrated production values.
- `examples/scan.example.json`: synthetic input that documents the scan schema.
- `tests/`: offline standard-library tests for geometry and coordinator safety helpers.

No recorded observations, scan frames, plan outputs, LAN addresses, account
names, SSH keys, or workstation paths are included.

## Dependencies

Pure geometry and coordinator planning use the Python standard library. Vision
requires NumPy and an OpenCV build with the ArUco module. Robot deployments may
also require `picamera2`, `dynamixel-sdk`, or the project-specific
`raw10_camera.py` adapter, depending on the selected hardware.

The camera intrinsics in `configs/camera.example.json` are placeholders. Replace
them with an independent calibration for each camera and measure the physical
marker-to-body transform before treating pose output as robot pose.

## Site-local setup

1. Copy `configs/coordinator.example.json` to
   `configs/coordinator.local.json` and keep the local file uncommitted.
2. Define the example `ssh_target` names as aliases in the operator's SSH
   configuration. Put hostnames, usernames, ports, and identity-file choices in
   that private SSH configuration rather than in this repository.
3. Deploy a calibrated camera JSON file and these agent scripts to each robot;
   update the local coordinator config with the corresponding remote relative
   paths and hardware settings.
4. Confirm an unobstructed test area, a working physical emergency stop, correct
   wheel direction, and a successful zero-speed command on each robot.

Generate a plan without opening SSH connections or motor devices:

```sh
python3 fleet_coordinator.py \
  --fleet-config configs/coordinator.example.json \
  --report fleet_observation_report.json
```

Physical execution is intentionally gated by both `--execute` and
`--confirm-safe`. Do not use it without adapting the local configuration and
repeating supervised per-robot checks.

## Offline checks

From this directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m compileall -q .
```

To exercise the synthetic map input without hardware:

```sh
python3 analyze_relative_map.py examples/scan.example.json --output /tmp/fleet_map.example.json
```
