"""Build the npj Digital Medicine LaTeX package (Springer Nature sn-jnl, sn-nature) + Supplementary Information.
Sources: 10_稿件/manuscript_v3.md, 11_LaTeX/refs.bib (Crossref/DataCite-verified), result files, 09_图/manuscript.
Usage: build_latex.py <project_dir>"""
import sys, re, json, shutil, subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import pypandoc

P = Path(sys.argv[1]); OUT = P / "11_LaTeX"; FIG = OUT / "figures"; FIG.mkdir(parents=True, exist_ok=True)
TPL = Path.home() / "ecg_fm_paper/paper/latex_npj"
for f in ("sn-jnl.cls", "sn-nature.bst"):
    shutil.copy(TPL / f, OUT / f)
for f in FIG.glob("Fig*.pdf"):
    f.unlink()
for i in range(1, 9):
    shutil.copy(P / "09_图/v3" / f"Fig{i}.pdf", FIG / f"Fig{i}.pdf")

src = (P / "10_稿件/manuscript_v3.md").read_text(encoding="utf-8")
title = re.search(r'^title: "(.*)"', src, re.M).group(1)
short = re.search(r'^short_title: "(.*)"', src, re.M).group(1)
abstract = src.split("<!-- ABSTRACT -->")[1].split("<!-- /ABSTRACT -->")[0].strip()
keywords = re.search(r"<!-- KEYWORDS: (.*?) -->", src).group(1)
body = src.split("<!-- /ABSTRACT -->")[1].split("<!-- BACKMATTER -->")[0]
body = re.sub(r"<!-- KEYWORDS:.*?-->", "", body)
for k in range(1, 9):
    body = body.replace(f"<!-- FIG {k} -->", f"\n\nFIGMARK{k}\n\n")
for k in (1, 2):
    body = body.replace(f"<!-- ALGORITHM {k} -->", f"\n\nALGMARK{k}\n\n")


def md2tex(t):
    t = pypandoc.convert_text(t, "latex", format="markdown+subscript+superscript+raw_tex+tex_math_dollars", extra_args=["--natbib", "--wrap=none"])
    t = re.sub(r"\\citep\{", r"\\cite{", t); t = re.sub(r"\\citet\{", r"\\cite{", t)
    t = re.sub(r"\\section\{(.*?)\}\\label\{.*?\}", r"\\section{\1}", t)
    t = re.sub(r"\\subsection\{(.*?)\}\\label\{.*?\}", r"\\subsection{\1}", t)
    return t


SIM = "simulated"
LEG = {
 1: ("A framework linking single-visit validation to change endpoints.",
     "\\textbf{a} Error model, illustrated with seven simulated participants. Grey lines, reference value R at two visits; dashed lines, wearable value W when the error is mostly participant-specific and persistent (b, violet; left) or mostly session-specific (e, red; right). corr(d$_1$, d$_2$) is the sample correlation of wearable--reference errors across visits. The equations define the error decomposition, the error persistence $\\rho_e$ and the variance of the change in error (equations (1)--(3)). "
     "\\textbf{b} Standardised change error (SCE) against single-visit disagreement (1 $-$ ICC(A,1)) for the 17 sensor--metric units of Study 1 (symbols: blue circles, lower back; orange squares, feet; green triangles, insoles; ICC from n = 95--98, SCE from n = 39--43 participants). Grey lines show the SCE predicted by the stationary error model (equation (6)) for $\\rho_e$ = 0 (solid), 0.5 (dashed), 0.8 (dash-dotted) and 0.95 (dotted); units with the same ICC can differ several-fold in change error. Black rings mark units in which participants with a gross session failure contributed more than 50\\% of the change-error variance (exploratory analysis of gross failures). Both axes are logarithmic. "
     "\\textbf{c} Real-world variance structure, illustrated with one participant simulated from the fitted Parkinson's disease (PD) variance components of Study 2. Dashed grey line, population mean trajectory; violet line, the participant's trajectory; orange diamonds, weekly means at five visits, whose vertical deviations from the trajectory are between-visit state fluctuation; grey dots, daily values, whose spread produces within-week sampling variance (equations (9)--(12)). "
     "\\textbf{d} Which variance components single-visit and repeated-visit studies can estimate, and which design levers reduce them. Filled circles, fully; open circles, partly or only jointly with another component; grey dots, not at all. The bottom row gives the share of each real-world component in the variance of 2-year change in P90 walking speed in PD (equation (13))."),
 2: ("Study design and analysis framework.",
     "\\textbf{a} Study 1 (laboratory; WearGait-PD): data, stride extraction, one-to-one stride matching, unit-level error decomposition and pre-registered tests, with the key quantities of each step (Algorithm 1). "
     "\\textbf{b} Study 2 (real world; Mobilise-D Clinical Validation Study): weekly outcomes with bootstrap sampling variance, linear mixed models, variance decomposition and trial-design calculations (Algorithm 2). "
     "\\textbf{c} Time-stamped sequence on 5 December 2026 of registration, code freezes (git tags and commit identifiers) and data access; every confirmatory analysis was frozen before the data it analyses were opened. PD, Parkinson's disease; MS, multiple sclerosis; COPD, chronic obstructive pulmonary disease; IMU, inertial measurement unit; DTW, dynamic time warping; RTS, Rauch--Tung--Striebel; REML, restricted maximum likelihood."),
 3: ("Single-visit agreement ranks wearable measures but does not reveal error persistence (Study 1).",
     "\\textbf{a} Rank of each of the 17 units by cross-sectional ICC(A,1) (visit 1, n = 95--98) against its rank by standardised change error (n = 39--43); dashed line, identity. "
     "\\textbf{b} Observed Kendall $\\tau$ (black line; shaded band, 95\\% percentile bootstrap CI from 5,000 participant resamples) against the noise ceiling, the distribution of $\\tau$ expected if the true rankings were identical (grey histogram; 1,000 bootstrap draws for display). Red dashed line, pre-registered threshold for H1; black ticks, $\\tau$ in the 12 pre-registered robustness scenarios. "
     "\\textbf{c} Within-visit error persistence ($\\rho_{\\mathrm{within}}$, self-paced versus fast walking under the same donning) against across-visit error persistence ($\\rho_e$); vertical lines, 95\\% CIs of $\\rho_e$; dashed line, identity. "
     "\\textbf{d} Across-visit (filled symbols; vertical lines, 95\\% percentile bootstrap CIs) and within-visit (open symbols) error persistence for every unit, grouped by sensor configuration. Blue circles, lower back (mobgap); orange squares, feet (gaitmap); green triangles, insoles. CV, coefficient of variation."),
 4: ("Sensor placement and gross session failures determine trial-size inflation (Study 1).",
     "\\textbf{a} Sample-size inflation factor (SSIF; variance of wearable change divided by variance of walkway change; equation (7)) for each unit, n = 39--43 participants. Symbols, point estimates; horizontal lines, 95\\% percentile bootstrap CIs (5,000 participant resamples); black ticks, robust ratios of squared median absolute deviations; shaded region, wearable change less variable than walkway change; x axis logarithmic. "
     "\\textbf{b} Change in stride length between visits measured by the walkway (x) and by the wearable (y) in 43 participants, for the lower-back (blue circles) and foot (orange squares) configurations; black rings, participants with a gross session failure; dashed line, identity. "
     "\\textbf{c} Exploratory: share of change-error variance contributed by participants with a gross session failure (session error more than five median absolute deviations from the unit median; symbols) and the failure rate among single-visit sessions (crosses); numbers give participants with a failure out of those with two visits. Units without any failure are omitted."),
 5: ("The reference measurement itself changes between visits (Study 1, exploratory).",
     "\\textbf{a} Change in walkway gait speed between visits for each participant with PD (n = 46), ordered by size; vertical lines, 95\\% intervals implied by pass-to-pass measurement noise within each visit; red dashed line, mean change. "
     "\\textbf{b},\\textbf{c} Change in walkway gait speed against the change in hours since the last levodopa dose (n = 35) and in MDS-UPDRS-III (n = 29), with Spearman correlations and two-sided P values. "
     "\\textbf{d} Participants per arm needed to detect a 30\\% slowing of decline (80\\% power, two-sided $\\alpha$ = 0.05, two visits a median of 1.3 years apart) as a function of the assumed true annual decline, computed from the observed variance of change for the walkway (dark grey), lower-back (blue) and foot (orange dashed) configurations; dotted line, decline in real-world P90 walking speed reported by Mobilise-D. Both axes logarithmic."),
 6: ("Between-visit state fluctuation dominates real-world variance (Study 2).",
     "\\textbf{a} Share of the variance of 2-year change in P90 walking speed (bouts $>$30 s) attributable to heterogeneity of individual progression (violet), between-visit state fluctuation (orange) and within-week sampling (grey), from the fitted variance components (equation (13)); PD n = 545, MS 567, COPD 563, hip fracture 472. "
     "\\textbf{b} Standard deviations of the three components for the primary outcome in each cohort (slope in m s$^{-1}$ per year; state and sampling in m s$^{-1}$), with the pre-registered H6b contrast in PD and its 95\\% participant-level bootstrap CI (1,000 resamples). "
     "\\textbf{c} State share of residual visit-level variance for ten pre-specified outcomes in four cohorts (blue circles, PD; orange squares, MS; green triangles, COPD; dark grey diamonds, hip fracture). The PD primary outcome is shown with its 95\\% bootstrap CI (vertical line); dashed line, pre-registered H6a threshold. P90, 90th percentile."),
 7: ("Single-visit reliability overstates longitudinal stability (Study 2).",
     "\\textbf{a} Within-week reliability $R_w$ (equation (11)) against two-year longitudinal stability $R_L$ (equation (12)) for ten outcomes in four cohorts (symbols as in Fig. 6c; PD n = 545, MS 567, COPD 563, hip fracture 472); dashed line, identity; shaded region, $R_L < R_w$. "
     "\\textbf{b} $R_w$ (filled circles) and $R_L$ (open circles) for each outcome in PD, ordered by their difference (numbers at right). P90, 90th percentile."),
 8: ("No single design lever removes the bottleneck (Study 2).",
     "\\textbf{a} Participants per arm needed to detect a 30\\% slowing of 2-year decline (80\\% power, two-sided $\\alpha$ = 0.05) under alternative designs, computed from the fitted variance components (equation (14)) for P90 walking speed in each cohort and for MDS-UPDRS-III in PD. Symbols: circles, two visits (number shown); squares, five visits analysed as a slope; triangles, five visits with doubled monitoring days; diamonds, five visits without state fluctuation; crosses, progression heterogeneity only. x axis logarithmic. "
     "\\textbf{b} Derived (not pre-registered) extension for P90 walking speed in PD: participants per arm as a function of the number of equally spaced visits within two years, as fitted (black), with doubled monitoring days (grey dashed), without state fluctuation (orange dash-dotted) and without state fluctuation and with doubled days (orange dotted); violet line, floor set by progression heterogeneity."),
}


def fig(i, width="\\textwidth"):
    t, l = LEG[i]
    return (f"\n\\begin{{figure}}[!t]\n\\centering\n\\includegraphics[width={width}]{{figures/Fig{i}.pdf}}\n"
            f"\\caption{{\\textbf{{{t}}} {l}}}\\label{{fig{i}}}\n\\end{{figure}}\n")


ALG = {1: r"""
\par\medskip\noindent\begin{minipage}{\linewidth}
\hrule height 0.8pt\vspace{3pt}
\noindent\textbf{Algorithm 1} Reference-anchored error decomposition and trial-size translation (Study 1)\par
\vspace{3pt}\hrule\vspace{2pt}
\footnotesize
\begin{algorithmic}[1]
\Require Walkway footfalls and wearable signals for participants $i = 1,\dots,n$, visits $j \in \{1,2\}$ and tasks $s \in \{\mathrm{SP}, \mathrm{HP}\}$; configurations $c \in \{$lower back, feet, insoles$\}$ with pipelines $g_c$; metrics $m$; matching tolerance $\tau_{\mathrm{IC}} = 0.15$\,s; bootstrap size $B$
\Ensure For each unit $u = (c, m)$: $\mathrm{ICC}_u$, $\mathrm{SCE}_u$, $\rho_{e,u}$, $\rho_{\mathrm{within},u}$, $\mathrm{SSIF}_u$ with 95\% CIs; decisions for H1--H3
\For{each participant $i$, visit $j$, task $s$}
  \State $\mathcal{R} \gets$ reference strides (heel centroids of raw walkway footprints)
  \For{each configuration $c$}
    \State $\mathcal{W} \gets g_c(\text{sensor signals})$ \Comment{mobgap, gaitmap or insole force threshold}
    \State $\pi^\ast \gets \arg\min_{\pi} \sum_k |t^W_k - t^R_{\pi(k)}|$ subject to $|t^W_k - t^R_{\pi(k)}| \le \tau_{\mathrm{IC}}$, where $t^W_k$ and $t^R_l$ are initial-contact times of wearable stride $k$ and reference stride $l$ and $\pi$ is a one-to-one assignment \Comment{Hungarian}
    \State discard implausible pairs; if at least 4 pairs remain, $W_{ijs,u}, R_{ijs,u} \gets$ means of metric $m$ over matched strides
  \EndFor
\EndFor
\For{each unit $u$}
  \State $d_{ij} \gets W_{ij} - R_{ij}$ (self-paced) \Comment{equation (1)}
  \State compute $\mathrm{ICC}_u$ (visit 1; eq. (4)), $\mathrm{SCE}_u$ (eq. (5)), $\rho_{e,u}$ (eq. (2)), $\rho_{\mathrm{within},u}$ (eq. (8)), $\mathrm{SSIF}_u$ (eq. (7))
\EndFor
\For{$b = 1,\dots,B$} \Comment{participants resampled with replacement, linked across visits}
  \State recompute all unit quantities on the resampled participants
\EndFor
\State H1: $\tau \gets$ Kendall$(\mathrm{ICC}, -\mathrm{SCE})$; compare with the noise-ceiling distribution of $\tau$ under identical true ranks
\State H2: $z_u \gets \operatorname{artanh} \rho_{e,u}$; REML estimate of the between-unit SD $\tau_z$; Spearman$(\rho_{\mathrm{within}}, \rho_e)$; sign test of $\rho_e < \rho_{\mathrm{within}}$
\State H3: Pitman--Morgan test of $\operatorname{Var}(\Delta W) > \operatorname{Var}(\Delta R)$ for lower-back gait speed and stride length; Holm correction
\end{algorithmic}
\vspace{2pt}\hrule height 0.8pt
\end{minipage}\par\medskip
""", 2: r"""
\par\medskip\noindent\begin{minipage}{\linewidth}
\hrule height 0.8pt\vspace{3pt}
\noindent\textbf{Algorithm 2} Real-world variance decomposition and design evaluation (Study 2)\par
\vspace{3pt}\hrule\vspace{2pt}
\footnotesize
\begin{algorithmic}[1]
\Require Daily walking-bout outcomes of participant $i$ on valid days of visit $j$ at time $t_{ij}$ (years since visit 1); weekly outcome definition (one of ten pre-specified outcomes); minimum of 3 valid days per week; bootstrap sizes $B_d = 1{,}000$ (days) and $B = 1{,}000$ (participants); effect $\delta = 0.3\,|\beta_1|$; $\alpha = 0.05$, power 0.80
\Ensure $\beta_1$, $\sigma^2_{u0}$, $\sigma^2_{u1}$, $\sigma^2_{\mathrm{state}}$, $\sigma^2_{\mathrm{samp}}$, $R_w$, $R_L$ and $n$ per arm for each design; decisions for H6--H8
\For{each participant-visit $(i, j)$ with at least 3 valid days}
  \State $Y_{ij} \gets$ weekly outcome from all valid days
  \State $\sigma^2_{\mathrm{samp},ij} \gets$ variance of $Y_{ij}$ recomputed on $B_d$ bootstrap resamples of the valid days
\EndFor
\State fit $Y_{ij} = \beta_0 + \beta_1 t_{ij} + u_{0i} + u_{1i} t_{ij} + \varepsilon_{ij}$ by REML \Comment{equation (9)}
\State $\sigma^2_{\mathrm{samp}} \gets \operatorname{mean}_{ij} \sigma^2_{\mathrm{samp},ij}$; \quad $\sigma^2_{\mathrm{state}} \gets \max(\sigma^2_{\mathrm{res}} - \sigma^2_{\mathrm{samp}}, 0)$ \Comment{equation (10)}
\State $R_w$, $R_L$ from equations (11)--(12); shares of $\operatorname{Var}(\Delta_{2y})$ from equation (13)
\State $n_{\mathrm{two}}$, $n_{\mathrm{slope}}(5)$ and $n_{\mathrm{slope}}(5)$ with $\sigma^2_{\mathrm{res}} \to \sigma^2_{\mathrm{state}} + \sigma^2_{\mathrm{samp}}/2$ from equation (14)
\For{$b = 1,\dots,B$} \Comment{participants resampled with replacement}
  \State refit and recompute all quantities
\EndFor
\State H6: state share and $\sigma_{\mathrm{state}} - \sigma_{u1}$ with bootstrap CIs; H7: sign test of $R_w > R_L$ over ten outcomes and noise-ceiling rule for ranks; H8: relative reductions of $n$ against pre-registered thresholds
\end{algorithmic}
\vspace{2pt}\hrule height 0.8pt
\end{minipage}\par\medskip
"""}

btex = md2tex(body)
for k in range(1, 9):
    btex = re.sub(rf"\n*FIGMARK{k}\n*", lambda m, k=k: "\n" + fig(k, "0.86\\textwidth" if k == 1 else "\\textwidth") + "\n", btex)
for k in (1, 2):
    btex = re.sub(rf"\n*ALGMARK{k}\n*", lambda m, k=k: "\n" + ALG[k] + "\n", btex)
btex = re.sub(r"%?\s*<!--.*?-->", "", btex)

# Table 1 from Table1.md
t1 = (P / "10_稿件/Table1.md").read_text(encoding="utf-8").split("\n")
rows = [r for r in t1 if r.startswith("| ") and not r.startswith("| Study |") and not r.startswith("|---")]


def cell(x):
    x = x.strip().replace("%", "\\%").replace("≤", "$\\le$").replace("≥", "$\\ge$").replace("τ", "$\\tau$").replace("⇒", "$\\Rightarrow$")
    x = x.replace("r_s", "$r_s$").replace(" m s⁻¹", "~m~s$^{-1}$").replace("s⁻¹", "s$^{-1}$").replace("−", "$-$").replace("×", "$\\times$").replace("α", "$\\alpha$")
    x = x.replace("SD_state", "SD$_{state}$").replace("R_w", "$R_w$").replace("R_L", "$R_L$").replace(">", "$>$").replace("<", "$<$")
    return x


trows = "\n".join(" & ".join(cell(c) for c in r.strip("|").split("|")) + " \\\\" for r in rows)
table1 = (r"""
\clearpage\unsetvruler
\begin{sidewaystable}[p]
\caption{\textbf{Pre-registered hypotheses and decisions.} Study 1, WearGait-PD (osf.io/2vqfd; n = 95--98 cross-sectional, 39--43 with change); Study 2, Mobilise-D Clinical Validation Study (osf.io/jzhfr; PD n = 545). Estimates with 95\% percentile bootstrap CIs (Study 1, 5,000 participant-level resamples; Study 2, 1,000). Robustness: range or count across pre-registered scenarios (12 in Study 1, 6 including the primary analysis in Study 2). SSIF, sample-size inflation factor; LB, lower back; D1, P90 walking speed in bouts $>$30 s.}\label{tab4}
\scriptsize
\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.15}
\begin{tabular}{>{\raggedright\arraybackslash}p{1.0cm}>{\raggedright\arraybackslash}p{4.4cm}>{\raggedright\arraybackslash}p{3.7cm}>{\raggedright\arraybackslash}p{3.5cm}>{\raggedright\arraybackslash}p{1.85cm}>{\raggedright\arraybackslash}p{3.25cm}}
\toprule
\textbf{Study} & \textbf{Hypothesis} & \textbf{Pre-registered criterion} & \textbf{Estimate (95\% CI)} & \textbf{Decision} & \textbf{Robustness} \\
\midrule
""" + trows + r"""
\botrule
\end{tabular}
\end{sidewaystable}
""")

CH = json.load(open(P / "08_结果/受试者特征/characteristics.json"))


def msd(d, k=1):
    return f"{d['mean']:.{k}f} $\\pm$ {d['sd']:.{k}f}"


def miq(d, k=1):
    return f"{d['median']:.{k}f} [{d['q1']:.{k}f}--{d['q3']:.{k}f}]"


def nn(d, tot):
    return "" if d["n"] == tot else f"$^{{({d['n']})}}$"


c1, c2 = CH["study1_crosssectional"], CH["study1_change"]
S2 = [CH[f"study2_{k}"] for k in ("PD", "MS", "COPD", "PFF")]
DASH = "--"
rows_c = [
    ("Participants, n", [str(c1["n"]), str(c2["n"])] + [str(x["n"]) for x in S2]),
    ("Age, years", [msd(c1["age"]), msd(c2["age"])] + [msd(x["age"]) for x in S2]),
    ("Male sex, n (\\%)", [f"{c1['male']} ({100 * c1['male'] / c1['n']:.0f})", f"{c2['male']} ({100 * c2['male'] / c2['n']:.0f})"] +
     [f"{x['male']} ({100 * x['male'] / x['n']:.0f})" for x in S2]),
    ("Years since PD diagnosis", [miq(c1["years_since_dx"]) + nn(c1["years_since_dx"], c1["n"]), miq(c2["years_since_dx"]) + nn(c2["years_since_dx"], c2["n"]),
                                  miq(S2[0]["disease_duration_years"]) + nn(S2[0]["disease_duration_years"], S2[0]["n"]), DASH, DASH, DASH]),
    ("Hoehn and Yahr stage", [miq(c1["hy"]) + nn(c1["hy"], c1["n"]), miq(c2["hy"]) + nn(c2["hy"], c2["n"]), DASH, DASH, DASH, DASH]),
    ("MDS-UPDRS-III", [msd(c1["updrs3"]) + nn(c1["updrs3"], c1["n"]), msd(c2["updrs3"]) + nn(c2["updrs3"], c2["n"]),
                       msd(S2[0]["updrs3"]) + nn(S2[0]["updrs3"], S2[0]["n"]), DASH, DASH, DASH]),
    ("FEV$_1$, \\% predicted", [DASH, DASH, DASH, DASH, msd(S2[2]["fev1pp"]), DASH]),
    ("Walkway gait speed, m s$^{-1}$", [msd(c1["walkway_speed"], 2), msd(c2["walkway_speed"], 2), DASH, DASH, DASH, DASH]),
    ("P90 walking speed, visit 1, m s$^{-1}$", [DASH, DASH] + [msd(x["p90_speed_v1"], 2) + nn(x["p90_speed_v1"], x["n"]) for x in S2]),
    ("Inter-visit interval, days", [DASH, miq(c2["interval_days"], 0) + nn(c2["interval_days"], c2["n"]), DASH, DASH, DASH, DASH]),
    ("Valid monitoring weeks, n", [DASH, DASH] + [f"{x['weeks']:,}" for x in S2]),
    ("Visits per participant", [DASH, "2"] + [miq(x["visits_per_participant"], 0) for x in S2]),
    ("Follow-up, years", [DASH, DASH] + [miq(x["followup_years"], 1) for x in S2]),
]
table_char = (r"""
\clearpage\unsetvruler
\begin{sidewaystable}[p]
\caption{\textbf{Participant characteristics.} Study 1, WearGait-PD participants with Parkinson's disease (PD) contributing cross-sectional data (visit 1) or change data (two visits; characteristics at the first visit). Study 2, Mobilise-D Clinical Validation Study participants with at least one valid monitoring week; characteristics at visit 1. Values are mean $\pm$ s.d., median [interquartile range] or n (\%). Superscript numbers in parentheses give the number of participants with data when fewer than all. MS, multiple sclerosis; COPD, chronic obstructive pulmonary disease; FEV$_1$, forced expiratory volume in 1 s; P90 walking speed, 90th percentile of walking speed in walking bouts longer than 30 s; --, not applicable or not collected.}\label{tab1}
\footnotesize
\setlength{\tabcolsep}{5pt}
\begin{tabular}{@{}lcccccc@{}}
\toprule
 & \multicolumn{2}{c}{\textbf{Study 1 (laboratory)}} & \multicolumn{4}{c}{\textbf{Study 2 (real world)}} \\
 & \textbf{PD, visit 1} & \textbf{PD, two visits} & \textbf{PD} & \textbf{MS} & \textbf{COPD} & \textbf{Hip fracture} \\
\midrule
""" + "\n".join(lab + " & " + " & ".join(v) + r" \\" for lab, v in rows_c) + r"""
\botrule
\end{tabular}
\end{sidewaystable}
""")

COMP = [
    (r"Mic\'o-Amigo et al.\cite{micoamigo2023}", "108 (20 PD, 20 MS, 19 hip fracture, 17 COPD, 12 heart failure, 20 healthy older adults)", "Lower-back device vs multi-sensor reference; 2.5 h real world", "Single session", "No", "Agreement of gait sequences, initial contacts, cadence and stride length", "Cadence relative error $<$8.5\\%; stride length absolute error $<$0.21 m; poorer for slow walking and short bouts"),
    (r"Kirk et al.\cite{kirk2024}", "97 (six cohorts)", "Lower-back device vs multi-sensor reference; laboratory and 2.5 h real world", "Single session", "No", "Walking-speed agreement", "Real-world ICC 0.57--0.88; MAE 0.09--0.13~m~s$^{-1}$"),
    (r"Lipsmeier et al.\cite{lipsmeier2018}", "44 PD, 35 controls", "Smartphone active tests and passive monitoring", "6 months (phase 1b trial)", "No", "Test--retest reliability, validity", "Mean test--retest ICC 0.84; all features separated PD from controls"),
    (r"Burq et al.\cite{burq2022}", "388 early PD", "Smartwatch, unsupervised remote tests", "Median 390 days", "No", "Reliability, medication sensitivity", "Monthly ICC 0.75--0.96; in-clinic assessments often did not reflect status at home"),
    (r"Adams et al.\cite{adams2024watchpd}", "82 early untreated PD, 50 controls", "Smartwatch, smartphone and research-grade sensors", "12 months", "No", "Change over time", "Gait measures declined; change larger than individual MDS-UPDRS items but not than the total scale"),
    (r"Hobert et al.\cite{hobert2019}", "40 PD (22 early, 18 mid-stage), 24 controls", "Lower-back sensor, supervised walking", "Every 6 months, up to 5 years", "No", "Longitudinal change", "Step number +2.1\\% per year in early PD; limited value as progression marker in mid-stage PD"),
    (r"Mirelman et al.\cite{mirelman2024}", "587 PD (33 longitudinal), 68 controls", "Lower-back accelerometer, continuous real world", "Longitudinal subgroup", "No", "Association with MDS-UPDRS; change over time", "Change effect sizes $d$ = 0.19--0.66 vs 0.04--0.12 for MDS-UPDRS parts"),
    (r"Liu et al.\cite{liu2022}", "50 with and without PD", "Passive radio-wave sensor at home", "Up to 1 year", "No", "Severity, progression, medication response", "Home gait speed tracked progression more sensitively than MDS-UPDRS"),
    (r"Guo et al.\cite{guo2026}", "524 PD", "Lower-back device, 7 days at up to five visits", "24 months", "No", "Responsiveness, sample size", "P90 speed declined 0.0164~m~s$^{-1}$ per year; no sample-size advantage over MDS-UPDRS-III"),
    (r"\textbf{This work, Study 1}", "100 PD (45 with two visits)", "13 IMUs and insoles (3 configurations) vs pressure walkway", "Two visits, median 16 months", "\\textbf{Yes}", "Persistent vs session-specific error ($\\rho_e$), SSIF, change of the reference", "$\\rho_e$ heterogeneous and not predictable from one visit; lower-back SSIF 1.57 for stride length; 94\\% of reference change was between-visit difference"),
    (r"\textbf{This work, Study 2}", "2,147 (545 PD, 567 MS, 563 COPD, 472 hip fracture)", "Lower-back device, 7 days at up to five visits", "Up to 2 years", "No (sampling noise from bootstrap of days)", "Progression vs state vs sampling; $R_w$ vs $R_L$; design levers", "State share 0.60 in PD; $R_w > R_L$ in 40 of 40 pairs; five visits $-$13.5\\%, doubled days $-$12.6\\% in n"),
]
table_comp = (r"""
\clearpage\unsetvruler
\begin{sidewaystable}[p]
\caption{\textbf{The present studies compared with previous validation and longitudinal studies of digital gait measures.} Entries for previous studies summarise their published abstracts. Reference at $\ge$2 visits indicates whether a reference measurement system was applied at more than one visit, which is required to separate persistent from session-specific wearable error. ICC, intraclass correlation coefficient; MAE, mean absolute error; PD, Parkinson's disease; MS, multiple sclerosis; COPD, chronic obstructive pulmonary disease; IMU, inertial measurement unit; MDS-UPDRS, Movement Disorder Society-sponsored revision of the Unified Parkinson's Disease Rating Scale; P90 speed, 90th percentile of walking speed in bouts longer than 30 s; SSIF, sample-size inflation factor; $\rho_e$, across-visit error persistence; $R_w$, within-week reliability; $R_L$, two-year longitudinal stability.}\label{tab5}
\scriptsize
\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.15}
\begin{tabular}{>{\raggedright\arraybackslash}p{2.1cm}>{\raggedright\arraybackslash}p{2.6cm}>{\raggedright\arraybackslash}p{2.7cm}>{\raggedright\arraybackslash}p{1.8cm}>{\raggedright\arraybackslash}p{1.65cm}>{\raggedright\arraybackslash}p{2.9cm}>{\raggedright\arraybackslash}p{4.15cm}}
\toprule
\textbf{Study} & \textbf{Participants} & \textbf{Device and setting} & \textbf{Follow-up} & \textbf{Reference at $\ge$2 visits} & \textbf{Quantities estimated} & \textbf{Main finding relevant to change endpoints} \\
\midrule
""" + "\n".join(" & ".join(r) + r" \\" for r in COMP) + r"""
\botrule
\end{tabular}
\end{sidewaystable}
""")

UE2 = pd.read_csv(P / "09_图/unit_estimates_with_CI.csv", header=[0, 1], index_col=[0, 1])
CFGN = {"LB": "Lower back", "FT": "Feet", "IN": "Insoles"}
MN = {"stride_length": "Stride length", "gait_speed": "Gait speed", "cadence": "Cadence", "stride_time_cv": "Stride-time CV",
      "stance_time": "Stance time", "swing_time": "Swing time", "double_support_pct": "Double support", "stride_length_cv": "Stride-length CV"}


def _ci(r, k, d):
    f = lambda x: f"{float(x):.{d}f}".replace("-", "$-$")
    return f"{f(r[('est', k)])} [{f(r[('lo', k)])}, {f(r[('hi', k)])}]"


rows_u, prev = [], None
for (cfg, m), r in UE2.iterrows():
    rows_u.append(f"{CFGN[cfg] if cfg != prev else ''} & {MN[m]} & {_ci(r, 'icc', 3)} & {_ci(r, 'sce', 2)} & {_ci(r, 'rho_e', 2)} & {_ci(r, 'rho_within', 2)} & {_ci(r, 'ssif', 2)} \\\\")
    prev = cfg
table_unit = (r"""
\clearpage\unsetvruler
\begin{sidewaystable}[p]
\caption{\textbf{Single-visit agreement, change error, error persistence and sample-size inflation for the 17 sensor--metric units (Study 1).} Point estimates with 95\% percentile bootstrap CIs (1,000 participant-level resamples, version-1 and version-2 data resampled jointly). ICC, ICC(A,1) of wearable versus walkway at visit 1 (n = 95--98); SCE, standardised change error (equation (5)); $\rho_e$, across-visit error persistence (equation (2)); $\rho_{\mathrm{within}}$, within-visit error persistence between self-paced and hurried-pace walking (equation (8)); SSIF, sample-size inflation factor (equation (7)); n = 39--43 participants with two visits. CV, coefficient of variation. Lower back, mobgap; feet, gaitmap.}\label{tab2}
\footnotesize
\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}llccccc@{}}
\toprule
\textbf{Configuration} & \textbf{Metric} & \textbf{ICC} & \textbf{SCE} & \textbf{$\rho_e$} & \textbf{$\rho_{\mathrm{within}}$} & \textbf{SSIF} \\
\midrule
""" + "\n".join(rows_u) + r"""
\botrule
\end{tabular}
\end{sidewaystable}
""")

C2 = json.load(open(P / "08_结果/外部复现_MobiliseD_CVS/cvs_results_primary.json"))
DMN = {"D1": "P90 walking speed", "D2": "Median walking speed", "D3": "Median stride length", "D4": "Median cadence",
       "D5": "Median stride duration", "D6": "Walking bouts per day", "D7": "Walking time per day", "D8": "P90 bout duration",
       "D9": "P90 cadence", "D10": "P90 stride length"}


def _sg(x, k=3):
    return np.format_float_positional(float(x), precision=k, unique=False, fractional=False, trim="k").rstrip(".").replace("-", "$-$")


rows_s2 = []
for dkey, lab in DMN.items():
    c = C2["PD"]["components"][dkey]; rl = C2["PD"]["reliability"][dkey]
    rows_s2.append(" & ".join([lab, _sg(c["b1"]), _sg(c["v_u1"] ** 0.5), _sg(c["s2_state"] ** 0.5), _sg(c["s2_samp"] ** 0.5),
                               f"{c['state_share']:.2f}", f"{rl['R_w']:.2f}", f"{rl['R_L']:.2f}", f"{c['n_two_visit']:,.0f}",
                               f"{100 * c['reduction_slope_vs_two']:.1f}", f"{100 * c['reduction_halfsamp']:.1f}"]) + r" \\")

table_s2 = (r"""
\clearpage\unsetvruler
\begin{sidewaystable}[p]
\caption{\textbf{Variance components, reliability and trial size for the ten pre-specified real-world outcomes in Parkinson's disease (Study 2; n = 545, 2,052 monitoring weeks).} $\beta_1$, mean annual change; SD slope, between-person standard deviation of annual change ($\sigma_{u1}$, per year); SD state, standard deviation of between-visit state fluctuation ($\sigma_{\mathrm{state}}$); SD samp, standard deviation of within-week sampling ($\sigma_{\mathrm{samp}}$), all in outcome units; state share, $\sigma^2_{\mathrm{state}}/\sigma^2_{\mathrm{res}}$; $R_w$, within-week reliability; $R_L$, two-year longitudinal stability; $n_{\mathrm{two}}$, participants per arm for a 30\% slowing with two visits two years apart (80\% power, two-sided $\alpha$ = 0.05); five visits and doubled days, \% reduction of the required sample size with five visits analysed as a slope and, in addition, with doubled monitoring days (equation (14)). Units: walking speed m s$^{-1}$; stride length m; cadence steps min$^{-1}$; stride and bout duration s; walking time s per day; walking bouts per day, count. P90 outcomes use walking bouts longer than 30 s and median outcomes bouts longer than 10 s. P90, 90th percentile. Secondary cohorts are reported in Supplementary Table 2.}\label{tab3}
\footnotesize
\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}lrrrrcccrrr@{}}
\toprule
\textbf{Outcome} & \textbf{$\beta_1$} & \textbf{\makecell{SD\\slope}} & \textbf{\makecell{SD\\state}} & \textbf{\makecell{SD\\samp}} & \textbf{\makecell{State\\share}} & \textbf{$R_w$} & \textbf{$R_L$} & \textbf{$n_{\mathrm{two}}$} & \textbf{\makecell{Five\\visits, \%}} & \textbf{\makecell{Doubled\\days, \%}} \\
\midrule
""" + "\n".join(rows_s2) + r"""
\botrule
\end{tabular}
\end{sidewaystable}
""")

back = r"""
\backmatter

\bmhead{Data availability}
Both datasets are openly available. WearGait-PD, including the longitudinal release, is available on Synapse (\url{https://doi.org/10.7303/syn52540892}; registration required; CC BY 4.0).\cite{weargaitdata} The Mobilise-D Clinical Validation Study dataset is available on Zenodo (\url{https://doi.org/10.5281/zenodo.21060991}; CC BY-NC-ND 4.0).\cite{mobilisedcvsdata} The pre-registrations are available at \url{https://osf.io/2vqfd} and \url{https://osf.io/jzhfr}. Derived unit-level and outcome-level estimates underlying every figure and table are provided in the Supplementary Information and in the code repository. Raw data are not redistributed.

\bmhead{Code availability}
All code for downloading, processing, analysis and figure generation, including the frozen version-control tags referred to in the Methods (pipeline-freeze, analysis-freeze and cvs-analysis-freeze), is publicly available at \url{https://github.com/zw0597/gait-change-endpoints} under the MIT licence. The repository preserves the version-control history so that the timestamps of the freeze tags can be checked, contains the aggregate result files underlying every figure and table, and includes a stand-alone module (gaitchange.py) that computes error persistence, the standardised change error, the sample-size inflation factor with bootstrap confidence intervals, real-world variance components and design sample sizes from repeated-visit data.

\bmhead{Acknowledgements}
We thank the WearGait-PD investigators (US Food and Drug Administration, Johns Hopkins Medicine and the Seattle Veterans Affairs Center for Limb Loss and Mobility) and the Mobilise-D consortium for making their data openly available, and their participants. This work was partly supported by the Natural Science Foundation of Fujian Province (grant numbers 2025J011700, 2025J011702 and 2025J011703). The funder had no role in study design, data collection, data analysis, data interpretation, writing of the manuscript or the decision to submit.

\bmhead{Author contributions}
W.Z. conceived and designed the study, wrote and registered the pre-registrations, developed the software, performed the analyses and wrote the first draft. L.X., Q.W., Y.C. and J.L. contributed to data curation, validation of the analyses and visualisation. S.D. and Z.T. contributed to methodology and critical revision of the manuscript. W.Z. acquired funding and supervised the study. W.Z. and L.X. accessed and verified the underlying data. All authors read and approved the final manuscript.

\bmhead{Competing interests}
All authors declare no financial or non-financial competing interests.

\bibliography{refs}
"""


PROTECT = ["Mobilise-D", "MobGap", "Gaitmap", "WATCH-PD", "WearGait-PD", "Unified Parkinson's Disease Rating Scale",
           "Parkinson", "IMU", "BioMeTs", "V3", "Python", "Duchenne", "Movement Disorder Society", "MDS‐UPDRS", "CVS",
           "Clinical Validation Study", "Statsmodels", "Parkinson@Home", "Duchenne"]
bibp = OUT / "refs.bib"; btxt = bibp.read_text(encoding="utf-8")
def _prot(m):
    t = m.group(2)
    for w in sorted(PROTECT, key=len, reverse=True):
        t = re.sub(r"(?<![{\w])" + re.escape(w) + r"(?![\w}])", "{" + w + "}", t)
    return m.group(1) + t + m.group(3)
btxt = btxt.replace('measure "change"', "measure ``change''")
btxt = re.sub(r"^(  title = \{)(.*)(\},)$", _prot, btxt, flags=re.M)
for key, doi in (("weargaitdata", "10.7303/syn52540892"), ("mobilisedcvsdata", "10.5281/zenodo.21060991")):
    btxt = re.sub(r"(@misc\{" + key + r",\n)", r"\1  note = {\\url{https://doi.org/" + doi + "}},\n", btxt) if "note = {\\url{https://doi.org/" + doi not in btxt else btxt
AUTHOR_FIX = {"Martin Bland, J. and Altman, DouglasG.": "Bland, J. Martin and Altman, Douglas G.",
              "MATTHEWS, CHARLES E. and AINSWORTH, BARBARA E. and THOMPSON, RAYMOND W. and BASSETT, DAVID R.":
              "Matthews, Charles E. and Ainsworth, Barbara E. and Thompson, Raymond W. and Bassett, David R."}
for _o, _n in AUTHOR_FIX.items():
    btxt = btxt.replace(_o, _n)
bibp.write_text(btxt, encoding="utf-8")

UNI = (TPL / "main.tex").read_text(encoding="utf-8")
preamble = UNI.split("\\begin{document}")[0]
preamble = preamble.replace("\\raggedbottom", "\\setcounter{secnumdepth}{0}\n\\usepackage{array}\n\\raggedbottom")
preamble = preamble.replace("\\raggedbottom", "\\DeclareUnicodeCharacter{2010}{-}\n\\DeclareUnicodeCharacter{2011}{-}\n\\DeclareUnicodeCharacter{2019}{'}\n\\DeclareUnicodeCharacter{2018}{`}\n\\DeclareUnicodeCharacter{201C}{``}\n\\DeclareUnicodeCharacter{201D}{''}\n\\DeclareUnicodeCharacter{00B2}{\\textsuperscript{2}}\n\\DeclareUnicodeCharacter{2079}{\\textsuperscript{9}}\n\\raggedbottom")
if "DeclareUnicodeCharacter{2013}" not in preamble:
    preamble = preamble.replace("\\raggedbottom", "\\DeclareUnicodeCharacter{2013}{--}\n\\raggedbottom")

head = f"""\\begin{{document}}

\\title[{short}]{{{title}}}

\\author*[1]{{\\fnm{{Wei}} \\sur{{Zeng}}}}\\email{{zengwei@lyun.edu.cn}}
\\author[1]{{\\fnm{{Lianjie}} \\sur{{Xu}}}}
\\author[1]{{\\fnm{{Qinghui}} \\sur{{Wang}}}}
\\author[1]{{\\fnm{{Yang}} \\sur{{Chen}}}}
\\author[1]{{\\fnm{{Jinkai}} \\sur{{Lan}}}}
\\author[2]{{\\fnm{{Shaoyi}} \\sur{{Du}}}}
\\author[3]{{\\fnm{{Zhiqiang}} \\sur{{Tian}}}}

\\affil*[1]{{\\orgdiv{{School of Physics and Mechanical and Electrical Engineering}}, \\orgname{{Longyan University}}, \\orgaddress{{\\city{{Longyan}}, \\postcode{{364012}}, \\country{{China}}}}}}
\\affil[2]{{\\orgdiv{{Institute of Artificial Intelligence and Robotics}}, \\orgname{{Xi'an Jiaotong University}}, \\orgaddress{{\\city{{Xi'an}}, \\postcode{{710049}}, \\country{{China}}}}}}
\\affil[3]{{\\orgdiv{{Faculty of Electronic and Information Engineering}}, \\orgname{{Xi'an Jiaotong University}}, \\orgaddress{{\\city{{Xi'an}}, \\postcode{{710049}}, \\country{{China}}}}}}

\\abstract{{{md2tex(abstract).strip()}}}

\\keywords{{{keywords}}}

\\maketitle
"""
main = preamble + head + btex + back + "\n" + table_char + "\n" + table_unit + "\n" + table_s2 + "\n\\clearpage\n" + table1 + "\n" + table_comp + "\n\\end{document}\n"
(OUT / "main.tex").write_text(main, encoding="utf-8")


# ------------------------------------------------------------------ Supplementary Information
def sig(x, k=3):
    import numpy as _np
    return _np.format_float_positional(float(x), precision=k, unique=False, fractional=False, trim="k").replace("-", "$-$")


def fmt(x, d=3):
    try:
        return f"{float(x):.{d}f}".replace("-", "$-$")
    except Exception:
        return str(x)


U = pd.read_csv(P / "09_图/unit_estimates_with_CI.csv", header=[0, 1], index_col=[0, 1])
NAME = {"LB": "Lower back", "FT": "Feet", "IN": "Insoles"}
st1 = []
for (cfg, m), r in U.iterrows():
    cellci = lambda k: f"{fmt(r[('est', k)])} [{fmt(r[('lo', k)])}, {fmt(r[('hi', k)])}]"
    st1.append(f"{NAME[cfg]} & {m.replace('_', ' ')} & {cellci('icc')} & {cellci('sce')} & {cellci('rho_e')} & {cellci('rho_within')} & {cellci('ssif')} \\\\")
R1 = pd.read_csv(P / "08_结果/稳健性检验/robustness_table.csv")
st2 = []
for _, r in R1.iterrows():
    st2.append(" & ".join([r.scenario.replace("_", " "), fmt(r.n, 0), fmt(r.H1_tau, 2), str(r.H1), fmt(r.H2a, 2), fmt(r.H2b, 2), str(r.H2c),
                           fmt(r.SSIF_LB_SL, 2), fmt(r.p_SL, 3), fmt(r.SSIF_LB_GS, 2), fmt(r.p_GS, 3), fmt(r.H4_SL, 2)]) + " \\\\")
C = json.load(open(Path.home() / "wearable89_data/derived/cvs/cvs_results_primary.json"))
DM = {"D1": "P90 walking speed, WB$>$30 s (m s$^{-1}$)", "D2": "Median walking speed, WB$>$10 s", "D3": "Median stride length, WB$>$10 s",
      "D4": "Median cadence, WB$>$10 s", "D5": "Median stride duration, WB$>$10 s", "D6": "Walking bouts per valid day",
      "D7": "Walking duration per valid day", "D8": "P90 walking-bout duration", "D9": "P90 cadence, WB$>$30 s", "D10": "P90 stride length, WB$>$30 s"}
st3 = []
for co in ("MS", "COPD", "PFF"):
    for d, lab in DM.items():
        c = C[co]["components"][d]; rl = C[co]["reliability"][d]
        st3.append(" & ".join([co if d == "D1" else "", lab, sig(c['b1']), sig(c['v_u1']**0.5), sig(c['s2_state']**0.5),
                               sig(c['s2_samp']**0.5), fmt(c['state_share'], 2), fmt(rl['R_w'], 2), fmt(rl['R_L'], 2),
                               fmt(c.get('reduction_slope_vs_two', float('nan')), 2), fmt(c.get('reduction_halfsamp', float('nan')), 2)]) + " \\\\")
R2 = pd.read_csv(P / "08_结果/外部复现_MobiliseD_CVS/robustness_table_PD.csv")
st4 = [" & ".join([str(r.variant), str(r.n), str(r.pv), r.H6a.replace("[", "[").replace(" Y", " (S)").replace(" N", " (NS)"),
                   r.H6b.replace(" Y", " (S)").replace(" N", " (NS)").replace("-", "$-$"), str(r.H7a), str(r.H7b), str(r.H8a).replace(" Y", " (S)").replace(" N", " (NS)"),
                   str(r.H8b).replace(" Y", " (S)").replace(" N", " (NS)")]) + " \\\\" for _, r in R2.iterrows()]
X = json.load(open(P / "08_结果/探索性分析/exploratory_results.json"))
st5 = []
for s_, v in sorted(X["E2"].items(), key=lambda kv: -kv[1]["point"]["icc"]):
    p, ci = v["point"], v["ci"]
    st5.append(f"{s_.replace('_', ' ')} & {fmt(p['icc'])} & {fmt(p.get('rho_e'), 2)} & {fmt(p.get('ssif'), 2)} & {fmt(p.get('sce'), 2)} & {v['n_x1']} & {v['n_change']} \\\\")
E5 = X["E5"]; st6 = [f"{k.replace('_', ' ')} & {fmt(v['auc'])} & {v['n_pd']} & {v['n_hc']} \\\\" for k, v in sorted(E5["units"].items(), key=lambda kv: -kv[1]["auc"])]

RK = json.load(open(P / "08_结果/补充分析_风险/risk_analyses.json"))
st7 = [f"Lower back, {m.replace('_', ' ')} & {RK[f'loo_LB_{m}']['n']} & {RK[f'loo_LB_{m}']['ssif']:.2f} & {RK[f'loo_LB_{m}']['loo_min']:.2f}--{RK[f'loo_LB_{m}']['loo_max']:.2f} & {RK[f'loo_LB_{m}']['p_raw_min']:.3f}--{RK[f'loo_LB_{m}']['p_raw_max']:.3f} \\\\" for m in ("stride_length", "gait_speed")]
st8 = []
for o in RK["operating_characteristics_n43"]:
    nm = "SSIF" if o["quantity"] == "SSIF" else "$\\rho_e$"
    pw = (f"{o['power_alpha05']:.2f} & {o['power_alpha025']:.2f}" if o["power_alpha05"] is not None else "-- & --")
    extra = f"{o['sd_estimate']:.3f}" if o.get("sd_estimate") is not None else "--"
    st8.append(f"{nm} & {o['truth']:g} & {o['median_estimate']:.3f} & {extra} & {o['coverage']:.3f} & {pw} \\\\")
HX = RK["H1_extra"]
supp = r"""\documentclass[10pt]{article}
\usepackage[margin=2cm]{geometry}
\usepackage{booktabs,longtable,array,pdflscape,amsmath,amssymb}
\usepackage[T1]{fontenc}\usepackage{lmodern}
\usepackage[hidelinks]{hyperref}
\renewcommand{\thetable}{\arabic{table}}\renewcommand{\tablename}{Supplementary Table}
\title{Supplementary Information\\[4pt]\large """ + title + r"""}
\author{Wei Zeng, Lianjie Xu, Qinghui Wang, Yang Chen, Jinkai Lan, Shaoyi Du and Zhiqiang Tian}
\date{}
\begin{document}
\maketitle
\tableofcontents
\clearpage
\section*{Supplementary Note 1. Deviations from the pre-registrations and implementation details}
\addcontentsline{toc}{section}{Supplementary Note 1. Deviations and implementation details}
\subsection*{Study 1 (osf.io/2vqfd)}
\begin{enumerate}
\item \textbf{Stride matching ignored the wearable's left/right label.} The registration specified matching by initial-contact time with a $\pm$0.15 s tolerance but did not specify laterality. During pipeline development on version-1 data (before any version-2 access), the mobgap laterality classifier was found to invert sides for some participants while timing initial contacts correctly, so matching used time only and the reference side was assigned to each stride.
\item \textbf{Software environment.} gaitmap 2.5.2 required pandas $<$3 (pinned to 2.3.3). A one-line compatibility patch reshaped a one-dimensional angle array passed to \texttt{scipy.spatial.transform.Rotation.from\_euler} (SciPy 1.17); results are numerically identical.
\item \textbf{Reference validation.} Task names in the PKMAS export carried trailing spaces, and one export row (one participant's self-paced trial) disagreed with the raw file in stride count (17 vs 29). Results are reported with and without that row.
\item \textbf{Missing sensor streams.} Eleven version-1 and thirteen version-2 trials lacked insole data, and a small number lacked a lower-back or foot sensor; these were treated as missing (complete-case per unit).
\item \textbf{Inter-visit interval.} The interval was missing for ten Seattle participants in the released clinical table; annualised analyses (H3c) excluded them, while H1--H4 do not require annualisation.
\item \textbf{Implementation details not specified in the registration} (fixed before analysis of version-2 data): cadence as 120 divided by mean stride time; coefficients of variation over matched strides; foot double support derived from the full bilateral foot stride list; exclusion of metrics with non-finite inflation factors from H3b (none occurred in real data); 1,000 bootstrap resamples for robustness scenarios.
\item \textbf{Errors corrected during the pre-specified dry run} of the analysis code on synthetic second visits (before real version-2 data were analysed): handling of empty site tables, a missing random intercept in the H4 model, duplicated bootstrap indices, and non-finite inflation factors.
\item \textbf{H1 boundary.} The lower bound of the 95\% CI for $\tau$ (0.50) lay exactly on the pre-registered threshold for refutation, and $\tau$ takes discrete values; with 5,000 resamples the decision was ``inconclusive'', and in several robustness scenarios ``refuted''.
\item \textbf{Exploratory analyses} reported in the main text (gross session failures, decomposition of walkway change, design curves) and in Supplementary Note 2 were not pre-registered as hypotheses and carry no confirmatory claims.
\end{enumerate}
\subsection*{Study 2 (osf.io/jzhfr)}
\begin{enumerate}
\item \textbf{Data mapping} (filled from file headers and structural fields only, before model fitting): valid days were those listed in the dataset's filtered daily aggregation; walking-bout values flagged by the Mobilise-D plausibility checks were set to missing and bouts with a flagged duration were removed; time was computed from visit dates; the MDS-UPDRS-III total was the dataset-derived score.
\item \textbf{6-minute walk distance} was available only in the COPD cohort and could not be used as a comparator in PD.
\item \textbf{Bootstrap resamples} for robustness scenarios were 1,000, as for the primary analysis.
\item All models converged with an unstructured random-effects covariance; the registered fallback specifications were not needed.
\end{enumerate}

\section*{Supplementary Note 2. Exploratory analyses}
\addcontentsline{toc}{section}{Supplementary Note 2. Exploratory analyses}
\textbf{Body map.} A location-agnostic cadence estimate was computed for each of the 13 IMUs (autocorrelation of the band-passed acceleration norm within annotated walking bouts; step period for trunk and head sensors, stride period for limb sensors) and compared with walkway cadence (Supplementary Table 4). Trunk and limb sensors therefore estimate different periodicities, which confounds direct comparison between them. \\
\textbf{Diagnostic ranking.} Age-adjusted discrimination between people with PD and controls (area under the receiver operating characteristic curve of age-residualised wearable values) was computed for each unit (Supplementary Table 5). Its ranking was only weakly related to change validity (Kendall $\tau$ = """ + f"{E5['tau_auc_vs_changevalidity']:.2f}" + r""", 95\% CI """ + f"{E5['tau_auc_vs_changevalidity_boot_ci'][0]:.2f} to {E5['tau_auc_vs_changevalidity_boot_ci'][1]:.2f}" + r""") and to ICC ($\tau$ = """ + f"{E5['tau_auc_vs_icc']:.2f}" + r""").


\section*{Supplementary Note 3. Additional analyses addressing the size of the laboratory study}
\textbf{Task replication.} The features of the framework that do not depend on the choice of task were re-estimated in the hurried-pace task, using the same participants, visits and matched strides: the between-unit standard deviation of Fisher-$z$ $\rho_e$ (REML) and the sign test of $\rho_e<\rho_{\mathrm{within}}$, the lower-back inflation factors with the Pitman--Morgan test, and the H1 rank test (Supplementary Table 8). In both tasks the ranking test gave $\tau$ = 0.66 (self-paced) and 0.56 (hurried pace), both inconclusive, and both confidence intervals excluded 0.50. Unit-level $\rho_e$ values agreed moderately between tasks (Spearman $r_s$ = 0.36), so individual units keep some task-specific error structure even though the distributional features replicate.\\
\addcontentsline{toc}{section}{Supplementary Note 3. Additional analyses (laboratory sample size)}
These analyses were specified after the confirmatory results were known; they do not alter any pre-registered decision.\\
\textbf{H1.} Using 1,000 participant-level bootstrap resamples, the probability that Kendall $\tau$ between ICC and SCE ranks was 0.50 or lower (the pre-specified size of rank discordance) was """ + f"{HX['boot_prob_tau_le_050']:.2f}" + r""", and the observed $\tau$ = """ + f"{HX['tau']:.2f}" + r""" lay at the """ + f"{100 * HX['ceiling_percentile_of_observed']:.0f}" + r"""th percentile of the noise-ceiling distribution (identical true rankings).\\
\textbf{Site replication.} The across-visit error persistence $\rho_e$ of the 17 units, estimated separately at the two recording sites, was correlated across units (Spearman $r_s$ = """ + f"{RK['site_replication_rho_e_rs']:.2f}" + r""").\\
\textbf{Influence of single participants.} The lower-back inflation factors for H3a were recomputed 43 times, each time omitting one participant (Supplementary Table 6).\\
\textbf{Operating characteristics at n = 43.} Paired changes were simulated with a reference change $\Delta R \sim \mathcal{N}(0, 1)$ and an independent change of the wearable error $\Delta d \sim \mathcal{N}(0, \mathrm{SSIF} - 1)$, and pairs of errors $(d_1, d_2)$ were simulated from a bivariate normal distribution with correlation $\rho_e$. For each scenario, 1,000 studies of 43 participants were simulated; each was analysed with the estimators of the main analysis, a one-sided Pitman--Morgan test and a 95\% percentile bootstrap CI (500 resamples). Supplementary Table 7 reports the median estimate, the coverage of the bootstrap CI and the power at $\alpha$ = 0.05 and at the Holm-adjusted $\alpha$ = 0.025 of the smaller of two P values.

\clearpage
\begin{landscape}
\footnotesize
\begin{longtable}{lccllcccccc}
\caption{\textbf{Study 1 pre-registered robustness scenarios.} $\tau$ and decision for H1; between-unit SD of Fisher-$z$ $\rho_e$ (H2a); Spearman $r_s$ (H2b); units with $\rho_e<\rho_{within}$ (H2c); lower-back SSIF and Holm-adjusted one-sided Pitman--Morgan $P$ for stride length (SL) and gait speed (GS) (H3a); session share for lower-back stride length (H4; not computed for the all-strides scenario). Each scenario used 1,000 bootstrap resamples.}\\
\toprule
Scenario & n & $\tau$ & H1 & H2a & H2b & H2c & SSIF SL & $P$ SL & SSIF GS & $P$ GS \\
\midrule
\endhead
""" + "\n".join(r.rsplit(" & ", 1)[0] + " \\\\" for r in st2) + r"""
\bottomrule
\end{longtable}

\begin{longtable}{llrrrrrrrrr}
\caption{\textbf{Study 2 variance components and reliability in the secondary cohorts.} Parkinson's disease is shown in Table 3 of the main text. $\beta_1$, fixed annual change; SD slope, $\sqrt{\mathrm{Var}(u_1)}$; SD state, $\sqrt{\sigma^2_{state}}$; SD samp, $\sqrt{\sigma^2_{samp}}$ (all in outcome units); state share, $\sigma^2_{state}/\sigma^2_{res}$; $R_w$, within-week reliability; $R_L$, longitudinal stability; Red. 5v, reduction in required n from a five-visit slope vs two visits; Red. 2$\times$d, further reduction from doubling monitoring days. WB, walking bout. MS n = 567, COPD 563, hip fracture (PFF) 472.}\\
\toprule
Cohort & Outcome & $\beta_1$ & SD slope & SD state & SD samp & State share & $R_w$ & $R_L$ & Red. 5v & Red. 2$\times$d \\
\midrule
\endhead
""" + "\n".join(st3) + r"""
\bottomrule
\end{longtable}

\begin{longtable}{lrrlllll l}
\caption{\textbf{Study 2 pre-registered robustness scenarios (PD).} H6a state share [95\% CI]; H6b SD$_{state}-$SD$_{slope}$ [95\% CI] (m s$^{-1}$); H7a outcomes with $R_w>R_L$ and exact sign-test $P$; H7b $\tau$ and decision; H8a and H8b reductions in required n. S, supported; NS, not supported. n, participants; pv, participant-visit weeks. Each scenario used 1,000 bootstrap resamples.}\\
\toprule
Scenario & n & pv & H6a & H6b & H7a & H7b & H8a & H8b \\
\midrule
\endhead
""" + "\n".join(st4) + r"""
\bottomrule
\end{longtable}
\end{landscape}

\begin{longtable}{lcccccc}
\caption{\textbf{Exploratory body map: location-agnostic cadence from 13 IMUs (Study 1).} ICC vs walkway cadence (version-1 PD); $\rho_e$, SSIF and SCE from participants with two visits.}\\
\toprule
Sensor & ICC & $\rho_e$ & SSIF & SCE & n (V1) & n (change) \\
\midrule
\endhead
""" + "\n".join(st5) + r"""
\bottomrule
\end{longtable}

\begin{longtable}{lccc}
\caption{\textbf{Exploratory diagnostic ranking (Study 1).} Age-adjusted area under the receiver operating characteristic curve for discriminating people with PD from controls (self-paced walking, version 1).}\\
\toprule
Unit & AUC & n PD & n controls \\
\midrule
\endhead
""" + "\n".join(st6) + r"""
\bottomrule
\end{longtable}

\begin{table}[!ht]\centering\footnotesize
\caption{\textbf{Leave-one-participant-out influence on the lower-back sample-size inflation factor (Study 1, additional analysis).} Full-sample SSIF and the range of SSIF and of the one-sided Pitman--Morgan P value (unadjusted) over 43 analyses each omitting one participant.}
\begin{tabular}{lcccc}
\toprule
Unit & n & SSIF & SSIF range (leave one out) & P range \\
\midrule
""" + "\n".join(st7) + r"""
\bottomrule
\end{tabular}
\end{table}

\begin{table}[!ht]\centering\footnotesize
\caption{\textbf{Operating characteristics of the framework's estimators at n = 43 (simulation, additional analysis).} 1,000 simulated studies per scenario; coverage of the 95\% percentile bootstrap CI (500 resamples); power of the one-sided Pitman--Morgan test at $\alpha$ = 0.05 and 0.025. SD, standard deviation of the estimate across simulated studies.}
\begin{tabular}{lcccccc}
\toprule
Quantity & True value & Median estimate & SD & CI coverage & Power ($\alpha$ = 0.05) & Power ($\alpha$ = 0.025) \\
\midrule
""" + "\n".join(st8) + r"""
\bottomrule
\end{tabular}
\end{table}

\begin{table}[!ht]\centering\footnotesize
\caption{\textbf{Within-participant replication of the framework in a second task (Study 1, additional analysis).} The same participants, visits and matched strides analysed in the self-paced (pre-specified) and hurried-pace tasks. $\tau$, Kendall rank agreement between ICC and SCE; SD$_z$, between-unit standard deviation of Fisher-$z$ $\rho_e$ (REML, 95\% bootstrap CI); $\rho_e<\rho_w$, units with across-visit persistence below within-visit persistence (one-sided sign test); SSIF and Holm-adjusted Pitman--Morgan P for lower-back stride length (SL) and gait speed (GS).}
\begin{tabular}{lccccc}
\toprule
Task & $\tau$ (H1) & SD$_z$ (95\% CI) & $\rho_e<\rho_w$ & SSIF SL ($P$) & SSIF GS ($P$) \\
\midrule
Self-paced & 0.66 (inconclusive) & 0.22 (0.15--0.39) & 13/17 ($P$ = 0.025) & 1.57 (0.046) & 1.33 (0.052) \\
Hurried pace & 0.56 (inconclusive) & 0.22 (0.15--0.39) & 16/17 ($P$ = 0.000) & 1.15 (0.575) & 0.89 (0.716) \\
\bottomrule
\end{tabular}
\end{table}
\end{document}
"""
(OUT / "supplementary.tex").write_text(supp, encoding="utf-8")


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


for doc in ("main", "supplementary"):
    for f in OUT.glob(f"{doc}.*"):
        if f.suffix in (".aux", ".bbl", ".blg", ".log", ".out", ".fls", ".fdb_latexmk", ".toc"):
            f.unlink()
    r = run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", f"{doc}.tex"], OUT)
    log = (OUT / f"{doc}.log").read_text(errors="ignore") if (OUT / f"{doc}.log").exists() else ""
    errs = re.findall(r"^! .*", log, re.M); over = len(re.findall(r"Overfull \\hbox", log)); undef = re.findall(r"(?:Citation|Reference) `[^']+' (?:on page \d+ )?undefined", log)
    pages = re.search(r"Output written on .*?\((\d+) pages", log)
    print(doc, "| rc", r.returncode, "| pages", pages.group(1) if pages else "?", "| errors", errs[:3], "| overfull", over, "| undefined", undef[:5])
