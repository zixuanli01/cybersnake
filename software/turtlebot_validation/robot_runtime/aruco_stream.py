#!/usr/bin/env python3
"""Detect selected ArUco IDs, estimate their pose, and serve an MJPEG page."""

from __future__ import annotations

import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import signal
import threading
import time
from typing import Any

import cv2
import numpy as np
from picamera2 import Picamera2


INDEX_HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TurtleBot ArUco</title>
<style>
body{margin:0;background:#111827;color:#f3f4f6;font:16px system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:18px}h1{font-size:22px;margin:0 0 12px}
img{display:block;width:100%;height:auto;background:#000;border-radius:10px}
#state{margin:12px 0;color:#fbbf24}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}
.card{background:#1f2937;border-radius:9px;padding:12px}.id{font-size:20px;font-weight:700}.muted{color:#9ca3af;font-size:13px}
</style></head><body><main><h1>ArUco ID 1–6 / 距离</h1>
<img src="/stream.mjpg" alt="camera stream"><div id="state"></div><div id="cards" class="cards"></div>
<script>
async function update(){try{let r=await fetch('/detections.json',{cache:'no-store'}),d=await r.json();
document.getElementById('state').textContent='';
document.getElementById('cards').innerHTML=d.detections.length?d.detections.map(x=>`<div class="card"><div class="id">ID ${x.id}</div><div>距离 ${x.distance_m.toFixed(3)} m</div><div>对接中心 (${x.docking_center_px.x}, ${x.docking_center_px.y}) px</div></div>`).join(''):'<div class="card">当前未识别到 ID 1–6</div>';
}catch(e){document.getElementById('state').textContent='连接失败：'+e}setTimeout(update,250)}update();
</script></main></body></html>"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_intrinsics(config: dict[str, Any], base_dir: Path) -> tuple[np.ndarray, np.ndarray, bool, str]:
    width = int(config["camera"]["width"])
    height = int(config["camera"]["height"])
    calibration_path = base_dir / config["calibration_file"]
    if calibration_path.exists():
        data = load_json(calibration_path)
        matrix = np.asarray(data["camera_matrix"], dtype=np.float64)
        distortion = np.asarray(data["dist_coeffs"], dtype=np.float64).reshape(-1, 1)
        original_width = float(data.get("image_width", width))
        original_height = float(data.get("image_height", height))
        matrix[0, :] *= width / original_width
        matrix[1, :] *= height / original_height
        return matrix, distortion, True, str(data.get("source", calibration_path.name))

    fallback = config["fallback_intrinsics"]
    matrix = np.array(
        [[fallback["fx"], 0.0, fallback["cx"]], [0.0, fallback["fy"], fallback["cy"]], [0.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    distortion = np.asarray(fallback["dist_coeffs"], dtype=np.float64).reshape(-1, 1)
    return matrix, distortion, False, str(fallback.get("source", "fallback"))


@dataclass
class SharedState:
    condition: threading.Condition
    jpeg: bytes | None = None
    sequence: int = 0
    payload: dict[str, Any] | None = None
    error: str | None = None

    def publish(self, jpeg: bytes, payload: dict[str, Any]) -> None:
        with self.condition:
            self.jpeg = jpeg
            self.payload = payload
            self.sequence += 1
            self.condition.notify_all()


class ArucoWorker(threading.Thread):
    def __init__(self, config: dict[str, Any], base_dir: Path, shared: SharedState, stop_event: threading.Event):
        super().__init__(name="aruco-camera", daemon=True)
        self.config = config
        self.base_dir = base_dir
        self.shared = shared
        self.stop_event = stop_event
        self.camera: Picamera2 | None = None
        self.history: dict[int, deque[float]] = defaultdict(
            lambda: deque(maxlen=int(config.get("distance_smoothing_window", 5)))
        )

    def run(self) -> None:
        try:
            self._capture_loop()
        except Exception as exc:
            with self.shared.condition:
                self.shared.error = f"{type(exc).__name__}: {exc}"
                self.shared.condition.notify_all()
            self.stop_event.set()
        finally:
            if self.camera is not None:
                try:
                    self.camera.stop()
                except Exception:
                    pass
                self.camera.close()

    def _capture_loop(self) -> None:
        camera_cfg = self.config["camera"]
        width, height = int(camera_cfg["width"]), int(camera_cfg["height"])
        matrix, distortion, calibrated, _calibration_source = load_intrinsics(self.config, self.base_dir)
        dictionary_name = str(self.config["dictionary"])
        if not hasattr(cv2.aruco, dictionary_name):
            raise ValueError(f"unknown ArUco dictionary: {dictionary_name}")
        dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dictionary_name))
        parameters = cv2.aruco.DetectorParameters()
        parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        detector = cv2.aruco.ArucoDetector(dictionary, parameters)
        allowed_ids = {int(value) for value in self.config["allowed_ids"]}
        marker_size = float(self.config["marker_size_m"])
        half = marker_size / 2.0
        object_points = np.array(
            [[-half, half, 0.0], [half, half, 0.0], [half, -half, 0.0], [-half, -half, 0.0]],
            dtype=np.float32,
        )

        self.camera = Picamera2()
        video_config = self.camera.create_video_configuration(
            main={"size": (width, height), "format": "RGB888"},
            raw={"size": (int(camera_cfg["sensor_width"]), int(camera_cfg["sensor_height"]))},
            controls={"FrameRate": float(camera_cfg["fps"])},
            buffer_count=4,
        )
        self.camera.configure(video_config)
        self.camera.start()
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, int(self.config["server"]["jpeg_quality"])]
        while not self.stop_event.is_set():
            frame = self.camera.capture_array("main")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            corners, ids, _ = detector.detectMarkers(gray)
            detections: list[dict[str, Any]] = []
            if ids is not None:
                ids_flat = ids.reshape(-1)
                selected_corners = [corners[i] for i, marker_id in enumerate(ids_flat) if int(marker_id) in allowed_ids]
                selected_ids = np.array([[int(marker_id)] for marker_id in ids_flat if int(marker_id) in allowed_ids], dtype=np.int32)
                if selected_corners:
                    cv2.aruco.drawDetectedMarkers(frame, selected_corners, selected_ids)
                for image_corners, marker_id_value in zip(corners, ids_flat):
                    marker_id = int(marker_id_value)
                    if marker_id not in allowed_ids:
                        continue
                    success, rvec, tvec = cv2.solvePnP(
                        object_points,
                        image_corners.reshape(4, 2).astype(np.float32),
                        matrix,
                        distortion,
                        flags=cv2.SOLVEPNP_IPPE_SQUARE,
                    )
                    if not success:
                        continue
                    xyz = tvec.reshape(3)
                    raw_distance = float(np.linalg.norm(xyz))
                    if not math.isfinite(raw_distance) or xyz[2] <= 0:
                        continue
                    self.history[marker_id].append(raw_distance)
                    distance = float(np.median(self.history[marker_id]))
                    center = image_corners.reshape(4, 2).mean(axis=0).astype(int)
                    prefix = "" if calibrated else "~"
                    center_x, center_y = int(center[0]), int(center[1])
                    cv2.putText(
                        frame,
                        f"ID {marker_id} | D {prefix}{distance:.3f} m | C ({center_x}, {center_y})",
                        (max(4, center_x - 125), max(24, center_y - 14)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.50,
                        (0, 255, 255),
                        2,
                        cv2.LINE_AA,
                    )
                    cv2.drawMarker(frame, (center_x, center_y), (0, 0, 255), cv2.MARKER_CROSS, 18, 2)
                    detections.append(
                        {
                            "id": marker_id,
                            "distance_m": round(distance, 4),
                            "docking_center_px": {"x": center_x, "y": center_y},
                        }
                    )

            ok, encoded = cv2.imencode(".jpg", frame, encode_params)
            if not ok:
                continue
            detections.sort(key=lambda item: item["id"])
            self.shared.publish(
                encoded.tobytes(),
                {
                    "timestamp": utc_now(),
                    "calibrated": calibrated,
                    "detections": detections,
                },
            )


class ArucoHandler(BaseHTTPRequestHandler):
    shared: SharedState

    def log_message(self, format_string: str, *args: Any) -> None:
        print(f"HTTP {self.address_string()} - {format_string % args}")

    def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        if self.path in ("/", "/index.html"):
            self._send_bytes(INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/detections.json":
            with self.shared.condition:
                payload = self.shared.payload or {"detections": [], "calibrated": False}
                if self.shared.error:
                    payload = {**payload, "error": self.shared.error}
            self._send_bytes(json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json")
        elif self.path == "/healthz":
            with self.shared.condition:
                status = HTTPStatus.SERVICE_UNAVAILABLE if self.shared.error else HTTPStatus.OK
                body = json.dumps({"ok": not bool(self.shared.error), "error": self.shared.error}).encode()
            self._send_bytes(body, "application/json", status)
        elif self.path == "/snapshot.jpg":
            with self.shared.condition:
                jpeg = self.shared.jpeg
            if jpeg is None:
                self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "camera is starting")
            else:
                self._send_bytes(jpeg, "image/jpeg")
        elif self.path == "/stream.mjpg":
            self._stream_mjpeg()
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def _send_bytes(self, body: bytes, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _stream_mjpeg(self) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        last_sequence = -1
        try:
            while True:
                with self.shared.condition:
                    self.shared.condition.wait_for(
                        lambda: self.shared.sequence != last_sequence or self.shared.error is not None,
                        timeout=5.0,
                    )
                    if self.shared.error:
                        return
                    jpeg, last_sequence = self.shared.jpeg, self.shared.sequence
                if jpeg is None:
                    continue
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n")
                self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode())
                self.wfile.write(jpeg)
                self.wfile.write(b"\r\n")
        except (BrokenPipeError, ConnectionResetError):
            return


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("aruco_config.json"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config_path = args.config.expanduser().resolve()
    config = load_json(config_path)
    shared = SharedState(condition=threading.Condition())
    stop_event = threading.Event()
    worker = ArucoWorker(config, config_path.parent, shared, stop_event)
    ArucoHandler.shared = shared
    server_cfg = config["server"]
    server = ThreadingHTTPServer((str(server_cfg["host"]), int(server_cfg["port"])), ArucoHandler)

    def stop_from_signal(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop_from_signal)
    worker.start()
    print(f"ArUco stream: http://0.0.0.0:{server_cfg['port']}/")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("Stopping ArUco stream...")
    finally:
        stop_event.set()
        server.server_close()
        worker.join(timeout=5.0)
    return 0 if shared.error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
