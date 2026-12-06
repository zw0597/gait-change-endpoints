"""[figure support, descriptive] Data behind the v3 manuscript figures that were not stored by the frozen analyses.
Re-derives (i) bootstrap draws of unit ICC/SCE and the H1 noise-ceiling distribution (1,000 draws, for display;
the confirmatory decision used 5,000), (ii) per-participant walkway change with pass-noise SE (E4) and
(iii) paired change in W and R for stride length. Checks each against the stored results.
Usage: fig_data.py <data_dir> <out_npz_dir>"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import analysis_confirmatory as ac    # noqa: E402
import stats89 as st                  # noqa: E402
import exploratory_analysis as ex     # noqa: E402

D, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
A1 = pd.read_csv(D / "derived/confirmatory_v1/agg_v1.csv"); A2 = pd.read_csv(D / "derived/confirmatory_v1/agg_v2.csv")
U = ac.unit_arrays(A1, A2); E = ac.estimates(U).astype(float); units = list(E.index)
# (i) bootstrap draws + noise ceiling
ids1, ids2 = sorted(set(A1.pid)), sorted(set(A2.pid))
Dr = ac.bootstrap(U, ids1, ids2, 1000)
bi = np.array([d.loc[units, "icc"].astype(float).values for d in Dr]); bs = np.array([d.loc[units, "sce"].astype(float).values for d in Dr])
ok = np.isfinite(E.icc.values) & np.isfinite(E.sce.values)
tau = stats.kendalltau(E.icc.values[ok], -E.sce.values[ok]).statistic
btau = np.array([stats.kendalltau(a, -b).statistic for a, b in zip(bi[:, ok], bs[:, ok])])
ceil = st.kendall_noise_ceiling(E.icc.values[ok], bi[:, ok], -E.sce.values[ok], -bs[:, ok], n_sim=5000)
np.savez(OUT / "h1_display.npz", tau=tau, btau=btau, ceiling=ceil, units=np.array([f"{a}_{b}" for a, b in units]))
print("tau", round(tau, 3), "ceiling median", round(float(np.median(ceil)), 3), "p5", round(float(np.percentile(ceil, 5)), 3))

# (ii) walkway change per participant (same steps as exploratory_analysis.e4)
proc_v2 = D / "derived/proc_v2"
ref = pd.concat([pd.read_csv(f) for f in (proc_v2 / "ref").glob("*SelfPace.csv.gz")], ignore_index=True)
ref = ref[ref.stride_time.between(0.4, 3.0) & ref.stride_length.between(0.1, 2.5)]
P = ref.groupby(["pid", "session", "pass_id"]).gait_speed.mean().reset_index()
S = P.groupby(["pid", "session"]).gait_speed.agg(["mean", "var", "count"]).reset_index()
piv = S.pivot(index="pid", columns="session")
okp = piv[("mean", 1)].notna() & piv[("mean", 2)].notna()
dm = (piv[("mean", 2)] - piv[("mean", 1)])[okp]
se = np.sqrt((piv[("var", 1)] / piv[("count", 1)] + piv[("var", 2)] / piv[("count", 2)])[okp])
X = json.load(open(Path(__file__).parents[1] / "08_结果/探索性分析/exploratory_results.json"))
assert abs(dm.var(ddof=1) - X["E4"]["var_total"]) < 1e-12, "E4 mismatch"
clin_v2 = Path(__file__).parents[1] / "04_数据/WearGait-PD/clinical/PD - Demographic+Clinical - datasetV2 (Longitudinal) - TEMP.csv"
raw = pd.read_csv(clin_v2, header=None, dtype=str, encoding_errors="replace")
hdr = raw.iloc[1].fillna("").str.strip().tolist(); c = raw.iloc[2:].copy(); c.columns = hdr
c = c[c["Subject ID"].notna()]
c["pid"] = c["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]; c["session"] = c["Subject ID"].str.extract(r"s(\d+)$")[0].astype(int)
c["hrs"] = c["Time of research session"].map(ex._hours) - c["Time of last medication dose"].map(ex._hours)
c.loc[(c.hrs < 0) | (c.hrs > 16), "hrs"] = np.nan
items = [k for k in c.columns if str(k).startswith("MDSUPDRS_3")]
v = c[items].apply(pd.to_numeric, errors="coerce"); c["updrs3"] = v.sum(axis=1).where(v.notna().all(axis=1))
cp = c.pivot(index="pid", columns="session", values=["hrs", "updrs3"])
W4 = pd.DataFrame({"dspeed": dm, "se": se, "dhrs": cp[("hrs", 2)] - cp[("hrs", 1)], "dupdrs": cp[("updrs3", 2)] - cp[("updrs3", 1)]})
W4.to_csv(OUT / "walkway_change.csv")
r = stats.spearmanr(*W4[["dspeed", "dhrs"]].dropna().values.T).statistic
assert abs(r - X["E4"]["spearman_dspeed_dhrs"]["rho"]) < 1e-9, "E4 rho mismatch"
print("walkway change n", len(W4), "checks ok")

# (iii) paired change in W and R (stride length, SelfPace) with gross-failure flags (E1 rule)
rows = []
for cfg in ("LB", "FT"):
    m = "stride_length"
    a1 = A1[(A1.config == cfg) & (A1.task == "SelfPace")]; d1 = (a1[f"W_{m}"] - a1[f"R_{m}"]).dropna()
    med, s = np.median(d1), ex.mad(d1)
    a2 = A2[(A2.config == cfg) & (A2.task == "SelfPace")].copy(); a2["d"] = a2[f"W_{m}"] - a2[f"R_{m}"]
    w = a2.pivot(index="pid", columns="session", values=f"W_{m}"); rr = a2.pivot(index="pid", columns="session", values=f"R_{m}")
    dd = a2.pivot(index="pid", columns="session", values="d")
    okc = w.notna().all(1) & rr.notna().all(1)
    bad = (((dd - med) / s).abs() > 5).any(axis=1)
    rows.append(pd.DataFrame({"cfg": cfg, "dW": (w[2] - w[1])[okc], "dR": (rr[2] - rr[1])[okc], "failure": bad[okc]}))
PC = pd.concat(rows); PC.to_csv(OUT / "paired_change_stride_length.csv")
for cfg, g in PC.groupby("cfg"):
    print(cfg, "SSIF", round(g.dW.var() / g.dR.var(), 3), "n", len(g), "failures", int(g.failure.sum()))
