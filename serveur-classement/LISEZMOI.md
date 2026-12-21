# Serveur du classement

Mise en place (une seule fois), depuis ce dossier :

1. `npx wrangler login`
2. `npx wrangler d1 create restautoroute-classement --jurisdiction=eu`, puis copier `database_id` dans `wrangler.toml`
3. `npx wrangler d1 execute restautoroute-classement --remote --file schema.sql`, puis la même commande avec `migration-pays.sql`
4. `npx wrangler deploy`, puis copier l'adresse obtenue dans `CLASSEMENT_URL` (`scripts/generate_seo_pages.py`) et relancer le générateur

Mise à jour : publier d'abord le site (le serveur lit `/jeu/autoroutes.json`, `/jeu/aires.json` et `/<pays>/game/aires.json`),
puis la migration s'il y en a une, puis `npx wrangler deploy`.

Tableaux : un par pays (aires, autoroutes et corrections de ce pays), et `autoroutes`, le jeu séparé des autoroutes d’Europe.

Retirer un pseudo (les deux commandes) :
`npx wrangler d1 execute restautoroute-classement --remote --command "DELETE FROM scores WHERE id IN (SELECT id FROM joueurs WHERE pseudo_cle = 'pseudo en minuscules')"`
`npx wrangler d1 execute restautoroute-classement --remote --command "DELETE FROM joueurs WHERE pseudo_cle = 'pseudo en minuscules'"`

Valider une correction : `python3 scripts/valider_correction.py CODE`

Le score est recalculé ici à partir des aires et des autoroutes envoyées. Le passage réel est vérifié par le téléphone :
un tricheur motivé peut donc mentir, dans la limite de `MAX_DEBUT` puis `MAX_JOUR` aires (et autant d'autoroutes).
