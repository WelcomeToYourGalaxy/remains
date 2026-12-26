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
                    (registers_read.json). The old address now forwards to
                    hadashot.iaa.org.il (checked 25 December 2026). The journal says it is
                    moving to publications.iaa.org.il; when it does, HA needs the new address.

Round 6 (December 2026), Asia and the Pacific:

  nz_tepapa_repatriations
                    New Zealand, Te Papa (Museum of New Zealand Te Papa Tongarewa): its two
                    published lists of returns. International: museums and universities abroad
                    that gave Maori and Moriori ancestral remains back (placed at the institution
                    when Wikidata has it, else the city Te Papa names). Domestic: remains Te Papa
                    handed back to iwi (placed at Te Papa, which made the return).
  jp_ainu_remains   Japan, Ainu remains taken for study. The transport ministry's (MLIT) count of
                    remains moved to the memorial at Upopoy, Shiraoi, by university, museum and
                    overseas holder; the education ministry's 2019 survey of universities and the
                    Agency for Cultural Affairs' 2022 survey of museums; and MLIT's list of the
                    remains now at the memorial by the town they were dug up in, which is blurred
                    to about 5 km. The two MLIT PDFs are found by their link text on the MLIT page,
                    so a new edition is picked up. Needs pdftotext.

Round 7 (December 2026), Australia:

  au_wa_s18         Western Australia: the Minister for Aboriginal Affairs' decisions on notices
                    under section 18 of the Aboriginal Heritage Act 1972 (consent to use land in a
                    way that may harm an Aboriginal site), as published on wa.gov.au: the yearly
                    lists of the Aboriginal Cultural Material Committee from 2010 to November 2023,
                    and the lists under s.18(3), s.18(6A) and s.18B since then. Each row gives the
                    applicant, the land, the purpose and the decision; there is no site geometry.
                    Placed at the centre of the mining tenements named (DMIRS, through SLIP), else
                    the locality or council named (Landgate, through SLIP), else Perth. The
                    committee's list of reassessments of whether a place is a site is a site
                    register and is left out. Needs pdfplumber, installed by remains.yml.
  au_qld_chmp       Queensland: every cultural heritage management plan in the state's boundary
                    layer (CC BY 4.0): project, sponsor, approval date, the Aboriginal or Torres
                    Strait Islander party, and the plan area, whose centre is the mark. The party
                    field also holds private names, postal addresses and phone numbers; only the
                    names of groups are kept.
  au_sa_s23         South Australia: applications to the Minister for Aboriginal Affairs for
                    authorisation to damage, disturb or interfere with Aboriginal sites, objects or
                    remains (Aboriginal Heritage Act 1988, s.23, often with s.21 and s.29). The page
                    lists only the last twelve months, so each application is kept once seen
                    (registers_read.json). Placed at the locality named (sa_places.json, from
                    Wikidata), else Adelaide. A private person who applies is not named.

Round 11 (December 2026), United States:

  us_nps_nagpra     National NAGPRA Program (National Park Service): its Inventories and
                    Unclaimed Lists tables. For each museum, university or federal agency, the
                    number of Native American individuals and funerary objects it has reported
                    and that still wait for consultation or public notice, with the state and
                    county they were taken from (the table gives nothing finer). One record per
                    holder per table. Placed at the holder when Wikidata has it
                    (us_nps_places.json), else the middle of the holder's state.

  jp_nabunken       Nara National Research Institute for Cultural Properties, 全国文化財総覧
                    (Comprehensive Database of Archaeological Site Reports): the site summaries
                    that its own search returns for 人骨 (human bone), one record per summary,
                    with the site type, age, features and finds as the summary gives them. The
                    site answers about one page a minute and refuses faster reading, so a set
                    number of result pages is read each day (registers_read.json keeps the
                    place). Marks are on the town, city or ward named in the address
                    (jp_places.json, from Wikidata), else the prefecture: never at the site.
                    The site's own coordinates and its WebGIS are not read.

  tr_koruma_kurullari  Turkey, the regional conservation councils (Kültür Varlıklarını Koruma
                    Bölge Kurulları, Ministry of Culture and Tourism): their meeting agendas,
                    which are tables of province, district, parcel and subject. One record per
                    agenda item whose subject names a grave, cemetery, tomb or ancient burial
                    ground. Items that only register a site or redraw its boundary are left
                    out (register upkeep; SOURCES.md 3a), and so are the registration decisions
                    (tescil kararları) the same site publishes. Marks are at the centre of the
                    district the row names (tr_places.json, from Wikidata), never on the
                    parcel; sheet, block and parcel numbers are not kept. Agendas published as
                    scans cannot be read. New files are read each day, newest first.

  cz_mo_decisions   Czech Republic, Ministry of Defence: what it decided each year on requests
                    to set up, move, change or remove a war grave (annual reports on the care
                    of war graves, 2022 to 2025; the 2022 report is a scan, read separately).
                    Nothing is fetched here: build_cz_mo_decisions.py reads the report PDFs
                    by hand-run and writes cz_mo_decisions.json. Marks are on the municipality
                    or cadastre the report names (Wikidata's point), blurred to about 5 km.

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


# ---------------------------------------------------------------- Round 6: Asia and the Pacific

TEPAPA = "https://www.tepapa.govt.nz"
TEPAPA_PAGES = {"international": TEPAPA + "/international-repatriation",
                "domestic": TEPAPA + "/about/repatriation/domestic-repatriation"}
TEPAPA_AT = (-41.2906, 174.7819)          # Te Papa, Wellington (Wikidata Q915603)
# Where each holder is. An institution is placed on its own building when Wikidata has it
# (checked to lie within 60 km of the city Te Papa's list names); otherwise on that city.
# All coordinates from Wikidata (CC0); the Q-number is beside each.
TP_INST = {
    'American Museum of Natural History': (40.7808, -73.9744),  # Q217717
    'Australian Museum': (-33.8743, 151.213),  # Q769416
    'Beneski Museum of Natural History, Amherst College': (42.3721, -72.5142),  # Q4887514
    'Bexhill Museum': (50.8374, 0.4659),  # Q15921706
    'Bishop Museum, Hawai’i & National Burials Programme': (21.3333, -157.8706),  # Q826520
    'British Museum (partial approval for kōiwi tangata only)': (51.5194, -0.1269),  # Q6373
    'Charité – Universitätsmedizin': (52.5269, 13.3772),  # Q162684
    'Cuming Museum': (51.4908, -0.0972),  # Q5194089
    'De Young Museum': (37.7715, -122.4687),  # Q1470276
    'Falconer Museum': (57.6093, -3.6119),  # Q43550336
    'Georg-August-Universität Göttingen': (51.534, 9.9379),  # Q152838
    'Hancock Museum': (54.98, -1.613),  # Q5647057
    'Hunterian Museum and Art Gallery, University of Glasgow': (55.8719, -4.2886),  # Q1465387
    'Karolinska Institutet': (59.3489, 18.0267),  # Q219564
    'Kelvingrove Art Gallery and Museum': (55.8686, -4.2906),  # Q1061094
    'Linden Museum': (48.7825, 9.1703),  # Q454416
    'Lund University': (55.7058, 13.1933),  # Q218506
    'Manchester Museum': (53.4664, -2.2344),  # Q2087619
    'Marischal Museum': (57.1497, -2.0962),  # Q15247922
    'Montreal Museum of Fine Arts': (45.4991, -73.5798),  # Q860812
    'Museum Vrolik': (52.2944, 4.9604),  # Q2480545
    'Museum Wiesbaden': (50.0775, 8.2458),  # Q316514
    'Museum der kulturen Basel': (47.5572, 7.5908),  # Q639818
    'Museum of Archaeology and Anthropology, University of Cambridge': (52.2027, 0.121),  # Q1954733
    'Musée des Confluences': (45.7324, 4.8179),  # Q8352
    'National Museum of Australia': (-35.2931, 149.121),  # Q1967496
    'National Museum of Denmark': (55.6747, 12.5747),  # Q648166
    'National Museum of Natural History, Smithsonian Institution': (38.8913, -77.0259),  # Q148554
    'National Museums Liverpool': (53.4078, -2.9892),  # Q1967497
    'Peabody Essex Museum': (42.5222, -70.8925),  # Q3373790
    'Peabody Museum of Archaeology and Ethnology, Harvard University': (42.3782, -71.1148),  # Q1249027
    'Pitt Rivers Museum': (51.7586, -1.255),  # Q1456119
    'Queensland Museum': (-27.4732, 153.0174),  # Q1537684
    'Royal Albert Memorial Museum': (50.7251, -3.5323),  # Q7373646
    'Royal College of Surgeons of England': (51.5153, -0.1158),  # Q1584160
    'Royal Ontario Museum': (43.6676, -79.3947),  # Q649250
    'Saffron Walden Museum': (52.0253, 0.2418),  # Q992960
    'South Australian Museum': (-34.9205, 138.6032),  # Q2546445
    'Stanford University': (37.4275, -122.1703),  # Q41506
    'Suffolk Regiment Museum': (52.2477, 0.6999),  # Q98088434
    'Swansea Museum': (51.6178, -3.9381),  # Q7653706
    'Ulster Museum': (54.582, -5.935),  # Q3547979
    'University of Birmingham': (52.4506, -1.9306),  # Q223429
    'University of British Columbia': (49.2647, -123.2528),  # Q391028
    'University of Edinburgh': (55.9474, -3.1872),  # Q160302
    'University of Melbourne': (-37.7963, 144.9614),  # Q319078
    'Weltmuseum Wien': (48.205, 16.3631),  # Q686488
    'Woburn Abbey': (51.983, -0.5967),  # Q1629626
    'Yale Peabody Museum': (41.3158, -72.9212),  # Q122945
}
TP_CITY = {
    'Aberdeen': (57.15, -2.1),  # Q36405
    'Adelaide': (-34.9275, 138.6),  # Q5112
    'Amherst (MA)': (42.3667, -72.5167),  # Q49164
    'Amsterdam': (52.3667, 4.8833),  # Q727
    'Basel': (47.5581, 7.5878),  # Q78
    'Bedfordshire': (52.0833, -0.4167),  # Q23143
    'Belfast': (54.5967, -5.93),  # Q10686
    'Berlin': (52.5167, 13.3833),  # Q64
    'Birmingham': (52.4805, -1.8982),  # Q20986424
    'Boston (MA)': (42.3603, -71.0578),  # Q100
    'Bremen': (53.1333, 8.7333),  # Q1209
    'Brisbane': (-27.4678, 153.0278),  # Q34932
    'Buenos Aires': (-34.5997, -58.3819),  # Q1486
    'Cambridge': (52.1971, 0.1282),  # Q21713103
    'Canberra': (-35.2931, 149.1269),  # Q3114
    'Cardiff': (51.4817, -3.1792),  # Q10690
    'Chicago (IL)': (41.8819, -87.6278),  # Q1297
    'Cologne': (50.9422, 6.9578),  # Q365
    'Connecticut': (41.6, -72.7),  # Q779
    'Copenhagen': (55.6761, 12.5689),  # Q1748
    'Dublin': (53.3497, -6.2603),  # Q1761
    'Dunkurque': (51.0378, 2.3764),  # Q45797
    'Edinburgh': (55.9533, -3.1892),  # Q23436
    'Essex': (51.7773, 0.5284),  # Q67442940
    'Exeter': (50.7168, -3.5095),  # Q21886091
    'Forres (Moray) Scotland': (57.6086, -3.6157),  # Q1010531
    'Frankfurt': (50.1106, 8.6822),  # Q1794
    'Geneva': (46.2, 6.15),  # Q71
    'Glasgow': (55.8611, -4.25),  # Q4093
    'Goettingen': (51.5339, 9.9356),  # Q3033
    'Gothenburg': (57.7075, 11.9675),  # Q25287
    'Guernsey': (49.4558, -2.5775),  # Q3311985
    'Göttingen': (51.5339, 9.9356),  # Q3033
    'Hamburg': (53.55, 10.0),  # Q1055
    "Hawai'i": (21.5, -158.0),  # Q782
    'Hildesheim': (52.08, 9.92),  # Q5978
    'Leeds': (53.7992, -1.5492),  # Q774015
    'Leiden': (52.16, 4.49),  # Q43631
    'Leipzig': (51.3406, 12.3747),  # Q2079
    'Lille': (50.6319, 3.0575),  # Q648
    'Liverpool': (53.4072, -2.9917),  # Q24826
    'London': (51.5072, -0.1275),  # Q84
    'London, England': (51.5072, -0.1275),  # Q84
    'Lund': (55.7083, 13.1992),  # Q2167
    'Lyon': (45.7675, 4.835),  # Q456
    'Manchester': (53.4167, -2.25),  # Q21525592
    'Manchester, England': (53.4167, -2.25),  # Q21525592
    'Mannheim': (49.4878, 8.4661),  # Q2119
    'Marseille': (43.2967, 5.3764),  # Q23482
    'Melbourne': (-37.8142, 144.9631),  # Q3141
    'Milwaukee (WI)': (43.05, -87.95),  # Q37836
    'Montpellier': (43.6109, 3.8772),  # Q6441
    'Montreal City': (45.5033, -73.5868),  # Q340
    'Nantes': (47.2172, -1.5539),  # Q12191
    'New York (NY)': (40.7128, -74.0061),  # Q60
    'Newcastle': (54.9778, -1.6133),  # Q1425428
    'North Yorkshire': (54.1, -1.35),  # Q23086
    'Oklahoma': (35.5, -98.0),  # Q1649
    'Oslo': (59.9133, 10.7389),  # Q585
    'Ottawa': (45.4247, -75.695),  # Q1930
    'Oxford': (51.7531, -1.2385),  # Q20986484
    'Oxford, England': (51.7531, -1.2385),  # Q20986484
    'Paris': (48.8567, 2.3522),  # Q90
    'Perth': (56.3958, -3.4333),  # Q203000
    'Philadelphia (PA)': (39.9528, -75.1636),  # Q1345
    'Plymouth': (50.3714, -4.1422),  # Q43382
    'Rhode Island (RI)': (41.7, -71.5),  # Q1387
    'Rouen': (49.4431, 1.1025),  # Q30974
    'Salem (MA)': (42.5168, -70.8985),  # Q54140
    'San Francisco': (37.775, -122.4194),  # Q62
    'Sens': (48.1972, 3.2833),  # Q212420
    'Sheffield': (53.4167, -1.5),  # Q12956644
    'Sheffield, England': (53.4167, -1.5),  # Q12956644
    'Staffordshire': (52.8242, -2.0436),  # Q67574558
    'Stockholm': (59.3294, 18.0686),  # Q1754
    'Stuttgart': (48.7775, 9.18),  # Q1022
    'Suffolk': (52.2, 1.0),  # Q23111
    'Sussex': (50.9471, -0.1414),  # Q23346
    'Swansea': (51.6167, -3.95),  # Q23051
    'Sydney': (-33.8678, 151.21),  # Q3130
    'Tasmania': (-42.0, 147.0),  # Q34366
    'Toronto': (43.6703, -79.3867),  # Q172
    'Vancouver': (49.2608, -123.1139),  # Q24639
    'Vienna': (48.2083, 16.3725),  # Q1741
    'Warrington': (53.3889, -2.5961),  # Q894095
    'Washington D.C': (38.895, -77.0367),  # Q61
    'Wiesbaden': (50.0825, 8.24),  # Q1721
}


def _tp_rows(url):
    import html as _h
    s = get(url).decode("utf-8", "replace")
    rows = []
    for tr in re.findall(r"<tr.*?</tr>", s, re.S):
        cells = [_h.unescape(re.sub(r"<[^>]+>|\s+", " ", c)).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        links = re.findall(r'href="([^"]+)"', tr)
        if cells and re.fullmatch(r"\d{4}", cells[0]):
            rows.append((cells, links))
    return rows


def nz_tepapa_repatriations():
    """Te Papa's two published lists: ancestral remains returned to Aotearoa New Zealand by
    museums and universities abroad, and remains Te Papa has handed back to iwi at home."""
    out = []
    intl = _tp_rows(TEPAPA_PAGES["international"])
    dom = _tp_rows(TEPAPA_PAGES["domestic"])
    if len(intl) < 100 or len(dom) < 25:
        raise RuntimeError("lists look cut short: %d and %d rows" % (len(intl), len(dom)))
    for cells, _ in intl:
        year, inst, city = cells[0], cells[1], cells[2]
        country = cells[3] if len(cells) > 3 else ""
        if inst in TP_INST:
            (lat, lng), geo, lvl = TP_INST[inst], "exact", "institution"
        elif city in TP_CITY:
            (lat, lng), geo, lvl = TP_CITY[city], "admin", "city"
        else:
            (lat, lng), geo, lvl = TEPAPA_AT, "admin", "none"
        out.append({
            "name": ("%s, %s -- returned M\u0101ori or Moriori ancestral remains to Aotearoa New Zealand, %s"
                     % (inst, city, year))[:230],
            "kind": "repatriation", "posture": "redress", "trigger": "research",
            "country": {"England": "United Kingdom", "Scotland": "United Kingdom", "Wales": "United Kingdom",
                        "Republic of Ireland": "Ireland", "Guernsey Island": "Guernsey",
                        "United States of America": "United States"}.get(country, country),
            "region": city, "url": TEPAPA_PAGES["international"], "source": "nz_tepapa_repatriations",
            "lat": lat, "lng": lng, "geo": geo, "place_level": lvl,
            "actor": inst, "date": year, "list": "international",
            "desc": "%s, %s, %s. Year of return: %s." % (inst, city, country, year), "lang": "en", "impact": 3})
    for cells, links in dom:
        year, who = cells[0], cells[1]
        report = cells[2] if len(cells) > 2 else ""
        link = links[0] if links else ""
        if link.startswith("/"):
            link = TEPAPA + link
        cast = bool(re.search(r"plaster cast", who, re.I))
        out.append({
            "name": ("Te Papa returned %s to %s, %s" % ("a plaster cast" if cast else "ancestral remains",
                                                         re.sub(r"\s*\(plaster cast\)", "", who), year))[:230],
            "kind": "reinterment", "posture": "redress", "trigger": "research",
            "country": "New Zealand", "region": "Wellington",
            "url": link or TEPAPA_PAGES["domestic"], "source": "nz_tepapa_repatriations",
            "lat": TEPAPA_AT[0], "lng": TEPAPA_AT[1], "geo": "exact", "place_level": "institution",
            "actor": "Museum of New Zealand Te Papa Tongarewa (Karanga Aotearoa Repatriation Programme)",
            "date": year, "list": "domestic", "cast": cast,
            "desc": ("Returned to: %s. Year: %s.%s" % (who, year, (" Report: " + report) if report else "")),
            "lang": "en", "impact": 3})
    print("  nz_tepapa_repatriations: %d international, %d domestic" % (len(intl), len(dom)))
    return out


MLIT_AINU = "https://www.mlit.go.jp/hkb/hkb_fr1_000008.html"
MEXT_UNIV_2019 = ("https://www.mext.go.jp/component/a_menu/science/detail/__icsFiles/afieldfile/"
                  "2019/04/25/1376459_4_1.pdf")
BUNKA_MUSEUMS_2022 = "https://www.bunka.go.jp/seisaku/bunkazai/ainu/pdf/93737701_03.pdf"
# Municipalities named in the government's list of Ainu remains, and the holders.
# Wikidata (CC0) coordinates and English names; the Q-number is beside each.
JP_PLACES = {
    '赤井川村': (43.0835, 140.8136, 'Akaigawa'),  # Q1354513
    '厚真町': (42.7237, 141.8779, 'Atsuma'),  # Q1354230
    '厚岸町': (43.052, 144.8473, 'Akkeshi'),  # Q419720
    '網走市': (44.0206, 144.2736, 'Abashiri'),  # Q305640
    '石狩市': (43.1714, 141.3155, 'Ishikari'),  # Q693221
    '岩内町': (42.9798, 140.5146, 'Iwanai'),  # Q1354481
    '浦河町': (42.1683, 142.7683, 'Urakawa'),  # Q1355506
    '江差町': (41.8691, 140.1274, 'Esashi'),  # Q1348738
    '枝幸町': (44.9387, 142.5814, 'Esashi'),  # Q1210596
    '択捉': (45.225, 147.875, 'Iturup'),  # Q215727
    '恵庭市': (42.8826, 141.5778, 'Eniwa'),  # Q733979
    'えりも町': (42.0163, 143.1484, 'Erimo'),  # Q187124
    '遠軽町': (44.0621, 143.5276, 'Engaru'),  # Q1348788
    '大空町': (43.9119, 144.1726, 'Ozora'),  # Q1208839
    '興部町': (44.4699, 143.124, 'Okoppe'),  # Q1348729
    '長万部町': (42.5136, 140.3804, 'Oshamambe'),  # Q1354333
    '小樽市': (43.1907, 140.9944, 'Otaru'),  # Q242108
    '小平町': (44.0154, 141.6627, 'Obira'),  # Q1348684
    '上ノ国町': (41.8011, 140.1214, 'Kaminokuni'),  # Q1354203
    '神恵内村': (43.1435, 140.4307, 'Kamoenai'),  # Q644751
    '北見市': (43.8031, 143.8947, 'Kitami'),  # Q265555
    '共和町': (42.9804, 140.6112, 'Kyowa'),  # Q1354347
    '国後': (44.07, 145.77, 'Kunashir Island'),  # Q847285
    '栗山町': (43.0563, 141.7843, 'Kuriyama'),  # Q1357008
    '札幌市': (43.0619, 141.3544, 'Sapporo'),  # Q37951
    '様似町': (42.1278, 142.9337, 'Samani'),  # Q1208030
    '標津町': (43.6614, 145.1313, 'Shibetsu'),  # Q1186204
    '島牧村': (42.7005, 140.0615, 'Shimamaki'),  # Q1354462
    '積丹町': (43.2987, 140.598, 'Shakotan'),  # Q1354431
    '斜里町': (43.9115, 144.6708, 'Shari'),  # Q1365478
    '新ひだか町': (42.3413, 142.3686, 'Shinhidaka'),  # Q1210679
    '寿都町': (42.791, 140.2288, 'Suttsu'),  # Q1355602
    'せたな町': (42.4171, 139.883, 'Setana'),  # Q1036505
    '伊達市': (42.4719, 140.8647, 'Date'),  # Q693178
    '千島': (47.0, 152.1, 'Kuril Islands'),  # Q80389
    '千歳市': (42.821, 141.6509, 'Chitose'),  # Q693237
    '洞爺湖町': (42.5512, 140.7641, 'Tōyako-chō'),  # Q1022930
    '苫小牧市': (42.6341, 141.6055, 'Tomakomai'),  # Q390413
    '苫前町': (44.306, 141.653, 'Tomamae'),  # Q1355396
    '泊村': (43.0632, 140.4987, 'Tomari'),  # Q268750
    '豊浦町': (42.5834, 140.7119, 'Toyoura'),  # Q1354284
    '豊頃町': (42.801, 143.5059, 'Toyokoro'),  # Q1210588
    '中標津町': (43.5552, 144.9714, 'Nakashibetsu'),  # Q514324
    '名寄市': (44.3559, 142.4632, 'Nayoro'),  # Q820725
    '新冠町': (42.3624, 142.3184, 'Niikappu'),  # Q1355583
    '仁木町': (43.1517, 140.766, 'Niki'),  # Q1354360
    '根室市': (43.3301, 145.5829, 'Nemuro'),  # Q502205
    '登別市': (42.4656, 141.0758, 'Noboribetsu'),  # Q428989
    '函館市': (41.7687, 140.7289, 'Hakodate'),  # Q26418
    '羽幌町': (44.3606, 141.6973, 'Haboro'),  # Q1357163
    '浜頓別町': (45.1238, 142.3598, 'Hamatonbetsu'),  # Q1210124
    '日高町': (42.4803, 142.0743, 'Hidaka'),  # Q1354380
    '広尾町': (42.2859, 143.3116, 'Hiroo'),  # Q1210489
    '古平町': (43.2653, 140.6389, 'Furubira'),  # Q524318
    '北斗市': (41.8241, 140.653, 'Hokuto'),  # Q842301
    '増毛町': (43.856, 141.5251, 'Mashike'),  # Q746578
    '室蘭市': (42.3152, 140.974, 'Muroran'),  # Q496667
    '芽室町': (42.9119, 143.0508, 'Memuro'),  # Q1210480
    '森町': (42.105, 140.5764, 'Mori'),  # Q1354319
    '八雲町': (42.256, 140.2652, 'Yakumo'),  # Q1354242
    '夕張市': (43.0568, 141.9739, 'Yubari'),  # Q637145
    '余市町': (43.1953, 140.7835, 'Yoichi'),  # Q1348748
    '利尻富士町': (45.2476, 141.2146, 'Rishirifuji'),  # Q1355406
    '留萌市': (43.941, 141.637, 'Rumoi'),  # Q714628
    '礼文町': (45.303, 141.0477, 'Rebun'),  # Q1272571
    '稚内市': (45.3325, 141.8283, 'Wakkanai'),  # Q267894
}
JP_INST = {
    '北海道大学': (43.0747, 141.3408, 'Hokkaido University'),  # Q1057199
    '東北大学': (38.2542, 140.8736, 'Tohoku University'),  # Q1062129
    '東京大学': (35.7134, 139.7623, 'University of Tokyo'),  # Q7842
    '新潟大学': (37.8677, 138.9426, 'Niigata University'),  # Q267111
    '京都大学': (35.0262, 135.7808, 'Kyoto University'),  # Q336264
    '大阪大学': (34.8192, 135.5267, 'University of Osaka'),  # Q651233
    '札幌医科大学': (43.0556, 141.3317, 'Sapporo Medical University'),  # Q835726
    '大阪市立大学': (34.5927, 135.5075, 'Osaka City University'),  # Q1143396
    '天理大学': (34.5975, 135.845, 'Tenri University'),  # Q4387971
    '岡山理科大学': (34.6961, 133.9269, 'Okayama University of Science'),  # Q3521222
    '東京医科歯科大学': (35.7014, 139.7653, 'Tokyo Medical and Dental University'),  # Q3180921
    '北海道博物館': (43.053, 141.4966, 'Hokkaido Museum'),  # Q11403709
    '北海道立埋蔵文化財センター': (43.0602, 141.4944, 'Hokkaido Archaeological Operations Center'),  # Q11402962
    '市立函館博物館': (41.7559, 140.7146, 'Hakodate City Museum'),  # Q11480647
    '小樽市総合博物館': (43.2113, 141.0013, 'Otaru Museum'),  # Q11462160
    '室蘭市民俗資料館': (42.3689, 140.951, 'Muroran Historical Museum'),  # Q123126930
    '夕張市石炭博物館': (43.0684, 141.9892, 'Yūbari Coal Mine Museum'),  # Q11430194
    '網走市立郷土博物館': (44.0177, 144.2691, 'Abashiri City Folk Museum'),  # Q11607220
    '苫小牧市美術博物館': (42.6375, 141.613, 'Tomakomai City Museum'),  # Q17222455
    '紋別市立博物館': (44.3555, 143.353, 'Mombetsu Municipal Museum'),  # Q105728168
    '根室市歴史と自然の資料館': (43.2887, 145.5903, 'Nemuro City Museum of History and Nature'),  # Q104847273
    '伊達市噴火湾文化研究所': (42.4812, 140.8551, 'Date City Institute of Funkawan Culture'),  # Q104236483
    'いしかり砂丘の風資料館': (43.2464, 141.3502, 'Ishikari Local Museum'),  # Q64143355
    '八雲町郷土資料館': (42.2545, 140.2683, 'Yakumo Town Museum'),  # Q11391845
    '厚岸町海事記念館': (43.0512, 144.8491, 'Akkeshi Maritime Museum'),  # Q104239410
    '東京国立博物館': (35.7189, 139.7764, 'Tokyo National Museum'),  # Q653433
    'ウポポイ': (42.5603, 141.3655, 'Upopoy'),  # Q76283211
}

JP_INST_MORE = {   # holders Wikidata gives no point for: placed on their town, or city
    "南山大学": (35.1814, 136.9064, "Nanzan University"),                      # Nagoya, Q11751
    "釧路市埋蔵文化財調査センター": (42.9849, 144.3817, "Kushiro City Buried Cultural Property Research Center"),  # Kushiro, Q271917
    "上之国館調査整備センター": (41.8011, 140.1214, "Kaminokuni-date Research and Maintenance Center"),  # Kaminokuni, Q1354203
    "豊浦町中央公民館": (42.5834, 140.7119, "Toyoura Town Central Community Hall"),     # Toyoura, Q1354284
    "ベルリン人類学民俗学先史学協会": (52.5167, 13.3833, "Berlin Society for Anthropology, Ethnology and Prehistory (BGAEU)"),  # Berlin, Q64
    "オーストラリア国立博物館": (-35.2931, 149.121, "National Museum of Australia"),   # Q1967496
    "ミュージアムズ・ビクトリア": (-37.8033, 144.9717, "Museums Victoria"),          # Q500890
    "エディンバラ大学": (55.9474, -3.1872, "University of Edinburgh"),               # Q160302
    "自然史博物館": (51.4961, -0.1761, "Natural History Museum, London"),            # Q309388
}
JP_EXACT = set(JP_INST) | {"オーストラリア国立博物館", "ミュージアムズ・ビクトリア", "エディンバラ大学", "自然史博物館"}
_FW = str.maketrans("０１２３４５６７８９，", "0123456789,")


def _pdf_text(url):
    import subprocess, tempfile
    data = get(url, timeout=240)
    with tempfile.TemporaryDirectory() as d:
        pdf, txt = os.path.join(d, "a.pdf"), os.path.join(d, "a.txt")
        open(pdf, "wb").write(data)
        subprocess.run(["pdftotext", "-layout", pdf, txt], timeout=300, check=True)
        return open(txt, encoding="utf-8", errors="replace").read()


def _jp_table(text, names):
    """Rows of a count table whose names may be split over lines: name -> [bodies, named, boxes]."""
    rows, cur, done = {}, None, False
    for line in text.translate(_FW).splitlines():
        s = re.sub(r"[（(][^）)]*[）)]", "", line).strip()
        if s.startswith("計"):
            if cur and done:
                rows.setdefault(cur[0], cur[1])
            cur, done = None, False
            continue
        counts = re.findall(r"([\d,]+)\s*(体|箱)", s)
        label = re.sub(r"[\d,]+\s*(体|箱)?|\s+", "", s)
        if label:
            if cur is None or done:
                if cur and done:
                    rows.setdefault(cur[0], cur[1])
                cur, done = None, False
                if any(n.startswith(label) for n in names):
                    cur = [label, [0, 0, 0]]
            elif any(n.startswith(cur[0] + label) for n in names):
                cur[0] += label
            if cur:
                done = cur[0] in names
        if cur:
            bodies = [int(c.replace(",", "")) for c, u in counts if u == "体"]
            boxes = [int(c.replace(",", "")) for c, u in counts if u == "箱"]
            if bodies:
                cur[1][0] = cur[1][0] or bodies[0]
                if len(bodies) > 1:
                    cur[1][1] = bodies[1]
            if boxes:
                cur[1][2] = boxes[0]
    if cur and done:
        rows.setdefault(cur[0], cur[1])
    return rows


def _reiwa(text):
    m = re.search(r"令和\s*(\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日", text.translate(_FW))
    return "%d-%02d-%02d" % (2018 + int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else ""


def _jp_say(n, boxes=0, named=0):
    parts = []
    if n:
        parts.append("{:,} individual{}".format(n, "" if n == 1 else "s"))
    if boxes:
        parts.append("{:,} box{} of bones that could not be sorted into individuals".format(boxes, "" if boxes == 1 else "es"))
    s = " and ".join(parts) or "none"
    if named:
        s += " (%d of them identified by name)" % named
    return s


def jp_ainu_remains():
    """Japan's government lists of Ainu remains taken for study: who held them, how many went
    to the memorial at Upopoy in Shiraoi, and the places they were taken from."""
    page = get(MLIT_AINU).decode("utf-8", "replace")
    links = {re.sub(r"<[^>]+>|\s+", "", t): h for h, t in re.findall(r'href="([^"]+\.pdf)"[^>]*>(.*?)</a>', page, re.S)}
    counts_url = next((h for t, h in links.items() if "集約されたアイヌ遺骨の数" in t), None)
    list_url = next((h for t, h in links.items() if "管理するアイヌ遺骨等の情報" in t), None)
    if not counts_url or not list_url:
        raise RuntimeError("MLIT page no longer links the two lists")
    counts_url, list_url = (urllib.parse.urljoin(MLIT_AINU, u) for u in (counts_url, list_url))
    ctext, ltext = _pdf_text(counts_url), _pdf_text(list_url)
    utext, mtext = _pdf_text(MEXT_UNIV_2019), _pdf_text(BUNKA_MUSEUMS_2022)
    names = set(JP_INST) | set(JP_INST_MORE)
    asof = _reiwa(ctext)
    moved = _jp_table(ctext, names)
    held_u = _jp_table(utext[:utext.find("５．")] if "５．" in utext else utext, names)
    held_m = _jp_table(mtext[:mtext.find("５．")] if "５．" in mtext else mtext, names)
    if len(moved) < 20 or len(held_u) < 12 or len(held_m) < 18:
        raise RuntimeError("tables read short: %d moved, %d universities, %d museums"
                           % (len(moved), len(held_u), len(held_m)))
    out = []
    for jn in sorted(set(moved) | set(held_u) | set(held_m)):
        lat, lng, en = JP_INST.get(jn) or JP_INST_MORE[jn]
        parts = []
        if jn in held_u:
            n, named, boxes = held_u[jn]
            parts.append("In the education ministry's survey of April 2019 it held %s." % _jp_say(n, boxes, named))
        if jn in held_m:
            n, named, boxes = held_m[jn]
            parts.append("In the Agency for Cultural Affairs' survey of 1 June 2022 it held %s." % _jp_say(n, boxes, named))
        if jn in moved:
            n, named, boxes = moved[jn]
            parts.append("By %s, %s had been moved to the memorial at Upopoy in Shiraoi, Hokkaido." % (asof or "the latest count", _jp_say(n, boxes, named)))
        out.append({
            "name": "%s (%s) -- Ainu remains%s" % (en, jn, " moved to the memorial at Upopoy" if jn in moved else " held"),
            "kind": "transfer" if jn in moved else "holding", "posture": "watch", "trigger": "research",
            "country": "", "region": "", "url": counts_url if jn in moved else (MEXT_UNIV_2019 if jn in held_u else BUNKA_MUSEUMS_2022),
            "source": "jp_ainu_remains", "lat": lat, "lng": lng,
            "geo": "exact" if jn in JP_EXACT else "admin", "place_level": "institution" if jn in JP_EXACT else "town",
            "actor": en, "date": asof if jn in moved else ("2022-06-01" if jn in held_m else "2019-04"),
            "desc": " ".join(parts), "lang": "ja", "impact": 3, "list": "holder",
            "count": (moved.get(jn) or held_m.get(jn) or held_u.get(jn))[0] or None})
    lat, lng, en = JP_INST["ウポポイ"]
    sum_b = sum(v[0] for v in moved.values())
    sum_x = sum(v[2] for v in moved.values())
    out.append({
        "name": "Memorial at Upopoy, Shiraoi -- Ainu remains gathered from universities and museums",
        "kind": "holding", "posture": "watch", "trigger": "research", "country": "Japan", "region": "Hokkaido",
        "url": counts_url, "source": "jp_ainu_remains", "lat": lat, "lng": lng, "geo": "exact",
        "place_level": "institution", "actor": "Japan, Ministry of Land, Infrastructure, Transport and Tourism (Hokkaido Bureau)",
        "date": asof, "list": "memorial", "count": sum_b,
        "desc": ("By %s the memorial facility held %s, moved there from %d universities, museums and "
                 "institutions in Japan and abroad." % (asof, _jp_say(sum_b, sum_x), len(moved))),
        "lang": "ja", "impact": 3})
    # The list of remains now at the memorial, by the place they were dug up or found.
    lt = ltext.translate(_FW)
    secs = re.split(r"\n\s*【([^】]+)】\s*\n", lt)
    holders = sorted(names, key=len, reverse=True)
    for i in range(1, len(secs) - 1, 2):
        place, body = re.sub(r"\s+", "", secs[i]), secs[i + 1]
        if place not in JP_PLACES:
            if place not in ("目次", "その他"):
                print("  jp_ainu_remains: no place for", place)
            continue
        lines = body.splitlines()
        nums, who, years = set(), {}, []
        for j, line in enumerate(lines):
            m = re.match(r"\s*(\d{1,4})\s{2,}(\S+)", line)
            if not m:
                continue
            nums.add(int(m.group(1)))
            y = re.match(r"(\d{4})", m.group(2))
            if y:
                years.append(int(y.group(1)))
            near = " ".join(lines[max(0, j - 1):j + 2])
            h = next((n for n in holders if n in line), None) or next((n for n in holders if n in near), None)
            if h:
                who[h] = who.get(h, 0) + 1
        if not nums:
            continue
        lat, lng, en = JP_PLACES[place]
        byw = ", ".join("%s %d" % ((JP_INST.get(h) or JP_INST_MORE[h])[2], c)
                        for h, c in sorted(who.items(), key=lambda kv: -kv[1]))
        span = (("%d" % min(years)) if min(years) == max(years) else "%d to %d" % (min(years), max(years))) if years else ""
        out.append({
            "name": "%s (%s) -- Ainu remains taken from graves here, now at the memorial at Upopoy" % (en, place),
            "kind": "exhumation", "posture": "harm", "trigger": "research",
            "country": "", "region": "Hokkaido" if 41 < lat < 46 and lng < 146 else "",
            "url": list_url, "source": "jp_ainu_remains",
            "lat": blur(lat), "lng": blur(lng), "geo": "coarsened", "place_level": "municipality",
            "true_lat": lat, "true_lng": lng,
            "actor": ", ".join((JP_INST.get(k) or JP_INST_MORE[k])[2] for k, _ in sorted(who.items(), key=lambda kv: -kv[1])),
            "date": asof, "list": "place", "entries": len(nums), "count": len(nums),
            "desc": ("%d entr%s in the government's list of Ainu remains now held at the memorial, with %s as the place "
                     "they were dug up or found. One person can be listed under two or three places when the "
                     "record does not say which.%s%s" % (len(nums), "y" if len(nums) == 1 else "ies", place,
                     (" Dated finds: " + span + ".") if span else " No dates given.",
                     (" Held before by: " + byw + ".") if byw else "")),
            "lang": "ja", "impact": 3})
    for r in out:
        if not r["country"]:
            r["country"] = _ha_country(r.pop("true_lat", r["lat"]), r.pop("true_lng", r["lng"])) or "Japan"
        r.pop("true_lat", None); r.pop("true_lng", None)
    print("  jp_ainu_remains: %d holders, %d places, list of %s" % (
        sum(r.get("list") == "holder" for r in out), sum(r.get("list") == "place" for r in out), asof))
    return out


# ---------------------------------------------------------------------------------------
# Round 7 (December 2026), Australia: Western Australia, Queensland, South Australia
# ---------------------------------------------------------------------------------------
WA = "https://www.wa.gov.au"
WA_PAGES = (WA + "/government/document-collections/aboriginal-cultural-heritage-committee",
            WA + "/government/document-collections/aboriginal-cultural-material-committee")
WA_PERTH = (-31.955833, 115.859722)       # Perth (Wikidata Q3183): the Minister and DPLH
SLIP = "https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services"
_WA_DATE = (r"\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|"
            r"November|December)\s+\d{4}")
_WA_MONTH = re.compile(r"(?:January|February|March|April|May|June|July|August|September|October|"
                       r"November|December)\s+\d{4}$", re.I)
_WA_TEN = re.compile(r"\b(M|E|L|P|G|R)\s?(\d{2})\s?[/-]\s?(\d{1,5})\b")
_WA_TEN_SA = re.compile(r"\b(ML|M|G|L)\s?(\d{1,4})\s?SA\b|\bMin(?:eral|ing) Lease\s?(\d{1,4})\s?SA\b|"
                        r"\bAM\s?70/(\d{1,4})\b", re.I)
_WA_STATUS = re.compile(r"Consent|Declined|No sites|Withdrawn|Pending|Awaiting|Permission to use", re.I)
_WA_MINING = re.compile(r"\bmin(?:e|es|ing)\b|\bpits?\b|\bore\b|tailings|exploration|drilling|"
                        r"quarry|lithium|gold|iron|nickel|mineral|tenement", re.I)
_WA_WORKS = re.compile(r"\broads?\b|highway|bridge|rail|pipeline|water|drain|culvert|sewer|"
                       r"power|transmission|fibre|cable|telecommunication|port\b|jetty|airport|"
                       r"bus\b|freeway|fwy|wall", re.I)


def _wa_pdfs():
    """Every decisions PDF linked from the two committee pages, with its link text."""
    out = []
    for page in WA_PAGES:
        s = get(page).decode("utf-8", "replace")
        for href, text in re.findall(r'<a[^>]*href="(/system/files/[^"]+\.pdf)"[^>]*>([^<]+)', s):
            # The committee's reassessments of whether a place is a site are a site register:
            # left out (SOURCES.md, section 3a).
            if re.search(r"decision", text, re.I) and not re.search(r"reassess", text, re.I):
                out.append((WA + href, re.sub(r"\s*\(PDF[^)]*\)\s*$", "", text).strip()))
    seen, uniq = set(), []
    for u, t in out:
        if u not in seen:
            seen.add(u)
            uniq.append((u, t))
    return uniq


def _wa_bands(pg):
    """Row and column edges of the decisions table on one page: the thin black rules."""
    def black(r):
        c = r.get("non_stroking_color")
        if isinstance(c, (list, tuple)):
            return all(abs(v) < 0.05 for v in c) if c else True
        return c in (0, 0.0, None)
    rl = [r for r in pg.rects if black(r)] + list(pg.lines)
    vs = [r for r in rl if r["x1"] - r["x0"] < 3 and r["bottom"] - r["top"] > 5]
    hs = [r for r in rl if r["bottom"] - r["top"] < 3]
    if not vs or not hs:
        return None, None
    x0, x1 = min(r["x0"] for r in vs), max(r["x0"] for r in vs)
    cov = {}
    for r in hs:
        cov.setdefault(round(r["top"]), []).append((r["x0"], r["x1"]))
    ys = []
    for y, segs in cov.items():
        tot, cur = 0, None
        for a, b in sorted(segs):
            a, b = max(a, x0), min(b, x1)
            if b <= a:
                continue
            if cur and a <= cur[1]:
                cur[1] = max(cur[1], b)
            else:
                tot += (cur[1] - cur[0]) if cur else 0
                cur = [a, b]
        tot += (cur[1] - cur[0]) if cur else 0
        if tot > 0.9 * (x1 - x0):
            ys.append(y)
    rows = []
    for y in sorted(ys):
        if rows and y - rows[-1] < 4:
            rows[-1] = y
        else:
            rows.append(y)
    cols = []
    for x in sorted(set(round(r["x0"]) for r in vs)):
        if not cols or x - cols[-1] >= 8:
            cols.append(x)
    return rows, cols


def _wa_rows(data):
    """The decisions table of one PDF as rows of four cells."""
    import io
    import pdfplumber
    out = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for pg in pdf.pages:
            ys, cols = _wa_bands(pg)
            if not ys or len(cols) < 5:
                continue
            words = pg.extract_words()
            for a, b in zip(ys, ys[1:]):
                cells = [[] for _ in range(len(cols) - 1)]
                for w in words:
                    cy, cx = (w["top"] + w["bottom"]) / 2, (w["x0"] + w["x1"]) / 2
                    if a <= cy < b:
                        for k in range(len(cols) - 1):
                            if cols[k] <= cx < cols[k + 1]:
                                cells[k].append(w)
                                break
                txt = [re.sub(r"\s+", " ", " ".join(w["text"] for w in sorted(
                    c, key=lambda w: (round(w["top"]), w["x0"])))).strip() for c in cells]
                if any(txt):
                    out.append(txt[:3] + [" ".join(txt[3:])])
    return out


def _wa_decision(cell):
    """-> (status, decided, published, rest)"""
    m = re.search(r"(Consent[^0-9]*?|Declined|Consent declined|No sites|Withdrawn by applicant|"
                  r"Permission to use (?:the )?land[^0-9]*|Pending[^0-9]*|Awaiting[^0-9]*)"
                  r"(?=\s*\d|\s*$)", cell, re.I)
    status = re.sub(r"\s+", " ", m.group(1)).strip(" .,") if m else ""
    rest = cell[:m.start()].strip() if m else cell
    dates = re.findall(_WA_DATE, cell)
    pub = re.search(r"Published\s*(" + _WA_DATE + r")", cell)
    decided = next((d for d in dates if not pub or d != pub.group(1)), "")
    return status, decided, pub.group(1) if pub else "", rest


def _wa_tenements(text):
    out = []
    for t, d, n in _WA_TEN.findall(text):
        out.append("%s%s%05d" % (t.ljust(3), d, int(n)))
    for t, n, n2, n3 in _WA_TEN_SA.findall(text):
        # State-agreement leases: "ML 4SA" is a mineral lease (AML7000004), "M 270SA" and
        # "AM70/270" a mining lease (AM 7000270); "Mining Lease 266SA" could be either.
        t = t.upper() if t else ("M" if n3 else "")
        for tt in ([t] if t else ["ML", "M"]):
            out.append(("A" + tt).ljust(3) + "7%06d" % int(n or n2 or n3))
    return sorted(set(out))


def _arcgis_points(layer, where, key, extra=None):
    """{value of key: (lat, lng)} for features matching where: the middle of each shape's box."""
    out, offset = {}, 0
    while True:
        q = {"where": where, "outFields": key, "returnGeometry": "true", "outSR": "4326",
             "maxAllowableOffset": "0.005", "geometryPrecision": "4", "f": "json",
             "resultOffset": str(offset), "resultRecordCount": "1000"}
        q.update(extra or {})
        d = json.loads(get(layer + "/query?" + urllib.parse.urlencode(q)))
        if "error" in d:
            raise RuntimeError("arcgis: %s" % d["error"])
        feats = d.get("features") or []
        for f in feats:
            g = f.get("geometry") or {}
            pts = [p for ring in g.get("rings", []) for p in ring] or ([(g["x"], g["y"])] if "x" in g else [])
            if not pts:
                continue
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            k = str(f["attributes"].get(key, "")).strip()
            box = out.setdefault(k, [min(xs), min(ys), max(xs), max(ys)])
            box[:] = [min(box[0], min(xs)), min(box[1], min(ys)), max(box[2], max(xs)), max(box[3], max(ys))]
        if not d.get("exceededTransferLimit") or not feats:
            break
        offset += len(feats)
    return {k: (round((b[1] + b[3]) / 2, 4), round((b[0] + b[2]) / 2, 4)) for k, b in out.items()}


def _wa_tenement_points(ids):
    """Centres of the mining tenements named, live or dead, from DMIRS via SLIP."""
    pts = {}
    ids = sorted(ids)
    for layer in (SLIP + "/Industry_and_Mining/MapServer/3", SLIP + "/Industry_and_Mining/MapServer/15"):
        todo = [i for i in ids if i not in pts]
        for k in range(0, len(todo), 60):
            chunk = todo[k:k + 60]
            where = " OR ".join("tenid LIKE '%s%%'" % c for c in chunk)
            pts.update(_arcgis_points(layer, where, "tenid"))
    return pts


def _wa_places():
    """WA localities and local-government areas (Landgate via SLIP, CC BY 4.0)."""
    loc = _arcgis_points(SLIP + "/Boundaries/MapServer/16", "1=1", "name")
    lga = _arcgis_points(SLIP + "/Boundaries/MapServer/14", "1=1", "name")
    def lga_name(k):                     # "COOROW, SHIRE OF" -> "Shire of Coorow"
        m = re.match(r"(.+?),\s*(SHIRE|CITY|TOWN) OF$", k.strip(), re.I)
        return ("%s of %s" % (m.group(2).title(), m.group(1).title())) if m else k.title()
    return ({k.lower(): (k.title(), p) for k, p in loc.items() if k},
            {lga_name(k).lower(): (lga_name(k), p) for k, p in lga.items() if k})


_WA_NOT_PLACE = {"bridge", "reserve", "river", "lake", "road", "lot", "plan", "beach", "hill", "hills",
                 "park", "airport", "port", "central", "north", "south", "east", "west", "city",
                 "the lakes", "the vines", "harbour", "forest", "range", "creek", "island"}


_STREET = (r"(?:road|rd|street|st|boulevard|bvd|avenue|ave|terrace|tce|drive|dr|parade|pde|highway|hwy|"
           r"track|lane|way|crescent|place|court|close|reserve)\b")


def _find_place(text, names):
    """The first name from names that the text gives as whole words, not as part of a street
    name; at the same position the longer name wins."""
    low = " " + re.sub(r"[^a-z0-9' -]+", " ", text.lower()) + " "
    best = None
    for n in names:
        if n in _WA_NOT_PLACE or len(n) < 4 or (" %s " % n) not in low:
            continue
        for m in re.finditer(r"(?<= )%s(?= )" % re.escape(n), low):
            # "Butler Boulevard" or "Murray Road" names a street, not the place.
            if re.match(_STREET, low[m.end() + 1:]):
                continue
            if best is None or (m.start(), -len(n)) < best[0]:
                best = ((m.start(), -len(n)), n)
            break
    return best[1] if best else None


def au_wa_s18():
    """Western Australia: the Minister's decisions on notices under section 18 of the Aboriginal
    Heritage Act 1972 (consent to use land that may harm an Aboriginal site), 2010 to now, and on
    amended consents (s.18(6A)) and changes of owner (s.18B)."""
    pdfs = _wa_pdfs()
    if len(pdfs) < 15:
        raise RuntimeError("only %d decision lists found" % len(pdfs))
    raw = []
    for url, title in pdfs:
        part = ("18(6A)" if re.search(r"18\s*\(6A\)", title) else "18B" if re.search(r"18\s*B", title)
                else "18(3)")
        month = ""
        for cells in _wa_rows(get(url)):
            app, land, purp, dec = cells
            joined = " ".join(c for c in cells if c).strip()
            if _WA_MONTH.match(joined):
                month = joined
                continue
            if re.match(r"(?i)(APPLICANT|Recently received|No decisions?\b|Applicant\b|Date ownership|"
                        r"Land subject to|Consent Grantee|Previous land holder)", joined):
                continue
            prev = raw[-1] if raw and raw[-1]["url"] == url else None
            # A row cut by a page break goes on at the top of the next page: no decision of its
            # own, and either no applicant or the tail of one.
            if prev and not _WA_STATUS.search(dec) and (
                    not app or re.match(r"(?:Ltd|Pty|Limited|Inc\b|Co\b|Corporation|[a-z(,&])", app)
                    or not re.search(_WA_DATE, prev["dec"])):
                for k, v in (("applicant", app), ("land", land), ("purpose", purp), ("dec", dec)):
                    prev[k] = (prev[k] + " " + v).strip()
                continue
            raw.append(dict(applicant=app, land=land, purpose=purp, dec=dec, month=month,
                            url=url, title=title, part=part))
    tens = set()
    for r in raw:
        r["ten"] = _wa_tenements(r["land"])
        tens.update(r["ten"])
    tpts = _wa_tenement_points(tens)
    loc, lga = _wa_places()
    out, seen = [], {}
    for r in raw:
        status, decided, pub, before = _wa_decision(r["dec"])
        purpose = (r["purpose"] + " " + before).strip() if before and not status.startswith(before) else r["purpose"]
        purpose = re.sub(r"\s+", " ", purpose).strip()
        land = re.sub(r"\s+", " ", r["land"]).strip()
        app = re.sub(r"\s+", " ", r["applicant"]).strip()
        if not (app or land or purpose):
            continue
        if r["part"] == "18(6A)":
            orig = purpose
            purpose = "change to the consent of %s" % orig if orig else "change to an earlier consent"
        hits = [tpts[t] for t in r["ten"] if t in tpts]
        if hits:
            lat = round(sum(h[0] for h in hits) / len(hits), 4)
            lng = round(sum(h[1] for h in hits) / len(hits), 4)
            geo, lvl, where = "area", "tenement", ""
        else:
            n = _find_place(land, loc) or _find_place(purpose, loc)
            if n:
                where, (lat, lng) = loc[n][0], loc[n][1]
                geo, lvl = "admin", "locality"
            else:
                n = _find_place(land + " " + app, lga)
                if n:
                    where, (lat, lng) = lga[n][0], lga[n][1]
                    geo, lvl = "admin", "lga"
                else:
                    where, (lat, lng) = "", WA_PERTH
                    geo, lvl = "admin", "none"
        low = status.lower()
        st = ("declined" if "declin" in low else "withdrawn" if "withdrawn" in low
              else "pending" if re.search(r"pending|awaiting|unsigned", low)
              else "amended" if "amend" in low else "no sites" if "no site" in low
              else "consent" if low else "not stated")
        text = " ".join((app, land, purpose))
        trig = ("extraction" if r["ten"] or _WA_MINING.search(text) else
                "infrastructure" if _WA_WORKS.search(text) else "development")
        rec = {
            "name": ("%s -- %s" % (app or "Applicant not named", purpose or "use of land"))[:230],
            "kind": "harm-permit", "posture": "harm" if st in ("consent", "no sites", "amended") else "watch",
            "trigger": trig, "country": "Australia", "region": "Western Australia",
            "actor": app, "status": status or "not stated in the list", "decision": st,
            "date": decided or r["month"], "published": pub, "section": r["part"],
            "land": land[:400], "place": where, "tenements": len(r["ten"]),
            "url": r["url"], "list_title": r["title"], "source": "au_wa_s18",
            "lat": lat, "lng": lng, "geo": geo, "place_level": lvl,
            "desc": ("Applicant: %s. Land: %s. Purpose: %s. Decision: %s%s."
                     % (app or "not named", land[:300] or "not given", purpose or "not given",
                        status or "not stated", (", " + decided) if decided else "")),
            "lang": "en", "impact": 3}
        key = (app.lower(), purpose.lower()[:80], land.lower()[:60], decided, r["part"])
        seen[key] = rec          # a later list repeats an earlier one's row: keep the later
    out = list(seen.values())
    print("  au_wa_s18: %d lists, %d rows, %d decisions; placed by tenement %d, locality %d, "
          "council %d, Perth %d" % (len(pdfs), len(raw), len(out),
                                    sum(r["place_level"] == "tenement" for r in out),
                                    sum(r["place_level"] == "locality" for r in out),
                                    sum(r["place_level"] == "lga" for r in out),
                                    sum(r["place_level"] == "none" for r in out)))
    return out


QLD_CHMP = ("https://spatial-gis.information.qld.gov.au/arcgis/rest/services/Boundaries/"
            "CulturalHeritageBoundaries/MapServer/10")
QLD_PAGE = ("https://www.qld.gov.au/firstnations/environment-land-use-native-title/cultural-heritage/"
            "cultural-heritage-management-plans")
_QLD_GROUP = re.compile(r"((?:[A-Z][\w'&/-]*\s+){0,5}[Pp]eoples?(?:\s*#\s*\d+)?(?:\s+Q[CG]\d+/\d+)?|"
                        r"(?:[A-Z][\w'&-]*\s+){1,6}(?:Aboriginal Corporation|Elders in Council|"
                        r"Elders Council|Land Council|Corporation|Limited|Ltd))")


def _qld_party(t):
    """The groups named as the Aboriginal party, without the private names, addresses and
    phone numbers the field also holds."""
    t = re.sub(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.?\s+[A-Z][\w'-]*(?:\s+[A-Z][\w'-]*){0,3}", " ", t or "")
    t = re.sub(r"\b(?:c/-|c/o|C/-|C/O)\b.*?(?=;|$)", " ", t)
    seen = []
    for m in _QLD_GROUP.findall(t):
        g = re.sub(r"\s+", " ", m).strip(" ,;:-")
        g = re.sub(r"^(?:On|And|For|The|Behalf|Of|Part [AB]:?)\s+", "", g)
        if len(g) > 6 and not re.match(r"(?i)(on|and|of|the|behalf|people)\b", g) and g not in seen:
            seen.append(g)
    return "; ".join(seen[:4])


def au_qld_chmp():
    """Queensland: every cultural heritage management plan approved under the Aboriginal and the
    Torres Strait Islander Cultural Heritage Acts 2003 (CC BY 4.0)."""
    out, offset = [], 0
    while True:
        q = {"where": "1=1", "outFields": "clh_number,project,sponsor,party,approved_date",
             "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.005",
             "geometryPrecision": "4", "f": "json", "resultOffset": str(offset),
             "resultRecordCount": "500"}
        d = json.loads(get(QLD_CHMP + "/query?" + urllib.parse.urlencode(q)))
        feats = d.get("features") or []
        for f in feats:
            a, g = f["attributes"], f.get("geometry") or {}
            pts = [p for ring in g.get("rings", []) for p in ring]
            if not pts:
                continue
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            lat, lng = round((min(ys) + max(ys)) / 2, 4), round((min(xs) + max(xs)) / 2, 4)
            proj = re.sub(r"\s+", " ", a.get("project") or "").strip()
            stage = "proposed" if re.match(r"(?i)proposed", proj) else "approved"
            proj = re.sub(r"(?i)^(?:approved|proposed)\s+chmp\s*[-:]\s*", "", proj)
            ms = a.get("approved_date")
            day = time.strftime("%d %B %Y", time.gmtime(ms / 1000)).lstrip("0") if ms else ""
            sponsor = re.sub(r"\s+", " ", a.get("sponsor") or "").strip()
            party = _qld_party(a.get("party"))
            text = proj + " " + sponsor
            trig = ("extraction" if re.search(r"\bmine|mining|coal|gas\b|lng|bauxite|quarry|"
                                              r"petroleum|mineral|pipeline", text, re.I) else
                    "infrastructure" if re.search(r"road|highway|bridge|rail|busway|airport|runway|"
                                                  r"water|dam\b|power|transmission|port\b|"
                                                  r"Main Roads|Transport", text, re.I) else
                    "development")
            out.append({
                "name": ("%s -- cultural heritage management plan%s" % (proj or "Project not named",
                         ", approved " + day[-4:] if day else " (" + stage + ")"))[:230],
                "kind": "harm-permit", "posture": "harm", "trigger": trig,
                "country": "Australia", "region": "Queensland",
                "actor": sponsor, "party": party, "stage": stage, "ref": a.get("clh_number") or "",
                "status": "approved" if stage == "approved" else "proposed",
                "date": day, "url": QLD_PAGE, "source": "au_qld_chmp",
                "lat": lat, "lng": lng, "geo": "area", "place_level": "plan area",
                "desc": ("Project: %s. Sponsor: %s.%s%s%s"
                         % (proj or "not named", sponsor or "not named",
                            (" Aboriginal or Torres Strait Islander party: %s." % party) if party else "",
                            (" Approved %s." % day) if day else "",
                            (" Reference %s." % a["clh_number"]) if a.get("clh_number") else "")),
                "lang": "en", "impact": 3})
        if not d.get("exceededTransferLimit") or not feats:
            break
        offset += len(feats)
    if len(out) < 300:
        raise RuntimeError("only %d plans" % len(out))
    print("  au_qld_chmp: %d plans, %d with an approval date" % (len(out), sum(bool(r["date"]) for r in out)))
    return out


SA_APPS = ("https://agd.sa.gov.au/aboriginal-affairs-and-reconciliation/aboriginal-heritage/"
           "heritage-applications")
SA_PLACES = "sa_places.json"            # locality -> [name, lat, lng, qid], Wikidata (CC0)
SA_ADELAIDE = (-34.9275, 138.6)          # Adelaide (Wikidata Q5112): the Minister's office


def _html_text(h):
    import html as _h
    t = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>", "\n", h)
    t = _h.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[ \t\xa0]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def au_sa_s23(prev, state):
    """South Australia: applications to the Minister for Aboriginal Affairs for authorisation to
    damage, disturb or interfere with Aboriginal sites, objects and remains (Aboriginal Heritage
    Act 1988, s.23, often with s.21 and s.29). The page keeps only the last twelve months, so each
    application is kept once seen, and its stage is updated while it is still listed."""
    s = get(SA_APPS).decode("utf-8", "replace")
    places = json.load(open(SA_PLACES, encoding="utf-8"))
    cut = s.find("Previous applications")
    starts = [m.start() for m in re.finditer(r'<li class="accordion__item"', s)]
    items = [s[a:b] for a, b in zip(starts, starts[1:] + [len(s)])]
    if len(items) < 3:
        raise RuntimeError("only %d applications on the page" % len(items))
    byname = {r["ref"]: r for r in prev}
    seen = 0
    for it in items:
        pos = s.find(it)
        title = _html_text(re.search(r"<button[^>]*>(.*?)</button>", it, re.S).group(1))
        body = _html_text(it)
        box = re.search(r'<div style="background[^"]*">(.*?)</div>', it, re.S)
        box = box.group(1) if box else it
        fields, cur = {}, None
        for para in re.split(r"(?=<p\b)", box):     # the summary box at the top of the item
            t = re.sub(r"\s+", " ", _html_text(para)).strip()
            m = re.match(r"(Applicant|Project|Application Area|Application Type)\s*:\s*(.*)", t)
            if m:
                cur = m.group(1)
                fields[cur] = m.group(2).strip()
            elif cur and t:
                fields[cur] = (fields[cur] + " " + t).strip()
        def field(lbl):
            return fields.get(lbl, "")
        app, proj, area, typ = field("Applicant"), field("Project"), field("Application Area"), field("Application Type")
        if not (app or proj):
            continue
        seen += 1
        # A private person's name is not shown; companies, councils and agencies are.
        private = bool(re.match(r"(?:Dr|Mr|Mrs|Ms|Miss)\.?\s|[A-Z]\.?\s+[A-Z][a-z]+$", app)) and not re.search(
            r"Pty|Ltd|Limited|Council|Corporation|Inc\b|Department|Authority|Government|SA\b|Trust", app)
        who = "A private landowner" if private else app
        outcome = ""
        m = re.search(r"On \d{1,2} \w+ \d{4},? the (?:Minister|Premier)[^.]*(?:grant|refus|declin|authoris)[^.]*\.", body)
        if m:
            outcome = m.group(0)
        stage = ("granted" if re.search(r"grant|authorised", outcome) and not re.search(r"refus|declin|not grant", outcome)
                 else "refused" if outcome else "open for consultation" if cut < 0 or pos < cut else "consultation closed")
        text = " ".join((area, proj, title, body[:1500]))
        first = re.search(r"has received an application[^.]*\.", body)
        n = (_find_place(area, places) or _find_place(proj + " " + title, places)
             or _find_place(first.group(0) if first else "", places))
        if n:
            pl = places[n]
            lat, lng, where, lvl = pl[1], pl[2], pl[0], "locality"
        else:
            (lat, lng), where, lvl = SA_ADELAIDE, "", "none"
        links = [u for u in re.findall(r'href="([^"]+\.pdf)"', it) if "Discovery-Protocols" not in u]
        ref = re.sub(r"\s+", " ", (app + " | " + proj).lower()).strip()
        old = byname.get(ref, {})
        trig = ("extraction" if re.search(r"\bmine|mining|tailings|quarry|exploration", text, re.I) else
                "infrastructure" if re.search(r"wind farm|battery|energy|nbn|road|wall|airport|stormwater|"
                                              r"wetland|pipeline|rail|power", text, re.I) else "development")
        byname[ref] = {
            "name": ("%s -- %s" % (who, proj or title))[:230],
            "kind": "harm-permit", "posture": "watch" if stage in ("open for consultation", "consultation closed", "refused") else "harm",
            "trigger": trig, "country": "Australia", "region": "South Australia",
            "actor": who, "status": stage, "ref": ref, "sections": typ[:120],
            "first_seen": old.get("first_seen") or time.strftime("%Y-%m-%d"),
            "outcome": outcome, "area": area[:400], "place": where,
            "url": links[0] if links else SA_APPS, "page": SA_APPS, "source": "au_sa_s23",
            "lat": lat, "lng": lng, "geo": "admin", "place_level": lvl,
            "desc": ("Applicant: %s. Project: %s. Area: %s. Sections sought: %s.%s"
                     % (who, proj or title, area[:300] or "not given", typ or "not given",
                        (" " + outcome) if outcome else "")),
            "lang": "en", "impact": 3}
        state[ref] = time.strftime("%Y-%m-%d")
    out = list(byname.values())
    print("  au_sa_s23: %d applications on the page, %d kept in all" % (seen, len(out)))
    return out


# ---------------------------------------------------------------------------
# AUSTRALIA -- Office for the Arts, returns of ancestors from overseas
# ---------------------------------------------------------------------------
AU_ARTS = "au_arts_returns.json"        # read by hand from arts.gov.au (the site refuses
                                        # automated visits), so nothing is fetched here
_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"]


def au_arts_returns():
    """The Office for the Arts' 'International highlights' page: each return of First Nations
    ancestors from a museum, university or private holder abroad. One record per holder."""
    d = json.load(open(AU_ARTS, encoding="utf-8"))
    out = []
    for e in d["returns"]:
        when = ""
        if e.get("date"):
            y, m = e["date"].split("-")
            when = "%s %s" % (_MONTHS[int(m) - 1], y)
        for h in e["holders"]:
            r = {"name": ("%s -- returned First Nations ancestors to Australia%s"
                          % (h["name"], (", " + when) if when else ""))[:230],
                 "kind": "repatriation", "posture": "redress", "trigger": "research",
                 "country": e["country"], "region": h.get("city", ""),
                 "url": d["page"], "source": "au_arts_returns",
                 "lat": h["lat"], "lng": h["lng"],
                 "geo": "exact" if h["level"] == "institution" else "admin",
                 "place_level": h["level"], "actor": h["name"], "date": e.get("date", ""),
                 "when": when, "heading": e["title"], "desc": e["say"], "lang": "en", "impact": 3}
            if "count" in h:
                r["count"] = h["count"]
            if "total" in e:
                r["total"] = e["total"]
            if len(e["holders"]) > 1:
                r["shared"] = len(e["holders"])
            if e.get("release"):
                r["release"] = e["release"]
            out.append(r)
    if len(out) < 55:
        raise RuntimeError("list looks cut short: %d records" % len(out))
    print("  au_arts_returns: %d returns, %d records (read by hand %s)" % (len(d["returns"]), len(out), d["read"]))
    return out


AU_ARTS_DOM = "au_arts_domestic.json"   # read by hand from arts.gov.au, as above


def au_arts_domestic():
    """The Office for the Arts' 'Domestic repatriation' page: what each of the major
    Australian museums it funds did, year by year, about the ancestors it holds. One
    record per museum per financial year where the page speaks of ancestors."""
    d = json.load(open(AU_ARTS_DOM, encoding="utf-8"))
    out = []
    for e in d["entries"]:
        m = d["museums"][e["museum"]]
        y0 = int(e["year"][:4])
        when = "July %d to June %d" % (y0, y0 + 1)
        done = e["returned"]
        r = {"name": ("%s -- %s, %s" % (e["museum"], "returned First Nations ancestors to their communities"
                      if done else "work towards returning First Nations ancestors", e["year"]))[:230],
             "kind": "repatriation" if done else "holding", "posture": "redress" if done else "watch",
             "trigger": "institution", "country": "Australia", "region": m["state"],
             "url": d["page"], "source": "au_arts_domestic", "lat": m["lat"], "lng": m["lng"],
             "geo": "exact", "place_level": "institution", "actor": e["museum"], "held_by": e["museum"],
             "date": "%d-06" % (y0 + 1), "when": when, "heading": e["year"], "returned": done,
             "desc": e["say"], "lang": "en", "impact": 3}
        if "count" in e:
            r["count"] = e["count"]
        out.append(r)
    if len(out) < 16:
        raise RuntimeError("list looks cut short: %d records" % len(out))
    print("  au_arts_domestic: %d records (read by hand %s)" % (len(out), d["read"]))
    return out


# ---------------------------------------------------------------------------
# UNITED STATES -- National NAGPRA Program (National Park Service): Inventories
# and Unclaimed Lists
# ---------------------------------------------------------------------------
NPS_NAGPRA = "https://apps.cr.nps.gov/nagprapublic/home/"   # lower case: "/Home/..." answers 404
US_NPS_PLACES = "us_nps_places.json"    # holder -> [lat, lng, level, Wikidata item, label]; and
                                        # the middle of each state (build_us_nps_places.py)


def _nps_grid(endpoint, first_column, **filters):
    """Every row of one table. The page's own grid asks the same way; -1 is its 'All' choice."""
    form = {"draw": 1, "start": 0, "length": -1, "search[value]": "", "order[0][column]": 0,
            "order[0][dir]": "asc", "columns[0][data]": first_column, "State": "", "Institution": ""}
    form.update(filters)
    last = None
    for i in range(3):
        try:
            rq = urllib.request.Request(NPS_NAGPRA + endpoint, data=urllib.parse.urlencode(form).encode(),
                                        headers=UA)
            with urllib.request.urlopen(rq, timeout=240) as r:
                d = json.loads(r.read())
            if len(d["data"]) != d["recordsTotal"]:
                raise RuntimeError("%d rows of %d" % (len(d["data"]), d["recordsTotal"]))
            return d["data"]
        except Exception as e:
            last = e
            print("  retry", i + 1, endpoint, e)
            time.sleep(10 * (i + 1))
    raise RuntimeError("unreachable: %s (%s)" % (endpoint, last))


def _nps_name(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _nps_state(s):
    return _nps_name(s).title().replace(" Of ", " of ")


def _nps_origin(state, county):
    """The table writes 'ZUnknown' for not known and '-' for no county given."""
    st = "" if state in ("ZUnknown", "-", "") else _nps_state(state)
    co = "" if county in ("ZUnknown", "-", "") else _nps_name(county)
    return st, co


def us_nps_nagpra():
    """National NAGPRA's two tables of remains still held. Inventories: for each museum or
    federal agency, the Native American individuals and funerary objects it has reported and
    that still wait for consultation or public notice, by the state and county they were
    taken from. Unclaimed Lists: remains and objects removed from federal land after 1990
    that no tribe has claimed. One record per holder per table, at the holder."""
    n = lambda v: num(v) or 0
    inv = _nps_grid("getinventories", "State", InventoryType="Both")
    aff = _nps_grid("getinventories", "State", InventoryType="CulturallyAssociated")
    unc = _nps_grid("getunclaimedlists", "Institution")
    if len(inv) < 5000:
        raise RuntimeError("inventories look cut short: %d rows" % len(inv))
    book = json.load(open(US_NPS_PLACES, encoding="utf-8"))
    places, centres = book["places"], book["states"]
    today = time.strftime("%Y-%m-%d")
    unplaced = set()

    def base(holder, state, table, page):
        p = places.get(holder + " | " + state)
        if p:
            lat, lng, level = p[0], p[1], p[2]
        elif state in centres:
            lat, lng, level = centres[state][0], centres[state][1], "state"
            unplaced.add(holder + " | " + state)
        else:
            return None
        return {"kind": "holding", "posture": "watch", "trigger": "law", "country": "United States",
                "region": state, "held_by": holder, "actor": holder, "source": "us_nps_nagpra",
                "url": NPS_NAGPRA + page, "table": table, "lat": lat, "lng": lng,
                "geo": "exact" if level in ("institution", "parent") else "admin",
                "place_level": level, "read": today, "lang": "en"}

    def impact(c):
        return 5 if c >= 1000 else 4 if c >= 100 else 3 if c >= 10 else 2

    out = []
    affiliated = {}
    for r in aff:
        k = (_nps_name(r["Institution"]), _nps_state(r["State"]))
        affiliated[k] = affiliated.get(k, 0) + n(r["MNI"])
    holders = {}
    for r in inv:
        k = (_nps_name(r["Institution"]), _nps_state(r["State"]))
        h = holders.setdefault(k, {})
        o = _nps_origin(r["GeoOrigin"], r["County"])
        h[o] = [h.get(o, [0, 0])[0] + n(r["MNI"]), h.get(o, [0, 0])[1] + n(r["AFO"])]
    for (holder, state), origins in sorted(holders.items()):
        rec = base(holder, state, "inventory", "inventory")
        if not rec:
            continue
        people = sum(v[0] for v in origins.values())
        rec.update({"name": ("%s -- Native American remains reported and not yet offered back" % holder)[:230],
                    "count": people, "objects": sum(v[1] for v in origins.values()),
                    "affiliated": affiliated.get((holder, state), 0),
                    "origins": [[st, co, v[0], v[1]] for (st, co), v in
                                sorted(origins.items(), key=lambda kv: (-kv[1][0], kv[0]))],
                    "impact": impact(people)})
        out.append(rec)
    lists = {}
    for r in unc:
        k = (_nps_name(r["Institution"]), _nps_state(r["State"]))
        lists.setdefault(k, []).append(r)
    for (holder, state), rows in sorted(lists.items()):
        rec = base(holder, state, "unclaimed", "unclaimedlist")
        if not rec:
            continue
        people = sum(n(r["MNI"]) for r in rows)
        rec.update({"name": ("%s -- remains from federal land that no tribe has claimed" % holder)[:230],
                    "count": people,
                    "objects": sum(n(r["AFO"]) + n(r["UFO"]) + n(r["SO"]) + n(r["OCP"]) + n(r["SOAndOCP"]) for r in rows),
                    "origins": [[state, _nps_origin("", r["County"])[1], n(r["MNI"]), n(r["AFO"]), n(r["UFO"]),
                                 n(r["SO"]), n(r["OCP"]), n(r["SOAndOCP"])] for r in rows],
                    "impact": impact(people)})
        out.append(rec)
    print("  us_nps_nagpra: %d inventory rows, %d holders, %d individuals; %d unclaimed rows; %d records"
          % (len(inv), len(holders), sum(r["count"] for r in out if r["table"] == "inventory"), len(unc), len(out)))
    if unplaced:
        print("  us_nps_nagpra: %d holders have no place in %s and sit at the middle of their state"
              % (len(unplaced), US_NPS_PLACES))
    return out


# ---------------------------------------------------------------- Round 11: Japan, site reports

NABUNKEN = "https://sitereports.nabunken.go.jp"
NB_FIND = "/en/search-site/p/%d?all=%%E4%%BA%%BA%%E9%%AA%%A8&sort=id"      # 人骨, oldest entry first
# The database's own fixed words for kind of site and for age, in plain English.
NB_TYPE = {"集落": "settlement", "洞穴": "cave", "貝塚": "shell midden", "宮都": "palace or capital",
           "官衙": "government office", "城館": "castle or fortified house", "交通": "road or crossing",
           "窯": "kiln", "田畑": "fields", "製塩": "salt works", "製鉄": "iron works",
           "その他の生産遺跡": "other workplace", "墓": "graves", "古墳": "burial mound",
           "横穴": "tunnel tomb", "祭祀": "ritual site", "境界": "boundary", "社寺": "shrine or temple",
           "散布地": "scatter of finds", "その他": "other"}
NB_AGE = {"旧石器": "Palaeolithic", "縄文": "Jomon", "弥生": "Yayoi", "古墳": "Kofun", "飛鳥白鳳": "Asuka",
          "奈良": "Nara", "平安": "Heian", "鎌倉": "Kamakura", "南北朝": "Nanboku-cho", "室町": "Muromachi",
          "戦国": "Sengoku", "安土桃山": "Azuchi-Momoyama", "江戸": "Edo", "明治": "Meiji", "大正": "Taisho",
          "昭和": "Showa", "続縄文": "Epi-Jomon", "擦文": "Satsumon", "オホーツク": "Okhotsk", "アイヌ": "Ainu",
          "グスク": "Gusuku", "古代(細分不明)": "ancient", "中世(細分不明)": "medieval",
          "近世(細分不明)": "early modern", "近代(細分不明)": "modern", "不明": "age not known"}


def _nb_place(addr, places):
    """Address -> (code, level). Prefecture first, then the town, city or ward named after it."""
    pref = next((c for c, v in places.items() if c.endswith("000") and addr.startswith(v[0])), None)
    if not pref:
        return None, "none"
    rest = addr[len(places[pref][0]):]
    best = None
    for c, v in places.items():
        if c[:2] != pref[:2] or c == pref or (v[0].endswith("区") and c[:3] != "131"):
            continue                                  # wards come second, except Tokyo's 23
        i = rest.find(v[0])
        if 0 <= i <= 6 and (best is None or (i, -len(v[0])) < best[0]):   # a district name (郡) may come first
            best = ((i, -len(v[0])), c)
    if not best:
        return pref, "prefecture"
    city = best[1]
    after = rest[best[0][0] + len(places[city][0]):]
    for c, v in places.items():                      # a ward of that city, if the address names one
        if v[0].endswith("区") and c[:3] == city[:3] and 0 < int(c) - int(city) < 30 and after.startswith(v[0]):
            return c, "ward"
    return city, "municipality"


def _nb_day(p):
    """19920501-19920531 -> 1992-05-01 to 1992-05-31. Anything odd is given as written."""
    def one(x):
        if not re.fullmatch(r"(1[5-9]|20)\d{6}", x):
            return None
        return "-".join(q for q in (x[:4], x[4:6], x[6:]) if q != "00")
    a = [one(x) for x in p.split("-")]
    return " to ".join(dict.fromkeys(a)) if a and all(a) else p


def nb_items(html, places):
    out = []
    for blk in html.split('<div class="document_list_item">')[1:]:
        m = re.search(r'class="list_title"><a href="/en/search-site/p/\d+/item/(\d+)[^"]*">([\s\S]*?)</a>', blk)
        if not m:
            continue
        rid, title = m.group(1), _html_text(m.group(2))
        f = re.findall(r'<div class="fields"[^>]*>([\s\S]*?)</div>', blk)
        addr = _html_text(f[0]) if f else ""
        pub = _html_text(f[1]).rsplit(" - ", 1)[0].strip() if len(f) > 1 and "Research Period" not in f[1] else ""
        per = _html_text((re.search(r"Research Period</span>\s*:\s*([^<]*)", blk) or [0, ""])[1])
        sets, cur = [], {}
        for k, v in re.findall(r"<tr>\s*<td>(Site Type|Main Age|Main Features|Main Foundings|Remark)</td>\s*"
                               r"<td>([\s\S]*?)</td>\s*</tr>", blk):
            vals = [x for x in (_html_text(d) for d in re.split(r"</div>", v)) if x]
            if k == "Site Type":
                cur = {}
                sets.append(cur)
            cur[k] = vals
        code, level = _nb_place(addr, places)
        if not code or not title:
            continue
        pl = places[code]
        pref = places[code[:2] + "000"]
        types = list(dict.fromkeys(t for s in sets for t in s.get("Site Type", [])))
        ages = list(dict.fromkeys(t for s in sets for t in s.get("Main Age", [])))
        lines = []
        for s in sets:
            bits = [lab + " " + "、".join(s[k]) for k, lab in (("Site Type", "種別"), ("Main Age", "時代"),
                    ("Main Features", "遺構"), ("Main Foundings", "遺物"), ("Remark", "特記")) if s.get(k)]
            if bits:
                lines.append(" / ".join(bits))
        where = (pref[1] or pref[0]) if level == "prefecture" else "%s, %s" % (pl[1] or pl[0], pref[1] or pref[0])
        r = {"name": ("%s -- dig summary that mentions human bone (%s)" % (title[:120], where))[:230],
             "name_local": title, "kind": "excavation", "posture": "harm", "trigger": "unknown",
             "country": "Japan", "region": pref[1] or pref[0], "url": "%s/en/%s" % (NABUNKEN, rid),
             "source": "jp_nabunken", "lat": pl[2], "lng": pl[3], "geo": "admin", "place_level": level,
             "place": pl[1] or pl[0], "actor": pub, "report": rid,     # the street address is not carried over
             "site_types": [NB_TYPE.get(t, t) for t in types], "ages": [NB_AGE.get(t, t) for t in ages],
             "in_summary": any("人骨" in x for x in [title] + lines),
             "desc": " ‖ ".join(lines)[:900], "lang": "ja", "impact": 2}
        if per:
            r["dug"] = _nb_day(per)
        out.append(r)
    return out


def jp_nabunken(prev, state):
    """Reads the next few result pages each run. state['page'] = next page to read;
    state[report|site] = 1 for every summary already kept."""
    places = json.load(open("jp_places.json", encoding="utf-8"))
    limit = int(os.environ.get("NB_MAX_PAGES", "40"))
    wait = float(os.environ.get("NB_WAIT", "60"))
    budget = float(os.environ.get("NB_MINUTES", "45")) * 60      # never hold the daily job longer
    page, out, read, t0, refused = int(state.get("page", 1)), list(prev), 0, time.time(), 0
    # Once the whole list has been read, only its two ends are read each day: new entries
    # go to one end or the other (the order of sort=id has not been confirmed).
    ends = [1, page] if state.get("done") else None
    while read < limit and time.time() - t0 < budget:
        if ends is not None:
            if not ends:
                break
            page = ends[0]
        try:
            with urllib.request.urlopen(urllib.request.Request(NABUNKEN + NB_FIND % page, headers=UA),
                                        timeout=90) as resp:
                html = resp.read().decode("utf-8", "replace")
        except Exception as e:                # 429: "access is concentrated, try again later"
            refused += 1
            print("  jp_nabunken: page %d refused (%s)" % (page, str(e)[:50]), flush=True)
            time.sleep(wait * 2)
            continue
        m = re.search(r"([\d,]+)\s*Item", _html_text(html))
        if m:
            state["total"] = int(m.group(1).replace(",", ""))
        items = nb_items(html, places)
        new = 0
        for r in items:
            key = r["report"] + "|" + r["name_local"]
            if key not in state:
                state[key] = 1
                out.append(r)
                new += 1
        read += 1
        print("  jp_nabunken: page %d, %d summaries, %d new" % (page, len(items), new), flush=True)
        if ends is not None:
            ends.pop(0)
            time.sleep(wait)
            continue
        last = 'href="/en/search-site/p/%d?' % (page + 1) not in html
        if not items or last:                 # the end of the list
            state["done"] = 1
            break
        page += 1
        state["page"] = page
        time.sleep(wait)
    page = int(state.get("page", page))
    print("  jp_nabunken: %d kept of %s the search lists; next page %d; %d pages read, %d refusals, %d min"
          % (len(out), state.get("total", "?"), page, read, refused, (time.time() - t0) / 60))
    return out


# ---------------------------------------------------------------------------
# TURKEY -- regional conservation councils (Kültür Varlıklarını Koruma Bölge Kurulları):
# meeting agendas
# ---------------------------------------------------------------------------
TRK = "https://korumakurullari.ktb.gov.tr"
TR_PLACES = "tr_places.json"


def trlow(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower().replace("i̇", "i")


def tr_key(s):
    """Fold Turkish letters and drop everything but a-z: 'KDZ. EREĞLİ' -> 'kdzeregli'."""
    import unicodedata
    s = trlow(s)
    for a, b in (("ı", "i"), ("ğ", "g"), ("ü", "u"), ("ş", "s"), ("ö", "o"), ("ç", "c"), ("â", "a"), ("î", "i"), ("û", "u")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode())


# A burial word that is part of a street, quarter or hill name is not a burial place.
_TR_ADDR = re.compile(r"(?:mezarl[ıi][kğ]\w*|türbe\w*|şehitli[kğ]\w*|kümbet\w*|mezar\w*|tümülüs\w*|hazire\w*|yatır\w*)\s*"
                      r"(?:sok|sk\b|cad|cd\b|mah|mh\b|mevki|köy|yolu\b|bulvar|meydan|durağı|parkı)\w*"
                      r"|mezarl[ıi]k(?:tepe|altı|üstü|yanı|arkası|başı|önü|içi|dere|bayır|kaya|sırt)\w*"
                      r"|(?:kümbet|türbe|mezar|şehitlik|lahit)(?:li|köy|tepe|dere|ören|yaka|alan|üstü|altı)\w*")
# Words for a burial place or the dead: grave, cemetery, tomb, tomb tower, martyrs' cemetery,
# mosque graveyard, necropolis, tumulus, sarcophagus, skeleton, kurgan, cenotaph, mausoleum,
# ossuary, saint's tomb, human bone, dolmen, opening a grave, body, funeral.
_TR_BURIAL = re.compile(r"mezar|\bkabir|\bkabr[iı]|kabristan|hazire|şehitli[kğ]|türbe|k[üu][mn]bet|nekropol|tümülüs|\blahit|\blahd[iı]"
                        r"|iskelet|\bkurgan|sanduka|mozole|ostotek|khamosor|\byatır(?:ı|ın|lar\w*)?\b|insan kemi|\bdolmen"
                        r"|fethi ?kabir|feth-i kabir|\bnaaş|cenaze")
_TR_ANCIENT = re.compile(r"nekropol|tümülüs|\blahit|\blahd[iı]|iskelet|\bkurgan|ostotek|khamosor|insan kemi|\bdolmen"
                         r"|kaya (?:oyma )?(?:oda )?mezar|oda mezar|anıt ?mezar|höyük")
_TR_LOOT = re.compile(r"kaçak\s*kaz|izinsiz\s*kaz|kaçak\s*hafr|izinsiz\s*hafr|\bdefine|tahrip edil|tahribat|kaçak\s*sondaj"
                      r"|yasa ?dışı\s*kaz|izinsiz (?:uygulama|müdahale|inşa)")
_TR_STONE = re.compile(r"mezar ?taş\w*|şahide\w*")
_TR_MOVE = re.compile(r"(?:mezar|kabir|kabr|cenaze|naaş|şehit|hazire|lahit|sanduka|iskelet|kemik)\w*\s+(?:[\w'’.-]+\s+){0,4}?"
                      r"(?:taşınma(?!z)|taşıma|nakl[ei]|nakil|kaldırıl)|fethi ?kabir|feth-i kabir|mezar aç")
_TR_NOT_MOVE = re.compile(r"ağaç|k?orunma alan|koruma alan|tescil")
_TR_FOUND = re.compile(r"ortaya çık|açığa çık|rastlan")
_TR_DIG = re.compile(r"kurtarma kaz|sondaj kaz|arkeolojik kaz|araştırma kaz|temizlik kaz|bilimsel kaz|kazı (?:izn|çalışma|taleb|istem|ve )"
                     r"|kazısı(?:nın)? (?:yapıl|değerlendir|taleb|istem|sonuç)|kazı sonuç")
# An item that only registers a site, redraws its boundary or updates its file is register
# upkeep, and stays off the map (SOURCES.md, section 3a).
_TR_REGACT = re.compile(r"tescil(?!li)|sayısallaştır|koordinatlandır|sınır\w* (?:belirlen|güncellen|yeniden|tespit|düzelt|revize|değiş)"
                        r"|k?orunma alan\w* (?:\w+ )?(?:belirlen|tespit|sınır|güncellen)|koruma grub|fiş\w* |envanter|tespit"
                        r"|sit (?:statüsü|derecesi|sınır)|derece\w* (?:belirlen|değiş|yeniden)|geçiş dönemi|koruma amaçlı imar plan"
                        r"|kadastro güncelle|olarak revize|kapsamında değerlendir")
_TR_WORKS = re.compile(r"yık[ıt]|hafriyat|inşa|yapım|yapıl(?:ması|an|acak|mak)|proje|restor|onarım|rölöve|restitüsyon|düzenleme"
                       r"|\bhat\b|hatt[ıi]|\byol|baraj|maden|oca[kğ]|santral|boru|kanal|ifraz|tevhi[dt]|satış|kira|tahsis|temizli|bakım"
                       r"|ruhsat|yapılanma|uygulama|kesim|\bdefin\b|gömü|dikim|sulama|\bges\b|\bres\b|istasyon|duvar"
                       r"|aydınlatma|tabela|zarar|yangın|çök|yıkıl|sondaj|jeoradar|jeofizik|toplulaştırma|çit\b|montaj"
                       r"|imar|direk|\benh\b|elektrik|trafo|tesis\b|tesisi|drenaj|peyzaj|kamulaştır|ağaç")
_TR_ACTION = re.compile(r"kaçak|izinsiz|tahrip edil|tahribat|\bdefine|" + _TR_WORKS.pattern)
_TR_DEV = re.compile(r"\byol|otoyol|\bhat\b|hatt[ıi]|baraj|maden|oca[kğ]|santral|boru|kanal|\bges\b|\bres\b|istasyon|imar|inşa|yapılanma"
                     r"|sulama|regülatör|toplulaştırma|kentsel dönüşüm|konut|otopark")
_TR_PARCEL = re.compile(r"(?:\b\d[\d/,.\-–\s]*(?:ve\s+\d[\d/,.\-–\s]*)?(?:no(?:'|’)?lu|numaralı|sayılı|nolu)?\s*)?"
                        r"\b(ada|parsel|pafta)(lar\w*|ler\w*|de|da|deki|daki|in|ın|i|ı|e|a)?\b"
                        r"(?:\s*(?:no|numarası|sayılı)?\s*[:.]?\s*\d[\d/,.\-–]*(?:\s*(?:,|ve)\s*\d[\d/,.\-–]*)*)?", re.I)
_TR_DATE = re.compile(r"(?<!\d)(\d{1,2})\s*[./]\s*(\d{1,2})\s*[./]\s*((?:19|20)\d\d)(?!\d)")


def tr_clean(konu):
    """The subject as written, without map sheet, block and parcel numbers."""
    t = _TR_PARCEL.sub(lambda m: m.group(1) + (m.group(2) or ""), konu)
    t = re.sub(r"\b(?:ada|parsel|pafta)\w*(?:\s*(?:,|/|:|ve|nolu)?\s*(?:ada|parsel|pafta)\w*)+",
               lambda m: m.group(0).split()[-1].lstrip(",/:"), t, flags=re.I)
    # "Yeni mezar projesi (name)": a new grave for a named person. The name is not kept.
    t = re.sub(r"(yeni\s+(?:mezar|kabir)\w*(?:\s+(?:projesi|yapımı|uygulaması|talebi))?)\s*\([^)]*\)", r"\1", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" ,;-")


def tr_classify(konu):
    """-> None (names no burial place), 'register' (only registers a site), or
    (kind, posture, what, trigger), by the item's own wording."""
    low = trlow(konu)
    bare = _TR_ADDR.sub(" ", low)
    if not _TR_BURIAL.search(bare):
        return None
    moved = _TR_MOVE.search(_TR_STONE.sub(" ", low))
    if moved and _TR_NOT_MOVE.search(moved.group(0)):
        moved = None
    dug = _TR_DIG.search(low)
    if _TR_REGACT.search(low) and not (_TR_ACTION.search(low) or moved or dug or _TR_FOUND.search(low)):
        return "register"
    dev = "development" if _TR_DEV.search(low) else "unknown"
    if _TR_LOOT.search(low):
        return "looting", "unlawful", "illegal digging or damage at a burial place", "looting"
    if moved:
        return "exhumation", "harm", "moving graves or the dead", dev
    if _TR_FOUND.search(low):
        return "discovery", "watch", "a grave or remains that came to light", dev
    if dug:
        return "excavation", "harm", "a dig at a burial place", "research" if dev == "unknown" else dev
    if not _TR_WORKS.search(low):
        return "review", "watch", "a matter that names a burial place", dev
    if _TR_ANCIENT.search(bare):
        return "review", "watch", "building or other work at an ancient burial ground", dev
    return "burial-works", "watch", "work at a cemetery or tomb", dev


def tr_places():
    pl = json.load(open(TR_PLACES, encoding="utf-8"))
    pl["_key"] = {tr_key(p): p for p in pl["prov"]}
    pl["dist"] = {p: [(n, tr_key(n), a, b) for n, a, b in d] for p, d in pl["dist"].items()}
    return pl


def tr_place(il, ilce, places, fallback):
    """-> (lat, lng, label, level): the district centre, else the provincial capital.
    fallback: provinces to try when the row names none."""
    ki, kd = tr_key(il), tr_key(ilce)
    prov = places["_key"].get(ki)
    if not prov and len(ki) >= 4:
        for k, p in places["_key"].items():       # 'KARAB ÜK', 'Mersin ili'
            if ki.startswith(k) or (k.startswith(ki) and len(ki) >= 5):
                prov = p
                break
    for p in ([prov] if prov else list(fallback)):
        best = None
        for name, key, lat, lng in places["dist"].get(p, []):
            if kd.startswith(key) and (best is None or len(key) > len(best[1])):
                best = (name, key, lat, lng)
        if best:
            return best[2], best[3], "%s, %s" % (best[0], p), "district"
        if prov and (kd.startswith("merkez") or kd.startswith(tr_key(p))):
            c = places["prov"][p]                 # the central district: the provincial capital
            return c[1], c[2], "%s (centre), %s" % (c[0], p) if c[0] != p else "%s (centre)" % p, "district"
    if prov:
        c = places["prov"][prov]
        return c[1], c[2], prov, "province"
    return None


def _tr_cell(x):
    return re.sub(r"\s+", " ", str(x if x is not None else "")).strip()


def _tr_header(row):
    """Column numbers of province, district and subject, if this is the header row."""
    low = [trlow(c).replace(" ", "") for c in row]
    il = [i for i, c in enumerate(low) if c in ("ili", "il")]
    ilce = [i for i, c in enumerate(low) if c in ("ilçesi", "ilçe", "ilcesi")]
    konu = [i for i, c in enumerate(low) if c.startswith("konu")]
    if ilce and konu:
        return (il[0] if il else None, ilce[0], konu[0], len(row))
    return None


def tr_rows(data):
    """One agenda file (PDF, .xlsx or .xls) -> ([{il, ilce, konu, page, no}], heading text).
    Raises if the file has no readable table (a scan)."""
    import io
    tabs, head = [], ""
    if data[:2] == b"PK":
        import openpyxl
        for ws in openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets:
            rows = [list(r) for r in ws.iter_rows(values_only=True)]
            head += " ".join(_tr_cell(c) for r in rows[:6] for c in r if c) + " "
            w = max((len(r) for r in rows), default=0)
            tabs.append((1, [r + [None] * (w - len(r)) for r in rows]))
    elif data[:4] == b"\xd0\xcf\x11\xe0":
        import xlrd
        for ws in xlrd.open_workbook(file_contents=data).sheets():
            rows = [ws.row_values(i) for i in range(ws.nrows)]
            head += " ".join(_tr_cell(c) for r in rows[:6] for c in r if c) + " "
            tabs.append((1, rows))
    else:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, pg in enumerate(pdf.pages):
                if i == 0:
                    head = (pg.extract_text() or "")[:1500]
                tabs.append((i + 1, [r for t in pg.extract_tables() for r in t]))
    out, cols = [], None
    for page, rows in tabs:
        for row in rows:
            row = [_tr_cell(c) for c in row]
            h = _tr_header(row)
            if h:
                cols = h
                continue
            if not cols or len(row) != cols[3]:
                continue
            il, ilce, konu, _ = cols
            if len(row[konu]) < 4:
                continue
            out.append({"il": row[il] if il is not None else "", "ilce": row[ilce], "konu": row[konu],
                        "page": page, "no": row[0]})
    return out, head[:1500]


def _tr_date(*texts):
    for t in texts:
        for m in _TR_DATE.finditer(t or ""):
            if 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31 and 2000 <= int(m.group(3)) <= time.gmtime().tm_year:
                return "%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1)))
    for t in texts:
        for m in re.finditer(r"(?<!\d)(20[012]\d)(?!\d)", t or ""):
            if int(m.group(1)) <= time.gmtime().tm_year:
                return m.group(1)
    return ""


def tr_items(rows, head, path, council, trail, places):
    """The rows of one agenda that name a burial place, as map records. -> (records, register_only)"""
    short = re.sub(r"\s+", " ", council.split(" Kültür")[0]).strip()
    when = _tr_date(head, trail)
    seen = {}
    for r in rows:                              # provinces this agenda names, most frequent first
        p = places["_key"].get(tr_key(r["il"]))
        if p:
            seen[p] = seen.get(p, 0) + 1
    home = places["_key"].get(tr_key(short.split(" ")[0]))
    fallback = sorted(seen, key=lambda p: -seen[p]) or ([home] if home else [])
    out, reg = [], 0
    for r in rows:
        c = tr_classify(r["konu"])
        if c is None:
            continue
        if c == "register":
            reg += 1
            continue
        kind, posture, what, trig = c
        pl = tr_place(r["il"], r["ilce"], places, fallback)
        if not pl and home:
            cap = places["prov"][home]
            pl = (cap[1], cap[2], "", "council")
        if not pl:
            continue
        lat, lng, where, level = pl
        no = r["no"] if re.fullmatch(r"\d{1,3}", r["no"] or "") else ""
        name = "%s%s -- Turkey, %s conservation council, agenda%s%s" % (
            what[0].upper() + what[1:], (", " + where) if where else "", short,
            (" of " + when) if when else "", (", item " + no) if no else "")
        rec = {"name": name[:230], "kind": kind, "posture": posture, "trigger": trig, "country": "Turkey",
               "region": where.split(", ")[-1] if where else "", "place": where,
               "url": TRK + path + ("#page=%d" % r["page"] if r["page"] > 1 else ""),
               "source": "tr_koruma_kurullari", "lat": round(lat, 4), "lng": round(lng, 4), "geo": "admin",
               "place_level": level, "actor": short + " Kültür Varlıklarını Koruma Bölge Kurulu",
               "date": when, "desc": tr_clean(r["konu"])[:600], "lang": "tr",
               "impact": 3 if kind in ("looting", "exhumation") else 2}
        if no:
            rec["item"] = int(no)
        out.append(rec)
    return out, reg


_TR_LINK = re.compile(r"""href=["']([^"']+)["'][^>]*>(.*?)</a>""", re.S)


def _tr_get(path, tries=5):
    """One page or file from the councils' site. A local folder can stand in (TR_CACHE, for the backfill)."""
    import hashlib
    cache = os.environ.get("TR_CACHE")
    if cache:
        p = os.path.join(cache, hashlib.md5(path.encode()).hexdigest())
        if os.path.exists(p):
            return open(p, "rb").read()
        if os.environ.get("TR_CACHE_ONLY"):
            raise RuntimeError("not in the cache")
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(TRK + urllib.parse.quote(path, safe="/?,=&%:"),
                                                               headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:                    # the site resets about one connection in ten
            last = e
            time.sleep(4 * (i + 1))
    raise RuntimeError("unreachable: %s (%s)" % (path[:70], str(last)[:60]))


def _tr_links(page):
    import html as _h
    out = []
    for h, x in _TR_LINK.findall(page.decode("utf-8", "replace")):
        h = _h.unescape(h)
        if h.startswith(TRK):
            h = h[len(TRK):]
        out.append((h, re.sub(r"\s+", " ", _h.unescape(re.sub("<.*?>", "", x))).strip()))
    return out


def tr_agenda_files(years=None):
    """Every agenda file the councils' site links: {file path: (council, link texts down to the file)}.
    /site-agaci lists each council's agenda pages; those link month or meeting pages; those link
    the files under /Eklenti/. years: read only pages for these years (None: all)."""
    from concurrent.futures import ThreadPoolExecutor
    tree = _tr_get("/site-agaci").decode("utf-8", "replace")
    nav = set(re.findall(r"href='(/TR-\d+)/", tree))
    import html as _h

    def wanted(text):
        ys = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", text)
        return not years or not ys or any(int(y) in years for y in ys)
    level, council = [], ""
    for h, x in re.findall(r"href='(/TR-\d+/[^']*)'[^>]*>(.*?)</a>", tree, flags=re.S):
        x = re.sub(r"\s+", " ", _h.unescape(re.sub("<.*?>", "", x))).strip()
        if "koruma-bolge-kurulu-mudurlugu" in h and "Bölge Kurulu Müdürlüğü" in x and not re.search(r"hakk|yönerge|esas", trlow(x)):
            council = x.split(" Müdürlüğü")[0]
        elif re.search(r"g[üu]ndem", x, re.I) and council and wanted(x):
            level.append((h, council, x))
    if len(level) < 30:
        raise RuntimeError("only %d agenda pages in the site tree" % len(level))
    files, seen, failed = {}, set(), 0

    def one(job):
        try:
            return job, _tr_get(job[0])
        except Exception:
            return job, None
    for _ in range(4):
        nxt = []
        with ThreadPoolExecutor(4) as ex:
            for (h, c, trail), page in ex.map(one, level):
                if page is None:
                    failed += 1
                    continue
                if page[:4] in (b"%PDF", b"PK\x03\x04", b"\xd0\xcf\x11\xe0"):
                    files.setdefault(h, (c, trail))      # some councils serve the agenda itself at a page address
                    continue
                for l, x in _tr_links(page):
                    if "/Eklenti/" in l:
                        files.setdefault(l, (c, trail + " | " + x))
                    m = re.match(r"(/TR-\d+)/", l)
                    if m and m.group(1) not in nav and l not in seen and wanted(x):
                        seen.add(l)
                        nxt.append((l, c, trail + " | " + x))
        level = nxt
        if not level:
            break
    print("  tr_koruma_kurullari: %d agenda files listed; %d page(s) could not be read" % (len(files), failed), flush=True)
    return files


def tr_koruma_kurullari(prev, state):
    """Reads only the agenda files not read before. state[file] = records kept
    (-1: a scan or a layout with no readable table)."""
    from concurrent.futures import ThreadPoolExecutor
    places = tr_places()
    now = time.gmtime()
    years = None if os.environ.get("TR_ALL") else {now.tm_year} | ({now.tm_year - 1} if now.tm_mon <= 2 else set())
    files = tr_agenda_files(years)
    todo = sorted((f for f in files if f not in state),
                  key=lambda f: -int((re.search(r"/(?:Eklenti/|TR-)(\d+)", f) or [0, 0])[1]))     # newest first
    limit = int(os.environ.get("TR_MAX_NEW", "150"))
    budget = float(os.environ.get("TR_MINUTES", "30")) * 60
    print("  tr_koruma_kurullari: %d not read yet, reading up to %d" % (len(todo), limit), flush=True)
    out, reg, scans, rows_read, t0 = list(prev), 0, 0, 0, time.time()

    def read(f):
        if time.time() - t0 > budget:
            return f, None, "out of time"
        try:
            return f, _tr_get(f), ""
        except Exception as e:
            return f, None, str(e)[:80]
    with ThreadPoolExecutor(8) as ex:
        for f, data, err in ex.map(read, todo[:limit]):
            if data is None:
                if err != "out of time":
                    print("  tr_koruma_kurullari: could not read", f[:70], err, flush=True)
                continue
            try:
                rows, head = tr_rows(data)
            except Exception:
                rows, head = [], ""
            if not rows:
                state[f] = -1
                scans += 1
                continue
            council, trail = files[f]
            got, r = tr_items(rows, head, f, council, trail, places)
            state[f] = len(got)
            out += got
            reg += r
            rows_read += len(rows)
    print("  tr_koruma_kurullari: %d agenda rows read; %d kept in all; left out %d item(s) that only register "
          "a site or redraw its boundary; %d file(s) were scans with no readable table"
          % (rows_read, len(out), reg, scans), flush=True)
    return out

# ---------------------------------------------------------------------------
# CZECH REPUBLIC -- Ministry of Defence, decisions on requests to set up, move,
# change or remove a war grave (annual reports on the care of war graves)
# ---------------------------------------------------------------------------
CZ_MO = "cz_mo_decisions.json"          # written by build_cz_mo_decisions.py from the report PDFs
_CZ_ASKED = {"new": "A new war grave or memorial", "move": "Moving a war grave or memorial",
             "change": "Changing a war grave or memorial",
             "move-change": "Moving and changing a war grave or memorial",
             "removal": "Removing a war grave or memorial",
             "returned": "A request about a war grave", "other": "A ruling about a war grave or memorial"}


def cz_mo_decisions():
    """One record per decision the ministry describes in its annual report. Czech law calls
    a memorial plaque a 'war grave' too; the record says which the report says it is."""
    d = json.load(open(CZ_MO, encoding="utf-8"))
    out = []
    for e in d["decisions"]:
        kind = e["kind"]
        name = "%s%s -- %s, Czech defence ministry %s" % (
            _CZ_ASKED[e["asked"]], (": " + e["decided"]) if e["decided"] else "", e["place"], e["year"])
        r = {"name": name[:230], "kind": kind,
             "posture": ("harm" if kind == "exhumation" and e["decided"].startswith("approved")
                         else "redress" if kind == "reinterment" else "watch"),
             "trigger": "development" if e["building"] else "unknown",
             "country": "Czech Republic", "region": e["town"],
             "url": d["reports"][e["year"]] + "#page=%d" % e["page"], "source": "cz_mo_decisions",
             "lat": e["lat"], "lng": e["lng"], "geo": "coarsened", "place_level": e["level"],
             "actor": "Ministerstvo obrany České republiky", "date": e["year"],
             "asked": e["asked"], "heading": e["place"], "page": e["page"],
             "desc": e["text"], "lang": "cs", "impact": 3 if kind == "exhumation" else 2}
        if e["decided"]:
            r["status"] = e["decided"]
        if e["remains"]:
            r["remains"] = True
        if e["numbers"]:
            r["numbers"] = ", ".join(e["numbers"])
        out.append(r)
    if len(out) < 160:    # four reports gave 167
        raise RuntimeError("list looks cut short: %d records" % len(out))
    print("  cz_mo_decisions: %d decisions from %d reports (built %s)" % (len(out), len(d["reports"]), d["read"]))
    return out


SOURCES = {"cz_war_graves": cz_war_graves, "berlin_war_graves": berlin_war_graves,
           "fr_tombes_1870": fr_tombes_1870, "cl_cmn_actas": cl_cmn_actas,
           "mx_inah_salvamentos": mx_inah_salvamentos, "za_sahra_notices": za_sahra_notices,
           "il_hadashot": il_hadashot, "nz_tepapa_repatriations": nz_tepapa_repatriations,
           "jp_ainu_remains": jp_ainu_remains, "au_wa_s18": au_wa_s18, "au_qld_chmp": au_qld_chmp,
           "au_sa_s23": au_sa_s23, "au_arts_returns": au_arts_returns, "au_arts_domestic": au_arts_domestic,
           "us_nps_nagpra": us_nps_nagpra,
           "jp_nabunken": jp_nabunken, "tr_koruma_kurullari": tr_koruma_kurullari,
           "cz_mo_decisions": cz_mo_decisions}
INCREMENTAL = {"cl_cmn_actas", "il_hadashot", "au_sa_s23", "jp_nabunken", "tr_koruma_kurullari"}   # these add to what they found before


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
