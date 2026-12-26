# WelcomeToYourGalaxy/remains — source ledger

Global. Sibling of the Live Projects map, standalone repo. Same rule:
**a source ships only after its URL, its field names and its licence have been
checked live.** Anything unverified sits in the pending table returning zero rows
and saying why, so the gaps stay legible.

Verification pass: **2026-07-29**.

---

## 0. Where the files go

Everything except the workflows sits in the **repo root**. All five workflows go in
**`.github/workflows/`**. The harvesters write their output to the root as well, which
is where `index.html` looks for it — every fetch in the map is relative, so serving the
repo root through Pages needs no path changes.

```
/                                 (repo root)
  index.html                      the map: four layers, the wire, the lenses, the design notes
  harvest_remains.py              unearthings + decisions -> remains.json.gz
  harvest_cemeteries.py           burial directory        -> remains_local_{cemetery,crematory,mortuary}.json.gz
  wire_remains.py                 topic news, per region  -> wire.json
  check_lenses.py                 link-checks the lenses  -> lenses_status.json
  lenses.json                     curated resource lenses (hand-compiled)
  SOURCES.md                      this file
  DEPLOY.md                       setup runbook: permissions, Pages, run order, failure modes
  .nojekyll                       empty file -- see below

  .github/workflows/
    remains.yml                   daily      07:42 UTC
    remains_federations.yml       Tue + Fri  03:45 UTC, 6 shards + merge
    cemeteries.yml                Sat        04:00 UTC, 24 shards + merge
    wire.yml                      every 6h   :20
    lenses.yml                    Mon        05:30 UTC
```

Written by the workflows, committed to the root, not shipped in the drop:
`remains.json.gz`, `remains_local_cemetery.json.gz`, `remains_local_crematory.json.gz`,
`remains_local_mortuary.json.gz`, `wire.json`, `lenses_status.json`.

**All three facility files are gzipped.** A worldwide cemetery sweep is on the order of
half a million to a million features — 45–75 MB of raw JSON, past GitHub's 50 MB warning
and a punishing fetch for a browser that cannot draw anything until the whole file
arrives. Gzip takes it to roughly 11–19 MB, and the map inflates it client-side with the
same dual-path loader it uses for the dot layer. Shard artifacts stay uncompressed —
they are transient and never pushed. The merge job warns if a compressed file passes
45 MB, which is the point to split that set by continent.

### `.nojekyll`

Add an **empty file named `.nojekyll`** to the root. GitHub Pages only recognises the
name with the leading dot — the `local-map` repo has one called `nojekyll` without it,
which does nothing. Without `.nojekyll`, Pages runs the content through Jekyll, which
skips files and directories beginning with `_` and can interfere with how `.gz` assets
are served.

### First run

See **DEPLOY.md**. The one thing that must happen before any workflow runs:
**Settings → Actions → General → Workflow permissions → Read and write**. Every
workflow commits its output, and on a read-only repo a run will harvest for hours and
then fail at the push.

Every schedule is offset from the projects repo's jobs so the two don't contend for
runners or rate limits.

**No data files ship in this drop.** No invented seed sets. The map shows an honest
empty state naming the workflow to run for each missing file.

### The one cross-repo dependency

`harvest_remains.py` **fetches** the ~2,200-portal registries from
`WelcomeToYourGalaxy/local-map/harvest_projects.py` rather than vendoring a copy —
those lists are live-verified there and change as portals come and go, and a copy
would drift silently. Only the bracketed list literals are read, via
`ast.literal_eval`; the fetched file is never executed, so a tampered sibling cannot
run code here. If the fetch fails, the federation sources skip cleanly and every
other source still runs. Override with `SIBLING_HARVESTER_URL` if that repo moves.

---

## 1. Placement policy (read first)

This map plots **the accountable actor and the decision, not the grave.**

Precise burial coordinates are withheld by archaeologists, descendant communities
and states because publishing them invites desecration. In the United States,
site-location data is exempt from disclosure under **NHPA §304** and **ARPA §9**
for exactly that reason, and NAGPRA notices themselves name only counties of removal.

| Record type | Plotted at | `geo` |
|---|---|---|
| Repatriation / disposition / holding | the institution holding the remains | `exact` |
| Permit to harm a burial site | centre of the permit area | `area` |
| Environmental or planning review | the administrative unit it names | `admin` |
| **Anything that is itself a burial location** | **blurred to ~5 km** | `coarsened` |

Enforcement is not left to each fetcher's good intentions:

1. `_place()` coarsens on the record's **`kind`**, not on what the source passed in.
   Hand it exact coordinates for a `mass-grave` and it blurs them.
2. Unknown kinds **fail safe to coarsened.**
3. `_audit_placement()` re-checks every record before writing and coarsens anything
   that slipped, flagging it in the run log.
4. The map draws coarsened records as a **diffuse halo with no centre**, so the
   imprecision is visible rather than buried in a tooltip.

To overrule: one constant, `COARSE_GRID_DEG`, and one table, `KINDS`.

### The cemetery layer is exempt, and that is not an inconsistency

A working cemetery is a signposted public place with a street address that people need
to find. An archaeological or unmarked burial site is the opposite. So
`harvest_cemeteries.py` takes only tags denoting an established public burial facility
and **refuses** `historic=*`, tombs, tumuli, necropoleis, and every lifecycle prefix
(`was:`, `demolished:`, `removed:`, `abandoned:`). Those last are unearthing *events*
and belong to `harvest_remains.py`, where the blur applies. An element carrying both a
cemetery tag and an archaeological tag is dropped rather than published — tested.

---

## 2. Feeds in production

### Unearthings layer → `remains.json.gz`

| Feed | Route | Licence / notes |
|---|---|---|
| **US NAGPRA notices** | `federalregister.gov/api/v1` | Public domain. All four notice families. Live notices confirmed through **2026-07-22**. |
| **US federal reviews naming burials** | same API, burial vocabulary | State-level placement only; no coordinates in the source. |
| **NSW Aboriginal Heritage Impact Permits** | `mapprod3.environment.nsw.gov.au/arcgis/rest/services/EDP/AHIPS/MapServer` | **CC-BY**, NSW DCCEEW. Quarterly. Coverage 2010-01-04 → **2026-06-30**. Same ArcGIS host the projects harvester already queries. DCCEEW notes some permits are absent from the layer; the AHIP Public Register is authoritative. |
| **California CEQA filings** | `ceqanet.lci.ca.gov/Search/Recent?OutputFormat=CSV` | AB 52 tribal consultation means burial disclosure lands here earlier than federally. |
| **UK planning applications** | `planit.org.uk/api/applics/geojson` | Only the planning half is open; the MoJ licence side is not. |
| **OSM removed burial grounds** | Overpass | ODbL. Lifecycle-prefixed cemetery tags. **Not an events feed**, and labelled as such. |
| **CKAN + DKAN portals** | registries fetched from the projects repo | 37-term multilingual vocabulary, 6 shards, budget-capped. |
| **OpenDataSoft portals** | `/api/v2/catalog/datasets` | Densest cemetery and burial-register coverage in Europe. |
| **GeoNode portals** | `/api/v2/resources` + per-layer WFS | Main route into African, Latin American and Asian national spatial-data infrastructures. |

### Cemetery directory → three flat JSON files

| Set | Tags taken | Output |
|---|---|---|
| cemetery | `landuse=cemetery`, `amenity=grave_yard` | `remains_local_cemetery.json` |
| crematory | `amenity=crematorium` | `remains_local_crematory.json` |
| mortuary | `amenity=mortuary`, `shop=funeral_directors` | `remains_local_mortuary.json` |

ODbL, attributed in the map. Row shape is the projects map's facility contract:
`[lat, lng, name, website, "", address, "", phone]` — so these files drop into the
same facility-layer code path.

Carries the same hardening that fixed the box-shaped gaps on the projects layer:
Overpass answers a silent server-side timeout with HTTP 200 **plus a `remark` field**,
so that is treated as failure and the tile is recursively quarter-split down to a
floor. Cemeteries are far denser than courthouses, so the grid is 2.5° with a
0.3125° floor and 24 shards.

### Western Australia — checked, and refused on two grounds

The WA s.18 regime is the largest harm-permit feed still missing, and it was the
open question left over from the NSW build. Checked 2026-07-31; it stays out.

**It is not open data.** The DPLH spatial layers on data.wa.gov.au (Aboriginal
Cultural Heritage Register DPLH-099, Historic DPLH-098, the retired DPLH-001) sit
behind a licence agreement requiring active acceptance, and download requires a
subscription. Free to *view* through AHIS/ACHIS or Locate is not free to
*redistribute* — the same ground on which the projects harvester rejected a DWER
layer.

**And it is a site register**, which this harvester refuses on its own terms. DPLH
states that the exact location and extent of some places are withheld and replaced
with a shaded region of at least 4 km² "to preserve confidentiality". The custodian
has already decided those locations should not be published precisely. Republishing
them — or even mirroring the buffered version — overrides a judgement that was not
ours to make.

**The distinction that keeps NSW in and WA out** is worth stating plainly, because
it is the whole design in one comparison. NSW AHIP records are **permits**: an
accountable actor, a decision, a date, published as open data under CC-BY. WA's
equivalent is a register of **places**. A permit register names who authorised harm;
a site register names where the dead are. This map carries the first and refuses the
second.

If DPLH ever publishes s.18 **consent decisions** as an open list — applicant, date,
outcome, without site geometry — that is squarely in scope and should be added. It is
the decisions that belong here, never the places.

**Update, round 7 (2026-12-23): it does.** The Minister's decisions on s.18 notices are
published on wa.gov.au as lists of applicant, land, purpose and decision, back to 2010, with no
site geometry. They are now loaded as `au_wa_s18` (see Round 7). The register of places stays
refused, and so does the committee's list of reassessments of whether a place is a site.

### NAGPRA notice families — now twelve, not four

The Federal Register fetcher queried four notice families, all of which announce a
**completed** decision. Eight more were added:

| Family | Kind | Why |
|---|---|---|
| Receipt of a Request for Repatriation (3 wordings) | `holding` | The **pending** queue. A map of completed returns shows the system working; the pending side shows what is stuck, which is usually the story. |
| Deaccession / Notice of Transfer (3 wordings) | `transfer` | Remains **leaving a collection without going home** — sold, or moved between institutions. |
| Corrections to Inventory / Intent (2) | `review` | How a wrong affiliation finding gets undone. Few in number, disproportionately important. |

`transfer` is a new kind, posture **watch**, deliberately separate from
`reinterment`: a transfer is not a return, and merging them would report custody
changes as redress.

**Eight of the twelve are unverified** — the Federal Register was unreachable from
the machine that wrote them, so the exact notice wording could not be confirmed. The
harvester now prints a per-family tally and names any family that kept nothing, so
run 1 tells you which wordings are wrong. Neither failure mode can corrupt the data:
the title check already rejects anything that is not that notice, so a bad phrase
yields zero rather than noise.

### The topic filter had to learn the same languages

Teaching the sweep to ask a Brazilian portal for *cemitério* achieves nothing if the
filter that decides what to keep only reads English. `_is_remains()` covered English,
Spanish, French, German and Dutch — so a record found by the new queries in
Portuguese, Italian, Polish, Russian, Turkish, Indonesian, Greek, Czech, Romanian,
Hungarian, Vietnamese, Arabic, Chinese, Japanese, Thai or Hindi would have been
**found and then thrown away**. The two halves would have cancelled.

Both now cover the same languages, and any language added to `_LANG_TERMS` has to
appear in the filter too — that is written next to the pattern.

Two script problems worth recording:

- Python's `\b` is defined by `\w`, which **includes** CJK, Arabic, Thai and
  Devanagari. A term surrounded by more of the same script never sits on a word
  boundary and never matches. Those languages are tested by plain containment
  instead.
- That containment test was case-sensitive, which CJK, Arabic and Thai do not care
  about but Cyrillic does: `Кладбище города` failed while `墓地` passed, making a
  case bug look like a script bug. Casefolded now.

Verified across 27 languages, with routine false positives — pet cemeteries, cable
burial depth, carbon sequestration — still rejected.

### Portals are now searched in their own language

The federation sweep reaches 1,236 portals in 137 countries, 89% of them
non-Anglophone — and it was searching every one of them **in English**.

`_REMAINS_TERMS` holds 37 terms across 17 languages, but the three fetchers sliced
`[:12]`, `[:10]` and `[:8]`, which are the English ones. A French municipal portal
was asked for *cemetery* and never for *cimetière*; a Brazilian one never for
*cemitério*. That is a large part of the Anglophone skew, and it is a **query**
problem rather than a coverage problem — the portals were answering the question
they were asked.

Each portal is now searched in its own language plus English: 26 language sets
across 71 countries, about the same number of requests, aimed correctly. Searching
all 37 terms everywhere would cost 37 × ~205 portals per shard; searching the right
eight or nine costs what the old sweep did.

One term was also wrong. The Chinese entry was 壓場, which is not a word for
cemetery; it is now 墳場, alongside 墓地.

### The federation bug, and why the run looked green

The 2026-07-31 federation run reported success on GitHub and harvested **nothing
from 1,236 portals**. Two separate defects:

**The registry stores tuples, not dicts.** Entries look like
`('https://datos.gob.cl', 'Chile', 'cl')`. `_portal_url_country()` handled `str`
and `dict` only, so every portal raised `'tuple' object has no attribute 'get'` and
all three fetchers died on their first item. Now handles tuples, lists, dicts and
bare strings, prefixes a missing scheme, and returns `("", "")` for anything
unrecognised rather than raising — one odd entry must not kill a sweep. Verified
against the real registry: **1,236 of 1,236 entries unpack, across 154 countries.**

**A shard that crashed exited 0.** `_run()` catches per-source exceptions so one
failure cannot kill a harvest — correct in general, wrong here, because when *all*
fetchers crash the shard writes an empty part file and reports success. Zero rows
from a working sweep is a finding; zero rows from three exceptions is a bug, and a
green tick was hiding the difference. A shard that harvested nothing **and** had
every fetcher raise now prints the failing sources and exits 1. `_run()` also prints
a traceback, which is what turns this class of failure into a five-minute diagnosis.

What the registry actually reaches, once it runs: France 216, Indonesia 148,
Thailand 94, Argentina 87, Brazil 67, Germany 35, Mexico 34, Italy 22, Greece 21,
Spain 18, Ukraine 17, Vietnam 13, Costa Rica 13, Ecuador 12, Bolivia 10, Ethiopia
10, Colombia 8, Guatemala 8, Nepal 8, Philippines 8, Chile 7, Peru 4 — **89% of the
1,236 portals are non-Anglophone.**

### Institutions under investigation for unmarked burials

Residential schools, boarding schools, industrial schools, Magdalene laundries. A
category of its own because the pattern is its own: children and inmates who died in
institutional custody and were buried on the grounds, often unmarked and often
without the family being told.

**What is plotted is the institution, not a grave**, and that distinction is the whole
reason the source is safe to carry. The schools are public knowledge — the NCTR
publishes the Canadian list, the Interior Department published the American one, many
buildings still stand and several are commemorated. The burial grounds attached to
them frequently are **not** public, are under the control of the affected Nation, and
are nobody else's to publish.

So `kind` is `review`, the institution is the accountable actor, and the record says
an investigation applies to this site — never that a burial has been located. If a
community has published a grave location itself, that is their disclosure to make and
this map still does not mirror it.

Placed exactly, because a school building is a building. Tested across Canada, the
United States and Ireland.

A parsing fix came out of this and applies everywhere: `_iso_date()` returned `""` for
a bare year, which threw away every closure date here and would have silently dropped
dates from any future source reporting the same way. A year is a real date at the
precision the source knows it.

### Wikidata → mass graves and memorials, worldwide

Every register-based source on this map belongs to one country, which is why the
map skews Anglophone. Wikidata does not: one endpoint, free, no key, structured
records with coordinates for every country there is.

**What is queried, and only this:** mass graves, ossuaries, charnel houses, and
memorials to massacres and genocide. These are the categories already **public by
intention** — a genocide memorial exists to be visited, an ossuary is signposted, a
memorialised mass grave has been deliberately marked by the community it belongs to.
That is the same test the facility layer applies to working cemeteries.

**What is not queried:** archaeological sites, tumuli, barrows, burial mounds,
unmarked graves. Wikidata holds thousands of them with precise coordinates, and
publishing those would be exactly the site register this harvester refuses on
principle. The query names its classes explicitly rather than filtering afterwards,
so a broad class cannot leak in through a subclass chain.

Memorials additionally have to be *about* a massacre, genocide or mass killing — a
war memorial in a village square is not this map's business, and the test drops it.

The placement gate still applies: `mass-grave` identifies a burial location, so it
is coarsened like everything else, memorial or not. Verified.

**Added 2026-12-22 (round 2).** The list of categories now lives in one place,
`CLASSES` in `repair_records.py`, with each category number looked up on wikidata.org.
Exact category matches only; sub-categories are not followed. Everything Wikidata
lists in a category with a location is taken, nothing filtered by judgment.

| Category | Number | Kind on the map | Placed |
|---|---|---|---|
| Massacre (the event) | Q3199915 | `massacre` | blurred |
| Pogrom | Q177716 | `massacre` | blurred |
| Execution site | Q2151479 | `execution-site` | blurred |
| Extermination camp | Q153813 | `camp` | exact |
| Nazi concentration camp | Q328468 | `camp` | exact |
| Concentration camp | Q152081 | `camp` | exact |
| Prisoner-of-war camp | Q1070290 | `camp` | exact |
| Internment camp | Q5996900 | `camp` | exact |
| War cemetery (two entries) | Q1241568, Q1707610 | `war-cemetery` | exact |
| Slave cemetery | Q105197922 | `pauper-burial` | blurred |
| Potter's field | Q859551 | `pauper-burial` | blurred |
| Former cemetery | Q21751045 | `removed-ground` | blurred |
| Plague pit | Q2073075 | `mass-grave` | blurred |
| Catacombs | Q172896 | `catacombs` | blurred |
| Leper colony | Q1406569 | `care-institution` | exact |
| Workhouse | Q628155 | `care-institution` | exact |
| Orphanage | Q160645 | `care-institution` | exact |
| Psychiatric hospital | Q210999 | `care-institution` | exact |

Why blurred: a massacre or execution site is often where the dead were buried, and a
former, paupers' or slave burial ground or catacomb is itself a burial place. Section 1
says anything that is itself a burial location is blurred, so these are. Camps and
institutions are placed like the residential schools already on the map; war
cemeteries are signposted public cemeteries, like the cemetery layer.

Psychiatric hospitals, orphanages, workhouses and leper colonies: many never buried
anyone and many are still open. They are all shown, because the source publishes them
all, and every popup says the mark is the institution, not a known grave.

Also kept from Wikidata: the year (point in time, start, or founding) and the number
of dead where the entry gives one. Massacres, execution sites and camps carry the
source name `wikidata_killings`.

**Country from coordinates.** Records with no country (mostly OpenStreetMap entries,
and Wikidata places whose country no longer exists) get one from
`country_shapes.json.gz`: Natural Earth outlines from world-atlas 50m, each named as
Wikidata names the country (matched on the ISO 3166-1 numeric code). A point up to
about 25 km off a coast takes the nearest country.

### Bodies and bones taken for science or display → `remains_use.json`

Cases written and checked by hand, each against the sources named in its popup. They
are added by `repair_records.py`, so the daily harvest never drops them. The mark is
where the remains were held, used or shown, never a grave. Coordinates come from each
place's Wikidata entry (its number is in the `place` field).

Round 2 added: the anatomy institute at Posen (Hermann Voss, 1941 onward); Hokkaido
University (Ainu remains, apology of 27 July 2026); the Army Medical Museum at Ford's
Theatre (1868 skull order, the Modoc heads of 1873); the Musée de l'Homme (Sarah
Baartman); the University of Oslo (Mons Somby and Aslak Hætta); the Tasmanian Museum
(William Lanne and Truganini); and the five Japanese leprosy sanatoria where the 2005
inquiry found preserved fetuses and newborns (the sixth place, the Leprosy Research
Center in Tokyo, got its mark on 25 December 2026; see "Round 11, item 14").

Corrections made while checking: Hætta's skull went to the University of Copenhagen in
1856, not Oslo; sources differ on whether Baartman's remains were on display until 1974
or the late 1970s, and the popup says so; four more specimens were found in Japan after
2005, bringing the total to 118.

### Institutional holdings → ProPublica's state pages

The `holding` kind is now populated by name, not by aggregate. `fetch_propublica_holdings()`
reads ProPublica's 51 **state** pages, each carrying a table of every institution in
that state with two figures: remains made available for return, and remains not.
Fifty-one requests for what would otherwise be six hundred.

Each record is one institution: its name, the number of ancestors it reports holding,
how many it has made available, and a link to the page.

On scraping someone else's site:

- The facts are federally mandated self-reports and are not copyrightable. The
  presentation is ProPublica's; the numbers are the public's.
- Every record credits them in `source` and links to the page it came from.
- One request per second, and pages are **cached to disk** and committed, so a
  re-run costs nothing and a failed harvest never re-hammers them.
- Both better routes stay open and should replace this the moment either lands:
  ProPublica invites data requests directly, and National NAGPRA is under a
  statutory duty to publish this even while its app is down.

Parsing note worth keeping: the first version used one regex per row and silently
dropped every institution whose name was wrapped in a link — which is nearly all of
them, since each links to its own page. Rows are now split into cells and read
positionally, which does not care about markup.

Counts are the **unreturned** figure, and every record says so, along with the
caveat that all of it is self-reported and a minimum — some bodies subject to NAGPRA
have never reported at all.

### The national aggregates, kept alongside

The `holding` kind was defined from the start and never populated, because the
source that would fill it — NPS's public NAGPRA database — has been unreachable
since 2026-08 while nps.gov still links to all seven tables.

Four published aggregates now stand in, in `findings.json` under `kind: holdings`,
drawn from reporting on that same federal dataset:

| Finding | Figure |
|---|---|
| Ancestors still held, unrepatriated | **~97,000** (down from 110,000 a year earlier) |
| Held by just **ten** entities | **50%** of everything unreturned |
| Institutions that have repatriated **nothing** | **180** of ~600 reporting |
| Returned to tribes in 2024 | **10,300** — third-largest year since 1990 |

The concentration figure is the one that changes what pressure looks like: this is
not a diffuse problem across six hundred museums, it is a concentrated one at ten
addresses. And 180 institutions that admit holding ancestors have returned not one,
thirty-three years after the statute passed.

All four are self-reported by institutions and are **minimums** — some bodies
subject to NAGPRA have never reported at all. Plotted at national centroids and
drawn in their own colour, with counts abbreviated (`97k`) rather than rendered as
percentages, because they are counts.

This is deliberately aggregates rather than a scrape. The per-institution detail is
another organisation's work product; the lens entry points readers at it directly.

### South Africa → SAHRIS (discovery fetcher)

The closest non-US analogue to the NSW AHIP feed, and the best answer available to
the coverage problem. SAHRIS holds heritage **cases and permit applications** under
the National Heritage Resources Act 25 of 1999 — including s.38 development cases
and permits for excavation and for disturbance of graves and burial grounds under
s.36.

That is a **decision record, not a site register**, which is exactly the line this
map draws. SAHRA's site inventory is refused for the same reason WA's is; the case
and permit stream is squarely in scope.

**Update, 2026-12-23 (round 5):** SAHRIS 1.0 at `sahris.sahra.org.za` has been an archive
since the new system launched on 30 October 2023, and it no longer answers (it timed out from
GitHub, the workspace and a browser). The new system, `www.sahris.org.za`, answers every
request with a Cloudflare bot check, so it cannot be read by a daily job. `fetch_sahris()` now
skips itself unless `SAHRIS_PATHS` is set. SAHRA's own notices are read instead
(`za_sahra_notices`, see Round 5).

SAHRIS runs on Drupal and is publicly accessible, but which JSON path is live could
not be tested from here. So `fetch_sahris()` is a **discovery fetcher** like the NPS
grids: it tries the conventional Drupal paths (`/jsonapi/…`, `/node.json`,
`?_format=json`), accepts the first returning parseable records with recognisable
fields, and prints what it found. Set `SAHRIS_PATHS` to pin it.

Records are plotted **nationally**, at admin precision, unless the record names a
province. SAHRIS carries case geometry that this map does not republish.

### Reading run 1: the zero-yield triage

A zero is not one thing, and the log now says which kind it is:

- **Zero by design** — refused on licence or policy (WA, EAMENA, Spain, Ireland).
  Nothing to do; these will never produce.
- **Zero for want of a credential** — names the missing environment variable and
  where to get it free. Only appears when the key is genuinely absent.
- **Zero unexpectedly** — everything else. A source that *failed* has a network or
  endpoint problem; a source that returned *0 rows* has a filter or query problem.
  A source whose key **is** set and still returned nothing lands here, not in the
  credential group, because it is broken rather than waiting.

This matters more than usual on this build: the machine that wrote the last several
sources could not reach any external host, so eight NAGPRA notice families, the two
API-keyed feeds and seven curated wire feeds are all **schema-verified but not
live-verified**. The triage is how one run converts that into a short, specific fix
list.

### War dead and the disappeared → the wire, not the map

DPAA has no clean public API — its data sits behind a Salesforce-hosted app, and
scraping that would be fragile. But recovery of the war dead and of the disappeared
happens in Papua New Guinea, the Philippines, Vietnam, Bosnia, Guatemala, Colombia,
and **none of it appears in a permit register**, because no permit regime governs it.
Announcements are how it becomes public.

So seven bodies were added to the wire rather than the map: DPAA, CWGC, ICMP, ICRC,
IWGIA, Cultural Survival, Survival International. Twelve curated feeds now. Every URL
is **unverified** — the wire prints an item count per feed on every run, and a feed
reporting 0 across several runs should be deleted from `CURATED`.

### Objections → Regulations.gov comments

**The only structured source of opposition anywhere in the roster.** Every other
feed records what an authority *decided*; this records what someone *said about it*,
on the record, in time to matter. 20 million public comments, each attached to a
docket and a submitter.

`fetch_tribal_comments()` searches comments for NAGPRA, human remains, burial
ground, sacred site, tribal consultation and unmarked graves, then keeps those filed
by a **named** Indigenous, tribal or descendant body.

Two design calls worth arguing with:

**Plotted at the agency, not at the ground.** A comment is directed at a federal
decision-maker, and the decision-maker is the accountable actor. That means these
stack in Washington DC, which looks odd on a map and is nonetheless where the
decision sits. Guessing a location from the docket would invent geography.

**Identified from the title only.** The comment *list* endpoint returns a title but
not the submitter organisation — that needs a per-comment detail request, and at
1,000 requests/hour that would consume the entire budget. Regulations.gov titles
almost always read `Comment submitted by <Organization>`, so the organisation is read
from there. **Comments from individuals are therefore invisible**, which is a real
gap: a tribal member commenting personally will not appear. Only bodies with a name
do.

Verified against the filters: a tribe is kept, a mining corporation is dropped, a law
firm is dropped, an unmapped agency is skipped rather than guessed, and an untitled
comment is dropped.

Needs `REGULATIONS_API_KEY` (free at api.data.gov/signup, added as a repository
secret). Without it the source skips itself with an explanation.

### Litigation → CourtListener

`fetch_courtlistener()` queries the v4 search API for US case law mentioning
burial, repatriation, unmarked graves, Section 106 and ARPA. Cases are where the
rule changes: a permit register tells you a decision was made, a judgment tells you
whether the scheme that produced it survives.

Three deliberate limits:

- **Plotted at the court, not at the ground in dispute.** The court is the
  accountable actor and a judgment is not an unearthing.
- **`kind` is `review`, posture `watch`.** A filed case is an argument, not an
  outcome; the map must not imply a court has ruled when it has not.
- **An unmapped court is skipped, never guessed.** `CL_COURTS` holds the seats of
  the courts that actually produce this litigation. Dropping an unrecognised case
  on a country centroid would make it read as a located event.

Needs `COURTLISTENER_TOKEN` (free, from courtlistener.com, added as a repository
secret). Without it the source skips itself with an explanation rather than
hammering the anonymous endpoint from CI — the free allowance is small and it is
shared with everyone else using the service.

Queries are issued **one per phrase** rather than as a single long `OR`, which is
what the API documentation asks for: computation grows linearly with each `OR`.

### Cross-feed from the Live Projects map

`WelcomeToYourGalaxy/local-map` tracks ~268,000 pre- and post-permit projects
worldwide. `fetch_projects_crossfeed()` reads its `projects.json.gz` and keeps the
ones whose own text announces remains.

**The yield is tens of records, not thousands, and that is the finding.** Running the
full remains vocabulary over all 268k projects returns about 40 candidates, roughly
half of them place-name false positives — "La Grave", "Saint-Nicolas-de-la-Grave". A
project description rarely mentions burials even when the project will disturb them:
disturbance surfaces later, in the environmental statement, the salvage condition or
the stop-work order, not in the title at application time. So this feed catches the
projects that *announce* remains, which is a small subset of those that will
*encounter* them. The rest are only visible through the permit and notice registers
the other fetchers already read.

Because the base is huge and the signal thin, this fetcher does **not** reuse
`_is_remains()`. It requires an explicit multi-word phrase, which is what kills the
place-name matches: "grave" alone is a French village, "unmarked grave" is not. Two
further guards: routine cemetery estate work is rejected outright (an extension into
an empty paddock disturbs nobody), and a *memorial to* a burial ground is filed as
`review`/watch rather than as an accusation of harm.

Verified against the real 268k file: 6 records kept, 8 rejected as estate work, zero
place-name false positives, and the placement audit changes nothing — the gate is
already correct on everything it emits.

### Projects sitting on a burial ground → spatial intersection

`fetch_projects_on_burial_ground()` crosses every located project in the sibling
repo against the burial-ground layer this repo harvests, and flags anything within
`XSPATIAL_METRES` (default 250, env-overridable).

Cost: a naive 268,000 × ~1,000,000 comparison is 2.7 × 10¹¹ distance checks. Instead
the burial points go into a dict keyed by rounded lat/lng cell and each project tests
only the nine cells around it — linear in projects. Measured: 200,000 burial points
against 20,000 projects in 1.2 s.

Three things it is not, and the map says all three:

1. **Not a finding.** Output is `review`/`watch`, impact 2, and the description leads
   with *PROXIMITY FLAG, not a finding*. A resurfacing job beside a churchyard
   disturbs nobody.
2. **Not coverage.** The burial layer is OSM-derived and thin outside western Europe
   and North America. No hit is not no graves.
3. **Blind to the worst cases.** Unmarked burial grounds are absent from every layer —
   that absence is what *unmarked* means. It finds projects near **recorded** graves
   and misses projects over **forgotten** ones. Design note 9.

It returns nothing, with an explanation, until `remains_local_cemetery.json.gz`
exists — then it activates on its own.

### `removed-ground`: what it actually means

The kind label was **"Burial ground removed"** and the default record name was
**"Former burial ground"**, which said two contradictory things at once — one reading
as a removal under way now, the other as ancient history. It is neither.

OpenStreetMap contributors record, using a lifecycle prefix (`was:`, `demolished:`,
`removed:`, `abandoned:`), that a burial ground **was** at this spot and no longer is.
The source says nothing about **when** it went, or about what happened to the people
in it. It could be last year or two centuries ago.

So the label is now **"Burial ground no longer there"**, unnamed records are
**"Unnamed burial ground"** rather than "Former", and the description opens *Already
gone* and states plainly that the date is unknown and the fate of the people in it is
unrecorded.

### How `removed-ground` is drawn

These are **ground marks**, not event marks: a small hollow square in the facility
idiom with a faint slash, the size of a cemetery mark rather than an impact-scaled
dot.

The reason is proportion. On the live harvest, 317 of 1,896 records are
`removed-ground` — 17% of the map. Drawn as impact-scaled dots they looked exactly
like live permit applications, so a map that is mostly *things that already happened
at an unrecorded date* read as a map of *things happening now*. A burial ground that
vanished decades ago is standing context; there is nothing to intervene in.

**The blur is unchanged.** This is purely how the mark is drawn — `removed-ground` is
still coarsened by the placement gate like every other kind that identifies a burial
location. Making a mark look quieter must never make it more precise, and there is a
test asserting the render branch touches nothing but drawing.

### Resources group by intention, not by lens

The lenses are a **research taxonomy** — they answer "what kind of source is this".
Intention answers "what am I trying to do", which is the question somebody opening a
unit actually has. Six intentions now regroup all 172 entries across the twelve
lenses:

| Intention | Entries |
|---|---|
| Find out who is holding them | 27 |
| Get them home | 18 |
| Stop a disturbance | 52 |
| Change the rule itself | 27 |
| Find and identify the dead | 26 |
| Get help and check the work | 22 |

The regrouping is real rather than a rename. **"Stop a disturbance" gathers four
lenses into one place** — the regulator who issued the permit, the consultation duty
that was owed, the instrument it was issued under, and the injunction that could halt
it. Three of those live in different lenses; they are one job.

The lens is still shown as a chip on every entry, so nothing is hidden — you can see
that a given item came from *remedies* rather than *regulators* if that matters.

### The harvest runs its sources in parallel

Sources are independent and almost entirely I/O-bound: each spends its life waiting
on somebody else's server. Run sequentially the harvest costs the **sum** of every
source's latency; run concurrently it costs roughly the **slowest one**.

**Nothing is dropped, no query narrowed, no budget cut** — identical work,
overlapped. Output order is fixed to source order regardless of completion order, so
two runs of the same data produce the same file. Measured on a harness: 5.9× faster.

Two details worth knowing. `contextlib.redirect_stdout` swaps `sys.stdout`
process-wide, so with real threads one source's redirect captures another's output;
logs are routed through a per-thread buffer instead and printed in source order, or
the per-source diagnostic — this harvester's main debugging tool — would come out
shuffled. And `HARVEST_WORKERS` is deliberately modest at 6: several of these are
small government servers, and this harvester should not be why one falls over. Set it
to 1 to go sequential when debugging a single source.

### Per-jurisdiction how-to guides → `guides.json`

Nine guides, keyed to the same service areas as the resources, so they surface when
you open that unit — and shown **above** the resources. A list of offices tells you
who exists; a guide tells you which window is open and how long you have. The second
is what somebody opening a unit in a hurry needs first.

| Jurisdiction | Statutory hook |
|---|---|
| USA (federal projects) | NAGPRA 43 CFR Part 10; NHPA §106, 36 CFR Part 800 |
| USA (getting ancestors back) | NAGPRA inventories, summaries, notices |
| New South Wales | NPW Act 1974 s.86–s.90, AHIP |
| Western Australia | Aboriginal Heritage Act 1972 s.17–s.18 |
| England | Burial Act 1857 s.25 |
| Scotland | Burial and Cremation (Scotland) Act 2016 |
| Aotearoa New Zealand | Heritage NZ Pouhere Taonga Act 2014 s.42–s.48 |
| Canada | Provincial statutes; Impact Assessment Act |
| España | Ley 20/2022 de Memoria Democrática |

**Nine, not seventy-six.** The projects map ships 76 country guides; this ships nine,
because a guide exists only where the lens work already gave a *verified* statutory
hook. A thin guide that names the wrong office is worse than no guide — somebody acts
on it and loses a window.

Deadlines are called out separately and in the harm colour, because deadlines are what
kill these: 21 days on an English planning objection, 30 days on a NAGPRA claim window,
30 days of statutory protection after a discovery on federal land.

Each guide ends with what the procedure will not do for you — §106 is a process
requirement, not a preservation requirement; an AHIP register is a record of permitted
destruction; Ley 20/2022 changed the duty without by itself changing the pace.

### The `reform` lens — changing the law, not fighting one incident under it

`remedies` answers "how do I stop this dig". `law` lists the instruments. Neither
answers the larger question: the rule itself is the problem, so how is it changed?

23 entries covering four different crafts:

- **Regional human rights courts** — Inter-American Court and Commission, African
  Commission, ECtHR. The Inter-American system produced the strongest Indigenous
  land and cultural-rights jurisprudence anywhere, and it is cited well outside the
  Americas.
- **UN treaty bodies** — individual complaints, plus the two fast routes that matter
  here: CERD early warning and urgent action, which does **not** require exhausting
  domestic remedies, and Article 30 urgent actions on the disappeared.
- **Strategic litigation practice** — organisations that choose a case for its
  precedent rather than its client, and the databases that tell you whether the
  argument has been run before. Includes the risk nobody advertises: a badly chosen
  case that loses sets the rule against everyone who comes after.
- **Legislative tracking** — Congress.gov, UK Parliament bills, NCSL. Amendments to
  NAGPRA, NHPA and the Burial Act regime all pass through these, with short comment
  windows.

Also flagged: **CalNAGPRA**, California's statute, which reaches institutions the
federal act does not and sets harder deadlines — the working proof that a state can
legislate above the federal floor.

18 entries carry a verified URL; 5 are search strings where I was not confident
enough to publish a link.

### Coverage is Anglophone, and the reason is structural

Of the records currently held, **about 83% are Australia, the United States and the
United Kingdom** — New South Wales alone is roughly half the map. Continental Europe
is thin; Latin America, Africa and Asia are close to absent.

Sources were built against **registers**, and registers of burial disturbance exist
mainly where a settler state built a permitting bureaucracy for it. NSW alone
outweighs every non-Anglophone country combined — not because more happens there, but
because NSW publishes an ArcGIS layer of every permit.

The correction is not a better crawler. It is a different class of source: the news
wire (39 languages since round 9), court filings, NGO reporting and UN
submissions — none of which require a state to have built a database first. The
portal federations are the largest already-built lever and have not yet completed a
run; they are where Spain, France, Italy, Brazil, Mexico and Indonesia would come
from. Design note 11.

### Forensic recovery, in full

Forensic exhumation runs on the opposite logic to heritage archaeology: heritage asks
whose ancestors these are and where they belong; forensic asks who killed them and
whether it can be proven — digging as evidence-gathering, under chain of custody, for a
court or a truth commission.

**Both are in scope, and single cases are included.** They carry their own kind,
`forensic-case` / *Individual forensic recovery*, so they can be shown with mass graves
or filtered apart. Collapsing them would hide both — a hundred single cases in one
district is a pattern a mass-grave-only map would never surface.

`_is_individual_case()` no longer excludes; it **labels**. It runs in `_finish()`, so it
applies to every source current or future, and it tests the record's shape rather than
its subject: a plural or group noun overrides, so "missing person case leads
investigators to a mass grave" stays `mass-grave` while "remains identified as missing
woman" becomes `forensic-case`. Set `EXCLUDE_INDIVIDUAL_CASES=1` to return to
group-only.

Individual cases are blurred like every other recovery location and sit at the lowest
scale floor, so one case never outweighs a grave holding forty people.

This also re-opens the coroner and unidentified-remains registers — NamUs and its
equivalents — which had been left off the roster only because of the group-only rule.

### Plain-language glossary

28 specialist terms — repatriation, disposition, provenance, deaccession, NAGPRA,
THPO, Section 106, AHIP, MNI, wāhi tapu, posture, coarsened, ADM1, proximity flag and
the rest — each with a definition written for someone who has never read a
repatriation notice. Shown on hover or tap wherever the word appears, and listed in
full under **Plain-language glossary** in the map key.

One rule enforced by test: **no term is defined using another term from the list.** A
glossary that explains "repatriation" with "funerary objects" has not explained
anything.

### The cemetery sweep: small jobs, not longer ones

The 2026-07-31 run died at a 180-minute timeout with a 160-minute budget. The
instinct is to raise the timeout — the hosted-runner ceiling is 360, so 180 was
self-imposed. But a longer job only means **more work at risk** when one eventually
does fail.

The real lever is shard count. Total work is fixed and so is wall clock: 8,352 tiles
take the same time cut into 16 pieces or 64, because the shards run in waves either
way. What changes is the size of **one job**.

| shards | tiles/job | at 18s/tile | at 35s/tile | wall clock |
|---|---|---|---|---|
| 16 | 522 | 157 min | 304 min | ~5 h |
| **64** | **130** | **39 min** | **76 min** | **~5 h** |

At 64 shards no job is close to its 120-minute timeout even at the worst rate
observed, and no single failure costs more than ~1% of the sweep — which GitHub lets
you re-run on its own.

That removes the reason the resume machinery existed. It stays as a **backstop**: a
shard that does fail still banks its tiles. On a healthy run every shard completes,
`done` clears, and none of its side effects apply.

The one failure small jobs do not fix is **silent staleness**: if a shard failed
persistently, `done` would never clear, later runs would keep skipping banked tiles,
and the layer would look healthy while quietly never picking up a new cemetery again.
The sweep now records when it started banking, and a marker older than
`DONE_MAX_AGE_DAYS` (14, i.e. two weekly sweeps) is discarded with a message —
resuming is no longer what is happening, so it restarts.



The 2026-07-31 run was **cancelled at the 180-minute job timeout with a 160-minute
harvest budget**. One slow tile ate the 20-minute margin, the job was killed before
the write, and all 16 shards produced nothing: three hours of querying, zero
artifacts.

Shrinking the budget only trades coverage for the same fragility. So the sweep no
longer has to finish in one run. Every tile a shard completes is banked in
`osm_empty_tiles.json` under `done`, committed with the layer, and skipped next time.
A run that gets a third of the way through banks a third; three runs finish the
sweep. **Progress is monotonic instead of all-or-nothing.** When every shard
completes, `done` clears, so the next sweep starts fresh rather than never
re-checking anything.

Budget is now **110 minutes inside a 165-minute job** — 55 minutes of margin for a
slow tile, the write, gzip and upload.

One trap worth recording: the memo is written **per shard**
(`osm_empty_tiles_part7.json`) and unioned by the merge job. Sixteen shards uploading
the same filename under `merge-multiple: true` collide, last writer wins, and fifteen
shards' progress vanishes — which would have made the whole resumable design a no-op
while appearing to work. Each shard sweeps a disjoint sixteenth of the grid, so the
union is exact.

### The facility layers are tiled, not global files

One global file per type worked at 17,000 cemeteries. It does not work at half a
million: roughly **7 MB gzipped and ~40 MB of JSON parsed on every page load**,
which is slow on a desktop and fatal on a phone.

Any type over 40,000 rows is published as a grid of 10° cells —
`remains_local_cemetery_50_0.json.gz` and so on — described by
`remains_local_manifest.json`. The map reads the manifest once, then fetches only
the cells its viewport touches, and again on every pan or zoom that brings a new
cell into view.

Measured against a simulated 590,000-row sweep: **478 tiles, 7.0 MB total, largest
tile 0.28 MB**. A London view at zoom 9 pulls 2 tiles and 0.54 MB. A mid-Pacific
view pulls **nothing at all** — empty cells are simply absent from the manifest and
are never requested, so there is no 404 probing.

Small types stay single files. Crematoria number about 119 worldwide; a manifest
lookup plus a second request would cost more than the file does. Both shapes are
handled in the map, so the harvester can switch a type between them without any
change on the front end.

`prune_tiles.py` runs after each merge and deletes tiles the new manifest no longer
lists. Without it, a cell that empties out would keep serving its old rows forever —
invisible to readers, because the map only requests what the manifest advertises,
but immortal in git. It only removes files matching the published naming scheme and
absent from the manifest; anything it cannot account for is left alone.

### Why the facility layers showed up as scattered squares (fixed 2026-10-19)

Two faults, one in the harvest and one in the map.

**The harvest was publishing a random eighth of the world.** An early broken run
recorded 8,268 of the 8,352 sweep tiles (2.5°) as "empty" — Germany among them.
Known-empty tiles are rechecked one run in eight, and the rotation used Python's
`hash()`, which is randomised per process, so each run rechecked a *different*
random eighth. The merge then published only what that one run found: for a tiled
type it looked for a single prior file that no longer existed, so the 60% anti-wipe
guard never fired. Measured on the live layer: the 50–60°N, 0–10°E cell held 18,000
cemeteries and its eastern neighbour (most of Germany) fewer than 100.

Fixed in `harvest_cemeteries.py`:
- the memo now carries a version; the old one is discarded, so the next run sweeps
  every tile;
- a tile is recorded empty only if every part of it was fetched and returned nothing;
- the rotation uses `zlib.crc32`, which is stable across runs;
- **the merge accumulates.** Each shard reports the tiles it fetched completely
  (`swept_ok`). Published rows inside those tiles are replaced by the fresh ones;
  everywhere else the published rows stay. A timed-out shard or a resumed sweep can
  no longer shrink the layer.

**The map drew the world view from 166 separate tiles,** four at a time, so it filled
in square by square. `build_overview.py` now writes one file per tiled type keeping
one real point per 0.1° (the first facility in each bin — not a bin centre). Below
zoom 6 the map's own 3-pixel binning cannot draw finer than that, so the picture is
the same as the full data, in one request (cemeteries: 25,203 points, 0.17 MB). From
zoom 6 up it loads the full tiles, nearest the centre first, and draws every row.
It is rebuilt after each harvest (from `prune_tiles.py`) and by `apply_update.py`.

### Museums in the facility layer

A fourth facility type, and a different kind of layer from the other three. Cemeteries,
crematoria and mortuaries receive the dead by arrangement; a museum may be holding
ancestors it was never given permission to hold. It is the potential-holder layer —
the physical counterpart to the `holding` records.

An OSM `tourism=museum` tag says nothing about whether that museum holds remains, and
most do not, so the layer is **not a claim** — it is the set of institutions a
researcher would have to ask. Museums draw hollow and dashed rather than solid,
because a solid mark would read as *remains are here*.

The archaeological refusal had to be scoped for this: it rejects any `historic=*`
outright, which is correct for burial grounds but would have deleted most museums,
since a museum in a listed building carries `historic=building`. Museums are now
refused only on burial-site *values* (`historic=tomb`) and lifecycle prefixes.

### Two new wire topics: opposition, and the trade

`opposition` requires **both** a named objector (tribe, first nation, iwi, traditional
owner, THPO, land council, descendant community…) **and** ancestors at stake (burial,
grave, remains, sacred site, wāhi tapu…). Both halves are needed because either alone
misclassifies badly: "tribe" catches a nation's own housing project, "opposes" catches
every planning row on earth. Verified against both traps — "Fort Nelson First Nation
Aggregate Pit" does *not* classify as opposition, and neither does "tribe opposes casino
over water quality".

`trade` covers the live market: auctions and online listings, customs and INTERPOL
seizures, smuggling. Small volume, high signal, and the only feed covering a
present-tense harm rather than a historical one. Sourcing is press-driven rather than
register-driven, so coverage is patchy by nature.

Both sit **above** `development` and `desecration` in the rule order, because a nation
objecting to a pipeline is an opposition story that happens to mention a pipeline.

### Administrative units → fetched live, nothing stored

Every government level worldwide, from **`WelcomeToYourGalaxy/cgaz-boundaries`** —
the same set and the same code path the Live Projects map uses, so the two atlases
behave identically.

| Level | Source | File |
|---|---|---|
| Country | world-atlas@2 `countries-50m.json` (topojson, UN numeric ids → ISO3) | CDN |
| ADM1 | CGAZ | `ISO3.geojson` |
| ADM2 | CGAZ | `ISO32.geojson` |
| ADM3 | CGAZ | `ISO33.geojson` |
| ADM4 | CGAZ | `ISO34.geojson` |
| large ADM3/ADM4 | CGAZ, sharded | `ISO3<digit>_<n>.geojson` |

Nothing is harvested or committed for this — the map fetches per country, per
level, on demand and caches in memory. Files run from 13 KB (Andorra) to 7 MB
(a single US ADM4 shard), which is exactly why they are fetched only when you
drill into them.

Three things carried over from the projects map because they are already solved
there:

- **Shard tables.** `ADM3_PARTS` and `ADM4_PARTS` enumerate which countries are
  split and into how many parts. Twenty countries have sharded ADM4; the US has
  six parts, Russia eight.
- **The antimeridian fix.** A far-eastern unit — Chukotka, Fiji, New Zealand — can
  be a MultiPolygon with pieces on *both* sides of 180° without any single ring
  spanning it, so a per-ring test never fires and the unit renders as a
  globe-spanning streak that also swallows every click behind it.
  `gbUnwrapAntimeridian()` shifts the minority side (by point count) across;
  `gbNormLng()` is its click-side companion.
- **Depth is not uniform.** Some countries publish four levels, some one. A level
  pill greys itself out when a fetch 404s rather than pretending the level exists.

Numeric filenames (`111`, `-994`, …) are geoBoundaries' codes for disputed and
unassigned territories — Abyei, Northern Cyprus, Somaliland and similar. They are
in the drilldown like anywhere else.

**Fetch order:** GitHub Pages first (CDN-cached, and what the projects map runs
on), falling back per file to `raw.githubusercontent.com`, which serves the same
files with `access-control-allow-origin: *`. So the layer still works if Pages is
off or mid-build.

**Opening a unit** does two things. It shows what the harvest puts inside it — a
real point-in-polygon test against the record set, holes included, not a bbox
approximation — and it descends into that unit's own sub-units.

CGAZ carries no parent field; every feature has only a `shapeName`. So children
cannot be selected by attribute. They are selected **geometrically**: fetch the
country's next level and keep the units whose centroid falls inside the polygon you
clicked. That is what turns a flat national file into a real country → state →
county → municipal descent.

### Resources are attached by service area

Every entry in `lenses.json` carries a `serves` list — `GLOBAL`, an ISO3, or
`ISO3/UnitName` for one ADM1 unit. Opening a unit shows the bodies whose remit
covers that jurisdiction, deepest first, then the country, then everywhere.

**The rule is jurisdiction of service, not physical address.** The National NAGPRA
Program has an office in Washington DC and administers the statute for the whole
United States, so it sits at the country level; filing it under DC would be true
about the building and useless about the law. Heritage NSW serves one state and
sits in New South Wales alone. A body serving three states is listed in all three
— the Sámi Parliaments appear under Norway, Sweden and Finland.

Same model as the projects map's per-unit tree, expressed as a field on the entry
rather than a second nested file, so there is one source of truth and nothing to
keep in sync.

**Museums are the deliberate exception**, flagged `located: true` and labelled
*located here* in the panel. A collection is not a service area — it is a place
holding ancestors taken from elsewhere. Pretending it "serves" the jurisdiction it
stands in would misdescribe the thing this map exists to make legible.

Current spread: 40 distinct service areas across 156 entries — 47 global, 30 at US
federal level, and ten ADM1 units (New South Wales, Western Australia, Victoria,
England, Scotland, Wales, Hawaii, Alaska, Illinois, Massachusetts). **All ten were
verified to match CGAZ's `shapeName` exactly**; `GB_ALIAS` reconciles any that
don't as entries are added.

### The wire → `wire.json`

The region menu lists **every one of the 151 countries the wire can tag**, named in
full, not only the ones with an article in the current batch. It used to build its
options from the articles themselves, so a country with nothing that day disappeared
from the list and read as *not covered* rather than *nothing today* — and it labelled
each option with the bare ISO code.

Countries with no items are kept and grouped separately (`Nothing right now`) rather
than hidden, because "no items" and "not in scope" are different facts and the reader
should be able to tell which one they're looking at. An article tagged with a code the
table doesn't know gets its own group instead of being silently dropped.

The name table came from the projects repo's `_WIRE_REGIONS` (212 countries, ISO3)
reduced through its `_A2TO3` — but that pair only covers 102 of the 151 codes this
wire emits, so the remaining 49 were completed by hand.



Google News RSS across 69 editions in 35 languages, plus GDELT DOC 2.0 and five BBC World
Service language feeds (39 languages in all since round 9; see that section) — the first two
transports already proven in the projects repo's wire. An item must contain a
human-remains or burial term, and two things are blocked outright:

- **discovery spectacle** — "stunning find", treasure hoards, shipwrecks
- **crime reporting** — homicides, missing persons, coroners

Either would swamp a wire about burial grounds. Items are geo-tagged to a country and,
where the text names one, a subnational region; local-language spellings fold to one
canonical name so "Andalucía" and "Andalusia" don't split one place into two regions.
Topic-classified into return / conflict / development / desecration / institutions,
and the map filters on those.

The five entries in `CURATED` are **unverified by design**. The harvester reports which
returned nothing; delete those rather than leaving them in to look thorough.

---

### Peru — Ministerio de Cultura decisions → `peru_cultura`

The first Latin American permit system on the map read as records. gob.pe's search
page carries its results as JSON; the harvester pages through fifteen Spanish terms,
then reads each candidate's full summary from its own page (the search teaser stops
at 220 characters), and classifies by the resolution's own wording:

| Wording | Kind |
|---|---|
| export of archaeological samples, **and** the text names bone, human or funerary material | `transfer` — often "con carácter destructivo": the samples are consumed by analysis abroad |
| research approved on state collections, naming human remains | `holding` |
| approved rescue (PRA), evaluation (PEA), research (PIA) or monitoring plan (PMA) | `excavation` |
| ruling on a CIRA — the certificate that an area holds *no* remains, which a project needs before it builds | `review` |

Forms, guides, delegations and appointments are skipped by rule: they carry no site
and no remains. Placement is the department named in the text, at its capital
(GEO_ADMIN); with none named, the centre of Peru. Refusals and annulments are kept,
with status "refused or annulled".

### US Department of Justice prosecutions → `doj_looting`

justice.gov's press-release API filters by title. Sixteen title terms are read in
full; a release is kept only if it concerns archaeological, burial or cultural
material, describes a case (charged, pleaded, sentenced, forfeited, returned), **and**
names human remains, a grave, a burial or funerary objects. Of 91 releases about site
looting, 27 meet that last test; the rest are arrowheads and pottery, outside this
map's subject. Three of the 27 were fossils (a looted dinosaur skull) and are
excluded, leaving 24. Kind `looting` (unlawful), placed at the state
of the US Attorney's district.

Measured 2026-10-19: 233 records — 29 exports naming bone or human remains, 20
studies of held remains, 53 interventions, 131 CIRA rulings. Most of the ministry's
3,175 export authorisations describe "muestras arqueológicas" without saying what
they are; those are not counted as remains, because the summary does not say so.
Further reading would need the annex PDF of each resolution.

### Three sources that never ran

`propublica_holdings`, `wikidata_graves` and `institution_investigations` were
written and documented but never added to the daily source list, so no run called
them. The live file confirmed it: 3,298 records, none from those three. Now listed.
ProPublica alone returns 4,164 institutions (measured 2026-10-19).

**Wikidata rate limits.** Tested from a shared IP, Wikidata answered "Aggressively
rate-limiting to 1 req/min" with a 1,000-second wait. The cause was the memorial
query: every memorial on Wikidata, filtered afterwards by label. It now asks only
for items that commemorate (P547) a massacre or genocide — smaller and more exact.
Wikidata queries are serialised with a gap between them, a short 429 is waited out,
and a long one skips Wikidata for that run.

**A source that returns nothing keeps yesterday's rows.** A whole register going to
zero overnight is almost always an outage or a ban, not every record withdrawn.
Sources that return even one row are replaced in full, as before.

## 3. Pending — real registers, no verified machine route yet

| Register | What blocks it |
|---|---|
| **NPS National NAGPRA tables** (`apps.cr.nps.gov/nagprapublic`) | **Loaded 2026-12-24** as `us_nps_nagpra` (Inventories and Unclaimed Lists). See "Round 11, item 8". The notes below on the discovery fetcher are history. |
| **Western Australia s.18 consents** (DPLH) | **Loaded 2026-12-23** as `au_wa_s18`, from the Minister's published decision lists. See Round 7. |
| **Queensland CHMP register** | **Loaded 2026-12-23** as `au_qld_chmp`, from the state's ArcGIS layer of plan boundaries. See Round 7. |
| **Spain — Mapa integrado de localización de personas desaparecidas** | **Verified 2026-07 as not machine-readable.** The live search tool is georeferenced; the downloadable open-data release dates from 2017 and carries no coordinates at all. See below. |
| **Ireland** — National Monuments excavation licences, excavations.ie | Public; neither confirmed as an API. |
| **EAMENA** | MENA disturbance and looting, with geometry. Account-gated; reuse terms unchecked. |
| **Colombia UBPD** | `datos.gov.co` is Socrata so transport is proven; dataset ids unverified. |
| **Mexico CNB** | Clandestine-grave registry. Publication intermittent and aggregate. |
| **England & Wales MoJ licences** (Burial Act 1857 s.25) | Issued in volume; released only on request. |
| **ICMP** | Fullest record of conflict-grave exhumations anywhere. Publishes reports, not data. |
| **Brazil — IPHAN** archaeological-research authorisations | Published as *portarias* in the Diário Oficial. Rechecked 2026-12-23: in.gov.br does not answer from the workspace or the cloud browser; dados.gov.br has no archaeology dataset; IPHAN's own site has no list. Still pending. |
| **Mexico — INAH** rescue and salvage permits | **Found 2026-12-23**: INAH's open-data site lists the rescue digs it has carried out. Loaded as `mx_inah_salvamentos`; see Round 4. |
| **Colombia — ICANH** preventive-archaeology programmes | Published as resolutions in PDF only. Rechecked 2026-12-23: ICANH's only datasets on datos.gov.co are site registers ("Sitios Arqueológicos de Colombia"), refused on policy, and Bogotá's finds and potential layers are site-location layers, also refused. Still pending. |
| **CWGC** war graves | Cemeteries, not unearthings, and already in the OSM cemetery layer where mapped. Recoveries of war dead reach the map through the wire (CWGC, DPAA feeds). |

### The NPS grids now probe for themselves

`fetch_nps_nagpra_grid()` was a dead stub. It is now a **discovery fetcher**: it reads
the grid page, pulls any DataTables `ajax` target out of the markup, adds a short list
of conventional ASP.NET MVC candidates, and tries each. A candidate counts as found only
if it returns JSON whose rows carry at least two recognisable columns (museum / agency /
state / individuals). Everything it tries and finds is printed.

This runs in Actions, which has the open-web access the build sandbox lacks — so run 1
either wires the source or tells you exactly what to put in `NPS_GRID_PATHS`. If it
fails, open the network tab on `/Home/Inventory`, copy the URL the grid calls, and set
that env var; no code change needed.

Worth the effort because these two tables are the only place a **count of individuals
still held per institution** exists. The Federal Register shows remains only once an
institution has decided to move them, so an institution that has never filed a notice is
invisible everywhere except here. Records land as `kind="holding"` at state level — a
category the taxonomy has always defined and no source had filled.

---

### Spain settles a question rather than opening one

Spain publishes grave coordinates deliberately, so families can find their dead —
which looked like grounds to exempt it from the blur. But **Ley 20/2022 art. 17** both
mandates the map *and* requires the zones it names to receive *preservación especial*.
Spain publishes and protects at once. So the blur stays even there. Separately, the
data isn't harvestable anyway.

---

---

## 3a. Refused on policy — data that should not be published

Everything in section 3 is a source we cannot yet **get**. This section is the first
category refused because it should not be **published**.

### Registers of site locations

Discovered while evaluating New Zealand: **ArchSite** holds around 80,000 recorded
archaeological site locations and exposes real GeoServices, WMS and WFS endpoints
through an ArcGIS Hub. NZ district councils separately publish *Archaeological & Waahi
Tapu Sites* layers on CKAN. The federation sweep, searching for burial and cemetery
terms, would find exactly those layers.

They are refused, for two independent reasons:

1. **The blurring gate is not sufficient protection for a register.** Coarsening one
   grave to a 5 km cell hides it in the noise. Coarsening a register of thousands of
   sites still discloses *which cells contain them* — and for **wāhi tapu**, sacred
   places held deliberately un-public by the communities they belong to, that
   disclosure is the harm.
2. **A register is not an unearthing.** Nothing has happened, nobody applied, there is
   no decision and no accountable actor. It fails this map's own definition of a record
   twice over.

`_is_site_register()` refuses these at **dataset level**, before a single point is read,
and the check runs *before* the burial vocabulary so a layer that matches both is still
refused. The run diagnostic prints how many datasets were refused this way, so the
refusals are visible rather than silent. Terms covered include wāhi tapu in three
spellings, site recording schemes, ArchSite, sacred and restricted sites, archaeological
site registers and inventories, `carte archéologique`, `Denkmalliste`, `Fundstellen`,
`sitios arqueológicos`, and tumulus and barrow inventories.

ArchSite is also subscription-gated, but that is beside the point — it would be refused
if it were wide open.

## 4. Honest-coverage statement

- **No coverage percentage.** No dataset holds the true global count of unearthings,
  so any figure would be invented. The shape of the sample is described instead.
- **Counts are never estimated.** `_mni()` extracts a number only after an explicit
  "at least / a minimum of / a total of". Absence means the source was silent, never
  that the number is small.
- **Coverage is weighted to statutory regimes.** Countries with repatriation law and
  heritage-permit systems generate records; countries without them generate silence.
  Sparse regions are sparse in the *records*, not necessarily in the ground.
- **The same caution applies to the wire.** An empty wire for a region is a gap in
  reporting, not evidence that nothing is happening — the map says so in place of the
  empty list.
- **`posture` is not a quality score.** A repatriation and a permit to destroy are both
  here. `harm` / `watch` / `redress` / `unlawful` keeps them distinct; `impact` carries
  magnitude only. A large repatriation is a large event, not a bad one.
- **The lenses are curated, and curation rots.** 63 entries across 8 lenses; 56 carry a
  URL, 7 carry a search string instead because no URL was verified — that is the honest
  form, not an omission. `check_lenses.py` verifies the rest weekly and distinguishes
  *dead* from *blocks bots* (403/405 on an automated request is not a dead link). Dead
  links are **greyed out and labelled, not deleted**: a resource that has vanished
  tells you an office closed, which is worth knowing.

---

## 5. Lenses — tranche 4

**156 entries across 12 lenses. 101 carry a URL; 55 carry a search string.**

| Lens | Entries | What it answers |
|---|---|---|
| Who is holding them | 12 | Whether a named institution holds ancestors from a place |
| Repatriation & return | 15 | Who is obliged to give them back, and how |
| Whom you must consult | 14 | The parties with a legal right to be at the table |
| Heritage regulators & permit registers | 18 | Who issues permission to disturb |
| Forensic recovery & the disappeared | 15 | When the grave is a crime scene |
| The instruments themselves | 17 | The statutes that create duty, offence and standing |
| How it actually gets stopped | 12 | Stop-work powers, complaint bodies, litigators, money |
| Competence & standards | 8 | Who is qualified, and what good practice requires |
| Records & archives to pry loose | 15 | Where an institution's own account survives |
| Monitoring & imagery | 9 | Watching ground you cannot stand on |
| Erosion, thaw & fire | 7 | The driver with no permit and no applicant |
| Watchdogs, press & allies | 14 | Who is already doing this work |

Tranche 1 built the eight core lenses. Tranche 2 added *Who is holding them* and *How it
actually gets stopped*, and roughly doubled the rest with non-anglophone depth. Tranche 3
added the two lenses below, plus the NPS Summaries, newspaper-notice and grants tables,
Hawai‘i's burial-council regime (the one US state system that works differently from
every other), and 36 CFR 800.

### Competence & standards

Knowing a permit exists, and knowing how to challenge it, still leaves the question of
**who is qualified to do the work and what competent practice requires**. Without that,
"the consultant's report was inadequate" is an assertion rather than a finding. CIfA and
BABAO publish the standards an accredited practitioner can be held to; the Register of
Professional Archaeologists has a public grievance procedure. Also here: what
ground-penetrating radar can and cannot show — it finds soil disturbance, not bodies, and
that distinction has been central to the residential-school reporting — and the published
guidelines on destructive sampling for ancient DNA, which consumes the remains.

### Erosion, thaw & fire — and the blind spot it names

Every register this map harvests is a **consent or compliance regime**: someone applied,
someone decided, someone filed. Erosion, permafrost thaw and wildfire unearth remains
with **no permit, no applicant and no accountable party**. No register records them, so
the dot layer is structurally blind to them.

This is not a missing feed, and adding one would not fix it — the thing that generates
the records does not exist for this cause. The lens is a partial answer: it points at the
monitoring projects and volunteer networks that do the recording instead (SCAPE/SCHARP,
CITiZAN, the Climate Heritage Network). The map states this as design note 7 so a quiet
coastline reads as the map's limit rather than the ground's, and `_meta.blind_spot` in
`lenses.json` carries the same warning with the data.

The harvester's `trigger` vocabulary has always included `erosion`. Until tranche 3 no
lens supported it, which meant the taxonomy could label a cause it could not help with.

---

Weighted toward jurisdictions with published regimes. **Absence of a country here is
absence of a published regime, not absence of the problem** — that warning sits in the
file's own `_meta` so it travels with the data.

Run `Check lens links` first; treat its `dead` and `redirect` output as the punch list.


## Audit, 2026-12-22

**Records.** 10,140 of 17,567 records were false: the harvest asked Wikidata for the wrong
category numbers, so fire stations came in as mass graves, oil fields as ossuaries, gyms as
charnel houses and engineering colleges as Magdalene laundries. `repair_records.py` now runs
after every harvest, discards them and fetches the right categories (10,492 sites). It also
corrects labels on UK planning applications, open-data cemetery lists, NAGPRA notices and
Regulations.gov comments. 794 portal rows that are not about burial, or do not say what they
are, sit in `remains_set_aside.json.gz`. The two wrong searches have been removed from
`harvest_remains.py`; `repair_records.py` is now the only place Wikidata categories are kept.

**Memorials.** The memorial search had correct numbers but had never put a record on the map.
It now runs in `repair_records.py`: places that Wikidata says commemorate a massacre or genocide.

**Contact address.** The scripts identify themselves to other sites with the map's public
address, not a personal email. Wikidata and OpenStreetMap accept a project page as the contact.

**Update bundle.** `apply_update.py` was emptied; it held October copies that would have undone
later changes.

**Resources.** Bodies that serve one region had been tagged GLOBAL and showed under every
country. `lenses.json` now has a `groups` table (treaty and region membership, taken from the
ICC, the UN Treaty Collection, the ILO and the World Bank) and a `parents` table for
territories. Every country has a heritage office; rights bodies come from GANHRI's June 2026
chart and heritage committees from ICOMOS. Sites that had been hijacked or shut were not linked.

**Findings.** Each figure was compared with its paper or the publisher's abstract. Egypt's
24.3% counts looting and encroachment together; it had been described as looting alone.

**Removed.** The fire, thaw and erosion layers. Two had no data behind them.

## Round 1, 2026-12-22

**Cemetery sweep.** Checked across all 11 runs since October, not only the last: every one of
the 8,352 squares has been fetched or confirmed empty. 25 of 26 "empty" squares holding large
towns (Congo, Angola, Zambia, Chad) were re-queried and OpenStreetMap has nothing mapped there.
What is missing now is missing from OpenStreetMap, not from the sweep.

**Links.** `check_lenses.py` stores results by address, not name; offices sharing a name used to
overwrite each other. It retries, records page titles, counts failed checks in a row, and
separates "faulty certificate" from "no answer". Addresses under `try` in `lenses.json` are
likely but unconfirmed, and the map does not show them. Read each title before promoting one:
www.cndrs-comores.org, once a heritage body's address, is now a gambling site.

## Round 3, 2026-12-23: Europe's official registers

New file `harvest_registers.py` fetches official registers and writes
`registers_sites.json.gz`; `repair_records.py` adds them to the map. It runs in
`remains.yml` before the repair step. If a register cannot be reached, its last good
copy is kept.

| Register | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Central register of war graves (Centrální evidence válečných hrobů) | Czech Ministry of Defence, served by CENIA as a WFS (`gis.cenia.cz/geoserver/mo_valecne_hroby`) | Public access with no restriction, per the service metadata; conditions of use are not stated | about 16,000 places | blurred to about 5 km |
| Begräbnisorte der Opfer von Krieg und Gewaltherrschaft | Berlin, Senate Department for Urban Development (`gdi.berlin.de/services/wfs/okg`) | Datenlizenz Deutschland Zero 2.0 | 169 cemeteries | exact (public cemeteries with street addresses) |
| Tombes militaires de 1870-1871 | Archives nationales, through data.gouv.fr | Licence Ouverte 2.0 | 1,415 commune files | blurred to about 5 km |

**Czech register.** It holds graves and also places of commemoration where no one is
buried, and the map service does not say which each place is. So every place is
treated as a grave and blurred. Places that fall in the same 5 km square are drawn as
one mark that lists every place with its own link: the register has an entry in
almost every village, and 16,000 separate halos covered the country. The service's
links use `evidencevh.army.cz`, which loses the record when it redirects; they are
rewritten to `evidencevh.mo.gov.cz`.

**French files.** Each row is a commune where the state set up graves under the law of
4 April 1873. The coordinates are the commune's, not the graves'. Some files concern a
memorial too, and the dataset says some of the graves have disappeared.

**Berlin.** Each row is a cemetery, with the number of single and mass graves of
victims of war and tyranny in it. Kind `war-cemetery`, like Wikidata's war cemeteries.

New kind: `war-grave` (a grave or grave site on a state register). Always blurred:
`repair_records.py` blurs any record of a grave kind from a register (`BLUR_KINDS`),
whatever the fetcher did.

### Checked and not loaded

| Register | Why not |
|---|---|
| **CWGC** (Commonwealth War Graves Commission) cemeteries | Its terms (clause 5.7) forbid scraping and data mining of the site and its data, and limit use to personal, non-commercial use. Refused. |
| **Volksbund** war cemeteries (`kriegsgraeberstaetten.volksbund.de`, about 6,000 sites) | No download, no licence stated; the only route is reading some 6,000 pages. Not loaded. |
| **Poland, register of immovable monuments** (NID, dane.gov.pl dataset 1130, CC BY 4.0) | 4,616 cemetery entries, but the file has addresses only, no coordinates, and NID's REST API was down (checked 2026-12-23). Would need geocoding by place name. Pending. |
| **Poland, register of archaeological monuments** (NID, dataset 210) | A register of archaeological site locations. Refused on policy (section 3a). |
| **Mecklenburg-Vorpommern, Kriegsgräberstätten in M-V** (587 sites) | The metadata lists a viewing (WMS) service only. No download route found. Pending. |
| **Slovenia, register of war graves** | Public by regulation (Pravilnik o registru vojnih grobišč, art. 3), but no machine-readable copy found. Pending. |
| **Czech Ministry of Defence, consents to remove war graves** | Loaded on 25 December 2026 as `cz_mo_decisions`; see "Round 11, item 11". |

## Round 4, 2026-12-23: Latin America

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Minutes of the council's sessions (actas), 1966 to 2026 | Chile, Consejo de Monumentos Nacionales (`monumentos.gob.cl`, read through its JSON:API, `/jsonapi/node/acta`) | No licence stated. Public minutes of a state body; the map keeps a short extract of each item and links to the page of the PDF | 6,082 items from 979 minutes | centre of the comuna named (4,251), capital of the region named (795), or the council's office in Santiago when neither is named (1,036) |
| Salvamentos arqueológicos (rescue digs carried out), 2020 to 2025 | Mexico, INAH, Dirección de Salvamento Arqueológico (`datos.inah.gob.mx`) | No licence stated on the dataset page | 290 digs | capital of the state named (236), or Mexico City, where INAH's national offices are, when none is named |

**Chile.** Each session's minutes are a PDF with numbered items: a letter, report or request,
and what the council decided. `cl_cmn_actas` keeps every item that names human remains,
burials, graves or a cemetery, and sorts it by its own wording: remains found (1,914),
permits and rulings on digging (1,066), works at cemeteries (1,232), remains or samples
leaving Chile for study (218), returns and reburials (291), exhumations (43), and other
decisions that name the dead (1,318). Animal and fossil bone is left out. The council's
answer is shown where the minutes say it plainly (approved 1,229, sent back with comments
551, noted 415, refused 62).

- **Left out by rule:** 316 items that mention the disappeared, the dictatorship's victims,
  human-rights cases or memorial sites. No searches for the disappeared on this map.
- **Placement:** comunas come from Wikidata (class Q1840161, 354 names, CC0) in
  `cl_comunas.json`. A comuna counts only after "comuna de", "localidad de", "en", "de" and
  similar, never as a surname. The council's own addresses (Santiago, Providencia) are not
  read as places.
- **Reading:** 979 minutes listed. 968 had text (most older ones are scans with a text
  layer). 11 are scans with no text and could only be read by OCR: sessions of 1950-1952,
  1961, 1982, 1993, 2011, 19 December 2018 and 25 June 2025. Read state is kept in
  `registers_read.json`, so a daily run downloads only new minutes. The site takes about a
  minute to serve each PDF and each page of its listing, so the listing is read newest
  first and stops at the first page with nothing new.
- **Not every item is a case.** Some items about a cemetery are family vaults in a protected
  cemetery (Punta Arenas, Recoleta). They are kept, as "works at a cemetery".

**Mexico.** `mx_inah_salvamentos` reads INAH's CSV (columns `numero`, `anio`,
`centro_trabajo`, `unidad_ejecutora`, `nombre`, per the published data dictionary). Neither
the workspace nor the cloud browser could reach `datos.inah.gob.mx` or `datos.gob.mx`
(Akamai "Access Denied"); GitHub Actions can. The CSV's address in the dictionary returns
404, so the fetcher reads the link off the dataset page (`/node/10`). First run: 290 digs,
2020 to 2025, most in Mexico City and the State of Mexico. The list does not say whether
burials were found; every dig is kept, as the source publishes it. Mexico City boroughs
(alcaldías) count as Mexico City.

### Checked and not loaded

| Source | Why not |
|---|---|
| **Argentina, Boletín Oficial** (INAI resolutions on returning Indigenous remains, Law 25.517) | The site answers automated requests with "Acceso automatizado no permitido". Refused. |
| **Argentina, INAI restitutions** | No list published; only news items. datos.gob.ar holds a list of Indigenous communities, not of restitutions. |
| **Brazil, IPHAN** | See section 3. |
| **Colombia, ICANH** | See section 3. Its open datasets are site registers, refused on policy. |
| **Chile, datos.gob.cl** | Holds the list of declared monuments only, not decisions. |
| **Ecuador, INPC** | Grants research and export permits (gob.ec lists the procedures) but publishes no list of them. |
| **Uruguay, Comisión del Patrimonio Cultural de la Nación** | Grants archaeology permits; no published list found. |
| **Peru** | Already loaded (`peru_cultura`). |

## Round 5, 2026-12-23: Africa and the Middle East

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Notices on sahra.org.za: tenders, declarations, pages on returns (2019 to 2026) | South Africa, South African Heritage Resources Agency (read through WordPress's `/wp-json/wp/v2/posts` and `/pages`) | No licence stated. Public notices of a state agency; the map keeps the first 600 characters and links to each notice | 48 of 790 notices | town named (30), province capital (2), SAHRA's office in Cape Town (16). One is in Botswana (Gaborone) |
| Hadashot Arkheologiyot: Excavations and Surveys in Israel, volumes 108 to 139 | Israel Antiquities Authority (`hadashot-esi.org.il`) | No licence stated. Published journal; the map keeps one or two sentences of each report and links to it | 769 of 4,667 reports | grid reference converted (742), or the Authority's office in Jerusalem (27). Every mark blurred to about 5 km |

**South Africa.** `za_sahra_notices` keeps every notice or page whose title or opening names
graves, burials, human remains, coffins or reburial. By kind: works at graves (18),
declarations of graves as national heritage sites (13), reburials (6), exhumations (4),
returns of ancestral remains (2), reports of disturbed remains (2), searches for a grave (3).
The stage is taken from the notice's category (tender open, closed, cancelled, bids received,
awarded) or, for declarations, from its wording (intention to declare, declared).

- **Left out by rule:** 3 notices about South Africans who died in exile, victims of
  apartheid raids (Matola) and political prisoners, the same rule as for Chile's dictatorship.
  The rule reads each notice's own wording. Some notices about the same programme do not say
  so (the tender for remains in Zambia, the homecoming at Waterkloof, the two graves at
  Maitland and Gugulethu) and are kept.
- **Places:** `za_places.json` holds 3,059 place names in South Africa and Botswana and the
  capitals of the neighbouring countries, from Wikidata (CC0). A name counts only after "in",
  "at", "near", "from", "of" or before a comma or "province". Pages, which tell a life story,
  are placed only by their title.

**Israel.** `il_hadashot` reads each report once and keeps it if its own text says graves,
tombs, burials or human bones were found, exposed or excavated in that dig (negated phrases
such as "no skeletal remains" and animal skeletons do not count), or if its title names a
tomb, cemetery or burial. 2,526 reports name none of these words. Most of the rest that are
not kept mention a burial only in passing, usually an earlier find nearby. Surveys (302) are left out: they list sites
rather than dig them.

- **Placement:** the grid reference (New or Old Israel Grid, written to 1 m, 10 m, 100 m or
  1 km) is converted to latitude and longitude in plain Python (checked against pyproj to
  within metres), the country is read from that point, and then the mark is blurred to about
  5 km. The reference is removed from the quoted text. 129 reports fall in the West Bank and
  are shown under Palestine, as the map's country shapes have it.
- **Who dug:** 746 by the Israel Antiquities Authority, 5 by the Archaeological Staff Officer
  of Judea and Samaria, the rest by universities and projects.
- **Reading:** 4,667 reports in 22 volumes were read once from the workspace; the read state is
  in `registers_read.json`, so a daily run reads only new reports (up to `HA_MAX_NEW`, 400).
  The journal says it is moving to `publications.iaa.org.il`.

### Checked and not loaded

| Source | Why not |
|---|---|
| **SAHRIS** (South Africa) | See section 2: the old system is an archive that does not answer, the new one blocks automated visits. |
| **Heritage Western Cape** (`hwc.org.za`) | Its committees decide burial-ground permits in the Western Cape. The site answered with a server error (500) from the workspace and the cloud browser. Try again. |
| **EAMENA** | Still account-gated, and a register of sites. Refused (section 3a). |
| **Turkey, regional conservation councils** (`korumakurullari.ktb.gov.tr`) | Publish meeting agendas as PDFs, with items on illegal digging and graves. Reachable. Not read this round: the agendas give parcel numbers and site grades, so a fetcher must place items at district level only. Worth a round of its own. |
| **data.gov.il** | No dataset on antiquities or excavations. |


## Round 6, 2026-12-23: Asia and the Pacific

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Lists of international and domestic repatriations | New Zealand, Museum of New Zealand Te Papa Tongarewa (`tepapa.govt.nz/international-repatriation`, `/about/repatriation/domestic-repatriation`) | No licence stated. Public lists; the map keeps the holder, city and year of each return and links to the list or to Te Papa's report | 129 returns from abroad, 33 returns to iwi | institution's own point from Wikidata (88), city the list names (74, from Wikidata), Te Papa for returns to iwi |
| Count of Ainu remains moved to the memorial at Upopoy, and the list of those remains by place of origin (as of 2026-11-20) | Japan, Ministry of Land, Infrastructure, Transport and Tourism, Hokkaido Bureau (`mlit.go.jp/hkb/hkb_fr1_000008.html`) | Public Data License 1.0 (PDL1.0), with attribution | 24 holders, 66 places of origin, the memorial itself | holder's own point from Wikidata; places blurred to about 5 km |
| Survey of Ainu remains held by universities (April 2019) | Japan, Ministry of Education (MEXT) | MEXT's terms of use, compatible with CC BY 4.0 | 12 universities | as above |
| Survey of Ainu remains held by museums (1 June 2022, revised) | Japan, Agency for Cultural Affairs (`bunka.go.jp`) | No licence found on the agency's site; only the counts are used | 18 museums | as above; 3 museums with no point on Wikidata sit on their town |

**New Zealand.** `nz_tepapa_repatriations` reads both tables live. A return from abroad is a
`repatriation` placed at the institution that gave the remains back: on its own building where
Wikidata has a point for an institution of that name within 60 km of the city Te Papa gives
(49 institutions, `TP_INST`), otherwise on that city (`TP_CITY`, 87 names). Some "cities" in the
list are counties or states (Bedfordshire, Connecticut, Tasmania); those that are not matched to
a building sit on the county or state. Returns within New Zealand are `reinterment` records at Te
Papa, which made them; four of them (2023) are plaster casts, and the popup says so. The list
does not give the number of ancestors in each return.

**Japan.** `jp_ainu_remains` finds MLIT's two PDFs by their link text, so a new edition is picked
up. Holders get one record each, with every count the three sources give for them (held in
2019 or 2022, moved to the memorial by 2026-11-20). Institutions with remains moved are
`transfer` (it is not a return); those still listed as holding are `holding`. The 134-page list
of remains at the memorial is read section by section (one section per town, island or the
Kurils): each becomes one `exhumation` record at the town's Wikidata point, blurred to about
5 km, with the number of entries, the dates given and who held them. 1,629 entries in 66 places;
68 more entries have no place and are not mapped. One person can be listed under two or three
towns when the record is unsure; the popup says so. Kunashir, Iturup and the Kurils fall in
Russia on the map's country shapes.

### Checked and not loaded

| Source | Why not |
|---|---|
| **Japan, Nara National Research Institute, 全国文化財総覧 (Comprehensive Database of Archaeological Site Reports)** (`sitereports.nabunken.go.jp`) | The richest lead in the region: 147,517 site abstracts from excavation reports, each with type (墓, 古墳 and so on), main features, place and reason for the dig. Like Hadashot, these are digs, not a register. But the site answered 429 ("access concentrated") to the workspace, the cloud browser and the web fetcher for over an hour; one request in about ten got through. No API or export link was seen. Try again, slowly, possibly from GitHub Actions. Its 文化財総覧WebGIS is a site register and stays refused (section 3a). |
| **Turkey, regional conservation councils** (`korumakurullari.ktb.gov.tr`) | Reachable, and the crawl path is now known: `/site-agaci` lists every council's year pages for agendas (gündem) and registration decisions (tescil kararları), as `href='/TR-nnnnn/...'` with single quotes; year pages link meeting pages; meeting pages link PDFs under `/Eklenti/`. About 35 councils, 129 agenda pages and 193 decision pages at the top level. Items name illegal digging (kaçak kazı) at tumuli and necropoleis, rock tombs and martyrs' graves, with parcel numbers: place at district level only. Too large for this round. |
| **South Korea, data.go.kr** | No list of excavation permits. "Small-scale excavation reports" (15088759) are PDFs under a no-modification licence. Statistics only on index.go.kr. |
| **India, Indian Archaeology – A Review** | The ASI's old PDF addresses (`asi.nic.in/nmma_reviews/...`) answer 503; the new site does not list the volumes. |
| **Japan, MEXT pages on regional returns** (Urakawa 2020, Kushiro 2024, remains from Australia 2022) | The lists of remains they offered are withdrawn ("公開は終了しました"); only the procedures remain. |

## Round 7, 2026-12-23: United States, Canada and Australia

Every US state already had records (ProPublica's holdings alone cover all 50), so the round went
to Australia's missing states and to Canada. Australia went from 1,139 records to about 3,000;
the three new sources below are all decisions on, or applications for, harm to Aboriginal
heritage: the same kind of record as the NSW permits (`nsw_ahip`). No province of Canada checked
publishes an open list of permits or decisions; Canada stays as it was (195 records, nearly all
from Wikidata).

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Ministerial decisions under s.18 of the Aboriginal Heritage Act 1972: the Aboriginal Cultural Material Committee's yearly lists, 2010 to Nov 2023, and the s.18(3), 18(6A) and 18B lists since | Western Australia, Department of Planning, Lands and Heritage, on `wa.gov.au` (two document collections, 21 PDFs) | wa.gov.au terms of use: reuse for non-commercial purposes with attribution. Publication is required by s.18(3A) | 1,342 decisions (1,160 consents, 117 "no sites", 20 amended, 13 declined, 27 pending, 4 withdrawn) | centre of the mining tenements named (530; DMIRS tenements, live and dead, through SLIP), else the locality (650) or council (36) named (Landgate, through SLIP), else Perth (126) |
| Cultural heritage management plan boundaries | Queensland, Department of Aboriginal and Torres Strait Islander Partnerships: ArcGIS layer `Boundaries/CulturalHeritageBoundaries/MapServer/10` on `spatial-gis.information.qld.gov.au` | CC BY 4.0 (data.qld.gov.au, "Cultural Heritage Data - Queensland series") | 502 plans, 2004 to 2024 (466 approved, 36 proposed) | centre of the plan area |
| Current applications under the Aboriginal Heritage Act 1988 (s.21, 23, 29) | South Australia, Attorney-General's Department, Aboriginal Affairs and Reconciliation (`agd.sa.gov.au/aboriginal-affairs-and-reconciliation/aboriginal-heritage/heritage-applications`) | No licence stated; public consultation page | 14 now. Kept once seen, because the page drops anything older than 12 months | locality named (`sa_places.json`: 2,707 South Australian localities, suburbs, towns, islands and mines from Wikidata, CC0), else Adelaide |

**Western Australia.** `au_wa_s18` reads the two committee pages for every PDF whose link says
"decisions", and reads each table with pdfplumber, cutting rows on the thin black rules (the
peach shading in the old lists is a fill, not a rule, and is ignored). Rows cut by a page break
are joined back. Each row gives the applicant, the land (lot, plan or tenement), the purpose and
the decision with its date (since 2023 also the date published). Tenement numbers in the land
text (`M 45/1083`, `E38/3127`, `ML 4SA`, `M 270SA`, `AM70/282`) are looked up in the DMIRS
layers of live and dead tenements; the mark goes at the middle of their combined box. Otherwise
the first locality, then council, named; place names followed by Road, Street and the like are
skipped. The old yearly lists repeat some pending rows in the next year's list; duplicates are
dropped, keeping the later. All are `harm-permit`; consents are `harm`, and refusals, pending
and withdrawn notices `watch`. The committee's list of reassessments ("Not a Site under AHA",
with place IDs and names) is a site register and is left out. The 18B list has no decisions yet.

**Queensland.** `au_qld_chmp` reads all 502 plans with their geometry (simplified to about
500 m) and marks the middle of each plan's box. The `party` field mixes the names of native
title groups with the private names, postal addresses and phone numbers of individuals. Only
group names are kept ("Jagera People #2", "... Aboriginal Corporation"); individuals' names and
contact details are not published here. 105 plans keep no party name for that reason.

**South Australia.** `au_sa_s23` is incremental (`INCREMENTAL`, state in `registers_read.json`):
it reads the page each day, adds new applications and updates the stage of those still listed
("open for consultation", "consultation closed", or the outcome when the page states one). One
applicant is a private person; the record says "A private landowner" instead of the name.

### Checked and not loaded

| Source | Why not |
|---|---|
| **Australia, Office for the Arts, Indigenous Repatriation Program** | Loaded in round 11 (see "Round 11, item 7"). In round 7 only the national totals were read. |
| **Victoria, approved cultural heritage management plans and permits** | No open list on data.vic.gov.au: only areas of cultural heritage sensitivity and the boundaries of Registered Aboriginal Parties. The Victorian Aboriginal Heritage Register is a site register (refused). |
| **Northern Territory, AAPA Authority Certificates** | The Authority Certificate Public Register can be inspected only on application through the AAPA Online Portal; copies are not allowed and nothing is published digitally. |
| **Tasmania, Aboriginal heritage permits** | Routine disclosures give counts only. No list. |
| **South Australia, geodata** (`location.sa.gov.au`) | Blocked from the workspace (CloudFront, by country). Places come from Wikidata instead. |
| **Canada, British Columbia**, heritage inspection and alteration permits | Kept in APTS, open only to qualified archaeologists; the site inventory is restricted. |
| **Canada, Quebec**, archaeological research permits | Released only on access-to-information requests (two in 2026 asked for the list). Not published. |
| **Canada, Alberta** | The Listing of Historic Resources is a register of lands that hold or may hold sites: refused (section 3a). Permits are not listed. |
| **Canada, Nova Scotia**, heritage research permits | Not published as a list. |
| **Canada, Ontario**, burial-site declarations under the Funeral, Burial and Cremation Services Act | The Registrar's declarations go to the parties; no published list found. |
| **Canada, the federal fund for searches at former residential schools** | Searches for missing children: left out under the rule against searches for the disappeared. |

## Round 8 (2026-12-23): who can help

**Resources.** 60 countries and territories had only one entry in `lenses.json` (their heritage
office). Each now has at least two. 94 entries were added: the police (new kind `police`), the
ombudsman or human rights body, Indigenous bodies (Kalinago Affairs, Department of Chamorro
Affairs, Guyana's Ministry of Amerindian Affairs and the Amerindian Peoples Association, VIDS in
Suriname, Taiwan's Council of Indigenous Peoples, New Caledonia's Sénat coutumier), legal aid,
coroners and forensic institutes (Hong Kong's Coroner's Court, Puerto Rico's ICF), UN human rights
teams where the state has none working (UNAMA, UNMISS, MINUSCA, new kind `un`), and PacLII for
the Pacific. Every address was looked up and its page title read, from the workspace or in search
results where the site refuses automated visits. Where no website could be confirmed the entry
carries a search string, and a `try` address when one is likely (Antigua's ombudsman, Kiribati,
Saint Lucia and St Vincent police, INDECOM, the UN rapporteurs on Eritrea and North Korea, the
Cour pénale spéciale, Taiwan's human rights commission, Laos legal aid, the Sénat coutumier).

Two addresses found on the way are now other sites and were not used: `nevis-nhcs.org` (the
Nevis Historical and Conservation Society's old address) is a betting site, and
`rmigovernment.org` is a betting site. `eha.gov.et`, the Ethiopian Heritage Authority entry
already in the file, now answers with the title "Home - Restaurant Recipe": check it in round 10.

**Guides.** Four countries added, each from the statute text itself: South Africa (National
Heritage Resources Act 1999 s.35, 36, 38), Ireland (National Monuments Act 1930 s.26; 1994 Act
s.14 and s.19), Norway (Kulturminneloven §§ 4, 8, 9, 12, 13, 28) and Sweden (Kulturmiljölag
1988:950 ch. 2). Guides now cover 10 countries. Chile's Ley 17.288 was a candidate, but
bcn.cl did not answer from the workspace.

## Round 9 (2026-12-24): the wire's missing languages

**What was wrong.** The wire carried 410 stories in 12 languages. Nine Google News editions
(Ukraine, Russia, Greece, Denmark, Finland, Japan, Korea, Israel, Egypt) fetched 100 stories
each run and kept none. Two causes in `wire_remains.py`: the topic words for those languages
were only written in Latin letters ("ostanki", "rufat bashariya"), so no headline in Cyrillic,
Arabic, Hebrew, Japanese or Korean script could match; and the folding step stripped every
combining mark, and did not turn Turkish "ı" into "i", so "mezarlık" never matched "mezarlik".
Each edition was also cut to its first 20 stories. All five GDELT calls were refused (HTTP 429)
because they came one second apart; GDELT allows one every five seconds.

**What changed.**
- Folding now strips accents only from Latin, Greek and Cyrillic letters and the vowel marks
  of Arabic and Hebrew, and leaves other scripts whole. Vietnamese is matched with its accents
  on, because folded, "hài cốt" (remains) matches "hai cột" (two pillars).
- `ALLOW` is now grouped by language (`ALLOW_BY_LANG`). New or completed: Russian, Ukrainian,
  Greek, Turkish, Arabic, Hebrew, Persian, Urdu, Hindi, Bengali, Tamil, Telugu, Malayalam,
  Marathi, Swahili, Amharic, Thai, Filipino, Malay, Japanese, Korean, Chinese, Vietnamese,
  Czech, Hungarian, Romanian, Serbian/Croatian/Bosnian, Danish, Norwegian, Finnish. Each word
  was checked against live Google News results in that language, against Wikidata's labels for
  "mass grave", "exhumation", "cemetery", "human skeleton" and "reburial", or against that
  language's Wikipedia (Swahili "makaburi ya halaiki", "mifupa ya binadamu", "kuzikwa upya";
  Amharic "አፅም"; Persian "نبش قبر", "بقایای اجساد", "خاکسپاری مجدد"; Urdu "اجتماعی قبر").
  No word for "missing" or "the disappeared" was added in any language.
- Words left out of a query because they pull in another subject: Marathi "सांगाडा" alone
  (also a steel frame), Japanese "墓地" alone (city notices about plots), Korean "유해" alone
  (also means "harmful"), Turkish "iskelet" (software). Greek "οστά" must stand as a whole word
  ("προστασία" contains the same letters).
- `BLOCK` gained crime words for the new languages: the words for a murderer, a murder case or
  a suspect, not the word for killing, which would also block reporting on massacres and the
  graves they left.
- Each story is stamped with the language its matching words are in, not the edition's: Google
  sends a Danish request the Norwegian feed, and a Filipino query on the Philippine edition
  brings back both Filipino and English stories.
- Country names in the new languages were added for place-tagging (`_COUNTRY_NATIVE`). Arabic
  "مصر" (Egypt) is matched as a pattern, because the same letters begin "مصرع" (death).
- Every story an edition returns is kept (Google gives at most 100). Stories from the last
  `wire.json` that a run does not fetch again are carried forward while they are under 90 days
  old and still pass ALLOW and BLOCK, so a story no longer vanishes when it scrolls off a feed
  or when GDELT is down. The wire keeps the newest 4,000 (about 1 MB; Google's links are long
  and do not compress). Snippets that only repeat the headline are dropped.
- GDELT calls are now six seconds apart and retried. Five GDELT queries were added for
  languages with no Google edition: `sourcelang:persian`, `urdu`, `swahili`, `amharic`,
  `tagalog`. GDELT timed out from the workspace and the cloud browser on 24 December, so these
  are not yet confirmed to return anything.

**Editions.** 69 rows in `_GNEWS_EDITIONS`, each tried from the workspace on 24 December and
returning stories in its own language. New: Arabic for Saudi Arabia, the UAE and Lebanon;
Chinese for China, Taiwan and Hong Kong; Hindi, Bengali, Tamil, Telugu, Malayalam and Marathi
for India; Bengali for Bangladesh; Vietnamese, Thai, Malay, Filipino (query on the Philippine
edition), Czech, Hungarian, Romanian, Serbian; English for Kenya, Nigeria, Ghana, Tanzania,
Uganda, Zimbabwe, Botswana, Namibia, Singapore and Malaysia.

**Refused or not available.**
- Google News has no Swahili, Amharic, Persian, Urdu or Danish edition: the first four come
  back as an English feed, Danish as the Norwegian one. The Denmark row was removed (a run kept
  none of its stories). The English rows for Ethiopia and Pakistan returned the stories other
  editions already had (a run kept 1 and 3 of 100) and were removed. Sri Lanka falls back to
  the US edition and was not added.
- Bing News RSS returned nothing for any of the four.
- VOA's Amharic and Swahili feeds answer but have not been updated since March 2025.
- BBC World Service feeds answer in Persian, Urdu, Swahili, Amharic and Arabic and were added
  as `LANG_FEEDS`. They are general news, so most runs keep nothing from them; what they do
  keep is carried forward. BBC also runs Hausa, Somali, Tigrinya, Afaan Oromoo, Pashto, Nepali,
  Sinhala, Kinyarwanda, Yoruba, Igbo, Burmese, Kyrgyz and Uzbek feeds; those were not added
  because their words have not been looked up.

**Result of the test run (workspace, 24 December).** 3,464 stories in 36 languages (from 410 in
12). 770 carry a country (75 countries). The twelve `CURATED` feeds again kept nothing; six
of them returned no items at all (Hyperallergic, DPAA, CWGC, ICMP, IWGIA, Survival
International). That is for round 10.


## Round 10 (2026-12-24): final check

**Speed and phones.**
- The data files were fetched with a time-stamp added to the address, so every visit
  downloaded everything again (about 8 MB on a phone). They are now fetched with
  `cache:'no-cache'`: the browser asks GitHub Pages whether the file changed (it answers 304 if
  not) and only downloads a new harvest. Checked: GitHub Pages sends an ETag and answers 304.
- The wire (about 1 MB) loads after the records on a computer, and only when its box is opened
  on a phone.
- Mortuaries (38,149) were one 1 MB file. They are now tiled like cemeteries and museums, with a
  0.13 MB world-view file. `TILE_THRESHOLD` in harvest_cemeteries.py went from 40,000 to 30,000
  so the next harvest keeps them tiled. The rows are unchanged.
- Below 860 px the primer and the wire used to be hidden. All four boxes now sit folded at the
  bottom of the screen and open one at a time. The title fits on one line and the view buttons
  scroll sideways on one row. Tested at 390 x 844 with Playwright.

**Wire.** The user chose (24 December) to block animal remains and pet cemeteries, and
graveyards of cars, planes, ships and other vehicles unless the story also speaks of human
remains or bodies. Crime finds and "repatriation" of living people stay, as the user did not
choose to block them. Words: Wikidata labels for "animal cemetery" (Q163778), "aircraft
boneyard" (Q127649), "ship graveyard" (Q331625), "vehicle graveyard" (Q55637013), plus phrases
seen in stories the wire had let through. 30 stories left the wire (3,606 to 3,576).

**Curated feeds**, each tried on 24 December:
- Working: ProPublica, The Conversation, ICIJ, Anthropology News, ICRC, Cultural Survival.
- Moved: Hyperallergic to `hyperallergic.com/latest/rss/` (found in its home page's feed link),
  Survival International to `survivalinternational.org/feeds`.
- Removed: DPAA (403 to the workspace and the cloud browser), CWGC (403), ICMP (`/feed/` sends
  you to the home page; no feed found), IWGIA (no feed found).

**Links.**
- `eha.gov.et` is the Ethiopian Heritage Authority's real site. The title "Restaurant Recipe"
  is left over from the WordPress theme; the page lists museum services, heritage conservation
  and heritage registration. Kept.
- ArchSite (New Zealand): `nzarchaeology.org/archsite` shows a WordPress error. The NZAA home
  page links ArchSite at `nzaa-archsite.hub.arcgis.com`, which answers with the title
  "ArchSite". The resource now points there. Its data is not loaded.
- Of the 47 links the GitHub check marked "dead" or "faulty certificate", eight answered from
  the workspace (archaeology.gov.bd, solomons.gov.sb, aacai.com.au, icomos-serbia.com,
  icomosindia.com, monumentos.gob.cl, palaugov.pw, slunatrust.org). Most of the rest are
  government sites that refuse automated visits; the map already labels them "did not answer
  when checked", not "page gone".
- A sample of three record links per source (90) was opened: none was gone. Federal Register,
  ProPublica and Wikidata answered with bot checks, which a reader's browser passes.

**Wording and facts.**
- The satellite-survey box said imagery misses "roughly nine tenths" everywhere. The study
  (Snyder and Haas, PLoS ONE 2024, doi:10.1371/journal.pone.0292272) found 9.3% on average and
  up to 20%, in two valleys of southern Peru, and its authors say the figures apply only there.
  Looter pits making sites visible is their suggestion, not a result. The box now says this.
- "In much of the world the line sits around a century" had no source. Replaced with the United
  States federal line: 100 years (ARPA, 16 U.S.C. 470bb(1)).
- The cemetery layer note was rewritten in plain words.
- Popups: two records from each of the 31 sources were opened; every one says what the mark is,
  what it means, what you can do and where it comes from.
- Norway guide: lovdata.no confirms that Sámi remains from 1917 or earlier are protected (§ 4
  and § 12).

## Round 11 (2026-12-24): wire topics in every language

**What was wrong.** The wire sorts each story into a topic (Return, Conflict, Development and
so on). The topic words were English, with a few in Spanish, German, Portuguese and Polish.
The wire reads 36 languages, so 3,648 of 3,875 stories (94%) sat under "Other".

**What changed.** `wire_remains.py` has a new table, `_TOPIC_BY_LANG`: about 1,700 topic words
in 39 languages. English rules run first, as before; if they find nothing, the story is checked
in the language it is written in. Stories carried over from earlier runs are sorted again if
they were under "Other".

**Where the words come from.** None is invented.
- Wikidata labels in each language for 57 subjects (genocide, war crime, massacre, war
  cemetery, the world wars, prisoner of war, soldier, repatriation, restitution, auction,
  smuggling, construction, bulldozer, quarry, mine, dam, demolition, vandalism, grave robbery,
  looting, theft, museum, university, protest, lawsuit, indigenous people and others). The
  Wikidata numbers are listed above the table in the script.
- The "mass grave" and "reburial" words checked in round 9.
- A few words read in the wire's own Google News headlines and then checked on Wikidata:
  Vietnamese "liệt sĩ", Japanese 戦没, 戦死 and 遺骨収集, Korean 전사자, Chinese 陣亡 and 战死,
  Bengali শহীদ.
- Every word that matched was read against the headlines it matched. Labels with a second
  everyday meaning were left out (Spanish "mina", French "vol", Dutch "mijn", Turkish "inşa",
  Arabic "تشريح", Japanese 解体, Korean 병사 and others).
- No word for "missing" or "the disappeared" was added in any language.

**Result on the same 3,875 stories.** "Other" fell from 3,648 (94%) to 3,025 (78%). Conflict
43 to 521, Return 164 to 228, Development 7 to 41, Desecration 9 to 29, Institutions 4 to 24,
Trade 0 to 7. The stories still under "Other" are mostly plain cemetery news (new plots, fees,
opening hours), ancient finds and crime finds. No topic exists for those, and none was made up.

**Not done.**
- Polish, Serbian, Greek, Turkish, Filipino, Malay, Swahili and Amharic gained little. Their
  words change form inside a sentence, and Wikidata gives only the dictionary form.
- Tamil and Telugu stories about a dinosaur skeleton sold at auction are on the wire under
  "Trade in remains". The English block words ("dinosaur", "fossil") have no checked Tamil or
  Telugu match yet.

### Round 11, item 2: a lighter first visit (24 December 2026)

No source changed. `remains.json.gz` (3 MB) used to load whole at the start. It is still the
master copy the harvest reads and writes, but the map now starts from `remains_core.json.gz`
(about 0.72 MB): the 13 fields needed to draw the marks, fill the filters and counts, list
records by country and search names. The other fields sit in 40 files,
`remains_detail_00` to `_39` (about 50 KB each). The map fetches one when a record is opened,
and all 40 the first time someone types in the search box.

`split_records.py` writes these files; `repair_records.py` runs it as its last step, and both
harvest workflows commit them. The start file and the detail files carry the same stamp. If
they differ (the page was open across a daily update) or the start file is missing, the map
reads `remains.json.gz` as before.

Checked on old and new pages side by side: same 40,482 records, same filter counts, same
search results for five words, and the same popup text for three records from each of the 31
sources. First visit, data from this site only: 2.26 MB less on phone and computer.

### Round 11, item 3: cleanup

`.github/workflows/wire_remains.py` deleted. It was an old copy (34 KB against 112 KB);
`wire.yml` runs `wire_remains.py` from the top folder.

### Round 11, item 4: four more guides (24 December 2026)

Guides now cover 14 countries (17 guides). Each was written from the statute text on the
official law site, current version:

- **Finland**: Muinaismuistolaki 295/1963 on finlex.fi, last changed 27.6.2025/620. Sections
  1, 2, 11 to 15, 20, 24, 25 a. The Act still names the "archaeological commission"; the
  Finnish Heritage Agency replaced it in 1972 (HE 3/2004). A new law to replace this one was
  proposed by a working group in 2023; it has not been passed.
- **Denmark**: Museumsloven, LBK nr 1017 of 7 July 2025, on retsinformation.dk (no later
  amendment). §§ 24, 25, 27, 29 e, 29 f, 29 j, 29 t to 29 x and the annex. Also read:
  BEK nr 394 of 20 March 2026, made under Act no. 1097 of 15 September 2025, which switches
  off §§ 27 and 29 of the Museum Act for 11 defence sites; several other 2026 orders under the
  same Act do the same for other military projects.
- **Taiwan**: Cultural Heritage Preservation Act on law.moj.gov.tw, amended to 1 July 2026
  (民國115年7月1日). Articles 3, 13, 43, 46, 47, 51, 57, 58, 103, 106, 107. The Act has no
  rule for graves as such; buried remains count as part of an archaeological site.
- **Chile**: Ley 17.288 on bcn.cl (read in the cloud browser; the workspace gets 401 there),
  version from 1 November 2026, last changed by Ley 21.850 of 17 October 2026. Articles 1, 21,
  22, 26, 26 bis, 38, 44. Ley 21.850 rewrote article 26 (20-day deadline, deemed clearance)
  and added 26 bis (minor interventions); neither applies to human remains or bones. The only
  text not yet in force concerns nature sanctuaries (Ley 21.600).

### Round 11, item 5: a third resource for countries that had two (24 December 2026)

**Count before.** Leaving out group codes (`@...`) and state-level codes (`AUS/...`, `USA/...`),
78 countries and territories had exactly two entries in `lenses.json`: the heritage office plus
one other.

**Added.** 69 entries, one for each of 69 of those countries (731 entries before, 800 now).
- **Police, or the ministry in charge of them (61).** Chosen because every one of these
  countries lacked it, and it is where found bones must be reported first.
- **Other kinds, where the police were already listed (8):** the Faroese Parliamentary Ombudsman
  (lum.fo), Brunei's Attorney General's Chambers (law library and BruLaw), Bhutan's Depository of
  Laws (legislation.gov.bt), the UN's Independent Investigative Mechanism for Myanmar
  (iimm.un.org, in place of the police), the ombudsman of St Kitts and Nevis, Saint Lucia's
  Parliamentary Commissioner, the St Vincent and the Grenadines National Trust, and Vietnam's
  national database of legal documents.

**How each address was checked.** The page was fetched from the workspace and its title read
(34 entries). Benin's `dgpr.bj` and Uzbekistan's `gov.uz/en/iiv` came from search results and were
then fetched or read there. The Dominican Republic's police site was confirmed by the GitHub link
check (title read), and Malta's in the cloud browser. That makes 38 entries with a confirmed
address. The other 31 carry a search string; 26 of them also carry a `try` address for the link
check, and 5 have none (Burundi, Niue, Turkmenistan police; St Kitts and Saint Lucia ombudsman).

**Link check of 25 December (02:11 UTC) on the `try` addresses.** Certificate faulty: Gambia,
Laos, Niger, Romania, Zimbabwe, St Vincent National Trust. Refuses automated visits: El Salvador,
Vietnam. Answered but no title read: Ghana (`police.gov.gh`, redirects to `/en/`), Somalia.
Timed out or server error: Belarus, Barbados, China (521), Cuba, Algeria, Egypt, Grenada (500),
Iran, Kenya, Mozambique, Namibia, Saudi Arabia. Name not found: Belize (`police.gov.bz`),
Eswatini (`police.gov.sz`), Seychelles (`police.gov.sc`), Timor-Leste (`pntl.tl`), and the second
Barbados guess. Check these again on a later run before giving any of them a `url`.

**Not used.** `myanmarpoliceforce.org` and `bahamasjudiciary.com` now lead to betting sites.

**Still at two entries (9), and why.** Afghanistan, Eritrea, North Korea and Yemen: no further
body whose site or standing could be confirmed (each already has a UN body or commission).
The Bahamas, Comoros, Equatorial Guinea, San Marino and São Tomé and Príncipe: the police or
ombudsman is already listed and no other body was confirmed. Look these up one at a time.

### Round 11, item 6: Victoria and the Northern Territory checked again (24 December 2026)

Nothing added. Neither place publishes a list that could be loaded the way Queensland's is.

**Victoria.** The state's open data catalogue (`discover.data.vic.gov.au`, searched through its
API for "cultural heritage management plan", "aboriginal heritage" and "cultural heritage
permit", and by listing all 25 datasets of the Department of Premier and Cabinet) still holds
only three Aboriginal heritage datasets: Areas of Cultural Heritage Sensitivity, Registered
Aboriginal Parties (RAP) Appointed Boundaries, and the old Cultural Heritage Management Regions.
None lists approved plans or permits. The plans page on `firstpeoplesrelations.vic.gov.au` says
notices and plans are lodged through ACHRIS, the register's own system, which needs an account.
The Victorian Aboriginal Heritage Register is a site register and stays refused.

**Northern Territory.** `data.nt.gov.au` returns no dataset for "authority certificate" or
"sacred sites". AAPA's information sheet (`aapant.org.au/file/download/72`, file dated
1 July 2026) says the Register of Authority Certificates is inspected on request for a
specified area, electronically or at the Authority's offices, subject to commercial and
secrecy exclusions, and that AAPA does not provide sacred site information in digital GIS
format. Single certificates appear only as appendices to environmental impact documents on
`ntepa.nt.gov.au`; that is not a list.

Check again only if either government announces a published register.

### Round 11, item 7: Australia, returns of ancestors from overseas (24 December 2026)

**Source.** The Office for the Arts' page "International highlights"
(`arts.gov.au/what-we-do/cultural-heritage/indigenous-repatriation/international-repatriation/international-highlights`).
It has 35 entries, from July 2010 to December 2026. Each names the museum, university or
private holder that gave ancestors back, the month, and usually the number and the
communities that received them. It is a list of highlights, not of every return.

**How it was read.** `arts.gov.au` refuses automated visits: the workspace got an empty
reply and the cloud browser got "Your request has been blocked" (403). The web reader holds
only a 2025 copy with one entry. With the user's approval the page was opened once in the
user's own Chrome on 24 December 2026 and read by hand into `au_arts_returns.json`. There
is no fetcher. `au_arts_returns()` in harvest_registers.py only reads that file, so the
daily job keeps the records but never adds new returns. To update: open the page in a
browser, add the new entries to the file by hand, and run
`REGISTERS_ONLY=au_arts_returns python3 harvest_registers.py` then `python3 repair_records.py`.

**What is on the map.** 60 records, one per holder per return (source `au_arts_returns`,
kind `repatriation`). The mark is at the holder (Wikidata coordinates, item number in the
file under `wd`), not where the ancestors were taken from or laid to rest. Five holders
have no building on Wikidata or none named on the page and sit on their city: the Berlin
Society for Anthropology, Ethnology and Prehistory, the Hampshire Cultural Trust
(Winchester), Glasgow Museums, Vienna's Pathology and Anatomy Museum, and the private
collector in Vancouver. The State Ethnographic Collections of Saxony are on the Grassi
Museum in Leipzig for the 2022 return, which that museum hosted, and on Leipzig for the
two 2019 returns. The private holder in the United States (June 2015) has no place on the
page; the mark is in Canberra and the popup says so.

**Numbers.** `count` is set only where the page gives that holder's own number (or its
parts add up to it). Where a return had several holders and the page gives only the total,
the popup shows the total and says the holder's share is not stated. Two splits come from
the Office's own news items, as its search-result text shows them, not from the highlights
page: California, November 2024 (Fowler 3, Natural History Museum of Los Angeles County 2,
Hearst 5, Oakland 4) and Auckland, August 2024 (museum 5, university 1). The record text
says so.

**Left as the page has it, with a note.**
- The Charité's second return has no date on the page. The record has no date and says the
  entry sits between June 2014 and June 2015.
- The page places the Harvard Peabody Museum in "Washington D.C.". The mark is at the
  museum in Cambridge, Massachusetts (Wikidata Q1249027), and the record says so.
- March 2019: the page says "over 30" Old People; the linked release is titled "37
  ancestral remains". No count is set; the text gives both.
- April 2019: "over 53" ancestors from five German holders, with no split.
- March 2011: the Natural History Museum's announcement of more than 130 Torres Strait
  Islander ancestors, with 3 and then 19 returned. No count is set.

**Not used.** Names of living community representatives and their quoted words. The
"Domestic highlights" and news pages were not read: the approval was for this one page.
The Office's totals page gives about 1,819 ancestors returned as of 10 December 2026.

### Round 11, item 8: United States, National NAGPRA's own tables (24 December 2026)

**Source.** The National NAGPRA Program's public database, run by the National Park Service
(`apps.cr.nps.gov/nagprapublic`). It was down from August 2026; it is back. Its pages now
live at lower-case addresses (`/nagprapublic/home/inventory`); the old `/Home/Inventory`
answers 404, which is why the discovery fetcher kept finding nothing. Each table is filled by
a POST to `/home/get...` (`getinventories`, `getunclaimedlists`). The request must carry
`columns[0][data]`, or the reply is empty. `length=-1` is the page's own "All" choice.
The workspace reaches it directly.

**What is loaded** (`us_nps_nagpra` in harvest_registers.py, 473 records, kind `holding`):
- **Inventories**: 11,684 rows, 460 museums, universities and agencies, 75,200 individuals and
  538,834 associated funerary objects "reported in inventories and still pending consultation
  and/or public notice". One record per holder. The rows (holder, state and county of origin)
  are added up per county and shown in the popup. The count linked to a present-day tribe
  comes from the table's own "Culturally Affiliated" filter (3,779 of the 75,200).
- **Unclaimed Lists**: 17 rows, 13 federal agency units. One record per unit, rows kept as they are.

**Where the marks are.** At the holder, never at the place of origin (the table gives only
state and county, and those are text in the popup). `us_nps_places.json` holds a Wikidata
point for 269 holders: the museum itself (`institution`), the university it belongs to
(`parent`), or the park, forest, refuge or base (`unit`). `build_us_nps_places.py` made it:
exact English label or alias, in the United States, inside the state the table gives, one
item only. The matches were read through by hand; wrong ones were removed (a town for a
campus, "State of Indiana", the Madison campus for Milwaukee) and the rules tightened. The
other 200 holders (Army Corps districts, BLM state offices, county societies not on
Wikidata) sit at the middle of their state, and the popup says so. Wikidata began refusing
calls (429, then 500) before a second pass with a looser tie rule could finish; rerunning
the builder on another day may place a few dozen more.

**Kept out.** The NAGPRA Contacts table (names, phone numbers and emails of staff). The
Summaries, Notices, Notices of Intended Disposition and Grants tables were not loaded:
notices already come from the Federal Register (`nagpra_notices`); the others have no
counts of people. They are open and could be added.

**Retired.** `fetch_nps_nagpra_grid` in harvest_remains.py is out of the daily roster.

**Found on the way, not changed: `propublica_holdings` is partly wrong.** Each ProPublica
state page has several tables: (1) institutions located in the state, (2) institutions
anywhere that hold remains taken from the state, (3) tribes, (4) counties of origin. The
fetcher reads every table as if it were the first. So about 2,200 of its 4,163 records are
counties shown as holders ("Parke County ... holding the remains of"), and others are
out-of-state museums placed in the wrong state with only that state's share (Harvard under
Indiana). ProPublica's data is also dated 6 January 2025. Seen in the cloud browser on
24 December 2026 (the workspace gets 403). Fix when the user says which way: keep only
table 1, or retire the source now that the NPS tables are loaded.

### Round 11, item 8, closed: `propublica_holdings` retired (24 December 2026)

The user chose to retire it. 4,163 records removed; 36,852 left. `fetch_propublica_holdings`
is out of the roster in harvest_remains.py, and repair_records.py drops any old rows
(`RETIRED`). The `holding` kind now comes from `us_nps_nagpra` (473 records) and Wikidata.

**What was lost.** ProPublica gave, per institution, how many people had been "made available
for return". The NPS Inventories table carries only those still waiting. The NPS Notices table
(open, not loaded) and the Federal Register notices already on the map (`nagpra_notices`) are
the government's record of what has been offered back, but neither is a per-holder total.

### Round 11, item 9: Japan, Nabunken's 全国文化財総覧 (24 December 2026)

**It answers now, in spells.** `sitereports.nabunken.go.jp` gave 200 to the workspace for
about ten minutes (five pages, 45 to 60 seconds apart), then 429 ("現在アクセスが集中しております")
to every call for the next half hour, 60 to 240 seconds apart, and to the cloud browser too.
The refusal is the server saying it is busy, not a block on one visitor. Ten summaries were
read on the first day.

**What is read.** The Site Summary search (`/en/search-site/p/N?all=人骨&sort=id`): the site
abstracts the database's own search returns for 人骨 (human bone). 4,176 on 24 December, ten
a page. Source `jp_nabunken`, kind `excavation`, one record per summary: site name, kind of
site, age, features and finds as the summary gives them (Japanese, quoted), the body that filed
it, the dig dates, and a link to the report (`/en/<report number>`).

**Slow by design.** `jp_nabunken(prev, state)` reads up to `NB_MAX_PAGES` result pages a run
(default 40), `NB_WAIT` seconds apart (default 60), for at most `NB_MINUTES` (default 45), and
keeps its place in registers_read.json (`page`). A refused page is tried again after two waits.
About 420 pages in all: two weeks of daily runs at best, longer if the server stays busy. Once
the last page is reached (`done`), each run reads only page 1 and the last page, for new
entries. The first page of `sort=id` began at report 148047, so the order is not simply
oldest report first; every summary is keyed by report number and site name, so nothing is
kept twice.

**Two things not yet known.** (1) The page links show "100" as the last page, so the search
may stop at 1,000 results. If the reader sticks at page 100, split the search by prefecture.
(2) Directories list an OAI-PMH address for the database (`/api/oai/request`); not tried. It
may be a kinder way to read, but it serves reports, and the summaries may not be in it.

**Link form.** `https://sitereports.nabunken.go.jp/en/<report number>` (seen in search results
for report 91443; the site's own citation form is the same without `/en`).

**Placement.** On the city, town or ward named in the address, at the point Wikidata gives for it (`jp_places.json`:
1,967 places with a local-government code, from Wikidata, CC0), else on the prefecture. Never at
the site. The street address in the summary is not carried over. The item pages (which hold
coordinates) and the 文化財総覧WebGIS are not read: the WebGIS is a site register (section 3a).

**Not done.** The other 143,000 summaries (no mention of human bone) are not loaded: this map
is about human remains, and the whole set is close to a register of sites. A search for 墓
(grave) or 古墳 (burial mound) as site type would add tens of thousands of sites with no bones
reported; left for the user to decide.

**Law, read on laws.e-gov.go.jp (文化財保護法, 325AC0100000214):** article 92, research digs
need 30 days' notice; article 93, digging for building work on known buried-heritage land
needs 60 days' notice and a recording dig can be ordered first; article 96, a finder must
leave the site as it is and report without delay.

### Round 11, item 10: Turkey, agendas of the regional conservation councils (24 December 2026)

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Meeting agendas (kurul toplantı gündemleri) of the 35 Kültür Varlıklarını Koruma Bölge Kurulu | Turkey, Ministry of Culture and Tourism (`korumakurullari.ktb.gov.tr`) | No licence stated. Public agendas; the map keeps the district, the date, the item number and the subject line, and links to the file | 2,122 agenda items, 2015 to 2026 | centre of the district the row names (Wikidata), never the parcel |

**What it is.** Each council lists, before every meeting, the files it will rule on: province,
district, map sheet, block, parcel, subject, owner, site grade, who sent it, file number.
`tr_koruma_kurullari` (harvest_registers.py) keeps one record for every row whose subject names
a burial place or the dead: mezar, mezarlık, kabir, hazire, şehitlik, türbe, kümbet, nekropol,
tümülüs, lahit, iskelet, kurgan, sanduka, mozole, ostotek, khamosorion, yatır, insan kemiği,
dolmen, fethi kabir, naaş, cenaze. A burial word that is part of a street, quarter or hill name
(Türbe Mahallesi, Mezarlıktepe Höyüğü) does not count.

**The crawl.** `/site-agaci` lists every council's agenda pages (129). Those link year, month or
meeting pages (about 1,400), and those link the files under `/Eklenti/` (5,834: 5,604 PDF, 194
.xlsx, 36 .xls). Çanakkale and Kocaeli serve the PDF itself at a page address (71 more). A file
address answers 302 to a short-lived address on `s3.ktb.gov.tr`. 25 councils publish files; 10
have an empty agenda page (Antalya, Aydın, Bursa, Diyarbakır, Eskişehir, Gaziantep, Kars,
Kütahya, Sivas, Trabzon). The site resets about one connection in ten: retry.

**Read.** 5,905 files, about 108,800 agenda rows. pdfplumber reads the ruled tables; the header
row (İli, İlçesi, Konusu) gives the columns. **2,073 files are scans with no readable table**
(most of Kayseri before 2019, Şanlıurfa, Istanbul councils 2 to 6 in part, Samsun, Mardin in
part). They are marked `-1` in registers_read.json and are not on the map. No OCR was tried:
Turkish table scans read badly, and a misread parcel or place name would be an invented fact.
A few Samsun files carry a poor text layer; their 12 records show the words as the file gives
them.

**Left out on purpose.**
- **1,714 rows that only register a site, redraw its boundary, set its protection group or
  update its file** (tescil, sit sınırı, korunma alanı belirlenmesi, tescil fişi). That is
  register upkeep, and section 3a keeps registers of sites off this map. A row that registers a
  site *and* reports illegal digging there is kept.
- **The councils' registration decisions** (tescil kararları, 193 pages on the same site): a
  register of sites. Not read.
- Map sheet, block and parcel numbers, the owner column and the file number. A name in brackets
  after "yeni mezar projesi" (a new grave for a named person) is dropped.

**How rows are sorted** (by wording, in this order; the popup says so and shows the Turkish):
illegal digging or damage (kaçak kazı, izinsiz kazı, define, tahribat) 404, `looting`; moving
graves or the dead (taşınma, nakil, fethi kabir) 50, `exhumation`; a grave or remains that came
to light (ortaya çıkan) 40, `discovery`; a dig (kurtarma kazısı, sondaj kazısı, kazı izni) 43,
`excavation`; work at a cemetery or tomb 878, `burial-works`; building or other work at an
ancient burial ground 261 and other matters naming a burial place 446, both `review`.
Known misfires: "kazı evi" (dig house) and foundation digging read as a dig; a few rows about
trees or signs at a cemetery read as works.

**Placement.** `tr_places.json`: the 81 provincial capitals and 985 district names with the
point Wikidata gives (district items, P31 Q1147395 and subclasses; 33 districts missing there
were added from the Wikidata item of the district's town, each checked by province). "Merkez"
is the provincial capital. 2,065 records are on a district, 13 on a provincial capital (district
not matched), 44 on the council's city (old Kayseri and Erzurum agendas with no province column
match).

**Daily.** The job reads `/site-agaci`, then only this year's pages (last year's too in January
and February): about 2.5 minutes. Up to `TR_MAX_NEW` new files (default 150) are read, for at
most `TR_MINUTES` (default 30). `TR_ALL=1` crawls every year. `TR_CACHE` points at a folder of
files saved earlier (the backfill used it). The workflow now installs openpyxl and xlrd.

**Law, read on mevzuat.gov.tr (2863 sayılı Kültür ve Tabiat Varlıklarını Koruma Kanunu):**
article 4, a finder must report within three days to the nearest museum, the village headman
or the local governor; article 6 lists rock-cut cemeteries, tumuli, necropoleis, cemeteries and
hazire among protected immovable property; article 9, no building or physical change against a
council decision; article 50, no treasure-hunting licence at protected places, sites or
cemeteries; article 74, digging without a permit to find cultural property, two to five years
in prison.

### Round 11, item 11: Chile's council resolutions and the Czech ministry's report (25 December 2026)

**Chile, `/jsonapi/node/resolucion`: read, nothing loaded as records.** The address answers
(about a minute a page). It holds 15 resolutions, 2019 to 2026, not the council's case
decisions: procedure manuals, calls for owners' opinions on new protected zones, standing
permissions for repairs in two protected zones, the close of the Indigenous consultation on
the Los Lagos hydroelectric project (Resolución Exenta 865 of 2025; it speaks of
archaeological finds and names no remains), and digital stamping of plans. All 15 files were
downloaded and searched for words for remains, burials, graves and cemeteries. One of them is
a scan (Resolución 1 of 2019); its text copy from the Diario Oficial was read instead. Only
one resolution concerns the dead: **Resolución Exenta 379 of 24 July 2026**, which sets what a
physical anthropologist must show to be co-holder of an excavation permit where human remains
are certain to be present. It is a rule, not a case, so it is not a mark on the map (the same
rule as for the minutes: `_CMN_PROCEDURAL`). It was added to Chile's guide in guides.json as a
step. The council's case decisions stay in the minutes (`cl_cmn_actas`).

**Czech Republic, Ministry of Defence: loaded.**

| Source | Publisher | Licence or terms | Records | Placed |
|---|---|---|---|---|
| Decisions on requests to set up, move, change or remove a war grave, 2023 to 2025 | Czech Ministry of Defence, department for war veterans and war graves: yearly reports "Péče o válečné hroby" (`valecnehroby.mo.gov.cz/metodiky-dokumenty-publikace`), section "Správní řízení související s péčí o válečné hroby" | No licence stated. Public reports of a state body; the map keeps up to 900 characters of each entry and links to the page of the PDF | 143 (35, 44, 64) | the municipality or cadastre the entry names, blurred to about 5 km |

**What the reports hold.** Under Act 122/2004 Sb. a "war grave" is a grave with remains or a
place of remembrance (a plaque or monument). Moving one, removing one or changing it beyond
upkeep needs the ministry's written consent, and so does a new one (section 3(2)); doing it
without consent is an offence with a fine of up to 100,000 crowns (section 5). Each report
lists the year's decisions place by place. The handoff spoke only of the removals; the section
holds every kind, and all are loaded: new 53, moved 40, changed 23, moved and changed 16,
removed 5, other rulings 4, sent back as incomplete 2. Answers: approved 109, approved after
the fact 13, refused 8, no consent needed 6, sent back 2, one move approved with its change
refused, one applicant who was not the owner, 3 with no yes or no.

**Kinds.** Most entries are plaques and monuments, so they are `war-grave` (136). Seven were
read by eye and marked because the dead themselves are concerned (`HAND` in the build script):
`exhumation` for Praha 6 Břevnov 2024 (remains of Prussian soldiers to a new ossuary, for a
boiler house), Náchod 2024 (a grave moved 20 m for the I/33 bypass), Praha 3 crypt 2025
(remains lifted for repairs and study at the National Museum, to be returned), Sobůlky 2025
(a grave opened to sort two soldiers' bones), Miroslav 2023 (urns to go to the cemetery; sent
back) and Olešnice 2023 (removal of four German soldiers' graves refused until the remains are
exhumed); `reinterment` for Hlučín 2024 (remains found at Darkovice buried in an existing
grave). Posture is `harm` only for an approved exhumation.

**How it is read.** Nothing is fetched daily. `build_cz_mo_decisions.py` is run by hand: it
reads the three PDFs with pdfplumber, tells headings, place names, body text and photo captions
apart by font (set per year in `REPORTS`), and writes `cz_mo_decisions.json`;
`cz_mo_decisions()` in harvest_registers.py only reads that file. What was asked comes from the
headings the entry stands under; the answer from the sub-heading and the opening words. One
answer was corrected by eye (`DECIDED`: Praha 3, 2023, upkeep that needs no consent).

**Placing.** By the cadastre ("katastrální území") and municipality ("obec") the entry itself
names, matched whole against Wikidata's lists of Czech municipalities (Q5153359) and cadastres
(Q20871353); the queries are in the script. Where a name is shared by villages far apart, the
first two digits of the register number (the region) decide; where nothing decides, no place is
given. A first try matched names against the register's own place list (the CENIA service) and
put three villages in the wrong district (Rudka, Vrhaveč, Hrobice), which is why Wikidata's
full names are used. Every placement was then checked against the region digits. One entry has
no place: "Hodějovice" (2025), where the only village of that name is in Pelhřimov but the
register number in the text (CZE6215) belongs to South Moravia; its mark is in Prague and the
popup says why. One point was set by hand (`EXTRA`: Bohuslavice nad Úpou, a cadastre of
Trutnov, Q110726563). All marks are blurred to the 5 km square, because the reports do not
always say whether a place holds remains.

**Not read.** The report for 2022 is a scan (62 pictures of pages, no text), and this workspace
has no Czech reading software for scans; nothing earlier is published on the page. The
ministry's parcel numbers stay in the quoted text as the report prints them; names of the dead
on memorials are in the report and are public. One slip in the 2024 report is kept as printed:
Bystřice nad Pernštejnem and Jaroměř carry the same register number.

**Next year.** When the report for 2026 appears: download it, run
`python3 build_cz_mo_decisions.py --fonts 2026 FIRST LAST` in the folder to see its fonts, add
it to `REPORTS`, run the build, read every entry that speaks of remains and add lines to
`HAND` where the dead are moved, then
`REGISTERS_ONLY=cz_mo_decisions python3 harvest_registers.py` and `python3 repair_records.py`.

### Round 11, item 12: Hadashot's address checked (25 December 2026)

**No change.** The old address, `www.hadashot-esi.org.il`, still answers: it now forwards to
`hadashot.iaa.org.il`, and the three pages the harvester reads (the volume list, each volume's
list of reports, each report) load there in the same form as before. 44 volumes and 4,667
reports are listed; all 4,667 have been read (769 kept as records), so nothing is waiting.
`publications.iaa.org.il` is up but does not carry Hadashot yet. `HA` in
harvest_registers.py stays as it is. If the forward ever stops, set `HA` to
`https://hadashot.iaa.org.il/` first; move to `publications.iaa.org.il` only once the reports
appear there.

### Round 11, item 13: Wikidata sub-categories (25 December 2026)

**Added: 52 sub-categories, 2,838 new places** (2,863 records now carry a narrower name;
a few were already on the map under a parent category). Records: 38,967 before, 41,805 after.
Nothing already on the map was lost.

How it was checked. For each of the 26 categories in `CLASSES` (repair_records.py), Wikidata
was asked for every sub-category below it (`wdt:P279+`) and how many items with coordinates
each holds, then for the items not already caught by an exact category, with names and
countries, and the doubtful ones were read one by one. The whole-world subclass walk answered
in one go this time, so no country-by-country split was needed. The daily query does not walk
the tree: each category is read with an exact list of its chosen sub-categories (`VALUES ?k`),
so it costs the same number of calls as before.

What came in (largest first): Commonwealth War Graves Commission cemeteries 2,045; France's
nécropoles nationales 234; graves of soldiers of the 1453 conquest of Istanbul (nimelceyş
kabri) 173; military plots in town cemeteries (carré militaire) 106; Stalags 31; United States
national cemeteries 29; gallows hills 25; subcamps 18; Italian military ossuary-shrines 18;
school massacres 17; internment camps in France 16; Japan's national Hansen's disease
sanatoria 13; camps for Roma and Sinti 12; and 37 smaller groups (NKVD special camps, Nazi
"euthanasia" killing centres, Xinjiang re-education facilities, cholera pits, lunatic asylums,
Oflags, Frontstalags, Choeung Ek and others). The full list with numbers is `SUBCLASSES` in
repair_records.py.

Each keeps its parent's kind, so blurring and popups follow the existing rules: mass graves
(cholera pits, polyandria), massacres and execution sites are blurred to about 5 km (73
records); camps, institutions and war cemeteries are not. Italy's military ossuary-shrines
(sacrari) sit under ossuary and war cemetery on Wikidata; they are read as war cemeteries
(signposted public memorials), not blurred. The popup gains one line: "Wikidata files it more
narrowly as: ...". New record field `subcls`; it goes to the detail files.

Left out, and why:
- **Clandestine detention and torture centres** (`Q8343784`, `Q58854609`, `Q2944950`; 245
  places, mostly Argentina, Chile and Uruguay). Many are where the disappeared were held. The
  user chose to leave them out (25 December 2026).
- **Necropolises and old burial grounds** under "former cemetery" (`Q200141`, `Q63883691` and
  ten narrower kinds; about 1,556 places, Latvia 322, Spain 296, Italy 200, Turkey 165, Romania
  165). These are archaeological sites, 861 of them designated heritage sites on Wikidata;
  the map never loads registers of archaeological sites.
- **Events under "pogrom"** (135 sub-categories, 15 items): Holocaust transports, an expulsion
  of 1670, a memorial school. They are events placed at a station or town, not places.
- **"Sack"** under massacre (47): the plunder of a city (Rome 1527, Baghdad 1258). The death
  toll varies from few to very many; the category does not say killing.
- **"Transit camp"** under prisoner-of-war camp (7): mixes refugee reception centres and
  returnee camps (Marienfelde, Gronenfelde) with one POW transit camp.
- **"Tent camp"** (2): army camps in the United States.
- With no new items today, but listed so they come in when Wikidata adds some: military
  cemetery in Israel, foundling hospital.

### Round 11, item 14: the Leprosy Research Center in Tokyo gets its mark (25 December 2026)

The sixth place named by the 2005 inquiry had no mark because it has no Wikidata entry with a
location. Wikidata was searched again by its Japanese and English names: still no entry.

A government source does place it. The Geospatial Information Authority of Japan (GSI,
国土地理院) runs a place-name search (`msearch.gsi.go.jp/address-search/AddressSearch?q=...`).
Asked for ハンセン病研究センター it returns one named place, 国立感染症研究所ハンセン病研究センター, in
Higashimurayama (city code 13213) at 35.76858 N, 139.49984 E. Asked for the address instead
(東京都東村山市青葉町4-2-1) it returns a point 50 m away. The address comes from the health
ministry's outline of the Japan Institute for Health Security, which lists the site as its
Tama campus. The center stands beside Tama Zenshoen, which already has a mark.

The inquiry's chapter (the linked PDF) was read again to confirm the center is one of the six
places. It says the center held two specimens, dissected in 1951 and 1956, with no record
that explains why.

One record added to `remains_use.json`, in the same group as the five sanatoria, so it shares
their popup text. It has no `place` number; the new field `place_src` names GSI. It is an
institution, not a burial place, so the mark is not blurred. 41,806 records.

### Round 11, item 15: known broken or open issues (25 December 2026)

**GDELT.** It is up again, but it refuses about half of all calls with 429 ("limit requests to
one every 5 seconds"), however far apart they are. From the workspace, calls 20 seconds apart
gave: refused, answered, refused. On GitHub the last four wire runs (24 and 25 December) got
answers to between 4 and 6 of the 10 queries, after three tries each. The English queries put a
few stories on the wire (7 kept in the last run). In the last run the language queries that got through (Persian, Urdu)
returned 0 and 1 story and kept none, so GDELT has still added nothing in Persian, Urdu,
Swahili, Amharic or Tagalog. That is thin coverage on GDELT's side, not a fault in the query:
the same query form returns stories in English.
Change made: `_gdelt()` now tries five times, waiting 15, 30, 45 and 60 seconds, instead of
three times. The wire run uses about 15 of its 80 minutes, so there is room.
Tested with a wire run right after the change: 8 of 10 queries answered (5 to 6 before),
9 stories kept from GDELT, run time 31 minutes (15 before). Swahili, Amharic and Persian
answered with no stories; Urdu with one, not kept; Tagalog was refused five times.

**BBC language feeds.** Still kept nothing in the last four runs (Persian, Urdu, Swahili,
Amharic, Arabic). Left as they are, as agreed.

**DPAA and CWGC.** Checked again from the workspace: `www.dpaa.mil` 403, `www.cwgc.org` 403.
Recorded only. No scraping added. CWGC's terms forbid it (see Round 3); DPAA's recoveries
reach the map through news stories on the wire.

**Links.** `lenses.yml` was run again (finished 26 December 00:22 UTC, 13 minutes).

| | 25 Dec | 26 Dec |
|---|---|---|
| working | 418 | 416 |
| forwards to a working page | 108 | 110 |
| refuses automated visits | 67 | 68 |
| faulty certificate | 13 | 13 |
| no answer | 37 | 38 |
| no address (search string only) | 83 | 81 |

- Back since the last check: `www.icomos-serbia.com`, `www.nhri.no`, `dsvh.gov.vn` and
  `www.sametinget.se` (the last two now forward).
- No answer this time, after answering yesterday: `ombudsman.tj`, `www.aacai.com.au`,
  `www.dgpr.bj`, `www.fhradc.org.fj`, `www.mot.gov.zm`. One miss each; not treated as gone.
- The 68 that refuse: 62 answer 403, the rest 401, 405, 406 or 429. These are sites that turn
  away programs, not broken links. Three of them opened from the workspace
  (`www.icanh.gov.co`, `www.ombudsman.gov.ua`, `icomosdevenezuela.blogspot.com`).
- The 38 with no answer: 18 timed out, 9 closed the connection, 8 gave a server error (500,
  502, 503), 2 names did not resolve and 1 forwards in a loop (307). Four opened from the workspace with their own page title: `mvd.gov.kg`,
  `solomons.gov.sb`, `www.palaugov.pw`, and `www.aacai.com.au` (a "one moment" check page).
  21 have now failed five checks in a row, among them `culture.gov.ru`, `www.mcth.ir`,
  `doa.gov.jo`, `heritage.moc.gov.sa`, `www.arts.gov.au` and `www.dcceew.gov.au`, which are
  known to block visits from abroad or from programs. None was removed: a site that will
  not answer GitHub is not proof that the office's address has changed.
- The `try` addresses (63): 2 forward to a working page, 5 refuse, 9 have a faulty
  certificate, 47 gave no answer. None was newly confirmed, so the 26 from item 5 stay as
  `try`.
- The full result for every address is in `lenses_status.json`.

## Round 12 (25 December 2026): construction layer and map changes

**Construction and development projects (new layer).** The projects of the sister
Live Global Project Map (`WelcomeToYourGalaxy/local-map`): 400,076 on the day it was
added, from that map's own feeds (permits, environmental reviews, open-data portals,
OpenStreetMap building sites, World Bank, IATI, Land Matrix, Global Energy Monitor,
EMODnet). Nothing was filtered out.

- Close in (zoom 7 and up) the map reads that map's published tiles
  (`welcometoyourgalaxy.github.io/local-map/projects/index.json` and
  `projects/tiles/t_*.json`, 5-degree squares). The details in an opened box are read
  from those tiles, so they are as current as that map.
- Far out it draws `construction_overview.json.gz`: one real project location per
  0.1 degree square (61,612 squares), written by `build_construction.py`.
  `repair_records.py` runs it as its last step, and `remains.yml` commits the file.
- Only locations are kept in this repository. That map's country guides, write-ups,
  wire, courthouses and other layers were not brought over (user's choice).
- `value_usd` is not shown in the box: some feeds give it in other currencies or
  units (Chile's figures run to 10^15).
- Projects marked `precise: false` by that map say in their box that the place is
  only rough.
- This layer is separate from the two record feeds that already came from that map
  (`projects_crossfeed`, `projects_on_burial_ground`), which are unchanged.

**"Registers not on the map yet" list in the page.** Three entries were removed
because they are loaded now: the NPS National NAGPRA tables, Western Australia's
section 18 consents and Queensland's management plans. Colombia's UBPD and Mexico's
CNB registry moved to a new line, "Left out on purpose", in keeping with the rule
against searches for the disappeared.

## Round 13 (25 December 2026)

**Wire.** "dinosaur" and "fossil" are no longer block words (user's choice): stories about
them stay on the wire. Twenty language feeds were added to `LANG_FEEDS` to stand in for
GDELT's empty searches: Persian (DW, RFI, Etilaatroz, Hasht-e Subh), Urdu (DW, Express,
Jang, Independent Urdu), Swahili (DW, RFI, Mwananchi, Taifa Leo, Habari Leo, Global
Publishers, UN News), Amharic (Fana) and Tagalog (Pilipino Star Ngayon, Remate, Radyo
Pilipinas, Pinoy Weekly). Each answered on 25 December with stories dated 24 to 26
December. A test read 353 stories and kept none: these are general news feeds, so they
add a story only when one on this subject appears. Feeds tried and not used are named in
the comment above the list.

**Australia, returns by Australian museums (new source `au_arts_domestic`).** The Office
for the Arts' "Domestic repatriation" page, read in the user's own browser on 25 December
(the site refuses automated visits). It gives highlights for seven museums for the years
2023-24, 2024-25 and 2025-26. 16 records: one per museum per year wherever the highlight
speaks of ancestors (7 report a return or reburial; 9 report research, talks or approvals
with no return yet). Highlights that speak only of objects are left out. The mark is at the
museum (OpenStreetMap). The file is `au_arts_domestic.json`; to add a year, read the page
in a browser and add entries by hand, then run
`REGISTERS_ONLY=au_arts_domestic python3 harvest_registers.py` and `python3 repair_records.py`.
The page links to one more page, "Museum Grants repatriations 2023-24 to 2025-26", which
was not opened.

**United States, holders at state centres.** 96 of the 200 were placed, from OpenStreetMap's
place search (Nominatim), because Wikidata refused every call for 25 minutes. Each match
was read by hand and 20 were rejected (wrong town or wrong body: for example "Cayuga
Museum" matched a nature centre in Ithaca, and the Bureau of Land Management's state
offices matched unrelated state buildings). 104 holders stay at the middle of their state:
84 of them are districts or whole departments with no single place (Army Corps districts,
"U.S. Dept. of Interior, BIA"), and the rest found no sure match.

**Czech Republic, the 2022 report.** 25 decisions added (167 in all). The scan's pages 15
to 20 were read by machine (tesseract with the Czech language file, fetched from
github.com/tesseract-ocr/tessdata_best), cut into entries by hand and compared with the
page pictures. They are kept in `cz_mo_2022.json`, which `build_cz_mo_decisions.py` now
merges in. "Kladruby" has no district in the report, so it has no place. Not entries: four
"other" requests the report counts without describing, and an opinion on moving the
monument of the 49th infantry regiment at Plotiště for the D35 road.

**Guides and resource notes, wording.** The nine older guides (two US, New South Wales,
Western Australia, England, Scotland, New Zealand, Canada, Spain) and 140 notes in the
twelve topic lists were rewritten in plain sentences. Three facts were corrected while
reading: discovery on federal or tribal land is 43 CFR 10.5 and civil penalties are 43 CFR
10.11 (the section list on ecfr.gov was read); Western Australia's 2021 Act was in force
from 1 July 2023 to 15 November 2023 (not "five weeks"); New South Wales is no longer
"half this map". The 629 country entries use a few fixed sentences and were left as they
are.

**Resources (round 13).** Three entries added (803 in all), each with its page title read
from the workspace: the Red Cross delegations in Afghanistan and Yemen, and the UN Human
Rights Office in Seoul for North Korea. Six countries still have two entries: The Bahamas,
Comoros, Eritrea, Equatorial Guinea, San Marino, São Tomé and Príncipe (candidates tried:
`cndhl.km` has a faulty certificate, `cndhge.org` and `justica.gov.st` did not answer; the
Bahamas National Trust and San Marino's Polizia Civile answered but do not deal with
burial places). The 21 links that never answer GitHub were opened again from the
workspace, with other spellings of each address, and two in the cloud browser:
`solomons.gov.sb` and `icomos-armenia.org` answered; the other 19 refused or timed out
from every place tried. No sign was found that any office has moved, so none was changed.
All 64 `try` addresses were opened from the workspace: 12 answered, 11 of them with a
"checking your browser" page or an error and one with no title, so none confirms its
office and all stay as `try`. Confirming these needs a browser on an ordinary home
connection.


## Round 14 (26 December 2026)

**Construction layer: own copy, rebuilt every three hours.** The note under Round 12
("close in the map reads that map's published tiles") no longer holds. A count showed
why: local-map's `projects/tiles/` folder is not rebuilt by its harvests. It held
401,100 projects from an older harvest, and 145,947 projects of the 25 December harvest
were missing from it. So close in, this map was showing an old list.

- `build_construction.py` now reads local-map's harvest file (`projects.json.gz`) and
  writes `construction_overview.json.gz` (far out) and `construction/` (every project,
  in squares of 5 degrees, cut to 1 or 0.2 degrees where crowded; 1,516 squares).
- `.github/workflows/construction.yml` runs it every three hours and commits only when
  the harvest file has changed. `repair_records.py` and `remains.yml` no longer touch
  these files. local-map itself is still only read.
- Count on 25 December: 400,076 projects listed, 394,685 on the map. 5,391 are left
  off because their feeds give the location in a map grid (metres), not latitude and
  longitude: ckan_ie 4,261, ods_fr 805, arcgis_discovered 272, ckan_ca 27, arcgis_hub 22,
  gem_fossil 4. Turning the numbers back into latitude and longitude was tried and put
  French rows in the Netherlands, so nothing was converted. The repair belongs in
  local-map's harvester.
- Kept per project: name, type, feed, place, status, company, size, dates, description,
  link, and that map's 1 to 5 scale. `value_usd` is still left out. `acres` and `miles`
  are left out because `size` already states them (checked: no row has one without it).
- Marks open at every zoom now, on the globe and the flat map. A far-out mark holds
  only a location; opening it reads its square and shows the project at that spot.

**Japan, Nabunken.** After two daily runs: 49 summaries of 4,176, next page 6. The
server answered 429 to 22 of 24 calls in the last run, and the OAI-PMH address answers
429 too. Nothing to change; it will fill slowly.

**Resources.** Third entry added for Comoros (the national human rights commission;
it has no website, so a search string) and San Marino (the parliament's law archive,
page title read), The Bahamas (the government's law collection, laws.bahamas.gov.bs)
and São Tomé and Príncipe (Legis-PALOP+TL, legis-palop.org, which lists the country).
807 entries. Still at two: Eritrea and Equatorial Guinea. The Bahamas passed an
Ombudsman Act in 2024; no office site could be found, so no ombudsman was added.

**Units that cross 180 degrees.** `gbUnwrapAntimeridian` used to move the smaller part
of such a unit past the map's edge (Chukotka at 180 to 191 east). It now cuts each
shape along the line and draws each part on its own side. A ring that circles a pole
(Antarctica) is left as it is. `gbFitBoth` picks the view: the flat map turns to the
larger side, the globe to the whole unit.

**Facility world-view files packed.** `build_overview.py` now writes whole numbers
(degrees x 1000, about 110 m), sorted, each stored as the difference from the one
before; `facLoadOverview` adds them back up. Cemeteries 1.20 MB to 0.53, museums 0.31
to 0.15, mortuaries 0.13 to 0.06. These files are used only from far out, and on the
globe.

## Round 15 (26 December 2026)

**Construction rows with grid coordinates: placed.** The user allowed a change to
local-map for this. 5,390 of the 5,391 rows are now on both maps (400,075 of 400,076).
Each was converted with the coordinate system its own file or service names, and kept
only if it landed inside a box drawn round its place:
- Ireland, "Planning Application Points" (1,347): the file says EPSG:3857.
- Ireland, three Roscommon County Council files (2,914): the files say EPSG:2157.
- Montreal, "Programmes particuliers d'urbanisme" (26): the file says EPSG:32188.
- Angers, address file (800): x, y are Lambert-93; the same rows carry long, lat and
  the two agree to 7 decimals.
- Eure-et-Loir, rpls (5): its own `epsg` column says 2154.
- Seattle, residential permits (272): columns named LATITUDE and LONGITUDE hold
  state-plane feet (layer system EPSG:2926), within 2 m of the feature's geometry.
- Morgantown WV, demolition permits (22): layer system 102100 (Web Mercator).
- Global Energy Monitor, four Russian fields: latitude and longitude were swapped.
One row is still off (Montreal, "Environment and natural environments"): its file
could not be read from the workspace, so its system is not confirmed. The next
federation harvest reads the file itself and will place it or leave it out.

In local-map: `harvest_projects.py` has "grid-fix" notes (helpers `_crs_name`,
`_to_degrees`, `_ll_grid`; a last gate in `_finish`); `fix_grid_coords.py` is the
one-off repair of saved rows; projects.yml and projects_federations.yml install
pyproj (optional). The earlier failed attempt guessed one system per feed; this one
reads the system per file.

**local-map's `projects/tiles/` folder is not read by its page.** Round 14 said the
page reads that old folder close in. That was wrong. The live page asks only for
`projects.json.gz` (checked by logging its requests, far out and close in). The
folder is a leftover; nothing was changed.

**Seen in local-map, not changed.**
- ArcGIS Hub's search address (`opendata.arcgis.com/api/v3/datasets`) answers 410
  "no longer supported". The `arcgis_hub` feed finds nothing new; its 47,949 rows are
  kept from earlier runs.
- Six workflows retry a rejected push with `git reset --soft FETCH_HEAD`, which
  commits the job's older copy of every other file and so undoes whatever was pushed
  while the job ran. Do not push to local-map while a harvest is running.
- `harvest_projects.py` carries a personal email in its `UA` line.

**Resources.** Ghana Police Service has its address (police.gov.gh; title read by the
link check). The other `try` addresses, the 23 silent links and the Office for the
Arts page "Museum Grants repatriations" were not opened: the user said yes, but
their Chrome was not connected.

## Round 16 (26 December 2026)

**Links opened in the user's own Chrome** (their yes, 25 December; one page title read
per address, nothing else). 63 `try` addresses and 23 links that never answer the link
check.

Confirmed and given their address (title read, or for Antigua the page text):
Antigua and Barbuda ombudsman (ombudsman.gov.ag), UN rapporteurs on Eritrea and North
Korea (ohchr.org), Jamaica INDECOM, Taiwan's National Human Rights Commission, China's
Ministry of Public Security, Romania's police (politiaromana.ro), El Salvador's PNC,
Zimbabwe Republic Police (zrp.gov.zw), Vietnam's law database (vbpl.vn). With Ghana
(round 15) that is 11. 42 entries (53 `try` addresses) are still unconfirmed.

Not confirmed from a home connection either:
- No such name: minculturas.gob.bo, parcsgabon.ga, mict.gov.la, doa.gov.ly,
  museumpng.gov.pg, snicha.gov.sc, snicha.sc, sasa.so, sasa.gov.so, cultura.gov.tl (both),
  ncclhr.org.ly, nccl.ly, cndhmali.com, cps-rca.cf, rslpf.com, police.gov.bz,
  barbadospoliceservice.gov.bb, police.gov.sz, police.gov.sc, pntl.tl,
  comisionnacionaldebusqueda.gob.mx, ino.ba.
- No answer: moic.gov.af (both), anpn.ga, micat.gov.la, mota.ps, senat-coutumier.nc,
  mvd.gov.by, barbadospolice.gov.bb, algeriepolice.dz, moi.gov.eg, police.ir,
  nationalpolice.go.ke, mint.gov.mz, moi.gov.sa. minint.gob.cu reset the connection.
- Faulty certificate: culture.gouv.ml, www.mota.ps, laosecurity.gov.la, nampol.gov.na,
  interieur.gouv.ne, svgnationaltrust.org. vfarhang.tj (both): SSL error.
- Answers, but not with the office's page: rsvgpf.gov.vc forwards to the St Vincent
  government's A to Z index; rgpf.gd loads with no title; police.gov.gm 403;
  police.gov.so 503; gob.mx/cnb 404; atlas.patrimoines.culture.fr "Service en
  maintenance"; legislation.nsw.gov.au stops at a "Just a moment" check (left alone).

The 23 silent links:
- Work from a home connection (kept as they are): icomos-uk.org, shabait.com,
  solomons.gov.sb, canada.icomos.org, cmp-cyprus.org, dcceew.gov.au, entc.org.sz,
  icomos-armenia.org, arts.gov.au. They refuse or drop automated visits only.
- Moved: slunatrust.org now forwards to saintlucianationaltrust.com (title "Saint Lucia
  National Trust"). Entry updated.
- No answer from home either: kons.gov.ba, archaeology.gov.lk, ajbh.hu, cndh.org.dz,
  culture.gov.bh, culture.gov.ru, doa.gov.jo, heritage.moc.gov.sa, uhrc.ug, dpe.gob.ec,
  iancp.nc, mcth.ir. mora.gov.mm: no such name. Nothing removed: one evening from one
  connection does not show an office has gone.

**Australia, the Office's table of museum returns.** The page "Museum Grants—Repatriations,
2023–24 to 2025–26" was read in the user's Chrome on 26 December. It is one table:
ancestors and secret sacred objects returned by seven museums in each of three years
(642 ancestors in all; South Australian Museum 532, Museums Victoria 80, Queensland
Museum 11, Western Australian Museum 9, Tasmanian Museum and Art Gallery 8, Australian
Museum 2, MAGNT 0). No new records: every museum and year with ancestors already had one.
Each of the 16 `au_arts_domestic` records now states the table's number (field `table`).
Five records gain a count from it. Queensland Museum 2024-25 changes from "work towards"
to "returned" (11 ancestors) on the table's word; its highlight describes research only.
The South Australian Museum's highlight for 2025-26 adds up to 248 and the table says
249; the record states both.

**local-map, ArcGIS Hub feed (user's yes).** `opendata.arcgis.com/api/v3/datasets`
answers 410. `fetch_arcgis_hub` now searches `hub.arcgis.com/api/search/v1/collections/
dataset/items` (same search words, same five pages of 100). That search lists items, most
of them a whole service, so `_hub_datasets()` opens each service and takes the layers
named like the search word, or its first layer. Test on two search words: 336 items, and
32 of the first 34 layers answered with features in degrees. Not run end to end here (the
privacy guard refuses commands that run the harvester); the next daily harvest is the
first full run. Check its log line "arcgis hub: N permit items discovered".

## Round 17 (26 December 2026)

**The 42 entries with only `try` addresses.** One web search per office, then a page
read where the search gave a page on the office's own site or a government page about
it. Ten entries changed; 32 (40 `try` addresses) are still unconfirmed.

Given an address:
- Royal Grenada Police Force: `rgpf.gd/index.php/about-us` read (the force's "About us").
  The home page had loaded with no title in the browser pass.
- Namibian Police Force: `nampol.gov.na` and its `about-us1` page read. The `www.`
  form gave a certificate fault in the browser pass, so the address is the bare one.
- Kenya, National Police Service: `nationalpolice.go.ke` read ("Welcome To National
  Police Service").
- Somali Police Force: `police.gov.so/?p=6500` read (title "Police", the force's own
  description). The home page answered 503 in the browser pass.
- Saudi Arabia, Ministry of Interior: a page of `www.moi.gov.sa` read.
- Barbados Police Service: the force's own address is still unconfirmed. The link is
  the government's page `gov.bb/Departments/police-department`, which describes the
  Barbados Police Service.
- Tajikistan, Ministry of Culture: `vfarhang.tj` still fails. The link is the ministry's
  page on the government portal, `egov.tj/site/farhang-tjk` (title "Ministry of Culture
  of the Republic of Tajikistan").
- St Vincent and the Grenadines National Trust: `svgnationaltrust.org` still has a
  certificate fault. The link is the tourism ministry's page about the Trust.
- France, Atlas des patrimoines: the Ministry of Culture's own page "Atlas des
  patrimoines" gives the address `http://atlas.patrimoines.culture.fr`. The site itself
  showed "Service en maintenance" on 25 December; the entry says so.

Seychelles. `seychellescultureinstitute.org` was the National Institute's site (its
"About" page is in a stored copy) and now forwards to `seychellesculturalencounters.com`,
which names a Department of Culture, Arts and National Heritage. The Official Gazette
supplement of 1 June 2026 carries the Seychelles Culture, Heritage and the Arts Act 2026
(Act 7 of 2026, assent 26 May 2026). Section 69 repeals the 2021 Act that set up the
Institute; sections 70 to 72 move its functions, staff and property to the ministry;
section 43 sets up the Seychelles Heritage Agency; section 45 requires its written
approval before an archaeological dig; section 47 requires a finder to stop work and tell
the Agency and the National Monuments Board. The Act has no commencement clause. The
entry now names the Seychelles Heritage Agency and links to the Act. No website for the
Agency was found. The sections were read through a page summariser, not line by line:
worth one direct read of the PDF.

Looked up, nothing confirmed:
- No working site found: Afghanistan MoIC, Bolivia (ministry reorganised in late 2025),
  Gabon ANPN, Laos (heritage and public security), Libya (antiquities and the human
  rights council), Mali (DNPC and CNDH), Palestine MOTA, Papua New Guinea museum,
  Timor-Leste (culture and PNTL), Central African Republic CPS, New Caledonia Sénat
  coutumier, Saint Lucia police, Belize police, Eswatini police, Seychelles police,
  Mozambique PRM, Niger police, Bosnia MPI, Mexico CNB.
- Named by others but not opened: Belarus `mvd.gov.by`, Egypt `moi.gov.eg`, Cuba
  `minint.gob.cu`, Algeria `algeriepolice.dz` (Wikipedia now cites `dgsn.dz`), Iran
  `police.ir`. News or reference pages give these addresses; no page on them was read.
- St Vincent police: the government site carries the force's notices; no page for the
  force itself was found. The Gambia police: `ons.gov.gm/gambiapoliceforce` describes
  the force but gives no contact, so it was not used.
- Somali Academy of Science and Arts: an email of January 2026 gives `www.somasa.gov.so`,
  not yet opened. Two news pages of 2026 call it the Somali Academy of Science, Culture
  and Arts (SOMASCA). Name left as it is until an official page says so.
- NSW Part 6A: `legislation.nsw.gov.au` is the right site (the search index holds the
  Act there) but the exact page was not opened.

## Round 18 (26 December 2026)

**Boundary lines** are pale blue-white (`#bcd0e6`), not gold (user's choice).

**180 degree line.** One islet ring of Fiji in world-atlas goes from -180 to 180 at the same
latitude. `gbUnwrapAntimeridian` skipped that step, so the ring was joined the long way round
the world. The skip now applies only above 80 degrees latitude. The globe gets each country
uncut (`feature.whole`). Antarctica is closed along the pole and its coast is drawn as a line
(`feature.coast`), which removes the circles round the pole.
