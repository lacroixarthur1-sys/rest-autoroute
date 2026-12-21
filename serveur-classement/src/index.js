// Classement du jeu Rest'Autoroute. Le score est calculé ici : le téléphone n'envoie que ses aires, ses autoroutes et ses codes.
// Un tableau par pays (aires + autoroutes + corrections), et un tableau « autoroutes » qui cumule tous les pays.
const PTS_AIRE = 10, PTS_CORR = 30, PTS_AUTOROUTE = 10, TOP = 50;
const MAX_DEBUT = 40, MAX_JOUR = 20; // aires plausibles à l'inscription, puis par jour (autoroutes : même limite)
const PAYS = ["fr", "es", "pt", "it", "de", "uk", "at", "pl", "gr", "nl", "be", "lu", "dk", "se", "fi", "ie", "cz", "sk", "hu", "si", "hr", "ro", "bg", "lt"];
const PAYS_AUTOROUTES = [...PAYS, "cy", "lv"]; // sans aire connue : autoroutes seulement
// Partout dans le pseudo ; puis, pour les mots qui en cachent d'innocents (technique, habite, dispute), au début d'un mot seulement.
const INTERDITS = /connard|conard|connasse|salope|salaud|putain|encul|couille|merde|batard|bougnoul|youpin|tapette|gouine|hitler|fuck|bitch|nigger|nigga|violeur|kurwa|chuj|pierdol|jebac|cazzo|stronz|puttan|vaffancul|merda|mierda|cabron|gilipoll|maricon|caralho|foder|scheiss|arschloch|wichser|fotze|faggot|klootzak|godverdom|kutwijf|kaelling|jävl|javla|fitta|vittu|perkele|huora|kurva|kokot|zmrd|jebat|jebem|kurac|picka|faszf|picsa|geci|muie|bybis|pyder|путка|курва|педераст|лайно|μαλακ|γαμω|γαμησ|πουστ|πουταν/;
const INTERDITS_DEBUT = /^(nique|pute|bite|chatte|pedes?$|negre|negro|nazi|porn|violer$|puta|hure|cunt|coño|cono$|cock$|dick$|pizda|troia$|zorra|hoer(en)?$|luder$|pica$|fasz|pula$|futui|curva$|peder$|ебан|пишка|кур$)/;

const cle = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

export function pseudoValide(p) {
  if (typeof p !== "string") return null;
  p = p.normalize("NFC").trim().replace(/ +/g, " ");
  // un seul alphabet par pseudo : mélanger latin, grec et cyrillique permettrait d'imiter le pseudo d'un autre
  if (!/^([\p{Script=Latin}0-9 _-]{3,16}|[\p{Script=Greek}0-9 _-]{3,16}|[\p{Script=Cyrillic}0-9 _-]{3,16})$/u.test(p) || !/\p{L}/u.test(p)) return null;
  const lettres = cle(p).replace(/0/g, "o").replace(/1/g, "i").replace(/3/g, "e").replace(/4/g, "a").replace(/5/g, "s");
  const k = lettres.replace(/[^a-zα-ωа-я]/g, "");
  const mots = [k, ...lettres.split(/[^a-zα-ωа-я]+/)];
  if (INTERDITS.test(k) || /restautoroute/.test(k) || mots.some((m) => INTERDITS_DEBUT.test(m))) return null;
  return p;
}

async function sha(s) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function donnees(env, chemin) {
  const r = await fetch(`${env.SITE}/${chemin}`, { cf: { cacheTtl: 300, cacheEverything: true } });
  if (!r.ok) throw new Error(`${chemin} : ${r.status}`);
  return r.json();
}

// Une aire française s'écrit a6/nom, une aire étrangère es/a-2/nom ; une autoroute s'écrit toujours fr/a6 ou es/a-2.
const pays = (id) => (id.split("/").length === 3 ? id.slice(0, 2) : "fr");
const autoroute = (id) => (id.split("/").length === 3 ? id : "fr/" + id).split("/").slice(0, 2).join("/");

async function scores(env, aires, autoroutes, codes) {
  const utiles = PAYS.filter((p) => aires.some((id) => pays(id) === p));
  const [liste, corr, ...parPays] = await Promise.all([
    donnees(env, "jeu/autoroutes.json"), donnees(env, "jeu/corrections.json"),
    ...utiles.map((p) => donnees(env, p === "fr" ? "jeu/aires.json" : `${p}/game/aires.json`)),
  ]);
  const existe = (k) => { const [p, r] = k.split("/"); return PAYS_AUTOROUTES.includes(p) && Object.hasOwn(liste[p] || {}, r); };
  const a = new Set(aires), t = {}, roulees = new Set(autoroutes.filter(existe));
  const declarees = roulees.size;
  const tableau = (p) => (t[p] ||= { points: 0, nombre: 0 });
  utiles.forEach((p, i) => {
    for (const ids of Object.values(parPays[i])) {
      const ici = ids.filter((id) => a.has(id));
      if (!ici.length) continue;
      tableau(p).nombre += ici.length;
      tableau(p).points += ici.length * PTS_AIRE * (ici.length === ids.length ? 2 : 1);
      if (existe(autoroute(ici[0]))) roulees.add(autoroute(ici[0])); // s'arrêter sur une aire, c'est rouler sur son autoroute
    }
  });
  for (const k of roulees) tableau(k.slice(0, 2)).points += PTS_AUTOROUTE;
  if (roulees.size) t.autoroutes = { points: roulees.size * PTS_AUTOROUTE, nombre: roulees.size };
  const ok = new Set(corr.validees), vus = new Set();
  for (const p of PAYS) for (const c of codes[p] || []) {
    if (vus.has(c)) continue;
    vus.add(c);
    if (ok.has(await sha(c))) tableau(p).points += PTS_CORR;
  }
  return { t, declarees };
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
        const tableau = new URL(req.url).searchParams.get("tableau") || "fr";
        if (tableau !== "autoroutes" && !PAYS.includes(tableau)) return rep({ erreur: "introuvable" }, 404);
        const { results } = await env.DB.prepare(
          "SELECT j.pseudo, s.points, s.nombre AS aires FROM scores s JOIN joueurs j ON j.id = s.id WHERE s.tableau = ? AND s.points > 0 ORDER BY s.points DESC, s.maj ASC LIMIT ?"
        ).bind(tableau, TOP).all();
        return rep({ top: results }, 200, { "Cache-Control": "public, max-age=30" });
      }
      if (req.method !== "POST" || (chemin !== "/score" && chemin !== "/quitter")) return rep({ erreur: "introuvable" }, 404);
      if (origine !== env.SITE) return rep({ erreur: "origine" }, 403);
      // L'adresse IP sert seulement à limiter les abus ; elle n'est pas enregistrée.
      if (env.LIMITE && !(await env.LIMITE.limit({ key: req.headers.get("CF-Connecting-IP") || "?" })).success) return rep({ erreur: "trop" }, 429);

      const texte = await req.text();
      if (texte.length > 200000) return rep({ erreur: "format" }, 400);
      let d;
      try { d = JSON.parse(texte); } catch { return rep({ erreur: "format" }, 400); }
      if (!d || typeof d.cle !== "string" || !/^[0-9a-f]{32}$/.test(d.cle)) return rep({ erreur: "format" }, 400);
      const id = await sha(d.cle);

      if (chemin === "/quitter") {
        await env.DB.batch(["scores", "joueurs"].map((t) => env.DB.prepare(`DELETE FROM ${t} WHERE id = ?`).bind(id)));
        return rep({ ok: true });
      }

      const codes = Array.isArray(d.codes) ? { fr: d.codes } : d.codes; // ancienne page : codes de la France seulement
      const autoroutes = d.autoroutes || [];
      if (!chaines(d.aires, /^([a-z]{2}\/)?[a-z0-9-]{1,40}\/[a-z0-9-]{1,90}$/, 2500) || !chaines(autoroutes, /^[a-z]{2}\/[a-z0-9-]{1,40}$/, 900) ||
          !codes || typeof codes !== "object" || !Object.entries(codes).every(([p, l]) => PAYS.includes(p) && chaines(l, /^[A-Z0-9]{8}$/, 200))) return rep({ erreur: "format" }, 400);
      const pseudo = pseudoValide(d.pseudo);
      if (!pseudo) return rep({ erreur: "pseudo" }, 400);
      const { t, declarees } = await scores(env, d.aires, autoroutes, codes);
      const parPays = PAYS.filter((p) => t[p]);
      const n = parPays.reduce((x, p) => x + t[p].nombre, 0), points = parPays.reduce((x, p) => x + t[p].points, 0);
      const { results: lignes } = await env.DB.prepare("SELECT tableau, points, nombre FROM scores WHERE id = ?").bind(id).all();
      const avant = await env.DB.prepare("SELECT aires, points, pseudo, inscrit FROM joueurs WHERE id = ?").bind(id).first();
      const maintenant = Date.now();
      const max = MAX_DEBUT + (avant ? Math.floor(MAX_JOUR * (maintenant - avant.inscrit) / 86400000) : 0);
      if (n > max || declarees > max) return rep({ erreur: "rythme" }, 422);
      const change = [];
      if (!avant || avant.points !== points || avant.aires !== n || avant.pseudo !== pseudo) {
        change.push(env.DB.prepare(
          "INSERT INTO joueurs (id, pseudo, pseudo_cle, points, aires, maj, inscrit) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?6) " +
          "ON CONFLICT(id) DO UPDATE SET pseudo = ?2, pseudo_cle = ?3, points = ?4, aires = ?5, maj = ?6"
        ).bind(id, pseudo, cle(pseudo), points, n, maintenant));
      }
      for (const [nom, s] of Object.entries(t)) {
        const l = lignes.find((x) => x.tableau === nom);
        if (!l || l.points !== s.points || l.nombre !== s.nombre) {
          change.push(env.DB.prepare(
            "INSERT INTO scores (id, tableau, points, nombre, maj) VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT(id, tableau) DO UPDATE SET points = ?3, nombre = ?4, maj = ?5"
          ).bind(id, nom, s.points, s.nombre, maintenant));
        }
      }
      for (const l of lignes) if (!t[l.tableau]) change.push(env.DB.prepare("DELETE FROM scores WHERE id = ? AND tableau = ?").bind(id, l.tableau));
      if (change.length) {
        try {
          await env.DB.batch(change); // tout ou rien
        } catch (e) {
          if (/UNIQUE/.test(String(e))) return rep({ erreur: "pris" }, 409);
          throw e;
        }
      }
      // Rang dans le tableau demandé et dans celui des autoroutes.
      const demande = PAYS.includes(d.pays) ? d.pays : "fr", rangs = {};
      for (const nom of [demande, "autoroutes"]) {
        const s = t[nom] || { points: 0, nombre: 0 };
        const { rang } = await env.DB.prepare("SELECT COUNT(*) + 1 AS rang FROM scores WHERE tableau = ? AND points > ?").bind(nom, s.points).first();
        rangs[nom] = { ...s, rang };
      }
      const moi = rangs[demande];
      return rep({ pseudo, points: moi.points, aires: moi.nombre, rang: moi.rang, autoroutes: rangs.autoroutes });
    } catch (e) {
      console.error(e);
      return rep({ erreur: "serveur" }, 500);
    }
  },
};
