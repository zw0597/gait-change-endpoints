"""[ADDITIONAL, post hoc; no confirmatory decision is changed] Analyses addressing the two main limitations:
(1) small laboratory sample: leave-one-participant-out influence on the H3a inflation factors, and operating
    characteristics (bias, bootstrap-CI coverage, power) of the framework's estimators at n = 43 by simulation;
(2) inconclusive H1: where the observed tau lies in the noise-ceiling distribution and the bootstrap probability
    of strong rank discordance (tau <= 0.50).
Usage: risk_analyses.py <data_dir> <project_dir>"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st               # noqa: E402
import analysis_confirmatory as ac  # noqa: E402

D, P = Path(sys.argv[1]), Path(sys.argv[2]); OUT = P / "08_结果/补充分析_风险"; OUT.mkdir(parents=True, exist_ok=True)
res = {}
A1 = pd.read_csv(D / "derived/confirmatory_v1/agg_v1.csv"); A2 = pd.read_csv(D / "derived/confirmatory_v1/agg_v2.csv")
U = ac.unit_arrays(A1, A2)

# (1a) leave-one-participant-out for H3a
for m in ("stride_length", "gait_speed"):
    ch = U[("LB", m)]["change"].dropna()
    dW, dR = (ch[f"W_{m}_2"] - ch[f"W_{m}_1"]).values, (ch[f"R_{m}_2"] - ch[f"R_{m}_1"]).values
    full = st.ssif(ch[f"W_{m}_1"].values, ch[f"R_{m}_1"].values, ch[f"W_{m}_2"].values, ch[f"R_{m}_2"].values)
    loo, lp = [], []
    for k in range(len(dW)):
        msk = np.arange(len(dW)) != k
        loo.append(np.var(dW[msk], ddof=1) / np.var(dR[msk], ddof=1)); lp.append(st.pitman_morgan(dW[msk], dR[msk])[2])
    res[f"loo_LB_{m}"] = dict(n=int(len(dW)), ssif=float(full), loo_min=float(min(loo)), loo_max=float(max(loo)),
                              p_raw_min=float(min(lp)), p_raw_max=float(max(lp)), n_loo_p_below_0025=int(np.sum(np.array(lp) < 0.025)))

# (1b) simulation: operating characteristics at n = 43
rng = np.random.default_rng(20261206); n = 43; NS, B = 1000, 500
ops = []
for ssif in (1.1, 1.25, 1.5, 2.0, 2.5):
    est, cov, pw05, pw025 = [], 0, 0, 0
    for _ in range(NS):
        dR = rng.normal(0, 1, n); dd = rng.normal(0, np.sqrt(ssif - 1), n); dW = dR + dd
        e = np.var(dW, ddof=1) / np.var(dR, ddof=1); est.append(e)
        p = st.pitman_morgan(dW, dR)[2]; pw05 += p < 0.05; pw025 += p < 0.025
        idx = rng.integers(0, n, (B, n))
        bs = np.var(dW[idx], axis=1, ddof=1) / np.var(dR[idx], axis=1, ddof=1)
        lo, hi = np.percentile(bs, [2.5, 97.5]); cov += lo <= ssif <= hi
    ops.append(dict(quantity="SSIF", truth=ssif, median_estimate=float(np.median(est)), coverage=cov / NS,
                    power_alpha05=pw05 / NS, power_alpha025=pw025 / NS))
for rho in (0.0, 0.5, 0.8, 0.95):
    est, cov = [], 0
    C = np.array([[1, rho], [rho, 1]])
    for _ in range(NS):
        x = rng.multivariate_normal([0, 0], C, n); e = np.corrcoef(x[:, 0], x[:, 1])[0, 1]; est.append(e)
        idx = rng.integers(0, n, (B, n))
        bs = np.array([np.corrcoef(x[i, 0], x[i, 1])[0, 1] for i in idx])
        lo, hi = np.nanpercentile(bs, [2.5, 97.5]); cov += lo <= rho <= hi
    est = np.array(est)
    ops.append(dict(quantity="rho_e", truth=rho, median_estimate=float(np.median(est)), coverage=cov / NS,
                    sd_estimate=float(est.std()), power_alpha05=None, power_alpha025=None))
res["operating_characteristics_n43"] = ops

# (2) H1 position in noise ceiling (display draws) and bootstrap probability of strong discordance
h = np.load(P / "09_图/fig_data/h1_display.npz")
res["H1_extra"] = dict(tau=float(h["tau"]), ceiling_percentile_of_observed=float((h["ceiling"] <= h["tau"]).mean()),
                       boot_prob_tau_le_050=float((h["btau"] <= 0.5).mean()), n_boot=int(len(h["btau"])))
R = json.load(open(P / "08_结果/确证性分析_v1/confirmatory_results.json"))
res["site_replication_rho_e_rs"] = R["H2"]["site_replication_rs"]
(OUT / "risk_analyses.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
