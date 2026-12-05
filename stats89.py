"""Pre-registered statistics (osf.io/2vqfd). Every function maps to a named quantity in the
registration; keep signatures stable once `pipeline-freeze` is tagged.

Notation: W = wearable, R = reference (walkway), d = W - R, session 1/2, Δ = s2 - s1.
"""
import numpy as np
from scipy import stats


def icc_a1(w, r):
    """ICC(A,1): two-way random effects, absolute agreement, single measure (McGraw & Wong 1996).
    Rows = participants, columns = {W, R}."""
    x = np.column_stack([w, r]).astype(float)
    x = x[~np.isnan(x).any(1)]
    n, k = x.shape
    gm = x.mean()
    msr = k * ((x.mean(1) - gm) ** 2).sum() / (n - 1)
    msc = n * ((x.mean(0) - gm) ** 2).sum() / (k - 1)
    sse = ((x - x.mean(1, keepdims=True) - x.mean(0, keepdims=True) + gm) ** 2).sum()
    mse = sse / ((n - 1) * (k - 1))
    return (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)


def sce(w1, r1, w2, r2):
    """Standardised change error: SD(Δd) / SD(R at session 1)."""
    d1, d2 = np.asarray(w1) - r1, np.asarray(w2) - r2
    ok = ~np.isnan(d1 + d2 + r1)
    return np.std(d2[ok] - d1[ok], ddof=1) / np.std(np.asarray(r1)[ok], ddof=1)


def rho_e(w1, r1, w2, r2):
    """Error persistence across sessions: corr(d1, d2)."""
    d1, d2 = np.asarray(w1) - r1, np.asarray(w2) - r2
    ok = ~np.isnan(d1 + d2)
    return np.corrcoef(d1[ok], d2[ok])[0, 1]


def rho_within(w_sp, r_sp, w_hp, r_hp):
    """Within-session error persistence: corr(d_SP, d_HP) in one donning."""
    return rho_e(w_sp, r_sp, w_hp, r_hp)


def ssif(w1, r1, w2, r2):
    """Sample-size inflation factor Var(ΔW)/Var(ΔR)."""
    dw, dr = np.asarray(w2) - w1, np.asarray(r2) - r1
    ok = ~np.isnan(dw + dr)
    return np.var(dw[ok], ddof=1) / np.var(dr[ok], ddof=1)


def pitman_morgan(a, b, alternative="greater"):
    """Pitman–Morgan test of Var(a) = Var(b) for paired data via corr(a+b, a-b).
    alternative='greater' tests Var(a) > Var(b). Returns (r, t, p)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~np.isnan(a + b); a, b = a[ok], b[ok]
    n = len(a)
    r = np.corrcoef(a + b, a - b)[0, 1]
    t = r * np.sqrt((n - 2) / (1 - r ** 2))
    if alternative == "greater":
        p = stats.t.sf(t, n - 2)
    elif alternative == "less":
        p = stats.t.cdf(t, n - 2)
    else:
        p = 2 * stats.t.sf(abs(t), n - 2)
    return r, t, p


def srm(delta):
    delta = np.asarray(delta, float); delta = delta[~np.isnan(delta)]
    return delta.mean() / delta.std(ddof=1)


def n_per_arm(srm_value, slowing=0.30, alpha=0.05, power=0.80):
    """n = 2(z_{1-α/2} + z_{power})² / (slowing·SRM)²."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return 2 * z ** 2 / (slowing * srm_value) ** 2


def kendall_noise_ceiling(est_a, boot_a, est_b, boot_b, n_sim=5000, seed=0):
    """Null distribution of Kendall τ_b when the true rankings are identical.
    est_*: point estimates per unit (len K); boot_*: bootstrap draws (B×K) giving each unit's
    sampling distribution. Under the null both criteria share the true ordering of `est_a`; each
    simulated criterion = truth placed at that ordering + that criterion's own centred bootstrap
    noise. Returns array of simulated τ."""
    rng = np.random.default_rng(seed)
    est_a, est_b = np.asarray(est_a, float), np.asarray(est_b, float)
    na = np.asarray(boot_a, float) - np.nanmean(boot_a, 0)
    nb = np.asarray(boot_b, float) - np.nanmean(boot_b, 0)
    order = np.argsort(np.argsort(est_a))                    # common true ranking
    truth_b = np.sort(est_b)[order]                          # criterion-b values in a's order
    taus = np.empty(n_sim)
    for s in range(n_sim):
        ia, ib = rng.integers(0, na.shape[0], 2)
        taus[s] = stats.kendalltau(est_a + na[ia], truth_b + nb[ib]).statistic
    return taus


def h1_decision(tau_obs, tau_ci, ceiling):
    """Pre-registered H1 rule (Q19)."""
    lo5 = np.nanpercentile(ceiling, 5)
    c5, c95 = np.nanpercentile(ceiling, [5, 95])
    if tau_obs <= 0.50 and tau_obs < lo5:
        return "supported"
    if tau_ci[0] > 0.50 and tau_ci[1] >= c5 and tau_ci[0] <= c95:
        return "refuted"
    return "inconclusive"


if __name__ == "__main__":       # self-test on simulated data with known truth
    rng = np.random.default_rng(1)
    n = 46
    T1 = rng.normal(100, 15, n); T2 = T1 + rng.normal(-2, 4, n)          # true values, small change
    sb, se = 6.0, 3.0                                                   # persistent vs session error
    b = rng.normal(0, sb, n)
    W1 = T1 + b + rng.normal(0, se, n); W2 = T2 + b + rng.normal(0, se, n)
    R1 = T1 + rng.normal(0, 0.5, n); R2 = T2 + rng.normal(0, 0.5, n)
    print("rho_e  est %.2f  (truth %.2f)" % (rho_e(W1, R1, W2, R2), sb**2 / (sb**2 + se**2)))
    print("SSIF   est %.2f  (truth ≈ %.2f)" % (ssif(W1, R1, W2, R2), (16 + 2*se**2) / (16 + 2*0.25)))
    print("ICC    %.3f" % icc_a1(W1, R1))
    print("PM     r=%.2f t=%.2f p=%.4f" % pitman_morgan(W2 - W1, R2 - R1))
    print("n/arm at SRM 0.5: %.0f" % n_per_arm(0.5))
    # identity check from the registration: Var(Δd) = 2Var(d)(1-ρ_e) (equal variances)
    d1, d2 = W1 - R1, W2 - R2
    print("identity lhs %.2f rhs %.2f" % (np.var(d2 - d1, ddof=1),
          np.var(d1, ddof=1) + np.var(d2, ddof=1) - 2*np.cov(d1, d2)[0, 1]))
    # noise ceiling sanity: identical true ranks -> τ well below 1
    K = 17; est = np.linspace(0.2, 1, K)
    ba = est * np.exp(rng.normal(0, 0.07, (2000, K))); bb = est * np.exp(rng.normal(0, 0.105, (2000, K)))
    ceil = kendall_noise_ceiling(est, ba, est, bb, n_sim=2000)
    print("noise ceiling median %.2f, 5th pct %.2f" % (np.median(ceil), np.percentile(ceil, 5)))
