"""gaitchange: evaluate a digital measure as a change endpoint (stand-alone, NumPy/SciPy/statsmodels only).

Implements the framework of "Single-visit validation overstates the readiness of wearable gait measures as
clinical trial endpoints" (Zeng et al.). Equation numbers refer to the Methods of that paper.

Laboratory (reference at two visits), per participant i:
    w1, r1, w2, r2 : wearable and reference values at visits 1 and 2
    error_persistence(w1, r1, w2, r2)      rho_e = corr(d1, d2), d = W - R                (eq. 2)
    standardised_change_error(...)         SCE = sd(Delta d) / sd(R at visit 1)          (eq. 5)
    ssif(...)                              SSIF = Var(Delta W) / Var(Delta R)              (eq. 7)
    pitman_morgan(dw, dr)                  one-sided test of Var(Delta W) > Var(Delta R)
    bootstrap_ci(fn, *arrays)              percentile CI with participant resampling

Real world (repeated weekly outcomes, no reference):
    variance_components(df)                beta1, sigma2_u0, sigma2_u1, sigma2_res, sigma2_samp, sigma2_state (eqs. 9-10)
    reliabilities(df)                      R_w (single visit) and R_L (longitudinal)       (eqs. 11-12)
    n_per_arm(components, design)          participants per arm for a % slowing            (eq. 14)

Example:  python gaitchange.py   (runs on simulated data)
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats

Z = stats.norm.ppf


def _clean(*a):
    a = [np.asarray(x, float) for x in a]
    ok = np.all([np.isfinite(x) for x in a], axis=0)
    return [x[ok] for x in a]


def error_persistence(w1, r1, w2, r2):
    w1, r1, w2, r2 = _clean(w1, r1, w2, r2)
    return float(np.corrcoef(w1 - r1, w2 - r2)[0, 1])


def standardised_change_error(w1, r1, w2, r2):
    w1, r1, w2, r2 = _clean(w1, r1, w2, r2)
    return float(np.std((w2 - r2) - (w1 - r1), ddof=1) / np.std(r1, ddof=1))


def ssif(w1, r1, w2, r2):
    w1, r1, w2, r2 = _clean(w1, r1, w2, r2)
    return float(np.var(w2 - w1, ddof=1) / np.var(r2 - r1, ddof=1))


def pitman_morgan(dw, dr, alternative="greater"):
    """Pitman-Morgan test for equal variances of paired changes; returns (r, t, p)."""
    dw, dr = _clean(dw, dr); n = len(dw)
    r = np.corrcoef(dw + dr, dw - dr)[0, 1]; t = r * np.sqrt((n - 2) / (1 - r ** 2))
    p = stats.t.sf(t, n - 2) if alternative == "greater" else (stats.t.cdf(t, n - 2) if alternative == "less" else 2 * stats.t.sf(abs(t), n - 2))
    return float(r), float(t), float(p)


def bootstrap_ci(fn, *arrays, B=2000, level=0.95, seed=0):
    """Percentile CI of fn(*arrays), resampling participants (rows) with replacement."""
    arrays = _clean(*arrays); n = len(arrays[0]); rng = np.random.default_rng(seed)
    est = np.array([fn(*[a[idx] for a in arrays]) for idx in rng.integers(0, n, (B, n))])
    a = (1 - level) / 2
    return float(fn(*arrays)), tuple(np.nanpercentile(est, [100 * a, 100 * (1 - a)]))


def variance_components(df, y="y", s2samp="s2_samp", pid="pid", t="t"):
    """Linear mixed model y = b0 + b1 t + u0 + u1 t + e (REML, unstructured covariance).
    df: one row per participant-visit with the weekly outcome y, time t (years) and the bootstrap sampling
    variance of y over days (column s2samp)."""
    import statsmodels.formula.api as smf
    d = df[[pid, t, y, s2samp]].dropna()
    d = d[d.groupby(pid)[t].transform("count") >= 2]
    f = smf.mixedlm(f"{y} ~ {t}", d, groups=pid, re_formula=f"~{t}").fit(reml=True, method="lbfgs")
    C = f.cov_re.values; s2r = float(f.scale); s2s = float(d[s2samp].mean())
    return dict(beta1=float(f.fe_params[t]), sigma2_u0=float(C[0, 0]), sigma2_u1=float(C[1, 1]), sigma2_res=s2r,
                sigma2_samp=s2s, sigma2_state=max(s2r - s2s, 0.0), n=int(d[pid].nunique()))


def reliabilities(df, comp, y="y", s2samp="s2_samp", visit="visit"):
    v1 = df[df[visit] == df[visit].min()]
    s1 = float(v1[s2samp].mean()); bp = max(float(v1[y].var(ddof=1)) - s1, 0.0)
    return dict(R_w=bp / (bp + s1), R_L=comp["sigma2_u0"] / (comp["sigma2_u0"] + comp["sigma2_res"]))


def n_per_arm(comp, n_visits=2, years=2.0, slowing=0.30, alpha=0.05, power=0.80, sampling_factor=1.0, state_factor=1.0):
    """Participants per arm to detect `slowing` x |beta1| difference in annual change.
    n_visits equally spaced over `years`; sampling_factor 0.5 = doubled monitoring days; state_factor 0 = no state."""
    t = np.linspace(0, years, n_visits); stt = float(((t - t.mean()) ** 2).sum())
    res = state_factor * comp["sigma2_state"] + sampling_factor * comp["sigma2_samp"]
    delta = slowing * abs(comp["beta1"])
    return float(2 * (Z(1 - alpha / 2) + Z(power)) ** 2 * (comp["sigma2_u1"] + res / stt) / delta ** 2)


if __name__ == "__main__":
    rng = np.random.default_rng(1); n = 43
    r1 = rng.normal(1.0, 0.2, n); r2 = r1 + rng.normal(-0.02, 0.12, n); b = rng.normal(0, 0.05, n)
    w1 = r1 + b + rng.normal(0, 0.05, n); w2 = r2 + b + rng.normal(0, 0.05, n)
    print("rho_e", round(error_persistence(w1, r1, w2, r2), 2), " SCE", round(standardised_change_error(w1, r1, w2, r2), 2))
    est, ci = bootstrap_ci(ssif, w1, r1, w2, r2, B=1000); print("SSIF", round(est, 2), "95% CI", np.round(ci, 2))
    print("Pitman-Morgan p", round(pitman_morgan(w2 - w1, r2 - r1)[2], 3))
    comp = dict(beta1=-0.0168, sigma2_u0=0.031, sigma2_u1=0.00159, sigma2_res=0.00665, sigma2_samp=0.00268, sigma2_state=0.00397)
    for k in (2, 5, 12):
        print(f"{k} visits: n/arm {n_per_arm(comp, k):.0f};  doubled days {n_per_arm(comp, k, sampling_factor=0.5):.0f}")
