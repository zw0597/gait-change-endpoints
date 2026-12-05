"""Confirmatory analyses H1–H4 (pre-registered, osf.io/2vqfd). Written and committed BEFORE any
V2 session-2 data were processed. Inputs are the outputs of process_all.py (frozen pipeline).

Usage: analysis_confirmatory.py <proc_v1_dir> <proc_v2_dir> <clinical_v2_csv> <out_dir> [B]

Implementation notes (all pre-specified in the registration unless marked [impl]):
- Aggregation over matched strides; >= 4 matched strides per participant×session×task (Q13).
- Stride outliers (Q 'Statistical outliers'): a matched pair is dropped if W or R has stride time
  outside 0.4–3.0 s or stride length outside 0.1–2.5 m.
- cadence = 120 / mean stride time; CVs = 100·SD/mean over matched strides (W and R alike). [impl]
- FT double support % is derived from the full FT stride list exactly as for the reference
  (time both feet in contact within the stride / stride time). [impl: analysis-layer derivation]
- Δ = session 2 − session 1. SCE, ρ_e, SSIF use raw Δ; SRM/sample size use annualised Δ
  (participants with unknown interval excluded from annualised analyses; G0-1b record). [impl]
- Bootstrap: participants resampled jointly across V1 and V2 (overlapping IDs linked).
"""
import os, sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats, optimize

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st   # noqa: E402

UNITS = [("LB", m) for m in ("stride_length", "gait_speed", "cadence", "stride_time_cv")] + \
        [("FT", m) for m in ("stride_length", "gait_speed", "cadence", "stance_time", "swing_time",
                             "double_support_pct", "stride_time_cv", "stride_length_cv")] + \
        [("IN", m) for m in ("cadence", "stance_time", "swing_time", "double_support_pct", "stride_time_cv")]
PER_STRIDE = ("stride_length", "gait_speed", "stance_time", "swing_time", "double_support_pct", "stride_time")
RNG = np.random.default_rng(20261205)


# ------------------------------------------------------------------------------------ loading
def ft_double_support(wear):
    """[impl] DS% for FT strides from the full bilateral FT stride list."""
    wear = wear.copy(); wear["double_support_pct"] = np.nan
    for side, other in (("L", "R"), ("R", "L")):
        o = wear[wear.side == other]
        o_on, o_off = o.ic.values, (o.ic + o.stance_time).values
        idx = wear.index[wear.side == side]
        for i in idx:
            a, s_end, b = wear.at[i, "ic"], wear.at[i, "ic"] + wear.at[i, "stance_time"], wear.at[i, "ic"] + wear.at[i, "stride_time"]
            ov = np.clip(np.minimum(o_off, min(s_end, b)) - np.maximum(o_on, a), 0, None).sum()
            wear.at[i, "double_support_pct"] = 100 * ov / wear.at[i, "stride_time"]
    return wear


def load_matched(proc_dir):
    proc = Path(proc_dir); rows = []
    for f in sorted((proc / "matched").glob("*.csv.gz")):
        m = pd.read_csv(f)
        if m.empty or "W_ic" not in m:
            continue
        cfg = m.config.iloc[0]
        if cfg == "FT":
            wf = proc / "wear" / f.name
            if wf.exists():
                w = ft_double_support(pd.read_csv(wf))
                m = m.merge(w[["ic", "double_support_pct"]].rename(columns={"ic": "W_ic", "double_support_pct": "W_double_support_pct"}),
                            on="W_ic", how="left")
        rows.append(m)
    M = pd.concat(rows, ignore_index=True)
    # stride outlier rule (W or R out of range -> drop pair)
    bad = np.zeros(len(M), bool)
    for p in ("W_", "R_"):
        bad |= ~M[p + "stride_time"].between(0.4, 3.0)
        if p + "stride_length" in M:
            sl = M[p + "stride_length"]; bad |= sl.notna() & ~sl.between(0.1, 2.5)
    return M[~bad].copy()


def aggregate(M):
    """participant × session × task × config means for W and R."""
    out = []
    for (pid, ses, task, cfg), g in M.groupby(["pid", "session", "task", "config"]):
        if len(g) < 4:
            continue
        r = dict(pid=pid, session=ses, task=task, config=cfg, n=len(g), fog=bool(g.get("R_fog", pd.Series(False)).any()))
        for p in ("W", "R"):
            stt = g[f"{p}_stride_time"]
            r[f"{p}_cadence"] = 120.0 / stt.mean()
            r[f"{p}_stride_time_cv"] = 100 * stt.std(ddof=1) / stt.mean()
            for m in PER_STRIDE:
                c = f"{p}_{m}"
                if c in g and g[c].notna().sum() >= 4:
                    r[f"{p}_{m}"] = g[c].mean()
            c = f"{p}_stride_length"
            if c in g and g[c].notna().sum() >= 4:
                r[f"{p}_stride_length_cv"] = 100 * g[c].std(ddof=1) / g[c].mean()
        out.append(r)
    return pd.DataFrame(out)


def unit_table(A, cfg, metric, task, session):
    s = A[(A.config == cfg) & (A.task == task) & (A.session == session)]
    cols = [f"W_{metric}", f"R_{metric}"]
    if not set(cols) <= set(s.columns):
        return pd.DataFrame(columns=cols)
    return s.set_index("pid")[cols].dropna()


# ------------------------------------------------------------------------------- estimators
def unit_arrays(A1, A2):
    """Per unit: V1 cross-sectional (SP), V1 SP/HP for rho_within, V2 SP pairs."""
    U = {}
    for cfg, m in UNITS:
        x1 = unit_table(A1, cfg, m, "SelfPace", 1)
        sp = unit_table(A1, cfg, m, "SelfPace", 1); hp = unit_table(A1, cfg, m, "HurriedPace", 1)
        w = sp.join(hp, lsuffix="_sp", rsuffix="_hp", how="inner")
        a = unit_table(A2, cfg, m, "SelfPace", 1); b = unit_table(A2, cfg, m, "SelfPace", 2)
        ch = a.join(b, lsuffix="_1", rsuffix="_2", how="inner")
        U[(cfg, m)] = dict(x1=x1, within=w, change=ch)
    return U


def estimates(U, ids1=None, ids2=None):
    """Point estimates per unit; ids1/ids2 = (possibly repeated) participant lists for bootstrap."""
    res = {}
    for k, u in U.items():
        x1 = u["x1"] if ids1 is None else u["x1"].reindex([i for i in ids1 if i in u["x1"].index])
        wi = u["within"] if ids1 is None else u["within"].reindex([i for i in ids1 if i in u["within"].index])
        ch = u["change"] if ids2 is None else u["change"].reindex([i for i in ids2 if i in u["change"].index])
        m = k[1]; r = {}
        r["icc"] = st.icc_a1(x1[f"W_{m}"], x1[f"R_{m}"]) if len(x1) > 5 else np.nan
        if len(wi) > 5:
            r["rho_within"] = st.rho_within(wi[f"W_{m}_sp"], wi[f"R_{m}_sp"], wi[f"W_{m}_hp"], wi[f"R_{m}_hp"])
            d = wi[f"W_{m}_sp"] - wi[f"R_{m}_sp"]; r["var_d_v1"] = d.var(ddof=1)
        if len(ch) > 5:
            W1, R1, W2, R2 = (ch[f"{p}_{m}_{s}"].values for p, s in (("W", 1), ("R", 1), ("W", 2), ("R", 2)))
            r["sce"] = st.sce(W1, R1, W2, R2); r["rho_e"] = st.rho_e(W1, R1, W2, R2)
            r["ssif"] = st.ssif(W1, R1, W2, R2); r["n_change"] = len(ch)
        r["n_x1"] = len(x1)
        res[k] = r
    return pd.DataFrame(res).T


def bootstrap(U, all1, all2, B):
    union = sorted(set(all1) | set(all2)); s1, s2 = set(all1), set(all2); draws = []
    for _ in range(B):
        ids = RNG.choice(union, len(union), replace=True)
        draws.append(estimates(U, [i for i in ids if i in s1], [i for i in ids if i in s2]))
    return draws


# ------------------------------------------------------------------------------------ hypotheses
def reml_tau(z, S):
    K = len(z); one = np.ones(K)

    def nll(t):
        V = S + t ** 2 * np.eye(K); Vi = np.linalg.pinv(V)
        mu = (one @ Vi @ z) / (one @ Vi @ one); r = z - mu
        return 0.5 * (np.linalg.slogdet(V)[1] + np.log(one @ Vi @ one) + r @ Vi @ r)
    o = optimize.minimize_scalar(nll, bounds=(0, 3), method="bounded")
    return float(o.x)


def h1(E, D):
    units = list(E.index); icc, sce = E.icc.astype(float).values, E.sce.astype(float).values
    ok = np.isfinite(icc) & np.isfinite(sce)
    tau = stats.kendalltau(icc[ok], -sce[ok]).statistic
    bi = np.array([d.loc[units, "icc"].astype(float).values for d in D])[:, ok]
    bs = np.array([d.loc[units, "sce"].astype(float).values for d in D])[:, ok]
    btau = np.array([stats.kendalltau(a, -b).statistic for a, b in zip(bi, bs)])
    ceil = st.kendall_noise_ceiling(icc[ok], bi, -sce[ok], -bs, n_sim=5000)
    ci = np.nanpercentile(btau, [2.5, 97.5])
    return dict(tau=tau, ci=ci.tolist(), ceiling_median=float(np.median(ceil)),
                ceiling_p5=float(np.percentile(ceil, 5)), n_units=int(ok.sum()),
                decision=st.h1_decision(tau, ci, ceil))


def h2(E, D, U, A2):
    units = list(E.index); rho = E.rho_e.astype(float).values; ok = np.isfinite(rho)
    z = np.arctanh(np.clip(rho[ok], -0.999, 0.999))
    bz = np.arctanh(np.clip(np.array([d.loc[units, "rho_e"].astype(float).values for d in D])[:, ok], -0.999, 0.999))
    S = np.cov(bz[np.isfinite(bz).all(1)].T)
    tau = reml_tau(z, S); btau = np.array([reml_tau(b, S) for b in bz[np.isfinite(bz).all(1)][:1000]])
    rw = E.rho_within.astype(float).values[ok]
    rs = stats.spearmanr(rw, rho[ok]).statistic
    brs = [stats.spearmanr(d.loc[units, "rho_within"].astype(float).values[ok],
                           d.loc[units, "rho_e"].astype(float).values[ok]).statistic for d in D]
    below = int(np.sum(rho[ok] < rw)); n = int(ok.sum())
    p_sign = stats.binomtest(below, n, 0.5, alternative="greater").pvalue
    # site replication (secondary)
    site = {}
    for s in ("NLS", "WPD"):
        Us = {k: dict(x1=v["x1"], within=v["within"], change=v["change"][v["change"].index.str.startswith(s)]) for k, v in U.items()}
        e = estimates(Us)
        site[s] = e["rho_e"].astype(float) if "rho_e" in e else pd.Series(np.nan, index=e.index)
    srep = stats.spearmanr(site["NLS"].values, site["WPD"].values, nan_policy="omit").statistic
    return dict(h2a_tau=tau, h2a_ci=np.percentile(btau, [2.5, 97.5]).tolist(),
                h2a_supported=bool(np.percentile(btau, 2.5) > 0), h2a_magnitude=bool(tau > 0.15),
                h2b_rs=rs, h2b_ci=np.nanpercentile(brs, [2.5, 97.5]).tolist(),
                h2b_supported=bool(rs >= 0.5 and np.nanpercentile(brs, 2.5) > 0),
                h2c_below=below, h2c_n=n, h2c_p=p_sign, site_replication_rs=srep)


def h3ab(E, D, U):
    out = {}
    for unit in (("LB", "gait_speed"), ("LB", "stride_length")):
        ch = U[unit]["change"]; m = unit[1]
        dW = ch[f"W_{m}_2"] - ch[f"W_{m}_1"]; dR = ch[f"R_{m}_2"] - ch[f"R_{m}_1"]
        r, t, p = st.pitman_morgan(dW, dR, "greater")
        out[f"h3a_{unit[0]}_{m}"] = dict(ssif=float(E.loc[[unit], "ssif"].iloc[0]), pm_r=r, pm_p=p,
                                          ssif_ci=np.nanpercentile([d.loc[[unit], "ssif"].iloc[0] for d in D], [2.5, 97.5]).tolist())
    ps = sorted((v["pm_p"], k) for k, v in out.items())
    for i, (p, k) in enumerate(ps):                      # Holm
        out[k]["holm_p"] = min(1.0, p * (len(ps) - i)); out[k]["supported"] = out[k]["holm_p"] < 0.05

    def select(Ed):
        rows = []
        for m in sorted({u[1] for u in UNITS}):
            cand = [u for u in UNITS if u[1] == m]
            if len(cand) < 2:
                continue
            e = Ed.loc[cand].astype(float)
            by_icc = e.icc.idxmax()
            pred = 2 * e.var_d_v1 * (1 - e.rho_within)
            by_pers = pred.idxmin()
            rows.append((m, by_icc, by_pers, np.log(e.loc[[by_icc], "ssif"].iloc[0]), np.log(e.loc[[by_pers], "ssif"].iloc[0])))
        R = pd.DataFrame(rows, columns=["metric", "by_icc", "by_persistence", "logssif_icc", "logssif_pers"])
        # [impl] metrics whose SSIF is not finite (Var(ΔR)=0 or undefined) are excluded and listed
        fin = np.isfinite(R.logssif_icc) & np.isfinite(R.logssif_pers)
        R["included"] = fin
        Rf = R[fin]
        return R, Rf.logssif_icc.mean() - Rf.logssif_pers.mean(), Rf.logssif_icc.mean()
    R, red, gap = select(E)
    bred = [select(d)[1] for d in D]
    out["h3b"] = dict(table=R.astype(str).values.tolist(), excluded=R.loc[~R.included, "metric"].tolist(),
                      reduction=red, gap=gap,
                      ci=np.nanpercentile(bred, [2.5, 97.5]).tolist(),
                      supported=bool(np.nanpercentile(bred, 2.5) > 0 and red >= 0.5 * gap))
    return out


def updrs_and_interval(clin_csv):
    raw = pd.read_csv(clin_csv, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    d = d[d["Subject ID"].notna()]
    items = [c for c in d.columns if str(c).startswith("MDSUPDRS_3")]
    vals = d[items].apply(pd.to_numeric, errors="coerce")
    d["updrs3"] = vals.sum(axis=1).where(vals.notna().all(axis=1))
    num = lambda s: pd.to_numeric(s.astype(str).str.extract(r"(-?\d+\.?\d*)")[0], errors="coerce")
    d["interval"] = num(d["Days since previous session"]); d["updrs_off"] = num(d["Days since Part III Clinical Evaluation"])
    d["pid"] = d["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]; d["session"] = d["Subject ID"].str.extract(r"s(\d+)$")[0].astype(int)
    return d[["pid", "session", "updrs3", "interval", "updrs_off"]]


def h3c(A2, ref_means, clin):
    C = clin.pivot(index="pid", columns="session")
    years = C[("interval", 2)] / 365.25
    subset = (C[("updrs_off", 1)].abs() <= 30) & (C[("updrs_off", 2)].abs() <= 30)
    primary = subset if subset.sum() >= 25 else pd.Series(True, index=C.index)
    series = {"UPDRS3": C[("updrs3", 2)] - C[("updrs3", 1)]}
    for m in ("gait_speed", "stride_length"):
        rm = ref_means[(ref_means.task == "SelfPace")].pivot(index="pid", columns="session", values=m)
        series[f"walkway_{m}"] = rm[2] - rm[1]
        for cfg in ("LB", "FT"):
            s = A2[(A2.config == cfg) & (A2.task == "SelfPace")].pivot(index="pid", columns="session", values=f"W_{m}")
            if 1 in s and 2 in s:
                series[f"{cfg}_{m}"] = s[2] - s[1]
    D = pd.DataFrame(series).join(years.rename("years")).join(primary.rename("primary"))
    D = D[D.primary.fillna(False) & D.years.notna() & (D.years > 0)]
    ann = D.drop(columns=["years", "primary"]).div(D.years, axis=0)
    res = {"n_primary_annualised": int(len(D))}
    srm = {k: st.srm(v) for k, v in ann.items()}; n = {k: st.n_per_arm(s) for k, s in srm.items()}
    boot = []
    ids = ann.index.values
    for _ in range(2000):
        b = ann.loc[RNG.choice(ids, len(ids), replace=True)]
        nb = {k: st.n_per_arm(st.srm(v)) for k, v in b.items()}
        boot.append({f"{k}/UPDRS3": nb[k] / nb["UPDRS3"] for k in nb if k != "UPDRS3"})
    Bt = pd.DataFrame(boot)
    for k in srm:
        res[k] = dict(srm=srm[k], n_per_arm=n[k], n_valid=int(ann[k].notna().sum()))
        if k != "UPDRS3":
            ci = np.nanpercentile(Bt[f"{k}/UPDRS3"], [2.5, 97.5]).tolist()
            res[k].update(ratio_vs_updrs=n[k] / n["UPDRS3"], ratio_ci=ci,
                          interpretation=("measurement bottleneck" if ci[1] < 1 else "biology bottleneck"))
    return res


def h4(M2, B=500):
    import statsmodels.formula.api as smf
    out = {}
    M2 = M2[M2.config == "LB"].copy()
    for m in ("stride_length", "gait_speed"):
        g = M2.dropna(subset=[f"W_{m}", f"R_{m}"]).copy(); g["d"] = g[f"W_{m}"] - g[f"R_{m}"]
        P = g.groupby(["pid", "session", "task", "R_pass_id"]).agg(d=("d", "mean"), n=("d", "size"),
                                                                    speed=("R_gait_speed", "mean")).reset_index()
        P = P[P.n >= 2]
        P["speed_dev"] = P.speed - P.groupby("pid").speed.transform("mean")
        P["ses"] = P.pid + "_" + P.session.astype(str); P["tsk"] = P.ses + "_" + P.task
        k = P.groupby("tsk").size().mean()

        def fit(df):
            # random intercepts: participant (re_formula "1"), participant×session, participant×session×task
            # Non-convergence rule (registration): drop the participant×session×task component first.
            for vcf in ({"ses": "0 + C(ses)", "tsk": "0 + C(tsk)"}, {"ses": "0 + C(ses)"}):
                md = smf.mixedlm("d ~ speed_dev", df, groups="pid", re_formula="1", vc_formula=vcf)
                f = md.fit(reml=True, method="lbfgs")
                if f.converged:
                    break
            vc = dict(zip(md.exog_vc.names, f.vcomp))
            s_ses, s_tsk, s_res = vc["ses"], vc.get("tsk", 0.0), f.scale
            return s_ses / (s_ses + s_tsk + s_res / k), dict(participant=float(f.cov_re.iloc[0, 0]), session=s_ses,
                                                              task=s_tsk, pass_=s_res, converged=bool(f.converged),
                                                              task_component_dropped="tsk" not in vc)
        share, comps = fit(P)
        pids = P.pid.unique(); bs = []
        for _ in range(B):
            ids = RNG.choice(pids, len(pids), replace=True)
            parts = []
            for j, i in enumerate(ids):
                q = P[P.pid == i].copy(); q["pid"] = f"{i}_{j}"; q["ses"] = q.pid + "_" + q.session.astype(str)
                q["tsk"] = q.ses + "_" + q.task; parts.append(q)
            try:
                bs.append(fit(pd.concat(parts, ignore_index=True))[0])
            except Exception:
                pass
        lo = np.nanpercentile(bs, 2.5); med = np.nanmedian(bs)
        out[m] = dict(session_share=share, components=comps, k=k, boot_median=med, ci=[lo, np.nanpercentile(bs, 97.5)],
                      supported=bool(med >= 0.5 and lo >= 0.30), n_boot_ok=len(bs))
    return out


def main():
    p1, p2, clin, out = sys.argv[1:5]; B = int(sys.argv[5]) if len(sys.argv) > 5 else 5000
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    M1, M2 = load_matched(p1), load_matched(p2)
    A1, A2 = aggregate(M1), aggregate(M2)
    A1.to_csv(out / "agg_v1.csv", index=False); A2.to_csv(out / "agg_v2.csv", index=False)
    U = unit_arrays(A1, A2)
    E = estimates(U); E.to_csv(out / "unit_estimates.csv")
    ids1 = sorted(set(A1.pid)); ids2 = sorted(set.intersection(*[set(u["change"].index) for u in U.values()]) or set(A2.pid))
    D = bootstrap(U, ids1, sorted(set(A2.pid)), B)
    R = dict(H1=h1(E, D), H2=h2(E, D, U, A2), H3=h3ab(E, D, U))
    ref = pd.concat([pd.read_csv(f) for f in (Path(p2) / "ref").glob("*.csv.gz")], ignore_index=True)
    ref = ref[ref.stride_time.between(0.4, 3.0) & ref.stride_length.between(0.1, 2.5)]
    rmeans = ref.groupby(["pid", "session", "task"])[["gait_speed", "stride_length"]].mean().reset_index()
    R["H3c"] = h3c(A2, rmeans, updrs_and_interval(clin))
    R["H4"] = h4(M2, B=int(os.environ.get("H4_B", 500)))
    json.dump(R, open(out / "confirmatory_results.json", "w"), indent=2, default=float)
    print(json.dumps(R, indent=1, default=lambda x: round(float(x), 4))[:6000])


if __name__ == "__main__":
    main()
