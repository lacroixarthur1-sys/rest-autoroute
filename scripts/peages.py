#!/usr/bin/env python3
"""Prix du péage (voiture, classe 1) des grands trajets, calculés à partir des grilles officielles :

  - VINCI Autoroutes : ASF, Escota, Cofiroute (fichiers texte publiés par VINCI Autoroutes) ;
  - APRR et AREA : jeu « Tarifs autoroutes APRR » de data.gouv.fr (licence ouverte 2.0), tiré des PDF d'APRR.

Chaque trajet est une suite de tickets (entrée → sortie d'une société). Les noms de gares doivent exister tels
quels dans les grilles : si une grille change de nom ou de format, le script s'arrête au lieu d'écrire un faux prix.
Sanef et SAPN (A1, A4, A13, A16, A26, A29) ne publient leurs grilles qu'en PDF et refusent les robots : leurs
trajets ne sont pas calculés.

À relancer après la hausse annuelle du 1er février : python3 scripts/peages.py
Écrit scripts/peages.json, que lit generate_seo_pages.py (page /prix-peage-autoroute/ et recherche de trajet).
"""
import csv, io, json, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VINCI = "https://public-content.vinci-autoroutes.com/PDF"
SOURCES = {
    "ASF": f"{VINCI}/Tarifs-peage-asf/Tarifs_ASF.txt",
    "Escota": f"{VINCI}/Tarifs-peage-Escota/Tarifs_ESCOTA.txt",
    "Cofiroute": f"{VINCI}/Tarifs-peage-Cofiroute/Tarifs_Cofiroute_Arcour.txt",
}
DATAGOUV = "https://www.data.gouv.fr/api/1/datasets/tarifs-autoroutes-aprr/"

# Villes : position du centre, pour reconnaître le trajet dans la recherche du site.
VILLES = {
    "Paris": (48.8566, 2.3522), "Lyon": (45.7640, 4.8357), "Marseille": (43.2965, 5.3698), "Nice": (43.7102, 7.2620),
    "Montpellier": (43.6108, 3.8767), "Perpignan": (42.6887, 2.8948), "Bordeaux": (44.8378, -0.5792),
    "Nantes": (47.2184, -1.5536), "Rennes": (48.1173, -1.6778), "Tours": (47.3941, 0.6848), "Orléans": (47.9029, 1.9093),
    "Le Mans": (48.0061, 0.1996), "Angers": (47.4784, -0.5632), "Poitiers": (46.5802, 0.3404), "Bourges": (47.0810, 2.3988),
    "Dijon": (47.3220, 5.0415), "Toulouse": (43.6047, 1.4442), "Grenoble": (45.1885, 5.7245), "Chambéry": (45.5646, 5.9178),
}

# Tickets successifs : (société, autoroutes, gare d'entrée, gare de sortie), noms exacts des grilles.
A6 = ("APRR", "A6", "FLEURY-EN-BIERE", "VILLEFRANCHE-LIMAS")
A7_MRS = ("ASF", "A7", "VIENNE", "LANCON")
A8 = [("Escota", "A8", "ORIGINE A8", "MANDELIEU"), ("Escota", "A8", "MANDELIEU", "ST LAURENT")]
A7_MTP = ("ASF", "A7, A9", "VIENNE", "BAILLARGUES")
A7_PERP = ("ASF", "A7, A9", "VIENNE", "PERPIGNAN-NORD")
A10_TOURS = ("Cofiroute", "A10", "PARIS (LA FOLIE BESSIN)", "TOURS CENTRE (MONNAIE)")
TRAJETS = [
    ("Paris", "Lyon", [A6]),
    ("Paris", "Marseille", [A6, A7_MRS]),
    ("Paris", "Nice", [A6, A7_MRS, *A8]),
    ("Paris", "Montpellier", [A6, A7_MTP]),
    ("Paris", "Perpignan", [A6, A7_PERP]),
    ("Paris", "Bordeaux", [A10_TOURS, ("Cofiroute", "A10", "TOURS CENTRE (SORIGNY)", "VIRSAC")]),
    ("Paris", "Nantes", [("Cofiroute", "A10, A11", "PARIS (LA FOLIE BESSIN)", "ANGERS (CORZE)"), ("Cofiroute", "A11", "ANGERS", "NANTES")]),
    ("Paris", "Rennes", [("Cofiroute", "A10, A11, A81", "PARIS (LA FOLIE BESSIN)", "VITRE (LA GRAVELLE)")]),
    ("Paris", "Tours", [A10_TOURS]),
    ("Paris", "Orléans", [("Cofiroute", "A10", "PARIS (LA FOLIE BESSIN)", "ORLEANS NORD")]),
    ("Paris", "Le Mans", [("Cofiroute", "A10, A11", "PARIS (LA FOLIE BESSIN)", "LE MANS ZI NORD")]),
    ("Paris", "Angers", [("Cofiroute", "A10, A11", "PARIS (LA FOLIE BESSIN)", "ANGERS (CORZE)")]),
    ("Paris", "Poitiers", [A10_TOURS, ("Cofiroute", "A10", "TOURS CENTRE (SORIGNY)", "POITIERS SUD")]),
    ("Paris", "Bourges", [("Cofiroute", "A10, A71", "PARIS (LA FOLIE BESSIN)", "BOURGES")]),
    ("Paris", "Dijon", [("APRR", "A6", "FLEURY-EN-BIERE", "POUILLY-EN-AUXOIS")]),
    ("Lyon", "Marseille", [A7_MRS]),
    ("Lyon", "Montpellier", [A7_MTP]),
    ("Lyon", "Nice", [A7_MRS, *A8]),
    ("Lyon", "Toulouse", [("ASF", "A7, A9, A61", "VIENNE", "TOULOUSE-SUD/EST")]),
    ("Lyon", "Perpignan", [A7_PERP]),
    ("Lyon", "Grenoble", [("AREA", "A43, A48", "ST QUENTIN FAL. BARRIERE", "VOREPPE BARRIERE")]),
    ("Lyon", "Chambéry", [("AREA", "A43", "ST QUENTIN FAL. BARRIERE", "CHAMBERY NORD")]),
    ("Marseille", "Nice", A8),
    ("Marseille", "Montpellier", [("ASF", "A54, A9", "ARLES", "BAILLARGUES")]),
    ("Marseille", "Toulouse", [("ASF", "A54, A9, A61", "ARLES", "TOULOUSE-SUD/EST")]),
    ("Montpellier", "Toulouse", [("ASF", "A9, A61", "MONTPELLIER ST-JEAN", "TOULOUSE-SUD/OUEST")]),
    ("Montpellier", "Perpignan", [("ASF", "A9", "MONTPELLIER ST-JEAN", "PERPIGNAN-NORD")]),
    ("Toulouse", "Bordeaux", [("ASF", "A62", "TOULOUSE-NORD/EST", "SAINT-SELVE")]),
    ("Toulouse", "Perpignan", [("ASF", "A61, A9", "TOULOUSE-SUD/EST", "PERPIGNAN-NORD")]),
    ("Bordeaux", "Montpellier", [("ASF", "A62", "TOULOUSE-NORD/EST", "SAINT-SELVE"), ("ASF", "A61, A9", "TOULOUSE-SUD/EST", "MONTPELLIER ST-JEAN")]),
    ("Bordeaux", "Nantes", [("ASF", "A10, A83", "VIRSAC", "BIGNON")]),
    ("Nantes", "Angers", [("Cofiroute", "A11", "ANGERS", "NANTES")]),
]


def lire(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (restautoroute.fr)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def nombre(s):
    try:
        return float(str(s).replace(",", "."))
    except ValueError:
        return None


def grilles():
    g = {}
    for soc, url in SOURCES.items():
        brut = lire(url)
        texte = brut.decode("utf-8-sig") if brut[:3] == b"\xef\xbb\xbf" else brut.decode("latin-1")
        for r in csv.DictReader(io.StringIO(texte), delimiter=";"):
            v = nombre(r["classe1"])
            if v is not None:
                g.setdefault(soc, {})[(r["nom_entree"].strip().upper(), r["nom_sortie"].strip().upper())] = v
    res = json.loads(lire(DATAGOUV))["resources"]
    for soc in ("APRR", "AREA"):
        derniere = max((r for r in res if r["title"].startswith(f"{soc} - tarifs au ")), key=lambda r: r["title"])
        g[soc + "_date"] = derniere["title"].rsplit(" ", 1)[1]
        for r in csv.DictReader(io.StringIO(lire(derniere["url"]).decode("utf-8-sig"))):
            v = nombre(r["tarif_classe_1"])
            if v is None:
                continue
            if soc == "APRR":  # le nom de la gare d'entrée y est coupé au premier espace : on compare entrée + sortie
                g.setdefault(soc, {})[(r["gare_entree"] + " " + r["gare_sortie"]).upper()] = v
            else:
                g.setdefault(soc, {})[(r["libelle_gare_entree"].strip().upper(), r["libelle_gare_sortie"].strip().upper())] = v
    return g


def prix(g, soc, e, s):
    t = g[soc]
    if soc == "APRR":
        cles = [f"{e} {s}", f"{s} {e}"]
    else:
        cles = [(e, s), (s, e)]
    for c in cles:
        if c in t:
            return t[c]
    sys.exit(f"Gare introuvable dans la grille {soc} : {e} → {s}. Grille modifiée ? Rien n'est écrit.")


def nom_gare(n):
    noms = {"ORIGINE A8": "Aix-en-Provence (début de l'A8)", "ST LAURENT": "Saint-Laurent-du-Var",
            "ST QUENTIN FAL. BARRIERE": "Saint-Quentin-Fallavier (barrière)", "VOREPPE BARRIERE": "Voreppe (barrière)",
            "LANCON": "Lançon-Provence", "VITRE (LA GRAVELLE)": "Vitré (La Gravelle)", "BIGNON": "Le Bignon",
            "FLEURY-EN-BIERE": "Fleury-en-Bière", "PARIS (LA FOLIE BESSIN)": "Saint-Arnoult (La Folie-Bessin)",
            "ANGERS (CORZE)": "Angers (Corzé)", "ORLEANS NORD": "Orléans Nord", "ARLES": "Arles", "CHAMBERY NORD": "Chambéry Nord",
            "TOULOUSE-NORD/EST": "Toulouse Nord-Est", "TOULOUSE-SUD/EST": "Toulouse Sud-Est", "TOULOUSE-SUD/OUEST": "Toulouse Sud-Ouest",
            "POUILLY-EN-AUXOIS": "Pouilly-en-Auxois", "MONTPELLIER ST-JEAN": "Montpellier Saint-Jean de Védas"}
    if n in noms:
        return noms[n]
    return n.title().replace("St-", "Saint-").replace("Zi ", "ZI ").replace("-Nord", " Nord").replace("-Sud", " Sud")


def main():
    g = grilles()
    out = []
    for a, b, tickets in TRAJETS:
        seg = [{"societe": soc, "autoroutes": aut, "de": nom_gare(e), "a": nom_gare(s), "prix": prix(g, soc, e, s)} for soc, aut, e, s in tickets]
        out.append({"de": a, "a": b, "total": round(sum(x["prix"] for x in seg), 2), "tickets": seg})
    data = {"maj": date.today().isoformat(), "grilles": {"APRR": g["APRR_date"], "AREA": g["AREA_date"]},
            "villes": VILLES, "trajets": out}
    (ROOT / "scripts" / "peages.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for t in out:
        print(f"{t['de']} → {t['a']} : {t['total']:.2f} €")


if __name__ == "__main__":
    main()
