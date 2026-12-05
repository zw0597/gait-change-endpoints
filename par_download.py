"""Parallel, resumable Synapse downloader (S3 per-connection throughput is ~15 KB/s from here,
but scales ~linearly with connections, so files are fetched as many concurrent byte ranges).

Usage:
  par_download.py --folder syn61370558 --out <dir> --tasks SelfPace,HurriedPace [--workers 48]
Token is read from ~/.synapseConfig (never printed). Completed files are verified by size and MD5
against the Synapse file handle; partial chunks are kept in <out>/.parts and resumed.
"""
import argparse, configparser, hashlib, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

REPO = "https://repo-prod.prod.sagebase.org/repo/v1"
CHUNK = 2 * 1024 * 1024


def token():
    t = os.environ.get("SYNAPSE_AUTH_TOKEN")
    if t:
        return t
    c = configparser.ConfigParser(); c.read(Path.home() / ".synapseConfig")
    return c["authentication"]["authtoken"].strip()


S = requests.Session()
S.headers["Authorization"] = "Bearer " + token()
adapter = requests.adapters.HTTPAdapter(pool_connections=128, pool_maxsize=128)
S.mount("https://", adapter)
RAW = requests.Session(); RAW.mount("https://", requests.adapters.HTTPAdapter(pool_connections=128, pool_maxsize=128))


def children(parent):
    out, tok = [], None
    while True:
        body = {"parentId": parent, "includeTypes": ["file"]}
        if tok: body["nextPageToken"] = tok
        r = S.post(f"{REPO}/entity/children", json=body, timeout=60); r.raise_for_status(); j = r.json()
        out += j.get("page", []); tok = j.get("nextPageToken")
        if not tok: return out


def handle(eid):
    r = S.get(f"{REPO}/entity/{eid}/filehandles", timeout=60); r.raise_for_status()
    fh = [h for h in r.json()["list"] if not h.get("isPreviewFileHandle") and "preview" not in h.get("concreteType", "").lower()]
    return fh[0]


_url_cache, _lock = {}, threading.Lock()


def presigned(eid, force=False):
    with _lock:
        u = _url_cache.get(eid)
        if u and not force and time.time() - u[1] < 300:
            return u[0]
    r = S.get(f"{REPO}/entity/{eid}/file", params={"redirect": "false"}, timeout=60); r.raise_for_status()
    with _lock:
        _url_cache[eid] = (r.text.strip(), time.time())
    return r.text.strip()


def get_chunk(eid, part, a, b):
    if part.exists() and part.stat().st_size == b - a + 1:
        return 0
    for attempt in range(8):
        try:
            r = RAW.get(presigned(eid, force=attempt > 0), headers={"Range": f"bytes={a}-{b}"}, timeout=120)
            whole = r.status_code == 200 and a == 0          # server ignored Range: only valid for a full-file request
            if (r.status_code == 206 or whole) and len(r.content) == b - a + 1:
                tmp = part.with_suffix(".tmp"); tmp.write_bytes(r.content); tmp.replace(part)
                return len(r.content)
        except requests.RequestException:
            pass
        time.sleep(2 + 3 * attempt)
    raise RuntimeError(f"chunk failed {eid} {a}-{b}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", required=True); ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tasks", default=None); ap.add_argument("--workers", type=int, default=48)
    a = ap.parse_args()
    tasks = set(a.tasks.split(",")) if a.tasks else None
    a.out.mkdir(parents=True, exist_ok=True); parts_dir = a.out / ".parts"; parts_dir.mkdir(exist_ok=True)
    kids = [k for k in children(a.folder)
            if tasks is None or (Path(k["name"]).stem.split("_", 1) + [""])[1] in tasks]
    print(f"{len(kids)} files selected", flush=True)
    jobs, meta = [], {}
    for k in kids:
        dst = a.out / k["name"]
        fh = handle(k["id"]); size, md5 = int(fh["contentSize"]), fh.get("contentMd5")
        meta[k["id"]] = (k["name"], size, md5)
        if dst.exists() and dst.stat().st_size == size:
            continue
        for i, s in enumerate(range(0, size, CHUNK)):
            jobs.append((k["id"], parts_dir / f'{k["id"]}.{i:05d}', s, min(s + CHUNK, size) - 1))
    todo_ids = sorted({j[0] for j in jobs}, key=lambda e: meta[e][0])
    total = sum(j[3] - j[2] + 1 for j in jobs)
    print(f"{len(todo_ids)} files to fetch, {total/1e9:.2f} GB in {len(jobs)} chunks", flush=True)
    done_b, t0 = 0, time.time()
    remaining = {e: sum(1 for j in jobs if j[0] == e) for e in todo_ids}
    failed = []

    def assemble_if_done(eid):
        if remaining[eid] != 0:
            return
        if True:
            name, size, md5 = meta[eid]
            ps = sorted(parts_dir.glob(f"{eid}.*[0-9]"))
            h = hashlib.md5(); tmp = a.out / (name + ".partial")
            with open(tmp, "wb") as w:
                for p in ps:
                    b = p.read_bytes(); h.update(b); w.write(b)
            ok = (tmp.stat().st_size == size) and (md5 is None or h.hexdigest() == md5)
            if ok:
                tmp.replace(a.out / name)
                for p in ps: p.unlink()
            el = time.time() - t0
            print(f"{'OK ' if ok else 'BAD'} {name}  {done_b/1e9:.2f}/{total/1e9:.2f} GB  "
                  f"{done_b/max(el,1)/1024:.0f} KB/s", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(get_chunk, *j): j for j in jobs}
        for f in as_completed(futs):
            j = futs[f]
            try:
                done_b += f.result()
            except Exception as e:                      # keep assembling other files
                failed.append(j); print(f"chunk failed, will retry: {j[0]} {j[2]}", flush=True); continue
            remaining[j[0]] -= 1; assemble_if_done(j[0])
    for rnd in range(5):                                # sequential retries of failed chunks
        if not failed:
            break
        again, failed = failed, []
        for j in again:
            try:
                done_b += get_chunk(*j); remaining[j[0]] -= 1; assemble_if_done(j[0])
            except Exception:
                failed.append(j)
    if failed:
        print(f"UNRESOLVED {len(failed)} chunks; rerun to resume", flush=True); sys.exit(1)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
