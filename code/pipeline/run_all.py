# -*- coding: utf-8 -*-
"""run_all.py — 一键编排（EAAI 可复现要求：确定性种子、编号产物、manifest）
用法: python pipeline/run_all.py [--raw data/raw]
"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import rpath, cfg, manifest_add
import p01_ingest_engine, p02_ingest_imu, p03_purify, p04_labels, p05_detect
import p06_linkage, p07_gates, p08_evolve, p09_perturb, p10_cv

def main(raw=None):
    t0 = time.time()
    steps = [('p01 engine 摄入', lambda: p01_ingest_engine.main(raw)),
             ('p02 imu 摄入', lambda: p02_ingest_imu.main(raw)),
             ('p03 两阶段净化', p03_purify.main),
             ('p04 双标签', p04_labels.main),
             ('p05 RCF 检测+评估', p05_detect.main),
             ('p06 四线索联动', p06_linkage.main),
             ('p07 技能门', p07_gates.main),
             ('p08 技能进化', p08_evolve.main),
             ('p09 扰动审计', p09_perturb.main),
             ('p10 五折CV', p10_cv.main)]
    for name, fn in steps:
        print(f'[{name}]')
        fn()
    manifest_add({'step': 'run_all', 'wall_s': round(time.time() - t0, 1)})
    print(f'✔ 全管线完成 {time.time()-t0:.1f}s — 产物见 data/out/')

if __name__ == '__main__':
    raw = None
    if '--raw' in sys.argv:
        raw = sys.argv[sys.argv.index('--raw') + 1]
    main(raw)
