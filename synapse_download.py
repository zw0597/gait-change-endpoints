"""Download WearGait-PD (Synapse syn52540892) in pre-registered stages.

Stage order matters for the pre-registration (see 02_预注册):
  stage 0  list only (no auth needed)       -> verify folder structure
  stage 1  clinical/demographic CSVs only   -> run ONLY after the OSF registration is time-stamped
  stage 2  V1 PD/control CSV folders + PKMAS walkway metrics (pipeline development/freeze)
  stage 3  V2 longitudinal CSV folder -- ONLY after the processing pipeline is frozen
           on V1 (git tag `pipeline-freeze`), so session-2 data cannot influence it

Auth: create a Synapse Personal Access Token (scopes: view + download) and put it
in ~/.synapseConfig as
    [authentication]
    authtoken = <token>
or export SYNAPSE_AUTH_TOKEN. The token is never printed or written by this script.

Usage:
    ~/wearable89_env/bin/python -I synapse_download.py --stage 0
    ~/wearable89_env/bin/python -I synapse_download.py --stage 1 --out <04_数据/WearGait-PD>
"""
import argparse
import json
import os
import sys
from pathlib import Path

IDS = {
    "project": "syn52540892",
    "v1": "syn55052683",
    "v1_pd_clinical": "syn55105530",
    "v1_hc_clinical": "syn55105521",
    "v1_pd_folder": "syn61370536",
    "v1_pd_csv": "syn61370558",
    "v1_hc_csv": "syn61370552",
    "v1_hc_folder": "syn61370532",
    "v1_walkway_metrics": "syn64589874",
    "v2": "syn74686228",
    "v2_clinical": "syn78506773",
    "v2_participants": "syn74686411",
    "v2_csv": "syn74686431",
}


def login():
    import synapseclient
    syn = synapseclient.Synapse(skip_checks=True, silent=True)
    token = os.environ.get("SYNAPSE_AUTH_TOKEN")
    syn.login(authToken=token) if token else syn.login()
    return syn


def stage0():
    import urllib.request
    base = "https://repo-prod.prod.sagebase.org/repo/v1/entity/children"
    for key in ("v1", "v2", "v2_participants"):
        req = urllib.request.Request(base, method="POST", headers={"Content-Type": "application/json"},
                                     data=json.dumps({"parentId": IDS[key],
                                                      "includeTypes": ["folder", "file"]}).encode())
        page = json.load(urllib.request.urlopen(req, timeout=30)).get("page", [])
        print(f"[{key}] {IDS[key]}")
        for x in page:
            print("   ", x["id"], x["type"].split(".")[-1], x["name"])


def stage1(out: Path):
    syn = login()
    d = out / "clinical"
    d.mkdir(parents=True, exist_ok=True)
    for key in ("v1_pd_clinical", "v1_hc_clinical", "v2_clinical"):
        f = syn.get(IDS[key], downloadLocation=str(d), ifcollision="overwrite.local")
        print("downloaded", key, Path(f.path).name)


TASKS = None  # e.g. {"SelfPace", "HurriedPace"}; None = every file


def _task_of(fname: str) -> str:
    stem = Path(fname).stem               # NLS002_SelfPace / NLS005s1_HurriedPace_mat
    return stem.split("_", 1)[1] if "_" in stem else stem


def sync(targets, out: Path):
    syn = login()
    for name, sid in targets.items():
        d = out / name
        d.mkdir(parents=True, exist_ok=True)
        kids = [k for k in syn.getChildren(sid, includeTypes=["file"])
                if TASKS is None or _task_of(k["name"]) in TASKS]
        print(f"syncing {name} {sid}: {len(kids)} files", flush=True)
        for i, k in enumerate(kids, 1):
            if (d / k["name"]).exists():
                continue                    # resumable
            syn.get(k["id"], downloadLocation=str(d), ifcollision="overwrite.local")
            if i % 20 == 0:
                print(f"  {name}: {i}/{len(kids)}", flush=True)
        print(f"done {name}", flush=True)


def stage2(out: Path):
    sync({"V1_walkway_metrics": IDS["v1_walkway_metrics"],
          "V1_PD_CSV": IDS["v1_pd_csv"],
          "V1_HC_CSV": IDS["v1_hc_csv"]}, out)


def stage3(out: Path):
    sync({"V2_longitudinal_CSV": IDS["v2_csv"]}, out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, required=True, choices=[0, 1, 2, 3])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--tasks", default=None,
                    help="comma-separated task names to keep, e.g. SelfPace,HurriedPace")
    a = ap.parse_args()
    if a.tasks:
        TASKS = set(t.strip() for t in a.tasks.split(","))
    if a.stage == 0:
        stage0()
    else:
        if a.out is None:
            sys.exit("--out is required for stage 1-3")
        {1: stage1, 2: stage2, 3: stage3}[a.stage](a.out)
