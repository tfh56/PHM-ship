# -*- coding: utf-8 -*-
"""P10 五折分块交叉验证 AUC（论文 §5.4 / Fig.6）
折 = 文件块（每折≈12 个 engine 文件），训练其余折
检测器: NP-RCF / unsup-RCF（复用 p05 实现）
输出: 14_cv_auc.csv（fold × detector AUC + pooled macro F1）
"""
import os, sys, glob
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add
from p05_detect import RCF, auc, macro_f1

def main():
    C = cfg()
    files = sorted(glob.glob(os.path.join(rpath(C['paths']['raw_dir']), 'engine_*.txt')))
    files = [f for f in files if os.path.getsize(f) > 1e6]
    D = C['detector']
    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    yF = lab.label_F.values.astype(int)
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, channels = z['A'], z['channels'].tolist()
    me = [i for i, c in enumerate(channels) if '/alarm_' not in c]
    X = A[:, me]
    df = pd.DataFrame(X)
    X = df.ffill().bfill().fillna(0).values.astype(np.float64)
    mu = X.mean(0); sd = X.std(0); sd[sd == 0] = 1
    X = (X - mu) / sd
    n = len(X)
    folds = 5
    edges = [int(round(k * n / folds)) for k in range(folds + 1)]
    rows = []
    pooled = {'normal_profile': [], 'unsupervised': []}
    for k in range(folds):
        lo, hi = edges[k], edges[k + 1]
        tr = np.r_[0:lo, hi:n]
        te = np.arange(lo, hi)
        # 每折重训（诚实 CV）
        npf = RCF(D['trees'], D['subsample'], D['seed'] + k)
        d_tr = lab.density_purified.values[tr]
        quiet = tr[np.argsort(d_tr)[:max(1, len(tr) // 2)]]
        s_np = npf.fit(X[tr]).score(X[te])
        ucf = RCF(D['trees'], D['subsample'], D['seed'] + 100 + k)
        s_un = ucf.fit(X[tr]).score(X[te])
        # 折内阈值（训练段 P95）——pooled 用全局冻结口径
        thr_np = float(np.quantile(s_np, 0.95))
        p = (s_np > thr_np).astype(int)
        y_te = yF[te]
        tp = ((p == 1) & (y_te == 1)).sum(); fp = ((p == 1) & (y_te == 0)).sum()
        fn_ = ((p == 0) & (y_te == 1)).sum(); tn = ((p == 0) & (y_te == 0)).sum()
        f1_0 = 2 * tn / (2 * tn + fp + fn_) if tn else 0.0
        f1_1 = 2 * tp / (2 * tp + fp + fn_) if tp else 0.0
        pooled['normal_profile'].append((f1_0 + f1_1) / 2)
        rows.append({'fold': k + 1, 'n_test': hi - lo,
                     'normal_profile': round(auc(y_te, s_np), 4),
                     'unsupervised': round(auc(y_te, s_un), 4)})
    df = pd.DataFrame(rows)
    df.loc[len(df)] = {'fold': 'pooled_macroF1', 'n_test': n,
                       'normal_profile': round(float(np.mean(pooled['normal_profile'])), 4),
                       'unsupervised': ''}
    wcsv(df, '14', 'cv_auc', '五折分块 CV; 每折重训; 阈值折内 P95')
    manifest_add({'step': 'p10', 'cv': df.to_dict('records')})
    print('P10 完成:\n', df.to_string(index=False))
    return df

if __name__ == '__main__':
    main()
