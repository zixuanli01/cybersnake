# Car1 到 Car3 的 ArUco 对接实验

该实验让 Car1 以 30° 停靠点完成一圈搜索，识别 Car3 后部的 ArUco Tag 3，再用短脉冲转向和低速前进完成视觉对中与有限的末段接近。相机使用 Car1 的 IMX219 RAW10/V4L2 适配器，底盘通过 OpenCR DYNAMIXEL Protocol 2.0 控制。

## 验证状态

这是保留安全边界的实验代码，不是已完成验收的端到端自动对接产品。原始工作区没有足够证据证明完整扫描、识别、接近和最终停车流程已经在实车连续通过。首次使用应先执行 `--dry-run`，检查 Tag、相机方向、距离估计和输出照片，再在清空场地并能立即断电时使用 `--confirm-safe`。

## 依赖与配置

- `v4l2-ctl`、NumPy、带 `cv2.aruco` 的 OpenCV、`dynamixel-sdk==4.0.5`。
- 将 `dock_config.example.json` 复制为 `dock_config.json`，再按目标车调整 Tag、相机节点、OpenCR 节点和标定参数。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp dock_config.example.json dock_config.json
python dock_to_car3.py --dry-run
```

`dock_runs/` 是现场照片和日志目录，已从 Git 排除。
