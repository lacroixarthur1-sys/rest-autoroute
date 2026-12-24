#!/usr/bin/env python3
"""Transforme les données brutes OpenStreetMap (extract_osm.py) en données compactes : scripts/pays/data/<pays>.json
  python3 scripts/pays/build_data.py DOSSIER_BRUT ne_10m_admin_0_countries.geojson [cities5000.txt] es pt ...
On garde seulement les aires situées le long d'une autoroute et où un point de restauration est cartographié."""
import json, math, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEFT_DRIVING = {"uk", "ie", "jp", "au", "za", "my", "id", "in", "th"}
# Amérique du Nord et Australie : beaucoup de « truck stops » à une sortie, accessibles dans les deux sens. On n'affiche un sens
# que si le nom en donne un.
SENS_NOM = {"us": r"bound|\b[NSEW]B\b", "ca": r"bound|\b(north|south|east|west|nord|sud|est|ouest)\b", "au": r"bound|\b(north|south|east|west)\b"}
ANGLAIS = {"マクドナルド": "McDonald's", "バーガーキング": "Burger King", "スターバックス": "Starbucks", "맥도날드": "McDonald's", "버거킹": "Burger King"}  # nom anglais des enseignes, pour les pages en anglais du Japon et de la Corée
BRANDS = {"mcdonald's": "McDonald's", "mcdonalds": "McDonald's", "mc donald's": "McDonald's", "mcdonald’s": "McDonald's", "burger king": "Burger King",
          "starbucks": "Starbucks", "starbucks coffee": "Starbucks", "kfc": "KFC", "subway": "Subway", "costa": "Costa Coffee", "costa coffee": "Costa Coffee",
          "greggs": "Greggs", "nordsee": "Nordsee", "pret": "Pret A Manger", "pret a manger": "Pret A Manger", "autogrill": "Autogrill", "sarni": "Sarni", "chef express": "Chef Express"}

# Thaïlande : la même enseigne écrite de plusieurs façons
BRANDS.update({k: "Café Amazon" for k in ("คาเฟ่ อเมซอน", "cafe amazon", "café amazon", "amazon cafe", "amazon", "cafe' amazon", "café amazon for chang", "amaz")})
BRANDS.update({"inthanin coffee": "Inthanin", "inthanin cafe": "Inthanin", "inthanin": "Inthanin", "black canyon coffee": "Black Canyon", "chester's grill": "Chester's",
               "เชสเตอร์ส": "Chester's", "5 star chicken": "Five Star", "ไก่ย่างห้าดาว": "Five Star", "ร้านไก่ย่างห้าดาว": "Five Star", "punthai coffee": "Punthai",
               "กาแฟพันธุ์ไทย": "Punthai", "พันธุ์ไทย": "Punthai", "phanthai cafe": "Punthai"})
BRANDS.update({"スターバックスコーヒー": "スターバックス", "スターバックス コーヒー": "スターバックス", "ドトールコーヒー": "ドトール", "mychef": "My Chef", "sarniway": "Sarni Way", "wild bean café": "Wild Bean Cafe", "shell café": "Shell Cafe", "coffee fellows gmbh": "Coffee Fellows"})
# aires présentes dans l'extrait d'un pays mais situées de l'autre côté de la frontière
HORS = {"kr": [(37.49883, 127.14542)], "tr": ["EMEKTAR OTO ÖZEL SERVİS"],  # rue de restaurants à Séoul, garage
        "at": ["St. Margrethen Süd", "St. Margrethen Nord", (48.07104, 17.07297), (47.92253, 17.11301)],
        "it": ["Raststation Brennersee", "Raststation Brennerpass"],
        "dz": ["Mercedes-Benz MEHARZI"],
        "de": ["Raststation Walserberg Nord", "Raststation Walserberg Süd", "Mumpf-Nord", "Raststation Suben", "Raststation Bodensee Hörbranz", "Grensovergang Gennep Autoweg", "Poort van Groningen"]}
# contour des pays trop grossier : ces aires sont bien dans le pays
DEDANS = ("Aire de Wasserbillig",)
# au bord de la frontière, la route la plus proche porte le numéro du pays voisin
NUMEROS = {"Bentheimer Wald": "A30", "Raststätte Niederdorf-Süd": "A40"}
# dernier mot du nom -> côté de l'autoroute -> sens ; en cas de contradiction avec le calcul, on n'affiche pas de sens
COTES = {"de": dict(nord="W", süd="E", ost="N", west="S"), "at": dict(nord="W", süd="E", ost="N", west="S"),
         "it": dict(nord="W", sud="E", est="N", ovest="S"), "pl": dict(północ="W", południe="E", wschód="N", zachód="S"),
         "nl": dict(noord="W", zuid="E", oost="N", west="S"), "be": dict(noord="W", zuid="E", oost="N", west="S", nord="W", sud="E", est="N", ouest="S"),
         "ch": dict(nord="W", süd="E", sud="E", ost="N", est="N", west="S", ouest="S", ovest="S"),
         "lu": dict(nord="W", sud="E", est="N", ouest="S"), "dk": dict(nord="W", syd="E", øst="N", vest="S"), "se": dict(norra="W", södra="E", östra="N", västra="S"),
         "hr": dict(sjever="W", jug="E", istok="N", zapad="S"), "si": dict(sever="W", jug="E", vzhod="N", zahod="S")}

# périphériques : on y tourne en rond, nord/sud n'y veut rien dire
RINGS = {"be": ("R0",), "nl": ("A10",), "ie": ("M50",), "uk": ("M25", "M60"), "it": ("A90",), "es": ("M-30", "M-40", "M-50"), "de": ("A10",), "kr": ("100",)}


def both_sides(c, a, l):
    """Aire à une sortie, accessible dans les deux sens : Autohof allemand, ou aire anglaise sans jumelle en face."""
    if c in SENS_NOM:
        return not re.search(SENS_NOM[c], a["n"], re.I)
    if re.search(r"auto(hof|port)", a["n"], re.I):
        return True
    if c == "jp" and re.search("上り|下り|内回り|外回り|[東西南北]行き", a["n"]): return False
    return c in LEFT_DRIVING and not any(o is not a and meters((o["lat"], o["lng"]), (a["lat"], a["lng"])) < 1500 for o in l)


def contredits(noms, sens):
    """Japon : 上り (vers Tokyo) et 下り sont écrits dans le nom. Sur une autoroute, les aires dont le sens calculé (+1, -1, None)
    contredit la majorité des autres sont renvoyées : on n'affiche pas de sens pour elles."""
    v = {i: (1 if re.search("上り|内回り", n) else -1) * s for i, (n, s) in enumerate(zip(noms, sens)) if s and re.search("上り|内回り|下り|外回り", n)}
    return [i for i, x in v.items() if x * sum(v.values()) < 0 or not sum(v.values())]


def check_direction(c, name, d):
    m = re.search(r"\b(north|south|east|west)bound", name, re.I) if c in LEFT_DRIVING or c in SENS_NOM else None
    if m:
        return m[1][0].upper()
    w = COTES.get(c, {}).get((name.lower().split() or [""])[-1])
    return "" if w and d and w != d and (w in "NS") == (d in "NS") else d


def meters(a, b):
    kx = math.cos(math.radians((a[0] + b[0]) / 2)) * 111320
    return math.hypot((a[0] - b[0]) * 110540, (a[1] - b[1]) * kx)


def slug(s):
    """40 caractères au plus : le serveur du classement refuse les identifiants d'autoroute plus longs."""
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c))).strip("-")[:40].strip("-")


E_ROUTES = ("se", "dk", "be", "jp", "no", "my", "ph")  # pays où l'autoroute est connue par son numéro européen (E4, E45) ; Malaisie, Philippines : E1, E2
GARDER = {"za": r"N\d+", "my": r"E\d+", "mx": r"MEX \w+", "br": r"[A-Z]{2}-\d{3}\w?", "ar": r"(RN|RP|AU|AP) \d+", "cl": r"Ruta \d+[A-Z]?", "tw": r"\d+", "id": r"Tol .+",
          "ph": r"E\d+", "th": r"\d{1,3}", "dz": r"A\d+|RN\d+\w?", "vn": r"CT\.\d+"}


# Japon : la carte range aussi parmi les aires des coins fumeurs, des parkings et des relais de route ordinaire. On ne garde
# que les SA / PA ; et les voies express urbaines (« 3 » existe à Tokyo et à Osaka) sont laissées de côté, sauf B (Daikoku PA).
AIRE_JP = r"(SA|PA|ＳＡ|ＰＡ|サービスエリア|パーキングエリア|ハイウェイオアシス)"


CYR_SR = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ",
                  "a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š A B V G D Đ E Ž Z I J K L Lj M N Nj O P R S T Ć U F H C Č Dž Š".split()))


def latin_sr(t):
    """Serbe cyrillique -> latin (l'alphabet du site serbe)."""
    return "".join(CYR_SR.get(ch, ch) for ch in t)


def norm_ref(r, c):
    """États-Unis et Canada : I10 -> I-10, NB2 -> NB-2, 401WEST -> 401. Mexique, Argentine, Chili : comme sur les panneaux."""
    if c in ("us", "ca"):
        r = re.sub(r"(NORTH|SOUTH|EAST|WEST|[NSEW]B?)$", "", r) if re.search(r"\d(NORTH|SOUTH|EAST|WEST|[NSEW]B?)$", r) else r
        r = re.sub(r"^([A-Z]{1,3})(\d+[A-Z]?)$", r"\1-\2", r)
        r = re.sub(r"^([A-Z]{2})(\d+)(LOOP|TOLL)$", lambda m: f"{m[1]}-{m[2]} {m[3].title()}", r)  # AZ101LOOP -> AZ-101 Loop
    if c == "mx": r = re.sub(r"^MEX-?(\w+)$", r"MEX \1", r)  # MEX15D -> MEX 15D, comme sur les panneaux
    if c == "ar": r = re.sub(r"^(RN|RP|AU|AP)A?0*(\d+)$", r"\1 \2", r)  # RN9 -> RN 9
    if c == "me": r = r.replace("A-", "A")  # A-1 -> A1
    if c == "cl" and re.fullmatch(r"\d+[A-Z]?", r): r = "Ruta " + r  # 5 -> Ruta 5
    return r


def nom_tol(tags):
    """Indonésie : les autoroutes sont connues par leur nom (Jalan Tol Jakarta–Merak -> Tol Jakarta–Merak), pas par un numéro."""
    n = tags.get("name", "").split(";")[0].strip()
    if not n.lower().startswith("jalan tol "): return None
    return "Tol " + re.sub(r"\s*[-—–]\s*", "–", n[10:].strip())


def clean_ref(tags, c=""):
    if c == "id": return nom_tol(tags)
    for r in re.split(r"[;,/]", tags.get("ref", "")):
        r = re.sub(r"\s+", "", r).upper().replace("Α", "A")
        if c in ("th", "ph", "vn") and re.fullmatch(r"AH\d+", r): continue  # route asiatique : le numéro du pays vient après
        if r and (c in E_ROUTES or not re.fullmatch(r"E-?\d+", r)):
            return norm_ref(r, c)
    return None


def center(e):
    return (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"]) if "center" in e else None


def kind(t):
    c, name = t.get("cuisine", "").lower(), (t.get("brand") or t.get("name") or "").lower()
    if "pizza" in c or re.search("pizza|ピザ|피자", name):
        return "pizza"
    if re.search(r"burger|chicken", c) or re.search(r"mcdonald|burger|kfc|five guys|マクドナルド|バーガー|ケンタッキー|ロッテリア|맥도날드|버거|롯데리아|치킨|맘스터치", name):
        return "burger"
    if re.search(r"bakery|sandwich|pastry", c) or re.search(r"greggs|subway|back|bäck|panader|paul\b|ベーカリー|パン工房|パン屋|베이커리|파리바게|뚜레쥬르|빵", name):
        return "bakery"
    if t.get("amenity") == "cafe" or "coffee" in c or re.search("スターバックス|コーヒー|커피|카페", name):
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


ROUTE_NOMS = {"jp": "ja", "kr": "ko", "tw": "zh-TW"}  # pays où l'autoroute porte un nom, et langue de ce nom


def route_names(c, roads):
    """Au Japon et en Corée, on connaît l'autoroute par son nom (東名高速道路, 경부고속도로) plus que par son numéro : {numéro: {langue: nom}}."""
    km = defaultdict(lambda: defaultdict(float))
    for w in roads:
        t, g = w["tags"], w["geometry"]
        if t.get("name"): km[clean_ref(t, c)][(t["name"].split(";")[0], t.get("name:en", "").split(";")[0])] += sum(meters((a["lat"], a["lon"]), (b["lat"], b["lon"])) for a, b in zip(g, g[1:]))
    out = {}
    for r, l in km.items():
        best = sorted(l.items(), key=lambda x: -x[1]); keep = [n for n, v in best if v > .3 * best[0][1]][:2]
        out[r] = {k: {"tw": "、"}.get(c, "・").join(dict.fromkeys(n[i] for n in keep if n[i])) for i, k in ((0, ROUTE_NOMS[c]), (1, "en")) if keep[0][i]}
    return out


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
    geo = {f["properties"]["ISO_A2_EH"]: polygons(f["geometry"]) for f in json.load(open(ne))["features"] if f["properties"]["CONTINENT"] in ("Europe", "Asia", "Africa", "North America", "South America", "Oceania")}
    return lambda p: not in_country(geo[ISO[c]], *p) and any(in_country(g, *p) for i, g in geo.items() if i != ISO[c])


VILLES_PROCHES = ("cl", "ar", "mx", "br", "za", "my", "id", "in", "th", "ph", "vn")  # beaucoup d'aires sans nom dans OpenStreetMap


def villes_de(c, txt):
    """Villes de plus de 5000 habitants (GeoNames cities5000) : [((lat, lng), nom)]."""
    from build_autoroutes import ISO
    if c == "th":  # site en thaï : le nom thaï de la ville (et l'anglais pour les pages en anglais)
        thai = lambda f: next((n for n in f[3].split(",") if re.fullmatch("[\u0E00-\u0E7F ]+", n)), None)
        return [((float(f[4]), float(f[5])), thai(f), f[1]) for f in (l.split("\t") for l in open(txt, encoding="utf-8")) if f[8] == ISO[c] and f[7] not in ("PPLX", "PPLQ", "PPLH") and thai(f)]
    return [((float(f[4]), float(f[5])), f[1]) for f in (l.split("\t") for l in open(txt, encoding="utf-8")) if f[8] == ISO[c] and f[7] not in ("PPLX", "PPLQ", "PPLH")]


def build(c, raw, other=lambda p: False, villes=()):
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
        if tag(s).get("amenity") in ("restaurant", "fast_food", "cafe"): attached[n].append(tag(s))  # relais routier australien : il est lui-même le restaurant
        for t in attached[n]:
            if t.get("amenity") in ("restaurant", "fast_food", "cafe", "food_court"):
                name = (t.get("brand") or t.get("name") or "").split(";")[0].strip()[:40]
                name = re.sub(r"\s+(N/S|S/N)$", "", name)
                if name == tag(s).get("name") or c == "jp" and re.search(AIRE_JP + r"( ?[(（].*)?$", name): name = ""
                name = BRANDS.get(name.lower(), name)
                en = (t.get("brand:en") or t.get("name:en") or "").split(";")[0].strip()[:40]
                if c in ("jp", "kr") and name and en and en != name: ANGLAIS.setdefault(name, BRANDS.get(en.lower(), en))
                food.setdefault((name.lower(), "" if name else kind(t)), [name, kind(t)])
        food = [f for f in food.values() if f[0]] or [f for f in food.values()][:1]
        if not food and c == "tw" and re.search("服務區", tag(s).get("name", "")): food = [["", "self"]]  # Taïwan : toutes ont une aire de restauration
        if not food:
            stats["sans resto"] += 1; continue
        if c == "jp" and (not re.search(AIRE_JP, tag(s).get("name", "")) or re.search("喫煙|駐車場", tag(s)["name"])):
            stats["pas une aire d'autoroute"] += 1; continue
        p = center(s)
        if any(h == tag(s).get("name") if isinstance(h, str) else meters(h, p) < 50 for h in HORS.get(c, [])) or tag(s).get("name") not in DEDANS and other(p):
            stats["autre pays"] += 1; print("  autre pays :", c, tag(s).get("name"), p); continue
        if c == "ma":  # beaucoup de restaurants marocains portent le nom de l'aire : c'est l'aire qu'il nomme
            m = next((f for f in food if re.match(r"aire (de |se )?service", f[0], re.I)), None)
            if m:
                if not tag(s).get("name"): s["tags"] = tag(s) | {"name": m[0].replace("Aire se", "Aire de")}
                food = [f for f in food if not re.match(r"aire (de |se )?service", f[0], re.I)] or [["", m[1]]]
        r = nearest_road(p, near_roads(p))
        if not r or r[0] > 400:
            stats["loin d'une autoroute"] += 1; continue
        if c == "jp" and not re.fullmatch(r"[EC]\d+[A-Z]?|CA|B", clean_ref(tag(r[1]), c)):
            stats["voie urbaine"] += 1; continue
        am = [t.get("amenity") or t.get("leisure") for t in attached[n]] + ["fuel" if tag(s).get("fuel") == "yes" else ""]
        sv = [k for k, a in (("fuel", "fuel"), ("ev", "charging_station"), ("wc", "toilets"), ("play", "playground")) if a in am]
        good = r[3] == (-1 if c in LEFT_DRIVING else 1) and tag(r[1]).get("oneway") != "no"
        carbu = next(((t.get("brand") or t.get("name") or "").split(";")[0].strip() for t in attached[n] + [tag(s)] if t.get("amenity") == "fuel" or t is tag(s) and t.get("brand")), "")
        areas.append({"_fuel": carbu, "ref": NUMEROS.get(tag(s).get("name"), clean_ref(tag(r[1]), c)), "n": (tag(s).get("name") or "").strip()[:70], "e": (tag(s).get("name:en") or tag(s).get("int_name") or "").strip()[:70], "lat": round(p[0], 5), "lng": round(p[1], 5),
                      "b": r[2] if good else None, "f": food, "s": sv})
    # aire sans nom : l'enseigne et la ville la plus proche (« Pronto Copec Rancagua »), comme on l'appelle sur place
    if c in VILLES_PROCHES and villes:
        for a in areas:
            marque = next((f[0] for f in a["f"] if f[0]), "")
            if c == "th" and re.fullmatch(r"(PTT|Shell|Bangchak|Caltex|Esso|PT|Susco|Pure|ปตท\.?|บางจาก|เชลล์)( Station)?", a["_fuel"], re.I): marque = {"ปตท": "PTT", "ปตท.": "PTT", "บางจาก": "Bangchak", "เชลล์": "Shell", "pt": "PT"}.get(a["_fuel"].replace(" Station", "").lower(), a["_fuel"].replace(" Station", ""))  # Thaïlande : la station-service donne son nom à l'arrêt
            v = min(villes, key=lambda v: meters(v[0], (a["lat"], a["lng"])), default=None)
            if c == "vn" and a["n"] in ("", "Trạm dừng nghỉ") and v and meters(v[0], (a["lat"], a["lng"])) < 30000: a["n"] = "Trạm dừng nghỉ " + re.sub(r"^(Thị Trấn|Thị Xã|Thành Phố) ", "", v[1]); continue  # Vietnam : « aire de » + ville, comme sur place
            if not a["n"] and marque and v and meters(v[0], (a["lat"], a["lng"])) < 30000:
                a["n"] = (marque if v[1].lower() in marque.lower() else f"{marque} {v[1]}")[:70]
                if len(v) > 2: a["e"] = f"{marque} {v[2]}"[:70]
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
    names = route_names(c, roads) if c in ROUTE_NOMS else {}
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
            b = a.pop("b"); a.pop("ref"); a.pop("_fuel", None)
            if not a["e"] or a["e"] == a["n"]: del a["e"]
            v = None if b is None else math.cos(math.radians(b)) if ns else math.sin(math.radians(b))
            # cap trop en travers de l'axe général : on n'affiche pas de sens plutôt que d'en deviner un
            a["d"] = "" if v is None or abs(v) < .35 else ("N" if v > 0 else "S") if ns else ("E" if v > 0 else "W")
            a["d"] = "" if ref in RINGS.get(c, ()) or both_sides(c, a, l) and not re.search("bound", a["n"], re.I) else check_direction(c, a["n"], a["d"])
            a["f"].sort(key=lambda f: f[0].lower())
        if c == "jp":
            for i in contredits([a["n"] for a in l], [{"": None, "N": 1, "E": 1}.get(a["d"], -1) for a in l]): l[i]["d"] = ""
        out.append({"ref": ref, "slug": slug(ref), "areas": l} | ({"noms": names[ref]} if names.get(ref) else {}))
    out.sort(key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", r["ref"])] )
    if c == "us": out = [r for r in out if not re.search("BUS", r["ref"])]; out.sort(key=lambda r: (not r["ref"].startswith("I-"), -len(r["areas"])))  # les Interstates d'abord, les plus fournies en tête
    if c == "au": out = [r for r in out if re.fullmatch(r"[MAB]\d+", r["ref"])]; out.sort(key=lambda r: (r["ref"][0] != "M", -len(r["areas"])))  # routes M (autoroutes) d'abord, puis les grandes routes A et B
    if c == "rs":  # le site serbe est en alphabet latin : nom translittéré
        for r in out:
            for a in r["areas"]:
                a.pop("e", None); a["n"] = latin_sr(a["n"]); a["f"] = [[latin_sr(n), t] for n, t in a["f"]]
    if c in ("be", "jp"): out.sort(key=lambda r: r["ref"][0] != "E")  # les grandes autoroutes d'abord
    # numéros qui comptent comme autoroutes ou grandes routes du pays (le reste : rue, route locale, voisin)
    if c in GARDER: out = [r for r in out if re.fullmatch(GARDER[c], r["ref"])]
    if c in ("br", "cl", "ar", "mx", "id", "my", "za", "in", "th", "dz", "vn"): out.sort(key=lambda r: -len(r["areas"]))  # les plus fournies en tête
    n = sum(len(r["areas"]) for r in out)
    print(c, "aires", n, "| autoroutes", len(out), "| sans nom", sum(not a["n"] for r in out for a in r["areas"]), "| sans sens", sum(not a["d"] for r in out for a in r["areas"]),
          "| écartées", dict(stats))
    return out


if __name__ == "__main__":
    (HERE / "data").mkdir(exist_ok=True)
    ne = [a for a in sys.argv[2:] if a.endswith(".geojson")]
    txt = next((a for a in sys.argv[2:] if a.endswith(".txt")), None)  # GeoNames cities5000.txt, pour nommer les aires sans nom
    for c in [a for a in sys.argv[2:] if a not in ne and a != txt]:
        d = build(c, json.loads((Path(sys.argv[1]) / f"{c}.json").read_text()), *[abroad(c, x) for x in ne][:1], villes=villes_de(c, txt) if txt and c in VILLES_PROCHES else ())
        f = HERE / "data" / f"{c}.json"
        give_ids(c, d, json.loads(f.read_text(encoding="utf-8")) if f.exists() else [])
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if c in ("jp", "kr"):
            vus = {x[0] for r in d for a in r["areas"] for x in a["f"]}
            (HERE / "data" / f"enseignes_{c}.json").write_text(json.dumps({k: v for k, v in sorted(ANGLAIS.items()) if k in vus}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
