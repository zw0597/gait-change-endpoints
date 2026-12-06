"""Build the npj Digital Medicine LaTeX package (Springer Nature sn-jnl, sn-nature) + Supplementary Information.
Sources: 10_稿件/manuscript_v2.md, 11_LaTeX/refs.bib (Crossref/DataCite-verified), result files, 09_图/manuscript.
Usage: build_latex.py <project_dir>"""
import sys, re, json, shutil, subprocess
from pathlib import Path
import pandas as pd
import pypandoc

P = Path(sys.argv[1]); OUT = P / "11_LaTeX"; FIG = OUT / "figures"; FIG.mkdir(parents=True, exist_ok=True)
TPL = Path.home() / "ecg_fm_paper/paper/latex_npj"
for f in ("sn-jnl.cls", "sn-nature.bst"):
    shutil.copy(TPL / f, OUT / f)
for i in range(1, 8):
    shutil.copy(P / "09_图/manuscript" / f"Fig{i}.pdf", FIG / f"Fig{i}.pdf")

src = (P / "10_稿件/manuscript_v2.md").read_text(encoding="utf-8")
title = re.search(r'^title: "(.*)"', src, re.M).group(1)
short = re.search(r'^short_title: "(.*)"', src, re.M).group(1)
abstract = src.split("<!-- ABSTRACT -->")[1].split("<!-- /ABSTRACT -->")[0].strip()
keywords = re.search(r"<!-- KEYWORDS: (.*?) -->", src).group(1)
body = src.split("<!-- /ABSTRACT -->")[1].split("<!-- BACKMATTER -->")[0]
body = re.sub(r"<!-- KEYWORDS:.*?-->", "", body)


def md2tex(t):
    t = pypandoc.convert_text(t, "latex", format="markdown+subscript+superscript", extra_args=["--natbib", "--wrap=none"])
    t = re.sub(r"\\citep\{", r"\\cite{", t); t = re.sub(r"\\citet\{", r"\\cite{", t)
    t = re.sub(r"\\section\{(.*?)\}\\label\{.*?\}", r"\\section{\1}", t)
    t = re.sub(r"\\subsection\{(.*?)\}\\label\{.*?\}", r"\\subsection{\1}", t)
    t = t.replace(r"\url{", r"\url{")
    return t


LEG = {
 1: ("Study design, error model and analysis timeline.",
     "\\textbf{a} Simulated illustration of the error model: a wearable value W equals the reference R plus a participant-specific error b that persists across visits and a session-specific error e. Cross-sectional agreement is degraded by both components, whereas the error of a change score depends only on e. "
     "\\textbf{b} The two studies. \\textbf{c} Time-stamped sequence on 5 December 2026 of pre-registration, data access and code freezes (git commit identifiers in parentheses); every confirmatory analysis was frozen before the data it analyses were opened."),
 2: ("Cross-sectional agreement and error persistence in WearGait-PD (Study 1).",
     "\\textbf{a} Cross-sectional ICC(A,1) in version-1 participants (n = 95--98 per unit) against standardised change error in participants with two visits (n = 39--43) for 17 pre-specified sensor--algorithm--metric units. Vertical lines, 95\\% percentile bootstrap CIs (participant-level, 1,000 resamples for display); y axis logarithmic. Kendall's $\\tau$ is compared with the noise ceiling expected if true rankings were identical. "
     "\\textbf{b} Within-session error persistence (correlation of wearable--reference errors between self-paced and fast walking under the same donning) against across-visit error persistence. Dashed line, identity. LB, lower back; FT, feet; IN, insoles."),
 3: ("Sample-size inflation and gross session failures (Study 1).",
     "\\textbf{a} Sample-size inflation factor (variance of wearable change divided by variance of walkway change) for each unit, n = 39--43 participants. Symbols, point estimates; horizontal lines, 95\\% percentile bootstrap CIs; black ticks, robust estimates based on the median absolute deviation. Values above 1 mean that a trial using the wearable needs proportionally more participants than one using the walkway. "
     "\\textbf{b} Exploratory: share of change-error variance contributed by participants with a gross session-level failure (error more than five robust standard deviations from the unit median); labels give the number of such participants. Units without any failure, or with a non-positive share, are not shown."),
 4: ("Between-visit difference in the reference measurement (Study 1, exploratory).",
     "\\textbf{a} Decomposition of the variance of walkway gait-speed change between visits (n = 46) into pass-to-pass measurement noise within sessions and between-visit difference. "
     "\\textbf{b} Participants per arm needed to detect a 30\\% slowing of decline (80\\% power, two-sided $\\alpha$ = 0.05, two visits a median of 1.3 years apart) as a function of the assumed true annual decline, computed from the observed variance of change (n = 43) for the walkway and two wearable configurations. Dotted line, decline reported by Mobilise-D."),
 5: ("Variance decomposition of real-world outcomes in the Mobilise-D Clinical Validation Study (Study 2).",
     "\\textbf{a} Share of the variance of 2-year change in P90 walking speed (bouts $>$30 s) attributable to heterogeneity of individual progression, between-visit state fluctuation and within-week sampling, derived from the fitted variance components (PD n = 545, MS 567, COPD 563, hip fracture 472). "
     "\\textbf{b} Between-visit state share of residual visit-level variance for ten pre-specified outcomes in four cohorts. The PD primary outcome is shown with its 95\\% participant-level bootstrap CI (1,000 resamples); dashed line, pre-registered threshold of 0.5."),
 6: ("Single-visit reliability versus longitudinal stability (Study 2).",
     "Within-week reliability (from bootstrap resampling of valid days within a week) against 2-year longitudinal stability (from linear mixed models over five visits) for ten outcomes in four cohorts (PD n = 545, MS 567, COPD 563, hip fracture 472). Dashed line, identity; all 40 outcome--cohort pairs fall below it. One-sided exact sign test for PD."),
 7: ("Trial-design levers (Study 2).",
     "Participants per arm needed to detect a 30\\% slowing of 2-year decline (80\\% power, two-sided $\\alpha$ = 0.05) under alternative designs, computed analytically from fitted variance components, for P90 walking speed in each cohort and for MDS-UPDRS-III in PD. Symbols: two visits; five visits (slope); five visits with doubled monitoring days; five visits without state fluctuation; and no measurement or state noise (progression heterogeneity only). x axis logarithmic."),
}


def fig(i, width="\\textwidth"):
    t, l = LEG[i]
    return (f"\n\\begin{{figure}}[!t]\n\\centering\n\\includegraphics[width={width}]{{figures/Fig{i}.pdf}}\n"
            f"\\caption{{\\textbf{{{t}}} {l}}}\\label{{fig{i}}}\n\\end{{figure}}\n")


btex = md2tex(body)
btex = btex.replace("FIGURE 1", "")
btex = re.sub(r"%?\s*<!--.*?-->", "", btex)
intro_end = btex.find("\\section{Results}")
btex = btex[:intro_end] + fig(1) + btex[intro_end:]
disc = btex.find("\\section{Discussion}")
btex = btex[:disc] + "".join(fig(i) for i in range(2, 8)) + btex[disc:]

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
\caption{\textbf{Pre-registered hypotheses and decisions.} Study 1, WearGait-PD (osf.io/2vqfd; n = 95--98 cross-sectional, 39--43 with change); Study 2, Mobilise-D Clinical Validation Study (osf.io/jzhfr; PD n = 545). Estimates with 95\% percentile bootstrap CIs (Study 1, 5,000 participant-level resamples; Study 2, 1,000). Robustness: range or count across pre-registered scenarios (12 in Study 1, 6 including the primary analysis in Study 2). SSIF, sample-size inflation factor; LB, lower back; D1, P90 walking speed in bouts $>$30 s.}\label{tab1}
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

back = r"""
\backmatter

\bmhead{Data availability}
Both datasets are openly available. WearGait-PD, including the longitudinal release, is available on Synapse (\url{https://doi.org/10.7303/syn52540892}; registration required; CC BY 4.0).\cite{weargaitdata} The Mobilise-D Clinical Validation Study dataset is available on Zenodo (\url{https://doi.org/10.5281/zenodo.21060991}; CC BY-NC-ND 4.0).\cite{mobilisedcvsdata} The pre-registrations are available at \url{https://osf.io/2vqfd} and \url{https://osf.io/jzhfr}. Derived unit-level and outcome-level estimates underlying every figure and table are provided in the Supplementary Information and in the code repository. Raw data are not redistributed.

\bmhead{Code availability}
All code for downloading, processing, analysis and figure generation, including the frozen version-control tags referred to in the Methods (pipeline-freeze, analysis-freeze and cvs-analysis-freeze), is publicly available at \url{https://github.com/zw0597/gait-change-endpoints} under the MIT licence. The repository preserves the version-control history so that the timestamps of the freeze tags can be checked, and it contains the aggregate result files underlying every figure and table.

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
           "Clinical Validation Study", "Statsmodels"]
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
main = preamble + head + btex + back + "\n\\clearpage\n" + table1 + "\n\\end{document}\n"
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
for co in ("PD", "MS", "COPD", "PFF"):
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
\textbf{Body map.} A location-agnostic cadence estimate was computed for each of the 13 IMUs (autocorrelation of the band-passed acceleration norm within annotated walking bouts; step period for trunk and head sensors, stride period for limb sensors) and compared with walkway cadence (Supplementary Table 5). Trunk and limb sensors therefore estimate different periodicities, which confounds direct comparison between them. \\
\textbf{Diagnostic ranking.} Age-adjusted discrimination between people with PD and controls (area under the receiver operating characteristic curve of age-residualised wearable values) was computed for each unit (Supplementary Table 6). Its ranking was only weakly related to change validity (Kendall $\tau$ = """ + f"{E5['tau_auc_vs_changevalidity']:.2f}" + r""", 95\% CI """ + f"{E5['tau_auc_vs_changevalidity_boot_ci'][0]:.2f} to {E5['tau_auc_vs_changevalidity_boot_ci'][1]:.2f}" + r""") and to ICC ($\tau$ = """ + f"{E5['tau_auc_vs_icc']:.2f}" + r""").

\clearpage
\begin{landscape}
\footnotesize
\begin{longtable}{llccccc}
\caption{\textbf{Study 1 unit-level estimates.} Point estimate [95\% percentile bootstrap CI, 1,000 participant-level resamples]. ICC, ICC(A,1) of wearable vs walkway in version-1 participants (n = 95--98); SCE, standardised change error; $\rho_e$, across-visit error persistence; $\rho_{within}$, within-session error persistence; SSIF, sample-size inflation factor (n = 39--43 with change).}\\
\toprule
Configuration & Metric & ICC & SCE & $\rho_e$ & $\rho_{within}$ & SSIF \\
\midrule
\endhead
""" + "\n".join(st1) + r"""
\bottomrule
\end{longtable}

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
\caption{\textbf{Study 2 variance components by cohort and outcome.} $\beta_1$, fixed annual change; SD slope, $\sqrt{\mathrm{Var}(u_1)}$; SD state, $\sqrt{\sigma^2_{state}}$; SD samp, $\sqrt{\sigma^2_{samp}}$ (all in outcome units); state share, $\sigma^2_{state}/\sigma^2_{res}$; $R_w$, within-week reliability; $R_L$, longitudinal stability; Red. 5v, reduction in required n from a five-visit slope vs two visits; Red. 2$\times$d, further reduction from doubling monitoring days. WB, walking bout. PD n = 545, MS 567, COPD 563, hip fracture (PFF) 472.}\\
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
