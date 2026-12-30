#!/usr/bin/env python3
"""Prix des carburants sur les aires françaises, depuis les données publiques du ministère de l'Économie
(https://www.prix-carburants.gouv.fr/rubrique/opendata/, licence ouverte Etalab).

  python3 scripts/carburants.py            télécharge le flux du jour
  python3 scripts/carburants.py FICHIER    lit un zip déjà téléchargé

Écrit carburants.json à la racine du site : {"maj": "AAAA-MM-JJ", "aires": {"a6/aire-de-macon-la-salle":
{"Gazole": [2.272, "2026-12-29"], …}}}. Les pages d'aires et d'autoroutes le lisent au chargement, et leur
copie écrite au moment de la génération sert à Google. Lancé chaque matin par .github/workflows/carburants.yml.

Une aire et la station d'en face ne sont qu'à 200 m : on choisit d'abord la station dont l'adresse reprend le
nom de l'aire, et chaque station ne sert qu'à une seule aire."""
import io, json, math, re, sys, unicodedata, urllib.request, zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "https://donnees.roulez-eco.fr/opendata/instantane"
CARBURANTS = ("Gazole", "E10", "SP95", "SP98", "E85", "GPLc")
MAX_KM, MAX_KM_NOM = 0.6, 1.5  # au-delà, la station n'est pas celle de l'aire (plus loin si son adresse donne le nom de l'aire)
JOURS_MAX = 15  # prix plus vieux : ignoré
VIDES = {"aire", "aires", "de", "du", "des", "la", "le", "les", "l", "d", "autoroute", "sens", "service", "station",
         "relais", "total", "esso", "bp", "shell", "avia", "agip", "eni", "et", "est", "ouest", "nord", "sud"}


def mots(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return {m for m in re.split(r"[^a-z0-9]+", s) if len(m) > 1 and m not in VIDES and not re.fullmatch(r"a\d+", m)}


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


def stations(xml):
    out = []
    for m in re.finditer(r'<pdv id="(\d+)" latitude="([\d.-]+)" longitude="([\d.-]+)"[^>]*pop="A">(.*?)</pdv>', xml, re.S):
        prix = {n: [float(v), maj[:10]] for n, maj, v in re.findall(r'<prix nom="(\w+)" id="\d+" maj="([^"]+)" valeur="([\d.]+)"', m[4])
                if n in CARBURANTS and (date.today() - date.fromisoformat(maj[:10])).days <= JOURS_MAX}
        adr = re.search(r"<adresse>(.*?)</adresse>", m[4], re.S)
        if prix: out.append({"id": m[1], "lat": float(m[2]) / 1e5, "lng": float(m[3]) / 1e5, "prix": prix, "mots": mots(adr and adr[1])})
    return out


def associer(routes, st):
    """[(nom en commun, distance), aire, station] du plus sûr au moins sûr ; chaque aire et chaque station une seule fois."""
    paires = []
    for r in routes:
        for a in r["aires"]:
            nom, carbu = mots(a["name"]), "fuel" in a.get("services", [])
            for s in st:
                d, commun = km(a["lat"], a["lng"], s["lat"], s["lng"]), len(nom & s["mots"])
                # sans le nom de l'aire dans l'adresse, il faut au moins qu'OpenStreetMap y indique du carburant
                if (commun and d <= MAX_KM_NOM) or (carbu and d <= MAX_KM): paires.append((-commun, d, f"{r['id'].lower()}/{a['_slug']}", s["id"], s))
    pris_a, pris_s, out = set(), set(), {}
    for _, _, cle, sid, s in sorted(paires, key=lambda p: p[:2]):
        if cle in pris_a or sid in pris_s: continue
        pris_a.add(cle); pris_s.add(sid); out[cle] = {k: s["prix"][k] for k in CARBURANTS if k in s["prix"]}
    return out


def main(fichier=None):
    sys.path.insert(0, str(ROOT / "scripts"))
    from generate_seo_pages import assign_slugs, load_routes  # noqa: E402
    routes = load_routes()
    for r in routes: assign_slugs(r)
    brut = Path(fichier).read_bytes() if fichier else urllib.request.urlopen(URL, timeout=60).read()
    z = zipfile.ZipFile(io.BytesIO(brut))
    st = stations(z.read(z.namelist()[0]).decode("latin-1"))
    aires = associer(routes, st)
    n = sum(len(r["aires"]) for r in routes)
    assert len(aires) > n * .7, f"seulement {len(aires)} aires sur {n} : flux incomplet, rien n'est écrit"
    (ROOT / "carburants.json").write_text(json.dumps({"maj": date.today().isoformat(), "aires": aires}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(st), "stations d'autoroute ;", len(aires), "aires sur", n, "avec leurs prix")


if __name__ == "__main__":
    main(*sys.argv[1:])
