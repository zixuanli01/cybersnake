# 首轮仿真结果

本文件记录 2026-08-08 对当前纯几何模型的首轮结果。所有差值均为 `V2 - V1`；对成本指标，负值表示 V2 更好。

## A. 当前讨论权重：0.5D + 0.3C + 0.2F

设置：

```text
1000 paired scenes
master seed = 20260808
range-connected nominal layouts
5000 paired bootstrap samples
```

| 指标 | V1 Farthest | V2 Score |
|---|---:|---:|
| 成功率（全部 1000 场景） | 74.6% | 74.1% |
| 双方均成功的同场景平均 Scan Session（n=703） | 3.553 | 3.575 |
| 双方均成功的同场景平均 Recovery（n=703） | 0.314 | 0.319 |
| 双方均成功的同场景平均总旋转量（n=703） | 1420.7° | 1430.3° |

配对结果：

```text
成功率差 = -0.5 percentage points
95% paired bootstrap CI = [-2.20, +1.20] percentage points
exact McNemar p = 0.657

双方均成功场景的 Scan Session 差 = +0.021
95% paired bootstrap CI = [-0.038, +0.080]

failure-aware Scan Session 差（H=12）= +0.031
95% paired bootstrap CI = [-0.134, +0.193]
双方成功 / 仅V1成功 / 仅V2成功 / 双方失败
= 703 / 43 / 38 / 216
```

失败惩罚敏感性：`H=9/10/12` 时，failure-aware 差分别为 `+0.016/+0.021/+0.031`，方向未改变，但幅度受 H 影响。

结论：当前权重没有显示稳定提升；成功率和成本 CI 均跨 0。双方均成功的严格配对场景中，V2 的点估计反而略差。不能据此声称 V2 优于 V1。

## B. 独立开发集调权 + 锁定验证

开发集：

```text
500 scenes
seed = 20260809
weight grid step = 0.1
```

开发集选择：

```text
0.4D + 0.1C + 0.5F
```

随后在独立锁定验证集上只评估一次：

```text
1000 paired scenes
seed = 20260810
```

| 指标 | V1 Farthest | 调权后 V2 |
|---|---:|---:|
| 成功率（全部 1000 场景） | 76.2% | 76.4% |
| 双方均成功的同场景平均 Scan Session（n=733） | 3.610 | 3.587 |
| 双方均成功的同场景平均 Recovery（n=733） | 0.342 | 0.323 |
| 双方均成功的同场景平均总旋转量（n=733） | 1453.6° | 1436.7° |

配对结果：

```text
成功率差 = +0.2 percentage points
95% paired bootstrap CI = [-1.3, +1.7] percentage points
exact McNemar p = 0.897
以 -2% 为 margin 的成功率非劣门控 = PASS

双方均成功场景的 Scan Session 差 = -0.023
95% paired bootstrap CI = [-0.071, +0.026]

failure-aware Scan Session 差（H=12）= -0.033
95% paired bootstrap CI = [-0.178, +0.115]
双方成功 / 仅V1成功 / 仅V2成功 / 双方失败
= 733 / 29 / 31 / 207
```

失败惩罚敏感性：`H=9/10/12` 时，failure-aware 差分别为 `-0.027/-0.029/-0.033`，方向未改变，但幅度受 H 影响。

结论：调权后 V2 的成功率满足预设 `-2%` 非劣门控，成本点估计方向略好，但成本 CI 仍跨 0，不能认为效率提升已经稳定。仅调整 D/C/F 权重目前不足以形成可靠算法优势。

## C. 下一步建议

保持本结果作为诚实 baseline。下一轮不要继续在以上两个种子上调权，而应：

1. 冻结当前 V1、V2；
2. 新增可解释的 V2.1 特征，例如预计未覆盖可视区域；
3. 在全新 development seed 上设计和消融；
4. 再用新的 locked seed 验证；
5. 之后才加入遮挡、随机检测和约 2% 测距误差。
