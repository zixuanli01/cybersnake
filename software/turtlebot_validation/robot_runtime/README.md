# TurtleBot 单车验证运行时

该目录提供一个不依赖 ROS 的 Raspberry Pi/TurtleBot3 基线：Picamera2 取流、OpenCR 电机接口、ArUco 视频服务、分段扫描与视觉接近、编码器末段接近，以及只读和低速测试脚本。

## 验证状态

原始实验记录确认以下能力已在一台 Raspberry Pi + TurtleBot3 上通过：相机取帧、OpenCR 只读通信、低速直行后停止、保持电机停止的 30 帧相机集成运行。`scan_and_approach_aruco.py`、`final_encoder_approach.py` 和实际转向属于实验能力，换车或换场地后必须重新标定并验证，不能视为开箱即用的自主导航系统。

## 依赖与配置

- Raspberry Pi OS/Debian，Python 3，`python3-picamera2`、NumPy、带 `cv2.aruco` 的 OpenCV。
- `dynamixel-sdk==4.0.5`，见 `requirements.txt`。
- 默认 OpenCR 为 `/dev/ttyACM0`、1,000,000 baud；可用 `TURTLEBOT_OPENCR_DEVICE` 和 `TURTLEBOT_OPENCR_BAUDRATE` 覆盖。

```sh
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp aruco_config.example.json aruco_config.json
```

离线 ArUco 冒烟测试：

```sh
PYTHONDONTWRITEBYTECODE=1 python test_aruco_detection.py
```

硬件运动脚本都应在清空场地、能够立即断电的条件下运行；带运动的测试必须显式提供 `--confirm-safe`。
