#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wire_remains.py  --  builds wire.json for the Unearthings Wire.

RUN ENVIRONMENT: GitHub Actions (scheduled), NOT the build sandbox.
OUTPUT: wire.json -- a TOP-LEVEL JSON ARRAY of
        {name, title, link, date, sig, topic, lang, [snippet], [iso], [region]}
The map checks Array.isArray(...), so the output MUST be an array, not an object.

Sibling of wire_harvest.py in the projects repo. Same two transports, both already
proven in production there:
    * Google News RSS   news.google.com/rss/search?q=...
    * GDELT DOC 2.0     api.gdeltproject.org/api/v2/doc/doc
What changes is the subject. This wire carries ONE topic: the disturbance,
excavation, repatriation and reburial of human remains. Everything else is noise
and gets blocked, however newsworthy.

Dependency: feedparser (pip install feedparser). Falls back to a small built-in
RSS reader if feedparser is unavailable, so a missing dependency degrades instead
of failing the run.

-----------------------------------------------------------------------------
WHY THIS WIRE IS NARROW ON PURPOSE
-----------------------------------------------------------------------------
"Archaeology" as a news topic is mostly discovery-porn: a mosaic, a shipwreck, a
Roman villa. None of that belongs here. The ALLOW vocabulary requires a human-
remains or burial term, and the BLOCK list strips the two failure modes that
otherwise dominate:

  1. Discovery spectacle -- "stunning find", "archaeologists amazed", treasure.
  2. Crime reporting -- murder victims, body found, homicide. Real news, wrong
     map, and it would flood a topic wire about burial grounds with police blotter.

Items are geo-tagged to a country and, where the text names one, a subnational
region, so the map can key the wire to whatever the reader has selected.
"""

import json, os, re, sys, time, datetime, calendar, html, unicodedata
import urllib.request, urllib.parse

try:
    import feedparser
    _HAVE_FP = True
except Exception:
    feedparser = None
    _HAVE_FP = False

CONTACT = os.environ.get("CONTACT", "https://welcometoyourgalaxy.github.io/remains/")
UA = {"User-Agent": "remains-map-wire/1.0 (+%s)" % CONTACT}
WIRE_OUT = "wire.json"
MAX_AGE_DAYS = int(os.environ.get("WIRE_MAX_AGE_DAYS", "90"))
BUDGET_MIN = int(os.environ.get("WIRE_BUDGET_MIN", "80"))
PER_QUERY = int(os.environ.get("WIRE_PER_QUERY", "100"))
MAX_ITEMS = int(os.environ.get("WIRE_MAX_ITEMS", "4000"))

_NET = {"gnews_ok": 0, "gnews_empty": 0, "gdelt_ok": 0, "gdelt_fail": 0,
        "feed_ok": 0, "feed_empty": 0}
_FLAGS = []


def _flag(m):
    _FLAGS.append(m)
    print("  [flag] " + m)


# ---------------------------------------------------------------------------
# TOPIC VOCABULARY
# ---------------------------------------------------------------------------
# _fold() makes spelling differences match. It strips accents from Latin, Greek
# and Cyrillic letters (so "exhumación" matches "exhumacion"), and the vowel marks
# of Arabic and Hebrew, but it leaves every other script whole. The old version
# stripped all combining marks and the ALLOW list held only romanised forms
# ("ostanki", "rufat bashariya"), so no headline written in Cyrillic, Arabic,
# Hebrew, Japanese or Korean script could ever match: those locales fetched 100
# stories a run and kept none. Round 9 fixed both.
_FOLD_MAP = str.maketrans({
    "ı": "i", "ł": "l", "ø": "o", "æ": "ae", "đ": "d", "ß": "ss",
    "\u00ad": None,                      # soft hyphen (Norwegian press uses it)
    "\u200c": " ", "\u200d": None,       # Persian zero-width non-joiner -> space
    "\u0640": None,                      # Arabic tatweel
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه",
    "ک": "ك", "ی": "ي", "ۀ": "ه",          # Persian/Urdu letters -> one form
})


def _strip_mark(base, mark):
    o = ord(mark)
    return (base < 0x0530                       # Latin, Greek, Cyrillic, Armenian
            or 0x0591 <= o <= 0x05C7            # Hebrew points
            or 0x064B <= o <= 0x065F or o == 0x0670)   # Arabic harakat


def _fold(s):
    """Lowercase; strip accents where spelling varies; keep other scripts whole."""
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    out, base = [], 0
    for c in s:
        if unicodedata.combining(c):
            if _strip_mark(base, c):
                continue
        else:
            base = ord(c)
        out.append(c)
    return unicodedata.normalize("NFC", "".join(out)).translate(_FOLD_MAP)


def _keep(s):
    """Lowercase only, accents kept. For Vietnamese, where the accents ARE the
    word: folded, "hài cốt" (remains) would match "hai cột" (two pillars)."""
    return unicodedata.normalize("NFC", str(s or "").lower())


# An item must contain at least one of these to be on-topic. Grouped by language
# so each story can be stamped with the language whose words it actually uses.
# A term in <angle brackets> must stand as a whole word (it is too short to match
# safely inside other words); every other term matches anywhere.
#
# Round 9 added the native-script words for the languages the wire missed. Each was
# checked against live Google News results in that language, against Wikidata's
# labels for "mass grave", "exhumation", "cemetery", "human skeleton" and
# "reburial", or against that language's Wikipedia. No word for "missing" or "the
# disappeared" was added in any language: this wire does not search for them.
ALLOW_BY_LANG = {
    "en": ["human remains", "skeletal remains", "ancestral remains", "burial ground",
           "burial site", "burial grounds", "unmarked grave", "unmarked graves",
           "mass grave", "mass graves", "exhumation", "exhumed", "disinterment",
           "reburial", "reburied", "repatriation", "repatriate", "repatriated",
           "nagpra", "ancestral burial", "graveyard", "cemetery relocation",
           "cemetery removal", "grave desecration", "desecration of graves",
           "funerary objects", "remains returned", "return of remains",
           "residential school burial", "unmarked burial", "ossuary", "necropolis",
           "potter's field", "burial place", "grave robbing", "grave looting",
           "looted graves", "tomb looting", "bones returned", "ancestors returned"],
    "es": ["restos humanos", "fosa comun", "fosas comunes", "exhumacion", "exhumaciones",
           "cementerio", "sepultura", "sepulturas", "restos oseos", "osamentas",
           "desaparecidos", "restitucion de restos"],
    "pt": ["restos mortais", "cemiterio", "exumacao", "exumacoes", "vala comum",
           "valas comuns", "ossada", "ossadas"],
    "fr": ["restes humains", "fosse commune", "fosses communes", "exhumation",
           "cimetiere", "sepulture", "ossements", "restitution des restes"],
    "de": ["menschliche uberreste", "massengrab", "graberfeld", "friedhof",
           "exhumierung", "gebeine", "ruckfuhrung menschlicher"],
    "nl": ["menselijke resten", "massagraf", "begraafplaats", "opgraving"],
    "it": ["resti umani", "fossa comune", "cimitero", "esumazione"],
    "sv": ["kvarlevor", "massgrav", "gravplats", "gravfalt", "kyrkogard", "benrester"],
    "no": ["menneskelige levninger", "massegrav", "kirkegard", "gravfelt", "skjelett",
           "gravsted"],
    "da": ["menneskelige rester", "massegrav", "kirkegard", "skelet", "knogler",
           "gravplads"],
    "fi": ["ihmisen jaanteet", "jaanteet", "joukkohauta", "joukkohaud", "hautausmaa",
           "luuranko", "luurangon"],
    "pl": ["szczatki ludzkie", "szczatki", "masowy grob", "masowe groby", "cmentarz",
           "ekshumacja", "ekshumacj", "pochowek", "cmentarzysk"],
    "cs": ["lidske ostatky", "ostatky", "hromadny hrob", "exhumac", "hrbitov",
           "kostry", "kostra", "lidske kosti"],
    "hu": ["emberi maradvany", "tomegsir", "exhumal", "temeto", "csontvaz"],
    "ro": ["ramasite umane", "ramasitele", "groapa comuna", "gropi comune", "exhumar",
           "cimitir", "osemint", "reinhumar"],
    "sr": ["posmrtni ostaci", "posmrtnih ostataka", "masovna grobnica",
           "masovne grobnice", "ekshumacij", "grobl",
           "посмртни остаци", "посмртних остатака", "масовна гробница",
           "ексхумациј", "гробљ"],
    "ru": ["останки", "эксгумац", "перезахорон", "массовое захоронение",
           "массовых захоронений", "захоронени", "кладбищ", "могильник", "ostanki"],
    "uk": ["останки", "ексгумац", "ексгумув", "перепохов", "масове поховання",
           "масового поховання", "поховання", "кладовищ", "цвинтар",
           "ludski zalyshky", "masove pokhovannia"],
    "el": ["ανθρωπινα λειψανα", "λειψανα", "ανθρωπινα οστα", "<οστα>", "<οστων>",
           "ομαδικος ταφος", "ομαδικου ταφου", "ομαδικοι ταφοι", "εκταφη",
           "εκταφης", "νεκροταφει"],
    "tr": ["insan kalintilari", "insan kemik", "toplu mezar", "mezarlik", "mezarlar",
           "iskelet", "kafatas", "mezar nakl"],
    "ar": ["رفات", "مقبره جماعيه", "مقابر جماعيه", "عظام بشريه", "هياكل عظميه",
           "هيكل عظمي", "نبش قبر", "نبش القبور", "نبش المقابر", "اعاده دفن",
           "استخراج رفات", "استخراج الجثث", "مقبره", "مقابر",
           "rufat bashariya", "maqbara jamaeia"],
    "he": ["עצמות אדם", "שרידי אדם", "שרידים אנושיים", "קבר אחים", "קברי אחים",
           "בית קברות", "בית הקברות", "בתי קברות", "מערת קבורה", "קבורה מחדש",
           "גלוסקמ", "אקסהומציה", "הוצאה מהקבר"],
    "fa": ["گور دسته جمعي", "گورهاي دسته جمعي", "گورستان", "ارامستان", "نبش قبر",
           "بقاياي اجساد", "بقاياي انساني", "خاكسپاري مجدد", "استخوان هاي انسان"],
    "ur": ["اجتماعي قبر", "اجتماعي قبريں", "قبرستان", "انساني باقيات", "ڈھانچہ",
           "ڈھانچے", "قبر كشائي"],
    "hi": ["मानव अवशेष", "मानव कंकाल", "नरकंकाल", "नर कंकाल", "कंकाल",
           "सामूहिक कब्र", "कब्रिस्तान", "कब्रगाह", "श्मशान"],
    "bn": ["কঙ্কাল", "নরকঙ্কাল", "গণকবর", "কবরস্থান", "দেহাবশেষ", "শ্মশান"],
    "ta": ["எலும்புக்கூடு", "எலும்புக்கூடுகள்", "மனித எச்சங்கள்", "மனித எலும்பு",
           "புதைகுழி", "மயானம்", "கல்லறை", "இடுகாடு", "சுடுகாடு"],
    "te": ["అస్థిపంజర", "సామూహిక సమాధి", "సమాధులు", "శ్మశాన"],
    "ml": ["അസ്ഥികൂട", "ശ്മശാന", "കല്ലറ", "മനുഷ്യ അവശിഷ്ട"],
    "mr": ["मानवी सांगाडा", "मानवी अवशेष", "स्मशान", "दफनभूमी", "कबरस्तान"],
    "sw": ["makaburi ya halaiki", "kaburi la halaiki", "mabaki ya binadamu",
           "mifupa ya binadamu", "mafuvu", "<fuvu>", "kuzikwa upya", "kufukuliwa",
           "makaburi"],
    "am": ["የጅምላ መቃብር", "መቃብር", "አጽም", "አፅም"],
    "th": ["โครงกระดูก", "กระดูกมนุษย์", "หลุมศพ", "สุสาน", "ขุดศพ", "ป่าช้า", "ฝังศพ"],
    "tl": ["mga labi", "libingan", "sementeryo", "simenteryo", "kalansay"],
    "ms": ["rangka manusia", "tanah perkuburan", "perkuburan", "<kubur>",
           "tengkorak manusia", "tulang manusia"],
    "id": ["kerangka manusia", "kuburan massal", "pemakaman", "ekshumasi",
           "pemindahan makam", "relokasi makam", "tulang manusia"],
    "ja": ["人骨", "遺骨", "集団墓地", "集団埋葬", "改葬", "墓地", "埋葬", "墳墓",
           "ikotsu", "iseki"],
    "ko": ["유해 발굴", "유해발굴", "유해 봉환", "유해봉환", "유해 송환", "전사자 유해",
           "유해 감식", "유골", "집단 매장", "집단매장", "암매장", "공동묘지", "매장지"],
    "zh": ["遗骸", "遺骸", "遗骨", "遺骨", "尸骨", "屍骨", "骸骨", "人骨", "万人坑",
           "萬人坑", "乱葬岗", "亂葬崗", "迁坟", "遷墳", "迁葬", "遷葬", "公墓", "墓地",
           "墓葬", "坟场", "墳場", "yizhi", "muzang", "wanrenkeng"],
}
# Vietnamese is matched with its accents on (see _keep).
ALLOW_EXACT = {
    "vi": ["hài cốt", "mộ tập thể", "quy tập", "cải táng", "nghĩa trang", "nghĩa địa",
           "bốc mộ", "xương người", "di cốt"],
}


def _compile_terms(terms, fold):
    plain, words = [], []
    for t in terms:
        if t.startswith("<") and t.endswith(">"):
            words.append(re.compile(r"(?<!\w)" + re.escape(fold(t[1:-1])) + r"(?!\w)"))
        else:
            plain.append(fold(t))
    return plain, words


_ALLOW_C = {k: _compile_terms(v, _fold) for k, v in ALLOW_BY_LANG.items()}
_ALLOW_X = {k: _compile_terms(v, _keep) for k, v in ALLOW_EXACT.items()}
ALLOW = [t for p, _ in _ALLOW_C.values() for t in p]      # kept for other scripts


def langs_matched(text):
    """Languages whose ALLOW words appear in the text, in table order."""
    t, k, out = _fold(text), _keep(text), []
    for lang, (plain, words) in _ALLOW_C.items():
        if any(a in t for a in plain) or any(w.search(t) for w in words):
            out.append(lang)
    for lang, (plain, words) in _ALLOW_X.items():
        if any(a in k for a in plain) or any(w.search(k) for w in words):
            out.append(lang)
    return out


# Discovery spectacle + crime reporting: the two things that would otherwise
# swamp this wire. Blocked even when an ALLOW term is present.
# Round 9 added crime words for the new languages: the words for a murderer, a
# murder case or a suspect, not the word for killing, which would also block
# reporting on massacres and the mass graves they left.
BLOCK = [
    "stunning discovery", "incredible discovery", "amazing discovery",
    "archaeologists stunned", "archaeologists amazed", "shocked archaeologists",
    "treasure hoard", "gold hoard", "shipwreck",
    "mummy curse", "aliens", "ancient aliens", "lost city of",
    "murder victim", "murder suspect", "homicide", "manslaughter",
    "serial killer", "missing woman", "missing man", "missing teen",
    "body found in", "body discovered in a", "police said the body",
    "cold case", "coroner ruled", "autopsy revealed", "died by suicide",
    "pet cemetery", "cemetery vandalised car", "zombie", "halloween",
    "video game", "netflix", "tv series", "movie review", "box office",
    "horoscope", "recipe", "football", "premier league", "nba", "nfl",
    # Round 9, new languages
    "убийца", "подозреваем", "вбивця", "підозрюван", "δολοφον",
    "殺人事件", "死体遺棄", "容疑者", "살인 사건", "살인사건", "시신 유기", "용의자", "피의자",
    "凶杀案", "兇殺案", "命案", "嫌疑人", "嫌犯", "凶手", "兇手",
    "רצח", "החשוד", "جريمه قتل", "المشتبه به", "القاتل", "قاتل", "مظنون",
    "हत्यारोपी", "हत्या के आरोपी", "हत्यारा", "हत्यारे", "मर्डर", "খুনি", "খুনের",
    "கொலையாளி", "கொலை வழக்கு", "హంతకుడు", "హత్య కేసు", "കൊലപാതക", "मारेकरी", "खुनाचा",
    "giết người", "nghi phạm", "hung thủ", "án mạng", "ฆาตกร", "ผู้ต้องสงสัย",
    "suspek", "pinatay", "dibunuh", "pembunuhan", "tersangka", "cinayet", "zanli",
    "vrazd", "<vrah>", "gyilkos", "<crima>", "ubistv", "убиств", "ubic", "<drap>",
    "mistenkt", "<murha>",
    "skeleton in the closet",
    # Round 10, the user's call: animal remains and pet cemeteries are blocked.
    # Cemetery words are Wikidata's labels for "animal cemetery" (Q163778); the
    # rest are phrases seen in stories the wire had let through.
    "pet cemeteries", "animal cemetery", "animal cemeteries", "zoological cemetery",
    "animal remains", "of animal origin", "not human remains",
    "cementerio de animales", "cementerio de mascotas", "origen animal",
    "cemiterio de animais", "origem animal",
    "cimetiere pour animaux", "necropole d'animaux", "origine animale",
    "tierfriedhof", "dyrekirkegard", "djurkyrkogard", "lemmikkien hautausmaa",
    "elainten hautausmaa", "allattemeto", "allatok temetoje", "kisallattemeto",
    "kedvencek temetoje", "hrbitov zvirat", "zvireci hrbitov", "psi hrbitov",
    "hrbitov domacich mazlicku", "hrbitov pro domaci mazlicky", "dla zwierzat",
    "cimitero per animali", "degli animali", "hayvan mezarligi",
    "kuburan hewan peliharaan",
    "кладбище домашних животных", "кладбище для домашних животных",
    "останки животных", "останки скота", "шкуры скота", "кладовище тварин",
    "בית קברות לחיות מחמד", "گورستان حيوان خانگي",
    "ペット霊園", "動物霊園", "애완동물 묘지", "반려동물 유골", "寵物墓地", "宠物墓地",
]
_BLOCK_PLAIN, _BLOCK_WORDS = _compile_terms(BLOCK, _fold)
_BLOCK_X = [_keep(b) for b in BLOCK]

# Round 10, the user's call: graveyards of cars, planes, ships and other vehicles
# are blocked unless the story also speaks of human remains or bodies. Words are
# Wikidata's labels for "aircraft boneyard" (Q127649), "ship graveyard" (Q331625)
# and "vehicle graveyard" (Q55637013), plus two phrases seen on the wire.
VEHICLE_YARD = [
    "aircraft boneyard", "aircraft cemetery", "aircraft graveyard", "plane graveyard",
    "plane cemetery", "car cemetery", "car graveyard", "vehicle cemetery",
    "vehicle graveyard", "ship graveyard", "ship cemetery", "boat cemetery",
    "cementerio de aviones", "cementerio de aeronaves", "cementerio de autos",
    "cementerio de vehiculos", "cementerio de barcos", "cementerio de embarcaciones",
    "cemiterio de avioes", "cemiterio de carros", "cimetiere d'avions",
    "cimetiere de bateaux", "cimetiere des bateaux", "flugzeugfriedhof",
    "schiffsfriedhof", "scheepskerkhof", "skibskirkegard", "vrakkyrkogard",
    "lodni hrbitov", "hrbitov lodi", "autotemeto", "jarmutemeto",
    "кладбище авиационной техники", "кладбище кораблей",
    "кладбище транспортных средств", "مقبره الطائرات", "مقبره سفن",
    "مقبره مركبات", "בית קברות למטוסים", "飛行機の墓場", "航空機の墓場", "船の墓場",
    "飞机坟场", "飞机墓地", "船舶墳場", "船舶墓地",
]
_VEHICLE_C = [_fold(v) for v in VEHICLE_YARD]
_HUMAN = [_fold(h) for h in (
    "human remains", "bodies", "body of", "corpse", "skeleton", "bones of",
    "restos humanos", "cuerpos", "cadaver", "restos mortais", "corpos", "ossada",
    "restes humains", "ossements", "menschliche uberreste", "leichen",
    "останки", "тела", "人骨", "遺骨", "遗骸", "遺骸", "رفات", "جثث")]


def matches(text):
    return bool(langs_matched(text))


def blocked(text):
    t, k = _fold(text), _keep(text)
    if any(v in t for v in _VEHICLE_C) and not any(h in t for h in _HUMAN):
        return True
    return (any(b in t for b in _BLOCK_PLAIN) or any(w.search(t) for w in _BLOCK_WORDS)
            or any(b in k for b in _BLOCK_X))


# Significance tiers -- what the map surfaces first. Not a truth claim, a triage.
_SIG_HIGH = [_fold(x) for x in (
    "mass grave", "fosa comun", "fosas comunes", "massengrab", "fossa comune",
    "unmarked grave", "residential school", "desecration", "grave robbing",
    "looted", "bulldozed", "destroyed the burial", "halted", "stop-work",
    "injunction", "lawsuit", "court ordered", "repatriated", "returned to",
    "reburial", "reburied", "exhumation began", "identified the remains")]


def _sig(text):
    t = _fold(text)
    return 2 if any(x in t for x in _SIG_HIGH) else 1


# Which face of the subject an item shows -- lets the map filter the wire the same
# way it filters the dots.
# Topic order matters: the FIRST rule that matches wins, so the most specific
# subjects go first. "opposition" and "trade" both sit above "development" and
# "desecration" because a tribe objecting to a pipeline is an opposition story that
# happens to mention a pipeline, not a development story -- and a seizure of
# trafficked remains is a trade story that happens to mention looting.
_TOPIC_RULES = (
    # WHO IS SAYING NO. This is the topic with the most cultural power in the
    # subject and the least structured data behind it: opposition is a speech act
    # by a named party, and it lives in comment dockets, interventions, court
    # filings and press -- never in the permit record. See the note in
    # harvest_remains.py on why a project record cannot tell you who opposes it.
    #
    # Both halves must be present. "Tribe" alone catches a tribe's own housing
    # project; "opposes" alone catches every planning row on earth. The pairing is
    # what makes it a claim about ancestors rather than about development.
    ("opposition", (
        # objection verbs
        "oppose", "opposes", "opposed", "opposition", "objection", "objects to",
        "protest", "blockade", "occupation", "injunction", "sued", "lawsuit",
        "intervene", "halt work", "stop-work", "stop work order",
        "cease and desist", "walked off", "refuse consent", "withhold consent",
        "se opone", "oposicion", "recurso", "demanda",
    )),
    ("trade", (
        # the live market in human remains: auctions, listings, seizures
        "sold at auction", "auction of human", "auctioned", "auction house",
        "listed for sale", "for sale online", "ebay", "etsy", "skull collector",
        "bone trade", "trade in human remains", "seized", "seizure", "confiscat",
        "customs", "border force", "repatriated after seizure", "smuggl",
        "interpol", "stolen works of art", "illicit trade", "black market",
        "trafficking in human remains",
    )),
    ("redress", ("repatriat", "reburial", "reburied", "returned to", "restitucion",
                 "ruckfuhrung", "restitution", "identified the remains",
                 "handed back", "brought home")),
    ("conflict", ("mass grave", "mass graves", "fosa comun", "fosas comunes",
                  "massengrab", "fossa comune", "vala comum", "masowy grob",
                  "unmarked grave", "unmarked graves", "unmarked burial",
                  "residential school", "boarding school", "indian school",
                  "war crime", "genocide", "disappeared", "desaparecidos",
                  "atrocity", "forensic team", "icmp",
                  "ground-penetrating radar", "ground penetrating radar")),
    ("development", ("construction", "developer", "bulldoz", "pipeline", "highway",
                     "housing", "subdivision", "quarry", "mine", "excavator",
                     "planning application", "permit")),
    ("desecration", ("desecrat", "vandal", "grave robbing", "looted", "looting",
                     "trafficking", "stolen remains", "sold at auction")),
    ("institution", ("museum", "university", "collection", "held by", "inventory",
                     "curator", "smithsonian", "anatomy")),
)


# A named Indigenous or community body. Required alongside an objection verb for
# the "opposition" topic to fire -- see the comment on _TOPIC_RULES.
_OBJECTOR_TERMS = (
    "tribe", "tribal", "tribes", "first nation", "first nations", "band council",
    "pueblo", "nation of", "indigenous", "aboriginal", "traditional owner",
    "traditional custodian", "native american", "native hawaiian", "iwi", "hapu",
    "maori", "sami", "saami", "adivasi", "quilombola", "comunidad indigena",
    "pueblo indigena", "thpo", "historic preservation officer", "elders",
    "land council", "native title", "registered aboriginal party",
    "descendant community", "descendants of", "ancestral",
)
# Ancestors must actually be at stake. Opposition to a mine over water quality is
# a real fight, but it is not this map's fight.
_ANCESTOR_TERMS = (
    "burial", "burials", "grave", "graves", "cemetery", "remains", "ancestor",
    "ancestors", "ancestral", "sacred site", "sacred sites", "wahi tapu",
    "songline", "interment", "human remains", "bones", "funerary",
)


# Round 11: topic words for the other languages on the wire. Until then the rules
# above were English with a few Spanish, German, Portuguese and Polish words, so
# 94% of stories fell under "other".
#
# Where the words come from (none is invented):
#   - Wikidata's labels, in each language, for genocide (Q41397), war crime
#     (Q135010), massacre (Q3199915), crime against humanity (Q173462), war
#     cemetery (Q1241568), the Holocaust (Q2763), concentration camp (Q152081),
#     the two world wars (Q362, Q361), prisoner of war (Q179637), killed in action
#     (Q210392), death in battle (Q18663901), civil war (Q8465), ethnic cleansing
#     (Q154278), war (Q198), soldier (Q4991371), military personnel (Q47064), Red
#     Army (Q251395, Q4238238), the Russian search movement (Q4368950), martyr
#     (Q6498826, only where the word means the war dead: ar, fa, ur, hi, tr, id),
#     烈士 (Q7406168), 抗日 (Q11076463); repatriation (Q1331684, Q7313920),
#     restitution (Q1156800, Q873642); auction (Q177923), smuggling (Q184840),
#     black market (Q50851); construction (Q3875186), construction site (Q360418),
#     bulldozer (Q131677), pipeline (Q25471856), motorway (Q46622), quarry
#     (Q188040), mine (Q820477), mining (Q44497), excavator (Q182661), dam
#     (Q12323), real estate development (Q695829), urban renewal (Q920600),
#     demolition (Q331483); vandalism (Q6160), desecration (Q2111921), grave
#     robbery (Q1537376), looting (Q192623), theft (Q2727213); museum (Q33506),
#     university (Q3918), anatomy (Q514), curator (Q674426); protest (Q273120),
#     demonstration (Q175331), lawsuit (Q697327), injunction (Q6495575);
#     indigenous people (Q103817).
#   - The "mass grave" and "reburial" words already in ALLOW_BY_LANG (round 9).
#   - A few words read in the wire's own Google News headlines and checked on
#     Wikidata: vi "liệt sĩ", ja 戦没/戦死/遺骨収集, ko 전사자, zh 陣亡/战死, bn শহীদ.
# Labels with a second everyday meaning were left out (Spanish "mina", French
# "vol", Dutch "mijn", Turkish "inşa", Arabic "تشريح" and the like). No word for
# "missing" or "the disappeared" is here in any language.
#
# How a term is matched:
#   - Languages written with spaces: the term must start at the start of a word.
#     A word ending in * may carry any ending ("soldat*" matches "soldaten");
#     without * it must stand whole. "~term" matches anywhere, as ALLOW does.
#   - Other scripts (Arabic, Hebrew, Indic, Thai, Chinese, Japanese, Korean):
#     the term matches anywhere.
# "opposition" needs an "objector" word too, as in English.
_TOPIC_BY_LANG = {
    "opposition": {
        "es": ["protesta*", "manifestacion*", "demanda*", "medida* cautelar*"],
        "pt": ["protesto*", "manifestacao*", "processo* judicial*", "processo* cautelar*"],
        "fr": ["protestation*", "manifestation*"],
        "de": ["protest*", "demonstration*"],
        "nl": ["protest*", "betoging*", "aanklacht*"],
        "it": ["protesta*", "manifestazione*", "azione* legale*", "misura* cautelare*"],
        "sv": ["protest*", "demonstration*", "forelaggande*"],
        "no": ["protest*", "demonstrasjon*", "soksmal*", "forfoyning*"],
        "da": ["protest*", "demonstration*"],
        "hu": ["tiltakozas*", "demonstracio*", "birosagi* meghagyas*"],
        "tr": ["protesto*", "dava", "tedbir* karari*"],
        "ms": ["bantahan*", "tunjuk* perasaan*"],
        "id": ["protes*", "unjuk* rasa", "gugatan* hukum*"],
        "fi": ["protes*", "mielenosoit*", "oikeusjut*"],
        "pl": ["protes*", "demonstrac*", "poze*"],
        "cs": ["protes*", "demonstra*", "zalob*"],
        "ro": ["protes*", "manifestat*"],
        "sr": ["протес*", "protes*", "демонстраци*", "demonstraci*", "судск* спор",
               "sudsk* nalo*"],
        "ru": ["протес*", "демонстрац*", "иск", "судебн* запре*"],
        "uk": ["протес*", "демонстрац*", "позо*", "судов* заборо*"],
        "el": ["διαμαρτυρ*", "διαδηλω*", "ασφαλιστι* μετρ*"],
        "vi": ["biểu tình", "vụ kiện"],
        "ar": ["احتجاج", "تظاهر", "دعوي قضاييه", "امر قضايي"],
        "he": ["מחאה", "הפגנה", "ליטיגציה", "צו מניעה"],
        "fa": ["اعتراض", "تظاهرات", "دعوي قضايي", "حكم قضايي"],
        "ur": ["احتجاج", "احتجاجي مارچ", "دعوي", "حكم امتناعي"],
        "hi": ["विरोध प्रदर्शन", "मुकदमा", "समादेश"],
        "bn": ["প্রতিবাদ", "মামলা"],
        "ta": ["எதிர்ப்புப் போராட்டம்", "ஆர்ப்பாட்டம்"],
        "ml": ["പ്രതിഷേധം"],
        "th": ["การประท้วง", "การเดินขบวน"],
        "ja": ["抗議", "デモ活動", "民事訴訟", "差し止め命令"],
        "ko": ["시위", "소송", "금지명령"],
        "zh": ["抗議", "抗议", "示威", "民事诉讼", "民事訴訟", "禁制令"],
        "tl": ["demanda*", "kautusan* ng pansamantalang* pagpigil*"],
    },
    "objector": {
        "es": ["pueblo* indigena*"],
        "pt": ["povo indigena*"],
        "fr": ["peuple* autochtone*"],
        "de": ["indigenes* volk"],
        "nl": ["inheemse* bevolking*"],
        "it": ["popolo* indigeno*"],
        "sv": ["ursprungsfolk*"],
        "no": ["urfolk*"],
        "da": ["aboriginer*"],
        "hu": ["oslakossag*"],
        "tr": ["yerli* halklar*"],
        "tl": ["mga katutubo*"],
        "ms": ["orang* asli"],
        "id": ["orang* pribumi*"],
        "fi": ["alkuperaiskan*"],
        "pl": ["ludy tubylc*"],
        "cs": ["domoro* obyvatelst*"],
        "sr": ["аутохто* наро*"],
        "ru": ["коренн* народ*"],
        "uk": ["корінн* народ*"],
        "el": ["αυτοχθον* πληθυσμ*"],
        "vi": ["người bản địa"],
        "ar": ["سكان اصليون"],
        "he": ["עם ילידי"],
        "fa": ["مردمان بومي"],
        "ur": ["مقامي لوگ"],
        "hi": ["मूल निवासी"],
        "bn": ["আদিবাসী জনগোষ্ঠী"],
        "ta": ["பூர்வ குடிகள்"],
        "te": ["మూలవాసులు"],
        "ml": ["ആദിവാസി"],
        "mr": ["आदिवासी"],
        "th": ["คนพื้นเมือง"],
        "ja": ["先住民"],
        "ko": ["원주민"],
        "zh": ["原住民"],
    },
    "trade": {
        "es": ["subasta*", "contrabando*", "mercado* negro*"],
        "pt": ["leilao*", "contrabando*", "mercado* negro*"],
        "fr": ["enchere*", "contrebande*", "marche* noir"],
        "de": ["auktion*", "schmuggel*", "schwarzmarkt*"],
        "nl": ["veiling*", "smokkel*", "zwarte* markt*"],
        "it": ["contrabbando*", "mercato* nero"],
        "sv": ["auktion*", "smuggling*", "svart* marknad*"],
        "no": ["auksjon*", "smugling*", "svartebors*"],
        "da": ["auktion*", "smugleri*", "sortbors*"],
        "hu": ["arveres*", "csempeszet*", "feketepiac*"],
        "tr": ["acik artirma*", "kacakcilik*", "karaborsa*"],
        "tl": ["subasta*", "itim na pamilihan*"],
        "ms": ["lelong*", "penyeludupan*", "pasaran* gelap*"],
        "id": ["lelang*", "penyelundupan*", "pasar* gelap*"],
        "fi": ["huutokaup*", "salakuljet*", "must* porss*"],
        "pl": ["aukcj*", "przemy*", "czarn* ryne*"],
        "cs": ["drazb*", "paseract*", "cern* trh"],
        "ro": ["licitat*", "contraban*", "piat* neagr*"],
        "sr": ["аукциј*", "aukcij*", "кријумчаре*", "krijumcaren*", "црно тржишт*",
               "crno trzist*"],
        "ru": ["аукцио*", "контрабан*", "черны* рыно*"],
        "uk": ["аукціо*", "контрабан*", "чорни* рино*"],
        "el": ["πλειστηριασμ*", "λαθρεμπορ*", "μαυρ* αγορ*"],
        "vi": ["đấu giá", "buôn lậu", "kinh tế ngầm"],
        "ar": ["مزاد", "تهريب"],
        "he": ["מכירה פומבית", "הברחה", "שוק שחור"],
        "fa": ["مزايده", "قاچاق", "بازار سياه"],
        "bn": ["নিলাম", "চোরাচালান", "কালোবাজার"],
        "ta": ["ஏலம்"],
        "te": ["వేలంపాట", "అక్రమ రవాణా"],
        "ja": ["競売", "密輸", "闇市"],
        "ko": ["경매", "밀수"],
        "zh": ["拍賣", "拍卖", "走私", "黑市"],
        "sw": ["magendo*"],
        "ur": ["چنگي چوري", "كالا بازار"],
        "hi": ["तस्करी", "काला बाजार"],
        "ml": ["കരിഞ്ചന്ത"],
        "th": ["ตลาดมืด"],
    },
    "redress": {
        "es": ["repatriacion*", "restitucion*", "restitucion* cultural*",
               "~restitucion de restos"],
        "pt": ["repatriamento*", "restituicao*", "repatriamento* de arte"],
        "fr": ["rapatriement*", "restitution*", "restitution* des biens* culturels*",
               "~restitution des restes"],
        "nl": ["repatrieren*", "restitutie*"],
        "it": ["rimpatrio*", "restituzione*", "rimpatrio* dei beni culturali*"],
        "sv": ["repatriering*", "restitution*"],
        "no": ["repatriering*", "restitusjon*"],
        "da": ["repatriering*"],
        "id": ["repatriasi*"],
        "fi": ["palauttamin*", "kulttuuriperinn* palauttamin*"],
        "pl": ["repatriac*", "restytuc* mieni*"],
        "cs": ["repatria*", "restitu*"],
        "ro": ["repatrie*", "~reinhumar"],
        "sr": ["репатријаци*", "repatrijaci*", "реституци*", "restituci*"],
        "ru": ["репатриац*", "реституц*", "репатриац* произведен* искусст*", "~перезахорон"],
        "uk": ["репатріац*", "реституц*", "реституц* культурн* цінност*", "~перепохов"],
        "he": ["רפטריאציה", "קבורה מחדש"],
        "fa": ["خاكسپاري مجدد"],
        "ja": ["本国送還", "遺体送還と再埋葬", "文化財返還問題", "改葬"],
        "zh": ["遣返", "人類遺骨的歸還和埋葬"],
        "de": ["ruckfuhrung* und umbettung* menschlicher* uberreste*", "ruckerstattung*",
               "restitution* von kunst*", "~ruckfuhrung"],
        "hu": ["emberi* maradvanyok* hazaszallitasa* es az ujratemetes*"],
        "ar": ["اعاده الرفات البشري الي الوطن ودفنه", "اعاده ممتلكات ثقافيه", "اعاده دفن"],
        "bn": ["মানব দেহাবশেষের প্রত্যাবাসন এবং পুনঃসমাধি"],
        "tr": ["istirdat*"],
        "ko": ["문화재 반환", "유해 봉환", "유해봉환", "유해 송환"],
        "sw": ["~kuzikwa upya"],
        "vi": ["cải táng"],
    },
    "conflict": {
        "es": ["genocidio*", "crimen* de guerra*", "masacre*", "crimen* de lesa humanidad*",
               "cementerio* militar*", "holocausto*", "campo* de concentracion*",
               "segunda* guerra* mundial*", "primera* guerra* mundial*",
               "prisionero* de guerra*", "muerto* en combate*", "guerra* civil*",
               "limpieza* etnica*", "guerra*", "soldado*", "militar*", "muerte* en combate*",
               "ejercito* rojo", "~fosa comun", "~fosas comunes"],
        "pt": ["genocidio*", "crime* de guerra*", "massacre*", "crime* contra* a humanidade*",
               "cemiterio* militar*", "holocausto*", "campo* de concentracao*",
               "segunda* guerra* mundial*", "primeira* guerra* mundial*",
               "prisioneiro* de guerra*", "morto* em combate*", "guerra* civil*",
               "limpeza* etnica*", "guerra*", "soldado*", "militar*", "morte* em combate*",
               "exercito* vermelho*", "~vala comum", "~valas comuns"],
        "fr": ["genocide*", "crime* de guerre*", "massacre*", "crime* contre* l'humanite",
               "cimetiere* militaire*", "shoah*", "camp de concentration*",
               "seconde* guerre* mondiale*", "premiere* guerre* mondiale*",
               "prisonnier* de guerre*", "mort au combat*", "guerre* civile*",
               "nettoyage* ethnique*", "guerre*", "soldat*", "militaire*", "armee* rouge*",
               "~fosse commune", "~fosses communes"],
        "de": ["volkermord*", "kriegsverbrechen*", "massaker*",
               "verbrechen* gegen* die menschlichkeit*", "soldatenfriedhof*", "holocaust*",
               "konzentrationslager*", "zweiter* weltkrieg*", "erster* weltkrieg*",
               "kriegsgefangener*", "im einsatz* getotet*", "burgerkrieg*",
               "ethnische* sauberung*", "soldat*", "militarangehoriger*",
               "tod in der schlacht*", "rote armee*", "rotarmist*", "~massengrab", "krieg",
               "kriegs*", "weltkrieg*"],
        "nl": ["genocide*", "oorlogsmisdrijf*", "bloedbad*",
               "misdaden* tegen* de menselijkheid*", "militaire* begraafplaats*", "holocaust*",
               "concentratiekamp*", "tweede* wereldoorlog*", "eerste* wereldoorlog*",
               "krijgsgevangene*", "gesneuveld*", "burgeroorlog*", "etnische* zuivering*",
               "oorlog*", "soldaat*", "militair*", "sneuvelen*", "rode leger*", "~massagraf"],
        "it": ["genocidio*", "crimine* di guerra*", "massacro*", "crimine* contro* l'umanita",
               "cimitero* di guerra*", "olocausto*", "campo* di concentramento*",
               "seconda* guerra* mondiale*", "prima* guerra* mondiale*",
               "prigioniero* di guerra*", "caduto* in combattimento*", "guerra* civile*",
               "pulizia* etnica*", "guerra*", "soldato*", "militare*",
               "morte* in combattimento*", "armata* rossa*", "~fossa comune"],
        "sv": ["folkmord*", "krigsbrott*", "massaker*", "brott* mot manskligheten*",
               "militarkyrkogard*", "forintelsen*", "koncentrationslager*",
               "andra* varldskriget*", "forsta* varldskriget*", "krigsfange*",
               "stupad* i strid*", "inbordeskrig*", "etnisk* rensning*", "krig", "soldat*",
               "militar*", "stupad* i krig", "roda armen*", "~massgrav"],
        "no": ["folkemord*", "krigsforbrytelse*", "krigsbrotsverk*", "massakre*",
               "forbrytelser* mot menneskeheten*", "krigskirkegard*", "krigskyrkjegard*",
               "holocaust*", "konsentrasjonsleir*", "andre* verdenskrig*",
               "andre* verdskrigen*", "forste* verdenskrig*", "den fyrste* verdskrigen*",
               "krigsfange*", "falt i strid*", "fallen* i kamp", "borgerkrig*", "borgarkrig*",
               "etnisk* rensing*", "etnisk* reinsing*", "krig", "soldat*",
               "militaert* personell*", "militaer*", "dod i strid*", "den rode arme",
               "den raude* armeen*", "~massegrav"],
        "da": ["folkedrab*", "krigsforbrydelse*", "massakre*",
               "forbrydelse* mod menneskeheden*", "krigskirkegard*", "holocaust*",
               "koncentrationslejr*", "2. verdenskrig*", "1. verdenskrig*", "krigsfange*",
               "faldet* i kamp", "borgerkrig*", "etnisk* udrensning*", "krig", "soldat*",
               "militaerperson*", "faldet* i krig", "den rode haer", "~massegrav"],
        "hu": ["nepirtas*", "haborus* buncselekmeny*", "meszarlas*",
               "emberiesseg* elleni* buntett*", "hadi temeto*", "holokauszt*",
               "koncentracios* tabor*", "masodik* vilaghaboru*", "elso vilaghaboru*",
               "hadifogoly*", "bevetesben* esett* el", "polgarhaboru*", "etnikai* tisztogatas*",
               "haboru*", "katona*", "fegyveres* erok tagja*", "csataban* esett* el",
               "voros* hadsereg*", "~tomegsir"],
        "tr": ["soykirim*", "harp sucu", "katliam*", "insanliga* karsi* suc",
               "askeri* mezarlik*", "holokost*", "toplama* kampi*", "ii. dunya* savasi*",
               "i. dunya* savasi*", "savas* tutsagi*", "catismada* oldu", "ic savas*",
               "etnik* temizlik*", "savas*", "asker*", "askeri* personel*", "savasta* olum",
               "kizil* ordu", "sehit*", "~toplu mezar"],
        "sw": ["mauaji* ya kimbari*", "maangamizi* makuu* dhidi* ya wayahudi* wa ulaya*",
               "vita kuu ya pili ya dunia*", "vita kuu ya kwanza* ya dunia*",
               "vita ya wenyewe* kwa wenyewe*", "utakaso* wa kikabila*", "vita", "askari*",
               "jeshi* jekundu*", "~makaburi ya halaiki", "~kaburi la halaiki"],
        "tl": ["pagpatay* ng lahi", "masaker*", "holocaust*",
               "ikalawang* digmaang* pandaigdig*", "unang* digmaang* pandaigdig*",
               "digmaang* patani*", "digmaan*", "kawal*", "hukbong* pula"],
        "ms": ["pembasmian* kaum", "jenayah* perang*", "pembunuhan* beramai-ramai",
               "jenayah* terhadap* kemanusiaan*", "holokus*", "kem tahanan*",
               "perang* dunia* kedua*", "perang* dunia* pertama*", "tawanan* perang*",
               "terbunuh* dalam* pertempuran*", "perang* saudara*", "pembersihan* etnik*",
               "peperangan*", "askar*", "anggota* tentera*", "mati ketika* bertempur*",
               "tentera* merah*"],
        "id": ["genosida*", "kejahatan* perang*", "pembantaian*", "kejahatan* kemanusiaan*",
               "kompleks* pemakaman* militer*", "holokaus*", "kamp konsentrasi*",
               "perang* dunia* ii", "perang* dunia* i", "tahanan* perang*",
               "terbunuh* dalam* tugas*", "perang* saudara*", "pembersihan* etnis*", "perang*",
               "prajurit*", "personel* militer*", "gugur* dalam* pertempuuran*",
               "tentara* merah*", "syahid*", "~kuburan massal"],
        "fi": ["kansanmur*", "sotarik*", "veriloy*", "riko* ihmisyyt* vastaa*",
               "sankarihautausm*", "holokaus*", "keskityslei*", "toine* maailmanso*",
               "ensimmain* maailmanso*", "sotavan*", "sodass* kaatumin*", "sisallisso*",
               "etnine* puhdist*", "sota", "sotila*", "sotilashenki*", "kuolem* taistelus*",
               "puna-armeija", "~joukkohaud", "~joukkohauta", "sodan", "sodassa", "sotilaa*"],
        "pl": ["ludobojst*", "zbrodn* wojenn*", "masakr*", "zbrodn* przeciw* ludzkos*",
               "cmenta* wojsko*", "zaglad* zydo*", "oboz koncentracyj*", "ii wojn* swiato*",
               "i wojn* swiato*", "jenie* wojenn*", "poleg* w boju", "wojn* domow*",
               "czystk* etnicz*", "wojn*", "zolnie*", "czlone* persone* wojskowe*",
               "smier* w bitwi*", "armi* czerwo*", "czerwonoarmis*", "~masowy grob",
               "~masowe groby"],
        "cs": ["genoci*", "valecn* zloci*", "masak*", "zloci* prot* lidskos*", "valecn* hrob",
               "holokau*", "koncentrac* tabo*", "druh* svetov* valk*", "prvn* svetov* valk*",
               "valecn* zajate*", "zabit* v boji", "obcans* valk*", "etnick* cistk*", "valk*",
               "voja*", "smrt v bitv*", "ruda armad*", "rudoarmej*", "~hromadny hrob"],
        "ro": ["genoci*", "crim* de razbo*", "masacr*", "crim* impotri* umanitat*",
               "cimiti* milita*", "holocau*", "laga* de concentra*", "al doile* razbo* mondia*",
               "primu* razbo* mondia*", "prizoni* de razbo*", "ucis in actiun*", "razbo* civi*",
               "purifica* etnic*", "razbo*", "solda*", "milita*", "moart* in lupt*",
               "armat* rosi*", "~groapa comuna", "~gropi comune"],
        "sr": ["геноци*", "ратн* злочи*", "ратн* злочин*", "ratn* zlocin*", "масак*", "поко*",
               "pokol*", "злочи* проти* човечнос*", "zloci* proti* covecnos*", "војнич* гробљ*",
               "vojnic* groblj*", "холокау*", "концентрацио* лого*", "koncentracio* logo*",
               "друг* светск* рат", "drug* svetsk* rat", "први светск* рат", "prvi svetsk* rat",
               "ратн* заробљен*", "ратн* заробљени*", "ratn* zarobljeni*", "убије* у акциј*",
               "грађанс* рат", "етничк* чишћењ*", "etnick* ciscen*", "рат", "rat", "војни*",
               "војн* лице", "vojn* lice", "смрт у бици", "црвен* армиј*", "crven* armij*",
               "~masovna grobnica", "~masovne grobnice", "~масовна гробница"],
        "ru": ["геноци*", "военно* преступлен*", "боин*", "преступлен* проти* человечнос*",
               "военно* захоронен*", "холоко*", "концентрационн* лагер*",
               "втора* мирова* воин*", "перва* мирова* воин*", "военнопленн*", "поги* в бою",
               "гражданск* воин*", "этническ* чистк*", "воин*", "солда*", "военнослужащ*",
               "смерт* в бою", "рабоче-крестьянская красна* арми*", "красноарме*",
               "поисков* движен*", "~массовое захоронение", "~массовых захоронений",
               "поисковик*", "поисков* движени*"],
        "uk": ["геноци*", "воєнни* злочи*", "біин*", "злочи* прот* людянос*",
               "віисько* похован*", "голоко*", "концентраціин* табі*", "друг* світов* віин*",
               "перш* світов* віин*", "віиськовополонен*", "загибл* у бою", "громадянсь* віин*",
               "етнічн* чистк*", "віин*", "солда*", "віиськовослужбове*", "смерт* у бою",
               "червон* армі*", "червоноарміє*", "пошуков* рух", "~масове поховання",
               "~масового поховання", "червоноармі*", "пошуков* рух*"],
        "el": ["γενοκτον*", "εγκλημ* πολεμο*", "εγκλημ* κατα της ανθρωποτητ*",
               "στρατιωτι* κοιμητηρ*", "ολοκαυτω*", "στρατοπε* συγκεντρωσ*",
               "β παγκοσμι* πολεμο*", "α παγκοσμι* πολεμο*", "αιχμαλωτ* πολεμο*",
               "πεσω* σε μαχη", "εμφυλι* πολεμο*", "εθνοκαθαρ*", "πολεμο*", "στρατιωτ*",
               "στρατιωτικ*", "θανατο* στη μαχη", "κοκκιν* στρατο*", "~ομαδικος ταφος",
               "~ομαδικου ταφου", "~ομαδικοι ταφοι"],
        "vi": ["cuộc diệt chủng", "tội ác chiến tranh", "thảm sát",
               "tội ác chống lại loài người", "holocaust", "trại tập trung",
               "chiến tranh thế giới thứ hai", "chiến tranh thế giới thứ nhất", "tù binh",
               "tử trận", "nội chiến", "thanh trừng sắc tộc", "chiến tranh", "người lính",
               "quân nhân", "chết trong cuộc chiến", "hồng quân", "mộ tập thể", "liệt sĩ"],
        "ar": ["اباده جماعيه", "جريمه حرب", "مذبحه", "جريمه ضد الانسانيه", "مقبره عسكريه",
               "الهولوكوست", "معسكر اعتقال", "الحرب العالميه الثانيه", "الحرب العالميه الاولي",
               "اسير حرب", "قتل في معركه", "حرب اهليه", "تطهير عرقي", "جندي", "عسكري",
               "قتل في المعركه", "الجيش الاحمر", "شهيد", "مقبره جماعيه", "مقابر جماعيه",
               "شهداء"],
        "he": ["רצח עם", "פשע מלחמה", "פשע נגד האנושות", "בית קברות צבאי", "השואה",
               "מחנה ריכוז", "מלחמת העולם השנייה", "מלחמת העולם הראשונה", "שבוי", "נהרג בקרב",
               "מלחמת אזרחים", "טיהור אתני", "מלחמה", "חייל", "איש צבא", "מוות בקרב",
               "הצבא האדום", "קבר אחים", "קברי אחים"],
        "fa": ["نسلكشي", "جنايت جنگي", "كشتار", "جنايات عليه بشريت", "هولوكاست",
               "اردوگاه كار اجباري", "جنگ جهاني دوم", "جنگ جهاني اول", "اسير جنگي",
               "كشته در نبرد", "جنگ داخلي", "پاكسازي قومي", "سرباز", "پرسنل نظامي",
               "مرگ در جنگ", "ارتش سرخ", "شهيد", "گور دسته جمعي", "گورهاي دسته جمعي"],
        "ur": ["نسل كشي", "جنگي جرايم", "انسانيت كے خلاف جرم", "مرگ انبوہ", "بيگار كيمپ",
               "دوسري جنگ عظيم", "پہلي جنگ عظيم", "جنگي قيدي", "لڑايي ميں مقتول", "خانہ جنگي",
               "فوجي", "فوجي افسر", "لڑايي ميں ہلاك", "سرخ فوج", "شہيد", "اجتماعي قبر"],
        "hi": ["नरसंहार", "युद्ध अपराध", "मानवता-विरोधी अपराध", "यहूदी नरसंहार", "यातना शिविर",
               "द्वितीय विश्वयुद्ध", "प्रथम विश्वयुद्ध", "युद्ध-बन्दी", "गृहयुद्ध", "सैनिक",
               "सेना कर्मचारी", "लाल सेना", "शहीद", "सामूहिक कब्र"],
        "bn": ["পরিকল্পিত গণহত্যা", "যুদ্ধাপরাধ", "হত্যাকাণ্ড", "মানবতাবিরোধী অপরাধ",
               "ইহুদি গণহত্যা", "দ্বিতীয় বিশ্বযুদ্ধ", "প্রথম বিশ্বযুদ্ধ", "যুদ্ধবন্দি",
               "যুদ্ধরত অবস্থায় মৃত্যু", "গৃহযুদ্ধ", "জাতিগত নিধন", "যুদ্ধ", "সৈনিক",
               "সামরিক ব্যক্তিত্ব", "যুদ্ধে মৃত্যু", "লাল ফৌজ", "গণকবর", "শহীদ"],
        "ta": ["இனப்படுகொலை", "போர் குற்றம்", "படுகொலை", "மானுடத்துக்கு எதிரான குற்றங்கள்",
               "பெரும் இன அழிப்பு", "இரண்டாம் உலகப் போர்", "முதல் உலகப் போர்", "போர்க் கைதி",
               "களச்சாவு", "உள்நாட்டுப் போர்", "இனக்கருவறுப்பு", "படைவீரர்", "இராணுவ பணியாளர்",
               "செஞ்சேனை"],
        "te": ["జాతి నిర్మూలన", "హోలోకాస్ట్", "రెండవ ప్రపంచ యుద్ధం", "మొదటి ప్రపంచ యుద్ధం",
               "అంతర్యుద్ధం", "యుద్ధం", "సంగ్రామం", "సైనికుడు", "సామూహిక సమాధి"],
        "ml": ["വംശഹത്യ", "യുദ്ധക്കുറ്റം", "ഹോളോകോസ്റ്റ്", "രണ്ടാം ലോകമഹായുദ്ധം",
               "ഒന്നാം ലോകമഹായുദ്ധം", "യുദ്ധത്തടവുകാർ", "ആഭ്യന്തരയുദ്ധം", "യുദ്ധം", "സൈനികൻ",
               "പട്ടാളക്കാരൻ"],
        "th": ["การฆ่าล้างเผ่าพันธุ์", "อาชญากรรมสงคราม", "การสังหารหมู่",
               "อาชญากรรมต่อมนุษยชาติ", "ฮอโลคอสต์", "สงครามโลกครั้งที่สอง",
               "สงครามโลกครั้งที่หนึ่ง", "เชลยศึก", "เสียชีวิตในการปฏิบัติหน้าที่",
               "สงครามกลางเมือง", "การล้างชาติพันธุ์", "สงคราม", "ทหาร", "บุคลากรทางทหาร",
               "ตายในสนามรบ", "กองทัพแดง"],
        "ja": ["ジェノサイド", "戦争犯罪", "大量虐殺", "人道に対する罪", "戦没者墓地", "ホロコースト", "強制収容所", "第二次世界大戦",
               "第一次世界大戦", "捕虜", "戦没", "内戦", "民族浄化", "戦争", "兵士", "軍人", "戦死", "赤軍", "烈士", "抗日",
               "集団墓地", "集団埋葬", "遺骨収集", "日本兵"],
        "ko": ["집단학살", "전쟁범죄", "학살", "인도에 반한 죄", "홀로코스트", "강제 수용소", "제2차 세계 대전", "제1차 세계 대전",
               "포로", "작전 중 사망", "내전", "인종청소", "전쟁", "군인", "전사", "붉은 군대", "집단 매장", "집단매장",
               "전사자 유해", "전사자", "유해발굴감식단"],
        "zh": ["种族灭绝", "種族滅絕", "戰爭罪", "战争罪", "屠杀", "屠殺", "危害人类罪", "危害人類罪", "战争公墓", "军人公墓",
               "軍人公墓", "猶太人大屠殺", "集中营", "集中營", "第二次世界大战", "第二次世界大戰", "第一次世界大戰", "第一次世界大战", "战俘",
               "戰俘", "陣亡", "阵亡", "内战", "內戰", "种族清洗", "種族清洗", "戰爭", "战争", "士兵", "軍人", "军人", "戰死",
               "战死", "苏联红军", "蘇聯紅軍", "烈士", "抗日", "万人坑", "萬人坑"],
        "mr": ["होलोकॉस्ट", "दुसरे महायुद्ध", "पहिले महायुद्ध", "युद्ध", "सैनिक",
               "लष्करी कर्मचारी", "लाल सैन्य"],
        "am": ["ሆሎኮስት", "2ኛው ዓለማዊ ጦርነት", "የመጀመሪያው የዓለም ጦርነት", "ጦርነት", "የጅምላ መቃብር"],
    },
    "development": {
        "es": ["construccion*", "lugar* de construccion*", "buldocer*", "tuberia*",
               "autopista*", "cantera*", "mineria*", "pala excavadora*",
               "gestion* inmobiliaria*", "renovacion* urbana*", "demolicion*"],
        "pt": ["construcao*", "canteiro* de obras*", "trator* de esteira*", "autoestrada*",
               "pedreira*", "mineracao*", "escavadeira*", "barragem*",
               "incorporacao* imobiliaria*", "renovacao* urbana*", "demolicao*"],
        "fr": ["construction*", "chantier*", "bulldozer*", "pipeline*", "autoroute*",
               "exploitation* miniere*", "excavateur*", "promotion* immobiliere*",
               "renouvellement* urbain*", "demolition*"],
        "de": ["bau", "baustelle*", "planierraupe*", "rohrfernleitung*", "autobahn*",
               "steinbruch*", "bergwerk*", "bergbau*", "bagger*", "staudamm*",
               "projektentwicklung*", "stadterneuerung*", "abriss*", "bauarbeiten"],
        "nl": ["bouw", "bouwplaats*", "bulldozer*", "autosnelweg*", "mijnbouw*",
               "graafmachine*", "projectontwikkeling*", "stadsvernieuwing*", "sloop*"],
        "it": ["costruzione* edilizia*", "cantiere*", "bulldozer*", "autostrada*", "miniera*",
               "estrazione* mineraria*", "escavatore*", "diga", "sviluppo* immobiliare*",
               "rigenerazione* urbana*", "demolizione*"],
        "sv": ["byggprocess*", "byggarbetsplats*", "schaktmaskin*", "motorvag*", "dagbrott*",
               "gruva*", "gruvdrift*", "gravmaskin*", "dammbyggnad*", "rivning*"],
        "no": ["bygge- og anleggsnaeringen*", "bygg og anlegg*", "byggeplass*", "byggjeplass*",
               "bulldoser*", "bulldosar*", "motorvei*", "motorveg*", "dagbrudd*", "dagbrot*",
               "bergverk*", "gruve*", "gruvedrift*", "gravemaskin*", "demning*",
               "eiendomsutvikling*", "eigedomsutvikling*", "byfornyelse*", "byfornying*",
               "riving*"],
        "da": ["byggeri*", "byggeplads*", "bulldozer*", "motorvej*", "dagbrud*", "minedrift*",
               "gravemaskine*", "daemning*", "ejendomsudvikling*", "byfornyelse*",
               "nedrivning*"],
        "hu": ["epites*", "epitesi* terulet*", "buldozer*", "autopalya*", "kobanya*",
               "banyaszat*", "markologep*", "epuletepitesi* projekt* szervezese*",
               "varosrehabilitacio*", "bontas*"],
        "tr": ["buldozer*", "erisim* kontrollu* otoyol*", "tas ocagi*", "maden*", "madencilik*",
               "ekskavator*", "baraj*", "emlak* gelistiricisi*", "kentsel* donusum*", "yikim*",
               "insaat*"],
        "sw": ["ujenzi*", "baraste* kuu", "mgodi*", "uchimbaji* madini*"],
        "tl": ["konstruksiyon*", "lugar* ng konstruksyon*", "bulldozer*", "pagmimina*"],
        "ms": ["pembinaan*", "tapak* pembinaan*", "jentolak*", "saluran* paip",
               "lebuh* raya capaian* terkawal*", "kuari*", "lombong*", "perlombongan*",
               "jengkaut*", "empangan*", "pembaharuan* semula* bandar*"],
        "id": ["konstruksi*", "buldoser*", "pipa penyalur*",
               "jalan* bebas* hambatan* terkendali*", "tambang*", "pertambangan*",
               "ekskavator*", "bendungan*", "pengembangan* real estat*",
               "pembaruan* perkotaan*", "pembongkaran*"],
        "fi": ["rakentamin*", "rakennustyom*", "puskutrakto*", "moottorit*", "louho*",
               "kaivannaistoimin*", "kaivinko*", "kiinteistokehittamin*",
               "kaupung* uudistuskohte*", "purkamin*", "kaivos*"],
        "pl": ["robot* budowla*", "tere* budow*", "spychar*", "autostra*", "kamieniol*",
               "kopaln*", "gornict*", "kopark*", "zapor* wodn*", "dzialalno* dewelopers*",
               "rozbior*"],
        "cs": ["stavb*", "stavenis*", "doze*", "dalnic*", "tezb*", "bagr", "prehra*",
               "developme*", "demoli*"],
        "ro": ["construct*", "santie*", "buldoz*", "autostra* cu acce* control*", "mineri*",
               "excavat*", "bara*", "dezvolta* imobilia*"],
        "sr": ["грађевинс* радов*", "градилиш*", "gradilis*", "булдож*", "ауто-пут",
               "povrsins* kop", "рудни*", "rudni*", "рударст*", "баге*", "бран*", "bran*",
               "предузим*", "рушењ*"],
        "ru": ["строительст*", "строительн* площад*", "бульдоз*", "трубопров*", "автомагистра*",
               "строительн* карье*", "рудни*", "горно* дело", "экскават*", "плотин*",
               "девелопме*", "ревитализац*", "снос"],
        "uk": ["будов*", "будівельн* маиданч*", "бульдоз*", "розподіль* труб*", "автомагістра*",
               "кар'єр", "копаль*", "гірнич* справ*", "екскават*", "гребл*",
               "девелопме* нерухомос*", "ревіталізац*", "знесен*"],
        "el": ["κατασκε*", "μπουλντο*", "αυτοκινητοδρομ*", "ορυχει*", "μεταλλευτι*", "εκσκαφε*",
               "φραγμ*", "κατεδαφι*"],
        "vi": ["xây dựng", "máy ủi", "đường ống", "đường cao tốc", "mỏ đá", "khai thác mỏ",
               "máy đào", "nhà phát triển bất động sản", "tái thiết đô thị", "phá dỡ"],
        "ar": ["تشييد", "ورشه بناء", "جرافه", "خط انابيب", "طريق سيار", "مقلع", "منجم", "تعدين",
               "حفاره", "تطوير عقاري", "تجديد حضري", "الهدم"],
        "he": ["בנייה", "דחפור", "כביש מהיר", "מחצבה", "כרייה", "מחפר", "פיתוח נדל\"ן",
               "התחדשות עירונית", "הריסת מבנים"],
        "fa": ["ساختوساز", "كارگاه عمراني", "بولدوزر", "ازادراه", "معدن سنگ", "معدنكاري",
               "بيل هيدروليكي", "توسعه املاك و مستغلات"],
        "ur": ["تعمير", "بلڈوزر", "محرك راستہ", "كان كني", "ايكسكاويٹر", "پراپرٹي ڈيولپر",
               "انہدام"],
        "hi": ["निर्माण", "पाइपलाइन", "खादान", "खनिकर्म", "उत्खनक", "बाँध"],
        "bn": ["নির্মাণ", "বুলডোজার", "নিয়ন্ত্রিত-প্রবেশযোগ্য মহাসড়ক", "বাঁধ",
               "ভূসম্পত্তি উন্নয়ন"],
        "ta": ["கட்டுமானம்", "இடிப்புந்து", "சுரங்கத் தொழில்", "அகழ்பொறி", "கட்டிடத் தகர்ப்பு"],
        "te": ["నిర్మాణం", "క్వారీ", "త్రవ్వకాలు", "ఆనకట్ట"],
        "mr": ["बांधकाम", "नियंत्रित-प्रवेश महामार्ग", "उत्खनक"],
        "th": ["การก่อสร้าง", "ทางด่วน", "การทําเหมืองแร่", "รถขุดไฮดรอลิก", "เขื่อน",
               "โครงการพัฒนาอสังหาริมทรัพย์"],
        "ja": ["建設現場", "ブルドーザー", "パイプライン", "高速道路", "採石場", "鉱山", "採鉱", "油圧ショベル", "ダム", "不動産開発",
               "都市更新"],
        "ko": ["건설", "불도저", "파이프라인", "고속도로", "채석장", "광산", "광업", "굴착기", "부동산 개발업자", "도시 재개발",
               "철거"],
        "zh": ["建筑施工", "建築施工", "建筑工地", "推土機", "推土机", "管道", "高速公路", "沙石场", "沙石場", "礦區", "矿区",
               "采矿业", "採礦業", "挖土機", "挖掘机", "水坝", "水壩", "房地产开发", "房地產開發", "市區更新", "市区重建", "都市更新",
               "拆除"],
        "ml": ["ബുൾഡോസർ", "ക്വാറി", "അണക്കെട്ട്"],
        "am": ["ማአድን"],
    },
    "desecration": {
        "es": ["vandalismo*", "profanacion*", "saqueo* de tumbas*", "saqueo*", "hurto*"],
        "pt": ["vandalismo*", "profanacao*", "roubo* de tumulos*", "pilhagem*", "furto*"],
        "fr": ["vandalisme*", "profanation*", "pillage* de tombe*", "pillage*"],
        "de": ["vandalismus*", "entweihung*", "grabraub*", "plunderung*", "diebstahl*"],
        "nl": ["vandalisme*", "grafroof*", "plundering*", "diefstal*"],
        "it": ["vandalismo*", "dissacrazione*", "saccheggio*", "furto*"],
        "sv": ["vandalism*", "gravplundring*", "plundring*", "stold*"],
        "no": ["haerverk*", "gravplyndring*", "plyndring*", "tyveri*", "tjuveri*"],
        "da": ["haervaerk*", "plyndring*", "tyveri*"],
        "hu": ["rongalas*", "zsakmanyolas*", "lopas*"],
        "tr": ["vandallik*", "ganimet*", "hirsizlik*"],
        "ms": ["laku musnah*", "penjarahan*"],
        "id": ["vandalisme*", "penodaan*", "perampokan* makam*", "penjarahan*", "pencurian*"],
        "fi": ["ilkival*", "desakralisaat*", "haudanryos*", "ryoste*", "varkau*"],
        "pl": ["wandali*", "profanac*", "hien* cmentar*", "szabe*", "kradzi*"],
        "cs": ["vandalism*", "znesvece*", "rabova*", "krade*"],
        "ro": ["vandali*", "profana*", "profana* de mormin*", "furt"],
        "sr": ["вандализ*", "skrnavljen*", "пљачк*", "крађ*"],
        "ru": ["вандали*", "профанац*", "разграблен* моги*", "мародерст*", "краж*"],
        "uk": ["вандалі*", "профанац*", "пограбуван* моги*", "мародерст*", "крадіж*"],
        "el": ["βανδαλισμ*", "τυμβωρυχ*", "λαφυρ*", "κλοπ*"],
        "vi": ["cướp bóc", "trộm cắp"],
        "ar": ["تخريب", "نهب القبور", "سرقه"],
        "he": ["ונדליזם", "שוד קברים", "ביזה", "גנבה"],
        "fa": ["ونداليسم", "غارت", "دزدي"],
        "ur": ["ونداليت", "چوري"],
        "hi": ["लूटपाट"],
        "ml": ["നശീകരണം", "മോഷണം"],
        "th": ["การฉกชิงทรัพย์", "โจรกรรม"],
        "ja": ["ヴァンダリズム", "盗掘", "略奪", "窃盗"],
        "ko": ["반달리즘", "신성 훼손", "도굴", "약탈", "절도"],
        "zh": ["亵渎", "盜墓", "掠奪", "偷竊", "偷窃"],
        "ta": ["சூறையாடல்", "திருட்டு"],
        "sw": ["wizi"],
        "tl": ["pagnanakaw*"],
        "bn": ["চৌর্যবৃত্তি"],
        "te": ["దొంగతనం"],
    },
    "institution": {
        "es": ["museo*", "universidad*", "anatomia*", "conservador* de museo*"],
        "pt": ["museu*", "universidade*", "anatomia*", "curador*"],
        "fr": ["musee*", "universite*", "anatomie*",
               "conservateur* ou conservatrice* de musee*"],
        "de": ["museum*", "universitat*", "anatomie*", "kurator*"],
        "nl": ["museum*", "universiteit*", "anatomie*", "conservator*"],
        "it": ["museo*", "universita*", "anatomia*", "conservatore* di museo*"],
        "sv": ["museum*", "universitet*", "anatomi*"],
        "no": ["museum*", "universitet*", "anatomi*"],
        "da": ["museum*", "universitet*", "anatomi*", "museumsinspektor*"],
        "hu": ["muzeum*", "egyetem*", "anatomia*", "kurator*"],
        "tr": ["muze", "universite*", "anatomi*", "kurator*"],
        "sw": ["makumbusho*", "chuo kikuu*", "anatomia*"],
        "tl": ["museo*", "pamantasan*", "anatomiya*", "curator*"],
        "ms": ["muzium*", "universiti*", "kaji bina tubuh*", "kurator*"],
        "id": ["museum*", "universitas*", "anatomi*", "kurator*"],
        "fi": ["muse*", "yliopis*", "anatom*", "kuraatto*"],
        "pl": ["muzeu*", "uniwersyt*", "anatom*"],
        "cs": ["muzeu*", "univerzi*", "anatom*", "kurato* sbirk*"],
        "ro": ["muze*", "universita*", "anatom*", "curato* de muze*"],
        "sr": ["музе*", "универзит*", "univerzit*", "анатоми*", "кусто*", "kusto*"],
        "ru": ["музе*", "университ*", "анатом*"],
        "uk": ["музе*", "університ*", "анатом*"],
        "el": ["μουσει*", "πανεπιστημ*", "ανατομ*", "εφορο*"],
        "vi": ["bảo tàng", "viện đại học", "giải phẫu học", "người giám tuyển", "đại học"],
        "ar": ["متحف", "جامعه", "امين متحف"],
        "he": ["מוזיאון", "אוניברסיטה", "אנטומיה"],
        "fa": ["موزه", "دانشگاه", "كالبدشناسي", "نمايشگاهگردان"],
        "ur": ["عجايب گھر", "جامعہ", "تشريح", "كيوريٹر"],
        "hi": ["संग्रहालय", "विश्वविद्यालय", "शरीररचना-विज्ञान", "क्यूरेटर"],
        "bn": ["জাদুঘর", "বিশ্ববিদ্যালয়", "শারীরস্থান", "সংগ্রহ তত্ত্বাবধায়ক"],
        "ta": ["அருங்காட்சியகம்", "பல்கலைக்கழகம்", "உடற்கூற்றியல்", "அருங்காட்சியகக் காப்பாளர்"],
        "te": ["సంగ్రహాలయం", "విశ్వవిద్యాలయం", "శరీర నిర్మాణ శాస్త్రము"],
        "ml": ["സംഗ്രഹാലയം", "സർവ്വകലാശാല", "ശരീരശാസ്ത്രം"],
        "mr": ["संग्रहालय", "विद्यापीठ", "शरीररचनाशास्त्र"],
        "am": ["ቤተ መዘክር", "ዩኒቨርሲቲ", "አናቶሚ"],
        "th": ["พิพิธภัณฑสถาน", "มหาวิทยาลัย", "กายวิภาคศาสตร์", "ภัณฑารักษ์"],
        "ja": ["博物館", "大学", "解剖学", "キュレーター"],
        "ko": ["박물관", "대학", "해부학", "학예사"],
        "zh": ["博物館", "博物馆", "大學", "大学", "解剖学", "解剖學", "策展人"],
    },
}

_TOPIC_SPACED = set("en es pt fr de nl it sv no da hu tr sw tl ms id fi pl cs ro sr ru "
                    "uk el vi".split())
_TOPIC_ORDER = ("opposition", "trade", "redress", "conflict", "development",
                "desecration", "institution")


def _topic_rx(term, lang):
    fold = _keep if lang == "vi" else _fold
    if term.startswith("~"):
        return re.compile(re.escape(fold(term[1:])))
    if lang not in _TOPIC_SPACED:
        return re.compile(re.escape(fold(term)))
    words = [re.escape(fold(w.rstrip("*"))) + (r"\w*" if w.endswith("*") else "")
             for w in term.split()]
    return re.compile(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)")


_TOPIC_LANG_C = {name: {lang: [_topic_rx(t, lang) for t in terms]
                        for lang, terms in by_lang.items()}
                 for name, by_lang in _TOPIC_BY_LANG.items()}


def _has(text, terms):
    return any(x in text for x in terms)


def _has_lang(name, lang, folded, kept):
    t = kept if lang == "vi" else folded
    return any(rx.search(t) for rx in _TOPIC_LANG_C.get(name, {}).get(lang, ()))


def _topic(text):
    t = _fold(text)
    for name, terms in _TOPIC_RULES:
        if not _has(t, terms):
            continue
        if name == "opposition":
            # needs a named objector AND ancestors at stake, or it is not this
            # topic -- otherwise every planning dispute lands here
            if not (_has(t, _OBJECTOR_TERMS) and _has(t, _ANCESTOR_TERMS)):
                continue
        return name
    # Round 11: the same question in the language the story is written in. A story
    # is only on the wire because it matched a remains or burial word, so ancestors
    # are already at stake; "opposition" still needs a named Indigenous party.
    k = _keep(text)
    for lang in langs_matched(text):
        if lang == "en":
            continue
        for name in _TOPIC_ORDER:
            if not _has_lang(name, lang, t, k):
                continue
            if name == "opposition" and not _has_lang("objector", lang, t, k):
                continue
            return name
    return "other"


# ---------------------------------------------------------------------------
# GEO-TAGGING
# ---------------------------------------------------------------------------
_COUNTRY = {
 "US": ["united states", "u.s.", "usa", "american"], "CA": ["canada", "canadian"],
 "MX": ["mexico", "mexican"], "GT": ["guatemala"], "SV": ["el salvador"],
 "HN": ["honduras"], "NI": ["nicaragua"], "CR": ["costa rica"], "PA": ["panama"],
 "CO": ["colombia", "colombian"], "VE": ["venezuela"], "EC": ["ecuador"],
 "PE": ["peru", "peruvian"], "BO": ["bolivia"], "CL": ["chile", "chilean"],
 "AR": ["argentina", "argentine", "argentinian"], "UY": ["uruguay"],
 "PY": ["paraguay"], "BR": ["brazil", "brazilian"], "CU": ["cuba"],
 "DO": ["dominican republic"], "HT": ["haiti"], "JM": ["jamaica"],
 "GB": ["united kingdom", "britain", "british", "england", "scotland", "wales",
        "northern ireland"], "IE": ["ireland", "irish"],
 "FR": ["france", "french"], "DE": ["germany", "german"], "ES": ["spain", "spanish"],
 "PT": ["portugal", "portuguese"], "IT": ["italy", "italian"],
 "NL": ["netherlands", "dutch"], "BE": ["belgium", "belgian"],
 "SE": ["sweden", "swedish"], "NO": ["norway", "norwegian"], "FI": ["finland"],
 "DK": ["denmark", "danish"], "IS": ["iceland"], "PL": ["poland", "polish"],
 "CZ": ["czech"], "SK": ["slovakia"], "AT": ["austria", "austrian"],
 "CH": ["switzerland", "swiss"], "GR": ["greece", "greek"], "RO": ["romania"],
 "HU": ["hungary"], "BG": ["bulgaria"], "HR": ["croatia"], "SI": ["slovenia"],
 "RS": ["serbia"], "BA": ["bosnia", "herzegovina"], "ME": ["montenegro"],
 "MK": ["north macedonia"], "AL": ["albania"], "XK": ["kosovo"],
 "UA": ["ukraine", "ukrainian"], "RU": ["russia", "russian"], "BY": ["belarus"],
 "LT": ["lithuania"], "LV": ["latvia"], "EE": ["estonia"], "MD": ["moldova"],
 "TR": ["turkey", "turkish", "turkiye"], "CY": ["cyprus"],
 "IL": ["israel", "israeli"], "PS": ["palestine", "palestinian", "gaza", "west bank"],
 "LB": ["lebanon"], "SY": ["syria", "syrian"], "IQ": ["iraq", "iraqi"],
 "IR": ["iran", "iranian"], "JO": ["jordan"], "SA": ["saudi arabia"],
 "AE": ["united arab emirates", "uae"], "YE": ["yemen"], "OM": ["oman"],
 "KW": ["kuwait"], "QA": ["qatar"], "AM": ["armenia"], "AZ": ["azerbaijan"],
 "GE": ["georgia"], "AF": ["afghanistan"], "PK": ["pakistan"],
 "IN": ["india", "indian"], "BD": ["bangladesh"], "NP": ["nepal"],
 "LK": ["sri lanka"], "CN": ["china", "chinese"], "TW": ["taiwan"],
 "JP": ["japan", "japanese"], "KR": ["south korea", "korean"],
 "KP": ["north korea"], "MN": ["mongolia"], "KZ": ["kazakhstan"],
 "UZ": ["uzbekistan"], "ID": ["indonesia", "indonesian"], "MY": ["malaysia"],
 "SG": ["singapore"], "TH": ["thailand", "thai"], "VN": ["vietnam", "vietnamese"],
 "KH": ["cambodia", "cambodian"], "LA": ["laos"], "MM": ["myanmar", "burma"],
 "PH": ["philippines", "filipino"], "TL": ["timor"],
 "AU": ["australia", "australian"], "NZ": ["new zealand", "aotearoa"],
 "PG": ["papua new guinea"], "FJ": ["fiji"], "SB": ["solomon islands"],
 "VU": ["vanuatu"], "NC": ["new caledonia"], "PF": ["french polynesia"],
 "ZA": ["south africa", "south african"], "NA": ["namibia"], "BW": ["botswana"],
 "ZW": ["zimbabwe"], "ZM": ["zambia"], "MZ": ["mozambique"], "AO": ["angola"],
 "MW": ["malawi"], "TZ": ["tanzania"], "KE": ["kenya", "kenyan"],
 "UG": ["uganda"], "RW": ["rwanda", "rwandan"], "BI": ["burundi"],
 "ET": ["ethiopia"], "ER": ["eritrea"], "SO": ["somalia"], "SS": ["south sudan"],
 "SD": ["sudan", "sudanese"], "TD": ["chad"], "NE": ["niger"],
 "NG": ["nigeria", "nigerian"], "GH": ["ghana"], "CI": ["ivory coast",
 "cote d'ivoire"], "SN": ["senegal"], "ML": ["mali"], "BF": ["burkina faso"],
 "GN": ["guinea"], "SL": ["sierra leone"], "LR": ["liberia"], "CM": ["cameroon"],
 "CD": ["democratic republic of congo", "drc"], "CG": ["republic of congo"],
 "GA": ["gabon"], "CF": ["central african republic"], "MG": ["madagascar"],
 "MA": ["morocco", "moroccan"], "DZ": ["algeria"], "TN": ["tunisia"],
 "LY": ["libya"], "EG": ["egypt", "egyptian"],
}
# Country names in the languages the wire reads. Before round 9 only English names
# were here, so most non-English stories carried no country at all (326 of 410).
# Latin-script stems ending in "*" match the start of a word ("polsk*" finds
# "polska", "polskie"); other scripts match anywhere unless written as a pattern
# with "re:". Arabic "مصر" (Egypt) needs a pattern: the same letters begin
# "مصرع" (death) and "مصرف" (bank).
_COUNTRY_NATIVE = {
 "ES": ["espana"], "US": ["estados unidos", "etats-unis", "美国", "美國", "미국"],
 "BR": ["brasil"], "DE": ["deutschland", "allemagne", "alemania", "niemc*", "duitsland",
        "germania", "tyskland", "ドイツ", "德国", "德國", "독일"],
 "AT": ["osterreich"], "CH": ["schweiz", "suisse", "svizzera"], "IT": ["italia"],
 "NL": ["nederland"], "BE": ["belgie", "belgique"], "PL": ["polsk*", "polsce", "pologne"],
 "FR": ["frankreich", "francia"], "MA": ["maroc", "marruecos", "re:(?<!\\w)[وبل]?المغرب"],
 "DZ": ["algerie", "الجزائر"], "TN": ["تونس"], "LY": ["ليبيا"],
 "SE": ["sverige"], "NO": ["norge"], "DK": ["danmark"], "FI": ["suomi", "suomen"],
 "CZ": ["cesk*", "cesko"], "HU": ["magyarorszag*"], "RS": ["srbij*", "србиј"],
 "BA": ["bosn*", "босн"], "XK": ["kosov*", "косов"], "HR": ["hrvatsk*"],
 "RU": ["росси", "росія", "росії", "россия"], "UA": ["украин", "україн"],
 "BY": ["беларус", "білорус"], "GR": ["ελλαδ"], "CY": ["κυπρ"],
 "TR": ["turkiye"], "JP": ["日本", "일본"], "KR": ["韓国", "韩国", "韓國", "한국"],
 "KP": ["北朝鮮", "朝鲜", "북한"], "CN": ["中国", "中國", "중국"], "TW": ["台湾", "台灣", "대만"],
 "IL": ["ישראל", "اسرائيل"], "PS": ["עזה", "غزه", "فلسطين", "الضفه الغربيه"],
 "LB": ["לבנון", "لبنان"], "EG": ["re:(?<!\\w)[وبل]?مصر(?![\\u0621-\\u064A])", "مصري"],
 "SY": ["سوريا", "سوريه", "السوري"], "IQ": ["العراق", "عراق"], "YE": ["اليمن"],
 "SD": ["السودان"], "JO": ["الاردن"], "SA": ["السعوديه"], "IR": ["ايران"],
 "AF": ["افغانستان"], "PK": ["پاكستان", "पाकिस्तान"],
 "IN": ["भारत", "ভারত", "இந்தியா", "భారత", "ഇന്ത്യ", "بھارت"],
 "BD": ["বাংলাদেশ", "बांग्लादेश"], "NP": ["नेपाल"], "LK": ["இலங்கை", "శ్రీలంక", "யாழ்ப்பாண"],
 "ET": ["ኢትዮጵያ", "ትግራይ"], "VN": ["viet nam"], "TH": ["ไทย"], "KH": ["กัมพูชา", "campuchia"],
 "MM": ["เมียนมา", "พม่า"], "PH": ["pilipinas"],
}


def _native_rx(pat):
    if pat.startswith("re:"):
        return re.compile(pat[3:])
    if re.match(r"^[a-z .\-]+\*?$", pat):
        star = pat.endswith("*")
        return re.compile(r"(?<![a-z])" + re.escape(pat.rstrip("*"))
                          + ("" if star else r"(?![a-z])"))
    return re.compile(re.escape(_fold(pat)))


_COUNTRY_NATIVE_RX = {iso: [_native_rx(p) for p in pats]
                      for iso, pats in _COUNTRY_NATIVE.items()}

_GLOBAL_HINT = ["united nations", " un ", "unesco", "european union", "icmp",
                "international criminal court", "worldwide", "global"]

# Subnational regions worth resolving: federations and the places where burial
# fights are routinely datelined by state or province.
_REGION = {
 "US": ["alabama", "alaska", "arizona", "arkansas", "california", "colorado",
        "connecticut", "delaware", "florida", "georgia", "hawaii", "idaho",
        "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine",
        "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
        "missouri", "montana", "nebraska", "nevada", "new hampshire", "new jersey",
        "new mexico", "new york", "north carolina", "north dakota", "ohio",
        "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina",
        "south dakota", "tennessee", "texas", "utah", "vermont", "virginia",
        "washington", "west virginia", "wisconsin", "wyoming"],
 "CA": ["ontario", "quebec", "british columbia", "alberta", "manitoba",
        "saskatchewan", "nova scotia", "new brunswick", "newfoundland",
        "prince edward island", "yukon", "nunavut", "northwest territories"],
 "AU": ["new south wales", "victoria", "queensland", "western australia",
        "south australia", "tasmania", "northern territory",
        "australian capital territory"],
 "MX": ["jalisco", "veracruz", "guerrero", "michoacan", "tamaulipas", "sinaloa",
        "chihuahua", "coahuila", "nuevo leon", "sonora", "oaxaca", "chiapas",
        "guanajuato", "zacatecas", "durango", "colima", "morelos", "puebla"],
 "BR": ["amazonas", "para", "mato grosso", "bahia", "minas gerais", "sao paulo",
        "rio de janeiro", "parana", "pernambuco", "maranhao", "roraima", "acre"],
 "ES": ["andalusia", "andalucia", "catalonia", "cataluna", "galicia",
        "castile and leon", "castilla y leon", "extremadura", "aragon",
        "valencia", "basque country", "navarre", "asturias", "cantabria",
        "la rioja", "murcia", "madrid", "castilla-la mancha", "balearic",
        "canary islands"],
 "GB": ["england", "scotland", "wales", "northern ireland"],
 "DE": ["bavaria", "saxony", "brandenburg", "hesse", "thuringia",
        "north rhine-westphalia", "lower saxony", "baden-wurttemberg",
        "mecklenburg", "schleswig-holstein", "rhineland-palatinate", "saarland"],
 "IN": ["kerala", "tamil nadu", "karnataka", "maharashtra", "gujarat", "rajasthan",
        "uttar pradesh", "bihar", "west bengal", "odisha", "assam", "punjab",
        "madhya pradesh", "jharkhand", "chhattisgarh", "telangana",
        "andhra pradesh", "kashmir"],
 "ZA": ["gauteng", "kwazulu-natal", "western cape", "eastern cape", "limpopo",
        "mpumalanga", "free state", "north west", "northern cape"],
 "AR": ["buenos aires", "cordoba", "santa fe", "mendoza", "salta", "jujuy",
        "tucuman", "chaco", "neuquen", "chubut", "santa cruz"],
 "NZ": ["auckland", "wellington", "canterbury", "otago", "waikato",
        "bay of plenty", "northland", "hawke's bay", "taranaki", "southland"],
}
# Canonical display name per matched alias. This is not cosmetic: the map keys its
# region filter on this string, so "Andalucia" and "Andalusia" resolving to two
# different regions would split one place into two. Every local-language spelling
# in _REGION must fold to the same canonical name as its English form.
_TITLECASE_FIX = {"new south wales": "New South Wales", "kwazulu-natal": "KwaZulu-Natal",
                  "north rhine-westphalia": "North Rhine-Westphalia",
                  "hawke's bay": "Hawke's Bay", "cote d'ivoire": "Côte d'Ivoire",
                  "castilla-la mancha": "Castilla-La Mancha",
                  "andalucia": "Andalusia", "andalusia": "Andalusia",
                  "cataluna": "Catalonia", "catalonia": "Catalonia",
                  "castilla y leon": "Castile and León",
                  "castile and leon": "Castile and León",
                  "balearic": "Balearic Islands", "michoacan": "Michoacán",
                  "nuevo leon": "Nuevo León", "para": "Pará",
                  "maranhao": "Maranhão", "sao paulo": "São Paulo",
                  "parana": "Paraná", "tucuman": "Tucumán",
                  "neuquen": "Neuquén", "cordoba": "Córdoba",
                  "baden-wurttemberg": "Baden-Württemberg",
                  "northwest territories": "Northwest Territories",
                  "prince edward island": "Prince Edward Island",
                  "australian capital territory": "Australian Capital Territory",
                  "bay of plenty": "Bay of Plenty"}


def _titlecase(s):
    return _TITLECASE_FIX.get(s, " ".join(w.capitalize() for w in s.split()))


def _word_in(needle, hay):
    return re.search(r"(?<![a-z])" + re.escape(needle) + r"(?![a-z])", hay) is not None


def _geo_tag(text):
    """-> (iso2 or None, region or ''). Region is matched first so a state name
    also resolves its country. Ambiguity resolves to nothing rather than a guess."""
    t = _fold(text)
    for iso, regions in _REGION.items():
        for r in regions:
            if _word_in(r, t):
                return iso, _titlecase(r)
    hits = []
    for iso, aliases in _COUNTRY.items():
        if any(_word_in(a.strip(), t) for a in aliases):
            hits.append(iso)
    for iso, rxs in _COUNTRY_NATIVE_RX.items():
        if iso not in hits and any(r.search(t) for r in rxs):
            hits.append(iso)
    if len(hits) == 1:
        return hits[0], ""
    if not hits and any(g in t for g in _GLOBAL_HINT):
        return None, ""
    if len(hits) > 1:
        return hits[0], ""          # first match wins; the map shows the country only
    return None, ""


# ---------------------------------------------------------------------------
# TRANSPORTS
# ---------------------------------------------------------------------------
def _http(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


_TAG_RE = re.compile(r"<[^>]+>")


def clean(s):
    return _TAG_RE.sub("", html.unescape(str(s or ""))).strip()


def _parse_rss(raw):
    """Minimal RSS/Atom reader for when feedparser is unavailable."""
    out = []
    for m in re.finditer(r"<(item|entry)\b.*?</\1>", raw, re.S | re.I):
        blk = m.group(0)

        def pick(*tags):
            for tg in tags:
                mm = re.search(r"<%s[^>]*>(.*?)</%s>" % (tg, tg), blk, re.S | re.I)
                if mm:
                    return clean(mm.group(1))
                mm = re.search(r'<%s[^>]*href="([^"]+)"' % tg, blk, re.I)
                if mm:
                    return mm.group(1)
            return ""
        out.append({"title": pick("title"), "link": pick("link", "id"),
                    "summary": pick("description", "summary", "content"),
                    "published": pick("pubDate", "published", "updated")})
    return out


def _feed_items(url, retries=0):
    """Fetch and parse a feed. Each item carries the feed's declared language as
    _chlang. On a refusal (429, 503) or timeout, wait and try again `retries` times."""
    raw = None
    for attempt in range(retries + 1):
        try:
            raw = _http(url)
            break
        except Exception as e:
            print("    feed failed: %s (%s)" % (url[:70], str(e)[:50]))
            if attempt < retries:
                time.sleep(15 * (attempt + 1))
    if raw is None:
        return []
    chlang = ""
    m = re.search(rb"<language>\s*([A-Za-z_-]+)\s*</language>", raw[:4000])
    if m:
        chlang = m.group(1).decode("ascii", "ignore")
    items = None
    if _HAVE_FP:
        try:
            d = feedparser.parse(raw)
            items = [{"title": e.get("title", ""), "link": e.get("link", ""),
                      "summary": e.get("summary", ""),
                      "published": e.get("published", e.get("updated", "")),
                      "parsed": e.get("published_parsed") or e.get("updated_parsed")}
                     for e in (d.entries or [])]
        except Exception:
            items = None
    if items is None:
        items = _parse_rss(raw.decode("utf-8", "replace"))
    for it in items:
        it["_chlang"] = chlang
    return items


def _when(it):
    p = it.get("parsed")
    if p:
        try:
            return datetime.datetime.utcfromtimestamp(calendar.timegm(p)).date().isoformat()
        except Exception:
            pass
    s = str(it.get("published") or "")
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.search(r"(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s+(\d{4})", s)
    if m:
        mo = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
              "oct", "nov", "dec"].index(m.group(2).lower()[:3]) + 1
        return "%s-%02d-%02d" % (m.group(3), mo, int(m.group(1)))
    return ""


def _too_old(date_iso):
    if not date_iso:
        return False                 # undated items are kept; the map can filter
    try:
        d = datetime.date.fromisoformat(date_iso)
    except Exception:
        return False
    return (datetime.date.today() - d).days > MAX_AGE_DAYS


# --- Google News RSS --------------------------------------------------------
# One row per Google News edition: (label, hl, gl, ceid, query language).
# Every row was tried from the build workspace on 24 December 2026 and returned
# stories in its own language. Editions that do not exist were left out: Google
# answers Swahili, Amharic, Persian and Urdu requests with an English feed, and a
# Danish request with the Norwegian one. The English editions for Ethiopia and
# Pakistan returned the same stories as other editions (a run kept 1 and 3 of
# 100), and the Danish row kept none, so all three were removed in round 9.
# Danish words stay in ALLOW for stories that arrive through GDELT.
# Filipino has no edition of its own, but a Filipino query on the Philippine
# edition returns Filipino-language stories, so it runs as its own row.
_GNEWS_EDITIONS = [
    # English
    ("US", "en-US", "US", "US:en", "en"), ("GB", "en-GB", "GB", "GB:en", "en"),
    ("CA", "en-CA", "CA", "CA:en", "en"), ("AU", "en-AU", "AU", "AU:en", "en"),
    ("NZ", "en-NZ", "NZ", "NZ:en", "en"), ("IE", "en-IE", "IE", "IE:en", "en"),
    ("ZA", "en-ZA", "ZA", "ZA:en", "en"), ("IN", "en-IN", "IN", "IN:en", "en"),
    ("PH", "en-PH", "PH", "PH:en", "en"), ("KE", "en-KE", "KE", "KE:en", "en"),
    ("NG", "en-NG", "NG", "NG:en", "en"), ("GH", "en-GH", "GH", "GH:en", "en"),
    ("TZ", "en-TZ", "TZ", "TZ:en", "en"), ("UG", "en-UG", "UG", "UG:en", "en"),
    ("ZW", "en-ZW", "ZW", "ZW:en", "en"), ("BW", "en-BW", "BW", "BW:en", "en"),
    ("NA", "en-NA", "NA", "NA:en", "en"), ("SG", "en-SG", "SG", "SG:en", "en"),
    ("MY", "en-MY", "MY", "MY:en", "en"),
    # Spanish, Portuguese
    ("MX", "es-419", "MX", "MX:es-419", "es"), ("ES", "es", "ES", "ES:es", "es"),
    ("AR", "es-419", "AR", "AR:es-419", "es"), ("CO", "es-419", "CO", "CO:es-419", "es"),
    ("CL", "es-419", "CL", "CL:es-419", "es"), ("PE", "es-419", "PE", "PE:es-419", "es"),
    ("GT", "es-419", "GT", "GT:es-419", "es"),
    ("BR", "pt-BR", "BR", "BR:pt-419", "pt"), ("PT", "pt-PT", "PT", "PT:pt-150", "pt"),
    # Rest of Europe
    ("FR", "fr", "FR", "FR:fr", "fr"), ("DE", "de", "DE", "DE:de", "de"),
    ("AT", "de", "AT", "AT:de", "de"), ("CH", "de", "CH", "CH:de", "de"),
    ("IT", "it", "IT", "IT:it", "it"), ("NL", "nl", "NL", "NL:nl", "nl"),
    ("BE", "nl", "BE", "BE:nl", "nl"), ("PL", "pl", "PL", "PL:pl", "pl"),
    ("CZ", "cs", "CZ", "CZ:cs", "cs"), ("HU", "hu", "HU", "HU:hu", "hu"),
    ("RO", "ro", "RO", "RO:ro", "ro"), ("RS", "sr", "RS", "RS:sr", "sr"),
    ("GR", "el", "GR", "GR:el", "el"), ("SE", "sv", "SE", "SE:sv", "sv"),
    ("NO", "no", "NO", "NO:no", "no"), ("FI", "fi", "FI", "FI:fi", "fi"),
    ("UA", "uk", "UA", "UA:uk", "uk"),
    ("RU", "ru", "RU", "RU:ru", "ru"), ("TR", "tr", "TR", "TR:tr", "tr"),
    # Middle East
    ("IL", "he", "IL", "IL:he", "he"), ("EG", "ar", "EG", "EG:ar", "ar"),
    ("SA", "ar", "SA", "SA:ar", "ar"), ("AE", "ar", "AE", "AE:ar", "ar"),
    ("LB", "ar", "LB", "LB:ar", "ar"),
    # South Asia
    ("IN-hi", "hi", "IN", "IN:hi", "hi"), ("IN-bn", "bn", "IN", "IN:bn", "bn"),
    ("BD", "bn", "BD", "BD:bn", "bn"), ("IN-ta", "ta", "IN", "IN:ta", "ta"),
    ("IN-te", "te", "IN", "IN:te", "te"), ("IN-ml", "ml", "IN", "IN:ml", "ml"),
    ("IN-mr", "mr", "IN", "IN:mr", "mr"),
    # East and Southeast Asia
    ("CN", "zh-CN", "CN", "CN:zh-Hans", "zh"), ("TW", "zh-TW", "TW", "TW:zh-Hant", "zh"),
    ("HK", "zh-HK", "HK", "HK:zh-Hant", "zh"), ("JP", "ja", "JP", "JP:ja", "ja"),
    ("KR", "ko", "KR", "KR:ko", "ko"), ("VN", "vi", "VN", "VN:vi", "vi"),
    ("TH", "th", "TH", "TH:th", "th"), ("ID", "id", "ID", "ID:id", "id"),
    ("MY-ms", "ms", "MY", "MY:ms", "ms"), ("PH-fil", "fil", "PH", "PH:fil", "tl"),
]
# Query per language. Kept short: Google News drops long boolean strings.
# Words that pull in a different subject were left out of the query even where
# they stay in ALLOW: Marathi "सांगाडा" alone also means a steel frame, Japanese
# "墓地" alone brings city notices about cemetery plots.
_GNEWS_Q = {
    "en": '("human remains" OR "burial ground" OR "mass grave" OR repatriation OR exhumation)',
    "es": '("restos humanos" OR "fosa comun" OR exhumacion OR cementerio)',
    "pt": '("restos mortais" OR "vala comum" OR exumacao OR cemiterio OR ossada)',
    "fr": '("restes humains" OR "fosse commune" OR exhumation OR sepulture)',
    "de": '("menschliche Überreste" OR Massengrab OR Exhumierung OR Gräberfeld)',
    "it": '("resti umani" OR "fossa comune" OR esumazione OR cimitero)',
    "nl": '("menselijke resten" OR massagraf OR opgraving OR begraafplaats)',
    "pl": '("szczątki ludzkie" OR "masowy grób" OR ekshumacja OR cmentarz)',
    "cs": '("lidské ostatky" OR "hromadný hrob" OR exhumace OR kostry)',
    "hu": '("emberi maradványok" OR tömegsír OR exhumálás OR csontváz)',
    "ro": '("rămășițe umane" OR "groapă comună" OR exhumare OR osemintele)',
    "sr": '("posmrtni ostaci" OR "masovna grobnica" OR ekshumacija OR "посмртни остаци" OR ексхумација)',
    "uk": '("людські останки" OR "масове поховання" OR ексгумація OR перепоховання OR останки)',
    "ru": '("человеческие останки" OR "массовое захоронение" OR эксгумация OR перезахоронение OR останки)',
    "tr": '("insan kalıntıları" OR "insan kemikleri" OR "toplu mezar" OR mezarlık)',
    "el": '("ανθρώπινα λείψανα" OR "ομαδικός τάφος" OR εκταφή OR οστά)',
    "sv": '("mänskliga kvarlevor" OR massgrav OR gravplats OR gravfält)',
    "no": '("menneskelige levninger" OR massegrav OR kirkegård OR skjelett)',
    "da": '("menneskelige rester" OR massegrav OR kirkegård OR knogler)',
    "fi": '("ihmisen jäänteet" OR joukkohauta OR luuranko OR jäänteet)',
    "id": '("kerangka manusia" OR "kuburan massal" OR pemakaman OR ekshumasi)',
    "ms": '("rangka manusia" OR "tanah perkuburan" OR kubur OR "tulang manusia")',
    "tl": '("mga labi" OR sementeryo OR libingan OR kalansay)',
    "ja": '(人骨 OR 遺骨 OR 集団墓地 OR 改葬 OR 埋葬)',
    "ko": '("유해 발굴" OR 유해발굴 OR 유골 OR 암매장 OR "유해 봉환")',
    "zh": '(遗骸 OR 遺骸 OR 遗骨 OR 遺骨 OR 万人坑 OR 萬人坑 OR 尸骨 OR 屍骨)',
    "vi": '("hài cốt" OR "mộ tập thể" OR "cải táng" OR "quy tập")',
    "th": '(โครงกระดูก OR กระดูกมนุษย์ OR หลุมศพ OR ขุดศพ)',
    "he": '("עצמות אדם" OR "קבר אחים" OR "בית קברות" OR "מערת קבורה" OR "שרידי אדם")',
    "ar": '(رفات OR "مقبرة جماعية" OR "مقابر جماعية" OR "عظام بشرية" OR "نبش القبور")',
    "hi": '("मानव अवशेष" OR कंकाल OR "सामूहिक कब्र" OR कब्रिस्तान)',
    "bn": '(কঙ্কাল OR গণকবর OR কবরস্থান OR দেহাবশেষ)',
    "ta": '(எலும்புக்கூடு OR புதைகுழி OR "மனித எச்சங்கள்" OR மயானம்)',
    "te": '(అస్థిపంజరం OR "సామూహిక సమాధి" OR సమాధులు OR శ్మశానం)',
    "ml": '(അസ്ഥികൂടം OR ശ്മശാനം OR കല്ലറ)',
    "mr": '("मानवी सांगाडा" OR "मानवी अवशेष" OR स्मशान OR दफनभूमी)',
}


def _norm_lang(code):
    """Feed language code -> the two-letter code the map uses."""
    c = str(code or "").strip().lower().replace("_", "-")
    c = c.split("-")[0]
    return {"iw": "he", "nb": "no", "nn": "no", "fil": "tl", "in": "id"}.get(c, c)


def _gnews(row):
    label, hl, gl, ceid, qlang = row
    q = _GNEWS_Q.get(qlang, _GNEWS_Q["en"])
    url = ("https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:%dd" % min(MAX_AGE_DAYS, 90), "hl": hl, "gl": gl,
         "ceid": ceid}))
    items = _feed_items(url, retries=2)
    if items:
        _NET["gnews_ok"] += 1
    else:
        _NET["gnews_empty"] += 1
    # Take everything the feed returns (Google gives at most 100). Until round 9
    # only the first 20 were kept, which is why no locale ever showed more.
    out = items[:PER_QUERY]
    for it in out:
        it["_qlang"] = qlang
    return out, "Google News (%s)" % label


# --- GDELT DOC 2.0 ---------------------------------------------------------
_GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
_GDELT_QUERIES = [
    '"human remains" (repatriation OR reburial OR excavation)',
    '"burial ground" (development OR construction OR permit)',
    '"mass grave" (exhumation OR forensic OR identified)',
    '"unmarked graves" (school OR survey OR search)',
    '"ancestral remains" (museum OR university OR returned)',
]
# Languages with no Google News edition of their own. GDELT searches the English
# translation of what it reads, so an English query with sourcelang: returns
# stories written in that language; ALLOW then checks the original words.
_GDELT_LANG_Q = '("mass grave" OR "human remains" OR exhumation OR reburial OR cemetery)'
_GDELT_LANGS = [("persian", "fa"), ("urdu", "ur"), ("swahili", "sw"),
                ("amharic", "am"), ("tagalog", "tl")]
_GDELT_LANGCODE = {"english": "en", "spanish": "es", "portuguese": "pt", "french": "fr",
                   "german": "de", "italian": "it", "dutch": "nl", "polish": "pl",
                   "russian": "ru", "ukrainian": "uk", "turkish": "tr", "arabic": "ar",
                   "hebrew": "he", "persian": "fa", "urdu": "ur", "hindi": "hi",
                   "bengali": "bn", "tamil": "ta", "telugu": "te", "malayalam": "ml",
                   "marathi": "mr", "swahili": "sw", "amharic": "am", "chinese": "zh",
                   "japanese": "ja", "korean": "ko", "vietnamese": "vi", "thai": "th",
                   "indonesian": "id", "malay": "ms", "tagalog": "tl", "greek": "el",
                   "czech": "cs", "hungarian": "hu", "romanian": "ro", "serbian": "sr",
                   "croatian": "hr", "bosnian": "bs", "swedish": "sv", "norwegian": "no",
                   "danish": "da", "finnish": "fi"}
# GDELT allows one request every 5 seconds. Every call in the round 8 runs was
# refused (429) because they came 1 second apart.
_GDELT_GAP = 6.0


def _gdelt(query, days=30, maxrec=75):
    url = _GDELT + "?" + urllib.parse.urlencode(
        {"query": query, "mode": "ArtList", "format": "json",
         "maxrecords": maxrec, "timespan": "%dd" % days, "sort": "DateDesc"})
    data = None
    # Round 11: GDELT is up but answers 429 to about half of all calls, from GitHub
    # and elsewhere, however far apart they are. Five tries, waiting 15, 30, 45, 60 s.
    for attempt in range(5):
        try:
            raw = _http(url, timeout=45)
            data = json.loads(raw.decode("utf-8", "replace"))
            break
        except Exception as e:
            print("    gdelt failed: %s" % str(e)[:60])
            if attempt < 4:
                time.sleep(15 * (attempt + 1))
    if data is None:
        _NET["gdelt_fail"] += 1
        return []
    _NET["gdelt_ok"] += 1
    out = []
    for a in (data.get("articles") or []):
        sd = str(a.get("seendate") or "")
        date = "%s-%s-%s" % (sd[0:4], sd[4:6], sd[6:8]) if len(sd) >= 8 else ""
        out.append({"title": a.get("title", ""), "link": a.get("url", ""),
                    "summary": "", "published": date, "_date": date,
                    "_src": a.get("domain") or "GDELT",
                    "_chlang": _GDELT_LANGCODE.get(str(a.get("language") or "").lower(), "")})
    return out


# --- curated feeds ---------------------------------------------------------
# UNVERIFIED BY DESIGN: these are publications that cover this beat, but their RSS
# paths are not live-checked in this build. The harvester reports which returned
# nothing, and the ones that come back empty on the first real run should be
# deleted from this list rather than left in to look thorough.
# Curated feeds. The five originals are general-interest outlets that cover this
# subject occasionally; the additions below are the BODIES THAT DO THE WORK, and
# they are here for one reason -- geographic reach.
#
# Recovery of the war dead and of the disappeared happens in Papua New Guinea, the
# Philippines, Vietnam, Bosnia, Guatemala, Colombia. None of it appears in a permit
# register, because no permit regime governs it. Announcements are how it becomes
# public, so the wire is the right place for it, not the map.
#
# Checked 24 December 2026 (round 10): each feed below answered with current
# items. These are general feeds, so most runs keep nothing from them; a story is
# kept only when it matches the topic words. Removed in round 10 because they
# had no working feed: DPAA and CWGC (both refuse automated visitors, 403), ICMP
# (/feed/ sends you to the home page), IWGIA (no feed found). Hyperallergic and
# Survival International moved their feeds; the new addresses are below.
CURATED = [
    ("ProPublica", "https://www.propublica.org/feeds/propublica/main"),
    ("The Conversation", "https://theconversation.com/articles.atom"),
    ("Hyperallergic", "https://hyperallergic.com/latest/rss/"),
    ("ICIJ", "https://www.icij.org/feed/"),
    ("Anthropology News", "https://www.anthropology-news.org/feed/"),
    ("ICRC", "https://www.icrc.org/en/rss/news"),
    ("Cultural Survival", "https://www.culturalsurvival.org/rss.xml"),
    ("Survival International", "https://www.survivalinternational.org/feeds"),
]

# BBC World Service in languages that have no Google News edition, or whose
# Google edition is thin. These are general news feeds of 20-45 recent stories, so
# most runs keep nothing from them; a story on this subject is kept when one
# appears, and carried forward between runs (see main). Checked 24 December 2026:
# each answered with current stories in its language. VOA's feeds were also
# checked and have not been updated since March 2025, so they are not used.
LANG_FEEDS = [
    ("BBC Persian", "https://feeds.bbci.co.uk/persian/rss.xml", "fa"),
    ("BBC Urdu", "https://feeds.bbci.co.uk/urdu/rss.xml", "ur"),
    ("BBC Swahili", "https://feeds.bbci.co.uk/swahili/rss.xml", "sw"),
    ("BBC Amharic", "https://feeds.bbci.co.uk/amharic/rss.xml", "am"),
    ("BBC Arabic", "https://feeds.bbci.co.uk/arabic/rss.xml", "ar"),
    # Added 25 December 2026, to stand in for GDELT, whose searches in these
    # languages return almost nothing. Each answered that day with stories dated
    # 24 to 26 December, in its language. Tried and not used: ISNA, IRNA, Tasnim,
    # Dawn News Urdu, Ethiopian Reporter, Addis Admass, Addis Standard, Abante
    # (refused or did not answer); Radio Zamaneh, Radio Farda, DW Amharic, Ethiopia
    # Insider (empty feed); Tuko Swahili (last story July 2026); Bandera and
    # Pang-Masa (show business).
    ("DW Persian", "https://rss.dw.com/rdf/rss-per-all", "fa"),
    ("RFI Persian", "https://www.rfi.fr/fa/rss", "fa"),
    ("Etilaatroz (Afghanistan)", "https://www.etilaatroz.com/feed/", "fa"),
    ("Hasht-e Subh (Afghanistan)", "https://8am.media/fa/feed/", "fa"),
    ("DW Urdu", "https://rss.dw.com/rdf/rss-urd-all", "ur"),
    ("Express (Pakistan)", "https://www.express.pk/feed/", "ur"),
    ("Jang (Pakistan)", "https://jang.com.pk/rss/1/1", "ur"),
    ("Independent Urdu", "https://www.independenturdu.com/rss.xml", "ur"),
    ("DW Kiswahili", "https://rss.dw.com/rdf/rss-kis-all", "sw"),
    ("RFI Kiswahili", "https://www.rfi.fr/sw/rss", "sw"),
    ("Mwananchi (Tanzania)", "https://www.mwananchi.co.tz/mw/rss.xml", "sw"),
    ("Taifa Leo (Kenya)", "https://taifaleo.nation.co.ke/feed", "sw"),
    ("Habari Leo (Tanzania)", "https://habarileo.co.tz/feed/", "sw"),
    ("Global Publishers (Tanzania)", "https://globalpublishers.co.tz/feed/", "sw"),
    ("UN News Kiswahili", "https://news.un.org/feed/subscribe/sw/news/all/rss.xml", "sw"),
    ("Fana (Ethiopia)", "https://www.fanabc.com/feed/", "am"),
    ("Pilipino Star Ngayon", "https://www.philstar.com/rss/pilipino-star-ngayon/bansa", "tl"),
    ("Remate (Philippines)", "https://remate.ph/feed/", "tl"),
    ("Radyo Pilipinas", "https://radyopilipinas.ph/feed/", "tl"),
    ("Pinoy Weekly", "https://pinoyweekly.org/feed/", "tl"),
]


# ---------------------------------------------------------------------------
def _same_text(a, b):
    """Google's snippet is usually just the headline again plus the outlet's name.
    Leaving it out halves the file the map has to download."""
    a, b = _fold(a)[:40], _fold(b)[:40]
    return a.startswith(b[:30]) or b.startswith(a[:30])


def _pick_lang(blob, it):
    """The language a story is written in. The feed's own language wins when its
    words are in the story; then the language the query was written in; then
    whichever language's words matched. Locale is never used on its own: Google
    sends a Danish request the Norwegian feed, and a Filipino query on the
    Philippine edition brings back both Filipino and English stories."""
    found = langs_matched(blob)
    ch = _norm_lang(it.get("_chlang"))
    q = it.get("_qlang") or ""
    if ch and ch in found:
        return ch
    if q and q in found:
        return q
    if found:
        return found[0]
    return ch or q or ""


def _mk(name, it, topic_default=None):
    title = clean(it.get("title"))
    if not title:
        return None
    snippet = clean(it.get("summary"))[:280]
    blob = title + " " + snippet
    if blocked(blob) or not matches(blob):
        return None
    date = it.get("_date") or _when(it)
    if _too_old(date):
        return None
    iso, region = _geo_tag(blob)
    rec = {"name": it.get("_src") or name, "title": title[:220],
           "link": it.get("link") or "", "date": date,
           "sig": _sig(blob), "topic": topic_default or _topic(blob)}
    if snippet and not _same_text(snippet, title):
        rec["snippet"] = snippet
    lang = _pick_lang(blob, it)
    if lang:
        rec["lang"] = lang
    if iso:
        rec["iso"] = iso
    if region:
        rec["region"] = region
    return rec


def collect():
    end = time.time() + BUDGET_MIN * 60
    items, seen = [], set()

    def add(rec):
        if not rec or not rec.get("link"):
            return
        k = rec["link"].split("?")[0].rstrip("/").lower()
        if k in seen:
            return
        seen.add(k); items.append(rec)

    only = os.environ.get("WIRE_ONLY_ISO", "").strip()
    rows = [r for r in _GNEWS_EDITIONS if not only or r[0] == only]

    print("== Google News, %d editions ==" % len(rows))
    for row in rows:
        if time.time() > end:
            _flag("budget passed during Google News (stopped at %s)" % row[0]); break
        got, label = _gnews(row)
        n0 = len(items)
        for it in got:
            add(_mk(label, it))
        print("  %-7s %-26s fetched %-4d kept %d" % (row[0], label, len(got), len(items) - n0))
        time.sleep(2.0)

    print("== GDELT, %d queries + %d languages ==" % (len(_GDELT_QUERIES), len(_GDELT_LANGS)))
    gq = [(q, None) for q in _GDELT_QUERIES] + \
         [("%s sourcelang:%s" % (_GDELT_LANG_Q, name), code) for name, code in _GDELT_LANGS]
    for q, code in gq:
        if time.time() > end:
            _flag("budget passed during GDELT"); break
        n0 = len(items)
        got = _gdelt(q)
        for it in got:
            if code:
                it["_qlang"] = code
            add(_mk("GDELT", it))
        print("  %-60s fetched %-4d kept %d" % (q[-60:], len(got), len(items) - n0))
        time.sleep(_GDELT_GAP)

    print("== curated feeds, %d ==" % len(CURATED))
    for name, url in CURATED:
        if time.time() > end:
            _flag("budget passed during curated feeds"); break
        got = _feed_items(url)
        n0 = len(items)
        for it in got:
            add(_mk(name, it))
        kept = len(items) - n0
        if kept:
            _NET["feed_ok"] += 1
        else:
            _NET["feed_empty"] += 1
            _flag("curated feed kept nothing: %s -- delete it if this repeats" % name)
        print("  %-22s fetched %-4d kept %d" % (name, len(got), kept))
        time.sleep(0.8)

    print("== language feeds, %d ==" % len(LANG_FEEDS))
    for name, url, code in LANG_FEEDS:
        if time.time() > end:
            _flag("budget passed during language feeds"); break
        got = _feed_items(url, retries=1)
        n0 = len(items)
        for it in got:
            it["_qlang"] = code
            add(_mk(name, it))
        if not got:
            _flag("language feed returned nothing: %s" % name)
        print("  %-22s fetched %-4d kept %d" % (name, len(got), len(items) - n0))
        time.sleep(0.8)

    return items


def _carry_forward(items):
    """Keep stories from the last wire.json that this run did not fetch again, as
    long as they are still inside the age window and still pass ALLOW and BLOCK.
    Feeds only hold their latest stories, and GDELT is often down, so without this
    a story vanished from the map the moment it scrolled off a feed. Returns how
    many were carried."""
    if not os.path.exists(WIRE_OUT):
        return 0
    try:
        prior = json.load(open(WIRE_OUT, encoding="utf-8"))
    except Exception:
        return 0
    if not isinstance(prior, list):
        return 0
    seen = {str(r.get("link", "")).split("?")[0].rstrip("/").lower() for r in items}
    n = 0
    for r in prior:
        if not isinstance(r, dict) or not r.get("link") or not r.get("title"):
            continue
        k = str(r["link"]).split("?")[0].rstrip("/").lower()
        if k in seen or not r.get("date") or _too_old(r["date"]):
            continue
        blob = r.get("title", "") + " " + (r.get("snippet") or "")
        if blocked(blob) or not matches(blob):
            continue
        if not r.get("iso"):                 # place-tagging improved in round 9
            iso, region = _geo_tag(blob)
            if iso:
                r["iso"] = iso
                if region:
                    r["region"] = region
        if r.get("topic", "other") == "other":   # topic words grew in round 11
            r["topic"] = _topic(blob)
        if r.get("snippet") and _same_text(r["snippet"], r["title"]):
            r.pop("snippet", None)
        seen.add(k); items.append(r); n += 1
    return n


def main():
    t0 = time.time()
    items = collect()
    fresh = len(items)
    carried = _carry_forward(items)
    # newest first, high-significance ahead of low within the same day
    items.sort(key=lambda r: (r.get("date") or "", r.get("sig") or 0), reverse=True)
    # Size limit, not a judgment on content: the newest stories are kept. Google's
    # links are long and do not compress, so 4,000 stories is about 1 MB to download.
    if len(items) > MAX_ITEMS:
        print("  keeping the newest %d of %d stories" % (MAX_ITEMS, len(items)))
        del items[MAX_ITEMS:]

    # anti-wipe: never replace a healthy wire with an empty one
    if len(items) < 5 and os.path.exists(WIRE_OUT):
        try:
            prior = json.load(open(WIRE_OUT, encoding="utf-8"))
            if isinstance(prior, list) and len(prior) > len(items):
                print("wire thin (%d) < existing (%d) -- keeping existing wire.json"
                      % (len(items), len(prior)))
                return
        except Exception:
            pass

    with open(WIRE_OUT, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, separators=(",", ":"))

    by_iso, by_topic, placed = {}, {}, 0
    for r in items:
        if r.get("iso"):
            placed += 1
            by_iso[r["iso"]] = by_iso.get(r["iso"], 0) + 1
        by_topic[r.get("topic", "other")] = by_topic.get(r.get("topic", "other"), 0) + 1
    print("\n=== WIRE DIAGNOSTIC ===")
    print("  items written:      %d (%d from this run, %d carried from earlier runs)"
          % (len(items), fresh, carried))
    by_lang = {}
    for r in items:
        by_lang[r.get("lang") or "?"] = by_lang.get(r.get("lang") or "?", 0) + 1
    print("  by language (%d):   %s" % (len(by_lang), ", ".join(
        "%s=%d" % kv for kv in sorted(by_lang.items(), key=lambda kv: -kv[1]))))
    print("  geo-tagged:         %d (%d countries)" % (placed, len(by_iso)))
    print("  by topic:           %s" % by_topic)
    print("  transports:         %s" % _NET)
    print("  elapsed:            %.1f min" % ((time.time() - t0) / 60.0))
    if _FLAGS:
        print("  FLAGS (%d):" % len(_FLAGS))
        for m in _FLAGS:
            print("    - " + m)
    top = sorted(by_iso.items(), key=lambda kv: -kv[1])[:12]
    print("  busiest countries:  %s" % ", ".join("%s=%d" % kv for kv in top))
    print("=== END ===")


if __name__ == "__main__":
    main()
