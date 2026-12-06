"""Verify references against Crossref/DataCite and write refs.bib from the RETRIEVED metadata (not from memory).
Usage: verify_refs.py <out_dir>   -> refs.bib, refs_report.md"""
import sys, json, time, re
from pathlib import Path
import requests

UA = {"User-Agent": "reference-checker/1.0 (academic manuscript preparation)"}
REFS = [  # key, DOI or None, bibliographic query (used when DOI missing / to confirm), expected-title fragment
    ("anderson2026weargait", "10.1038/s41597-026-06806-2", None, "WearGait-PD"),
    ("weargaitdata", "10.7303/syn52540892", None, None),
    ("mobilisedcvsdata", "10.5281/zenodo.21060991", None, "Clinical Validation Study"),
    ("mikolaizak2022", "10.1371/journal.pone.0269615", None, "Mobilise-D study protocol"),
    ("guo2026", "10.1186/s12883-026-05539-4", None, "sample size"),
    ("micoamigo2023", "10.1186/s12984-023-01198-5", None, "Assessing real-world gait"),
    ("kirk2024", "10.1038/s41598-024-51766-5", None, "walking speed"),
    ("goldsack2020", None, "Verification, analytical validation, and clinical validation (V3) foundation of determining fit-for-purpose Biometric Monitoring Technologies", "V3"),
    ("rochester2020", None, "roadmap to inform development, validation and approval of digital mobility outcomes Mobilise-D approach", "roadmap"),
    ("servais2022", None, "Stride Velocity 95th Centile insights into gaining regulatory qualification first wearable-derived digital endpoint Duchenne", "Stride Velocity"),
    ("lord1956", None, "Lord The measurement of growth Educational and Psychological Measurement 1956", "measurement of growth"),
    ("cronbach1970", None, "Cronbach Furby How we should measure change or should we Psychological Bulletin 1970", "measure"),
    ("mcgraw1996", None, "McGraw Wong Forming inferences about some intraclass correlation coefficients", "intraclass correlation"),
    ("pitman1939", None, "Pitman A note on normal correlation Biometrika 1939", "normal correlation"),
    ("morgan1939", None, "Morgan test for the significance of the difference between the two variances in a sample from a normal bivariate population", "two variances"),
    ("barth2015", None, "Stride segmentation during free walk movements using multi-dimensional subsequence dynamic time warping on inertial sensor data", "Stride segmentation"),
    ("rampp2015", None, "Inertial sensor-based stride parameter calculation from gait sequences in geriatric patients", "stride parameter"),
    ("vandenakker2021", None, "Preregistration of secondary data analysis: a template and tutorial Meta-Psychology", "secondary data"),
    ("seabold2010", "10.25080/Majora-92bf1922-011", None, "Statsmodels"),
    ("goetz2008", "10.1002/mds.22340", None, "MDS-UPDRS"),
    ("adams2024watchpd", None, "Using a smartwatch and smartphone to assess early Parkinson's disease in the WATCH-PD study over 12 months", "WATCH-PD"),
    ("kuderle2024gaitmap", "10.1109/OJEMB.2024.3356791", None, "Gaitmap"),
    ("kuderle2024mobgap", None, "mobgap Mobilise-D gait analysis pipeline python", "mobgap"),
]


def crossref_doi(doi):
    r = requests.get(f"https://api.crossref.org/works/{doi}", headers=UA, timeout=40)
    return r.json()["message"] if r.status_code == 200 else None


def datacite_doi(doi):
    r = requests.get(f"https://api.datacite.org/dois/{doi}", headers=UA, timeout=40)
    return r.json()["data"]["attributes"] if r.status_code == 200 else None


def crossref_query(q):
    r = requests.get("https://api.crossref.org/works", params={"query.bibliographic": q, "rows": 3}, headers=UA, timeout=40)
    return r.json()["message"]["items"] if r.status_code == 200 else []


def tex(s):
    import html
    s = html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    return (s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_")
             .replace("–", "--").replace("—", "---"))


def bib_from_crossref(key, m):
    authors = " and ".join(f"{tex(a.get('family',''))}, {tex(a.get('given',''))}".strip(", ") if 'family' in a else tex(a.get('name', ''))
                           for a in m.get("author", []))
    year = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
    typ = m.get("type")
    title = tex((m.get("title") or [""])[0])
    f = dict(author=authors, title="{" + title + "}", year=str(year), doi=m.get("DOI"))
    if typ in ("journal-article",):
        f.update(journal=tex((m.get("container-title") or [""])[0]), volume=m.get("volume"),
                 number=m.get("issue"), pages=(m.get("page") or m.get("article-number") or "").replace("-", "--"))
        et = "article"
    elif typ in ("proceedings-article",):
        f.update(booktitle=tex((m.get("container-title") or [""])[0]), pages=(m.get("page") or "").replace("-", "--")); et = "inproceedings"
    else:
        f.update(howpublished=tex(m.get("publisher", ""))); et = "misc"
    body = ",\n".join(f"  {k} = {{{v}}}" if not str(v).startswith("{") else f"  {k} = {v}" for k, v in f.items() if v)
    return f"@{et}{{{key},\n{body}\n}}\n", dict(title=title, year=year, journal=f.get("journal") or f.get("booktitle"), doi=m.get("DOI"))


def bib_from_datacite(key, a, doi):
    creators = " and ".join(tex(c.get("familyName") and f"{c['familyName']}, {c.get('givenName','')}" or c.get("name", "")) for c in a.get("creators", [])[:30])
    title = tex(a["titles"][0]["title"]); year = a.get("publicationYear")
    pub = a.get("publisher"); pub = pub.get("name") if isinstance(pub, dict) else pub
    return (f"@misc{{{key},\n  author = {{{creators}}},\n  title = {{{{{title}}}}},\n  howpublished = {{{tex(pub)}}},\n  year = {{{year}}},\n  doi = {{{doi}}}\n}}\n",
            dict(title=title, year=year, journal=pub, doi=doi))


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    bib, rep = [], ["| key | status | title | year | venue | DOI |", "|---|---|---|---|---|---|"]
    for key, doi, q, frag in REFS:
        status, info, entry = "NOT FOUND", {}, None
        try:
            if doi:
                m = crossref_doi(doi)
                if m:
                    entry, info = bib_from_crossref(key, m); status = "verified (Crossref DOI)"
                else:
                    a = datacite_doi(doi)
                    if a:
                        entry, info = bib_from_datacite(key, a, doi); status = "verified (DataCite DOI)"
            else:
                for m in crossref_query(q):
                    t = (m.get("title") or [""])[0]
                    if frag.lower() in t.lower():
                        entry, info = bib_from_crossref(key, m); status = "verified (Crossref search, title matched)"; break
        except Exception as ex:
            status = f"ERROR {ex!r}"[:80]
        if entry:
            bib.append(entry)
        rep.append(f"| {key} | {status} | {info.get('title','')[:90]} | {info.get('year','')} | {str(info.get('journal',''))[:40]} | {info.get('doi','')} |")
        time.sleep(1.0)
    (out / "refs.bib").write_text("\n".join(bib), encoding="utf-8")
    (out / "refs_report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
