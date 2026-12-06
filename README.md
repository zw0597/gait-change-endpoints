# Single-visit validation of wearable gait endpoints

Code and aggregate results for

> Zeng W, Xu L, Wang Q, Chen Y, Lan J, Du S, Tian Z. *Single-visit validation overstates the readiness of wearable gait measures as clinical trial endpoints.* Submitted to npj Digital Medicine (2026).

Two pre-registered secondary analyses of open data:

| Study | Data | Pre-registration | Frozen code (git tag) |
|---|---|---|---|
| 1 Laboratory, reference walkway at every visit | WearGait-PD (Synapse [syn52540892](https://doi.org/10.7303/syn52540892)), 98 people with PD, 43 re-assessed after a median of 16 months | [osf.io/2vqfd](https://osf.io/2vqfd) | `pipeline-freeze` (processing, before any version-2 waveform was downloaded); `analysis-freeze` (H1–H4, before running on real version-2 data) |
| 2 Real world, five visits over two years | Mobilise-D Clinical Validation Study ([10.5281/zenodo.21060991](https://doi.org/10.5281/zenodo.21060991)), 545 PD + MS, COPD, hip fracture | [osf.io/jzhfr](https://osf.io/jzhfr) | `cvs-analysis-freeze` (data mapping from file headers only, before any model was fitted) |

The full git history is kept so that the order of registration, freezing and data access can be checked:

```bash
git log --tags --simplify-by-decoration --pretty="%ci %d %s"
```

## Repository layout

| Path | Content |
|---|---|
| `synapse_download.py`, `par_download.py`, `par_url_download.py` | Staged, resumable download of WearGait-PD (Synapse) and Mobilise-D CVS (Zenodo) |
| `g0_1b_clinical_check.py`, `g1_validate.py` | Pre-registered gates G0-1b (clinical table) and G1 (reference/pipeline validation on version 1) |
| `walkway_ref.py`, `wearable_pipelines.py`, `process_all.py` | Reference strides from the walkway; wearable strides from the lower-back IMU (mobgap), foot IMUs (gaitmap) and insoles; per-trial aggregation |
| `stats89.py`, `analysis_confirmatory.py` | Study 1 confirmatory analyses H1–H4 (ICC(A,1), SCE, error persistence, SSIF, Pitman–Morgan, noise ceiling, bootstrap) |
| `dryrun_synthetic_v2.py` | Pre-specified dry run of the confirmatory code on synthetic second visits |
| `robustness.py`, `exploratory_analysis.py`, `cadence_bodymap.py` | Study 1 robustness scenarios (registered) and exploratory analyses (labelled as such) |
| `cvs_analysis.py`, `cvs_smoke_test.py` | Study 2 (H6–H8): mixed models, variance decomposition, R_w vs R_L, design calculations |
| `precision_power.py` | Precision/power calculations reported in the pre-registration |
| `figures.py`, `figures_cvs.py`, `figure1_and_compose.py` | Manuscript figures |
| `build_latex.py`, `verify_refs.py`, `md2docx.py` | Manuscript build tools (references verified against Crossref/DataCite) |
| `inspect_rehab.py`, `pair_rehab.py` | Checks of the REHAB dataset; not used in the paper (subject identifiers unavailable, see pre-registration) |
| `figs_v3.py`, `fig_data.py` | Manuscript figures (v3, 7 multi-panel vector figures); `fig_data.py` derives the participant-level inputs from the raw data (not redistributed) and checks them against the stored results |
| `characteristics.py` | Participant characteristics (Table 1) |
| `risk_analyses.py` | Additional analyses: leave-one-participant-out influence, site replication, simulated operating characteristics at n = 43 |
| `gaitchange.py` | Stand-alone implementation of the framework (see below) |
| `results/` | Aggregate outputs behind every figure and table (no participant-level data) |
| `preregistrations/` | Text of both registrations as submitted (the OSF records are authoritative) |
| `requirements_frozen.txt` | Exact Python environment (Python 3.11; mobgap 1.2.0, gaitmap 2.5.2, pandas 2.3.3, statsmodels) |


## gaitchange: evaluate a digital measure as a change endpoint

`gaitchange.py` is a stand-alone module (NumPy, SciPy, pandas, statsmodels) implementing the framework of the paper, so that any team with repeated-visit data can apply it to their own sensor or algorithm.

```python
import gaitchange as gc
# laboratory: wearable (w) and reference (r) values per participant at visits 1 and 2
gc.error_persistence(w1, r1, w2, r2)            # rho_e = corr(d1, d2), d = W - R
gc.standardised_change_error(w1, r1, w2, r2)    # SCE
est, ci = gc.bootstrap_ci(gc.ssif, w1, r1, w2, r2, B=2000)   # sample-size inflation factor with 95% CI
gc.pitman_morgan(w2 - w1, r2 - r1)              # one-sided test Var(dW) > Var(dR)
# real world: one row per participant-visit with weekly outcome y, time t (years), bootstrap sampling variance s2_samp
comp = gc.variance_components(df)              # beta1, sigma2_u0, sigma2_u1, sigma2_res, sigma2_samp, sigma2_state
gc.reliabilities(df, comp)                      # R_w (single visit) and R_L (longitudinal)
gc.n_per_arm(comp, n_visits=5)                  # participants per arm for a 30% slowing
gc.n_per_arm(comp, n_visits=5, sampling_factor=0.5)   # ... with doubled monitoring days
```

`python gaitchange.py` runs a self-check on simulated data and reproduces the PD design numbers of the paper (3,037 / 2,626 / 1,852 participants per arm for 2 / 5 / 12 visits).

## Reproducing the analyses

1. Create the environment: `python3.11 -m venv env && env/bin/pip install -r requirements_frozen.txt`.
   gaitmap 2.5.2 needs a one-line SciPy ≥1.17 compatibility patch (`Rotation.from_euler` with a 1-D angle array); see Supplementary Note 1 of the paper.
2. Data are **not** redistributed. Register on Synapse, accept the WearGait-PD terms and create a personal access token (view + download); put it in `~/.synapseConfig` or `SYNAPSE_AUTH_TOKEN`. Download the Mobilise-D CVS files from Zenodo (CC BY-NC-ND 4.0).
3. Study 1: `synapse_download.py` → `process_all.py` (version 1 and version 2 CSV folders) → `analysis_confirmatory.py <agg_v1> <agg_v2> <clinical> <out> 5000` → `robustness.py` → `exploratory_analysis.py` → `figures.py`.
4. Study 2: `cvs_analysis.py` (primary analysis and the registered robustness variants).
5. Figures, Table 1 and additional analyses: `fig_data.py` → `figs_v3.py`; `characteristics.py`; `risk_analyses.py`.

Each script documents its arguments in its header. Paths to the local data folder are passed as arguments; two helper scripts (`dryrun_synthetic_v2.py`, `cvs_smoke_test.py`) contain the authors' local paths and need editing before use.

## Results summary

Study 1 (WearGait-PD): cross-sectional agreement ranked units roughly as change error did (H1 inconclusive, Kendall τ = 0.66 vs noise ceiling 0.72); error persistence varied widely between units (H2a supported) and was not predicted by within-session persistence (H2b not supported); the lower-back configuration inflated the required trial size for stride length (SSIF 1.57, Holm P = 0.046). Study 2 (Mobilise-D CVS): between-visit state fluctuation accounted for 60% of residual visit-level variance in PD (H6a supported); within-week reliability exceeded two-year stability for all 40 outcome–cohort pairs (H7a supported); five visits or doubled monitoring did not reduce the required sample size by the pre-registered margins (H8a/H8b not supported).

## Additional analyses (laboratory sample size)

Omitting any single participant left the lower-back stride-length inflation factor between 1.45 and 1.77; the unit-level pattern of error persistence was reproduced across the two recording sites (Spearman 0.51); and at n = 43 the estimators were unbiased with bootstrap-CI coverage 0.92–0.94 and 60% / 88% power to detect inflation factors of 1.5 / 2.0 at the Holm-adjusted level (`results/study1_weargait_pd/additional/risk_analyses.json`).

## Licence and citation

Code: MIT licence (see `LICENSE`). Please cite the paper (see `CITATION.cff`) and the two datasets.
Contact: Wei Zeng, zengwei@lyun.edu.cn
