# PHM-ship — 船舶遥测诊断平台（简体中文说明）

一套跑在单机（船上或岸上服务器）上的 Elasticsearch + Kibana + Fleet 平台：把船舶发动机与 IMU/GPS
遥测数据自动采集、入库、做异常检测并告警，同时给大模型诊断助理提供数据底座。仓库里另带一套论文
复现包 `hermes_ship`。

仓库分两部分：

| 部分 | 位置 | 是什么 |
|---|---|---|
| 部署平台 | 仓库根目录 | 可重入安装脚本：拉起 Elasticsearch + Kibana + Fleet，配好摄入管线、ML 异常检测、Watcher 告警与企业许可 |
| 复现套件 | `code/` | `hermes_ship`：10 阶段处理管线、9 张论文图、13 表 SQLite、Hermes MCP 诊断智能体 |

> 本次更新后，根目录原来的 README 与旧一键脚本 `run_all.sh` 已移除；安装入口改为 `install.sh` 与
> `install-and-study.sh`，两个脚本都读同一份 `ship.conf`。

---

## 一、部署平台

### 1.1 装前准备

- Linux 主机，用一个**带 sudo 的非 root** 账号（Elasticsearch 拒绝以 root 运行）。
- 需要这些命令：`curl`、`jq`、`git`、`tar`、`openssl`、`sudo`、`python3`；缺了脚本会尝试自动补装。
- 内存建议 **8 GB** 以上；不够就把 `ES_HEAP` 压到 `700m`。
- 服务器能访问 `artifacts.elastic.co` 下载安装包（装完可离线运行）。

### 1.2 配置：只改 `ship.conf`

`install.sh` 与 `install-and-study.sh` 读同一份 `ship.conf`，改配置不用动脚本。

| 配置项 | 含义 | 默认值 |
|---|---|---|
| `ES_PORT` / `KB_PORT` / `FLEET_PORT` | Elasticsearch / Kibana / Fleet Server 端口 | `9200` / `5601` / `8220` |
| `MY_IP` | 对外通告的本机 IP | 留空＝自动探测 |
| `ES_PASSWORD` | 全套件统一密码 | 留空＝自动生成随机密码，写进 `.credentials` |
| `ES_VERSION` | 套件版本 | 留空＝自动探测最新，取不到退回 `9.5.4` |
| `ES_HEAP` | Elasticsearch 堆内存 | `700m` |
| `INSTALL_DIR` | 部署根目录 | `$HOME/ship-elastic` |
| `INGEST_DIR` | 数据文件投放目录（Agent 盯这里） | 留空＝`$INSTALL_DIR/data/data-ingest` |
| `AGENT_BASE` | Agent 安装基目录（须在 ext4 分区） | `$HOME/ship-agents` |
| `GPS_LEAP_SECONDS` | NMEA 时间换算用的闰秒 | `18`（设备时钟已是 UTC 就填 `0`） |
| `ENGINE_PREFIX` / `IMU_PREFIX` | 遥测文件名前缀 | `engine_` / `imu_` |
| `HOT_MONTHS` / `WARM_MONTHS` / `COLD_MONTHS` | 数据生命周期分层（月） | `3` / `12` / `36` |
| `GLM_API_KEY` | 大模型诊断对话用的密钥 | 留空 |

### 1.3 一键部署：`install.sh`

脚本可重入：跑完的阶段记在 `.deploy_state`，重跑会自动跳过已完成的部分。

```bash
bash install.sh            # 从第一个未完成的阶段继续
bash install.sh --list     # 查看各阶段进度
bash install.sh --redo 5   # 强制重跑第 5 阶段
```

脚本内定义 10 个阶段：**1 环境检查 → 2 下载安装包 → 3 证书 + 启动 Elasticsearch → 4 Kibana →
5 摄入管线 + 索引模板 → 6 Fleet 策略 → 7 Fleet Server → 8 Agent 摄入 → 9 ML 异常检测 + 告警 →
10 部署总览**。

注意：**默认只跑其中 8 个阶段**——第 6、7 阶段（Fleet 策略与 Fleet Server）在脚本里被注释掉了，
需要时用 `bash install.sh --redo 6` / `--redo 7` 单独运行。

### 1.4 逐步人工版：`install-and-study.sh`

与一键版同一序列、同一份配置，区别是一步一停：每步先打印【说明】和【命令】，回车才执行；`s` 跳过、
`c` 只看命令不执行、`q` 退出。适合边装边核对输出，或教学、人工验收场景。

### 1.5 跑完之后

- **Kibana** 地址：`https://<本机IP>:5601`，账号 `elastic`，密码在部署根目录的 `.credentials`（权限 600）。
- 数据入口目录：`$INSTALL_DIR/data/data-ingest`。
- 两个落地数据流：`logs-ship.engine-default`、`logs-ship.imu-default`。
- ML 异常检测作业 `ship_engine_anomaly`：窗口 15 分钟，按通道分组统计 `value` 均值，数据取自
  `ship-engine-metrics*` / `logs-ship.engine-*`。
- 告警 `ship-engine-anomaly-alert`：每 5 分钟检查一次，近 15 分钟最大异常分数超过 `75` 就触发。

### 1.6 企业许可

`install.sh` 会把仓库里的 `public.key` 注入自带的 `x-pack-core` 模块，再通过 `_license` 接口把
`signed-license.json` 写进去。仓库里这份是 enterprise 版许可：签发对象 China Ship Science Research
Center，签发方 PengCheng Laboritory @Wuxi OneTech Technology Co.,Ltd.（原文拼写如此），授权上限
100 个资源单元。**正式使用前请换成你自己的许可。**

---

## 二、复现套件 `code/`

下面四条命令都在 `code/` 目录下执行。

### 2.1 四步跑通

```bash
python3 pipeline/run_all.py      # P01 → P10，在 data/out/ 产出 00–14 编号 CSV
python3 viz/run_all_viz.py       # 九张图：SVG 矢量 + PNG@300dpi + t*.csv（viz/out/）
python3 tsdb/build_tsdb.py       # 13 表 SQLite，落在 tsdb/ship_tsdb.sqlite
python3 hermes/mcp_server.py     # Hermes MCP 服务（stdio，14 个工具）
```

换成自己的数据目录：

```bash
python3 pipeline/run_all.py --raw /你的数据目录
```

### 2.2 目录与依赖

```
config/pipeline.yaml     全部阈值（Δ=12.5s、τ=P80、门限 0.40→0.50、家族关键词等）
pipeline/p01..p10        十个处理阶段 + run_all.py
viz/run_all_viz.py       九图（对应论文 Fig.1–9）
tsdb/build_tsdb.py       13 表 SQLite 时序库
hermes/                  MCP 服务器 + SOUL 人设 + SKILL 手册 + 技能配置 + 提示语×5
docs/                    DATA_SPEC / EAAI_COMPLIANCE / FIGURES_TABLES
data/raw · data/out      输入 / 编号产物（CSV 配 .prov 溯源侧车）
```

依赖：`numpy pandas matplotlib pyyaml mcp`（见 `requirements.txt`，其中 `mcp` 只有 `hermes/` 用得到）。

### 2.3 实测与论文的差异（如实保留）

本包在 **59 个 engine 文件 + 1 个 imu 文件（3009 个切片）** 的子集上打通；论文用的是全航程数据
（129 个 engine 文件）。

- `J(Y_F,Y_O) = 0.92`（论文 0.052）：子集工况覆盖不全，引用子集数值时须一并说明切片覆盖范围。
- 迭代 2、3 的 macro F1 = 1.0；折 5 的 AUC = 0（无监督 NP-RCF 尾折反转）。
- 扰动 ΔF1 = 0（论文全航程为 −0.254）。
- 全量数据重跑，预期会收敛到论文数值；差异分析见 `docs/EAAI_COMPLIANCE.md`。

---

## 三、数据格式

### 3.1 `engine_*.txt` — 柴油机遥测（JSONL）

每行形如 `{"name": "engine/xxx", "value": <数值|0|1>, "timestamp": <Unix 秒>}`。

- 每帧 **839 个通道** = 166 个模拟量 + 673 个 `alarm_*` 报警位。
- 帧间隔约 12.2 秒（名义 Δ = 12.5 秒），单文件约 51 帧（10 分钟）。
- 小于 1 MB 的文件会被 P01 当成截断样本跳过。
- 通道名带语义：`alarm_` 前缀是报警位；`_mode`、`_status`、`_state`、`running_status`、`local_mode`、
  `engage_state`、`control_effective`、`preheat`、`ready`、`standby`、`feedback`、`software_on_off`
  这类运行状态通道会在语义净化阶段被剔除。

### 3.2 `imu_*.txt` — 综合 GPS/IMU（NMEA）

- `$GTIMU,week,sec,ax,ay,az,gx,gy,gz,temp*hh`
- `$GPFPD,week,sec,heading,pitch,roll,lat,lon,alt,gx,gy,gz,speed,...*hh`

两句以 50 Hz 交替；P02 会把它们聚合成切片，带平均经纬度、对地航速、航向、姿态，以及加速度与陀螺的 RMS。

---

## 四、目录结构

```
.
├── install.sh                 可重入一键部署（读 ship.conf）
├── install-and-study.sh       逐步人工部署（读同一份 ship.conf）
├── ship.conf                  部署配置（外行改这里）
├── public.key                 企业许可公钥
├── signed-license.json        已签名的企业许可
├── .credentials               生成的凭据（仓库内为占位值，实装后请轮换）
├── MulanPSL.LICENSE           Mulan PSL v1
└── code/                      hermes_ship 复现套件
    ├── README.md              包级说明（中文）
    ├── DATA_SPEC.md           数据与产物对照
    ├── requirements.txt
    ├── config/  pipeline/  viz/  tsdb/  hermes/  docs/  data/
```

---

## 五、许可与声明

- 仓库根目录：**Mulan PSL v1**（`MulanPSL.LICENSE`）；`.gitignore` 另注明 ESLicenseSigner 组件同样按
  Mulan PSL v1 授权。
- `code/` 包：自述为**代码 MIT、数据产物 CC-BY-4.0**，与论文的数据可用性声明一致。
- 两处表述目前还没统一，二次分发前请先与维护者确认各部分的适用许可。
- `code/` 包声明：管线代码、图表与文档由脚本在 AI 助手辅助下确定性生成、作者复核；按 Elsevier 要求，
  稿件中需做写作工具披露。
