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
    A, uk = accueil(lang), c in ("uk", "us")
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
    r("  <!--PAYS-CHOIX-->\n", '  <div class="theme-note">\n' + note + "\n  </div>\n")
    cut("  <!--LIENS-->", '  <footer class="legal">', "")
    cut('<nav class="version-switch"', "\n\n  <div class=\"mode-tabs\"", tabs)
    # --- outil
    frm, to = VILLES[c][lang]
    ex = lambda *l: A["ex"].format(x=", ".join(l))
    for fr, k in (('aria-selected="false">Par autoroute<', "par_route"), ('aria-selected="true">Ton trajet<', "trajet"), ('for="tripFrom">Départ<', "depart"),
                  ('for="tripTo">Arrivée<', "arrivee"), ('for="tripDeparture">Heure de départ (optionnel)<', "heure"), ('type="button">Voir les aires sur ma route<', "calculer"),
                  ('for="routeSelect">Autoroute<', "autoroute"), ('id="dirLabel">Où allez-vous ?<', "sens"), ('for="citySearch">Ou cherchez une aire par son nom<', "chercher"),
                  ('for="positionSlider">Où êtes-vous ? Glissez le rond<', "ici"),
                  ('"filters-label">Filtrer par cuisine :<', "filtrer"), ('"feedback-q">Ce site vous a-t-il été utile ?<', "utile"), ('onclick="sendFeedback(this)">👍 Oui<', "oui"), ('onclick="sendFeedback(this)">👎 Non<', "non")):
        keep = fr[:fr.index(">") + 1] + ("👍 " if "👍" in fr else "👎 " if "👎" in fr else "")
        r(fr, keep + A[k] + "<")
    r("<span>Me localiser<", f"<span>{A['localiser']}<", 2)
    r('placeholder="ex : Paris"', f'placeholder="{ex(frm)}"'); r('placeholder="ex : Montpellier"', f'placeholder="{ex(to)}"')
    r('placeholder="ex : Beaune, Narbonne…"', f'placeholder="{ex(*generic)}"')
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
    r('    return forward ? r.from + " → " + r.to : r.to + " → " + r.from;', f'    if (r.ring) return forward ? {q("horaire")} : {q("antihoraire")};\n    return forward ? r.from + " → " + r.to : r.to + " → " + r.from;')
    # les grandes villes des panneaux ne sont connues que pour la France, en français ; ailleurs, le bouton dit « de → à »
    cut("  var DIRECTIONS = ", "  var IDEAS", "  var DIRECTIONS = {};\n")
    longs = sorted((x for x in routes if not x.get("ring") and x["from"] != x["to"]), key=lambda x: -x.get("len", x["aires"][-1]["pk"]))
    idees = list(dict.fromkeys([(frm, to), *((x["from"], x["to"]) for x in longs)]))[:4]
    cut("  var IDEAS = ", "\n\n  (function applyRouteFromUrl", "  var IDEAS = " + js(idees) + ";")
    # --- messages
    r('" Sens détecté automatiquement."', q("detecte"), 2); r('" Vérifiez le sens de circulation ci-dessous."', q("verifiez"), 2)
    r("&countrycodes=fr&q=", f"&countrycodes={CODE_NOMINATIM.get(c, c)}&q="); r('"Accept-Language": "fr"', f'"Accept-Language": "{lang}"')
    r('" (+" + dayOffset + "j)"', '" (+" + dayOffset + ")"')
    r('"Calcul de l\'itinéraire (" +', js(A["calcul"] + " (") + " +")
    r('"Impossible de calculer un itinéraire entre ces deux points."', q("impossible"))
    r('"Aucune des autoroutes de ce trajet n\'est encore sur le site."', q("non_couvert"))
    r('results.length + (results.length > 1 ? " aires sur ce trajet" : " aire sur ce trajet")', tpl("trouvees", n="results.length") + '.replace(/[.。]$/, "")')
    r('"Indiquez une ville ou adresse de départ et d\'arrivée."', q("indiquez")); r('"Recherche des adresses…"', q("recherche"))
    for a, v in (("Adresse de départ introuvable", "fromQuery"), ("Adresse d'arrivée introuvable", "toQuery")):
        r(f'"{a} : « " + {v} + " »."', f'{js(A["introuvable"] + " ")} + {v}')
    r('"Erreur réseau lors du calcul (" + err.message + "). Réessayez."', q("reseau"))
    r("if (normText(a.name).indexOf(q) !== -1)", 'if (normText(a.name + " " + a.restaurants.map(function (x) { return x.n; }).join(" ")).indexOf(q) !== -1)')
    r('"Aucune aire ne correspond à « " + citySearch.value.trim() + " »."', js(A["aucune"] + " “") + ' + citySearch.value.trim() + "”"')
    r('"Position calée sur " + m.aire.name + " (" + m.route.id + ")."', tpl("calee", x='m.aire.name + " (" + m.route.id + ")"'))
    r('"La localisation n\'est pas disponible sur cet appareil. Tapez votre ville de départ."', q("loc_non")); r('"La localisation n\'est pas disponible sur cet appareil. Choisissez votre autoroute ci-dessous."', q("loc_non"))
    r('"Localisation en cours…"', q("loc_cours"), 2); r('label: "Ma position"', "label: " + q("ma_position"))
    r('"Position introuvable. Tapez votre ville de départ."', q("loc_ko")); r('"Position introuvable. Choisissez votre autoroute ci-dessous."', q("loc_ko"))
    r('"Vous êtes sur l\'" + best.route.id + ". Aire la plus proche : " + best.aire.name + "."', tpl("pres_de", r="best.route.name", a="best.aire.name", d="withUnit(best.d)"))
    r('"Aucune autoroute du site n\'est proche de vous. Aire la plus proche : " + best.aire.name + " (" + withUnit(best.d) + ")."', tpl("loin", a="best.aire.name", d="withUnit(best.d)"))
    # --- cartes
    if uk: r("  function formatKm(km) {\n", "  function formatKm(km) {\n    km /= 1.609;\n")
    if lang in ("en", "ja", "ko"): r('.toString().replace(".", ",")', ".toString()")
    r('formatKm(km) + " km"', f'formatKm(km) + " {"miles" if uk else L["km"]}"')
    r("'<small>km</small></span><span class=\"stat-num-label\">Distance<", f"'<small>{'mi' if uk else L['km']}</small></span><span class=\"stat-num-label\">{A['distance']}<")
    r('stat-num-label">Dans<', f'stat-num-label">{A["temps"]}<'); r('stat-num-label">Vers<', f'stat-num-label">{A["passage"]}<')
    r('next-badge">Prochaine<', f'next-badge">{A["prochaine"]}<')
    r('reportBtn.textContent = "Signaler une erreur"', "reportBtn.textContent = " + js(L["report"]))
    r('card.href = "aires/" + routeId.toLowerCase() + "/" + a.slug + "/";', "card.href = a.slug;")
    r('(location.origin + "/aires/" + routeId.toLowerCase() + "/" + a.slug + "/")', "new URL(a.slug, location.href).href")
    r('"Prochaines aires (" +', js(A["prochaines"] + " (") + " +"); r('Prochaine aire · ', js(A["prochaine"])[1:-1].replace("'", "\\'") + " · ")
    r('"Plus d\'aire devant vous dans ce sens."', q("plus_rien"))
    r('"Aucune aire à venir ne correspond à ce filtre. Essayez d\'en retirer un."', q("filtre_vide")); r('"Plus aucune aire à venir sur ce tronçon avec ces réglages."', q("plus_rien"))
    r('"Aucune aire sur ce trajet ne correspond à ce filtre."', q("filtre_vide")); r('"Aucune aire avec restaurant trouvée sur ce trajet."', q("rien_trajet"))
    return s
