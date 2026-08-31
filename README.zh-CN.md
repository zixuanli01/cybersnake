# CyberSnake 项目结项说明

CyberSnake 的目标始终是：

> **面向六个模块化机器人的视觉自主定位、协同规划与顺序对接框架。**

项目主流程是：

```text
六车保持位置不变并主动旋转扫描
        ↓
识别周围车辆的 Tag 并估计相对位姿
        ↓
汇总观测，建立锚定坐标系下的六车相对地图
        ↓
生成公共中轴线与六个目标槽位
        ↓
规划车辆到槽位的折线路径和对接顺序
        ↓
任意时刻只移动一辆车
        ↓
近距离重新观测、微调并完成机械对接
```

## 三车阶段的准确定位

三车不是项目目标，也不是把六车算法缩减成三车算法。

原计划是在新开发的六车模块化机器人平台上完成闭环实车验证，但由于机械组进度滞后且整车平台长期无法交付，六车实车实验无法按计划开展。为了继续验证软件和多车协同流程，项目临时借用了三台成熟移动机器人作为替代实验平台。因此，后续三车实验的定位是对视觉、控制、扫描、相对定位、规划和顺序运动等核心模块进行实车验证，而不是将项目目标由六车改为三车。

## 最终完成到哪里

已经完成或有直接证据支持的部分包括：

- 六车扫描、建图、规划和顺序对接的整体架构；
- 从两车直接对接到六车 `Scan → Map → Plan → Dock` 的算法演进；
- 15° 分段扫描、补扫与扫描车接力策略；
- 大规模随机场景仿真与 V1/V2 扫描策略比较；
- ArUco 识别、编号、距离和相对位姿相关输出；
- Tag 坐标到车辆中心、对接点坐标的几何关系；
- 三台成熟移动平台上的相机、底盘、安全停车、分段扫描和顺序运动验证；
- 相对地图、中轴线、槽位分配和路径规划原型。

没有完成的部分包括：

- 新开发六车模块化底盘上的系统集成；
- 六车闭环实车定位与自主重组；
- 可靠的多车位姿图优化；
- 全自动近距离闭环对接；
- 经实验证明的电源串并联重构和故障旁路。

## 为什么没有继续强推“全自动对接”

临时移动平台的开环原地旋转并不稳定。实际转动除了角度误差，还会产生约厘米级平移漂移，使“扫描车只改变朝向、位置保持不变”的关键假设失效。不同角度的观测因此无法直接放在同一个扫描坐标原点中融合。

这不是 ArUco 是否能识别的问题，而是临时平台缺少可靠自运动估计的问题。结项时保留这一真实工程边界，比把固定脚本或不稳定演示描述为成功的全闭环系统更有价值。

## 这个目录现在包含代码

- [六车扫描仿真代码](software/six_robot_simulation/README.md)：扫描车选择、补扫、V1/V2 比较、代表性结果和 20 项自动测试；
- [临时三车实车验证代码](software/turtlebot_validation/README.md)：相机、ArUco、OpenCR/电机安全、相对地图、规划和平台适配器；
- [脱敏示例配置](configs/README.md)：不包含真实 IP、用户名、密码和 SSH 私钥路径；
- [少量实验证据](examples/selected_evidence/README.md)：真实扫描图和带限制说明的相对地图示例。

这些实车代码是研究原型。重新控制任何车辆前，必须按实际硬件重新检查设备、固件、轮子方向、标定和急停行为。

## 海报和视频

![CyberSnake 软件海报预览](presentations/final_poster/SURF_software_poster_v2_preview.png)

- [SURF 最终项目海报（PDF）](presentations/final_poster/Final-POSTER-SURF-2026.pdf)
- [可编辑软件组海报（PPTX）](presentations/final_poster/SURF_software_poster_v2_editable.pptx)
- [软件组海报导出版（PDF）](presentations/final_poster/SURF_software_poster_v2.pdf)
- [CyberSnake 项目演示视频](media/videos/CyberSnake_project_demo.mp4)
- [V1 俯视扫描仿真动画](media/videos/v1_topdown_scan_animation.mp4)

项目演示视频用于整体项目介绍，扫描动画属于仿真可视化。它们都不表示已经完成六车全自主实车对接，项目完成边界仍以上文说明为准。

## 建议阅读顺序

1. [项目结项总结](01_project_overview/CLOSEOUT_SUMMARY.md)
2. [完整项目时间线](01_project_overview/PROJECT_TIMELINE.md)
3. [项目状态矩阵](01_project_overview/PROJECT_STATUS_MATRIX.md)
4. [扫描、建图与对接算法](02_system_architecture/algorithm_design.md)
5. [实车实验与工程经验](04_experiments_and_evidence/experiments_and_lessons.md)
6. [下一代系统方案](05_future_and_hardware/future_work.md)
7. [到底上传什么到 Git](UPLOAD_TO_GIT.md)

完整目录说明见 [ARCHIVE_MANIFEST.md](ARCHIVE_MANIFEST.md)。
