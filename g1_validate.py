"""Gate G1 (pre-registered, osf.io/2vqfd, Part 7), V1 PD only.

(1) Reference algorithm vs PKMAS export: ICC(A,1) >= 0.95 for stride length and stride time
    (participant × task means, SelfPace and HurriedPace).
(2) Each wearable configuration matches >= 90% of walkway strides on median.
Also writes matched stride tables (per file) for later analyses.

Usage: g1_validate.py <csv_dir> <pkmas_csv> <clinical_v1_pd_csv> <out_dir> [n_jobs]
"""
import sys, os, json, traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import walkway_ref as wr          # noqa: E402
import wearable_pipelines as wp   # noqa: E402
import stats89 as st              # noqa: E402


def heights(clin_csv):
    raw = pd.read_csv(clin_csv, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    h = pd.to_numeric(d["Height (in)"].str.extract(r"(\d+\.?\d*)")[0], errors="coerce") * 0.0254
    return dict(zip(d["Subject ID"].str.strip(), h))


def process(args):
    path, height, out_dir = args
    pid, task = Path(path).stem.split("_", 1)
    res = dict(pid=pid, task=task)
    try:
        df = pd.read_csv(path, low_memory=False)
        ref = wr.strides(df); stp = wr.steps(df)
        res["fog_in_trial"] = bool((df["ClinicalEvent"].astype(str) == "FoG").any())
        res["fog_strides"] = int(ref["fog"].sum()) if "fog" in ref else 0
        if len(ref) == 0:
            res["error"] = "no reference strides"; return res
        res.update({f"R_{k}": v for k, v in wr.summarise(ref, stp).items()})
        for cfg, fn in (("LB", lambda: wp.lb_strides(df, height if np.isfinite(height) else 1.70)),
                        ("FT", lambda: wp.ft_strides(df)),
                        ("IN", lambda: wp.in_strides(df))):
            try:
                w = fn()
                w = w.dropna(subset=["stride_time"]) if "stride_time" in w else w
                m = wp.match_strides(ref, w)
                res[f"{cfg}_n_wear"] = len(w); res[f"{cfg}_n_matched"] = len(m)
                res[f"{cfg}_match_rate"] = len(m) / len(ref)
                if len(m):
                    res[f"{cfg}_ic_bias_ms"] = 1000 * (m.W_ic - m.R_ic).mean()
                    m.insert(0, "config", cfg); m.insert(0, "task", task); m.insert(0, "pid", pid)
                    m.to_csv(Path(out_dir) / "matched" / f"{pid}_{task}_{cfg}.csv", index=False)
            except Exception as ex:
                res[f"{cfg}_error"] = repr(ex)[:200]
    except Exception:
        res["error"] = traceback.format_exc()[-300:]
    return res


def pkmas_table(path):
    d = pd.read_csv(path, header=[0, 1], encoding_errors="replace")
    def col(name, stat="Mean"):
        c = [k for k in d.columns if k[0].startswith(name) and k[1] == stat]
        return pd.to_numeric(d[c[0]], errors="coerce") if c else np.nan
    t = pd.DataFrame({"task": d.iloc[:, 0].astype(str).str.strip(), "pid": d.iloc[:, 1].astype(str).str.strip(),
                      "P_stride_length": col("Stride Length (cm.)") / 100,
                      "P_stride_time": col("Stride Time (sec.)"),
                      "P_step_length": col("Step Length (cm.)") / 100,
                      "P_n_strides": col("Stride Length (cm.)", "#Samples")})
    return t.dropna(subset=["pid"])


def main():
    csv_dir, pk, clin, out_dir = sys.argv[1:5]; n_jobs = int(sys.argv[5]) if len(sys.argv) > 5 else 6
    out = Path(out_dir); (out / "matched").mkdir(parents=True, exist_ok=True)
    H = heights(clin)
    files = sorted(p for p in Path(csv_dir).glob("*.csv")
                   if p.stem.split("_", 1)[1] in ("SelfPace", "HurriedPace"))
    jobs = [(str(p), H.get(p.stem.split("_")[0], np.nan), str(out)) for p in files]
    if os.environ.get("G1_SUMMARY_ONLY"):
        R = pd.read_csv(out / "g1_per_file.csv")
    else:
        with ProcessPoolExecutor(n_jobs) as ex:
            rows = list(ex.map(process, jobs))
        R = pd.DataFrame(rows); R.to_csv(out / "g1_per_file.csv", index=False)
    P = pkmas_table(pk); M = R.merge(P, on=["pid", "task"], how="inner")
    report = {"n_files": len(R), "n_with_pkmas": len(M)}
    for v in ("stride_length", "stride_time"):
        ok = M[[f"R_{v}", f"P_{v}"]].dropna()
        report[f"ICC_{v}"] = float(st.icc_a1(ok[f"R_{v}"], ok[f"P_{v}"])); report[f"n_{v}"] = len(ok)
        report[f"bias_{v}"] = float((ok[f"R_{v}"] - ok[f"P_{v}"]).mean())
    for cfg in ("LB", "FT", "IN"):
        c = f"{cfg}_match_rate"
        if c in R:
            report[f"{cfg}_median_match"] = float(R[c].median())
            report[f"{cfg}_files_with_error"] = int(R.get(f"{cfg}_error", pd.Series(dtype=str)).notna().sum())
    # sensitivity: drop rows where the PKMAS export disagrees with the raw file on stride COUNT by >25%
    # (indicates the export row comes from a different trial, e.g. NLS165 SelfPace; dev log 2026-12-05)
    Mc = M[(M.R_n_strides - M.P_n_strides).abs() <= 0.25 * M.P_n_strides]
    for v in ("stride_length", "stride_time"):
        ok = Mc[[f"R_{v}", f"P_{v}"]].dropna()
        report[f"ICC_{v}_countconsistent"] = float(st.icc_a1(ok[f"R_{v}"], ok[f"P_{v}"]))
    report["n_countconsistent"] = len(Mc)
    report["count_inconsistent_rows"] = M.loc[~M.index.isin(Mc.index), ["pid", "task"]].astype(str).agg("_".join, axis=1).tolist()
    report["G1_reference_pass"] = bool(report["ICC_stride_length"] >= 0.95 and report["ICC_stride_time"] >= 0.95)
    for cfg in ("LB", "FT", "IN"):
        k = f"{cfg}_median_match"
        if k in report:
            report[f"G1_{cfg}_pass"] = bool(report[k] >= 0.90)
    json.dump(report, open(out / "g1_report.json", "w"), indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
