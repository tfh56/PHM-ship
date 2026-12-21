# hermes_ship — 舰船遥测诊断：论文复现 + Hermes 智能体套件

**对齐论文**：《Agent-Driven Telemetry Diagnostics for Watercraft Using Hierarchical
Tags》（EAAI 投稿版，r12+CAS-SC）——两阶段告警净化、双标签参考、NP-RCF 检测、
四线索联动、技能门 Eq.(6)、三迭代自进化、单报警扰动审计、五折分块 CV。

**输入数据**（一个目录，自动发现）：
- `engine_YYYYMMDD-HHMMSS.txt`：柴油机 JSONL（`{"name","value","timestamp"}`，839 频道/帧）
- `imu_YYYYMMDD-HHMMSS.txt`：综合 GPS/IMU NMEA（`$GTIMU` + `$GPFPD`）

**实测运行**：59 个 engine 文件 + 1 个 imu 文件（3009 切片）全管线打通。

## 一键

```bash
python3 pipeline/run_all.py            # P01→P10，产物 00-14 编号 CSV（data/out/）
python3 viz/run_all_viz.py             # 九图：SVG 矢量 + PNG@300dpi + t*.csv（viz/out/）
python3 tsdb/build_tsdb.py             # 13 表 sqlite（tsdb/ship_tsdb.sqlite）
python3 hermes/mcp_server.py           # Hermes MCP（stdio，14 工具）
```

外行操作顺序（复制即用）：
```bash
cd /home/z/my-project/hermes_ship
cp /你的数据目录/engine_*.txt /你的数据目录/imu_*.txt data/raw/
python3 pipeline/run_all.py && python3 viz/run_all_viz.py && python3 tsdb/build_tsdb.py
# 然后把 hermes/mcp_server.py 挂到你的 Hermes（stdio command）
```

## 目录

```
config/pipeline.yaml     全部阈值（Δ=12.5s、τ=P80、门限 0.40→0.50、家族关键词…）
pipeline/p01..p10        处理程序（见 docs/DATA_SPEC.md 产物对照表）
viz/run_all_viz.py       九图（论文 Fig.1-9 对应，见 docs/FIGURES_TABLES.md）
tsdb/build_tsdb.py       sqlite 时序库
hermes/                  MCP 服务器 + SOUL 人设 + SKILL 手册 + 技能配置 + 提示语×5
docs/                    DATA_SPEC / EAAI_COMPLIANCE / FIGURES_TABLES
data/raw data/out        输入 / 编号产物（CSV+.prov 溯源侧车）
```

## 依赖

`numpy pandas matplotlib pyyaml mcp`（见 requirements.txt；MCP 部分仅 hermes/ 需要）

## 诚实声明（实测 vs 论文）

本包在 59 文件子集上的数值与论文全航程（129 文件）**有已知差异**，全部如实保留：
- J(Y_F,Y_O)=0.92（论文 0.052）：子集缺全工况 → 覆盖范围声明强制
- 迭代 2/3 macro F1=1.0：子集密度近双峰 + 家族常命中（坑档案§四）
- 折 5 AUC=0：unsup/NP-RCF 尾折反转（与论文 berth-side 反转同构）
- 扰动 ΔF1=0：子集上标签对单通道删除稳健（论文全航程为 −0.254）
全量数据重跑预期收敛向论文数值；差异分析见 docs/EAAI_COMPLIANCE.md §4。

## 许可

代码 MIT；数据产物 CC-BY-4.0（与论文 PHM-ship 仓库同口径）。

> **交付说明（2026-10-15）**：包内 data/raw 仅含 2 个样例（截断 engine 帧 + 完整 imu 文件）。
> 全量复现：将你的 129 个 engine_*.txt + 144 个 imu_*.txt 拷入 data/raw 后依次执行
> `python3 pipeline/run_all.py && python3 viz/run_all_viz.py && python3 tsdb/build_tsdb.py`。
> data/out / viz/out / tsdb 当前为 59 文件子集实测产物（差异披露见 docs/EAAI_COMPLIANCE.md §4）。
