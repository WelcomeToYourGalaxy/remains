#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
harvest_cemeteries.py
=====================
Bulk-extract the world's cemeteries and burial grounds from OpenStreetMap and
write them in the SAME flat JSON shape the projects map's facility layer uses
(execmap_local_*.json):

    [lat, lng, name, website, "", address, "", phone]

Only lat/lng/name are required; the rest are filled when OSM has them.

Output (gzipped -- see WHY GZIP below):
    cemetery  -> remains_local_cemetery.json.gz   (landuse=cemetery, amenity=grave_yard)
    crematory -> remains_local_crematory.json.gz  (amenity=crematorium)
    mortuary  -> remains_local_mortuary.json.gz   (amenity=mortuary, shop=funeral_directors)

-----------------------------------------------------------------------------
WHY GZIP
-----------------------------------------------------------------------------
A worldwide cemetery sweep is on the order of half a million to a million features.
At roughly 76 bytes per row that is 45-75 MB of raw JSON: under GitHub's 100 MB
hard push limit, but over its 50 MB warning, and a punishing fetch for a browser
that cannot draw a single dot until the whole file has arrived. Gzip takes it to
roughly 11-19 MB.

The map inflates it client-side with the same dual-path loader it uses for
remains.json.gz, which handles BOTH hosting behaviours: GitHub Pages serves a .gz
file with Content-Encoding: gzip so fetch() has already inflated the body, while a
plain static host sends the raw bytes. It tries JSON first, then gunzips.

Shard artifacts stay uncompressed -- they are transient and never pushed.

-----------------------------------------------------------------------------
LEGAL BASIS  --  why this layer is fine to publish, and where it stops
-----------------------------------------------------------------------------
OpenStreetMap is licensed ODbL 1.0. Extracting and republishing it is expressly
permitted with attribution, which the map carries. Nothing here is scraped from a
gated source.

More importantly, this layer is NOT subject to the unearthings map's blurring
rule, and the distinction is deliberate:

  * A working cemetery is a signposted public place. Its gate has an address, its
    location is on every street map, and people need to find it. Blurring it would
    serve nobody and would break the layer's only purpose -- letting someone find
    the burial grounds near a place.
  * An archaeological burial site, an unmarked grave, or a mass grave is the exact
    opposite: unadvertised, and endangered by publication.

So this harvester takes ONLY tags that denote an established, publicly known
burial facility, and EXPLICITLY REFUSES the archaeological tags:

    included:  landuse=cemetery, amenity=grave_yard, amenity=crematorium,
               amenity=mortuary, shop=funeral_directors
    refused:   historic=archaeological_site, historic=tomb, historic=tumulus,
               historic=memorial, any *:landuse=cemetery lifecycle prefix

The lifecycle-prefixed tags (was:, demolished:, removed:, abandoned:) are refused
here on purpose -- those are unearthing EVENTS and belong to harvest_remains.py,
where the blurring gate applies to them. Keeping the two harvesters apart is what
keeps the policy coherent: this file is a directory, that file is a record of
disturbance.

_reject_archaeological() enforces the refusal per element, so a mis-tagged feature
that carries both a cemetery tag and an archaeological tag is dropped rather than
published.

-----------------------------------------------------------------------------
Why this looks like harvest_local_facilities.py
-----------------------------------------------------------------------------
It reuses the SAME hardening that fixed the box-shaped gaps on the projects map:
it detects Overpass's silent server-side timeout (HTTP 200 plus a "remark" field)
and RECURSIVELY quarter-splits any tile that times out, down to a floor, so dense
regions never come back empty. Cemeteries are far denser than courthouses, so the
default floor is tighter and the default tile smaller.

Run:
    python harvest_cemeteries.py                       # all sets, whole world
    FAC_TYPE=cemetery python harvest_cemeteries.py     # one set
    FAC_TYPE=cemetery FAC_SHARD=3 FAC_SHARDS=24 python harvest_cemeteries.py
    FAC_MERGE=1 FAC_TYPE=cemetery python harvest_cemeteries.py   # fold the parts

Tunables (env):
    FAC_TYPE       cemetery | crematory | mortuary | all   (default all)
    FAC_SHARD      shard index k (0..FAC_SHARDS-1)         (default: unsharded)
    FAC_SHARDS     number of shards                        (default 24)
    FAC_MERGE      1 to merge *_part*.json into one file
    OSM_BUDGET_MIN wall-clock minutes before stopping early (default 150)
    OSM_MIN_DEG    recursion floor in degrees (~0.3125 = 35km) (default 0.3125)
    OSM_TILE_DEG   starting tile size in degrees            (default 2.5)
    CONTACT        contact string for the User-Agent
"""

import os, sys, time, json, glob, gzip, math, zlib, urllib.request, urllib.parse, urllib.error

CONTACT     = os.environ.get("CONTACT", "https://welcometoyourgalaxy.github.io/remains/")
UA          = "remains-map-cemeteries/1.0 (+%s)" % CONTACT
OSM_MIN_DEG = float(os.environ.get("OSM_MIN_DEG", "0.3125"))
# Most minutes ONE square may use before the shard moves on. Without this, one
# square that keeps failing splits into 85 requests and eats the whole budget:
# the 2026-10-21 run had all 64 shards stuck on a single square at the deadline.
TILE_MAX_MIN = float(os.environ.get("OSM_TILE_MAX_MIN", "12"))
TILE_DEG    = float(os.environ.get("OSM_TILE_DEG", "2.5"))
BUDGET_MIN  = int(os.environ.get("OSM_BUDGET_MIN", "150"))

_LAT_MIN, _LAT_MAX = -60.0, 84.0
_LNG_MIN, _LNG_MAX = -180.0, 180.0

# Whole-world mirrors ONLY. overpass.osm.ch was on this list, but it holds
# Switzerland alone: whenever the other two were busy, every tile outside
# Switzerland came back "successfully" empty, was marked empty, and had its
# published cemeteries wiped by the merge -- the 2.5-degree holes on the map.
_EPS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    # Added 2026-12-22 as a spare: private.coffee was answering with a database error.
    # Whole planet, checked in Germany, the US and Brazil.
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# facility type -> Overpass selector (node + way + relation).
# NOTE the absence of any historic=* selector. That is the policy, not an omission.
SETS = {
    "cemetery":  ('node["landuse"="cemetery"](%s);'
                  'way["landuse"="cemetery"](%s);'
                  'relation["landuse"="cemetery"](%s);'
                  'node["amenity"="grave_yard"](%s);'
                  'way["amenity"="grave_yard"](%s);'
                  'relation["amenity"="grave_yard"](%s);'),
    "crematory": ('node["amenity"="crematorium"](%s);'
                  'way["amenity"="crematorium"](%s);'
                  'relation["amenity"="crematorium"](%s);'),
    "mortuary":  ('node["amenity"="mortuary"](%s);'
                  'way["amenity"="mortuary"](%s);'
                  'relation["amenity"="mortuary"](%s);'
                  'node["shop"="funeral_directors"](%s);'
                  'way["shop"="funeral_directors"](%s);'
                  'relation["shop"="funeral_directors"](%s);'),
    # Museums are a DIFFERENT KIND OF LAYER and it matters that the map says so.
    # The other three are places that receive the dead by arrangement. A museum is
    # a place that may be holding ancestors it was never given permission to hold.
    # It is the potential-holder layer -- the physical counterpart to the `holding`
    # records and to the NAGPRA inventories.
    #
    # An OSM museum tag says nothing about whether that museum holds human remains,
    # and most do not. So this layer is explicitly NOT a claim: it is the set of
    # institutions a researcher would have to ask. The map labels it that way.
    "museum":    ('node["tourism"="museum"](%s);'
                  'way["tourism"="museum"](%s);'
                  'relation["tourism"="museum"](%s);'),
}
# Types that are burial grounds, and so subject to the archaeological refusal.
# Museums are exempt: a museum in a listed building carries historic=* and is still
# a museum, not a grave. Applying the burial-site refusal to it would delete the
# holder layer almost entirely.
_BURIAL_TYPES = ("cemetery", "crematory", "mortuary")

# Tags that mean "this is an archaeological or unadvertised burial site".
# Any element carrying one of these is dropped, even if it also carries a
# cemetery tag -- publishing it is what this project refuses to do.
_ARCH_KEYS = ("historic", "archaeological_site", "site_type", "megalith_type",
              "tomb", "ruins")
_ARCH_VALUES = ("archaeological_site", "tomb", "tumulus", "burial_mound", "barrow",
                "necropolis", "megalith", "dolmen", "cairn", "kurgan", "grave",
                "crypt", "catacomb", "ossuary")
_LIFECYCLE = ("was:", "demolished:", "removed:", "abandoned:", "disused:",
              "razed:", "destroyed:", "former:", "proposed:", "construction:")


def classify(tags):
    """Which facility type is this element? None if it is none of them.

    This is what makes the combined query possible: ask Overpass for all four
    selectors at once, then sort the answers here instead of asking four times.
    Order matters -- a museum inside a cemetery is a museum, and funeral_directors
    is checked before the generic amenity fallbacks."""
    t = {k.lower(): str(v).lower() for k, v in tags.items()}
    if t.get("tourism") == "museum":
        return "museum"
    if t.get("amenity") == "crematorium":
        return "crematory"
    if t.get("amenity") == "mortuary" or t.get("shop") == "funeral_directors":
        return "mortuary"
    if t.get("landuse") == "cemetery" or t.get("amenity") == "grave_yard":
        return "cemetery"
    return None


def _reject_archaeological(tags, ftype=None):
    """True if this element must not be published in the facility layer.

    `ftype` scopes the rule. For burial types the refusal is broad: any historic=*
    at all is enough, because the cost of publishing one unadvertised grave is worse
    than the cost of dropping a handful of legitimate old cemeteries.

    For MUSEUMS that same breadth would be wrong -- a museum in a listed building
    carries historic=* and is still a museum. So museums are refused only on the
    burial-site VALUES and on lifecycle prefixes, never on the mere presence of
    historic=*. A demolished museum is still not a facility."""
    burial = (ftype is None) or (ftype in _BURIAL_TYPES)
    for k, v in tags.items():
        kl, vl = k.lower(), str(v).lower()
        if any(kl.startswith(p) for p in _LIFECYCLE):
            return True                      # an unearthing event, not a facility
        if kl in _ARCH_KEYS and vl in _ARCH_VALUES:
            return True
        if burial and kl == "historic":
            return True                      # any historic=* burial feature
        if kl == "archaeological_site":
            return True
    return False


def _tiles(step=None):
    step = step or TILE_DEG
    out = []
    la = _LAT_MIN
    while la < _LAT_MAX:
        lo = _LNG_MIN
        while lo < _LNG_MAX:
            out.append((round(la, 3), round(lo, 3),
                        round(min(la + step, _LAT_MAX), 3),
                        round(min(lo + step, _LNG_MAX), 3)))
            lo += step
        la += step
    return out


def _quarters(s, w, n, e):
    ms, mw = (s + n) / 2.0, (w + e) / 2.0
    return [(s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)]


ALL_SEL = "".join(SETS[k] for k in ("cemetery", "crematory", "mortuary", "museum"))


def _query(sel, s, w, n, e):
    bb = "%s,%s,%s,%s" % (s, w, n, e)
    body = sel % tuple([bb] * sel.count("%s"))
    return "[out:json][timeout:90];(" + body + ");out center tags;"


class _Busy(Exception):
    """The server refused us for load (HTTP 429/503/504). Splitting the box would
    only send it four times as many requests, so the caller waits instead."""


def _overpass_once(ep, q):
    req = urllib.request.Request(
        ep, data=urllib.parse.urlencode({"data": q}).encode(),
        headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as ex:
        if ex.code in (429, 503, 504):
            raise _Busy("HTTP %d" % ex.code)
        raise


def _overpass(q, label="", deadline=None):
    """Return parsed JSON, or None when the box is genuinely too big (server-side
    timeout / out of memory), which tells the caller to split it.

    "Busy" is NOT a reason to split. Waits and retries the same box, backing off,
    until the per-square deadline."""
    wait = 15
    while True:
        too_big = False
        for i, ep in enumerate(_EPS):
            try:
                data = _overpass_once(ep, q)
                rm = str((data or {}).get("remark") or "").lower()
                if rm and ("timed out" in rm or "out of memory" in rm or "error" in rm):
                    too_big = True              # real "box too big" -> split
                    continue
                return data
            except _Busy as ex:
                print("  %s %s busy (%s)" % (label, ep.split("/")[2], ex))
            except Exception as ex:
                # client-side read timeout counts as too big; other errors as busy
                if "timed out" in str(ex).lower():
                    too_big = True
                print("  %s %s failed: %s" % (label, ep.split("/")[2], str(ex)[:60]))
        if too_big:
            return None
        if deadline and time.time() + wait > deadline:
            return None
        print("  %s all servers busy -- waiting %ds" % (label, wait))
        time.sleep(wait)
        wait = min(wait * 2, 240)


def _collect(data, out, stats, ftype=None):
    """out is a dict of type -> rows when ftype is None (combined mode),
    or a plain list when harvesting a single type."""
    for el in (data.get("elements") or []):
        try:
            tg = el.get("tags") or {}
            kind = ftype or classify(tg)
            if kind is None:
                continue
            if _reject_archaeological(tg, kind):
                stats["refused"] += 1
                continue
            bucket = out if isinstance(out, list) else out.setdefault(kind, [])
            c = el.get("center") or {}
            lat = c.get("lat", el.get("lat"))
            lng = c.get("lon", el.get("lon"))
            if lat is None or lng is None:
                continue
            name = (tg.get("name") or tg.get("official_name")
                    or tg.get("operator") or "")
            website = tg.get("website") or tg.get("contact:website") or ""
            phone = tg.get("phone") or tg.get("contact:phone") or ""
            hn = tg.get("addr:housenumber", ""); st = tg.get("addr:street", "")
            city = tg.get("addr:city", "")
            address = " ".join(x for x in [(hn + " " + st).strip(), city] if x).strip()
            bucket.append([round(float(lat), 5), round(float(lng), 5),
                           name[:140], website, "", address, "", phone])
        except Exception:
            continue


def _fetch_recursive(sel, s, w, n, e, deadline, out, label, stats, ftype=None):
    """Query a box; on timeout, quarter-split recursively to OSM_MIN_DEG."""
    if deadline and time.time() > deadline:
        return (0, 1, 0)
    data = _overpass(_query(sel, s, w, n, e), label, deadline)
    if data is not None:
        _collect(data, out, stats, ftype)
        return (1, 0, 0)
    if (n - s) <= OSM_MIN_DEG * 1.5:
        return (0, 1, 0)                   # smallest box, still failing -> give up
    ok = gu = 0; sp = 1
    for (qs, qw, qn, qe) in _quarters(s, w, n, e):
        a, g, s2 = _fetch_recursive(sel, qs, qw, qn, qe, deadline, out,
                                    label + "/q", stats, ftype)
        ok += a; gu += g; sp += s2
        time.sleep(0.5)
    return (ok, gu, sp)


def _outfile(ftype, tag=""):
    """Shard parts stay plain JSON (transient artifacts); the merged file is gzipped
    (it is what gets committed and what the browser fetches)."""
    if tag:
        return "remains_local_%s%s.json" % (ftype, tag)
    return "remains_local_%s.json.gz" % ftype


def _read_rows(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _write_rows(path, rows):
    if path.endswith(".gz"):
        with gzip.open(path, "wt", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
        stale = path[:-3]
        if os.path.exists(stale):
            try:
                os.remove(stale)      # never leave an uncompressed twin to be pushed
            except OSError:
                pass
    else:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------------------
# RESUMABLE SWEEPS
# ---------------------------------------------------------------------------
# A global sweep does not reliably fit in one CI job. The 2026-07-31 run was killed
# at the 180-minute job timeout with a 160-minute harvest budget: one slow tile
# pushed it past the margin, the job was cancelled BEFORE the write, and all 16
# shards produced nothing. Three hours of querying, zero artifacts.
#
# Making the budget smaller only trades coverage for the same fragility. The answer
# is to stop requiring one run to finish: record which tiles are DONE, commit that
# with the layer, and skip them next time. A run that gets a third of the way
# through banks a third; three runs finish the sweep. Progress becomes monotonic
# instead of all-or-nothing.
#
# Both memos live in the same file. `empty` is a coverage optimisation (ocean, and
# it rotates). `done` is progress, and it is cleared when a full sweep completes so
# the next one starts fresh rather than never re-checking anything.
EMPTIES_FILE = "osm_empty_tiles.json"


def _memo_out():
    """Where THIS process writes its memo.

    Sharded runs must write a PER-SHARD file. Sixteen shards uploading the same
    filename with merge-multiple:true collide, and the last writer wins -- which
    would silently discard the resume progress of fifteen shards and make the whole
    resumable design a no-op. Each shard writes its own; the merge job unions them
    back into EMPTIES_FILE."""
    sh = os.environ.get("FAC_SHARD")
    if sh not in (None, ""):
        return "osm_empty_tiles_part%s.json" % sh
    return EMPTIES_FILE


# How long a resume marker may survive before it is treated as a bug rather than
# progress. The failure it guards against: one shard fails persistently, `done`
# therefore never clears, and every later run skips tiles it has already banked --
# so the layer looks healthy and quietly stops picking up new cemeteries forever.
# Fourteen days is two weekly sweeps; if the marker is older than that, resuming is
# no longer what is happening and the sweep restarts.
# Raised from 14. A full sweep at 4 jobs at a time takes several runs, and weekly
# runs reach past 14 days -- at which point the saved progress was thrown away
# and the sweep restarted from the southern edge, never reaching the US/Europe.
# Raised again from 60 on 2026-12-22. sweep_started is only cleared when no shard has
# anything banked, which never happens, so the marker ages although the sweep is healthy:
# by then every one of the 8,352 squares had been fetched or confirmed empty.
DONE_MAX_AGE_DAYS = int(os.environ.get("DONE_MAX_AGE_DAYS", "180"))


# Memo format version. Version 1 memos are DISCARDED on load, because they were
# poisoned: an early broken run recorded 8,268 of the 8,352 tiles as "empty"
# (Germany among them). Known-empty tiles are skipped seven runs in eight, and the
# merge then published only what each run found -- so the layer showed a random
# eighth of the world in 2.5-degree squares. Version 2 records a tile as empty only
# when every part of it was fetched successfully and returned nothing.
MEMO_VERSION = 3   # v2 memos were poisoned by the Swiss-only mirror; discard them


def _tile_key(lat, lng):
    """The sweep-grid key (south-west corner) of the 2.5-degree tile holding a point."""
    la = _LAT_MIN + math.floor((min(max(lat, _LAT_MIN), _LAT_MAX - 1e-9) - _LAT_MIN)
                               / TILE_DEG) * TILE_DEG
    lo = _LNG_MIN + math.floor((min(max(lng, _LNG_MIN), _LNG_MAX - 1e-9) - _LNG_MIN)
                               / TILE_DEG) * TILE_DEG
    return "%.3f,%.3f" % (round(la, 3), round(lo, 3))


def _load_memo():
    try:
        with open(EMPTIES_FILE, "r", encoding="utf-8") as fh:
            j = json.load(fh)
        if j.get("version") != MEMO_VERSION:
            print("  memo is an old-format file (version %s) whose 'empty' list is "
                  "known to be wrong -- ignoring it and sweeping every tile."
                  % j.get("version"))
            return set(), set()
        empty = set(j.get("empty", []))
        done = set(j.get("done", []))
        started = j.get("sweep_started")
        if done and started:
            try:
                age = (time.time() - float(started)) / 86400.0
                if age > DONE_MAX_AGE_DAYS:
                    print("  resume marker is %.0f days old (limit %d) -- a sweep "
                          "has been stuck. Discarding it and starting fresh, so "
                          "banked tiles get re-checked." % (age, DONE_MAX_AGE_DAYS))
                    done = set()
            except Exception:
                pass
        return empty, done
    except Exception:
        return set(), set()


def _load_empties():
    """Tiles that yielded nothing last sweep. Most of the grid is ocean."""
    return _load_memo()[0]


def _save_memo(empties, done, complete, swept_ok=()):
    """Persist the empty-tile optimisation and the resume marker.

    `complete` means this shard finished every tile it was given. When a shard
    completes, its tiles drop out of `done` -- otherwise the sweep would skip them
    forever and never notice new cemeteries."""
    try:
        if complete:
            done = set()
        # Stamp when this sweep began banking, so a marker that never clears can be
        # detected and discarded rather than freezing the layer indefinitely.
        started = None
        if done:
            try:
                with open(EMPTIES_FILE, "r", encoding="utf-8") as fh:
                    started = json.load(fh).get("sweep_started")
            except Exception:
                started = None
            if not started:
                started = time.time()
        with open(_memo_out(), "w", encoding="utf-8") as fh:
            json.dump({"note": "empty = tiles that returned nothing, skipped next "
                               "sweep except a rotating eighth. done = tiles already "
                               "swept by a run that ran out of budget, skipped until "
                               "the sweep completes, then cleared.",
                       "version": MEMO_VERSION,
                       "empty_count": len(empties), "done_count": len(done),
                       "sweep_started": started,
                       "empty": sorted(empties), "done": sorted(done),
                       "swept_ok": sorted(swept_ok)}, fh)
    except Exception as e:
        print("  could not save %s: %s" % (EMPTIES_FILE, e))


def _save_empties(empties):
    _save_memo(empties, set(), True)


def harvest(ftype):
    """ftype='all' runs ONE query per tile covering every facility type.

    This is the speed fix. The old shape asked Overpass for each type separately:
    8,352 tiles x 4 types = 33,408 requests per sweep, spread over 32 jobs that a
    12-wide runner limit had to process in three waves. Roughly five to six hours.

    Overpass unions are free -- asking for cemeteries, crematoria, mortuaries and
    museums in one statement costs about the same as asking for cemeteries alone,
    because the expensive part is the bbox scan, not the number of selectors. So
    one query per tile does the work of four: 8,352 requests, in 8 jobs that fit a
    single wave. Same coverage, same data, a quarter of the traffic."""
    combined = (ftype == "all")
    sel = ALL_SEL if combined else SETS[ftype]
    grid = _tiles()
    shard = os.environ.get("FAC_SHARD")
    if shard is not None and shard != "":
        k = int(shard); nsh = int(os.environ.get("FAC_SHARDS", "24"))
        grid = [grid[i] for i in range(len(grid)) if i % nsh == k]
        tag = "_part%d" % k
        print("== %s: shard %d/%d -> %d tiles ==" % (ftype, k, nsh, len(grid)))
    else:
        tag = ""
        print("== %s: whole world -> %d tiles ==" % (ftype, len(grid)))

    # Tiles that returned nothing last sweep are skipped, except for a rotating
    # eighth that is always re-checked -- so every tile is revisited within eight
    # runs and newly mapped features are still found. Most of the grid is ocean.
    empties, done = _load_memo()
    rot = int(os.environ.get("OSM_ROTATION", str(int(time.time() // 604800) % 8)))
    recheck_all = os.environ.get("OSM_RECHECK_ALL") == "1"
    if recheck_all:
        done = set()
    if done:
        print("  resuming: %d tile(s) already swept by an earlier run" % len(done))

    t_end = time.time() + BUDGET_MIN * 60
    out = {} if combined else []
    stats = {"refused": 0}
    ok = split = gaveup = skipped = preskipped = 0
    swept_ok = set()     # tiles fetched COMPLETELY this run; the merge replaces only these
    for (s_, w, n, e) in grid:
        key = "%.3f,%.3f" % (s_, w)
        if key in done:
            preskipped += 1
            continue                     # swept by an earlier run; resume past it
        # zlib.crc32, not hash(): Python randomises str hashes per process, so
        # hash() picked a different "eighth" every run instead of rotating.
        if (not recheck_all) and key in empties and (zlib.crc32(key.encode()) % 8) != rot:
            preskipped += 1
            continue
        if time.time() > t_end:
            skipped += 1; continue       # out of budget: leave it for the next run
        label = "%s %.1f,%.1f" % (ftype, s_, w)
        before = sum(len(v) for v in out.values()) if combined else len(out)
        tile_end = min(t_end, time.time() + TILE_MAX_MIN * 60)
        a, g, sp = _fetch_recursive(sel, s_, w, n, e, tile_end, out, label, stats,
                                    None if combined else ftype)
        after = sum(len(v) for v in out.values()) if combined else len(out)
        if a > 0:
            ok += 1
            if g == 0:
                swept_ok.add(key)
            if after != before:
                empties.discard(key)
            elif g == 0:
                # empty only if NOTHING failed: a tile whose dense quarter gave up
                # and whose other quarters were sea is not an empty tile
                empties.add(key)
        if sp > 0: split += 1
        gaveup += g
        # Bank only squares that came back COMPLETE. A square that gave up used to
        # be banked too, so it was skipped until the whole sweep finished -- with
        # most squares failing, that meant never. Now it is simply retried next run.
        if g == 0 and a > 0:
            done.add(key)
        time.sleep(0.4)

    complete = (skipped == 0)
    # Each shard saves ONLY its own tiles. It loaded the whole world's memo, so
    # saving everything let 63 stale copies out-vote the one shard that actually
    # re-checked a tile -- a tile once marked empty could never be un-marked.
    mine = {"%.3f,%.3f" % (t[0], t[1]) for t in grid}
    empties &= mine
    done &= mine
    _save_memo(empties, done, complete, swept_ok)
    if not complete:
        print("  RAN OUT OF BUDGET with %d tile(s) unswept. Progress is saved: the "
              "next run resumes from here rather than starting over." % skipped)
    types = sorted(out.keys()) if combined else [ftype]
    for t in types:
        rows = _dedup(out[t] if combined else out)
        fn = _outfile(t, tag)
        _write_rows(fn, rows)
        print("  %s: %d facilities -> %s" % (t, len(rows), fn))
    print("  swept %d tiles (%d ok, %d split, %d gave up, %d over budget, "
          "%d pre-skipped as known-empty), %d refused as archaeological"
          % (len(grid), ok, split, gaveup, skipped, preskipped, stats["refused"]))
    if gaveup:
        print("  NOTE: %d leaves gave up at the %.4f-degree floor -- lower "
              "OSM_MIN_DEG if a gap remains." % (gaveup, OSM_MIN_DEG))


def _dedup(rows):
    seen, merged = set(), []
    for row in rows:
        key = (round(row[0], 4), round(row[1], 4))
        if key in seen:
            continue
        seen.add(key); merged.append(row)
    return merged


def merge_memos():
    """Union the per-shard memos back into one file.

    Each shard only ever swept its own sixteenth of the grid, so the sets are
    disjoint and a plain union is correct. A shard that completed contributes an
    empty `done`; a shard that ran out of budget contributes its progress. The
    sweep as a whole is only complete when every shard's `done` came back empty."""
    parts = sorted(glob.glob("osm_empty_tiles_part*.json"))
    if not parts:
        print("  memo: no shard memos to merge")
        return
    empty, done, swept = set(), set(), set()
    for p in parts:
        try:
            with open(p, "r", encoding="utf-8") as fh:
                j = json.load(fh)
            if j.get("version") != MEMO_VERSION:
                print("  memo: %s is old-format -- its empty list is ignored" % p)
            else:
                empty |= set(j.get("empty", []))
            done |= set(j.get("done", []))
            swept |= set(j.get("swept_ok", []))
        except Exception as e:
            print("  memo: %s unreadable: %s" % (p, e))
    complete = not done
    started = None
    if done:
        try:
            with open(EMPTIES_FILE, "r", encoding="utf-8") as fh:
                started = json.load(fh).get("sweep_started")
        except Exception:
            started = None
        if not started:
            started = time.time()
    with open(EMPTIES_FILE, "w", encoding="utf-8") as fh:
        json.dump({"note": "empty = tiles that returned nothing, skipped next sweep "
                           "except a rotating eighth. done = tiles swept by a run "
                           "that ran out of budget, skipped until the sweep "
                           "completes, then cleared. swept_ok = tiles the last "
                           "run fetched completely; only their rows were replaced.",
                   "version": MEMO_VERSION,
                   "empty_count": len(empty), "done_count": len(done),
                   "sweep_started": started,
                   "empty": sorted(empty), "done": sorted(done),
                   "swept_ok": sorted(swept)}, fh)
    for p in parts:
        try:
            os.remove(p)
        except Exception:
            pass
    if complete:
        print("  memo: sweep COMPLETE across all shards -- resume marker cleared")
    else:
        print("  memo: %d tile(s) banked, %d known-empty. The next run resumes from "
              "here." % (len(done), len(empty)))


def _swept_this_run():
    """Tiles the run that produced these parts fetched completely.

    Read from the shard memos if they are still present; otherwise from the merged
    memo, because the workflow merges one facility type per process and the first
    process's merge_memos() deletes the shard memos."""
    parts = sorted(glob.glob("osm_empty_tiles_part*.json"))
    swept = set()
    if parts:
        for p in parts:
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    swept |= set(json.load(fh).get("swept_ok", []))
            except Exception:
                pass
        return swept
    try:
        with open(EMPTIES_FILE, "r", encoding="utf-8") as fh:
            j = json.load(fh)
        if j.get("version") == MEMO_VERSION:
            return set(j.get("swept_ok", []))
    except Exception:
        pass
    return set()


def _read_published(ftype):
    """Every row currently published for a type -- single file OR all its tiles.

    The old merge looked only for the single file, which does not exist once a type
    is tiled, so for cemeteries there was never a prior to protect and each run's
    partial sweep simply replaced the whole layer."""
    man = _load_manifest()
    spec = (man.get("types") or {}).get(ftype) or {}
    rows = []
    if spec.get("mode") == "tiled":
        for key in spec.get("tiles", {}):
            fn = "remains_local_%s_%s.json.gz" % (ftype, key)
            if os.path.exists(fn):
                try:
                    rows += _read_rows(fn)
                except Exception as e:
                    print("  merge: published tile %s unreadable: %s" % (fn, e))
        return rows
    fn = spec.get("file") or _outfile(ftype)
    if os.path.exists(fn):
        try:
            rows = _read_rows(fn)
        except Exception:
            rows = []
    return rows


def merge(ftype):
    """Fold this run's shard parts INTO the published layer.

    A run never covers the whole world: shards time out, tiles give up, a resumed
    sweep skips what it banked. So this run's rows replace the published rows ONLY
    inside the 2.5-degree tiles it fetched completely; everywhere else the
    published rows stay. A layer can therefore only grow or be corrected tile by
    tile -- it can no longer shrink to whatever one run happened to reach."""
    parts = sorted(glob.glob("remains_local_%s_part*.json" % ftype))
    fresh = []
    for p in parts:
        try:
            fresh += _read_rows(p)
            print("  merge: read %s" % p)
        except Exception as e:
            print("  merge: %s unreadable: %s" % (p, e))
    prior = _read_published(ftype)
    swept = _swept_this_run()
    kept = [r for r in prior if _tile_key(r[0], r[1]) not in swept]
    merged = _dedup(fresh + kept)
    print("  merge: %s -- %d fresh rows; %d of %d published rows kept (outside the "
          "%d tile(s) re-swept completely this run)"
          % (ftype, len(fresh), len(kept), len(prior), len(swept)))
    if prior and len(merged) < len(prior) * 0.6:
        print("  merge: %d rows is far thinner than the existing %d -- keeping the "
              "existing layer" % (len(merged), len(prior)))
        return prior
    if not merged:
        print("  merge: nothing to write for %s" % ftype)
        return []
    _write_type(ftype, merged, len(parts))
    return merged


# ---------------------------------------------------------------------------
# GEOGRAPHIC SHARDING OF THE PUBLISHED LAYER
# ---------------------------------------------------------------------------
# One global file per type worked at 17,000 cemeteries. It does not work at half a
# million: that is roughly 7 MB gzipped and ~40 MB of JSON parsed on every page
# load, which is slow on a desktop and fatal on a phone.
#
# So any type over TILE_THRESHOLD rows is published as a grid of LAYER_TILE_DEG
# cells, and the map fetches only the cells its viewport touches. Small types
# (crematoria are ~119 worldwide) stay as one file, because a manifest lookup and
# a second request would cost more than the file does.
#
# The manifest records which scheme each type uses and how many rows sit in each
# cell, so the map never has to probe for a file that does not exist -- an empty
# ocean cell is simply absent from the manifest and never requested.
LAYER_TILE_DEG = float(os.environ.get("LAYER_TILE_DEG", "10"))
TILE_THRESHOLD = int(os.environ.get("TILE_THRESHOLD", "30000"))
MANIFEST_FILE = "remains_local_manifest.json"


def _cell_key(lat, lng):
    d = LAYER_TILE_DEG
    return "%d_%d" % (int(math.floor(lat / d) * d), int(math.floor(lng / d) * d))


def _load_manifest():
    try:
        with open(MANIFEST_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"tile_deg": LAYER_TILE_DEG, "types": {}}


def _save_manifest(man):
    man["tile_deg"] = LAYER_TILE_DEG
    man["note"] = ("Which facility types are published as one file and which as a "
                   "grid of tiles, with the row count in each tile. The map reads "
                   "this first so it only requests cells that exist.")
    with open(MANIFEST_FILE, "w", encoding="utf-8") as fh:
        json.dump(man, fh, sort_keys=True)


def _write_type(ftype, rows, nparts):
    """Publish one type: a single file if small, a tile grid if large."""
    man = _load_manifest()
    if len(rows) < TILE_THRESHOLD:
        fn = _outfile(ftype)
        _write_rows(fn, rows)
        sz = os.path.getsize(fn) / 1e6
        man["types"][ftype] = {"mode": "single", "count": len(rows),
                               "file": fn, "mb": round(sz, 3)}
        _save_manifest(man)
        print("  merge: %s -> %d facilities from %d parts (%.2f MB gz, single file)"
              % (fn, len(rows), nparts, sz))
        return

    cells = {}
    for r in rows:
        cells.setdefault(_cell_key(r[0], r[1]), []).append(r)
    total_mb = 0.0
    counts = {}
    for key, cr in cells.items():
        fn = "remains_local_%s_%s.json.gz" % (ftype, key)
        _write_rows(fn, cr)
        total_mb += os.path.getsize(fn) / 1e6
        counts[key] = len(cr)
    # a stale single file would otherwise be served forever alongside the tiles
    old = _outfile(ftype)
    if os.path.exists(old):
        os.remove(old)
        print("  merge: removed the old single %s (now tiled)" % old)
    man["types"][ftype] = {"mode": "tiled", "count": len(rows),
                           "tile_deg": LAYER_TILE_DEG, "tiles": counts,
                           "mb": round(total_mb, 2)}
    _save_manifest(man)
    biggest = max(counts.values())
    print("  merge: %s -> %d facilities from %d parts, split into %d tiles of "
          "%.0f deg (%.1f MB gz total, largest tile %d rows)"
          % (ftype, len(rows), nparts, len(cells), LAYER_TILE_DEG,
             total_mb, biggest))


def main():
    want = os.environ.get("FAC_TYPE", "all").lower()

    # "all" means ONE COMBINED SWEEP, not four sequential ones.
    #
    # This line is why run #10 burned twelve hours and produced one artifact out of
    # sixty-four. FAC_TYPE=all expanded to the four types and called harvest() once
    # per type -- 131 tiles x 4 = 524 Overpass queries per shard -- so the union
    # query written to make one sweep serve all four types was never reached. The
    # one shard that finished took 1h57m; the other sixty-three hit the 2h timeout.
    #
    # harvest("all") issues a single union query per tile and sorts the answers by
    # their own tags. Same coverage, a quarter of the requests.
    if want in ("", "all"):
        if os.environ.get("FAC_MERGE") == "1":
            for t in SETS:
                merge(t)
            merge_memos()
            return
        harvest("all")
        return

    if want not in SETS:
        print("unknown FAC_TYPE %r; choose from %s, or 'all' for one combined sweep"
              % (want, ", ".join(SETS)))
        sys.exit(2)
    if os.environ.get("FAC_MERGE") == "1":
        merge(want)
        merge_memos()
        return
    harvest(want)


if __name__ == "__main__":
    main()
