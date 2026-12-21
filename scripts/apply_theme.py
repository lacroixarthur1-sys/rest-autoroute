#!/usr/bin/env python3
"""Applique le thème du site (theme_gold.css + couleurs de theme_clair.css) à index.html et aux pages
déjà générées, sans relancer generate_seo_pages.py.

Idempotent : remplace le bloc entre les marqueurs DA-GOLD s'il existe déjà,
sinon l'insère juste avant le premier </style>. Ajoute l'@import d'Inter en
tête du <style> et met à jour la theme-color.

  python3 scripts/apply_theme.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = (ROOT / "scripts" / "theme_gold.css").read_text(encoding="utf-8").replace(
    "/* DA-GOLD:end */", (ROOT / "scripts" / "theme_clair.css").read_text(encoding="utf-8") + "/* DA-GOLD:end */")
FONT_IMPORT = "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');"
BLOCK_RE = re.compile(r"/\* DA-GOLD:start.*?/\* DA-GOLD:end \*/\n?", re.S)

# Scripts signalement / sondage : remplace l'ancienne version (ou une
# précédente injection) par scripts/widgets.js.
FORMSPREE_URL = "https://formspree.io/f/xdenkryr"
WIDGETS = (ROOT / "scripts" / "widgets.js").read_text(encoding="utf-8").replace("__FORMSPREE_URL__", FORMSPREE_URL)
WIDGETS_RE = re.compile(
    r"<script>(?:\s*function reportAireError|\s*function sendFeedback|/\* RA-WIDGETS ).*?</script>", re.S
)


def apply(html: str) -> str:
    html, n = WIDGETS_RE.subn(lambda _: "<script>" + WIDGETS + "</script>", html, count=1)
    if n == 0:
        raise ValueError("bloc widgets introuvable")
    if "/* DA-GOLD:start" in html:
        html = BLOCK_RE.sub(lambda _: THEME, html, count=1)
    else:
        i = html.index("</style>")
        html = html[:i] + "\n" + THEME + html[i:]
    if FONT_IMPORT not in html:
        html = html.replace("<style>\n", "<style>\n" + FONT_IMPORT + "\n", 1)
    html = re.sub(r'<meta name="theme-color" content="[^"]*">', '<meta name="theme-color" content="#24596e">', html)
    return html


def main():
    pages = [ROOT / "index.html"]
    for d in ("aires", "restaurants", "aire-de-repos"):  # pas « jeu » : il garde le noir et doré
        pages += sorted((ROOT / d).rglob("index.html"))
    changed = 0
    for p in pages:
        old = p.read_text(encoding="utf-8")
        new = apply(old)
        if new != old:
            p.write_text(new, encoding="utf-8")
            changed += 1
    print(f"{changed}/{len(pages)} pages mises à jour")


if __name__ == "__main__":
    main()
