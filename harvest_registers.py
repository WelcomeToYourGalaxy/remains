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

Round 4 (December 2026), Latin America:

  cl_cmn_actas      Chile, Consejo de Monumentos Nacionales: the minutes (actas) of every
                    council session it publishes, 1935 to now. Each numbered item is one
                    case and the council's decision on it. Items that name human remains,
                    burials, graves or cemeteries are kept, and classified by their own
                    wording. Items about the dictatorship's victims or the disappeared are
                    left out by rule (no searches for the disappeared on this map). Placed
                    at the centre of the comuna the item names (cl_comunas.json, from
                    Wikidata), else the capital of the region it names, else the council
                    in Santiago. The minutes are PDFs; only those not read before are
                    downloaded (registers_read.json), so a daily run reads a few at most.
                    Needs pdftotext (poppler-utils), installed by remains.yml.
  mx_inah_salvamentos
                    Mexico, INAH, Dirección de Salvamento Arqueológico: the list of rescue
                    digs it has carried out, published on datos.inah.gob.mx. Placed at the
                    capital of the state named. Could not be reached from the build
                    workspace; written to the published data dictionary.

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


# ---------------------------------------------------------------------------
# CHILE -- Consejo de Monumentos Nacionales, session minutes
# ---------------------------------------------------------------------------
CMN = "https://www.monumentos.gob.cl"
READ = "registers_read.json"            # which minutes have been read already
CL_COMUNAS = "cl_comunas.json"          # comuna -> [name, lat, lng], Wikidata (CC0)
CL_REGION_CAPITAL = {                   # region -> its capital, a comuna in CL_COMUNAS
    "arica y parinacota": "arica", "tarapaca": "iquique", "antofagasta": "antofagasta",
    "atacama": "copiapo", "coquimbo": "la serena", "valparaiso": "valparaiso",
    "metropolitana": "santiago", "libertador": "rancagua", "o higgins": "rancagua",
    "ohiggins": "rancagua", "maule": "talca", "nuble": "chillan", "biobio": "concepcion",
    "bio bio": "concepcion", "araucania": "temuco", "los rios": "valdivia",
    "los lagos": "puerto montt", "aysen": "coyhaique", "aisen": "coyhaique",
    "magallanes": "punta arenas"}
CL_ROMAN = {"xv": "arica y parinacota", "i": "tarapaca", "ii": "antofagasta", "iii": "atacama",
            "iv": "coquimbo", "v": "valparaiso", "vi": "libertador", "vii": "maule",
            "viii": "biobio", "ix": "araucania", "x": "los lagos", "xi": "aysen",
            "xii": "magallanes", "xiv": "los rios", "xvi": "nuble", "rm": "metropolitana"}
CL_MONTHS = {m: i + 1 for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
     "septiembre", "octubre", "noviembre", "diciembre"])}
CL_MONTHS["setiembre"] = 9

_CMN_ITEM = re.compile(r"^[ \t]{0,40}(\d{1,3})[ \t]?\.(?:-[ \t]*|[ \t]{2,})(?=\S)", re.M)
_CMN_FOOT = re.compile(r"^[ \t]*(Consejo de Monumentos Nacionales|Tel:? ?\+?56.*|www\.monumentos\.(gob\.)?cl"
                       r"|Ministerio de las Culturas.*Gobierno de Chile|\d{1,3})[ \t]*$", re.M | re.I)
_CMN_HEADING = re.compile(r"\n[ \t\f]*[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ,.:;()º°0-9-]{5,}[ \t]*(?=\n)")
_CMN_FOOT_OLD = re.compile(r"^.*(?:Vicu[ñn]a Mackenna 84|Fonos?:? ?\(?56|Fax:? ?\(?56|Libertador B\S* ?O ?.?Higgins 6|"
                           r"monumentos\.cl|E-?mail ?:).*$", re.M | re.I)
_CMN_ABBR = re.compile(r"\b(Sr|Sra|Srta|Sres|Sras|Dr|Dra|Drs|Lic|Ing|Arq|Prof|Ord|Of|Res|Mem|Nº|N°|No|Nro|"
                       r"Art|Arts|Inc|Ltda|S\.A|Av|Avda|Pje|Km|Cía|Exp|Excmo|Sto|Sta|Gral|Cnel|Cap|Tte|"
                       r"Mons|Pbro|Hno|Ud|Uds|aprox|etc|ca|cf|p|pp|ej|v|vs)\.", re.I)
_CMN_REMAINS = re.compile(
    r"osament|restos? (?:[óo]seos|humanos|bioantropol|mortales|esquel)|bioantropol|enterratorio|"
    r"entierro|sepultura|inhumaci|exhumaci|cementerio|\btumbas?\b|momia|cr[áa]neo|esquelet|osario|"
    r"necr[óo]polis|cuerpos? humanos?", re.I)
# The map does not search for the disappeared (a rule of the project). Items that touch
# the dictatorship's victims, memorial sites or the search for missing people are left
# out whole, and counted in the run log.
_CMN_DISAPPEARED = re.compile(
    r"desaparecid|ejecutad[oa]s? pol[íi]tic|derechos humanos|dictadura|r[ée]gimen militar|"
    r"sitios? de memoria|memorial|centros? de (?:detenci|tortura|exterminio)|v[íi]ctimas|"
    r"patio 29|rettig|valech|paradero de (?:los |las )?(?:restos|detenid|personas|v[íi]ctimas)", re.I)
_CMN_DECISION = re.compile(r"(?:este|el) consejo (?:acuerda|acord[óo]|toma|resuelve|resolvi[óo])|"
                           r"se acuerda|se acord[óo]|se toma (?:nota|conocimiento)", re.I)
_CMN_REFUSED = re.compile(r"acuerda[^.]{0,60}(?:denegar|rechazar|no autorizar|no otorgar|no aprobar|"
                          r"no acoger)|acord[óo][^.]{0,60}(?:denegar|rechazar|no autorizar|no otorgar)", re.I)
_CMN_COMMENTS = re.compile(r"pronunciarse con observaciones|acuerda[^.]{0,40}(?:observaciones|solicitar)", re.I)
# Places whose NAME holds a burial word, where items are about building, not the dead.
_CMN_NAME_ONLY = re.compile(r"(?:parque y )?tumba de Vicente Huidobro|"
                            r"entierros? de (?:la |las |los )?(?:l[íi]neas?|cables?|ductos?|tuber[íi]as?|redes)", re.I)
_CMN_NOT_HUMAN = re.compile(r"paleontol|f[óo]sil|fauna|animal|ballena|cet[áa]ceo|megafauna", re.I)
_CMN_HUMAN = re.compile(r"human|bioantropol|entierro|sepultur|cementerio|momia|funerari|ind[íi]gena|"
                        r"enterratorio|exhumaci|tumba|osario", re.I)
_CMN_APPROVED = re.compile(r"acuerda[^.]{0,80}(?:otorgar|autorizar|aprobar|pronunciarse conforme|acoger|"
                           r"acceder)|acord[óo][^.]{0,60}(?:otorgar|autorizar|aprobar|acceder|acoger)", re.I)
# Items about the council's own rules, guides and events, not about a case.
_CMN_PROCEDURAL = re.compile(r"glosario|protocolo|lineamiento|procedimiento|gu[íi]a (?:de|para)|instructivo|"
                             r"criterios|norma t[ée]cnica|reglamento|sicex|capacitaci|seminario|encuentro|"
                             r"congreso|curso|taller|invitaci|introducci[óo]n|conversatorio|charla|exposici[óo]n",
                             re.I)
_CMN_NOTED = re.compile(r"toma (?:nota|conocimiento)|se toma nota", re.I)


def _cl_norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("’", "'")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", s.replace("'", ""))).strip()


def _cmn_classify(t):
    """-> (kind, posture, what) by the item's own wording."""
    low = t.lower()
    if re.search(r"re-?entierro|reinhumaci|restituci|repatriaci|devoluci[óo]n de (?:los )?restos", low):
        return "reinterment", "redress", "the return or reburial of remains"
    if re.search(r"salida (?:del pa[íi]s|al extranjero|de muestras)|exportaci|extracci[óo]n del territorio|"
                 r"al extranjero", low) and re.search(r"muestra|restos|osament|bioantropol", low):
        return "transfer", "watch", "remains or samples leaving Chile for study"
    if re.search(r"exhumaci|traslado de (?:los )?(?:restos|osamentas|tumbas|sepulturas|cuerpos)", low):
        return "exhumation", "harm", "an exhumation or the moving of graves"
    if re.search(r"\bfsa\b|solicita\w* (?:el |un )?permiso|permiso de (?:excavaci|rescate|recolecci|"
                 r"caracterizaci|sondeo)", low):
        return "excavation", "harm", "a permit or ruling on digging"
    if re.search(r"hallazgo|encontrad|aparici[óo]n de|descubr", low):
        return "discovery", "watch", "remains found"
    if re.search(r"denuncia|da[ñn]o a|saqueo|huaquer|sin autorizaci[óo]n|no autorizad", low):
        return "review", "watch", "a complaint of damage"
    if re.search(r"permiso|excavaci|rescate|recolecci|sondeo|caracterizaci|monitoreo|fsa\b|"
                 r"intervenci[óo]n arqueol", low):
        return "excavation", "harm", "a permit or ruling on digging"
    if re.search(r"cementerio|mausoleo|necr[óo]polis", low) and not re.search(
            r"osament|restos|bioantropol|entierro|momia|esquelet|cr[áa]neo", low):
        return "burial-works", "watch", "works at a cemetery"
    return "review", "watch", "a decision naming human remains"


_CL_STOP = {"santiago", "providencia", "independencia", "recoleta"}   # the council's own addresses
_CL_NAMES = {}


def _cmn_place(t, comunas):
    """Centre of the comuna named, else the capital of the region named."""
    low = _cl_norm(t)
    for m in re.finditer(r"\b(?:comunas? de|localidad de|ciudad de|pueblo de|villa de|caleta de|sector de)"
                         r" ((?:isla de )?[a-z ]{3,40})", low):
        words = m.group(1).split()
        for n in range(min(5, len(words)), 0, -1):
            k = " ".join(words[:n])
            if k in comunas:
                c = comunas[k]
                return c[1], c[2], c[0], "comuna"
    for m in re.finditer(r"\bregion (?:de |del |de la |de los )?([a-z ]{3,40})", low):
        for reg, cap in CL_REGION_CAPITAL.items():
            if m.group(1).startswith(reg) and cap in comunas:
                reg_name = reg
                break
        else:
            continue
        break
    else:
        reg_name = ""
        m = re.search(r"\b(xvi|xiv|xv|xii|xi|x|ix|viii|vii|vi|v|iv|iii|ii|i|rm)\s+region\b", low)
        if m and CL_ROMAN.get(m.group(1)):
            reg_name = CL_ROMAN[m.group(1)]
    # a comuna named anywhere, written with a capital letter (not the council's own address)
    if not _CL_NAMES:
        for k, v in comunas.items():
            if len(k) >= 5 and k not in _CL_STOP:
                _CL_NAMES[v[0]] = k
        _CL_NAMES["_re"] = re.compile(r"\b(%s)\b" % "|".join(
            re.escape(n) for n in sorted((n for n in _CL_NAMES), key=len, reverse=True)))
    bare = re.sub(r"Regi[óo]n (?:de |del )?[^,.;:()]*", " ", t)   # "Región de Magallanes y de la Antártica"
    for m in _CL_NAMES["_re"].finditer(bare):
        before, after = bare[max(0, m.start() - 30):m.start()], bare[m.end():m.end() + 25]
        if not re.search(r"\b(?:en|de|del|a|al|desde|hasta|hacia|entre|y|cerca de)\s$", before):
            continue                    # only "en Ovalle", "de Ovalle": never a surname such as "Silva Pinto"
        if re.match(r" (?:de |del |y )?[A-ZÁÉÍÓÚÑ]", after):           # part of a longer name
            continue
        c = comunas[_CL_NAMES[m.group(1)]]
        return c[1], c[2], c[0], "comuna"
    if reg_name:
        c = comunas[CL_REGION_CAPITAL[reg_name]]
        return c[1], c[2], "Región " + reg_name.title(), "region"
    return None


def _cmn_date(text, fallback):
    m = re.search(r"(\d{1,2})\s+de\s+([a-záé]+)\s+(?:de|del)\s+(\d{4})", text[:6000], re.I)
    if m and m.group(2).lower() in CL_MONTHS:
        return "%s-%02d-%02d" % (m.group(3), CL_MONTHS[m.group(2).lower()], int(m.group(1)))
    return fallback


def _cmn_text(url):
    """The text of one acta. A local cache can stand in (CMN_TXT_CACHE, for the backfill)."""
    import hashlib, subprocess, tempfile
    cache = os.environ.get("CMN_TXT_CACHE")
    if cache:
        p = os.path.join(cache, hashlib.md5(url.encode()).hexdigest() + ".txt")
        if os.path.exists(p):
            return open(p, encoding="utf-8", errors="replace").read()
    data = get(CMN + url, timeout=240)
    with tempfile.TemporaryDirectory() as d:
        pdf, txt = os.path.join(d, "a.pdf"), os.path.join(d, "a.txt")
        open(pdf, "wb").write(data)
        subprocess.run(["pdftotext", "-layout", pdf, txt], timeout=300, check=True)
        return open(txt, encoding="utf-8", errors="replace").read()


def cmn_items(text, url, date, comunas, skipped):
    """Every numbered item in one acta that names human remains, as map records."""
    out, last = [], None
    text = _CMN_FOOT_OLD.sub("", _CMN_FOOT.sub("", text))
    marks = list(_CMN_ITEM.finditer(text))
    for i, m in enumerate(marks):
        body = text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)]
        page = text.count("\f", 0, m.start()) + 1
        cut = _CMN_HEADING.search(body)          # a section heading ends the item
        if cut:
            body = body[:cut.start()]
        t = re.sub(r"(\w)-\s+(?=[a-záéíóúñ])", r"\1", body)
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) < 40 or not _CMN_REMAINS.search(_CMN_NAME_ONLY.sub("", t)):
            continue
        if _CMN_NOT_HUMAN.search(t) and not _CMN_HUMAN.search(_CMN_NAME_ONLY.sub("", t)):
            continue                    # animal or fossil bone, not the dead
        if _CMN_DISAPPEARED.search(t):
            skipped["disappeared"] = skipped.get("disappeared", 0) + 1
            continue
        kind, posture, what = _cmn_classify(t)
        prot = _CMN_ABBR.sub(lambda a: a.group(0)[:-1] + "\u00a7", t)
        first = re.split(r"(?<=[a-z0-9áéíóúñ\)])\.\s+(?=[A-ZÁÉÍÓÚÑ])", prot, maxsplit=1)[0].replace("\u00a7", ".")
        first = re.sub(r"\s*\((?:Ingreso|Ingresos|Ing\.)[^)]*\)", "", first).strip(" .")
        dm = _CMN_DECISION.search(t)
        decision = t[dm.start(): dm.start() + 420].strip() if dm else ""
        desc = first + (" … " + decision if decision and decision not in first else "")
        pl = _cmn_place(t, comunas)
        if not pl and last and re.match(r"(?:De|Del|De la|De los|De las)\b", t):
            pl = last                   # one entry in a list under an item that named the place
        if not pl and _CMN_PROCEDURAL.search(t[:200]):
            continue                    # a rule, guide or event, not a case
        if pl:
            last = pl
        if pl:
            lat, lng, where, level = pl
        else:
            c = comunas["santiago"]
            lat, lng, where, level = c[1], c[2], "", "none"
        status = ("refused" if _CMN_REFUSED.search(t) else "approved" if _CMN_APPROVED.search(t)
                  else "sent back with comments" if _CMN_COMMENTS.search(t)
                  else "noted" if _CMN_NOTED.search(t) else "")
        trig = ("research" if re.search(r"investigaci[óo]n|fondecyt|tesis", t, re.I) else
                "development" if re.search(r"proyecto|obra|seia|\bdia\b|\beia\b|inmobiliari|construcci|"
                                           r"vial|loteo|miner|transmisi|e[óo]lico|fotovoltaic|solar", t, re.I)
                else "unknown")
        when = date if re.match(r"\d{4}-\d\d-\d\d$", date or "") else ""
        title = what[0].upper() + what[1:] + (", " + where if where else "")
        r = {"name": "%s -- Chile monuments council%s, item %s" % (title, (" session of " + when) if when else "", m.group(1)),
             "kind": kind, "posture": posture,
             "trigger": trig, "country": "Chile", "region": where,
             "url": CMN + url + "#page=%d" % page, "source": "cl_cmn_actas",
             "lat": round(lat, 4), "lng": round(lng, 4), "geo": "admin", "place_level": level,
             "actor": "Consejo de Monumentos Nacionales de Chile", "item": int(m.group(1)),
             "date": date, "desc": desc[:600], "lang": "es",
             "impact": 3 if kind in ("exhumation",) else 2}
        if status:
            r["status"] = status
        out.append(r)
    return out


def cl_cmn_actas(prev, state):
    """Reads only the minutes not read before. state[url] = items kept (-1: no text layer)."""
    comunas = json.load(open(CL_COMUNAS, encoding="utf-8"))
    # Newest first. Once everything has been read, a page with nothing new ends the listing:
    # the site takes about a minute per page, and there are some twenty pages.
    u = (CMN + "/jsonapi/node/acta?page%5Blimit%5D=50&sort=-field_fecha&include=field_archivo"
         "&fields%5Bnode--acta%5D=title,field_fecha,field_archivo&fields%5Bfile--file%5D=uri")
    actas, full = [], True
    while u:
        d = json.loads(get(u, timeout=240))
        files = {f["id"]: ((f.get("attributes") or {}).get("uri") or {}).get("url")
                 for f in d.get("included", [])}
        page = []
        for n in d["data"]:
            a = n["attributes"]
            for r in (n["relationships"].get("field_archivo", {}).get("data") or []):
                if files.get(r["id"]):
                    page.append((files[r["id"]], (a.get("field_fecha") or "")[:10]))
        actas += page
        if len(state) > 500 and page and all(url in state for url, _ in page):
            full = False
            break
        u = ((d.get("links") or {}).get("next") or {}).get("href")
    if full and len(actas) < 500:
        raise RuntimeError("only %d minutes listed" % len(actas))
    todo = list({url: (url, f) for url, f in actas if url not in state}.values())
    limit = int(os.environ.get("CMN_MAX_NEW", "40"))
    print("  cl_cmn_actas: %d minutes listed, %d not read yet, reading up to %d"
          % (len(actas), len(todo), limit))
    out, skipped = list(prev), {}

    def read(job):
        url, fallback = job
        try:
            return url, fallback, _cmn_text(url)
        except Exception as e:
            print("  cl_cmn_actas: could not read", url[-60:], str(e)[:80])
            return url, fallback, None
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:           # the site takes about a minute per file
        for url, fallback, text in ex.map(read, todo[:limit]):
            if text is None:
                continue
            if len(text.split()) < 200:
                state[url] = -1                 # a scan with no text layer
                continue
            got = cmn_items(text, url, _cmn_date(text, fallback), comunas, skipped)
            state[url] = len(got)
            out += got
    print("  cl_cmn_actas: left out %d item(s) about the disappeared or the dictatorship's victims"
          % skipped.get("disappeared", 0))
    return out


# ---------------------------------------------------------------------------
# MEXICO -- INAH, rescue digs (salvamentos arqueológicos)
# ---------------------------------------------------------------------------
INAH_CSV = "https://datos.inah.gob.mx/sites/default/files/conjuntos/datos/inah_salvamentos_arqueologicos.csv"
INAH_PAGE = "https://datos.inah.gob.mx/node/10"
MX_STATE_CAPITAL = {   # state -> (capital, lat, lng); capitals' coordinates from Wikidata
    "aguascalientes": ("Aguascalientes", 21.8808, -102.2961),
    "baja california sur": ("La Paz", 24.1486, -110.3067),
    "baja california": ("Mexicali", 32.636, -115.4759),
    "campeche": ("San Francisco de Campeche", 19.8448, -90.5396),
    "chiapas": ("Tuxtla Gutiérrez", 16.7531, -93.1156),
    "chihuahua": ("Chihuahua", 28.6369, -106.0769),
    "ciudad de mexico": ("Ciudad de México", 19.4333, -99.1333),
    "coahuila": ("Saltillo", 25.4231, -100.9919),
    "colima": ("Colima", 19.2429, -103.7281),
    "durango": ("Victoria de Durango", 24.0228, -104.6544),
    "estado de mexico": ("Toluca de Lerdo", 19.2922, -99.6539),
    "guanajuato": ("Guanajuato", 21.0178, -101.2567),
    "guerrero": ("Chilpancingo de los Bravo", 17.5519, -99.5013),
    "hidalgo": ("Pachuca de Soto", 20.1225, -98.7361),
    "jalisco": ("Guadalajara", 20.6764, -103.3422),
    "michoacan": ("Morelia", 19.7028, -101.1922),
    "morelos": ("Cuernavaca", 18.9186, -99.2342),
    "nayarit": ("Tepic", 21.5, -104.9),
    "nuevo leon": ("Monterrey", 25.6844, -100.3181),
    "oaxaca": ("Oaxaca de Juárez", 17.0606, -96.7253),
    "puebla": ("Heroica Puebla de Zaragoza", 19.0514, -98.2178),
    "queretaro": ("Santiago de Querétaro", 20.5881, -100.3881),
    "quintana roo": ("Chetumal", 18.4939, -88.2979),
    "san luis potosi": ("San Luis Potosí", 22.1497, -100.975),
    "sinaloa": ("Culiacán", 24.7903, -107.3878),
    "sonora": ("Hermosillo", 29.075, -110.9583),
    "tabasco": ("Villahermosa", 17.9878, -92.9194),
    "tamaulipas": ("Ciudad Victoria", 23.7361, -99.1461),
    "tlaxcala": ("Tlaxcala de Xicohténcatl", 19.3151, -98.2362),
    "veracruz": ("Xalapa-Enríquez", 19.5312, -96.9159),
    "yucatan": ("Mérida", 20.97, -89.62),
    "zacatecas": ("Zacatecas", 22.7717, -102.5753),
}
_MX_ALIASES = {"cdmx": "ciudad de mexico", "distrito federal": "ciudad de mexico",
               "mexico city": "ciudad de mexico", "edomex": "estado de mexico",
               "alcaldia": "ciudad de mexico", "chapultepec": "ciudad de mexico"}   # alcaldías: Mexico City's boroughs
MX_STATE_NAME = {"ciudad de mexico": "Ciudad de México", "estado de mexico": "Estado de México",
                 "nuevo leon": "Nuevo León", "michoacan": "Michoacán", "queretaro": "Querétaro",
                 "san luis potosi": "San Luis Potosí", "yucatan": "Yucatán"}


def _decode(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff") or b[1:2] == b"\x00":
        return b.decode("utf-16")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def _mx_state(*texts):
    for t in texts:
        low = _cl_norm(t)
        for a, s in _MX_ALIASES.items():
            if re.search(r"\b%s\b" % a, low):
                return s
        for s in sorted(MX_STATE_CAPITAL, key=len, reverse=True):
            if s == "estado de mexico":
                if re.search(r"\bestado de mexico\b|\bcentro inah mexico\b", low):
                    return s
                continue
            if re.search(r"\b%s\b" % s, low):
                return s
    return ""


def mx_inah_salvamentos():
    import csv, io
    # The file's address has moved before; read it off the dataset's own page first.
    tried = []
    try:
        page = get(INAH_PAGE, tries=2).decode("utf-8", "replace")
        tried = [urllib.parse.urljoin(INAH_PAGE, h) for h in
                 re.findall(r'href="([^"]*salvament[^"]*\.csv)"', page, re.I) if "diccionario" not in h]
        print("  mx_inah_salvamentos: the dataset page links", tried or "no CSV")
    except Exception as e:
        print("  mx_inah_salvamentos: dataset page not read:", str(e)[:80])
    tried += [INAH_CSV, INAH_CSV.replace("/sites/", "/index.php/sites/")]
    raw = None
    for u in dict.fromkeys(tried):
        try:
            raw = get(u, tries=1)
            print("  mx_inah_salvamentos: read", u)
            break
        except Exception:
            continue
    if raw is None:
        raise RuntimeError("no copy of the CSV answered")
    rows = list(csv.DictReader(io.StringIO(_decode(raw))))
    out = []
    for p in rows:
        p = {(k or "").strip().lower(): (v or "").strip() for k, v in p.items()}
        name = re.sub(r"\s+", " ", p.get("nombre") or "")
        if not name:
            continue
        st = _mx_state(name, p.get("centro_trabajo", ""), p.get("unidad_ejecutora", ""))
        cap = MX_STATE_CAPITAL.get(st)
        # No state named: INAH's national offices, in Mexico City, which ran these digs.
        lat, lng = (cap[1], cap[2]) if cap else MX_STATE_CAPITAL["ciudad de mexico"][1:]
        r = {"name": ("%s -- archaeological rescue dig" % name[:180])[:220], "kind": "excavation",
             "posture": "harm", "trigger": "development", "country": "Mexico",
             "region": MX_STATE_NAME.get(st, st.title()) if st else "", "url": INAH_PAGE,
             "source": "mx_inah_salvamentos",
             "lat": lat, "lng": lng, "geo": "admin", "place_level": "state" if cap else "none",
             "actor": p.get("unidad_ejecutora") or p.get("centro_trabajo") or "INAH",
             "lang": "es", "impact": 2}
        if (p.get("anio") or "").isdigit():
            r["date"] = p["anio"]           # the year of the dig
        if p.get("centro_trabajo"):
            r["desc"] = "Responsible: " + p["centro_trabajo"] + (
                "; carried out by " + p["unidad_ejecutora"] if p.get("unidad_ejecutora") and
                p["unidad_ejecutora"] != p["centro_trabajo"] else "") + "."
        out.append(r)
    return out


SOURCES = {"cz_war_graves": cz_war_graves, "berlin_war_graves": berlin_war_graves,
           "fr_tombes_1870": fr_tombes_1870, "cl_cmn_actas": cl_cmn_actas,
           "mx_inah_salvamentos": mx_inah_salvamentos}
INCREMENTAL = {"cl_cmn_actas"}          # these add to what they found before


def main():
    old = []
    if os.path.exists(OUT):
        with gzip.open(OUT, "rt", encoding="utf-8") as f:
            old = json.load(f)
    state = json.load(open(READ, encoding="utf-8")) if os.path.exists(READ) else {}
    only = set(filter(None, os.environ.get("REGISTERS_ONLY", "").split(",")))
    rows = []
    for name, fn in SOURCES.items():
        prev = [r for r in old if r.get("source") == name]
        if only and name not in only:
            rows += prev
            continue
        try:
            if name in INCREMENTAL:
                seen = state.setdefault(name, {})
                before = dict(seen)
                new = fn(prev, seen)
                if len(new) < len(prev):        # never lose what was read before
                    state[name] = before
                    raise RuntimeError("fewer records than before")
            else:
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
    with open(READ, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=0, sort_keys=True)
    print("registers:", len(rows))


if __name__ == "__main__":
    main()
