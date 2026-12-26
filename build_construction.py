#!/usr/bin/env python3
"""World-view file for the map's construction layer.

The construction layer shows the projects gathered by the sibling Live Global
Project Map (WelcomeToYourGalaxy/local-map). Close in, the map reads that map's
own published tiles, so every project and its details stay current there and are
not copied here. Far out it needs one small file: this script writes it.

construction_overview.json.gz holds one real project location per 0.1 degree
square, as [lat, lng] pairs, plus the total count and the date of the harvest it
was made from. Nothing else about a project is kept in this repository.

Run by repair_records.py as its last step. Can be run by hand:
    python3 build_construction.py [path-to-projects.json.gz]
"""
import gzip, io, json, sys, urllib.request

SRC = ["https://welcometoyourgalaxy.github.io/local-map/projects.json.gz",
       "https://raw.githubusercontent.com/WelcomeToYourGalaxy/local-map/main/projects.json.gz"]
OUT = "construction_overview.json.gz"
BIN = 0.1


def fetch():
    last = None
    for u in SRC:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "remains-map"})
            raw = urllib.request.urlopen(req, timeout=180).read()
            try:
                raw = gzip.decompress(raw)
            except OSError:
                pass            # already inflated on the way
            return json.loads(raw)
        except Exception as e:  # try the next address
            last = e
    raise RuntimeError("could not read projects.json.gz: %s" % last)


def main(path=None):
    d = json.load(gzip.open(path)) if path else fetch()
    rows = d.get("projects") or []
    seen, pts = set(), []
    for p in rows:
        la, lo = p.get("lat"), p.get("lng")
        if not isinstance(la, (int, float)) or not isinstance(lo, (int, float)):
            continue
        if not (-90 <= la <= 90 and -180 <= lo <= 180):
            continue
        k = (int(la // BIN), int(lo // BIN))
        if k in seen:
            continue
        seen.add(k)
        pts.append([round(la, 3), round(lo, 3)])
    if len(pts) < 1000:
        raise RuntimeError("only %d points: the source looks wrong, old file kept" % len(pts))
    pts.sort()
    out = {"count": len(rows), "generated": (d.get("_meta") or {}).get("generated"),
           "bin_deg": BIN, "points": pts}
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(json.dumps(out, separators=(",", ":")).encode())
    open(OUT, "wb").write(buf.getvalue())
    print("construction overview: %d projects, %d squares, %d bytes" % (len(rows), len(pts), len(buf.getvalue())))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
