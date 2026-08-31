# Closeout Archive Manifest

## 文件夹位置

在 Finder 中依次打开：`Downloads → cybersnake_project_archive`。

## 最终分类目录

```text
cybersnake_project_archive/
├── README.zh-CN.md                 # 中文入口，建议先看
├── README.md                       # 英文 Git 首页
├── ARCHIVE_MANIFEST.md             # 本目录说明
├── UPLOAD_TO_GIT.md                # 到底上传什么及命令模板
├── README_ARCHIVE.md               # 旧入口兼容文件
├── .gitignore
├── .gitattributes                  # 二进制媒体的 Git 属性
│
├── 01_project_overview/            # 项目总览与时间线
│   ├── CLOSEOUT_SUMMARY.md
│   ├── PROJECT_TIMELINE.md
│   ├── PROJECT_STATUS_MATRIX.md
│   └── SOURCE_RECORDS.md
│
├── 02_system_architecture/         # 六车系统与核心算法
│   ├── six_robot_system_design.md
│   ├── algorithm_design.md
│   ├── coordinate_frames.md
│   ├── relative_map_algorithm.md
│   └── centreline_and_docking_strategy.md
│
├── 03_vision_and_platform/         # 视觉、相机与平台历史
│   ├── vision_localisation_spec.md
│   └── platform_and_calibration_history.md
│
├── 04_experiments_and_evidence/    # 实车实验、限制与材料清单
│   ├── experiments_and_lessons.md
│   ├── known_limitations.md
│   ├── MEDIA_INDEX.md
│   └── CODE_AND_DATA_INVENTORY.md
│
├── 05_future_and_hardware/         # 下一代方案与电源重构
│   ├── future_work.md
│   └── power_reconfiguration_concept.md
│
├── 06_git_release/                 # 发布 Git 前的整理要求
│   └── GIT_RELEASE_GUIDE.md
│
├── software/                       # 可执行代码
│   ├── six_robot_simulation/       # 六车主动扫描仿真、结果和测试
│   └── turtlebot_validation/       # 临时三车实车验证代码
│       ├── robot_runtime/
│       ├── fleet_control/
│       ├── car1_vision_adapter/
│       └── car1_docking_experiment/
│
├── configs/                        # 脱敏示例配置
├── examples/                       # 少量经过审核的实验例子
├── presentations/                  # 已审核的最终海报
│   ├── README.md
│   └── final_poster/
│       ├── Final-POSTER-SURF-2026.pdf
│       ├── SURF_software_poster_v2_editable.pptx
│       ├── SURF_software_poster_v2.pdf
│       └── SURF_software_poster_v2_preview.png
└── media/                          # 已审核的演示与仿真视频
    ├── README.md
    └── videos/
        ├── CyberSnake_project_demo.mp4
        └── v1_topdown_scan_animation.mp4
```

## 推荐阅读顺序

1. 根目录 `README.zh-CN.md`：先了解项目目标和三车平台的准确定位。
2. `01_project_overview/PROJECT_TIMELINE.md`：了解四次组会、机械平台阻塞和临时三车验证。
3. `01_project_overview/PROJECT_STATUS_MATRIX.md`：查看每项能力究竟是已验证、仿真、原型还是未完成。
4. `02_system_architecture/algorithm_design.md`：查看完整扫描、补扫、建图、中轴线和顺序对接流程。
5. `04_experiments_and_evidence/experiments_and_lessons.md`：查看实车阶段和开环旋转漂移结论。
6. `05_future_and_hardware/future_work.md`：查看下一代平台如何继续完成闭环。
7. `06_git_release/GIT_RELEASE_GUIDE.md`：准备把代码和材料放上 Git 时再看。
8. `software/six_robot_simulation/README.md`：运行六车仿真和测试。
9. `software/turtlebot_validation/README.md`：了解三车实车代码及安全边界。
10. `UPLOAD_TO_GIT.md`：建立 GitHub 仓库前按清单操作。

## 各分类用途

| 文件夹 | 内容 |
|---|---|
| `01_project_overview` | 项目贡献、完整历史、完成边界、四次组会来源 |
| `02_system_architecture` | 六车目标系统、扫描算法、坐标变换、相对地图和中轴线规划 |
| `03_vision_and_platform` | ArUco、相机标定、计算平台演进和临时车辆平台 |
| `04_experiments_and_evidence` | 三车实测、工程问题、媒体索引和原始代码资产清单 |
| `05_future_and_hardware` | 下一代定位控制架构、机械对接和电源重构方向 |
| `06_git_release` | 脱敏、代码清理、仓库结构和 Git 发布检查表 |
| `software` | 六车仿真程序和临时三车实车验证程序 |
| `configs` | 可提交的脱敏配置模板，真实本地配置不入 Git |
| `examples` | 少量真实/合成示例及其证据边界 |
| `presentations` | 最终项目海报、可编辑软件海报、PDF 和预览图 |
| `media` | 已审核的项目演示视频和扫描仿真动画 |

## 归档边界

这个目录现在是可以公开发布的“结项文档 + 脱敏代码 + 测试 + 示例配置 + 精选证据 + 最终海报与演示视频”版本。原始私钥、真实内网配置、重复二进制依赖、全部运行日志、原始大视频和其他未审核媒体仍然没有复制进来。后续新增材料时继续按 `UPLOAD_TO_GIT.md` 和 `06_git_release/GIT_RELEASE_GUIDE.md` 做人工确认。
