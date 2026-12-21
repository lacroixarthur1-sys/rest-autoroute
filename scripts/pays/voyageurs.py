"""Pages en français pour les Français qui partent à l'étranger : titres, conseils et liens depuis les autoroutes françaises."""
import json
from pathlib import Path

from langues import PAYS


# « l'AP-7 », « la M-30 », « le R0 »
def article(ref):
    return f"le {ref}" if ref == "R0" else f"l'{ref}" if ref[0] in "AEIOU" else f"la {ref}"


def fr(texte, ref):
    """Remplace « l'REF » par le bon article."""
    a = article(ref)
    return texte.replace(f"sur l'{ref}", f"sur {a}").replace(f"l'{ref}", a)


# Seulement des règles générales et stables ; pour le détail des péages, on renvoie à la signalisation.
CONSEILS = {
    "es": ["Vitesse maximale : 120 km/h, sauf panneau contraire.",
           "En général, les autoroutes « AP » sont ou étaient à péage et les « A » sont gratuites. Beaucoup de tronçons « AP », comme une grande partie de l'AP-7, sont devenus gratuits : suivez les panneaux « peaje ».",
           "Sur les autoroutes « A », les restaurants sont souvent à une sortie (« vía de servicio ») plutôt que sur une aire fermée.",
           "Sur les panneaux : Zaragoza (Saragosse), Lleida (Lérida), Donostia (Saint-Sébastien), Iruña (Pampelune)."],
    "it": ["Vitesse maximale : 130 km/h, 110 km/h sous la pluie, sauf panneau contraire.",
           "La plupart des autoroutes sont à péage : on prend un ticket à l'entrée et on paie à la sortie.",
           "Autour de Milan, les A36, A59 et A60 n'ont pas de barrière de péage, mais elles sont payantes : il faut régler en ligne.",
           "Sur les panneaux : Torino (Turin), Genova (Gênes), Firenze (Florence), Venezia (Venise), Ventimiglia (Vintimille)."],
    "pt": ["Vitesse maximale : 120 km/h, sauf panneau contraire.",
           "Certaines autoroutes n'ont que des péages électroniques, sans barrière : renseignez-vous avant de partir sur la façon de payer avec une plaque étrangère.",
           "Depuis le 1er janvier 2025, les péages ont été supprimés sur plusieurs axes, dont l'A22 en Algarve, l'A23 et l'A24.",
           "Sur les panneaux : Lisboa (Lisbonne), Espanha (Espagne)."],
    "de": ["Les autoroutes sont gratuites pour les voitures, sauf quelques tunnels.",
           "Sans panneau, la vitesse n'est pas limitée, mais 130 km/h est conseillé. Beaucoup de tronçons sont limités.",
           "Une « Raststätte » est au bord de l'autoroute. Un « Autohof » est à une sortie, accessible dans les deux sens.",
           "Sur les panneaux : Köln (Cologne), München (Munich), Aachen (Aix-la-Chapelle), Mainz (Mayence), Saarbrücken (Sarrebruck)."],
    "ch": ["Vitesse maximale : 120 km/h, sauf panneau contraire.",
           "La vignette est obligatoire sur les autoroutes, même pour un court passage. Elle s'achète en ligne ou à la frontière.",
           "Les feux doivent être allumés, même en plein jour.",
           "Sur les panneaux, le vert indique les autoroutes et le bleu les routes principales : l'inverse de la France."],
    "ma": ["Vitesse maximale : 120 km/h, sauf panneau contraire.",
           "Les autoroutes sont à péage : gardez des dirhams sur vous. Le pass Jawaz permet de passer sans s'arrêter.",
           "Les panneaux sont en arabe et en français.",
           "Ralentissez la nuit et près des villes : il peut y avoir des piétons au bord de la route."],
}

# autoroute française → suite de la route après la frontière : (pays, autoroute)
SUITES = {"A9": [("es", "ap-7")], "A63": [("es", "ap-8")], "A8": [("it", "a10")], "A43": [("it", "a32")], "A40": [("ch", "a1"), ("it", "a5")], "A41": [("ch", "a1")],
          "A4": [("de", "a6")], "A36": [("de", "a5"), ("ch", "a2")], "A35": [("de", "a5"), ("ch", "a2")], "A31": [("lu", "a3")], "A2": [("be", "e19")], "A22": [("be", "e17")],
          "A27": [("be", "e42")], "A16": [("be", "e40")], "A1": [("be", "e17")]}


def pays_en_francais():
    return ("es", "it", "pt", "de", "be", "lu", "ch", "ma")


def adresse(c):
    return f"/{c}/" if PAYS[c][0] == "fr" else f"/{c}/fr/"


def suites_html(ref):
    """Encadré des pages d'autoroutes françaises qui mènent à la frontière."""
    out = []
    for c, s in SUITES.get(ref, []):
        r = next(r for r in json.loads((Path(__file__).parent / "data" / f"{c}.json").read_text(encoding="utf-8")) if r["slug"] == s)
        out.append(f'<a href="{adresse(c)}{s}/" style="color:var(--gold);font-weight:600;">les aires avec restaurant sur {article(r["ref"])} {PAYS[c][3]["fr"]}</a>')
    return f'<p class="lead" style="margin-top:28px;">Vous passez la frontière ? Voir aussi {" et ".join(out)}.</p>' if out else ""


def liens_html():
    return " ".join(f'<a class="chip" href="{adresse(c)}">{PAYS[c][3]["fr"].split(" ", 1)[1]}</a>' for c in pays_en_francais())


def conseils_html(c):
    if c not in CONSEILS: return ""
    html = f'  <h2 class="w-h2">Conduire {PAYS[c][3]["fr"]} : bon à savoir</h2>\n  <ul class="w-tips">{"".join(f"<li>{x}</li>" for x in CONSEILS[c])}</ul>\n'
    return html.replace("« ", "«\u00a0").replace(" »", "\u00a0»").replace(" : ", "\u00a0: ").replace(" km/h", "\u00a0km/h")
