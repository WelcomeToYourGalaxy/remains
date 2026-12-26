#!/usr/bin/env python3
"""Files for the map's construction layer.

The construction layer shows the projects gathered by the sibling Live Global
Project Map (WelcomeToYourGalaxy/local-map). That map publishes its whole
harvest as one file, projects.json.gz, and rewrites it after every harvest.
This script reads that file and writes what this map needs:

  construction_overview.json.gz   one real project location per 0.1 degree
                                  square, for the view from far out
  construction/index.json         the list of squares, with counts
  construction/tiles/*.json       every project, cut into squares of 5 degrees
                                  (1 or 0.2 degrees where a square is crowded)

An earlier version read local-map's own projects/tiles/ folder. That folder is
not rebuilt by local-map's harvests, so it had fallen months behind the harvest
file. Building the squares here, from the harvest file, keeps this layer equal
to the latest harvest.

The files are written the same way every time (sorted, no dates inside the
squares), so a square whose projects did not change is byte-for-byte the same
and costs nothing to commit.

Run by .github/workflows/construction.yml every few hours. By hand:
    python3 build_construction.py [path-to-projects.json.gz] [--force]
"""
import gzip, hashlib, io, json, math, os, shutil, sys, urllib.request

SRC = ["https://welcometoyourgalaxy.github.io/local-map/projects.json.gz",
       "https://raw.githubusercontent.com/WelcomeToYourGalaxy/local-map/main/projects.json.gz"]
OUT = "construction_overview.json.gz"
DIR = "construction"
BIN = 0.1
SPANS = (500, 100, 20)   # square sizes in hundredths of a degree: 5, 1 and 0.2 degrees
SPLIT_OVER = 3000        # a square with more projects than this is cut into the next size down
# value_usd is left out: some feeds give it in other currencies or with extra
# zeros (Chile), so it is not shown on this map. acres and miles are already in
# the "size" text.
KEEP = ("name", "type", "source", "state", "country", "status", "company", "size",
        "date", "deadline", "desc", "url", "impact")


def download():
    last = None
    for u in SRC:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "remains-map"})
            return urllib.request.urlopen(req, timeout=300).read()
        except Exception as e:  # try the next address
            last = e
    raise RuntimeError("could not read projects.json.gz: %s" % last)


def parse(raw):
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass                    # already inflated on the way
    return json.loads(raw)


def placed(p):
    la, lo = p.get("lat"), p.get("lng")
    if isinstance(la, bool) or isinstance(lo, bool):
        return False
    if not isinstance(la, (int, float)) or not isinstance(lo, (int, float)):
        return False
    return -90 <= la <= 90 and -180 <= lo <= 180


def shrink(p):
    out = {"lat": round(float(p["lat"]), 5), "lng": round(float(p["lng"]), 5)}
    for k in KEEP:
        v = p.get(k)
        if v is None or v == "" or v == []:
            continue
        out[k] = v
    if p.get("precise") is False:
        out["precise"] = False
    return out


def cell(v, span, low, high):
    """South or west edge (in hundredths of a degree) of the square that holds v."""
    c = int(math.floor(round(v * 100, 3) / span) * span)
    return max(low, min(high - span, c))


def cut(items, la0, lo0, level, out):
    """Put items into squares, cutting a crowded square into smaller ones."""
    span = SPANS[level]
    parent = SPANS[level - 1] if level else None
    groups = {}
    for p in items:
        la = cell(p["lat"], span, la0 if parent else -9000, (la0 + parent) if parent else 9000)
        lo = cell(p["lng"], span, lo0 if parent else -18000, (lo0 + parent) if parent else 18000)
        groups.setdefault((la, lo), []).append(p)
    for (la, lo), g in groups.items():
        if len(g) > SPLIT_OVER and level + 1 < len(SPANS):
            cut(g, la, lo, level + 1, out)
        else:
            out[(la, lo, span)] = g


def fname(la, lo, span):
    f = lambda v, w: ("m" if v < 0 else "p") + str(abs(v)).zfill(w)
    return "c%d_%s_%s.json" % (span, f(la, 4), f(lo, 5))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def main(path=None, force=False):
    raw = open(path, "rb").read() if path else download()
    sha = hashlib.sha256(raw).hexdigest()
    ixp = os.path.join(DIR, "index.json")
    if not force and os.path.exists(ixp) and os.path.exists(OUT):
        try:
            if json.load(open(ixp, encoding="utf-8")).get("src_sha") == sha:
                print("construction: the harvest file has not changed, nothing to do")
                return False
        except Exception:
            pass
    d = parse(raw)
    rows = d.get("projects") or []
    good = [p for p in rows if placed(p)]
    if len(good) < 1000:
        raise RuntimeError("only %d placed projects: the source looks wrong, old files kept" % len(good))

    # the view from far out
    seen, pts = set(), []
    for p in good:
        k = (int(p["lat"] // BIN), int(p["lng"] // BIN))
        if k in seen:
            continue
        seen.add(k)
        pts.append([round(p["lat"], 3), round(p["lng"], 3)])
    pts.sort()
    generated = (d.get("_meta") or {}).get("generated")
    ov = {"count": len(good), "listed": len(rows), "generated": generated, "bin_deg": BIN, "points": pts}
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(json.dumps(ov, separators=(",", ":")).encode())

    # every project, in squares
    squares = {}
    cut(good, 0, 0, 0, squares)

    tmp = DIR + ".new"
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(os.path.join(tmp, "tiles"))
    index, total, most = [], 0, (0, "")
    for (la, lo, span), items in sorted(squares.items()):
        out = sorted((shrink(p) for p in items),
                     key=lambda r: (r.get("source", ""), r.get("url", ""), r.get("name", ""), r["lat"], r["lng"]))
        body = dump(out)
        fn = fname(la, lo, span)
        open(os.path.join(tmp, "tiles", fn), "wb").write(body)
        index.append({"file": fn, "lat": la / 100, "lng": lo / 100, "span": span / 100, "count": len(out),
                      "h": hashlib.sha256(body).hexdigest()[:10]})
        total += len(out)
        most = max(most, (len(body), fn))
    if total != len(good):
        raise RuntimeError("squares hold %d projects, expected %d" % (total, len(good)))
    ix = {"generated": generated, "src_sha": sha, "total": total, "listed": len(rows),
          "unplaced": len(rows) - len(good),
          "rating_scale": (d.get("_meta") or {}).get("rating_scale"), "tiles": index}
    open(os.path.join(tmp, "index.json"), "wb").write(dump(ix))

    if os.path.isdir(DIR):
        shutil.rmtree(DIR)
    os.rename(tmp, DIR)
    open(OUT, "wb").write(buf.getvalue())
    print("construction: %d projects listed, %d placed in %d squares (largest %s, %d bytes), "
          "%d without a usable location; overview %d points"
          % (len(rows), total, len(index), most[1], most[0], len(rows) - len(good), len(pts)))
    return True


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else None, force="--force" in sys.argv)
