# -*- coding: utf-8 -*-
"""P03 两阶段告警净化（论文 §3.2, Eq.(1)）
阶段一（统计）: never-fired / always-on(>0.95) / <5 切片
阶段二（语义）: 运行状态模式词 → 非故障信号
输出: 03_funnel.csv（漏斗: 阶段/规则/Δ数量/Δ占比/示例/家族/标签）
      04_kept_channels.csv（保留集 K*）
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

def load_matrix():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    return z['A'], z['channels'].tolist()

def classify_semantic(ch, patterns):
    n = ch.split('/alarm_')[-1]
    return any(p in n for p in patterns)

def main():
    C = cfg()
    A, channels = load_matrix()
    al_idx = [i for i, c in enumerate(channels) if '/alarm_' in c]
    n0 = len(al_idx)
    cens = pd.read_csv(rpath(C['paths']['out_dir'], '01_channel_census.csv'))
    cen = cens.set_index('channel')
    S = C['purification']['statistical']
    P = C['purification']['semantic_patterns']

    kept, removed = set(al_idx), []
    def rm(idx_list, stage, rule, label):
        out = []
        for i in idx_list:
            ch = channels[i]
            fam = cen.loc[ch, 'family'] if ch in cen.index else 'other'
            out.append({'channel': ch, 'family': fam, 'stage': stage,
                        'rule': rule, 'stage_label': label})
        removed.extend(out)
        return [i for i in idx_list if i not in {r['ch_i'] for r in [{**o, 'ch_i': channels.index(o['channel'])} for o in out]}]

    # 阶段一：统计
    idx_never = [i for i in kept if cen.loc[channels[i], 'fires'] == 0]
    kept = [i for i in kept if i not in idx_never]
    for i in idx_never:
        removed.append({'channel': channels[i], 'family': cen.loc[channels[i], 'family'],
                        'stage': 'statistical', 'rule': 'never fired', 'stage_label': 'statistical'})
    idx_always = [i for i in kept if cen.loc[channels[i], 'activity_rate'] > S['always_on_rate']]
    kept = [i for i in kept if i not in idx_always]
    for i in idx_always:
        removed.append({'channel': channels[i], 'family': cen.loc[channels[i], 'family'],
                        'stage': 'statistical', 'rule': 'always on (>0.95)', 'stage_label': 'statistical'})
    idx_few = [i for i in kept if cen.loc[channels[i], 'fires'] < S['min_fires']]
    kept = [i for i in kept if i not in idx_few]
    for i in idx_few:
        removed.append({'channel': channels[i], 'family': cen.loc[channels[i], 'family'],
                        'stage': 'statistical', 'rule': f'<{S["min_fires"]} slices (<63 s)', 'stage_label': 'statistical'})
    # 阶段二：语义
    idx_sem = [i for i in kept if classify_semantic(channels[i], P)]
    kept = [i for i in kept if i not in idx_sem]
    for i in idx_sem:
        removed.append({'channel': channels[i], 'family': cen.loc[channels[i], 'family'],
                        'stage': 'semantic', 'rule': 'mode/status pattern', 'stage_label': 'semantic'})

    # 漏斗表
    funnel = []
    rules = [
        ('raw', 'alarm channels (raw)', n0, ''),
        ('statistical', 'never fired', sum(1 for r in removed if r['rule'] == 'never fired'), 'never fired'),
        ('statistical', 'always on', sum(1 for r in removed if r['rule'].startswith('always')), 'always on'),
        ('statistical', 'few fires (<63 s)', sum(1 for r in removed if r['rule'].startswith('<')), 'few fires'),
        ('semantic', 'mode/status indicators', sum(1 for r in removed if r['rule'] == 'mode/status pattern'), 'semantic'),
        ('kept', 'purified set K*', len(kept), ''),
    ]
    run = n0
    for stage, rule, n, lbl in rules:
        if stage in ('statistical', 'semantic'):
            d = n; run -= d
        else:
            d = 0
        funnel.append({'stage': stage, 'rule': rule, 'count': n,
                       'delta_count': d,
                       'delta_pct_of_raw': round(100.0 * d / n0, 1),
                       'remaining': run if stage != 'raw' else n0})
    wcsv(pd.DataFrame(funnel), '03', 'funnel', f'673→{len(kept)} 净化漏斗; 论文§3.2')
    kdf = pd.DataFrame([{'channel': channels[i], 'family': cen.loc[channels[i], 'family'],
                         'fires': int(cen.loc[channels[i], 'fires']),
                         'activity_rate': float(cen.loc[channels[i], 'activity_rate'])} for i in kept])
    kdf = kdf.sort_values(['family', 'channel'])
    wcsv(kdf, '04', 'kept_channels', f'K* = {len(kept)} 通道; 家族分布 ' +
         str(kdf.family.value_counts().to_dict()))
    wcsv(pd.DataFrame(removed), '04', 'removed_channels', f'移除 {len(removed)} 通道明细')
    manifest_add({'step': 'p03', 'raw': n0, 'kept': len(kept),
                  'removed': len(removed), 'removed_pct': round(100 * len(removed) / n0, 1)})
    print(f'P03 完成: {n0} → {len(kept)}（移除 {100*len(removed)/n0:.1f}%）')
    return kept, channels

if __name__ == '__main__':
    main()
