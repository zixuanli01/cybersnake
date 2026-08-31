#!/usr/bin/env python3
"""Browser video stream with on-frame ArUco pose information.

This process owns only the Picamera2 device.  It never imports or opens the
OpenCR serial device, so a separate WASD teleop process can safely control the
base while the stream remains live.
"""
from __future__ import annotations

import argparse
import json
import math
import signal
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from capture_tag_observations import observe


def signed_degrees(value_rad: float) -> float:
    """Return a signed angle in [-180, 180); positive is camera-right."""
    return (math.degrees(value_rad) + 180.0) % 360.0 - 180.0


class CameraStream:
    def __init__(self, config: dict[str, Any], fps: float, camera_kind: str = "picamera") -> None:
        self.config = config
        self.camera_kind = camera_kind
        self.period_s = 1.0 / max(float(fps), 1.0)
        self._condition = threading.Condition()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._sequence = 0
        self._jpeg: bytes | None = None
        self._status: dict[str, Any] = {"detections": [], "ready": False}
        self._camera: Any | None = None
        self._raw_camera: Any | None = None

    def start(self) -> None:
        if self.camera_kind == "picamera":
            from picamera2 import Picamera2

            width, height = int(self.config["width"]), int(self.config["height"])
            self._camera = Picamera2()
            self._camera.configure(self._camera.create_video_configuration(
                main={"size": (width, height), "format": "RGB888"}, buffer_count=3
            ))
            self._camera.start()
            time.sleep(1.5)
        self._thread = threading.Thread(target=self._run, name="aruco-camera-stream", daemon=True)
        self._thread.start()

    def _annotate(self, frame_bgr: Any, detections: list[dict[str, Any]]) -> Any:
        overlay = frame_bgr.copy()
        cv2.rectangle(overlay, (0, 0), (frame_bgr.shape[1], 31 + 28 * max(1, len(detections))), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.55, frame_bgr, 0.45, 0, frame_bgr)
        if not detections:
            cv2.putText(frame_bgr, "No ArUco Tag", (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 220, 255), 2, cv2.LINE_AA)
            return frame_bgr
        cv2.putText(frame_bgr, "ArUco detections", (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (40, 255, 80), 2, cv2.LINE_AA)
        for index, detection in enumerate(detections):
            # The PnP normal points toward the camera.  Subtracting 180 deg
            # makes a directly front-facing Tag display as 0 deg.
            relative_angle = signed_degrees(float(detection["marker_normal_right_rad"]) - math.pi)
            text = (
                f"ID {detection['id']}   distance {float(detection['range_m']) * 100.0:.1f} cm"
                f"   relative angle {relative_angle:+.1f} deg"
            )
            y = 52 + 28 * index
            cv2.putText(frame_bgr, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 255, 255), 1, cv2.LINE_AA)
            center = detection["center_px"]
            # Bright lime outline makes the physically detected Tag easy to
            # spot without covering the code itself.
            corners = np.asarray(detection["corners_px"], dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(frame_bgr, [corners], True, (20, 255, 57), 3, cv2.LINE_AA)
            cv2.drawMarker(frame_bgr, (int(center["x"]), int(center["y"])), (20, 255, 57), cv2.MARKER_CROSS, 18, 2)
        return frame_bgr

    def _run(self) -> None:
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                if self.camera_kind == "raw10":
                    if self._raw_camera is None:
                        from raw10_camera import Raw10Camera
                        self._raw_camera = Raw10Camera(self.config["width"], self.config["height"])
                    frame = self._raw_camera.capture()
                else:
                    assert self._camera is not None
                    rgb = self._camera.capture_array("main")
                    frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                detections = observe(frame, self.config)
                annotated = self._annotate(frame, detections)
                ok, encoded = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 82])
                if not ok:
                    raise RuntimeError("JPEG encoding failed")
                status = {"ready": True, "timestamp_unix": time.time(), "detections": detections}
                with self._condition:
                    self._sequence += 1
                    self._jpeg = encoded.tobytes()
                    self._status = status
                    self._condition.notify_all()
            except Exception as exc:
                with self._condition:
                    self._status = {"ready": False, "error": str(exc), "detections": []}
                    self._condition.notify_all()
                time.sleep(0.4)
            remaining = self.period_s - (time.monotonic() - started)
            if remaining > 0:
                self._stop.wait(remaining)

    def next_frame(self, previous_sequence: int) -> tuple[int, bytes | None]:
        with self._condition:
            if self._sequence <= previous_sequence:
                self._condition.wait(timeout=2.0)
            return self._sequence, self._jpeg

    def status_json(self) -> bytes:
        with self._condition:
            return json.dumps(self._status, ensure_ascii=False).encode("utf-8")

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        if self._camera is not None:
            try:
                self._camera.stop()
            finally:
                self._camera.close()


def handler_factory(stream: CameraStream, label: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            # Avoid placing client network addresses in routine logs.
            print(f"HTTP {fmt % args}", flush=True)

        def _send_html(self) -> None:
            page = """<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'><title>__LABEL__ ArUco Stream</title>
<style>body{margin:0;background:#111;color:#eee;font-family:system-ui;text-align:center}main{padding:16px}img{max-width:100%;border:1px solid #555}p{color:#aaa}</style>
</head><body><main><h2>__LABEL__ - ArUco Video Stream</h2><img src='/stream.mjpg' alt='live camera stream'>
<p>ID / distance / relative angle are overlaid on the video.</p></main></body></html>""".replace("__LABEL__", label).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                self._send_html()
                return
            if self.path == "/status.json":
                payload = stream.status_json()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            if self.path != "/stream.mjpg":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            sequence = -1
            try:
                while True:
                    sequence, jpeg = stream.next_frame(sequence)
                    if jpeg is None:
                        continue
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n")
                    self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode("ascii"))
                    self.wfile.write(jpeg)
                    self.wfile.write(b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                return

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Browser video stream with ArUco overlay")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--bind", default="127.0.0.1", help="explicitly use 0.0.0.0 only on a trusted LAN")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--fps", type=float, default=10.0)
    parser.add_argument("--camera", choices=("picamera", "raw10"), default="picamera")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    label = f"Car {int(config['car_id'])}"
    stream = CameraStream(config, args.fps, args.camera)
    stream.start()
    server = ThreadingHTTPServer((args.bind, args.port), handler_factory(stream, label))
    server.daemon_threads = True
    print(f"{label} stream ready on http://{args.bind}:{args.port}/", flush=True)

    stopping = threading.Event()
    def stop_handler(_signum: int, _frame: Any) -> None:
        stopping.set()
        # shutdown() must run outside the serve_forever thread; otherwise a
        # SIGTERM delivered to the main thread can deadlock this process.
        threading.Thread(target=server.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, stop_handler)
    signal.signal(signal.SIGINT, stop_handler)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        server.server_close()
        stream.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
