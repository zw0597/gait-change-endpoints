"""Manuscript figures v3 (npj Digital Medicine): 8 multi-panel figures drawn directly as vector graphics.
Usage: figs_v3.py <project_dir> <out_dir>
Colour system (validated with the dataviz palette validator; every series also has its own marker or a direct label):
  sensor configuration: lower back #2a78d6 (circle), feet #eb6834 (square), insoles #1baf7a (triangle); reference ink #52514e
  cohorts (Study 2): PD #2a78d6 o, MS #eb6834 s, COPD #1baf7a ^, hip fracture #52514e D
  error components: persistent b #6250d6, session-specific e #e34948
  variance sources: progression #6250d6, between-visit state #eda100, within-week sampling #9c9b95 (neutral = noise)
"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle
from scipy import stats

P, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
CFG = {"LB": ("#2a78d6", "o", "Lower back (mobgap)"), "FT": ("#eb6834", "s", "Feet (gaitmap)"), "IN": ("#1baf7a", "^", "Insoles")}
COH = {"PD": ("#2a78d6", "o", "Parkinson's disease"), "MS": ("#eb6834", "s", "Multiple sclerosis"),
       "COPD": ("#1baf7a", "^", "COPD"), "PFF": ("#52514e", "D", "Hip fracture")}
CB, CE = "#6250d6", "#e34948"
SRC = [("Progression heterogeneity", "#6250d6"), ("Between-visit state", "#eda100"), ("Within-week sampling", "#9c9b95")]
MET = {"stride_length": "stride length", "gait_speed": "gait speed", "cadence": "cadence", "stride_time_cv": "stride-time CV",
       "stance_time": "stance time", "swing_time": "swing time", "double_support_pct": "double support",
       "stride_length_cv": "stride-length CV"}
DMO = {"D1": "P90 walking speed", "D2": "Median walking speed", "D3": "Median stride length", "D4": "Median cadence",
       "D5": "Median stride duration", "D6": "Walking bouts per day", "D7": "Walking time per day", "D8": "P90 bout duration",
       "D9": "P90 cadence", "D10": "P90 stride length"}
plt.rcParams.update({"font.family": "Arial", "font.size": 7, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 600, "legend.frameon": False, "mathtext.fontset": "custom",
                     "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "axes.titlesize": 7, "legend.fontsize": 6.5, "pdf.fonttype": 42})
Z2 = (stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) ** 2
T5 = np.array([0, 0.5, 1, 1.5, 2.0]); SXX = ((T5 - T5.mean()) ** 2).sum()

# ------------------------------------------------------------------ data
UE = pd.read_csv(P / "09_图/unit_estimates_with_CI.csv", header=[0, 1], index_col=[0, 1])
E, LO, HI = UE["est"], UE["lo"], UE["hi"]
R1 = json.load(open(P / "08_结果/确证性分析_v1/confirmatory_results.json"))
RB = pd.read_csv(P / "08_结果/稳健性检验/robustness_table.csv")
RS = json.load(open(P / "08_结果/稳健性检验/exploratory_robust_ssif.json"))
X = json.load(open(P / "08_结果/探索性分析/exploratory_results.json"))
C = json.load(open(P / "08_结果/外部复现_MobiliseD_CVS/cvs_results_primary.json"))
FD = P / "09_图/fig_data"
H1D = np.load(FD / "h1_display.npz")
WK = pd.read_csv(FD / "walkway_change.csv", index_col=0).dropna(subset=["dspeed"])
PC = pd.read_csv(FD / "paired_change_stride_length.csv", index_col=0)


def mn(t):
    return str(t).replace("-", "−")


def panel(ax, s, x=-0.16, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left", color=INK)


def grid(ax, axis="both"):
    ax.grid(True, axis=axis, color=GRID, lw=0.45); ax.set_axisbelow(True)


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", facecolor="white", pad_inches=0.03)
    plt.close(fig)


def ulabel(cfg, m):
    return f"{CFG[cfg][2].split(' (')[0]} · {MET[m]}"


def mk_scatter(ax, x, y, cfg, s=24, z=3, **kw):
    col, mk, _ = CFG[cfg]
    ax.scatter(x, y, marker=mk, color=col, s=s, edgecolor="white", linewidth=0.7, zorder=z, **kw)


def cfg_legend(ax, **kw):
    h = [Line2D([], [], marker=CFG[c][1], color=CFG[c][0], ls="", ms=4.5, mec="white", mew=0.5, label=CFG[c][2]) for c in CFG]
    ax.legend(handles=h, **kw)


# ================================================================== Fig 1  mechanism
def fig1():
    fig = plt.figure(figsize=(7.2, 6.3))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1], height_ratios=[1, 1.02], wspace=0.32, hspace=0.72)
    # ---- a: error model, two contrasting units (simulated)
    ga = gs[0, 0].subgridspec(1, 2, wspace=0.12)
    rng = np.random.default_rng(7); n = 7
    R1v = rng.normal(1.05, 0.13, n); R2v = R1v + rng.normal(-0.02, 0.05, n)
    b = rng.normal(0, 0.07, n)
    for k, (title, sb, se_) in enumerate((("Persistent error\n(high $\\rho_e$)", 1.0, 0.012), ("Session-specific error\n(low $\\rho_e$)", 0.0, 0.07))):
        ax = fig.add_subplot(ga[0, k])
        e1, e2 = rng.normal(0, se_, n), rng.normal(0, se_, n)
        if sb == 0:
            e1, e2 = rng.normal(0, 0.07, n), rng.normal(0, 0.07, n)
        W1, W2 = R1v + sb * b + e1, R2v + sb * b + e2
        for i in range(n):
            ax.plot([0, 1], [R1v[i], R2v[i]], color=MUTED, lw=0.8, zorder=1)
            ax.plot([0, 1], [W1[i], W2[i]], color=CB if sb else CE, lw=1.0, ls="--", zorder=2)
            ax.scatter([0, 1], [W1[i], W2[i]], s=7, color=CB if sb else CE, zorder=3, lw=0)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Visit 1", "Visit 2"]); ax.set_xlim(-0.2, 1.2); ax.set_ylim(0.72, 1.42)
        ax.set_title(title, fontsize=6.8, color=INK, pad=3)
        if k == 0:
            ax.set_ylabel("Gait speed, m s$^{-1}$"); panel(ax, "a", x=-0.42, y=1.17)
        else:
            ax.set_yticklabels([])
        d1, d2 = W1 - R1v, W2 - R2v
        ax.text(0.5, 0.03, mn(f"corr($d_1$,$d_2$) = {np.corrcoef(d1, d2)[0, 1]:.2f}"), transform=ax.transAxes, ha="center",
                fontsize=6, color=INK2)
    axl = fig.add_subplot(ga[0, :], frameon=False); axl.set_xticks([]); axl.set_yticks([])
    axl.text(0.5, -0.33, r"$W_{ij}=R_{ij}+b_i+e_{ij}$,   $d_{ij}=W_{ij}-R_{ij}$,   $\rho_e=\mathrm{corr}(d_{i1},d_{i2})=\sigma_b^2/(\sigma_b^2+\sigma_e^2)$",
             transform=axl.transAxes, ha="center", fontsize=6.8, color=INK, va="top")
    axl.text(0.5, -0.44, r"$\mathrm{Var}(\Delta d_i)=2\,\sigma_e^2=2\,\sigma_d^2\,(1-\rho_e)$: $b_i$ cancels in a change score, $e_{ij}$ does not",
             transform=axl.transAxes, ha="center", fontsize=6.5, color=INK2, va="top")
    leg = [Line2D([], [], color=MUTED, lw=0.8, label="Reference $R$ (simulated, 7 people)"),
           Line2D([], [], color=CB, lw=1, ls="--", label="Wearable $W$, error mostly $b_i$"),
           Line2D([], [], color=CE, lw=1, ls="--", label="Wearable $W$, error mostly $e_{ij}$")]
    axl.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=5.9, handlelength=1.8, columnspacing=0.8)
    # ---- b: theory curves + observed units
    ax = fig.add_subplot(gs[0, 1])
    x = np.logspace(-3.6, np.log10(0.6), 200)          # 1 - ICC
    icc = 1 - x
    hl = []
    for rho, ls in ((0.0, "-"), (0.5, "--"), (0.8, "-."), (0.95, ":")):
        y = np.sqrt(2 * (1 - rho) * x / icc)
        ax.plot(x, y, color=MUTED, lw=0.8, ls=ls, zorder=1)
        hl.append(Line2D([], [], color=MUTED, lw=0.8, ls=ls, label=f"$\\rho_e$ = {rho:g}"))
    fail = {k: v["change_error_var_share_from_failures"] for k, v in X["E1"].items()}
    for (cfg, m), r in E.iterrows():
        mk_scatter(ax, 1 - r.icc, r.sce, cfg, s=26)
        if fail.get(f"{cfg}_{m}", 0) >= 0.5:
            ax.scatter(1 - r.icc, r.sce, s=70, facecolor="none", edgecolor=INK, lw=0.6, zorder=2)
    for (cfg, m) in (("FT", "stride_length_cv"), ("IN", "stride_time_cv"), ("FT", "stride_time_cv")):
        r = E.loc[(cfg, m)]
        ax.annotate(ulabel(cfg, m), (1 - r.icc, r.sce), xytext=(-7, 0), textcoords="offset points", fontsize=5.7,
                    color=INK2, ha="right", va="center")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(2e-4, 1.2); ax.set_ylim(0.012, 12)
    ax.set_xlabel("Single-visit disagreement, 1 \u2212 ICC(A,1) (visit 1, n = 95\u201398)")
    ax.set_ylabel("Standardised change error, SCE (n = 39\u201343)")
    ax.text(0.0, 1.1, r"stationary error model: $\mathrm{SCE}\approx[\,2(1-\rho_e)(1-\mathrm{ICC})/\mathrm{ICC}\,]^{1/2}$",
            transform=ax.transAxes, va="bottom", fontsize=6.4, color=INK)
    ax.text(0.0, 1.03, "points: 17 observed units; ring: >50% of change-error variance from gross session failures",
            transform=ax.transAxes, va="bottom", fontsize=5.8, color=INK2)
    lg = ax.legend(handles=hl, loc="upper left", fontsize=5.7, ncol=4, handlelength=1.9, columnspacing=0.7, handletextpad=0.3,
                   borderaxespad=0.2)
    ax.add_artist(lg)
    cfg_legend(ax, loc="lower right", fontsize=5.8, handletextpad=0.2)
    grid(ax); panel(ax, "b", x=-0.2, y=1.17)
    # ---- c: real-world variance structure (simulated from fitted PD components)
    ax = fig.add_subplot(gs[1, 0])
    d = C["PD"]["components"]["D1"]
    rng = np.random.default_rng(11)
    b0, b1 = 1.13, d["b1"]; u1 = -1.2 * np.sqrt(d["v_u1"])
    state = np.array([0.05, -0.07, 0.03, -0.06, 0.06])
    nday = 7; sd_day = np.sqrt(d["s2_samp"] * nday)
    tt = np.linspace(0, 2, 50)
    ax.plot(tt, b0 + b1 * tt, color=MUTED, lw=0.9, ls="--", label="Population mean change $\\beta_1$")
    ax.plot(tt, b0 + (b1 + u1) * tt, color=SRC[0][1], lw=1.3, label="Person's progression $\\beta_1+u_{1i}$")
    for j, t in enumerate(T5):
        mu = b0 + (b1 + u1) * t + state[j]
        days = mu + rng.normal(0, sd_day, nday)
        ax.scatter(t + rng.uniform(-0.06, 0.06, nday), days, s=6, color=SRC[2][1], zorder=2, lw=0)
        ax.scatter(t, days.mean(), s=26, marker="D", color=SRC[1][1], edgecolor="white", lw=0.6, zorder=4)
        ax.plot([t, t], [b0 + (b1 + u1) * t, mu], color=SRC[1][1], lw=1.1, zorder=3)
    ax.scatter([], [], s=24, marker="D", color=SRC[1][1], label="Visit (weekly) mean: state $s_{ij}$")
    ax.scatter([], [], s=8, color=SRC[2][1], label="Daily values: sampling $m_{ij}$")
    ax.set_xticks(T5); ax.set_xticklabels(["V1", "V2", "V3", "V4", "V5"]); ax.set_xlabel("Visit (years 0\u20132); one simulated participant, fitted PD variance components")
    ax.set_ylabel("P90 walking speed, m s$^{-1}$"); ax.set_ylim(0.62, 1.55)
    ax.legend(loc="upper right", fontsize=5.8, handlelength=1.6, ncol=1)
    ax.text(0.02, 0.04, r"$Y_{ij}=\beta_0+\beta_1t_{ij}+u_{0i}+u_{1i}t_{ij}+s_{ij}+m_{ij}$" "\n"
            r"$\sigma^2_{\mathrm{res}}=\sigma^2_{\mathrm{state}}+\sigma^2_{\mathrm{samp}}$,   $R_L=\sigma^2_{u0}/(\sigma^2_{u0}+\sigma^2_{\mathrm{res}})$",
            transform=ax.transAxes, fontsize=6.2, color=INK, va="bottom")
    grid(ax, "y"); panel(ax, "c", x=-0.16)
    # ---- d: what each lever acts on
    ax = fig.add_subplot(gs[1, 1]); ax.set_xlim(0, 7.9); ax.set_ylim(-0.6, 10.2); ax.axis("off")
    cols = ["Persistent error $b_i$", "Session error $e_{ij}$", "Gross failures", "Sampling $\\sigma^2_{\\mathrm{samp}}$",
            "State $\\sigma^2_{\\mathrm{state}}$", "Progression $\\sigma^2_{u1}$"]
    cx = 4.1 + np.arange(6) * 0.72
    for j_, c in enumerate(cols):
        ax.text(cx[j_] - 0.05, 8.35, c, ha="left", va="bottom", fontsize=6.0, color=INK, rotation=40, rotation_mode="anchor")
    blocks = [("Estimable from", [("Single-visit validation", [1, 1, 1, 2, 0, 0]),
                                  ("Reference, two visits (Study 1)", [2, 2, 2, 0, 1, 0]),
                                  ("Five real-world visits (Study 2)", [0, 0, 0, 2, 1, 2])]),
              ("Reduced by", [("Better sensor or algorithm", [0, 1, 1, 0, 0, 0]), ("Session-level quality control", [0, 0, 2, 0, 0, 0]),
                              ("Doubling monitoring days", [0, 0, 0, 1, 0, 0]), ("Five visits (slope)", [0, 1, 0, 1, 1, 0]),
                              ("Enrich for faster progressors", [0, 0, 0, 0, 0, 1])])]
    y = 8.05
    for bt, rows in blocks:
        ax.plot([0, 7.9], [y, y], color=INK2, lw=0.6); y -= 0.42
        ax.text(0, y, bt, fontsize=6.2, fontweight="bold", color=INK, va="center"); y -= 0.62
        for lab, v in rows:
            ax.text(0.12, y, lab, ha="left", va="center", fontsize=5.9, color=INK)
            for j_, sv in enumerate(v):
                if sv == 2:
                    ax.scatter(cx[j_], y, s=30, color=INK, zorder=3)
                elif sv == 1:
                    ax.scatter(cx[j_], y, s=30, facecolor="white", edgecolor=INK, lw=0.8, zorder=3)
                else:
                    ax.scatter(cx[j_], y, s=4, color="#c9c8c2", zorder=3)
            y -= 0.62
        y += 0.2
    ax.plot([0, 7.9], [y, y], color=INK2, lw=0.6); y -= 0.45
    sh = [4 * d["v_u1"], 2 * d["s2_state"], 2 * d["s2_samp"]]; tot = sum(sh)
    ax.text(0.0, y, "% of Var(2-year change), PD", fontsize=6.0, va="center", color=INK)
    for j_, k in ((3, 2), (4, 1), (5, 0)):
        ax.text(cx[j_], y, f"{100 * sh[k] / tot:.0f}", ha="center", va="center", fontsize=6.4, color=INK, fontweight="bold")
    ax.text(0.0, y - 0.75, "filled: fully;  open: partly or jointly;  grey: not at all", fontsize=5.7, color=INK2, va="center")
    panel(ax, "d", x=-0.02, y=0.99)
    save(fig, "Fig1")


# ================================================================== Fig 2  framework (algorithm figure)
def fig2():
    fig = plt.figure(figsize=(7.2, 4.7)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 66); ax.axis("off")

    def lane(y0, title, color, stages):
        ax.text(3.2, y0 + 1.0, title, fontsize=7.5, fontweight="bold", color=INK, va="bottom")
        ax.plot([1, 99], [y0, y0], color=color, lw=1.4)
        xs = np.linspace(1, 99, len(stages) + 1)
        for k, (head, body, eq) in enumerate(stages):
            x0 = xs[k] + 0.6
            ax.text(x0, y0 - 1.6, f"{k + 1}  {head}", fontsize=6.6, fontweight="bold", color=INK, va="top")
            ax.text(x0, y0 - 5.0, body, fontsize=5.9, color=INK2, va="top", linespacing=1.35)
            if eq:
                ax.text(x0, y0 - 14.2, eq, fontsize=6.3, color=INK, va="top", linespacing=1.55)
            if k < len(stages) - 1:
                ax.annotate("", xy=(xs[k + 1] + 0.2, y0 - 2.4), xytext=(xs[k + 1] - 1.6, y0 - 2.4),
                            arrowprops=dict(arrowstyle="-|>", color=color, lw=0.8, mutation_scale=7))
            if k > 0:
                ax.plot([xs[k], xs[k]], [y0 - 0.8, y0 - 22.5], color=GRID, lw=0.6)

    lane(62.5, "Study 1 · Laboratory, reference at every visit (WearGait-PD; osf.io/2vqfd)", "#2a78d6", [
        ("Data", "100 PD at visit 1; 43 again\nafter ≥6 months (median 16 mo)\n13 IMUs (100 Hz), insoles,\npressure walkway, video\nself-paced + fast walking", None),
        ("Strides", "Reference: heel centroid of\nraw walkway footprints\nLower back: mobgap 1.2.0\nFeet: gaitmap 2.5.2 (DTW,\nRTS Kalman); insoles: 5% force", r"$\mathrm{ICC}_{\mathrm{ref}}\geq0.989$" "\nvs PKMAS export"),
        ("Matching", "One-to-one Hungarian\nassignment on initial-\ncontact times, tolerance\n±0.15 s; ≥4 matched strides\nper participant·visit·task", r"$\min\sum_{k}|t^W_{k}-t^R_{\pi(k)}|$"),
        ("Error decomposition", "17 units = metric ×\nconfiguration\nsession means, then per unit:", r"$d=W-R$" "\n" r"$\rho_e=\mathrm{corr}(d_1,d_2)$" "\n"
                                r"$\mathrm{SCE}=\mathrm{sd}(\Delta d)/\mathrm{sd}(R_1)$" "\n" r"$\mathrm{SSIF}=\mathrm{Var}(\Delta W)/\mathrm{Var}(\Delta R)$"),
        ("Pre-registered tests", "H1 Kendall τ vs noise ceiling\nH2 random-effects τ, Spearman,\n     sign test\nH3 Pitman–Morgan (Holm)\nH4 mixed model on passes", r"bootstrap: 5,000" "\nparticipant resamples"),
    ])
    lane(35.5, "Study 2 · Real world, five visits over two years (Mobilise-D CVS; osf.io/jzhfr)", "#eda100", [
        ("Data", "PD 545, MS 567, COPD 563,\nhip fracture 472\nlower-back sensor, 7 days\nat each of 5 visits\nwalking-bout outcomes", None),
        ("Weekly outcomes", "10 pre-specified outcomes\nvalid week: ≥3 valid days\n1,000 bootstrap resamples\nof days per participant-\nvisit", r"$\sigma^2_{\mathrm{samp},ij}=\mathrm{Var}_{\mathrm{boot}}(Y_{ij})$"),
        ("Mixed model", "random intercept + slope\nunstructured covariance\nREML, time in years", r"$Y_{ij}=\beta_0+\beta_1t_{ij}$" "\n" r"$\;\;+u_{0i}+u_{1i}t_{ij}+\varepsilon_{ij}$"),
        ("Decomposition", "state = residual minus\nsampling variance\nreliability at one visit vs\nstability over two years", r"$\sigma^2_{\mathrm{state}}=\sigma^2_{\mathrm{res}}-\sigma^2_{\mathrm{samp}}$" "\n"
                          r"$R_w=\sigma^2_{bp}/(\sigma^2_{bp}+\sigma^2_{\mathrm{samp}})$" "\n" r"$R_L=\sigma^2_{u0}/(\sigma^2_{u0}+\sigma^2_{\mathrm{res}})$"),
        ("Design + tests", "n per arm, 30% slowing,\n80% power, α = 0.05\nH6, H8 bootstrap (1,000)\nH7 sign test, noise ceiling", r"$n=2(z_{0.975}+z_{0.80})^2$" "\n" r"$\;\times[\sigma^2_{u1}+\sigma^2_{\mathrm{res}}/S_{tt}]/\delta^2$"),
    ])
    # timeline
    y = 5.6; ax.plot([3, 97], [y, y], color=INK2, lw=0.7)
    ax.text(3.2, y + 3.9, "Order of events on 5 December 2026 (git tags; every confirmatory analysis frozen before its data were opened)",
            fontsize=6.6, fontweight="bold", color=INK)
    ev = [(11 + 20 / 60, "Study 1 registered\nosf.io/2vqfd", "#2a78d6"), (13 + 28 / 60, "pipeline-freeze cf018fc\nthen visit-2 download", "#2a78d6"),
          (14 + 35 / 60, "analysis-freeze 4807d24\nthen visit-2 analysis", "#2a78d6"), (16 + 48 / 60, "Study 2 registered\nosf.io/jzhfr", "#eda100"),
          (18 + 19 / 60, "cvs-analysis-freeze aac18c4\nthen first model fit", "#eda100")]
    t0, t1 = 10.8, 18.9
    for t, lab, col in ev:
        xx = 3 + (t - t0) / (t1 - t0) * 94
        ax.scatter(xx, y, s=22, color=col, zorder=3, edgecolor="white", lw=0.6)
        ax.text(xx, y + 1.3, f"{int(t):02d}:{int(round((t % 1) * 60)):02d}", ha="center", fontsize=6, color=INK, va="bottom")
        ax.text(xx, y - 1.4, lab, ha="center", va="top", fontsize=5.8, color=INK2, linespacing=1.2)
    for lab, yy in (("a", 69), ("b", 37.5)):
        pass
    ax.text(0.3, 63.3, "a", fontsize=9, fontweight="bold"); ax.text(0.3, 36.3, "b", fontsize=9, fontweight="bold"); ax.text(0.3, 9.3, "c", fontsize=9, fontweight="bold")
    save(fig, "Fig2")


# ================================================================== Fig 3  Study 1: single visit vs change (H1, H2)
def fig3():
    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.05], wspace=0.42, hspace=0.78)
    # a rank-rank
    ax = fig.add_subplot(gs[0, 0])
    ri = stats.rankdata(-E.icc.values); rs = stats.rankdata(E.sce.values)
    ax.plot([0, 18], [0, 18], color=MUTED, lw=0.7, ls="--")
    for (k, (cfg, m)), a, b in zip(enumerate(E.index), ri, rs):
        mk_scatter(ax, a, b, cfg, s=24)
    ax.set_xlim(0, 18); ax.set_ylim(0, 18); ax.set_xticks([1, 5, 9, 13, 17]); ax.set_yticks([1, 5, 9, 13, 17])
    ax.set_xlabel("Rank by single-visit ICC (1 = best)"); ax.set_ylabel("Rank by change error SCE (1 = best)")
    h = R1["H1"]
    ax.text(0.97, 0.04, f"Kendall \u03c4 = {h['tau']:.2f}\n(95% CI {h['ci'][0]:.2f}\u2013{h['ci'][1]:.2f})", transform=ax.transAxes, va="bottom", ha="right", fontsize=6.2)
    cfg_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.24), fontsize=5.8, handletextpad=0.1, ncol=2, columnspacing=0.6)
    grid(ax); panel(ax, "a", x=-0.27)
    # b noise ceiling
    ax = fig.add_subplot(gs[0, 1])
    ceil = H1D["ceiling"]; bins = np.linspace(0.2, 1.0, 33)
    hh, _, _ = ax.hist(ceil, bins=bins, color="#c9c8c2", edgecolor="white", lw=0.4, density=True)
    ymax = hh.max() * 1.75
    ax.axvspan(h["ci"][0], h["ci"][1], ymax=0.56, color=INK, alpha=0.07, lw=0)
    ax.axvline(h["tau"], ymax=0.6, color=INK, lw=1.2)
    ax.axvline(0.5, ymax=0.6, color=CE, lw=0.8, ls="--")
    ax.text(0.485, hh.max() * 0.72, "H1 threshold\n\u03c4 \u2264 0.50", color=CE, fontsize=5.8, ha="right", va="bottom")
    ax.text(h["tau"] + 0.015, hh.max() * 1.1, f"observed \u03c4 = {h['tau']:.2f}\n(95% CI {h['ci'][0]:.2f}\u2013{h['ci'][1]:.2f})", fontsize=5.8,
            va="bottom", ha="left", color=INK)
    ax.text(0.03, 0.98, f"grey: noise ceiling, identical\ntrue ranks (median {h['ceiling_median']:.2f})\nH1 decision: {h['decision']}",
            transform=ax.transAxes, ha="left", va="top", fontsize=5.8, color=INK2)
    taus = RB.H1_tau.values
    ax.scatter(taus, np.full(len(taus), -0.07 * ymax), marker="|", s=40, color=INK2, lw=0.8, clip_on=False)
    ax.text(0.21, -0.07 * ymax, "robustness\nscenarios", fontsize=5.4, color=INK2, va="center", ha="left")
    ax.set_ylim(-0.13 * ymax, ymax); ax.set_xlim(0.2, 1.0)
    ax.set_xlabel("Kendall \u03c4 (ICC vs SCE ranks)"); ax.set_ylabel("Density"); ax.set_yticks([])
    panel(ax, "b", x=-0.12)
    # d within vs across
    ax = fig.add_subplot(gs[0, 2])
    ax.plot([-0.3, 1], [-0.3, 1], color=MUTED, lw=0.7, ls="--")
    for (cfg, m), r in E.iterrows():
        ax.errorbar(r.rho_within, r.rho_e, yerr=[[r.rho_e - LO.loc[(cfg, m), "rho_e"]], [HI.loc[(cfg, m), "rho_e"] - r.rho_e]],
                    fmt="none", ecolor=CFG[cfg][0], elinewidth=0.6, alpha=0.5, zorder=2)
        mk_scatter(ax, r.rho_within, r.rho_e, cfg, s=22)
    h2 = R1["H2"]
    ax.text(0.04, 0.98, mn(f"Spearman $r_s$ = {h2['h2b_rs']:.2f} (95% CI {h2['h2b_ci'][0]:.2f} to {h2['h2b_ci'][1]:.2f})\n"
                        f"below identity: {h2['h2c_below']} of {h2['h2c_n']} units, P = {h2['h2c_p']:.3f}"),
            transform=ax.transAxes, va="top", fontsize=5.9)
    ax.set_xlim(0.2, 1.0); ax.set_ylim(-0.6, 1.55); ax.set_yticks([-0.5, 0, 0.5, 1.0])
    ax.set_xlabel("Within-visit persistence $\\rho_{\\mathrm{within}}$\n(self-paced vs fast, same donning)")
    ax.set_ylabel("Across-visit persistence $\\rho_e$")
    grid(ax); panel(ax, "c", x=-0.27)
    # c forest of rho_e (bottom, full width)
    ax = fig.add_subplot(gs[1, :])
    order = sorted(E.index, key=lambda k: ({"LB": 0, "FT": 1, "IN": 2}[k[0]], E.loc[k, "rho_e"]))
    xs = np.arange(len(order)); xs = xs + np.array([{"LB": 0, "FT": 0.6, "IN": 1.2}[k[0]] for k in order])
    for x0, k in zip(xs, order):
        r = E.loc[k]
        ax.plot([x0, x0], [LO.loc[k, "rho_e"], HI.loc[k, "rho_e"]], color=CFG[k[0]][0], lw=1.1, solid_capstyle="round")
        mk_scatter(ax, x0, r.rho_e, k[0], s=26, z=4)
        ax.scatter(x0, r.rho_within, marker=CFG[k[0]][1], facecolor="white", edgecolor=CFG[k[0]][0], s=20, lw=0.8, zorder=3)
        ax.plot([x0, x0], sorted([r.rho_within, r.rho_e]), color=CFG[k[0]][0], lw=0.5, ls=":", zorder=2)
    ax.axhline(0, color=INK2, lw=0.5)
    ax.set_xticks(xs); ax.set_xticklabels([MET[k[1]] for k in order], rotation=35, ha="right", fontsize=6.2)
    ax.set_ylabel("Error persistence"); ax.set_ylim(-0.75, 1.1); ax.set_xlim(xs[0] - 0.6, xs[-1] + 0.6)
    for cfg in CFG:
        xx = [x0 for x0, k in zip(xs, order) if k[0] == cfg]
        ax.text(np.mean(xx), 1.01, CFG[cfg][2], ha="center", va="bottom", fontsize=6.4, color=CFG[cfg][0], fontweight="bold",
                transform=ax.get_xaxis_transform())
    hdl = [Line2D([], [], marker="o", color=INK2, ls="-", lw=1.1, ms=4.5, mec="white", label="$\\rho_e$ across visits (95% CI)"),
           Line2D([], [], marker="o", color=INK2, ls="", ms=4, mfc="white", label="$\\rho_{\\mathrm{within}}$ within visit")]
    ax.legend(handles=hdl, loc="lower right", fontsize=6, ncol=2)
    ax.text(0.005, 0.04, f"between-unit SD of Fisher-z $\\rho_e$ = {h2['h2a_tau']:.2f} (95% CI {h2['h2a_ci'][0]:.2f}–{h2['h2a_ci'][1]:.2f}); H2a supported",
            transform=ax.transAxes, fontsize=6.1, color=INK)
    grid(ax, "y"); panel(ax, "d", x=-0.06, y=1.01)
    save(fig, "Fig3")


# ================================================================== Fig 4  sample-size inflation and gross failures
def fig4():
    fig = plt.figure(figsize=(7.2, 5.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.25], height_ratios=[1, 1.15], wspace=0.95, hspace=0.55)
    # a SSIF forest
    ax = fig.add_subplot(gs[:, 0])
    rows = sorted(E.index, key=lambda k: ({"LB": 0, "FT": 1, "IN": 2}[k[0]], -E.loc[k, "ssif"]))
    y = np.arange(len(rows))[::-1] + np.array([{"LB": 1.2, "FT": 0.6, "IN": 0}[k[0]] for k in rows])
    ax.axvspan(0.5, 1, color="#f2f1ee", lw=0, zorder=0)
    ax.axvline(1, color=INK2, lw=0.7, ls="--")
    for yi, k in zip(y, rows):
        r = E.loc[k]; col = CFG[k[0]][0]
        ax.plot([LO.loc[k, "ssif"], min(HI.loc[k, "ssif"], 30)], [yi, yi], color=col, lw=1.1, solid_capstyle="round")
        mk_scatter(ax, r.ssif, yi, k[0], s=22, z=4)
        rob = RS.get(f"{k[0]}_{k[1]}", {}).get("robust_ssif")
        if rob is not None and np.isfinite(rob):
            ax.scatter(rob, yi, marker="|", color=INK, s=28, lw=1.0, zorder=5)
    ax.set_yticks(y); ax.set_yticklabels([MET[k[1]] for k in rows], fontsize=6.2)
    ax.set_xscale("log"); ax.set_xlim(0.35, 30); ax.set_xticks([0.5, 1, 2, 5, 10, 20]); ax.set_xticklabels(["0.5", "1", "2", "5", "10", "20"])
    ax.set_xlabel("Sample-size inflation factor\nSSIF = Var(ΔW)/Var(ΔR)")
    for cfg in CFG:
        yy = [yi for yi, k in zip(y, rows) if k[0] == cfg]
        ax.text(1.02, np.mean(yy), CFG[cfg][2].split(" (")[0], transform=ax.get_yaxis_transform(), rotation=270, va="center",
                ha="left", fontsize=6.2, color=CFG[cfg][0], fontweight="bold")
    h3 = R1["H3"]["h3a_LB_stride_length"]
    hdl = [Line2D([], [], marker="o", color=INK2, ls="-", lw=1.1, ms=4, mec="white", label="estimate, 95% CI"),
           Line2D([], [], marker="|", color=INK, ls="", ms=6, mew=1.0, label="robust (MAD) ratio"),
           Rectangle((0, 0), 1, 1, color="#f2f1ee", label="less variable than walkway")]
    ax.legend(handles=hdl, loc="upper center", bbox_to_anchor=(0.45, -0.1), fontsize=5.9, ncol=1)
    ax.text(0.98, 0.995, f"lower back, stride length:\nSSIF {h3['ssif']:.2f}, Holm P = {h3['holm_p']:.3f}", transform=ax.transAxes,
            ha="right", va="top", fontsize=5.8, color=INK)
    grid(ax, "x"); panel(ax, "a", x=-0.45, y=1.0)
    # b paired change
    ax = fig.add_subplot(gs[0, 1])
    lim = 0.42
    ax.plot([-lim, lim], [-lim, lim], color=MUTED, lw=0.7, ls="--")
    for cfg in ("LB", "FT"):
        g = PC[PC.cfg == cfg]
        mk_scatter(ax, g.dR, g.dW, cfg, s=16)
        f = g[g.failure]
        ax.scatter(f.dR, f.dW, s=60, facecolor="none", edgecolor=INK, lw=0.7, zorder=5)
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
    ax.set_xlabel("Walkway change ΔR, m"); ax.set_ylabel("Wearable change ΔW, m")
    s_lb = PC[PC.cfg == "LB"]; s_ft = PC[PC.cfg == "FT"]
    ax.text(1.06, 0.98, "Stride length, n = 43\n"
                        f"lower back: SSIF {s_lb.dW.var() / s_lb.dR.var():.2f}\nfeet: SSIF {s_ft.dW.var() / s_ft.dR.var():.2f}\n\nring: participant with\na gross session failure\n\ndashed: identity",
            transform=ax.transAxes, va="top", fontsize=5.9)
    grid(ax); panel(ax, "b", x=-0.42, y=1.0)
    # c gross failures
    ax = fig.add_subplot(gs[1, 1])
    e1 = pd.DataFrame(X["E1"]).T
    e1 = e1[(e1.n_participants_v2_with_failure > 0) & (e1.change_error_var_share_from_failures > 0)].copy()
    e1["cfg"] = [k.split("_", 1)[0] for k in e1.index]; e1["m"] = [k.split("_", 1)[1] for k in e1.index]
    e1 = e1.sort_values("change_error_var_share_from_failures"); yy = np.arange(len(e1))
    for yi, (_, r) in zip(yy, e1.iterrows()):
        v = 100 * r.change_error_var_share_from_failures; fv = 100 * r.fail_rate_v1
        ax.plot([0, v], [yi, yi], color=GRID, lw=1.4, zorder=1)
        mk_scatter(ax, v, yi, r.cfg, s=24)
        ax.scatter(fv, yi, marker="x", color=INK, s=14, lw=0.8, zorder=4)
        ax.text(103, yi, f"{int(r.n_participants_v2_with_failure)}/{int(r.n_v2)}", va="center", fontsize=5.8, color=INK2)
    ax.text(103, len(e1) - 0.2, "people", fontsize=5.6, color=INK2, va="bottom")
    ax.set_yticks(yy); ax.set_yticklabels([ulabel(c, m) for c, m in zip(e1.cfg, e1.m)], fontsize=6.0)
    ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("% of change-error variance from\nparticipants with a gross failure")
    hdl = [Line2D([], [], marker="o", color=INK2, ls="", ms=4, label="share of change error"),
           Line2D([], [], marker="x", color=INK, ls="", ms=4, label="failure rate, single visit")]
    ax.legend(handles=hdl, loc="upper center", bbox_to_anchor=(0.35, -0.3), fontsize=5.8, ncol=2)
    grid(ax, "x"); panel(ax, "c", x=-0.75, y=1.0)
    save(fig, "Fig4")


# ================================================================== Fig 5  the reference itself changes
def fig5():
    fig = plt.figure(figsize=(7.2, 4.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], wspace=0.48, hspace=0.62)
    ax = fig.add_subplot(gs[0, :])
    w = WK.sort_values("dspeed"); x = np.arange(len(w))
    ax.axhline(0, color=INK2, lw=0.6)
    ax.errorbar(x, w.dspeed, yerr=1.96 * w.se, fmt="none", ecolor=MUTED, elinewidth=0.9, zorder=2)
    ax.scatter(x, w.dspeed, s=16, color="#52514e", zorder=3, edgecolor="white", lw=0.5)
    m = X["E4"]
    ax.axhline(m["mean_change"], color=CE, lw=0.8, ls="--")
    ax.text(len(w) - 0.5, m["mean_change"] - 0.012, mn(f"mean change {m['mean_change']:.3f} m s$^{{-1}}$"), color=CE, fontsize=6, ha="right", va="top")
    ax.set_xticks([]); ax.set_xlim(-1, len(w)); ax.set_xlabel(f"Participants with PD, ordered by change (n = {m['n']})")
    ax.set_ylabel("Walkway gait-speed change\nvisit 2 − visit 1, m s$^{-1}$")
    ax.text(0.01, 0.96, f"Variance of change: {100 * (1 - m['var_pass_noise'] / m['var_total']):.0f}% between-visit difference in the person, "
                        f"{100 * m['var_pass_noise'] / m['var_total']:.0f}% pass-to-pass measurement noise\nbars: 95% interval from within-visit pass noise",
            transform=ax.transAxes, va="top", fontsize=6.2)
    grid(ax, "y"); panel(ax, "a", x=-0.07)
    for j, (col, lab, key) in enumerate((("dhrs", "Δ hours since last levodopa dose", "spearman_dspeed_dhrs"),
                                          ("dupdrs", "Δ MDS-UPDRS-III", "spearman_dspeed_dupdrs"))):
        ax = fig.add_subplot(gs[1, j]); g = WK.dropna(subset=[col])
        ax.axhline(0, color=GRID, lw=0.6); ax.axvline(0, color=GRID, lw=0.6)
        ax.scatter(g[col], g.dspeed, s=14, color="#52514e", edgecolor="white", lw=0.5)
        r = m[key]
        ax.text(0.97, 0.97, mn(f"Spearman \u03c1 = {r['rho']:.2f}\nP = {r['p']:.2f}, n = {r['n']}"), transform=ax.transAxes, va="top", ha="right", fontsize=6.1)
        ax.set_xlabel(lab); ax.set_ylabel("Gait-speed change, m s$^{-1}$" if j == 0 else "")
        grid(ax); panel(ax, "bc"[j], x=-0.3 if j == 0 else -0.2)
    ax = fig.add_subplot(gs[1, 2]); X3 = X["E3"]
    for lab, col, ls, name in (("walkway", "#52514e", "-", "Walkway"), ("LB", CFG["LB"][0], "-", "Lower back"), ("FT", CFG["FT"][0], "--", "Feet")):
        cur = X3["curves"][lab]["n_per_arm"]; r = np.array(sorted(map(float, cur))); n = np.array([cur[k] for k in sorted(cur, key=float)])
        ax.plot(r, n, color=col, ls=ls, lw=1.4, label=name)
    ax.axvline(X3["reference_rate_mobilised"], color=INK2, lw=0.7, ls=":")
    ax.text(X3["reference_rate_mobilised"] * 1.1, 2.5e5, "real-world\ndecline in PD\n0.016 m s$^{-1}$ yr$^{-1}$", fontsize=5.7, color=INK2, va="top")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Assumed annual decline, m s$^{-1}$ yr$^{-1}$")
    ax.set_ylabel("n per arm (30% slowing,\ntwo visits 1.3 years apart)"); ax.legend(loc="lower left", fontsize=6, handlelength=1.6)
    ax.set_ylim(80, 3e5)
    grid(ax); panel(ax, "d", x=-0.36)
    save(fig, "Fig5")


# ================================================================== Fig 6  Study 2 variance decomposition (H6)
def fig6():
    fig = plt.figure(figsize=(7.2, 5.8))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1], height_ratios=[1, 1.2], wspace=0.5, hspace=0.62)
    ax = fig.add_subplot(gs[0, 0]); cohorts = list(COH); y = np.arange(len(cohorts))[::-1]
    for yi, c in zip(y, cohorts):
        d = C[c]["components"]["D1"]; parts = [4 * d["v_u1"], 2 * d["s2_state"], 2 * d["s2_samp"]]; tot = sum(parts); left = 0
        for (lab, col), p in zip(SRC, parts):
            wv = 100 * p / tot
            ax.barh(yi, wv - 0.8, left=left + 0.4, color=col, height=0.62)
            if wv > 7:
                ax.text(left + wv / 2, yi, f"{wv:.0f}", ha="center", va="center", fontsize=6.3, color="white" if col != "#eda100" else INK)
            left += wv
    ax.set_yticks(y); ax.set_yticklabels([COH[c][2] for c in cohorts]); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("% of variance of 2-year change in P90 walking speed")
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    ax.legend(handles=[Rectangle((0, 0), 1, 1, color=col) for _, col in SRC], labels=[l for l, _ in SRC],
              loc="upper center", bbox_to_anchor=(0.45, -0.3), fontsize=6, ncol=3, handlelength=1.2, columnspacing=1.0)
    ax.text(0, 1.04, r"$\mathrm{Var}(\Delta_{2y})=4\sigma^2_{u1}+2\sigma^2_{\mathrm{state}}+2\sigma^2_{\mathrm{samp}}$", transform=ax.transAxes, fontsize=6.4)
    panel(ax, "a", x=-0.36, y=1.04)
    ax = fig.add_subplot(gs[0, 1])
    lab3 = [("SD of annual slope", "v_u1", SRC[0][1], -0.22), ("SD of state", "s2_state", SRC[1][1], 0), ("SD of weekly sampling", "s2_samp", SRC[2][1], 0.22)]
    for j_, c in enumerate(cohorts):
        d = C[c]["components"]["D1"]
        for lab, key, col, dx in lab3:
            ax.scatter(j_ + dx, np.sqrt(d[key]), color=col, marker="o", s=24, edgecolor="white", lw=0.5, zorder=3)
    h6 = C["PD"]["H6b"]
    ax.set_xticks(range(4)); ax.set_xticklabels(["PD", "MS", "COPD", "Hip fracture"]); ax.set_ylim(0, 0.14); ax.set_xlim(-0.5, 3.5)
    ax.set_ylabel("SD, m s$^{-1}$ (slope per year)")
    hdl = [Line2D([], [], marker="o", color=col, ls="", ms=4.5, label=lab) for lab, _, col, _ in lab3]
    ax.legend(handles=hdl, loc="upper center", bbox_to_anchor=(0.45, -0.18), fontsize=6, ncol=1)
    ax.text(0.03, 0.98, f"PD: SD state \u2212 SD slope = {h6['diff']:.3f}\n(95% CI {h6['ci'][0]:.3f}\u2013{h6['ci'][1]:.3f}); H6b supported",
            transform=ax.transAxes, va="top", fontsize=5.9)
    grid(ax, "y"); panel(ax, "b", x=-0.3, y=1.04)
    ax = fig.add_subplot(gs[1, :]); dm = list(DMO); xx = np.arange(len(dm))
    ax.axhline(0.5, color=INK2, lw=0.6, ls="--")
    ax.text(4.5, 0.49, "H6a threshold 0.5", fontsize=5.8, color=INK2, va="top", ha="center")
    for j_, c in enumerate(cohorts):
        col, mk, name = COH[c]; v = [C[c]["components"][d]["state_share"] for d in dm]
        ax.scatter(xx + (j_ - 1.5) * 0.16, v, color=col, marker=mk, s=22, edgecolor="white", lw=0.5, zorder=3, label=name)
    p = C["PD"]["H6a"]
    ax.plot([xx[0] - 0.24] * 2, p["ci"], color=COH["PD"][0], lw=1.2, zorder=2)
    ax.set_xticks(xx); ax.set_xticklabels([DMO[d] for d in dm], fontsize=6.2, rotation=25, ha="right"); ax.set_ylim(0, 1); ax.set_xlim(-0.6, len(dm) - 0.4)
    ax.set_ylabel("State share of residual\nvisit-level variance $\\sigma^2_{\\mathrm{state}}/\\sigma^2_{\\mathrm{res}}$")
    ax.legend(loc="lower left", ncol=4, fontsize=6, handletextpad=0.2, columnspacing=1.0)
    ax.text(0.0, 1.02, mn(f"PD primary outcome {p['state_share']:.2f} (95% CI {p['ci'][0]:.2f}\u2013{p['ci'][1]:.2f}); state share > 0.5 in 9 of 10 outcomes in PD"),
            transform=ax.transAxes, fontsize=6, color=INK)
    grid(ax, "y"); panel(ax, "c", x=-0.1, y=1.02)
    save(fig, "Fig6")


# ================================================================== Fig 7  single-visit reliability vs longitudinal stability (H7)



# ================================================================== Fig 7  single-visit reliability vs longitudinal stability (H7)
def fig7():
    fig = plt.figure(figsize=(7.2, 3.5)); gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.15], wspace=0.6)
    ax = fig.add_subplot(gs[0, 0]); ax.plot([0.4, 1], [0.4, 1], color=MUTED, lw=0.7, ls="--")
    ax.fill_between([0.4, 1], [0.4, 1], [0.4, 0.4], color="#f2f1ee", lw=0, zorder=0)
    for c, (col, mk, name) in COH.items():
        rw = [C[c]["reliability"][d]["R_w"] for d in DMO]; rl = [C[c]["reliability"][d]["R_L"] for d in DMO]
        ax.scatter(rw, rl, color=col, marker=mk, s=20, edgecolor="white", lw=0.6, label=name, zorder=3)
    ax.set_xlim(0.7, 1.0); ax.set_ylim(0.4, 1.0); ax.set_aspect(0.5)
    ax.set_xlabel("Single-visit (within-week) reliability $R_w$"); ax.set_ylabel("Two-year longitudinal stability $R_L$")
    h = C["PD"]["H7a"]; t = C["PD"]["H7b"]
    ax.text(0.03, 0.97, f"40 of 40 pairs below identity\nPD: sign test P = {h['p']:.3f}\nPD \u03c4 = {t['tau']:.2f} (ceiling {t['ceiling_median']:.2f})",
            transform=ax.transAxes, va="top", fontsize=5.9)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=6, handletextpad=0.2, ncol=2, columnspacing=0.8); grid(ax); panel(ax, "a", x=-0.3, y=1.02)
    ax = fig.add_subplot(gs[0, 1]); dm = sorted(DMO, key=lambda d: C["PD"]["reliability"][d]["R_w"] - C["PD"]["reliability"][d]["R_L"])
    yy = np.arange(len(dm))
    for yi, d in zip(yy, dm):
        rw, rl = C["PD"]["reliability"][d]["R_w"], C["PD"]["reliability"][d]["R_L"]
        ax.plot([rl, rw], [yi, yi], color=GRID, lw=2.2, zorder=1, solid_capstyle="round")
        ax.scatter(rw, yi, color=COH["PD"][0], s=24, zorder=3, edgecolor="white", lw=0.5)
        ax.scatter(rl, yi, facecolor="white", edgecolor=COH["PD"][0], s=22, lw=0.9, zorder=3)
        ax.text(1.005, yi, f"\u2212{rw - rl:.2f}", va="center", fontsize=5.8, color=INK2)
    ax.text(1.005, len(dm) - 0.35, "$R_L - R_w$", fontsize=5.8, color=INK2, va="bottom")
    ax.set_yticks(yy); ax.set_yticklabels([DMO[d] for d in dm], fontsize=6.2); ax.set_xlim(0.45, 1.0)
    ax.set_xlabel("Reliability, Parkinson's disease (n = 545)")
    hdl = [Line2D([], [], marker="o", color=COH["PD"][0], ls="", ms=4.5, label="$R_w$ single visit"),
           Line2D([], [], marker="o", color=COH["PD"][0], mfc="white", ls="", ms=4.5, label="$R_L$ over two years")]
    ax.legend(handles=hdl, loc="lower left", fontsize=6); grid(ax, "x"); panel(ax, "b", x=-0.62, y=1.02)
    save(fig, "Fig7")


# ================================================================== Fig 8  design levers (H8)
def nset(d, sxx=SXX, n_vis=None):
    eff = 0.30 * abs(d["b1"]); vu1, s2r, s2s, s2st = d["v_u1"], d["s2_res"], d["s2_samp"], d["s2_state"]
    return dict(two=Z2 * 2 * (4 * vu1 + 2 * s2r) / (2 * eff) ** 2, five=Z2 * 2 * (vu1 + s2r / sxx) / eff ** 2,
                fived=Z2 * 2 * (vu1 + (s2st + s2s / 2) / sxx) / eff ** 2, nostate=Z2 * 2 * (vu1 + s2s / sxx) / eff ** 2,
                prog=Z2 * 2 * vu1 / eff ** 2)


def fig8():
    fig = plt.figure(figsize=(7.2, 3.6)); gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.35)
    ax = fig.add_subplot(gs[0, 0])
    des = [("two", "Two visits", "o"), ("five", "Five visits (slope)", "s"), ("fived", "+ doubled monitoring days", "^"),
           ("nostate", "+ no state fluctuation", "D"), ("prog", "Progression heterogeneity only", "X")]
    rows = [(f"{COH[c][2]} · P90 speed", nset(C[c]["components"]["D1"]), COH[c][0]) for c in COH]
    u = dict(C["PD"]["clinical_updrs3"]); u.update(s2_samp=0.0, s2_state=u["s2_res"]); nu = nset(u)
    nu.update(fived=np.nan, nostate=np.nan); rows.insert(1, ("Parkinson's disease · MDS-UPDRS-III", nu, INK))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, n, col) in zip(y, rows):
        v = [n[k] for k, _, _ in des]
        ax.plot([np.nanmin(v), np.nanmax(v)], [yi, yi], color=GRID, lw=2.2, zorder=1, solid_capstyle="round")
        for (k, _, mk), vv in zip(des, v):
            if np.isfinite(vv):
                ax.scatter(vv, yi, marker=mk, color=col, s=26, edgecolor="white", lw=0.5, zorder=3)
        ax.text(n["two"] * 1.12, yi + 0.22, f"{n['two']:,.0f}", fontsize=5.7, color=INK2, va="bottom", ha="left")
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=6.3); ax.set_xscale("log")
    ax.set_xticks([50, 100, 200, 500, 1000, 2000, 5000]); ax.set_xticklabels(["50", "100", "200", "500", "1,000", "2,000", "5,000"])
    ax.set_xlabel("Participants per arm, 30% slowing over 2 years\n(80% power, two-sided α = 0.05)")
    hdl = [Line2D([], [], marker=mk, color=INK2, ls="", ms=4.5, mec="white", label=l) for _, l, mk in des]
    ax.legend(handles=hdl, loc="upper center", bbox_to_anchor=(0.35, -0.2), ncol=3, fontsize=5.9, handletextpad=0.1, columnspacing=0.8)
    h8a, h8b = C["PD"]["H8a"], C["PD"]["H8b"]
    ax.text(0.99, 0.02, f"PD: five visits −{100 * h8a['reduction']:.1f}%, doubled days −{100 * h8b['reduction']:.1f}%",
            transform=ax.transAxes, ha="right", fontsize=5.9, color=INK)
    grid(ax, "x"); panel(ax, "a", x=-0.62)
    # b derived curves: n vs number of equally spaced visits over 2 years
    ax = fig.add_subplot(gs[0, 1]); d = C["PD"]["components"]["D1"]
    ks = np.arange(2, 13)
    for lab, f, col, ls in (("As fitted", lambda s2r: s2r, INK, "-"),
                             ("Doubled days", lambda s2r: d["s2_state"] + d["s2_samp"] / 2, SRC[2][1], "--"),
                             ("No state fluctuation", lambda s2r: d["s2_samp"], SRC[1][1], "-."),
                             ("No state, doubled days", lambda s2r: d["s2_samp"] / 2, SRC[1][1], ":")):
        nn = []
        for k in ks:
            t = np.linspace(0, 2, k); sxx = ((t - t.mean()) ** 2).sum(); eff = 0.30 * abs(d["b1"])
            nn.append(Z2 * 2 * (d["v_u1"] + f(d["s2_res"]) / sxx) / eff ** 2)
        ax.plot(ks, nn, color=col, ls=ls, lw=1.3, label=lab)
    ax.axhline(Z2 * 2 * d["v_u1"] / (0.30 * abs(d["b1"])) ** 2, color=SRC[0][1], lw=1.0)
    ax.text(12, Z2 * 2 * d["v_u1"] / (0.30 * abs(d["b1"])) ** 2 * 0.9, "floor: progression heterogeneity", fontsize=5.8, color=SRC[0][1], ha="right", va="top")
    ax.set_xlabel("Equally spaced visits within 2 years"); ax.set_ylabel("Participants per arm, PD, P90 speed")
    ax.set_ylim(0, 3200); ax.set_xticks([2, 4, 6, 8, 10, 12]); ax.legend(loc="upper right", fontsize=6, handlelength=2)
    ax.text(0.02, 0.02, r"$n=2(z_{0.975}+z_{0.80})^2\,[\sigma^2_{u1}+\sigma^2_{\mathrm{res}}/S_{tt}]/(0.3\,|\beta_1|)^2$",
            transform=ax.transAxes, fontsize=6, color=INK)
    grid(ax); panel(ax, "b", x=-0.22)
    save(fig, "Fig8")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8):
        f()
        print("ok", f.__name__)
