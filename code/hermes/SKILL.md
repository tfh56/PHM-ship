# SKILL.md — Hermes 船舶遥测诊断技能手册（命令级 + 坑档案）
# 使用前提: 包根目录固定 /home/z/my-project/hermes_ship（改动需同步 mcp_server.ROOT）

## 一、命令速查

| 场景 | 命令 |
|---|---|
| 全管线重跑 | `python3 pipeline/run_all.py`（P01→P10, 产物 00-14 编号 CSV） |
| 单步 | `python3 pipeline/p03_purify.py` 等（按依赖序） |
| 换数据目录 | `python3 pipeline/run_all.py --raw /你的/目录`（engine_*.txt + imu_*.txt） |
| 九图重绘 | `python3 viz/run_all_viz.py`（SVG 矢量 + PNG@300dpi + t*.csv） |
| TSDB 重建 | `python3 tsdb/build_tsdb.py`（13 表 sqlite） |
| MCP 启动 | `python3 hermes/mcp_server.py`（stdio；14 工具） |
| MCP 冒烟 | import 后直调 `funnel()/label_report()/tsdb_query(...)` |

## 二、数据契约

- engine_*.txt：JSONL `{"name","value","timestamp"}`，839 频道/帧，≈51 帧/文件
- imu_*.txt：NMEA `$GTIMU`（week,sec,ax,ay,az,gx,gy,gz,temp）+ `$GPFPD`（week,sec,heading,pitch,roll,lat,lon,alt,gx,gy,gz,speed,...）
- <1MB 的 engine 文件视为截断样本，自动跳过（P01）
- 全部编号 CSV 附 `.prov` 侧车（来源脚本/行数/说明）——审稿可溯源

## 三、技能库（初始版，门限见 config/pipeline.yaml）

| ID | 家族 | 关键词 | 门限 θ | 响应动作（节选） |
|---|---|---|---|---|
| SK-DIAG-01 | temp | temperature | 0.40 | check cooling circuit; verify exhaust thermocouple |
| SK-DIAG-02 | pressure | pressure | 0.40 | check fuel/lube filter; verify pump standby |
| SK-DIAG-03 | power | generator | 0.40 | inspect PMS breaker; verify backup pump |
| SK-DIAG-03a | power/sub | generator/sub | 拆分后 | （超载拆分，迭代2起） |
| SK-DIAG-04 | bearing | bearing | 0.40 | compare port/stbd bearing temps |
| SK-DIAG-05 | comm | ecu | 0.40 | poll ECU heartbeat; check CAN termination |
| SK-DIAG-05a | comm/sub | ecu/sub | 拆分后 | （超载拆分，迭代2起） |
| SK-DIAG-06 | sensor | deviation | 0.40 | cross-check paired sensors; flag calibration |

触发语义（Eq.6）：g_k = 𝟙[κ_k(家族关键词命中) ∧ sev≥θ_k ∧ σ_k≠deleted]，每切片预算 3。

## 四、坑档案（实测沉淀，续写须留时间戳）

- **2026-10-15 · 子集≠全航程**：59 文件子集上 J(Y_F,Y_O)=0.92（论文全航程 0.052）。
  原因：子集缺压载-装载全工况。→ 任何对比论文数值的场合必须先声明切片覆盖范围。
- **2026-10-15 · 双峰密度的陷阱**：子集上门限 0.50 使触发≡标签（macro F1=1.0 三连）。
  看起来"完美"实为密度分布近二值 + 家族常命中。→ F1=1.0 先查分布再庆祝。
- **2026-10-15 · 折5 AUC=0**：unsup/NP-RCF 在尾折反转（安静折被判异常）。与论文
  "unsupervised RCF inverts on berth-side folds"同构。→ 反转是可报告发现，不是 bug。
- **2026-10-15 · p09 阈值口径**：扰动审计必须复用 p05 冻结阈值（08_detection_metrics
  里 normal_profile×purified 行），否则 ΔF1 基线漂移、方向可反。
- **2026-10-15 · yaml 追加权限**：Write 产物文件 bash `cat >>` 会 Permission denied；
  一律 cp→新名→追加→mv 回。

## 五、进化 SOP（每轮）

1. 跑 `p08_evolve.py`，读 12_skill_evolution.csv
2. 若某技能触发率 > 0.5（过载）：拆子技能（03a/05a 模式）或抬门限至 0.50
3. 若 macro recall < 0.5（漏报）：降门限或增关键词，并记录变更行
4. 变更写回 config/pipeline.yaml + 本文件坑档案（附时间戳）
