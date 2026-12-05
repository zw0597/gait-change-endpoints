"""Mobilise-D CVS replication/extension — implements the OSF addendum osf.io/jzhfr (H6–H8) as registered.

Provenance: skeleton committed before any data access (13edcfd). The file mapping below was filled after
inspecting ONLY file headers and categorical/structural fields (file lists, column names, visit labels,
cohort labels, flag encoding, number of days per participant-visit) — no outcome distribution was examined.
Frozen with git tag `cvs-analysis-freeze` before the first model is fitted on real data.

Data mapping (Zenodo 21060991 V1.0.0):
  main   : Main datasets for analysis/CSV files/<COHORT>_dataset.csv — one row per participant×visit
           (participantid, cohort, visit.number t1..t5, visit.date, cvs_d_t1 [t1 rows only], proto_dev Y/N,
            n_days_w, mdsscore3, best_6mwd_distance, total_sppb_score)
  wb     : Walking Bout DMO Data/CVS-T{k}-wb-dmo.zip -> CSV, one row per walking bout
           (participantid, wbday, duration, averagestridespeed, averagestridelength, averagecadence,
            averagestrideduration, visit_date = local-midnight epoch of the bout's day, *_flag True = passes
            the Mobilise-D plausibility thresholds)
  valid days : (participantid, measurement_date) rows of Aggregated DMO Data/T{k}/cvs-T{k}-daily_agg_filtered.csv
               (its day count equals n_days_w for 98% of participant-visits)
Implementation choices not spelled out in the registration are marked [impl].

Usage: cvs_analysis.py <raw_dir_with_x> <out_dir> [--cohorts PD,MS,COPD,PFF] [--boot 1000] [--day_boot 1000]
       [--jobs 6] [--variant primary|ndays4|wb10|season|noprotodev|completers]
"""
import sys, json, argparse, warnings, zipfile, io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st   # noqa: E402

Z2 = (stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) ** 2
DMO_NAMES = {"D1": "P90 walking speed (WB>30 s)", "D2": "median walking speed (WB>10 s)",
             "D3": "median stride length (WB>10 s)", "D4": "median cadence (WB>10 s)",
             "D5": "median stride duration (WB>10 s)", "D6": "WBs per valid day", "D7": "walking duration per valid day",
             "D8": "P90 WB duration", "D9": "P90 cadence (WB>30 s)", "D10": "P90 stride length (WB>30 s)"}
WB_COLS = {"duration": "dur", "averagestridespeed": "speed", "averagestridelength": "sl",
           "averagecadence": "cad", "averagestrideduration": "sdur"}


# --------------------------------------------------------------------------------- DMOs (D1–D10)
def dmos_from_arrays(dur, speed, sl, cad, sdur, ndays, d1_threshold=30.0):
    """All arrays are the walking bouts of one participant-visit restricted to valid days."""
    def q(x, m, p):
        v = x[m & np.isfinite(x)]
        return float(np.percentile(v, p)) if v.size else np.nan
    m30, m10 = dur > d1_threshold, dur > 10
    return np.array([q(speed, m30, 90), q(speed, m10, 50), q(sl, m10, 50), q(cad, m10, 50), q(sdur, m10, 50),
                     dur.size / ndays if ndays else np.nan, np.nansum(dur) / ndays if ndays else np.nan,
                     q(dur, np.ones_like(dur, bool), 90), q(cad, dur > 30, 90), q(sl, dur > 30, 90)])


def _pv_job(args):
    """Point DMOs and within-week sampling variances (bootstrap over valid days) for one participant-visit."""
    key, days, B, seed, thr = args
    nd = len(days)
    cat = lambda idx: [np.concatenate([days[i][j] for i in idx]) for j in range(5)]
    point = dmos_from_arrays(*cat(range(nd)), nd, thr)
    if nd < 2 or B == 0:
        return key, point, np.full(10, np.nan)
    rng = np.random.default_rng(seed)
    draws = np.empty((B, 10))
    for b in range(B):
        draws[b] = dmos_from_arrays(*cat(rng.integers(0, nd, nd)), nd, thr)
    return key, point, np.nanvar(draws, axis=0, ddof=1)


# --------------------------------------------------------------------------------- data build
def _read_csv_from_zip(zpath):
    with zipfile.ZipFile(zpath) as z:
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        return z.open(name)


def load_main(raw, cohorts):
    base = Path(raw) / "x" / "main" / "Main datasets for analysis" / "CSV files"
    use = ["participantid", "cohort", "visit.number", "visit.date", "cvs_d_t1", "proto_dev", "n_days_w",
           "mdsscore3", "best_6mwd_distance", "total_sppb_score"]
    M = pd.concat([pd.read_csv(base / f"{c}_dataset.csv", usecols=use, low_memory=False) for c in cohorts], ignore_index=True)
    M["visit"] = M["visit.number"].str[1].astype(int)
    M["date"] = pd.to_datetime(M["visit.date"], errors="coerce")
    M["cvs_d"] = M.groupby("participantid").cvs_d_t1.transform(lambda s: s.max())
    t1 = M[M.visit == 1].set_index("participantid").date
    M["t"] = (M.date - M.participantid.map(t1)).dt.days / 365.25
    M = M.rename(columns={"participantid": "pid", "mdsscore3": "updrs3", "best_6mwd_distance": "sixmwd",
                          "total_sppb_score": "sppb"})
    return M[["pid", "cohort", "visit", "date", "t", "cvs_d", "proto_dev", "n_days_w", "updrs3", "sixmwd", "sppb"]]


def load_valid_days(raw):
    base = Path(raw) / "x" / "agg" / "Aggregated DMO Data"
    out = []
    for k in range(1, 6):
        f = base / f"T{k}" / f"cvs-T{k}-daily_agg_filtered.csv"
        if not f.exists():
            with zipfile.ZipFile(base / f"T{k} Aggregated DMO Data.zip") as z:
                z.extractall(base / f"T{k}")
        d = pd.read_csv(f, usecols=["participantid", "measurement_date"])
        d["visit"] = k; out.append(d)
    V = pd.concat(out, ignore_index=True); V["day"] = pd.to_datetime(V.measurement_date).dt.date
    return set(zip(V.participantid, V.visit, V.day))


def load_wb(raw, k, pids, valid):
    """Walking bouts of visit k for the given participants on valid days, flagged values removed."""
    z = Path(raw) / "x" / "wb" / "Walking Bout DMO Data" / f"CVS-T{k}-wb-dmo.zip"
    cols = ["participantid", "visit_date"] + list(WB_COLS) + [f"{c}_flag" for c in WB_COLS]
    parts = []
    for ch in pd.read_csv(_read_csv_from_zip(z), usecols=cols, chunksize=2_000_000, low_memory=False):
        ch = ch[ch.participantid.isin(pids)]
        if ch.empty:
            continue
        # [impl] day = local calendar date of the bout's day: epoch is local midnight; +12 h then UTC date
        ch["day"] = pd.to_datetime(ch.visit_date + 43200, unit="s").dt.date
        keep = [(p, k, d) in valid for p, d in zip(ch.participantid, ch.day)]
        ch = ch[keep]
        ch = ch[ch["duration_flag"].astype(str) == "True"]                 # [impl] bout length unusable -> drop bout
        for c in list(WB_COLS)[1:]:
            ch.loc[ch[f"{c}_flag"].astype(str) != "True", c] = np.nan    # implausible value -> missing
        parts.append(ch[["participantid", "day"] + list(WB_COLS)].rename(columns=WB_COLS))
    W = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    W["visit"] = k
    return W


def build(raw, cohorts, day_boot, jobs, d1_threshold=30.0, min_days=3, seed=20261205):
    M = load_main(raw, cohorts)
    M = M[(M.cvs_d == 1) & (M.n_days_w >= min_days) & M.t.notna()].copy()
    valid = load_valid_days(raw)
    rows = []
    for k in range(1, 6):
        mk = M[M.visit == k]
        W = load_wb(raw, k, set(mk.pid), valid)
        if W.empty:
            continue
        for (pid, v), g in W.groupby(["participantid", "visit"]):
            days = [tuple(gg[c].to_numpy(float) for c in ("dur", "speed", "sl", "cad", "sdur"))
                    for _, gg in g.groupby("day")]
            rows.append(((pid, v), days))
        print(f"visit {k}: {len(mk)} valid weeks, WB rows {len(W)}", flush=True)
    rng = np.random.default_rng(seed)
    args = [(key, days, day_boot, int(rng.integers(1e9)), d1_threshold) for key, days in rows]
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(_pv_job, args, chunksize=20))
    P = pd.DataFrame([dict(pid=k[0], visit=k[1], **{f"D{i+1}": p[i] for i in range(10)},
                           **{f"s2_D{i+1}": s[i] for i in range(10)}) for k, p, s in res])
    PV = M.merge(P, on=["pid", "visit"], how="inner")
    PV["month"] = PV.date.dt.month
    return PV


# --------------------------------------------------------------------------------- models
def lmm(df, y, covars=()):
    """y_it = b0 + b1 t (+ covariates) + u0 + u1 t + e, REML.
    Non-convergence rule (registration): unstructured -> diagonal -> random intercept + separate OLS slope variance."""
    import statsmodels.formula.api as smf
    from statsmodels.regression.mixed_linear_model import MixedLMParams
    d = df[["pid", "t", y] + list(covars)].dropna()
    d = d[d.groupby("pid").t.transform("count") >= 2]
    form = f"{y} ~ t" + "".join(f" + {c}" for c in covars)
    m = smf.mixedlm(form, d, groups="pid", re_formula="~t")
    for step in ("unstructured", "diagonal"):
        try:
            if step == "unstructured":
                f = m.fit(reml=True, method="lbfgs")
            else:
                f = m.fit(reml=True, method="lbfgs", free=MixedLMParams.from_components(np.ones(m.k_fe), np.eye(2)))
            if f.converged and np.all(np.isfinite(f.cov_re.values)):
                C = f.cov_re.values
                return dict(b1=float(f.fe_params["t"]), v_u0=float(C[0, 0]), v_u1=float(C[1, 1]), cov=float(C[0, 1]),
                            s2_res=float(f.scale), n=int(d.pid.nunique()), n_obs=len(d), step=step)
        except Exception:
            continue
    m0 = smf.mixedlm(form, d, groups="pid").fit(reml=True)
    sl = d.groupby("pid").apply(lambda g: np.polyfit(g.t, g[y], 1)[0] if g.t.nunique() >= 2 else np.nan).dropna()
    return dict(b1=float(m0.fe_params["t"]), v_u0=float(m0.cov_re.values[0, 0]), v_u1=float(max(sl.var(), 0)),
                cov=0.0, s2_res=float(m0.scale), n=int(d.pid.nunique()), n_obs=len(d), step="ri+ols_slope")


def components(df, y, s2samp, covars=()):
    r = lmm(df, y, covars); r["s2_samp"] = float(s2samp)
    r["s2_state"] = max(r["s2_res"] - r["s2_samp"], 0.0)
    r["state_share"] = r["s2_state"] / r["s2_res"] if r["s2_res"] > 0 else np.nan
    r["sd_state_minus_sd_slope"] = np.sqrt(r["s2_state"]) - np.sqrt(max(r["v_u1"], 0))
    t = np.array([0, 0.5, 1, 1.5, 2.0]); sxx = ((t - t.mean()) ** 2).sum()
    eff = 0.30 * abs(r["b1"])
    if eff > 0:
        r["n_two_visit"] = Z2 * 2 * (r["v_u1"] * 4 + 2 * r["s2_res"]) / (eff * 2) ** 2
        r["n_slope5"] = Z2 * 2 * (r["v_u1"] + r["s2_res"] / sxx) / eff ** 2
        r["n_slope5_halfsamp"] = Z2 * 2 * (r["v_u1"] + (r["s2_state"] + r["s2_samp"] / 2) / sxx) / eff ** 2
        r["reduction_slope_vs_two"] = 1 - r["n_slope5"] / r["n_two_visit"]
        r["reduction_halfsamp"] = 1 - r["n_slope5_halfsamp"] / r["n_slope5"]
    return r


def reliabilities(df, y, covars=()):
    t1 = df[df.visit == 1]
    s2_t1 = float(t1[f"s2_{y}"].mean())
    s2bp = max(float(t1[y].var(ddof=1)) - s2_t1, 0.0)
    r = lmm(df, y, covars)
    return dict(R_w=s2bp / (s2bp + s2_t1) if s2bp + s2_t1 > 0 else np.nan,
                R_L=r["v_u0"] / (r["v_u0"] + r["s2_res"]) if r["v_u0"] + r["s2_res"] > 0 else np.nan)


def _boot_one(args):
    PV, seed, covars = args
    rng = np.random.default_rng(seed); pids = PV.pid.unique(); ids = rng.choice(pids, len(pids), replace=True)
    g = {p: d for p, d in PV.groupby("pid")}
    Pb = pd.concat([g[p].assign(pid=f"{p}_{j}") for j, p in enumerate(ids)], ignore_index=True)
    try:
        c = components(Pb, "D1", Pb["s2_D1"].mean(), covars)
        rel = {d: reliabilities(Pb, d, covars) for d in DMO_NAMES}
        return c, rel
    except Exception:
        return None


def analyse(PV, cohort, B_boot, jobs, covars=()):
    out = {"cohort": cohort, "n_participants": int(PV.pid.nunique()), "n_pv": len(PV),
           "visits": PV.visit.value_counts().sort_index().to_dict()}
    comp = {d: components(PV, d, PV[f"s2_{d}"].mean(), covars) for d in DMO_NAMES}
    rel = {d: reliabilities(PV, d, covars) for d in DMO_NAMES}
    out["components"], out["reliability"] = comp, rel
    for c in ("updrs3", "sixmwd", "sppb"):
        if PV[c].notna().sum() > 50:
            try:
                out[f"clinical_{c}"] = components(PV.assign(**{f"s2_{c}": 0.0}), c, 0.0, covars)
            except Exception as ex:
                out[f"clinical_{c}"] = {"error": repr(ex)[:100]}
    if B_boot:
        rng = np.random.default_rng(7)
        with ProcessPoolExecutor(jobs) as ex:
            B = [b for b in ex.map(_boot_one, [(PV, int(rng.integers(1e9)), covars) for _ in range(B_boot)]) if b]
        out["n_boot_ok"] = len(B)
        q = lambda k: np.nanpercentile([b[0].get(k, np.nan) for b in B], [2.5, 97.5]).tolist()
        p = comp["D1"]
        out["H6a"] = dict(state_share=p["state_share"], ci=q("state_share"),
                          supported=bool(p["state_share"] >= 0.5 and q("state_share")[0] >= 0.40))
        out["H6b"] = dict(diff=p["sd_state_minus_sd_slope"], ci=q("sd_state_minus_sd_slope"),
                          supported=bool(q("sd_state_minus_sd_slope")[0] > 0))
        Rw = np.array([rel[d]["R_w"] for d in DMO_NAMES]); RL = np.array([rel[d]["R_L"] for d in DMO_NAMES])
        k = int(np.sum(Rw > RL))
        out["H7a"] = dict(n_Rw_gt_RL=k, n=10, p=float(stats.binomtest(k, 10, 0.5, alternative="greater").pvalue),
                          supported=bool(stats.binomtest(k, 10, 0.5, alternative="greater").pvalue < 0.05))
        bw = np.array([[b[1][d]["R_w"] for d in DMO_NAMES] for b in B]); bl = np.array([[b[1][d]["R_L"] for d in DMO_NAMES] for b in B])
        tau = stats.kendalltau(Rw, RL).statistic
        ceil = st.kendall_noise_ceiling(Rw, bw, RL, bl, n_sim=5000)
        ci = np.nanpercentile([stats.kendalltau(a, b).statistic for a, b in zip(bw, bl)], [2.5, 97.5]).tolist()
        out["H7b"] = dict(tau=float(tau), ci=ci, ceiling_median=float(np.median(ceil)),
                          ceiling_p5=float(np.percentile(ceil, 5)), decision=st.h1_decision(tau, ci, ceil))
        out["H8a"] = dict(reduction=p.get("reduction_slope_vs_two"), ci=q("reduction_slope_vs_two"),
                          supported=bool((p.get("reduction_slope_vs_two") or 0) >= 0.40))
        out["H8b"] = dict(reduction=p.get("reduction_halfsamp"), ci=q("reduction_halfsamp"),
                          supported=bool(p.get("reduction_halfsamp") is not None and p["reduction_halfsamp"] < 0.10))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("raw"); ap.add_argument("out")
    ap.add_argument("--cohorts", default="PD,MS,COPD,PFF"); ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--day_boot", type=int, default=1000); ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--variant", default="primary")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cohorts = a.cohorts.split(",")
    thr, mind = (10.0 if a.variant == "wb10" else 30.0), (4 if a.variant == "ndays4" else 3)
    cache = out / f"pv_{a.variant if a.variant in ('wb10', 'ndays4') else 'primary'}.csv.gz"
    if cache.exists():
        PV = pd.read_csv(cache, parse_dates=["date"])
    else:
        PV = build(a.raw, cohorts, a.day_boot, a.jobs, thr, mind); PV.to_csv(cache, index=False)
    covars = ()
    if a.variant == "season":
        PV["msin"], PV["mcos"] = np.sin(2 * np.pi * PV.month / 12), np.cos(2 * np.pi * PV.month / 12); covars = ("msin", "mcos")
    if a.variant == "noprotodev":
        PV = PV[PV.proto_dev.astype(str) != "Y"]
    if a.variant == "completers":
        PV = PV[PV.groupby("pid").visit.transform("nunique") == 5]
    res = {}
    for c in cohorts:
        res[c] = analyse(PV[PV.cohort == c].reset_index(drop=True), c, a.boot if c == "PD" else 0, a.jobs, covars)
        json.dump(res, open(out / f"cvs_results_{a.variant}.json", "w"), indent=1, default=float)
        print("done", c, flush=True)


if __name__ == "__main__":
    main()
