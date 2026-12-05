"""[EXPLORATORY, registration Q22 'body maps'] Location-agnostic cadence from every IMU.

Generic detector (one rule for all 13 sensors, defined here before any V2 body-map result was seen):
  per annotated walking bout (GeneralEvent == 'Walk', >= 3 s), acceleration norm -> band-pass
  0.5–4 Hz -> unbiased autocorrelation -> first dominant peak in a period window fixed by anatomy:
    trunk/head (LowerBack, Xiphoid, Forehead): STEP period in [0.33, 1.0] s -> cadence = 60/T
    limbs (wrists, thighs, shanks, ankles, feet): STRIDE period in [0.66, 2.0] s -> cadence = 120/T
  participant×session×task cadence = bout-duration-weighted mean.
Reference cadence = 120 / mean walkway stride time (all reference strides of the trial).
Usage: cadence_bodymap.py <csv_dir> <proc_dir_with_ref> <out_csv> [n_jobs]
"""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy import signal

FS = 100.0
SENSORS = ["LowerBack", "Xiphoid", "Forehead", "R_Wrist", "L_Wrist", "R_MidLatThigh", "L_MidLatThigh",
           "R_LatShank", "L_LatShank", "R_Ankle", "L_Ankle", "R_DorsalFoot", "L_DorsalFoot"]
TRUNK = {"LowerBack", "Xiphoid", "Forehead"}
B, A = signal.butter(4, [0.5, 4.0], btype="band", fs=FS)


def bouts(ev, min_s=3.0):
    w = (ev == "Walk").astype(int); e = np.diff(np.r_[0, w, 0])
    on, off = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
    return [(a, b) for a, b in zip(on, off) if (b - a) / FS >= min_s]


def period(x, lo, hi):
    x = x - x.mean(); n = len(x)
    ac = np.correlate(x, x, "full")[n - 1:] / np.arange(n, 0, -1)
    ac /= ac[0] if ac[0] > 0 else 1
    i0, i1 = int(lo * FS), min(int(hi * FS), n - 1)
    if i1 <= i0 + 2:
        return np.nan
    seg = ac[i0:i1]; pk, pr = signal.find_peaks(seg, prominence=0.05)
    if len(pk) == 0:
        return np.nan
    j = pk[np.argmax(seg[pk])]
    return (i0 + j) / FS


def one(args):
    path, proc = args
    stem = Path(path).stem; sid, task = stem.split("_", 1)
    pid = sid.split("s")[0] if "s" in sid[3:] else sid; ses = int(sid[len(pid) + 1:]) if sid != pid else 1
    cols = ["GeneralEvent"] + [f"{s}_Acc_{a}" for s in SENSORS for a in "XYZ"]
    try:
        df = pd.read_csv(path, usecols=lambda c: c in cols, low_memory=False)
    except Exception:
        return []
    ev = df["GeneralEvent"].astype(str).values; bts = bouts(ev)
    rf = Path(proc) / "ref" / f"{stem}.csv.gz"
    if not rf.exists():
        return []
    ref = pd.read_csv(rf); ref = ref[ref.stride_time.between(0.4, 3.0)]
    if len(ref) < 4 or not bts:
        return []
    r_cad = 120.0 / ref.stride_time.mean(); rows = []
    for s in SENSORS:
        c = [f"{s}_Acc_{a}" for a in "XYZ"]
        if not set(c) <= set(df.columns):
            continue
        acc = df[c].astype(float).interpolate(limit=5).values; norm = np.linalg.norm(acc, axis=1)
        vals, wts = [], []
        for a, b in bts:
            seg = norm[a:b]
            if np.isnan(seg).mean() > 0.1:
                continue
            seg = signal.filtfilt(B, A, np.nan_to_num(seg, nan=np.nanmean(seg)))
            if s in TRUNK:
                T = period(seg, 0.33, 1.0); cad = 60.0 / T
            else:
                T = period(seg, 0.66, 2.0); cad = 120.0 / T
            if np.isfinite(cad):
                vals.append(cad); wts.append(b - a)
        if vals:
            rows.append(dict(pid=pid, session=ses, task=task, sensor=s, W_cadence=np.average(vals, weights=wts),
                             R_cadence=r_cad, n_bouts=len(vals)))
    return rows


def main():
    csv_dir, proc, out = sys.argv[1:4]; nj = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    files = [str(p) for p in Path(csv_dir).glob("*.csv") if p.stem.split("_", 1)[1] in ("SelfPace", "HurriedPace")]
    with ProcessPoolExecutor(nj) as ex:
        res = list(ex.map(one, [(f, proc) for f in files]))
    pd.DataFrame([r for rr in res for r in rr]).to_csv(out, index=False); print("rows", sum(len(r) for r in res))


if __name__ == "__main__":
    main()
