#!/usr/bin/env python3
"""Official war-grave registers in Europe -> registers_sites.json.gz

Round 3 (December 2026). Each source below is an official register, published by the
government that keeps it, with a licence or terms that allow reuse, checked by hand.
Sources that were checked and refused are listed in SOURCES.md with the reason.

  cz_war_graves     Czech Ministry of Defence, central register of war graves
                    (Centrální evidence válečných hrobů), served by CENIA as a WFS.
                    About 16,000 places, each with the number of entries and a link to
                    the ministry's own page. The register holds graves and also places
                    of commemoration with no remains, and the feed does not say which,
                    so every mark is blurred to about 5 km (SOURCES.md, section 1).
                    The feed's links use evidencevh.army.cz, which now loses the record
                    on redirect; they are rewritten to evidencevh.mo.gov.cz.
  berlin_war_graves Berlin, "Begräbnisorte der Opfer von Krieg und Gewaltherrschaft":
                    the cemeteries in Berlin that hold graves of the victims of war and
                    tyranny, with the number of single and mass graves in each.
                    Datenlizenz Deutschland Zero 2.0. These are public cemeteries with
                    street addresses, so they are placed exactly, like the cemetery layer.
  fr_tombes_1870    France, Archives nationales: the files kept for every commune where
                    the state set up graves for soldiers killed in the war of 1870-71
                    (law of 4 April 1873). Licence Ouverte 2.0. The point is the commune
                    the file names, not the grave, and it is blurred all the same.

If a source cannot be reached, its last good copy is kept, so one failure never empties
the map. Run by .github/workflows/remains.yml before repair_records.py, which adds these
records to remains.json.gz.
"""
import gzip, json, os, re, time, urllib.parse, urllib.request

OUT = "registers_sites.json.gz"
UA = {"User-Agent": "WelcomeToYourGalaxy-remains/1.0 (+https://welcometoyourgalaxy.github.io/remains/)"}


def get(url, tries=3, timeout=180):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            print("  retry", i + 1, url[:90], e)
            time.sleep(10 * (i + 1))
    raise RuntimeError("unreachable: " + url)


def blur(v):
    """Snap to the centre of a 0.05-degree square, about 5 km: the map's existing blur."""
    return round((int(v / 0.05) + (0.5 if v >= 0 else -0.5)) * 0.05, 3)


def num(v):
    try:
        f = float(str(v).replace(",", "."))
        return int(f) if f == int(f) else None
    except (TypeError, ValueError):
        return None


def wfs(base, typename):
    q = urllib.parse.urlencode({"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature",
                                "TYPENAMES": typename, "OUTPUTFORMAT": "application/json",
                                "SRSNAME": "EPSG:4326"})
    return json.loads(get(base + "?" + q))["features"]


def cz_war_graves():
    out = []
    for f in wfs("https://gis.cenia.cz/geoserver/mo_valecne_hroby/wfs", "mo_valecne_hroby:valecne_hroby"):
        p, g = f.get("properties") or {}, f.get("geometry") or {}
        c = g.get("coordinates") or []
        if g.get("type") != "Point" or len(c) < 2:
            continue
        town, place = (p.get("Obec") or "").strip(), (p.get("Místo") or "").strip()
        name = "War graves, " + (town or "Czech Republic")
        if place and place.lower() != town.lower():
            name += " (" + place + ")"
        r = {"name": name[:220], "kind": "war-grave", "posture": "watch", "trigger": "unknown",
             "country": "Czech Republic", "region": town, "url": (p.get("Odkaz") or "").replace("evidencevh.army.cz", "evidencevh.mo.gov.cz"),
             "source": "cz_war_graves", "lat": blur(c[1]), "lng": blur(c[0]),
             "geo": "coarsened", "impact": 2}
        if num(p.get("Počet_hro")) is not None:
            r["graves"] = num(p.get("Počet_hro"))
        out.append(r)
    return group_by_square(out)


def group_by_square(rows):
    """Places blurred into the same 5 km square become one mark that lists them all.
    The Czech register has a war grave or memorial in almost every village: 16,000 blurred
    marks would cover the country in one solid layer and hide everything under it. Nothing
    is dropped: each place keeps its own name and link in the mark's list."""
    cells = {}
    for r in rows:
        cells.setdefault((r["lat"], r["lng"]), []).append(r)
    out = []
    for (lat, lng), rs in cells.items():
        if len(rs) == 1:
            out.append(rs[0])
            continue
        rs.sort(key=lambda r: r["name"])
        towns = []
        for r in rs:
            if r.get("region") and r["region"] not in towns:
                towns.append(r["region"])
        g = dict(rs[0])
        g["name"] = "War graves on the register, %d places%s" % (
            len(rs), (" in " + towns[0] + (" and nearby" if len(towns) > 1 else "")) if towns else "")
        g["region"] = ", ".join(towns[:6]) + (" and %d more" % (len(towns) - 6) if len(towns) > 6 else "")
        g["places"] = [[r["name"], r["url"]] for r in rs]
        n = [r["graves"] for r in rs if r.get("graves") is not None]
        if n:
            g["graves"] = sum(n)
        else:
            g.pop("graves", None)
        out.append(g)
    return out


def berlin_war_graves():
    out = []
    for f in wfs("https://gdi.berlin.de/services/wfs/okg", "okg:okg_1"):
        p, g = f.get("properties") or {}, f.get("geometry") or {}
        c = g.get("coordinates") or []
        if g.get("type") != "Point" or len(c) < 2:
            continue
        addr = ", ".join(x for x in [p.get("fhfstr"), " ".join(x for x in [p.get("fhfplz"), p.get("fhfort")] if x)] if x)
        r = {"name": (p.get("fhfname") or "Cemetery with war graves")[:220], "kind": "war-cemetery",
             "posture": "watch", "trigger": "unknown", "country": "Germany", "region": "Berlin",
             "url": "https://gdi.berlin.de/geonetwork/srv/api/records/7e4222be-77fe-3bb2-be09-34c9b2157ec5",
             "source": "berlin_war_graves", "lat": round(c[1], 5), "lng": round(c[0], 5),
             "geo": "exact", "impact": 2}
        if addr:
            r["address"] = addr
        if p.get("konf_lang"):
            r["actor"] = p["konf_lang"]                      # who runs the cemetery
        if num(p.get("f2")) is not None:
            r["graves"] = num(p.get("f2"))
        if num(p.get("f10")) is not None:
            r["mass_graves"] = num(p.get("f10"))
        out.append(r)
    return out


FR_WORDS = {"plan": "plan", "plans": "plans", "photographie": "photograph",
            "photographies": "photographs", "dessin": "drawing", "dessins": "drawings", "et": "and"}


def english(t):
    """The dataset's 'Détails' column: Plan, Photographie, Dessin, in any combination."""
    return re.sub(r"[A-Za-zéÉ]+", lambda m: FR_WORDS.get(m.group(0).lower(), m.group(0).lower()), t)


def fr_tombes_1870():
    meta = json.loads(get("https://www.data.gouv.fr/api/1/datasets/62b6885976485f1b15a1f84a/"))
    res = [x for x in meta["resources"] if (x.get("format") or "").lower() == "csv"]
    rid = res[0]["id"]
    out, page = [], "https://tabular-api.data.gouv.fr/api/resources/%s/data/?page_size=200" % rid
    while page:
        d = json.loads(get(page))
        for p in d.get("data", []):
            m = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", p.get("Coordonnées géographiques") or "")
            if not m:
                continue
            town = (p.get("Commune actuelle") or p.get("Commune ancienne") or "").strip()
            old = (p.get("Commune ancienne") or "").strip()
            name = "Military graves of 1870-71, " + town
            if old and old != town:
                name += " (filed as " + old + ")"
            r = {"name": name[:220], "kind": "war-grave", "posture": "watch", "trigger": "unknown",
                 "country": "France", "region": (p.get("Département") or "").strip(),
                 "url": p.get("URL de la notice") or meta.get("page", ""),
                 "source": "fr_tombes_1870", "lat": blur(float(m.group(1))), "lng": blur(float(m.group(2))),
                 "geo": "coarsened", "impact": 2, "year": 1870}
            bits = [x for x in [p.get("Cote du dossier") and "Archives nationales file " + p["Cote du dossier"],
                                p.get("Détails") and "the file holds: " + english(p["Détails"])] if x]
            if bits:
                r["desc"] = "; ".join(bits) + "."
            out.append(r)
        page = (d.get("links") or {}).get("next")
    return out


SOURCES = {"cz_war_graves": cz_war_graves, "berlin_war_graves": berlin_war_graves,
           "fr_tombes_1870": fr_tombes_1870}


def main():
    old = []
    if os.path.exists(OUT):
        with gzip.open(OUT, "rt", encoding="utf-8") as f:
            old = json.load(f)
    rows = []
    for name, fn in SOURCES.items():
        prev = [r for r in old if r.get("source") == name]
        try:
            new = fn()
        except Exception as e:
            print("%-18s FAILED (%s) -- keeping %d from the last good copy" % (name, e, len(prev)))
            rows += prev
            continue
        if len(new) < 0.7 * len(prev):
            print("%-18s returned %d, far fewer than %d -- keeping the last good copy" % (name, len(new), len(prev)))
            rows += prev
            continue
        print("%-18s %6d" % (name, len(new)))
        rows += new
    rows.sort(key=lambda r: (r["source"], r.get("url", ""), r["name"], r["lat"], r["lng"]))
    with open(OUT, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as z:
        z.write(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    print("registers:", len(rows))


if __name__ == "__main__":
    main()
