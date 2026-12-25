# File

App `org.frentani.File`. Schermata principale `14:99`. Tutte le 64 schermate: [catalogo File](catalogo/file.md).

L'organizzazione è quella del Finder di Apple, richiesta dall'utente: barra laterale con Recenti, Preferiti, Posizioni, Etichette; quattro viste; anteprima con Spazio. Le funzioni sono quelle di File di GNOME: non ne va persa nessuna.

## Finestra

Chiusa l'ultima finestra, File resta pronto per 10 minuti e si riapre dal bus (`DBusActivatable=true`) senza far ripartire Python: 18 ms invece di 130.

987×685, `finestra`, raggio 13. Barra 55 in legno scuro bordo, senza giunzione: fessura e filo di luce stanno solo sotto la barra in alto (vedi [Shell](04-shell.md)).

| Elemento | Posizione |
|---|---|
| Indietro, Avanti | 13,13 e 42,13, 28×28 |
| titolo della cartella | 86,17 Ubuntu Sans Bold 16 `#ECEBE7` (se la persona ha scelto un altro carattere, il suo) |
| selettore di vista | 300,13 149×28 `#FFF` 10%, raggio 8, quattro zone 35×22 |
| Azioni | 466,13 |
| Cerca | 640,13 233×28 `#FFF` 14% |
| riduci, ingrandisci, chiudi | 893, 923, 953 |
| barra laterale | 0,55 larga 233, `laterale` |
| contenuto | 233,57 754×594 |
| barra del percorso | 233,651 754×34, "12 elementi · 41 GB disponibili" |

Ridimensionando: la barra laterale resta 233 (trascinabile 180–377), il contenuto si adatta. Sotto 720 px la barra laterale si nasconde dietro un pulsante. Titolo e ricerca si accorciano per primi.

## Barra laterale

Intestazioni Ubuntu Sans Bold 11, `testo-secondario`. Righe 217×24, passo 25, raggio 5, icona 16. Scelta: fondo `#EFEADC` e quadratino rosso inclinato 8×8. Nello scuro: `riga`.

| Gruppo | Contenuto |
|---|---|
| **Recenti** | le ultime cartelle aperte, massimo 5, senza doppioni e senza quelle già in Preferiti. Più recente in alto. Le registra l'app in `org.frentani.file cartelle-recenti`. Rispetta "Cronologia file" di Privacy: se spenta, non registrare e nascondi il gruppo |
| **Preferiti** | File recenti, Scrivania, Documenti, Scaricati, Immagini, Musica, Video (se una di queste punta alla cartella personale si usa la cartella con il suo nome, quando esiste), Applicazioni, cartelle aggiunte dall'utente (segnalibri GTK in `~/.config/gtk-3.0/bookmarks`) |
| **Posizioni** | Cartella personale, Disco di sistema, ogni altro disco interno ed esterno (richiesta esplicita dell'utente), Rete, Cestino |
| **Etichette** | colori con nome, creati dall'utente |

- Dischi da `Gio.VolumeMonitor`. Non montati: presenti, icona al 60%, il clic li monta. Rimovibili: pulsante Espelli. Nome del disco, o "Disco da 500 GB".
- Trascinare una cartella nei Preferiti la aggiunge; trascinare file su una voce li sposta o copia.
- I gruppi si chiudono con un clic sull'intestazione; lo stato si ricorda.
- Applicazioni mostra le app installate come nella griglia, non i file `.desktop`.
- Etichette: salvate come attributo esteso `user.xdg.tags` se il file system lo permette, altrimenti in un archivio nostro. Clic su un'etichetta: tutti i file che la portano.

## Viste

Ctrl+1…4. La vista è ricordata per cartella, con quella generale come base.

| Vista | Figma | Aspetto |
|---|---|---|
| Icone | `14:99` | celle 135×118 raggio 8, passo 147 e 130, icona 69, nome a y 86 su due righe |
| Elenco | `14:338` | righe 738×34 raggio 5, alternate `riga-alterna`; colonne Nome, Ultima modifica, Dimensione, Tipo |
| Colonne | `14:626` | una colonna per livello, larga 200, con anteprima e dati nell'ultima |
| Galleria | `14:912` | immagine grande, dati a lato, striscia di miniature sotto |

- Elemento scelto: fondo `laterale`, nome leggibile, contorno nel fuoco da tastiera.
- Elenco: clic sull'intestazione ordina, secondo clic inverte. Larghezze trascinabili. "Colonne visibili" `113:100541`, anche solo per la cartella. Vista ad albero se attiva.
- Colonne: ← e → tra i livelli.
- Zoom: Ctrl++, Ctrl+−, Ctrl+0, Ctrl+rotella. Cinque grandezze: 34, 55, 69, 89, 144.
- Didascalie sotto il nome (`113:100791`): fino a tre, crescono con lo zoom.
- Ordina: nome (naturale: 2 prima di 10), data, dimensione, tipo, creazione; cartelle prima se attivo.

## Aprire e spostarsi

- Doppio clic o Invio apre (clic singolo se `org.gnome.nautilus.preferences click-policy`). Ctrl+Invio in una scheda, Maiusc+Invio in una finestra. Clic centrale: nuova scheda.
- Indietro e Avanti come in un browser, una cronologia per scheda: Alt+←, Alt+→, tasti laterali del mouse, pressione lunga per l'elenco. Alt+↑ cartella superiore.
- Barra del percorso: ogni parte è cliccabile e accetta file trascinati. Ctrl+L la trasforma in un campo con completamento (`45:3614`). Tasto destro: Copia posizione, Modifica posizione.
- Scrivere lettere nella vista: porta al primo nome che comincia così. Ctrl+F: cerca.
- Schede (`45:6324`): Ctrl+T, Ctrl+W, Ctrl+Tab, trascinabili fuori. Con una sola la barra non c'è.

## Anteprima rapida

Spazio (`14:1151`), 377×542, sopra la finestra. Immagini, PDF, testo, audio, video, cartelle (contenuto e dimensione). Frecce per passare agli altri file, Spazio o Esc chiude. Tipo sconosciuto: icona e dati. Non esegue mai codice contenuto nel file.

## Cerca

- Cerca nella cartella e nelle sottocartelle; "Questo computer" allarga (`14:1413`). Scorre le cartelle in un thread leggendo solo i nomi e apre soltanto i file trovati: 20.000 file in meno di un decimo di secondo. Parte 50 ms dopo l'ultimo tasto. LocalSearch non serve: trova solo parole intere e solo nelle cartelle indicizzate.
- Risultati man mano, a gruppi ogni 0,1 s, con percorso. Annulla con Esc e torna dov'eri.
- Filtri (`45:2116`): data, intervallo (`113:101485`), tipo (`113:101850`), contenuto. I filtri attivi sono etichette con ✕ sotto la barra.
- Nessun risultato: `45:5110`, con "Cerca in tutto il computer".

## Selezione

Ctrl+clic, Maiusc+clic, rettangolo, Ctrl+A, Ctrl+Maiusc+I inverte, Ctrl+S modello (`113:101026`). Con più elementi il titolo dice "3 selezionati" e la barra in basso la somma delle dimensioni (`45:6112`).

## Menu

| Menu | Figma |
|---|---|
| file | `14:1598` |
| sfondo della cartella | `45:1325` |
| principale (Azioni) | `45:1510` |
| vista e ordinamento | `45:1619` |
| più elementi | `45:1724` |
| voce della barra laterale | `45:1841` |
| disco | `45:1932` |
| percorso | `45:2025` |
| archivio | `113:103279` |
| programma o script | `113:103569` |
| elemento del cestino | `45:4623` |
| nuovo documento | `45:1421` |

"Etichette" nel menu file: punti colorati, clic mette o toglie. "Apri con ›": app adatte, poi "Altra app…" (`45:2784`) con "Usa sempre".

"Esegui come programma" chiede conferma la prima volta per ogni file e lo apre nel Terminale. Un doppio clic su uno script lo apre nell'editor, non lo esegue. I file `.desktop` fuori dalle cartelle di sistema non si avviano finché l'utente non li autorizza.

## Operazioni sui file

È la parte dove un errore fa perdere dati.

1. Usa `Gio.File` asincrono. Mai comandi di shell composti con i nomi dei file.
2. Trascinare: stesso disco sposta, altro disco copia. Ctrl copia, Maiusc sposta, Alt chiede. Il puntatore mostra quale.
3. **Spostare tra dischi**: copia, verifica dimensione, solo dopo elimina l'originale.
4. Copia prima in un file temporaneo nella destinazione, poi rinomina: annullare o staccare il disco non lascia file a metà che sembrano buoni.
5. Conflitto (`45:3070`): Salta, Sostituisci, Tieni entrambi (aggiunta: "Relazione (2).pdf"), "Applica a tutti". Per le cartelle: Unisci. Il fuoco iniziale è su Salta. Mostra data e dimensione di entrambi.
6. Vieta di spostare una cartella dentro se stessa, con un messaggio chiaro.
7. Spazio insufficiente: controllalo prima di iniziare e di' quanto manca. Limite di 4 GB su FAT: avvisa prima.
8. Avanzamento (`45:6575`, `45:6658`): compare dopo un secondo; quantità, velocità, tempo, Pausa, Annulla. Più operazioni in coda. Chiudere la finestra non le interrompe.
9. Errore su un file: Salta, Riprova, Annulla. Alla fine, elenco di quelli non riusciti.
10. Annulla e Ripeti (Ctrl+Z, Ctrl+Maiusc+Z) per spostare, copiare, rinominare, creare, cestinare. Il messaggio dice che cosa è stato annullato.
11. Collegamenti simbolici: copiati come collegamenti. Eliminare un collegamento non tocca l'originale.
12. Nomi: rifiuta `/` e nomi vuoti; avvisa per nomi che iniziano con punto. Nomi non UTF‑8: mostrali e lasciali rinominare.

Rinomina: F2 seleziona il nome senza estensione. Più file (`45:2389`): modello con numero, data, nome originale; oppure trova e sostituisci; anteprima viva e conflitti segnalati prima di confermare.

## Cestino ed eliminazione

- Canc sposta nel cestino, con avviso e **Annulla** (`45:6409`). Maiusc+Canc elimina per sempre, con conferma (`45:3170`).
- Se il file sta su un disco senza cestino, dillo e chiedi: non eliminare in silenzio.
- Cestino (`45:4416`): posizione originale e data. Ripristina ricrea le cartelle mancanti; se il posto è occupato chiede.
- Svuota (`45:3257`) dice quanti elementi e quanto spazio.

## Archivi

Leggi e scrivi con `gnome-autoar` o `libarchive`. Crea (`45:2880`): .zip, .tar.xz, .7z; password solo per i formati che la supportano. Estrai qui crea una cartella se l'archivio ha più elementi in radice. Password `113:102085`; errata: "Password non corretta" e il campo resta. Rifiuta voci con percorsi assoluti o `..`.

## Proprietà e permessi

- Proprietà (`45:2485`, cartella `113:102552`, disco `45:2686`): tipo, dimensione (calcolata in secondo piano, annullabile), posizione, date, permessi, Apri con.
- Permessi (`45:2588`): proprietario, gruppo, altri, eseguibile. Solo il proprietario li cambia, gli altri li leggono.
- File contenuti (`113:102311`): conferma, perché tocca tutto l'albero. Vietalo su `/`, `/usr`, `/etc` e sulla cartella personale intera.
- Per file dell'amministratore usa `admin://` con polkit. L'app non gira mai come root.

## Dischi

Smonta, Espelli (`45:6492` solo a scrittura finita), Formatta (`45:3431`: scrivere il nome per confermare, mai sul disco di sistema), disco cifrato (`45:3524`, "Ricorda" nel portachiavi). Servizio UDisks2 tramite `Gio` e `UDisks`.

## Rete

Rete (`45:5512`) con `network://`, server salvati, Connetti (`45:5717`): smb, sftp, ftp, dav, nfs. Accesso `45:5806`: nome utente, dominio, password (nel disegno manca il campo: aggiungilo), "Ricorda" fino all'uscita o per sempre nel portachiavi. Le cartelle lente non bloccano la finestra: `45:5310` con Interrompi. Per ftp e http avvisa che la password viaggia in chiaro.

## Stati

Caricamento `45:5310`, cartella vuota `45:4910`, nessun risultato `45:5110`, permesso negato `45:3344`, cestino vuoto `45:4710`. Aggiungi: posizione inesistente ("La cartella è stata spostata o eliminata", torna alla superiore) e disco scollegato mentre lo si guarda.

## Preferenze

`45:3703`. Chiavi `org.gnome.nautilus.preferences` dove esistono, così Nautilus e File restano uguali: `click-policy`, `show-create-link`, `show-delete-permanently`, `show-image-thumbnails`, `show-directory-item-counts`, `recursive-search`, `date-time-format`, `show-hidden-files`, `default-sort-order`. Cartelle prima dei file: `org.gtk.gtk4.Settings.FileChooser sort-directories-first`.

Miniature dalla cache standard (`~/.cache/thumbnails`), con i generatori di sistema in ambiente isolato. "Solo file locali" evita di scaricare da rete.

## Collegamento al sistema

- Diventa l'app predefinita per `inode/directory` **solo quando l'utente lo sceglie**.
- `org.freedesktop.FileManager1` è registrato da Nautilus: offri la stessa interfaccia ("Mostra nella cartella") quando la nostra è predefinita.
- Le estensioni di Nautilus (cloud, condivisione) non funzionano nella nostra app: segnalalo.
- `genera.py`, `Frentani` e gli altri nomi in Figma sono esempi.

## Scorciatoie

Quelle disegnate (`45:3808`) più: Ctrl+C X V, Ctrl+Z, Ctrl+Maiusc+Z, Ctrl+Maiusc+N nuova cartella, Ctrl+N finestra, Ctrl+T scheda, Ctrl+H nascosti, Ctrl+L posizione, Ctrl+I o Alt+Invio proprietà, Ctrl+D preferiti, Ctrl+1–4 viste, F2, F5, F9 barra laterale, Spazio, Canc, Maiusc+Canc, Alt+frecce.

## È finito quando

Le prove automatiche, in una cartella temporanea, coprono: copia e spostamento tra dischi diversi, annullamento a metà, conflitti, spazio finito, permessi, collegamenti, nomi strani (spazi, a capo, emoji, non UTF‑8), 10.000 file, cestino e ripristino, annulla e ripeti. Una cartella da 10.000 elementi si apre in meno di un secondo e scorre senza scatti.
