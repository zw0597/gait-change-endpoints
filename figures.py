"""Main-text figures for the WearGait-PD part (static, print). Usage: figures.py <conf_dir> <explor_json> <out_dir>
Palette: reference categorical slots 1-3 (validated all-pairs, light); shapes as secondary encoding (aqua < 3:1).
"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st   # noqa: E402
import analysis_confirmatory as ac   # noqa: E402

C = {"LB": "#2a78d6", "FT": "#eb6834", "IN": "#1baf7a", "REF": "#52514e"}
MK = {"LB": "o", "FT": "s", "IN": "^"}
NAME = {"LB": "Lower back (mobgap)", "FT": "Feet (gaitmap)", "IN": "Insoles"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
MET = {"stride_length": "stride length", "gait_speed": "gait speed", "cadence": "cadence",
       "stride_time_cv": "stride-time CV", "stance_time": "stance time", "swing_time": "swing time",
       "double_support_pct": "double support", "stride_length_cv": "stride-length CV"}
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 600, "legend.frameon": False})
RNG = np.random.default_rng(3)


def _save(fig, out, name):
    for ext in ("pdf", "png"):
        fig.savefig(Path(out) / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _grid(ax):
    ax.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)


def unit_boot(A1, A2, B=2000):
    """[figure support] per-unit bootstrap CIs of ICC, SCE, rho_e, rho_within, SSIF (participant resampling)."""
    U = ac.unit_arrays(A1, A2); ids1, ids2 = sorted(set(A1.pid)), sorted(set(A2.pid))
    D = ac.bootstrap(U, ids1, ids2, B)
    lo = pd.concat([d.astype(float) for d in D]).groupby(level=[0, 1]).quantile(0.025)
    hi = pd.concat([d.astype(float) for d in D]).groupby(level=[0, 1]).quantile(0.975)
    return ac.estimates(U).astype(float), lo, hi


def fig2(E, lo, hi, R, out):
    fig, ax = plt.subplots(figsize=(3.5, 3.0))
    for (cfg, m), r in E.iterrows():
        ax.errorbar(r.icc, r.sce, yerr=[[r.sce - lo.loc[(cfg, m), "sce"]], [hi.loc[(cfg, m), "sce"] - r.sce]],
                    fmt="none", ecolor=C[cfg], elinewidth=0.6, alpha=0.6)
        ax.scatter(r.icc, r.sce, s=26, marker=MK[cfg], color=C[cfg], edgecolor="white", linewidth=0.8, zorder=3)
    ax.set_yscale("log"); ax.set_xlabel("Cross-sectional agreement, ICC(A,1) (V1, n≈98)")
    ax.set_ylabel("Standardised change error, SCE (V2, n≈43)")
    for (cfg, m), (dx, dy, ha) in {("LB", "stride_length"): (-6, -10, "right"), ("FT", "stride_length_cv"): (-6, 4, "right"),
                                   ("IN", "stride_time_cv"): (-6, 4, "right"), ("FT", "double_support_pct"): (6, 4, "left"),
                                   ("FT", "cadence"): (-6, -12, "right")}.items():
        r = E.loc[(cfg, m)]
        ax.annotate(f"{cfg} {MET[m]}", (r.icc, r.sce), xytext=(dx, dy), textcoords="offset points", fontsize=6.5,
                    color=INK2, ha=ha, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.4, shrinkA=0, shrinkB=3))
    h = R["H1"]; ax.text(0.02, 0.03, f"Kendall τ = {h['tau']:.2f} (95% CI {h['ci'][0]:.2f}–{h['ci'][1]:.2f})\n"
                                      f"noise ceiling median {h['ceiling_median']:.2f}\nH1: {h['decision']}",
                         transform=ax.transAxes, fontsize=6.5, color=INK, va="bottom")
    for cfg in MK:
        ax.scatter([], [], marker=MK[cfg], color=C[cfg], label=NAME[cfg], s=22)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=6.5, handletextpad=0.2, columnspacing=0.8)
    _grid(ax); _save(fig, out, "Fig2_crosssectional_vs_change")


def fig3(E, lo, hi, R, out):
    fig, ax = plt.subplots(figsize=(3.3, 3.1))
    ax.plot([-0.3, 1], [-0.3, 1], color=INK2, lw=0.6, ls="--", zorder=1)
    for (cfg, m), r in E.iterrows():
        ax.errorbar(r.rho_within, r.rho_e, yerr=[[r.rho_e - lo.loc[(cfg, m), "rho_e"]], [hi.loc[(cfg, m), "rho_e"] - r.rho_e]],
                    fmt="none", ecolor=C[cfg], elinewidth=0.6, alpha=0.55)
        ax.scatter(r.rho_within, r.rho_e, s=26, marker=MK[cfg], color=C[cfg], edgecolor="white", linewidth=0.8, zorder=3)
    ax.set_xlabel("Within-session error persistence, ρ_within\n(single visit, same donning)")
    ax.set_ylabel("Across-visit error persistence, ρ_e (≥6 months)")
    h = R["H2"]; ax.text(0.02, 0.97, f"H2b: Spearman r = {h['h2b_rs']:.2f} (95% CI {h['h2b_ci'][0]:.2f}–{h['h2b_ci'][1]:.2f})\n"
                                      f"H2c: below identity in {h['h2c_below']}/{h['h2c_n']} units (p = {h['h2c_p']:.3f})\n"
                                      f"H2a: between-unit SD (Fisher z) = {h['h2a_tau']:.2f}",
                         transform=ax.transAxes, fontsize=6.5, va="top", color=INK)
    for cfg in MK:
        ax.scatter([], [], marker=MK[cfg], color=C[cfg], label=NAME[cfg], s=22)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, fontsize=6.5, handletextpad=0.2, columnspacing=0.8)
    ax.set_xlim(0.2, 1); ax.set_ylim(-0.4, 1.45); ax.set_yticks([-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0])
    _grid(ax); _save(fig, out, "Fig3_error_persistence")


def fig4(E, lo, hi, X, out):
    rows = E.copy(); rows["lo"], rows["hi"] = lo.ssif, hi.ssif
    rows = rows.reset_index().rename(columns={"level_0": "cfg", "level_1": "m"})
    rows["label"] = [f"{NAME[c].split(' (')[0]} · {MET[m]}" for c, m in zip(rows.cfg, rows.m)]
    rows = rows.sort_values(["cfg", "ssif"], key=lambda s: s.map({"LB": 0, "FT": 1, "IN": 2}) if s.name == "cfg" else s)
    fig, ax = plt.subplots(figsize=(3.6, 4.2)); y = np.arange(len(rows))[::-1]
    ax.axvline(1, color=INK2, lw=0.7, ls="--")
    for yi, (_, r) in zip(y, rows.iterrows()):
        ax.plot([r.lo, min(r.hi, 12)], [yi, yi], color=C[r.cfg], lw=1.2, solid_capstyle="round")
        ax.scatter(r.ssif, yi, marker=MK[r.cfg], color=C[r.cfg], s=24, edgecolor="white", linewidth=0.8, zorder=3)
        rob = X.get(f"{r.cfg}_{r.m}", {}).get("robust_ssif")
        if rob is not None and np.isfinite(rob):
            ax.scatter(rob, yi, marker="|", color=INK, s=30, linewidth=1.0, zorder=4)
    ax.set_yticks(y); ax.set_yticklabels(rows.label, fontsize=6.5); ax.set_xscale("log")
    ax.set_xlabel("Sample-size inflation vs walkway, SSIF = Var(ΔW)/Var(ΔR)\n(dot: estimate, line: 95% CI, tick: robust MAD-based)")
    ax.set_xticks([0.5, 1, 2, 4, 8]); ax.set_xticklabels(["0.5", "1", "2", "4", "8"]); _grid(ax)
    _save(fig, out, "Fig4_sample_size_inflation")


def fig5(X1, out):
    e1 = pd.DataFrame(X1).T; e1 = e1[(e1.n_participants_v2_with_failure > 0) & (e1.change_error_var_share_from_failures > 0)].copy()
    e1["cfg"] = [k.split("_", 1)[0] for k in e1.index]; e1["m"] = [k.split("_", 1)[1] for k in e1.index]
    e1 = e1.sort_values("change_error_var_share_from_failures")
    fig, ax = plt.subplots(figsize=(3.4, 2.8)); y = np.arange(len(e1))
    v = 100 * e1.change_error_var_share_from_failures.clip(lower=0)
    ax.hlines(y, 0, v, color=GRID, lw=1.6, zorder=1)          # dot plot (npj: no bare bar charts)
    for yi, (_, r) in zip(y, e1.iterrows()):
        ax.scatter(100 * max(r.change_error_var_share_from_failures, 0), yi, marker=MK[r.cfg], color=C[r.cfg], s=30,
                   edgecolor="white", linewidth=0.7, zorder=3)
        ax.text(100 * max(r.change_error_var_share_from_failures, 0) + 3.5, yi,
                f"{int(r.n_participants_v2_with_failure)}/{int(r.n_v2)} participants", va="center", fontsize=6, color=INK2)
    ax.set_yticks(y); ax.set_yticklabels([f"{NAME[c].split(' (')[0]} · {MET[m]}" for c, m in zip(e1.cfg, e1.m)], fontsize=6.5)
    ax.set_xlim(0, 125); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Share of change-error variance from participants\nwith a gross session failure (|z| > 5), %"); _grid(ax)
    _save(fig, out, "Fig5_gross_session_failures")


def fig6(X3, X4, out):
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.7), gridspec_kw={"width_ratios": [1, 1.35]})
    tot, noise = X4["var_total"], X4["var_pass_noise"]
    a.bar([0], [100 * noise / tot], color="#c9c8c2", width=0.55)
    a.bar([0], [100 * (1 - noise / tot)], bottom=[100 * noise / tot + 0.6], color=INK2, width=0.55)
    a.text(0, 100 * noise / tot / 2, f"pass noise {100 * noise / tot:.0f}%", ha="center", va="center", color=INK, fontsize=6.5)
    a.text(0, 50 + 100 * noise / tot / 2, f"between-visit\nstate difference\n{100 * (1 - noise / tot):.0f}%", ha="center", va="center", color="white", fontsize=6.5)
    a.set_xlim(-0.8, 0.8); a.set_xticks([]); a.set_ylabel("Variance of walkway gait-speed change, %")
    a.set_title(f"Walkway Δ gait speed, SD {X4['sd_change']:.3f} m/s (n={X4['n']})", fontsize=7, color=INK)
    for lab, col, ls in (("walkway", C["REF"], "-"), ("LB", C["LB"], "-"), ("FT", C["FT"], "--")):
        cur = X3["curves"][lab]["n_per_arm"]; r = np.array(sorted(map(float, cur))); n = np.array([cur[str(x)] if str(x) in cur else cur[x] for x in sorted(cur, key=float)])
        b.plot(r, n, color=col, ls=ls, lw=1.6, label={"walkway": "Walkway (reference)", "LB": NAME["LB"], "FT": NAME["FT"]}[lab])
    b.axvline(X3["reference_rate_mobilised"], color=INK2, lw=0.7, ls=":")
    b.text(X3["reference_rate_mobilised"] * 1.05, 2e5, "Mobilise-D decline\n0.016 m/s/yr", fontsize=6.3, color=INK2, va="top")
    b.set_xscale("log"); b.set_yscale("log"); b.set_xlabel("Assumed true annual decline in gait speed, m/s/yr")
    b.set_ylabel("n per arm (30% slowing, 80% power,\ntwo visits ≈1.3 y apart)"); b.legend(fontsize=6.5, loc="upper right"); _grid(b)
    _save(fig, out, "Fig6_state_fluctuation_and_design")


def main():
    cdir, ejson, out = sys.argv[1:4]; Path(out).mkdir(parents=True, exist_ok=True)
    A1, A2 = pd.read_csv(Path(cdir) / "agg_v1.csv"), pd.read_csv(Path(cdir) / "agg_v2.csv")
    R = json.load(open(Path(cdir) / "confirmatory_results.json")); X = json.load(open(ejson))
    rob = json.load(open(Path(ejson).parents[1] / "稳健性检验" / "exploratory_robust_ssif.json"))
    cache = Path(out) / "unit_estimates_with_CI.csv"
    if cache.exists():
        T = pd.read_csv(cache, header=[0, 1], index_col=[0, 1]); E, lo, hi = T["est"], T["lo"], T["hi"]
    else:
        E, lo, hi = unit_boot(A1, A2, B=int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
        pd.concat({"est": E, "lo": lo, "hi": hi}, axis=1).to_csv(cache)
    fig2(E, lo, hi, R, out); fig3(E, lo, hi, R, out); fig4(E, lo, hi, rob, out); fig5(X["E1"], out); fig6(X["E3"], X["E4"], out)
    print("figures written to", out)


if __name__ == "__main__":
    main()
