"""Run the FROZEN processing pipeline (tag pipeline-freeze) on a folder of WearGait-PD CSVs and
save, per file: reference strides, full wearable stride lists (LB/FT/IN) and matched tables.
Writes nothing that depends on outcomes; analysis is in analysis_confirmatory.py.

Usage: process_all.py <csv_dir> <clinical_csv> <out_dir> <dataset_label V1|V2> [n_jobs]
"""
import sys, traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import walkway_ref as wr          # noqa: E402
import wearable_pipelines as wp   # noqa: E402


def heights(clin_csv):
    raw = pd.read_csv(clin_csv, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    h = pd.to_numeric(d["Height (in)"].str.extract(r"(\d+\.?\d*)")[0], errors="coerce") * 0.0254
    return dict(zip(d["Subject ID"].astype(str).str.strip(), h))


def parse(stem):
    sid, task = stem.split("_", 1)
    pid = sid.split("s")[0] if "s" in sid[3:] else sid          # NLS005s1 -> NLS005
    sess = int(sid[len(pid) + 1:]) if sid != pid else 1
    return sid, pid, sess, task


def run(args):
    path, height, out = args
    sid, pid, sess, task = parse(Path(path).stem)
    key = f"{sid}_{task}"; log = dict(file=key, pid=pid, session=sess, task=task)
    try:
        df = pd.read_csv(path, low_memory=False)
        log["fog_in_trial"] = bool((df["ClinicalEvent"].astype(str) == "FoG").any())
        ref = wr.strides(df)
        ref.assign(pid=pid, session=sess, task=task).to_csv(Path(out) / "ref" / f"{key}.csv.gz", index=False)
        log["n_ref"] = len(ref)
        h = height if np.isfinite(height) else 1.70
        for cfg, fn in (("LB", lambda: wp.lb_strides(df, h)), ("FT", lambda: wp.ft_strides(df)),
                        ("IN", lambda: wp.in_strides(df))):
            try:
                w = fn()
                if "stride_time" in w:
                    w = w.dropna(subset=["stride_time"])
                w.assign(pid=pid, session=sess, task=task, config=cfg).to_csv(
                    Path(out) / "wear" / f"{key}_{cfg}.csv.gz", index=False)
                m = wp.match_strides(ref, w)
                m.assign(pid=pid, session=sess, task=task, config=cfg).to_csv(
                    Path(out) / "matched" / f"{key}_{cfg}.csv.gz", index=False)
                log[f"{cfg}_n_matched"] = len(m)
            except Exception as ex:
                log[f"{cfg}_error"] = repr(ex)[:200]
    except Exception:
        log["error"] = traceback.format_exc()[-300:]
    return log


def main():
    csv_dir, clin, out, label = sys.argv[1:5]; n_jobs = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    out = Path(out)
    for sub in ("ref", "wear", "matched"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    H = heights(clin)
    files = sorted(p for p in Path(csv_dir).glob("*.csv") if parse(p.stem)[3] in ("SelfPace", "HurriedPace"))
    def h_of(stem):                      # control files may carry an ' (control)' suffix (e.g. 'NLS145 (control)')
        sid, pid = parse(stem)[0], parse(stem)[1]
        for k in (sid, pid, sid.replace(" (control)", ""), pid.replace(" (control)", "")):
            if k in H and np.isfinite(H[k]):
                return H[k]
        return np.nan
    jobs = [(str(p), h_of(p.stem), str(out)) for p in files]
    with ProcessPoolExecutor(n_jobs) as ex:
        logs = list(ex.map(run, jobs))
    L = pd.DataFrame(logs).assign(dataset=label); L.to_csv(out / "process_log.csv", index=False)
    print(L.filter(like="error").notna().sum().to_dict(), "files:", len(L))


if __name__ == "__main__":
    main()
