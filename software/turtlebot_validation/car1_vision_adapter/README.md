# Car1 RAW10 视觉适配器

该适配器面向 Car1 的 IMX219 legacy Unicam/V4L2 RAW10 管线。程序调用 `v4l2-ctl` 获取单帧 RAW10，完成 Bayer 转 BGR、ArUco 检测和距离估计，并提供 MJPEG、`detections.json` 与健康检查接口。目录中的 OpenCR 脚本只执行 PING/READ，不发送运动命令。

## 验证状态

原始项目已完成 Car1 RAW10 取帧和 OpenCR 只读识别，且留有实拍帧；整理后的适配器没有在 staging 阶段连接硬件复测。发布时应表述为“硬件适配代码及只读诊断已完成”，不要声称持续视频服务或距离精度已在所有场景验证。示例内参是未标定回退值。

## 依赖与运行

- 系统工具：`v4l2-ctl`（通常由 `v4l-utils` 提供）。
- Python：NumPy、带 `cv2.aruco` 的 OpenCV、`dynamixel-sdk`（仅 OpenCR 测试需要）。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp aruco_config.example.json aruco_config.json
./start_aruco_stream.sh
```

相机节点在示例配置的 `camera.device` 中设置；仓库不包含 wheel、原始 RAW 文件或机器凭据。
