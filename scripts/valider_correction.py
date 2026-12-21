#!/usr/bin/env python3
"""Attribue les points d'une ou plusieurs corrections du jeu : python3 scripts/valider_correction.py CODE [CODE...]
Seule l'empreinte du code est publiée, pour que personne ne puisse réutiliser celui d'un autre."""
import hashlib
import json
import re
import sys
from pathlib import Path

path = Path(__file__).resolve().parent.parent / "jeu" / "corrections.json"
data = json.loads(path.read_text(encoding="utf-8"))
for code in sys.argv[1:]:
    code = code.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{8}", code):
        sys.exit(f"Code invalide : {code}")
    h = hashlib.sha256(code.encode()).hexdigest()
    if h not in data["validees"]:
        data["validees"].append(h)
path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
print(f"{len(data['validees'])} correction(s) validée(s) au total. Pousser jeu/corrections.json pour publier.")
