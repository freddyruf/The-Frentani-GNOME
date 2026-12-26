# La mia libreria: specifica per l'AI che la programmerà

Devi costruire un'applicazione desktop per GNOME (Linux) che mostra i giochi installati come copertine disposte su una libreria vera: quella dell'utente, con tre mensole rosse, muro chiaro e i suoi oggetti decorativi. Il prototipo Figma è il riferimento visivo. Dove questo documento e Figma non coincidono, chiedi all'utente. Parla con lui in italiano.

## Riferimenti

- Figma (file privato), pagina **09 · Shell, centro di controllo e Impostazioni**, schermate "Libreria · …", flussi "Primo avvio" e "Libreria".
- Oggetti decorativi: disegni vettoriali `Libreria/oggetti/*.svg` (in Figma componenti `Oggetto/…`, nella pagina "08 · Libreria giochi"). Si rigenerano con `oggetti/genera.py`. Accanto c'è `Libreria/Gioco 3D`: la scatola in sette pose, per ogni gioco del prototipo e per chi non ha copertina. I PNG nella stessa cartella sono vecchi ritagli: non usarli.
- Legno del mobile in basso: `Texture/Texture legno scuro bordo scrivania 1.png`.

Gli oggetti sono disegni vettoriali con luci, ombre e materiali, senza foto dentro. Non usare filtri SVG (Figma non li importa): la grana è fatta di trattini.

| File | Che cosa ritrae |
|---|---|
| `robot` | robot a molla, forme piatte |
| `creatura` | creatura spaziale con un occhio solo |
| `sfera` | sfera di vetro con un pianeta dentro |
| `orso` | orso di bronzo ossidato con la fascia borchiata |
| `clessidra` | cornice nera, vuota dietro (si vede il muro), sabbia rossa |
| `targa` | targa italiana bianca con le due fasce blu; la scritta è Inter grassetto #17181A, larga al massimo il 78% della targa |
| `vinili` | pila di dischi con sopra una busta ocra e rossa e una bianca |
| `scatola` | cassetta blu di metallo con maniglia, serratura, chiave e due coniglietti adesivi |
| `diario` | diario di pelle con le foglie impresse, laccio e bottone di legno |

La sagoma che fa da appoggio (`SAGOME` in `disposizione.py`) segue il contorno del disegno entro 3 px: se cambi un disegno, aggiornala. La prova `test_la_sagoma_segue_il_disegno` lo controlla.

## Idea di fondo

La schermata principale è uno scaffale in cui ogni gioco ha **un suo posto e una sua posa**, scelti a caso quando viene aggiunto e poi **fissi**. L'utente deve ritrovare un gioco ricordando dov'è. Non riordinare mai da solo i giochi già presenti.

## Schermate

| # | Schermata | ID Figma | Quando compare | Uscite |
|---|---|---|---|---|
| 01 | Benvenuto | 19:6 | primo avvio, nessun gioco (restano gli oggetti) | Cerca i miei giochi → 02; Aggiungine uno a mano → 13 |
| 02 | Scansione | 19:113 | ricerca giochi e copertine; lo scaffale si riempie man mano | Vai alla libreria → 03 |
| 03 | Scaffale | 18:2 | schermata principale | clic su un gioco → 05 (o 07 per l’altro gioco d’esempio); clic destro → 10; comandi in cima → 08, 12, 13, 14 |
| 04 | Nuovo gioco | 19:232 | trovato un gioco nuovo | Lascialo qui → 03; Altro posto → nuovo posto a caso (resta su 04); Lo sposto io → 12 |
| 05 | Dettaglio | 19:344 | clic su un gioco installato | Gioca → 06; Altro… → 10; Rimetti a posto → 03 |
| 06 | In esecuzione | 19:462, 27:1775 | gioco avviato | Interrompi (chiedi conferma) → 05 / 07 |
| 07 | Dettaglio (secondo esempio) | 19:580 | come 05, con Big Walk | Gioca → 06; Altro… → 10; Rimetti a posto → 03 |
| 08 | Cerca | 19:698 | si scrive nella casella di ricerca: gli altri oggetti sbiadiscono, i posti non cambiano | Invio o clic → 05; Esc → 03 |
| 09 | Nessun risultato | 19:800 | ricerca vuota | Aggiungi “…” → 13; Cancella ricerca → 03 |
| 10 | Menu gioco | 19:909 | clic destro, tasto Menu, Maiusc+F10 | Gioca, Dettagli, Sposta, Cambia posa, Altro posto a caso, Cambia copertina, Apri cartella, Rimuovi |
| 11 | Scegli copertina | 19:1028 | dal menu | Usa questa, Scegli un file, Annulla |
| 12 | Disponi | 19:1146 | pulsante Disponi (diventa "Fine") | trascinare giochi e oggetti; R ruota; Spazio cambia posa; Esc termina |
| 13 | Aggiungi un gioco | 19:1261 | pulsante Aggiungi | nome + comando → 04 |
| 14 | Impostazioni | 19:1377 | pulsante Impostazioni | sorgenti, copertine, regole dello scaffale |
| 15 | Senza rete | 19:1515 | copertina non scaricabile | copertina di ripiego col titolo; Riprova ora |
| 16 | Rimuovi | 19:1621 | dal menu | toglie solo dallo scaffale, **mai** file o salvataggi |
| 18 | Launcher mancante | 45:15795 | Steam o altro launcher assente o non avviabile | avviso con il motivo |
| 19 | Avvio fallito | 45:15842 | il launcher ha dato errore | Riprova → 06; aggiungere "Apri registro" |
| 20 | Chiave API mancante | 45:15889 | copertine non scaricabili senza chiave | Apri impostazioni → 14 |
| 21 | Disco scollegato | 45:15936 | il disco dei giochi manca | Ho capito → 03; i giochi spariscono e poi riprendono il loro posto |
| 22 | Cartella aperta | 45:15983 | Apri cartella dal menu | si apre File; l'avviso è solo del prototipo |
| 23 | Copertina da file | 45:16030 | Scegli un file in 11 | finestra Apri del sistema, poi 03 |
| 17 | Seconda libreria | non disegnata | i giochi installati non stanno sulla prima | frecce ‹ ›, stesso aspetto della 03 |
| 24 | Nel desktop | 181:206158 | come si vede fra barra in alto e dock: legno fino in fondo, riquadro chiaro della Libreria a destra delle app | — |

I giochi mostrati (Cairn, Big Walk, Deadlock) sono di esempio; Deadlock compare in 04 come "gioco nuovo". Descrizioni e alcune statistiche sono **di esempio**. Nel prototipo Disponi non permette di trascinare e la ricerca è simulata: il comportamento vero è quello scritto qui. La vecchia schermata della seconda libreria è nella pagina "99 · Archivio": non seguirla.

Stati ancora non disegnati, da prevedere nello stesso stile: installazione in corso, chiave API errata (la 20 mostra solo quella mancante).

Stile, componenti e regole comuni del desktop: [Specifiche/00-LEGGIMI-PRIMA.md](../Specifiche/00-LEGGIMI-PRIMA.md). Testi e uscite di ogni schermata: [catalogo Libreria](../Specifiche/catalogo/libreria.md).

## Aspetto

Schermo di riferimento 1920×1080; scala tutto in proporzione (minimo consigliato 1280×720).

- **Non è una finestra, è una schermata di sistema** (deciso dall'utente il 25/12/2026), come Applicazioni di GNOME: sempre ingrandita fra la barra in alto e il dock, angoli squadrati, nessuna barra del titolo e nessun pulsante per chiudere, ridurre o ingrandire. Se la si ripristina o trascina torna ingrandita. Si esce con Esc, un livello alla volta (dialogo, gioco in primo piano, Disponi, ricerca, avviso, scheda, poi l'app), con Ctrl+W o con un clic sulla sua icona, che sta in un riquadro chiaro a parte, fra le app del dock e Mostra applicazioni, senza trattino. Come sopra ogni finestra, sotto la barra in alto non c'è il filo di luce della giunzione ([Shell](../Specifiche/04-shell.md)).
- In cima i comandi stanno sul muro, senza uno sfondo loro (fascia di 55 px): a sinistra il conto dei giochi, al centro la ricerca, a destra Disponi, Aggiungi e Impostazioni. Ricerca e pulsanti sono pastiglie trasparenti di raggio 17, alte 34 px.
- Muro `#EDE9DF`. Mensole da x=80 a x=1840, bordo di dietro del piano a **y=300, 624, 948**: piano `#C8322B` di 34 px, fronte `#A82A24` di 55 px (deciso dall'utente il 25/12/2026: mensole spesse), ombra sfocata sotto. I pezzi poggiano a 29 px dal bordo di dietro; sopra restano 262 px liberi. La targa sta sul fronte della mensola di sotto. In basso il mobile in legno scuro: nel desktop Frentani la Shell lo continua dietro al dock fino al bordo dello schermo, così finché la Libreria è in vista lo sfondo arancione non si vede da nessuna parte.
- Pannelli `#F7F4EA`, raggio 13, ombra morbida. Pulsante primario `#1D1D1B` con testo `#EFEADC`; secondario `#E3DDCB`.
- Testo `#1D1D1B`, secondario `#6F6C66`. 
- Caratteri (Google Fonts, licenza OFL; includili nell'applicazione, sul computer non sono installati tutti):
  - **Inter** per l'interfaccia (testi, pulsanti, numeri, titoli sulle coste).
  - **Allerta Stencil** solo per i titoli grandi e le poche parole da targa (dai 18 px in su: titoli dei dialoghi e di gioco).
  - **IBM Plex Mono** solo per i percorsi di file e cartelle.
  - In Figma sono gli stili di testo `Libreria/…`.
- Niente rosso nei controlli: il rosso è già quello delle mensole.
- Stile: Le Corbusier (ordine, campi di colore piatti) e Richard Sapper (nero essenziale, comandi che si capiscono guardandoli).

## Il gioco viene davanti (dettaglio, schermate 05, 06, 07)

È la scatola stessa a staccarsi dallo scaffale.

1. **Volo** (0,7 s, ease-out): la scatola parte dal suo posto, nella posa che ha, si gira in volo e arriva davanti, con il centro a 760 su 1920 e la copertina alta 820, girata di 24° (si vede la costa) e inclinata di 4°. Il posto sullo scaffale resta vuoto. A sinistra il resto si scurisce (`#1D1D1B` all'85%); dal centro della scatola al bordo destro compare una **pagina** chiara `#EFEADC`, anche in stile scuro. La scatola sta a cavallo dei due, con un'ombra che ne segue la sagoma.
2. **Poi tutto resta fermo.** Nessun galleggiamento né oscillazione, né della copertina né delle info.
3. **Info sulla pagina** (versione «4 · Pagina», scelta dall'utente il 26/12/2026), 406 a destra del centro della scatola, larghe fino a 610: titolo in Allerta Stencil (90 pt fino a 7 lettere, 54 fino a 14, poi 34), riga dei dati, filo nero di 5, descrizione, ore, ultima partita e spazio in tre colonne fra due fili di 2, poi **Gioca** (nero, alto 89, con un punto rosso) e, a parole, **Altro…** e **Rimetti a posto**. Se non ci stanno in altezza, la colonna scorre.
4. **Rimetti a posto** (o Esc, o un clic sul buio o sulla scatola): volo al contrario, fino alla stessa posizione e posa di prima. Un clic sulla pagina non chiude.

Con le animazioni ridotte di sistema (`gtk-enable-animations` spento) niente volo: una semplice dissolvenza.

Il prototipo mostra il volo per Cairn e Big Walk; nell’app vale per tutti i giochi, anche per quelli di costa o di piatto (la scatola si gira mentre arriva). I fotogrammi "· galleggia" nella pagina "99 · Archivio" sono scartati: non seguirli.

## Il disco parte (Gioca)

Al clic su **Gioca** il gioco parte subito; l'animazione gli va accanto e non lo ritarda. Il disco è il CD del gioco: la copertina stampata sopra, bordo d'argento, anello chiaro e foro al centro, diametro 0,9 volte la larghezza della custodia. A destra dello schermo compare la bocca di un lettore a fessura. In tutto 2,15 s.

| Tempo | Cosa succede |
|---|---|
| 0–450 ms | il disco scorre fuori dal lato destro della custodia, che lo copre |
| 450–1250 ms | vola al bordo destro: parte da fermo, accelera e **frena a lungo** fino a fermarsi con il 35% del diametro già nella fessura |
| 1250–1400 ms | il lettore lo aggancia: fermo, con un piccolo strattone indietro (1% del diametro) |
| 1400–2150 ms | il motore lo tira dentro a **velocità costante**, circa un diametro al secondo, senza rallentare; poi la fessura sfuma |

I tempi vengono da un lettore a fessura vero, guardato ogni 0,2 s ([video](https://www.youtube.com/watch?v=mG1cpi03PMs)). Con le animazioni di sistema spente non si vede niente di tutto questo. «Rimetti a posto» lo interrompe. Se il launcher non si avvia, il disco sparisce e compare l'avviso 18.

Attenzione ai clic sul pannello del gioco: per non chiuderlo cliccando sulle scritte si controlla **dove** cade il clic. Un gesto che «prende» il clic sul contenitore lo toglie anche ai suoi pulsanti (è il motivo per cui «Gioca» non rispondeva).

## Pose di un gioco

Ogni gioco è una **scatola in 3D** (deciso dall'utente il 25/12/2026): copertina larga 128–150 in proporzione 2:3, spessa 36. La misura resta sua in ogni posa. Si guarda un po' dall'alto, senza punto di fuga: ciò che viene avanti di 4 scende di 1 sullo schermo. Se ne vedono due o tre facce: copertina, costa con il titolo, plastica `#3A3A36` con la riga dove la custodia si apre. La luce viene da sinistra, dall'alto e da davanti; le facce in ombra si scuriscono fino al 40%.

| Posa | Misure | Regole |
|---|---|---|
| Di fronte | girato di 8–34° a destra o a sinistra | mai perfettamente di faccia e mai a testa in giù |
| Appoggiata | inclinata di 8–38°, girata di 4–21° | solo se il lato verso cui pende tocca un oggetto o un altro gioco; mai a testa in giù |
| Coricata | sul lato lungo, girata di 6–30° | titolo della copertina di traverso; anche in cima a una pila |
| Di costa | girata di 8–34°: si vedono costa e copertina di scorcio | in gruppi fino a 5, contro un oggetto o un'altra costa; titolo verticale, dall'alto in basso, su copertina scurita |
| Di piatto | girata di 3–30°, ognuna a modo suo | pile storte fino a 4, titolo orizzontale; in cima può starci un piccolo oggetto o un altro gioco in piedi o coricato |

Un gioco può stare anche **sopra** la clessidra e la scatola blu, che hanno un piano in cima.

Gli oggetti fanno da appoggio e da fermalibri: diario, robot, sfera di vetro, creatura spaziale, orso, clessidra, scatola blu, pila di vinili, targa "FRENTANI" (davanti al bordo della mensola). Altezze nel prototipo: robot 212, sfera 180, vinili 178, diario 156, clessidra 144, creatura 100, orso 67, scatola 67, targa 37.

## Come scegliere il posto

1. Ogni mensola è un segmento; calcola gli intervalli liberi usando l'ingombro della scatola **già girata e proiettata**, con 8 px di margine.
2. Genera le combinazioni posto + posa possibili: di fronte ovunque ci stia; appoggiata solo a contatto con un sostegno; di costa vicino ad altre coste o a un fermalibro; di piatto su una pila o per iniziarne una.
3. Scegline una a caso, pesando: di fronte 14%, appoggiata 32%, coricata 20%, costa 14%, piatto 20%. Favorisci i giochi usati di recente nelle pose di fronte solo **al momento dell'inserimento**.
4. Salva posizione, posa, giro, verso, angolo e libreria. Non ricalcolare ai successivi avvii. Unica eccezione: i giochi salvati prima del 3D (giro 0) prendono una posa nuova una volta sola.
5. Se non c'è posto, crea una nuova libreria.
6. Se si toglie un gioco o un oggetto che faceva da sostegno, raddrizza solo chi ci si appoggiava.
7. Rispetta le impostazioni "Posto a caso per i nuovi giochi" e "Appoggiali agli oggetti".

## Dove trovare i giochi

- **Steam**: `libraryfolders.vdf` e `steamapps/appmanifest_<appid>.acf`. Cartelle tipiche: `~/.steam/debian-installation` e `~/.var/app/com.valvesoftware.Steam/.local/share/Steam`. Togli i doppioni per appid. Escludi ciò che non è un gioco (Proton, Steam Linux Runtime, Redistributables, programmi come Wallpaper Engine) controllando il tipo dell'app, non solo il nome.
- **Lutris**: database e `~/.local/share/lutris/games/*.yml`. Escludi le voci che puntano a programmi di installazione (`setup.exe`).
- **Heroic** (Epic, GOG): facoltativo, se installato.
- **A mano**: nome + comando di avvio.
- **Regola: sullo scaffale ci sono solo i giochi installati.** Quelli solo posseduti non compaiono, né sbiaditi né con un pulsante "Installa". Un gioco che sparisce e poi torna (disco staccato, sorgente spenta) riprende esattamente il suo posto, anche sotto una pila: quelli sopra risalgono. Un gioco compare quando il download è completo (Steam: `StateFlags` con il bit 4, installazione completa). Se viene disinstallato sparisce, ma la sua posizione resta salvata: se torna, torna lì. I giochi che si appoggiavano a lui si raddrizzano.

Controlla la cartella all'avvio e osserva le modifiche mentre l'app è aperta.

## Copertine

In quest'ordine:

1. Cache locale di Steam: `appcache/librarycache/<appid>/` (`library_600x900.jpg`, a volte in una sottocartella o chiamata `library_capsule.jpg`).
2. SteamGridDB API v2 (chiave dell'utente), verticali 600×900, anche per giochi non Steam.
3. IGDB (credenziali Twitch dell'utente), anche per dati come anno e sviluppatore.
4. Ripiego: rettangolo grigio `#8D8A83` con il titolo.

Verifica la documentazione attuale delle API e i loro termini d'uso prima di scrivere il codice. Salva le chiavi nel portachiavi di GNOME (libsecret), mai nel codice. Scarica solo ciò che serve e tieni tutto in cache in `~/.cache/`.

## Architettura proposta

GTK 4 + libadwaita in Python (PyGObject). Lo scaffale è un widget personalizzato che disegna mensole, oggetti e copertine con `Gtk.Snapshot`, con le trasformazioni per le rotazioni.

- `sorgenti/`: un modulo per Steam, Lutris, Heroic, manuale; tutti restituiscono `Gioco(id, sorgente, titolo, comando, installato)`.
- `copertine.py`: catena di ripiego e cache.
- `disposizione.py`: regole di posa e collisioni, senza dipendenze grafiche e con test (usa un generatore casuale con seme).
- `archivio.py`: SQLite in `~/.local/share/la-mia-libreria/`.
- `ui/`: scaffale, schede, menu, impostazioni.

Avvia i giochi tramite il launcher (`steam steam://rungameid/<appid>`, `lutris lutris:rungameid/<id>`) e passa i comandi manuali come lista di argomenti, senza shell.

## Accessibilità

Ogni gioco è raggiungibile da tastiera (frecce tra i vicini, Invio apre, Menu apre il menu), ha un nome leggibile dagli screen reader e un contorno di focus di 5 px. Ogni azione di trascinamento ha un equivalente da tastiera. Rispetta la riduzione delle animazioni.

## Ordine di lavoro

1. Scaffale statico con disposizione salvata.
2. Steam + copertine dalla cache locale + avvio.
3. Regole di posa e inserimento di nuovi giochi.
4. Disponi, menu, ricerca.
5. Lutris, aggiunta manuale, copertine online, impostazioni, stati di errore.

## È finito quando

- al riavvio ogni gioco è esattamente dove era;
- nessun gioco si sovrappone a un altro in modo involontario né esce dalla mensola;
- senza rete e senza chiavi API l'app resta usabile;
- rimuovere dalla libreria non cancella nulla dal disco.
