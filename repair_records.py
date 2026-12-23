#!/usr/bin/env python3
"""Checks remains.json.gz after every harvest and corrects what the harvest gets wrong.

Runs straight after the harvest step in remains.yml and remains_federations.yml,
before the commit. Safe to run any number of times.

What it corrects, and why (found in the audit of 2026-12-22):

1. WIKIDATA. The harvest used to ask Wikidata for the wrong category numbers (that search
   has since been removed from harvest_remains.py). "Mass grave" returned fire stations, "ossuary" returned oil fields, "charnel house" returned gyms
   and ski areas, "Magdalene laundry" returned engineering colleges: 10,140 of the
   17,567 records on the map. Those rows are discarded and the right categories are
   fetched here instead (see CLASSES), with memorials
   that commemorate a massacre or genocide (see MEMORIALS). If Wikidata cannot be reached, the last good
   copy (wikidata_sites.json.gz) is used.

2. UK PLANNING. Every application that mentions a churchyard was labelled an exhumation,
   including tree pruning and lighting. Only applications whose own text speaks of
   exhuming or moving remains or graves keep that label.

3. OPEN-DATA PORTALS. Lists of working cemeteries were labelled "burial ground no longer
   there". They are now "listed burial ground". Datasets that are not about burial at all
   (public toilets, benches, planning overlays) are set aside, as are datasets whose rows
   lost the field saying what they are. Set-aside rows go to remains_set_aside.json.gz.

4. NAGPRA notices that the federal-review search also caught are labelled as what they are.

5. Comments on Regulations.gov were all titled "Objection". The feed does not say whether
   a comment objects, so they are titled "Comment filed".
"""
import datetime, gzip, json, os, re, time, urllib.parse, urllib.request

FILE = os.environ.get("REMAINS_FILE", "remains.json.gz")
SITES = "wikidata_sites.json.gz"
ASIDE = "remains_set_aside.json.gz"
HEADERS = {"User-Agent": "research-script/1.0", "Accept": "application/sparql-results+json"}

CLASSES = {  # category number: (kind, plain name, blur the location?)
    "Q734271":  ("mass-grave", "mass grave", True),
    "Q255595":  ("ossuary", "ossuary", True),
    "Q658645":  ("ossuary", "charnel house", True),
    "Q945507":  ("institution", "Canadian Indian residential school", False),
    "Q2096204": ("institution", "American Indian boarding school", False),
    "Q5056369": ("institution", "industrial school", False),
    "Q1346041": ("institution", "Magdalene asylum (laundry)", False),
}
# Places Wikidata says commemorate (P547) an event that is a massacre or a genocide.
# Memorials are built to be visited, so they are not blurred.
MEMORIALS = """SELECT ?x ?xLabel ?c ?coLabel ?adLabel ?evLabel WHERE {
  VALUES ?k { wd:Q3199915 wd:Q41397 }
  ?ev wdt:P31/wdt:P279* ?k . ?x wdt:P547 ?ev ; wdt:P625 ?c .
"""
BAD = {"wikidata_graves", "institution_investigations"}

# Portal datasets that hold something other than burial places.
NOT_BURIAL = re.compile(r"toilet|bancs publics|overlay zone|plantations", re.I)
# Datasets on a wider subject whose rows kept no field naming what each point is.
UNTYPED = re.compile(r"geographical names|designated areas|licensed funeral homes", re.I)
EXHUME = re.compile(
    r"exhum|disinter|human remains|human skelet|skeletal remains|reinter|"
    r"(remov|relocat|clear)\w*\s+(of\s+)?(the\s+|any\s+|all\s+|existing\s+)*"
    r"(graves?|tombs?|burials|remains|coffins)\b", re.I)


def sparql(q):
    req = urllib.request.Request(
        "https://query.wikidata.org/sparql",
        data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(), headers=HEADERS)
    for i in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:
            print("  wikidata retry", i + 1, e)
            time.sleep(20 * (i + 1))
    raise RuntimeError("Wikidata unreachable")


def blur(v):
    """Snap to the centre of a 0.05-degree square, about 5 km: the map's existing blur."""
    return round((int(v / 0.05) + (0.5 if v >= 0 else -0.5)) * 0.05, 3)


def fetch_sites():
    out = {}
    jobs = [(q, v, "SELECT ?x ?xLabel ?c ?coLabel ?adLabel WHERE { "
                   "?x wdt:P31 wd:%s ; wdt:P625 ?c ." % q) for q, v in CLASSES.items()]
    jobs.append(("P547", ("memorial", "memorial to a massacre or genocide", False), MEMORIALS))
    for q, (kind, label, coarse), head in jobs:
        rows = sparql(head + """
          OPTIONAL { ?x wdt:P17 ?co . FILTER NOT EXISTS { ?co wdt:P576 ?gone } }
          OPTIONAL { ?x wdt:P131 ?ad }
          SERVICE wikibase:label { bd:serviceParam wikibase:language
            "en,es,ru,uk,be,be-tarask,pl,de,fr,it,pt,sl,fi,cs,nl,ga,ca,gl,eu,mul". }
        }""")
        for b in rows:
            def g(k):
                return b.get(k, {}).get("value", "")
            m = re.match(r"Point\((\S+) (\S+)\)", g("c"))
            qid = g("x").rsplit("/", 1)[-1]
            if not m or qid in out:
                continue
            lng, lat = float(m.group(1)), float(m.group(2))
            name = g("xLabel")
            if not name or re.fullmatch(r"Q\d+", name):
                name = "Unnamed " + label
            r = {"name": name[:220], "kind": kind, "cls": label, "posture": "watch",
                 "trigger": "unknown", "country": g("coLabel"), "region": g("adLabel"),
                 "url": "https://www.wikidata.org/wiki/" + qid,
                 "source": "wikidata_institutions" if kind == "institution" else "wikidata_burials",
                 "lat": blur(lat) if coarse else round(lat, 4),
                 "lng": blur(lng) if coarse else round(lng, 4),
                 "geo": "coarsened" if coarse else "exact", "impact": 3}
            if g("evLabel") and not re.fullmatch(r"Q\d+", g("evLabel")):
                r["event"] = g("evLabel")[:160]
            out[qid] = {k: v for k, v in r.items() if v not in ("", None)
                        and not (k in ("country", "region") and re.fullmatch(r"Q\d+", str(v)))}
        print("  %-9s %-36s %5d" % (q, label, sum(r["cls"] == label for r in out.values())))
        time.sleep(3)
    return list(out.values())


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def dump(path, obj):
    with open(path, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as z:
        z.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def sites():
    old = load(SITES) if os.path.exists(SITES) else []
    # Refetched on Mondays: these categories change slowly and Wikidata limits heavy use.
    if old and datetime.date.today().weekday() != 0:
        return old
    try:
        new = fetch_sites()
    except Exception as e:
        print("  Wikidata failed (%s) -- keeping the last good copy" % e)
        return old
    if len(new) < 0.7 * len(old):
        print("  Wikidata returned far fewer than before -- keeping the last good copy")
        return old
    dump(SITES, new)
    return new


def main():
    d = load(FILE)
    rows, keep, aside, n = d["records"], [], [], {}

    def hit(k):
        n[k] = n.get(k, 0) + 1

    for r in rows:
        s = r.get("source")
        if s in BAD:
            hit("wrong Wikidata category, discarded")
            continue
        if s in ("wikidata_burials", "wikidata_institutions"):
            continue                       # rebuilt below
        if s == "uk_burial_planning":
            if EXHUME.search(r.get("name", "")):
                r["kind"], r["posture"] = "exhumation", "harm"
            else:
                r["kind"], r["posture"] = "burial-works", "watch"
                hit("UK planning relabelled")
        elif s in ("ckan_remains", "ods_remains", "geonode_remains"):
            t = r.get("name", "") + " " + r.get("desc", "")
            if NOT_BURIAL.search(t) or UNTYPED.search(t):
                r["set_aside"] = ("not about burial" if NOT_BURIAL.search(t)
                                  else "rows do not say what they are")
                aside.append(r)
                hit("portal rows set aside")
                continue
            if r.get("kind") in ("removed-ground", "excavation"):
                r["kind"], r["posture"] = "listed-ground", "watch"
                hit("listed cemeteries relabelled")
        elif s == "us_burial_reviews" and r.get("kind") == "review":
            t = r.get("name", "")
            t = re.sub(r"\s+", " ", t).strip()
            if re.match(r"Notice of (Inten|Inventory)", t, re.I):
                r["kind"] = "repatriation"
            elif re.search(r"Transfer or Reinterment", t, re.I):
                r["kind"] = "reinterment"
            if r["kind"] != "review":
                r["posture"], r["trigger"] = "redress", "law"
                r["status"] = "Notice published; claims window may be open"
                hit("NAGPRA notices relabelled")
        elif s == "tribal_comments":
            r["name"] = re.sub(r"^Objection filed: ", "Comment filed: ", r.get("name", ""))
        keep.append(r)

    new = sites()
    keep += new

    # One federal notice can arrive through two searches: keep the first.
    seen, uniq = set(), []
    for r in keep:
        if r.get("source") in ("nagpra_notices", "us_burial_reviews") and r.get("url"):
            if r["url"] in seen:
                hit("duplicate notices dropped")
                continue
            seen.add(r["url"])
        uniq.append(r)

    def count(f):
        c = {}
        for r in uniq:
            c[r.get(f)] = c.get(r.get(f), 0) + 1
        return c

    m = d.setdefault("_meta", {})
    m["count"] = len(uniq)
    m["geo_breakdown"], m["posture_breakdown"] = count("geo"), count("posture")
    m["kind_breakdown"], m["source_breakdown"] = count("kind"), count("source")
    m["checked"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if n:
        m["corrections"] = n
    d["records"] = uniq
    dump(FILE, d)
    if aside:
        dump(ASIDE, aside)
    print("corrections:", n)
    print("Wikidata sites, right categories:", len(new))
    print("records: %d in, %d out" % (len(rows), len(uniq)))


if __name__ == "__main__":
    main()
