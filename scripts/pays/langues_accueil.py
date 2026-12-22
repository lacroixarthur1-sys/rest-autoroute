"""Textes de la page d'accueil des autres pays. Même ordre de langues que langues_jeu.py : en, es, pt, it, de, pl, el.
Les {…} sont remplis par accueil.py ou par la page elle-même."""
from langues import AUTRES

LANGUES = ("en", "es", "pt", "it", "de", "pl", "el")

ACCUEIL = {
"par_route": ("By motorway", "Por autopista", "Por autoestrada", "Per autostrada", "Nach Autobahn", "Według autostrady", "Ανά αυτοκινητόδρομο"),
"trajet": ("Your trip", "Tu viaje", "A tua viagem", "Il tuo viaggio", "Deine Strecke", "Twoja trasa", "Η διαδρομή σου"),
"depart": ("From", "Salida", "Partida", "Partenza", "Start", "Start", "Αφετηρία"),
"arrivee": ("To", "Llegada", "Chegada", "Arrivo", "Ziel", "Cel", "Προορισμός"),
"heure": ("Departure time (optional)", "Hora de salida (opcional)", "Hora de partida (opcional)", "Ora di partenza (facoltativa)", "Abfahrtszeit (optional)", "Godzina wyjazdu (opcjonalnie)", "Ώρα αναχώρησης (προαιρετικά)"),
"calculer": ("Plan my trip", "Calcular el viaje", "Calcular a viagem", "Calcola il viaggio", "Strecke berechnen", "Wyznacz trasę", "Υπολογισμός διαδρομής"),
"autoroute": ("Motorway", "Autopista", "Autoestrada", "Autostrada", "Autobahn", "Autostrada", "Αυτοκινητόδρομος"),
"sens": ("Direction of travel", "Sentido de la marcha", "Sentido de circulação", "Direzione di marcia", "Fahrtrichtung", "Kierunek jazdy", "Κατεύθυνση"),
"localiser": ("Locate me", "Localizarme", "Localizar-me", "Localizzami", "Standort finden", "Zlokalizuj mnie", "Εντοπισμός θέσης"),
"chercher": ("Or type a service area / a brand", "O escribe un área / una marca", "Ou escreva uma área / uma marca", "O scrivi un'area / un'insegna", "Oder Raststätte / Marke eingeben", "Lub wpisz MOP / markę", "Ή γράψτε σταθμό / μάρκα"),
"ex": ("e.g. {x}", "p. ej.: {x}", "ex.: {x}", "es.: {x}", "z. B. {x}", "np. {x}", "π.χ. {x}"),
"vers_dest": ("Plan the trip to this destination", "Calcular el viaje a este destino", "Calcular a viagem até este destino", "Calcola il viaggio fino a questa destinazione", "Strecke zu diesem Ziel berechnen", "Wyznacz trasę do tego celu", "Υπολογισμός διαδρομής έως εκεί"),
"ici": ("You are here — drag the marker ▸", "Estás aquí — desliza el cursor ▸", "Está aqui — deslize o cursor ▸", "Sei qui — trascina il cursore ▸", "Du bist hier — Regler ziehen ▸", "Jesteś tutaj — przesuń suwak ▸", "Είστε εδώ — σύρετε τον δείκτη ▸"),
"filtrer": ("Filter by food:", "Filtrar por cocina:", "Filtrar por cozinha:", "Filtra per cucina:", "Nach Küche filtern:", "Filtruj według kuchni:", "Φίλτρο κουζίνας:"),
"prochaines": ("Next service areas", "Próximas áreas", "Próximas áreas", "Prossime aree", "Nächste Raststätten", "Następne MOP-y", "Επόμενοι σταθμοί"),
"reinit": ("Reset", "Restablecer", "Repor", "Reimposta", "Zurücksetzen", "Wyczyść", "Επαναφορά"),
"self": ("Restaurant", "Restaurante", "Restaurante", "Ristorante", "Restaurant", "Restauracja", "Εστιατόριο"),
"pied": ("Distances are measured along the motorway and are approximate, like travel times. Always follow the road signs. Do not use this site while driving.", "Las distancias, medidas a lo largo de la autopista, y los tiempos son aproximados. Respeta siempre la señalización. No consultes este sitio mientras conduces.", "As distâncias, medidas ao longo da autoestrada, e os tempos são aproximados. Respeite sempre a sinalização. Não consulte este site enquanto conduz.", "Le distanze, misurate lungo l'autostrada, e i tempi sono approssimativi. Segui sempre la segnaletica. Non consultare questo sito mentre guidi.", "Die Entfernungen entlang der Autobahn und die Fahrzeiten sind ungefähre Angaben. Beachte immer die Beschilderung. Nutze diese Seite nicht während der Fahrt.", "Odległości mierzone wzdłuż autostrady oraz czasy są przybliżone. Zawsze stosuj się do znaków. Nie korzystaj ze strony podczas jazdy.", "Οι αποστάσεις κατά μήκος του αυτοκινητοδρόμου και οι χρόνοι είναι κατά προσέγγιση. Ακολουθείτε πάντα τη σήμανση. Μη χρησιμοποιείτε τον ιστότοπο ενώ οδηγείτε."),
"utile": ("Was this site useful?", "¿Te ha sido útil este sitio?", "Este site foi útil?", "Questo sito ti è stato utile?", "War diese Seite hilfreich?", "Czy ta strona była pomocna?", "Σας βοήθησε αυτός ο ιστότοπος;"),
"oui": ("Yes", "Sí", "Sim", "Sì", "Ja", "Tak", "Ναι"),
"non": ("No", "No", "Não", "No", "Nein", "Nie", "Όχι"),
"voir_routes": ("See all {n} motorways →", "Ver las {n} autopistas →", "Ver as {n} autoestradas →", "Vedi le {n} autostrade →", "Alle {n} Autobahnen →", "Wszystkie autostrady ({n}) →", "Και οι {n} αυτοκινητόδρομοι →"),
"sur_trajet": ("Services on my route →", "Áreas en mi ruta →", "Áreas no meu percurso →", "Aree sul mio percorso →", "Raststätten auf meiner Strecke →", "MOP-y na mojej trasie →", "Σταθμοί στη διαδρομή μου →"),
"detecte": (" Direction detected automatically.", " Sentido detectado automáticamente.", " Sentido detetado automaticamente.", " Direzione rilevata automaticamente.", " Fahrtrichtung automatisch erkannt.", " Kierunek wykryty automatycznie.", " Η κατεύθυνση εντοπίστηκε αυτόματα."),
"verifiez": (" Check the direction of travel above.", " Comprueba el sentido más arriba.", " Verifique o sentido acima.", " Controlla la direzione qui sopra.", " Prüfe die Fahrtrichtung oben.", " Sprawdź kierunek jazdy powyżej.", " Ελέγξτε την κατεύθυνση παραπάνω."),
"destination": ("Your destination", "Tu destino", "O seu destino", "La tua destinazione", "Dein Ziel", "Twój cel", "Ο προορισμός σας"),
"calcul": ("Planning the trip", "Calculando el viaje", "A calcular a viagem", "Calcolo del viaggio", "Strecke wird berechnet", "Wyznaczanie trasy", "Υπολογισμός διαδρομής"),
"impossible": ("No route found between these two points.", "No se puede calcular una ruta entre estos dos puntos.", "Não é possível calcular um percurso entre estes dois pontos.", "Impossibile calcolare un percorso tra questi due punti.", "Zwischen diesen beiden Punkten wurde keine Strecke gefunden.", "Nie można wyznaczyć trasy między tymi punktami.", "Δεν βρέθηκε διαδρομή μεταξύ αυτών των σημείων."),
"resume": ("Trip: <b>{km}</b>, about <b>{t}</b> of driving. ", "Viaje: <b>{km}</b>, unas <b>{t}</b> de conducción. ", "Viagem: <b>{km}</b>, cerca de <b>{t}</b> de condução. ", "Viaggio: <b>{km}</b>, circa <b>{t}</b> di guida. ", "Strecke: <b>{km}</b>, etwa <b>{t}</b> Fahrt. ", "Trasa: <b>{km}</b>, około <b>{t}</b> jazdy. ", "Διαδρομή: <b>{km}</b>, περίπου <b>{t}</b> οδήγησης. "),
"couvertes": ("Motorways covered: {l}.", "Autopistas incluidas: {l}.", "Autoestradas incluídas: {l}.", "Autostrade incluse: {l}.", "Erfasste Autobahnen: {l}.", "Uwzględnione autostrady: {l}.", "Αυτοκινητόδρομοι: {l}."),
"non_couvert": ("None of the motorways on this trip is covered here.", "Ninguna autopista de este viaje está incluida.", "Nenhuma autoestrada desta viagem está incluída.", "Nessuna autostrada di questo viaggio è inclusa.", "Keine Autobahn dieser Strecke ist erfasst.", "Żadna autostrada na tej trasie nie jest uwzględniona.", "Κανένας αυτοκινητόδρομος αυτής της διαδρομής δεν περιλαμβάνεται."),
"trouvees": ("Service areas found on this trip: {n}.", "Áreas encontradas en este viaje: {n}.", "Áreas encontradas nesta viagem: {n}.", "Aree trovate su questo viaggio: {n}.", "Gefundene Raststätten auf dieser Strecke: {n}.", "MOP-y znalezione na tej trasie: {n}.", "Σταθμοί σε αυτή τη διαδρομή: {n}."),
"rien_trajet": ("Trip planned, but no listed service area is on it.", "Viaje calculado, pero no hay ninguna área de la lista.", "Viagem calculada, mas não há nenhuma área da lista.", "Viaggio calcolato, ma non c'è nessuna area in elenco.", "Strecke berechnet, aber keine erfasste Raststätte liegt darauf.", "Trasa wyznaczona, ale nie ma na niej MOP-u z listy.", "Η διαδρομή υπολογίστηκε, αλλά δεν υπάρχει σταθμός σε αυτήν."),
"indiquez": ("Enter a starting point and a destination.", "Indica una salida y una llegada.", "Indique uma partida e uma chegada.", "Indica una partenza e un arrivo.", "Gib Start und Ziel ein.", "Podaj start i cel.", "Συμπληρώστε αφετηρία και προορισμό."),
"recherche": ("Looking up the addresses…", "Buscando las direcciones…", "A procurar as moradas…", "Ricerca degli indirizzi…", "Adressen werden gesucht…", "Szukanie adresów…", "Αναζήτηση διευθύνσεων…"),
"introuvable": ("Address not found:", "Dirección no encontrada:", "Morada não encontrada:", "Indirizzo non trovato:", "Adresse nicht gefunden:", "Nie znaleziono adresu:", "Η διεύθυνση δεν βρέθηκε:"),
"reseau": ("Network error. Please try again.", "Error de red. Inténtalo de nuevo.", "Erro de rede. Tente de novo.", "Errore di rete. Riprova.", "Netzwerkfehler. Bitte erneut versuchen.", "Błąd sieci. Spróbuj ponownie.", "Σφάλμα δικτύου. Δοκιμάστε ξανά."),
"aucune": ("No service area matches", "Ninguna área coincide con", "Nenhuma área corresponde a", "Nessuna area corrisponde a", "Keine Raststätte gefunden für", "Brak MOP-u pasującego do", "Κανένας σταθμός για"),
"calee": ("Position set to {x}.", "Posición fijada en {x}.", "Posição definida em {x}.", "Posizione impostata su {x}.", "Position gesetzt auf {x}.", "Pozycja ustawiona: {x}.", "Η θέση ορίστηκε: {x}."),
"loc_non": ("Location is not available on this device. Use the search instead.", "La ubicación no está disponible en este dispositivo. Usa la búsqueda.", "A localização não está disponível neste dispositivo. Use a pesquisa.", "La posizione non è disponibile su questo dispositivo. Usa la ricerca.", "Der Standort ist auf diesem Gerät nicht verfügbar. Nutze die Suche.", "Lokalizacja jest niedostępna na tym urządzeniu. Użyj wyszukiwarki.", "Η τοποθεσία δεν είναι διαθέσιμη. Χρησιμοποιήστε την αναζήτηση."),
"loc_cours": ("Finding your position…", "Buscando tu posición…", "A procurar a sua posição…", "Ricerca della posizione…", "Standort wird gesucht…", "Szukam Twojej pozycji…", "Εντοπισμός της θέσης σας…"),
"ma_position": ("Your current position", "Tu posición actual", "A sua posição atual", "La tua posizione attuale", "Dein aktueller Standort", "Twoja obecna pozycja", "Η τρέχουσα θέση σας"),
"tapez_dest": (" Type your destination below to plan the full trip.", " Escribe tu destino más abajo para calcular el viaje completo.", " Escreva o seu destino abaixo para calcular a viagem completa.", " Scrivi la destinazione qui sotto per calcolare il viaggio completo.", " Gib unten dein Ziel ein, um die ganze Strecke zu berechnen.", " Wpisz cel poniżej, aby wyznaczyć całą trasę.", " Γράψτε τον προορισμό σας παρακάτω για όλη τη διαδρομή."),
"pres_de": ("{r}, near {a} ({d}).", "{r}, cerca de {a} ({d}).", "{r}, perto de {a} ({d}).", "{r}, vicino a {a} ({d}).", "{r}, nahe {a} ({d}).", "{r}, w pobliżu: {a} ({d}).", "{r}, κοντά: {a} ({d})."),
"loin": ("No listed motorway is close to you. Closest service area: {a} ({d}).", "Ninguna autopista de la lista está cerca. Área más próxima: {a} ({d}).", "Nenhuma autoestrada da lista está perto. Área mais próxima: {a} ({d}).", "Nessuna autostrada in elenco è vicina. Area più vicina: {a} ({d}).", "Keine erfasste Autobahn in deiner Nähe. Nächste Raststätte: {a} ({d}).", "Brak autostrady z listy w pobliżu. Najbliższy MOP: {a} ({d}).", "Κανένας αυτοκινητόδρομος κοντά σας. Πλησιέστερος σταθμός: {a} ({d})."),
"loc_ko": ("Your position could not be found. Use the search or the slider instead.", "No se ha podido obtener tu posición. Usa la búsqueda o el cursor.", "Não foi possível obter a sua posição. Use a pesquisa ou o cursor.", "Impossibile trovare la tua posizione. Usa la ricerca o il cursore.", "Dein Standort konnte nicht ermittelt werden. Nutze die Suche oder den Regler.", "Nie udało się ustalić pozycji. Użyj wyszukiwarki lub suwaka.", "Δεν βρέθηκε η θέση σας. Χρησιμοποιήστε την αναζήτηση ή τον δείκτη."),
"prochaine": ("Next", "Próxima", "Próxima", "Prossima", "Nächste", "Następny", "Επόμενος"),
"distance": ("Distance", "Distancia", "Distância", "Distanza", "Entfernung", "Odległość", "Απόσταση"),
"temps": ("Est. time", "Tiempo est.", "Tempo est.", "Tempo stimato", "Fahrzeit ca.", "Czas ok.", "Χρόνος περ."),
"passage": ("Arrival", "Llegada", "Chegada", "Arrivo", "Ankunft", "Przyjazd", "Άφιξη"),
"signaler": ("Report a mistake about this service area", "Avisar de un error en esta área", "Comunicar um erro nesta área", "Segnala un errore su quest'area", "Fehler zu dieser Raststätte melden", "Zgłoś błąd dotyczący tego MOP-u", "Αναφορά λάθους για αυτόν τον σταθμό"),
"sens_court": ("direction", "sentido", "sentido", "direzione", "Richtung", "kierunek", "κατεύθυνση"),
"filtre_vide": ("No service area matches this filter. Try removing one.", "Ninguna área coincide con este filtro. Prueba a quitar alguno.", "Nenhuma área corresponde a este filtro. Experimente retirar um.", "Nessuna area corrisponde a questo filtro. Prova a toglierne uno.", "Keine Raststätte passt zu diesem Filter. Entferne einen.", "Żaden MOP nie pasuje do filtra. Usuń któryś.", "Κανένας σταθμός για αυτό το φίλτρο. Αφαιρέστε ένα."),
"plus_rien": ("No more service areas ahead in this direction.", "No quedan más áreas en este sentido.", "Não há mais áreas neste sentido.", "Nessun'altra area in questa direzione.", "Keine weiteren Raststätten in dieser Richtung.", "Brak kolejnych MOP-ów w tym kierunku.", "Δεν υπάρχουν άλλοι σταθμοί προς αυτή την κατεύθυνση."),
"du_depart": ("{d} from the start", "a {d} de la salida", "a {d} da partida", "a {d} dalla partenza", "{d} ab Start", "{d} od startu", "{d} από την αφετηρία"),
"horaire": ("Clockwise ↻", "Sentido horario ↻", "Sentido horário ↻", "Senso orario ↻", "Im Uhrzeigersinn ↻", "Zgodnie z zegarem ↻", "Δεξιόστροφα ↻"),
"antihoraire": ("Anticlockwise ↺", "Sentido antihorario ↺", "Sentido anti-horário ↺", "Senso antiorario ↺", "Gegen den Uhrzeigersinn ↺", "Przeciwnie do zegara ↺", "Αριστερόστροφα ↺"),
"signale": ("Reported, thank you ✓", "Avisado, gracias ✓", "Comunicado, obrigado ✓", "Segnalato, grazie ✓", "Gemeldet, danke ✓", "Zgłoszono, dziękujemy ✓", "Αναφέρθηκε, ευχαριστούμε ✓"),
"dommage": ("Sorry! What went wrong?", "¡Vaya! ¿Qué ha fallado?", "Que pena! O que correu mal?", "Peccato! Cosa non andava?", "Schade! Was hat nicht gepasst?", "Szkoda! Co było nie tak?", "Κρίμα! Τι δεν πήγε καλά;"),
"facultatif": ("Optional, but it helps us improve the site.", "Opcional, pero nos ayuda a mejorar.", "Opcional, mas ajuda-nos a melhorar.", "Facoltativo, ma ci aiuta a migliorare.", "Freiwillig, hilft uns aber, besser zu werden.", "Opcjonalnie, ale pomaga nam ulepszać stronę.", "Προαιρετικό, αλλά μας βοηθά να βελτιωθούμε."),
"dommage_ph": ("e.g. a service area is missing, a restaurant has closed…", "p. ej.: falta un área, un restaurante ha cerrado…", "ex.: falta uma área, um restaurante fechou…", "es.: manca un'area, un ristorante ha chiuso…", "z. B. eine Raststätte fehlt, ein Restaurant ist geschlossen…", "np. brakuje MOP-u, restauracja jest zamknięta…", "π.χ. λείπει ένας σταθμός, ένα εστιατόριο έκλεισε…"),
"merci": ("Thank you for your feedback!", "¡Gracias por tu opinión!", "Obrigado pela sua opinião!", "Grazie per il tuo parere!", "Danke für deine Rückmeldung!", "Dziękujemy za opinię!", "Ευχαριστούμε για τη γνώμη σας!"),
}
# villes d'exemple : départ, arrivée
VILLES = {
    "es": {"es": ("Madrid", "Valencia"), "fr": ("Barcelone", "Valence"), "en": ("Madrid", "Valencia")}, "pt": {"pt": ("Lisboa", "Faro"), "fr": ("Porto", "Lisbonne"), "en": ("Lisbon", "Faro")},
    "it": {"it": ("Milano", "Napoli"), "fr": ("Turin", "Rome"), "en": ("Milan", "Naples")}, "de": {"de": ("Hamburg", "München"), "fr": ("Francfort", "Munich"), "en": ("Hamburg", "Munich")},
    "uk": {"en": ("London", "Manchester")}, "at": {"de": ("Wien", "Salzburg"), "en": ("Vienna", "Salzburg")},
    "pl": {"pl": ("Gdańsk", "Kraków"), "en": ("Gdańsk", "Kraków")}, "gr": {"el": ("Αθήνα", "Θεσσαλονίκη"), "en": ("Athens", "Thessaloniki")},
    "fr": {"en": ("Paris", "Lyon")},
    "nl": {"nl": ("Amsterdam", "Maastricht"), "en": ("Amsterdam", "Maastricht")}, "be": {"nl": ("Antwerpen", "Luik"), "fr": ("Bruxelles", "Liège"), "en": ("Brussels", "Liège")},
    "lu": {"fr": ("Luxembourg", "Bruxelles"), "en": ("Luxembourg", "Brussels")}, "dk": {"da": ("København", "Aarhus"), "en": ("Copenhagen", "Aarhus")},
    "se": {"sv": ("Stockholm", "Göteborg"), "en": ("Stockholm", "Gothenburg")}, "fi": {"fi": ("Helsinki", "Tampere"), "en": ("Helsinki", "Tampere")},
    "ie": {"en": ("Dublin", "Galway")}, "cz": {"cs": ("Praha", "Brno"), "en": ("Prague", "Brno")}, "sk": {"sk": ("Bratislava", "Žilina"), "en": ("Bratislava", "Žilina")},
    "hu": {"hu": ("Budapest", "Szeged"), "en": ("Budapest", "Szeged")}, "si": {"sl": ("Ljubljana", "Maribor"), "en": ("Ljubljana", "Maribor")},
    "hr": {"hr": ("Zagreb", "Split"), "en": ("Zagreb", "Split")}, "ro": {"ro": ("București", "Constanța"), "en": ("Bucharest", "Constanța")},
    "bg": {"bg": ("София", "Бургас"), "en": ("Sofia", "Burgas")}, "lt": {"lt": ("Vilnius", "Kaunas"), "en": ("Vilnius", "Kaunas")},
    "ch": {"de": ("Zürich", "Bern"), "fr": ("Genève", "Lausanne"), "it": ("Lugano", "Zurigo"), "en": ("Zurich", "Geneva")}, "ma": {"fr": ("Casablanca", "Marrakech"), "en": ("Casablanca", "Marrakesh")},
    "tr": {"tr": ("İstanbul", "Ankara"), "en": ("Istanbul", "Ankara")}, "jp": {"ja": ("東京", "名古屋"), "en": ("Tokyo", "Nagoya")}, "kr": {"ko": ("서울", "부산"), "en": ("Seoul", "Busan")},
    "rs": {"sr": ("Beograd", "Novi Sad"), "en": ("Belgrade", "Novi Sad")}, "no": {"nb": ("Oslo", "Drammen"), "en": ("Oslo", "Drammen")},
    "us": {"en": ("Chicago", "Indianapolis")}, "ca": {"en": ("Toronto", "London, Ontario"), "fr": ("Montréal", "Trois-Rivières")}, "au": {"en": ("Sydney", "Newcastle")},
    "br": {"pt-BR": ("São Paulo", "Curitiba"), "en": ("São Paulo", "Curitiba")}, "mx": {"es": ("Ciudad de México", "Querétaro"), "en": ("Mexico City", "Querétaro")},
    "cl": {"es": ("Santiago", "La Serena"), "en": ("Santiago", "La Serena")}, "ar": {"es": ("Buenos Aires", "Mar del Plata"), "en": ("Buenos Aires", "Mar del Plata")},
    "za": {"en": ("Johannesburg", "Bloemfontein")}, "my": {"en": ("Kuala Lumpur", "Ipoh")},
    "id": {"id": ("Jakarta", "Cirebon"), "en": ("Jakarta", "Cirebon")}, "tw": {"zh-TW": ("台北", "台中"), "en": ("Taipei", "Taichung")},
    "ph": {"en": ("Manila", "Tarlac City")}, "th": {"th": ("กรุงเทพมหานคร", "นครราชสีมา"), "en": ("Bangkok", "Nakhon Ratchasima")},
    "vn": {"vi": ("Hà Nội", "Lào Cai"), "en": ("Hanoi", "Lao Cai")}, "dz": {"fr": ("Alger", "Oran"), "en": ("Algiers", "Oran")},
}
VITESSE = {"rs": 115, "no": 95, "uk": 105, "es": 115, "pt": 115, "gr": 120, "nl": 100, "be": 112, "lu": 118, "dk": 118, "se": 108, "fi": 110, "ie": 112, "ch": 110, "ma": 112, "tr": 112, "jp": 88, "kr": 98, "us": 108, "ca": 100, "au": 100,
           "br": 90, "mx": 95, "cl": 100, "ar": 95, "za": 100, "my": 95, "id": 85, "tw": 85, "ph": 80, "th": 80, "vn": 80, "dz": 100}  # km/h, pour estimer les temps ; 125 ailleurs, comme en France
CODE_NOMINATIM = {"uk": "gb"}


def accueil(lang):
    if lang in AUTRES:
        return AUTRES[lang]["ACCUEIL"]
    i = LANGUES.index(lang)
    return {k: v[i] for k, v in ACCUEIL.items()}


assert all(len(v) == 7 for v in ACCUEIL.values())
