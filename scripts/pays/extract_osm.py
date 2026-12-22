#!/usr/bin/env python3
"""Extrait d'un fichier .osm.pbf (download.geofabrik.de/europe) les aires, les commerces voisins et les autoroutes.
  python3 scripts/pays/extract_osm.py spain-latest.osm.pbf brut/es.json       (nécessite : pip install osmium)
  python3 scripts/pays/extract_osm.py australia-latest.osm.pbf brut/au.json routes   (Australie : aussi les grandes routes nationales,
  « trunk », comptées comme autoroutes, et les relais routiers — roadhouses — même s'ils ne sont pas cartographiés comme aires)
  python3 scripts/pays/extract_osm.py south-africa-latest.osm.pbf brut/za.json tronc   (toutes les grandes routes numérotées, marquées
  "_t" : filtre_tronc.py garde ensuite celles qui comptent comme autoroutes dans ce pays)"""
import json, sys, time
import osmium
from osmium.filter import IdFilter, TagFilter
from osmium.osm import NODE, RELATION, WAY

import re
src, dst = sys.argv[1:3]
ROUTES = len(sys.argv) > 3 and sys.argv[3] in ("routes", "tronc")
TRONC = len(sys.argv) > 3 and sys.argv[3] == "tronc"
RELAIS = re.compile(r"roadhouse|travel cent|service cent|truck ?stop|truckstop", re.I)
t0 = time.time()
SERVICE = [("highway", "services"), ("highway", "rest_area")]
POI = [("amenity", a) for a in ("restaurant", "fast_food", "cafe", "food_court", "fuel", "toilets", "charging_station")] + [("leisure", "playground")]
ways, nodes, member_ids, rels = {}, {}, set(), []

for r in osmium.FileProcessor(src, RELATION).with_filter(TagFilter(*SERVICE)):
    m = [x.ref for x in r.members if x.type == "w" and x.role != "inner"]
    rels.append((r.id, dict(r.tags), m)); member_ids.update(m)
for w in osmium.FileProcessor(src, WAY).with_filter(TagFilter(*SERVICE, *POI, ("highway", "motorway"), *([("highway", "trunk")] if ROUTES else []))):
    ways[w.id] = (dict(w.tags), [n.ref for n in w.nodes])
extra = {}
if member_ids:
    for w in osmium.FileProcessor(src, WAY).with_filter(IdFilter(member_ids)):
        extra[w.id] = [n.ref for n in w.nodes]
need = {n for _, l in ways.values() for n in l} | {n for l in extra.values() for n in l}
loc = {}
for n in osmium.FileProcessor(src, NODE).with_filter(IdFilter(need)):
    loc[n.id] = (n.location.lat, n.location.lon)
for n in osmium.FileProcessor(src, NODE).with_filter(TagFilter(*SERVICE, *POI)):
    nodes[n.id] = (dict(n.tags), n.location.lat, n.location.lon)


def shape(kind, i, tags, pts):
    la, lo = [p[0] for p in pts], [p[1] for p in pts]
    return {"type": kind, "id": i, "tags": tags, "center": {"lat": (min(la) + max(la)) / 2, "lon": (min(lo) + max(lo)) / 2},
            "bounds": {"minlat": min(la), "maxlat": max(la), "minlon": min(lo), "maxlon": max(lo)}}


out, pois = [], []
is_service = lambda t: t.get("highway") in ("services", "rest_area") or ROUTES and t.get("amenity") in ("fuel", "restaurant", "fast_food", "cafe") and bool(RELAIS.search(t.get("name", "")))
for i, (t, la, lo) in nodes.items():
    (out if is_service(t) else pois).append({"type": "node", "id": i, "tags": t, "lat": la, "lon": lo})
for i, (t, l) in ways.items():
    pts = [loc[n] for n in l if n in loc]
    if not pts:
        continue
    if t.get("highway") == "trunk":  # Australie : grande route nationale numérotée, traitée comme une autoroute
        if TRONC:
            if not t.get("ref"): continue
            t = dict(t, highway="motorway", _t="1")
        else:
            if not re.match(r"[AMB]\d", t.get("ref", "")): continue
            t = dict(t, highway="motorway")
    if t.get("highway") == "motorway":
        out.append({"type": "way", "id": i, "tags": {k: t[k] for k in ("highway", "ref", "oneway", "name", "name:en", "_t") if k in t}, "geometry": [{"lat": a, "lon": b} for a, b in pts]})
    else:
        (out if is_service(t) else pois).append(shape("way", i, t, pts))
for i, t, m in rels:
    pts = [loc[n] for w in m for n in extra.get(w, []) if n in loc]
    if pts:
        out.append(shape("relation", i, t, pts))
# seuls les commerces proches d'une aire sont gardés
cells = set()
for e in out:
    if is_service(e["tags"]):
        c = e.get("center") or e
        a, b = round(c["lat"], 2), round(c["lon"], 2)
        cells |= {(round(a + i / 100, 2), round(b + j / 100, 2)) for i in (-1, 0, 1) for j in (-2, -1, 0, 1, 2)}
for e in pois:
    c = e.get("center") or e
    if (round(c["lat"], 2), round(c["lon"], 2)) in cells:
        e["tags"] = {k: e["tags"][k] for k in ("amenity", "leisure", "brand", "name", "cuisine", "name:en", "brand:en") if k in e["tags"]}
        out.append(e)
json.dump({"elements": out}, open(dst, "w"), ensure_ascii=False)
print(dst, len(out), "éléments en", round(time.time() - t0), "s", flush=True)
