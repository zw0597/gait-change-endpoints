"""G0-1b (pre-registered, osf.io/2vqfd): interval, UPDRS date offset, medication-time completeness.
Reads ONLY metadata columns; UPDRS item values are counted for completeness, never summarised."""
import sys, re
import numpy as np, pandas as pd
path = sys.argv[1]
raw = pd.read_csv(path, header=None, encoding_errors="replace", dtype=str)
hdr = raw.iloc[1].fillna("").str.strip().tolist()
d = raw.iloc[2:].copy(); d.columns = hdr; d = d[d["Subject ID"].notna()]
d["pid"] = d["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]
d["sess"] = d["Subject ID"].str.extract(r"s(\d+)$")[0].astype(float)
num = lambda s: pd.to_numeric(s.str.extract(r"(-?\d+\.?\d*)")[0], errors="coerce")
d["interval"] = num(d["Days since previous session"].astype(str))
d["updrs_off"] = num(d["Days since Part III Clinical Evaluation"].astype(str))
print("rows", len(d), "participants", d.pid.nunique(), "sessions per pid", d.groupby("pid").size().value_counts().to_dict())
s2 = d[d.sess >= 2]
print("\n[interval s1->s2, days] n=%d" % s2.interval.notna().sum())
print(s2.interval.describe(percentiles=[.1,.25,.5,.75,.9]).round(1).to_string())
print("  > 730 days:", int((s2.interval > 730).sum()))
print("\n[UPDRS Part III offset from session, days] (all sessions) n=%d" % d.updrs_off.notna().sum())
print(d.updrs_off.describe(percentiles=[.25,.5,.75,.9]).round(1).to_string())
within30 = d.updrs_off.abs() <= 30
print("  sessions within ±30 d:", int(within30.sum()), "/", len(d), "; same day (0):", int((d.updrs_off == 0).sum()))
ok = d.assign(w=within30).groupby("pid").w.agg(lambda x: x.all() and len(x) >= 2)
print("  participants with BOTH sessions within ±30 d:", int(ok.sum()), "(rule: primary subset if >=25)")
print("\n[medication timing completeness]")
for c in ["Time of last medication dose", "Time of research session"]:
    v = d[c].fillna("").str.strip()
    print(f"  {c}: non-empty {int((v!='').sum())}/{len(d)}; unparseable/NA-like {int(v.str.contains(r'(?i)n/?a|unknown|^$').sum())}")
p3 = [c for c in d.columns if re.match(r"MDSUPDRS_3-", str(c))]
if not p3:  # item codes live in header row -> map by row-1 labels
    p3 = [c for c in d.columns if str(c).startswith("MDSUPDRS_3")]
comp = d[p3].notna().all(axis=1) if p3 else pd.Series(False, index=d.index)
print(f"\n[Part III item completeness] items={len(p3)}; sessions with all items present: {int(comp.sum())}/{len(d)}")
print("DBS yes:", int(d["DBS?"].fillna("").str.contains(r"(?i)^y").sum()), "| assistive device yes:", int(d["Assistive Device used during testing?"].fillna("").str.contains(r"(?i)^y").sum()))
print("site counts (sessions):", d.pid.str.extract(r"^([A-Z]+)")[0].value_counts().to_dict())
