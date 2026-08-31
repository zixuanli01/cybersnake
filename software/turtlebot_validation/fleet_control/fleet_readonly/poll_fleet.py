#!/usr/bin/env python3
"""Poll ArUco detection endpoints from three TurtleBots without controlling them.

This is intentionally read-only. It never opens an SSH connection, serial port,
or motor API; it only issues HTTP GET requests to configured status endpoints.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def get_json(url: str, timeout_s: float) -> dict[str, Any]:
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("detections_url must use http or https")
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=timeout_s) as response:  # noqa: S310 - configured local-LAN URLs only
        return json.loads(response.read().decode("utf-8"))


def sample(config: dict[str, Any], timeout_s: float) -> dict[str, Any]:
    cars: list[dict[str, Any]] = []
    for car in config["cars"]:
        item: dict[str, Any] = {
            "car_id": car["car_id"],
            "tag_id": car["tag_id"],
            "label": car.get("label", f"car-{car['car_id']}"),
        }
        try:
            result = get_json(str(car["detections_url"]), timeout_s)
            item["reachable"] = True
            item["camera_ok"] = not bool(result.get("error"))
            item["camera_error"] = result.get("error")
            item["detections"] = result.get("detections", [])
        except (URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            # Do not copy endpoint addresses or OS paths from exception strings
            # into shareable observation logs.
            item.update(
                reachable=False,
                camera_ok=False,
                camera_error=type(exc).__name__,
                detections=[],
            )
        cars.append(item)
    return {"timestamp": now(), "mode": "read_only", "cars": cars}


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only three-car ArUco observation poller")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("fleet_config.json"))
    parser.add_argument("--output", type=Path, default=Path("fleet_observations.jsonl"))
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between samples; 0 means once")
    parser.add_argument("--timeout", type=float, default=1.5, help="HTTP timeout per car in seconds")
    parser.add_argument("--stdout", action="store_true", help="Print samples as well as append them")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if config.get("purpose") != "read_only_three_turtlebot_observation":
        raise ValueError("refusing unknown configuration purpose")
    while True:
        result = sample(config, args.timeout)
        encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        with args.output.open("a", encoding="utf-8") as handle:
            handle.write(encoded + "\n")
        if args.stdout:
            print(encoded, flush=True)
        if args.interval <= 0:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
