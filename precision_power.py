"""Pre-registration precision/power calculations for n=46 paired sessions (WearGait-PD V2)."""
import numpy as np
from scipy import stats
n = 46
# 1) CI half-width of a correlation (rho_e) via Fisher z
for r in (0.2, 0.5, 0.8):
    z = np.arctanh(r); se = 1/np.sqrt(n-3)
    lo, hi = np.tanh(z-1.96*se), np.tanh(z+1.96*se)
    print(f"rho_e={r}: 95% CI [{lo:.2f}, {hi:.2f}]")
# 2) Pitman-Morgan power for SSIF = Var(dW)/Var(dR), one-sided alpha=.05
def pm_power(ssif, r, n=n, alpha=0.05):
    vw, vr = ssif, 1.0; c = r*np.sqrt(vw*vr)
    corr = (vw-vr)/np.sqrt((vw+vr+2*c)*(vw+vr-2*c))
    zstat = np.arctanh(corr)*np.sqrt(n-3)
    return stats.norm.cdf(zstat - stats.norm.ppf(1-alpha))
for r in (0.5, 0.7, 0.9):
    row = [f"{s}:{pm_power(s,r):.2f}" for s in (1.25,1.5,1.75,2.0,3.0)]
    print(f"Pitman-Morgan power, corr(dW,dR)={r}:", "  ".join(row))
# minimal detectable SSIF at 80% power
for r in (0.5,0.7,0.9):
    grid=np.linspace(1.01,5,4000); p=np.array([pm_power(s,r) for s in grid]); print(f"r={r}: SSIF detectable at 80% power = {grid[np.argmax(p>=0.8)]:.2f}")
# 3) SRM precision
for srm in (0.2,0.4,0.6):
    se=np.sqrt((1+srm**2/2)/n); print(f"SRM={srm}: 95% CI +/- {1.96*se:.2f}")
# 4) Kendall tau with K=17 units: null SE and attenuation demo
K=17; se_tau=np.sqrt(2*(2*K+5)/(9*K*(K-1))); print(f"K={K} units: SE(tau) under null ~ {se_tau:.2f}")
rng=np.random.default_rng(1)
# simulate: true identical rankings, but SCE estimated with relative SE ~ 1/sqrt(2(n-1)) of SD ratio
true=np.sort(rng.uniform(0.2,1.0,K)); taus=[]
for _ in range(5000):
    est_icc = true*np.exp(rng.normal(0,1/np.sqrt(2*(100-1)),K))
    est_sce = true*np.exp(rng.normal(0,1/np.sqrt(2*(n-1)),K))
    taus.append(stats.kendalltau(est_icc,est_sce)[0])
print(f"noise-only tau when true rankings identical (spread 0.2-1.0): median {np.median(taus):.2f}, 5th pct {np.percentile(taus,5):.2f}")
