# Pre-registration addendum: external replication and extension in the Mobilise-D Clinical Validation Study

**Template:** OSF Secondary Data Preregistration. **Parent registration:** osf.io/2vqfd (WearGait-PD).
**Author:** Wei Zeng, School of Physics and Mechanical and Electrical Engineering, Longyan University (zengwei@lyun.edu.cn).
**Date:** 2026-12-05. OSF draft 6b13cbf60f36928ba86cd38a; the OSF form text matches this file (form additionally lists the code-freeze safeguard and analysis-code commit 13edcfd under Prior knowledge).

---

## Part 1. Study information

**Title.** Between-visit state fluctuation, not measurement precision, limits real-world digital gait endpoints: a pre-registered replication in the Mobilise-D Clinical Validation Study.

**Background and link to the parent registration.**
- In the parent study (WearGait-PD, laboratory, instrumented-walkway reference), an exploratory analysis found that 94% of the variance in 1.3-year change in walkway gait speed was between-visit state difference, with only 6% from within-session measurement noise.
- That study also found that single-visit error properties did not predict across-visit error persistence (H2b, robust null).
- This addendum tests the corresponding claims in an independent, large, real-world cohort with five visits. Five visits allow true progression (individual slopes) to be separated from visit-level state fluctuation, which two visits cannot do.

**Research questions.**
- **RQ6.** In real-world digital mobility outcomes (DMOs), is the visit-to-visit residual variance dominated by state fluctuation, or by within-week sampling noise? Does state fluctuation exceed the between-person spread of one year of progression?
- **RQ7.** Does within-week (single-visit) reliability overstate longitudinal stability? Does the ranking of DMOs by single-visit reliability match their ranking by longitudinal stability?
- **RQ8.** For trial design, which lever reduces the required sample size more: more visits (sampling state repeatedly), or more monitoring days per visit (reducing sampling noise)?

**Hypotheses.**
- **H6a.** For the primary DMO in PD, the state share of residual visit-level variance, σ²_state / σ²_res, is ≥ 0.50.
- **H6b.** SD_state > SD of individual annual slopes (√Var(u1)).
- **H7a.** Within-week reliability R_w exceeds longitudinal stability R_L for ≥ 8 of 10 DMOs (one-sided sign test, α = 0.05).
- **H7b.** The Kendall τ between the R_w ranking and the R_L ranking of the 10 DMOs lies below the estimation-noise ceiling. This uses the same noise-ceiling method and decision rule as H1 in the parent registration.
- **H8a.** For the primary DMO, estimating change as a slope over five visits reduces the required n per arm by ≥ 40% relative to a two-visit (T1→T5) change design.
- **H8b.** Halving within-week sampling variance, which is equivalent to doubling monitoring days, reduces the required n per arm by < 10%.

---

## Part 2. Data description

**Dataset.** Mobilise-D Clinical Validation Study (CVS) dataset, V1.0.0 (Zenodo record 21060991, published 2026-06-30, CC BY-NC-ND 4.0).
- About 2,400 participants with Parkinson's disease (PD), multiple sclerosis (MS), chronic obstructive pulmonary disease (COPD) or proximal femoral fracture (PFF).
- Five assessments at 6-month intervals over 2 years, each with a 7-day DMO recording from a single lower-back wearable.
- DMOs are available per walking bout (WB) and aggregated by day and by week. Clinical data are provided per visit.
- Protocol: Mikolaizak et al., *PLoS ONE* 2022. Use is non-commercial; only derived statistics will be published, and no data will be redistributed.

**Access date and prior knowledge.**
- Before this registration, the author downloaded only the Data Dictionary, the Flowcharts and the ChangeLog (2026-12-05). No data values have been accessed.
- From the flowcharts: PD n = 601 at T1, of whom 560 are in the DMO analysis set (CVS_D). Attendance was 526 at T2, 481 at T3 and 446 at T4.
- The author knows the published PD result of Guo et al. (*BMC Neurology* 2026): a decline in P90 walking speed of 0.0164 m/s/year, with no sample-size advantage over clinical comparators.

---

## Part 3. Variables

**Population.** Participants in the CVS_D analysis set. PD is primary; MS, COPD and PFF are secondary replications. PFF follow-up ended early by design, so all available visits are used.

**Valid week.** A participant-visit week is valid if n_days_w ≥ 3, the dataset's own count of valid DMO days. Day-level statistics are computed only on valid days.

**DMOs** (per participant-visit week, from walking-bout data). Bout-duration thresholds follow Mobilise-D conventions.

| Code | Definition | Role |
|---|---|---|
| D1 | P90 of WB walking speed, WBs > 30 s | **Primary** (as in Guo 2026) |
| D2 | Median walking speed, WBs > 10 s | Secondary |
| D3 | Median stride length, WBs > 10 s | Secondary |
| D4 | Median cadence, WBs > 10 s | Secondary |
| D5 | Median stride duration, WBs > 10 s | Secondary |
| D6 | Mean number of WBs per valid day (all WBs) | Secondary |
| D7 | Mean total walking duration per valid day | Secondary |
| D8 | P90 of WB duration | Secondary |
| D9 | P90 of cadence, WBs > 30 s | Secondary |
| D10 | P90 of stride length, WBs > 30 s | Secondary |

**Clinical comparators.**
- MDS-UPDRS Part III total (PD only; dataset-derived total mdsscore3)
- 6-minute walk distance (all cohorts)
- SPPB total (all cohorts)

**Time.** Years since T1, computed from visit dates.

**Within-week sampling variance (σ²_samp).**
- For each participant-visit, the weekly statistic is recomputed on 1,000 bootstrap resamples of valid days (days drawn with replacement, keeping all WBs of a drawn day).
- σ²_samp is the mean of these bootstrap variances across participant-visits.

---

## Part 4. Analyses

**Variance model (H6, H8), per DMO and cohort.**
- Linear mixed model: y_it = β0 + β1·t + u0i + u1i·t + e_it, with an unstructured random-effects covariance, fitted by REML.
- σ²_res = Var(e).
- σ²_state = max(σ²_res − σ²_samp, 0).
- Uncertainty from a participant-level bootstrap (1,000 resamples).

**H6 decision rules.**
- H6a is supported if the bootstrap 95% lower bound of σ²_state/σ²_res is ≥ 0.40 and the point estimate is ≥ 0.50.
- H6b is supported if the 95% CI of SD_state − SD(u1) lies above 0.

**Reliability (H7).**
- R_w = σ²_bp / (σ²_bp + σ²_samp), where σ²_bp is the between-participant variance at T1.
- R_L = Var(u0) / (Var(u0) + σ²_res), from the detrended mixed model.
- H7a: one-sided sign test on (R_w − R_L) across D1–D10.
- H7b: Kendall τ(R_w, R_L) across D1–D10. The noise ceiling is obtained by parametric bootstrap, as in the parent H1. The decision rule is identical to the parent H1: supported if τ ≤ 0.50 and τ is below the 5th percentile of the ceiling.

**Design (H8).** Treatment effect = 30% slowing of the cohort mean annual change β1. Two-sided α = 0.05, power 0.80. Required n per arm, computed analytically from the fitted variance components:
- (i) Two-visit design: Var(y_T5 − y_T1) = Var(u1)·T² + 2σ²_res, with T = 2 years.
- (ii) Five-visit slope design: variance of the per-participant OLS slope = Var(u1) + σ²_res / Σ(t − t̄)², with visits at 0, 0.5, 1, 1.5 and 2 years.
- (iii) Design (ii) with σ²_samp halved: σ²_res is replaced by σ²_state + σ²_samp/2.
- H8a: reduction from (i) to (ii) ≥ 40%; H8b: reduction from (ii) to (iii) < 10%. Both are judged on point estimates and reported with bootstrap CIs.
- The same designs are reported for MDS-UPDRS-III, 6MWD and SPPB.

**Outliers.** No participant-level outlier removal; DMO-level plausibility follows the Mobilise-D pipeline's own thresholds. Rank-based sensitivity analyses are reported if model residuals are heavy-tailed.

**Non-convergence.** If the random-slope model does not converge, the random-effects covariance is simplified to diagonal. If it still does not converge, a random-intercept model is used and the participant-level OLS slope variance is estimated separately. The step taken is reported.

**Missing data.** Mixed models use all available visits under a missing-at-random assumption. A sensitivity analysis restricts to completers (all five visits).

**Robustness.**
- Valid-week threshold of n_days_w ≥ 4
- Primary DMO using WBs > 10 s
- Adjustment for season of visit (month as a cyclic covariate)
- Excluding visits with protocol deviations (proto_dev)
- Completers only (all five visits)

**Multiplicity.** H6a, H6b, H7a, H7b, H8a and H8b concern the primary DMO in PD and are reported individually with their decision rules. The secondary cohorts and DMOs are replications, reported as estimates with CIs.

**Exploratory.**
- Association of visit-level residuals with season, falls reported between visits, and medication changes
- Comparison with the WearGait-PD laboratory decomposition

---

## Part 5. Power and precision

- With about 500 PD participants and up to five visits, variance components are estimated precisely; the expected 95% CI half-width of the state share is < 0.10 (to be reported).
- H7 rests on only 10 DMOs, so its rank analysis has low resolution. The noise-ceiling method makes this explicit.

## Part 6. Timeline

Registration → download of the Clinical, Walking Bout, Aggregated and Main datasets → confirmatory analyses with code frozen in the parent repository (git tag `cvs-analysis-freeze`) before the first model is fitted on real data → report.
