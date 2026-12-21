# -*- coding: utf-8 -*-
"""P09 单报警扰动审计（论文 §5.6）
删除 K* 中触发率前 K 通道 → 重拟合全局密度阈值 τ_D' → 正切片重算
→ 复用已训练 NP-RCF 评分 + 冻结阈值 → Δ macro F1 / 正类召回
输出: 13_perturbation_audit.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add
from p05_detect import macro_f1

def main():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, channels = z['A'], z['channels'].tolist()
    kept = pd.read_csv(rpath(C['paths']['out_dir'], '04_kept_channels.csv')).sort_values('fires', ascending=False)
    K = C['perturbation']['top_k']
    cand = kept.head(K)
    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    sc = pd.read_csv(rpath(C['paths']['out_dir'], '07_detector_scores.csv'))
    m08 = pd.read_csv(rpath(C['paths']['out_dir'], '08_detection_metrics.csv'))
    thr05 = float(m08[(m08.variant == 'normal_profile') & (m08.label == 'purified')].threshold.iloc[0])
    p_orig = (sc.score_np.values > thr05).astype(int)  # 复用 p05 冻结阈值（同口径）
    yF = sc.label_F.values.astype(int)
    mf0, per0 = macro_f1(yF, p_orig)
    q = C['labels']['tau_quantile']

    kc = list(kept.channel)
    kidx = [channels.index(c) for c in kc]
    n = len(lab)
    n_tr = int(round(n * 0.8))
    rows = []
    for r in cand.itertuples():
        col = channels.index(r.channel)
        dF_del = np.maximum(lab.density_purified.values - (A[:, col] > 0), 0)
        tau_del = float(np.quantile(dF_del[:n_tr], q))
        yF_del = (dF_del > tau_del).astype(int)[n_tr:]
        mf1, per1 = macro_f1(yF_del, p_orig)
        rows.append({'channel': r.channel, 'family': r.family, 'fires': int(r.fires),
                     'tau_refit': round(tau_del, 3),
                     'macro_f1_orig': round(mf0, 4), 'macro_f1_deleted': round(mf1, 4),
                     'delta_f1': round(mf1 - mf0, 4),
                     'pos_recall_deleted': round(per1[1], 4)})
    df = pd.DataFrame(rows).sort_values('delta_f1')
    wcsv(df, '13', 'perturbation_audit', f'删除前 {K} 高触发通道; 阈值重拟合 P{int(q*100)}; 评分复用')
    manifest_add({'step': 'p09', 'worst_channel': df.iloc[0].channel if len(df) else '',
                  'worst_delta': float(df.iloc[0].delta_f1) if len(df) else None})
    print('P09 完成（ΔF1 最劣 5 行）:\n', df.head(5).to_string(index=False))
    return df

if __name__ == '__main__':
    main()
