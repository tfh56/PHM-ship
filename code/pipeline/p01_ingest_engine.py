# -*- coding: utf-8 -*-
"""P01 柴油机 JSONL 摄入 → 12.5s 切片宽表 + 频道普查（论文 §3.1, §5.1）
输入: data/raw/engine_YYYYMMDD-HHMMSS.txt  每行 {"name","value","timestamp"}
输出: 01_channel_census.csv（839 频道普查: 类型/触发数/活跃率/家族）
      slices_engine.npz（宽矩阵 alarm + measure）+ 01_slice_index.csv
用法: python p01_ingest_engine.py [--raw data/raw]
"""
import os, sys, glob, json, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add, md5

def main(raw=None):
    C = cfg()
    raw = raw or rpath(C['paths']['raw_dir'])
    files = sorted(glob.glob(os.path.join(raw, 'engine_*.txt')))
    #files = [f for f in files if os.path.getsize(f) > 1e6]  # 跳过截断样本
    assert files, f'raw 下未发现 engine_*.txt: {raw}'
    print(f'P01 摄入 {len(files)} 个 engine 文件')

    rows = []          # (slice_idx, ts, name, value)
    ch_first_ts, ch_last_ts = {}, {}
    for fi, fp in enumerate(files):
        frame_ts, frame_vals = None, {}
        with open(fp, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                ts, nm, v = r['timestamp'], r['name'], r['value']
                if frame_ts is None or ts != frame_ts:
                    if frame_ts is not None:
                        rows.append((len(rows), frame_ts, frame_vals))
                    frame_ts, frame_vals = ts, {}
                frame_vals[nm] = v
                if nm not in ch_first_ts:
                    ch_first_ts[nm] = ts
                ch_last_ts[nm] = ts
        if frame_ts is not None:
            rows.append((len(rows), frame_ts, frame_vals))
        if (fi + 1) % 12 == 0:
            print(f'  文件 {fi+1}/{len(files)} 累计帧 {len(rows)}')
    # 展开宽矩阵
    channels = sorted(ch_first_ts)
    chidx = {c: i for i, c in enumerate(channels)}
    A = np.zeros((len(rows), len(channels)), dtype=np.float32)   # 全频道（含测量）
    ts_arr = np.array([r[1] for r in rows], dtype=np.float64)
    for i, (_, _, fv) in enumerate(rows):
        for nm, v in fv.items():
            A[i, chidx[nm]] = v
    np.savez_compressed(rpath(C['paths']['out_dir'], 'slices_engine.npz'),
                        A=A, ts=ts_arr, channels=np.array(channels))
    # 频道普查
    alarm_cols = [i for i, c in enumerate(channels) if '/alarm_' in c]
    cens = []
    for i, c in enumerate(channels):
        col = A[:, i]
        fired = int((col > 0).sum())
        cens.append({
            'channel': c,
            'kind': 'alarm' if '/alarm_' in c else 'measure',
            'fires': fired,
            'activity_rate': round(float((col > 0).mean()), 4),
            'mean': round(float(col.mean()), 4) if col.any() else 0.0,
            'first_ts': ch_first_ts[c], 'last_ts': ch_last_ts[c],
        })
    df = pd.DataFrame(cens)
    fam = C['fault_families']
    def family(row):
        if row['kind'] != 'alarm':
            return ''
        n = row['channel']
        for k, kws in fam.items():
            if any(kw in n for kw in kws):
                return k
        return 'other'
    df['family'] = df.apply(family, axis=1)
    wcsv(df, '01', 'channel_census',
         f'839 频道普查；{len(files)} 文件；Δ≈{C["slicing"]["delta_s"]}s；脚本 p01')
    idx = pd.DataFrame({'slice': np.arange(len(A)), 'timestamp': ts_arr})
    wcsv(idx, '01', 'slice_index', f'{len(A)} 切片索引')
    manifest_add({'step': 'p01', 'files': len(files), 'slices': len(A),
                  'channels': len(channels), 'alarm_channels': len(alarm_cols),
                  'npz_md5': md5(rpath(C['paths']['out_dir'], 'slices_engine.npz'))})
    print(f'P01 完成: {len(A)} 切片 × {len(channels)} 频道（alarm {len(alarm_cols)}）')
    return A, ts_arr, channels

if __name__ == '__main__':
    raw = None
    if '--raw' in sys.argv:
        raw = sys.argv[sys.argv.index('--raw') + 1]
    main(raw)
