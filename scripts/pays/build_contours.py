"""Contour de chaque pays, pour le fond de la carte du jeu des aires : data/contours.json.
Usage : python3 build_contours.py ne_10m_admin_0_countries.geojson   (Natural Earth, domaine public)"""
import json
import math
import sys
from pathlib import Path

from build_autoroutes import ISO
from langues import HORS_EUROPE

HERE = Path(__file__).resolve().parent


def simplify(pts, tol):
    """Douglas-Peucker, sans récursion."""
    keep, todo = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while todo:
        a, b = todo.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        n, best, at = math.hypot(x2 - x1, y2 - y1), tol, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / n if n else math.hypot(x - x1, y - y1)
            if d > best: best, at = d, i
        if at is not None:
            keep.add(at); todo += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def area(r): return abs(sum(a[1] * b[0] - b[1] * a[0] for a, b in zip(r, r[1:]))) / 2


def main(ne, mode=""):
    """mode « ajout » : les pays déjà présents dans contours.json gardent leur contour."""
    out = {}
    for f in json.load(open(ne))["features"]:
        c = next((k for k, i in ISO.items() if i == f["properties"]["ISO_A2_EH"]), None)
        g = f["geometry"]
        if not c: continue
        rings = [[(y, x) for x, y in p[0]] for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]
        if c in ("ma", "dz"):  # le pays continue plus au sud, mais sans autoroute : la carte s'arrête sous Agadir, sous Laghouat
            y = {"ma": 29.2, "dz": 32}[c]
            haut = lambda r: [x for a, b in zip(r, r[1:] + r[:1]) for x in ([a] if a[0] >= y else []) + ([(y, a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0]))] if (a[0] < y) != (b[0] < y) else [])]
            rings = [haut(r) for r in rings if max(q[0] for q in r) > y + .8]
        elif c == "us":  # les 48 États contigus : l'Alaska et Hawaï n'ont pas d'autoroute inter-États reliée
            rings = [r for r in rings if min(q[1] for q in r) > -130 and max(q[0] for q in r) > 25]
        elif c not in HORS_EUROPE:  # sans les îles lointaines (Canaries, Açores, outre-mer)
            rings = [r for r in rings if min(q[0] for q in r) > 34 and min(q[1] for q in r) > -12 and max(q[1] for q in r) < 40]
        if c == "no":  # sans le Svalbard ni Jan Mayen
            rings = [r for r in rings if max(q[0] for q in r) < 71.5]
        # îles lointaines sans autoroute : Chatham, île de Pâques, Andaman, îles du Prince-Édouard, Kinmen et Matsu ; Bornéo, Sulawesi…
        loin = {"nz": lambda r: min(q[1] for q in r) < 160, "cl": lambda r: min(q[1] for q in r) < -80, "in": lambda r: min(q[1] for q in r) > 91,
                "za": lambda r: max(q[0] for q in r) < -40, "tw": lambda r: min(q[1] for q in r) < 119.7,
                # aires seulement sur la péninsule malaise, et à Sumatra, Java et Bali
                "my": lambda r: max(q[1] for q in r) > 105, "ph": lambda r: max(q[0] for q in r) < 17,  # aires seulement sur Luçon
                "id": lambda r: not (max(q[1] for q in r) < 107 or max(q[0] for q in r) < -5 and min(q[1] for q in r) < 116)}
        if c in loin: rings = [r for r in rings if not loin[c](r)]
        if c == "ca":  # sans les îles de l'Arctique
            rings = [r for r in rings if min(q[0] for q in r) < 55]
        if not rings or f["properties"]["ADMIN"] in ("Indian Ocean Territories", "Coral Sea Islands", "Ashmore and Cartier Islands", "Brazilian Island"): continue  # îles éloignées rangées sous le même code
        assert c not in out, c
        rings.sort(key=area, reverse=True)
        lat, lng = [q[0] for r in rings for q in r], [q[1] for r in rings for q in r]
        tol = max(max(lat) - min(lat), (max(lng) - min(lng)) * .65) / 700  # un demi-pixel environ
        res = []
        for r in rings:
            if area(r) < area(rings[0]) * .0008: continue
            m = len(r) // 2
            s = [(round(a * 1000), round(b * 1000)) for a, b in simplify(r[:m + 1], tol) + simplify(r[m:], tol)[1:]]
            res.append([v for i, q in enumerate(s) for v in (q if not i else (q[0] - s[i - 1][0], q[1] - s[i - 1][1]))])
        out[c] = {"principaux": sum(area(r) >= area(rings[0]) * .005 for r in rings), "traits": res}
        print(c, len(res), "morceaux", sum(map(len, res)) // 2, "points", out[c]["principaux"])
    if mode == "ajout": out |= json.loads((HERE / "data" / "contours.json").read_text(encoding="utf-8"))
    (HERE / "data" / "contours.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
