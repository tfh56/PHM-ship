# -*- coding: utf-8 -*-
"""P05 特征工程 + RCF 检测器 + 部署折评估（论文 §4.2 Eq.(4), §5.1, §5.3）
特征: 166 测量频道（前向填充缺失）
检测: 批式 Random Cut Forest（100 树 × 512 切片子采样，随机切割按值域加权）
评分: s(x)=2^{-E[h(x)]/c_ψ},  c_ψ=2(ln(ψ-1)+γ)-2(ψ-1)/ψ  (Eq.(4))
变体: unsupervised(全训练切片) / normal_profile(最安静一半)
评估: 尾部 20% = 部署折(≈blocks 7-8); macro F1/AUC + 10k bootstrap CI
输出: 07_detector_scores.csv, 08_detection_metrics.csv
"""
import os, sys, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

GAMMA = 0.5772156649

def c_psi(psi):
    return 2.0 * (math.log(psi - 1) + GAMMA) - 2.0 * (psi - 1) / psi

class RCF:
    """Random Cut Forest — 论文 Eq.(4) 的忠实最小实现（numpy，确定性种子）。"""
    def __init__(self, trees=100, subsample=512, seed=42):
        self.trees, self.subsample, self.seed = trees, subsample, seed
        self.roots = []

    def _build(self, X, rng):
        n = len(X)
        node = {'n': n, 'idx': np.arange(n), 'left': None, 'right': None,
                'dim': None, 'cut': None, 'depth_cap': int(np.ceil(np.log2(max(n, 2)))) + 2}
        stack = [(node, 0)]
        while stack:
            nd, d = stack.pop()
            if nd['n'] <= 1 or d > 12:
                continue
            sub = X[nd['idx']]
            rng_ = np.minimum(sub.max(0) - sub.min(0), 1e12)
            w = np.where(rng_ <= 0, 0.0, rng_)
            if w.sum() <= 0:
                continue
            dim = int(rng.choice(len(w), p=w / w.sum()))
            lo, hi = sub[:, dim].min(), sub[:, dim].max()
            cut = float(rng.uniform(lo, hi))
            if hi - cut < 1e-12 and nd['n'] > 1:   # 防退化
                continue
            m = sub[:, dim] < cut
            if m.all() or (~m).any() == False or m.sum() == 0 or (~m).sum() == 0:
                continue
            nd['dim'], nd['cut'] = dim, cut
            nd['left'] = {'n': int(m.sum()), 'idx': nd['idx'][m], 'left': None, 'right': None, 'dim': None, 'cut': None}
            nd['right'] = {'n': int((~m).sum()), 'idx': nd['idx'][~m], 'left': None, 'right': None, 'dim': None, 'cut': None}
            stack.append((nd['left'], d + 1)); stack.append((nd['right'], d + 1))
        return node

    def fit(self, X):
        rng = np.random.default_rng(self.seed)
        n = len(X)
        m = min(self.subsample, n)
        for _ in range(self.trees):
            idx = rng.choice(n, m, replace=False)
            self.roots.append(self._build(X[idx], rng))
        self.c = c_psi(m)
        return self

    def _depth(self, root, x):
        nd, d = root, 0.0
        while nd is not None and nd['dim'] is not None:
            nd = nd['left'] if x[nd['dim']] < nd['cut'] else nd['right']
            d += 1
        # 叶子大小补偿（孤立森林惯例）
        leaf_n = nd['n'] if nd is not None and nd['n'] > 0 else 1
        if leaf_n > 1:
            d += 2.0 * (math.log(leaf_n - 1) + GAMMA) if leaf_n > 2 else 0.0
        return d

    def score(self, X):
        H = np.zeros(len(X))
        for root in self.roots:
            for i, x in enumerate(X):
                H[i] += self._depth(root, x)
        E_h = H / len(self.roots)
        return 2.0 ** (-E_h / self.c)

def macro_f1(y, p):
    out = []
    for cls in (0, 1):
        tp = int(((p == cls) & (y == cls)).sum())
        fp = int(((p == cls) & (y != cls)).sum())
        fn = int(((p != cls) & (y == cls)).sum())
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        out.append(2 * pr * rc / (pr + rc) if pr + rc else 0.0)
    return float(np.mean(out)), out

def auc(y, s):
    y = np.asarray(y); s = np.asarray(s)
    order = np.argsort(s)
    ranks = np.empty(len(s)); ranks[order] = np.arange(1, len(s) + 1)
    pos = y == 1
    if pos.sum() == 0 or (~pos).sum() == 0:
        return float('nan')
    return float((ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * (~pos).sum()))

def main():
    C = cfg()
    D = C['detector']; E = C['evaluation']
    z = np.load(rpath(C['paths']['out_dir'], 'slices_engine.npz'), allow_pickle=True)
    A, ts, channels = z['A'], z['ts'], z['channels'].tolist()
    meas = [i for i, c in enumerate(channels) if '/alarm_' not in c]
    X = A[:, meas]
    # 前向填充（首行后向填充）
    df_ = pd.DataFrame(X).ffill().bfill()
    X = df_.values.astype(float)
    mu, sd = X[:int(len(X)*0.8)].mean(0), X[:int(len(X)*0.8)].std(0) + 1e-9
    Xs = (X - mu) / sd
    n = len(Xs)
    n_tr = int(n * (1 - C['evaluation'].get('bootstrap_frac', 0.2)))
    # 统一使用 evaluation.fold 配置：尾部 20% 为部署折
    n_tr = int(round(n * 0.8))
    Xtr, Xte = Xs[:n_tr], Xs[n_tr:]

    lab = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv'))
    y_F = lab.label_F.values[n_tr:]
    y_O = lab.label_O.values[n_tr:]

    results, scores = [], {}
    for variant in D.get('variants', ['unsupervised', 'normal_profile']):
        d = pd.read_csv(rpath(C['paths']['out_dir'], '05_label_density.csv')).density_purified.values[:n_tr]
        if variant == 'normal_profile':
            quiet = d <= np.quantile(d, 0.5)   # 最安静一半
            fit_X = Xtr[quiet]
        else:
            fit_X = Xtr
        f = RCF(trees=D['trees'], subsample=D['subsample'], seed=D['seed']).fit(fit_X)
        s_te = f.score(Xte)
        thr = float(np.quantile(f.score(fit_X), 0.95))   # 训练分布 P95 冻结阈值
        p = (s_te > thr).astype(int)
        scores[variant] = (s_te, thr)
        for lname, y in (('purified', y_F), ('original', y_O)):
            mf1, per = macro_f1(y, p)
            pp = float(p[p == 1].mean()) if (p == 1).any() else 0.0
            pr_pos = per[1]
            results.append({'variant': variant, 'label': lname, 'threshold': round(thr, 4),
                            'macro_f1': round(mf1, 4), 'f1_pos': round(per[1], 4),
                            'f1_neg': round(per[0], 4), 'auc': round(auc(y, s_te), 4)})
    rdf = pd.DataFrame(results)
    # bootstrap CI（normal_profile × purified 为主行）
    rng = np.random.default_rng(E.get('bootstrap_seed', 42))
    s_te, thr = scores['normal_profile']
    p = (s_te > thr).astype(int)
    bs = []
    for _ in range(E.get('bootstrap', 10000)):
        i = rng.integers(0, len(y_F), len(y_F))
        bs.append(macro_f1(y_F[i], p[i])[0])
    lo, hi = np.quantile(bs, [0.025, 0.975])
    rdf.loc[(rdf.variant == 'normal_profile') & (rdf.label == 'purified'), 'f1_ci95'] = f'[{lo:.3f}, {hi:.3f}]'
    sdf = pd.DataFrame({'slice': np.arange(n_tr, n), 'timestamp': ts[n_tr:],
                        'score_unsup': scores['unsupervised'][0], 'score_np': s_te,
                        'label_O': y_O, 'label_F': y_F})
    wcsv(sdf, '07', 'detector_scores', f'部署折 {n-n_tr} 切片; 两变体评分')
    wcsv(rdf, '08', 'detection_metrics', 'Eq.(4) RCF; 冻结阈值 P95; 10k bootstrap CI')
    manifest_add({'step': 'p05', 'metrics': results})
    print('P05 完成:\n', rdf.to_string(index=False))
    return rdf, sdf

if __name__ == '__main__':
    main()
