#!/usr/bin/env python3
"""Czech Ministry of Defence, annual reports on the care of war graves: the section
"Správní řízení související s péčí o válečné hroby" (administrative proceedings).

Each report lists, place by place, what the ministry decided that year on requests to
set up, move, change or remove a war grave (Act 122/2004 Sb., section 3(2)). In Czech
law a "war grave" is a grave with remains or a place of remembrance (plaque, memorial).

This script reads the report PDFs and writes cz_mo_decisions.json, which
harvest_registers.py (cz_mo_decisions) turns into map records. It is run by hand when a
new report comes out; the daily job only reads the JSON.

  pip install pdfplumber
  python3 build_cz_mo_decisions.py FOLDER      # FOLDER holds 2023.pdf, 2024.pdf, ... and two
                                               # Wikidata lists saved as TSV (see below)

wd_obce.tsv, every Czech municipality (query.wikidata.org/sparql, Accept: text/tab-separated-values):
  SELECT ?i ?l ?c ?pl WHERE { ?i wdt:P31 wd:Q5153359 ; rdfs:label ?l ; wdt:P625 ?c . FILTER(LANG(?l)="cs")
    OPTIONAL { ?i wdt:P131 ?p . ?p wdt:P31 wd:Q548611 ; rdfs:label ?pl . FILTER(LANG(?pl)="cs") } }
wd_ku.tsv, every Czech cadastre:
  SELECT ?i ?l ?c ?pl WHERE { ?i wdt:P31 wd:Q20871353 ; rdfs:label ?l ; wdt:P625 ?c . FILTER(LANG(?l)="cs")
    OPTIONAL { ?i wdt:P131 ?p . ?p rdfs:label ?pl . FILTER(LANG(?pl)="cs") } }

To add a year: download the PDF from https://valecnehroby.mo.gov.cz/metodiky-dokumenty-publikace,
add an entry to REPORTS with its address, the pages of the section and its fonts (the
script prints the fonts of a page range with --fonts YEAR FIRST LAST), run, then READ the
output: every entry that speaks of remains must be checked by eye and, if remains are
lifted, moved or reburied, given a line in HAND.

The 2022 report is a scan (pictures of pages, no text). This script does not read it:
its 25 decisions are in cz_mo_2022.json, read from the scan by machine and by eye on
25 December 2026, and are merged in when this script writes its output.
"""
import json, os, re, sys, collections

REPORTS = {
    "2023": dict(
        url="https://valecnehroby.mo.gov.cz/sites/valecnehroby/files/2024-10/V%C3%BDro%C4%8Dn%C3%AD%20zpr%C3%A1va%202023%20-%202.pdf",
        pages=(22, 37), stop=[],
        section=[("BookAntiqua-Bold", 20.0)], place=[("BookAntiqua-Bold", 16.0)], sub=[],
        body=[("BookAntiqua", 9.0), ("BookAntiqua-SC700", 6.3), ("BookAntiqua-SC700", 9.0),
              ("BookAntiqua-Bold", 9.0)]),
    "2024": dict(
        url="https://valecnehroby.mo.gov.cz/sites/valecnehroby/files/2025-10/Vyrocni_zprava_2024_valecne_hroby_CZ.pdf",
        pages=(18, 33), stop=[("KatarineSemiBold", 20.0)],
        section=[("KatarineSemiBold", 16.0)], place=[("KatarineSemiBold", 12.0)],
        sub=[("KatarineSemiBold", 9.0)], body=[("Katarine", 9.0), ("Katarine-Italic", 9.0)]),
    "2025": dict(
        url="https://valecnehroby.mo.gov.cz/sites/valecnehroby/files/2026-09/275-26_V%C3%BDro%C4%8Dn%C3%AD%20zpr%C3%A1va%202025%20-%20V%C3%A1le%C4%8Dn%C3%A9%20hroby.pdf",
        pages=(30, 54), stop=[("Impact", 36.0)],
        section=[("Impact", 26.0)], place=[("Impact", 16.0)],
        sub=[("OpenSans-Semibold", 9.0)], body=[("OpenSans", 9.0)]),
}

# Entries read by eye where the dead themselves are lifted, moved or reburied.
# (year, heading) -> kind. Everything else stays "war-grave".
HAND = {
    ("2023", "Olešnice"): "exhumation",       # removal of four soldiers' graves refused until the remains are exhumed
    ("2023", "Miroslav", "returned"): "exhumation",   # urns with airmen's ashes to move to the cemetery; sent back
    ("2024", "Městská část Praha 6 – Břevnov"): "exhumation",   # remains to a new ossuary, for a boiler house
    ("2024", "Náchod"): "exhumation",         # grave with remains moved 20 m for the I/33 bypass
    ("2024", "Hlučín"): "reinterment",        # remains found at Darkovice buried in an existing grave
    ("2025", "MČ Praha 3 – Pravoslavný Chrám Zesnutí přesvaté Bohorodice"): "exhumation",  # remains lifted for repair and study
    ("2025", "Sobůlky"): "exhumation",        # grave opened, remains sorted, one soldier reburied
}

REMAINS = re.compile(r"ostatk|ostatc|hromadn|exhum|pohřben|pochov|\burn[ayou]?\b|kosterní|osári|kostnic", re.I)


def toks(path, pages):
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for pn in pages:
            for w in pdf.pages[pn - 1].extract_words(use_text_flow=True, x_tolerance=1.5,
                                                    extra_attrs=["fontname", "size"]):
                out.append((pn, w["fontname"].split("+")[-1], round(w["size"], 1), w["text"]))
    return out


def clean(s, year):
    s = re.sub(r"\b\d{1,3} Výroční zpráva %s\b|\bVýroční zpráva %s \d{1,3}\b" % (year, year), " ", s)
    s = re.sub(r"\s?\u2011\s?", "-", s.replace("\u00ac", "").replace("\u00ad", ""))
    s = re.sub(r"(\w) ?- (?=[a-záčďéěíňóřšťúůýž])", r"\1", s)        # a word split at a line end
    s = re.sub(r"(CZE\d{4})- ?-(\d)", r"\1-\2", s)
    s = re.sub(r"\s+([,.;:)“])", r"\1", s)
    s = re.sub(r"([(„])\s+", r"\1", s)
    s = re.split(r"Účast na stavebním řízení", s)[0]
    return re.sub(r"\s+", " ", s).strip()


def parse(year, path):
    c = REPORTS[year]
    T = toks(path, range(c["pages"][0], c["pages"][1] + 1))
    ent, sec, sub, cur, last = [], "", "", None, None

    def cls(f, s):
        for k in ("stop", "section", "place", "sub", "body"):
            if (f, s) in c[k]:
                return k
    for pn, f, s, t in T:
        k = cls(f, s)
        if k is None:
            continue
        if k == "stop":
            if ent:
                break                     # the next chapter (Kontrolní činnost)
            continue
        if k == "section":
            if last != "section":
                sec, sub, cur = "", "", None
            sec = (sec + " " + t).strip()
        elif k == "sub":
            if last != "sub":
                sub, cur = "", None
            sub = (sub + " " + t).strip()
        elif k == "place":
            if last != "place" or cur is None or cur["text"]:
                cur = {"year": year, "section": sec, "sub": sub, "place": "", "text": [], "page": pn}
                ent.append(cur)
            cur["place"] = (cur["place"] + " " + t).strip()
        else:
            if cur is not None:
                cur["text"].append(t)
        last = k
    for e in ent:
        e["text"] = clean(" ".join(e["text"]), year)
        e["place"] = re.sub(r"\s*\u2011\s*", "-", e["place"]).strip()
    return [e for e in ent if e["place"] and e["text"]]


def category(e):
    """What was asked, from the headings the entry stands under."""
    h = (e["sub"] + " | " + e["section"]).lower()
    first = e["sub"].lower() if re.search(r"přemístěním a|zrušením|zřízením", e["sub"].lower()) else h
    for words, cat in (("přemístěním a", "move-change"), ("přemístění a provedení", "move-change"),
                       ("vrácené k doplnění", "returned"), ("zrušením", "removal"),
                       ("zřízením", "new"), ("jiné změny", "change"), ("jinou změnu", "change"),
                       ("přemístěním", "move"), ("ostatní", "other")):
        if words in first:
            return cat
    for words, cat in (("vrácené k doplnění", "returned"), ("zrušením", "removal"),
                       ("přemístěním a", "move-change"), ("zřízením", "new"), ("jiné změny", "change"),
                       ("přemístěním", "move"), ("ostatní", "other")):
        if words in h:
            return cat
    return "other"


def decision(e, cat):
    sub, t = e["sub"].lower(), e["text"]
    head = t[:260].lower()
    if cat == "returned":
        return "sent back for more information"
    if "souhlas s přemístěním a nesouhlas" in sub:
        return "move approved, change refused"
    if "není příslušný" in sub:
        return "not the owner, so could not ask"
    if "nejedná" in sub or "není třeba souhlas" in t.lower():
        return "no consent needed"
    if "nebyl vydán" in sub or re.search(r"nevydalo\b", head):
        return "refused"
    if cat == "other":
        return ""
    if re.search(r"dodatečn", t.lower()) and cat in ("new", "removal"):
        return "approved after the fact"
    return "approved"


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def blur(v):
    return round((int(v / 0.05) + (0.5 if v >= 0 else -0.5)) * 0.05, 3)


def gazetteer(path):
    """A Wikidata list saved as TSV (item, Czech label, point, what it lies in):
    name -> [(lat, lng, lies in)]."""
    out = collections.defaultdict(list)
    for ln in open(path, encoding="utf-8").read().split("\n")[1:]:
        f = ln.split("\t")
        m = re.search(r"Point\(([\d.-]+) ([\d.-]+)\)", f[2]) if len(f) > 2 else None
        if m:
            unq = lambda x: re.sub(r'^"(.*)"@cs$', r"\1", x)
            out[norm(unq(f[1]))].append((float(m.group(2)), float(m.group(1)), unq(f[3]) if len(f) > 3 else ""))
    return out


def centre(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


# Not found by the rules below. Coordinates are Wikidata's for the item named; 25 December 2026.
EXTRA = {
    ("2025", "Bohuslavice nad Úpou"): (50.55, 15.983, "Trutnov"),  # Q110726563, a cadastre of Trutnov
}
# Placed nowhere: the heading matches one village (Hodějovice, part of Pelhřimov), but the
# register number in the text (CZE6215-...) belongs to another region, so the two disagree.
DOUBT = {("2025", "Hodějovice")}
# Read by eye: the text says this is upkeep, which needs no consent.
DECIDED = {("2023", "Městská část Praha 3", "change"): "no consent needed"}
NAME = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][\w-]*(?: (?:(?:nad|pod|u|v|na|ve) )?[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ0-9][\w-]*)*"


def clusters(pts):
    cl = []
    for p in pts:
        for c in cl:
            if abs(c[0][0] - p[0]) < 0.12 and abs(c[0][1] - p[1]) < 0.12:
                c.append(p)
                break
        else:
            cl.append([p])
    return cl


def pick(pts, near):
    """One place, or None when the name is shared by places far apart and nothing says
    which is meant. near: where other decisions with the same regional number (the
    first two digits after CZE) were placed."""
    cl = clusters(pts)
    if len(cl) == 1:
        return cl[0]
    if near:
        d = sorted((abs(centre(c)[0] - near[0]) + abs(centre(c)[1] - near[1]) * 0.65, i) for i, c in enumerate(cl))
        if d[0][0] < 0.9 and d[1][0] > d[0][0] * 2:
            return cl[d[0][1]]
    return None


def locate(e, ob, ku, near=None):
    """-> (lat, lng, name, level). Only names the entry itself gives, matched whole
    against Wikidata's lists of Czech municipalities (ob) and cadastres (ku)."""
    if (e["year"], e["place"]) in DOUBT:
        return None
    if (e["year"], e["place"]) in EXTRA:
        la, ln, name = EXTRA[(e["year"], e["place"])]
        return la, ln, name, "cadastre"
    t = e["text"]
    om = re.search(r"\bobec (" + NAME + ")", t)
    town = re.sub(r"\s+\d+$", "", om.group(1)).strip() if om else ""
    for m in re.finditer(r"(?:katastrální(?:m|ho)? území|k\. ?ú\.) (" + NAME + ")", t):
        words = m.group(1).split()
        for n in range(len(words), 0, -1):
            pts = ku.get(norm(" ".join(words[:n])))
            if not pts:
                continue
            same = [p for p in pts if town and norm(p[2]).startswith(norm(town))]
            if n < len(words) and not same:
                continue                 # a shortened name counts only inside the town named
            got = pick(same or pts, near)
            if got:
                la, ln = centre(got)
                return la, ln, town or " ".join(words[:n]), "cadastre"
            break
    head = re.sub(r"^(?:Městská část|MČ|Letiště)\s+", "", e["place"])
    cands = [town] + [x.strip() for x in re.split(r"\s+[–-]\s+|,", head)]
    cands += [re.sub(r"\s+\d+$", "", x) for x in cands]
    for table, level in ((ob, "municipality"), (ku, "cadastre")):
        for name in [c for c in cands if c]:
            got = pick(table[norm(name)], near) if norm(name) in table else None
            if got:
                la, ln = centre(got)
                return la, ln, name, level
    return None


CAT_SAY = {"new": "A new war grave or memorial", "move": "Moving a war grave or memorial",
           "change": "Changing a war grave or memorial", "move-change": "Moving and changing a war grave or memorial",
           "removal": "Removing a war grave or memorial", "returned": "A request about a war grave",
           "other": "A ruling about a war grave or memorial"}


def main(folder):
    ob = gazetteer(os.path.join(folder, "wd_obce.tsv"))
    ku = gazetteer(os.path.join(folder, "wd_ku.tsv"))
    ents = [e for year in sorted(REPORTS) for e in parse(year, os.path.join(folder, year + ".pdf"))]
    for e in ents:
        e["numbers"] = sorted(set(re.sub(r"\s", "", x) for x in re.findall(r"CZE ?\d{4}-\d+", e["text"])))
        e["loc"] = locate(e, ob, ku)
    # Second pass for names shared by several villages: the first two digits of a
    # register number are the region, so other decisions with the same digits show
    # which part of the country is meant.
    by_region = collections.defaultdict(list)
    for e in ents:
        if e["loc"] and e["numbers"]:
            by_region[e["numbers"][0][3:5]].append(e["loc"][:2])
    prague = centre(ob["praha"])
    out, unplaced = [], []
    for e in ents:
        year, cat = e["year"], category(e)
        if not e["loc"] and e["numbers"] and by_region.get(e["numbers"][0][3:5]):
            e["loc"] = locate(e, ob, ku, centre(by_region[e["numbers"][0][3:5]]))
        loc = e["loc"]
        if not loc:
            unplaced.append((year, e["place"]))
            loc = (prague[0], prague[1], "", "none")
        kind = HAND.get((year, e["place"], cat)) or HAND.get((year, e["place"])) or "war-grave"
        if (year, e["place"]) == ("2023", "Miroslav") and cat != "returned":
            kind = "war-grave"
        out.append({"year": year, "page": e["page"], "place": e["place"], "town": loc[2], "level": loc[3],
                    "lat": blur(loc[0]), "lng": blur(loc[1]), "asked": cat,
                    "decided": DECIDED.get((year, e["place"], cat), decision(e, cat)), "kind": kind,
                    "remains": bool(REMAINS.search(e["text"])), "numbers": e["numbers"],
                    "building": bool(re.search(r"výstavb|stavb[ayu]|demolic|rekonstrukc|obchvat|silnic|novostavb|revitaliz", e["text"], re.I)),
                    "text": e["text"][:900] + ("…" if len(e["text"]) > 900 else "")})
    reports = {y: REPORTS[y]["url"] for y in sorted(REPORTS)}
    if os.path.exists("cz_mo_2022.json"):          # the scanned year, read separately
        y22 = json.load(open("cz_mo_2022.json", encoding="utf-8"))
        out = y22["decisions"] + out
        reports = dict({"2022": y22["url"]}, **reports)
    doc = {"page": "https://valecnehroby.mo.gov.cz/metodiky-dokumenty-publikace",
           "reports": reports,
           "read": __import__("datetime").date.today().isoformat(),
           "note": "Written by build_cz_mo_decisions.py from the ministry's annual reports. Do not edit by hand. The 2022 entries come from cz_mo_2022.json (read from a scan), which the script merges in.",
           "decisions": out}
    json.dump(doc, open("cz_mo_decisions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d decisions written; %d with no place found (mark at Prague): %s" % (len(out), len(unplaced), unplaced))
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--fonts":
        y, a, b = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        c = collections.Counter((f, s) for _, f, s, _ in toks(y + ".pdf", range(a, b + 1)))
        for k, v in c.most_common(12):
            print(k, v)
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else ".")
