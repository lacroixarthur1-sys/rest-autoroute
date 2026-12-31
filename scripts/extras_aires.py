"""Ajouts aux pages françaises (generate_seo_pages.py) : prix des carburants, boutons « Y aller », carte et repères
des pages d'autoroute.

- Carburants : carburants.json (écrit chaque matin par carburants.py). La page en garde une copie pour Google, et la
  met à jour au chargement avec le fichier du jour (CARBU_JS).
- Carte : le vrai tracé de l'autoroute, pris dans les tuiles du jeu (jeu/routes/), avec un point par aire."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_f = ROOT / "carburants.json"
CARBU = json.loads(_f.read_text(encoding="utf-8")) if _f.exists() else {"maj": "", "aires": {}}
NOMS = {"Gazole": "Gazole", "E10": "SP95-E10", "SP95": "SP95", "SP98": "SP98", "E85": "E85", "GPLc": "GPL"}


def cle(route, aire):
    return f"{route['id'].lower()}/{aire['_slug']}"


def euro(v):
    return f"{v:.3f}".replace(".", ",") + " €"


def jour(iso):
    a, m, j = iso.split("-")
    return f"{j}/{m}/{a}"


# ---------------------------------------------------------------- Y aller
def nav_links(aire, cls="cta-link"):
    ll = f"{aire['lat']:.6f},{aire['lng']:.6f}"
    return (f'<div class="nav-row"><span class="nav-label">Y aller :</span>'
            f'<a class="{cls}" href="https://waze.com/ul?ll={ll}&amp;navigate=yes" target="_blank" rel="noopener">Waze ↗</a>'
            f'<a class="{cls}" href="https://www.google.com/maps/dir/?api=1&amp;destination={ll}" target="_blank" rel="noopener">Google Maps ↗</a></div>')


def nav_mini(aire):
    ll = f"{aire['lat']:.6f},{aire['lng']:.6f}"
    return (f'Y aller : <a class="maps-link" href="https://waze.com/ul?ll={ll}&amp;navigate=yes" target="_blank" rel="noopener">Waze ↗</a> '
            f'<a class="maps-link" href="https://www.google.com/maps/dir/?api=1&amp;destination={ll}" target="_blank" rel="noopener">Maps ↗</a>')


# ---------------------------------------------------------------- carburants
def fuel_mini(route, aire):
    """Ligne discrète sous les services d'une carte d'aire : gazole et SP95-E10 du jour."""
    k = cle(route, aire)
    p = CARBU["aires"].get(k) or {}
    t = " · ".join(f"{NOMS[n]} {euro(p[n][0])}" for n in ("Gazole", "E10") if n in p)
    return f'<p class="fuel-mini" data-carbu-mini="{k}"{"" if t else " hidden"}>⛽ {t}</p>'


def fuel_box(route, aire):
    """Encadré de la page d'une aire ; vide (et caché) si la station n'est pas connue."""
    k = cle(route, aire)
    p = CARBU["aires"].get(k)
    rows = "".join(f'<div class="ev-spec"><span class="ev-spec-k">{NOMS[n]}</span><span class="ev-spec-v">{euro(v[0])}</span></div>' for n, v in (p or {}).items())
    maj = max((v[1] for v in (p or {}).values()), default="")
    return (f'<div class="ev-box carbu" data-carbu="{k}"{"" if p else " hidden"}><p class="ev-title">⛽ Prix des carburants</p>'
            f'<div class="ev-specs">{rows}</div>'
            f'<p class="ev-source">Prix au litre{", relevés le " + jour(maj) if maj else ""}. Source : prix-carburants.gouv.fr '
            "(données publiques), mis à jour chaque jour. Vérifiez à la pompe.</p></div>")


def fuel_route(route, sens_label):
    """Pages d'autoroute : l'aire la moins chère dans chaque sens, pour le gazole et le SP95-E10."""
    sens = []
    for s in ("forward", "reverse"):
        aires = [[cle(route, a), a["name"], a["_slug"]] for a in route["aires"] if (a.get("direction") == "forward") == (s == "forward")]
        if aires: sens.append([sens_label(s), aires])
    return (f'<div class="ev-box carbu-route" data-carbu-route=\'{json.dumps(sens, ensure_ascii=False).replace(chr(39), "&#39;")}\'>'
            f'<p class="ev-title">⛽ Carburant le moins cher sur l\'{route["id"]}</p><div class="carbu-liste">{_fuel_route_rows(sens)}</div>'
            '<p class="ev-source">Prix au litre relevés sur les aires. Source : prix-carburants.gouv.fr (données publiques), mis à jour chaque jour. '
            f'<a href="../../prix-carburant-autoroute/#{route["id"].lower()}">Comparer avec les autres autoroutes</a></p></div>')


def _fuel_route_rows(sens):
    out = ""
    for titre, aires in sens:
        lignes = ""
        for n in ("Gazole", "E10"):
            best = min(((CARBU["aires"][k][n][0], nom, slug) for k, nom, slug in aires if n in CARBU["aires"].get(k, {})), default=None)
            if best: lignes += f'<div class="ev-spec"><span class="ev-spec-k">{NOMS[n]}</span><span class="ev-spec-v">{euro(best[0])} · <a href="{best[2]}/">{best[1]}</a></span></div>'
        if lignes: out += f'<p class="carbu-sens">{titre}</p><div class="ev-specs">{lignes}</div>'
    return out


# Même rendu que ci-dessus, avec le fichier du jour.
CARBU_JS = """
(function () {
  var boites = document.querySelectorAll("[data-carbu],[data-carbu-route],[data-carbu-mini]");
  if (!boites.length || !window.fetch) return;
  var NOMS = {Gazole: "Gazole", E10: "SP95-E10", SP95: "SP95", SP98: "SP98", E85: "E85", GPLc: "GPL"};
  function euro(v) { return v.toFixed(3).replace(".", ",") + " \\u20ac"; }
  function jour(s) { var p = s.split("-"); return p[2] + "/" + p[1] + "/" + p[0]; }
  function ligne(k, v) {
    var d = document.createElement("div"), a = document.createElement("span"), b = document.createElement("span");
    d.className = "ev-spec"; a.className = "ev-spec-k"; b.className = "ev-spec-v"; a.textContent = k;
    if (typeof v === "string") b.textContent = v; else v.forEach(function (x) { b.appendChild(x); });
    d.appendChild(a); d.appendChild(b); return d;
  }
  fetch("/carburants.json", {cache: "no-cache"}).then(function (r) { return r.json(); }).then(function (c) {
    boites.forEach(function (box) {
      if (box.dataset.carbuMini) {
        var q = c.aires[box.dataset.carbuMini] || {}, t = [];
        ["Gazole", "E10"].forEach(function (n) { if (q[n]) t.push(NOMS[n] + " " + euro(q[n][0])); });
        if (t.length) { box.textContent = "\u26fd " + t.join(" \u00b7 "); box.hidden = false; }
      } else if (box.dataset.carbu) {
        var p = c.aires[box.dataset.carbu], specs = box.querySelector(".ev-specs"), maj = "";
        if (!p) return;
        specs.textContent = "";
        Object.keys(NOMS).forEach(function (n) { if (p[n]) { specs.appendChild(ligne(NOMS[n], euro(p[n][0]))); if (p[n][1] > maj) maj = p[n][1]; } });
        box.querySelector(".ev-source").textContent = "Prix au litre, relev\\u00e9s le " + jour(maj) + ". Source : prix-carburants.gouv.fr (donn\\u00e9es publiques), mis \\u00e0 jour chaque jour. V\\u00e9rifiez \\u00e0 la pompe.";
        box.hidden = false;
      } else {
        var liste = box.querySelector(".carbu-liste");
        liste.textContent = "";
        JSON.parse(box.dataset.carbuRoute).forEach(function (s) {
          var specs = document.createElement("div"); specs.className = "ev-specs";
          ["Gazole", "E10"].forEach(function (n) {
            var best = null;
            s[1].forEach(function (a) { var p = c.aires[a[0]]; if (p && p[n] && (!best || p[n][0] < best[0])) best = [p[n][0], a]; });
            if (!best) return;
            var l = document.createElement("a"); l.href = best[1][2] + "/"; l.textContent = best[1][1];
            specs.appendChild(ligne(NOMS[n], [document.createTextNode(euro(best[0]) + " \\u00b7 "), l]));
          });
          if (!specs.childNodes.length) return;
          var t = document.createElement("p"); t.className = "carbu-sens"; t.textContent = s[0];
          liste.appendChild(t); liste.appendChild(specs);
        });
      }
    });
  }).catch(function () {});
})();
"""


# ---------------------------------------------------------------- carte et repères
_TUILES = None


def _trace(route_id):
    global _TUILES
    if _TUILES is None:
        _TUILES = {}
        for f in sorted((ROOT / "jeu" / "routes").glob("*.json")):  # ordre fixe : mêmes pages à chaque génération
            for k, ls in json.loads(f.read_text()).items():
                if k.startswith("fr/"): _TUILES.setdefault(k, []).extend(ls)
    out = []
    for l in _TUILES.get("fr/" + route_id.lower(), []):
        pts, la, lo = [], 0, 0
        for i in range(0, len(l), 2):
            la, lo = (l[i], l[i + 1]) if i == 0 else (la + l[i], lo + l[i + 1])
            pts.append((la / 1e4, lo / 1e4))
        out.append(pts)
    return out


def route_map(route, svg_seul=False):
    """Carte SVG : tracé de l'autoroute et un point par aire (un lien vers sa page).
    svg_seul : fichier aires/<id>/carte.svg, chargé par l'onglet « Par autoroute » de l'accueil (liens absolus,
    et data-proj pour y placer « vous êtes ici »)."""
    lignes = _trace(route["id"])
    pts = [(a["lat"], a["lng"]) for a in route["aires"]] + [p for l in lignes for p in l]
    if len(route["aires"]) < 2: return ""
    lat0 = sum(p[0] for p in pts) / len(pts)
    k = math.cos(math.radians(lat0))
    xs, ys = [p[1] * k for p in pts], [-p[0] for p in pts]
    x0, y0 = min(xs), min(ys)
    w, h = max(max(xs) - x0, .05), max(max(ys) - y0, .05)
    s = 300 / max(w, h)
    W, H = w * s + 120, h * s + 40  # de la place pour le nom des villes aux deux bouts
    xy = lambda la, lo: f"{(lo * k - x0) * s + 60:.1f},{(-la - y0) * s + 20:.1f}"
    chemin = "".join("M" + "L".join(xy(*p) for p in l[::2] + [l[-1]]) for l in lignes if len(l) > 1)
    bouts = sorted(route["aires"], key=lambda a: a["pk"])
    etiquettes = ""
    for a, ville in ((bouts[0], route["from"]), (bouts[-1], route["to"])):
        x, y = map(float, xy(a["lat"], a["lng"]).split(","))
        ancre = "end" if x > W * .6 else "start" if x < W * .4 else "middle"
        dx = -9 if ancre == "end" else 9 if ancre == "start" else 0
        etiquettes += f'<text x="{x + dx:.1f}" y="{y + (4 if dx else (-10 if y > H / 2 else 18)):.1f}" text-anchor="{ancre}">{ville}</text>'
    points = "".join(
        f'<a href="{"/aires/" + route["id"].lower() + "/" if svg_seul else ""}{a["_slug"]}/"><circle data-pk="{a["pk"]}" data-sens="{a.get("direction") or ""}" cx="{xy(a["lat"], a["lng"]).split(",")[0]}" cy="{xy(a["lat"], a["lng"]).split(",")[1]}" r="5">'
        f'<title>{a["name"]}</title></circle></a>' for a in route["aires"])
    if svg_seul:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" role="img" data-proj="{k},{x0},{y0},{s}" '
                f'aria-label="Carte des aires avec restaurant sur l\'{route["id"]}"><path d="{chemin}"/>{points}{etiquettes}</svg>\n')
    return (f'<figure class="route-map"><svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Carte des aires avec restaurant sur l\'{route["id"]}">'
            f'<path d="{chemin}"/>{points}{etiquettes}</svg><figcaption>Les {len(route["aires"])} aires avec restaurant de l\'{route["id"]}. '
            "Touchez un point pour ouvrir sa page.</figcaption></figure>")


def reperes(route, sens_label, fmt_pk):
    """Distances entre aires avec restaurant, et les enseignes de l'autoroute."""
    blocs = []
    for s in ("forward", "reverse"):
        a = sorted((x for x in route["aires"] if (x.get("direction") == "forward") == (s == "forward")), key=lambda x: x["pk"])
        if len(a) < 2: continue
        ecarts = [(abs(q["pk"] - p["pk"]), p, q) for p, q in zip(a, a[1:])]
        if s == "reverse": ecarts = [(d, q, p) for d, p, q in ecarts]
        d, p, q = max(ecarts, key=lambda e: e[0])
        moy = sum(e[0] for e in ecarts) / len(ecarts)
        blocs.append(f"<li><strong>{sens_label(s)}</strong> : {len(a)} aires, une tous les {fmt_pk(round(moy))} km en moyenne. "
                     f'Le plus long trajet sans restaurant : {fmt_pk(round(d))} km, entre <a href="{p["_slug"]}/">{p["name"]}</a> '
                     f'et <a href="{q["_slug"]}/">{q["name"]}</a>.</li>')
    marques = {}
    for x in route["aires"]:
        for r in dict.fromkeys(r["n"] for r in x["restaurants"]):
            marques.setdefault(r, []).append(x)
    top = sorted(((n, l) for n, l in marques.items() if len(l) >= 2), key=lambda e: (-len(e[1]), e[0]))[:6]
    for n, l in top:
        liens = ", ".join(f'<a href="{x["_slug"]}/">{x["name"]}</a>' for x in sorted(l, key=lambda x: x["pk"]))
        blocs.append(f"<li><strong>{n}</strong> : {len(l)} aires ({liens}).</li>")
    if not blocs: return ""
    return f'<div class="reperes"><h2 class="faq-title">Repères sur l\'{route["id"]}</h2><ul>{"".join(blocs)}</ul></div>'


EXTRAS_CSS = """
.route-map { margin: 18px 0 8px; }
.route-map svg { width: 100%; max-height: 420px; display: block; background: var(--panel, #fff); border: 1px solid var(--line, #d8dee4); border-radius: 14px; }
.route-map path { fill: none; stroke: #9fb6bf; stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
.route-map text { font: 700 11px var(--font-body, sans-serif); fill: var(--text, #222); paint-order: stroke; stroke: #fff; stroke-width: 3px; }
.route-map circle { fill: var(--bouton, #1f5568); stroke: #fff; stroke-width: 2; }
.route-map a:hover circle, .route-map a:focus circle { fill: var(--gold, #c8962d); }
.route-map figcaption { margin-top: 6px; font-size: 13px; color: var(--text-dim); }
.reperes ul { margin: 8px 0 0; padding-left: 18px; line-height: 1.55; }
.reperes li { margin-bottom: 6px; }
.carbu-sens { margin: 12px 0 4px; font-weight: 700; font-size: 14px; }
.carbu .ev-spec-v, .carbu-route .ev-spec-v { font-variant-numeric: tabular-nums; }
.card-foot .nav-mini { font-size: 13px; }
.fuel-mini { margin: 0; padding: 0 16px 4px; font-size: 13px; color: var(--text-dim); font-variant-numeric: tabular-nums; }
.nav-row { flex: 1 1 100%; display: grid; grid-template-columns: auto 1fr 1fr; gap: 8px; align-items: center; }
.nav-row .nav-label { font-weight: 700; font-size: 14px; }
.nav-row a { flex: none; min-width: 0; }
"""


# ---------------------------------------------------------------- page « prix des carburants sur autoroute »
def _med(v):
    v = sorted(v)
    return (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2 if v else None


def page_carburants(routes, sens_heading, direction_of):
    """Titre, description, corps de /prix-carburant-autoroute/ : regénérée chaque matin avec les prix du jour."""
    A = CARBU["aires"]
    lignes = []  # (prix gazole, prix e10, aire, route, sens)
    for r in routes:
        for a in r["aires"]:
            p = A.get(cle(r, a))
            if p: lignes.append((p.get("Gazole", [None])[0], p.get("E10", [None])[0], a, r, "forward" if a.get("direction") == "forward" else "reverse"))
    maj = jour(max(v[1] for p in A.values() for v in p.values()))
    g = [l[0] for l in lignes if l[0]]; e = [l[1] for l in lignes if l[1]]
    lien = lambda a, r: f'<a href="../aires/{r["id"].lower()}/{a["_slug"]}/">{a["name"]}</a>'
    ou = lambda r, s: f'{r["id"]}, direction {direction_of(r, s)}' if direction_of(r, s) else r["id"]
    title = "Prix carburant autoroute : l'aire la moins chère, sens par sens"
    description = (f"Prix du gazole et du SP95-E10 sur {len(lignes)} aires d'autoroute, relevés le {maj} : l'aire la moins chère "
                   "de chaque autoroute, dans chaque sens. Mis à jour chaque jour.")
    top = "".join(f"<li><strong>{euro(l[0])}</strong> · {lien(l[2], l[3])} ({ou(l[3], l[4])})</li>" for l in sorted((l for l in lignes if l[0]), key=lambda l: l[0])[:10])
    top_e = "".join(f"<li><strong>{euro(l[1])}</strong> · {lien(l[2], l[3])} ({ou(l[3], l[4])})</li>" for l in sorted((l for l in lignes if l[1]), key=lambda l: l[1])[:10])
    par_route, ecarts = "", []
    for r in routes:
        bloc = ""
        for s in ("forward", "reverse"):
            l = sorted((x for x in lignes if x[3] is r and x[4] == s and x[0]), key=lambda x: x[0])
            if not l: continue
            if len(l) == 1:
                bloc += f"<li>{sens_heading(r, s)} : gazole {euro(l[0][0])} à {lien(l[0][2], r)} (une seule aire avec prix).</li>"
            else:
                ecarts.append((l[-1][0] - l[0][0], r, s, l[0], l[-1]))
                bloc += (f"<li>{sens_heading(r, s)} : gazole de <strong>{euro(l[0][0])}</strong> ({lien(l[0][2], r)}) "
                         f"à {euro(l[-1][0])} ({lien(l[-1][2], r)}).</li>")
        if bloc: par_route += f'<h3 id="{r["id"].lower()}"><a href="../aires/{r["id"].lower()}/">{r["id"]}</a></h3><ul>{bloc}</ul>'
    d, r, s, lo, hi = max(ecarts, key=lambda x: x[0])
    plein = round(d * 50)
    body = f"""
<p>Prix relevés le <strong>{maj}</strong> sur <strong>{len(lignes)} aires d'autoroute</strong> avec restaurant. Prix médian sur ces aires :
gazole <strong>{euro(_med(g))}</strong>, SP95-E10 <strong>{euro(_med(e))}</strong>. Cette page est mise à jour chaque jour.</p>
<p>Sur une même autoroute, les écarts sont grands : sur l'{ou(r, s)}, le gazole va de {euro(lo[0])} ({lien(lo[2], r)})
à {euro(hi[0])} ({lien(hi[2], r)}), soit environ {plein} € de différence sur un plein de 50 litres. Et les deux côtés
d'une même aire n'ont pas toujours le même prix : seule compte l'aire de votre sens de circulation.</p>
<h2>Gazole : les 10 aires les moins chères</h2><ol>{top}</ol>
<h2>SP95-E10 : les 10 aires les moins chères</h2><ol>{top_e}</ol>
<h2>Autoroute par autoroute, dans chaque sens</h2>
{par_route}
<h2>Bon à savoir</h2>
<ul>
<li>Les stations d'autoroute sont en général plus chères qu'en ville : si vous le pouvez, faites le plein avant de prendre l'autoroute.</li>
<li>Vous ne pouvez pas traverser : comparez les aires de votre sens, pas celles d'en face.</li>
<li>Source : <a href="https://www.prix-carburants.gouv.fr/" rel="noopener">prix-carburants.gouv.fr</a> (données publiques du ministère de
l'Économie), déclarées par les stations. Vérifiez toujours le prix affiché à la pompe.</li>
</ul>"""
    return title, description, body
