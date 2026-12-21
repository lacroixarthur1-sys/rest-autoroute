"""Bouton « Partager » de l'en-tête, sur toutes les pages. Relancer dessus une page déjà équipée remplace l'ancien bouton."""
import json
import re
import sys
from html import escape
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent / "pays"))
from langues_jeu import textes  # noqa: E402

CSS = """<style>
.ra-share { flex: none; display: inline-flex; align-items: center; gap: 8px; min-height: 44px; padding: 8px 14px; border: 1px solid rgba(255,255,255,.45); border-radius: 10px; background: rgba(255,255,255,.12); color: #fff; font: 600 14px var(--font-body); cursor: pointer; touch-action: manipulation; }
.ra-share svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
@media (max-width: 760px) { .hero { gap: 12px 16px; } }
</style>"""
JS = """<script>
function raShare(b){
  var c=document.querySelector('link[rel="canonical"]'),u=c?c.href:location.href,l=b.querySelector('span'),avant=l.textContent;
  if(window.gtag)gtag('event','share',{method:navigator.share?'menu':'lien'});
  if(navigator.share){navigator.share({title:document.title,url:u}).catch(function(){});return}
  var non=function(){window.prompt(__COPIER__,u)};
  if(!navigator.clipboard){non();return}
  navigator.clipboard.writeText(u).then(function(){if(b.dataset.ok)return;b.dataset.ok=1;l.textContent=__OK__;setTimeout(function(){l.textContent=avant;delete b.dataset.ok},2500)},non);
}
</script>"""


def ajouter(html, lang="fr"):
    html = re.sub(r"[ \t]*<!--partage-->.*?<!--fin partage-->\n?", "", html, flags=re.S)
    t = textes(lang)
    dit = lambda k: json.dumps(t[k], ensure_ascii=False)
    bouton = (f'  <!--partage-->{CSS}{JS.replace("__COPIER__", dit("Copiez ce texte :")).replace("__OK__", dit("Lien copié ✓"))}'
              f'<button type="button" class="ra-share" onclick="raShare(this)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V4M8 7.5 12 3.5l4 4M7 11H5.5v9.5h13V11H17"/></svg><span>{escape(t["Partager"])}</span></button><!--fin partage-->\n')
    debut = html.index('<div class="hero">')
    fin = html.index("\n</div>", debut) + 1
    return html[:fin] + bouton + html[fin:]
