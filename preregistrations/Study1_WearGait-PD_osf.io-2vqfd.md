# Pre-registration (secondary data analysis)

**Template:** OSF "Preregistration for secondary data analysis" (van den Akker et al., 2021, *Meta-Psychology*). Question numbers follow that template.
**Version:** v1, 2026-12-05. This file mirrors the OSF draft (osf.io/registries/drafts/6b13803b8fa73c6220ec5a10); where the OSF form asked additional questions, the answers are given here under the same headings.

---

## Part 1. Study information

**Q1 Working title.**
Error persistence, not cross-sectional agreement, determines whether wearable gait metrics work as change endpoints: a pre-registered analysis of a longitudinal, reference-instrumented Parkinson's disease cohort.

**Q2 Authors.** Wei Zeng, School of Physics and Mechanical and Electrical Engineering, Longyan University, Longyan 364012, Fujian, China (zengwei@lyun.edu.cn).

**Q3 Research questions.**
- **RQ1.** Do wearable gait metrics rank the same way when ranked by cross-sectional agreement with an instrumented reference as when ranked by agreement in *within-person change* over ≥6 months?
- **RQ2.** Is the persistence of measurement error across sessions (ρ_e) heterogeneous across metrics and sensor configurations? Can it be predicted from information available in a single-visit validation study?
- **RQ3.** How much does replacing the instrumented reference with a wearable configuration inflate the sample size of a longitudinal trial? Is the bottleneck for digital endpoints in slowly progressing PD measurement error or biology?
- **RQ4.** Which sources contribute to change-relevant error: passes, speed-dependent algorithm error, or session (re-donning or day) error? How much can each lever (more passes, bilateral averaging, a different algorithm) reduce it?
- **RQ5 (conditional).** In a rapid-recovery setting (subacute stroke rehabilitation), does the theory predict a sample-size advantage for wearable endpoints over the clinical scale, and is that advantage observed?

**Theory.** For unit u (a metric × sensor configuration × algorithm), let the wearable value for participant i at session s be

  W_is = R_is + b_i + e_is,

where R is the instrumented reference (walkway), b_i is a participant-specific error that persists across sessions, and e_is is a session-specific error. Then

- cross-sectional error variance = σ²_b + σ²_e
- change error variance = Var[(W_i2 − W_i1) − (R_i2 − R_i1)] = 2σ²_e = 2(σ²_b + σ²_e)(1 − ρ_e), where ρ_e = σ²_b / (σ²_b + σ²_e)

Cross-sectional agreement metrics (ICC, Bland–Altman limits) therefore penalise persistent error, which cancels in change scores. They are also insensitive to how total error divides into persistent and session-specific parts. Ranking metrics by cross-sectional agreement is expected to be a poor guide to change validity whenever ρ_e varies across units. The quantities are identifiable here because every session has a synchronised walkway reference (IMU–walkway synchronisation within 0.02 s).

**Q4 Hypotheses.** Each hypothesis has one primary test and pre-stated decision rules (Part 5).

- **H1 (rank discordance).** Across the primary units (Part 3), the Kendall τ_b between the ranking by cross-sectional agreement (ICC(A,1), V1 PD participants) and the ranking by standardised change error (SCE, V2) is (a) ≤ 0.50 and (b) significantly below the *noise ceiling*. The noise ceiling is the τ expected if the true rankings were identical, given our estimation error. Simulation shows that with n = 46 the noise ceiling is about 0.82, so a fixed threshold alone would be misleading.
- **H2 (heterogeneity and single-visit predictability of ρ_e).**
  - (a) The between-unit SD of Fisher-z-transformed ρ_e, estimated in a random-effects model, is > 0.15.
  - (b) Within-session error persistence, ρ_within (the correlation between SelfPace and HurriedPace errors within one donning, estimable from any single-visit study), predicts across-session ρ_e: Spearman's r_s ≥ 0.50 across units.
  - (c) Pre-specified direction: ρ_e < ρ_within in the majority of units, because re-donning adds session error.
- **H3 (sample-size inflation).**
  - (a) For the Mobilise-D-standard configuration (lower-back IMU, mobgap pipeline), the sample-size inflation factor SSIF = Var(ΔW)/Var(ΔR) is > 1 for gait speed and stride length.
  - (b) Choosing, for each metric, the configuration with the best predicted change precision from single-visit information, 2·σ²_total·(1 − ρ_within), yields a lower SSIF than choosing by ICC. Prediction: mean log-SSIF is reduced by ≥ 50% of the gap between ICC-based choice and the reference (log-SSIF = 0).
  - (c) Estimation only, no directional hypothesis: the ratio of required sample sizes, walkway gait speed vs MDS-UPDRS-III, for a trial targeting 30% slowing of progression.
- **H4 (error decomposition).** For spatial metrics (stride length, gait speed) from the lower-back configuration, the session component accounts for ≥ 50% of change-relevant error variance (σ²_session + σ²_task + σ²_pass/k, with k = observed passes).
- **H5 (conditional on author data; see Part 2).** In REHAB, the standardised response mean of pre-specified wearable kinematic features is ≥ that of ΔFMA-UE. This is the opposite of the prediction for slowly progressing PD (H3c).

---

## Part 2. Data description

**Q5 Datasets.**
1. **WearGait-PD V1 (cross-sectional).** Synapse syn52540892, folder syn55052683. 100 people with PD and 85 controls. 13 Xsens MTw IMUs (forehead, sternum, L4/L5, bilateral wrist, thigh, shank, ankle and foot dorsum), Moticon OpenGo insoles, ProtoKinetics Zeno walkway (16 ft) and synchronised video annotation. Tasks: SelfPace, HurriedPace (4 passes each, turns off the mat), _mat variants, SelfPace_matTURN, TUG, TandemGait, Balance, and FreeWalk in a subset. Descriptor: Anderson et al., *Sci Data* 13, 440 (2026).
2. **WearGait-PD V2 (longitudinal).** Folder syn74686228; FDA RST26IP02.01. 47 PD participants, 46 with two sessions at least 6 months apart (93 sessions; prefixes NLS = Johns Hopkins, WPD = Seattle VA). Same protocol and processing as V1. Session 1 is identical to the participant's V1 session.
3. **REHAB (conditional).** ScienceDB doi:10.57760/sciencedb.37018; descriptor *Sci Data* 13:1136. 120 subacute stroke patients in a two-centre RCT (ChiCTR2200061310); 222 assessments × 27 FMA-UE items scored 0/1/2; IMU and glove streams. The public release has **no subject, visit or allocation identifiers**, so paired analysis is impossible without author data.

**Q6 Access.** WearGait-PD: free Synapse account, CC BY 4.0, no data-use agreement (Synapse reports no access requirements). REHAB: CC BY 4.0, public download. Subject, visit and allocation identifiers are not public and will be requested from the corresponding authors after this registration.

**Q7 Identifiers.** WearGait-PD: Synapse syn52540892 (DOI 10.7303/syn52540892; V1 folder syn55052683; V2 folder syn74686228; FDA RST26IP02.01); within the data, participant ID + session suffix sN. REHAB: doi:10.57760/sciencedb.37018 (descriptor doi:10.1038/s41597-026-07802-2); within the data, sample index only.

**Q8 Access dates.** REHAB downloaded 2026-12-05 (MD5 verified). WearGait-PD: no data files will be downloaded until this registration is time-stamped; the access date will be reported in the manuscript.

**Q9 Data collection.** As described in the descriptors. The MDS-UPDRS was collected on the session day when possible; otherwise the most recent evaluation was used, with its date recorded. Medication state was not controlled; the time of the last dose is recorded. Possible biases: the V2 subset includes only participants who returned for follow-up, and controls are on average older than the PD group; neither affects the within-person PD analyses that carry the confirmatory hypotheses.

**Q10 Codebooks.** Synapse wiki pages 623753 (Data description), 623756 (QA/QC), 623757 (synchronisation and alignment), 623758 (video annotation) and 630606 (FAQs, including the V1/V2 session structure); REHAB data descriptor (Methods and Data Records).

---

## Part 3. Variables

**Q11 Manipulated variables.** None. The induced speed change between SelfPace and HurriedPace is used as a within-session, same-donning contrast.

**Q12 Measured variables.**

*Reference (R).* Stride-level parameters computed from raw walkway sensor activations with a pre-specified algorithm:
- initial contact = first activation time of a footfall
- toe-off = last activation time
- stride length = distance between successive ipsilateral heel centroids, projected on the line of progression
- double support from bilateral contact overlap

This algorithm is validated against PKMAS-exported V1 metrics (syn64589874) at gate G1.

*Wearable configurations.* Only published open-source algorithms are used, with default parameters and no tuning to these data.

| Code | Sensor(s) | Algorithm | Metrics |
|---|---|---|---|
| LB | L4/L5 IMU | mobgap 1.2.0, `MobilisedPipelineImpaired` blocks (ICD, laterality, cadence, SlZijlstra stride length, walking speed). Gait sequences are given by annotated passes; mobgap's GSD is not used. | stride length, gait speed, cadence, stride-time CV |
| FT | bilateral foot-dorsum IMUs | gaitmap 2.5.2 + gaitmap_mad 2.5.2: `BarthDtw` segmentation, `RamppEventDetection`, `RtsKalman` trajectory, Spatial/TemporalParameterCalculation; bilateral mean | stride length, gait speed, cadence, stance time, swing time, double support %, stride-time CV, stride-length CV |
| IN | Moticon insoles | total-force threshold events (contact when force > 5% of the participant's task-maximum total force, minimum 40 ms) | cadence, stance time, swing time, double support %, stride-time CV |

*Primary units:* the 17 metric × configuration pairs above, task = SelfPace.
*Secondary units:* the same pairs for HurriedPace; mobgap ICD alternatives (IcdIonescu, IcdHKLeeImproved); single-foot FT.
*Exploratory body map:* temporal metrics from every lower-limb and trunk IMU with one pre-specified generic event detector. Wrist sensors are excluded.

*Stride matching.* Wearable strides are matched to walkway strides by initial-contact time (tolerance ±0.15 s, one-to-one, Hungarian assignment). Primary analyses use matched strides only, so W and R describe the same strides. A secondary analysis uses all wearable strides within the annotated pass.

*Aggregation.* Participant × session × task means over matched strides; CVs over matched strides. Pass-level means (≥ 2 strides) are used for H4.

*Derived quantities* (per unit; d = W − R; Δ = session 2 − session 1):
- ICC(A,1) of W vs R in V1 PD participants.
- SCE = SD(Δd) / SD(R at session 1), computed in V2.
- ρ_e = corr(d_1, d_2), in V2.
- ρ_within = corr(d_SP, d_HP) within session 1, in V1 PD participants.
- SSIF = Var(ΔW) / Var(ΔR).
- SRM = mean(Δ) / SD(Δ). Changes are annualised by the inter-session interval; non-annualised values are a sensitivity analysis.

*Clinical.* MDS-UPDRS-III with date; time since last levodopa dose; DBS status; mH&Y; age, sex, height; assistive-device use; FoG annotations. Categorical covariates (site, sex, DBS, assistive device) are dummy-coded.

**Q13 Inclusion and exclusion.**
- A participant × session × task is included if the walkway and the relevant wearable stream are both present and pass dataset QC flags, and if there are ≥ 4 matched strides.
- Analyses are complete-case per unit, with n reported per unit. No imputation, because error statistics require both W and R.
- Sensitivity analyses exclude, in turn: assistive-device users, DBS participants, and trials with annotated FoG.
- The single V2 participant with one session contributes to V1 analyses only.

**Unit of analysis.** Participant × session × task means (H1–H3, H5); passes nested in tasks, sessions and participants (H4). Units for ranking analyses are metric × configuration pairs (17 primary). Expected sample: V1 n ≈ 100 PD (85 controls for exploratory analyses); V2 n ≈ 46 pairs, minus any participant × task without both streams. Missingness of sensor streams or walkway data per task will be tabulated by site and session before confirmatory analyses.

**Statistical outliers.** No participant-level outlier removal. At stride level, strides with stride time < 0.4 s or > 3.0 s, or stride length < 0.1 m or > 2.5 m, are treated as event-detection failures and excluded, applied identically to W and R.

**Sampling weights.** None available or used.

---

## Part 4. Knowledge of data

**Q14 Prior work with these data.** The author has not previously published or disseminated any analysis of these datasets. Published uses of WearGait-PD V1 include lower-back/foot IMU spatiotemporal estimation (PubMed 42762698) and the GaitFM foundation model (arXiv 2611.01684). We know of no publication that uses V2 (released 2026-08-31).

**Q15 Prior knowledge (full disclosure).**
- *WearGait-PD:* the author has seen only the public Synapse wiki text, folder and file names (which reveal participant IDs, session counts and tasks), and the published descriptor. No data values, clinical tables or derived metrics have been accessed.
- *REHAB:* the author downloaded the public release and inspected file structure, signal lengths, the label matrix distribution (mean total of 22.35 over 27 items; 11 all-zero rows), and whether sample order encodes pairing (it does not). No sensor features were computed and no feature–label analysis was run. The author also read the public GitHub notebooks, which use random train/test splits.
- The author is aware of the published finding that Mobilise-D digital mobility outcomes in PD were responsive but showed no sample-size advantage (Guo et al., *BMC Neurology*, 2026), which motivates H3.

**Q16 Safeguards.**
1. Data are downloaded in stages: clinical tables first, then V1 waveforms, then V2.
2. The processing pipeline (stride matching, reference algorithm, wearable algorithm settings, QC) is developed on V1 only and frozen with a tagged commit (`pipeline-freeze`) before any V2 session-2 waveform file is downloaded.
3. For REHAB, the wearable feature list and code are frozen and tagged before any author-provided identifiers are opened.

---

## Part 5. Analyses

**Q17 Statistical models.**
- *H1.* Kendall τ_b between ICC(A,1) ranks and SCE ranks across the 17 primary units.
  - Uncertainty: participant-level bootstrap with 5,000 resamples. V1 and V2 are resampled jointly, keeping the 46 overlapping participants linked.
  - Noise ceiling: a parametric bootstrap that draws unit-level ICC and SCE from their bootstrap sampling distributions under a common true ranking, using the observed point estimates as truth for both. This gives the null distribution of τ under identical rankings.
- *H2a.* Random-effects meta-analysis (REML) of Fisher-z ρ_e across units; the estimate of interest is the between-unit SD (τ). The sampling covariance between units sharing participants is handled with a multivariate model whose covariances are estimated by bootstrap.
- *H2b.* Spearman's r_s between ρ_within and ρ_e across units, with bootstrap CI.
- *H2c.* Sign test on (ρ_e − ρ_within) across units.
- *Site replication (secondary).* Spearman's correlation of unit ρ_e between Johns Hopkins (NLS, n≈25) and Seattle (WPD, n≈21).
- *H3a.* One-sided Pitman–Morgan test of Var(ΔW) = Var(ΔR) for LB gait speed and LB stride length (two primary tests, Holm-corrected), with bootstrap CI for SSIF.
- *H3b.* For each metric with ≥ 2 configurations, select (i) the configuration with the highest ICC and (ii) the one with the lowest predicted change error 2·Var(d)·(1 − ρ_within). Both selections use V1 information only. Compare mean log-SSIF of the two selections in V2 by paired bootstrap.
- *H3c.* Per-arm sample size n = 2(z_0.975 + z_0.80)² / (0.30 · SRM)² for walkway gait speed, walkway stride length, LB and FT configurations, and MDS-UPDRS-III. Ratios are reported with bootstrap CIs.
  - Primary clinical subset: both UPDRS dates within ±30 days of the session. If fewer than 25 participants qualify, all participants are used with date offset as a covariate, and this is flagged.
- *H4.* For each unit, a linear mixed model on pass-level d: fixed effects intercept and speed deviation; random intercepts for participant, participant × session, and participant × session × task; residual = pass.
  - Change-relevant error = σ²_session + σ²_task + σ²_pass/k.
  - Projected SSIF curves are reported for k = 1–4 passes (observed) and k > 4 (extrapolated, labelled), bilateral vs unilateral FT, and mobgap ICD variants.
- *H5 (conditional).* Pre-specified features per FMA-UE item: movement duration, peak angular speed and SPARC smoothness of the most distal IMU. Their SRM between admission and discharge is compared with the SRM of ΔFMA-UE by paired bootstrap. If allocation is available, between-arm standardised effects and implied sample sizes are also compared. Channel semantics will be confirmed with the authors, and the feature definitions will be frozen in an amendment before identifiers are opened.

**Q18 Effect sizes.** τ_b, ρ_e, ρ_within, r_s, SSIF, SRM, required n per arm and variance-component shares, all with 95% bootstrap CIs.

**Q19 Inference criteria.**
- H1 is *supported* if τ ≤ 0.50 and τ is below the 5th percentile of the noise-ceiling distribution. It is *refuted* (cross-sectional screening adequate) if the bootstrap 95% CI for τ overlaps the central 90% of the noise-ceiling distribution and its lower bound is > 0.50. Otherwise it is *inconclusive*.
- H2a is supported if the lower 95% bound of τ > 0. Its magnitude claim requires the point estimate > 0.15. H2b is supported if r_s ≥ 0.50 and its 95% CI excludes 0. H2c uses a one-sided sign test at α = 0.05.
- H3a: one-sided α = 0.05 after Holm correction. H3b is supported if the paired-bootstrap 95% CI for the log-SSIF reduction excludes 0 and the point estimate is ≥ 50% of the gap. H3c is estimation only. The pre-stated interpretation is "measurement bottleneck" if the 95% CI for n_walkway/n_UPDRS lies below 1, "biology bottleneck" if it includes or exceeds 1.
- H4 is supported if the session share has a posterior or bootstrap median ≥ 0.50 and a lower 95% bound ≥ 0.30.
- Secondary unit-level tests are controlled with Benjamini–Hochberg FDR at 0.05. Exploratory results are labelled as such and carry no confirmatory claims.

**Q20 Assumption violations.** Variance ratios and correlations are bootstrapped, which is robust to non-normality. Mixed models are refit on rank-based inverse-normal-transformed d if residual diagnostics fail (Shapiro–Wilk p < 0.001 and visible skew). Both results are reported. If a mixed model does not converge, the participant × session × task random effect is dropped first, then the model is refit with a Bayesian equivalent (weakly informative half-normal priors on SDs); the step taken is reported.

**Q21 Robustness checks.**
- stride-matching tolerance ±0.10 s and ±0.25 s
- insole threshold 3% and 10%
- all-strides vs matched-strides aggregation
- non-annualised change
- the exclusions listed in Part 3 (assistive-device users, DBS participants, annotated FoG trials)
- excluding participants with inter-session interval > 24 months
- site as a fixed effect
- leave-one-site-out ρ_e

**Q22 Exploratory analyses.**
- 13-location body maps of ICC vs ρ_e ("where to wear for diagnosis vs for change")
- PD vs control cross-sectional ranking (age-adjusted AUC) as an alternative "field practice" criterion
- associations of ρ_e with height, mH&Y and assistive-device use
- FreeWalk tasks

---

## Part 6. Statistical power and precision

Fixed sample: V1 n = 100 PD (85 controls); V2 n = 46 pairs. Calculations are in `06_代码/precision_power.py` (to be released with the analysis code).

- **ρ_e precision.** 95% CI at ρ_e = 0.5 is [0.25, 0.69]; at 0.8, [0.66, 0.88]. Individual units are therefore imprecise. H2a pools across units for this reason.
- **H3a power (one-sided Pitman–Morgan, α = 0.05).** 80% power for SSIF ≥ 1.94, 1.73 or 1.40 when corr(ΔW, ΔR) = 0.5, 0.7 or 0.9. Smaller inflations will be reported as estimates.
- **SRM precision.** ±0.29–0.31 (95%). H3c is therefore estimation only.
- **H1.** With 17 units, the SE of τ under independence is about 0.18. Estimation noise alone lowers τ from 1 to about 0.82 (5th percentile 0.74), which motivates the noise-ceiling criterion.

These limits are acknowledged in advance. The study is designed around within-person, reference-anchored contrasts, which are more efficient than between-person comparisons.

---

## Part 7. Other

**Gates (pre-specified; results reported whatever the outcome).**
- **G0-1b** (after the clinical tables are downloaded): inter-session interval distribution, proportion of UPDRS assessments within ±30 days, completeness of medication timing. These determine only the H3c subset rule above.
- **G1** (V1): the reference algorithm reproduces PKMAS stride length and stride time with ICC(A,1) ≥ 0.95. Each wearable configuration matches ≥ 90% of walkway strides on median.
  - If a configuration fails, it is reported and dropped from the primary units, which are renumbered.
  - If the reference algorithm fails, PKMAS-equivalent processing is reproduced from the dataset's published code (Synapse "Code" folder, syn62008886) before any V2 access.
- **REHAB.** H5 is executed only if subject codes and visit labels are received within 6 months of registration. Otherwise REHAB is reported only as a data-availability limitation.

**Timeline.** Registration → clinical tables (G0-1b) → V1 waveforms → pipeline development and G1 → `pipeline-freeze` tag → V2 waveforms → confirmatory analyses → manuscript.

**Deviations.** Any deviation will be listed in a transparent-changes table in the manuscript, with its reason and timing relative to data access.

**Code and data sharing.** Analysis code will be released (anonymised repository during review). Derived per-unit statistics will be shared. Raw data remain at their original repositories under CC BY 4.0.

**Competing interests.** None declared. Funding sources, if any, will be declared in the manuscript.
