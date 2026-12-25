# Giradischi

App `org.frentani.Giradischi`. Comanda la riproduzione in corso su tutto il computer: non è un lettore, non ha una libreria e non apre file. Schermata principale `68:83200`, finestra piccola `71:84051`. Testi: [catalogo Giradischi](catalogo/giradischi.md).

L'idea: il disco gira con la copertina sopra, e il braccio mostra a che punto è il brano.

Esiste già un'app Linux chiamata "Turntable": non usare quel nome. Il giradischi che ha ispirato la forma non va nominato né copiato nei marchi.

## Finestra

576×660, metallo, raggio 21, ombra 0 21 55 `#000` 50%. Non ridimensionabile a mano: all'apertura prende l'ingrandimento del carattere dell'utente e si restringe se lo schermo è basso (da 60%), sempre tutta intera come una fotografia. Si trascina da ogni punto vuoto.

| Elemento | Posizione | Funzione |
|---|---|---|
| Menu | 15,8 30×30 | Preferenze, Scorciatoie, Informazioni (`71:86497`) |
| nome della sorgente | centro 188,14 | Inter Medium 13; clic: elenco sorgenti |
| Finestra piccola, Chiudi | 493,8 e 531,8 | |
| piano | 16,50 544×490 `#C6C3BA`, raggio 13 | |
| piatto | nel piano 22,11; 406 | `#B4B3AF`; tappetino 396 `#201F1C` |
| disco | 30,19; 390, perno 14 | copertina rotonda, gira |
| CASUALE | 22,12; manopola 44 | |
| VOLUME | contrappeso 433,16; 52 | |
| base del braccio | 411,54; 92 | |
| RIPETI | 500,106; 28 | |
| braccio | 444,56 60×350 | testina in fondo |
| fascia comandi | 13,428 518×48 `#141413` | |
| precedente, pausa, successivo | 21 / 118 / 270, y 434; 89 / 144 / 89 ×36 | `#3A3A3C`, raggio 5 |
| SORGENTE | 403,434 120×36 | elenco `978,492 233×136` |
| titolo | y 554, centrato | Allerta Stencil 21 |
| artista · album | y 584 | Inter Medium 13; colore `#A8A59C` |
| tempi | 24,620 e 504,620 | Inter 11, cifre a larghezza fissa |
| barra | 80,618 416×18 | traccia 4, pomello 14 |

Scritte degli apparecchi: Michroma 8. Il piano è chiaro, quindi le scritte sono `#1D1D1B`.

## Dati: MPRIS

Ogni app che riproduce si presenta sul bus di sessione come `org.mpris.MediaPlayer2.*`. Osserva `NameOwnerChanged` e `PropertiesChanged`. Escludi `org.mpris.MediaPlayer2.playerctld`, che è un doppione.

| Comando | MPRIS | Se manca |
|---|---|---|
| pausa, riprendi | `PlayPause`; `CanPause`, `CanPlay` | tasto disattivato |
| precedente, successivo | `CanGoPrevious`, `CanGoNext` | tasto visibile e disattivato |
| barra e braccio | `Seek`, `SetPosition`; `CanSeek`, `mpris:length`, `mpris:trackid` | indicazione senza trascinamento |
| volume | `Volume` | vedi sotto |
| casuale | `Shuffle` | manopola nascosta |
| ripeti | `LoopStatus`: None, Playlist, Track | nascosto |
| apri l'app | `CanRaise`, `Raise` | nome non cliccabile |

Regole imparate dalla ricerca:

- `Position` **non** manda segnali: leggila all'inizio, poi stimala con l'orologio e `Rate`. Rileggila a ogni pausa, ripresa, cambio di brano e al segnale `Seeked`.
- Diretta: durata assente, zero o enorme. Mostra "IN DIRETTA", nascondi tempi e barra, braccio fermo a metà disco (`71:85771`).
- Alcune app mandano i dati in più riprese: aspetta 800 ms prima di sostituire titolo e copertina, ma aggiorna subito pausa e ripresa.
- Volume: alcuni browser accettano il comando e non fanno niente. Dopo 300 ms rileggi il valore: se non è cambiato torna indietro e usa il volume dell'app in PipeWire.
- Prima di `SetPosition` controlla `CanSeek`, durata e identificativo del brano, altrimenti l'app cambia posizione a un brano sbagliato.
- Un'app che non risponde entro 2 secondi viene ignorata finché non dà segni di vita.

### Quale sorgente

Con "Segui la sorgente attiva": quella che sta suonando; se sono più d'una, l'ultima partita. Se tutte sono in pausa, l'ultima che ha suonato. Se l'utente sceglie a mano, quella resta finché l'app non si chiude. Una sorgente che parte per pochi secondi (un avviso) non ruba il posto: aspetta 3 secondi.

Elenco (`71:86398`): nome dell'app, titolo sotto, segno su quella attuale. Più di sei scorre.

## Disco

- Copertina ritagliata a cerchio, centro del ritaglio al centro dell'immagine. Le immagini 16:9 dei video si ritagliano, non si schiacciano.
- `mpris:artUrl`: `file://` o `https://`. Scarica con limite di 10 MB e 5 secondi, tieni in cache, accetta solo immagini. Un'immagine `https` contatta il server che la ospita: è inevitabile, ma non inviare altro.
- Senza copertina: etichetta a campi piatti, colore scelto dal nome dell'album tra blu, ocra, siena, verde (`68:84297`).
- Gira solo mentre la musica suona: 33 giri = 200° al secondo, 45 = 270°. Si ferma e riparte in 400 ms. In pausa resta all'angolo raggiunto.
- Usa l'orologio dei fotogrammi (`add_tick_callback`) e una trasformazione su una texture già pronta: non ridisegnare l'immagine. Ferma tutto se la finestra è coperta, ridotta o su un'altra area.
- "Disco rotante" spento o movimento ridotto: fermo.
- Cambio brano: il disco sfuma nel nuovo in 200 ms. Clic sul disco: pausa.

## Braccio

- Rotazione da −27° (inizio, bordo del disco) verso il centro (fine). Segue la posizione del brano in modo continuo. In pausa la testina si alza: 2 px di scala e ombra più lunga. Senza sorgente torna a riposo fuori dal disco.
- Si trascina la testina: mentre si trascina compare il tempo; il rilascio sposta il brano. Fuori dal disco: pausa e ritorno a riposo.
- La barra fa la stessa cosa per chi non trascina il braccio: frecce ±5 secondi, PagSu/PagGiù ±30.

Gli estremi esatti dell'arco vanno misurati provando: la testina deve toccare il solco esterno a 0:00 e il bordo dell'etichetta alla fine. In Figma il braccio non si muove.

## Manopole

- VOLUME: si gira come nella [regola comune](02-componenti.md); riguarda l'app sorgente, non il sistema.
- CASUALE: scatta tra spento e acceso, con spia.
- RIPETI: tre posizioni: no, tutto, brano. Suggerimento con il nome della posizione.

## Finestra piccola

360×113, raggio 13, in basso a destra (`1539,946` in Figma). Piatto 105×97 a 8,8, disco 89, titolo Allerta Stencil 13 a 126,13, artista Inter 11, Ingrandisci `296,8` e Chiudi `326,8` 26×26, tasti a y 66 alti 34, testina rossa 8×8.

Su Wayland un'app non può decidere la propria posizione né restare sempre davanti. Poiché la Shell è nostra, riconosci `org.frentani.Giradischi` nella Shell e mettila lì, sopra le altre; in una Shell normale la posiziona il sistema.

Chiudi ferma l'app Giradischi, non la musica.

## Stati

| Stato | Figma | Note |
|---|---|---|
| in riproduzione, in pausa | `68:83200`, `68:83361` | |
| nessuna sorgente | `68:84156` | tutti i comandi spenti tranne SORGENTE |
| senza copertina | `68:84297` | |
| diretta | `71:85771` | solo pausa |
| comandi limitati | `71:85926` | solo pausa |
| caricamento | `71:86083` | "Caricamento…", tempi –:–– |
| titolo lungo | `71:86238` | due righe al massimo, poi "…"; testo intero nel suggerimento |

Senza titolo mostra il nome del file o dell'app. Senza artista non lasciare il punto "·".

## Preferenze

`71:86653`: Disco rotante; Velocità 33 o 45 giri (cambia solo l'aspetto, non la musica: dillo nella nota); Segui la sorgente attiva. Schema `org.frentani.giradischi`.

## Tastiera

Spazio pausa, ← precedente, → successivo, ↑ ↓ volume ±5%, Ctrl+W chiude, Ctrl+Q esce, Esc chiude i riquadri. I tasti multimediali li gestisce già GNOME: non registrarli di nuovo.

## Icona nel dock

L'icona Musica del dock in Figma apre la vecchia app Musica. Deciso dall'utente: nel dock sta Giradischi; l'app Musica resta nella griglia e tiene la nota.

L'icona di Giradischi è `Icone/app/giradischi.svg` (25/12/2026): disco visto dall'alto su terra di Siena, braccio bianco, testina rossa. La genera `Icone/genera.py`.

## È finito quando

Funziona con Firefox, un browser Chromium, un lettore locale, Spotify se presente, e una radio. Due sorgenti insieme non fanno saltare la finestra. A disco fermo il processore è a zero; a disco in moto resta sotto il 3% di un core su questo computer.
