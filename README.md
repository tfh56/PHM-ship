# PHM-ship — Ship Telemetry Diagnostics Platform

A single-node Elasticsearch / Kibana / Fleet platform that collects, stores, analyses and
alerts on ship engine and IMU telemetry, paired with the **`hermes_ship`** reproduction
suite for the paper *Agent-Driven Telemetry Diagnostics for Watercraft Using Hierarchical
Tags* (EAAI submission).

The repository holds two independent parts:

| Part | Location | What it is |
|---|---|---|
| **Deployment platform** | repository root | Re-entrant installer for an Elastic Stack (Elasticsearch + Kibana + Fleet) with ingest pipelines, ML anomaly detection, Watcher alerts and an LLM diagnosis assistant |
| **`hermes_ship` research suite** | `code/` | Reference implementation and reproduction package: a 10-stage pipeline, 9 paper figures, a 13-table SQLite store and the Hermes MCP diagnostic agent |

## Badges and figures

![PHM-ship overview illustration: ship telemetry flowing through purification, detection and agent-driven diagnosis](assets/illustrations/readme-hero-banner.png)

<p>
  <a href="https://orcid.org/0009-0001-8645-3021"><img src="assets/badges/orcid-fuhua-tang.svg" alt="ORCID iD · 0009-0001-8645-3021 (Fuhua Tang)" height="30"></a>
  <a href="https://orcid.org/0009-0000-6831-7053"><img src="assets/badges/orcid-lihong-qi.svg" alt="ORCID iD · 0009-0000-6831-7053 (Lihong Qi)" height="30"></a>
  <img src="assets/badges/software-copyright.svg" alt="Software copyright registration 2026R11L3437896" height="30">
  <img src="assets/badges/zero-code-prompts.svg" alt="Zero-code prompt commands · full ship PHM lifecycle" height="30">
</p>
<p>
  <img src="assets/badges/paper-eaai.svg" alt="Paper EAAI · HiTAG-Diag" height="30">
  <img src="assets/badges/elastic-stack.svg" alt="Elastic 9.5 · ES/Kibana/Fleet" height="30">
  <img src="assets/badges/python-pipeline.svg" alt="Python 3 · P01→P10" height="30">
  <img src="assets/badges/repro-subset.svg" alt="Reproduction subset 59 engine + 1 IMU" height="30">
  <img src="assets/badges/license-mulan.svg" alt="Licence Mulan PSL v1" height="30">
</p>

The nine badges are standalone SVGs. At rest each one sweeps a highlight across itself and breathes
gently; hovering lifts and enlarges it and speeds the sweep up; pressing sinks it and sends a ripple
out from the centre. Opening any `assets/badges/*.svg` on its own gives the same three states.

### Graphical abstract

![PHM-ship graphical abstract (English)](assets/figures/graphical-abstract-en.png)

One chain end to end: telemetry sources → ingest and slicing → two-stage purification → dual labelling →
NP-RCF detection → linkage and skill gates → evolution and audit → Hermes agent → Watcher alert, with six
key metrics along the bottom.

### Infographic

![PHM-ship infographic (English)](assets/figures/infographic-en.png)

Ten deployment handlers, the data contracts, four reproduction commands, the subset-versus-paper table,
the 14 agent tools, and the identifiers and licence - six panels on a single sheet.

### Interactive overview page

Open `assets/genui/PHM-ship-可视化总览.html` in a browser: inline animated badges, a tickable stage
orchestrator, three switchable data panels, and the list of metadata fields written into the assets.
The page carries no external image dependency and works offline.

### Identifiers and licensing

- ORCID: **Fuhua Tang 0009-0001-8645-3021**; **Lihong Qi 0009-0000-6831-7053**.
- Software copyright registration: **2026R11L3437896**.
- Licence: **Mulan PSL v1** at the repository root (`MulanPSL.LICENSE`); the `code/` package states
  MIT for code and CC-BY-4.0 for data products.
- The graphical abstract, the infographic, the banner illustration and the badges all carry injected
  copyright metadata: PNG files hold `tEXt` chunks plus an XMP packet (`iTXt`), SVG files hold a
  `metadata` element and a header comment, covering title, authors, copyright, registration number
  and licence.

---

## Table of contents

- [Badges and figures](#badges-and-figures)
- [Part 1 — Platform deployment](#part-1--platform-deployment)
- [Part 2 — `hermes_ship` research suite](#part-2--hermes_ship-research-suite)
- [Data contracts](#data-contracts)
- [Repository layout](#repository-layout)
- [Licensing](#licensing)

---

## Part 1 — Platform deployment

### Requirements

- Linux host with a non-root user that has `sudo` (Elasticsearch refuses to run as root).
- `curl jq git tar openssl sudo python3`.
- 8 GB RAM or more; below that, keep `ES_HEAP=700m`.
- Network access to `artifacts.elastic.co`.

### Configure — `ship.conf`

`install.sh` and `install-and-study.sh` both read `ship.conf`; edit the file, not the scripts.

| Key | Meaning | Default |
|---|---|---|
| `ES_PORT` / `KB_PORT` / `FLEET_PORT` | Ports for Elasticsearch, Kibana, Fleet Server | `9200` / `5601` / `8220` |
| `MY_IP` | Host IP advertised to Kibana and agents | empty = auto-detect |
| `ES_PASSWORD` | Shared stack password | empty = random, written to `.credentials` |
| `ES_VERSION` | Stack version | empty = auto-detect latest, fallback `9.5.4` |
| `ES_HEAP` | Elasticsearch heap | `700m` |
| `INSTALL_DIR` | Deployment root | `$HOME/ship-elastic` |
| `INGEST_DIR` | Where the agent watches for telemetry files | empty = `$INSTALL_DIR/data/data-ingest` |
| `AGENT_BASE` | Agent install base (must sit on an ext4 partition) | `$HOME/ship-agents` |
| `GPS_LEAP_SECONDS` | Leap seconds for NMEA time conversion | `18` (set `0` if the device clock is already UTC) |
| `ENGINE_PREFIX` / `IMU_PREFIX` | Telemetry filename prefixes | `engine_` / `imu_` |
| `HOT_MONTHS` / `WARM_MONTHS` / `COLD_MONTHS` | Data lifecycle tiers, in months | `3` / `12` / `36` |
| `GLM_API_KEY` | API key for the LLM diagnosis chat | empty |

### One-click install — `install.sh`

The installer is re-entrant: it records finished stages in `.deploy_state` and resumes from
the first unfinished one.

```bash
bash install.sh            # resume from the first unfinished stage
bash install.sh --list     # print per-stage status
bash install.sh --redo 5   # force a stage to run again
```

Stage handlers defined in the script: `env`, `install`, `es`, `kibana`, `pipelines`,
`fleet_policy`, `fleet_server`, `agent`, `ml`, `done`. The default run order is
`env → install → es → kibana → pipelines → agent → ml → done`.

| Stage | Does |
|---|---|
| `env` | Checks `curl jq git tar openssl sudo python3`, installs what is missing, warns when RAM < 8 GB |
| `install` | Downloads and unpacks Elasticsearch, Kibana and Elastic Agent (idempotent) |
| `es` | Generates a self-signed CA and node certificate, writes `elasticsearch.yml`, stores keystore secrets, starts Elasticsearch and waits for health, sets the `kibana_system` password, writes `.credentials` |
| `kibana` | Copies certificates, writes `kibana.yml`, starts Kibana and waits for its status endpoint |
| `pipelines` | Creates the `engine-telemetry`, `imu-nmea` and `ship-router` ingest pipelines plus `logs-ship.*` index templates, then replays sample documents as a self-test |
| `fleet_policy` | Creates the `ship-agent-policy` and per-dataset Fleet package policies for `engine` and `imu` |
| `fleet_server` | Creates a Fleet service token and installs Fleet Server as a systemd service |
| `agent` | Installs the Elastic Agent in standalone mode with a filestream configuration, restarts the service and verifies documents reach `logs-ship.engine-default` |
| `ml` | Opens a `ship_engine_anomaly` ML job and configures a `ship-engine-anomaly-alert` Watcher |
| `done` | Prints Kibana URL, ingest directory, data streams and the service status commands |

### Step-by-step mode — `install-and-study.sh`

The same sequence as `install.sh`, but one command at a time:

- Each step prints a description and the exact command to run.
- Press Enter to execute, `s` to skip, `c` to show the command without running it, `q` to quit.
- Intended for teaching and manual acceptance where every output should be inspected.

### Runtime files

| Path | Contents |
|---|---|
| `.deploy_state` | Completed-stage markers used by the resumable installer |
| `.credentials` | Elasticsearch URL, password and Kibana URL, written with mode `600` |
| `conf/elastic-agent.yml`, `conf/engine_tpl.json`, `conf/imu_tpl.json` | Agent and index-template payloads |
| `data/logs/{es,kibana,fleet}` | Service logs |
| `data/data-ingest` | Directory the agent watches for `engine_*` and `imu_*` files |

> A `.credentials` file with placeholder values is committed in the repository for
> illustration only; treat those tokens as demo data and rotate them after any real
> deployment. Generate a fresh password by clearing `ES_PASSWORD` in `ship.conf`.

### Ingest and data streams

- The Elastic Agent uses a `filestream` input and ingests `engine_*.txt` / `engine_*.jsonl`
  and `imu_*.txt` / `imu_*.log` from `INGEST_DIR`.
- `engine` files are parsed as NDJSON into a `engine` target object; `imu` files are parsed
  by the `imu-nmea` pipeline (`$GTIMU` and `$GPFPD` `grok` patterns plus a Painless script
  that converts `week` + seconds-of-week into `@timestamp`).
- The `ship-router` pipeline dispatches documents to the `engine-telemetry` or `imu-nmea`
  pipeline; index templates cover both `ship-<dataset>-metrics*` and `logs-ship.<dataset>-*`.
- Landing data streams: `logs-ship.engine-default` and `logs-ship.imu-default`.

### Anomaly detection and alerts

- ML job `ship_engine_anomaly` (bucket span `15m`, mean detector over the `value` field
  grouped by `channel`), fed from `ship-engine-metrics*` / `logs-ship.engine-*`.
- Watcher `ship-engine-anomaly-alert` checks every 5 minutes and fires when the maximum
  anomaly score over the last 15 minutes exceeds `75`.

### Enterprise licence files

`install.sh` injects `public.key` into the bundled `x-pack-core` module and then `PUT`s
`signed-license.json` to the `_license` API. The signed licence in the repository is an
enterprise licence issued to *China Ship Science Research Center* by
*PengCheng Laboratory @ Wuxi OneTech Technology Co., Ltd*. Replace it with your own
licence before production use.

---

## Part 2 — `hermes_ship` research suite

Package root is `code/`; all commands below are run from there.

### Quick start

```bash
cd code

python3 pipeline/run_all.py        # P01 → P10, numbered CSVs 00–14 in data/out/
python3 viz/run_all_viz.py         # 9 figures: SVG + PNG@300dpi + t*.csv in viz/out/
python3 tsdb/build_tsdb.py         # 13-table SQLite at tsdb/ship_tsdb.sqlite
python3 hermes/mcp_server.py       # Hermes MCP server over stdio (14 tools)
```

Point the pipeline at your own data directory with `--raw`:

```bash
python3 pipeline/run_all.py --raw /path/to/your/telemetry
```

### Pipeline stages

| Stage | Script | Produces |
|---|---|---|
| P01 engine ingest | `pipeline/p01_ingest_engine.py` | Channel census, slice index |
| P02 IMU ingest | `pipeline/p02_ingest_imu.py` | IMU slices, track |
| P03 two-stage purification | `pipeline/p03_purify.py` | Purification funnel, kept / removed channels |
| P04 dual labels | `pipeline/p04_labels.py` | Label density, label agreement (Jaccard) |
| P05 RCF detection + evaluation | `pipeline/p05_detect.py` | Detector scores, detection metrics |
| P06 four-thread linkage | `pipeline/p06_linkage.py` | Sample linkage |
| P07 skill gates | `pipeline/p07_gates.py` | Skill triggers, skill status |
| P08 skill evolution | `pipeline/p08_evolve.py` | Three-iteration evolution log |
| P09 perturbation audit | `pipeline/p09_perturb.py` | Single-alarm perturbation audit |
| P10 five-fold block CV | `pipeline/p10_cv.py` | Cross-validation AUC |

`pipeline/run_all.py` orchestrates all ten stages, writes `manifest.json` (step `run_all`,
wall-clock seconds) and prints the total runtime.

### Numbered outputs (`data/out/`)

Every output is a numbered CSV with a `.prov` JSON provenance sidecar that records the
producing script, row count and columns.

| No. | Files | Stage |
|---|---|---|
| 00 | `manifest.json` | run_all |
| 01 | `channel_census.csv`, `slice_index.csv` | p01 |
| 02 | `imu_slices.csv`, `track.csv` | p02 |
| 03 | `funnel.csv` | p03 |
| 04 | `kept_channels.csv`, `removed_channels.csv` | p03 |
| 05 | `label_density.csv` | p04 |
| 06 | `label_agreement.csv` | p04 |
| 07 | `detector_scores.csv` | p05 |
| 08 | `detection_metrics.csv` | p05 |
| 09 | `sample_linkage.csv` | p06 |
| 10 | `skill_triggers.csv` | p07 |
| 11 | `skill_status.csv` | p07 |
| 12 | `skill_evolution.csv` | p08 |
| 13 | `perturbation_audit.csv` | p09 |
| 14 | `cv_auc.csv` | p10 |

### Figures (`viz/out/`)

`viz/run_all_viz.py` renders nine figures matching the paper's Fig. 1–9. Each figure is
delivered as an editable SVG plus a 300 dpi PNG, with a `tN_*.csv` holding the plotted data.

| Fig | File | Content |
|---|---|---|
| 1 | `fig1_funnel` | Two-stage purification funnel |
| 2 | `fig2_linkage_flow` | Alarm family → skill gate → response three-stage flow |
| 3 | `fig3_architecture` | HiTAG-Diag four-layer architecture |
| 4 | `fig4_divergence` | Density timeline and dual-label divergence |
| 5 | `fig5_purify_effect` | Effect of purification on detector variants |
| 6 | `fig6_cv_auc` | Five-fold block CV AUC |
| 7 | `fig7_skill_evolution` | Skill self-evolution across three iterations |
| 8 | `fig8_sunburst` | Skill trigger hierarchy |
| 9 | `fig9_perturbation` | Single-alarm perturbation audit |

Regenerate a single figure with
`python3 -c "import sys; sys.path[:0]=['viz','pipeline','']; import run_all_viz as V; V.fig6()"`.

### Time-series database

`tsdb/build_tsdb.py` builds `tsdb/ship_tsdb.sqlite` with 13 tables: `slices`,
`label_density`, `detector_scores`, `detection_metrics`, `linkage`, `skill_triggers`,
`skill_status`, `skill_evolution`, `perturbation`, `cv_auc`, `channel_census`,
`kept_channels`, `imu_slices`.

### Hermes diagnostic agent

`hermes/mcp_server.py` exposes a Model Context Protocol (MCP) server over stdio with 14 tools:

| Group | Tools |
|---|---|
| Pipeline | `pipeline_run`, `pipeline_status` |
| Purification | `channel_census`, `funnel`, `kept_channels` |
| Labels | `label_report` |
| Detection | `detection_metrics`, `cross_validation` |
| Linkage & skills | `linkage_sample`, `skill_status`, `skill_evolution`, `perturbation_audit` |
| Figures & data | `make_figure(n)`, `tsdb_query(sql)` |

`tsdb_query` accepts read-only `SELECT` / `WITH` statements and rejects any write keyword.
Run `python3 hermes/smoke_test.py` to exercise six of the tools without an MCP client.

Supporting assets: `hermes/SOUL.md` (agent persona and operating rules),
`hermes/SKILL.md` (command reference, skill library and a lessons-learned log), and five
prompt templates in `hermes/prompts/`.

### Requirements

```
numpy>=1.26
pandas>=2.1
matplotlib>=3.8
pyyaml>=6.0
mcp>=1.2        # only required by hermes/mcp_server.py
```

### Reproducibility and disclosed deviations

Key settings are frozen in `config/pipeline.yaml`: slice interval `Δ = 12.5 s`, label
threshold at the P80 quantile fitted on the training segment, purification rules
(never-fired / active-rate > 0.95 / fewer than 5 slices / semantic patterns), an NP-RCF
detector with `100` trees × `512` subsample and seed `20251216`, and five-fold block CV
with `10000` bootstrap resamples.

The bundled package reproduces results on a 59-file subset, which differ from the paper's
full-voyage figures. These deviations are reported rather than hidden:

| Metric | This package (59-file subset) | Paper (full voyage) |
|---|---|---|
| `J(Y_F, Y_O)` | 0.92 | 0.052 |
| Purification kept | 31 / 673 | 24 / 673 |
| NP-RCF macro F1 | 0.416 (deployment fold) | 0.635 |
| Skill evolution F1 | 0.50 → 1.00 → 1.00 | 0.834 → 0.770 → 0.846 |
| Perturbation ΔF1 | 0.000 | −0.254 |
| Fold-5 AUC | 0.000 (inverted) | berth fold 0.32–0.36 |

Whenever subset numbers are quoted, state the slice coverage (file count, slice count,
operating conditions) alongside them. Full-voyage results are expected to converge toward
the paper's values once the complete dataset is re-run. See
`docs/EAAI_COMPLIANCE.md` for the full comparison.

---

## Data contracts

### `engine_*.txt` — diesel engine telemetry (JSONL)

Each line is `{"name": "engine/xxx", "value": <float|0|1>, "timestamp": <unix>}`.

- 839 channels per frame — 166 measured values plus 673 `alarm_*` bits.
- Frame interval about 12.2 s (nominal `Δ = 12.5 s`); roughly 51 frames (10 minutes) per file.
- Files smaller than 1 MB are treated as truncated samples and skipped by P01.
- Channel names carry semantics: an `alarm_` prefix marks an alarm bit; patterns such as
  `_mode`, `_status`, `_state`, `running_status`, `local_mode`, `engage_state`,
  `control_effective`, `preheat`, `ready`, `standby`, `feedback` and `software_on_off`
  are run-state channels removed during semantic purification.

### `imu_*.txt` — combined GPS / IMU (NMEA)

- `$GTIMU,week,sec,ax,ay,az,gx,gy,gz,temp*hh`
- `$GPFPD,week,sec,heading,pitch,roll,lat,lon,alt,gx,gy,gz,speed,...*hh`
- Sentences alternate at 50 Hz; P02 aggregates them into slices that carry mean
  latitude / longitude / SOG / heading / attitude plus accelerometer and gyroscope RMS.

---

## Repository layout

```
.
├── install.sh                 # re-entrant one-click deployment
├── install-and-study.sh      # step-by-step manual deployment
├── ship.conf                  # deployment configuration
├── public.key                 # Elastic enterprise licence public key
├── signed-license.json        # signed enterprise licence
├── .credentials               # generated credentials (placeholder values committed)
├── MulanPSL.LICENSE           # Mulan PSL v1
└── code/                      # hermes_ship reproduction suite
    ├── README.md              # package-level notes
    ├── requirements.txt
    ├── config/pipeline.yaml   # all thresholds and seeds
    ├── pipeline/p01..p10      # processing stages + run_all.py
    ├── viz/run_all_viz.py     # nine figures
    ├── tsdb/build_tsdb.py     # 13-table SQLite store
    ├── hermes/                # MCP server, SOUL.md, SKILL.md, prompts/
    ├── docs/                  # DATA_SPEC, EAAI_COMPLIANCE, FIGURES_TABLES
    └── data/                  # raw inputs and numbered outputs
```

---

## Licensing

The repository currently carries two licence statements:

- Repository root: **Mulan PSL v1** (`MulanPSL.LICENSE`); the `.gitignore` header also
  notes that the ESLicenseSigner component is licensed under Mulan PSL v1.
- `code/` package: its `README.md` states the **code is MIT** and the **data products are
  CC-BY-4.0**, matching the paper's data-availability statement.

These two statements are not yet reconciled. If you intend to redistribute the project,
confirm which licence applies to which part with the maintainers first.

## AI assistance disclosure

The `code/` package states that its pipeline code, figures and documents were implemented
and generated deterministically by scripts with the aid of an AI assistant, then reviewed
by the author. Elsevier policy requires a writing-tool disclosure in the manuscript.
