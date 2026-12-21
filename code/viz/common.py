# -*- coding: utf-8 -*-
"""viz/common.py — 可视化共享：双格式输出（SVG 矢量 + PNG@300dpi EAAI）+ 数据 CSV 落盘"""
import os, sys, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
OUT = os.path.join(ROOT, 'viz', 'out')
DOUT = os.path.join(ROOT, 'data', 'out')

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.titlesize': 10,
    'axes.labelsize': 9, 'legend.fontsize': 8, 'figure.dpi': 150,
    'svg.fonttype': 'none',   # SVG 文本保持可编辑（矢量规范）
    'axes.spines.top': False, 'axes.spines.right': False,
})

def save(fig, name, data_csv: pd.DataFrame = None, note=''):
    """图: fig<N>_<name>.svg(矢量) + .png(300dpi)；数据: t<N>_<name>.csv"""
    os.makedirs(OUT, exist_ok=True)
    svg = os.path.join(OUT, f'fig{name}.svg')
    png = os.path.join(OUT, f'fig{name}.png')
    fig.savefig(svg, bbox_inches='tight')
    fig.savefig(png, dpi=300, bbox_inches='tight')
    plt.close(fig)
    if data_csv is not None:
        cp = os.path.join(OUT, f't{name}.csv')
        data_csv.to_csv(cp, index=False)
        with open(cp + '.prov', 'w', encoding='utf-8') as f:
            json.dump({'figure': f'fig{name}', 'rows': len(data_csv), 'note': note}, f, ensure_ascii=False, indent=1)
    print(f'  → fig{name}.svg/.png' + (f' + t{name}.csv ({len(data_csv)}行)' if data_csv is not None else ''))
