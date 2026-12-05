"""Pre-registered robustness checks (osf.io/2vqfd, Q21) + flagged exploratory robust-SSIF.
Reuses the frozen functions in analysis_confirmatory.py; only the INPUTS change per scenario.

Usage: robustness.py <proc_v1> <proc_v2> <raw_v1_dir> <raw_v2_dir> <clin_v1> <clin_v2> <out_dir> [B] [n_jobs]
"""
import sys, os, json, shutil, warnings
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))
import analysis_confirmatory as ac   # noqa: E402
import walkway_ref as wr             # noqa: E402
import wearable_pipelines as wp      # noqa: E402

SCENARIOS = ["primary", "tol_0.10", "tol_0.25", "IN_thr_3pct", "IN_thr_10pct", "all_strides",
             "excl_DBS", "excl_FoG_trials", "excl_interval_gt24m", "site_fixed_effect",
             "site_NLS_only", "site_WPD_only"]


# ------------------------------------------------------------------ alternative processed dirs
def rematch(src, dst, tol):
    """Re-match saved ref/wear lists with another IC tolerance (no algorithm rerun)."""
    dst = Path(dst); (dst / "matched").mkdir(parents=True, exist_ok=True)
    for sub in ("ref", "wear"):
        if not (dst / sub).exists():
            os.symlink(Path(src) / sub, dst / sub)
    for f in (Path(src) / "wear").glob("*.csv.gz"):
        key, cfg = f.name.rsplit("_", 1)[0], f.name.rsplit("_", 1)[1].split(".")[0]
        rf = Path(src) / "ref" / f"{key}.csv.gz"
        if not rf.exists():
            continue
        ref, w = pd.read_csv(rf), pd.read_csv(f)
        if len(w) == 0 or "ic" not in w:
            continue
        m = wp.match_strides(ref, w, tol=tol)
        meta = ref[["pid", "session", "task"]].iloc[0].to_dict() if len(ref) else {}
        m.assign(**meta, config=cfg).to_csv(dst / "matched" / f.name, index=False)


def _in_one(args):
    raw, src, dst, frac = args
    stem = Path(raw).stem; key = stem
    rf = Path(src) / "ref" / f"{key}.csv.gz"
    if not rf.exists():
        return
    ref = pd.read_csv(rf)
    df = pd.read_csv(raw, low_memory=False)
    try:
        w = wp.in_strides(df, frac=frac)
    except Exception:
        return
    meta = ref[["pid", "session", "task"]].iloc[0].to_dict() if len(ref) else {}
    wp.match_strides(ref, w).assign(**meta, config="IN").to_csv(Path(dst) / "matched" / f"{key}_IN.csv.gz", index=False)
    w.assign(**meta, config="IN").to_csv(Path(dst) / "wear" / f"{key}_IN.csv.gz", index=False)


def in_threshold(src, raw_dir, dst, frac, n_jobs):
    dst = Path(dst)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*_IN.csv.gz"))
    raws = [p for p in Path(raw_dir).glob("*.csv") if p.stem.split("_", 1)[1] in ("SelfPace", "HurriedPace")]
    with ProcessPoolExecutor(n_jobs) as ex:
        list(ex.map(_in_one, [(str(r), str(src), str(dst), frac) for r in raws]))


# ------------------------------------------------------------------ all-strides aggregation
def aggregate_all_strides(proc):
    """W from ALL wearable strides inside annotated walking (not only matched); R from all ref strides."""
    proc = Path(proc); rows = []
    refs = {f.name[:-7]: pd.read_csv(f) for f in (proc / "ref").glob("*.csv.gz")}
    for f in (proc / "wear").glob("*.csv.gz"):
        key, cfg = f.name.rsplit("_", 1)[0], f.name.rsplit("_", 1)[1].split(".")[0]
        w = pd.read_csv(f); r = refs.get(key)
        if r is None or len(r) == 0 or len(w) < 4 or "stride_time" not in w:
            continue
        if cfg == "FT":
            w = ac.ft_double_support(w)
        w = w[w.stride_time.between(0.4, 3.0)]
        if "stride_length" in w:
            w = w[w.stride_length.isna() | w.stride_length.between(0.1, 2.5)]
        r = r[r.stride_time.between(0.4, 3.0) & r.stride_length.between(0.1, 2.5)]
        if len(w) < 4 or len(r) < 4:
            continue
        row = dict(pid=r.pid.iloc[0], session=r.session.iloc[0], task=r.task.iloc[0], config=cfg, n=len(w))
        for p, g in (("W", w), ("R", r)):
            row[f"{p}_cadence"] = 120 / g.stride_time.mean()
            row[f"{p}_stride_time_cv"] = 100 * g.stride_time.std(ddof=1) / g.stride_time.mean()
            for m in ac.PER_STRIDE:
                if m in g and g[m].notna().sum() >= 4:
                    row[f"{p}_{m}"] = g[m].mean()
            if "stride_length" in g and g.stride_length.notna().sum() >= 4:
                row[f"{p}_stride_length_cv"] = 100 * g.stride_length.std(ddof=1) / g.stride_length.mean()
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ clinical helpers
def clin_table(path):
    raw = pd.read_csv(path, header=None, dtype=str, encoding_errors="replace")
    hdr = raw.iloc[1].fillna("").str.strip().tolist(); d = raw.iloc[2:].copy(); d.columns = hdr
    d = d[d["Subject ID"].notna()]
    d["pid"] = d["Subject ID"].str.extract(r"^([A-Z]+\d+)")[0]
    return d


def dbs_ids(c1, c2):
    ids = set()
    for d in (c1, c2):
        ids |= set(d.loc[d["DBS?"].fillna("").str.strip().str.lower().str.startswith("y"), "pid"])
    return ids


# ------------------------------------------------------------------ one scenario
def summarise(name, A1, A2, M2, ref2_means, clin_v2_path, B, site_fe=False):
    U = ac.unit_arrays(A1, A2)
    if site_fe:                      # remove site means from change tables (levels per session)
        for u in U.values():
            ch = u["change"]
            if len(ch):
                site = ch.index.str[:3]
                u["change"] = ch - ch.groupby(site).transform("mean") + ch.mean()
    E = ac.estimates(U)
    D = ac.bootstrap(U, sorted(set(A1.pid)), sorted(set(A2.pid)), B)
    out = dict(scenario=name, n_change_median=float(pd.to_numeric(E.n_change, errors="coerce").median()))
    try:
        r1 = ac.h1(E, D); out.update(H1_tau=r1["tau"], H1_ci=r1["ci"], H1_ceiling_p5=r1["ceiling_p5"], H1_decision=r1["decision"])
    except Exception as ex:
        out["H1_error"] = repr(ex)[:100]
    try:
        r2 = ac.h2(E, D, U, A2)
        out.update(H2a_tau=r2["h2a_tau"], H2a_ci=r2["h2a_ci"], H2b_rs=r2["h2b_rs"], H2b_ci=r2["h2b_ci"],
                   H2c=f'{r2["h2c_below"]}/{r2["h2c_n"]}', H2c_p=r2["h2c_p"])
    except Exception as ex:
        out["H2_error"] = repr(ex)[:100]
    try:
        r3 = ac.h3ab(E, D, U)
        for k in ("h3a_LB_stride_length", "h3a_LB_gait_speed"):
            out[f"{k}_ssif"] = r3[k]["ssif"]; out[f"{k}_ci"] = r3[k]["ssif_ci"]; out[f"{k}_holm_p"] = r3[k]["holm_p"]
        out["H3b_reduction"] = r3["h3b"]["reduction"]; out["H3b_ci"] = r3["h3b"]["ci"]
    except Exception as ex:
        out["H3_error"] = repr(ex)[:100]
    try:
        r4 = ac.h4(M2, B=0) if M2 is not None else {}
        for m, v in r4.items():
            out[f"H4_{m}_share"] = v["session_share"]
    except Exception as ex:
        out["H4_error"] = repr(ex)[:100]
    out["unit_estimates"] = E[["icc", "sce", "rho_e", "rho_within", "ssif"]].astype(float).round(4).reset_index().values.tolist()
    return out


def robust_ssif(A2):
    """[exploratory, not pre-registered] SSIF with a robust scale (Qn-like: 1.4826·MAD)."""
    U = ac.unit_arrays(A2.iloc[0:0], A2); res = {}
    for k, u in U.items():
        ch, m = u["change"], k[1]
        if len(ch) < 6:
            continue
        dW = ch[f"W_{m}_2"] - ch[f"W_{m}_1"]; dR = ch[f"R_{m}_2"] - ch[f"R_{m}_1"]
        mad = lambda x: 1.4826 * np.median(np.abs(x - np.median(x)))
        res["_".join(k)] = dict(ssif=float(dW.var() / dR.var()), robust_ssif=float((mad(dW) / mad(dR)) ** 2) if mad(dR) > 0 else np.nan,
                                gross_failures=int((np.abs((dW - dR) - np.median(dW - dR)) > 5 * mad(dW - dR)).sum()))
    return res


def main():
    p1, p2, raw1, raw2, c1, c2, out = sys.argv[1:8]
    B = int(sys.argv[8]) if len(sys.argv) > 8 else 1000; nj = int(sys.argv[9]) if len(sys.argv) > 9 else 4
    out = Path(out); out.mkdir(parents=True, exist_ok=True); alt = out / "alt"; alt.mkdir(exist_ok=True)
    C1, C2 = clin_table(c1), clin_table(c2)
    ref2 = pd.concat([pd.read_csv(f) for f in (Path(p2) / "ref").glob("*.csv.gz")], ignore_index=True)
    ref2 = ref2[ref2.stride_time.between(0.4, 3.0) & ref2.stride_length.between(0.1, 2.5)]
    rmeans = ref2.groupby(["pid", "session", "task"])[["gait_speed", "stride_length"]].mean().reset_index()
    log1 = pd.read_csv(Path(p1) / "process_log.csv"); log2 = pd.read_csv(Path(p2) / "process_log.csv")
    fog1 = set(zip(log1.loc[log1.fog_in_trial, "pid"], log1.loc[log1.fog_in_trial, "session"], log1.loc[log1.fog_in_trial, "task"]))
    fog2 = set(zip(log2.loc[log2.fog_in_trial, "pid"], log2.loc[log2.fog_in_trial, "session"], log2.loc[log2.fog_in_trial, "task"]))
    iv = ac.updrs_and_interval(c2); long_iv = set(iv.loc[(iv.session == 2) & (iv.interval > 730), "pid"])

    M1, M2 = ac.load_matched(p1), ac.load_matched(p2)
    A1, A2 = ac.aggregate(M1), ac.aggregate(M2)
    results = []
    sel = os.environ.get("ONLY")
    for name in SCENARIOS:
        if sel and name not in sel.split(","):
            continue
        print("scenario", name, flush=True)
        a1, a2, m2, fe = A1, A2, M2, False
        if name.startswith("tol_"):
            tol = float(name.split("_")[1])
            rematch(p1, alt / f"v1_{name}", tol); rematch(p2, alt / f"v2_{name}", tol)
            mm1, m2 = ac.load_matched(alt / f"v1_{name}"), ac.load_matched(alt / f"v2_{name}")
            a1, a2 = ac.aggregate(mm1), ac.aggregate(m2)
        elif name.startswith("IN_thr_"):
            frac = {"IN_thr_3pct": 0.03, "IN_thr_10pct": 0.10}[name]
            in_threshold(p1, raw1, alt / f"v1_{name}", frac, nj); in_threshold(p2, raw2, alt / f"v2_{name}", frac, nj)
            mm1, m2 = ac.load_matched(alt / f"v1_{name}"), ac.load_matched(alt / f"v2_{name}")
            a1, a2 = ac.aggregate(mm1), ac.aggregate(m2)
        elif name == "all_strides":
            a1, a2, m2 = aggregate_all_strides(p1), aggregate_all_strides(p2), None
        elif name == "excl_DBS":
            ids = dbs_ids(C1, C2); a1, a2 = A1[~A1.pid.isin(ids)], A2[~A2.pid.isin(ids)]; m2 = M2[~M2.pid.isin(ids)]
        elif name == "excl_FoG_trials":
            k1 = list(zip(A1.pid, A1.session, A1.task)); k2 = list(zip(A2.pid, A2.session, A2.task))
            a1 = A1[[k not in fog1 for k in k1]]; a2 = A2[[k not in fog2 for k in k2]]
            m2 = M2[[k not in fog2 for k in zip(M2.pid, M2.session, M2.task)]]
        elif name == "excl_interval_gt24m":
            a2, m2 = A2[~A2.pid.isin(long_iv)], M2[~M2.pid.isin(long_iv)]
        elif name == "site_fixed_effect":
            fe = True
        elif name.startswith("site_"):
            s = name.split("_")[1]; a2, m2 = A2[A2.pid.str.startswith(s)], M2[M2.pid.str.startswith(s)]
        r = summarise(name, a1, a2, m2, rmeans, c2, B, site_fe=fe)
        if name == "excl_DBS":
            r["n_excluded"] = len(dbs_ids(C1, C2))
        if name == "excl_interval_gt24m":
            r["n_excluded"] = len(long_iv)
        results.append(r)
        json.dump(results, open(out / "robustness_results.json", "w"), indent=1, default=float)
    json.dump(robust_ssif(A2), open(out / "exploratory_robust_ssif.json", "w"), indent=1, default=float)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
