#!/usr/bin/env python3
"""Génère les versions étrangères (/es/, /pt/, …), leur version anglaise (/es/en/) et la France en anglais (/en/).
À lancer après generate_seo_pages.py :  python3 scripts/pays/generate_pays.py
Textes : langues.py. Données : data/<pays>.json (voir LISEZMOI.md)."""
import json, re, shutil, sys
from collections import Counter
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import generate_seo_pages as G  # noqa: E402
import jeu_page as J  # noqa: E402
import partage  # noqa: E402
import accueil as A  # noqa: E402
from langues_accueil import accueil as mots  # noqa: E402
import voyageurs as V
from langues import HORS_EUROPE, NOM_LANGUE, PAYS, T, langues_de  # noqa: E402
from langues_jeu import SEO, SEO_EUROPE, textes  # noqa: E402

ROOT, DOMAIN = G.ROOT, G.DOMAIN
OSM = '<a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a>'
KINDS = {k: v[1] for k, v in G.CUISINE.items()}
ICONS = {"fuel": "i-fuel", "ev": "i-ev", "wc": "i-wc", "play": "i-play", "shop": "i-shop"}
esc = lambda s: escape(str(s), quote=True)
js = lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

CSS = """
.w-tips { margin: 0; padding-left: 20px; line-height: 1.6; font-size: 15px; }
.w-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.w-tools select, .w-tools a { box-sizing: border-box; min-height: 44px; padding: 10px 12px; border: 1px solid rgba(255,255,255,.45); border-radius: 10px; background: rgba(255,255,255,.12); color: #fff !important; font: 600 14px var(--font-body); text-decoration: none; }
.w-tools a { display: inline-flex; align-items: center; }
.w-tools option { color: #1c2a31; background: #fff; }
.w-main { display: flex; width: 100%; min-height: 58px; align-items: center; justify-content: center; gap: 10px; padding: 12px; border: 0; border-radius: 14px; background: var(--bouton); color: #fff; font: 700 17px var(--font-body); cursor: pointer; }
.w-main svg { width: 20px; height: 20px; stroke: currentColor; fill: none; }
.w-main:disabled { opacity: .7; }
.w-search { box-sizing: border-box; width: 100%; min-height: 50px; padding: 12px 14px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface-1); color: var(--text); font: 400 16px var(--font-body); }
.w-label { display: block; margin: 20px 0 6px; font-size: 14px; font-weight: 600; }
.w-note { margin: 10px 0 14px; color: var(--text-dim); font-size: 14px; line-height: 1.5; }
.page h1.route-h1 { margin: 6px 0 16px; }
.page h2 { margin: 30px 0 12px; }
.version-switch { display: flex; gap: 6px; margin: 0 0 16px; padding: 4px; border: 1px solid var(--line); border-radius: 14px; background: var(--surface-1); }
.version-switch > * { flex: 1; padding: 10px 6px; border-radius: 10px; text-align: center; font-size: 14px; font-weight: 600; text-decoration: none; color: var(--text-dim); }
.version-switch > [aria-current] { background: var(--gold-soft); color: var(--gold); }
.w-routes { display: grid; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 8px; }
.w-routes a { display: flex; flex-direction: column; justify-content: center; min-height: 58px; padding: 6px 12px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface-1); color: var(--text); text-decoration: none; }
.w-routes a:hover { border-color: var(--gold); }
.w-routes b { color: var(--gold); font-size: 17px; }
.w-routes small { color: var(--text-dim); font-size: 13px; }
.w-dirs { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 16px; }
.w-dirs button { min-height: 44px; padding: 8px 14px; border: 1px solid var(--line); border-radius: 999px; background: var(--surface-1); color: var(--text-dim); font: 600 14px var(--font-body); cursor: pointer; }
.w-dirs button[aria-pressed="true"] { background: var(--bouton); border-color: var(--bouton); color: #fff; }
.w-card { display: flex; flex-direction: column; }
.w-card[hidden] { display: none; }
.w-card .aire-name { margin: 0; text-transform: none; letter-spacing: 0; font-size: 16px; }
.w-card .w-sub { margin: 4px 0 0; color: var(--text-dim); font-size: 14px; }
.w-card .w-sub b { color: var(--gold); }
.w-foot { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 0 16px 10px; }
.w-foot a, .w-foot button { display: inline-flex; align-items: center; min-height: 40px; padding: 0; border: 0; background: none; color: var(--gold); font: 600 13px var(--font-body); text-decoration: none; cursor: pointer; }
.w-foot button { color: var(--text-dim); font-weight: 400; text-decoration: underline; }
.w-text { max-width: 760px; line-height: 1.65; }
footer.legal .w-links { display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 10px 0 0; }
"""

# Fenêtre « signaler une erreur » traduite ; le message reçu garde des intitulés français.
COMMON_JS = """
function raReport(btn){
  var L=window.RA_L,d=document.createElement('dialog');d.className='ra-dialog';
  d.innerHTML='<form class="ra-dialog-box"><p class="ra-dialog-title"></p><p class="ra-dialog-sub"></p><textarea rows="4" maxlength="2000" required></textarea><p class="ra-dialog-status" role="status"></p><div class="ra-dialog-actions"><button type="button" class="ra-btn ra-cancel"></button><button type="submit" class="ra-btn ra-send"></button></div></form>';
  var q=function(s){return d.querySelector(s)},name=btn.dataset.aire,ta=q('textarea'),go=q('.ra-send');
  q('.ra-dialog-title').textContent=L.report;q('.ra-dialog-sub').textContent=name;ta.placeholder=L.report_ph;ta.setAttribute('aria-label',L.report);
  q('.ra-cancel').textContent=L.cancel;go.textContent=L.send;q('.ra-cancel').onclick=function(){d.close()};
  d.addEventListener('close',function(){d.remove()});
  q('form').addEventListener('submit',function(e){e.preventDefault();if(!ta.value.trim())return;go.disabled=true;go.textContent=L.sending;
    fetch('__FORM__',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify({type:"Signalement d'erreur",_subject:"Signalement Rest'Autoroute ("+L.pays+") : "+name,pays:L.pays,aire:name,message:ta.value.trim(),page:location.href})})
    .then(function(r){return r.ok},function(){return false}).then(function(ok){q('.ra-dialog-status').textContent=ok?L.thanks:L.err;if(ok){setTimeout(function(){d.close()},1400)}else{go.disabled=false;go.textContent=L.send}})});
  document.body.appendChild(d);d.showModal();ta.focus();
}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-aire]');if(b)raReport(b)});
function raCountry(sel){
  // Choisir la France à la main l'emporte sur le fuseau horaire du téléphone, tant qu'on n'en change pas.
  try{if(/^\\/(en\\/|jeu\\/|en\\/game\\/)?$/.test(sel.value))localStorage.setItem('ra-france',Intl.DateTimeFormat().resolvedOptions().timeZone);else localStorage.removeItem('ra-france')}catch(e){}
  location.href=sel.value;
}
""".replace("__FORM__", G.FORMSPREE_URL)

HOME_SRC = (ROOT / "index.html").read_text(encoding="utf-8")
# tracé des autoroutes de chaque pays (build_axes.py), dessiné sur la carte du jeu des aires
LIGNES = json.loads((HERE / "data" / "lignes.json").read_text()) if (HERE / "data" / "lignes.json").exists() else {}
if "fr" in LIGNES: (ROOT / "jeu" / "lignes.json").write_text(json.dumps(LIGNES["fr"], separators=(",", ":")))
RA_COUNTRY = COMMON_JS[COMMON_JS.index("function raCountry"):]
# styles de l'accueil français absents de sa feuille : liste des autoroutes, sélecteur de pays, questions
HOME_CSS = """
.w-h2 { margin: 34px 0 12px; font-size: 18px; }
.theme-note .w-tools { margin-top: 10px; }
@media (max-width: 760px) { .hero .theme-note { width: 100%; text-align: left; } }
.w-routes small, .w-routes b { overflow-wrap: anywhere; }
""" + "\n".join(l for l in CSS.splitlines() if l.startswith((".w-tips", ".w-tools", ".w-routes", "footer.legal .w-links"))) + "\n" + "\n".join(l for l in G.PAGE_CSS.splitlines() if ".faq" in l) + "\n"


def france():
    """La France vient des données du site principal (index.html)."""
    out = []
    for r in sorted(G.load_routes(), key=G.route_sort_key):
        G.assign_slugs(r)
        areas = []
        for a in sorted(r["aires"], key=lambda a: a["pk"]):
            d = a.get("direction")
            city = G.direction_of(r, d) if d and a["name"] not in G.DIRECTION_A_VERIFIER else None
            areas.append({"id": f"{r['id'].lower()}/{a['_slug']}", "n": a["name"], "lat": round(a["lat"], 5), "lng": round(a["lng"], 5), "d": "to:" + city if city else "",
                          "f": [[x["n"], x["t"]] for x in a["restaurants"]], "s": [{"playground": "play"}.get(s, s) for s in a["services"]]})
        out.append({"ref": r["id"], "slug": r["id"].lower(), "areas": areas,
                    "raw": {k: r[k] for k in ("id", "name", "from", "to")} | {"aires": [{k: v for k, v in a.items() if k[0] != "_"} | {"slug": f"{r['id'].lower()}/#{a['_slug']}"} for a in sorted(r["aires"], key=lambda a: a["pk"])]}})
    return out


def direction(L, d):
    return "" if not d else L["to"].format(x=d[3:]) if d.startswith("to:") else L[d]


def base(c, lang):
    if c == "fr":
        return "/en/"
    return f"/{c}/" if lang == PAYS[c][0] else f"/{c}/{lang}/"


def alternates(c, slug):
    """Même page dans l'autre langue : [(langue, url)]"""
    if slug == "game/europe":
        return [(l, J.europe_url(l)) for l in J.europe_langs()]
    if slug == "game":
        return [(l, J.game_url(c, l)) for l in dict.fromkeys([PAYS[c][0], *langues_de(c)])]
    if c == "fr":
        return [("fr", f"/aires/{slug}/" if slug else "/"), ("en", f"/en/{slug + '/' if slug else ''}")]
    return [(l, base(c, l) + (slug + "/" if slug else "")) for l in langues_de(c)]


def switcher(c, lang, slug):
    L = T[lang]
    if slug == "game":
        url = lambda k: J.game_url(k, J.lang_for(k, lang))
    else:
        url = lambda k: "/" if k == "fr" and lang != "en" else base(k, J.lang_for(k, lang))
    if slug == "game/europe":  # même page pour tous les pays : on y choisit seulement la langue
        opts = "".join(f'<option value="{u}"{" selected" if l == lang else ""}>{NOM_LANGUE[l]}</option>' for l, u in alternates(c, slug))
        return f'<div class="w-tools"><select aria-label="{esc(L["lang"])}" onchange="location.href=this.value">{opts}</select></div>'
    opts = "".join(f'<option value="{url(k)}"{" selected" if k == c else ""}>{esc(J.country_name(k, lang))}</option>' for k in sorted(PAYS, key=lambda k: J.country_name(k, lang)))
    links = "".join(f'<a href="{u}" hreflang="{l}" lang="{l}">{NOM_LANGUE[l]}</a>' for l, u in alternates(c, slug) if l != lang)
    # valeur du pays affiché : l'adresse actuelle, pour ne pas quitter la page en la choisissant
    return f'<div class="w-tools"><select aria-label="{esc(L["country"])}" onchange="raCountry(this)">{opts}</select>{links}</div>'


def metas(c, lang, slug, title, desc):
    url, alts = base(c, lang) + (slug + "/" if slug else ""), alternates(c, slug)
    hreflang = "".join(f'<link rel="alternate" hreflang="{l}" href="{DOMAIN}{u}">\n' for l, u in alts) if len(alts) > 1 and slug not in ("legal-notice", "privacy") else ""
    return f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{DOMAIN}{url}">
{hreflang}<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{DOMAIN}{url}">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<meta name="theme-color" content="#24596e">
<link rel="icon" href="/icons/favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
"""


def footer(L):
    return f"""  <footer class="legal"><p>{L["legal"].format(osm=OSM)}</p>
  <p class="w-links"><a href="/en/legal-notice/">{L["notice"]}</a><a href="/en/privacy/">{L["privacy"]}</a><a href="#" onclick="window.googlefc=window.googlefc||{{}};googlefc.callbackQueue=googlefc.callbackQueue||[];googlefc.callbackQueue.push(function(){{googlefc.showRevocationMessage();}});return false;">{L["cookies"]}</a></p></footer>
"""


def page(c, lang, slug, title, desc, tagline, body, extra_l=None, ld=None, ad=True):
    L = T[lang]
    RA = {k: L[k] for k in ("report", "report_ph", "cancel", "send", "sending", "thanks", "err")} | {"pays": PAYS[c][1]} | (extra_l or {})
    top = G.TOP_AD_HTML.replace(">Publicité<", f">{esc(L['ad'])}<") if ad else ""
    lds = "".join(f'<script type="application/ld+json">{js(x)}</script>\n' for x in ld or [])
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{metas(c, lang, slug, title, desc)}<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {G.CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>window.RA_L={js(RA)};{COMMON_JS}</script>
{lds}<style>
{G.PAGE_CSS}
{G.THEME_CSS}{CSS}</style>
</head>
<body>
{G.SVG_DEFS}
{top}
<div class="hero">
  <div class="brand">
    <a href="{base(c, lang)}" aria-label="Rest'Autoroute" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div><p class="brand-name">Rest'<span>Autoroute</span></p><p class="tagline">{esc(tagline)}</p></div>
  </div>
  {switcher(c, lang, slug)}
</div>
<div class="page">
{body}
{footer(L)}</div>
</body>
</html>
"""


def nom_route(r, lang):
    """« 경부고속도로 » ou « E1 東名高速道路 » : le nom que les gens connaissent, quand il y en a un."""
    n = r.get("noms", {}).get(lang)
    if "zh-TW" in r.get("noms", {}) and r["ref"].isdigit():  # Taïwan, comme sur les panneaux : 國道1號, National Freeway 1
        if lang == "zh-TW": return f'國道{r["ref"]}號（{n}）'
        if lang == "en": return f'National Freeway {r["ref"]}' + (f" ({n})" if n else "")
    return r["ref"] if not n else n if lang == "ko" else f'{r["ref"]} {n}' if lang == "ja" else f'{r["ref"]} ({n})'


def area_name(L, a, ref):
    return (L is T["en"] and a.get("e")) or a["n"] or f"{L['area']} {ref}"


def card(L, a, ref):
    d = direction(L, a["d"])
    food = "".join(f'<span class="r-chip"><span class="icon-badge"><svg viewBox="0 0 24 24"><use href="#{KINDS[t]}"/></svg></span>{esc(n or L["generic"][t])}</span>' for n, t in a["f"])
    sv = "".join(f'<span class="service"><svg viewBox="0 0 24 24"><use href="#{ICONS[k]}"/></svg>{esc(L["sv"][k])}</span>' for k in a["s"])
    name = area_name(L, a, ref)
    return f"""    <div class="card w-card" id="{esc(a['id'].split('/')[-1])}" data-d="{esc(a['d'])}"><div class="card-head"><h3 class="aire-name">{esc(name)}</h3><p class="w-sub"><b>{esc(ref)}</b>{" · " + esc(d) if d else ""}</p></div>
      <div class="restaurants">{food}</div>{f'<div class="services">{sv}</div>' if sv else ""}
      <div class="w-foot"><a href="https://www.google.com/maps/search/?api=1&amp;query={a['lat']},{a['lng']}" target="_blank" rel="noopener">{L["maps"]} ↗</a><button type="button" data-aire="{esc(name)} ({esc(ref)})">{esc(L["report"])}</button></div></div>"""


def fit(prefix, names, limit):
    best = prefix
    for k in range(1, len(names) + 1):
        if "：" in prefix: t = prefix + "（" + "、".join(names[:k]) + "）"  # chinois
        else: t = prefix + (": " if ":" not in prefix else " (") + ", ".join(names[:k]) + ("" if ":" not in prefix else ")")
        if len(t) > limit:
            break
        best = t
    return best


def brands_of(routes):
    c = Counter()
    for r in routes:
        for a in r["areas"]:
            c.update(list(dict.fromkeys(f[0] for f in a["f"] if f[0])))  # dans l'ordre de la liste : titres stables d'une génération à l'autre
    return [b for b, _ in c.most_common()]


def route_page(c, lang, r, routes):
    L, where = T[lang], PAYS[c][3].get(lang) or PAYS[c][3]["en"]
    names = brands_of([r])
    nom = nom_route(r, lang)
    prefix = L["route_title"].format(ref=nom if lang != "en" else nom.split(" (")[0] if nom.startswith("National Freeway") else r["ref"])
    tip, h1, intro = "", L["route_h1"].format(ref=nom), L["route_intro"].format(ref=nom)
    if lang == "fr":
        a = V.article(r["ref"])
        prefix = f"Aires de {a} {where} : où manger".replace("de le ", "du ")
        h1, intro, tip = f"Où manger sur {a} {where} ?", V.fr(intro, r["ref"]).replace(", d'un bout", f" {where}, d'un bout"), V.conseils_html(c)
    # même langue dans plusieurs pays : le pays va dans le titre, sinon deux A1 auraient le même
    if lang == "en": prefix = prefix.replace(" services", " services " + PAYS[c][3]["en"], 1)
    elif lang != "fr" and c != J.home_country(lang): prefix += " " + PAYS[c][3][lang]
    title = fit(prefix, names, G.TITLE_MAX)
    k = len(names)
    listed = names or list(dict.fromkeys(L["generic"][t] for a in r["areas"] for _, t in a["f"]))
    while True:
        desc = L["route_desc"].format(ref=nom, c=where, names=", ".join(listed[:k] if names else listed))
        if lang == "fr": desc = V.fr(desc, r["ref"])
        if len(desc) <= G.DESC_MAX or k <= 1: break
        k -= 1
    dirs = list(dict.fromkeys(a["d"] for a in r["areas"] if a["d"]))
    chips = ""
    if len(dirs) > 1:
        chips = f'  <div class="w-dirs" role="group"><button type="button" aria-pressed="true" data-f="">{esc(L["every"])}</button>' + "".join(
            f'<button type="button" aria-pressed="false" data-f="{esc(d)}">{esc(direction(L, d))}</button>' for d in dirs) + "</div>\n"
    brand = f'  <h2>{esc(L["brands"])}</h2>\n  <p class="w-text">{esc(", ".join(names))}{"。" if lang == "ja" else "."}</p>\n' if names else ""
    others = "".join(f'<a class="chip" href="../{o["slug"]}/">{esc(nom_route(o, lang) if lang == "ko" else o["ref"])}</a>' for o in routes if o is not r)
    body = f"""  <p><a href="../" style="color:var(--gold);font-weight:600;">← {esc(L["all"])}</a></p>
  <h1 class="route-h1" style="font-size:20px !important;letter-spacing:.02em;text-transform:none;">{esc(h1)}</h1>
  <p class="w-note">{esc(intro)} {esc(L["count"].format(n=len(r["areas"])) + ("。" if lang == "ja" else ".")) if len(r["areas"]) > 1 else ""}</p>
{chips}  <div class="grid">
{chr(10).join(card(L, a, r["ref"]) for a in r["areas"])}
  </div>
{brand}{mcdo_lien(c, lang) if any(x is r for x, _ in mcdo([r])) else ""}{tip}  <p><a href="../game/" style="color:var(--gold);font-weight:600;">{esc(textes(lang)["Le jeu des aires d'autoroute"])} →</a></p>
  <h2>{esc(L["others"])}</h2>
  <div class="filters">{others}</div>
  <script>document.querySelectorAll('.w-dirs button').forEach(function(b){{b.addEventListener('click',function(){{var f=b.dataset.f;
    document.querySelectorAll('.w-dirs button').forEach(function(x){{x.setAttribute('aria-pressed',String(x===b))}});
    // une aire sans sens connu reste toujours affichée
    document.querySelectorAll('.w-card').forEach(function(k){{k.hidden=!!f&&!!k.dataset.d&&k.dataset.d!==f}})}})}});</script>"""
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": J.country_name(c, lang), "item": DOMAIN + base(c, lang)},
        {"@type": "ListItem", "position": 2, "name": r["ref"], "item": f"{DOMAIN}{base(c, lang)}{r['slug']}/"}]}]
    return page(c, lang, r["slug"], title, desc, L["home_title"].format(c=where), body, ld=ld)


# Page « McDonald's sur l'autoroute », seulement là où il y en a assez pour une vraie page (ailleurs, elle répéterait les pages d'autoroute).
MCDO_PAYS = ("us", "de", "pl", "au", "uk", "it")
MCDO_T = {
    "en": {"title": "McDonald's at motorway services {c}", "h1": "Where is the McDonald's on the motorway {c}?",
           "intro": "{n} service areas with a McDonald's on {m} motorways {c}, motorway by motorway, from one end to the other.",
           "desc": "McDonald's at motorway services {c}: {n} service areas on {m} motorways ({refs}), with direction of travel and the other restaurants.",
           "faq": [("How many motorway services have a McDonald's {c}?", "Rest'Autoroute lists {n} service areas with a McDonald's on {m} motorways {c}."),
                   ("Is the McDonald's on both sides of the motorway?", "Not always. Each service area shows its direction of travel when it is known: check it before you leave the motorway.")]},
    "de": {"title": "McDonald's an der Autobahn {c}: alle Raststätten", "h1": "Wo gibt es McDonald's an der Autobahn {c}?",
           "intro": "{n} Raststätten und Autohöfe mit McDonald's an {m} Autobahnen {c}, Autobahn für Autobahn, von einem Ende zum anderen.",
           "desc": "McDonald's an der Autobahn {c}: {n} Raststätten an {m} Autobahnen ({refs}), mit Fahrtrichtung und weiteren Restaurants.",
           "faq": [("Wie viele Raststätten mit McDonald's gibt es {c}?", "Rest'Autoroute listet {n} Raststätten und Autohöfe mit McDonald's an {m} Autobahnen {c}."),
                   ("Gibt es den McDonald's auf beiden Seiten der Autobahn?", "Nicht immer. Bei jeder Raststätte steht die Fahrtrichtung, wenn sie bekannt ist: Prüfen Sie sie, bevor Sie abfahren.")]},
    "pl": {"title": "McDonald's przy autostradzie {c}: wszystkie MOP-y", "h1": "Gdzie jest McDonald's przy autostradzie {c}?",
           "intro": "Wszystkie MOP-y z McDonald's {c} ({n}) przy {m} autostradach i drogach ekspresowych, droga po drodze, od jednego końca do drugiego.",
           "desc": "Wszystkie MOP-y z McDonald's {c} ({n}) przy {m} drogach: {refs}. Kierunek jazdy i inne restauracje.",
           "faq": [("Ile MOP-ów z McDonald's jest {c}?", "Rest'Autoroute wymienia wszystkie MOP-y z McDonald's {c}: jest ich {n}, przy {m} drogach."),
                   ("Czy McDonald's jest po obu stronach drogi?", "Nie zawsze. Przy każdym MOP-ie podajemy kierunek jazdy, jeśli jest znany: sprawdź go przed zjazdem.")]},
    "it": {"title": "McDonald's in autostrada {c}: tutte le aree di servizio", "h1": "Dove trovare McDonald's in autostrada {c}?",
           "intro": "{n} aree di servizio con McDonald's su {m} autostrade {c}, autostrada per autostrada, da un capo all'altro.",
           "desc": "McDonald's in autostrada {c}: {n} aree di servizio su {m} autostrade ({refs}), con direzione di marcia e altri ristoranti.",
           "faq": [("Quante aree di servizio con McDonald's ci sono {c}?", "Rest'Autoroute ne elenca {n} su {m} autostrade {c}."),
                   ("Il McDonald's c'è su entrambi i lati dell'autostrada?", "Non sempre. Per ogni area indichiamo la direzione di marcia quando è nota: controllala prima di uscire.")]},
    "fr": {"title": "McDonald's sur l'autoroute {c} : toutes les aires", "h1": "Où trouver un McDonald's sur l'autoroute {c} ?",
           "intro": "{n} aires avec un McDonald's sur {m} autoroutes {c}, autoroute par autoroute, d'un bout à l'autre.",
           "desc": "McDonald's sur l'autoroute {c} : {n} aires sur {m} autoroutes ({refs}), avec le sens de circulation et les autres restaurants.",
           "faq": [("Combien d'aires avec un McDonald's y a-t-il {c} ?", "Rest'Autoroute en recense {n} sur {m} autoroutes {c}."),
                   ("Le McDonald's est-il des deux côtés de l'autoroute ?", "Pas toujours. Chaque aire indique son sens de circulation quand il est connu : vérifiez-le avant de sortir de l'autoroute.")]},
}


def mcdo(routes):
    """[(autoroute, [aires avec un McDonald's])], les autoroutes les plus fournies d'abord."""
    out = [(r, [a for a in r["areas"] if any(n.startswith(tuple(J.MCDO)) for n, _ in a["f"])]) for r in routes]
    return sorted([x for x in out if x[1]], key=lambda x: -len(x[1]))


def mcdo_page(c, lang, routes):
    L, M, where = T[lang], MCDO_T[lang], PAYS[c][3].get(lang) or PAYS[c][3]["en"]
    groups = mcdo(routes)
    n, m = sum(len(l) for _, l in groups), len(groups)
    f = lambda t: t.format(c=where, n=n, m=m, refs=", ".join(r["ref"] for r, _ in groups[:4]))
    faq = [(f(q), f(a)) for q, a in M["faq"]]
    blocks = "".join(f"""  <h2><a href="../{r['slug']}/" style="color:inherit;">{esc(nom_route(r, lang))}</a> <small style="color:var(--muted);font-weight:400;">· {len(l)}</small></h2>
  <div class="grid">
{chr(10).join(card(L, a, r["ref"]) for a in l)}
  </div>
""" for r, l in groups)
    body = f"""  <p><a href="../" style="color:var(--gold);font-weight:600;">← {esc(L["all"])}</a></p>
  <h1 class="route-h1" style="font-size:20px !important;letter-spacing:.02em;text-transform:none;">{esc(f(M["h1"]))}</h1>
  <p class="w-note">{esc(f(M["intro"]))}</p>
{blocks}  <h2>{esc(L["faq"])}</h2>
  <div class="faq">{"".join(f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq)}</div>
  <p><a href="../game/" style="color:var(--gold);font-weight:600;">{esc(textes(lang)["Le jeu des aires d'autoroute"])} →</a></p>"""
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": J.country_name(c, lang), "item": DOMAIN + base(c, lang)},
        {"@type": "ListItem", "position": 2, "name": "McDonald's", "item": f"{DOMAIN}{base(c, lang)}mcdonalds/"}]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    return page(c, lang, "mcdonalds", f(M["title"]), f(M["desc"]), L["home_title"].format(c=where), body, ld=ld)


def mcdo_lien(c, lang):
    if c not in MCDO_PAYS: return ""
    where = PAYS[c][3].get(lang) or PAYS[c][3]["en"]
    return f'  <p><a href="{base(c, lang)}mcdonalds/" style="color:var(--gold);font-weight:600;">{esc(MCDO_T[lang]["title"].format(c=where))} →</a></p>\n'


def home_page(c, lang, routes, axes):
    """La page française, traduite : voir accueil.py."""
    L, W, where = T[lang], mots(lang), PAYS[c][3].get(lang) or PAYS[c][3]["en"]
    title, desc = L["home_title"].format(c=where), L["home_desc"].format(c=where)
    if len(title) + 17 <= G.TITLE_MAX: title += " | Rest'Autoroute"
    tiles = "".join(f'<a href="{r["slug"]}/"><b{' style="font-size:14px"' if len(r["ref"]) > 12 else ''}>{esc(r["ref"])}</b><small>{esc(r["noms"][lang]) + " · " if r.get("noms", {}).get(lang) else ""}{esc(L["count"].format(n=len(r["areas"]))) if len(r["areas"]) > 1 else esc(L["area"]) + ": 1"}</small></a>' for r in routes)
    faq = "".join(f'<details class="faq-item"><summary>{esc(L["q" + i])}</summary><p>{esc(L["a" + i])}</p></details>' for i in "123")
    note = "    " + switcher(c, lang, "")
    head = (f'<html lang="{lang}">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n' + metas(c, lang, "", title, desc)
            + f"<script>{RA_COUNTRY}</script>\n")
    extra = f"""  <h2 id="motorways" class="w-h2">{esc(L["h1"].format(c=where))}</h2>
  <div class="w-routes">{tiles}</div>
{mcdo_lien(c, lang)}{V.conseils_html(c) if lang == "fr" else ""}  <h2 class="w-h2">{esc(L["faq"])}</h2>
  <div class="faq">{faq}</div>
"""
    h = A.render(HOME_SRC, c, lang, L, A.route_data(c, lang, routes, axes, area_name, L, lambda r: nom_route(r, lang)), head, note, J.tabs(c, lang, "home", ""), extra,
                 footer(L).replace("<footer class=\"legal\">", f'<footer class="legal"><p>{esc(W["pied"])}</p>'), esc(L["ad"]), brands_of(routes)[:3])
    i = h.rindex("</style>", 0, h.index('<div class="hero">'))
    return h[:i] + HOME_CSS + h[i:]


def game_page(c, lang, routes):
    L, (title, desc) = T[lang], SEO[lang]
    where = PAYS[c][3].get(lang) or PAYS[c][3]["en"]
    aires = []
    for r in routes:
        for a in r["areas"]:
            food = list(dict.fromkeys(n or L["generic"][t] for n, t in a["f"]))
            name = area_name(L, a, r["ref"])
            if not a["n"]:
                name += f" ({food[0]})"  # plusieurs aires sans nom sur la même autoroute : le restaurant les distingue
            aires.append([a["id"], r["ref"], name, a["lat"], a["lng"], direction(L, a["d"]), food, int(any(t == "pizza" for _, t in a["f"]))])
    body = (f'  <h1 class="route-h1" style="font-size:16px !important;letter-spacing:.02em;text-transform:none;">{esc(textes(lang)["Le jeu des aires d\'autoroute"])}</h1>\n'
            '  <div class="static-text">\n' + J.body(c, lang, aires, G.CLASSEMENT_URL, L["generic"].values(), selector="<!--OUTILS-->", home=base(c, lang)) + "\n  </div>")
    # Pas de bannière ici, comme dans le jeu français : des boutons collés à une annonce provoquent des clics involontaires.
    h = page(c, lang, "game", title.format(c=where, n=len(aires)), desc.format(c=where), L["home_title"].format(c=where), body, ad=False)
    return game_shell(h, L)


def game_shell(h, L):
    """Habillage noir et or, fenêtre de message traduite, installation sur le téléphone."""
    tools = re.search(r'<div class="w-tools">.*?</div>', h)[0]  # choix du pays et de la langue : sous les onglets, comme en France
    h = h.replace(tools, "", 1).replace("<!--OUTILS-->", tools.replace("w-tools", "w-tools j-tools", 1), 1)
    widgets = G.WIDGETS_JS
    for fr, k in (('">Annuler<', "cancel"), ('">Envoyer<', "send"), ('"Envoyer"', "send"), ('"Envoi..."', "sending"), ('"Merci, c\'est bien reçu ✓"', "thanks"), ('"Erreur d\'envoi, réessayez."', "err")):
        assert fr in widgets, fr
        widgets = widgets.replace(fr, f'">{esc(L[k])}<' if fr[0:2] == '">' else js(L[k]))
    h = h.replace(G.THEME_CSS, G.GAME_THEME_CSS, 1).replace('content="#24596e"', 'content="#0d0e10"', 1)
    return h.replace("</head>", f'<link rel="manifest" href="manifest.webmanifest">\n<script>{widgets}</script>\n</head>', 1)


def europe_page(lang):
    """Autoroutes d'Europe : une page par langue."""
    auto = {k: v for k, v in J.autoroutes().items() if k not in (*HORS_EUROPE, "ma")}  # le Maroc est jouable, mais n'est pas compté parmi les pays d'Europe
    n, p = sum(map(len, auto.values())), len(auto)
    title, desc = SEO_EUROPE[lang][0], SEO_EUROPE[lang][1].format(n=n, p=p)
    h1 = textes(lang).get("Autoroutes d'Europe", "Autoroutes d'Europe")
    c = J.home_country(lang)
    if lang == "fr":
        opts = "".join(f'<option value="{u}"{" selected" if l == lang else ""}>{NOM_LANGUE[l]}</option>' for l, u in alternates("fr", "game/europe"))
        sel = f'<select class="j-pays" aria-label="Langue" onchange="location.href=this.value">{opts}</select>'
        h = G.render_static_page("jeu/europe", title, desc, h1, J.body("eu", "fr", [], G.CLASSEMENT_URL, selector=sel, home="/"))
        h = h.replace('href="../', 'href="/')
        links = "".join(f'<link rel="alternate" hreflang="{l}" href="{DOMAIN}{u}">\n' for l, u in alternates("fr", "game/europe"))
        return h.replace(G.THEME_CSS, G.GAME_THEME_CSS, 1).replace("</head>", links + '<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">\n<meta name="theme-color" content="#0d0e10">\n' + f"<script>{G.WIDGETS_JS}</script>\n</head>", 1)
    L = T[lang]
    body = (f'  <h1 class="route-h1" style="font-size:16px !important;letter-spacing:.02em;text-transform:none;">{esc(h1)}</h1>\n'
            '  <div class="static-text">\n' + J.body("eu", lang, [], G.CLASSEMENT_URL, selector="<!--OUTILS-->", home=base(c, lang)) + "\n  </div>")
    return game_shell(page(c, lang, "game/europe", title, desc, h1, body, ad=False), L)


def manifest(c, lang):
    m = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
    name = textes(lang)["Le jeu des aires d'autoroute"]
    m |= {"name": name, "short_name": "Rest'Autoroute", "description": SEO[lang][1].format(c=PAYS[c][3].get(lang) or PAYS[c][3]["en"]), "lang": lang,
          "id": J.game_url(c, lang), "start_url": J.game_url(c, lang), "scope": "/", "background_color": "#0d0e10", "theme_color": "#0d0e10"}
    for i in m["icons"]: i["src"] = "/" + i["src"].lstrip("./")
    return json.dumps(m, ensure_ascii=False, indent=1)


def legal_pages(ed):
    e = lambda k: ed.get(k, "")
    notice = f"""  <div class="w-text"><h1 class="route-h1">Legal notice</h1>
  <h2>Publisher</h2><p>restautoroute.fr is published by {e('nom')}, {e('statut')}.<br>Address: {e('adresse')}<br>SIRET (French business number): {e('siret')}<br>E-mail: {e('email')} · Phone: {e('telephone')}</p>
  <p>Publication director: {e('directeur_publication')}.</p>
  <h2>Hosting</h2><p>GitHub Pages, a service of GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, United States (github.com).</p>
  <h2>Content and liability</h2><p>Outside France, information about service areas comes from OpenStreetMap and from user reports. It is given for guidance only and may be incomplete or out of date. Distances are approximate. The site does not replace road signs: never use it while driving.</p>
  <h2>Intellectual property</h2><p>Brand names belong to their respective owners and are mentioned for information only. Map data © OpenStreetMap contributors (ODbL licence).</p>
  <p>French version: <a href="/mentions-legales/">mentions légales</a>.</p></div>"""
    privacy = f"""  <div class="w-text"><h1 class="route-h1">Privacy policy</h1>
  <p>This page explains which data is processed when you use restautoroute.fr, and why. Data controller: {e('nom')} ({e('email')}). No account is required.</p>
  <h2>Audience measurement (Google Analytics)</h2><p>With your consent, we use Google Analytics 4 (Google Ireland Ltd.) to measure traffic and the use of features. Cookies are set only if you accept. Data is kept for 14 months.</p><p>We also use Cloudflare Web Analytics (Cloudflare, Inc.) to count visits, without cookies and without following visitors from page to page: only overall figures are kept (page views, country, device type).</p>
  <h2>Advertising (Google AdSense)</h2><p>The site is funded by Google AdSense. With your consent, Google and its partners use cookies to show personalised ads and measure their performance. Without consent, non-personalised ads may be shown. See <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow">how Google uses data from partner sites</a>.</p>
  <h2>Your consent</h2><p>On your first visit, a message lets you accept, refuse or customise these cookies. You can change your mind at any time with “Manage cookies” at the bottom of each page.</p>
  <h2>Location</h2><p>If you search for services near you, your browser asks for permission. Your position is used on your device only and is not sent to us.</p>
  <h2>Country selection</h2><p>On the French home page, your device's time zone is read in your browser to open the version for the country you are in. It is not sent to us. If you choose France yourself, that choice is stored in your browser.</p>
  <h2>Error reports</h2><p>Reports are sent through Formspree (Formspree, Inc., United States): your message, the service area and the page. Please do not include personal data.</p>
  <h2>Fonts</h2><p>Fonts are loaded from Google Fonts, which sends your IP address to Google.</p>
  <h2>Transfers outside the European Union</h2><p>Some providers (Google, Formspree, GitHub, Cloudflare) may process data in the United States, under the Data Privacy Framework or standard contractual clauses.</p>
  <h2>Your rights</h2><p>You can ask to access, correct, erase or restrict your data, or object to its use: {e('email')}. You can also contact the French authority (CNIL, cnil.fr) or the data protection authority of your country.</p>
  <h2>Game and leaderboard</h2><p>In the game, your position is only used on your device, to check that you are at a service area or driving on a motorway. It is not sent to us. During a trip, your phone downloads the motorway map of the surrounding area (a square about 100 km wide) and does the comparison itself; your route is not recorded. Your progress is stored in your browser, without an account. If you accepted audience measurement, Google Analytics counts check-ins, without the name of the place.</p>
  <p>The leaderboard is optional. If you join, your nickname, score and numbers of service areas and motorways are public. To calculate the score, the lists of your service areas, motorways, rare cards and badges, the random code used to draw your cards and your correction codes are sent to our server, hosted by Cloudflare (Cloudflare, Inc., United States; database in the European Union), and are not kept. Your IP address is used there to limit abuse and is not stored by us. “Leave the leaderboard” deletes your nickname and score immediately.</p>
  <p>French version: <a href="/confidentialite/">politique de confidentialité</a>.</p></div>"""
    for slug, title, body in (("legal-notice", "Legal notice", notice), ("privacy", "Privacy policy", privacy)):
        h = page("fr", "en", slug, f"{title} | Rest'Autoroute", f"{title} of Rest'Autoroute, the guide to motorway services with restaurants.", title, body, ad=False)
        fr = {"legal-notice": "/mentions-legales/", "privacy": "/confidentialite/"}[slug]
        yield slug, h.replace(f"/aires/{slug}/", fr)


# En Amérique du Nord et en Australie, on dit « highway » (ou freeway) : « motorway » est britannique.
HIGHWAY = ("us", "ca", "au", "za", "my", "ph", "th")


def highway(text):
    keep = re.compile(r"(Motorways of Europe|motorways of Europe|Motorways in \d+ countries|motorways, all countries)")
    parts = keep.split(text)
    for i in range(0, len(parts), 2):
        t = parts[i]
        for a, b in (("Motorway services", "Highway service areas"), ("motorway services", "highway service areas"), ("motorway service area", "highway service area"),
                     ("Motorway", "Highway"), ("motorway", "highway")):
            t = re.sub(r"(?<![\w/.-])" + a, b, t)
        parts[i] = t
    return "".join(parts)


# Mots que les gens emploient vraiment dans certains pays (pays, langue) : remplacements appliqués aux pages, sauf dans les noms
# d'aires, d'enseignes et d'autoroutes. États-Unis : « rest stops » et « travel centers » ; Malaisie : « R&R » ; Philippines :
# « expressway » ; Argentine : « paradores » sur la « ruta » ; Chili : « servicentros » ; Québec : « aires de service ».
_AIRES_EN = [("a highway service area", "{a1}"), ("a service area", "{a1}"), ("Highway service areas", "{P}"), ("highway service areas", "{p}"),
             ("highway service area", "{s}"), ("Service areas", "{P}"), ("service areas", "{p}"), ("Service area", "{S}"), ("service area", "{s}"),
             ("Find services", "Find {p}"), ("Services on my route", "{P} on my route"), ("services in the", "{p} in the"), ("services in Malaysia", "{p} in Malaysia"),
             (": services with restaurants", ": {p} with restaurants"), (r"Services(?= [A-Z]{1,3}-?\d)", "{S}")]
_ES_RUTA = [("una autopista o autovía", "una ruta"), ("autopistas", "rutas"), ("Autopistas", "Rutas"), ("autopista", "ruta"), ("Autopista", "Ruta")]
VOCAB = {
    ("us", "en"): [("Highway service areas with restaurants", "Rest stops and travel centers with restaurants")]
                  + [(a, b.format(a1="a rest stop", P="Rest stops", p="rest stops", S="Rest stop", s="rest stop")) for a, b in _AIRES_EN],
    ("my", "en"): [("Highway service areas with restaurants", "Highway R&Rs with restaurants")]
                  + [(a, b.format(a1="an R&R", P="R&Rs", p="R&Rs", S="R&R", s="R&R")) for a, b in _AIRES_EN],
    ("ph", "en"): [("Highway service areas with restaurants", "Expressway rest stops with restaurants")]
                  + [(a, b.format(a1="a rest stop", P="Rest stops", p="rest stops", S="Rest stop", s="rest stop")) for a, b in _AIRES_EN]
                  + [("a highway", "an expressway"), ("Highways", "Expressways"), ("highways", "expressways"), ("Highway", "Expressway"), ("highway", "expressway")],
    ("ar", "es"): [("Áreas de servicio con restaurante", "Paradores y áreas de servicio con restaurante"),
                   ("(?<!y )áreas de servicio con restaurante", "paradores y áreas de servicio con restaurante")] + _ES_RUTA,
    ("cl", "es"): [("Áreas de servicio con restaurante", "Servicentros y áreas de servicio con restaurante"),
                   ("(?<!y )áreas de servicio con restaurante", "servicentros y áreas de servicio con restaurante")] + _ES_RUTA,
    ("ca", "fr"): [(r"([Aa]ire)(s?) d(?:'|&#x27;|’)autoroute", r"\1\2 de service")],
}
_GARDE = {}


def vocabulaire(c, lang, text):
    regles = VOCAB.get((c, lang))
    if not regles: return text
    if c not in _GARDE:  # noms à ne pas toucher, et jeux d'Europe
        d = json.loads((HERE / "data" / f"{c}.json").read_text(encoding="utf-8"))
        noms = {x for r in d for a in r["areas"] for x in [a["n"], a.get("e", "")] + [f[0] for f in a["f"]] + list(r.get("noms", {}).values())}
        noms = sorted((n for n in noms if n and any(re.search(p, n) for p, _ in regles)), key=len, reverse=True)
        noms += ["Autopistas de Europa", "autopistas de Europa", "Motorways of Europe", "motorways of Europe", "Highways of Europe", "highways of Europe"]
        _GARDE[c] = re.compile("(" + "|".join(re.escape(n) for n in noms) + ")")
    parts = _GARDE[c].split(text)
    for i in range(0, len(parts), 2):
        for a, b in regles:
            parts[i] = re.sub(("" if a[0] in ": " else r"(?<![\w.\"'/#-])") + a + r"(?![\w\"'-])", b, parts[i])
    return "".join(parts)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    rel = path.resolve().relative_to(ROOT.resolve()).parts if path.resolve().is_relative_to(ROOT.resolve()) else ()
    if rel and rel[0] in HIGHWAY and '<html lang="en"' in text: text = highway(text)
    if rel and path.name == "index.html" and (m := re.search(r'<html lang="([\w-]+)"', text)): text = vocabulaire(rel[0], m[1], text)
    if path.name == "index.html": text = partage.ajouter(text, re.search(r'<html lang="([\w-]+)"', text)[1])
    if path.name == "index.html" and '<html lang="ko"' in text: text = text.replace("</head>", "<style>body{word-break:keep-all;overflow-wrap:anywhere}</style>\n</head>", 1)  # le coréen se coupe entre les mots
    path.write_text(text, encoding="utf-8")


def accueil_francais():
    """Dans index.html : redirection selon le fuseau horaire, et liens vers les autres pays."""
    p = ROOT / "index.html"; s = p.read_text(encoding="utf-8")
    zones = {z: [c, *[l for l in langues_de(c) if l != "en" or PAYS[c][0] == "en"]] for c in PAYS if c != "fr" for z in PAYS[c][2]}
    links = " · ".join(f'<a href="{base(c, J.lang_for(c, "fr"))}" hreflang="{J.lang_for(c, "fr")}">{J.country_name(c, "fr")}</a>' for c in sorted(PAYS, key=lambda c: J.country_name(c, "fr").replace("É", "E")) if c != "fr")
    s, d = re.subn(r"var DIRECTIONS = \{.*?\};", lambda _: "var DIRECTIONS = " + js(G.DIRECTIONS) + ";", s); assert d == 1
    s, a = re.subn(r"var p = \{.*?\}\[tz\];", lambda _: "var p = " + js(zones) + "[tz];", s)
    s, b = re.subn(r"<!--PAYS-->.*?<!--/PAYS-->", lambda _: f"<!--PAYS-->Autres pays : {links}<!--/PAYS-->", s)
    assert a == b == 1
    write(p, s)


def en_anglais(c, routes):
    """Pages en anglais du Japon et de la Corée : enseignes en alphabet latin quand leur nom anglais est connu."""
    f = HERE / "data" / f"enseignes_{c}.json"
    if not f.exists(): return routes
    noms = json.loads(f.read_text(encoding="utf-8"))
    return [r | {"areas": [a | {"f": [[noms.get(n, n), t] for n, t in a["f"]]} for a in r["areas"]]} for r in routes]


def main():
    accueil_francais()
    axes = json.loads((HERE / "data" / "axes.json").read_text(encoding="utf-8"))
    urls = []
    for c in PAYS:
        f = HERE / "data" / f"{c}.json"
        if c != "fr" and not f.exists():
            print(c, ": pas de données, ignoré"); continue
        routes = france() if c == "fr" else json.loads(f.read_text(encoding="utf-8"))
        top = ROOT / ("en" if c == "fr" else c)
        if top.exists():
            shutil.rmtree(top)  # dossier entièrement généré ici
        write(top / "data.json", js([[r["ref"], r["slug"], a["n"], a["lat"], a["lng"], a["d"], a["f"], a["s"], a.get("e", "")] for r in routes for a in r["areas"]]))
        if c != "fr":  # listes lues par le serveur du classement
            write(top / "game" / "aires.json", js({r["slug"]: [a["id"] for a in r["areas"]] for r in routes}))
            if c in LIGNES: write(top / "game" / "lignes.json", json.dumps(LIGNES[c], separators=(",", ":")))
        langs = langues_de(c)
        locales = routes
        for lang in langs:
            b = base(c, lang); d = ROOT / b.strip("/")
            routes = en_anglais(c, locales) if lang == "en" else locales
            write(d / "index.html", home_page(c, lang, routes, axes.get(c))); urls.append(b)
            write(d / "game" / "index.html", game_page(c, lang, routes)); urls.append(f"{b}game/")
            write(d / "game" / "manifest.webmanifest", manifest(c, lang))
            for r in routes:
                write(d / r["slug"] / "index.html", route_page(c, lang, r, routes)); urls.append(f"{b}{r['slug']}/")
            if c in MCDO_PAYS:
                write(d / "mcdonalds" / "index.html", mcdo_page(c, lang, routes)); urls.append(f"{b}mcdonalds/")
        print(c, langs, len(routes), "autoroutes,", sum(len(r["areas"]) for r in routes), "aires")
    for slug, h in legal_pages(G.load_editeur()):
        write(ROOT / "en" / slug / "index.html", h); urls.append(f"/en/{slug}/")
    write(ROOT / "jeu" / "autoroutes.json", js(J.autoroutes()))
    # nombre d'aires par enseigne, pour les points des badges « toutes les aires avec… » (lu par le serveur du classement)
    enseignes = {}
    for c in PAYS:
        if c != "fr" and not (HERE / "data" / f"{c}.json").exists(): continue
        h = (ROOT / J.game_url(c, langues_de(c)[0] if c != "fr" else "fr").strip("/") / "index.html").read_text(encoding="utf-8")
        aires = json.loads(re.search(r"AIRES = (\[.*?\])\.map", h)[1])
        enseignes[c] = {k: sum(any(r.startswith(tuple(m)) for r in a[6]) for a in aires) for k, m in (("mcdo", J.MCDO), ("bk", J.BK))} | {"pizza": sum(1 for a in aires if a[7])}
    write(ROOT / "jeu" / "badges.json", js(enseignes))
    for lang in J.europe_langs():
        u = J.europe_url(lang); d = ROOT / u.strip("/")
        write(d / "index.html", europe_page(lang)); urls.append(u)
        m = json.loads(manifest("fr", "en")) | {"lang": lang}
        name = textes(lang).get("Autoroutes d'Europe", "Autoroutes d'Europe")
        write(d / "manifest.webmanifest", json.dumps(m | {"name": name, "short_name": name, "description": SEO_EUROPE[lang][0], "id": u, "start_url": u}, ensure_ascii=False, indent=1))
    write(ROOT / "sitemap-pays.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{DOMAIN}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(len(urls), "pages")


if __name__ == "__main__":
    main()
