#!/usr/bin/env python3
"""Generate static, indexable per-route landing pages from the ROUTES data
embedded in index.html, plus a hub page, per-aire pages, sitemap.xml and
robots.txt.

Reuses the main app's design system (colors, cards, icons) so these pages
read as the same product, not a separate SEO bolt-on.

Run from anywhere: python3 scripts/generate_seo_pages.py
"""
import json
import os
import re
import shutil
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import jeu_page  # noqa: E402
import partage  # noqa: E402
import voyageurs  # noqa: E402
import extras_aires as ex  # noqa: E402
import pages_route as pr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = ROOT / "index.html"
DOMAIN = "https://restautoroute.fr"
GEOCODE_CACHE_PATH = ROOT / "scripts" / "geocode_cache.json"
EV_CACHE_PATH = ROOT / "scripts" / "ev_cache.json"
# Nominatim exige un User-Agent identifiable. Le contact n'est pas versionné :
# définir RESTAUTOROUTE_UA (ex. "RestAutorouteBot/1.0 (contact: ...)") pour le
# préciser. Si le cache couvre toutes les aires, aucune requête n'est faite.
NOMINATIM_UA = os.environ.get("RESTAUTOROUTE_UA", "RestAutorouteBot/1.0 (+https://restautoroute.fr)")
FORMSPREE_URL = "https://formspree.io/f/xdenkryr"

# Only enseignes with at least this many aires (after grouping sub-formats
# into their parent brand) get their own /restaurants/{slug}/ pages — below
# that, a page would be too thin to be worth indexing.
MIN_BRAND_AIRES = 3

# Sub-formats of the same enseigne, grouped under the parent brand for the
# /restaurants/ pages (the aire cards still show the exact original name).
BRAND_PARENT_ALIASES = {
    "paul le café": "paul",
    "l'arche cafétéria": "l'arche",
    "l'arche comptoir": "l'arche",
    "cafétéria l'arche": "l'arche",
    "brioche dorée grill": "brioche dorée",
}
# For merged parent brands, use the plain parent name rather than whichever
# sub-format happens to be the most frequent raw spelling.
BRAND_CANONICAL_NAMES = {
    "paul": "Paul",
    "l'arche": "L'Arche",
    "brioche dorée": "Brioche Dorée",
}

# Signalement d'erreur (avec description) + sondage « site utile ? » (avec
# explication possible sur « Non »). Source unique partagée avec index.html.
WIDGETS_JS = (ROOT / "scripts" / "widgets.js").read_text(encoding="utf-8").replace("__FORMSPREE_URL__", FORMSPREE_URL)

WIDGETS_CSS = """
  .report-btn {
    -webkit-appearance: none; appearance: none; background: none; border: none;
    font-family: inherit; font-size: 11px; color: var(--text-dim); cursor: pointer;
    display: flex; align-items: center; gap: 5px; text-align: left;
    padding: 0 16px 12px; margin: -4px 0 0;
  }
  .report-btn:hover:not(:disabled) { color: var(--sign-blue); }
  .report-btn:disabled { cursor: default; opacity: 0.75; }

  .feedback-widget {
    max-width: 1180px; margin: 28px auto 0; padding: 16px 20px; border-top: 1px solid var(--line);
    display: flex; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--text-dim);
  }
  .feedback-btn {
    -webkit-appearance: none; appearance: none; cursor: pointer; font-family: inherit; font-size: 13px;
    padding: 6px 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface-1); color: var(--text);
  }
  .feedback-btn:hover:not(:disabled) { border-color: var(--sign-blue); color: var(--sign-blue); }
  .feedback-btn:disabled { opacity: 0.6; cursor: default; }
  .feedback-thanks { font-weight: 600; color: var(--sign-blue); }
"""

# Consent Mode v2 : tout est refusé par défaut. Le message de consentement
# AdSense (CMP certifiée Google, à publier dans AdSense > Confidentialité et
# messages) met à jour ces valeurs quand le visiteur accepte.
CONSENT_JS = (
    "gtag('consent', 'default', {ad_storage: 'denied', ad_user_data: 'denied', "
    "ad_personalization: 'denied', analytics_storage: 'denied', wait_for_update: 500});"
)

# Liens légaux ajoutés en bas de chaque page. « Gérer les cookies » rouvre le
# message de consentement de Google.
LEGAL_LINKS_HTML = (
    '<p class="legal-links"><a href="/mentions-legales/">Mentions légales</a> · '
    '<a href="/confidentialite/">Confidentialité</a> · '
    '<a href="#" onclick="window.googlefc=window.googlefc||{};'
    'googlefc.callbackQueue=googlefc.callbackQueue||[];'
    'googlefc.callbackQueue.push(function(){googlefc.showRevocationMessage();});return false;">'
    'Gérer les cookies</a> · <a href="/en/" hreflang="en" lang="en">English</a></p>'
)

# Adresse du serveur du classement (voir serveur-classement/LISEZMOI.md). Vide : classement masqué dans le jeu.
CLASSEMENT_URL = "https://restautoroute-classement.restautoroute.workers.dev"

EDITEUR_PATH = ROOT / "scripts" / "editeur.json"

# Bannière AdSense en haut de page (absente des pages légales).
TOP_AD_HTML = (ROOT / "scripts" / "top_ad.html").read_text(encoding="utf-8").rstrip("\n")

FEEDBACK_WIDGET_HTML = """
  <div class="feedback-widget">
    <span class="feedback-q">Ce site vous a-t-il été utile ?</span>
    <button class="feedback-btn" type="button" data-val="Oui" onclick="sendFeedback(this)">👍 Oui</button>
    <button class="feedback-btn" type="button" data-val="Non" onclick="sendFeedback(this)">👎 Non</button>
    <span class="feedback-thanks" hidden></span>
  </div>
"""

CUISINE = {
    "burger": ("Burger", "i-burger"),
    "bakery": ("Boulangerie", "i-bakery"),
    "pizza": ("Pizza", "i-pizza"),
    "coffee": ("Café", "i-coffee"),
    "self": ("Self-service", "i-self"),
    "veggie": ("Bio / Veggie", "i-veggie"),
}
SERVICES = {
    "fuel": ("Carburant", "i-fuel"),
    "wc": ("Toilettes", "i-wc"),
    "shop": ("Boutique", "i-shop"),
    "playground": ("Aire de jeux", "i-play"),
    "ev": ("Borne électrique", "i-ev"),
}


def load_routes():
    html = INDEX_HTML.read_text(encoding="utf-8")
    start = html.index("var ROUTES = ") + len("var ROUTES = ")
    end = html.index("\n  var ", start)
    snippet = html[start:end].rstrip().rstrip(";")
    return json.loads(snippet)


def slugify(name):
    name = name.replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae")
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    n = re.sub(r"[^a-zA-Z0-9]+", "-", n).strip("-").lower()
    return n or "aire"


def assign_slugs(route):
    seen = {}
    for aire in route["aires"]:
        base = slugify(aire["name"])
        if base in seen:
            seen[base] += 1
            aire["_slug"] = f"{base}-{seen[base]}"
        else:
            seen[base] = 1
            aire["_slug"] = base


def load_geocode_cache():
    if GEOCODE_CACHE_PATH.exists():
        return json.loads(GEOCODE_CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_geocode_cache(cache):
    GEOCODE_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def geocode(lat, lng, cache):
    key = f"{lat:.5f},{lng:.5f}"
    if key in cache:
        return cache[key]
    url = (
        "https://nominatim.openstreetmap.org/reverse?"
        + urllib.parse.urlencode({"lat": lat, "lon": lng, "format": "jsonv2", "zoom": 14, "accept-language": "fr"})
    )
    req = urllib.request.Request(url, headers={"User-Agent": NOMINATIM_UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        addr = data.get("address", {})
        commune = addr.get("village") or addr.get("town") or addr.get("city") or addr.get("hamlet") or addr.get("municipality")
        department = addr.get("state_district") or addr.get("county")
        town = addr.get("municipality")
        if town == commune:
            town = None
        result = {"commune": commune, "department": department, "town": town}
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        result = {"commune": None, "department": None, "town": None}
    cache[key] = result
    time.sleep(1.1)
    return result


def fmt_pk(pk):
    s = f"{pk:.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    return s.replace(".", ",")


def maps_link(name, route_id):
    q = urllib.parse.quote(f"{name} aire autoroute {route_id}")
    return f"https://www.google.com/maps/search/?api=1&query={q}"


def route_sort_key(route):
    return int(re.sub(r"\D", "", route["id"]) or 0)


def cuisine_counts(route):
    counts = {}
    for aire in route["aires"]:
        for r in aire["restaurants"]:
            t = r.get("t")
            counts[t] = counts.get(t, 0) + 1
    return counts


def norm_brand_name(n):
    n = n.strip().replace("’", "'")
    n = n.rstrip("!").strip()
    return n.lower()


def build_brands(all_routes):
    """Group restaurants by enseigne across the whole dataset, for the
    /restaurants/{slug}/ (all routes) and /restaurants/{slug}/{route}/
    (one route) SEO pages."""
    entries_by_key = defaultdict(list)  # brand key -> [(route, aire, restaurant)]
    display_counts = defaultdict(Counter)  # brand key -> Counter of raw names seen
    for route in all_routes:
        for aire in route["aires"]:
            for res in aire["restaurants"]:
                key = norm_brand_name(res["n"])
                key = BRAND_PARENT_ALIASES.get(key, key)
                entries_by_key[key].append((route, aire, res))
                display_counts[key][res["n"]] += 1

    seen_slugs = {}
    brands = []
    for key, entries in entries_by_key.items():
        if len(entries) < MIN_BRAND_AIRES:
            continue
        name = BRAND_CANONICAL_NAMES.get(key) or display_counts[key].most_common(1)[0][0]
        base_slug = slugify(name)
        if base_slug in seen_slugs:
            seen_slugs[base_slug] += 1
            slug = f"{base_slug}-{seen_slugs[base_slug]}"
        else:
            seen_slugs[base_slug] = 1
            slug = base_slug
        routes_map = defaultdict(list)
        for route, aire, res in entries:
            routes_map[route["id"]].append((route, aire, res))
        brands.append({
            "key": key,
            "name": name,
            "slug": slug,
            "entries": entries,
            "routes_map": routes_map,
        })
    brands.sort(key=lambda b: -len(b["entries"]))
    return brands


def brand_page_head(title, description, canonical, depth, ld_jsons):
    icon_prefix = "../" * depth
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' for ld in ld_jsons)
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="{icon_prefix}icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>{WIDGETS_JS}</script>
{ld_html}
<style>
{PAGE_CSS}
{HUB_CSS}

{THEME_CSS}</style>"""


# Grandes villes indiquées sur les panneaux : (sens « forward », sens « reverse »).
# Les gens cherchent « A20 direction Paris », pas « Cœur de Causse → Issoudun ».
DIRECTIONS = {
    "A1": ("Lille", "Paris"), "A2": ("Valenciennes", "Cambrai"), "A35": ("Strasbourg", "Mulhouse"), "A4": ("Strasbourg", "Paris"), "A5": ("Troyes", "Paris"),
    "A6": ("Paris", "Lyon"), "A7": ("Lyon", "Marseille"), "A8": ("Nice", "Aix-en-Provence"),
    "A9": ("Nîmes", "Perpignan"), "A10": ("Paris", "Bordeaux"), "A11": ("Paris", "Nantes"),
    "A13": ("Paris", "Caen"), "A16": ("Calais", "Paris"), "A19": ("Sens", "Orléans"),
    "A20": ("Paris", "Toulouse"), "A26": ("Calais", "Troyes"), "A29": ("Amiens", "Le Havre"),
    "A31": ("Nancy", "Beaune"), "A36": ("Mulhouse", "Beaune"), "A39": ("Bourg-en-Bresse", "Dijon"),
    "A40": ("Mâcon", "Genève"), "A42": ("Genève", "Lyon"), "A43": ("Lyon", "Chambéry"),
    "A48": ("Grenoble", "Lyon"), "A49": ("Grenoble", "Valence"), "A50": ("Marseille", "Toulon"),
    "A51": ("Gap", "Marseille"), "A61": ("Toulouse", "Narbonne"), "A62": ("Bordeaux", "Toulouse"),
    "A63": ("Bordeaux", "Espagne"), "A64": ("Bayonne", "Toulouse"), "A68": ("Albi", "Toulouse"),
    "A71": ("Paris", "Clermont-Ferrand"), "A72": ("Saint-Étienne", "Clermont-Ferrand"),
    "A75": ("Clermont-Ferrand", "Montpellier"), "A77": ("Paris", "Nevers"), "A81": ("Rennes", "Le Mans"),
    "A83": ("Niort", "Nantes"), "A84": ("Caen", "Rennes"), "A85": ("Vierzon", "Angers"),
    "A87": ("La Roche-sur-Yon", "Angers"), "A89": ("Lyon", "Bordeaux"),
}
# Sens à vérifier (incohérent avec le côté indiqué dans le nom) : pas de direction affichée.
DIRECTION_A_VERIFIER = {"Aire de Labenne Ouest", "Aire de service de Lacq-Audéjos (Sud)"}
TITLE_MAX = 66
DESC_MAX = 155


def direction_of(route, sens):
    pair = DIRECTIONS.get(route["id"])
    return pair[0 if sens == "forward" else 1] if pair else None


def fit_names(prefix, names, limit=TITLE_MAX):
    """prefix + autant de noms que possible sans dépasser limit (« … » si coupé)."""
    names = list(dict.fromkeys(names))
    for k in range(len(names), 0, -1):
        text = prefix + ", ".join(names[:k]) + ("…" if k < len(names) else "")
        if len(text) <= limit:
            return text
    return None


def aire_title(aire, route):
    names = [r["n"] for r in aire["restaurants"]]
    word = "restaurants" if len(names) > 1 else "restaurant"
    base = f"{aire['name']} ({route['id']})"
    short = base.replace("Aire de service de ", "Aire de ")
    for prefix in (f"{base} : {word} ", f"{short} : {word} ", f"{short} : "):
        title = fit_names(prefix, names)
        if title:
            return title
    return f"{short} : {word}"


def aire_description(aire, route, ev):
    name = aire["name"][0].lower() + aire["name"][1:]
    city = None if aire["name"] in DIRECTION_A_VERIFIER else direction_of(route, aire.get("direction"))
    where = f"{route['id']}, direction {city}" if city else route["id"]
    prefix = f"Où manger à l'{name} ({where}) ? "
    text = fit_names(prefix, [r["n"] for r in aire["restaurants"]], DESC_MAX - 1) or prefix.strip()
    text += "" if text.endswith(("…", "?")) else "."
    svc = [SERVICES[x][0].lower() for x in aire.get("services", []) if x in SERVICES and x != "ev"]
    extras = [f"Services : {', '.join(svc)}."] if svc else []
    if ev:
        extras.append(f"Recharge électrique jusqu'à {ev['max_power_kw']} kW.")
    for extra in extras:
        if len(text) + 1 + len(extra) <= DESC_MAX:
            text += " " + extra
    return text


def route_title(route, n_restos):
    base = f"Restaurant autoroute {route['id']} : {n_restos} resto{'s' if n_restos > 1 else ''}"
    pair = DIRECTIONS.get(route["id"])
    for tail in ([f", direction {pair[0]} ou {pair[1]}", f", {pair[0]} ou {pair[1]}"] if pair else []) + [" sur les aires", ""]:
        if len(base + tail) <= TITLE_MAX:
            return base + tail


def sens_heading(route, sens):
    a, b = (route["from"], route["to"]) if sens == "forward" else (route["to"], route["from"])
    city = direction_of(route, sens)
    return f"Direction {city} ({a} → {b})" if city else f"Sens {a} → {b}"


def is_thin_brand_route(entries):
    """Une seule aire : la page répète la fiche de l'aire, inutile dans Google."""
    return len({a["_slug"] for _, a, _ in entries}) < 2


def render_restaurants_hub_page(brands, all_routes):
    title = "McDonald's, Starbucks, Burger King… sur quelles aires ?"
    description = (
        "Trouvez sur quelle autoroute et quelle aire manger dans votre enseigne préférée : "
        "McDonald's, Burger King, Starbucks, KFC, Paul, Brioche Dorée... Liste par enseigne et par autoroute."
    )
    tiles = "".join(
        f"""<a class="card hub-tile" href="{b['slug']}/">
          <div class="card-head">
            <div>
              <p class="aire-name">{b['name']}</p>
              <p class="aire-route">{len(b['routes_map'])} autoroute{"s" if len(b['routes_map']) > 1 else ""}</p>
            </div>
          </div>
          <div class="stat-row">
            <div class="stat"><span class="stat-num">{len(b['entries'])}</span><span class="stat-num-label">AIRES</span></div>
          </div>
        </a>"""
        for b in sorted(brands, key=lambda b: b["name"].lower())
    )
    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Restaurants par enseigne", "item": f"{DOMAIN}/restaurants/"},
        ],
    }
    head = brand_page_head(title, description, f"{DOMAIN}/restaurants/", 1, [ld_json])
    return f"""<!doctype html>
<html lang="fr">
<head>
{head}
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}
<div class="hero">
  <div class="brand">
    <a href="../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">Choisissez une enseigne pour voir sur quelles aires et autoroutes la trouver.</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Accueil</a></div>
</div>
<div class="page">
  <div class="console route-sign">
    <h1 class="route-h1" style="font-size:19px; margin-bottom:14px;">Restaurant autoroute par enseigne</h1>
    <div class="cta-row">
      <a class="locate-cta" href="../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
      <a class="cta-link" href="../aires/">
        <svg viewBox="0 0 24 24"><use href="#i-road"/></svg>
        Voir toutes les autoroutes
      </a>
    </div>
  </div>
  <p class="lead">{len(brands)} enseignes recensées sur les aires d'autoroute françaises couvertes par Rest'Autoroute.</p>
  <div class="hub-grid">{tiles}</div>
  <footer class="legal"><a href="../">← Retour à Rest'Autoroute</a>{LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
</body>
</html>
"""


def render_brand_page(brand, all_routes):
    name = brand["name"]
    slug = brand["slug"]
    n_aires = len(brand["entries"])
    n_routes = len(brand["routes_map"])
    route_by_id = {r["id"]: r for r in all_routes}

    rows = "".join(
        f"""<a class="card hub-tile" href="{route_id.lower()}/">
          <div class="card-head">
            <div>
              <p class="aire-name">{route_id}</p>
              <p class="aire-route">{route_by_id[route_id]['from']} → {route_by_id[route_id]['to']}</p>
            </div>
          </div>
          <div class="stat-row">
            <div class="stat"><span class="stat-num">{len(entries)}</span><span class="stat-num-label">AIRE{"S" if len(entries) > 1 else ""}</span></div>
          </div>
        </a>"""
        for route_id, entries in sorted(brand["routes_map"].items(), key=lambda x: -len(x[1]))
    )

    title = f"{name} sur autoroute : sur quelles aires le trouver ?"
    description = (
        f"{n_aires} {name} recensés sur {n_routes} autoroute{'s' if n_routes > 1 else ''} françaises. "
        f"Retrouvez l'aire {name} la plus proche de votre trajet, autoroute par autoroute."
    )

    faq = [
        (
            f"Combien y a-t-il de {name} sur autoroute en France ?",
            f"Rest'Autoroute recense {n_aires} aire{'s' if n_aires > 1 else ''} avec un {name} sur "
            f"{n_routes} autoroute{'s' if n_routes > 1 else ''} françaises.",
        ),
        (
            f"Comment trouver le {name} le plus proche sur mon trajet ?",
            f"Choisissez votre autoroute ci-dessous pour voir la liste des aires avec {name}, dans les "
            "deux sens de circulation, ou utilisez « Me localiser » depuis la page d'accueil.",
        ),
    ]
    faq_html = "".join(f'<details class="faq-item"><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
    faq_ld_json = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq
        ],
    }
    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Restaurants par enseigne", "item": f"{DOMAIN}/restaurants/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": f"{DOMAIN}/restaurants/{slug}/"},
        ],
    }
    head = brand_page_head(title, description, f"{DOMAIN}/restaurants/{slug}/", 2, [ld_json, faq_ld_json])
    return f"""<!doctype html>
<html lang="fr">
<head>
{head}
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}
<div class="hero">
  <div class="brand">
    <a href="../../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">{name} sur autoroute — {n_aires} aires sur {n_routes} autoroutes</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Toutes les enseignes</a></div>
</div>
<div class="page">
  <div class="console route-sign">
    <h1 class="route-h1" style="font-size:19px; margin-bottom:14px;">{name} sur autoroute : où le trouver ?</h1>
    <div class="cta-row">
      <a class="locate-cta" href="../../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
    </div>
  </div>
  <p class="lead">{n_aires} {name} trouvés sur {n_routes} autoroute{'s' if n_routes > 1 else ''} françaises. Choisissez votre autoroute :</p>
  <div class="hub-grid">{rows}</div>
  <div class="faq">
    <h2 class="faq-title">Questions fréquentes</h2>
    {faq_html}
  </div>
  <footer class="legal">
    Rest'Autoroute — les restaurants et aires listés ici proviennent d'OpenStreetMap et peuvent avoir changé depuis la collecte. Vérifiez sur place. <a href="../../">Retour à l'accueil</a> · <a href="../">Toutes les enseignes</a>.
  {LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
</body>
</html>
"""


def render_brand_route_page(brand, route_id, entries, all_routes):
    route = next(r for r in all_routes if r["id"] == route_id)
    name = brand["name"]
    slug = brand["slug"]
    route_slug = route_id.lower()

    def section(sens_label, dir_key):
        dir_entries = sorted(
            [(a, res) for r, a, res in entries if a.get("direction") == dir_key], key=lambda x: x[0]["pk"]
        )
        if not dir_entries:
            return ""
        items = "".join(
            f"""<div class="card">
        <div class="card-head">
          <div>
            <p class="aire-name"><a class="aire-link" href="../../../aires/{route_slug}/{a['_slug']}/">{a['name']}</a></p>
            <p class="aire-route">PK {fmt_pk(a['pk'])} · {route_id} · {res['n']}</p>
          </div>
        </div>
      </div>"""
            for a, res in dir_entries
        )
        return f"""
      <div class="results-meta">
        <h2>Sens {sens_label}</h2>
        <h2 class="dim">{len(dir_entries)} aire{"s" if len(dir_entries) > 1 else ""}</h2>
      </div>
      <div class="grid">{items}</div>"""

    forward_section = section(f"{route['from']} → {route['to']}", "forward")
    reverse_section = section(f"{route['to']} → {route['from']}", "reverse")

    title = f"{name} sur l'autoroute {route_id} : sur quelles aires ?"
    robots = '\n<meta name="robots" content="noindex, follow">' if is_thin_brand_route(entries) else ""
    description = (
        f"{len(entries)} {name} recensés sur l'autoroute {route_id} ({route['from']} → {route['to']}), "
        f"dans les deux sens de circulation. Aire, PK et lien vers la fiche complète."
    )

    faq = [
        (
            f"Combien y a-t-il de {name} sur l'{route_id} ?",
            f"{len(entries)} {name} sont recensés sur l'{route_id}, entre {route['from']} et {route['to']}, "
            "dans les deux sens de circulation.",
        ),
    ]
    faq_html = "".join(f'<details class="faq-item"><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
    faq_ld_json = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq
        ],
    }
    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Restaurants par enseigne", "item": f"{DOMAIN}/restaurants/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": f"{DOMAIN}/restaurants/{slug}/"},
            {"@type": "ListItem", "position": 4, "name": route_id, "item": f"{DOMAIN}/restaurants/{slug}/{route_slug}/"},
        ],
    }
    head = brand_page_head(title, description, f"{DOMAIN}/restaurants/{slug}/{route_slug}/", 3, [ld_json, faq_ld_json]) + robots
    return f"""<!doctype html>
<html lang="fr">
<head>
{head}
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}
<div class="hero">
  <div class="brand">
    <a href="../../../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">{name} — Autoroute {route_id}</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Tous les {name}</a></div>
</div>
<div class="page">
  <div class="console route-sign">
    <div class="route-sign-row">
      <div class="route-badge">{route_id}</div>
      <div class="route-sign-info">
        <h1 class="route-h1">{name} sur l'autoroute {route_id}</h1>
        <div class="route-sign-cities">{route['from']} → {route['to']}</div>
        <div class="route-sign-stats">{len(entries)} aire{"s" if len(entries) > 1 else ""}</div>
      </div>
    </div>
    <div class="cta-row">
      <a class="locate-cta" href="../../../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
      <a class="cta-link" href="../../../aires/{route_slug}/">
        <svg viewBox="0 0 24 24"><use href="#i-road"/></svg>
        Voir toutes les aires de l'{route_id}
      </a>
    </div>
  </div>
  <p class="lead">{len(entries)} {name} trouvés sur l'{route_id}, dans les deux sens de circulation.</p>
  {forward_section}
  {reverse_section}
  <div class="faq">
    <h2 class="faq-title">Questions fréquentes</h2>
    {faq_html}
  </div>
  <footer class="legal">
    Rest'Autoroute — les restaurants et aires listés ici proviennent d'OpenStreetMap et peuvent avoir changé depuis la collecte. Vérifiez sur place. <a href="../../../">Retour à l'accueil</a> · <a href="../">Tous les {name}</a> · <a href="../../../aires/{route_slug}/">Toutes les aires de l'{route_id}</a>.
  {LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
</body>
</html>
"""


def render_card(aire, route, link=True, official_link=None):
    r_chips = "".join(
        f'<span class="r-chip"><span class="icon-badge"><svg><use href="#{CUISINE.get(r["t"], ("", "i-self"))[1]}"/></svg></span>{r["n"]}</span>'
        for r in aire["restaurants"]
    )
    svc_items = "".join(
        f'<span class="service"><svg><use href="#{SERVICES[s][1]}"/></svg>{SERVICES[s][0]}</span>'
        for s in aire.get("services", [])
        if s in SERVICES
    )
    if official_link:
        name_html = f'<a class="aire-link" href="{official_link}" target="_blank" rel="noopener">{aire["name"]}</a>'
    elif link:
        name_html = f'<a class="aire-link" href="{aire["_slug"]}/">{aire["name"]}</a>'
    else:
        name_html = aire["name"]
    page_url = f"{DOMAIN}/aires/{route['id'].lower()}/{aire['_slug']}/"
    report_onclick = (
        "reportAireError(this, event, "
        f"{json.dumps(aire['name'])}, {json.dumps(route['id'])}, {json.dumps(page_url)})"
    )
    return f"""
      <div class="card">
        <div class="card-head">
          <div>
            <p class="aire-name">{name_html}</p>
            <p class="aire-route">PK {fmt_pk(aire["pk"])} · {route["id"]}</p>
          </div>
        </div>
        <div class="restaurants">{r_chips}</div>
        <div class="services">
          {svc_items}
        </div>
        {ex.fuel_mini(route, aire)}
        <div class="card-foot">
          <span class="nav-mini">{ex.nav_mini(aire)}</span>
          <button class="report-btn" type="button" onclick='{report_onclick}'>Signaler une erreur</button>
        </div>
      </div>"""


def find_neighbors(aire, route):
    same_dir = sorted(
        [a for a in route["aires"] if a["direction"] == aire["direction"]], key=lambda a: a["pk"]
    )
    idx = next(i for i, a in enumerate(same_dir) if a["_slug"] == aire["_slug"])
    prev_a = same_dir[idx - 1] if idx > 0 else None
    next_a = same_dir[idx + 1] if idx < len(same_dir) - 1 else None
    return prev_a, next_a


def build_faq(aire, route, prev_a, next_a, destination, origin, sens_label):
    resto_list = ", ".join(f"{r['n']} ({CUISINE.get(r['t'], (r['t'],))[0]})" for r in aire["restaurants"])
    n = len(aire["restaurants"])
    svc_labels = [SERVICES[s][0] for s in aire.get("services", []) if s in SERVICES]
    geo = aire.get("_geo") or {}
    commune, department, town = geo.get("commune"), geo.get("department"), geo.get("town")

    faq = []
    faq.append((
        f"Combien de restaurants sur {aire['name']} ?",
        f"{n} restaurant{'s' if n > 1 else ''} sur {aire['name']} : {resto_list}.",
    ))
    faq.append((
        f"Quels services sont disponibles sur {aire['name']} ?",
        (f"En plus de la restauration : {', '.join(svc_labels).lower()}."
         if svc_labels else
         "Aucun service annexe (carburant, borne électrique...) recensé sur cette aire, hors restauration."),
    ))
    faq.append((
        f"{aire['name']} est-elle une aire de repos ou une aire de service ?",
        f"Dans le langage courant, {aire['name']} est souvent appelée aire de repos. Elle compte "
        f"{n} restaurant{'s' if n > 1 else ''}"
        + (f" et propose {', '.join(l.lower() for l in svc_labels)}" if svc_labels else "")
        + ", ce qui en fait techniquement une aire de service.",
    ))
    if next_a:
        dist = abs(next_a["pk"] - aire["pk"])
        faq.append((
            f"Quelle est la prochaine aire avec restaurant sur l'{route['id']} en direction de {destination} ?",
            f"{next_a['name']}, à {fmt_pk(dist)} km, avec {len(next_a['restaurants'])} restaurant{'s' if len(next_a['restaurants']) > 1 else ''}.",
        ))
    else:
        faq.append((
            f"Y a-t-il une autre aire avec restaurant après {aire['name']} vers {destination} ?",
            f"Non, {aire['name']} est la dernière aire avec restaurant sur l'{route['id']} avant d'arriver à {destination}.",
        ))
    if prev_a:
        dist = abs(aire["pk"] - prev_a["pk"])
        faq.append((
            f"Quelle est l'aire avec restaurant précédente, en venant de {origin} ?",
            f"{prev_a['name']}, {fmt_pk(dist)} km avant {aire['name']}.",
        ))
    faq.append((
        f"Dans quel sens se trouve {aire['name']} sur l'{route['id']} ?",
        f"{aire['name']} est au PK {fmt_pk(aire['pk'])} de l'{route['id']}, dans le sens {sens_label}.",
    ))
    if commune:
        loc = f"sur la commune de {commune}"
        if town:
            loc += f", à proximité de {town}"
        if department:
            loc += f" (département : {department})"
        faq.append((f"Où se trouve exactement {aire['name']} ?", f"{aire['name']} se situe {loc}."))

    ev = aire.get("_ev")
    if ev:
        connectors_str = ", ".join(ev["connectors"]) if ev["connectors"] else "type non précisé"
        extra = []
        extra.append("accès libre" if ev["n_open"] >= ev["n_reserved"] else "accès réservé (badge/abonnement) pour la plupart")
        extra.append("24h/24 7j/7" if ev["hours_247"] else "horaires variables selon les stations")
        if ev["all_free"]:
            extra.append("gratuit")
        elif ev["cb_payment"]:
            extra.append("paiement par carte bancaire possible")
        if ev["pmr"] == "accessible":
            extra.append("accessible PMR")
        faq.append((
            f"Peut-on recharger une voiture électrique près de {aire['name']} ?",
            f"Oui, {ev['n_points']} point{'s' if ev['n_points'] > 1 else ''} de recharge "
            f"({ev['n_stations']} station{'s' if ev['n_stations'] > 1 else ''}) sont recensés à moins d'1 km, "
            f"jusqu'à {ev['max_power_kw']} kW ({connectors_str}), {', '.join(extra)}. Source : base nationale IRVE.",
        ))
    else:
        faq.append((
            f"Peut-on recharger une voiture électrique près de {aire['name']} ?",
            f"Aucune borne de recharge n'est recensée à moins d'1 km de {aire['name']} dans la base nationale IRVE.",
        ))
    return faq


def render_aire_page(aire, route, all_routes):
    route_slug = route["id"].lower()
    aire_slug = aire["_slug"]
    r_chips = "".join(
        f'<span class="r-chip"><span class="icon-badge"><svg><use href="#{CUISINE.get(r["t"], ("", "i-self"))[1]}"/></svg></span>{r["n"]}</span>'
        for r in aire["restaurants"]
    )
    svc_items = "".join(
        f'<span class="service"><svg><use href="#{SERVICES[s][1]}"/></svg>{SERVICES[s][0]}</span>'
        for s in aire.get("services", [])
        if s in SERVICES
    )
    resto_names = ", ".join(r["n"] for r in aire["restaurants"])
    sens = "forward" if aire.get("direction") == "forward" else "reverse"
    sens_label = f"{route['from']} → {route['to']}" if sens == "forward" else f"{route['to']} → {route['from']}"
    destination = route["to"] if sens == "forward" else route["from"]
    origin = route["from"] if sens == "forward" else route["to"]
    ev = aire.get("_ev")

    title = aire_title(aire, route)
    description = aire_description(aire, route, ev)

    other_aires = [a for a in route["aires"] if a["_slug"] != aire_slug]
    other_chips = "".join(
        f'<a class="chip" href="../{a["_slug"]}/">{a["name"]}</a>' for a in sorted(other_aires, key=lambda a: a["pk"])
    )

    prev_a, next_a = find_neighbors(aire, route)
    n_svc = len([s for s in aire.get("services", []) if s in SERVICES])
    svc_labels = [SERVICES[s][0] for s in aire.get("services", []) if s in SERVICES]
    n_resto = len(aire["restaurants"])
    geo = aire.get("_geo") or {}
    commune, department, town = geo.get("commune"), geo.get("department"), geo.get("town")
    lead_text = (
        f"{aire['name']} est une aire de repos (aire d'autoroute {route['id']}) au PK {fmt_pk(aire['pk'])}, "
        f"dans le sens {sens_label}. Elle compte {n_resto} restaurant{'s' if n_resto > 1 else ''}"
        f"{' et propose ' + ', '.join(l.lower() for l in svc_labels) if svc_labels else ''}."
    )
    if commune:
        lead_text += f" Elle se situe sur la commune de {commune}"
        if town:
            lead_text += f", à proximité de {town}"
        if department:
            lead_text += f" (département : {department})"
        lead_text += "."

    n_aires_route = len(route["aires"])
    n_restos_route = sum(len(a["restaurants"]) for a in route["aires"])
    corridor_text = (
        f"Sur l'{route['id']} ({route['from']} → {route['to']}), Rest'Autoroute référence "
        f"{n_aires_route} aires avec restaurant ({n_restos_route} restaurants au total), "
        f"réparties dans les deux sens de circulation."
    )

    practical_parts = []
    if next_a:
        practical_parts.append(
            f"En direction de {destination}, la prochaine aire avec restaurant est "
            f"<a href=\"../{next_a['_slug']}/\">{next_a['name']}</a>, à {fmt_pk(abs(next_a['pk'] - aire['pk']))} km."
        )
    else:
        practical_parts.append(f"C'est la dernière aire avec restaurant sur l'{route['id']} avant {destination}.")
    if prev_a:
        practical_parts.append(
            f"En venant de {origin}, l'aire précédente avec restaurant est "
            f"<a href=\"../{prev_a['_slug']}/\">{prev_a['name']}</a>, {fmt_pk(abs(aire['pk'] - prev_a['pk']))} km plus tôt."
        )
    else:
        practical_parts.append(f"C'est la première aire avec restaurant en venant de {origin}.")
    practical_html = " ".join(practical_parts)

    faq = build_faq(aire, route, prev_a, next_a, destination, origin, sens_label)
    glossary_link = '<a href="../../../aire-de-repos/">aire de repos</a>'
    faq_html = "".join(
        f'<details class="faq-item"><summary>{q}</summary><p>'
        + (a.replace("aire de repos", glossary_link, 1) if "aire de repos ou une aire de service" in q else a)
        + "</p></details>"
        for q, a in faq
    )
    if ev:
        connectors_str = ", ".join(ev["connectors"]) if ev["connectors"] else "non précisé"
        operators_str = ", ".join(ev["operators"]) if ev["operators"] else "non précisé"
        access_str = (
            f"{ev['n_open']} en accès libre" + (f" · {ev['n_reserved']} sur badge/abonnement" if ev["n_reserved"] else "")
            if ev["n_open"] or ev["n_reserved"] else "non précisé"
        )
        hours_str = "24h/24, 7j/7" if ev["hours_247"] else "variables selon les stations"
        if ev["all_free"]:
            payment_str = "gratuit"
        elif ev["any_free"]:
            payment_str = "gratuit sur certaines stations, CB possible sur les autres" if ev["cb_payment"] else "gratuit sur certaines stations"
        elif ev["cb_payment"]:
            payment_str = "carte bancaire (sans abonnement)"
        else:
            payment_str = "badge / appli opérateur"
        pmr_str = {"accessible": "oui", "not_accessible": "non", "unknown": "non précisé"}[ev["pmr"]]
        reservation_str = "possible sur certaines stations" if ev["reservation"] else "non"
        specs = [
            ("Points de recharge", f"{ev['n_points']} ({ev['n_stations']} station{'s' if ev['n_stations'] > 1 else ''})"),
            ("Puissance max.", f"{ev['max_power_kw']} kW"),
            ("Prises", connectors_str),
            ("Opérateur(s)", operators_str),
            ("Accès", access_str),
            ("Horaires", hours_str),
            ("Paiement", payment_str),
            ("Réservation", reservation_str),
            ("Accessible PMR", pmr_str),
        ]
        specs_html = "".join(f'<div class="ev-spec"><span class="ev-spec-k">{k}</span><span class="ev-spec-v">{v}</span></div>' for k, v in specs)
        ev_html = (
            '<div class="ev-box"><p class="ev-title">⚡ Recharge électrique à proximité (moins d\'1 km)</p>'
            f'<div class="ev-specs">{specs_html}</div>'
            "<p class=\"ev-source\">Source : base nationale IRVE (data.gouv.fr) — infos statiques déclarées par les opérateurs, "
            "pas de disponibilité en temps réel.</p></div>"
        )
    else:
        ev_html = (
            '<div class="ev-box ev-none"><p class="ev-title">⚡ Recharge électrique</p>'
            "<p class=\"ev-detail\">Aucune borne recensée à moins d'1 km dans la base nationale IRVE.</p></div>"
        )

    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Autoroutes", "item": f"{DOMAIN}/aires/"},
            {"@type": "ListItem", "position": 3, "name": route["id"], "item": f"{DOMAIN}/aires/{route_slug}/"},
            {"@type": "ListItem", "position": 4, "name": aire["name"], "item": f"{DOMAIN}/aires/{route_slug}/{aire_slug}/"},
        ],
    }
    faq_ld_json = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faq
        ],
    }

    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{DOMAIN}/aires/{route_slug}/{aire_slug}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{DOMAIN}/aires/{route_slug}/{aire_slug}/">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="../../../icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>{WIDGETS_JS}</script>
<script type="application/ld+json">{json.dumps(ld_json, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq_ld_json, ensure_ascii=False)}</script>
<style>
{PAGE_CSS}
{ex.EXTRAS_CSS}

{THEME_CSS}</style>
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}

<div class="hero">
  <div class="brand">
    <a href="../../../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">{aire["name"]} — Autoroute {route['id']}</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Toutes les aires de l'{route['id']}</a></div>
</div>

<div class="page">

  <div class="console route-sign">
    <div class="route-sign-row">
      <div class="route-badge">{route['id']}</div>
      <div class="route-sign-info">
        <h1 class="route-h1">Restaurant {aire['name']}</h1>
        <div class="route-sign-cities">Sens {sens_label}</div>
        <div class="route-sign-stats">PK {fmt_pk(aire['pk'])} · {len(aire['restaurants'])} restaurant{"s" if len(aire['restaurants']) > 1 else ""}</div>
      </div>
    </div>
    <div class="cta-row">
      {ex.nav_links(aire, "locate-cta")}
      <a class="cta-link" href="../../../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
      <a class="cta-link" href="../../../?route={route['id']}">
        <svg viewBox="0 0 24 24"><use href="#i-road"/></svg>
        Choisir ma position sur l'{route['id']}
      </a>
      <a class="cta-link" href="{aire["official"]}" target="_blank" rel="noopener">
        <svg viewBox="0 0 24 24"><use href="#i-info"/></svg>
        Fiche officielle de l'aire ↗
      </a>
    </div>
  </div>

  <p class="lead">{lead_text}</p>

  <div class="grid">{render_card(aire, route, link=False, official_link=aire["official"])}</div>

  <p class="game-link"><a class="cta-link" href="../../../jeu/">Vous êtes ici ? Validez cette aire dans le jeu</a></p>

  {ex.fuel_box(route, aire)}

  {ev_html}

  <p class="practical">{practical_html}</p>

  <p class="context">{corridor_text}</p>

  <div class="faq">
    <h2 class="faq-title">Questions fréquentes</h2>
    {faq_html}
  </div>

  <div class="filters" style="margin-top:36px;">
    <span class="filters-label">Autres aires sur l'{route['id']} :</span>
    {other_chips}
  </div>

  <footer class="legal">
    Rest'Autoroute — les restaurants et aires listés ici proviennent d'OpenStreetMap et peuvent avoir changé depuis la collecte. Vérifiez sur place. <a href="../../../">Retour à l'accueil</a> · <a href="../">Toutes les aires de l'{route['id']}</a>.
  {LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
<script>{ex.CARBU_JS}</script>
</body>
</html>
"""


def render_route_page(route, all_routes):
    slug = route["id"].lower()
    forward_aires = sorted([a for a in route["aires"] if a.get("direction") == "forward"], key=lambda a: a["pk"])
    reverse_aires = sorted([a for a in route["aires"] if a.get("direction") == "reverse"], key=lambda a: a["pk"])
    n_aires = len(route["aires"])
    n_restos = sum(len(a["restaurants"]) for a in route["aires"])
    counts = cuisine_counts(route)
    cuisine_chips = "".join(
        f'<span class="chip"><svg><use href="#{CUISINE.get(t, ("", "i-self"))[1]}"/></svg>{CUISINE.get(t, (t, ""))[0]} · {c}</span>'
        for t, c in sorted(counts.items(), key=lambda x: -x[1])
    )
    title = route_title(route, n_restos)
    pair = DIRECTIONS.get(route["id"])
    trip_text = f"direction {pair[0]} ou {pair[1]}" if pair else f"entre {route['from']} et {route['to']}"
    description = (
        f"Où manger sur l'{route['id']}, {trip_text} ? {n_restos} restaurant{'s' if n_restos > 1 else ''} "
        f"sur {n_aires} aire{'s' if n_aires > 1 else ''}, sens par sens, avec les services de chaque aire."
    )

    other_routes_chips = "".join(
        f'<a class="chip" href="../{r["id"].lower()}/">{r["id"]}</a>'
        for r in sorted(all_routes, key=route_sort_key)
        if r["id"] != route["id"]
    )

    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Autoroutes", "item": f"{DOMAIN}/aires/"},
            {"@type": "ListItem", "position": 3, "name": route["id"], "item": f"{DOMAIN}/aires/{slug}/"},
        ],
    }

    def section(sens, aires):
        if not aires:
            return ""
        cards = "".join(render_card(a, route) for a in aires)
        return f"""
      <div class="results-meta">
        <h2>{sens}</h2>
        <h2 class="dim">{len(aires)} aire{'s' if len(aires) > 1 else ''}</h2>
      </div>
      <div class="grid">{cards}
      </div>"""

    forward_section = section(sens_heading(route, "forward"), forward_aires)
    reverse_section = section(sens_heading(route, "reverse"), reverse_aires)

    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{DOMAIN}/aires/{slug}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<link rel="alternate" hreflang="fr" href="{DOMAIN}/aires/{slug}/">
<link rel="alternate" hreflang="en" href="{DOMAIN}/en/{slug}/">
<meta property="og:url" content="{DOMAIN}/aires/{slug}/">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="../../icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>{WIDGETS_JS}</script>
<script type="application/ld+json">{json.dumps(ld_json, ensure_ascii=False)}</script>
<style>
{PAGE_CSS}
{ex.EXTRAS_CSS}

{THEME_CSS}</style>
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}

<div class="hero">
  <div class="brand">
    <a href="../../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">Restaurants sur les aires de l'{route['id']}</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Toutes les autoroutes</a></div>
</div>

<div class="page">

  <div class="console route-sign">
    <div class="route-sign-row">
      <div class="route-badge">{route['id']}</div>
      <div class="route-sign-info">
        <h1 class="route-h1">Restaurant Aire d'Autoroute {route['id']}</h1>
        <div class="route-sign-cities">{route['from']} → {route['to']}</div>
        <div class="route-sign-stats">{n_restos} restaurants · {n_aires} aires</div>
      </div>
    </div>
    <div class="cta-row">
      <a class="locate-cta" href="../../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
      <a class="cta-link" href="../../?route={route['id']}">
        <svg viewBox="0 0 24 24"><use href="#i-road"/></svg>
        Choisir ma position sur l'{route['id']}
      </a>
    </div>
  </div>

  <p class="lead">Toutes les aires de repos et aires de service avec restaurant sur l'{route['id']}, {trip_text}. Vous prenez plusieurs autoroutes ? <a href="../../aire-de-repos-sur-mon-trajet/" style="color:var(--gold)">Voir les aires sur tout votre trajet</a>.</p>

  <div class="filters">
    <span class="filters-label">Types de restaurants sur l'{route['id']} :</span>
    {cuisine_chips}
  </div>
  {ex.route_map(route)}
  {ex.fuel_route(route, lambda s: sens_heading(route, s))}
  {forward_section}
  {reverse_section}
  {ex.reperes(route, lambda s: sens_heading(route, s), fmt_pk)}
  {voyageurs.suites_html(route["id"])}

  <div class="filters" style="margin-top:36px;">
    <span class="filters-label">Autres autoroutes :</span>
    {other_routes_chips}
  </div>

  <footer class="legal">
    Rest'Autoroute — les restaurants et aires listés ici proviennent d'OpenStreetMap et peuvent avoir changé depuis la collecte. Vérifiez sur place. <a href="../../">Retour à l'accueil</a>.
  {LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
<script>{ex.CARBU_JS}</script>
</body>
</html>
"""


def render_hub_page(all_routes):
    tiles = "".join(
        f"""<a class="card hub-tile" href="{r['id'].lower()}/">
          <div class="card-head">
            <div>
              <p class="aire-name">{r['id']}</p>
              <p class="aire-route">{r['from']} → {r['to']}</p>
            </div>
          </div>
          <div class="stat-row">
            <div class="stat"><span class="stat-num">{len(r['aires'])}</span><span class="stat-num-label">AIRES</span></div>
            <div class="stat"><span class="stat-num">{sum(len(a['restaurants']) for a in r['aires'])}</span><span class="stat-num-label">RESTOS</span></div>
          </div>
        </a>"""
        for r in sorted(all_routes, key=route_sort_key)
    )
    title = "Restaurants sur les aires d'autoroute : choisir son autoroute"
    description = "Trouvez une aire d'autoroute à proximité avec restaurant (aire de repos ou de service), sur toutes les autoroutes françaises couvertes par Rest'Autoroute : A6, A7, A10, A71..."
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{DOMAIN}/aires/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{DOMAIN}/aires/">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="../icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>{WIDGETS_JS}</script>
<style>
{PAGE_CSS}
{HUB_CSS}

{THEME_CSS}</style>
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}
<div class="hero">
  <div class="brand">
    <a href="../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">Choisissez votre autoroute pour voir les restaurants de ses aires.</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Accueil</a></div>
</div>
<div class="page">
  <div class="console route-sign">
    <h1 class="route-h1" style="font-size:19px; margin-bottom:14px;">Restaurant Aire d'Autoroute : toutes les autoroutes couvertes</h1>
    <div class="cta-row">
      <a class="locate-cta" href="../?locate=1">
        <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
        Me localiser
      </a>
      <a class="cta-link" href="../">
        <svg viewBox="0 0 24 24"><use href="#i-road"/></svg>
        Calculer mon trajet
      </a>
    </div>
  </div>
  <div class="hub-grid">{tiles}</div>
  <div class="filters" style="margin-top:36px;"><span class="filters-label">Vous partez à l'étranger ? Les aires avec restaurant :</span> {voyageurs.liens_html()}</div>
  <footer class="legal"><a href="../">← Retour à Rest'Autoroute</a> · <a href="../aire-de-repos/">Aire de repos la plus proche de vous</a> · <a href="../prix-carburant-autoroute/">Prix des carburants sur autoroute</a> · <a href="../prix-peage-autoroute/">Prix du péage</a> · <a href="../calendrier-bison-fute-2027/">Calendrier Bison Futé 2027</a>{LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
</body>
</html>
"""


HUB_CSS = """
.hub-tile { text-decoration: none; color: var(--text); cursor: pointer; transition: transform 0.15s ease; }
.hub-tile:hover { transform: translateY(-2px); }
.hub-tile .aire-name { font-size: 22px; }
.hub-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
"""

SVG_DEFS = """<svg style="position:absolute; width:0; height:0; overflow:hidden;" aria-hidden="true">
  <defs>
    <symbol id="i-road" viewBox="0 0 24 24"><path d="M4 20 L9 4 M20 20 L15 4" stroke-width="2" stroke-linecap="round"/><path d="M12 6 L12 9 M12 12.5 L12 15.5" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-burger" viewBox="0 0 24 24"><path d="M4 9 h16 M4 12 h16 M4 15 h16" stroke-width="2.2" stroke-linecap="round"/></symbol>
    <symbol id="i-bakery" viewBox="0 0 24 24"><path d="M4 15c0-5 4-9 9-9-1 3-1 6 1 9-3 2-7 2-10 0z" stroke-width="2" stroke-linejoin="round"/></symbol>
    <symbol id="i-pizza" viewBox="0 0 24 24"><path d="M12 4 L21 19 H3 Z" stroke-width="2" stroke-linejoin="round"/><circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none"/><circle cx="10" cy="15.5" r="1.2" fill="currentColor" stroke="none"/></symbol>
    <symbol id="i-coffee" viewBox="0 0 24 24"><path d="M5 9h11v5a5 5 0 0 1-5 5H10a5 5 0 0 1-5-5V9z" stroke-width="2"/><path d="M16 10h1.5a2.5 2.5 0 0 1 0 5H16" stroke-width="2"/><path d="M8 5c0 1-1 1-1 2 M12 5c0 1-1 1-1 2" stroke-width="1.6" stroke-linecap="round"/></symbol>
    <symbol id="i-self" viewBox="0 0 24 24"><path d="M6 3v8M6 3c-1.5 0-2 1.2-2 2.5S4.5 8 6 8" stroke-width="2" stroke-linecap="round"/><path d="M6 11v10" stroke-width="2" stroke-linecap="round"/><path d="M17 3c-2 0-3 2-3 5s1 3 3 3v9" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-veggie" viewBox="0 0 24 24"><path d="M12 20c-6-1-8-7-6-13 6 0 10 3 10 8" stroke-width="2" stroke-linejoin="round"/><path d="M6 7c3 2 5 6 6 13" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-fuel" viewBox="0 0 24 24"><rect x="4" y="4" width="10" height="16" rx="1" stroke-width="2"/><path d="M6 8h6" stroke-width="2"/><path d="M14 10h2l3 3v5a1.5 1.5 0 0 1-3 0v-1a1 1 0 0 0-1-1h-1" stroke-width="2" stroke-linejoin="round"/></symbol>
    <symbol id="i-wc" viewBox="0 0 24 24"><circle cx="9" cy="5" r="2" stroke-width="2"/><path d="M9 8v6M6 10l3-2 3 2M7 14l-1 6M11 14l1 6" stroke-width="2" stroke-linecap="round"/><circle cx="18" cy="5" r="2" stroke-width="2"/><path d="M15 20l1.5-7h3L21 20M15.5 13h5" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-play" viewBox="0 0 24 24"><path d="M12 3v18M6 7l6-4 6 4M6 17l6 4 6-4M4 12h16" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-ev" viewBox="0 0 24 24"><path d="M13 2 5 13h5l-1 9 8-13h-5l1-7z" stroke-width="2" stroke-linejoin="round"/></symbol>
    <symbol id="i-shop" viewBox="0 0 24 24"><path d="M5 8h14l-1 12H6L5 8z" stroke-width="2" stroke-linejoin="round"/><path d="M9 8V6a3 3 0 0 1 6 0v2" stroke-width="2"/></symbol>
    <symbol id="i-locate" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3" stroke-width="2"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3" stroke-width="2" stroke-linecap="round"/></symbol>
    <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" stroke-width="2"/><path d="M12 11v5M12 8v.01" stroke-width="2" stroke-linecap="round"/></symbol>
  </defs>
</svg>"""

PAGE_CSS = """
  :root {
    --ink: #12151a; --surface-1: #ffffff; --surface-2: #eef0f4; --surface-3: #e2e6ec;
    --sign-blue: #1d4e89; --sign-blue-deep: #123a68; --sign-blue-pale: #e7eef7;
    --amber: #e08a1e; --amber-deep: #a8630f; --amber-pale: #fdf1de;
    --paper: #f5f2ea; --line: #ccd1da; --text: #1b2028; --text-dim: #5b6675;
    --radius: 12px; --shadow: 0 6px 18px rgba(18,21,26,0.09);
    --font-display: 'Arial Narrow', 'Roboto Condensed', 'Helvetica Neue Condensed', sans-serif;
    --font-body: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, 'SF Mono', Consolas, 'Roboto Mono', monospace;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --ink: #eef1f5; --surface-1: #1a1f27; --surface-2: #20262f; --surface-3: #262d38;
      --sign-blue: #4a86c9; --sign-blue-deep: #2c5d95; --sign-blue-pale: #1c2c40;
      --amber: #f0a63f; --amber-deep: #f5b25c; --amber-pale: #35291a;
      --paper: #0f1216; --line: #333b46; --text: #eef1f5; --text-dim: #99a3b1;
      --shadow: 0 6px 20px rgba(0,0,0,0.4);
    }
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body { background: var(--paper); color: var(--text); font-family: var(--font-body); line-height: 1.45; }
  a { color: inherit; }
  h1, h2, .chip, .aire-name, .stat-num-label { font-family: var(--font-display); text-transform: uppercase; }
  svg { display: block; }

  .page { max-width: 1180px; margin: 0 auto; padding: 0 20px 64px; }
  .hero { padding: 30px 20px 22px; max-width: 1180px; margin: 0 auto; display: flex; align-items: flex-end; justify-content: space-between; gap: 20px; flex-wrap: wrap; }
  .brand { display: flex; align-items: center; gap: 14px; }
  .brand-mark { width: 46px; height: 46px; border-radius: 8px; background: linear-gradient(155deg, var(--sign-blue), var(--sign-blue-deep)); display: flex; align-items: center; justify-content: center; box-shadow: var(--shadow); flex: none; }
  .brand-mark svg { width: 26px; height: 26px; stroke: #fff; fill: none; }
  .brand-name { margin: 0; font-size: 30px; font-weight: 800; letter-spacing: 0.01em; line-height: 1; text-transform: none; font-family: var(--font-body); }
  .brand-name span { color: var(--amber); }
  .route-h1 { color: #fff; font-size: 17px; margin: 0 0 2px; font-weight: 700; letter-spacing: 0.02em; }
  .tagline { margin: 4px 0 0; font-size: 14.5px; color: var(--text-dim); max-width: 46ch; }
  .theme-note { font-size: 13px; }
  .theme-note a { color: var(--sign-blue); text-decoration: none; font-weight: 600; }

  .console { background: linear-gradient(160deg, var(--sign-blue-deep), var(--sign-blue)); border-radius: var(--radius); padding: 20px 22px; box-shadow: var(--shadow); color: #fff; margin-bottom: 22px; }
  .route-sign-row { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; margin-bottom: 16px; }
  .route-badge { font-family: var(--font-display); font-size: 34px; font-weight: 800; background: #fff; color: var(--sign-blue-deep); padding: 6px 16px; border-radius: 8px; letter-spacing: 0.02em; line-height: 1; flex: none; }
  .route-sign-cities { font-size: 14px; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.85; font-family: var(--font-display); }
  .route-sign-stats { font-size: 22px; font-weight: 800; margin-top: 2px; }
  .cta-row { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 6px; }
  .locate-cta, .cta-link {
    flex: 1 1 200px;
    display: inline-flex; align-items: center; justify-content: center; gap: 9px;
    padding: 14px 20px; border-radius: 12px; font-family: var(--font-body);
    font-weight: 700; font-size: 14px; text-decoration: none; text-align: center;
    transition: transform 0.15s ease, box-shadow 0.15s ease, background 0.15s ease, border-color 0.15s ease;
  }
  .locate-cta {
    background: linear-gradient(135deg, var(--amber), var(--amber-deep));
    color: #241703; border: 2px solid rgba(255,255,255,0.55);
    box-shadow: 0 10px 26px rgba(224,138,30,0.5), 0 0 0 1px rgba(0,0,0,0.05);
  }
  .locate-cta:hover { transform: translateY(-2px); box-shadow: 0 14px 32px rgba(224,138,30,0.6), 0 0 0 1px rgba(0,0,0,0.05); }
  .locate-cta:active { transform: translateY(0); }
  .locate-cta svg { width: 19px; height: 19px; stroke: #241703; fill: none; flex: none; }
  .cta-link {
    background: rgba(255,255,255,0.1); color: #fff; border: 2px solid rgba(255,255,255,0.5);
  }
  .cta-link:hover { background: rgba(255,255,255,0.2); border-color: rgba(255,255,255,0.75); transform: translateY(-2px); }
  .cta-link:active { transform: translateY(0); }
  .cta-link svg { width: 17px; height: 17px; stroke: currentColor; fill: none; flex: none; }

  .filters { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 4px 0 20px; }
  .filters .filters-label { font-size: 11.5px; color: var(--text-dim); letter-spacing: 0.06em; margin-right: 4px; text-transform: uppercase; }
  .chip { display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface-1); color: var(--text-dim); font-size: 12px; letter-spacing: 0.03em; text-decoration: none; }
  .chip svg { width: 14px; height: 14px; stroke: currentColor; fill: none; }

  .lead { color: var(--text-dim); font-size: 14px; margin: 0 0 16px; }
  .practical { font-size: 13.5px; color: var(--text-dim); margin: 22px 0 0; line-height: 1.6; }
  .practical a { color: var(--sign-blue); font-weight: 600; text-decoration: none; }
  .practical a:hover { text-decoration: underline; }
  .context { font-size: 13.5px; color: var(--text-dim); margin: 10px 0 0; line-height: 1.6; }

  .ev-box { background: var(--surface-1); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 16px; margin-top: 16px; }
  .ev-box.ev-none { opacity: 0.75; }
  .ev-title { font-weight: 700; font-size: 13.5px; margin: 0 0 10px; color: var(--sign-blue-deep); }
  .ev-detail { font-size: 13px; color: var(--text-dim); margin: 0; line-height: 1.5; }
  .ev-source { font-size: 11px; color: var(--text-dim); margin: 10px 0 0; opacity: 0.8; }
  .ev-specs { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px 18px; }
  .ev-spec { display: flex; flex-direction: column; gap: 2px; }
  .ev-spec-k { font-size: 10.5px; color: var(--text-dim); letter-spacing: 0.04em; text-transform: uppercase; }
  .ev-spec-v { font-size: 13.5px; font-weight: 600; }


  .faq { margin-top: 28px; }
  .faq-title { font-size: 15px; letter-spacing: 0.04em; color: var(--sign-blue); margin: 0 0 10px; }
  .faq-item { background: var(--surface-1); border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px; margin-bottom: 8px; }
  .faq-item summary { cursor: pointer; font-weight: 600; font-size: 13.5px; list-style: none; }
  .faq-item summary::-webkit-details-marker { display: none; }
  .faq-item summary::before { content: "+ "; color: var(--sign-blue); font-weight: 800; }
  .faq-item[open] summary::before { content: "– "; }
  .faq-item p { font-size: 13px; color: var(--text-dim); margin: 8px 0 0; line-height: 1.55; }

  .results-meta { display: flex; justify-content: space-between; align-items: baseline; margin: 28px 0 12px; flex-wrap: wrap; gap: 8px; }
  .results-meta h2 { font-size: 15px; margin: 0; letter-spacing: 0.04em; color: var(--sign-blue); }
  .results-meta h2.dim { color: var(--text-dim); font-weight: 500; text-transform: none; font-family: var(--font-body); font-size: 13px; }

  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
  .card { background: var(--surface-1); border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow); display: flex; flex-direction: column; }
  .card-head { background: var(--sign-blue-pale); padding: 12px 16px; border-bottom: 1px solid var(--line); }
  .aire-name { font-size: 16px; font-weight: 700; color: var(--sign-blue-deep); line-height: 1.15; margin: 0; text-transform: none; }
  .aire-link { text-decoration: none; }
  .aire-link:hover { text-decoration: underline; }
  .aire-route { font-size: 11px; color: var(--text-dim); margin: 2px 0 0; }
  .restaurants { padding: 12px 16px 4px; display: flex; flex-wrap: wrap; gap: 6px; }
  .r-chip { display: inline-flex; align-items: center; gap: 6px; background: var(--surface-2); border-radius: 8px; padding: 5px 9px 5px 6px; font-size: 12.5px; }
  .r-chip .icon-badge { width: 20px; height: 20px; border-radius: 5px; background: var(--sign-blue); display: flex; align-items: center; justify-content: center; flex: none; }
  .r-chip .icon-badge svg { width: 12px; height: 12px; stroke: #fff; fill: none; }
  .services { padding: 10px 16px 14px; display: flex; gap: 14px; flex-wrap: wrap; margin-top: auto; border-top: 1px dashed var(--line); }
  .service { display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--text-dim); text-decoration: none; }
  .service svg { width: 15px; height: 15px; stroke: var(--text-dim); fill: none; }
  .maps-link { margin-left: auto; color: var(--sign-blue); }

  .stat-row { display: flex; gap: 18px; padding: 12px 16px 16px; }
  .stat { display: flex; flex-direction: column; }
  .stat-num { font-family: var(--font-mono); font-size: 22px; font-weight: 700; line-height: 1; }
  .stat-num-label { font-size: 10px; color: var(--text-dim); letter-spacing: 0.06em; margin-top: 3px; }

  footer.legal { max-width: 1180px; margin: 34px auto 0; padding: 16px 20px 0; border-top: 1px solid var(--line); font-size: 12px; color: var(--text-dim); }
  footer.legal a { color: var(--sign-blue); }

  @media (max-width: 640px) {
    h1 { font-size: 24px; }
    .route-badge { font-size: 26px; }
  }
""" + WIDGETS_CSS

# DA « noir + doré » (même direction que Leakpok) : couche posée après les
# styles de base. Source unique partagée avec index.html (scripts/apply_theme.py).
FONT_IMPORT = "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');"
# Le jeu garde le noir et doré ; le reste du site ajoute des couleurs claires et sobres par-dessus.
GAME_THEME_CSS = (ROOT / "scripts" / "theme_gold.css").read_text(encoding="utf-8")
THEME_CSS = GAME_THEME_CSS.replace(
    "/* DA-GOLD:end */", (ROOT / "scripts" / "theme_clair.css").read_text(encoding="utf-8") + "/* DA-GOLD:end */")
# Le thème est inséré en dernier dans chaque <style> (après HUB_CSS sur les
# hubs), comme le fait apply_theme.py : il doit rester la couche finale.
PAGE_CSS = FONT_IMPORT + "\n" + PAGE_CSS


def render_glossary_page(all_routes):
    # Page visée : « aire de repos à proximité / près de moi / autour de moi ». Le bouton cherche ici même les aires
    # les plus proches (à vol d'oiseau), avec leur sens et leurs restaurants ; la différence repos / service reste en dessous.
    n_aires = sum(len(r["aires"]) for r in all_routes)
    title = "Aire de repos à proximité avec restaurant : la plus proche de vous"
    description = (
        f"Trouvez en un clic l'aire de repos la plus proche de vous : distance, sens de circulation et "
        f"restaurants. {n_aires} aires avec restaurant sur {len(all_routes)} autoroutes françaises, gratuit."
    )
    proches = [
        [a["name"], r["id"], None if a["name"] in DIRECTION_A_VERIFIER else direction_of(r, "forward" if a.get("direction") == "forward" else "reverse"),
         round(a["lat"], 4), round(a["lng"], 4),
         f"../aires/{r['id'].lower()}/{a['_slug']}/", ", ".join(dict.fromkeys(x["n"] for x in a.get("restaurants", [])))]
        for r in all_routes for a in r["aires"]
    ]
    route_chips = "".join(
        f'<a class="chip" href="../aires/{r["id"].lower()}/">{r["id"]}</a>'
        for r in sorted(all_routes, key=route_sort_key)
    )
    faq = [
        (
            "Comment trouver l'aire de repos la plus proche de moi ?",
            "Touchez « Me localiser » en haut de cette page : votre téléphone donne votre position, et "
            "Rest'Autoroute affiche les aires avec restaurant les plus proches, avec leur distance, leur sens de "
            "circulation et leurs restaurants. Votre position reste sur votre téléphone.",
        ),
        (
            "Qu'est-ce qu'une aire de repos ?",
            "Une aire de repos est un espace aménagé le long d'une autoroute pour permettre aux "
            "automobilistes de faire une pause : parking, tables de pique-nique, toilettes. Dans le "
            "langage courant, le terme désigne aussi les aires avec restaurant et carburant, plus "
            "précisément appelées aires de service.",
        ),
        (
            "Quelle est la différence entre une aire de repos et une aire de service ?",
            "Une aire de repos, au sens strict, ne propose que du stationnement et des sanitaires, sans "
            "commerce. Une aire de service ajoute au moins une station-service, et souvent un "
            "restaurant, une boutique ou une borne de recharge électrique. Toutes les aires référencées "
            "sur Rest'Autoroute ont au moins un restaurant : ce sont donc, au sens strict, des aires de "
            "service — même si beaucoup d'automobilistes continuent de les appeler aires de repos.",
        ),
        (
            "Toutes les aires de repos ont-elles un restaurant ?",
            "Non. Certaines aires de repos ne proposent que des toilettes et un parking, sans aucun "
            "commerce. Rest'Autoroute référence uniquement les aires qui ont au moins un restaurant, sur "
            "49 autoroutes françaises.",
        ),
        (
            "Comment trouver une aire de repos sur mon trajet d'autoroute ?",
            "Choisissez votre autoroute dans le simulateur de la page d'accueil, ou indiquez votre trajet "
            "complet (ville de départ et d'arrivée) pour voir toutes les aires avec restaurant sur votre "
            "parcours, classées par kilomètre.",
        ),
    ]
    faq_html = "".join(f'<details class="faq-item"><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)

    ld_json = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rest'Autoroute", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Aire de repos", "item": f"{DOMAIN}/aire-de-repos/"},
        ],
    }
    faq_ld_json = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq
        ],
    }

    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{DOMAIN}/aire-de-repos/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{DOMAIN}/aire-de-repos/">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="../icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<script>{WIDGETS_JS}</script>
<script type="application/ld+json">{json.dumps(ld_json, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq_ld_json, ensure_ascii=False)}</script>
<style>
{PAGE_CSS}
{HUB_CSS}

{THEME_CSS}</style>
</head>
<body>
{SVG_DEFS}
{TOP_AD_HTML}
<div class="hero">
  <div class="brand">
    <a href="../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">L'aire de repos avec restaurant la plus proche de vous, en un clic.</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Accueil</a></div>
</div>
<div class="page">
  <div class="console route-sign">
    <h1 class="route-h1" style="font-size:19px; margin-bottom:14px;">Aire de repos la plus proche de vous</h1>
    <button class="locate-btn" id="procheBtn" type="button">
      <svg viewBox="0 0 24 24"><use href="#i-locate"/></svg>
      <span>Me localiser</span>
    </button>
    <p class="proche-note" id="procheStatus" role="status">Les aires avec restaurant les plus proches, avec leur sens de circulation.</p>
    <ol class="proches" id="procheListe" hidden></ol>
  </div>

  <p class="context">Ou choisissez directement votre autoroute :</p>
  <div class="filters" style="margin-top:10px;">{route_chips}</div>
  <p class="context">Plusieurs autoroutes ? <a href="../aire-de-repos-sur-mon-trajet/" style="color:var(--gold)">Toutes les aires sur votre trajet</a>, dans l'ordre.</p>

  <h2 class="route-h1" style="font-size:17px; margin:26px 0 10px;">Aire de repos ou aire de service : quelle différence ?</h2>
  <p class="lead">
    Une <strong>aire de repos</strong> est un espace aménagé en bord d'autoroute pour faire une pause :
    parking, sanitaires, parfois des tables de pique-nique. Dans le langage courant, on appelle souvent
    « aire de repos » n'importe quelle aire d'autoroute — y compris celles qui ont un restaurant, une
    station-service ou une boutique, techniquement appelées <strong>aires de service</strong>.
    Rest'Autoroute référence uniquement les aires avec au moins un restaurant, sur {len(all_routes)} autoroutes
    françaises.
  </p>

  <div class="faq">
    <p class="faq-title">QUESTIONS FRÉQUENTES</p>
    {faq_html}
  </div>

  <footer class="legal"><a href="../">← Retour à Rest'Autoroute</a>{LEGAL_LINKS_HTML}</footer>
  {FEEDBACK_WIDGET_HTML}
</div>
<style>
  .page #procheBtn {{ display: flex; align-items: center; width: 100%; min-height: 54px; border-radius: 14px; font: 700 16px var(--font-body); justify-content: center; gap: 8px; }}
  .page #procheBtn svg {{ width: 20px; height: 20px; flex: none; stroke: currentColor; fill: none; }}
  .page #procheBtn:disabled {{ opacity: .65; }}
  .proche-note {{ margin: 10px 2px 0; font-size: 14px; line-height: 1.45; color: var(--text-dim); }}
  .proches {{ list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 8px; }}
  .proches a {{ display: block; padding: 12px 14px; border: 1px solid var(--line, #d8dee4); border-radius: 12px; text-decoration: none; color: inherit; background: var(--panel, #fff); }}
  .proches b {{ display: block; font-size: 15px; }}
  .proches .km {{ float: right; font-weight: 700; color: var(--bouton, #1f5568); margin-left: 8px; }}
  .proches small {{ display: block; margin-top: 3px; font-size: 13px; line-height: 1.4; color: var(--text-dim); }}
</style>
<script>
(function () {{
  // [nom, autoroute, direction, lat, lng, page, restaurants]
  var AIRES = {json.dumps(proches, ensure_ascii=False, separators=(",", ":"))};
  var btn = document.getElementById("procheBtn"), statut = document.getElementById("procheStatus"), liste = document.getElementById("procheListe");
  function km(a, b, c, d) {{
    var r = Math.PI / 180, x = Math.sin((c - a) * r / 2), y = Math.sin((d - b) * r / 2);
    return 12742 * Math.asin(Math.sqrt(x * x + Math.cos(a * r) * Math.cos(c * r) * y * y));
  }}
  function el(t, txt, c) {{ var e = document.createElement(t); if (txt) e.textContent = txt; if (c) e.className = c; return e; }}
  btn.addEventListener("click", function () {{
    if (window.gtag) gtag("event", "locate_me", {{ action: "click", mode: "proche" }});
    if (!navigator.geolocation) {{ statut.textContent = "La localisation n'est pas disponible sur cet appareil. Choisissez votre autoroute ci-dessous."; return; }}
    btn.disabled = true; statut.textContent = "Localisation en cours…";
    navigator.geolocation.getCurrentPosition(function (pos) {{
      btn.disabled = false;
      var la = pos.coords.latitude, lo = pos.coords.longitude;
      var tri = AIRES.map(function (a) {{ return [km(la, lo, a[3], a[4]), a]; }}).sort(function (p, q) {{ return p[0] - q[0]; }}).slice(0, 6);
      liste.textContent = "";
      tri.forEach(function (p) {{
        var a = p[1], li = el("li"), l = el("a"), d = p[0];
        l.href = a[5];
        l.appendChild(el("span", (d < 10 ? d.toFixed(1).replace(".", ",") : Math.round(d)) + " km", "km"));
        l.appendChild(el("b", a[0]));
        l.appendChild(el("small", a[1] + (a[2] ? " · direction " + a[2] : "")));
        if (a[6]) l.appendChild(el("small", a[6]));
        li.appendChild(l); liste.appendChild(li);
      }});
      liste.hidden = false;
      statut.textContent = tri[0][0] > 40 ? "Aucune aire du site à moins de 40 km. Les plus proches, à vol d'oiseau :" : "Les plus proches à vol d'oiseau. Vérifiez le sens : l'aire doit être dans votre direction.";
      if (window.gtag) gtag("event", "locate_me", {{ action: "success", mode: "proche" }});
    }}, function (err) {{
      btn.disabled = false;
      statut.textContent = "Position introuvable. Choisissez votre autoroute ci-dessous.";
      if (window.gtag) gtag("event", "locate_me", {{ action: "error", error_code: err.code, mode: "proche" }});
    }}, {{ timeout: 15000, maximumAge: 300000 }});
  }});
}})();
</script>
</body>
</html>
"""


def load_editeur():
    data = json.loads(EDITEUR_PATH.read_text(encoding="utf-8")) if EDITEUR_PATH.exists() else {}
    missing = [k for k, v in data.items() if not k.startswith("_") and "À COMPLÉTER" in str(v)]
    if missing:
        print(f"ATTENTION : scripts/editeur.json incomplet ({', '.join(missing)}) : mentions légales à compléter.")
    return {k: html_escape(str(v)) for k, v in data.items()}


def html_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_static_page(slug, title, description, h1, body_html):
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{DOMAIN}/{slug}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{DOMAIN}/{slug}/">
<meta property="og:image" content="{DOMAIN}/icons/icon-512.png">
<link rel="icon" href="../icons/favicon-32.png" sizes="32x32">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8743184001828384" crossorigin="anonymous"></script>
<!-- Cloudflare Web Analytics : mesure d'audience sans cookie -->
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "28e84ac6da704a0198a160a7a8f61605"}}'></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-HBTCYGW0FW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  {CONSENT_JS}
  gtag('js', new Date());
  gtag('config', 'G-HBTCYGW0FW');
</script>
<style>
{PAGE_CSS}
.static-text {{ max-width: 760px; font-size: 14.5px; line-height: 1.65; }}
.static-text h2 {{ font-size: 16px; margin: 26px 0 8px; }}
.static-text p, .static-text li {{ margin: 0 0 10px; }}

{THEME_CSS}</style>
</head>
<body>
{SVG_DEFS}
<div class="hero">
  <div class="brand">
    <a href="../" style="text-decoration:none;"><div class="brand-mark"><svg viewBox="0 0 24 24"><use href="#i-road"/></svg></div></a>
    <div>
      <p class="brand-name">Rest'<span>Autoroute</span></p>
      <p class="tagline">{h1}</p>
    </div>
  </div>
  <div class="theme-note"><a href="../">← Accueil</a></div>
</div>
<div class="page">
  <h1 class="route-h1" style="font-size:19px; margin-bottom:14px;">{h1}</h1>
  <div class="static-text">
{body_html}
  </div>
  <footer class="legal"><a href="../">← Retour à Rest'Autoroute</a>{LEGAL_LINKS_HTML}</footer>
</div>
</body>
</html>
"""


def render_trip_page(all_routes):
    n_aires = sum(len(r["aires"]) for r in all_routes)
    faq = [
        ("Comment trouver les aires de repos sur mon trajet ?",
         "Indiquez votre ville de départ et votre ville d'arrivée, puis lancez le calcul. Vous obtenez les aires avec "
         "restaurant dans l'ordre où vous les rencontrerez, avec la distance et le temps estimé."),
        ("Comment connaître la prochaine aire quand je suis déjà sur la route ?",
         "Demandez à un passager d'ouvrir le site et d'utiliser « Me localiser ». Ne consultez pas votre téléphone en conduisant."),
        ("Toutes les aires sont-elles affichées ?",
         f"Non : uniquement les aires avec au moins un restaurant, soit {n_aires} aires sur {len(all_routes)} autoroutes. "
         "Les aires de repos sans restaurant ne sont pas listées."),
        ("À quelle fréquence faut-il s'arrêter ?",
         "La Sécurité routière recommande une pause au moins toutes les deux heures, et dès les premiers signes de fatigue."),
    ]
    faq_html = "".join(f'<details class="faq-item"><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
    trips = [("Paris", "Lyon"), ("Paris", "Bordeaux"), ("Lyon", "Marseille"), ("Paris", "Lille"), ("Paris", "Toulouse"),
             ("Paris", "Strasbourg"), ("Lyon", "Montpellier"), ("Bordeaux", "Toulouse")]
    trip_chips = "".join(f'<button type="button" class="chip trip-chip" data-from="{a}" data-to="{b}">{a} → {b}</button>' for a, b in trips)
    route_chips = "".join(f'<a class="chip" href="../aires/{r["id"].lower()}/">{r["id"]}</a>' for r in sorted(all_routes, key=route_sort_key))
    body = f"""    <p>Indiquez votre départ et votre arrivée : vous verrez toutes les <strong>aires de repos avec restaurant sur votre
    trajet</strong>, dans l'ordre, avec la distance, l'heure de passage estimée et les enseignes présentes.</p>
    <style>
      .trip-form {{ display: grid; gap: 12px; margin: 18px 0; }}
      .trip-form label {{ display: grid; gap: 6px; font-size: 13px; font-weight: 600; }}
      .trip-form input {{ font: inherit; font-size: 16px; padding: 13px 14px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface-1); color: var(--text); width: 100%; box-sizing: border-box; }}
      .trip-form button {{ font: inherit; font-weight: 700; padding: 14px; border-radius: 12px; border: 0; cursor: pointer; }}
      .trip-chip {{ font: inherit; cursor: pointer; }}
    </style>
    <form class="trip-form" id="tripForm">
      <label>Départ <input id="tf" name="depart" placeholder="ex : Paris" autocomplete="off" required></label>
      <label>Arrivée <input id="tt" name="arrivee" placeholder="ex : Montpellier" autocomplete="off" required></label>
      <button type="submit">Voir les aires sur mon trajet</button>
    </form>
    <h2>Trajets fréquents</h2>
    <div class="filters">{trip_chips}</div>
    <h2>Déjà sur la route ?</h2>
    <p><a href="../?locate=1">Me localiser</a> pour trouver la prochaine aire avec restaurant (à faire par un passager).</p>
    <h2>Questions fréquentes</h2>
    <div class="faq">{faq_html}</div>
    <h2>Chercher par autoroute</h2>
    <div class="filters">{route_chips}</div>
    <script>
      (function () {{
        // Les villes passent par sessionStorage, pas par l'URL : elles ne partent pas vers Analytics ou AdSense.
        function go(from, to) {{
          try {{ sessionStorage.setItem("restautoroute-trip", JSON.stringify({{ from: from, to: to }})); }} catch (e) {{}}
          location.href = "../?trajet=1";
        }}
        document.getElementById("tripForm").addEventListener("submit", function (e) {{
          e.preventDefault(); go(document.getElementById("tf").value.trim(), document.getElementById("tt").value.trim());
        }});
        document.querySelectorAll(".trip-chip").forEach(function (b) {{
          b.addEventListener("click", function () {{ go(b.dataset.from, b.dataset.to); }});
        }});
      }})();
    </script>"""
    page = render_static_page(
        "aire-de-repos-sur-mon-trajet",
        "Aires de repos sur mon trajet, avec restaurant",
        "Entrez votre départ et votre arrivée : toutes les aires de repos avec restaurant sur votre trajet, dans l'ordre, avec l'heure de passage estimée.",
        "Aires de repos sur mon trajet",
        body,
    )
    return page.replace(SVG_DEFS + "\n", SVG_DEFS + "\n" + TOP_AD_HTML + "\n", 1)


def render_game_page(all_routes):
    """Version jeu du site (/jeu/). Pas de bannière du haut ici : des boutons à toucher juste à côté d'une annonce
    provoquent des clics involontaires, ce qu'AdSense interdit."""
    aires, route_ids = [], []
    for route in sorted(all_routes, key=route_sort_key):
        route_ids.append(route["id"])
        for a in sorted(route["aires"], key=lambda a: a["pk"]):
            sens = a.get("direction")
            city = direction_of(route, sens) if sens and a["name"] not in DIRECTION_A_VERIFIER else None
            aires.append([f"{route['id'].lower()}/{a['_slug']}", route["id"], a["name"], round(a["lat"], 5), round(a["lng"], 5),
                          f"direction {city}" if city else "", list(dict.fromkeys(r["n"] for r in a["restaurants"])),
                          int(any(r["t"] == "pizza" for r in a["restaurants"]))])

    options = "".join(f'<option value="{jeu_page.game_url(c, jeu_page.lang_for(c, "fr"))}">{jeu_page.country_name(c, "fr")}</option>' for c in jeu_page.PAYS)
    selector = f'<select class="j-pays" aria-label="Pays du jeu" onchange="location.href=this.value">{options}</select>'
    body = jeu_page.body("fr", "fr", aires, CLASSEMENT_URL, selector=selector)
    page = render_static_page(
        "jeu",
        f"Jeu des aires d'autoroute : {len(aires)} aires à collectionner",
        "Validez les aires où vous vous arrêtez, gagnez des points pour chaque autoroute empruntée, des badges et une place au classement. Gratuit, sans compte.",
        "Le jeu des aires d'autoroute",
        body,
    )
    page = page.replace(THEME_CSS, GAME_THEME_CSS, 1)
    return page.replace("</head>", f'<link rel="alternate" hreflang="fr" href="{DOMAIN}/jeu/">\n<link rel="alternate" hreflang="en" href="{DOMAIN}/en/game/">\n'
                        '<link rel="manifest" href="../manifest.webmanifest">\n'
                        '<link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">\n'
                        '<meta name="theme-color" content="#0d0e10">\n'
                        f"<script>{WIDGETS_JS}</script>\n</head>", 1)


def render_mentions_legales(ed):
    body = f"""    <h2>Éditeur du site</h2>
    <p>Le site restautoroute.fr est édité par {ed.get('nom', '')}, {ed.get('statut', '')}.<br>
    Adresse : {ed.get('adresse', '')}<br>
    SIRET : {ed.get('siret', '')}<br>
    E-mail : {ed.get('email', '')} · Téléphone : {ed.get('telephone', '')}</p>
    <p>Directeur de la publication : {ed.get('directeur_publication', '')}.</p>

    <h2>Hébergement</h2>
    <p>GitHub Pages, service de GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis (github.com).</p>

    <h2>Contenu et responsabilité</h2>
    <p>Les informations sur les aires et leurs restaurants proviennent de sources publiques (OpenStreetMap, sites des
    sociétés d'autoroutes et des enseignes) et de signalements d'utilisateurs. Elles sont fournies à titre indicatif et
    peuvent être incomplètes ou ne plus être à jour. Les distances et temps de trajet sont approximatifs. Le site ne
    remplace pas la signalisation routière ; ne le consultez pas en conduisant.</p>
    <p>Une erreur ? Utilisez le bouton « Signaler une erreur » présent sur chaque aire.</p>

    <h2>Propriété intellectuelle</h2>
    <p>Les noms et marques des enseignes citées appartiennent à leurs propriétaires respectifs et sont mentionnés à
    seule fin d'information. Données cartographiques © les contributeurs d'OpenStreetMap (licence ODbL).</p>

    <h2>Données personnelles</h2>
    <p>Voir la <a href="/confidentialite/">politique de confidentialité</a>.</p>"""
    return render_static_page(
        "mentions-legales",
        "Mentions légales | Rest'Autoroute",
        "Mentions légales du site Rest'Autoroute : éditeur, hébergeur, responsabilité.",
        "Mentions légales",
        body,
    )


def render_confidentialite(ed):
    body = f"""    <p>Cette page explique quelles données sont traitées quand vous utilisez restautoroute.fr, et pourquoi.
    Responsable du traitement : {ed.get('nom', '')} ({ed.get('email', '')}). Le site ne demande ni compte ni inscription.</p>

    <h2>Mesure d'audience (Google Analytics)</h2>
    <p>Avec votre accord, nous utilisons Google Analytics 4 (Google Ireland Ltd.) pour mesurer la fréquentation et
    l'usage des fonctionnalités (pages vues, recherches d'itinéraire, clics). Des cookies sont déposés uniquement si vous
    l'acceptez. Durée de conservation des données : 14 mois.</p>

    <h2>Publicité (Google AdSense)</h2>
    <p>Le site est financé par des annonces Google AdSense. Avec votre accord, Google et ses partenaires utilisent des
    cookies pour afficher des annonces personnalisées et en mesurer la performance. Sans accord, des annonces non
    personnalisées peuvent s'afficher. En savoir plus :
    <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow">comment Google utilise les données des sites partenaires</a>.</p>

    <h2>Votre consentement</h2>
    <p>Au premier passage, un message de consentement (outil certifié de Google, conforme au cadre IAB TCF) vous permet
    d'accepter, de refuser ou de personnaliser ces cookies. Vous pouvez changer d'avis à tout moment avec le lien
    « Gérer les cookies » en bas de chaque page.</p>

    <h2>Choix du pays</h2>
    <p>Sur l'accueil, le fuseau horaire de votre appareil est lu dans votre navigateur pour ouvrir la version du pays où vous
    vous trouvez. Il ne nous est pas envoyé. Si vous choisissez vous-même la France, ce choix est gardé dans votre navigateur.</p>

    <h2>Recherche d'itinéraire et géolocalisation</h2>
    <p>Si vous tapez une adresse, elle est envoyée à Nominatim (OpenStreetMap Foundation) pour obtenir ses coordonnées.
    Si vous utilisez « Me localiser », votre navigateur vous demande l'autorisation ; votre position n'est pas enregistrée
    par nous. Les coordonnées de départ et d'arrivée sont envoyées au service de calcul d'itinéraire OSRM
    (router.project-osrm.org) pour calculer le trajet.</p>

    <h2>Jeu des aires</h2>
    <p>Dans le jeu, votre position sert uniquement à vérifier, sur votre appareil, que vous êtes sur une aire ou que vous
    roulez sur une autoroute : elle ne nous est pas envoyée. Pendant un trajet, votre téléphone télécharge le tracé des
    autoroutes du secteur (un carré d'environ 100 km de côté) et fait la comparaison lui-même ; votre itinéraire n'est pas
    enregistré. Les aires validées, les autoroutes empruntées, leur date, vos cartes et vos corrections sont enregistrées dans le stockage local de votre
    navigateur, sans compte ; effacer les données du site les supprime. Une correction envoyée depuis le jeu contient aussi un
    code aléatoire, qui permet d'attribuer les points une fois la correction vérifiée. Si vous avez accepté la mesure
    d'audience, Google Analytics compte les validations, sans le nom de l'aire.</p>
    <p>Le classement est facultatif. Si vous y participez, votre pseudo, votre score, votre nombre d'aires et votre nombre
    d'autoroutes sont publiés. Pour calculer le score, la liste de vos aires, de vos autoroutes et de vos cartes rares, vos badges, le code tiré au hasard qui sert au tirage des cartes et vos codes de correction sont envoyés à notre serveur, hébergé par
    Cloudflare (Cloudflare, Inc., États-Unis ; base de données dans l'Union européenne), sans être conservés. Votre adresse IP
    y sert à limiter les abus et n'est pas enregistrée par nous. « Quitter le classement », dans le jeu, efface votre pseudo
    et votre score immédiatement.</p>

    <h2>Signalements et sondage</h2>
    <p>Les signalements d'erreur et les réponses au sondage sont transmis via Formspree (Formspree, Inc., États-Unis) :
    votre message, le type de signalement, l'aire et la page concernées. Aucune adresse e-mail n'est demandée ;
    n'indiquez pas de données personnelles dans le message.</p>

    <h2>Polices de caractères</h2>
    <p>Les polices sont chargées depuis Google Fonts, ce qui transmet votre adresse IP à Google.</p>

    <h2>Transferts hors de l'Union européenne</h2>
    <p>Certains prestataires (Google, Formspree, GitHub, Cloudflare) peuvent traiter des données aux États-Unis, dans le cadre du
    Data Privacy Framework UE–États-Unis ou de clauses contractuelles types.</p>

    <h2>Vos droits</h2>
    <p>Vous disposez d'un droit d'accès, de rectification, d'effacement, d'opposition et de limitation sur vos données.
    Pour l'exercer : {ed.get('email', '')}. Vous pouvez aussi saisir la CNIL (cnil.fr).</p>"""
    return render_static_page(
        "confidentialite",
        "Politique de confidentialité et cookies | Rest'Autoroute",
        "Données personnelles et cookies sur Rest'Autoroute : mesure d'audience, publicité, consentement, vos droits.",
        "Politique de confidentialité",
        body,
    )


def build_sitemap(all_routes, brands):
    urls = [f"{DOMAIN}/", f"{DOMAIN}/aires/", f"{DOMAIN}/aire-de-repos/", f"{DOMAIN}/prix-carburant-autoroute/", f"{DOMAIN}/prix-peage-autoroute/", f"{DOMAIN}/calendrier-bison-fute-2027/", f"{DOMAIN}/aire-de-repos-sur-mon-trajet/", f"{DOMAIN}/jeu/", f"{DOMAIN}/restaurants/", f"{DOMAIN}/mentions-legales/", f"{DOMAIN}/confidentialite/"]
    for r in all_routes:
        slug = r["id"].lower()
        urls.append(f"{DOMAIN}/aires/{slug}/")
        for aire in r["aires"]:
            urls.append(f"{DOMAIN}/aires/{slug}/{aire['_slug']}/")
    for b in brands:
        urls.append(f"{DOMAIN}/restaurants/{b['slug']}/")
        for route_id, entries in b["routes_map"].items():
            if is_thin_brand_route(entries):
                continue
            urls.append(f"{DOMAIN}/restaurants/{b['slug']}/{route_id.lower()}/")
    body = "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'


def build_robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\nSitemap: {DOMAIN}/sitemap-pays.xml\n"


def cleanup_stale(dir_path, keep_names):
    """Remove generated subdirectories that no longer correspond to current
    data (removed/renamed aire, route, or brand), so stale pages don't linger."""
    if not dir_path.exists():
        return
    for child in dir_path.iterdir():
        if child.is_dir() and child.name not in keep_names:
            shutil.rmtree(child)


def main():
    routes = load_routes()
    for route in routes:
        assign_slugs(route)

    geo_cache = load_geocode_cache()
    total_aires = sum(len(r["aires"]) for r in routes)
    done = 0
    for route in routes:
        for aire in route["aires"]:
            aire["_geo"] = geocode(aire["lat"], aire["lng"], geo_cache)
            done += 1
            if done % 25 == 0:
                print(f"Geocoded {done}/{total_aires} aires...")
    save_geocode_cache(geo_cache)

    ev_cache = json.loads(EV_CACHE_PATH.read_text(encoding="utf-8")) if EV_CACHE_PATH.exists() else {}
    for route in routes:
        for aire in route["aires"]:
            aire["_ev"] = ev_cache.get(f"{aire['lat']:.5f},{aire['lng']:.5f}")

    aires_dir = ROOT / "aires"
    aires_dir.mkdir(exist_ok=True)

    (aires_dir / "index.html").write_text(partage.ajouter(render_hub_page(routes)), encoding="utf-8")

    glossary_dir = ROOT / "aire-de-repos"
    glossary_dir.mkdir(exist_ok=True)
    (glossary_dir / "index.html").write_text(partage.ajouter(render_glossary_page(routes)), encoding="utf-8")

    if ex.CARBU["aires"]:
        t, d, body = ex.page_carburants(routes, sens_heading, direction_of)
        html = render_static_page("prix-carburant-autoroute", t, d, "Prix des carburants sur autoroute", body)
        html = html.replace("<style>\n", "<style>\n.static-text h3 { font-size: 15px; margin: 18px 0 4px; }\n", 1).replace(f"{SVG_DEFS}\n", f"{SVG_DEFS}\n{TOP_AD_HTML}\n", 1)
        (ROOT / "prix-carburant-autoroute").mkdir(exist_ok=True)
        (ROOT / "prix-carburant-autoroute" / "index.html").write_text(partage.ajouter(html), encoding="utf-8")

    # Préparer la route : jours chargés (Bison Futé) et prix du péage des grands trajets.
    for slug, h1, page, donnees in (("calendrier-bison-fute-2027", "Calendrier Bison Futé 2027 : quand partir ?", pr.page_bison, ("jours.json", pr.jours_json)),
                                    ("prix-peage-autoroute", "Prix du péage des grands trajets", pr.page_peages, ("trajets.json", pr.peages_json))):
        if (pr.BISON if slug.startswith("calendrier") else pr.PEAGES) is None:
            continue
        t, d, body = page(routes)
        html = render_static_page(slug, t, d, h1, body)
        html = html.replace("<style>\n", "<style>\n" + pr.CSS, 1).replace(f"{SVG_DEFS}\n", f"{SVG_DEFS}\n{TOP_AD_HTML}\n", 1)
        (ROOT / slug).mkdir(exist_ok=True)
        (ROOT / slug / "index.html").write_text(partage.ajouter(html), encoding="utf-8")
        (ROOT / slug / donnees[0]).write_text(donnees[1](), encoding="utf-8")

    trip_dir = ROOT / "aire-de-repos-sur-mon-trajet"
    trip_dir.mkdir(exist_ok=True)
    (trip_dir / "index.html").write_text(partage.ajouter(render_trip_page(routes)), encoding="utf-8")

    game_dir = ROOT / "jeu"  # contient aussi corrections.json, tenu à la main
    game_dir.mkdir(exist_ok=True)
    (game_dir / "aires.json").write_text(json.dumps(
        {r["id"]: [f"{r['id'].lower()}/{a['_slug']}" for a in r["aires"]] for r in routes}, separators=(",", ":")), encoding="utf-8")
    (game_dir / "index.html").write_text(partage.ajouter(render_game_page(routes)), encoding="utf-8")

    editeur = load_editeur()
    for slug, render in (("mentions-legales", render_mentions_legales), ("confidentialite", render_confidentialite)):
        page_dir = ROOT / slug
        page_dir.mkdir(exist_ok=True)
        (page_dir / "index.html").write_text(partage.ajouter(render(editeur)), encoding="utf-8")

    n_aire_pages = 0
    for route in routes:
        slug = route["id"].lower()
        route_dir = aires_dir / slug
        route_dir.mkdir(exist_ok=True)
        (route_dir / "index.html").write_text(partage.ajouter(render_route_page(route, routes)), encoding="utf-8")
        carte = ex.route_map(route, svg_seul=True)
        if carte: (route_dir / "carte.svg").write_text(carte, encoding="utf-8")

        for aire in route["aires"]:
            aire_dir = route_dir / aire["_slug"]
            aire_dir.mkdir(exist_ok=True)
            (aire_dir / "index.html").write_text(partage.ajouter(render_aire_page(aire, route, routes)), encoding="utf-8")
            n_aire_pages += 1

        cleanup_stale(route_dir, {a["_slug"] for a in route["aires"]})
    cleanup_stale(aires_dir, {r["id"].lower() for r in routes})

    brands = build_brands(routes)
    restaurants_dir = ROOT / "restaurants"
    restaurants_dir.mkdir(exist_ok=True)
    (restaurants_dir / "index.html").write_text(partage.ajouter(render_restaurants_hub_page(brands, routes)), encoding="utf-8")

    n_brand_pages = 0
    for brand in brands:
        brand_dir = restaurants_dir / brand["slug"]
        brand_dir.mkdir(exist_ok=True)
        (brand_dir / "index.html").write_text(partage.ajouter(render_brand_page(brand, routes)), encoding="utf-8")
        for route_id, entries in brand["routes_map"].items():
            route_dir = brand_dir / route_id.lower()
            route_dir.mkdir(exist_ok=True)
            (route_dir / "index.html").write_text(partage.ajouter(render_brand_route_page(brand, route_id, entries, routes)), encoding="utf-8")
            n_brand_pages += 1
        cleanup_stale(brand_dir, {rid.lower() for rid in brand["routes_map"]})
    cleanup_stale(restaurants_dir, {b["slug"] for b in brands})

    (ROOT / "sitemap.xml").write_text(build_sitemap(routes, brands), encoding="utf-8")
    (ROOT / "robots.txt").write_text(build_robots(), encoding="utf-8")

    print(
        f"Generated {len(routes)} route pages + {n_aire_pages} aire pages + "
        f"{len(brands)} brand hubs + {n_brand_pages} brand×route pages + hub + pages légales + sitemap.xml + robots.txt"
    )


if __name__ == "__main__":
    main()
