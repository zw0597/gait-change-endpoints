"""Fig. 1 schematic + composition of multi-panel manuscript figures from the panel PNGs.
Usage: figure1_and_compose.py <fig_dir>"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.image as mpimg

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, LIGHT = "#2a78d6", "#eb6834", "#1baf7a", "#f3f2ee"
plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "savefig.dpi": 600})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=INK2, fs=7, weight="normal", color=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015", fc=fc, ec=ec, lw=0.6))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, color=color, wrap=True)


def arrow(ax, x0, y0, x1, y1, color=INK2):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=color, lw=0.7))


def fig1(out):
    fig = plt.figure(figsize=(7.2, 5.2))
    # (a) error model: simulated example of persistent vs session-specific error
    a = fig.add_axes([0.06, 0.58, 0.40, 0.36])
    rng = np.random.default_rng(4); n = 9
    R1 = np.sort(rng.normal(1.10, 0.16, n)); R2 = R1 - 0.02 + rng.normal(0, 0.04, n)
    b = rng.normal(0, 0.07, n)
    for i in range(n):
        a.plot([0, 1], [R1[i], R2[i]], color=GRID, lw=1.2, zorder=1)
        a.plot([0, 1], [R1[i] + b[i], R2[i] + b[i]], color=BLUE, lw=0.9, zorder=2)
        a.plot([0, 1], [R1[i] + b[i] + rng.normal(0, 0.03), R2[i] + b[i] + rng.normal(0, 0.06)], color=ORANGE, lw=0.9, ls="--", zorder=3)
    a.set_xticks([0, 1]); a.set_xticklabels(["Visit 1", "Visit 2"]); a.set_ylabel("Gait speed (m s$^{-1}$)")
    a.spines[["top", "right"]].set_visible(False)
    a.plot([], [], color=GRID, lw=1.2, label="reference R"); a.plot([], [], color=BLUE, lw=0.9, label="R + persistent error b")
    a.plot([], [], color=ORANGE, lw=0.9, ls="--", label="+ session-specific error e")
    a.legend(fontsize=6.3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
    a.set_title("W = R + b + e:  b cancels in change scores, e does not", fontsize=7.2, loc="left")
    # (b) two studies
    bx = fig.add_axes([0.53, 0.50, 0.45, 0.46]); bx.axis("off"); bx.set_xlim(0, 1); bx.set_ylim(0, 1)
    box(bx, 0.0, 0.55, 1.0, 0.42, "Study 1 · WearGait-PD (laboratory)\n98 PD at visit 1; 43 re-assessed (median 16 months)\n13 IMUs + insoles, walkway reference at every visit\n"
        "→ persistent vs session-specific error, sample-size inflation\nOSF 2vqfd (H1–H4)", fc="#eaf2fb", ec=BLUE)
    box(bx, 0.0, 0.03, 1.0, 0.42, "Study 2 · Mobilise-D CVS (real world)\n545 PD + 1,602 MS / COPD / hip fracture\n5 visits over 2 years, 7-day lower-back monitoring each\n"
        "→ state fluctuation vs sampling noise, trial design\nOSF jzhfr (H6–H8)", fc="#fdeee6", ec=ORANGE)
    # (c) timeline
    c = fig.add_axes([0.06, 0.05, 0.92, 0.30]); c.axis("off"); c.set_xlim(0, 1); c.set_ylim(0, 1)
    steps = [("11:20", "Pre-registration\nosf.io/2vqfd", BLUE), ("13:28", "Pipeline frozen on\nV1 (cf018fc)", BLUE),
             ("14:35", "Analysis frozen\n(4807d24) → run on V2", BLUE), ("16:48", "Addendum\nosf.io/jzhfr", ORANGE),
             ("18:19", "CVS analysis frozen\n(aac18c4) → run", ORANGE)]
    c.plot([0.03, 0.97], [0.62, 0.62], color=INK2, lw=0.8)
    for i, (t, lab, col) in enumerate(steps):
        x = 0.08 + i * 0.21
        c.scatter([x], [0.62], s=30, color=col, zorder=3)
        c.text(x, 0.80, t, ha="center", fontsize=7, weight="bold", color=col)
        c.text(x, 0.40, lab, ha="center", va="top", fontsize=6.6, color=INK)
    c.text(0.0, 0.98, "5 December 2026: every confirmatory analysis code was frozen before the data it analyses were opened",
           fontsize=6.8, color=INK2, va="top")
    for lab, (x, y) in {"a": (0.01, 0.97), "b": (0.51, 0.97), "c": (0.01, 0.37)}.items():
        fig.text(x, y, lab, fontsize=10, weight="bold", va="top")
    for ext in ("pdf", "png"):
        fig.savefig(Path(out) / f"Fig1_design.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def compose(out, name, panels, layout, size, letters=None):
    fig = plt.figure(figsize=size)
    letters = letters or "abcdefgh"
    for i, ((p, rect)) in enumerate(zip(panels, layout)):
        ax = fig.add_axes(rect); ax.imshow(mpimg.imread(Path(out) / p)); ax.axis("off")
        fig.text(rect[0], rect[1] + rect[3], letters[i], fontsize=11, weight="bold", va="bottom")
    for ext in ("png", "pdf"):
        fig.savefig(Path(out) / "manuscript" / f"{name}.{ext}", bbox_inches="tight", facecolor="white", dpi=300)
    plt.close(fig)


def main():
    out = Path(sys.argv[1]); (out / "manuscript").mkdir(exist_ok=True)
    fig1(out)
    for src, dst in (("Fig1_design.png", "Fig1"), ("Fig6_state_fluctuation_and_design.png", "Fig4"),
                     ("FigC1_variance_decomposition.png", "Fig5"), ("FigC2_single_visit_vs_longitudinal.png", "Fig6"),
                     ("FigC3_trial_design.png", "Fig7")):
        img = mpimg.imread(out / src); h, w = img.shape[:2]
        fig = plt.figure(figsize=(7.2, 7.2 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img); ax.axis("off")
        for ext in ("png", "pdf"):
            fig.savefig(out / "manuscript" / f"{dst}.{ext}", facecolor="white", dpi=300)
        plt.close(fig)
    compose(out, "Fig2", ["Fig2_crosssectional_vs_change.png", "Fig3_error_persistence.png"],
            [[0.0, 0.0, 0.5, 1.0], [0.52, 0.0, 0.48, 1.0]], (7.2, 3.6))
    compose(out, "Fig3", ["Fig4_sample_size_inflation.png", "Fig5_gross_session_failures.png"],
            [[0.0, 0.0, 0.52, 1.0], [0.54, 0.15, 0.46, 0.7]], (7.2, 4.0))
    print("composed")


if __name__ == "__main__":
    main()
