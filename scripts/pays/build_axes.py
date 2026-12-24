#!/usr/bin/env python3
"""Axe de chaque autoroute, à partir des extraits OpenStreetMap (extract_osm.py). À lancer après build_data et build_autoroutes.
  python3 scripts/pays/build_axes.py BRUT ne_10m_admin_0_countries.geojson ne_50m_admin_0_countries.geojson cities5000.txt ne_10m_populated_places.geojson
Écrit data/axes.json (villes aux deux bouts, longueur, position en km et sens de chaque aire : curseur de la page d'accueil)
et jeu/europe.json (carte simplifiée de toutes les autoroutes, avec le contour des pays)."""
import difflib, heapq, json, math, re, sys, unicodedata
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from build_autoroutes import ISO, in_country, polygons, refs, simplify
from build_data import LEFT_DRIVING, RINGS, both_sides, check_direction, nearest_road, slug, contredits

from langues import HORS_EUROPE, PAYS, langues_de  # noqa: E402

HERE = Path(__file__).resolve().parent
LANGS = {c: langues_de(c) for c in PAYS}


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 110.54, (a[1] - b[1]) * 111.32 * math.cos(math.radians((a[0] + b[0]) / 2)))


def chains(ways):
    start, ends = {}, {p[-1] for p in ways}
    for p in ways: start.setdefault(p[0], p)
    used, out = set(), []
    for p in sorted(ways, key=lambda p: p[0] in ends):
        if id(p) in used: continue
        used.add(id(p)); ch = list(p)
        while (n := start.get(ch[-1])) and id(n) not in used: used.add(id(n)); ch += n[1:]
        out.append(ch)
    return out


def dense(ch, step=.4):
    out = [ch[0]]
    for a, b in zip(ch, ch[1:]):
        n = max(1, math.ceil(dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def main_path(ways, areas=()):
    """Plus long chemin d'un bout à l'autre : les deux chaussées et les morceaux séparés sont reliés entre eux."""
    ch = [dense(simplify(c, 30)) for c in chains(ways) if len(c) > 1]
    pts, own, g = [], [], defaultdict(list)
    for i, c in enumerate(ch):
        for j, p in enumerate(c):
            if j: d = dist(p, c[j - 1]); g[len(pts)].append((len(pts) - 1, d)); g[len(pts) - 1].append((len(pts), d))
            pts.append(p); own.append(i)
    cells, up = defaultdict(list), list(range(len(ch)))
    def find(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    key = lambda p: (int(p[0] * 300), int(p[1] * 200))
    for n, p in enumerate(pts): cells[key(p)].append(n)
    for n, p in enumerate(pts):
        a, b = key(p)
        for x in (a - 1, a, a + 1):
            for y in (b - 1, b, b + 1):
                for m in cells.get((x, y), ()):
                    if (own[m] > own[n] or own[m] == own[n] and m > n + 6) and (d := dist(p, pts[m])) < .25:
                        g[n].append((m, d)); g[m].append((n, d)); up[find(own[n])] = find(own[m])
    # tronçon isolé et lointain : c'est une autre route de même numéro (souvent celle du pays voisin)
    size, box = defaultdict(float), {}
    for i, c in enumerate(ch): size[find(i)] += sum(dist(a, b) for a, b in zip(c, c[1:]))
    big = max(size, key=size.get)
    main_pts = [pts[n] for n in range(0, len(pts), 5) if find(own[n]) == big]
    drop = set()
    for r in size:
        if r != big:
            mine = [pts[n] for n in range(len(pts)) if find(own[n]) == r]
            if any(dist(p, a) < 1.5 for a in areas for p in mine[::2]): continue  # une de nos aires s'y trouve
            gap = min(dist(p, q) for p in mine[::max(1, len(mine) // 40)] for q in main_pts[::max(1, len(main_pts) // 400)])
            if size[r] < .25 * size[big] and gap > max(25, size[r] / 2) or gap > max(60, 3 * size[r]): drop.add(r)
    # morceaux séparés : on les relie un par un, toujours par le plus petit trou
    groups = defaultdict(list)
    for n in range(len(pts)):
        if find(own[n]) not in drop: groups[find(own[n])].append(n)
    groups = list(groups.values())
    if len(groups) > 1:
        P = np.array(pts) * [110.54, 111.32 * math.cos(math.radians(pts[0][0]))]
        links = []
        for i, A in enumerate(groups):
            for j in range(i):
                B = groups[j]; best = (9e9, 0, 0)
                for k in range(0, len(A), 500):
                    D = ((P[A[k:k + 500], None] - P[None, B]) ** 2).sum(-1); x, y = np.unravel_index(D.argmin(), D.shape)
                    best = min(best, (float(D[x, y]), A[k + x], B[y]))
                links.append((*best, i, j))
        root = list(range(len(groups)))
        def top(i):
            while root[i] != i: i = root[i]
            return i
        for _, a, m, i, j in sorted(links):
            if top(i) != top(j): root[top(i)] = top(j); d = dist(pts[a], pts[m]); g[a].append((m, d)); g[m].append((a, d))
    def far(s):
        D, prev, h = {s: 0}, {}, [(0, s)]
        while h:
            d, n = heapq.heappop(h)
            if d > D[n]: continue
            for m, w in g[n]:
                if d + w < D.get(m, 9e9): D[m] = d + w; prev[m] = n; heapq.heappush(h, (d + w, m))
        e = max(D, key=D.get)
        return e, prev
    s, _ = far(next(n for n in range(len(pts)) if find(own[n]) == find(big))); e, prev = far(s)
    path = [e]
    while path[-1] != s: path.append(prev[path[-1]])
    return [pts[n] for n in path]


def ring_path(ways, c):
    """Périphérique : on en fait le tour dans le sens des aiguilles d'une montre, en partant du nord."""
    p = [q for ch in chains(ways) for q in dense(ch)]
    la = (min(q[0] for q in p) + max(q[0] for q in p)) / 2; lo = (min(q[1] for q in p) + max(q[1] for q in p)) / 2
    k = math.cos(math.radians(la)); b = defaultdict(list)
    for q in p: b[int((math.degrees(math.atan2((q[1] - lo) * k, q[0] - la)) % 360) / 3)].append(q)
    out = [(sum(q[0] for q in l) / len(l), sum(q[1] for q in l) / len(l)) for _, l in sorted(b.items())]
    return out + [out[0]]


def locate(path, cum, p):
    best = None
    k = math.cos(math.radians(p[0])) * 111.32
    for i, (a, b) in enumerate(zip(path, path[1:])):
        ax, ay, dx, dy = (a[1] - p[1]) * k, (a[0] - p[0]) * 110.54, (b[1] - a[1]) * k, (b[0] - a[0]) * 110.54
        n2 = dx * dx + dy * dy
        t = max(0, min(1, -(ax * dx + ay * dy) / n2)) if n2 else 0
        d = math.hypot(ax + t * dx, ay + t * dy)
        if best is None or d < best[0]: best = (d, cum[i] + t * math.sqrt(n2), i)
    i = best[2]; a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 2)]
    return best[0], best[1], math.degrees(math.atan2((b[1] - a[1]) * k, (b[0] - a[0]) * 110.54)) % 360


def city(p, cities, langs, length, avoid=None):
    """La ville qui compte le plus près de ce bout ; avoid évite « Séville → Séville »."""
    near = [c for c in cities if c[2] != avoid and dist(p, c[0]) < 110]
    near = [c for c in near if dist(p, c[0]) < 50] if any(c[1] > 15000 and dist(p, c[0]) < 50 for c in near) else near
    best = max(near, key=lambda c: c[1] ** (1 if length > 100 else .8) / (dist(p, c[0]) + 4 + min(10, length / 20)) ** 2, default=None)
    return best and (best[2], {l: best[3].get(l) or best[2] for l in langs})


def country(job):
    c, raw, ne, cities = job
    geo = {f["properties"]["ISO_A2_EH"]: polygons(f["geometry"]) for f in json.load(open(ne))["features"] if f["properties"]["CONTINENT"] in ("Europe", "Asia", "Africa", "North America", "South America", "Oceania")}
    wanted = json.loads((HERE / "data" / "autoroutes.json").read_text())[c]
    data = {r["ref"]: r["areas"] for r in json.loads((HERE / "data" / f"{c}.json").read_text())} if c in PAYS and c != "fr" else {}
    by_ref, ways_of = defaultdict(list), defaultdict(list)
    for w in json.loads((Path(raw) / f"{c}.json").read_text())["elements"]:
        if w.get("tags", {}).get("highway") != "motorway" or len(w.get("geometry", [])) < 2: continue
        g = [(q["lat"], q["lon"]) for q in w["geometry"]]; m = g[len(g) // 2]
        if not in_country(geo[ISO[c]], *m) and any(in_country(v, *m) for i, v in geo.items() if i != ISO[c]): continue
        for r in refs(w["tags"], c):
            if slug(r) in wanted: by_ref[r].append(g); ways_of[r].append(w)
    axes, lines, lost = {}, {}, []
    for s, r in wanted.items():
        if r not in by_ref: continue
        ring = r in RINGS.get(c, ())
        path = ring_path(by_ref[r], c) if ring else main_path(by_ref[r], [(x["lat"], x["lng"]) for x in data.get(r, [])])
        # comme sur les panneaux : du nord au sud, ou d'ouest en est
        a, b = path[0], path[-1]
        if not ring and ((b[0] > a[0]) if abs(a[0] - b[0]) * 110 > abs(a[1] - b[1]) * 75 else (b[1] < a[1])): path.reverse()
        # carte : une ligne par autoroute, coupée aux grands trous
        runs, run = [], [path[0]]
        for p, q in zip(path, path[1:]):
            if dist(p, q) > 3: runs.append(run); run = []
            run.append(q)
        runs.append(run)
        lines[s] = [[(round(y * 1e3), round(x * 1e3)) for y, x in simplify(l, 350)] for l in runs if len(l) > 1]
        if r not in data: continue
        cum = [0]
        for p, q in zip(path, path[1:]): cum.append(cum[-1] + dist(p, q))
        langs = LANGS.get(c, [])
        f, t = city(path[0], cities, langs, cum[-1]), city(path[-1], cities, langs, cum[-1])
        if f and t and f[0] == t[0] and not ring:  # la même ville aux deux bouts : elle va au plus proche, l'autre bout en cherche une autre
            q = next(c for c in cities if c[2] == f[0]); far = min(20, cum[-1] / 2)
            others = [c for c in cities if dist(c[0], q[0]) > far]
            if dist(path[0], q[0]) <= dist(path[-1], q[0]): t = city(path[-1], others, langs, cum[-1], f[0]) or t
            else: f = city(path[0], others, langs, cum[-1], t[0]) or f
        areas = {}
        for x in data[r]:
            p = (x["lat"], x["lng"]); d, pk, head = locate(path, cum, p)
            if d > 25: lost.append((r, x["n"] or x["id"], round(d))); continue
            side = None
            road = nearest_road(p, ways_of[r])
            if not both_sides(c, x, data[r]) and d < 5 and road and road[3] == (-1 if c in LEFT_DRIVING else 1) and tag_oneway(road[1]):
                v = math.cos(math.radians(road[2] - head))
                # le nom de l'aire et le calcul se contredisent : pas de sens affiché
                h = math.radians(road[2]); comp = ("N" if math.cos(h) > 0 else "S") if abs(math.cos(h)) > .7 else ("E" if math.sin(h) > 0 else "W")
                if abs(v) > .5 and (ring or check_direction(c, x["n"], comp) == comp or re.search("bound", x["n"], re.I)): side = 1 if v > 0 else -1
            m = re.search(r"\b(north|south|east|west)bound", x["n"], re.I) if c in LEFT_DRIVING else None
            if m and not ring:
                v = math.cos(math.radians({"n": 0, "e": 90, "s": 180, "w": 270}[m[1][0].lower()] - head)); side = (1 if v > 0 else -1) if abs(v) > .3 else side
            areas[x["id"]] = [round(pk, 1), side]
        axes[s] = {"len": round(cum[-1], 1), "from": f and f[1], "to": t and t[1], "areas": areas} | ({"ring": 1} if ring else {})
    if lost: print(c, "loin de l'axe :", lost)
    return c, axes, lines


def tag_oneway(w):
    return w["tags"].get("oneway") != "no"


def plain(s):
    return "".join(x for x in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(x)).lower()


def latin(s):
    s = plain(s).replace("ου", "ou").replace("μπ", "b").replace("ντ", "d")
    return "".join(dict(zip("αβγδεζηθικλμνξοπρστυφχψως", ["a", "v", "g", "d", "e", "z", "i", "th", "i", "k", "l", "m", "n", "x", "o", "p", "r", "s", "t", "y", "f", "ch", "ps", "o", "s"])).get(x, x) for x in s)


def cyr(s):
    return "".join(dict(zip("абвгдежзийклмнопрстуфхцчшщъьюя", ["a", "b", "v", "g", "d", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "h", "ts", "ch", "sh", "sht", "a", "y", "yu", "ya"])).get(x, x) for x in s.lower())


# autour de la baie de Tokyo, la grande ville la plus proche à vol d'oiseau est sur l'autre rive
BOUTS = {("jp", "c4", "from"): ("茅ヶ崎", "Chigasaki"), ("jp", "c4", "to"): ("木更津", "Kisarazu"), ("jp", "ca", "to"): ("木更津", "Kisarazu"), ("jp", "e14", "to"): ("館山", "Tateyama"),
         ("jp", "e16", "from"): ("横浜", "Yokohama"), ("jp", "e16", "to"): ("横須賀", "Yokosuka"), ("jp", "e84", "to"): ("茅ヶ崎", "Chigasaki"), ("jp", "e42", "to"): ("松阪", "Matsusaka"),
         ("jp", "e30", "to"): ("坂出", "Sakaide"), ("jp", "e93", "from"): ("加古川", "Kakogawa"),
         ("us", "i-15", "from"): ("Great Falls", "Great Falls"), ("us", "i-29", "from"): ("Grand Forks", "Grand Forks"),
         # Australie : la Highway 1 fait le tour du pays, et quelques grandes routes finissent dans le désert
         ("au", "a1", "from"): ("Darwin", "Darwin"), ("au", "a1", "to"): ("Perth", "Perth"), ("au", "a4", "from"): ("Barcaldine", "Barcaldine"), ("au", "a6", "from"): ("Torrens Creek", "Torrens Creek"), ("au", "a87", "from"): ("Darwin", "Darwin"),
         ("ar", "rn-151", "from"): ("Santa Isabel", "Santa Isabel"),
         ("id", "tol-bakauheni-terbanggi-besar", "to"): ("Bakauheni", "Bakauheni")}  # port des ferries : la grande ville la plus proche est à Java  # bout nord près de la frontière, sans ville
# noms anglais dans GeoNames, absents des traductions de Natural Earth
LOCAL = {"en": {"Oujda": "Oujda", "Biel/Bienne": "Biel", "An Muileann gCearr": "Mullingar", "Droichead Nua": "Newbridge", "Loch Garman": "Wexford", "An Cabhán": "Cavan"},
         "de": {"Biel/Bienne": "Biel"},
         "it": {"Biel/Bienne": "Bienna", "Chur": "Coira", "Solothurn": "Soletta", "Naters": "Briga", "Padua": "Padova", "Syracuse": "Siracusa", "Mantua": "Mantova", "Leghorn": "Livorno"},
         "id": {"South Tangerang": "Tangerang Selatan", "East Jakarta": "Jakarta Timur", "West Jakarta": "Jakarta Barat", "South Jakarta": "Jakarta Selatan", "North Jakarta": "Jakarta Utara", "Central Jakarta": "Jakarta Pusat"},
         "da": {"Copenhagen": "København", "Århus": "Aarhus"}, "sv": {"Gothenburg": "Göteborg"}, "cs": {"Prague": "Praha", "Pilsen": "Plzeň"},
         "ro": {"Bucharest": "București"}, "nl": {"Brussels": "Brussel", "The Hague": "Den Haag", "Antwerp": "Antwerpen", "Liège": "Luik", "Ghent": "Gent", "Bruges": "Brugge", "Namur": "Namen", "Mons": "Bergen", "Arlon": "Aarlen", "Tournai": "Doornik", "Mouscron": "Moeskroen", "Saint-Vith": "Sankt Vith"},
         "fr": {"Biel/Bienne": "Bienne", "Chur": "Coire", "Solothurn": "Soleure", "Naters": "Brigue", "Brussels": "Bruxelles", "Antwerpen": "Anvers", "Antwerp": "Anvers", "Gent": "Gand", "Ghent": "Gand", "Brugge": "Bruges", "Leuven": "Louvain", "Mechelen": "Malines", "Kortrijk": "Courtrai", "Oostende": "Ostende", "Ostend": "Ostende", "Luxembourg": "Luxembourg", "Aalst": "Alost", "Koksijde": "Coxyde", "Padua": "Padoue", "Aosta": "Aoste", "Ventimiglia": "Vintimille", "Siena": "Sienne", "Aachen": "Aix-la-Chapelle", "Girona": "Gérone", "Figueres": "Figueras", "Bragança": "Bragance", "Castelló de la Plana": "Castellón de la Plana", "Castellón de la Plana": "Castellón de la Plana", "Trier": "Trèves", "Hasselt": "Hasselt"}}


def load_cities(cities_txt, places):
    ne = [((f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0]), f["properties"]) for f in json.load(open(places))["features"]]
    out = defaultdict(list)
    back = {("GB" if i == "GB" else i): c for c, i in ISO.items()}
    near = defaultdict(list)
    for p, q in ne: near[(round(p[0]), round(p[1]))].append((p, q))
    for l in open(cities_txt, encoding="utf-8"):
        f = l.split("\t")
        if f[8] not in back or int(f[14]) < 5000 or f[1] == "Meikle Earnock" or f[7] in ("PPLX", "PPLQ", "PPLH"): continue
        p, names, alt = (float(f[4]), float(f[5])), {}, f[3].split(",")
        pop = int(f[14])
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for q, pr in near[(round(p[0]) + i, round(p[1]) + j)]:
                    ascii_ = lambda s: "".join(x for x in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(x)).lower()
                    if dist(p, q) < 12 and (ascii_(pr["NAME"]) in [ascii_(x) for x in [f[1], f[2]] + alt]) and pop > 60000:
                        names = {k: pr["NAME_" + k.upper()] for k in ("en", "es", "pt", "it", "de", "pl", "el", "fr", "nl", "hu", "sv", "ja", "ko", "tr", "id", "vi") if pr.get("NAME_" + k.upper())}
                        names |= {k: pr[v] for k, v in (("pt-BR", "NAME_PT"), ("zh-TW", "NAME_ZHT")) if pr.get(v)}
        if f[8] == "BG":
            cy = [a for a in alt if re.fullmatch("[А-Яа-яЪъЬь -]+", a) and not re.search("[ыэё]", a)]
            if cy: names["bg"] = max(cy, key=lambda a: difflib.SequenceMatcher(None, cyr(a), plain(f[2])).ratio())
        if f[8] == "GR" and "el" not in names:
            gk = [a for a in alt if re.search("[Α-Ωα-ωά-ώ]", a) and not re.search("[ἀ-῿]", a)]
            if gk: names["el"] = max(gk, key=lambda a: difflib.SequenceMatcher(None, latin(a), plain(f[2])).ratio())
        if f[8] == "KR":  # 천안시, 서울특별시 -> 천안, 서울
            ko = [names["ko"]] if "ko" in names else sorted((a for a in alt if re.fullmatch("[가-힣]{2,}", a)), key=len)
            if ko: names["ko"] = re.sub("(특별자치시|특별시|광역시|(?<=..)[시군])$", "", ko[0])
        if f[8] == "JP":
            ja = [names["ja"]] if "ja" in names else sorted((a for a in alt if re.fullmatch("[一-龯々ヶケノァ-ヴーぁ-ん]+", a) and re.search("[一-龯]", a) and a.encode("shift_jis", "ignore").decode("shift_jis") == a), key=lambda a: (a[-1] not in "市町村", len(a)))
            if ja: names["ja"] = "東京" if ja[0] == "東京都" else re.sub("(?<=.)[市町村]$", "", ja[0])
        if f[8] == "TW" and "zh-TW" not in names:  # 新竹市 -> 新竹
            zh = sorted((a for a in alt if re.fullmatch("[一-龯]{2,4}", a) and a.encode("big5", "ignore").decode("big5") == a), key=lambda a: (a[-1] not in "市鎮鄉區", len(a)))
            if zh: names["zh-TW"] = re.sub("(?<=..)[市鎮鄉區]$", "", zh[0])
        if f[8] == "TH" and "th" not in names:  # nom thaï (Natural Earth n'en a pas) : le premier en écriture thaïe, sans « province de », « commune de »
            th = [a for a in alt if re.fullmatch("[\u0E00-\u0E7F ]+", a)]
            if th: names["th"] = re.sub("^(จังหวัด|อำเภอ|เทศบาลนคร|เทศบาลเมือง|เทศบาลตำบล|ตำบล)", "", th[0])
        if f[8] == "TW": names["en"] = re.sub(" City$", "", names.get("en", f[1]))
        if f[8] in ("KR", "JP"): names["en"] = re.sub("-(si|gun|shi)$", "", names.get("en", f[1]))
        for l in LANGS.get(back[f[8]], []):
            if f[1] in LOCAL.get(l, {}): names[l] = LOCAL[l][f[1]]
        if f[8] == "RO": names["ro"] = names.get("ro", f[1]).replace("ţ", "ț").replace("ş", "ș").replace("Ţ", "Ț").replace("Ş", "Ș")
        out[back[f[8]]].append((p, pop, f[1], names))
    return out


def terres(ne50, enc):
    """Fond de la carte d'Europe : le contour de chaque pays, très simplifié."""
    land = defaultdict(list)
    for f in json.load(open(ne50))["features"]:
        iso, g = f["properties"]["ISO_A2_EH"], f["geometry"]
        k = next((c for c, i in ISO.items() if i == iso), "")
        for poly in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
            r = [(y, x) for x, y in poly[0]]
            if max(q[0] for q in r) < 29.5 or min(q[0] for q in r) > 62 or max(q[1] for q in r) < -12 or min(q[1] for q in r) > 32: continue
            if f["properties"]["CONTINENT"] not in ("Europe", "Asia", "Africa", "North America", "South America", "Oceania"): continue
            r = [(min(72, max(28, a)), min(50, max(-20, b))) for a, b in r]
            s = simplify(r[:len(r) // 2 + 1], 2500) + simplify(r[len(r) // 2:], 2500)[1:]
            if len(s) > 4: land[k].append(enc([(round(a * 1e2), round(b * 1e2)) for a, b in s]))
    return land


def main(raw, ne10, ne50, cities_txt, places, mode=""):
    """mode « ajout » : seuls les pays présents dans BRUT sont refaits ; pour un pays d'Europe, ses autoroutes sont ajoutées
    à la carte d'Europe, dont le fond est redessiné (le pays y prend sa place)."""
    ajout = mode == "ajout"
    cities = load_cities(cities_txt, places)
    axes, lines = {}, {}
    with Pool(6) as pool:
        for c, a, l in pool.imap_unordered(country, [(c, raw, ne10, cities[c]) for c in ISO if (Path(raw) / f"{c}.json").exists()]):
            axes[c], lines[c] = a, l
            print(c, len(a), "axes", len(l), "lignes ; sans sens", sum(v[1] is None for x in a.values() for v in x["areas"].values()), flush=True)
    enc = lambda l: [v for i, q in enumerate(l) for v in (q if not i else (q[0] - l[i - 1][0], q[1] - l[i - 1][1]))]
    if ajout:
        if eu := [c for c in lines if c not in HORS_EUROPE]:
            f = HERE.parent.parent / "jeu" / "europe.json"; old = json.loads(f.read_text())
            roads = old["roads"] | {c: {s: [enc(l) for l in lines[c][s]] for s in lines[c]} for c in eu}
            f.write_text(json.dumps({"land": terres(ne50, enc), "roads": {c: roads[c] for c in ISO if c in roads}}, separators=(",", ":")))
            print("carte", f.stat().st_size // 1024, "Ko")
        for (c, r, bout), (ici, en) in BOUTS.items():
            if c in axes: axes[c][r][bout] = {PAYS[c][0]: ici, "en": en}
        f = HERE / "data" / "axes.json"; old = json.loads(f.read_text(encoding="utf-8")) | {c: a for c, a in axes.items() if c in PAYS}
        f.write_text(json.dumps({c: old[c] for c in ISO if c in old}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        f = HERE / "data" / "lignes.json"; old = json.loads(f.read_text()) | {c: {s: [enc(l) for l in ls] for s, ls in lines[c].items()} for c in lines}
        f.write_text(json.dumps({c: old[c] for c in ISO if c in old}, separators=(",", ":")))
        return
    land = terres(ne50, enc)
    order = list(ISO)
    for r in json.loads((HERE / "data" / "jp.json").read_text(encoding="utf-8")):
        v = [(a["n"], axes["jp"][r["slug"]]["areas"][a["id"]]) for a in r["areas"] if a["id"] in axes["jp"][r["slug"]]["areas"]]
        for i in contredits([n for n, _ in v], [x[1] for _, x in v]): v[i][1][1] = None
    for (c, r, bout), (ici, en) in BOUTS.items():
        axes[c][r][bout] = {PAYS[c][0]: ici, "en": en}
    (HERE / "data" / "axes.json").write_text(json.dumps({c: axes[c] for c in order if c in PAYS and c in axes and c != "fr"}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    out = HERE.parent.parent / "jeu" / "europe.json"
    out.write_text(json.dumps({"land": land, "roads": {c: {s: [enc(l) for l in ls] for s, ls in lines[c].items()} for c in order if c in lines and c not in HORS_EUROPE}}, separators=(",", ":")))
    print("carte", out.stat().st_size // 1024, "Ko")
    # tracé des autoroutes de chaque pays, pour la carte de son jeu des aires
    (HERE / "data" / "lignes.json").write_text(json.dumps({c: {s: [enc(l) for l in ls] for s, ls in lines[c].items()} for c in order if c in lines}, separators=(",", ":")))


if __name__ == "__main__":
    main(*sys.argv[1:])
