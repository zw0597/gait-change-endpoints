"""Reference (R) stride parameters from raw WearGait-PD walkway cells (pre-registered, osf.io/2vqfd).

Data format (verified on NLS002_HurriedPace): 100 Hz rows; 'L/R Foot Contact' are 0/1 walkway contact
flags; Walkway_X / Walkway_Y / WalkwayPressureLevel / WalkwayFoot hold '|'-separated lists of active
cells at that instant (X = long axis, 0..383 cells; 1 cell = 1.27 cm; labels L, R, 'Other…').

Definitions (registration, Q12):
  initial contact (IC) = first contact sample of a footfall; toe-off (TO) = last contact sample + 1
  heel point = centroid of the footprint cells lying in the posterior HEEL_FRAC of the footprint
               length along the walking direction of that pass
  stride length = distance between successive ipsilateral heel points (same pass)
  stride time = IC(n+1) − IC(n), same foot, same pass; stance = TO − IC; swing = stride − stance
  double support % = (time both feet in contact within the stride) / stride time × 100
"""
import numpy as np
import pandas as pd

CELL_CM = 1.27
FS = 100.0
HEEL_FRAC = 0.15
WALKWAY_COLS = ["Time", "GeneralEvent", "ClinicalEvent", "L Foot Contact", "R Foot Contact",
                "Walkway_X", "Walkway_Y", "WalkwayPressureLevel", "WalkwayFoot"]


def _cells(series):
    return [np.array(str(v).split("|"), float) if isinstance(v, str) or not pd.isna(v) else None
            for v in series]


def footfalls(df):
    """One row per footfall: side, IC/TO sample index, footprint cells -> heel point & centroid."""
    out = []
    xs, ys = df["Walkway_X"].values, df["Walkway_Y"].values
    labs = df["WalkwayFoot"].values
    for side in "LR":
        c = np.nan_to_num(df[f"{side} Foot Contact"].values.astype(float)).astype(int)
        e = np.diff(np.r_[0, c, 0])
        on, off = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
        for a, b in zip(on, off):
            X, Y = [], []
            for i in range(a, b):
                if isinstance(xs[i], str) or not pd.isna(xs[i]):
                    xx = np.array(str(xs[i]).split("|"), float); yy = np.array(str(ys[i]).split("|"), float)
                    ll = np.array(str(labs[i]).split("|"))
                    m = ll == side
                    X.append(xx[m]); Y.append(yy[m])
            if not X:
                continue
            X, Y = np.concatenate(X), np.concatenate(Y)
            if len(X) == 0:
                continue
            out.append(dict(side=side, ic=a, to=b, X=X, Y=Y, cx=X.mean(), cy=Y.mean(),
                            xmin=X.min(), xmax=X.max()))
    f = pd.DataFrame(out).sort_values("ic").reset_index(drop=True)
    return f


def assign_passes(f, gap_s=1.5):
    """Split footfalls into passes: new pass when the time gap between consecutive footfalls exceeds
    gap_s or the direction of travel reverses. Direction from centroid progression within the pass."""
    pass_id, p = [], 0
    for i in range(len(f)):
        if i > 0:
            gap = (f.ic[i] - f.ic[i - 1]) / FS
            if gap > gap_s:
                p += 1
        pass_id.append(p)
    f = f.assign(pass_id=pass_id)
    dirs = {}
    for pid, g in f.groupby("pass_id"):
        dirs[pid] = np.sign(g.cx.iloc[-1] - g.cx.iloc[0]) if len(g) > 1 else 0.0
    f["direction"] = f.pass_id.map(dirs)
    return f


def heel_points(f):
    hx, hy = [], []
    for _, r in f.iterrows():
        L = r.xmax - r.xmin + 1
        if r.direction >= 0:        # walking towards +X: heel at the low-X end
            m = r.X <= r.xmin + HEEL_FRAC * L
        else:
            m = r.X >= r.xmax - HEEL_FRAC * L
        hx.append(r.X[m].mean()); hy.append(r.Y[m].mean())
    return f.assign(hx=hx, hy=hy)


def strides(df):
    """Stride table (one row per complete ipsilateral stride on the walkway)."""
    f = footfalls(df)
    if len(f) < 3:
        return pd.DataFrame()
    f = heel_points(assign_passes(f))
    fog = (df["ClinicalEvent"].astype(str) == "FoG").values if "ClinicalEvent" in df else np.zeros(len(df), bool)
    lc = np.nan_to_num(df["L Foot Contact"].values.astype(float)) > 0
    rc = np.nan_to_num(df["R Foot Contact"].values.astype(float)) > 0
    both = lc & rc
    rows = []
    for (pid, side), g in f.groupby(["pass_id", "side"]):
        g = g.sort_values("ic")
        if g.direction.iloc[0] == 0:
            continue
        for (_, a), (_, b) in zip(g.iloc[:-1].iterrows(), g.iloc[1:].iterrows()):
            st = (b.ic - a.ic) / FS
            if st <= 0:
                continue
            slen = np.hypot(b.hx - a.hx, b.hy - a.hy) * CELL_CM
            rows.append(dict(pass_id=pid, side=side, ic=a.ic / FS, ic_next=b.ic / FS,
                             stride_time=st, stride_length=slen / 100.0,          # metres
                             stance_time=(a.to - a.ic) / FS,
                             swing_time=st - (a.to - a.ic) / FS,
                             double_support_pct=100.0 * both[a.ic:b.ic].sum() / (b.ic - a.ic),
                             event=df["GeneralEvent"].iloc[a.ic],
                             fog=bool(fog[a.ic:b.ic].any())))     # FoG annotated within the stride
    s = pd.DataFrame(rows)
    if len(s):
        s["gait_speed"] = s.stride_length / s.stride_time
    return s


def steps(df):
    """Step length/time between consecutive contralateral footfalls (heel to heel), same pass."""
    f = footfalls(df)
    if len(f) < 2:
        return pd.DataFrame()
    f = heel_points(assign_passes(f))
    rows = []
    for pid, g in f.groupby("pass_id"):
        g = g.sort_values("ic")
        for (_, a), (_, b) in zip(g.iloc[:-1].iterrows(), g.iloc[1:].iterrows()):
            if a.side == b.side:
                continue
            rows.append(dict(pass_id=pid, side=b.side, step_time=(b.ic - a.ic) / FS,
                             step_length=abs(b.hx - a.hx) * CELL_CM / 100.0))
    return pd.DataFrame(rows)


def summarise(s, st=None):
    """Participant × task means used for G1 comparison against PKMAS."""
    out = dict(n_strides=len(s), stride_length=s.stride_length.mean(), stride_time=s.stride_time.mean(),
               gait_speed=s.gait_speed.mean(), stance_time=s.stance_time.mean(),
               swing_time=s.swing_time.mean(), double_support_pct=s.double_support_pct.mean(),
               cadence=120.0 / s.stride_time.mean(),
               stride_time_cv=100 * s.stride_time.std(ddof=1) / s.stride_time.mean(),
               stride_length_cv=100 * s.stride_length.std(ddof=1) / s.stride_length.mean())
    if st is not None and len(st):
        out.update(step_length=st.step_length.mean(), step_time=st.step_time.mean())
    return out


def load(path):
    return pd.read_csv(path, usecols=WALKWAY_COLS, low_memory=False)


if __name__ == "__main__":
    import sys
    df = load(sys.argv[1])
    s, st = strides(df), steps(df)
    print(s.groupby("side").size().to_dict(), "passes", s.pass_id.nunique())
    print({k: round(v, 3) for k, v in summarise(s, st).items()})
