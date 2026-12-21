"""Page d'accueil des autres pays : c'est la page française (index.html), traduite et remplie avec les autoroutes du pays.
Toute modification de index.html profite donc à tous les pays. Si une phrase attendue a changé, la génération s'arrête et la montre."""
import json
import re
from pathlib import Path

from langues_accueil import CODE_NOMINATIM, VILLES, VITESSE, accueil

js = lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
clean = lambda s: re.sub(r"[<>]", "", s)


def route_data(c, lang, routes, axes, area_name, L, nom):
    """Même format que ROUTES dans index.html. axes : data/axes.json (rien pour la France, qui a déjà ses repères)."""
    out = []
    for r in routes:
        if c == "fr":
            out.append(r["raw"]); continue
        x = axes[r["slug"]]
        aires = []
        for a in r["areas"]:
            if a["id"] not in x["areas"]: continue
            pk, side = x["areas"][a["id"]]
            aires.append({"name": clean(area_name(L, a, r["ref"])), "pk": pk, "lat": a["lat"], "lng": a["lng"],
                          "restaurants": [{"n": clean(n or L["generic"][t]), "t": t} for n, t in a["f"]],
                          "services": [{"play": "playground"}.get(s, s) for s in a["s"]],
                          "direction": {1: "forward", -1: "reverse"}.get(side), "slug": r["slug"] + "/#" + a["id"].split("/")[-1]})
        if aires:
            aires.sort(key=lambda a: a["pk"])
            e = {"id": r["ref"], "name": nom(r), "from": x["from"].get(lang) or x["from"]["en"], "to": x["to"].get(lang) or x["to"]["en"], "len": max(x["len"], 1), "aires": aires}
            if x.get("ring"): e["ring"] = True
            out.append(e)
    return out


def render(src, c, lang, L, routes, head, note, tabs, extra, footer, ad_label, generic):
    """src : index.html. head, note, tabs, extra, footer : morceaux propres au pays, préparés par generate_pays.py."""
    A, uk = accueil(lang), c == "uk"
    s = src

    def r(a, b, n=1):
        nonlocal s
        assert s.count(a) == n, f"index.html a changé, à revoir dans accueil.py ({s.count(a)} fois) : {a[:110]}"
        s = s.replace(a, b)

    def cut(a, b, new):
        nonlocal s
        assert s.count(a) >= 1 and s.find(b, s.index(a)) > 0, f"index.html a changé, à revoir dans accueil.py : {a[:110]}"
        i = s.index(a); s = s[:i] + new + s[s.index(b, i):]

    q = lambda k, **v: js(A[k].format(**v) if v else A[k])

    def tpl(k, **v):
        """« {a} près de {d} » -> expression JavaScript"""
        return "(" + " + ".join(v[p[1:-1]] if p.startswith("{") else js(p) for p in re.split(r"(\{\w+\})", A[k]) if p) + ")"

    # --- en-tête
    cut('<html lang="fr">', "<!-- Google tag", head)
    r('"icons/', '"/icons/', s.count('"icons/'))
    r('register("sw.js")', 'register("/sw.js")')
    r(">Publicité<", f">{ad_label}<")
    cut('<p class="tagline">', "</div>\n  </div>", f'<p class="tagline">{L["tagline"]}</p>\n    ')
    cut('<div class="theme-note">', "</div>\n\n<div class=\"page\">", '<div class="theme-note">\n' + note + "\n  </div>\n")
    cut('<nav class="version-switch"', "\n\n  <div class=\"mode-tabs\"", tabs)
    # --- outil
    frm, to = VILLES[c][lang]
    ex = lambda *l: A["ex"].format(x=", ".join(l))
    for fr, k in (('aria-selected="true">Par autoroute<', "par_route"), ('aria-selected="false">Trajet complet (adresses)<', "trajet"), ('for="tripFrom">Départ<', "depart"),
                  ('for="tripTo">Arrivée<', "arrivee"), ('for="tripDeparture">Heure de départ (optionnel)<', "heure"), ('type="button">Calculer l\'itinéraire<', "calculer"),
                  ('for="routeSelect">Autoroute<', "autoroute"), ('id="dirLabel">Sens de circulation<', "sens"), ('id="citySearchLabel">Ou tapez une ville / une aire<', "chercher"),
                  ("margin-top:10px;\">Calculer le trajet jusqu'à cette destination<", "vers_dest"), ("<span>Vous êtes ici — glissez le curseur ▸<", "ici"),
                  ('"filters-label">Filtrer par cuisine :<', "filtrer"), ('"feedback-q">Ce site vous a-t-il été utile ?<', "utile"), ('onclick="sendFeedback(this)">👍 Oui<', "oui"), ('onclick="sendFeedback(this)">👎 Non<', "non")):
        keep = fr[:fr.index(">") + 1] + ("👍 " if "👍" in fr else "👎 " if "👎" in fr else "")
        r(fr, keep + A[k] + "<")
    r("            Me localiser\n", f"            {A['localiser']}\n")
    r("<h2>Prochaines aires <span", f"<h2>{A['prochaines']} <span")
    r('placeholder="ex : Paris"', f'placeholder="{ex(frm)}"'); r('placeholder="ex : Montpellier"', f'placeholder="{ex(to)}"')
    r('placeholder="ex : Montpellier, Beaune, Narbonne…"', f'placeholder="{ex(*generic)}"')
    cut('  <footer class="legal">', '  <div class="feedback-widget">', extra + footer)
    # --- fenêtres
    for fr, v in (('">Annuler<', L["cancel"]), ('">Envoyer<', L["send"])): r(fr, f'">{v}<')
    for fr, v in (('"Envoi..."', L["sending"]), ('"Envoyer"', L["send"]), ('"Merci, c\'est bien reçu ✓"', L["thanks"]), ('"Erreur d\'envoi, réessayez."', L["err"]), ('title: "Signaler une erreur"', None),
                  ('"Décrivez l\'erreur : restaurant fermé ou manquant, mauvais sens de circulation, service absent…"', L["report_ph"]), ('"Signalé, merci ✓"', A["signale"]),
                  ('"Merci pour votre retour !"', A["merci"]), ('"Erreur d\'envoi, réessayez plus tard."', L["err"]), ('"Dommage ! Qu\'est-ce qui n\'allait pas ?"', A["dommage"]),
                  ('"Facultatif, mais ça nous aide à améliorer le site."', A["facultatif"]), ('"ex : il manque une aire, un restaurant a fermé, je n\'ai pas trouvé ce que je cherchais…"', A["dommage_ph"])):
        r(fr, js(v) if v is not None else "title: " + js(L["report"]))
    r('type: "Signalement d\'erreur",', f'type: "Signalement d\'erreur", pays: "{c}",')
    # --- données
    cut("  var CUISINE = {", "  var ROUTES = [", "  var CUISINE = " + js({k: {"label": A["self"] if k == "self" else L["generic"][k], "icon": "i-" + k} for k in ("burger", "bakery", "pizza", "coffee", "self")} |
        ({"veggie": {"label": "Organic / Veggie", "icon": "i-veggie"}} if c == "fr" else {})) + ";\n\n")
    cut("  var ROUTES = [", "  var SERVICE_META", "  var ROUTES = " + js(routes) + ";\n")
    for k, fr in (("fuel", "Carburant"), ("wc", "Toilettes"), ("shop", "Boutique"), ("playground", "Aire de jeux"), ("ev", "Borne électrique")):
        r(f'{k}: {{ label: "{fr}"', f'{k}: {{ label: {js(L["sv"].get({"playground": "play"}.get(k, k), ""))}')
    r("speed: 125,", f"speed: {VITESSE.get(c, 125)},")
    r("    return route.aires[route.aires.length - 1].pk;\n", "    return route.len || route.aires[route.aires.length - 1].pk;\n")
    # le pays n'a pas toujours des numéros simples (AP-7, A1(M), SPV) : ordre déjà fait à la génération
    if c != "fr":
        # hors de France, le nom ne suffit pas toujours à trouver l'aire : on donne sa position
        r('encodeURIComponent(a.name + " aire autoroute " + (routeId || ""))', 'a.lat + "," + a.lng')
        cut("  ROUTES.slice().sort(", ".forEach(function (r) {\n    var opt", "  ROUTES")
    r('opt.textContent = r.name + " (" + r.from + " → " + r.to + ")";', 'opt.textContent = r.name + " (" + (r.ring ? r.from : r.from + " → " + r.to) + ")";')
    r('resetChip.textContent = "Réinitialiser"', f'resetChip.textContent = {q("reinit")}')
    r('  function updateDirButtons() {', f'''  function dirText(r, forward) {{
    if (r.ring) return forward ? {q("horaire")} : {q("antihoraire")};
    return forward ? r.from + " → " + r.to : r.to + " → " + r.from;
  }}
  function updateDirButtons() {{''')
    r('dirForwardBtn.textContent = r.from + " → " + r.to;', "dirForwardBtn.textContent = dirText(r, true);")
    r('dirReverseBtn.textContent = r.to + " → " + r.from;', "dirReverseBtn.textContent = dirText(r, false);")
    # --- messages
    r('" Sens détecté automatiquement."', q("detecte"), 2); r('" Vérifiez le sens de circulation ci-dessus."', q("verifiez"), 2)
    r('citySearchLabel.textContent = "Votre destination"', f'citySearchLabel.textContent = {q("destination")}')
    r('citySearch.placeholder = "ex : Montpellier, Narbonne, Barcelone…"', f"citySearch.placeholder = {js(ex(to))}")
    r("&countrycodes=fr&q=", f"&countrycodes={CODE_NOMINATIM.get(c, c)}&q="); r('"Accept-Language": "fr"', f'"Accept-Language": "{lang}"')
    r('" (+" + dayOffset + "j)"', '" (+" + dayOffset + ")"')
    r('"Calcul de l\'itinéraire (" +', js(A["calcul"] + " (") + " +")
    r('"Impossible de calculer un itinéraire entre ces deux points."', q("impossible"))
    cut('tripSummary.innerHTML = "Trajet réel', "      tripSummary.classList.add", "tripSummary.innerHTML = " + tpl("resume", km="withUnit(totalKm)", t="formatEta(totalMin)") + " +\n        (coveredRoutes.length ? "
        + tpl("couvertes", l='coveredRoutes.map(function (r) { return r.id; }).join(", ")') + " : " + q("non_couvert") + ");\n")
    r('kept.length + " aire(s) trouvée(s) sur ce trajet."', tpl("trouvees", n="kept.length"))
    r('"Trajet calculé, mais aucune aire couverte ne s\'y trouve."', q("rien_trajet"))
    r('"Indiquez une ville ou adresse de départ et d\'arrivée."', q("indiquez")); r('"Recherche des adresses…"', q("recherche"))
    for a, v in (("Adresse de départ introuvable", "fromQuery"), ("Adresse d'arrivée introuvable", "toQuery"), ("Destination introuvable", "toQ")):
        r(f'"{a} : « " + {v} + " »."', f'{js(A["introuvable"] + " ")} + {v}')
    r('"Erreur réseau lors du calcul (" + err.message + "). Réessayez."', q("reseau"), 2)
    r('"Indiquez une destination."', q("indiquez")); r('"Recherche de la destination…"', q("recherche"))
    r("if (normText(a.name).indexOf(q) !== -1)", 'if (normText(a.name + " " + a.restaurants.map(function (x) { return x.n; }).join(" ")).indexOf(q) !== -1)')
    r('"Aucune aire ne correspond à « " + citySearch.value.trim() + " »."', js(A["aucune"] + " “") + ' + citySearch.value.trim() + "”"')
    r('"Position calée sur " + m.aire.name + " (" + m.route.id + ")."', tpl("calee", x='m.aire.name + " (" + m.route.id + ")"'))
    cut('"Géolocalisation non disponible', ";\n      return;", q("loc_non")); r('"Localisation en cours…"', q("loc_cours"))
    r('"Votre position actuelle"', q("ma_position")); r('" Tapez votre destination ci-dessous pour calculer le trajet complet."', q("tapez_dest"))
    cut('"Position calée sur l\'" +', "\n          (best.aire.direction ?", tpl("pres_de", r="best.route.name", a="best.aire.name", d="withUnit(best.d)") + " +")
    cut('locateStatus.textContent = "Aucune des "', "      }\n    }, function (err)", "locateStatus.textContent = " + tpl("loin", a="best.aire.name", d="withUnit(best.d)") + " + destinationHint;\n")
    cut('      var hint = "Utilisez', "      gtag('event', 'locate_me', { action: 'error'", "")
    r('"Impossible de récupérer votre position (" + err.message + "). " + hint', q("loc_ko"))
    # --- cartes
    r('    return (km < 10 ? km.toFixed(1) : Math.round(km)) + "";\n  }', f'''    {"km /= 1.609;" if uk else ""}
    return (km < 10 ? km.toFixed(1) : Math.round(km)).toString(){"" if lang in ("en", "ja", "ko") else '.replace(".", ",")'};
  }}
  function withUnit(km) {{ return formatKm(km) + " {"miles" if uk else L["km"]}"; }}''')
    r("'<small>km</small></span><span class=\"stat-num-label\">Distance<", f"'<small>{'mi' if uk else L['km']}</small></span><span class=\"stat-num-label\">{A['distance']}<")
    r('stat-num-label">Temps estimé<', f'stat-num-label">{A["temps"]}<'); r('stat-num-label">Heure de passage<', f'stat-num-label">{A["passage"]}<')
    r('next-badge">Prochaine<', f'next-badge">{A["prochaine"]}<')
    r('"🚩 Signaler une erreur sur cette aire"', js("🚩 " + A["signaler"]))
    r('card.href = "aires/" + routeId.toLowerCase() + "/" + a.slug + "/";', "card.href = a.slug;")
    r('(location.origin + "/aires/" + routeId.toLowerCase() + "/" + a.slug + "/")', "new URL(a.slug, location.href).href")
    r('r.name + " · sens " + (state.forward ? r.from + " → " + r.to : r.to + " → " + r.from) +\n      " · position km " + Math.round(state.position) + " / " + max;',
      f'r.name + " · {A["sens_court"]} " + dirText(r, state.forward) + " · " + formatKm(state.position) + " / " + withUnit(max);')
    r('"Aucune aire à venir ne correspond à ce filtre. Essayez d\'en retirer un."', q("filtre_vide")); r('"Plus aucune aire à venir sur ce tronçon avec ces réglages."', q("plus_rien"))
    r('r.name + " · ~" + item.aire.pk + " km"', 'r.name + " · ~" + withUnit(item.aire.pk)')
    r('"Indiquez un départ et une arrivée ci-dessus, puis cliquez sur « Calculer l\'itinéraire »."', q("indiquez"))
    r('"Aucune aire sur ce trajet ne correspond à ce filtre."', q("filtre_vide")); r('"Aucune aire couverte par cette collecte ne se trouve sur ce trajet."', q("rien_trajet"))
    r('item.route.name + " · ~" + Math.round(item.distKm) + " km du départ"', 'item.route.name + " · " + ' + tpl("du_depart", d="withUnit(item.distKm)"))
    return s
