#!/usr/bin/env python3
"""Transforme les données brutes OpenStreetMap (extract_osm.py) en données compactes : scripts/pays/data/<pays>.json
  python3 scripts/pays/build_data.py DOSSIER_BRUT ne_10m_admin_0_countries.geojson es pt ...
On garde seulement les aires situées le long d'une autoroute et où un point de restauration est cartographié."""
import json, math, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEFT_DRIVING = {"uk", "ie"}
BRANDS = {"mcdonald's": "McDonald's", "mcdonalds": "McDonald's", "mc donald's": "McDonald's", "mcdonald’s": "McDonald's", "burger king": "Burger King",
          "starbucks": "Starbucks", "starbucks coffee": "Starbucks", "kfc": "KFC", "subway": "Subway", "costa": "Costa Coffee", "costa coffee": "Costa Coffee",
          "greggs": "Greggs", "nordsee": "Nordsee", "pret": "Pret A Manger", "pret a manger": "Pret A Manger", "autogrill": "Autogrill", "sarni": "Sarni", "chef express": "Chef Express"}

BRANDS.update({"mychef": "My Chef", "sarniway": "Sarni Way", "wild bean café": "Wild Bean Cafe", "shell café": "Shell Cafe", "coffee fellows gmbh": "Coffee Fellows"})
# aires présentes dans l'extrait d'un pays mais situées de l'autre côté de la frontière
HORS = {"at": ["St. Margrethen Süd", "St. Margrethen Nord", (48.07104, 17.07297), (47.92253, 17.11301)],
        "it": ["Raststation Brennersee", "Raststation Brennerpass"],
        "de": ["Raststation Walserberg Nord", "Raststation Walserberg Süd", "Mumpf-Nord", "Raststation Suben", "Raststation Bodensee Hörbranz", "Grensovergang Gennep Autoweg", "Poort van Groningen"]}
# contour des pays trop grossier : ces aires sont bien dans le pays
DEDANS = ("Aire de Wasserbillig",)
# au bord de la frontière, la route la plus proche porte le numéro du pays voisin
NUMEROS = {"Bentheimer Wald": "A30", "Raststätte Niederdorf-Süd": "A40"}
# dernier mot du nom -> côté de l'autoroute -> sens ; en cas de contradiction avec le calcul, on n'affiche pas de sens
COTES = {"de": dict(nord="W", süd="E", ost="N", west="S"), "at": dict(nord="W", süd="E", ost="N", west="S"),
         "it": dict(nord="W", sud="E", est="N", ovest="S"), "pl": dict(północ="W", południe="E", wschód="N", zachód="S"),
         "nl": dict(noord="W", zuid="E", oost="N", west="S"), "be": dict(noord="W", zuid="E", oost="N", west="S", nord="W", sud="E", est="N", ouest="S"),
         "lu": dict(nord="W", sud="E", est="N", ouest="S"), "dk": dict(nord="W", syd="E", øst="N", vest="S"), "se": dict(norra="W", södra="E", östra="N", västra="S"),
         "hr": dict(sjever="W", jug="E", istok="N", zapad="S"), "si": dict(sever="W", jug="E", vzhod="N", zahod="S")}

# périphériques : on y tourne en rond, nord/sud n'y veut rien dire
RINGS = {"be": ("R0",), "nl": ("A10",), "ie": ("M50",), "uk": ("M25", "M60"), "it": ("A90",), "es": ("M-30", "M-40", "M-50"), "de": ("A10",)}


def both_sides(c, a, l):
    """Aire à une sortie, accessible dans les deux sens : Autohof allemand, ou aire anglaise sans jumelle en face."""
    if re.search(r"auto(hof|port)", a["n"], re.I):
        return True
    return c in LEFT_DRIVING and not any(o is not a and meters((o["lat"], o["lng"]), (a["lat"], a["lng"])) < 1500 for o in l)


def check_direction(c, name, d):
    m = re.search(r"\b(north|south|east|west)bound", name, re.I) if c in LEFT_DRIVING else None
    if m:
        return m[1][0].upper()
    w = COTES.get(c, {}).get((name.lower().split() or [""])[-1])
    return "" if w and d and w != d and (w in "NS") == (d in "NS") else d


def meters(a, b):
    kx = math.cos(math.radians((a[0] + b[0]) / 2)) * 111320
    return math.hypot((a[0] - b[0]) * 110540, (a[1] - b[1]) * kx)


def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c))).strip("-")


E_ROUTES = ("se", "dk", "be")  # pays où l'autoroute est connue par son numéro européen (E4, E45)


def clean_ref(tags, c=""):
    for r in re.split(r"[;,/]", tags.get("ref", "")):
        r = re.sub(r"\s+", "", r).upper().replace("Α", "A")
        if r and (c in E_ROUTES or not re.fullmatch(r"E-?\d+", r)):
            return r
    return None


def center(e):
    return (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"]) if "center" in e else None


def kind(t):
    c, name = t.get("cuisine", "").lower(), (t.get("brand") or t.get("name") or "").lower()
    if "pizza" in c or "pizza" in name:
        return "pizza"
    if re.search(r"burger|chicken", c) or re.search(r"mcdonald|burger|kfc|five guys", name):
        return "burger"
    if re.search(r"bakery|sandwich|pastry", c) or re.search(r"greggs|subway|back|bäck|panader|paul\b", name):
        return "bakery"
    if t.get("amenity") == "cafe" or "coffee" in c:
        return "coffee"
    return "self"


def nearest_road(p, roads):
    """(distance, tronçon, cap en degrés, côté : +1 à droite du sens de circulation)"""
    best = None
    for w in roads:
        g = w["geometry"]
        kx = math.cos(math.radians(p[0])) * 111320
        for a, b in zip(g, g[1:]):
            ax, ay = (a["lon"] - p[1]) * kx, (a["lat"] - p[0]) * 110540
            dx, dy = (b["lon"] - p[1]) * kx - ax, (b["lat"] - p[0]) * 110540 - ay
            n2 = dx * dx + dy * dy
            if not n2:
                continue
            t = max(0, min(1, -(ax * dx + ay * dy) / n2))
            d = math.hypot(ax + t * dx, ay + t * dy)
            if best is None or d < best[0]:
                cross = dx * -ay - dy * -ax
                best = (d, w, math.degrees(math.atan2(dx, dy)) % 360, -1 if cross > 0 else 1)
    return best


def inside(p, e, margin):
    b = e.get("bounds")
    if not b:
        return meters(p, center(e)) <= margin + 130
    my, mx = margin / 110540, margin / (math.cos(math.radians(p[0])) * 111320)
    return b["minlat"] - my <= p[0] <= b["maxlat"] + my and b["minlon"] - mx <= p[1] <= b["maxlon"] + mx


def give_ids(c, routes, old):
    """Identifiant de chaque aire dans le jeu (es/a-2/nom). Il est gardé d'une mise à jour à l'autre, même si le nom
    change : les aires déjà validées par les joueurs en dépendent."""
    before = {r["ref"]: [a for a in r["areas"] if "id" in a] for r in old}
    for r in routes:
        pairs = sorted((meters((a["lat"], a["lng"]), (o["lat"], o["lng"])), i, j) for i, a in enumerate(r["areas"]) for j, o in enumerate(before.get(r["ref"], [])))
        used, free = set(), set(range(len(r["areas"])))
        for d, i, j in pairs:
            if d < 300 and i in free and j not in used:
                r["areas"][i]["id"] = before[r["ref"]][j]["id"]; used.add(j); free.discard(i)
        taken = {o["id"] for o in before.get(r["ref"], [])}
        for i in sorted(free):
            a = r["areas"][i]
            base = slug(a.get("e") or a["n"])[:50].strip("-") or f"{a['lat']:.2f}-{a['lng']:.2f}".replace(".", "").replace("--", "-o")
            k, n = f"{c}/{r['slug']}/{base}", 2
            while k in taken: k, n = f"{c}/{r['slug']}/{base}-{n}", n + 1
            a["id"] = k; taken.add(k)


def abroad(c, ne):
    """Fonction qui dit si un point est clairement dans un autre pays (les extraits débordent sur les voisins)."""
    from build_autoroutes import ISO, in_country, polygons
    geo = {f["properties"]["ISO_A2_EH"]: polygons(f["geometry"]) for f in json.load(open(ne))["features"] if f["properties"]["CONTINENT"] in ("Europe", "Asia")}
    return lambda p: not in_country(geo[ISO[c]], *p) and any(in_country(g, *p) for i, g in geo.items() if i != ISO[c])


def build(c, raw, other=lambda p: False):
    els = list({(e["type"], e["id"]): e for e in raw["elements"]}.values())
    tag = lambda e: e.get("tags", {})
    services = [e for e in els if tag(e).get("highway") in ("services", "rest_area") and center(e)]
    roads = [e for e in els if tag(e).get("highway") == "motorway" and e.get("geometry") and clean_ref(tag(e), c)]
    pois = [e for e in els if (tag(e).get("amenity") or tag(e).get("leisure") == "playground") and center(e)]
    grid = defaultdict(list)
    for w in roads:
        for cell in {(round(g["lat"], 1), round(g["lon"], 1)) for g in w["geometry"]}:
            grid[cell].append(w)
    near_roads = lambda p: list({w["id"]: w for i in (-.1, 0, .1) for j in (-.1, 0, .1) for w in grid[(round(p[0] + i, 1), round(p[1] + j, 1))]}.values())
    attached = defaultdict(list)
    for q in pois:
        p = center(q)
        cand = [(meters(p, center(s)), n) for n, s in enumerate(services) if abs(center(s)[0] - p[0]) < .02 and abs(center(s)[1] - p[1]) < .03 and inside(p, s, 60)]
        if cand:
            attached[min(cand)[1]].append(tag(q))
    areas, stats = [], defaultdict(int)
    for n, s in enumerate(services):
        food = {}
        for t in attached[n]:
            if t.get("amenity") in ("restaurant", "fast_food", "cafe", "food_court"):
                name = (t.get("brand") or t.get("name") or "").split(";")[0].strip()[:40]
                name = re.sub(r"\s+(N/S|S/N)$", "", name)
                if name == tag(s).get("name"): name = ""
                name = BRANDS.get(name.lower(), name)
                food.setdefault((name.lower(), "" if name else kind(t)), [name, kind(t)])
        food = [f for f in food.values() if f[0]] or [f for f in food.values()][:1]
        if not food:
            stats["sans resto"] += 1; continue
        p = center(s)
        if any(h == tag(s).get("name") if isinstance(h, str) else meters(h, p) < 50 for h in HORS.get(c, [])) or tag(s).get("name") not in DEDANS and other(p):
            stats["autre pays"] += 1; print("  autre pays :", c, tag(s).get("name"), p); continue
        r = nearest_road(p, near_roads(p))
        if not r or r[0] > 400:
            stats["loin d'une autoroute"] += 1; continue
        am = [t.get("amenity") or t.get("leisure") for t in attached[n]] + ["fuel" if tag(s).get("fuel") == "yes" else ""]
        sv = [k for k, a in (("fuel", "fuel"), ("ev", "charging_station"), ("wc", "toilets"), ("play", "playground")) if a in am]
        good = r[3] == (-1 if c in LEFT_DRIVING else 1) and tag(r[1]).get("oneway") != "no"
        areas.append({"ref": NUMEROS.get(tag(s).get("name"), clean_ref(tag(r[1]), c)), "n": (tag(s).get("name") or "").strip()[:70], "e": (tag(s).get("name:en") or tag(s).get("int_name") or "").strip()[:70], "lat": round(p[0], 5), "lng": round(p[1], 5),
                      "b": r[2] if good else None, "f": food, "s": sv})
    # doublons : même aire dessinée deux fois
    kept = []
    for a in areas:
        dup = next((k for k in kept if k["ref"] == a["ref"] and meters((k["lat"], k["lng"]), (a["lat"], a["lng"])) < 450
                    and (k["n"] == a["n"] or not a["n"] or not k["n"]) and (k["b"] is None or a["b"] is None or abs((k["b"] - a["b"] + 180) % 360 - 180) < 60)), None)
        if dup:
            stats["doublons"] += 1
            dup["n"] = dup["n"] or a["n"]
            known = {f[0].lower() for f in dup["f"]}
            dup["f"] += [f for f in a["f"] if f[0].lower() not in known]
            dup["s"] = [k for k in ("fuel", "ev", "wc", "play") if k in dup["s"] + a["s"]]
            if dup["b"] is None: dup["b"] = a["b"]
        else:
            kept.append(a)
    routes = defaultdict(list)
    for a in kept:
        routes[a["ref"]].append(a)
    out = []
    for ref, l in routes.items():
        lat = [a["lat"] for a in l]; lng = [a["lng"] for a in l]
        ns = (max(lat) - min(lat)) * 110540 >= (max(lng) - min(lng)) * math.cos(math.radians(lat[0])) * 111320
        if len(l) == 1 and l[0]["b"] is not None:
            ns = abs(math.cos(math.radians(l[0]["b"]))) > .7
        l.sort(key=lambda a: -a["lat"] if ns else a["lng"])
        for a in l:
            b = a.pop("b"); a.pop("ref")
            if not a["e"] or a["e"] == a["n"]: del a["e"]
            v = None if b is None else math.cos(math.radians(b)) if ns else math.sin(math.radians(b))
            # cap trop en travers de l'axe général : on n'affiche pas de sens plutôt que d'en deviner un
            a["d"] = "" if v is None or abs(v) < .35 else ("N" if v > 0 else "S") if ns else ("E" if v > 0 else "W")
            a["d"] = "" if ref in RINGS.get(c, ()) or both_sides(c, a, l) and not re.search("bound", a["n"], re.I) else check_direction(c, a["n"], a["d"])
            a["f"].sort(key=lambda f: f[0].lower())
        out.append({"ref": ref, "slug": slug(ref), "areas": l})
    out.sort(key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", r["ref"])] )
    if c == "be": out.sort(key=lambda r: r["ref"][0] != "E")  # les grandes autoroutes d'abord
    n = sum(len(r["areas"]) for r in out)
    print(c, "aires", n, "| autoroutes", len(out), "| sans nom", sum(not a["n"] for r in out for a in r["areas"]), "| sans sens", sum(not a["d"] for r in out for a in r["areas"]),
          "| écartées", dict(stats))
    return out


if __name__ == "__main__":
    (HERE / "data").mkdir(exist_ok=True)
    ne = [a for a in sys.argv[2:] if a.endswith(".geojson")]
    for c in [a for a in sys.argv[2:] if a not in ne]:
        d = build(c, json.loads((Path(sys.argv[1]) / f"{c}.json").read_text()), *[abroad(c, x) for x in ne])
        f = HERE / "data" / f"{c}.json"
        give_ids(c, d, json.loads(f.read_text(encoding="utf-8")) if f.exists() else [])
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
