#!/usr/bin/env python3
"""Tracé des autoroutes pour le jeu (« je roule dessus »), à partir des extraits OpenStreetMap (extract_osm.py).
  python3 scripts/pays/build_autoroutes.py DOSSIER_BRUT ne_10m_admin_0_countries.geojson
Écrit data/autoroutes.json (liste par pays) et jeu/routes/<lat>_<lng>.json : une tuile d'un degré, chargée seulement où se
trouve le joueur : {"es/a-2": [[lat, lng, dlat, dlng, …]]}, en dix-millièmes de degré, dans le sens de circulation."""
import json, math, re, shutil, sys
from multiprocessing import Pool
from collections import defaultdict
from pathlib import Path

from build_data import E_ROUTES, GARDER, nom_tol, norm_ref, slug
from langues import HORS_EUROPE

HERE = Path(__file__).resolve().parent
TILES = HERE.parent.parent / "jeu" / "routes"
ISO = {"fr": "FR", "es": "ES", "pt": "PT", "it": "IT", "de": "DE", "uk": "GB", "at": "AT", "pl": "PL", "gr": "GR",
       "nl": "NL", "be": "BE", "lu": "LU", "dk": "DK", "se": "SE", "fi": "FI", "ie": "IE", "cz": "CZ", "sk": "SK", "hu": "HU", "si": "SI", "hr": "HR", "ro": "RO", "bg": "BG", "lt": "LT", "rs": "RS", "no": "NO", "lv": "LV", "cy": "CY", "ch": "CH", "ma": "MA", "tr": "TR", "jp": "JP", "us": "US", "ca": "CA", "au": "AU", "kr": "KR",
       "mx": "MX", "za": "ZA", "my": "MY", "br": "BR", "nz": "NZ", "cl": "CL", "ar": "AR", "tw": "TW", "id": "ID", "in": "IN",
       "ph": "PH", "th": "TH", "vn": "VN", "dz": "DZ", "al": "AL", "ba": "BA", "mk": "MK", "me": "ME"}
# en France et en Allemagne, quelques nationales ont des tronçons aux normes autoroute : on garde les vraies autoroutes
VRAIES = {"no": r"E\d+", "tr": r"O-\d+[A-Z]?", "jp": r"[EC]\d+[A-Z]?|CA|B", "se": r"E?\d+", "dk": r"E?\d+|O\d", "fr": r"A\d+[A-Z]?|M[67]", "de": r"A\d+[A-Z]?", "at": r"[AS]\d+", "pl": r"[AS]\d+[A-Z]?", "pt": r"A\d.*|PVG", "es": r"(?!N-|.*BUS|ARA)[A-Z]+-[A-Z]?\w+|N-I", "it": r"(A|RA)\d+\w*|SPV",
          "ba": r"A\d+", "mk": r"A\d+", "me": r"A\d+"}
MIN_KM = 3  # en dessous : bretelle ou bout de rocade, trop court pour être détecté


def refs(tags, c=""):
    if c == "id": return [r for r in [nom_tol(tags)] if r]
    out = [norm_ref(re.sub(r"\s+", "", r).upper().replace("Α", "A").replace("А", "A"), c) for r in re.split(r"[;,/]", tags.get("ref", ""))]
    return list(dict.fromkeys(r for r in out if r and (c in E_ROUTES or not re.fullmatch(r"E-?\d+[A-Z]?", r))))


def simplify(p, tol=9):
    """Douglas-Peucker, tolérance en mètres."""
    k = math.cos(math.radians(p[0][0])) * 111320
    keep, stack = {0, len(p) - 1}, [(0, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        ax, ay = p[i][1] * k, p[i][0] * 110540
        dx, dy = p[j][1] * k - ax, p[j][0] * 110540 - ay
        n2, best, at = dx * dx + dy * dy, tol, None
        for m in range(i + 1, j):
            x, y = p[m][1] * k - ax, p[m][0] * 110540 - ay
            t = max(0, min(1, (x * dx + y * dy) / n2)) if n2 else 0
            d = math.hypot(x - t * dx, y - t * dy)
            if d > best: best, at = d, m
        if at: keep.add(at); stack += [(i, at), (at, j)]
    return [p[i] for i in sorted(keep)]


def polygons(geo):
    """[(boîte englobante, contour)], calculé une fois : la boîte évite presque tous les tests détaillés."""
    out = []
    for poly in geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]:
        xs, ys = [q[0] for q in poly[0]], [q[1] for q in poly[0]]
        out.append((min(xs), max(xs), min(ys), max(ys), [(a[0], a[1], b[0], b[1]) for a, b in zip(poly[0], poly[0][1:])]))
    return out


def in_country(polys, lat, lng):
    for x0, x1, y0, y1, edges in polys:
        if x0 <= lng <= x1 and y0 <= lat <= y1:
            c = False
            for a, b, d, e in edges:
                if (b > lat) != (e > lat) and lng < (d - a) * (lat - b) / (e - b) + a: c = not c
            if c: return True
    return False


def country(job):
    c, raw, ne = job
    geo = {f["properties"]["ISO_A2_EH"]: polygons(f["geometry"]) for f in json.load(open(ne))["features"] if f["properties"]["CONTINENT"] in ("Europe", "Asia", "Africa", "North America", "South America", "Oceania")}
    tiles = defaultdict(lambda: defaultdict(list))
    ways = [e for e in json.loads((Path(raw) / f"{c}.json").read_text())["elements"] if e.get("tags", {}).get("highway") == "motorway" and len(e.get("geometry", [])) > 1]
    by_ref, length = defaultdict(list), defaultdict(float)
    for w in ways:
        rs = [r for r in refs(w["tags"], c) if re.fullmatch(VRAIES.get(c, GARDER.get(c, ".+")), r)]
        if not rs: continue
        p = [(g["lat"], g["lon"]) for g in w["geometry"]]
        lat, lng = p[len(p) // 2]
        # l'extrait déborde sur les voisins ; sur la côte ou un pont, le point peut n'être dans aucun pays
        if not in_country(geo[ISO[c]], lat, lng) and any(in_country(g, lat, lng) for i, g in geo.items() if i != ISO[c]): continue
        km = sum(math.hypot((a[0] - b[0]) * 110.54, (a[1] - b[1]) * 111.32 * math.cos(math.radians(a[0]))) for a, b in zip(p, p[1:]))
        for r in rs: by_ref[r].append(p); length[r] += km / (1 if w["tags"].get("oneway") == "no" else 2)
    f = HERE / "data" / f"{c}.json"
    areas = ({r["ref"] for r in json.loads(f.read_text())} if f.exists() else set()) if c != "fr" else {x.upper() for x in json.loads((TILES.parent / "aires.json").read_text())}
    kept = sorted((r for r in by_ref if length[r] >= MIN_KM or r in areas), key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", r)])
    listing = {slug(r): r for r in kept}
    print(c, len(kept), "autoroutes,", round(sum(length[r] for r in kept)), "km | aires sans tracé :", sorted(areas - set(kept)), "| écartées :", [f"{r} {length[r]:.1f}" for r in by_ref if r not in kept][:12])
    for r in kept:
        # bouts de route mis bout à bout pour simplifier davantage
        start = {}
        for p in by_ref[r]: start.setdefault(p[0], p)
        ends = {p[-1] for p in by_ref[r]}
        used, chains = set(), []
        for p in sorted(by_ref[r], key=lambda p: p[0] in ends):
            if id(p) in used: continue
            used.add(id(p)); chain = list(p)
            while (n := start.get(chain[-1])) and id(n) not in used: used.add(id(n)); chain += n[1:]
            chains.append(chain)
        for ch in chains:
            s = [(round(a * 1e4), round(b * 1e4)) for a, b in simplify(ch)]
            cell = lambda q: (q[0] // 10000, q[1] // 10000)
            # chaque tuile reçoit les segments dont un bout est chez elle
            for t in dict.fromkeys(map(cell, s)):
                run = []
                for a, b in zip(s, s[1:]):
                    if t in (cell(a), cell(b)):
                        run = run or [a]; run.append(b)
                    elif run: tiles[t][f"{c}/{slug(r)}"].append(run); run = []
                if run: tiles[t][f"{c}/{slug(r)}"].append(run)
    return c, listing, {t: dict(d) for t, d in tiles.items()}


def encode(d):
    return {k: [[v for i, q in enumerate(l) for v in (q if not i else (q[0] - l[i - 1][0], q[1] - l[i - 1][1]))] for l in ls] for k, ls in d.items()}


def main(raw, ne, mode=""):
    """mode « ajout » : seuls les pays présents dans BRUT sont refaits, les autres gardent leur liste et leur tracé ; pour un
    pays d'Europe, ses autoroutes sont ajoutées aux tuiles existantes (Balkans, ajoutés sans refaire toute l'Europe)."""
    ajout = mode == "ajout"
    listing, tiles = (json.loads((HERE / "data" / "autoroutes.json").read_text()) if ajout else {}), defaultdict(dict)
    with Pool(5) as pool:
        for c, l, ts in pool.imap(country, [(c, raw, ne) for c in ISO if (Path(raw) / f"{c}.json").exists()]):
            listing[c] = l
            if c in HORS_EUROPE: continue  # pas de trajet à reconnaître dans ces pays
            for t, d in ts.items(): tiles[t].update(d)
    listing = {c: listing[c] for c in ISO if c in listing}
    if ajout:
        faits = {k.split("/")[0] for d in tiles.values() for k in d}
        for f in TILES.iterdir():  # on retire l'ancien tracé des pays refaits
            old = json.loads(f.read_text())
            if any(k.split("/")[0] in faits for k in old):
                f.write_text(json.dumps({k: v for k, v in old.items() if k.split("/")[0] not in faits}, separators=(",", ":")))
        for (a, b), d in tiles.items():
            f = TILES / f"{a}_{b}.json"
            f.write_text(json.dumps((json.loads(f.read_text()) if f.exists() else {}) | encode(d), separators=(",", ":")))
        (HERE / "data" / "autoroutes.json").write_text(json.dumps(listing, ensure_ascii=False, separators=(",", ":")))
        print(sum(map(len, listing.values())), "autoroutes ;", len(tiles), "tuiles complétées")
        return
    if TILES.exists(): shutil.rmtree(TILES)
    TILES.mkdir(parents=True)
    for (a, b), d in tiles.items():
        (TILES / f"{a}_{b}.json").write_text(json.dumps(encode(d), separators=(",", ":")))
    (HERE / "data" / "autoroutes.json").write_text(json.dumps(listing, ensure_ascii=False, separators=(",", ":")))
    sz = sorted(f.stat().st_size for f in TILES.iterdir())
    print(sum(map(len, listing.values())), "autoroutes ;", len(sz), "tuiles,", sum(sz) // 1024, "Ko au total, la plus grosse", sz[-1] // 1024, "Ko")


if __name__ == "__main__":
    main(*sys.argv[1:])
