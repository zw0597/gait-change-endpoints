"""Parallel, resumable byte-range download of a single public URL, verified by MD5.
Usage: par_url_download.py <url> <out_file> <size> <md5> [workers]
Accepts only 206 responses for ranges (same fix as par_download.py)."""
import sys, os, time, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

CHUNK = 4 * 1024 * 1024
S = requests.Session()
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=64))


def get(url, part, a, b):
    if part.exists() and part.stat().st_size == b - a + 1:
        return 0
    for attempt in range(12):
        try:
            r = S.get(url, headers={"Range": f"bytes={a}-{b}"}, timeout=180, allow_redirects=True)
            if r.status_code == 206 and len(r.content) == b - a + 1:
                tmp = part.with_suffix(".tmp"); tmp.write_bytes(r.content); tmp.replace(part)
                return len(r.content)
        except requests.RequestException:
            pass
        time.sleep(3 + 5 * attempt)
    raise RuntimeError(f"chunk {a}-{b} failed")


def main():
    url, out, size, md5 = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4].replace("md5:", "")
    workers = int(sys.argv[5]) if len(sys.argv) > 5 else 16
    if out.exists() and out.stat().st_size == size and hashlib.md5(out.read_bytes()).hexdigest() == md5:
        print("already OK", out.name); return
    pdir = out.parent / (".parts_" + out.name.replace(" ", "_")); pdir.mkdir(exist_ok=True)
    jobs = [(pdir / f"{i:06d}", s, min(s + CHUNK, size) - 1) for i, s in enumerate(range(0, size, CHUNK))]
    t0, done = time.time(), 0
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(get, url, *j) for j in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            done += f.result()
            if k % 25 == 0:
                print(f"{out.name}: {k}/{len(jobs)} chunks, {done/max(time.time()-t0,1)/1024:.0f} KB/s", flush=True)
    h = hashlib.md5(); tmp = out.with_suffix(out.suffix + ".partial")
    with open(tmp, "wb") as w:
        for p, _, _ in jobs:
            b = p.read_bytes(); h.update(b); w.write(b)
    if tmp.stat().st_size == size and h.hexdigest() == md5:
        tmp.replace(out)
        for p, _, _ in jobs:
            p.unlink()
        pdir.rmdir(); print("OK", out.name, flush=True)
    else:
        print("MD5 MISMATCH", out.name, flush=True); sys.exit(1)


if __name__ == "__main__":
    main()
