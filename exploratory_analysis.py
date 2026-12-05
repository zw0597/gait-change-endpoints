"""[EXPLORATORY — labelled as such in any report] Analyses beyond the confirmatory set.

E1  Session-level gross failures: robust z of d = W − R per unit (median/1.4826·MAD over V1 sessions);
    failure = |z| > 5. Rate per configuration; share of change-error variance from participants with
    any failure in either V2 session.
E2  Body map (registration Q22): cadence from 13 IMUs (cadence_bodymap.py): ICC (V1 SP), ρ_e, SSIF (V2 SP),
    bootstrap 95% CIs.
E3  Design curves: n/arm = 2(z.975+z.80)²·Var(Δ)/(0.30·r·t)² for an assumed true annual progression r
    (gait speed, m/s/yr) over the observed median interval t, for walkway, LB and FT.
Usage: exploratory_analysis.py <confirmatory_dir> <explor_dir> <clin_v2> <out_json>
"""
import sys, json, re, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st                  # noqa: E402
import analysis_confirmatory as ac    # noqa: E402

RNG = np.random.default_rng(42)
mad = lambda x: 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x)))


def e1(A1, A2):
    out = {}
    for cfg, m in ac.UNITS:
        a1 = A1[(A1.config == cfg) & (A1.task == "SelfPace")]
        if f"W_{m}" not in a1:
            continue
        d1 = (a1[f"W_{m}"] - a1[f"R_{m}"]).dropna(); med, s = np.median(d1), mad(d1)
        if not s > 0:
            continue
        a2 = A2[(A2.config == cfg) & (A2.task == "SelfPace")].copy(); a2["d"] = a2[f"W_{m}"] - a2[f"R_{m}"]
        a2["z"] = (a2.d - med) / s
        fail_v1 = float((np.abs((d1 - med) / s) > 5).mean())
        piv = a2.pivot(index="pid", columns="session", values="d").dropna()
        zf = a2.pivot(index="pid", columns="session", values="z").reindex(piv.index)
        bad = (zf.abs() > 5).any(axis=1)
        dd = piv[2] - piv[1]
        share = float(1 - dd[~bad].var() / dd.var()) if bad.any() and len(dd[~bad]) > 5 else 0.0
        out[f"{cfg}_{m}"] = dict(fail_rate_v1=fail_v1, n_participants_v2_with_failure=int(bad.sum()),
                                 n_v2=int(len(piv)), change_error_var_share_from_failures=share)
    return out


def e2(cad1, cad2, B=2000):
    res = {}
    for s in sorted(cad1.sensor.unique()):
        x1 = cad1[(cad1.sensor == s) & (cad1.task == "SelfPace") & (cad1.session == 1)].set_index("pid")
        c2 = cad2[(cad2.sensor == s) & (cad2.task == "SelfPace")]
        W = c2.pivot(index="pid", columns="session", values="W_cadence"); R = c2.pivot(index="pid", columns="session", values="R_cadence")
        ch = pd.concat([W.add_prefix("W"), R.add_prefix("R")], axis=1).dropna() if {1, 2} <= set(W.columns) else pd.DataFrame()
        def est(i1, i2):
            a = x1.loc[i1]; c = ch.loc[i2]
            r = dict(icc=st.icc_a1(a.W_cadence, a.R_cadence))
            if len(c) > 5:
                r.update(rho_e=st.rho_e(c.W1, c.R1, c.W2, c.R2), ssif=st.ssif(c.W1, c.R1, c.W2, c.R2),
                         sce=st.sce(c.W1, c.R1, c.W2, c.R2))
            return r
        pt = est(x1.index, ch.index)
        bs = [est(RNG.choice(x1.index, len(x1)), RNG.choice(ch.index, len(ch))) for _ in range(B)] if len(ch) > 5 else []
        ci = {k: np.nanpercentile([b.get(k, np.nan) for b in bs], [2.5, 97.5]).tolist() for k in pt} if bs else {}
        res[s] = dict(point=pt, ci=ci, n_x1=len(x1), n_change=len(ch),
                      mean_abs_err_v1=float((x1.W_cadence - x1.R_cadence).abs().mean()))
    return res


def e3(A2, clin_v2):
    iv = ac.updrs_and_interval(clin_v2); t = float(iv.loc[iv.session == 2, "interval"].median()) / 365.25
    z2 = (stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) ** 2
    out = {"median_interval_years": t, "curves": {}}
    rates = np.round(np.arange(0.005, 0.105, 0.005), 3)
    for lab, cfg, col in (("walkway", "FT", "R_gait_speed"), ("LB", "LB", "W_gait_speed"), ("FT", "FT", "W_gait_speed")):
        s = A2[(A2.config == cfg) & (A2.task == "SelfPace")].pivot(index="pid", columns="session", values=col).dropna()
        v = float((s[2] - s[1]).var(ddof=1))
        out["curves"][lab] = dict(var_delta=v, sd_delta=v ** 0.5, n=len(s),
                                  n_per_arm={float(r): float(2 * z2 * v / (0.30 * r * t) ** 2) for r in rates})
    out["reference_rate_mobilised"] = 0.0164   # Guo et al. 2026, BMC Neurol (P90 real-world walking speed, m/s/yr)
    return out


def main():
    cdir, edir, clin, out = sys.argv[1:5]
    A1 = pd.read_csv(Path(cdir) / "agg_v1.csv"); A2 = pd.read_csv(Path(cdir) / "agg_v2.csv")
    R = dict(E1=e1(A1, A2), E3=e3(A2, clin),
             E4=e4(Path(cdir).parent / "proc_v2" if (Path(cdir).parent / "proc_v2").exists() else Path(cdir), clin))
    c1, c2 = Path(edir) / "cadence_v1pd.csv", Path(edir) / "cadence_v2.csv"
    if c1.exists() and c2.exists():
        R["E2"] = e2(pd.read_csv(c1), pd.read_csv(c2))
    json.dump(R, open(out, "w"), indent=1, default=float); print("written", out)



# ----------------------------------------------------------------------------- E4 (appended)
def _hours(s):
    s = str(s).strip().upper().replace(".", "")
    m = re.match(r"^(\d{1,2}):?(\d{2})?\s*(AM|PM)?$", s)
    if not m:
        return np.nan
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "PM" and h != 12:
        h += 12
    if ap == "AM" and h == 12:
        h = 0
    return h + mi / 60


def e4(proc_v2, clin_v2):
    """Decompose walkway gait-speed change: within-session pass noise vs between-session state
    difference; association of Δspeed with Δ(hours since last dose) and ΔUPDRS-III."""
    ref = pd.concat([pd.read_csv(f) for f in (Path(proc_v2) / "ref").glob("*SelfPace.csv.gz")], ignore_index=True)
    ref = ref[ref.stride_time.between(0.4, 3.0) & ref.stride_length.between(0.1, 2.5)]
    P = ref.groupby(["pid", "session", "pass_id"]).gait_speed.mean().reset_index()
    S = P.groupby(["pid", "session"]).gait_speed.agg(["mean", "var", "count"]).reset_index()
    piv = S.pivot(index="pid", columns="session")
    ok = piv[("mean", 1)].notna() & piv[("mean", 2)].notna()
    dm = (piv[("mean", 2)] - piv[("mean", 1)])[ok]
    noise = (piv[("var", 1)] / piv[("count", 1)] + piv[("var", 2)] / piv[("count", 2)])[ok]
    total = float(dm.var(ddof=1)); meas = float(noise.mean())
    raw = pd.read_csv(clin_v2, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); c = raw.iloc[2:].copy(); c.columns = hdr
    c = c[c["Subject ID"].notna()]
    c["pid"] = c["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]; c["session"] = c["Subject ID"].str.extract(r"s(\d+)$")[0].astype(int)
    c["hrs_since_dose"] = c["Time of research session"].map(_hours) - c["Time of last medication dose"].map(_hours)
    c.loc[(c.hrs_since_dose < 0) | (c.hrs_since_dose > 16), "hrs_since_dose"] = np.nan    # dose not same morning
    items = [k for k in c.columns if str(k).startswith("MDSUPDRS_3")]
    v = c[items].apply(pd.to_numeric, errors="coerce"); c["updrs3"] = v.sum(axis=1).where(v.notna().all(axis=1))
    cp = c.pivot(index="pid", columns="session", values=["hrs_since_dose", "updrs3"])
    df = pd.DataFrame({"dspeed": dm, "dhrs": cp[("hrs_since_dose", 2)] - cp[("hrs_since_dose", 1)],
                       "dupdrs": cp[("updrs3", 2)] - cp[("updrs3", 1)]})
    out = dict(n=int(len(dm)), var_total=total, var_pass_noise=meas,
               share_state_or_true_change=float(1 - meas / total), sd_change=float(dm.std(ddof=1)),
               mean_change=float(dm.mean()))
    for k in ("dhrs", "dupdrs"):
        x = df[["dspeed", k]].dropna()
        if len(x) > 8:
            r = stats.spearmanr(x.dspeed, x[k])
            out[f"spearman_dspeed_{k}"] = dict(rho=float(r.statistic), p=float(r.pvalue), n=int(len(x)))
    return out


if __name__ == "__main__":
    main()


# ----------------------------------------------------------------------------- E5 (appended)
def _ages(path):
    raw = pd.read_csv(path, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    d = d[d["Subject ID"].notna()]
    col = "Age (years)" if "Age (years)" in d else "Age"
    return dict(zip(d["Subject ID"].astype(str).str.strip(),
                    pd.to_numeric(d[col].astype(str).str.extract(r"(\d+\.?\d*)")[0], errors="coerce")))


def e5(A1, Ahc, E_unit, clin_pd, clin_hc, B=2000):
    """'Field-practice' criterion (registration Q22): age-adjusted PD-vs-control AUC of each wearable unit
    (SelfPace, single visit). Age adjustment = AUC of residuals from a pooled linear regression on age.
    Compare its unit ranking with the change-validity ranking (−SCE) and with ICC."""
    from sklearn.metrics import roc_auc_score
    age = {**_ages(clin_pd), **_ages(clin_hc)}
    res, boots = {}, []
    pd_sp = A1[(A1.task == "SelfPace") & (A1.session == 1)]; hc_sp = Ahc[(Ahc.task == "SelfPace") & (Ahc.session == 1)]
    tables = {}
    for cfg, m in ac.UNITS:
        a = pd_sp[pd_sp.config == cfg][["pid", f"W_{m}"]].assign(y=1)
        b = hc_sp[hc_sp.config == cfg][["pid", f"W_{m}"]].assign(y=0) if f"W_{m}" in hc_sp else pd.DataFrame()
        t = pd.concat([a, b]).dropna()
        t["age"] = [age.get(p, age.get(str(p).replace(" (control)", ""))) for p in t.pid]; t = t.dropna()
        tables[(cfg, m)] = t

    def auc_of(t, m):
        X = np.c_[np.ones(len(t)), t.age.values]; y = t[f"W_{m}"].values
        beta = np.linalg.lstsq(X, y, rcond=None)[0]; r = y - X @ beta
        a = roc_auc_score(t.y, r); return max(a, 1 - a)          # direction-free discrimination
    for k, t in tables.items():
        res["_".join(k)] = dict(auc=auc_of(t, k[1]), n_pd=int(t.y.sum()), n_hc=int((1 - t.y).sum()))
    keys = ["_".join(k) for k in ac.UNITS]
    auc = np.array([res[k]["auc"] for k in keys])
    sce = np.array([float(E_unit.loc[k, "sce"]) for k in keys]); icc = np.array([float(E_unit.loc[k, "icc"]) for k in keys])
    bt = []
    for _ in range(B):
        aa = []
        for k, t in tables.items():
            s = t.groupby("y", group_keys=False).apply(lambda g: g.sample(len(g), replace=True, random_state=int(RNG.integers(1e9))))
            aa.append(auc_of(s, k[1]))
        bt.append(aa)
    bt = np.array(bt)
    out = dict(units=res,
               tau_auc_vs_changevalidity=float(stats.kendalltau(auc, -sce).statistic),
               tau_auc_vs_icc=float(stats.kendalltau(auc, icc).statistic),
               tau_auc_vs_changevalidity_boot_ci=np.nanpercentile([stats.kendalltau(b, -sce).statistic for b in bt], [2.5, 97.5]).tolist())
    return out
