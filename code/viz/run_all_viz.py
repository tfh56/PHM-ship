# -*- coding: utf-8 -*-
"""九图可视化套件（论文 Fig.1-9 对应）— 全部 SVG 矢量 + PNG@300dpi + 数据 CSV
运行: python viz/run_all_viz.py"""
import os, sys
import numpy as np, pandas as pd
import matplotlib.patches as mpatches
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import save, DOUT, ROOT, plt

def R(n):  # 读管线编号 CSV
    import glob
    g = glob.glob(os.path.join(DOUT, f'{n:02d}_*.csv'))
    return pd.read_csv(g[0]) if g else None

CB = ['#117864', '#B03A2E', '#1F618D', '#B7950B', '#6C3483', '#7D8B77', '#AAB7B8', '#34495E']

# ── Fig.1 净化漏斗 ────────────────────────────────────────
def fig1():
    f = R(3)
    fig, (ax, axt) = plt.subplots(1, 2, figsize=(8.2, 3.4), gridspec_kw={'width_ratios': [1.1, 1]})
    stages = f[f.stage.isin(['raw', 'statistical', 'semantic'])].reset_index(drop=True)
    xs = np.arange(len(stages))
    bars = ax.bar(xs, stages.remaining, width=.55, color=[CB[3], CB[2], CB[0]])
    for x, r_ in zip(xs, stages.itertuples()):
        ax.text(x, r_.remaining + 12, f'{r_.remaining}', ha='center', fontsize=10, fontweight='bold')
        if x > 0:
            ax.annotate(f'−{int(r_.delta_count)}', (x - .5, (stages.remaining[x-1]+r_.remaining)/2),
                        fontsize=8, color=CB[1], ha='center')
    ax.set_xticks(xs); ax.set_xticklabels(stages.stage, fontsize=9)
    ax.set_ylabel('alarm channels'); ax.set_ylim(0, 760)
    ax.set_title(f'Two-stage purification ({int(stages.remaining.iloc[0])} → {int(stages.remaining.iloc[-1])})')
    axt.axis('off')
    cols = ['stage', 'rule', 'delta_count', 'delta_pct_of_raw']
    txt = f[cols].copy(); txt.columns = ['stage', 'rule', 'Δ', 'Δ%']
    tab = axt.table(cellText=txt.values.tolist(), colLabels=txt.columns.tolist(),
                    loc='center', cellLoc='left')
    tab.auto_set_font_size(False); tab.set_fontsize(7.5); tab.scale(1, 1.25)
    axt.set_title('Per-stage removal')
    save(fig, '1_funnel', f, '漏斗阶段+规则+Δ数量+占比（03_funnel）')

# ── Fig.2 三段流守恒联动（报警→检测→技能）────────────────
def fig2():
    lk = R(9); sk = R(11)
    fams_l = ['temp', 'pressure', 'power', 'bearing', 'comm']
    fam_trig = sk.groupby('family').triggers.sum()
    stage1 = [int(fam_trig.get(f, 0)) for f in fams_l]
    nresp = lk.response_thread.nunique()
    df = pd.DataFrame({'node': [f'family:{f}' for f in fams_l] + ['skill:gates', 'response:actions'],
                       'value': stage1 + [int(sk.triggers.sum()), nresp]})
    fig, ax = plt.subplots(figsize=(8.2, 3.2))
    ax.barh([2] * len(stage1), stage1, left=np.cumsum([0] + stage1[:-1]), color=CB[:5], height=.26, edgecolor='w')
    ax.barh([1], [sum(stage1)], color='#5D6D7E', height=.26, edgecolor='w')
    ax.barh([0], [nresp], color='#1F618D', height=.26, edgecolor='w')
    for i, (f, w) in enumerate(zip(fams_l, stage1)):
        if w:
            ax.text(np.cumsum([0] + stage1[:-1])[i] + w / 2, 2.14, f, ha='center', fontsize=8)
    ax.text(sum(stage1) / 2, 1.16, f'skill gates ({int(sk.triggers.sum())} triggers)', ha='center', fontsize=8.5)
    ax.text(nresp / 2, .16, f'{nresp} response actions', ha='center', fontsize=8.5)
    for i, w in enumerate(stage1):
        x = np.linspace(np.cumsum([0] + stage1[:-1])[i] + w / 2, sum(stage1) / 2, 40)
        ax.fill_between(x, 2 - .13, 1 + .13, color=CB[i], alpha=.25, lw=0)
    x = np.linspace(sum(stage1) / 2, nresp / 2, 40)
    ax.fill_between(x, 1 - .13, 0 + .13, color='#5D6D7E', alpha=.25, lw=0)
    ax.set_xlim(0, max(sum(stage1), nresp) * 1.05); ax.set_ylim(-.4, 2.6)
    ax.axis('off'); ax.set_title('Trigger-event linkage: alarm families → skill gates → responses')
    save(fig, '2_linkage_flow', df, '三段流: 家族触发→技能门→响应动作（10/09）')

# ── Fig.3 HiTAG-Diag 架构（四层）──────────────────────────
def fig3():
    layers = pd.DataFrame([
        {'layer': 'a ingest', 'role': 'JSONL/NMEA → 12.5 s slices → channel census'},
        {'layer': 'b purify+label', 'role': 'two-stage purification → K* → dual label refs Y_O/Y_F'},
        {'layer': 'c detect+route', 'role': 'RCF detectors → agent routing (four-thread linkage)'},
        {'layer': 'd evolve', 'role': 'TSDB-backed skill gates → streaming self-evolution'},
    ])
    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    for i, r_ in layers.iterrows():
        y = 3 - i
        ax.add_patch(plt.Rectangle((0.04, y - .38), 0.92, 0.76, fc=CB[i % 8] + '22', ec=CB[i % 8], lw=1.4))
        ax.text(0.09, y + .12, f'Layer ({r_.layer[0]})  {r_.layer[2:]}', fontsize=10, fontweight='bold')
        ax.text(0.09, y - .18, r_.role, fontsize=8.5, color='#333')
        if i < 3:
            ax.annotate('', (0.5, y - .44), (0.5, y - .58), arrowprops=dict(arrowstyle='-|>', color='#555'))
    # 侧栏: 技能库
    ax.add_patch(plt.Rectangle((0.70, 0.1), 0.26, 2.9, fc='#F2F3F4', ec='#999', lw=1, ls='--'))
    ax.text(0.83, 2.8, 'skill library', ha='center', fontsize=9, fontweight='bold')
    for j, s_ in enumerate(['SK-DIAG-01 temp', 'SK-DIAG-02 pressure', 'SK-DIAG-03 power',
                            'SK-DIAG-04 bearing', 'SK-DIAG-05 comm', 'SK-DIAG-06 sensor']):
        ax.text(0.72, 2.55 - j * .38, s_, fontsize=7.8, family='monospace')
    ax.set_xlim(0, 1); ax.set_ylim(-.1, 3.6); ax.axis('off')
    ax.set_title('HiTAG-Diag overall architecture')
    save(fig, '3_architecture', layers, '四层架构+技能库（配置驱动）')

# ── Fig.4 24h 标签分歧 ────────────────────────────────────
def fig4():
    lab = R(5)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.2, 3.6), sharex=True)
    t = lab.timestamp - lab.timestamp.iloc[0]
    a1.plot(t / 3600, lab.density_all, lw=.7, color=CB[1], label='$d(t)$ all 673')
    a1.plot(t / 3600, lab.density_purified, lw=.7, color=CB[2], label='$d(t)$ K$^*$ purified')
    a1.axhline(lab.tau_all.iloc[0], ls='--', lw=.8, color=CB[1]); a1.axhline(lab.tau_purified.iloc[0], ls=':', lw=.8, color=CB[2])
    a1.set_ylabel('alarm density'); a1.legend(loc='upper right'); a1.set_title('24 h label divergence: densities and thresholds')
    a2.step(t / 3600, lab.label_O, lw=.6, color=CB[1], where='mid', label='$Y_O$')
    a2.step(t / 3600, lab.label_F, lw=.6, color=CB[0], where='mid', label='$Y_F$')
    a2.set_ylabel('label'); a2.set_xlabel('voyage time (h)'); a2.set_yticks([0, 1]); a2.legend(loc='upper right')
    save(fig, '4_divergence', lab[['slice', 'density_all', 'density_purified', 'label_O', 'label_F']],
         '逐切片密度+双标签（05）')

# ── Fig.5 净化对检测器的影响 ──────────────────────────────
def fig5():
    m = R(8)
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    variants = m.variant.unique().tolist(); labels = m.label.unique().tolist()
    w = .35
    for i, v in enumerate(variants):
        vals = [float(m[(m.variant == v) & (m.label == l)].macro_f1.iloc[0]) for l in labels]
        ax.bar(np.arange(len(labels)) + (i - .5) * w, vals, w, label=v, color=CB[i])
        for j, val in enumerate(vals):
            ax.text(j + (i - .5) * w, val + .01, f'{val:.3f}', ha='center', fontsize=8)
    ax.set_xticks(np.arange(len(labels))); ax.set_xticklabels([f'labels = {l}' for l in labels])
    ax.set_ylabel('macro F$_1$'); ax.set_ylim(0, .65); ax.legend()
    ax.set_title('Purification effect on detectors (deployment fold)')
    save(fig, '5_purify_effect', m, '08_detection_metrics 主行')

# ── Fig.6 五折交叉验证 AUC ───────────────────────────────
def fig6():
    import glob
    g = glob.glob(os.path.join(DOUT, '14_cv_*.csv'))
    if not g:
        print('  [fig6] 14_cv CSV 不存在，先跑 v06 扩展')
        return
    cv = pd.read_csv(g[0])
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    det = cv.columns[2:]
    for i, d in enumerate(det):
        ax.plot(cv.fold, cv[d], 'o-', color=CB[i % 8], label=d)
    ax.set_xlabel('fold'); ax.set_ylabel('AUC'); ax.set_ylim(0, 1.05)
    ax.set_xticks(cv.fold); ax.legend(fontsize=7.5)
    ax.set_title('Five-fold cross-validated AUC by detector and fold')
    save(fig, '6_cv_auc', cv, '五折 AUC（14）')

# ── Fig.7 技能自进化 ──────────────────────────────────────
def fig7():
    e = R(12)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.2, 3.2))
    a1.bar(e.iteration, e.triggers, color=CB[:3], width=.6)
    for r_ in e.itertuples():
        a1.text(r_.iteration, r_.triggers + 40, str(int(r_.triggers)), ha='center', fontsize=9)
    a1.set_xticks(e.iteration); a1.set_xlabel('iteration'); a1.set_ylabel('skill triggers')
    a1.set_title('(a) triggers per iteration')
    a2.plot(e.iteration, e.macro_f1, 'o-', color=CB[2], lw=1.6)
    for r_ in e.itertuples():
        a2.annotate(f'{r_.macro_f1:.3f}', (r_.iteration, r_.macro_f1), textcoords='offset points',
                    xytext=(6, 6), fontsize=8.5)
    a2.set_xticks(e.iteration); a2.set_ylim(0, 1.12); a2.set_xlabel('iteration'); a2.set_ylabel('macro F$_1$')
    a2.set_title('(b) streaming macro F$_1$')
    a2.annotate('gate 0.40→0.50\n+ skill split', (2, e.macro_f1.iloc[1] - .18), fontsize=7.5,
                ha='center', color=CB[1])
    save(fig, '7_skill_evolution', e, '12_skill_evolution')

# ── Fig.8 技能触发日晕图 ─────────────────────────────────
def fig8():
    st = R(11)
    tr = R(10)
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    ax.set_aspect('equal')
    # 内环: 家族触发占比；外环: fired vs unfired
    tot = st.triggers.sum()
    inner = st[st.triggers > 0]
    a0 = 90
    for r_ in inner.itertuples():
        span = 360 * r_.triggers / tot
        ax.add_patch(mpatches.Wedge((0, 0), 1.0, a0 - span, a0, width=.38,
                               fc=CB[list(inner.skill).index(r_.skill) % 8] + 'CC', ec='w', lw=1.5))
        if span > 12:
            ang = np.deg2rad(a0 - span / 2)
            ax.text(0.8 * np.cos(ang), 0.8 * np.sin(ang), r_.skill.replace('SK-DIAG-', ''),
                    rotation=a0 - span / 2 - 90 if a0 - span / 2 < 270 else a0 - span / 2 + 90,
                    ha='center', va='center', fontsize=8)
        a0 -= span
    # 外环: 全切片触发/未触发
    fired = int(tr.triggered.sum())
    for span, color, lab in [(360 * fired / len(tr), CB[2], 'fired'),
                             (360 * (len(tr) - fired) / len(tr), '#D5D8DC', 'silent')]:
        ax.add_patch(mpatches.Wedge((0, 0), 1.42, a0 - span, a0, width=.4, fc=color + 'AA', ec='w', lw=1.5))
        ang = np.deg2rad(a0 - span / 2)
        ax.text(1.2 * np.cos(ang), 1.2 * np.sin(ang), f'{lab}\n{int(span / 3.6):.0f}%', ha='center', fontsize=8.5)
        a0 -= span
    ax.set_xlim(-1.6, 1.6); ax.set_ylim(-1.6, 1.6); ax.axis('off')
    ax.set_title(f'Hierarchical-tag sunburst of skill triggers (n={len(tr):,} slice×skill)')
    save(fig, '8_sunburst', st, '技能触发日晕（11）')

# ── Fig.9 扰动审计 ────────────────────────────────────────
def fig9():
    a = R(13)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 3.4))
    ch = a.channel.str.split('/').str[-1].str.replace('alarm_', '')
    short = [c[:38] + '…' if len(c) > 38 else c for c in ch]
    y = np.arange(len(a))
    a1.barh(y, a.delta_f1, color=[CB[1] if v < 0 else CB[0] for v in a.delta_f1])
    a1.set_yticks(y); a1.set_yticklabels(short, fontsize=6.5)
    a1.axvline(0, color='k', lw=.8); a1.set_xlabel('Δ macro F$_1$ (delete channel)')
    a1.set_title('(a) per-channel Δ macro F$_1$')
    a2.scatter(a.fires, a.pos_recall_deleted, s=28, c=CB[4])
    a2.set_xlabel('channel fires (subset voyage)'); a2.set_ylabel('positive recall after deletion')
    a2.set_title('(b) positive recall vs channel usage')
    a2.grid(alpha=.25)
    save(fig, '9_perturbation', a, '13_perturbation_audit')

def main():
    print('VIZ 九图:')
    for i, fn in enumerate([fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8, fig9], 1):
        try:
            fn()
        except Exception as e:
            print(f'  ✘ fig{i}: {type(e).__name__}: {e}')

if __name__ == '__main__':
    main()
