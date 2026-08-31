#!/usr/bin/env python3
"""Car 1's ArUco MJPEG server for the legacy Unicam/V4L2 RAW10 pipeline.

This program deliberately has no motor, serial, SSH, or OpenCR imports.
It takes a still RAW10 frame through v4l2-ctl, converts it to BGR, detects
markers, and serves the latest result as MJPEG plus detections.json.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from typing import Any

import cv2
import numpy as np


HTML = b"""<!doctype html><meta charset=utf-8><title>Car 1 ArUco</title>
<style>body{margin:0;background:#111827;color:#eee;font:16px system-ui}main{max-width:960px;margin:auto;padding:16px}img{width:100%;background:#000}.tag{padding:9px;background:#1f2937;margin:8px 0;border-radius:6px}</style>
<main><h2>Car 1 ArUco</h2><img src=/stream.mjpg><div id=d>loading</div></main>
<script>async function u(){let r=await fetch('/detections.json',{cache:'no-store'}),j=await r.json();d.textContent=j.error||j.detections.map(x=>`ID ${x.id} | ${x.distance_m.toFixed(3)} m | (${x.docking_center_px.x}, ${x.docking_center_px.y}) px`).join(' / ')||'No Tag detected';setTimeout(u,500)}u()</script>"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class State:
    def __init__(self) -> None:
        self.condition = threading.Condition()
        self.jpeg: bytes | None = None
        self.payload: dict[str, Any] = {"detections": [], "calibrated": False}
        self.error: str | None = None
        self.sequence = 0

    def publish(self, jpeg: bytes, payload: dict[str, Any]) -> None:
        with self.condition:
            self.jpeg, self.payload, self.error = jpeg, payload, None
            self.sequence += 1
            self.condition.notify_all()

    def fail(self, exc: BaseException) -> None:
        with self.condition:
            self.error = f"{type(exc).__name__}: {exc}"
            self.condition.notify_all()


class Raw10Camera:
    """Acquire a single full-resolution IMX219 RAW10 frame through v4l2-ctl."""
    width, height = 3280, 2464

    def __init__(self, device: str = "/dev/video0") -> None:
        self.device = str(device)

    def capture_bgr(self) -> np.ndarray:
        temp = tempfile.NamedTemporaryFile(prefix="car1_imx219_", suffix=".raw", delete=False)
        raw_path = Path(temp.name)
        temp.close()
        try:
            command = [
                "v4l2-ctl", f"--device={self.device}",
                "--set-fmt-video=width=3280,height=2464,pixelformat=RG10",
                "--stream-mmap=1", "--stream-count=1", f"--stream-to={raw_path}",
            ]
            completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15, check=False)
            expected = self.width * self.height * 2
            if completed.returncode != 0 or not raw_path.exists() or raw_path.stat().st_size != expected:
                raise RuntimeError(f"capture failed (exit={completed.returncode}): {completed.stderr.strip()}")
            raw = np.fromfile(raw_path, dtype="<u2").reshape(self.height, self.width)
            raw8 = np.right_shift(raw, 2).astype(np.uint8)
            bgr = cv2.cvtColor(raw8, cv2.COLOR_BayerRG2BGR)
            return cv2.resize(bgr, (640, 480), interpolation=cv2.INTER_AREA)
        finally:
            raw_path.unlink(missing_ok=True)


class Worker(threading.Thread):
    def __init__(self, config: dict[str, Any], state: State, stop: threading.Event) -> None:
        super().__init__(name="car1-aruco", daemon=True)
        self.config, self.state, self.stop = config, state, stop
        self.history: dict[int, deque[float]] = defaultdict(lambda: deque(maxlen=int(config.get("distance_smoothing_window", 5))))

    def run(self) -> None:
        try:
            self.loop()
        except Exception as exc:
            self.state.fail(exc)

    def loop(self) -> None:
        dictionary_name = str(self.config["dictionary"])
        dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dictionary_name))
        params = cv2.aruco.DetectorParameters_create() if hasattr(cv2.aruco, "DetectorParameters_create") else cv2.aruco.DetectorParameters()
        detector = cv2.aruco.ArucoDetector(dictionary, params) if hasattr(cv2.aruco, "ArucoDetector") else None
        allowed = {int(value) for value in self.config["allowed_ids"]}
        fallback = self.config["fallback_intrinsics"]
        matrix = np.array([[fallback["fx"], 0, fallback["cx"]], [0, fallback["fy"], fallback["cy"]], [0, 0, 1]], dtype=np.float64)
        distortion = np.asarray(fallback["dist_coeffs"], dtype=np.float64).reshape(-1, 1)
        half = float(self.config["marker_size_m"]) / 2
        object_points = np.array([[-half, half, 0], [half, half, 0], [half, -half, 0], [-half, -half, 0]], dtype=np.float32)
        camera_cfg = self.config.get("camera", {})
        camera = Raw10Camera(str(camera_cfg.get("device", "/dev/video0")))
        quality = int(self.config["server"]["jpeg_quality"])
        while not self.stop.is_set():
            try:
                frame = camera.capture_bgr()
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if detector is None:
                    corners, ids, _ = cv2.aruco.detectMarkers(gray, dictionary, parameters=params)
                else:
                    corners, ids, _ = detector.detectMarkers(gray)
                detections: list[dict[str, Any]] = []
                if ids is not None:
                    for corner, marker_value in zip(corners, ids.reshape(-1)):
                        marker_id = int(marker_value)
                        if marker_id not in allowed:
                            continue
                        success, _rvec, tvec = cv2.solvePnP(object_points, corner.reshape(4, 2).astype(np.float32), matrix, distortion, flags=cv2.SOLVEPNP_IPPE_SQUARE)
                        if not success or tvec[2, 0] <= 0:
                            continue
                        distance = float(np.linalg.norm(tvec))
                        self.history[marker_id].append(distance)
                        distance = float(np.median(self.history[marker_id]))
                        center = corner.reshape(4, 2).mean(axis=0).astype(int)
                        cx, cy = int(center[0]), int(center[1])
                        cv2.aruco.drawDetectedMarkers(frame, [corner], np.array([[marker_id]], dtype=np.int32))
                        cv2.putText(frame, f"ID {marker_id} | D ~{distance:.3f}m | C ({cx},{cy})", (max(4, cx-135), max(24, cy-14)), cv2.FONT_HERSHEY_SIMPLEX, .48, (0,255,255), 2, cv2.LINE_AA)
                        detections.append({"id": marker_id, "distance_m": round(distance, 4), "docking_center_px": {"x": cx, "y": cy}})
                ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
                if not ok:
                    raise RuntimeError("JPEG encoding failed")
                self.state.publish(encoded.tobytes(), {"timestamp": utc_now(), "calibrated": False, "detections": sorted(detections, key=lambda item: item["id"])})
            except Exception as exc:
                self.state.fail(exc)
                time.sleep(1)


class Handler(BaseHTTPRequestHandler):
    state: State
    def log_message(self, _format: str, *_args: Any) -> None: pass
    def send_data(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status); self.send_header("Content-Type", content_type); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"): self.send_data(HTML, "text/html; charset=utf-8"); return
        with self.state.condition:
            payload, jpeg, error, seq = dict(self.state.payload), self.state.jpeg, self.state.error, self.state.sequence
        if self.path == "/detections.json":
            if error: payload["error"] = error
            self.send_data(json.dumps(payload, ensure_ascii=False).encode(), "application/json"); return
        if self.path == "/healthz": self.send_data(json.dumps({"ok": not bool(error), "error": error}).encode(), "application/json", 200 if not error else 503); return
        if self.path == "/stream.mjpg":
            self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame"); self.end_headers()
            try:
                while True:
                    with self.state.condition:
                        self.state.condition.wait_for(lambda: self.state.sequence != seq or self.state.error, timeout=20)
                        jpeg, seq = self.state.jpeg, self.state.sequence
                    if jpeg: self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
            except (BrokenPipeError, ConnectionResetError): pass
            return
        self.send_error(404)


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--config", type=Path, default=Path(__file__).with_name("aruco_config.json")); args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8")); state, stop = State(), threading.Event(); Handler.state = state
    worker = Worker(config, state, stop); worker.start()
    server = ThreadingHTTPServer((config["server"]["host"], int(config["server"]["port"])), Handler)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: stop.set(); server.shutdown()
    return 0

if __name__ == "__main__": raise SystemExit(main())
