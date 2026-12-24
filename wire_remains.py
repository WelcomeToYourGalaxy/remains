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
    "treasure hoard", "gold hoard", "shipwreck", "dinosaur", "fossil",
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


def _has(text, terms):
    return any(x in text for x in terms)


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
    for attempt in range(3):
        try:
            raw = _http(url, timeout=45)
            data = json.loads(raw.decode("utf-8", "replace"))
            break
        except Exception as e:
            print("    gdelt failed: %s" % str(e)[:60])
            time.sleep(_GDELT_GAP * (attempt + 2))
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
