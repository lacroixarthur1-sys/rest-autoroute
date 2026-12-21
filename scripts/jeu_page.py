"""Remplit scripts/jeu.html pour un pays et une langue. Utilisé par generate_seo_pages.py (/jeu/) et pays/generate_pays.py."""
import json
import re
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE / "pays"))
from langues import NOMS, PAYS, langues_de  # noqa: E402
from langues_jeu import LOCALE, textes  # noqa: E402


def js(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def autoroutes():
    return json.loads((HERE / "pays" / "data" / "autoroutes.json").read_text(encoding="utf-8"))


def country_name(c, lang):
    return NOMS[lang][c]


def game_url(c, lang):
    if c == "fr":
        return "/jeu/" if lang == "fr" else "/en/game/"
    return f"/{c}/game/" if lang == PAYS[c][0] else f"/{c}/{lang}/game/"


def lang_for(c, lang):
    """La langue demandée si le pays l'a, sinon celle du pays."""
    return lang if lang in langues_de(c) or lang == PAYS[c][0] else PAYS[c][0]


def home_country(lang):
    return next((k for k in PAYS if PAYS[k][0] == lang), "fr") if lang != "en" else "fr"


def europe_url(lang):
    """Une page par langue ; l'Autriche utilise la page allemande."""
    return game_url("fr" if lang == "en" else next(k for k in PAYS if PAYS[k][0] == lang), lang) + "europe/"


def europe_langs():
    return list(dict.fromkeys(["fr", "en"] + [v[0] for v in PAYS.values()]))


def tabs(c, lang, here, home, cls="version-switch"):
    """Onglets communs à l'accueil et aux deux jeux."""
    w = textes(lang)
    items = (("home", home, "Trouver une aire"), ("game", game_url(c, lang), "Le jeu"), ("europe", europe_url(lang), "Autoroutes d'Europe"))
    g = lambda k: escape(w.get(k, k), quote=False)
    return f'<nav class="{cls}" aria-label="{g("Version du site")}">' + "".join(
        f'<span aria-current="page">{g(n)}</span>' if k == here else f'<a href="{u}">{g(n)}</a>' for k, u, n in items) + "</nav>"


def body(c, lang, aires, api, generic=(), selector="", home="../"):
    """aires : [id, autoroute, nom, lat, lng, sens affiché, restaurants, pizza (0/1)] ; c = "eu" : le jeu des autoroutes d'Europe, sans aires"""
    txt = textes(lang)
    src = (HERE / "jeu.html").read_text(encoding="utf-8")

    keep, drop = ("EUROPE", "AIRES") if c == "eu" else ("AIRES", "EUROPE")
    for a, b in (("<!--", "-->"), ("/*", "*/")):
        src = re.sub(re.escape(a + drop + b) + ".*?" + re.escape(a + "fin " + drop + b) + r"\n?", "", src, flags=re.S)
        for w in (keep, "fin " + keep):
            src = src.replace(a + w + b, "")

    def html(m):
        s = m[1]
        if lang != "fr":
            s = txt[s]
        return s if s.startswith("<strong>") else escape(s, quote=True).replace("&#x27;", "'")

    start = src.index("<style>")
    src = src[:start] + re.sub(r"\{\{(.+?)\}\}", html, src[start:])
    code = src[src.index("<script>"):]
    used = {k: v for k, v in txt.items() if k != v and json.dumps(k, ensure_ascii=False) in code}
    cfg = {"cc": c, "lang": lang, "loc": LOCALE[lang], "url": europe_url(lang) if c == "eu" else game_url(c, lang), "aire": "../aires/" if c == lang == "fr" else "../", "api": api,
           "noms": {k: country_name(k, lang) for k in autoroutes()}, "generic": sorted(set(generic)), "txt": used}
    for a, b in (("__CFG__", js(cfg)), ("__AIRES__.map", js(aires) + ".map"), ("__AUTO__", js(autoroutes())), ("__ONGLETS__", tabs("fr" if c == "eu" and lang == "en" else home_country(lang) if c == "eu" else c, lang, "europe" if c == "eu" else "game", home, "j-switch")),
                 ("__PAYS__", selector)) + ((("__EUROPE__", europe_url(lang)),) if c != "eu" else ()):
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    return src
