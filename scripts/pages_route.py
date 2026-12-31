"""Deux pages pour préparer la route, générées par generate_seo_pages.py :

- /calendrier-bison-fute-2027/ : les jours chargés de l'année, d'après le calendrier officiel de Bison Futé
  (scripts/bison_fute_2027.json, relevé case par case dans le PDF de décembre 2026). Écrit aussi jours.json,
  que l'accueil lit pour annoncer le prochain jour chargé.
- /prix-peage-autoroute/ : le prix du péage des grands trajets (scripts/peages.json, écrit par peages.py).
"""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_b = ROOT / "scripts" / "bison_fute_2027.json"
BISON = json.loads(_b.read_text(encoding="utf-8")) if _b.exists() else None
_p = ROOT / "scripts" / "peages.json"
PEAGES = json.loads(_p.read_text(encoding="utf-8")) if _p.exists() else None

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
NIVEAUX = ["habituel", "difficile", "très difficile", "extrêmement difficile"]
COULEURS = ["vert", "orange", "rouge", "noir"]

CSS = """
.static-text h3 { font-size: 15px; margin: 18px 0 4px; }
.bf-leg { display: flex; flex-wrap: wrap; gap: 6px 14px; margin: 0 0 14px; font-size: 13.5px; }
.bf { display: inline-block; min-width: 14px; height: 14px; margin-right: 5px; border-radius: 4px; vertical-align: -2px; }
.bf-1 { background: #f7994a; } .bf-2 { background: #ef3f31; } .bf-3 { background: #231f20; } .bf-0 { background: #55bb8a; }
.bf-tab { width: 100%; border-collapse: collapse; margin: 6px 0 14px; font-size: 13.5px; }
.bf-tab th { text-align: left; font-weight: 600; color: var(--text-dim); padding: 4px 6px 4px 0; border-bottom: 1px solid var(--line); }
.bf-tab td { padding: 7px 6px 7px 0; border-bottom: 1px solid var(--line); vertical-align: top; line-height: 1.4; }
.bf-tab td:first-child { white-space: nowrap; font-weight: 600; }
.bf-z { display: block; color: var(--text-dim); font-size: 12.5px; }
.pg-tab td:last-child, .pg-tab th:last-child { text-align: right; white-space: nowrap; }
.pg-tab td:last-child { font-weight: 700; } .pg-tab td:first-child { white-space: normal; }
.pg-det { color: var(--text-dim); font-size: 12.5px; display: block; font-weight: 400; }
.encart { margin: 14px 0; padding: 12px 14px; border-radius: 12px; background: var(--gold-soft, #eef4f6); font-size: 14px; }
"""


def nom_jour(iso):
    d = date.fromisoformat(iso)
    return f"{JOURS[d.weekday()]} {d.day}{'er' if d.day == 1 else ''} {MOIS[d.month - 1]}"


def _sens(x):
    """« orange (rouge en Auvergne-Rhône-Alpes) » pour un sens d'un jour."""
    if not x:
        return '<span class="bf bf-0"></span>habituel'
    z = ", ".join(BISON["zones"][str(n)] for n in x["zones"])
    nat = x["france"]
    txt = f'<span class="bf bf-{nat}"></span>{NIVEAUX[nat]}'
    if z and x["niveau_zones"] != nat:
        txt += f'<span class="bf-z"><span class="bf bf-{x["niveau_zones"]}"></span>{NIVEAUX[x["niveau_zones"]]} : {z}</span>'
    elif z:
        txt += f'<span class="bf-z">surtout : {z}</span>'
    return txt


def _pire(j):
    return max([j.get(s, {}).get(k, 0) for s in ("depart", "retour") for k in ("france", "niveau_zones")])


def jours_json():
    """Pour l'accueil : les jours chargés, au plus court."""
    out = {}
    for iso, j in BISON["jours"].items():
        out[iso] = [[j[s]["france"], j[s]["niveau_zones"], j[s]["zones"]] if s in j else None for s in ("depart", "retour")]
    return json.dumps({"zones": BISON["zones"], "jours": out}, ensure_ascii=False, separators=(",", ":"))


def page_bison(routes):
    J = BISON["jours"]
    ids = {r["id"] for r in routes}
    lien_a = lambda a: f'<a href="../aires/{a.lower()}/">{a}</a>' if a in ids else a
    noirs = [d for d, j in J.items() if _pire(j) == 3]
    rouges = [d for d, j in J.items() if any(j.get(s, {}).get("france") == 2 for s in ("depart", "retour"))]
    par_mois = ""
    for m in range(1, 13):
        jours = [(d, j) for d, j in J.items() if int(d[5:7]) == m]
        if not jours:
            continue
        lignes = "".join(f'<tr><td>{nom_jour(d)[:-len(MOIS[m - 1]) - 1]}</td><td>{_sens(j.get("depart"))}</td><td>{_sens(j.get("retour"))}</td></tr>'
                         for d, j in jours)
        par_mois += (f'<h3 id="{MOIS[m - 1].replace("é", "e").replace("û", "u")}">{MOIS[m - 1].capitalize()} 2027</h3>'
                     f'<table class="bf-tab"><tr><th>Jour</th><th>Départs</th><th>Retours</th></tr>{lignes}</table>')
    liste = lambda ds: ", ".join(nom_jour(d) for d in ds)
    title = "Calendrier Bison Futé 2027 : jours rouges et noirs, quand partir"
    description = (f"Les {len(J)} jours chargés de 2027 selon Bison Futé, départs et retours : {len(rouges)} jours rouges, "
                   "les jours noirs de l'été, les vacances d'hiver, de printemps et les ponts de mai. Et les aires où s'arrêter.")
    body = f"""
<p>Chaque année, Bison Futé (le service d'information routière du ministère des Transports) publie ses prévisions de trafic
pour toute l'année. Voici les <strong>{len(J)} jours de 2027</strong> où la circulation sera chargée, dans le sens des départs
et dans celui des retours. Les autres jours, la circulation est annoncée habituelle (verte) partout en France.</p>
<div class="bf-leg"><span><span class="bf bf-0"></span>habituel</span><span><span class="bf bf-1"></span>difficile (orange)</span>
<span><span class="bf bf-2"></span>très difficile (rouge)</span><span><span class="bf bf-3"></span>extrêmement difficile (noir)</span></div>
<div class="encart" id="prochain">Les jours les plus chargés : <strong>{liste(noirs)}</strong> (noir), et en rouge au niveau national :
{liste(rouges)}.</div>
<h2>Les jours à éviter en 2027</h2>
<ul>
<li><strong>Jours noirs</strong>, dans le sens des départs : le samedi 10 juillet (noir en Auvergne-Rhône-Alpes, rouge
ailleurs) et le samedi 31 juillet (noir dans toute la France).</li>
<li><strong>Jours rouges</strong> partout en France : {liste(rouges)}.</li>
<li><strong>Ponts de mai</strong> : pour l'Ascension, départs très chargés le mercredi 5 mai et retours le dimanche 9 mai ;
pour la Pentecôte, départs le vendredi 14 mai et retours le lundi 17 mai (rouge en Île-de-France et dans le Grand-Ouest).</li>
</ul>
<h2>Tous les jours chargés, mois par mois</h2>
<p>« Départs » : de Paris vers les régions, et des villes vers la mer ou la montagne. « Retours » : dans l'autre sens.
Quand une région est plus chargée que le reste du pays, elle est indiquée en dessous.</p>
{par_mois}
<h2>Les vacances scolaires 2027</h2>
<table class="bf-tab"><tr><th>Vacances</th><th>Zone A</th><th>Zone B</th><th>Zone C</th></tr>
<tr><td>Hiver</td><td>13 fév. – 1er mars</td><td>20 fév. – 8 mars</td><td>6 – 22 fév.</td></tr>
<tr><td>Printemps</td><td>10 – 26 avril</td><td>17 avril – 3 mai</td><td>3 – 19 avril</td></tr>
<tr><td>Ascension</td><td colspan="3">6 – 10 mai</td></tr>
<tr><td>Été</td><td colspan="3">3 juillet – 2 septembre</td></tr>
<tr><td>Toussaint</td><td colspan="3">23 octobre – 8 novembre</td></tr>
<tr><td>Noël</td><td colspan="3">18 décembre 2027 – 3 janvier 2028</td></tr></table>
<p>Zone A : Besançon, Bordeaux, Clermont-Ferrand, Dijon, Grenoble, Limoges, Lyon, Poitiers. Zone B : Aix-Marseille, Amiens,
Caen, Lille, Nancy-Metz, Nantes, Nice, Orléans-Tours, Reims, Rennes, Rouen, Strasbourg. Zone C : Créteil, Montpellier, Paris,
Toulouse, Versailles.</p>
<h2>Conseils pour un jour chargé</h2>
<ul>
<li>Si vous pouvez, partez un autre jour : la veille ou le lendemain d'un jour rouge est souvent bien plus calme.</li>
<li>Un jour chargé, partez très tôt le matin ou en fin de soirée, et évitez le milieu de journée.</li>
<li>Faites une pause toutes les deux heures. Les aires sont bondées les jours rouges : prévoyez la vôtre à l'avance
avec la <a href="../aire-de-repos-sur-mon-trajet/">liste des aires sur votre trajet</a>.</li>
<li>Les axes les plus chargés l'été : {lien_a("A7")} (vallée du Rhône), {lien_a("A9")} (Languedoc), {lien_a("A10")}
(Paris – Bordeaux), {lien_a("A6")} (Paris – Lyon), {lien_a("A8")} (Côte d'Azur), {lien_a("A61")} et {lien_a("A63")}.</li>
<li>Prévoyez aussi votre budget : <a href="../prix-peage-autoroute/">prix du péage des grands trajets</a> et
<a href="../prix-carburant-autoroute/">prix des carburants sur autoroute</a>.</li>
</ul>
<p>Source : <a href="{BISON["url"]}" rel="noopener">calendrier officiel Bison Futé 2027</a> (publié en décembre 2026).
Bison Futé affine ses prévisions quelques jours avant chaque période chargée (heures à éviter, axes concernés) : vérifiez
sur <a href="https://www.bison-fute.gouv.fr/" rel="noopener">bison-fute.gouv.fr</a> avant de partir.</p>
<script>
(function () {{
  // Les prochains jours chargés, à partir d'aujourd'hui.
  var J = {json.dumps({d: [_pire(j), max(j.get(x, {}).get("france", 0) for x in ("depart", "retour"))] for d, j in J.items()})}, N = {json.dumps({d: nom_jour(d) for d in J})};
  var auj = new Date(), iso = auj.getFullYear() + "-" + ("0" + (auj.getMonth() + 1)).slice(-2) + "-" + ("0" + auj.getDate()).slice(-2);
  var a = Object.keys(J).filter(function (d) {{ return d >= iso; }}).slice(0, 4);
  if (!a.length) return;
  var c = ["", "orange", "rouge", "noir"];
  document.getElementById("prochain").innerHTML = "Les prochains jours chargés : " + a.map(function (d) {{
    return '<strong><span class="bf bf-' + J[d][0] + '"></span>' + N[d] + "</strong> (" + c[J[d][0]] + (J[d][1] < J[d][0] ? " dans certaines régions" : "") + ")";
  }}).join(", ") + ".";
}})();
</script>"""
    return title, description, body


def euro(v):
    return f"{v:.2f}".replace(".", ",") + " €"


def page_peages(routes):
    P = PEAGES
    lignes = ""
    for t in P["trajets"]:
        det = " + ".join(f'{x["de"]} → {x["a"]} ({x["autoroutes"]}, {euro(x["prix"])})' for x in t["tickets"]) if len(t["tickets"]) > 1 else \
            f'{t["tickets"][0]["autoroutes"]} : {t["tickets"][0]["de"]} → {t["tickets"][0]["a"]}'
        lignes += f'<tr><td>{t["de"]} → {t["a"]}<span class="pg-det">{det}</span></td><td>{euro(t["total"])}</td></tr>'
    pl = {(t["de"], t["a"]): t["total"] for t in P["trajets"]}
    maj = date.fromisoformat(P["maj"])
    title = "Prix du péage autoroute 2026 : Paris-Lyon, Paris-Marseille, Paris-Bordeaux…"
    description = (f"Prix du péage en voiture sur {len(P['trajets'])} grands trajets : Paris-Lyon {euro(pl[('Paris', 'Lyon')])}, "
                   f"Paris-Marseille {euro(pl[('Paris', 'Marseille')])}, Paris-Bordeaux {euro(pl[('Paris', 'Bordeaux')])}. "
                   "D'après les grilles officielles des sociétés d'autoroute.")
    body = f"""
<p>Combien coûte le péage de votre trajet ? Voici le prix pour une <strong>voiture (classe 1)</strong> sur
{len(P['trajets'])} grands trajets, calculé à partir des grilles officielles des sociétés d'autoroute (VINCI Autoroutes : ASF,
Escota, Cofiroute ; APRR et AREA). Le prix est le même dans les deux sens.</p>
<div class="encart">Les prix des péages changent chaque année le <strong>1er février</strong>. Ces prix sont ceux en vigueur
au {maj.day}{'er' if maj.day == 1 else ''} {MOIS[maj.month - 1]} {maj.year} ; nous les mettrons à jour après la hausse de février 2027.</div>
<h2>Prix du péage par trajet</h2>
<table class="bf-tab pg-tab"><tr><th>Trajet</th><th>Voiture</th></tr>{lignes}</table>
<p>Quand un trajet passe par plusieurs péages, le détail des tickets est indiqué sous le trajet. Les portions gratuites
(traversée de Lyon, de Tours, d'Angers…) ne sont pas comptées.</p>
<h2>Bon à savoir</h2>
<ul>
<li><strong>Classe 1</strong> : voiture, ou voiture avec remorque de moins de 2 m de haut. Un camping-car ou un van de plus de
2 m paie la classe 2, environ 50 % plus cher.</li>
<li>Le prix dépend de la sortie exacte : sortir une sortie plus tôt ou plus tard change quelques euros.</li>
<li>Avec un badge télépéage, le prix est le même ; seuls certains abonnements donnent une réduction (trajets réguliers).</li>
<li>Pas encore de prix pour les autoroutes de la Sanef et de la SAPN (A1, A4, A13, A16, A26, A29) : Paris – Lille,
Paris – Strasbourg ou Paris – Caen ne sont pas encore dans ce tableau.</li>
<li>Pour la route : <a href="../aire-de-repos-sur-mon-trajet/">les aires de repos sur votre trajet</a>,
<a href="../prix-carburant-autoroute/">le prix des carburants sur autoroute</a> et
<a href="../calendrier-bison-fute-2027/">les jours chargés selon Bison Futé</a>.</li>
</ul>
<p>Sources : grilles tarifaires publiées par <a href="https://www.vinci-autoroutes.com/" rel="noopener">VINCI Autoroutes</a>
(ASF, Escota, Cofiroute) et jeu de données « Tarifs autoroutes APRR » sur
<a href="https://www.data.gouv.fr/datasets/tarifs-autoroutes-aprr" rel="noopener">data.gouv.fr</a> (APRR et AREA, grilles de
{P["grilles"]["APRR"].replace("-02", "")}). Le prix affiché à la barrière de péage fait foi.</p>"""
    return title, description, body


def peages_json():
    """Pour la recherche de trajet de l'accueil : villes et total de chaque trajet."""
    return json.dumps({"villes": PEAGES["villes"], "trajets": [[t["de"], t["a"], t["total"]] for t in PEAGES["trajets"]]},
                      ensure_ascii=False, separators=(",", ":"))
