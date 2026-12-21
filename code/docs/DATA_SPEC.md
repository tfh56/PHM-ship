# DATA_SPEC — 数据与产物对照（编号 CSV 契约）

## 1. 输入契约

### engine_*.txt（柴油机遥测，JSONL）
每行 `{"name": "engine/xxx", "value": <float|0|1>, "timestamp": <unix>}`。
- 帧结构：839 频道/帧（166 测量 + 673 alarm_*），帧间隔 ≈12.2s（标称 Δ=12.5s）
- 每文件 ≈51 帧（10 分钟）；<1MB 文件视为截断样本自动跳过（P01）
- 频道名即语义：`alarm_` 前缀=告警位；`_mode/_status/_state/running_status/
  local_mode/engage_state/control_effective/preheat/ready/standby/feedback/
  software_on_off`= 运行状态类（语义净化阶段剔除）

### imu_*.txt（综合 GPS/IMU，NMEA）
- `$GTIMU,week,sec,ax,ay,az,gx,gy,gz,temp*hh`
- `$GPFPD,week,sec,heading,pitch,roll,lat,lon,alt,gx,gy,gz,speed,...*hh`
- 50Hz 交替；P02 按 Δ 聚合为切片（经纬度/SOG/艏向/姿态均值 + 加计/陀螺 RMS）

## 2. 产物对照表（data/out/，全部附 .prov 溯源侧车）

| 编号 | 文件 | 生成脚本 | 论文对应 |
|---|---|---|---|
| 00 | manifest.json | run_all | —（运行留痕） |
| 01 | channel_census.csv / slice_index.csv | p01 | §3.1 频道普查 |
| 02 | imu_slices.csv / track.csv | p02 | §5.1 综合导航源 |
| 03 | funnel.csv | p03 | §3.2 / Fig.1 漏斗 |
| 04 | kept_channels.csv / removed_channels.csv | p03 | K* 保留集 |
| 05 | label_density.csv | p04 | Eq.(1)-(2) 逐切片 |
| 06 | label_agreement.csv | p04 | Eq.(3) Jaccard |
| 07 | detector_scores.csv | p05 | §4.2 / §5.3 评分 |
| 08 | detection_metrics.csv | p05 | §5.3 指标（含 CI） |
| 09 | sample_linkage.csv | p06 | §3.4 四线索 |
| 10 | skill_triggers.csv | p07 | Eq.(6) 门触发 |
| 11 | skill_status.csv | p07 | 技能门面 |
| 12 | skill_evolution.csv | p08 | §5.5 三迭代 |
| 13 | perturbation_audit.csv | p09 | §5.6 扰动审计 |
| 14 | cv_auc.csv | p10 | §5.4 五折 CV / Fig.6 |

## 3. TSDB（tsdb/ship_tsdb.sqlite，13 表）

slices / label_density / detector_scores / detection_metrics / linkage /
skill_triggers / skill_status / skill_evolution / perturbation / cv_auc /
channel_census / kept_channels / imu_slices
（索引：skill_triggers.slice、linkage.slice；MCP `tsdb_query` 仅放行 SELECT/WITH）

## 4. 关键口径（与论文一致）

- Δ=12.5s；τ_D=P80 且在**训练段**（前 80% 切片）拟合后冻结
- 净化规则：never-fired / 活跃率>0.95 / <5 切片 / 语义模式词
- RCF：100 树 × 512 子采样，s=2^{-E[h]/c_ψ}（Eq.(4)），numpy 确定性实现
- 阈值：训练段 P95（NP 与 unsup 各自冻结）；bootstrap 10k（评估切片内重采样）
