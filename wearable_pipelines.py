"""Wearable (W) stride parameters — pre-registered configurations (osf.io/2vqfd, Q12).

LB  lower-back (L4/L5) IMU  -> mobgap 1.2.0 MobilisedPipelineImpaired blocks
FT  bilateral dorsal-foot IMUs -> gaitmap 2.5.2 + gaitmap_mad 2.5.2
IN  Moticon insoles -> total-force threshold (5% of task max, >= 40 ms)

Gait sequences = annotated walking bouts (GeneralEvent == 'Walk'), not mobgap's GSD.
Units: Xsens acc m/s^2, gyr rad/s -> converted to deg/s for both libraries.
Axis mapping (Xsens sensor frame -> library sensor frame) is a pipeline-development choice made on
V1 only and frozen at `pipeline-freeze`; see LB_AXES / FT handled by gaitmap's own alignment.
"""
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
FS = 100.0


def _patch_gaitmap_for_pandas3():
    """gaitmap 2.5.2 passes read-only arrays (pandas>=3 copy-on-write) to scipy Rotation.apply.
    Numerically identical patch: hand scipy a writable copy. No algorithmic change."""
    import gaitmap.utils.rotations as R
    from gaitmap.utils.consts import SF_ACC, SF_GYR

    def _rotate_sensor(data, rotation):
        data = data.copy()
        if rotation is None:
            return data
        data[SF_GYR] = rotation.apply(np.array(data[SF_GYR].to_numpy(), dtype=float, copy=True))
        data[SF_ACC] = rotation.apply(np.array(data[SF_ACC].to_numpy(), dtype=float, copy=True))
        return data
    R._rotate_sensor = _rotate_sensor


def _patch_gaitmap_for_scipy117():
    """scipy >= 1.15 requires angles of shape (N, n_axes) in Rotation.from_euler; gaitmap_mad's
    ForwardDirectionSignAlignment passes a 1-D array for a single-axis sequence. Reshape only;
    numerically identical."""
    import gaitmap_mad.preprocessing.sensor_alignment._forward_direction_alignment as fda
    from scipy.spatial.transform import Rotation as _R

    class _Rot(_R):
        @classmethod
        def from_euler(cls, seq, angles, degrees=False):
            a = np.asarray(angles, dtype=float)
            if len(seq) == 1 and a.ndim == 1 and a.size > 1:
                a = a[:, None]
            return _R.from_euler(seq, a, degrees=degrees)
    fda.Rotation = _Rot


for _p in (_patch_gaitmap_for_pandas3, _patch_gaitmap_for_scipy117):
    try:
        _p()
    except Exception:        # library missing / API changed: fail later, visibly
        pass
RAD2DEG = 180.0 / np.pi

# Xsens MTw on L4/L5: X up, Y left, Z backward (case top facing out). mobgap sensor frame:
# x = inferior->superior, y = medio-lateral (pointing right), z = posterior->anterior.
LB_AXES = {"x": ("X", 1.0), "y": ("Y", -1.0), "z": ("Z", -1.0)}


def walk_bouts(df, min_len_s=1.0):
    """Contiguous GeneralEvent == 'Walk' segments as (start, end) sample indices."""
    w = (df["GeneralEvent"].astype(str) == "Walk").values.astype(int)
    e = np.diff(np.r_[0, w, 0])
    on, off = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
    return [(a, b) for a, b in zip(on, off) if (b - a) / FS >= min_len_s]


def imu_frame(df, sensor, axes=None):
    """Return mobgap/gaitmap sensor-frame dataframe (acc_x..gyr_z) for one Xsens sensor."""
    axes = axes or {"x": ("X", 1.0), "y": ("Y", 1.0), "z": ("Z", 1.0)}
    out = {}
    for lib_ax, (xs_ax, sgn) in axes.items():
        out[f"acc_{lib_ax}"] = sgn * df[f"{sensor}_Acc_{xs_ax}"].astype(float).values
        out[f"gyr_{lib_ax}"] = sgn * df[f"{sensor}_Gyr_{xs_ax}"].astype(float).values * RAD2DEG
    o = pd.DataFrame(out)[["acc_x", "acc_y", "acc_z", "gyr_x", "gyr_y", "gyr_z"]]
    return o.interpolate(limit=5).bfill().ffill()


# ----------------------------------------------------------------------------- LB (mobgap)
def lb_strides(df, height_m, axes=LB_AXES):
    from mobgap.utils.conversions import to_body_frame
    from mobgap.initial_contacts import IcdIonescu, IcdHKLeeImproved
    from mobgap.laterality import LrcUllrich
    from mobgap.cadence import CadFromIcDetector
    from mobgap.stride_length import SlZijlstra
    sensor_height = 0.53 * height_m            # Mobilise-D convention when not measured
    sf = imu_frame(df, "LowerBack", axes)
    bf = to_body_frame(sf)
    rows = []
    for gs, (a, b) in enumerate(walk_bouts(df)):
        seg = bf.iloc[a:b].reset_index(drop=True)
        try:
            ics = IcdIonescu().detect(seg, sampling_rate_hz=FS).ic_list_
            if len(ics) < 3:
                continue
            lr = LrcUllrich().predict(seg, ics, sampling_rate_hz=FS).ic_lr_list_
            sl = SlZijlstra().calculate(seg, initial_contacts=ics, sampling_rate_hz=FS,
                                        sensor_height_m=sensor_height).stride_length_per_sec_
        except Exception as ex:                                   # recorded as failure, not hidden
            rows.append(dict(gs=gs, error=repr(ex)[:120])); continue
        ic = ics["ic"].values.astype(int)
        side = lr["lr_label"].values if "lr_label" in lr else np.array(["?"] * len(ic))
        sec_c = sl.index.get_level_values(-1).values.astype(float) if len(sl) else np.array([])
        slv = sl["stride_length_m"].values if len(sl) else np.array([])
        for k in range(len(ic) - 2):                              # stride = IC_k -> IC_{k+2}
            i0, i2 = ic[k], ic[k + 2]
            mid = (i0 + i2) / 2
            L = np.interp(mid, sec_c, slv) if len(sec_c) > 1 else (slv[0] if len(slv) else np.nan)
            rows.append(dict(gs=gs, side=str(side[k])[0].upper(), ic=(a + i0) / FS,
                             ic_next=(a + i2) / FS, stride_time=(i2 - i0) / FS, stride_length=L))
    s = pd.DataFrame(rows)
    if len(s) and "stride_time" in s:
        s["gait_speed"] = s.stride_length / s.stride_time
    return s


# ----------------------------------------------------------------------------- FT (gaitmap)
def ft_strides(df):
    from gaitmap.preprocessing import sensor_alignment as sa
    from gaitmap.utils.coordinate_conversion import convert_to_fbf
    from gaitmap.stride_segmentation import BarthDtw
    from gaitmap.event_detection import RamppEventDetection
    from gaitmap.trajectory_reconstruction import StrideLevelTrajectory, RtsKalman
    from gaitmap.parameters import TemporalParameterCalculation, SpatialParameterCalculation
    data = {"left_sensor": imu_frame(df, "L_DorsalFoot"), "right_sensor": imu_frame(df, "R_DorsalFoot")}
    data = sa.align_dataset_to_gravity(data, sampling_rate_hz=FS)
    data = sa.PcaAlignment(target_axis="y", pca_plane_axis=("gyr_x", "gyr_y")).align(data).aligned_data_
    data = sa.ForwardDirectionSignAlignment().align(data, sampling_rate_hz=FS).aligned_data_
    bf = convert_to_fbf(data, left_like="left_", right_like="right_")
    dtw = BarthDtw().segment(bf, sampling_rate_hz=FS)
    ed = RamppEventDetection().detect(bf, dtw.stride_list_, sampling_rate_hz=FS)
    # registration: "RtsKalman trajectory" -> stride-level RTS Kalman (gaitmap defaults otherwise)
    tr = StrideLevelTrajectory(ori_method=None, pos_method=None, trajectory_method=RtsKalman()).estimate(
        data, ed.min_vel_event_list_, sampling_rate_hz=FS)
    temp = TemporalParameterCalculation().calculate(ed.min_vel_event_list_, sampling_rate_hz=FS)
    spat = SpatialParameterCalculation().calculate(ed.min_vel_event_list_, tr.position_, tr.orientation_,
                                                   sampling_rate_hz=FS)
    rows = []
    for sensor, side in (("left_sensor", "L"), ("right_sensor", "R")):
        ev = ed.min_vel_event_list_[sensor]; tp = temp.parameters_[sensor]; sp = spat.parameters_[sensor]
        for sid, r in ev.iterrows():
            if sid not in tp.index or sid not in sp.index:
                continue
            # min_vel strides span pre_ic -> ic (gaitmap _get_stride_time_cols); the stride's start
            # initial contact, comparable to the reference stride IC(n) -> IC(n+1), is pre_ic.
            rows.append(dict(side=side, ic=r["pre_ic"] / FS, ic_next=r["ic"] / FS,
                             stride_time=tp.loc[sid, "stride_time"],
                             stance_time=tp.loc[sid, "stance_time"], swing_time=tp.loc[sid, "swing_time"],
                             stride_length=sp.loc[sid, "stride_length"], gait_speed=sp.loc[sid, "gait_velocity"]))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- IN (insoles)
def in_strides(df, frac=0.05, min_ms=40):
    rows, contact = [], {}
    for side in "LR":
        f = df[f"{side}TotalForce"].astype(float).interpolate(limit=5).fillna(0).values
        thr = frac * np.nanmax(f)
        c = (f > thr).astype(int)
        e = np.diff(np.r_[0, c, 0]); on, off = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
        keep = (off - on) >= min_ms / 1000 * FS
        on, off = on[keep], off[keep]
        contact[side] = (on, off)
    bouts = walk_bouts(df)
    inbout = lambda i: any(a <= i < b for a, b in bouts)
    for side in "LR":
        on, off = contact[side]; o_on, o_off = contact["R" if side == "L" else "L"]
        for k in range(len(on) - 1):
            if not (inbout(on[k]) and inbout(on[k + 1])):
                continue
            st = (on[k + 1] - on[k]) / FS
            if not (0.4 <= st <= 3.0):
                continue
            both = 0
            for a, b in zip(o_on, o_off):
                lo, hi = max(a, on[k]), min(b, off[k]); both += max(0, hi - lo)
            rows.append(dict(side=side, ic=on[k] / FS, stride_time=st, stance_time=(off[k] - on[k]) / FS,
                             swing_time=st - (off[k] - on[k]) / FS,
                             double_support_pct=100 * both / (on[k + 1] - on[k])))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- matching
def match_strides(ref, wear, tol=0.15):
    """One-to-one Hungarian matching of wearable to reference strides by initial-contact time
    (registration Q12: "matched ... by initial-contact time, tolerance ±0.15 s, one-to-one").
    Side-agnostic: the wearable's own left/right label is NOT used for matching (mobgap's LrcUllrich
    inverts sides for some participants while its IC times are correct; development log 2026-12-05).
    Stride side for analysis = reference side (R_side); W_side kept to report laterality accuracy."""
    from scipy.optimize import linear_sum_assignment
    if len(ref) == 0 or len(wear) == 0 or "ic" not in wear:
        return pd.DataFrame()
    r = ref.reset_index(drop=True); w = wear.reset_index(drop=True)
    C = np.abs(r.ic.values[:, None] - w.ic.values[None, :])
    ri, wi = linear_sum_assignment(np.where(C <= tol, C, 1e6))
    out = []
    for i, j in zip(ri, wi):
        if C[i, j] <= tol:
            out.append(pd.concat([r.iloc[i].add_prefix("R_"), w.iloc[j].add_prefix("W_")]).to_dict())
    return pd.DataFrame(out)
