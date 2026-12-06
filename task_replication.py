"""[ADDITIONAL, post hoc; no confirmatory decision is changed] Within-participant replication of Study 1's
framework findings in the hurried-pace task, which was not the pre-specified primary task.
The same participants, visits and matched strides are used; only the walking task differs, so the analysis tests
whether error-persistence heterogeneity, rho_e < rho_within, the lower-back inflation and the ranking behaviour
reappear in an independent task.
Usage: task_replication.py <data_dir> <project_dir>"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import stats89 as st                  # noqa: E402
import analysis_confirmatory as ac    # noqa: E402

D, P = Path(sys.argv[1]), Path(sys.argv[2]); OUT = P / "08_结果/补充分析_风险"; OUT.mkdir(parents=True, exist_ok=True)
A1 = pd.read_csv(D / "derived/confirmatory_v1/agg_v1.csv"); A2 = pd.read_csv(D / "derived/confirmatory_v1/agg_v2.csv")


def arrays(task):
    U = {}
    for cfg, m in ac.UNITS:
        x1 = ac.unit_table(A1, cfg, m, task, 1)
        sp = ac.unit_table(A1, cfg, m, "SelfPace", 1); hp = ac.unit_table(A1, cfg, m, "HurriedPace", 1)
        w = sp.join(hp, lsuffix="_sp", rsuffix="_hp", how="inner")
        a = ac.unit_table(A2, cfg, m, task, 1); b = ac.unit_table(A2, cfg, m, task, 2)
        U[(cfg, m)] = dict(x1=x1, within=w, change=a.join(b, lsuffix="_1", rsuffix="_2", how="inner"))
    return U


out = {}
for task in ("SelfPace", "HurriedPace"):
    U = arrays(task)
    ids1, ids2 = sorted(set(A1.pid)), sorted(set(A2.pid))
    E = ac.estimates(U).astype(float); Dr = ac.bootstrap(U, ids1, ids2, 1000)
    h1 = ac.h1(E, Dr); h2 = ac.h2(E, Dr, U, A2); h3 = ac.h3ab(E, Dr, U)
    out[task] = dict(h1=h1, h2={k: v for k, v in h2.items() if k != "site_replication_rs"},
                     h3a={k: v for k, v in h3["h3a_LB_stride_length"].items()},
                     h3a_gs={k: v for k, v in h3["h3a_LB_gait_speed"].items()},
                     rho_e={f'{c}_{m}': v for (c, m), v in E.rho_e.astype(float).items()},
                     ssif={f'{c}_{m}': v for (c, m), v in E.ssif.astype(float).items()},
                     n_units=int(E.rho_e.notna().sum()))
    print(task, "tau", round(h1["tau"], 2), h1["decision"], "| SD_z(REML)", round(h2["h2a_tau"], 2),
          "| rho<within", f"{h2['h2c_below']}/{h2['h2c_n']} p={h2['h2c_p']:.3f}", "| SSIF SL", round(h3["h3a_LB_stride_length"]["ssif"], 2),
          "p", round(h3["h3a_LB_stride_length"]["pm_p"], 3), "| SSIF GS", round(h3["h3a_LB_gait_speed"]["ssif"], 2), "p", round(h3["h3a_LB_gait_speed"]["pm_p"], 3))

# cross-task agreement of unit-level error persistence
a = pd.Series(out["SelfPace"]["rho_e"]); b = pd.Series(out["HurriedPace"]["rho_e"])
ok = a.notna() & b.notna()
out["cross_task"] = dict(n_units=int(ok.sum()), spearman_rho_e=float(stats.spearmanr(a[ok], b[ok]).statistic),
                         sign_test_both_above_0=int(np.sum((a[ok] > 0) & (b[ok] > 0))),
                         sign_test_both_below_0=int(np.sum((a[ok] < 0) & (b[ok] < 0))),
                         n_both_nonzero=int(np.sum((a[ok] != 0) & (b[ok] != 0))))
print("cross-task", out["cross_task"])
(OUT / "task_replication.json").write_text(json.dumps(out, indent=1, default=float))
