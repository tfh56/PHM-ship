# -*- coding: utf-8 -*-
"""P04 双标签参考与一致性（论文 §3.3, Eq.(1)-(3)）
d(t)=Σ a_k(t);  τ_D=P80(d);  y(t)=𝟙[d(t)>τ_D]
Y_O: 全部 673 alarm 频道；Y_F: K* 净化集
Jaccard J(Y_F,Y_O) = |∩|/|∪|
输出: 05_label_density.csv（逐切片密度/两标签/区块）
      06_label_agreement.csv（J、正切片率、反转统计）
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

def main():
    C = cfg()
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, ts, channels = z['A'], z['ts'], z['channels'].tolist()
    kept = pd.read_csv(rpath(C['paths']['out_dir'], '04_kept_channels.csv'))
    kstar = set(kept.channel)
    al_all = [i for i, c in enumerate(channels) if '/alarm_' in c]
    al_f = [i for i, c in enumerate(channels) if c in kstar]
    d_O = (A[:, al_all] > 0).sum(axis=1).astype(float)
    d_F = (A[:, al_f] > 0).sum(axis=1).astype(float)
    q = C['labels']['tau_quantile']
    n_tr = int(0.8 * len(d_O))                     # τ 在训练段（前 80%）拟合，冻结后全航程适用
    tau = float(np.quantile(d_O[:n_tr], q))
    tau_F = float(np.quantile(d_F[:n_tr], q))
    y_O = (d_O > tau).astype(int)
    y_F = (d_F > tau_F).astype(int)
    # 区块（每 8 个文件≈408 切片为一 block，对齐论文 0-9 十块）
    n = len(A)
    nb = 10
    block = np.minimum((np.arange(n) * nb) // n, nb - 1)
    df = pd.DataFrame({
        'slice': np.arange(n), 'timestamp': ts, 'block': block,
        'density_all': d_O, 'density_purified': d_F,
        'tau_all': tau, 'tau_purified': tau_F,
        'label_O': y_O, 'label_F': y_F,
    })
    wcsv(df, '05', 'label_density', f'τ_D=P{int(q*100)}; {n} 切片')
    inter = int((y_F & y_O).sum()); union = int((y_F | y_O).sum())
    J = inter / union if union else float('nan')
    agree = pd.DataFrame([{
        'jaccard': round(J, 4), 'inter': inter, 'union': union,
        'pos_rate_O': round(float(y_O.mean()), 4), 'pos_rate_F': round(float(y_F.mean()), 4),
        'n': n, 'tau_all': tau, 'tau_purified': tau_F,
        'inversion': 'label families describe different voyages' if J < 0.15 else 'similar',
    }])
    wcsv(agree, '06', 'label_agreement', f'J={J:.3f}; 论文 §3.3 一致性')
    manifest_add({'step': 'p04', 'jaccard': round(J, 4), 'tau_all': tau, 'tau_F': tau_F,
                  'pos_O': int(y_O.sum()), 'pos_F': int(y_F.sum())})
    print(f'P04 完成: J(Y_F,Y_O)={J:.3f}, τ_all={tau}, τ_F={tau_F}, 正切片 F={int(y_F.sum())}')
    return df

if __name__ == '__main__':
    main()
