# Serveur du classement

Mise en place (une seule fois), depuis ce dossier :

1. `npx wrangler login`
2. `npx wrangler d1 create restautoroute-classement --jurisdiction=eu`, puis copier `database_id` dans `wrangler.toml`
3. `npx wrangler d1 execute restautoroute-classement --remote --file schema.sql`
4. `npx wrangler deploy`, puis copier l'adresse obtenue dans `CLASSEMENT_URL` (`scripts/generate_seo_pages.py`) et relancer le générateur

Retirer un pseudo :
`npx wrangler d1 execute restautoroute-classement --remote --command "DELETE FROM joueurs WHERE pseudo_cle = 'pseudo en minuscules'"`

Valider une correction : `python3 scripts/valider_correction.py CODE`

Le score est recalculé ici à partir des aires envoyées. Le passage réel sur l'aire est vérifié par le téléphone :
un tricheur motivé peut donc mentir, dans la limite de `MAX_DEBUT` puis `MAX_JOUR` aires.
