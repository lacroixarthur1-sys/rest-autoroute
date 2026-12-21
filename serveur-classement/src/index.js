// Classement du jeu Rest'Autoroute. Le score est calculé ici : le téléphone n'envoie que ses aires et ses codes.
const PTS_AIRE = 10, PTS_CORR = 30, TOP = 50;
const MAX_DEBUT = 40, MAX_JOUR = 20; // aires plausibles à l'inscription, puis par jour
// Partout dans le pseudo ; puis, pour les mots qui en cachent d'innocents (technique, habite, dispute), au début d'un mot seulement.
const INTERDITS = /connard|conard|connasse|salope|salaud|putain|encul|couille|merde|batard|bougnoul|youpin|tapette|gouine|hitler|fuck|bitch|nigger|nigga|violeur/;
const INTERDITS_DEBUT = /^(nique|pute|bite|chatte|pedes?$|negre|negro|nazi|porn|violer$)/;

const cle = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

export function pseudoValide(p) {
  if (typeof p !== "string") return null;
  p = p.normalize("NFC").trim().replace(/ +/g, " ");
  if (!/^[\p{Script=Latin}0-9 _-]{3,16}$/u.test(p) || !/\p{Script=Latin}/u.test(p)) return null;
  const lettres = cle(p).replace(/0/g, "o").replace(/1/g, "i").replace(/3/g, "e").replace(/4/g, "a").replace(/5/g, "s");
  const k = lettres.replace(/[^a-z]/g, "");
  const mots = [k, ...lettres.split(/[^a-z]+/)];
  if (INTERDITS.test(k) || /restautoroute/.test(k) || mots.some((m) => INTERDITS_DEBUT.test(m))) return null;
  return p;
}

async function sha(s) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function donnees(env, nom) {
  const r = await fetch(`${env.SITE}/jeu/${nom}`, { cf: { cacheTtl: 300, cacheEverything: true } });
  if (!r.ok) throw new Error(`${nom} : ${r.status}`);
  return r.json();
}

async function score(env, aires, codes) {
  const [routes, corr] = await Promise.all([donnees(env, "aires.json"), donnees(env, "corrections.json")]);
  const a = new Set(aires);
  let points = 0, n = 0;
  for (const liste of Object.values(routes)) {
    const k = liste.filter((id) => a.has(id)).length;
    n += k;
    points += k * PTS_AIRE * (k === liste.length ? 2 : 1);
  }
  const ok = new Set(corr.validees);
  for (const c of new Set(codes)) if (ok.has(await sha(c))) points += PTS_CORR;
  return { points, n };
}

const chaines = (v, re, max) => Array.isArray(v) && v.length <= max && v.every((x) => typeof x === "string" && re.test(x));

export default {
  async fetch(req, env) {
    const origine = req.headers.get("Origin");
    const h = { "Access-Control-Allow-Origin": env.SITE, "Vary": "Origin", "Content-Type": "application/json; charset=utf-8" };
    const rep = (corps, status = 200, plus = {}) => new Response(JSON.stringify(corps), { status, headers: { ...h, ...plus } });
    try {
      if (req.method === "OPTIONS") {
        return new Response(null, { status: 204, headers: { ...h, "Access-Control-Allow-Methods": "GET, POST", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400" } });
      }
      const chemin = new URL(req.url).pathname;
      if (req.method === "GET" && chemin === "/top") {
        const { results } = await env.DB.prepare("SELECT pseudo, points, aires FROM joueurs WHERE points > 0 ORDER BY points DESC, maj ASC LIMIT ?").bind(TOP).all();
        return rep({ top: results }, 200, { "Cache-Control": "public, max-age=30" });
      }
      if (req.method !== "POST" || (chemin !== "/score" && chemin !== "/quitter")) return rep({ erreur: "introuvable" }, 404);
      if (origine !== env.SITE) return rep({ erreur: "origine" }, 403);
      // L'adresse IP sert seulement à limiter les abus ; elle n'est pas enregistrée.
      if (env.LIMITE && !(await env.LIMITE.limit({ key: req.headers.get("CF-Connecting-IP") || "?" })).success) return rep({ erreur: "trop" }, 429);

      const texte = await req.text();
      if (texte.length > 40000) return rep({ erreur: "format" }, 400);
      let d;
      try { d = JSON.parse(texte); } catch { return rep({ erreur: "format" }, 400); }
      if (!d || typeof d.cle !== "string" || !/^[0-9a-f]{32}$/.test(d.cle)) return rep({ erreur: "format" }, 400);
      const id = await sha(d.cle);

      if (chemin === "/quitter") {
        await env.DB.prepare("DELETE FROM joueurs WHERE id = ?").bind(id).run();
        return rep({ ok: true });
      }

      if (!chaines(d.aires, /^[a-z0-9-]+\/[a-z0-9-]+$/, 500) || !chaines(d.codes, /^[A-Z0-9]{8}$/, 200)) return rep({ erreur: "format" }, 400);
      const pseudo = pseudoValide(d.pseudo);
      if (!pseudo) return rep({ erreur: "pseudo" }, 400);
      const s = await score(env, d.aires, d.codes);
      const avant = await env.DB.prepare("SELECT aires, points, pseudo, inscrit FROM joueurs WHERE id = ?").bind(id).first();
      const maintenant = Date.now();
      const max = MAX_DEBUT + (avant ? Math.floor(MAX_JOUR * (maintenant - avant.inscrit) / 86400000) : 0);
      if (s.n > max) return rep({ erreur: "rythme" }, 422);
      if (!avant || avant.points !== s.points || avant.aires !== s.n || avant.pseudo !== pseudo) {
        try {
          await env.DB.prepare(
            "INSERT INTO joueurs (id, pseudo, pseudo_cle, points, aires, maj, inscrit) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?6) " +
            "ON CONFLICT(id) DO UPDATE SET pseudo = ?2, pseudo_cle = ?3, points = ?4, aires = ?5, maj = ?6"
          ).bind(id, pseudo, cle(pseudo), s.points, s.n, maintenant).run();
        } catch (e) {
          if (/UNIQUE/.test(String(e))) return rep({ erreur: "pris" }, 409);
          throw e;
        }
      }
      const { rang } = await env.DB.prepare("SELECT COUNT(*) + 1 AS rang FROM joueurs WHERE points > ?").bind(s.points).first();
      return rep({ pseudo, points: s.points, aires: s.n, rang });
    } catch (e) {
      console.error(e);
      return rep({ erreur: "serveur" }, 500);
    }
  },
};
