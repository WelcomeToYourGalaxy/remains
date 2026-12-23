#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_lenses.py  --  live-checks every URL in lenses.json and writes
lenses_status.json, which the map reads to grey out links that no longer resolve.

WHY THIS EXISTS
lenses.json is hand-curated. Curation is the one part of this project a harvester
cannot do, but it is also the part that rots fastest: agencies rename, programs
move, ministries merge. Shipping a curated list and *asserting* every link works
would be the same failure as shipping an unverified data source. So the list is
shipped unverified by design, and this script is what verifies it -- on a schedule,
in public, with the result visible in the map.

The map's behaviour:
    ok        -> normal link
    redirect  -> link shown, with the final URL noted
    dead      -> link greyed out and labelled, NOT silently removed
    unchecked -> small "unverified" marker (no status file yet)

Leaving dead links visible-but-marked is deliberate. A resource that has vanished
is itself information: it tells you an office closed or a program was wound up,
which is worth knowing. Silently deleting it would hide that.

Entries with no "url" (only a "find" string) are reported as "find-only" and are
not failures -- they are the honest form for a resource whose exact URL was never
verified.

Run:
    python check_lenses.py
Tunables (env):
    LENSES_FILE     default lenses.json
    LENSES_STATUS   default lenses_status.json
    CHECK_TIMEOUT   per-request seconds (default 20)
    CHECK_SLEEP     politeness pause between requests (default 0.7)
"""

import json, os, sys, time, datetime
import html, re
from concurrent.futures import ThreadPoolExecutor
import ssl
import urllib.request, urllib.error, urllib.parse

# Hosts whose TLS chain is known-broken; see the note in _check().
_TLS_BROKEN_HOSTS = {"apps.cr.nps.gov"}

LENSES = os.environ.get("LENSES_FILE", "lenses.json")
STATUS = os.environ.get("LENSES_STATUS", "lenses_status.json")
TIMEOUT = int(os.environ.get("CHECK_TIMEOUT", "20"))
SLEEP = float(os.environ.get("CHECK_SLEEP", "0.7"))

UA = ("Mozilla/5.0 (compatible; remains-map-linkcheck/1.0; "
      "+https://welcometoyourgalaxy.github.io/remains/)")


def _check(url):
    """Return (state, code, final_url, note).

    Tries GET rather than HEAD: a large share of government sites answer HEAD with
    405 or 403 while serving GET perfectly well, so HEAD-only checking would
    condemn working links. Reads only the first bytes, so this stays cheap.
    """
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            code = r.getcode()
            final = r.geturl()
            try:
                r.read(2048)
            except Exception:
                pass
            if final.rstrip("/") != url.rstrip("/"):
                return "redirect", code, final, "resolves to a different URL"
            return "ok", code, final, ""
    except urllib.error.HTTPError as e:
        # 401/403/405/429 mean "something is there but it won't answer a bot".
        # That is not a dead link, and marking it dead would be wrong.
        if e.code in (401, 403, 405, 406, 429, 999):
            return "blocked", e.code, url, "server refuses automated requests"
        return "dead", e.code, url, "HTTP %s" % e.code
    except Exception as e:
        # A BROKEN CERTIFICATE CHAIN IS NOT A DEAD LINK.
        # apps.cr.nps.gov omits its intermediate certificate, so OpenSSL cannot
        # build a path and every check dies here. On the 2026-07-30 run that
        # single misconfiguration marked SEVEN National NAGPRA databases "dead"
        # -- and they are not: the NPS databases page, last updated 2026-06-09,
        # still links to every one of them. Same allowlist and same reasoning as
        # the harvester: retry once without verification, for these hosts only,
        # and report the result as `tls` so nobody mistakes it for healthy.
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            host = ""
            try:
                host = urllib.parse.urlparse(url).netloc.split(":")[0].lower()
            except Exception:
                pass
            if host in _TLS_BROKEN_HOSTS:
                try:
                    ctx = ssl.create_default_context()
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=TIMEOUT,
                                                context=ctx) as r:
                        return ("tls", r.getcode(), r.geturl(),
                                "live, but the server's certificate chain is "
                                "incomplete")
                except Exception as e2:
                    return "dead", 0, url, str(e2)[:90]
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            # Something is there, but its security certificate is faulty or incomplete.
            # Browsers often repair this; Python does not. Not a dead link.
            return "cert", 0, url, "security certificate faulty or incomplete"
        return "dead", 0, url, str(e)[:90]


def _title(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                    timeout=TIMEOUT) as r:
            page = r.read(200000).decode("utf-8", "replace")
        m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
        return html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()[:140] if m else ""
    except Exception:
        return ""


def _one(url):
    """Check one address, twice more if it fails, so one slow moment is not a verdict."""
    for i in range(3):
        state, code, final, note = _check(url)
        if state != "dead" or code in (404, 410):
            break
        time.sleep(4 * (i + 1))
    return url, state, code, final, note, _title(url) if state in ("ok", "redirect") else ""


def main():
    """Results are stored by ADDRESS. They used to be stored by name, so the
    Departments of Antiquities of Cyprus, Jordan and Libya overwrote one another.

    `fails` counts checks in a row with no answer. Many government sites refuse
    visitors from abroad, so silence is reported as silence, never as "gone"."""
    doc = json.load(open(LENSES, encoding="utf-8"))
    items = [it for l in doc.get("lenses") or [] for it in l.get("items") or []]
    urls = sorted({it["url"] for it in items if it.get("url")})
    tries = sorted({u for it in items if not it.get("url") for u in it.get("try", [])})
    try:
        before = json.load(open(STATUS, encoding="utf-8")).get("entries") or {}
    except Exception:
        before = {}
    print("checking %d addresses and %d unconfirmed ones" % (len(urls), len(tries)))
    entries, tried, tally = {}, {}, {"find-only": sum(not it.get("url") for it in items)}
    with ThreadPoolExecutor(10) as ex:
        for url, state, code, final, note, title in ex.map(_one, urls + tries):
            rec = {"state": state, "code": code}
            if final and final.rstrip("/") != url.rstrip("/"):
                rec["final"] = final
            if note:
                rec["note"] = note
            if title:
                rec["title"] = title
            if state == "dead":
                rec["fails"] = (before.get(url) or {}).get("fails", 0) + 1
            if url in urls:
                entries[url] = rec
                tally[state] = tally.get(state, 0) + 1
            else:
                tried[url] = rec
            if state != "ok" or url in tried:
                print("  %-9s %-4s %s  %s" % (state, code, url, title or note))
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump({"checked": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "tally": tally, "entries": entries, "tries": tried},
                  f, ensure_ascii=False, indent=1, sort_keys=True)
    print(tally)
    # A dead link is a maintenance task, not a build failure.
    return 0


if __name__ == "__main__":
    sys.exit(main())
