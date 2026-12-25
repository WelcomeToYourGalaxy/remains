#!/usr/bin/env python3
"""Builds us_nps_places.json: where each museum or agency unit in National NAGPRA's tables is.

Run by hand when the tables gain a holder (harvest_registers.py prints the ones it could
not place). For each name it asks Wikidata for an item with exactly that English label or
alias, in the United States, with coordinates, inside the state the table gives. A name
such as "Univ. of X, Dept. of Y" is tried whole, then as "University of X". Nothing is
guessed: a name with no match, or with two different matches, is left out and the
harvester puts it at the middle of its state.

  python3 build_us_nps_places.py nps_rows.json      (rows saved from the two tables)
"""
import json, math, re, sys, time, urllib.parse, urllib.request

OUT = "us_nps_places.json"
UA = {"User-Agent": "WelcomeToYourGalaxy-remains/1.0 (+https://welcometoyourgalaxy.github.io/remains/)",
      "Accept": "application/sparql-results+json"}
ABBR = [(r"\bUniv\.", "University"), (r"\bDept\.?(?= )", "Department"), (r"\bCal\. State,", "California State University,"),
        (r"\bLab\.", "Laboratory"), (r" A and M ", " A&M ")]
UNIT = [(r" NHP and PRES$", " National Historical Park and Preserve"), (r" N PRES$", " National Preserve"),
        (r" NHP$", " National Historical Park"), (r" NHS$", " National Historic Site"),
        (r" NRRA$", " National River and Recreation Area"), (r" NWR$", " National Wildlife Refuge"),
        (r" NM$", " National Monument"), (r" NP$", " National Park"), (r" NF$", " National Forest"),
        (r" NHL$", "")]


# Read by hand: the label to ask Wikidata for when the rules below would miss it.
HAND = {"Mutter Museum, College of Physicians of Philadelphia": ("College of Physicians of Philadelphia", "parent"),
        "Robert S. Peabody Institute of Archaeology, Phillips Academy": ("Phillips Academy", "parent"),
        "SUNY, University at Buffalo": ("University at Buffalo", "institution"),
        "Univ. of Indianapolis, Archeology and Forensics Lab": ("University of Indianapolis", "parent"),
        "Columbia College, Yosemite Community College District": ("Columbia College", "institution"),
        "Montana State Univ., Bozeman, Dept. of Sociology": ("Montana State University", "parent"),
        "Univ. of Missouri, Columbia, Museum of Anthropology": ("University of Missouri", "parent")}


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def candidates(name):
    """Labels to try, most exact first, each with the level a match would mean."""
    n = clean(name)
    if n in HAND:
        return [HAND[n]]
    n = re.sub(r"\s*\(formerly[^)]*\)", "", n)
    n = re.sub(r",? Inc\.?$", "", n)
    fed = re.match(r"U\.S\. Dept\. of [A-Za-z]+, (.*)$", n)
    out = []
    if fed:
        parts = [p.strip() for p in fed.group(1).split(",")]
        unit = parts[-1] if len(parts) > 1 else ""
        if parts[0] == "Army COE" or parts[-2:-1] == ["Naval Air Station"] or not unit or unit == "All Areas" or len(parts) > 2 and "District" in parts[-2] + parts[1]:
            return []                       # a district or a whole department: no single place
        for pat, rep in UNIT:
            unit = re.sub(pat, rep, unit)
        out.append((unit, "unit"))
        return out
    for pat, rep in ABBR:
        n = re.sub(pat, rep, n)
    out.append((n, "institution"))
    if "," in n:
        bits = [b.strip() for b in n.split(",")]
        part = re.compile(r"Museum|Library|Institute|Laborator|School|Cent(?:er|re)|Collection|Survey|Office|"
                          r"Department|Division|Repository|State Park")
        if part.search(bits[-1]) and not bits[-1].startswith(("Department", "Division")):
            out.append((bits[-1], "institution"))        # the museum or lab named last
        out.append((", ".join(bits[:2]), "parent"))      # "University of X, Campus"
        out.append((bits[0] + " " + bits[1], "parent"))
        if part.search(bits[1]):                         # not when the second part is a campus:
            out.append((bits[0], "parent"))              # that could be the wrong town
    seen, uniq = set(), []
    for lab, lvl in out:
        if lab and lab not in seen and len(lab) > 5 and not re.match(r"Department of|Dept", lab):
            seen.add(lab)
            uniq.append((lab, lvl))
    return uniq


def sparql(q):
    """Wikidata limits heavy use (429, sometimes to one call a minute): wait and ask again."""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q})
    for i in range(12):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:
            print("   waiting:", str(e)[:60], flush=True)
            time.sleep(65)
    raise RuntimeError("Wikidata did not answer")


def lookup(labels):
    """label -> {(qid, lat, lng, state label, 1 if the label is the item's name)}."""
    hits = []
    labels = sorted(labels)
    for i in range(0, len(labels), 50):
        vals = " ".join('"%s"@en' % l.replace("\\", "").replace('"', '\\"') for l in labels[i:i + 50])
        q = """SELECT ?l ?item ?c ?main WHERE {
          VALUES ?l { %s }
          { ?item rdfs:label ?l . BIND(1 AS ?main) } UNION { ?item skos:altLabel ?l . BIND(0 AS ?main) }
          ?item wdt:P17 wd:Q30 ; wdt:P625 ?c .
        }""" % vals
        for b in sparql(q):
            m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", b["c"]["value"])
            if m:
                hits.append((b["l"]["value"], b["item"]["value"].rsplit("/", 1)[1],
                             round(float(m.group(2)), 4), round(float(m.group(1)), 4), int(b["main"]["value"])))
        print("  names: asked %d of %d" % (min(i + 50, len(labels)), len(labels)), flush=True)
        time.sleep(3)
    # which state each item found is in (Q35657 = U.S. state; Q61 = Washington, D.C.)
    state, items = {}, sorted({h[1] for h in hits})
    for i in range(0, len(items), 80):
        q = """SELECT ?item ?stl WHERE {
          VALUES ?item { %s }
          ?item wdt:P131* ?st . { ?st wdt:P31 wd:Q35657 } UNION { VALUES ?st { wd:Q61 } }
          ?st rdfs:label ?stl . FILTER(LANG(?stl) = "en")
        }""" % " ".join("wd:" + x for x in items[i:i + 80])
        for b in sparql(q):
            state.setdefault(b["item"]["value"].rsplit("/", 1)[1], set()).add(b["stl"]["value"])
        print("  states: asked %d of %d" % (min(i + 80, len(items)), len(items)), flush=True)
        time.sleep(3)
    got = {}
    for lab, q, la, ln, mn in hits:
        for st in state.get(q, ()):
            got.setdefault(lab, set()).add((q, la, ln, st, mn))
    return got


def km(a, b):
    return 111.2 * math.hypot(a[1] - b[1], (a[2] - b[2]) * math.cos(math.radians(a[1])))


def main():
    rows = json.load(open(sys.argv[1], encoding="utf-8"))
    holders = sorted(set((clean(r["Institution"]), r["State"].title().replace(" Of ", " of ")) for r in rows))
    cands = {h: candidates(h[0]) for h in holders}
    found = lookup({lab for c in cands.values() for lab, _ in c})
    places, missed = {}, []
    for (name, state), c in cands.items():
        hit = None
        for lab, lvl in c:
            here = {(q, la, ln, mn) for q, la, ln, st, mn in found.get(lab, ()) if st == state}
            if any(mn for _, _, _, mn in here):          # an item's own name beats an alias
                here = {h for h in here if h[3]}
            here = sorted(here, key=lambda h: int(h[0][1:]))
            # several items with the same name count only if they are the same place (5 km)
            if here and all(km(here[0], h) <= 5 for h in here):
                q, la, ln, _ = here[0]
                hit = [la, ln, lvl, q, lab]
                break
        if hit:
            places[name + " | " + state] = hit
        else:
            missed.append(name + " | " + state)
    try:
        states = json.load(open(OUT, encoding="utf-8")).get("states", {})
    except Exception:
        states = {}
    json.dump({"states": states, "_note": "Museum or agency unit -> [lat, lng, level, Wikidata item, label matched]. "
                        "Wikidata (CC0), matched by build_us_nps_places.py. level: institution = the "
                        "museum itself; parent = the university or body it belongs to; unit = the "
                        "park, forest, refuge or base.", "places": places},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("placed %d of %d" % (len(places), len(holders)))
    for m in missed:
        print("  no match:", m)


if __name__ == "__main__":
    main()
