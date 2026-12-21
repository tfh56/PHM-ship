# -*- coding: utf-8 -*-
"""Hermes MCP Server — 舰船遥测诊断工具集（Model Context Protocol, stdio）
启动: python hermes/mcp_server.py            （Editorial 可配 stdio command）
     或 mcp run / python -m hermes.mcp_server

工具一览（14 个）:
  pipeline_run / pipeline_status   一键跑管线 / 读 manifest
  channel_census / funnel / kept_channels      净化漏斗
  label_report                      双标签一致性 (Jaccard)
  detection_metrics / cross_validation         检测与五折 CV
  linkage_sample / skill_status / skill_evolution / perturbation_audit
  make_figure(n)                    生成指定图（SVG+PNG+CSV）
  tsdb_query(sql)                   只读 SELECT 查询
"""
import os, sys, sqlite3, glob, json
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'viz'))

from mcp.server.fastmcp import FastMCP

mcp = FastMCP('hermes-ship-telemetry-diagnostics')

OUT = os.path.join(ROOT, 'data', 'out')
DB = os.path.join(ROOT, 'tsdb', 'ship_tsdb.sqlite')

def _csv(prefix):
    g = sorted(glob.glob(os.path.join(OUT, f'{prefix:02d}_*.csv')))
    g = [x for x in g if not x.endswith('.prov')]
    return pd.read_csv(g[0]) if g else None

def _fmt(df, n=40):
    if df is None:
        return '（无数据：先运行 pipeline_run）'
    return df.head(n).to_markdown(index=False) + (f'\n… 共 {len(df)} 行' if len(df) > n else '')

@mcp.tool()
def pipeline_run(raw_dir: str = '') -> str:
    """一键运行全部处理管线（P01-P10），产物为编号 CSV。raw_dir 缺省=包内 data/raw。"""
    import run_all
    run_all.main(raw_dir or None)
    return '管线完成，产物见 data/out/（00-14 编号 CSV + manifest）'

@mcp.tool()
def pipeline_status() -> str:
    """读取管线 manifest（各步骤参数与关键结果）。"""
    g = glob.glob(os.path.join(OUT, '00_manifest.json'))
    if not g:
        return 'manifest 不存在——先 pipeline_run'
    rows = json.load(open(g, encoding='utf-8'))
    return json.dumps(rows, ensure_ascii=False, indent=1)

@mcp.tool()
def channel_census() -> str:
    """839 频道普查（测量/告警、触发数、活跃率、故障家族）。"""
    return _fmt(_csv(1))

@mcp.tool()
def funnel() -> str:
    """两阶段告警净化漏斗（673→K*；阶段/规则/Δ数量/占比）。"""
    return _fmt(_csv(3))

@mcp.tool()
def kept_channels() -> str:
    """净化保留集 K* 明细（通道/家族/触发数）。"""
    return _fmt(_csv(4))

@mcp.tool()
def label_report() -> str:
    """双标签参考一致性报告（τ_D、Jaccard、正切片率）。"""
    df = _csv(6)
    return _fmt(df) if df is not None else '（无数据）'

@mcp.tool()
def detection_metrics() -> str:
    """部署折检测指标（RCF 两变体 × 双标签；macro F1/AUC/CI）。"""
    return _fmt(_csv(8))

@mcp.tool()
def cross_validation() -> str:
    """五折分块 CV AUC 表（含 pooled macro F1）。"""
    return _fmt(_csv(14))

@mcp.tool()
def linkage_sample(n: int = 10) -> str:
    """四线索联动样本（报警→检测→响应→触发）。n=返回行数。"""
    df = _csv(9)
    return _fmt(df, n) if df is not None else '（无数据）'

@mcp.tool()
def skill_status() -> str:
    """技能库门面（SK-DIAG-*：家族/门限/关键词/触发率）。"""
    return _fmt(_csv(11))

@mcp.tool()
def skill_evolution() -> str:
    """技能自进化三迭代（触发数/macro P/R/F1/治理策略）。"""
    return _fmt(_csv(12))

@mcp.tool()
def perturbation_audit() -> str:
    """单报警通道删除扰动审计（Δ macro F1 / 正类召回）。"""
    return _fmt(_csv(13))

@mcp.tool()
def make_figure(n: int = 1) -> str:
    """生成论文对应图 n∈1..9（SVG 矢量 + PNG@300dpi + 数据 CSV）。"""
    import run_all_viz
    fns = {i: f for i, f in zip(range(1, 10), [run_all_viz.fig1, run_all_viz.fig2, run_all_viz.fig3,
           run_all_viz.fig4, run_all_viz.fig5, run_all_viz.fig6, run_all_viz.fig7,
           run_all_viz.fig8, run_all_viz.fig9])}
    if n not in fns:
        return f'n={n} 越界（1..9）'
    fns[n]()
    d = os.path.join(ROOT, 'viz', 'out')
    return f'生成 viz/out/fig{n}_*.svg/.png 与 t{n}_*.csv'

@mcp.tool()
def tsdb_query(sql: str) -> str:
    """只读 SQL 查询（sqlite; 仅允许 SELECT/WITH）。表: slices,label_density,detector_scores,
    detection_metrics,linkage,skill_triggers,skill_status,skill_evolution,perturbation,
    cv_auc,channel_census,kept_channels,imu_slices"""
    s = sql.strip().lower()
    if not (s.startswith('select') or s.startswith('with')):
        return '仅允许 SELECT/WITH 只读查询'
    if any(k in s for k in ('insert', 'update', 'delete', 'drop', 'attach', 'pragma')):
        return '拒绝写操作'
    con = sqlite3.connect(DB)
    try:
        df = pd.read_sql_query(sql, con)
        return _fmt(df, 50)
    except Exception as e:
        return f'查询错误: {e}'
    finally:
        con.close()

if __name__ == '__main__':
    mcp.run()
