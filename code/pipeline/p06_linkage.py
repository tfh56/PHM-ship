# -*- coding: utf-8 -*-
"""P06 四线索联动表（论文 §3.4: 报警→检测→响应→触发）
每个正切片（部署折内）: 触发频道(K*)→家族 | 检测线索(RCF 评分episode) | 响应动作 | 技能 ID
输出: 09_sample_linkage.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

SKMAP = {'temp': 'SK-DIAG-01', 'pressure': 'SK-DIAG-02', 'power': 'SK-DIAG-03',
         'bearing': 'SK-DIAG-04', 'comm': 'SK-DIAG-05', 'sensor': 'SK-DIAG-06'}

def main():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, ts, channels = z['A'], z['ts'], z['channels'].tolist()
    kept = pd.read_csv(rpath(C['paths']['out_dir'], '04_kept_channels.csv'))
    fam_of = dict(zip(kept.channel, kept.family))
    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    sc = pd.read_csv(rpath(C['paths']['out_dir'], '07_detector_scores.csv'))
    acts = C['linkage']['response_actions']
    kcols = list(kept.channel)
    kidx = [channels.index(c) for c in kcols]

    n = len(lab); n_tr = int(round(n * 0.8))
    rows = []
    for r in sc.itertuples():
        sl = int(r.slice)
        firing = [kcols[j] for j, i in enumerate(kidx) if A[sl, i] > 0]
        if not firing:
            continue
        fams = sorted({fam_of[c] for c in firing})
        top = sorted(firing, key=lambda c: -A[sl, channels.index(c)])[:3]
        for fam in fams[:1]:   # 主家族线索
            skill = SKMAP.get(fam, 'SK-DIAG-06')
            rows.append({
                'slice': sl, 'timestamp': r.timestamp,
                'alarm_thread': '; '.join(top),                    # 报警线索
                'detection_thread': f'NP-RCF score={r.score_np:.3f} (thr fixed)',  # 检测线索
                'response_thread': acts.get(fam, 'inspect'),       # 响应线索
                'trigger_thread': skill,                            # 触发线索（技能）
                'label_F': int(r.label_F),
            })
    df = pd.DataFrame(rows)
    wcsv(df, '09', 'sample_linkage', f'{len(df)} 联动样本; 四线索: alarm→detect→respond→trigger')
    manifest_add({'step': 'p06', 'linkage_rows': len(df)})
    print(f'P06 完成: {len(df)} 条四线索联动')
    return df

if __name__ == '__main__':
    main()
