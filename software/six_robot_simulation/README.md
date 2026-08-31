# 六车自主扫描：V1/V2 二维 Monte Carlo 框架

这是当前讨论阶段对应的第一版可执行仿真：在**完全相同的随机六车场景**中，配对比较：

- `V1_FARTHEST`：从本轮看到的未扫描车辆中选择距当前 Scanner 最远者；
- `V2_SCORE`：按空间新颖度 `D`、定位置信代理 `C`、frontier `F` 加权选择。

项目只使用 Python 标准库，Python 3.9+ 可直接运行，不要求 NumPy、Pandas、Matplotlib 或 SciPy。

## 1. 这版模型解决什么

这版只回答：

> 在纯二维几何条件下，V2 的 Scanner Selection 是否比 V1 减少扫描或 Recovery，同时不降低六车定位成功率？

暂不模拟：遮挡、随机漏检、测距噪声、姿态噪声、Pose Graph、路径规划和 docking。无噪声条件下，已观测车辆的位置估计等于真值，因此不能用本版本声称“V2 提高了定位精度”。

## 2. 坐标与可见性

世界坐标：

- `+X` 向右；
- `+Y` 向上；
- `heading=0°` 表示车头朝世界 `+X`；
- 正角为逆时针。

相机相对坐标遵循项目现有约定：

- `relative_x_right_m`：相机/车体右侧为正；
- `relative_y_forward_m`：相机/车体前方为正；
- `relative_heading_deg = wrap(target_heading - scanner_heading)`。

每辆目标车有左右两个朝向相反的侧面 Marker。Scanner 连续旋转 `360°`，所以所有方位最终都会进入相机 FOV；第一版使用解析判定，不逐帧采样。目标车可见需同时满足：

1. 中心距离位于 `[min_range, max_range]`；
2. 左右 Marker 至少有一面相对 Scanner 的入射角不超过可靠阈值。

默认值：

```text
min_range = 0.10 m
max_range = 1.05 m
marker_max_incidence = 65°
```

这些距离和角度是仿真初值，不是 OV5647/6 cm ArUco 的标定结果；实车加入前必须用检测率实验替换。

不能把可靠入射角设成 `90°`：左右两个相反 Marker 此时几乎保证总有一面可见，Recovery 会退化。

当前模型忽略车体尺寸、Marker 相对车心的 2 cm 偏置和相机的 4.5 cm 前置偏置；这些应在第二阶段逐帧投影模型中加入。

左右 Marker 必须使用可区分的 ID，或由 `(car_id, side)` 映射表明确区分安装面。否则只看到一个侧面 Marker 时可能留下约 `180°` 车体朝向歧义，此时“观测图连通”不能直接等同于完整 `(x,y,θ)` 已确定。

## 3. 状态机的精确定义

每轮执行顺序：

1. 当前 Scanner 完成一次 `360°` 扫描；
2. 将它加入 `scanned`；
3. 保存本轮**所有**车辆级观测；
4. 将观测目标连接到 Car 1 的已知坐标网络；
5. 若六车都已定位，立即结束；
6. 候选严格为 `本轮 detected - scanned`；
7. 有候选则选择 Next Scanner；无候选则触发 Expansion Failure；
8. Expansion Failure 后，当前 Scanner 不变，其他车辆按 ID 顺序逐辆旋转 `Δθ`，然后原 Scanner 重扫。

已定位但未扫描的车，如果本轮再次被看到，仍是合法候选。过去看到但本轮没有看到的车不进入候选。

### Recovery 防死循环

左右 Marker 完全对称时，车辆级可见性对车身朝向具有 `180°` 周期。默认 `Δθ=90°` 时只存在两个不同可见相位。因此程序在准备执行一个已经失败过的相位前终止为：

```text
recovery_cycle
```

不会无限重试，也不会把已知无用的 Recovery 计入成本。

在“6 辆车、左右对称 Marker、`Δθ=90°`”的当前模型中，每辆 Scanner 最多有 2 个不同可见相位，因此默认安全预算为 `6×2=12` 个 Scan Session。若修改 Marker 对称性、Recovery 角度或车辆数，应同时重新定义 `--max-scan-sessions`；加入随机检测后不能再用一次确定性失败证明周期不可达。

## 4. V1 与 V2

### V1

```text
next = argmax current_scanner_to_candidate_distance
```

平距离固定选择 Car ID 较小者，结果不依赖集合遍历顺序。

### V2

对候选 `i`：

```text
D_i = clip(min distance(i, scanned_robot) / max_range, 0, 1)
F_i = clip(distance(i, centroid(localized)) / max_range, 0, 1)
Score_i = wD * D_i + wC * C_i + wF * F_i
```

`C_i` 是当前纯几何阶段的观测质量代理：

- 距离越近，range quality 越高；
- Marker 越接近正视，angle quality 越高；
- 同一个 observer 对同一 target 的重复重扫只保留最高质量，不会虚增置信度；
- 不同 observer 的支持以 `1 - product(1-q)` 合并。

V2 的策略接口只收到当前 `localized` 车辆的位姿；未发现车辆不会出现在策略视图中。这里使用的是无噪声估计地图，未来加入噪声后必须换成估计位姿，不能读取真值。

默认权重仍保留当前讨论初值：

```text
wD = 0.5, wC = 0.3, wF = 0.2
```

## 5. 随机场景与公平性

默认每个场景：

```text
6 cars
2.0 m × 2.0 m arena
minimum center separation = 0.22 m
random headings in [0°, 360°)
```

主实验默认要求**只按距离构造的潜在观测图连通**，避免把 Recovery 永远无法修复的距离断图混进名义测试。这是条件化采样，报告中会保存该配置；它不保证 V1/V2 一定成功。

V1、V2 共享同一批不可变 `Scene`，各自复制朝向状态，因此 Recovery 不会互相污染。场景 seed、完整初始位姿和每一轮日志都会落盘。

## 6. 运行

从本目录执行：

```bash
python3 run_simulation.py \
  --trials 1000 \
  --seed 20260808 \
  --bootstrap-samples 5000 \
  --output-dir results/my_run
```

常用参数：

```bash
python3 run_simulation.py --help
```

例如修改 Recovery 和 V2 权重：

```bash
python3 run_simulation.py \
  --trials 1000 \
  --seed 42 \
  --recovery-delta-deg 60 \
  --weight-d 0.4 \
  --weight-c 0.1 \
  --weight-f 0.5 \
  --output-dir results/custom
```

已有非空结果目录默认拒绝覆盖；只有显式添加 `--overwrite` 才会替换。

## 7. 开发集调权与锁定验证

不能在同一批测试场景上不断调权后再报告“提升”。`tune_weights.py` 将流程固定为：

1. 在 development seed 上枚举权重单纯形；
2. 先通过开发集成功率点估计的非劣门槛；
3. 再最小化 failure-aware Scan Session；
4. 冻结唯一获胜权重；
5. 在从未参与调权的 validation seed 上只评估一次。

运行：

```bash
python3 tune_weights.py \
  --development-trials 500 \
  --validation-trials 1000 \
  --development-seed 20260809 \
  --validation-seed 20260810 \
  --weight-step 0.1 \
  --output-dir results/tuning
```

## 8. 指标与统计

逐场景保存：

- `success` 与终止原因；
- 所有 `360°` Scan Session 数；
- Recovery batch 数；
- Scanner 数及切换序列；
- 车辆级 observation 数、唯一观测边数；
- 总累计旋转量；
- 按配置角速度换算的 nominal rotation time。

总旋转量：

```text
360° × scan_sessions
+ Σ(每次 Recovery 中每辆非 Scanner 车辆的 |Δθ|)
```

nominal time 只是基于角速度的换算，不是硬件实测时间。

失败场景不会被静默删除。主成本之一是：

```text
failure-aware scan sessions =
    actual scan sessions, if success
    H + 1, otherwise
```

其中 `H=max_scan_sessions`。默认 `H=12` 来自当前六车/双相位几何上限，而不是任意的大数。报告还保存多个 H 下的敏感性点；failure-aware 指标是“成功—成本复合效用”，不能单独解释成纯扫描效率。

报告同时包含：

- 所有场景统计；
- successful-only 补充统计；
- V2−V1 场景级配对差；
- percentile paired bootstrap 95% CI；
- V2 胜/平/负计数；
- 成功率四格表和 exact McNemar 检验。

原始 Scan/Recovery/rotation 在失败场景中可能因为“更早失败”而更小，因此只把**双方均成功的同场景配对**用于纯效率比较；各方法自己的 successful-only 均值和全场景原始成本只作为描述性数据。

## 9. 输出文件

每次标准实验生成：

```text
manifest.json             schema、源码、配置、场景和各结果文件 SHA-256
resolved_config.json      解析后的全部参数
scenes.jsonl              每个场景的 seed、位置和初始朝向
sessions.jsonl            每一轮完整状态、观测、候选、D/C/F/Score、Recovery
trial_metrics.csv         每个方法、每个场景的指标
paired_comparison.csv     每个场景的 V2−V1 差
summary.json              完整汇总与统计检验
summary.csv               精简汇总表
failures.jsonl            所有失败试验，不丢弃
summary.svg               无第三方绘图库的结果图
scene_0001.svg            首个场景及两种方法的观测图/Scanner 路径
```

### 仓库内附带的代表性结果

为避免把数十 MB 的逐轮日志提交到 Git，本仓库只保留两组已报告实验的
manifest、解析后配置、汇总 CSV/JSON/SVG，以及各一张代表性场景 SVG。
`sessions.jsonl`、`scenes.jsonl`、`failures.jsonl`、逐 trial/配对明细 CSV 和
冗余 PNG 均未随仓库附带；manifest 仍作为原始完整实验的来源记录，因此会列出
这些未打包产物及其校验值。按上面的命令重新运行即可生成完整结果集。

## 10. 测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

当前测试覆盖：坐标变换、入射角/距离边界、Scanner 初始朝向不影响连续扫描可见性、V1 最远选择、V2 手算分数、Recovery 成功、Recovery 周期终止、方法状态隔离、随机种子复现、CLI 输出和覆盖保护。

## 11. 当前结论边界

当前 D/C/F Score 的表现必须由结果决定，不能预设 V2 一定优于 V1。若锁定验证的配对 CI 跨 0，应报告为“尚无稳定提升”，然后在新的 development 数据上修改特征定义，而不是继续在测试集上调权。

下一项最有价值的 Score 改动，是加入候选位置的“预计未覆盖可视区域”或其他 Expected Information Gain 代理；这应作为新的 V2.1，与这里冻结的 V1/V2 保持可区分版本。
