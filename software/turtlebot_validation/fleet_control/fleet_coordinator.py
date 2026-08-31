#!/usr/bin/env python3
"""Experimental coordinator for a three-TurtleBot observation/reveal prototype.

The default mode is plan-only. ``--execute`` also requires ``--confirm-safe``.
This coordinator scans with one robot while the others are stationary, then
turns at most one unseen target at a time to reveal its rear marker. It does not
perform path following, autonomous docking, or six-robot orchestration.

Site-specific SSH aliases, remote paths, and hardware settings are loaded from a
local JSON file. Keep that file out of version control; start from the sanitized
example in ``configs/coordinator.example.json``.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import subprocess
from typing import Any


CONFIG_PURPOSE = "experimental_three_turtlebot_observation_coordinator"


def load_config(path: Path) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    if config.get("purpose") != CONFIG_PURPOSE:
        raise ValueError(f"configuration purpose must be {CONFIG_PURPOSE!r}")
    cars = config.get("cars")
    if not isinstance(cars, dict) or not cars:
        raise ValueError("configuration must contain a non-empty 'cars' object")
    scanner_id = int(config.get("scanner_car_id", 3))
    if str(scanner_id) not in cars:
        raise ValueError("scanner_car_id is not present in cars")
    for key, car in cars.items():
        if not isinstance(car, dict):
            raise ValueError(f"cars[{key!r}] must be an object")
        for field in ("ssh_target", "working_directory", "python", "backend"):
            if not car.get(field):
                raise ValueError(f"cars[{key!r}] is missing {field!r}")
        if car["backend"] not in ("dxl", "rosserial"):
            raise ValueError(f"cars[{key!r}] has an unsupported backend")
    return config


def car_for(config: dict[str, Any], car_id: int) -> dict[str, Any]:
    try:
        return config["cars"][str(car_id)]
    except KeyError as exc:
        raise ValueError(f"car {car_id} is not configured") from exc


def ssh_command(car: dict[str, Any], remote: str, identity_file: Path | None) -> list[str]:
    command = [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=12",
        "-o",
        "StrictHostKeyChecking=yes",
    ]
    if identity_file is not None:
        command.extend(("-i", str(identity_file)))
    command.extend((str(car["ssh_target"]), remote))
    return command


def run_remote(
    config: dict[str, Any],
    car_id: int,
    remote: str,
    execute: bool,
    identity_file: Path | None,
) -> str:
    car = car_for(config, car_id)
    print("REMOTE", car_id, remote, flush=True)
    if not execute:
        return ""
    return subprocess.run(
        ssh_command(car, remote, identity_file),
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    ).stdout


def motor_arguments(car: dict[str, Any]) -> list[str]:
    args = ["--backend", str(car["backend"])]
    if car.get("motor_device"):
        args.extend(("--device", str(car["motor_device"])))
    if car.get("baudrate") is not None:
        args.extend(("--baudrate", str(int(car["baudrate"]))))
    return args


def remote_python_command(car: dict[str, Any], script: str, arguments: list[str]) -> str:
    invocation = shlex.join([str(car["python"]), script, *arguments])
    return f"cd {shlex.quote(str(car['working_directory']))} && {invocation}"


def scan_car(
    config: dict[str, Any], car_id: int, execute: bool, identity_file: Path | None
) -> dict[str, Any]:
    car = car_for(config, car_id)
    scan_path = str(config.get("remote_scan_path", "/tmp/fleet_scan.json"))
    arguments = [
        *motor_arguments(car),
        "--camera",
        str(car["camera"]),
        "--config",
        str(car["vision_config"]),
        "--output",
        scan_path,
        "--confirm-safe",
    ]
    scan_options = config.get("scan_options", {})
    for key in ("directions", "step_degrees", "photos_per_stop"):
        if key in scan_options:
            arguments.extend((f"--{key.replace('_', '-')}", str(scan_options[key])))
    remote = remote_python_command(car, "scan_agent.py", arguments)
    run_remote(config, car_id, remote, execute, identity_file)
    if not execute:
        return {"records": []}
    raw = run_remote(
        config,
        car_id,
        shlex.join(["cat", "--", scan_path]),
        True,
        identity_file,
    )
    return json.loads(raw)


def bounded_turns(degrees: float, maximum_degrees: float = 90.0) -> list[float]:
    """Split a requested turn into commands accepted by ``turn_agent.py``."""
    if maximum_degrees <= 0:
        raise ValueError("maximum_degrees must be positive")
    remaining = float(degrees)
    turns: list[float] = []
    while abs(remaining) > 1e-9:
        turn = max(-maximum_degrees, min(maximum_degrees, remaining))
        turns.append(turn)
        remaining -= turn
    return turns


def turn_target(
    config: dict[str, Any],
    car_id: int,
    degrees: float,
    execute: bool,
    identity_file: Path | None,
) -> None:
    car = car_for(config, car_id)
    arguments = [
        *motor_arguments(car),
        "--degrees",
        f"{degrees:.1f}",
        "--confirm-safe",
    ]
    remote = remote_python_command(car, "turn_agent.py", arguments)
    run_remote(config, car_id, remote, execute, identity_file)


def observed_ids(scan: dict[str, Any]) -> set[int]:
    return {
        int(item["id"])
        for record in scan.get("records", [])
        for item in record.get("detections", [])
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Experimental observation/reveal coordinator; not autonomous docking"
    )
    parser.add_argument("--fleet-config", type=Path, required=True)
    parser.add_argument("--identity-file", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm-safe", action="store_true")
    parser.add_argument("--report", type=Path, default=Path("fleet_observation_report.json"))
    args = parser.parse_args()
    if args.execute and not args.confirm_safe:
        raise SystemExit("REFUSED: --execute requires --confirm-safe")

    config = load_config(args.fleet_config)
    scanner_id = int(config.get("scanner_car_id", 3))
    target_ids = [int(value) for value in config.get("target_car_ids", [1, 2])]
    reveal_step = float(config.get("reveal_step_degrees", 90.0))
    max_reveal_steps = int(config.get("max_reveal_steps", 3))
    if not 0 < reveal_step <= 90:
        raise ValueError("reveal_step_degrees must be in (0, 90]")
    if not 1 <= max_reveal_steps <= 3:
        raise ValueError("max_reveal_steps must be in [1, 3]")

    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "execute" if args.execute else "plan",
        "status": "experimental_observation_reveal_only",
        "validated_autonomous_docking": False,
        "steps": [],
    }
    scan = scan_car(config, scanner_id, args.execute, args.identity_file)
    seen = observed_ids(scan)
    report["steps"].append(
        {
            "action": "initial_scan",
            "scanner_car_id": scanner_id,
            "seen_ids": sorted(seen),
            "scan": scan if args.execute else "planned",
        }
    )

    for target_id in target_ids:
        if target_id in seen:
            continue
        accumulated = 0.0
        for _ in range(max_reveal_steps):
            turn_target(config, target_id, reveal_step, args.execute, args.identity_file)
            accumulated += reveal_step
            report["steps"].append(
                {"action": "target_reveal", "car_id": target_id, "degrees": reveal_step}
            )
            scan = scan_car(config, scanner_id, args.execute, args.identity_file)
            found = target_id in observed_ids(scan)
            report["steps"].append(
                {
                    "action": "rescan",
                    "scanner_car_id": scanner_id,
                    "target_id": target_id,
                    "found": found,
                    "scan": scan if args.execute else "planned",
                }
            )
            if found:
                break

        for restore_turn in bounded_turns(-accumulated):
            turn_target(config, target_id, restore_turn, args.execute, args.identity_file)
            report["steps"].append(
                {"action": "target_restore", "car_id": target_id, "degrees": restore_turn}
            )

    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
