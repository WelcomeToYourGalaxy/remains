#!/usr/bin/env python3
"""Splits remains.json.gz into a small file the map loads first and 40 detail files.

Why: the whole record file is about 3 MB. The map only needs a few fields to draw
the marks, fill the filters and list the names. Everything else (descriptions,
links, counts, place lists) is only read when someone opens a record or searches.

Writes, next to remains.json.gz (which stays the master copy the harvest reads):

  remains_core.json.gz        {"_meta", "stamp", "n", "per", "chunks", "cols": {field: [values...]}}
  remains_detail_00.json.gz   {"stamp", "from", "records": [{the other fields}, ...]}
  ...
  remains_detail_39.json.gz

Record i of the core file is record i - from of detail file i // per. Both carry the
same stamp; index.html checks it and falls back to remains.json.gz if they differ
(a visitor who had the page open across a daily update).

The number of detail files is fixed so the workflow's list of files to commit
never changes. repair_records.py runs this as its last step.
"""
import gzip, hashlib, json, os, sys

FILE = os.environ.get("REMAINS_FILE", "remains.json.gz")
CORE_FILE = "remains_core.json.gz"
DETAIL_FILE = "remains_detail_%02d.json.gz"
CHUNKS = 40
# Fields index.html reads before a record is opened: drawing, filters, counts,
# country lists, the name search. If the page starts using another field outside
# the popup, add it here.
CORE = ["name", "kind", "posture", "trigger", "country", "region", "source",
        "geo", "lat", "lng", "impact", "cls", "date"]


def _dump(path, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    # mtime=0 so an unchanged harvest gives byte-identical files (no empty commits)
    with open(path, "wb") as fh:
        with gzip.GzipFile(fileobj=fh, mode="wb", compresslevel=9, mtime=0) as gz:
            gz.write(raw)
    return os.path.getsize(path)


def main(path=FILE):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    rows = d.get("records", []) if isinstance(d, dict) else d
    meta = d.get("_meta", {}) if isinstance(d, dict) else {}
    n = len(rows)
    per = max(1, -(-n // CHUNKS))
    stamp = hashlib.md5(json.dumps(rows, sort_keys=True, ensure_ascii=False)
                        .encode("utf-8")).hexdigest()[:12]
    folder = os.path.dirname(os.path.abspath(path))
    cols = {k: [r.get(k) for r in rows] for k in CORE}
    size = _dump(os.path.join(folder, CORE_FILE),
                 {"_meta": meta, "stamp": stamp, "n": n, "per": per,
                  "chunks": CHUNKS, "cols": cols})
    total = 0
    for c in range(CHUNKS):
        part = rows[c * per:(c + 1) * per]
        total += _dump(os.path.join(folder, DETAIL_FILE % c),
                       {"stamp": stamp, "from": c * per,
                        "records": [{k: v for k, v in r.items() if k not in CORE}
                                    for r in part]})
    print("split: %d records; start file %d KB; %d detail files, %d KB in all (about %d KB each)"
          % (n, size // 1024, CHUNKS, total // 1024, total // 1024 // CHUNKS))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else FILE)
