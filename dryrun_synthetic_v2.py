"""DRY RUN of analysis_confirmatory.py on SYNTHETIC V2 built from V1 (no real V2 data, no real UPDRS)."""
import sys, shutil
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, '/Users/gf/Desktop/撰写的论文/第八十九篇/06_代码')
import analysis_confirmatory as ac
rng = np.random.default_rng(7)
v1 = Path.home()/'wearable89_data/derived/proc_v1pd'; fake = Path('/tmp/fake_v2'); shutil.rmtree(fake, ignore_errors=True)
for sub in ('ref', 'wear', 'matched'): (fake/sub).mkdir(parents=True)
allp = sorted({f.name.split('_')[0] for f in (v1/'matched').glob('*.csv.gz')}); pids = [p for p in allp if p.startswith('NLS')][:25] + [p for p in allp if p.startswith('WPD')][:21]
for sub in ('ref', 'wear', 'matched'):
    for f in (v1/sub).glob('*.csv.gz'):
        pid = f.name.split('_')[0]
        if pid not in pids: continue
        d = pd.read_csv(f)
        for ses in (1, 2):
            e = d.copy(); e['session'] = ses
            if ses == 2:
                for c in [c for c in e.columns if any(c.endswith(m) for m in ('stride_length','gait_speed','stride_time','stance_time','swing_time'))]:
                    if pd.api.types.is_numeric_dtype(e[c]): e[c] = e[c] * (1 + rng.normal(0, 0.02))
            e.to_csv(fake/sub/f.name.replace(pid, f'{pid}s{ses}', 1), index=False)
def fake_clin(_):
    rows = [dict(pid=p, session=s, updrs3=rng.integers(10, 50), interval=(0 if s == 1 else rng.integers(200, 800)), updrs_off=0) for p in pids for s in (1, 2)]
    return pd.DataFrame(rows)
ac.updrs_and_interval = fake_clin
sys.argv = ['x', str(v1), str(fake), 'unused', '/tmp/dryrun_out', '40']
ac.main()
