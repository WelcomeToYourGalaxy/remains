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

Round 5 (December 2026), Africa and the Middle East:

  za_sahra_notices  South Africa, SAHRA (South African Heritage Resources Agency): every
                    notice on its website (WordPress, read through /wp-json) that names
                    graves, burials or human remains: tenders for rescue exhumations and
                    reburials, declarations of graves as national heritage sites, and its
                    pages on returning ancestral remains. Vacancies, seminars and training
                    are left out. As in Chile, notices about South Africans who died in exile,
                    victims of apartheid raids and political prisoners are left out by rule.
                    Placed at the town named (za_places.json, from Wikidata), else the
                    province's capital, else SAHRA's office in Cape Town. SAHRIS itself is
                    unreachable (see harvest_remains.py, fetch_sahris).
  il_hadashot       Israel, Hadashot Arkheologiyot, the Israel Antiquities Authority's journal
                    of excavation reports. A report is kept when its own text says graves,
                    tombs or human bones were found in that dig, or its title names a tomb or
                    cemetery. Surveys are left out. Each report gives an Israeli grid
                    reference; it is converted and then blurred to about 5 km, and removed
                    from the quoted text. Only reports not read before are downloaded
                    (registers_read.json). The journal says it is moving to
                    publications.iaa.org.il; when it does, HA needs the new address.

If a source cannot be reached, its last good copy is kept, so one failure never empties
the map. Run by .github/workflows/remains.yml before repair_records.py, which adds these
records to remains.json.gz.
"""
import gzip, json, math, os, re, time, urllib.parse, urllib.request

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


# ---------------------------------------------------------------------------
# SOUTH AFRICA -- SAHRA's own notices (tenders, declarations, return projects)
# ---------------------------------------------------------------------------
SAHRA = "https://www.sahra.org.za"
ZA_PLACES = "za_places.json"            # place -> [name, lat, lng, country], Wikidata (CC0)
ZA_PROVINCES = {                        # province -> its capital, a name in ZA_PLACES
    "eastern cape": "bhisho", "free state": "bloemfontein", "gauteng": "johannesburg",
    "kwazulu natal": "pietermaritzburg", "kzn": "pietermaritzburg", "limpopo": "polokwane",
    "mpumalanga": "mbombela", "northern cape": "kimberley", "north west": "mahikeng",
    "western cape": "cape town"}
ZA_PROVINCE_NAME = {"kzn": "KwaZulu-Natal", "kwazulu natal": "KwaZulu-Natal"}
ZA_SPELLING = {"kimberly": "kimberley", "ginsburg": "qonce", "ginsberg": "qonce",
               "king williams town": "qonce", "sydney on vall": "sydney on vaal"}
ZA_CATEGORY = {27: "tender awarded", 26: "bids received", 19: "tender cancelled",
               18: "tender closed", 17: "tender open"}
# Words in the text that are also the names of small places.
_ZA_STOP = {"cape", "free", "state", "north", "west", "south", "africa", "african", "province",
            "village", "cemetery", "graves", "grave", "chief", "national", "heritage", "site",
            "rescue", "mapping", "storage", "human", "remains", "home", "coming", "airport",
            "base", "agency", "resources", "notice", "memorial", "dignified", "medium",
            "local", "municipality", "town", "city", "district", "united", "royal", "park"}
_ZA_REMAINS = re.compile(r"human remains|skelet|exhum|rebur|re-?inter|reintern|\bgraves?\b|gravesite|"
                         r"burial|mortal remains|ancestral remains|ancestors|cemeter|tomb|coffin|"
                         r"hearse|undertaker", re.I)
# The rule kept in Chile applies here too: people who died in exile in the liberation
# struggle, victims of apartheid raids and political prisoners are left out.
_ZA_LEFT_OUT = re.compile(r"\bexile|\bexies\b|liberation struggle|political prisoner|\braids?\b|"
                          r"liberation history|apartheid|truth and reconciliation|\bTRC\b|missing persons|disappeared|"
                          r"umkhonto", re.I)
_ZA_NOT_A_CASE = re.compile(r"vacanc|^closed:|seminar|webinar|workshop|conversation|consultation|"
                            r"training|internship|bursar|career", re.I)


def _za_norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[‘’'`\-]", " ", s)
    s = re.sub(r"[^a-z0-9 ,;.()]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _za_text(h):
    import html as _h
    h = _h.unescape(h or "")
    h = re.sub(r"\[/?et_pb[^\]]*\]", " ", h)            # page-builder codes
    h = re.sub(r"<[^>]+>", " ", h)
    h = re.sub(r"\s+", " ", _h.unescape(h)).strip()
    return re.sub(r"^.*?TENDER NOTICES\s*", "", h)


def _za_place(text, places):
    """The town the notice names, then its province. Returns (name, lat, lng, country,
    province, level) or None."""
    t = _za_norm(text)
    for a, b in ZA_SPELLING.items():
        t = re.sub(r"\b%s\b" % a, b, t)
    words = t.replace(",", " , ").replace(";", " ; ").replace(".", " . ").split()
    prov = ""
    for p in sorted(ZA_PROVINCES, key=len, reverse=True):
        if re.search(r"\b%s\b" % p, t):
            prov = p
            break
    found = None
    for i in range(len(words)):
        for n in (4, 3, 2, 1):
            cand = " ".join(words[i:i + n])
            if cand not in places or cand in _ZA_STOP or cand in ZA_PROVINCES:
                continue
            before = words[i - 1] if i else ""
            after = words[i + n] if i + n < len(words) else ""
            if cand in ZA_SPELLING.values() and cand in t and any(
                    re.search(r"\b%s\b" % a, _za_norm(text)) for a, b in ZA_SPELLING.items() if b == cand) or \
                    before in ("in", "at", "near", "from", "within", "of", "to") or \
                    after in (",", ";", "village", "township", "province", "local", "district"):
                found = cand
                break
        if found:
            break
    if found:
        p = places[found]
        return p[0], p[1], p[2], p[3], prov, "town"
    if prov:
        p = places[ZA_PROVINCES[prov]]
        return p[0], p[1], p[2], p[3], prov, "province"
    return None


def _za_kind(t):
    low = t.lower()
    if re.search(r"declar", low):
        return "listed-ground", "watch", "a grave declared a heritage site"
    if re.search(r"repatriat", low):
        return "repatriation", "redress", "the return of ancestral remains"
    if re.search(r"rebur|re-?inter|reintern|home-?coming|coffin|hearse|transportation of", low) \
            and not re.search(r"exhum|rescue", low):
        return "reinterment", "redress", "the reburial of human remains"
    if re.search(r"exhum|rescue|relocat|excavation of|excavations of", low):
        return "exhumation", "harm", "the exhumation of human remains"
    if re.search(r"disturb|desecrat", low):
        return "discovery", "watch", "a report of disturbed human remains"
    if re.search(r"locate the grave|ground penetrating", low):
        return "review", "watch", "a search for a grave"
    if re.search(r"repair|rehabilit|refurbish|upgrad|tombstone|restor|erection|memorial", low):
        return "burial-works", "watch", "work on a grave"
    return "review", "watch", "a matter that names graves or human remains"


def za_sahra_notices():
    """Every notice on SAHRA's website that names graves, burials or human remains."""
    places = json.load(open(ZA_PLACES, encoding="utf-8"))
    items = []
    for kind in ("posts", "pages"):
        page = 1
        while True:
            u = (SAHRA + "/wp-json/wp/v2/%s?per_page=100&page=%d&_fields=id,date,link,title,"
                 "categories,content" % (kind, page))
            try:
                d = json.loads(get(u, timeout=120))
            except Exception as e:
                if page > 1 and "400" in str(e):
                    break                               # past the last page
                raise
            if not d:
                break
            items += d
            if len(d) < 100:
                break
            page += 1
    if len(items) < 300:
        raise RuntimeError("only %d notices listed" % len(items))
    out, left_out = [], 0
    hq = places["cape town"]
    for x in items:
        import html as _h
        title = re.sub(r"\s+", " ", _h.unescape((x.get("title") or {}).get("rendered") or "")).strip()
        cats = x.get("categories") or []
        if 10 in cats or _ZA_NOT_A_CASE.search(title):
            continue
        body = _za_text((x.get("content") or {}).get("rendered"))
        lead = body[:300]
        if not _ZA_REMAINS.search(title + " " + lead):
            continue
        if _ZA_LEFT_OUT.search(title + " " + lead):
            left_out += 1
            continue
        if "categories" not in x or not cats:
            # A page, not a notice: keep only those about a declaration, a return or a reburial.
            if not re.search(r"declar|exhum|rebur|repatriat", lead, re.I) or \
                    re.fullmatch(r"burial grounds and graves", title, re.I):
                continue
            m = re.match(r"BACKGROUND ON (?:THE )?(.{4,60}?) (?:National Heritage|Declaration)", body)
            if title.lower().startswith("auto draft") and m:
                title = m.group(1).strip().title()
        kind, posture, what = _za_kind(title + " " + lead)
        page = "categories" not in x
        # A page tells a life story full of places; only its title says where the grave is.
        pl = _za_place(title if page else title + " . " + body[:600], places)
        if pl:
            name, lat, lng, country, prov, level = pl
        else:
            name, lat, lng, country, prov, level = "", hq[1], hq[2], "South Africa", "", "none"
        status = next((ZA_CATEGORY[c] for c in cats if c in ZA_CATEGORY), "")
        if kind == "listed-ground":
            status = "intention to declare" if re.search(r"intention|propos", title, re.I) else "declared"
        date = (x.get("date") or "")[:10]
        where = name if level == "town" else (ZA_PROVINCE_NAME.get(prov) or prov.title())
        label = title[:1].upper() + title[1:].lower() if title.isupper() else title
        label = re.sub(r"\bSahra\b", "SAHRA", label)
        r = {"name": ("%s -- SAHRA notice%s" % (label[:170], (", " + date) if date else ""))[:230],
             "kind": kind, "posture": posture, "what": what,
             "trigger": ("development" if re.search(r"develop|construct|mining|road", body[:800], re.I)
                         else "erosion" if re.search(r"weathering|erosion|exposed", body[:800], re.I)
                         else "law"),
             "country": country, "region": ZA_PROVINCE_NAME.get(prov) or prov.title(),
             "url": x.get("link") or SAHRA, "source": "za_sahra_notices",
             "lat": round(lat, 4), "lng": round(lng, 4), "geo": "admin", "place_level": level,
             "place": where, "actor": "South African Heritage Resources Agency (SAHRA)",
             "date": date, "desc": body[:600], "lang": "en",
             "impact": 3 if kind == "exhumation" else 2}
        if status:
            r["status"] = status
        out.append(r)
    print("  za_sahra_notices: %d notices read, %d kept, %d left out (exiles, raids, political "
          "prisoners)" % (len(items), len(out), left_out))
    return out


# ---------------------------------------------------------------------------
# ISRAEL -- Hadashot Arkheologiyot, the Israel Antiquities Authority's journal
# ---------------------------------------------------------------------------
HA = "https://www.hadashot-esi.org.il/"
IAA_OFFICE = (31.7767, 35.2342)          # IAA headquarters, Jerusalem (Wikidata Q2744135, P159)
def _itm_to_wgs84(x, y):
    """Israeli Transverse Mercator (EPSG:2039) -> lat, lng. GRS80, no datum shift:
    good to a few metres, far finer than the 5 km blur applied afterwards."""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    k0, lat0, lon0 = 1.0000067, math.radians(31.7343936111), math.radians(35.2045169444)
    fe, fn = 219529.584, 626907.390
    def M(p):
        return a * ((1 - e2/4 - 3*e2**2/64 - 5*e2**3/256) * p - (3*e2/8 + 3*e2**2/32 + 45*e2**3/1024) * math.sin(2*p)
                    + (15*e2**2/256 + 45*e2**3/1024) * math.sin(4*p) - (35*e2**3/3072) * math.sin(6*p))
    m = M(lat0) + (y - fn) / k0
    mu = m / (a * (1 - e2/4 - 3*e2**2/64 - 5*e2**3/256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3*e1/2 - 27*e1**3/32) * math.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32) * math.sin(4*mu)
          + (151*e1**3/96) * math.sin(6*mu) + (1097*e1**4/512) * math.sin(8*mu))
    c1 = ep2 * math.cos(p1)**2; t1 = math.tan(p1)**2
    n1 = a / math.sqrt(1 - e2 * math.sin(p1)**2)
    r1 = a * (1 - e2) / (1 - e2 * math.sin(p1)**2)**1.5
    d = (x - fe) / (n1 * k0)
    lat = p1 - (n1 * math.tan(p1) / r1) * (d**2/2 - (5 + 3*t1 + 10*c1 - 4*c1**2 - 9*ep2) * d**4/24
                                          + (61 + 90*t1 + 298*c1 + 45*t1**2 - 252*ep2 - 3*c1**2) * d**6/720)
    lng = lon0 + (d - (1 + 2*t1 + c1) * d**3/6 + (5 - 2*c1 + 28*t1 - 3*c1**2 + 8*ep2 + 24*t1**2) * d**5/120) / math.cos(p1)
    # plus the datum shift from GRS80/ITM to WGS84, about 70 m here, checked against pyproj
    return math.degrees(lat) + 0.00037, math.degrees(lng) + 0.0007


# The report must say that burials, tombs or human bones were found in this dig, not just
# near it: a passing mention of a burial cave found years ago does not count.
_HA_FOUND = re.compile(
    r"\bhuman (?:bones?|remains|skeletons?|skulls?|teeth)|\bskeleton|\bskeletal|"
    r"\bbones of (?:an? )?(?:adult|child|infant|individual)|\binterred\b|\binterments?\b|"
    r"\bburials? (?:were|was) (?:found|exposed|excavated|uncovered|discovered)|"
    r"\b(?:tombs?|burial caves?|graves?|cist graves?) (?:were|was) (?:found|exposed|excavated|uncovered|discovered)|"
    r"\bossuar|\bsarcophag", re.I)
_HA_ANIMAL = re.compile(r"(?:dog|donkey|horse|camel|cattle|cow|sheep|goat|animal|fish|bird|pig|cat|equid|"
                        r"gazelle|ovicaprid|mammal)s?\W+(?:\w+\W+){0,3}skelet", re.I)
_HA_NEG = re.compile(r"\b(?:no|not|nor|without|neither|absence of|lack of)\b[^.;]*$", re.I)
_HA_ABBR = re.compile(r"\b(?:Nos?|ref|Figs?|Pls?|c|ca|cf|L|W|B|Dr|Prof|St|Mt|vol|pp?|ed|eds|e\.g|i\.e|[A-Z])\.(?=\s)")
_HA_TITLE = re.compile(r"tomb|cemetery|burial|grave|necropolis|mausoleum", re.I)


def _ha_text(s):
    import html as _h
    g = lambda p: ((re.search(p, s, re.S) or [None, ""])[1])
    title = _h.unescape(re.sub(r"<[^>]+>|\s+", lambda m: "" if m.group(0).startswith("<") else " ",
                               g(r'<h1 class="reportname">(.*?)</h1>'))).strip()
    a = s.find(">", s.find('class="reportcontent')) + 1
    b = s.find("Print Without Figures", a)
    t = re.sub(r"<[^>]+>", " ", s[a:b if b > 0 else len(s)])
    t = re.sub(r"\s+", " ", _h.unescape(t)).strip()
    who = _h.unescape(re.sub(r"\s+", " ", g(r'class="reportwritters">(.*?)</div>'))).strip()
    vol = g(r'class="journalrowlink"[^>]*>\s*(Volume \d+ Year \d+)')
    return title, t, who, g(r'class="reportdate">\s*(\S+)\s*<'), g(r'class="reporttype">\s*(.*?)\s*<'), vol


def _ha_ref(t):
    """map ref. 21355-65/71225-35, NIG 24689/70688, 176521/662033, or Old Israel Grid."""
    m = re.search(r"map ref\.?\s*(?:NIG:?\s*)?(\d{3,6})(?:\s*[–-]\s*\d+)?\s*/\s*(\d{3,6})", t, re.I)
    if not m:
        return None
    sc = {3: 1000, 4: 100, 5: 10, 6: 1}
    x, y = int(m.group(1)) * sc[len(m.group(1))], int(m.group(2)) * sc[len(m.group(2))]
    if x > y:
        x, y = y, x                       # written north first
    if y < 330000:
        x, y = x + 50000, y + 500000      # Old Israel Grid
    lat, lng = _itm_to_wgs84(x, y)
    return (lat, lng) if 29.3 < lat < 33.5 and 34.0 < lng < 36.0 else None


_HA_FIND = []


def _ha_country(lat, lng):
    """Country of the true point, read before the blur can push it over a border."""
    if not _HA_FIND:
        from repair_records import country_finder
        _HA_FIND.append(country_finder())
    return _HA_FIND[0](lat, lng)


def ha_record(rid, page):
    """One report -> one map record, or None if no burial or human remains were found."""
    title, t, who, date, rtype, vol = _ha_text(page)
    if not title or re.search(r"\bsurvey\b", title, re.I):
        return None                       # surveys inventory sites; they are not digs
    found = [m for m in _HA_FOUND.finditer(t)
             if not (m.group(0).lower().startswith("skelet") and _HA_ANIMAL.search(t[max(0, m.start() - 60):m.end()]))
             and not _HA_NEG.search(t[max(0, m.start() - 40):m.start()])]
    if not found and not _HA_TITLE.search(title):
        return None
    ll = _ha_ref(t)
    lat, lng = ll if ll else IAA_OFFICE
    prot = _HA_ABBR.sub(lambda a: a.group(0)[:-1] + "\u00a7", t)
    sent = [x.replace("\u00a7", ".") for x in re.split(r"(?<=[a-z0-9\)])\.\s+(?=[A-Z])", prot)]
    first = sent[0][:350] if sent else ""
    key = found[0].group(0) if found else None
    hit = next((x for x in sent if (key and key in x) or (not key and _HA_TITLE.search(x))), "")
    desc = first + ((" … " + hit[:350]) if hit and hit != sent[0] else "")
    # The mark is blurred; the quote must not give the grid reference back.
    desc = re.sub(r"\s*(?:NIG|OIG)?:?\s*map ref\.?[^;)]*;?|\s*;?\s*(?:NIG|OIG):?\s*[\d–\-/ ]+", "", desc, flags=re.I)
    desc = re.sub(r"\d{3,6}(?:\s*[–-]\s*\d+)?\s*/\s*\d{3,6}(?:\s*[–-]\s*\d+)?;?\s*", "", desc)
    desc = re.sub(r"\(\s*;?\s*", "(", re.sub(r";\s*\)", ")", desc))
    permit = (re.search(r"Permits? Nos?\.\s*([A-Z]{1,2}-\d+)", t) or [None, ""])[1]
    dig = re.search(r"\b(?:In|During|From|Between)\b[^.]{0,40}?\b(1[89]\d\d|20\d\d)\b", t[:400])
    on_behalf = (re.search(r"on behalf of (?:the )?([A-Z][^,.;(]{3,80})", t) or [None, ""])[1].strip()
    d = re.match(r"(\d\d)/(\d\d)/(\d{4})", date or "")
    r = {"name": ("%s -- excavation report, Hadashot Arkheologiyot%s" % (
                  title[:150], (" " + vol.replace("Volume ", "vol. ").replace(" Year ", ", ")) if vol else ""))[:230],
         "kind": "excavation", "posture": "harm",
         "trigger": "development" if re.search(r"salvage|prior to|construction|development|widening|"
                                                r"infrastructure|pipeline|road", t[:700], re.I) else "research",
         "country": _ha_country(lat, lng) if ll else "Israel", "region": "",
         "url": HA + "Report_Detail_Eng.aspx?id=%s" % rid, "source": "il_hadashot",
         # Every mark is blurred: the report gives the grid reference of graves.
         "lat": blur(lat), "lng": blur(lng), "geo": "coarsened",
         "place_level": "grid" if ll else "none",
         "actor": ("Israel Antiquities Authority" if not on_behalf or "Antiquities Authority" in on_behalf
                   else on_behalf), "authors": who,
         "date": "%s-%s-%s" % (d.group(3), d.group(2), d.group(1)) if d else "",
         "desc": desc[:700], "lang": "en", "impact": 2}
    if permit:
        r["permit"] = permit
    if dig:
        r["dug"] = dig.group(1)
    if rtype:
        r["status"] = rtype.lower()
    return r


def il_hadashot(prev, state):
    """Reads only the reports not read before. state[id] = 1 if kept, 0 if not."""
    vols = sorted(set(re.findall(r"reports_eng\.aspx\?id=(\d+)",
                                 get(HA + "reports_list_eng.aspx").decode("utf-8", "replace"))), key=int)
    if len(vols) < 15:
        raise RuntimeError("only %d volumes listed" % len(vols))
    ids = []
    for v in vols:
        ids += re.findall(r"report_detail_eng\.aspx\?id=(\d+)",
                          get(HA + "reports_eng.aspx?id=" + v).decode("utf-8", "replace"))
    ids = list(dict.fromkeys(ids))
    todo = [i for i in ids if i not in state]
    limit = int(os.environ.get("HA_MAX_NEW", "400"))
    print("  il_hadashot: %d volumes, %d reports listed, %d not read yet, reading up to %d"
          % (len(vols), len(ids), len(todo), limit))
    out = list(prev)

    def read(i):
        try:
            return i, get(HA + "Report_Detail_Eng.aspx?id=" + i, tries=2, timeout=90).decode("utf-8", "replace")
        except Exception as e:
            print("  il_hadashot: could not read", i, str(e)[:80])
            return i, None
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex:
        for i, page in ex.map(read, todo[:limit]):
            if page is None:
                continue
            r = ha_record(i, page)
            state[i] = 1 if r else 0
            if r:
                out.append(r)
    return out


SOURCES = {"cz_war_graves": cz_war_graves, "berlin_war_graves": berlin_war_graves,
           "fr_tombes_1870": fr_tombes_1870, "cl_cmn_actas": cl_cmn_actas,
           "mx_inah_salvamentos": mx_inah_salvamentos, "za_sahra_notices": za_sahra_notices,
           "il_hadashot": il_hadashot}
INCREMENTAL = {"cl_cmn_actas", "il_hadashot"}          # these add to what they found before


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
