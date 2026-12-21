# -*- coding: utf-8 -*-
"""build_tsdb.py — 轻量时序库（sqlite）：切片/触发/联动/指标入库，供 Hermes MCP 查询
运行: python tsdb/build_tsdb.py
"""
import os, sys, sqlite3, glob
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'out')
DB = os.path.join(ROOT, 'tsdb', 'ship_tsdb.sqlite')

def R(prefix):
    g = sorted(glob.glob(os.path.join(OUT, f'{prefix:02d}_*.csv')))
    return g[0] if g else None

def main():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    tables = {
        'slices': R(1) and pd.read_csv(glob.glob(os.path.join(OUT, '01_slice_index.csv'))[0]),
        'label_density': R(5) and pd.read_csv(R(5)),
        'detector_scores': R(7) and pd.read_csv(R(7)),
        'detection_metrics': R(8) and pd.read_csv(R(8)),
        'linkage': R(9) and pd.read_csv(R(9)),
        'skill_triggers': R(10) and pd.read_csv(R(10)),
        'skill_status': R(11) and pd.read_csv(R(11)),
        'skill_evolution': R(12) and pd.read_csv(R(12)),
        'perturbation': R(13) and pd.read_csv(R(13)),
        'cv_auc': R(14) and pd.read_csv(R(14)),
        'channel_census': R(1) and pd.read_csv(R(1)),
        'kept_channels': R(4) and pd.read_csv(R(4)),
        'imu_slices': R(2) and pd.read_csv(R(2)),
    }
    n = 0
    for name, df in tables.items():
        if df is None:
            continue
        df.to_sql(name, con, index=False)
        n += 1
        print(f'  {name}: {len(df)} rows')
    con.execute('CREATE INDEX ix_trig_slice ON skill_triggers(slice)')
    con.execute('CREATE INDEX ix_link_slice ON linkage(slice)')
    con.commit()
    # 只读校验
    cnt = con.execute("SELECT COUNT(*) FROM skill_triggers WHERE triggered=1").fetchone()[0]
    con.close()
    print(f'✔ TSDB: {DB}（{n} 表, 触发 {cnt}）')

if __name__ == '__main__':
    main()
