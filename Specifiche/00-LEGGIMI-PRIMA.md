# Desktop Frentani: guida per l'AI che lo realizza

Leggi questo file per intero prima di scrivere codice. Dice che cosa costruire, in che ordine, quali documenti aprire e che cosa del disegno **non** va copiato.

Il progetto è un desktop Linux completo: una versione modificata di GNOME Shell più sei app scritte da zero. L'aspetto è disegnato in Figma, le regole di funzionamento sono in questa cartella.

## Decisioni già prese dall'utente

Non riaprirle. Se una si rivela impossibile, fermati e spiega perché.

| Tema | Decisione |
|---|---|
| Base | Copia modificata (fork) del codice di GNOME Shell. Non un'estensione, non una shell nuova. |
| Sistema | Ubuntu 26.04, GNOME Shell 50.1, Wayland. |
| App da scrivere | File, Libreria, Giradischi, Centro audio, Risorse, Impostazioni. |
| Altre app | Restano quelle di GNOME, con colori e caratteri del tema. Somiglieranno al disegno, non saranno identiche. |
| Stile scuro | Le finestre diventano scure. La Shell (barra, dock, pannelli) non cambia. La versione scura è in Figma, pagina "10 · Stile scuro" (stessi nomi delle schermate chiare), con i colori di [01-stile.md](01-stile.md). |
| Destinatari | Prima il computer dell'utente, poi altre persone. Quindi testi traducibili e misure adattabili fin dall'inizio. |
| Interruttori | Levette fotografate della lampada, nel centro di controllo e nelle Impostazioni. |
| Volume | Non sta nel pannello principale: ha il Centro audio e la finestrella da tastiera. |
| Cavo audio staccato | L'audio va in muto finché non si riattacca. |
| Giradischi nel dock | Ha la sua icona, un disco con il braccio: la nota resta all'app Musica. |
| Icone delle app | Si ridisegnano solo quelle di sistema. Discord, Steam, Bazaar, i browser, la posta e le altre app installate tengono la loro. |
| Libreria | Mostra solo i giochi installati. Nessun galleggiamento continuo dei giochi. |

## Documenti

| File | Contenuto | Quando serve |
|---|---|---|
| [01-stile.md](01-stile.md) | colori chiari e scuri, caratteri, misure, texture, icone, file da usare | sempre |
| [02-componenti.md](02-componenti.md) | pulsanti, levette, righe, menu, finestre: misure, stati, animazioni, tastiera, accessibilità | sempre |
| [03-architettura.md](03-architettura.md) | cartelle, compilazione, sessione separata, prove sicure, quali file della Shell toccare | prima di compilare |
| [04-shell.md](04-shell.md) | barra, dock, Attività, griglia app, ricerca, blocco, accesso, finestrelle | Shell |
| [05-centro-di-controllo.md](05-centro-di-controllo.md) | pannello con levette, sottomenu, spegnimento | Shell |
| [06-centro-audio.md](06-centro-audio.md) | cavi, uscita, mixer, volume delle app, finestrella del volume | Shell |
| [07-notifiche.md](07-notifiche.md) | centro notifiche, avvisi, calendario, eventi, meteo | Shell |
| [08-finestre-e-scrivania.md](08-finestre-e-scrivania.md) | icone sulla scrivania, affiancamento, menu, finestre di sistema, tastiera su schermo | Shell |
| [09-impostazioni.md](09-impostazioni.md) | tutti i pannelli con la chiave o il servizio che comanda ogni voce | app |
| [10-file.md](10-file.md) | gestore dei file | app |
| [11-giradischi.md](11-giradischi.md) | controllo della riproduzione in corso | app |
| [12-risorse.md](12-risorse.md) | monitor di sistema | app |
| [13-tema-altre-app.md](13-tema-altre-app.md) | tema per le app non riscritte | tema |
| [14-collaudo.md](14-collaudo.md) | che cosa provare prima di dire "fatto", punti ancora aperti | alla fine di ogni parte |
| [Libreria](../Libreria/SPECIFICA-per-AI.md) | libreria dei giochi (documento precedente, ancora valido) | app |
| [catalogo/](catalogo/00-indice.md) | tutte le 1167 schermate: identificativo Figma, testi, dove porta ogni comando | per ogni schermata |
| [COPERTURA-GNOME.md](../COPERTURA-GNOME.md) | che cosa è disegnato e che cosa no | per i dubbi |

## Se due fonti si contraddicono

Vale la prima di questo elenco:

1. una richiesta diretta dell'utente;
2. la tabella delle decisioni qui sopra;
3. i documenti di questa cartella;
4. il disegno in Figma;
5. il comportamento originale di GNOME.

Se una funzione di GNOME non è citata da nessuna parte, **mantienila**: l'utente ha chiesto di non perdere funzioni. Dalle il componente più vicino di [02-componenti.md](02-componenti.md) e segnalala nel resoconto.

## Come usare Figma

- File Figma privato, pagina **09 · Shell, centro di controllo e Impostazioni** (`30:2`). Tutto è lì, anche File e Libreria.
- Il numero accanto a ogni schermata (per esempio `30:557`) è il suo identificativo nel file Figma.
- Prima di realizzare una schermata cerca il suo nome nel [catalogo](catalogo/00-indice.md), leggi le uscite, poi apri l'immagine.
- Le schermate sono 1920×1080, con Inter 11 e testo al 100%. Come cambiano per altri schermi e altre scelte: [Adattarsi all'utente](01-stile.md#adattarsi-allutente) e la tavola "Adattamento" (`174:149`, pagina 01). Le coordinate nei documenti sono `x,y larghezza×altezza`. Dove non è detto altro, si misurano dall'angolo in alto a sinistra dell'elemento che le contiene.
- Se un numero di un documento differisce da Figma di 1 px, usa il documento.

## Che cosa del prototipo non va copiato

Figma simula. Questi comportamenti sono trucchi del prototipo:

| Nel prototipo | Nel software |
|---|---|
| Tasti G, F, L, S, W, T, Z, D, X, J, Q, E, K, B, U, P, O, V, C, R, A, Y, 0–9, I, H | Servono solo a saltare tra schermate. **Non sono scorciatoie.** Quelle vere sono in [04-shell.md](04-shell.md). |
| ↑ e ↓ per il volume, M e N per il muto | Tasti multimediali della tastiera. |
| Clic su un elemento per aprire il menu destro | Tasto destro, tasto Menu, Maiusc+F10, pressione lunga al tocco. |
| Finestrella del volume visibile 5 secondi | 1,5 secondi, come in GNOME. |
| Attesa fissa di 2–3 secondi negli avanzamenti | Dura quanto l'operazione vera. |
| Manopola del volume a 11 scatti | Valore continuo da 0 a 100 (o 150). |
| Cavo audio fermo a metà strada | Segue il puntatore. |
| Scegliere un'opzione nelle Impostazioni non cambia il testo | Il valore si aggiorna subito e si salva. |
| "Avanti" in File non risponde | Funziona come nella cronologia di un browser. |
| Pulsante "Indietro" che va a una schermata fissa | Torna al livello precedente. |
| Icone senza schermata (Browser, Posta, Chat…) che aprono Attività | Avviano l'app installata. |
| La pagina `Indice del prototipo` | Non esiste nel prodotto. |

## Dati di esempio

Sono inventati e non vanno scritti nel codice: nomi di persone, reti (`Casa Frentani`, `Biblioteca comunale`), nome del computer, brani, notifiche, eventi, meteo di Roma, dimensioni dei dischi, processi, percentuali, file. Ogni valore arriva dal sistema. Quando il sistema non lo fornisce usa lo stato vuoto disegnato, mai un valore finto.

Il software non deve contenere il nome o l'indirizzo email dell'utente.

## Errori noti nel disegno

Correggili nel software, non riprodurli:

- `Libreria · 06`: la descrizione di Big Walk è quella di un altro gioco.
- `File · Informazioni`: "GNOME 47" è un testo di esempio. Mostra la versione della nostra app.
- Impostazioni, grandezza delle icone del dock: le scelte dicono 34/55/89, il valore dice 48 o 56. Scelta dell'utente (25/12/2026): la grandezza di partenza è 48, come in Ubuntu; le scelte sono 34, 48, 56, 64, 89.
- "Suoni senza correzioni" e "Suono senza correzioni": usa sempre la seconda.
- L'opzione di accesso "GNOME su Xorg": la sessione installata qui richiede Wayland. Mostra solo le sessioni che esistono davvero.
- Schermate superate: `Shell · Calendario`, `Shell · Calendario vuoto`, `Shell · Software`, `Shell · Selezione file`. Non realizzarle.
- L'icona nel dock è quella di Giradischi (`Icona/App/giradischi`) e apre Giradischi, in Figma e nel software. La nota è dell'app Musica, che resta solo nella griglia.
- Alcuni testi grigi sono troppo chiari: usa i colori corretti di [01-stile.md](01-stile.md).

## Ordine di lavoro

Ogni passo deve funzionare prima di iniziare il successivo.

1. Cartelle, compilazione della Shell **senza modifiche**, avvio in finestra di prova. Finché questo non riesce, non cambiare niente.
2. Stile comune: colori, caratteri, texture, componenti di base. Una finestra di prova che li mostra tutti.
3. Barra superiore, dock, sfondo.
4. Centro di controllo, spegnimento, finestrella del volume.
5. Centro audio: prima Uscita e App, poi Cavi, poi il mixer.
6. Centro notifiche e avvisi.
7. Attività, griglia app, ricerca, blocco, cambio finestra, menu.
8. Finestre di sistema, scrivania, affiancamento.
9. App: Giradischi, Risorse, File, Impostazioni, Libreria. Sono indipendenti: l'ordine può cambiare.
10. Tema per le altre app.
11. Schermata di accesso, solo dopo che tutto il resto è stabile (il motivo è in [03-architettura.md](03-architettura.md)).
12. Traduzioni, pacchetto, controllo dei diritti sulle immagini.

## Regole di lavoro

- Non installare mai la Shell modificata sopra quella di sistema. La sessione Ubuntu deve restare sempre avviabile.
- Non chiedere privilegi di amministratore se non per un'azione che li richiede, e in quel caso passa da polkit.
- Se un servizio manca (Bluetooth, batteria, modem) l'interfaccia lo dice o nasconde la voce secondo la tabella del documento. Non deve mai bloccarsi.
- Nessuna funzione finta: un comando che non fa niente va tolto o disattivato, e segnalato.
- Alla fine di ogni parte: esegui il collaudo di [14-collaudo.md](14-collaudo.md), confronta la schermata con quella di Figma, e scrivi che cosa hai provato davvero e che cosa no.
