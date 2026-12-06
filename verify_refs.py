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
    ('bland1986', '10.1016/S0140-6736(86)90837-8', None, 'assessing agreement between two methods of clinical measurement'),
    ('bland2007', '10.1080/10543400701329422', None, 'Multiple Observations Per Individual'),
    ('shrout1979', '10.1037/0033-2909.86.2.420', None, 'Intraclass correlations: Uses in assessing rater reliability'),
    ('koo2016', '10.1016/j.jcm.2016.02.012', None, 'Selecting and Reporting Intraclass Correlation Coefficients'),
    ('devet2006', '10.1016/j.jclinepi.2005.10.015', None, 'When to use agreement versus reliability measures'),
    ('laird1982', '10.2307/2529876', None, 'Random-Effects Models for Longitudinal Data'),
    ('frison1992', '10.1002/sim.4780111304', None, 'Repeated measures in clinical trials: Analysis using mean summary statistics'),
    ('willett1989', '10.1177/001316448904900309', None, 'Reliability for the Longitudinal Measurement of Change'),
    ('raudenbush2001', '10.1037/1082-989X.6.4.387', None, 'study duration, frequency of observation, and sample size on power'),
    ('matthews2002', '10.1097/00005768-200208000-00021', None, 'Sources of variance in daily physical activity levels'),
    ('nosek2018', '10.1073/pnas.1708274114', None, 'The preregistration revolution'),
    ('weston2019', '10.1177/2515245919848684', None, 'Transparency of Analysis of Preexisting Data Sets'),
    ('diciccio1996', '10.1214/ss/1032280214', None, 'Bootstrap confidence intervals'),
    ('warmerdam2020', '10.1016/S1474-4422(19)30397-7', None, 'Long-term unsupervised mobility assessment in movement disorders'),
    ('mirelman2019', '10.1016/S1474-4422(19)30044-4', None, "Gait impairments in Parkinson's disease"),
    ('atrsaei2021', '10.1038/s41531-021-00171-0', None, 'performance versus capacity'),
    ('evers2020', '10.2196/19068', None, 'Parkinson@Home Validation Study'),
    ('deldin2016', '10.1186/s12984-016-0154-5', None, 'Free-living gait characteristics in ageing and Parkinson'),
    ('hobert2019', '10.3389/fnagi.2019.00022', None, 'Progressive Gait Deficits in Parkinson'),
    ('galna2015', '10.1002/mds.26110', None, 'Progression of gait dysfunction in incident Parkinson'),
    ('mirelman2024', '10.1002/mds.29689', None, 'Window into Real'),
    ('liu2022', '10.1126/scitranslmed.adc9669', None, 'Monitoring gait at home with radio waves'),
    ('yarnall2026', '10.1177/1877718x251407026', None, 'Monitoring mobility as an outcome measure in Parkinson'),
    ('polhemus2021', '10.1038/s41746-021-00513-5', None, 'Walking on common ground'),
    ('viceconti2020', '10.3390/s20205920', None, 'Toward a Regulatory Qualification of Real-World Mobility'),
    ('izmailova2018', '10.1002/cpt.966', None, 'Wearable Devices in Clinical Trials: Hype and Hypothesis'),
    ('coravos2019', '10.1038/s41746-019-0090-4', None, 'Developing and adopting safe and effective digital biomarkers'),
    ('landers2021', '10.1159/000517885', None, 'Digital Endpoints: Definition, Benefits, and Current Barriers'),
    ('taylor2020', '10.1038/s41746-020-0305-8', None, 'data- and patient-centric approaches'),
    ('lipsmeier2018', '10.1002/mds.27376', None, 'smartphone'),
    ('burq2022', '10.1038/s41746-022-00607-8', None, 'Virtual exam for Parkinson'),
    ('mueller2019', '10.2196/15191', None, 'Continuous Digital Monitoring of Walking Speed in Frail Elderly'),
    ('holleran2020', '10.1097/npt.0000000000000327', None, 'Day-to-Day Variability of Walking Performance'),
    ('tucker2007', '10.1016/j.puhe.2007.04.009', None, 'effect of season and weather on physical activity'),
    ('hart2011', '10.1186/1479-5868-8-62', None, 'How many days of monitoring predict physical activity'),
    ('mancini2025', '10.1038/s41531-025-00897-1', None, 'Digital gait biomarkers in Parkinson'),
]


def _get(url, **kw):
    for k in range(4):
        try:
            return requests.get(url, headers=UA, timeout=40, **kw)
        except requests.exceptions.RequestException:
            time.sleep(3 * (k + 1))
    return requests.get(url, headers=UA, timeout=40, **kw)


def crossref_doi(doi):
    r = _get(f"https://api.crossref.org/works/{doi}")
    return r.json()["message"] if r.status_code == 200 else None


def datacite_doi(doi):
    r = _get(f"https://api.datacite.org/dois/{doi}")
    return r.json()["data"]["attributes"] if r.status_code == 200 else None


def crossref_query(q):
    r = _get("https://api.crossref.org/works", params={"query.bibliographic": q, "rows": 3})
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
