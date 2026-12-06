"""Participant characteristics for both studies (descriptive; for Table 1 of the manuscript).
Usage: characteristics.py <project_dir> <data_dir>   -> 08_结果/受试者特征/characteristics.json"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

P, D = Path(sys.argv[1]), Path(sys.argv[2])
CL = P / "04_数据/WearGait-PD/clinical"


def wg_table(f):
    raw = pd.read_csv(CL / f, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    d = d[d["Subject ID"].notna()].copy()
    d["pid"] = d["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]
    d["session"] = d["Subject ID"].str.extract(r"s(\d+)$")[0].fillna("1").astype(int)
    num = lambda s: pd.to_numeric(s.astype(str).str.extract(r"(-?\d+\.?\d*)")[0], errors="coerce")
    items = [c for c in d.columns if str(c).startswith("MDSUPDRS_3")]
    v = d[items].apply(pd.to_numeric, errors="coerce"); d["updrs3"] = v.sum(axis=1).where(v.notna().all(axis=1))
    hy = [c for c in d.columns if "hoehn" in str(c).lower() or str(c).strip().lower() in ("h&y", "hy", "h & y")]
    d["hy"] = num(d[hy[0]]) if hy else np.nan
    d["age"] = num(d["Age (years)"]); d["dur"] = num(d["Years since PD diagnosis"])
    d["male"] = d["Sex"].str.strip().str.lower().eq("male")
    return d


def summ(x):
    x = pd.Series(x, dtype=float).dropna()
    return dict(n=int(len(x)), mean=float(x.mean()), sd=float(x.std(ddof=1)), median=float(x.median()),
                q1=float(x.quantile(.25)), q3=float(x.quantile(.75)))


out = {}
A1 = pd.read_csv(D / "derived/confirmatory_v1/agg_v1.csv"); A2 = pd.read_csv(D / "derived/confirmatory_v1/agg_v2.csv")
sys.path.insert(0, str(Path(__file__).parent)); import analysis_confirmatory as ac   # noqa: E402
U = ac.unit_arrays(A1, A2)
ids1 = sorted(set().union(*[set(u["x1"].dropna().index) for u in U.values()]))
ids2 = sorted(set().union(*[set(u["change"].dropna().index) for u in U.values()]))
out["study1_n_per_unit"] = {f"{k[0]}_{k[1]}": [int(len(u["x1"].dropna())), int(len(u["change"].dropna()))] for k, u in U.items()}
c1 = wg_table("PD - Demographic+Clinical - datasetV1.csv"); c2 = wg_table("PD - Demographic+Clinical - datasetV2 (Longitudinal) - TEMP.csv")
ref1 = A1[(A1.task == "SelfPace")].groupby("pid").R_gait_speed.mean()
for lab, ids, c in (("study1_crosssectional", ids1, c1), ("study1_change", ids2, c2[c2.session == 1])):
    s = c[c.pid.isin(ids)].drop_duplicates("pid")
    out[lab] = dict(n=len(ids), n_clinical=int(len(s)), male=int(s.male.sum()), age=summ(s.age), years_since_dx=summ(s.dur),
                    updrs3=summ(s.updrs3), hy=summ(s.hy), walkway_speed=summ(ref1.reindex(ids)))
iv = c2[c2.session == 2].set_index("pid")["Days since previous session"]
out["study1_change"]["interval_days"] = summ(pd.to_numeric(iv.reindex(ids2), errors="coerce"))

PV = pd.read_csv(D / "derived/cvs/pv_primary.csv.gz")
base = D / "MobiliseD_CVS/raw/x/main/Main datasets for analysis/CSV files"
for co in ("PD", "MS", "COPD", "PFF"):
    pv = PV[PV.cohort == co]; ids = pv.pid.unique()
    use = ["participantid", "visit.number", "age", "gender", "disease_duration", "mdsscore3", "edssscore", "perc_predicted_fev1"]
    M = pd.read_csv(base / f"{co}_dataset.csv", low_memory=False)
    M = M[[c for c in use if c in M.columns]]
    M = M[M["visit.number"].astype(str).str[1] == "1"].drop_duplicates("participantid").set_index("participantid").reindex(ids)
    g = M["gender"].astype(str).str.lower()
    v1 = pv[pv.visit == 1]
    out[f"study2_{co}"] = dict(n=int(len(ids)), weeks=int(len(pv)), visits_per_participant=summ(pv.groupby("pid").size()),
                               male=int(g.str.startswith(("m", "1")).sum()), gender_values=sorted(g.unique().tolist())[:6],
                               age=summ(M["age"]), disease_duration_years=summ(M.get("disease_duration") / 365.25) if co == "PD" else None,
                               updrs3=summ(M.get("mdsscore3")) if co == "PD" else None,
                               
                               fev1pp=summ(M.get("perc_predicted_fev1")) if co == "COPD" else None,
                               p90_speed_v1=summ(v1.D1), valid_days_per_week=summ(pv.n_days_w),
                               followup_years=summ(pv.groupby("pid").t.max()))
(P / "08_结果/受试者特征/characteristics.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps(out, indent=0, default=float)[:3500])
