"""Figures for the Mobilise-D CVS replication (osf.io/jzhfr). Usage: figures_cvs.py <cvs_results_dir> <out_dir>
Colours: reference categorical slots 1-3 + neutral ink for the 4th cohort; every cohort also has its own marker."""
import sys, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
COH = {"PD": ("#2a78d6", "o"), "MS": ("#eb6834", "s"), "COPD": ("#1baf7a", "^"), "PFF": ("#52514e", "D")}
COH_NAME = {"PD": "Parkinson's disease", "MS": "Multiple sclerosis", "COPD": "COPD", "PFF": "Hip fracture (PFF)"}
DMO_SHORT = {"D1": "P90 speed", "D2": "Median speed", "D3": "Median stride length", "D4": "Median cadence",
             "D5": "Median stride duration", "D6": "Bouts/day", "D7": "Walking time/day", "D8": "P90 bout duration",
             "D9": "P90 cadence", "D10": "P90 stride length"}
SRC = [("progression heterogeneity", "#2a78d6"), ("between-visit state", "#52514e"), ("within-week sampling", "#c9c8c2")]
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 600, "legend.frameon": False})
Z2 = (stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) ** 2


def save(fig, out, name):
    for ext in ("pdf", "png"):
        fig.savefig(Path(out) / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def grid(ax, axis="both"):
    ax.grid(True, axis=axis, color=GRID, lw=0.5); ax.set_axisbelow(True)


def fig_decomposition(R, out):
    """(a) two-visit change-variance shares for D1 per cohort; (b) state share per DMO and cohort."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={"width_ratios": [1, 1.45], "wspace": 0.55})
    cohorts = list(COH); y = np.arange(len(cohorts))[::-1]
    for yi, c in zip(y, cohorts):
        d = R[c]["components"]["D1"]; parts = [4 * d["v_u1"], 2 * d["s2_state"], 2 * d["s2_samp"]]; tot = sum(parts)
        left = 0
        for (lab, col), p in zip(SRC, parts):
            w = 100 * p / tot
            a.barh(yi, w - 0.6, left=left, color=col, height=0.62)
            if w > 9:
                a.text(left + w / 2, yi, f"{w:.0f}%", ha="center", va="center", fontsize=6.5,
                       color="white" if col != "#c9c8c2" else INK)
            left += w
    a.set_yticks(y); a.set_yticklabels([COH_NAME[c] for c in cohorts]); a.set_xlim(0, 100)
    a.set_xlabel("Share of variance of 2-year change\nin P90 walking speed, %")
    a.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=col) for _, col in SRC], labels=[l for l, _ in SRC],
             loc="upper center", bbox_to_anchor=(0.45, -0.32), ncol=1, fontsize=6.5)
    a.spines["left"].set_visible(False); a.tick_params(axis="y", length=0)
    dmos = list(DMO_SHORT); x = np.arange(len(dmos))
    b.axhline(0.5, color=INK2, lw=0.6, ls="--")
    for j, c in enumerate(cohorts):
        col, mk = COH[c]; v = [R[c]["components"][d]["state_share"] for d in dmos]
        b.scatter(x + (j - 1.5) * 0.15, v, color=col, marker=mk, s=18, edgecolor="white", linewidth=0.6, zorder=3, label=COH_NAME[c])
    pd = R["PD"]["H6a"]; b.errorbar([0 - 0.225], [pd["state_share"]], yerr=[[pd["state_share"] - pd["ci"][0]], [pd["ci"][1] - pd["state_share"]]],
                                    fmt="none", ecolor=COH["PD"][0], elinewidth=1.0, zorder=2)
    b.set_xticks(x); b.set_xticklabels([DMO_SHORT[d] for d in dmos], rotation=40, ha="right", fontsize=6.5)
    b.set_ylim(0, 1); b.set_ylabel("Between-visit state share of\nresidual visit-level variance")
    b.legend(fontsize=6.3, loc="lower left", ncol=2, handletextpad=0.2, columnspacing=0.8); grid(b, "y")
    save(fig, out, "FigC1_variance_decomposition")


def fig_reliability(R, out):
    fig, ax = plt.subplots(figsize=(3.3, 3.2))
    ax.plot([0.4, 1], [0.4, 1], color=INK2, lw=0.6, ls="--")
    for c, (col, mk) in COH.items():
        rw = [R[c]["reliability"][d]["R_w"] for d in DMO_SHORT]; rl = [R[c]["reliability"][d]["R_L"] for d in DMO_SHORT]
        ax.scatter(rw, rl, color=col, marker=mk, s=20, edgecolor="white", linewidth=0.6, label=COH_NAME[c], zorder=3)
    ax.set_xlim(0.7, 1.0); ax.set_ylim(0.45, 1.0)
    ax.set_xlabel("Single-visit (within-week) reliability, R_w"); ax.set_ylabel("Longitudinal stability, R_L (5 visits, 2 years)")
    h = R["PD"]["H7a"]; t = R["PD"]["H7b"]
    ax.text(0.03, 0.97, f"Below identity: 40/40 DMO×cohort pairs\nPD: {h['n_Rw_gt_RL']}/10, sign test p = {h['p']:.3f}\n"
                        f"PD rank agreement τ = {t['tau']:.2f} (noise ceiling {t['ceiling_median']:.2f})",
            transform=ax.transAxes, va="top", fontsize=6.5)
    ax.legend(loc="lower right", fontsize=6.3, handletextpad=0.2); grid(ax)
    save(fig, out, "FigC2_single_visit_vs_longitudinal")


def fig_design(R, out):
    """n per arm for a 30% slowing (2 years) under four designs, D1, per cohort; PD UPDRS-III as comparator."""
    t = np.array([0, 0.5, 1, 1.5, 2.0]); sxx = ((t - t.mean()) ** 2).sum()
    designs = [("2 visits", "o"), ("5 visits (slope)", "s"), ("5 visits, 2× monitoring days", "^"),
               ("5 visits, no state fluctuation", "D"), ("no measurement or state noise", "x")]

    def ns(d):
        eff = 0.30 * abs(d["b1"]); vu1, s2r, s2s, s2st = d["v_u1"], d["s2_res"], d["s2_samp"], d["s2_state"]
        return [Z2 * 2 * (4 * vu1 + 2 * s2r) / (2 * eff) ** 2, Z2 * 2 * (vu1 + s2r / sxx) / eff ** 2,
                Z2 * 2 * (vu1 + (s2st + s2s / 2) / sxx) / eff ** 2, Z2 * 2 * (vu1 + s2s / sxx) / eff ** 2,
                Z2 * 2 * vu1 / eff ** 2]
    rows = [(f"{COH_NAME[c]}\nP90 speed", ns(R[c]["components"]["D1"]), COH[c][0]) for c in COH]
    u = R["PD"]["clinical_updrs3"]; u = dict(u, s2_samp=0.0, s2_state=u["s2_res"])
    rows.insert(1, ("Parkinson's disease\nMDS-UPDRS-III", ns(u)[:2] + [np.nan, np.nan, ns(u)[4]], INK))
    fig, ax = plt.subplots(figsize=(4.6, 3.0)); y = np.arange(len(rows))[::-1]
    for yi, (lab, n, col) in zip(y, rows):
        ax.plot([np.nanmin(n), np.nanmax(n)], [yi, yi], color=GRID, lw=2.4, solid_capstyle="round", zorder=1)
        for (dn, mk), v in zip(designs, n):
            if np.isfinite(v):
                ax.scatter(v, yi, marker=mk, color=col, s=26 if mk != "x" else 30, zorder=3,
                           edgecolor="white" if mk != "x" else None, linewidth=0.6 if mk != "x" else 1.2)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=6.8); ax.set_xscale("log")
    ax.set_xticks([100, 200, 500, 1000, 2000, 5000]); ax.set_xticklabels(["100", "200", "500", "1,000", "2,000", "5,000"])
    ax.set_xlabel("Participants per arm for 30% slowing over 2 years\n(80% power, two-sided α = 0.05)")
    for dn, mk in designs:
        ax.scatter([], [], marker=mk, color=INK2, s=22, label=dn)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.3), ncol=2, fontsize=6.3, handletextpad=0.2)
    grid(ax, "x"); save(fig, out, "FigC3_trial_design")


def main():
    rdir, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    R = json.load(open(rdir / "cvs_results_primary.json"))
    fig_decomposition(R, out); fig_reliability(R, out); fig_design(R, out); print("written")


if __name__ == "__main__":
    main()
