#!/usr/bin/env python3
"""Après extract_osm.py … tronc : garde seulement les grandes routes (« trunk ») dont le numéro compte comme autoroute.
  python3 scripts/pays/filtre_tronc.py brut/za-tout.json brut/za.json 'N\\d+'
Le numéro est comparé sans espaces ni tirets, en majuscules (« N 1 » -> N1). Sans motif : aucune grande route gardée."""
import json, re, sys

src, dst = sys.argv[1:3]
motif = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
d = json.load(open(src))
out, gardees = [], 0
for e in d["elements"]:
    t = e.get("tags", {})
    if t.pop("_t", None):
        refs = [re.sub(r"[\s-]+", "", r).upper() for r in re.split(r"[;,/]", t.get("ref", ""))]
        if not motif or not any(motif.fullmatch(r) for r in refs): continue
        gardees += 1
    out.append(e)
json.dump({"elements": out}, open(dst, "w"), ensure_ascii=False)
print(dst, gardees, "tronçons de grande route gardés,", len(out), "éléments")
