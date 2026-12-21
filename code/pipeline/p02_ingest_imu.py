# -*- coding: utf-8 -*-
"""P02 综合 GPS/IMU NMEA 摄入 → 12.5s 切片聚合（论文 §5.1 综合导航源）
输入: data/raw/imu_*.txt   $GTIMU(week,sec,ax,ay,az,gx,gy,gz,temp) / $GPFPD(week,sec,heading,pitch,roll,lat,lon,alt,gx,gy,gz,speed,...)
输出: 02_imu_slices.csv（每 Δ 切片: 经纬度/SOG/艏向/姿态/加计陀螺 RMS）
      02_track.csv（航迹点，供可视化）
"""
import os, sys, glob, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import cfg, rpath, wcsv, manifest_add

def nmea_fields(line):
    if not line.startswith('$'):
        return None, None
    body = line.split('*')[0]
    parts = body.split(',')
    return parts[0].lstrip('$'), parts[1:]

def main(raw=None):
    C = cfg()
    raw = raw or rpath(C['paths']['raw_dir'])
    files = sorted(glob.glob(os.path.join(raw, 'imu_*.txt')))
    assert files, f'raw 下未发现 imu_*.txt: {raw}'
    print(f'P02 摄入 {len(files)} 个 imu 文件')
    delta = C['slicing']['delta_s']
    acc = []  # (t, typ, fields)
    for fp in files:
        with open(fp, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if not line.startswith('$G'):
                    continue
                typ, fl = nmea_fields(line)
                if typ in ('GTIMU', 'GPFPD') and len(fl) >= 10:
                    try:
                        t = float(fl[1])
                    except ValueError:
                        continue
                    acc.append((t, typ, fl))
    acc.sort(key=lambda x: x[0])
    t0 = acc[0][0]
    rows, track = [], []
    cur_bin, buf = None, []
    for t, typ, fl in acc:
        b = int((t - t0) // delta)
        if b != cur_bin:
            if buf:
                rows.append(_agg(cur_bin, buf, delta))
            cur_bin, buf = b, []
        buf.append((t, typ, fl))
    if buf:
        rows.append(_agg(cur_bin, buf, delta))
    df = pd.DataFrame(rows)
    wcsv(df, '02', 'imu_slices', f'{len(df)} 导航切片 Δ={delta}s; 源 {len(files)} 文件')
    # 航迹（GPFPD 采样点）
    tr = [(t, float(fl[7]), float(fl[8]), float(fl[13])) for t, typ, fl in acc if typ == 'GPFPD' and len(fl) > 13]
    tdf = pd.DataFrame(tr, columns=['t', 'lat', 'lon', 'speed'])
    wcsv(tdf, '02', 'track', 'GPFPD 航迹点')
    manifest_add({'step': 'p02', 'files': len(files), 'imu_slices': len(df),
                  't_span_s': round(tdf.t.max() - tdf.t.min(), 1) if len(tdf) else 0})
    print(f'P02 完成: {len(df)} 切片, 航迹 {len(tdf)} 点')
    return df

def _agg(b, buf, delta):
    imu = [fl for _, typ, fl in buf if typ == 'GTIMU']
    fpd = [fl for _, typ, fl in buf if typ == 'GPFPD']
    ax = np.array([float(f[2]) for f in imu]) if imu else np.array([np.nan])
    ay = np.array([float(f[3]) for f in imu]) if imu else np.array([np.nan])
    az = np.array([float(f[4]) for f in imu]) if imu else np.array([np.nan])
    gx = np.array([float(f[5]) for f in imu]) if imu else np.array([np.nan])
    gy = np.array([float(f[6]) for f in imu]) if imu else np.array([np.nan])
    gz = np.array([float(f[7]) for f in imu]) if imu else np.array([np.nan])
    hdg = np.array([float(f[2]) for f in fpd]) if fpd else np.array([np.nan])
    lat = np.array([float(f[7]) for f in fpd]) if fpd else np.array([np.nan])
    lon = np.array([float(f[8]) for f in fpd]) if fpd else np.array([np.nan])
    spd = np.array([float(f[13]) for f in fpd]) if fpd and len(fpd[0]) > 13 else np.array([np.nan])
    def _wrap(a):
        a = np.rad2deg(np.unwrap(np.deg2rad(a)))
        return float(np.nanmean(a)) if np.isfinite(a).any() else np.nan
    return {
        'bin': b, 'n_imu': len(imu), 'n_fpd': len(fpd),
        'lat': float(np.nanmean(lat)) if np.isfinite(lat).any() else np.nan,
        'lon': float(np.nanmean(lon)) if np.isfinite(lon).any() else np.nan,
        'sog_kn': float(np.nanmean(spd)) if np.isfinite(spd).any() else np.nan,
        'heading_deg': _wrap(hdg),
        'pitch_deg': float(np.nanmean([float(f[3]) for f in fpd])) if fpd else np.nan,
        'roll_deg': float(np.nanmean([float(f[4]) for f in fpd])) if fpd else np.nan,
        'acc_rms': float(np.sqrt(np.nanmean(ax**2 + ay**2 + az**2))),
        'gyro_rms': float(np.sqrt(np.nanmean(gx**2 + gy**2 + gz**2))),
    }

if __name__ == '__main__':
    main()
