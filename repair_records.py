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

6. COUNTRY. Records the harvest left without a country (mostly OpenStreetMap entries) get
   one from their coordinates, using country_shapes.json.gz (Natural Earth outlines from
   world-atlas, with each country named as Wikidata names it).

7. HAND-CHECKED CASES. remains_use.json holds cases of bodies and bones taken for science
   or display, each written and checked by hand against its sources. They are added here
   so the daily harvest never drops them.

8. OFFICIAL REGISTERS. registers_sites.json.gz, written by harvest_registers.py, holds
   official war-grave registers from Europe (round 3) and official decisions from Latin
   America (round 4: Chile's monuments council minutes, Mexico's INAH rescue digs).
   They are added here. Any record of
   a kind that is itself a grave (BLUR_KINDS) is blurred again here, whatever its source.
"""
import datetime, gzip, json, os, re, time, urllib.parse, urllib.request

FILE = os.environ.get("REMAINS_FILE", "remains.json.gz")
SITES = "wikidata_sites.json.gz"
ASIDE = "remains_set_aside.json.gz"
HEADERS = {"User-Agent": "research-script/1.0", "Accept": "application/sparql-results+json"}

# category number: (kind, plain name, blur the location?, source)
# To add a category: add one line here, then give its kind a label (KIND_LABEL) and a
# popup (explain) in index.html. Each number was looked up on wikidata.org.
# Blurred to about 5 km, under the map's placement policy (SOURCES.md, section 1):
# anything that is itself, or may well be, a burial place. That is mass graves and
# plague pits, ossuaries, catacombs, former cemeteries, paupers' and slave burial
# grounds, and the sites of massacres and executions, where the dead were often buried.
# Not blurred: camps and institutions (placed like the residential schools already on
# the map) and war cemeteries (signposted public cemeteries, like the cemetery layer).
B, K, I = "wikidata_burials", "wikidata_killings", "wikidata_institutions"
CLASSES = {  # an item in two categories is kept under the first: specific ones come first
    "Q2073075":   ("mass-grave", "plague pit", True, B),
    "Q734271":    ("mass-grave", "mass grave", True, B),
    "Q255595":    ("ossuary", "ossuary", True, B),
    "Q658645":    ("ossuary", "charnel house", True, B),
    "Q177716":    ("massacre", "pogrom", True, K),
    "Q3199915":   ("massacre", "massacre", True, K),
    "Q2151479":   ("execution-site", "execution site", True, K),
    "Q153813":    ("camp", "extermination camp", False, K),
    "Q328468":    ("camp", "Nazi concentration camp", False, K),
    "Q152081":    ("camp", "concentration camp", False, K),
    "Q1070290":   ("camp", "prisoner-of-war camp", False, K),
    "Q5996900":   ("camp", "internment camp", False, K),
    "Q1241568":   ("war-cemetery", "war cemetery", False, B),
    "Q1707610":   ("war-cemetery", "war cemetery", False, B),
    "Q105197922": ("pauper-burial", "slave cemetery", True, B),
    "Q859551":    ("pauper-burial", "potter's field", True, B),
    "Q21751045":  ("removed-ground", "former cemetery", True, B),
    "Q172896":    ("catacombs", "catacombs", True, B),
    "Q945507":    ("institution", "Canadian Indian residential school", False, I),
    "Q2096204":   ("institution", "American Indian boarding school", False, I),
    "Q5056369":   ("institution", "industrial school", False, I),
    "Q1346041":   ("institution", "Magdalene asylum (laundry)", False, I),
    "Q1406569":   ("care-institution", "leper colony", False, I),
    "Q628155":    ("care-institution", "workhouse", False, I),
    "Q160645":    ("care-institution", "orphanage", False, I),
    "Q210999":    ("care-institution", "psychiatric hospital", False, I),
}
# Sub-categories (round 11, item 13). Wikidata files many items under a narrower category
# than the ones above. Each line: sub-category number -> (the category above it is read
# with, its plain name). The record keeps the parent's kind and name, so the popup stays
# the same, and shows the narrower name as well (field `subcls`). Each was looked up on
# wikidata.org (P279 chain checked) and its items read before it was added. Left out on
# purpose, with reasons, in SOURCES.md "Round 11, item 13".
SUBCLASSES = {
    "Q5104305":   ("Q734271",  "cholera pit"),
    "Q57083925":  ("Q734271",  "polyandrion (ancient mass grave of war dead)"),
    "Q21175615":  ("Q3199915", "school massacre"),
    "Q124612203": ("Q3199915", "massacre of civilians"),
    "Q5533440":   ("Q3199915", "genocidal massacre"),
    "Q1492017":   ("Q2151479", "gallows hill"),
    "Q104901283": ("Q2151479", "Nazi \u201ceuthanasia\u201d killing centre"),
    "Q687191":    ("Q2151479", "scaffold"),
    "Q1340590":   ("Q2151479", "killing field"),
    "Q137805406": ("Q2151479", "hanging tree"),
    "Q55118208":  ("Q328468",  "internment camp for Roma and Sinti"),
    "Q15644358":  ("Q328468",  "Nazi labour camp"),
    "Q678820":    ("Q328468",  "youth concentration camp"),
    "Q125852444": ("Q328468",  "Nazi forced-labour site"),
    "Q1719244":   ("Q152081",  "subcamp"),
    "Q461741":    ("Q152081",  "NKVD special camp"),
    "Q2432369":   ("Q152081",  "Japanese internment camp in the Dutch East Indies"),
    "Q37501518":  ("Q152081",  "Japanese-American incarceration camp"),
    "Q728934":    ("Q152081",  "black site"),
    "Q15732640":  ("Q152081",  "North Korean prison camp (kyo-hwa-so)"),
    "Q83859074":  ("Q152081",  "women's camp"),
    "Q141902137": ("Q152081",  "British concentration camp"),
    "Q708586":    ("Q1070290", "Stalag"),
    "Q3089253":   ("Q1070290", "Frontstalag"),
    "Q469364":    ("Q1070290", "Oflag"),
    "Q23785728":  ("Q1070290", "German navy prisoner-of-war camp"),
    "Q2935245":   ("Q5996900", "internment camp in France"),
    "Q142410592": ("Q5996900", "Xinjiang re-education facility (tier 1)"),
    "Q142410603": ("Q5996900", "Xinjiang re-education facility (tier 2)"),
    "Q142416785": ("Q5996900", "Xinjiang re-education facility (tier 4)"),
    "Q142311841": ("Q5996900", "Ilag (German camp for interned civilians)"),
    "Q14750991":  ("Q1707610", "Commonwealth War Graves Commission cemetery"),
    "Q19951362":  ("Q1707610", "French national war cemetery (n\u00e9cropole nationale)"),
    "Q135476985": ("Q1707610", "grave of a soldier of the 1453 conquest of Istanbul"),
    "Q1516659":   ("Q1707610", "United States national cemetery"),
    "Q25377388":  ("Q1707610", "military plot in a town cemetery (carr\u00e9 militaire)"),
    "Q133040655": ("Q1707610", "military cemetery in Israel"),
    "Q66424110":  ("Q1707610", "military ossuary-shrine"),
    "Q97367384":  ("Q1707610", "French military cemetery abroad"),
    "Q58485216":  ("Q1707610", "foreign military cemetery kept by France"),
    "Q56250229":  ("Q1707610", "foreign war cemetery in Ukraine"),
    "Q2305029":   ("Q1707610", "Soviet war cemetery in Germany"),
    "Q11421213":  ("Q1406569", "national Hansen's disease sanatorium (Japan)"),
    "Q5442725":   ("Q628155",  "female factory (convict women's workhouse)"),
    "Q3644180":   ("Q160645",  "orphanage hospital"),
    "Q12156440":  ("Q160645",  "casa de misericordia (poorhouse and orphanage)"),
    "Q5474633":   ("Q160645",  "foundling hospital"),
    "Q25447442":  ("Q160645",  "baby home (dom rebyonka)"),
    "Q1516931":   ("Q210999",  "lunatic asylum"),
    "Q7164193":   ("Q210999",  "Pennsylvania state hospital"),
    "Q2539416":   ("Q210999",  "forensic psychiatric centre"),
    "Q3886617":   ("Q210999",  "prison psychiatric hospital"),
}
REBUILT = {B, K, I}
# Places Wikidata says commemorate (P547) an event that is a massacre or a genocide.
# Memorials are built to be visited, so they are not blurred.
MEMORIALS = """SELECT ?x ?xLabel ?c ?coLabel ?adLabel ?evLabel WHERE {
  VALUES ?k { wd:Q3199915 wd:Q41397 }
  ?ev wdt:P31/wdt:P279* ?k . ?x wdt:P547 ?ev ; wdt:P625 ?c .
"""
BAD = {"wikidata_graves", "institution_investigations"}
# Sources taken off the map. Old rows are dropped here so a cached copy cannot bring them back.
# propublica_holdings (retired 2026-12-24): replaced by us_nps_nagpra, the government's own tables.
RETIRED = {"propublica_holdings"}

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
    sub_of = {}
    for s, (p, _) in SUBCLASSES.items():
        sub_of.setdefault(p, []).append(s)
    jobs = [(q, v, "SELECT ?x ?xLabel ?c ?coLabel ?adLabel ?t ?dead ?k WHERE { "
                   "VALUES ?k { %s } ?x wdt:P31 ?k ; wdt:P625 ?c ."
                   % " ".join("wd:" + k for k in [q] + sub_of.get(q, [])))
            for q, v in CLASSES.items()]
    jobs.append(("P547", ("memorial", "memorial to a massacre or genocide", False, B), MEMORIALS))
    for q, (kind, label, coarse, source), head in jobs:
        rows = sparql(head + """
          OPTIONAL { ?x wdt:P17 ?co . FILTER NOT EXISTS { ?co wdt:P576 ?gone } }
          OPTIONAL { ?x wdt:P131 ?ad }
          OPTIONAL { ?x wdt:P585|wdt:P580|wdt:P571 ?t }
          OPTIONAL { ?x wdt:P1120 ?dead }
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
                 "source": source,
                 "lat": blur(lat) if coarse else round(lat, 4),
                 "lng": blur(lng) if coarse else round(lng, 4),
                 "geo": "coarsened" if coarse else "exact", "impact": 3, "wd": q}
            k = g("k").rsplit("/", 1)[-1]
            if k in SUBCLASSES:
                r["subcls"] = SUBCLASSES[k][1]
            if g("evLabel") and not re.fullmatch(r"Q\d+", g("evLabel")):
                r["event"] = g("evLabel")[:160]
            # When it happened (massacres) or began (camps, institutions): the year only.
            yr = re.match(r"(-?\d{1,4})-", g("t"))
            if yr:
                r["year"] = int(yr.group(1))
            if re.fullmatch(r"\d+(\.0+)?", g("dead")):
                r["deaths"] = int(float(g("dead")))
            out[qid] = {k: v for k, v in r.items() if v not in ("", None)
                        and not (k in ("country", "region") and re.fullmatch(r"Q\d+", str(v)))}
        print("  %-11s %-36s %5d" % (q, label, sum(r["cls"] == label for r in out.values())))
        time.sleep(10)        # Wikidata limits heavy use: space the queries out
    return list(out.values())


SHAPES = "country_shapes.json.gz"
REGISTERS = "registers_sites.json.gz"
REGISTER_SOURCES = {"cz_war_graves", "berlin_war_graves", "fr_tombes_1870",
                    "cl_cmn_actas", "mx_inah_salvamentos", "za_sahra_notices", "il_hadashot",
                    "nz_tepapa_repatriations", "jp_ainu_remains", "au_wa_s18", "au_qld_chmp",
                    "au_sa_s23", "au_arts_returns", "au_arts_domestic", "us_nps_nagpra", "jp_nabunken",
                    "tr_koruma_kurullari", "cz_mo_decisions"}
BLUR_KINDS = {"war-grave", "mass-grave", "pauper-burial", "catacombs"}


def registers():
    """Official registers (harvest_registers.py). Empty if the file is missing."""
    return load(REGISTERS) if os.path.exists(REGISTERS) else []
CURATED = "remains_use.json"


def _inside(x, y, ring):
    c = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def country_finder():
    """Returns a function (lat, lng) -> country name, or '' if it lies in no country.
    A point just off a coast (within about 25 km) takes the nearest country."""
    if not os.path.exists(SHAPES):
        return lambda lat, lng: ""
    shapes = []
    for s in load(SHAPES):
        for p in s["polys"]:
            xs = [q[0] for q in p[0]]
            ys = [q[1] for q in p[0]]
            shapes.append((s["name"], (min(xs), min(ys), max(xs), max(ys)), p))

    def find(lat, lng):
        for name, (x0, y0, x1, y1), p in shapes:
            if x0 <= lng <= x1 and y0 <= lat <= y1 and _inside(lng, lat, p[0]) \
                    and not any(_inside(lng, lat, h) for h in p[1:]):
                return name
        best, bd = "", 0.25 ** 2
        for name, (x0, y0, x1, y1), p in shapes:
            if x0 - .25 <= lng <= x1 + .25 and y0 - .25 <= lat <= y1 + .25:
                for qx, qy in p[0]:
                    d = (qx - lng) ** 2 + (qy - lat) ** 2
                    if d < bd:
                        best, bd = name, d
        return best
    return find


def curated():
    """Hand-checked cases (remains_use.json). Each carries its own popup text."""
    if not os.path.exists(CURATED):
        return []
    with open(CURATED, encoding="utf-8") as f:
        d = json.load(f)
    out = []
    for r in d["records"]:
        r = dict(r)
        if r.get("group"):                  # cases that share one text
            r["say"] = d["groups"][r["group"]]
        out.append(r)
    return out


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def dump(path, obj):
    with open(path, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as z:
        z.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def sites():
    old = load(SITES) if os.path.exists(SITES) else []
    # Refetched on Mondays: these categories change slowly and Wikidata limits heavy use.
    # Also refetched at once when a category has been added to CLASSES since the last copy.
    have = {r.get("wd") for r in old}
    new_cat = any(q not in have for q in CLASSES)
    force = os.environ.get("REFRESH_WIKIDATA") == "1"     # set by hand to refetch now
    if old and datetime.date.today().weekday() != 0 and not new_cat and not force:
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
        if s in RETIRED:
            hit("retired source dropped")
            continue
        if s in REBUILT or s in REGISTER_SOURCES or s == "curated_remains_use":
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
    coarse = {q for q, v in CLASSES.items() if v[2]}
    for r in new:
        if r.get("wd") in coarse and r.get("geo") != "coarsened":
            r["lat"], r["lng"], r["geo"] = blur(r["lat"]), blur(r["lng"]), "coarsened"
            hit("Wikidata place blurred by category")
    keep += new
    regs = registers()
    for r in regs:
        if r.get("kind") in BLUR_KINDS and r.get("geo") != "coarsened":
            r["lat"], r["lng"], r["geo"] = blur(r["lat"]), blur(r["lng"]), "coarsened"
            hit("register place blurred by kind")
    keep += regs
    cases = curated()
    keep += cases

    find = country_finder()
    for r in keep:
        if not r.get("country") and isinstance(r.get("lat"), (int, float)) \
                and isinstance(r.get("lng"), (int, float)):
            c = find(r["lat"], r["lng"])
            if c:
                r["country"] = c
                hit("country filled in from coordinates")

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
    print("official registers:", len(regs))
    print("hand-checked cases:", len(cases))
    print("records: %d in, %d out" % (len(rows), len(uniq)))


if __name__ == "__main__":
    main()
    # Last step: write the small start file and the detail files the map loads
    # (see split_records.py). A failure here must not lose the harvest: the map
    # falls back to remains.json.gz when the split files are missing or stale.
    try:
        import split_records
        split_records.main(FILE)
    except Exception as e:
        print("split_records failed:", e)
    # Then the world-view file for the map's construction layer, made from the
    # sibling Live Global Project Map's harvest (see build_construction.py). If
    # that map cannot be read, yesterday's file stays.
    try:
        import build_construction
        build_construction.main()
    except Exception as e:
        print("build_construction failed:", e)
