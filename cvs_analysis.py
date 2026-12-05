"""Mobilise-D CVS replication/extension — implements the OSF addendum (H6–H8) EXACTLY as registered.
Written before any CVS data value was accessed. The COLS mapping is filled after inspecting file
HEADERS only (metadata); the code is then frozen (git tag cvs-analysis-freeze) before any model is fitted.

Usage: cvs_analysis.py <cvs_extracted_dir> <out_dir> [--cohorts PD,MS,COPD,PFF] [--boot 1000]
"""
import sys, json, argparse, warnings
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st   # noqa: E402

# ---- column mapping: TO BE FILLED FROM FILE HEADERS (metadata only) BEFORE FREEZE --------------------
COLS = dict(
    wb_file=None,            # walking-bout DMO csv (inside 'Walking Bout DMO Data.zip')
    weekly_file=None,        # weekly aggregated csv (n_days_w)
    clin_file=None,          # consolidated clinical + DMO file (one row per participant per visit)
    pid=None, visit=None, cohort=None, wbday=None,
    speed="averagestridespeed", cadence="averagecadence", stride_length="averagestridelength",
    stride_duration="averagestrideduration", duration="duration",
    n_days_w="n_days_w", visit_date="visit.date", cvs_d="cvs_d", proto_dev="proto_dev",
    updrs3="mdsscore3", sixmwd=None, sppb=None,
)
VISITS = None                # mapping visit label -> nominal years (0, 0.5, 1, 1.5, 2); filled with COLS
RNG = np.random.default_rng(20261205)
Z2 = (stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) ** 2


# --------------------------------------------------------------------------------- DMOs (D1–D10)
def week_dmos(wb):
    """wb: walking bouts of ONE participant-visit (valid days only). Returns dict D1..D10."""
    long30, long10 = wb[wb.dur > 30], wb[wb.dur > 10]
    ndays = wb.day.nunique()
    q = lambda x, p: float(np.nanpercentile(x, p)) if len(x) else np.nan
    return dict(D1=q(long30.speed, 90), D2=q(long10.speed, 50), D3=q(long10.sl, 50), D4=q(long10.cad, 50),
                D5=q(long10.sdur, 50), D6=len(wb) / ndays if ndays else np.nan,
                D7=wb.dur.sum() / ndays if ndays else np.nan, D8=q(wb.dur, 90),
                D9=q(long30.cad, 90), D10=q(long30.sl, 90))


DMO_NAMES = {"D1": "P90 walking speed (WB>30 s)", "D2": "median walking speed (WB>10 s)",
             "D3": "median stride length (WB>10 s)", "D4": "median cadence (WB>10 s)",
             "D5": "median stride duration (WB>10 s)", "D6": "WBs per day", "D7": "walking duration per day",
             "D8": "P90 WB duration", "D9": "P90 cadence (WB>30 s)", "D10": "P90 stride length (WB>30 s)"}


def _boot_pv(args):
    """Within-week sampling variance of each DMO by resampling valid DAYS (1000×)."""
    key, wb, B, seed = args
    rng = np.random.default_rng(seed); days = wb.day.unique()
    if len(days) < 2:
        return key, {k: np.nan for k in DMO_NAMES}
    by = {d: wb[wb.day == d] for d in days}; draws = []
    for _ in range(B):
        pick = rng.choice(days, len(days), replace=True)
        s = pd.concat([by[d].assign(day=i) for i, d in enumerate(pick)], ignore_index=True)
        draws.append(week_dmos(s))
    D = pd.DataFrame(draws)
    return key, D.var(ddof=1).to_dict()


# --------------------------------------------------------------------------------- models
def lmm(df, y):
    """y_it = b0 + b1 t + u0 + u1 t + e. Returns fixed slope, Var(u0), Var(u1), Cov, sigma2_res, converged, step."""
    import statsmodels.formula.api as smf
    d = df[["pid", "t", y]].dropna()
    d = d[d.groupby("pid").t.transform("count") >= 2]
    for step, kw in (("unstructured", dict(re_formula="~t")),
                     ("diagonal", dict(re_formula="~t", vc_formula=None))):
        try:
            m = smf.mixedlm(f"{y} ~ t", d, groups="pid", **{k: v for k, v in kw.items() if v is not None})
            f = m.fit(reml=True, method="lbfgs")
            if step == "diagonal":
                f = m.fit(reml=True, method="lbfgs", free=(np.ones(2), np.eye(2)))
            if f.converged:
                C = f.cov_re.values
                return dict(b1=float(f.fe_params["t"]), v_u0=float(C[0, 0]), v_u1=float(C[1, 1]), cov=float(C[0, 1]),
                            s2_res=float(f.scale), n=int(d.pid.nunique()), n_obs=len(d), converged=True, step=step)
        except Exception:
            continue
    # fallback: random intercept + separately estimated OLS slope variance (registration rule)
    m = smf.mixedlm(f"{y} ~ t", d, groups="pid").fit(reml=True)
    sl = d.groupby("pid").apply(lambda g: np.polyfit(g.t, g[y], 1)[0] if g.t.nunique() >= 2 else np.nan).dropna()
    return dict(b1=float(m.fe_params["t"]), v_u0=float(m.cov_re.values[0, 0]), v_u1=float(max(sl.var() - 0, 0)),
                cov=0.0, s2_res=float(m.scale), n=int(d.pid.nunique()), n_obs=len(d), converged=bool(m.converged),
                step="ri+ols_slope")


def components(df, y, s2samp):
    r = lmm(df, y); r["s2_samp"] = s2samp
    r["s2_state"] = max(r["s2_res"] - s2samp, 0.0)
    r["state_share"] = r["s2_state"] / r["s2_res"] if r["s2_res"] > 0 else np.nan
    r["sd_state_minus_sd_slope"] = np.sqrt(r["s2_state"]) - np.sqrt(max(r["v_u1"], 0))
    t = np.array([0, 0.5, 1, 1.5, 2.0]); sxx = ((t - t.mean()) ** 2).sum()
    eff = 0.30 * abs(r["b1"])
    if eff > 0:
        r["n_two_visit"] = Z2 * 2 * (r["v_u1"] * 4 + 2 * r["s2_res"]) / (eff * 2) ** 2
        r["n_slope5"] = Z2 * 2 * (r["v_u1"] + r["s2_res"] / sxx) / eff ** 2
        r["n_slope5_halfsamp"] = Z2 * 2 * (r["v_u1"] + (r["s2_state"] + s2samp / 2) / sxx) / eff ** 2
        r["reduction_slope_vs_two"] = 1 - r["n_slope5"] / r["n_two_visit"]
        r["reduction_halfsamp"] = 1 - r["n_slope5_halfsamp"] / r["n_slope5"]
    return r


def reliabilities(df, y, s2samp_t1):
    t1 = df[df.t == 0][y].dropna()
    s2bp = max(t1.var(ddof=1) - s2samp_t1, 0.0)
    r = lmm(df, y)
    return dict(R_w=s2bp / (s2bp + s2samp_t1) if s2bp + s2samp_t1 > 0 else np.nan,
                R_L=r["v_u0"] / (r["v_u0"] + r["s2_res"]) if r["v_u0"] + r["s2_res"] > 0 else np.nan)


# --------------------------------------------------------------------------------- pipeline
def build(cvs_dir, B, n_jobs, cohorts):
    """Return participant-visit table with D1–D10, t, cohort, clinical comparators; and σ²_samp per pv."""
    raise NotImplementedError("filled once COLS are known from file headers")


def analyse(PV, S2, cohort, B_boot):
    """PV: participant-visit table for one cohort; S2: per-pv sampling variances (columns D1..D10)."""
    out = {"cohort": cohort, "n_participants": int(PV.pid.nunique()), "n_pv": len(PV)}
    s2 = S2.mean(); s2_t1 = S2[PV.t == 0].mean()
    comp = {d: components(PV, d, float(s2[d])) for d in DMO_NAMES}
    rel = {d: reliabilities(PV, d, float(s2_t1[d])) for d in DMO_NAMES}
    out["components"] = comp; out["reliability"] = rel
    for c in ("updrs3", "sixmwd", "sppb"):
        if c in PV and PV[c].notna().sum() > 50:
            out[f"clinical_{c}"] = components(PV, c, 0.0)
    # bootstrap (participants) for the primary DMO + H7 ranks
    pids = PV.pid.unique(); bs, bR = [], []
    for _ in range(B_boot):
        ids = RNG.choice(pids, len(pids), replace=True)
        parts = [PV[PV.pid == p].assign(pid=f"{p}_{j}") for j, p in enumerate(ids)]
        Pb = pd.concat(parts, ignore_index=True); Sb = pd.concat([S2[PV.pid == p] for p in ids], ignore_index=True)
        try:
            bs.append(components(Pb, "D1", float(Sb.D1.mean())))
            bR.append({d: reliabilities(Pb, d, float(Sb[Pb.t.values == 0][d].mean())) for d in DMO_NAMES})
        except Exception:
            pass
    q = lambda k: np.nanpercentile([b[k] for b in bs], [2.5, 97.5]).tolist() if bs else [np.nan, np.nan]
    p = comp["D1"]
    out["H6a"] = dict(state_share=p["state_share"], ci=q("state_share"),
                      supported=bool(p["state_share"] >= 0.5 and q("state_share")[0] >= 0.40))
    out["H6b"] = dict(diff=p["sd_state_minus_sd_slope"], ci=q("sd_state_minus_sd_slope"),
                      supported=bool(q("sd_state_minus_sd_slope")[0] > 0))
    Rw = np.array([rel[d]["R_w"] for d in DMO_NAMES]); RL = np.array([rel[d]["R_L"] for d in DMO_NAMES])
    k = int(np.sum(Rw > RL)); out["H7a"] = dict(n_Rw_gt_RL=k, n=len(Rw), p=float(stats.binomtest(k, len(Rw), 0.5, alternative="greater").pvalue))
    tau = stats.kendalltau(Rw, RL).statistic
    if bR:
        bw = np.array([[b[d]["R_w"] for d in DMO_NAMES] for b in bR]); bl = np.array([[b[d]["R_L"] for d in DMO_NAMES] for b in bR])
        ceil = st.kendall_noise_ceiling(Rw, bw, RL, bl, n_sim=5000)
        ci = np.nanpercentile([stats.kendalltau(a, b).statistic for a, b in zip(bw, bl)], [2.5, 97.5]).tolist()
        out["H7b"] = dict(tau=float(tau), ci=ci, ceiling_p5=float(np.percentile(ceil, 5)), decision=st.h1_decision(tau, ci, ceil))
    out["H8a"] = dict(reduction=p.get("reduction_slope_vs_two"), ci=q("reduction_slope_vs_two"),
                      supported=bool((p.get("reduction_slope_vs_two") or 0) >= 0.40))
    out["H8b"] = dict(reduction=p.get("reduction_halfsamp"), ci=q("reduction_halfsamp"),
                      supported=bool((p.get("reduction_halfsamp") if p.get("reduction_halfsamp") is not None else 1) < 0.10))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cvs_dir"); ap.add_argument("out")
    ap.add_argument("--cohorts", default="PD,MS,COPD,PFF"); ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--day_boot", type=int, default=1000); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    PV, S2 = build(a.cvs_dir, a.day_boot, a.jobs, a.cohorts.split(","))
    res = {}
    for c in a.cohorts.split(","):
        m = PV.cohort == c
        res[c] = analyse(PV[m].reset_index(drop=True), S2[m].reset_index(drop=True), c, a.boot if c == "PD" else 0)
        json.dump(res, open(out / "cvs_results.json", "w"), indent=1, default=float)
    print("done")


if __name__ == "__main__":
    main()
