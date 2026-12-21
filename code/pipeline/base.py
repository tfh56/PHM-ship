# -*- coding: utf-8 -*-
"""共享基建：路径解析、配置加载、编号 CSV 写出（EAAI 数据可用性规范）。"""
import os, json, hashlib
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def cfg():
    with open(os.path.join(ROOT, 'config', 'pipeline.yaml'), encoding='utf-8') as f:
        return yaml.safe_load(f)

def opath(prefix, name):
    C = cfg()
    d = os.path.join(ROOT, C['paths']['out_dir'])
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f'{prefix}_{name}.csv')

def rpath(*segs):
    return os.path.join(ROOT, *segs)

def wcsv(df: pd.DataFrame, prefix: str, name: str, note: str = '') -> str:
    """编号 CSV 写出 + 侧车说明（PROVENANCE：来源/脚本/参数/时间）。"""
    p = opath(prefix, name)
    df.to_csv(p, index=False)
    meta = {
        'file': os.path.basename(p), 'rows': int(len(df)), 'cols': list(df.columns),
        'note': note, 'script': _caller(), 'package_root': ROOT,
    }
    with open(p + '.prov', 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f'  → {os.path.basename(p)}  ({len(df)} 行)')
    return p

def _caller():
    import inspect
    try:
        return os.path.basename(inspect.stack()[2].filename)
    except Exception:
        return '?'

def manifest_add(item: dict, key='manifest'):
    p = opath('00', key)
    rows = []
    if os.path.exists(p):
        rows = json.load(open(p, encoding='utf-8'))
    rows.append(item)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

def md5(path, n=8):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:n]
