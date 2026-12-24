"""Pays et textes des versions étrangères. Clé commune = une phrase ; {c} = « en Espagne », {ref} = autoroute, {n} = nombre."""

# code : (langue locale, nom local, fuseaux horaires, {langue: « en Espagne »}, code hreflang région)
import json
from pathlib import Path

PAYS = {
    "fr": ("fr", "France", [], {"en": "in France"}),
    "es": ("es", "España", ["Europe/Madrid", "Africa/Ceuta", "Atlantic/Canary"], {"es": "en España", "fr": "en Espagne", "en": "in Spain"}),
    "pt": ("pt", "Portugal", ["Europe/Lisbon", "Atlantic/Madeira", "Atlantic/Azores"], {"pt": "em Portugal", "fr": "au Portugal", "en": "in Portugal"}),
    "it": ("it", "Italia", ["Europe/Rome", "Europe/San_Marino", "Europe/Vatican"], {"it": "in Italia", "fr": "en Italie", "en": "in Italy"}),
    "de": ("de", "Deutschland", ["Europe/Berlin", "Europe/Busingen"], {"de": "in Deutschland", "fr": "en Allemagne", "en": "in Germany"}),
    "uk": ("en", "United Kingdom", ["Europe/London", "Europe/Belfast"], {"en": "in the UK"}),
    "at": ("de", "Österreich", ["Europe/Vienna"], {"de": "in Österreich", "en": "in Austria"}),
    "pl": ("pl", "Polska", ["Europe/Warsaw", "Poland"], {"pl": "w Polsce", "en": "in Poland"}),
    "gr": ("el", "Ελλάδα", ["Europe/Athens"], {"el": "στην Ελλάδα", "en": "in Greece"}),
    "nl": ("nl", "Nederland", ["Europe/Amsterdam"], {"nl": "in Nederland", "en": "in the Netherlands"}),
    "be": ("nl", "België", ["Europe/Brussels"], {"nl": "in België", "fr": "en Belgique", "en": "in Belgium"}),
    "lu": ("fr", "Luxembourg", ["Europe/Luxembourg"], {"fr": "au Luxembourg", "en": "in Luxembourg"}),
    "dk": ("da", "Danmark", ["Europe/Copenhagen"], {"da": "i Danmark", "en": "in Denmark"}),
    "se": ("sv", "Sverige", ["Europe/Stockholm"], {"sv": "i Sverige", "en": "in Sweden"}),
    "fi": ("fi", "Suomi", ["Europe/Helsinki", "Europe/Mariehamn"], {"fi": "Suomessa", "en": "in Finland"}),
    "ie": ("en", "Ireland", ["Europe/Dublin", "Eire"], {"en": "in Ireland"}),
    "cz": ("cs", "Česko", ["Europe/Prague"], {"cs": "v Česku", "en": "in Czechia"}),
    "sk": ("sk", "Slovensko", ["Europe/Bratislava"], {"sk": "na Slovensku", "en": "in Slovakia"}),
    "hu": ("hu", "Magyarország", ["Europe/Budapest"], {"hu": "Magyarországon", "en": "in Hungary"}),
    "si": ("sl", "Slovenija", ["Europe/Ljubljana"], {"sl": "v Sloveniji", "en": "in Slovenia"}),
    "hr": ("hr", "Hrvatska", ["Europe/Zagreb"], {"hr": "u Hrvatskoj", "en": "in Croatia"}),
    "ro": ("ro", "România", ["Europe/Bucharest"], {"ro": "în România", "en": "in Romania"}),
    "bg": ("bg", "България", ["Europe/Sofia"], {"bg": "в България", "en": "in Bulgaria"}),
    "lt": ("lt", "Lietuva", ["Europe/Vilnius"], {"lt": "Lietuvoje", "en": "in Lithuania"}),
    "rs": ("sr", "Srbija", ["Europe/Belgrade"], {"sr": "u Srbiji", "en": "in Serbia"}),
    "no": ("nb", "Norge", ["Europe/Oslo", "Arctic/Longyearbyen"], {"nb": "i Norge", "en": "in Norway"}),
    "ch": ("de", "Schweiz", ["Europe/Zurich"], {"de": "in der Schweiz", "fr": "en Suisse", "it": "in Svizzera", "en": "in Switzerland"}),
    "ma": ("fr", "Maroc", ["Africa/Casablanca"], {"fr": "au Maroc", "en": "in Morocco"}),
    "tr": ("tr", "Türkiye", ["Europe/Istanbul", "Asia/Istanbul", "Turkey"], {"tr": "Türkiye'deki", "en": "in Turkey"}),
    "jp": ("ja", "日本", ["Asia/Tokyo", "Japan"], {"ja": "日本", "en": "in Japan"}),
    "kr": ("ko", "대한민국", ["Asia/Seoul", "ROK"], {"ko": "전국", "en": "in South Korea"}),
    "us": ("en", "United States", ["America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles", "America/Phoenix", "America/Detroit", "America/Boise",
           "America/Indiana/Indianapolis", "America/Kentucky/Louisville", "America/Anchorage", "Pacific/Honolulu", "US/Eastern", "US/Central", "US/Mountain", "US/Pacific"],
           {"en": "in the US"}),
    "ca": ("en", "Canada", ["America/Toronto", "America/Montreal", "America/Vancouver", "America/Edmonton", "America/Winnipeg", "America/Halifax", "America/Regina",
           "America/Moncton", "America/St_Johns", "Canada/Eastern", "Canada/Pacific"], {"en": "in Canada", "fr": "au Canada"}),
    "au": ("en", "Australia", ["Australia/Sydney", "Australia/Melbourne", "Australia/Brisbane", "Australia/Perth", "Australia/Adelaide", "Australia/Hobart",
           "Australia/Darwin", "Australia/Canberra", "Australia/ACT", "Australia/NSW", "Australia/Victoria", "Australia/Queensland"], {"en": "in Australia"}),
    "br": ("pt-BR", "Brasil", ["America/Sao_Paulo", "America/Bahia", "America/Fortaleza", "America/Recife", "America/Belem", "America/Manaus", "America/Cuiaba",
           "America/Campo_Grande", "America/Porto_Velho", "America/Boa_Vista", "America/Rio_Branco", "America/Araguaina", "America/Maceio", "America/Santarem",
           "America/Noronha", "Brazil/East"], {"pt-BR": "do Brasil", "en": "in Brazil"}),
    "mx": ("es", "México", ["America/Mexico_City", "America/Cancun", "America/Merida", "America/Monterrey", "America/Matamoros", "America/Chihuahua",
           "America/Ciudad_Juarez", "America/Ojinaga", "America/Mazatlan", "America/Bahia_Banderas", "America/Hermosillo", "America/Tijuana", "Mexico/General"],
           {"es": "en México", "en": "in Mexico"}),
    "cl": ("es", "Chile", ["America/Santiago", "America/Punta_Arenas", "Chile/Continental"], {"es": "en Chile", "en": "in Chile"}),
    "ar": ("es", "Argentina", ["America/Argentina/Buenos_Aires", "America/Argentina/Cordoba", "America/Argentina/Salta", "America/Argentina/Jujuy",
           "America/Argentina/Tucuman", "America/Argentina/Catamarca", "America/Argentina/La_Rioja", "America/Argentina/San_Juan", "America/Argentina/Mendoza",
           "America/Argentina/San_Luis", "America/Argentina/Rio_Gallegos", "America/Argentina/Ushuaia", "America/Buenos_Aires", "America/Cordoba"],
           {"es": "en Argentina", "en": "in Argentina"}),
    "za": ("en", "South Africa", ["Africa/Johannesburg"], {"en": "in South Africa"}),
    "my": ("en", "Malaysia", ["Asia/Kuala_Lumpur", "Asia/Kuching"], {"en": "in Malaysia"}),
    "id": ("id", "Indonesia", ["Asia/Jakarta", "Asia/Pontianak", "Asia/Makassar", "Asia/Jayapura"], {"id": "di Indonesia", "en": "in Indonesia"}),
    "tw": ("zh-TW", "台灣", ["Asia/Taipei", "ROC"], {"zh-TW": "台灣", "en": "in Taiwan"}),
    "ph": ("en", "Philippines", ["Asia/Manila"], {"en": "in the Philippines"}),
    "th": ("th", "ประเทศไทย", ["Asia/Bangkok"], {"th": "ในประเทศไทย", "en": "in Thailand"}),
    "vn": ("vi", "Việt Nam", ["Asia/Ho_Chi_Minh", "Asia/Saigon"], {"vi": "tại Việt Nam", "en": "in Vietnam"}),
    "dz": ("fr", "Algérie", ["Africa/Algiers"], {"fr": "en Algérie", "en": "in Algeria"}),
}
# Pays qui ont leurs aires et leur jeu des aires, mais ne sont pas dans le jeu « Autoroutes d'Europe » (aussi dans serveur-classement/src/index.js).
HORS_EUROPE = ("tr", "jp", "kr", "us", "ca", "au", "br", "mx", "cl", "ar", "za", "my", "id", "tw", "ph", "th", "vn", "dz")
# Autoroutes sans aucune aire avec restaurant dans OpenStreetMap : ces pays ne sont que dans le jeu « Autoroutes d'Europe ».
# (Malte et l'Estonie n'ont pas d'autoroute.)
JEU_SEUL = ("cy", "lv", "al", "ba", "mk", "me")
NOM_LANGUE = {"en": "English", "es": "Español", "pt": "Português", "it": "Italiano", "de": "Deutsch", "pl": "Polski", "el": "Ελληνικά", "fr": "Français",
              "nl": "Nederlands", "da": "Dansk", "sv": "Svenska", "fi": "Suomi", "cs": "Čeština", "sk": "Slovenčina", "hu": "Magyar", "sl": "Slovenščina",
              "hr": "Hrvatski", "ro": "Română", "bg": "Български", "lt": "Lietuvių", "ja": "日本語", "ko": "한국어", "tr": "Türkçe", "sr": "Srpski", "nb": "Norsk",
              "pt-BR": "Português", "id": "Bahasa Indonesia", "zh-TW": "中文", "th": "ไทย", "vi": "Tiếng Việt"}
NOMS = json.loads((Path(__file__).parent / "data" / "noms.json").read_text(encoding="utf-8"))  # nom de chaque pays dans chaque langue


def langues_de(c):
    """Langue du pays d'abord, l'anglais en dernier."""
    return list(PAYS[c][3])


T = {
"en": dict(
    home_title="Motorway services with restaurants {c}", home_desc="Find the next motorway service area with food {c}: restaurants, coffee, burgers and bakeries, motorway by motorway. Free, no sign-up.",
    tagline="Find the next service area with food, before you miss the exit.", h1="Motorway services with restaurants {c}",
    locate="Find services near me", locating="Finding your position…", loc_no="Your position is unavailable. Pick your motorway below.", loc_ko="Location refused or unavailable. Pick your motorway below.",
    near="Closest services", near_note="Straight-line distances. Check the side of the motorway and follow the road signs.", far="Nothing nearby. The closest services are shown below.",
    search="Search a service area or a brand", search_ph="e.g. {ex}", none="No results.", motorways="Choose your motorway", count="{n} service areas",
    route_title="{ref} services: restaurants and food", route_h1="{ref}: services with restaurants", route_desc="Service areas with food on the {ref} {c}: {names}. Direction, brands and facilities.",
    route_intro="Service areas with food on the {ref}, listed from one end to the other.", brands="Brands on this motorway", others="Other motorways", all="All motorways",
    every="All directions", N="Northbound", S="Southbound", E="Eastbound", W="Westbound", to="Towards {x}", area="Services", sv=dict(fuel="Fuel", ev="EV charging", wc="Toilets", play="Playground", shop="Shop"),
    generic=dict(self="Restaurant", coffee="Café", burger="Fast food", pizza="Pizzeria", bakery="Bakery", veggie="Restaurant"), maps="Google Maps", report="Report a mistake",
    report_ph="Closed or missing restaurant, wrong direction…", cancel="Cancel", send="Send", sending="Sending…", thanks="Thank you, message received ✓", err="Sending failed, please try again.",
    faq="Questions", q1="Which service areas are listed?", a1="Only those along a motorway where at least one restaurant, café or fast food is recorded.",
    q2="Is the information up to date?", a2="It comes from OpenStreetMap, a map maintained by volunteers. A restaurant may have closed or changed. Use “Report a mistake” to help us.",
    q3="Can I use it while driving?", a3="No. Ask a passenger, or check before you leave.",
    legal="Free, independent site. Information only: always follow the road signs. Area data: © {osm} contributors.", ad="Advertisement", country="Country", lang="Language", privacy="Privacy", notice="Legal notice", cookies="Manage cookies", km="km"),
"es": dict(
    home_title="Áreas de servicio con restaurante {c}", home_desc="Encuentra la próxima área de servicio con restaurante {c}: comida, café, hamburguesas y panaderías, autopista por autopista. Gratis y sin registro.",
    tagline="Encuentra la próxima área de servicio con restaurante antes de pasarte la salida.", h1="Áreas de servicio con restaurante {c}",
    locate="Buscar áreas cerca de mí", locating="Buscando tu posición…", loc_no="Tu posición no está disponible. Elige tu autopista más abajo.", loc_ko="Ubicación denegada o no disponible. Elige tu autopista más abajo.",
    near="Áreas más cercanas", near_note="Distancias en línea recta. Comprueba el sentido de la marcha y sigue la señalización.", far="No hay nada cerca. Estas son las áreas más próximas.",
    search="Busca un área o una marca", search_ph="p. ej. {ex}", none="Sin resultados.", motorways="Elige tu autopista", count="{n} áreas de servicio",
    route_title="{ref}: áreas de servicio con restaurante", route_h1="{ref}: áreas de servicio con restaurante", route_desc="Áreas de servicio con restaurante en la {ref} {c}: {names}. Sentido, marcas y servicios.",
    route_intro="Áreas de servicio con restaurante en la {ref}, ordenadas de un extremo al otro.", brands="Marcas en esta autopista", others="Otras autopistas", all="Todas las autopistas",
    every="Todos los sentidos", N="Sentido norte", S="Sentido sur", E="Sentido este", W="Sentido oeste", area="Área de servicio", sv=dict(fuel="Gasolinera", ev="Recarga eléctrica", wc="Aseos", play="Zona infantil"),
    generic=dict(self="Restaurante", coffee="Cafetería", burger="Comida rápida", pizza="Pizzería", bakery="Panadería", veggie="Restaurante"), maps="Google Maps", report="Avisar de un error",
    report_ph="Restaurante cerrado o que falta, sentido equivocado…", cancel="Cancelar", send="Enviar", sending="Enviando…", thanks="Gracias, mensaje recibido ✓", err="No se ha podido enviar. Inténtalo de nuevo.",
    faq="Preguntas frecuentes", q1="¿Qué áreas aparecen?", a1="Solo las que están junto a una autopista o autovía y donde consta al menos un restaurante, cafetería o local de comida rápida.",
    q2="¿La información está actualizada?", a2="Procede de OpenStreetMap, un mapa mantenido por voluntarios. Un restaurante puede haber cerrado o cambiado. Usa «Avisar de un error» para ayudarnos.",
    q3="¿Puedo usarlo mientras conduzco?", a3="No. Pídeselo a un pasajero o consúltalo antes de salir.",
    legal="Sitio gratuito e independiente. Información orientativa: respeta siempre la señalización. Datos de las áreas: © colaboradores de {osm}.", ad="Publicidad", country="País", lang="Idioma", privacy="Privacidad", notice="Aviso legal", cookies="Gestionar cookies", km="km"),
"pt": dict(
    home_title="Áreas de serviço com restaurante {c}", home_desc="Encontre a próxima área de serviço com restaurante {c}: refeições, café, hambúrgueres e padarias, autoestrada a autoestrada. Grátis e sem registo.",
    tagline="Encontre a próxima área de serviço com restaurante antes de passar a saída.", h1="Áreas de serviço com restaurante {c}",
    locate="Encontrar áreas perto de mim", locating="A procurar a sua posição…", loc_no="A sua posição não está disponível. Escolha a autoestrada abaixo.", loc_ko="Localização recusada ou indisponível. Escolha a autoestrada abaixo.",
    near="Áreas mais próximas", near_note="Distâncias em linha reta. Confirme o sentido de marcha e siga a sinalização.", far="Não há nada por perto. Estas são as áreas mais próximas.",
    search="Procure uma área ou uma marca", search_ph="ex.: {ex}", none="Sem resultados.", motorways="Escolha a sua autoestrada", count="{n} áreas de serviço",
    route_title="{ref}: áreas de serviço com restaurante", route_h1="{ref}: áreas de serviço com restaurante", route_desc="Áreas de serviço com restaurante na {ref} {c}: {names}. Sentido, marcas e serviços.",
    route_intro="Áreas de serviço com restaurante na {ref}, ordenadas de uma ponta à outra.", brands="Marcas nesta autoestrada", others="Outras autoestradas", all="Todas as autoestradas",
    every="Todos os sentidos", N="Sentido norte", S="Sentido sul", E="Sentido este", W="Sentido oeste", area="Área de serviço", sv=dict(fuel="Combustível", ev="Carregamento elétrico", wc="Casas de banho", play="Parque infantil"),
    generic=dict(self="Restaurante", coffee="Café", burger="Comida rápida", pizza="Pizaria", bakery="Padaria", veggie="Restaurante"), maps="Google Maps", report="Comunicar um erro",
    report_ph="Restaurante fechado ou em falta, sentido errado…", cancel="Cancelar", send="Enviar", sending="A enviar…", thanks="Obrigado, mensagem recebida ✓", err="Não foi possível enviar. Tente novamente.",
    faq="Perguntas frequentes", q1="Que áreas aparecem?", a1="Apenas as que ficam junto a uma autoestrada e onde está registado pelo menos um restaurante, café ou local de comida rápida.",
    q2="A informação está atualizada?", a2="Vem do OpenStreetMap, um mapa mantido por voluntários. Um restaurante pode ter fechado ou mudado. Use «Comunicar um erro» para nos ajudar.",
    q3="Posso usar enquanto conduzo?", a3="Não. Peça a um passageiro ou consulte antes de partir.",
    legal="Site gratuito e independente. Informação indicativa: respeite sempre a sinalização. Dados das áreas: © colaboradores do {osm}.", ad="Publicidade", country="País", lang="Língua", privacy="Privacidade", notice="Aviso legal", cookies="Gerir cookies", km="km"),
"it": dict(
    home_title="Aree di servizio con ristorante {c}", home_desc="Trova la prossima area di servizio con ristorante {c}: ristoranti, bar, hamburger e panini, autostrada per autostrada. Gratis e senza registrazione.",
    tagline="Trova la prossima area di servizio con ristorante prima di perdere l'uscita.", h1="Aree di servizio con ristorante {c}",
    locate="Trova le aree vicino a me", locating="Ricerca della posizione…", loc_no="La tua posizione non è disponibile. Scegli l'autostrada qui sotto.", loc_ko="Posizione negata o non disponibile. Scegli l'autostrada qui sotto.",
    near="Aree più vicine", near_note="Distanze in linea d'aria. Verifica il senso di marcia e segui la segnaletica.", far="Nessuna area nelle vicinanze. Ecco le più vicine.",
    search="Cerca un'area o un marchio", search_ph="es. {ex}", none="Nessun risultato.", motorways="Scegli l'autostrada", count="{n} aree di servizio",
    route_title="{ref}: aree di servizio con ristorante", route_h1="{ref}: aree di servizio con ristorante", route_desc="Aree di servizio con ristorante sulla {ref} {c}: {names}. Direzione, marchi e servizi.",
    route_intro="Aree di servizio con ristorante sulla {ref}, in ordine da un capo all'altro.", brands="Marchi su questa autostrada", others="Altre autostrade", all="Tutte le autostrade",
    every="Tutte le direzioni", N="Direzione nord", S="Direzione sud", E="Direzione est", W="Direzione ovest", area="Area di servizio", sv=dict(fuel="Carburante", ev="Ricarica elettrica", wc="Servizi igienici", play="Area giochi"),
    generic=dict(self="Ristorante", coffee="Bar", burger="Fast food", pizza="Pizzeria", bakery="Panetteria", veggie="Ristorante"), maps="Google Maps", report="Segnala un errore",
    report_ph="Ristorante chiuso o mancante, direzione sbagliata…", cancel="Annulla", send="Invia", sending="Invio in corso…", thanks="Grazie, messaggio ricevuto ✓", err="Invio non riuscito. Riprova.",
    faq="Domande frequenti", q1="Quali aree sono elencate?", a1="Solo quelle lungo un'autostrada in cui risulta almeno un ristorante, un bar o un fast food.",
    q2="Le informazioni sono aggiornate?", a2="Provengono da OpenStreetMap, una mappa curata da volontari. Un ristorante può aver chiuso o cambiato gestione. Usa «Segnala un errore» per aiutarci.",
    q3="Posso usarlo mentre guido?", a3="No. Chiedi a un passeggero o consultalo prima di partire.",
    legal="Sito gratuito e indipendente. Informazioni indicative: segui sempre la segnaletica. Dati delle aree: © contributori di {osm}.", ad="Pubblicità", country="Paese", lang="Lingua", privacy="Privacy", notice="Note legali", cookies="Gestisci i cookie", km="km"),
"de": dict(
    home_title="Autobahnraststätten mit Restaurant {c}", home_desc="Die nächste Raststätte mit Restaurant {c} finden: Restaurants, Kaffee, Burger und Bäckereien, Autobahn für Autobahn. Kostenlos und ohne Anmeldung.",
    tagline="Die nächste Raststätte mit Restaurant finden, bevor die Ausfahrt vorbei ist.", h1="Autobahnraststätten mit Restaurant {c}",
    locate="Raststätten in meiner Nähe", locating="Standort wird ermittelt…", loc_no="Ihr Standort ist nicht verfügbar. Wählen Sie unten Ihre Autobahn.", loc_ko="Standort abgelehnt oder nicht verfügbar. Wählen Sie unten Ihre Autobahn.",
    near="Nächstgelegene Raststätten", near_note="Entfernungen in Luftlinie. Prüfen Sie die Fahrtrichtung und beachten Sie die Beschilderung.", far="Nichts in der Nähe. Das sind die nächstgelegenen Raststätten.",
    search="Raststätte oder Marke suchen", search_ph="z. B. {ex}", none="Keine Ergebnisse.", motorways="Autobahn auswählen", count="{n} Raststätten",
    route_title="{ref}: Raststätten mit Restaurant", route_h1="{ref}: Raststätten mit Restaurant", route_desc="Raststätten mit Restaurant an der {ref} {c}: {names}. Fahrtrichtung, Marken und Ausstattung.",
    route_intro="Raststätten mit Restaurant an der {ref}, geordnet von einem Ende zum anderen.", brands="Marken an dieser Autobahn", others="Weitere Autobahnen", all="Alle Autobahnen",
    every="Alle Richtungen", N="Fahrtrichtung Norden", S="Fahrtrichtung Süden", E="Fahrtrichtung Osten", W="Fahrtrichtung Westen", area="Raststätte", sv=dict(fuel="Tankstelle", ev="Ladestation", wc="Toiletten", play="Spielplatz"),
    generic=dict(self="Restaurant", coffee="Café", burger="Schnellrestaurant", pizza="Pizzeria", bakery="Bäckerei", veggie="Restaurant"), maps="Google Maps", report="Fehler melden",
    report_ph="Restaurant geschlossen oder fehlt, falsche Fahrtrichtung…", cancel="Abbrechen", send="Senden", sending="Wird gesendet…", thanks="Danke, Nachricht erhalten ✓", err="Senden fehlgeschlagen. Bitte erneut versuchen.",
    faq="Häufige Fragen", q1="Welche Raststätten sind aufgeführt?", a1="Nur Raststätten an einer Autobahn, für die mindestens ein Restaurant, Café oder Schnellrestaurant eingetragen ist.",
    q2="Sind die Angaben aktuell?", a2="Sie stammen aus OpenStreetMap, einer von Freiwilligen gepflegten Karte. Ein Restaurant kann inzwischen geschlossen sein oder gewechselt haben. Mit „Fehler melden“ helfen Sie uns.",
    q3="Kann ich die Seite während der Fahrt nutzen?", a3="Nein. Bitten Sie einen Mitfahrer oder schauen Sie vor der Abfahrt nach.",
    legal="Kostenlose, unabhängige Website. Angaben ohne Gewähr: Beachten Sie immer die Beschilderung. Daten der Raststätten: © {osm}-Mitwirkende.", ad="Anzeige", country="Land", lang="Sprache", privacy="Datenschutz", notice="Impressum", cookies="Cookies verwalten", km="km"),
"pl": dict(
    home_title="MOP-y z restauracją przy autostradach {c}", home_desc="Znajdź najbliższe miejsce obsługi podróżnych z restauracją {c}: restauracje, kawa, burgery i piekarnie, autostrada po autostradzie. Za darmo, bez rejestracji.",
    tagline="Znajdź najbliższy MOP z restauracją, zanim miniesz zjazd.", h1="MOP-y z restauracją przy autostradach {c}",
    locate="Znajdź MOP w pobliżu", locating="Ustalanie położenia…", loc_no="Położenie jest niedostępne. Wybierz autostradę poniżej.", loc_ko="Brak zgody lub położenie niedostępne. Wybierz autostradę poniżej.",
    near="Najbliższe MOP-y", near_note="Odległości w linii prostej. Sprawdź kierunek jazdy i stosuj się do znaków.", far="Nic w pobliżu. Oto najbliższe miejsca.",
    search="Szukaj MOP-u lub marki", search_ph="np. {ex}", none="Brak wyników.", motorways="Wybierz autostradę", count="Liczba MOP-ów: {n}",
    route_title="{ref}: MOP-y z restauracją", route_h1="{ref}: MOP-y z restauracją", route_desc="Miejsca obsługi podróżnych z restauracją przy {ref} {c}: {names}. Kierunek, marki i udogodnienia.",
    route_intro="MOP-y z restauracją przy {ref}, w kolejności od jednego końca do drugiego.", brands="Marki przy tej autostradzie", others="Inne autostrady", all="Wszystkie autostrady",
    every="Wszystkie kierunki", N="Kierunek: północ", S="Kierunek: południe", E="Kierunek: wschód", W="Kierunek: zachód", area="MOP", sv=dict(fuel="Paliwo", ev="Ładowanie aut", wc="Toalety", play="Plac zabaw"),
    generic=dict(self="Restauracja", coffee="Kawiarnia", burger="Fast food", pizza="Pizzeria", bakery="Piekarnia", veggie="Restauracja"), maps="Google Maps", report="Zgłoś błąd",
    report_ph="Zamknięta lub brakująca restauracja, zły kierunek…", cancel="Anuluj", send="Wyślij", sending="Wysyłanie…", thanks="Dziękujemy, wiadomość dotarła ✓", err="Nie udało się wysłać. Spróbuj ponownie.",
    faq="Częste pytania", q1="Które miejsca są na liście?", a1="Tylko te przy autostradach, dla których zapisano co najmniej jedną restaurację, kawiarnię lub fast food.",
    q2="Czy informacje są aktualne?", a2="Pochodzą z OpenStreetMap, mapy tworzonej przez wolontariuszy. Restauracja mogła zostać zamknięta lub zmieniona. Pomóż nam, wybierając „Zgłoś błąd”.",
    q3="Czy mogę korzystać ze strony podczas jazdy?", a3="Nie. Poproś pasażera albo sprawdź przed wyjazdem.",
    legal="Bezpłatna, niezależna strona. Informacje orientacyjne: zawsze stosuj się do znaków. Dane o MOP-ach: © współtwórcy {osm}.", ad="Reklama", country="Kraj", lang="Język", privacy="Prywatność", notice="Nota prawna", cookies="Ustawienia cookies", km="km"),
"el": dict(
    home_title="Σταθμοί αυτοκινητοδρόμων με εστιατόριο {c}", home_desc="Βρείτε τον επόμενο σταθμό εξυπηρέτησης με φαγητό {c}: εστιατόρια, καφέ, μπέργκερ και φούρνοι ανά αυτοκινητόδρομο. Δωρεάν, χωρίς εγγραφή.",
    tagline="Βρείτε τον επόμενο σταθμό με εστιατόριο πριν χάσετε την έξοδο.", h1="Σταθμοί εξυπηρέτησης με εστιατόριο {c}",
    locate="Σταθμοί κοντά μου", locating="Εντοπισμός θέσης…", loc_no="Η θέση σας δεν είναι διαθέσιμη. Επιλέξτε αυτοκινητόδρομο παρακάτω.", loc_ko="Η τοποθεσία δεν επιτράπηκε ή δεν είναι διαθέσιμη. Επιλέξτε αυτοκινητόδρομο παρακάτω.",
    near="Πλησιέστεροι σταθμοί", near_note="Αποστάσεις σε ευθεία γραμμή. Ελέγξτε την κατεύθυνση και ακολουθήστε τη σήμανση.", far="Δεν υπάρχει κάτι κοντά. Αυτοί είναι οι πλησιέστεροι σταθμοί.",
    search="Αναζήτηση σταθμού ή μάρκας", search_ph="π.χ. {ex}", none="Κανένα αποτέλεσμα.", motorways="Επιλέξτε αυτοκινητόδρομο", count="Σταθμοί: {n}",
    route_title="{ref}: σταθμοί με εστιατόριο", route_h1="{ref}: σταθμοί με εστιατόριο", route_desc="Σταθμοί εξυπηρέτησης με εστιατόριο στον {ref} {c}: {names}. Κατεύθυνση, μάρκες και παροχές.",
    route_intro="Σταθμοί με εστιατόριο στον {ref}, με τη σειρά από τη μία άκρη στην άλλη.", brands="Μάρκες σε αυτόν τον αυτοκινητόδρομο", others="Άλλοι αυτοκινητόδρομοι", all="Όλοι οι αυτοκινητόδρομοι",
    every="Όλες οι κατευθύνσεις", N="Κατεύθυνση: βόρεια", S="Κατεύθυνση: νότια", E="Κατεύθυνση: ανατολικά", W="Κατεύθυνση: δυτικά", area="Σταθμός εξυπηρέτησης", sv=dict(fuel="Καύσιμα", ev="Φόρτιση οχημάτων", wc="Τουαλέτες", play="Παιδική χαρά"),
    generic=dict(self="Εστιατόριο", coffee="Καφέ", burger="Φαστ φουντ", pizza="Πιτσαρία", bakery="Φούρνος", veggie="Εστιατόριο"), maps="Google Maps", report="Αναφορά λάθους",
    report_ph="Εστιατόριο που έκλεισε ή λείπει, λάθος κατεύθυνση…", cancel="Ακύρωση", send="Αποστολή", sending="Αποστολή…", thanks="Ευχαριστούμε, το μήνυμα ελήφθη ✓", err="Η αποστολή απέτυχε. Δοκιμάστε ξανά.",
    faq="Συχνές ερωτήσεις", q1="Ποιοι σταθμοί εμφανίζονται;", a1="Μόνο όσοι βρίσκονται σε αυτοκινητόδρομο και έχουν καταχωρισμένο τουλάχιστον ένα εστιατόριο, καφέ ή φαστ φουντ.",
    q2="Είναι ενημερωμένες οι πληροφορίες;", a2="Προέρχονται από το OpenStreetMap, έναν χάρτη που συντηρούν εθελοντές. Ένα εστιατόριο μπορεί να έχει κλείσει ή αλλάξει. Βοηθήστε μας με την «Αναφορά λάθους».",
    q3="Μπορώ να το χρησιμοποιώ ενώ οδηγώ;", a3="Όχι. Ζητήστε το από έναν επιβάτη ή δείτε το πριν ξεκινήσετε.",
    legal="Δωρεάν, ανεξάρτητος ιστότοπος. Ενδεικτικές πληροφορίες: ακολουθείτε πάντα τη σήμανση. Δεδομένα σταθμών: © συνεισφέροντες του {osm}.", ad="Διαφήμιση", country="Χώρα", lang="Γλώσσα", privacy="Απόρρητο", notice="Νομικές πληροφορίες", cookies="Διαχείριση cookies", km="χλμ."),
}
assert all(set(d) | {"to"} == set(T["en"]) for d in T.values()), [(k, set(d) ^ set(T["en"])) for k, d in T.items()]


# Langues ajoutées ensuite : un fichier par langue, textes/<langue>.json (sections JEU, SEO, ACCUEIL et T).
AUTRES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((Path(__file__).parent / "textes").glob("*.json"))}


def _table(plat):
    out = {k: v for k, v in plat.items() if "." not in k}
    for k, v in plat.items():
        if "." in k:
            a, b = k.split("."); out.setdefault(a, {})[b] = v
    return out


for _l, _d in AUTRES.items():
    T[_l] = _table(_d["T"]) | {"maps": "Google Maps"}
    T[_l]["generic"] |= {"self": _d["ACCUEIL"]["self"], "veggie": _d["ACCUEIL"]["self"]}
