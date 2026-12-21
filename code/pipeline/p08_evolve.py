# -*- coding: utf-8 -*-
"""P08 技能自进化（论文 §4.5, §5.5 — TSDB 流式三迭代）
迭代1: 初始门限 0.40, 全技能           → macro F1（过载观察）
迭代2: 门限 0.40→0.50, 拆分 SK-DIAG-03→03a / 05→05a（超载治理）
迭代3: 维持 0.50                      → 恢复
块分组: [0-3, 4-7, 8-9]（blocks_per_iter, 线性映射到切片区间）
输出: 12_skill_evolution.csv（迭代/切片/触发/macro P/R/F1/治理动作）
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

SUBSK = {'SK-DIAG-03': 'SK-DIAG-03a', 'SK-DIAG-05': 'SK-DIAG-05a'}

def macro_prf(y, p):
    out = []
    for cls in (0, 1):
        tp = int(((p == cls) & (y == cls)).sum())
        fp = int(((p == cls) & (y != cls)).sum())
        fn = int(((p != cls) & (y == cls)).sum())
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        out.append((pr, rc, f1))
    return out

def main():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, channels = z['A'], z['channels'].tolist()
    kept = pd.read_csv(rpath(C['paths']['out_dir'], '04_kept_channels.csv'))
    kcols = list(kept.channel); kidx = [channels.index(c) for c in kcols]
    fam_of = dict(zip(kept.channel, kept.family))
    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    dF = lab.density_purified.values; yF = lab.label_F.values.astype(int)
    n = len(dF)
    sev = np.searchsorted(np.sort(dF), dF) / n
    blocks = C['skills']['evolution']['blocks_per_iter']   # [3,4,3]
    lift = C['skills']['evolution']['gate_lift']
    edges = np.cumsum([0] + [b / sum(blocks) for b in blocks]) * n
    edges = [int(e) for e in edges]
    skills0 = C['skills']['initial']

    rows = []
    for it in range(3):
        lo, hi = edges[it], edges[it + 1]
        gate = 0.40 if it == 0 else lift
        sk_list = list(skills0)
        if it >= 1:  # 拆分超载技能（论文: 生成器聚合技能超载 → 拆子技能）
            sk_list = []
            for sk in skills0:
                sk_list.append(sk)
                if sk['id'] in SUBSK:
                    sk_list.append({'id': SUBSK[sk['id']], 'family': sk['family'],
                                    'gate': gate, 'keyword': sk['keyword'] + '/sub'})
            for sk in sk_list:
                sk['gate'] = gate
        # 触发 + 评估（子技能计为独立触发，取任一）
        trig_any = np.zeros(hi - lo, dtype=int)
        total = 0
        for i in range(lo, hi):
            fams = {fam_of[c] for j, c in enumerate(kcols) if A[i, kidx[j]] > 0}
            fired = 0
            for sk in sk_list:
                if sk['family'] in fams and sev[i] >= sk['gate']:
                    fired += 1
            total += fired
            trig_any[i - lo] = 1 if fired > 0 else 0
        per = macro_prf(yF[lo:hi], trig_any)
        macro_p = float(np.mean([per[0][0], per[1][0]]))
        macro_r = float(np.mean([per[0][1], per[1][1]]))
        macro_f1 = float(np.mean([per[0][2], per[1][2]]))
        rows.append({'iteration': it + 1, 'slice_range': f'{lo}-{hi - 1}', 'slices': hi - lo,
                     'skills': len(sk_list), 'gate': gate, 'triggers': int(total),
                     'macro_precision': round(macro_p, 4), 'macro_recall': round(macro_r, 4),
                     'macro_f1': round(macro_f1, 4),
                     'policy': ('initial gates 0.40' if it == 0 else
                                ('gate lift 0.40→0.50 + split 03/05 (overload)' if it == 1 else 'hold 0.50'))})
    df = pd.DataFrame(rows)
    wcsv(df, '12', 'skill_evolution', f'三迭代流式进化; 块分组 {blocks}')
    manifest_add({'step': 'p08', 'iters': df.to_dict('records')})
    print('P08 完成:\n', df.to_string(index=False))
    return df

if __name__ == '__main__':
    main()
