# Versions étrangères

- `langues.py` : pays, langues de chaque pays, fuseaux horaires et textes généraux
- `langues_accueil.py`, `langues_jeu.py` : textes de l'accueil et du jeu (en, es, pt, it, de, pl, el)
- `textes/<langue>.json` : tous les textes des autres langues, un fichier par langue
- `data/<pays>.json` : aires avec restauration, tirées d'OpenStreetMap (licence ODbL)
- `data/axes.json` : longueur des autoroutes, villes aux deux bouts, position des aires (pour le curseur)
- `data/noms.json` : nom de chaque pays dans chaque langue
- `accueil.py` : l'accueil de chaque pays est l'`index.html` français, traduit phrase par phrase. Une modification de
  `index.html` profite donc à tous ; si une phrase attendue a changé, la génération s'arrête et dit laquelle.
- `voyageurs.py` : pages en français pour les voyageurs (titres « où manger », conseils, liens depuis les autoroutes qui mènent à la frontière)
- `generate_pays.py` : génère `/es/`, `/be/fr/`, `/en/`… ; à lancer **après** `scripts/generate_seo_pages.py`.
  Il met aussi à jour la redirection par fuseau horaire et la liste des pays dans `index.html`.

Refaire les données (exemple : Espagne) :

1. `pip install osmium numpy`, puis télécharger `https://download.geofabrik.de/europe/spain-latest.osm.pbf`
2. `python3 scripts/pays/extract_osm.py spain-latest.osm.pbf brut/es.json`
3. `python3 scripts/pays/build_data.py brut frontieres.geojson es`
4. avec les extraits de **tous** les pays dans `brut` (France comprise) :
   `python3 scripts/pays/build_autoroutes.py brut frontieres.geojson`
   puis `python3 scripts/pays/build_axes.py brut frontieres.geojson frontieres_50m.geojson cities5000.txt places.geojson`
   et `python3 scripts/pays/build_contours.py frontieres.geojson` (contour du pays derrière la carte du jeu)
5. `python3 scripts/generate_seo_pages.py && python3 scripts/pays/generate_pays.py`

Frontières et villes : Natural Earth (`ne_10m_admin_0_countries`, `ne_50m_admin_0_countries`, `ne_10m_populated_places`), GeoNames (`cities5000`).

Le sens de circulation est déduit du côté de l'autoroute où se trouve l'aire ; il n'est pas affiché quand le calcul est douteux.
Les corrections manuelles faites dans `data/` sont perdues si on refait l'étape 3.

Malte et l'Estonie n'ont pas d'autoroute. Chypre, la Lettonie, l'Albanie, la Bosnie-Herzégovine, la Macédoine du Nord et le
Monténégro n'ont (presque) aucune aire avec restaurant connue : ils ne sont que dans le jeu « Autoroutes d'Europe » (`JEU_SEUL`
dans `langues.py`, `PAYS_AUTOROUTES` dans `serveur-classement/src/index.js`).

Balkans (Albanie, Bosnie, Macédoine du Nord, Monténégro) : ajoutés sans refaire toute l'Europe, avec leurs extraits seuls dans un
dossier BRUT et le mode « ajout » de `build_autoroutes.py` (tracé ajouté aux tuiles existantes) et de `build_axes.py` (ajouté à
`jeu/europe.json`). Albanie : toutes les routes classées autoroute (A1, SH2 Tirana–Durrës, SH4…) ; ailleurs les A seulement.
Kosovo pas ajouté (pays non reconnu par la Serbie, qui a sa version du site).

# Jeux

Deux jeux, une seule source, `../jeu.html` (parties `AIRES` et `EUROPE`), remplie par `../jeu_page.py` :

- les aires, un jeu et un classement par pays : `/jeu/`, `/es/game/`…
- les autoroutes d'Europe, un seul classement : `/jeu/europe/`, `/es/game/europe/`…

- `data/autoroutes.json` et `/jeu/routes/` : autoroutes reconnues quand on roule dessus ; `/jeu/europe.json` : la carte
- L'identifiant `id` de chaque aire dans `data/<pays>.json` sert à la progression des joueurs : ne pas le modifier.

Partage : `../partage.py` ajoute le bouton « Partager » dans l'en-tête de chaque page écrite par les deux générateurs.

## Hors d'Europe

- Suisse et Maroc : comme les autres pays, autoroutes comprises dans le jeu « Autoroutes d'Europe ».
- Turquie, Japon, Corée du Sud (`HORS_EUROPE` dans `langues.py`, même liste dans `serveur-classement/src/index.js`) : jeu des
  aires seulement. Leurs autoroutes comptent dans leur propre pays, pas sur la carte ni dans le classement d'Europe.
- Japon et Corée : les autoroutes ont un nom (`noms` dans `data/jp.json` et `data/kr.json`), et `data/enseignes_<pays>.json`
  donne le nom anglais des enseignes pour les pages en anglais. Le Japon roule à gauche (`LEFT_DRIVING`).

## États-Unis, Canada, Australie

- Aussi dans `HORS_EUROPE` : jeu des aires seulement. L'Australie roule à gauche.
- Beaucoup d'aires sont des « truck stops » à une sortie, ouverts aux deux sens : un sens n'est affiché que si le nom en donne un (`SENS_NOM` dans `build_data.py`).
- Numéros : I10 → I-10, NB2 → NB-2 (`norm_ref`). Pages en anglais : « highway » au lieu de « motorway » (`highway()` dans `generate_pays.py`).
- Cartes : extraits Geofabrik us-northeast, us-midwest, us-south, us-west fusionnés en un seul `us.json`.
- Australie : extrait avec `extract_osm.py australia-latest.osm.pbf brut/au.json routes`, qui garde aussi les grandes routes
  nationales (« trunk » numérotées M, A ou B, comme la Highway 1 ou la Stuart Highway) et les relais routiers (« roadhouses »).

## Serbie, Norvège

- Textes : `textes/sr.json` (serbe en alphabet latin ; les noms d'aires en cyrillique sont translittérés par `latin_sr`) et `textes/nb.json`.
- Norvège : autoroutes connues par leur numéro européen (E6, E18), d'où `"no"` dans `E_ROUTES`. Carte sans le Svalbard.
- Pas ajoutés, faute d'aires avec restaurant dans OpenStreetMap : Albanie (8, la moitié sans nom), Kosovo (3), Bosnie (2),
  Macédoine du Nord, Monténégro, Ukraine et Moldavie (aucune). Russie et Biélorussie : non prévues.

## Brésil, Mexique, Chili, Argentine, Afrique du Sud, Malaisie, Indonésie, Taïwan

- Ajouter des pays **hors d'Europe** sans refaire les autres : mettre seulement leurs extraits dans un dossier BRUT, puis
  `build_autoroutes.py BRUT … ajout`, `build_axes.py BRUT … ajout` et `build_contours.py … ajout`. Les autres pays gardent
  leurs données ; les tuiles et la carte d'Europe ne changent pas.
- Grandes routes : `extract_osm.py X.pbf brut/xx-tout.json tronc` garde toutes les routes « trunk » numérotées, puis
  `filtre_tronc.py brut/xx-tout.json brut/xx.json MOTIF` ne garde que celles qui comptent. Motifs utilisés :
  za `N\d+`, mx `MEX\d+\w?`, br `[A-Z]{2}\d{3}\w?`, ar `(RN|RP)A?\d+`, cl `\d+[A-Z]?` ; my, tw, id : sans motif (autoroutes seulement).
- `GARDER` dans `build_data.py` : numéros gardés par pays (aussi pour les tracés). Malaisie : numéros E1, E2… (`E_ROUTES`).
- Aires sans nom (`VILLES_PROCHES`) : l'enseigne et la ville la plus proche, « Pronto Copec Vallenar ». Il faut passer
  `cities5000.txt` à `build_data.py`.
- Indonésie : autoroutes connues par leur nom (`nom_tol` : Jalan Tol Jakarta–Merak -> Tol Jakarta–Merak), aussi dans le
  calcul de trajet de `index.html`. Chili : « Ruta 5 » = « 5 » pour le calcul de trajet.
- Taïwan : chaque 服務區 a une aire de restauration, même si OpenStreetMap n'en indique pas ; noms des autoroutes en chinois.
- Langues : `pt-BR`, `zh-TW` et `id` (`textes/`). Un code à région (pt-BR) est choisi quand le téléphone est en « pt ».
- Identifiants d'autoroute : 40 caractères au plus (`slug`), sinon le serveur du classement refuse la partie.
- Pas ajoutés : Nouvelle-Zélande (6 aires) et Inde (des garages enregistrés comme aires ; 17 vraies aires, presque sans nom).

## Philippines, Thaïlande, Vietnam, Algérie

- Même méthode « ajout » et « tronc ». Motifs de `filtre_tronc.py` : th `\d{1,3}`, dz `A\d+|RN\d+\w?`, vn `CT\.\d+`, ph `E\d+`.
- Philippines : autoroutes connues par E1, E2 (`E_ROUTES`), aires sur Luçon seulement (carte limitée à Luçon). Site en anglais.
- Thaïlande : les grandes routes nationales (1, 2, 4…) comptent, comme en Australie ; les arrêts sont surtout des stations PTT,
  Bangchak ou Shell avec un Café Amazon. Arrêt sans nom : la station et la ville (« PTT นครราชสีมา », en anglais « PTT Nakhon Ratchasima »).
  Noms thaïs des villes pris dans les noms alternatifs de GeoNames. On roule à gauche. Textes : `textes/th.json`.
- Vietnam : autoroutes CT seulement (les routes QL mélangent des garages) ; arrêt sans nom : « Trạm dừng nghỉ » + ville. Textes : `textes/vi.json`.
- Algérie : site en français (comme le Maroc, un téléphone en arabe arrive aussi sur la version française) ; carte arrêtée sous Laghouat.
- Numéros des routes asiatiques (AH2) ignorés : le numéro du pays est pris à la place.
- Pas ajoutés, faute de données : Tunisie (2 aires), pays du Golfe (surtout des garages), Bosnie, Macédoine du Nord, Monténégro,
  Albanie (0 à 13 aires, dont des ateliers).

## Cartes du jeu des aires

- Le vrai tracé des autoroutes vient de `data/lignes.json` (écrit par `build_axes.py`), copié en `<pays>/game/lignes.json`.
- Zoom à la molette ou à deux doigts ; deux touchers rapprochés reviennent à la carte entière.

## Mots propres à certains pays

`VOCAB` dans `generate_pays.py` remplace, dans les pages d'un pays et d'une langue, le mot générique par celui qu'on cherche sur
place : États-Unis « rest stops / travel centers », Malaisie « R&R », Philippines « expressway » et « rest stops », Argentine
« paradores » et « ruta », Chili « servicentros » et « ruta », Canada en français « aires de service ». Les noms d'aires,
d'enseignes et d'autoroutes ne sont jamais touchés. Taïwan : « 國道1號（中山高速公路）» et « National Freeway 1 ».
