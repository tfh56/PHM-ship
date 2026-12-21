# -*- coding: utf-8 -*-
"""P07 技能触发门（论文 §4.4 Eq.(6)）
g_k(s_t) = 𝟙[κ_k(a*) ∧ sev(s_t) ≥ θ_k ∧ σ_k ≠ deleted]
κ_k: 家族关键词出现在触发频道; sev: 密度分位; θ_k: 门限(初始 0.40)
输出: 10_skill_triggers.csv（逐切片×技能触发）, 11_skill_status.csv（技能门面）
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

FAM2SK = {'temp': 'SK-DIAG-01', 'pressure': 'SK-DIAG-02', 'power': 'SK-DIAG-03',
          'bearing': 'SK-DIAG-04', 'comm': 'SK-DIAG-05', 'sensor': 'SK-DIAG-06'}

def main():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, channels = z['A'], z['channels'].tolist()
    kept = pd.read_csv(rpath(C['paths']['out_dir'], '04_kept_channels.csv'))
    kcols = list(kept.channel)
    kidx = [channels.index(c) for c in kcols]
    fam_of = dict(zip(kept.channel, kept.family))
    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    dF = lab.density_purified.values
    yF = lab.label_F.values.astype(int)
    n = len(dF)
    # sev: 全程密度分位（0-1）
    sev = np.searchsorted(np.sort(dF), dF) / n
    skills = C['skills']['initial']
    budget = C['gates'].get('response_budget', 3)
    rows = []
    for i in range(n):
        firing = {kcols[j]: A[i, kidx[j]] for j in range(len(kidx)) if A[i, kidx[j]] > 0}
        fams = {fam_of[c] for c in firing}
        fired = []
        for sk in skills:
            kappa = sk['family'] in fams
            g = int(kappa and sev[i] >= sk['gate'])
            rows.append({'slice': i, 'skill': sk['id'], 'family': sk['family'],
                         'kappa': int(kappa), 'sev': round(float(sev[i]), 3),
                         'gate': sk['gate'], 'triggered': g})
            if g:
                fired.append(sk['id'])
        # 过载预算：保留 sev 最高家族的技能
        if len(fired) > budget:
            keep = set(sk['id'] for sk in skills if sk['family'] in fams) & set(fired)
            for r_ in rows[-len(skills):]:
                if r_['triggered'] and r_['skill'] not in keep:
                    r_['triggered'] = 0
    df = pd.DataFrame(rows)
    wcsv(df, '10', 'skill_triggers', f'Eq.(6) 门触发; {len(skills)} 技能 × {n} 切片; 预算 {budget}')
    # 技能门面
    st = []
    for sk in skills:
        sub = df[(df.skill == sk['id'])]
        trig = int(sub.triggered.sum())
        agree = ((sub.triggered.values == 1) == (yF == 1))
        st.append({'skill': sk['id'], 'family': sk['family'], 'gate': sk['gate'],
                   'keyword': sk['keyword'], 'triggers': trig,
                   'trig_rate': round(trig / n, 4)})
    sdf = pd.DataFrame(st)
    wcsv(sdf, '11', 'skill_status', '技能库门面（初始门限 0.40）')
    manifest_add({'step': 'p07', 'total_triggers': int(df.triggered.sum())})
    print(f'P07 完成: 总触发 {int(df.triggered.sum())}')
    print(sdf.to_string(index=False))
    return df

if __name__ == '__main__':
    main()
