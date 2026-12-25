# Centro audio e finestrella del volume

È la sezione Audio del centro di controllo. Tre schede: **Cavi** `87:86544`, **Uscita** `41:1780`, **App** `63:83020`. La scheda Ingresso è stata tolta dall'utente: non reintrodurla. L'ingresso si sceglie in Cavi, il suo livello in Impostazioni › Audio.

Le immagini sono in [risorse/](risorse/). Manopola e cursore: [02-componenti.md](02-componenti.md).

## Pannello

`1350,45 557×875`, metallo, raggio 21.

- Indietro `21,19 34×34` `#111110`, "‹". Titolo "Audio" 68,14 Allerta Stencil 34.
- Schede a y 72, 165×34, raggio 8, a x 21 / 196 / 371. Scelta: `#EFEADC` con testo `#1D1D1B`. Altre: `#111110`.
- "Impostazioni audio" `21,820 515×38`.
- Si apre sulla scheda usata l'ultima volta; la prima volta su Uscita.

## Da dove vengono i dati

La Shell ha già `Gvc.MixerControl` (in `ui/status/volume.js`): usa la stessa istanza. Dà uscite, ingressi, flussi delle app, volume, muto, bilanciamento e segnala i cambiamenti. Sotto c'è PipeWire.

| Dato | Con Gvc |
|---|---|
| elenco uscite e ingressi | segnali `output-added`, `output-removed`, `input-added`, `input-removed`, poi `lookup_output_id` |
| uscita attiva | `active-output-update`; si cambia con `change_output` |
| volume e muto | `get_default_sink()`: `volume`, `push_volume()`, `change_is_muted()` |
| app che suonano | `get_sink_inputs()` |
| bilanciamento | `channel_map` del flusso |

Il pannello è aperto o chiuso non importa: lo stato è quello del sistema e segue i cambiamenti esterni.

## Scheda Cavi

Due zone uguali: USCITA `21,138 515×330` e INGRESSO `21,484 515×330`, con etichette Michroma 12.

| Elemento | Posizione nella zona | Aspetto |
|---|---|---|
| scheda dispositivo | x 0 / 182 / 365, y 0, 150×89 | `#111110`, raggio 8; simbolo 42×42 a 54,10; nome Michroma 10 a y 62 |
| presa del dispositivo | 67,81 16×16 | cerchio `#050505`, contorno `#8D8A83` 2 |
| dispositivo collegato | | contorno 2 px: `#D29A3A` uscita, `#9DB7C9` ingresso |
| jack | 202,170 110×90 (bersaglio); fotografia 72×72 con il centro a 257,215 | fotografia `jack.png` |
| stato | y 290, centrato | Inter 13 |
| cavo | dal dispositivo al jack | treccia nera e crema, vedi sotto |
| spina diritta | nel dispositivo, da y 89 a y 149 | corpo nero, anello rosso `#C0352B`, ghiera in nichel: `spina-infilata.svg` |
| spina a gomito | sul centro del jack (257,215) | vista di fronte, il cavo esce in basso: `spina-gomito.svg` |
| spina in mano | dove sta il puntatore | punta in nichel scoperta: `spina-mano.svg` |

### Cavo (scelto dall'utente il 25/12/2026: "C, cavetto da banco di regia")

L'utente lo ha voluto più piccolo: jack, spine, spessori e tratteggi si disegnano all'80% delle misure di questa sezione (tele delle spine 112×112, coda 48, gomito 37). Centro del jack e zone di presa non cambiano.

Il cavo è uguale per uscita e ingresso: la zona si riconosce dal bordo del dispositivo. Tratti disegnati sulla stessa curva, nell'ordine:

| Tratto | Spessore | Colore | Tratteggio | Scostamento |
|---|---|---|---|---|
| ombra | 10 | `#000` 45% | no | 5,9 |
| anima | 11 | `#4A4740` | no | 0 |
| punti scuri | 11 | `#000` 34% | 2,5 / 3,5 | 0 |
| punti chiari | 2,5 | `#EFEADC` 40% | 3 / 3, scarto 3 | 0 |
| riflesso | 1,8 | `#FFF` 20% | no | -1,6, -1,2 |

Le tre spine sono SVG su tela 140×140 con l'origine al centro, in `risorse/`. Proposte A e B scartate: pagina "12 · Proposte cavo" di Figma.

Il jack rappresenta il computer. Un cavo lo unisce al dispositivo in uso.

### Trascinamento

Stati in Figma: Libero, Mano jack, Mano 1/2/3, Collegato 1/2/3 (`87:542` uscita, `87:897` ingresso).

1. Si può partire **dal jack verso un dispositivo** o **dal dispositivo verso il jack**.
2. Premendo compare il cavo, fisso dalla parte di partenza e con la spina in mano dall'altra. Segue il puntatore a ogni fotogramma.
3. Il cavo pende per il suo peso ed esce verso il basso da entrambi i capi: curva di Bézier con i due punti di controllo alla stessa altezza, sotto il capo più basso di 0,2 × distanza (minimo 24, massimo 40 px). Se i capi distano meno di 70 px in orizzontale, il primo controllo si sposta di lato della differenza.
4. I bersagli validi si accendono con un contorno. Testo: "Rilascia su un dispositivo" o "Rilascia sul jack".
5. A meno di 34 px dal centro della presa la spina scatta dentro.
6. Rilascio valido: il cavo resta attaccato, il dispositivo diventa quello in uso, il testo dice "Collegato a Casse". Breve suono di scatto se i suoni degli eventi sono attivi.
7. Rilascio a vuoto: il cavo torna com'era. Esc durante il trascinamento fa lo stesso.
8. Tirando una delle due spine attaccate (la diritta o quella a gomito sul jack) si porta il cavo su un altro dispositivo: in mano c'è sempre la spina diritta, inclinata verso dove la si porta (al massimo 40°). Un clic senza trascinare stacca.

Collegare un dispositivo nuovo quando ce n'è già uno: il cavo vecchio si sposta, non ne nasce un secondo.

### Cavo staccato

PipeWire ha sempre un'uscita predefinita, quindi "nessun cavo" non esiste nel sistema. **Deciso dall'utente**: cavo staccato = uscita messa in muto, con testo "Nessun cavo: audio spento". Riattaccandolo torna il volume di prima. Per l'ingresso vale lo stesso con il microfono. Lo stato si salva in `org.frentani.audio`. Se il volume viene riattivato da fuori, il cavo si riattacca da solo.

### Senza trascinare

- Clic o Invio su un dispositivo: collega. Clic su quello già collegato: niente. Clic sulla sua spina: stacca.
- Tab porta tra i dispositivi, che per il lettore di schermo sono un gruppo a scelta singola: "Casse, collegato, 1 di 3".

### Numero e tipo di dispositivi

- Più di tre: la fila scorre in orizzontale, con frecce ‹ › ai lati. Quello in uso è sempre visibile per primo. Se è fuori vista il cavo esce dal bordo.
- Uno o due: centrati. Nessuno: "Nessun dispositivo di uscita", jack senza cavo.
- Simbolo dal tipo di porta: casse, cuffie, HDMI o DisplayPort, Bluetooth, USB, microfono, linea analogica, webcam.
- Nome breve in maiuscolo; nome completo nel suggerimento. Se due nomi sono uguali aggiungi il modello.
- Dispositivo collegato a caldo: compare con dissolvenza da 150 ms. Se il sistema chiede che cosa è stato inserito, usa la finestra `105:100352` (Cuffie, Cuffie con microfono, Microfono).
- Dispositivo scollegato mentre è in uso: il cavo passa al nuovo predefinito.

## Scheda Uscita

| Elemento | Posizione | Dettagli |
|---|---|---|
| manopola del volume | 133,122; scala 290×311, manopola 240×240 | continua, 0–100% |
| percentuale | sotto la scala, y 320 dal suo bordo | Inter Medium 21 |
| Muto | 455,318 76×126 | tasto fotografato 56×77, spia 42×6, scritta Michroma 9 |
| linea | 21,480 515×1 | `#50504C` |
| MIXER | 21,494 | etichetta |
| quadrante del mixer | 21,498; quadrante a 90,0 255×251 | manopola 240 a tre posizioni |
| equalizzatore | x 384, passo 22 | 6 colonne da 10 segmenti 14×8, passo 14 |
| testo di stato | sotto il mixer | "Suono senza correzioni"… |
| bilanciamento | y 781 | SX, traccia 170,787 340×4, segno centrale, DX |

**Volume.** Con "oltre il 100%" attivo la corsa arriva a 150%: 100% cade a 8 sulla scala e l'arco oltre si colora di rosso.

**Muto.** Spia spenta `#50504C`. Acceso: spia bianca con alone `#FFEDBF` 90% 8 px, manopola ferma al suo valore, percentuale al 45%. Girare la manopola toglie il muto.

**Bilanciamento.** Doppio clic riporta al centro; vicino al centro (±3%) si aggancia. Con uscita mono è disattivato.

### Mixer

Tre posizioni, scelte girando la manopola, cliccando sul nome o con le frecce. La manopola scatta tra le tacche.

| Preset | Rotazione della manopola, senso orario | Spia a y | Segmenti accesi per banda | Testo |
|---|---|---|---|---|
| Neutro | +21° | 69 | 5 5 5 5 5 5 | Suono senza correzioni |
| Rock | −10° | 151 | 9 8 4 4 7 9 | Bassi e alti in evidenza |
| Ambient | −40° | 234 | 6 5 5 6 8 9 | Bassi morbidi, alti ariosi |

Bande: 60, 150, 400, 1.000, 4.000, 12.000 Hz. Segmento acceso `#EFEADC`, spento `#464642`. Le colonne mostrano il preset, non si trascinano.

GNOME non ha un equalizzatore: va creato. Realizzazione proposta (**da provare**):

1. Un filtro PipeWire (`libpipewire-module-filter-chain`) con sei bande: `bq_lowshelf` a 60 Hz, quattro `bq_peaking` con Q 1, `bq_highshelf` a 12 kHz. Va eseguito come servizio utente a parte, così un guasto non ferma l'audio.
2. Il filtro è "intelligente" per WirePlumber 0.5 (`filter.smart = true`): si mette da solo tra le app e l'uscita in uso, anche quando questa cambia.
3. Conversione proposta: 5 segmenti = 0 dB, ogni segmento 1,5 dB. Rock diventa +6, +4,5, −1,5, −1,5, +3, +6. Ambient +1,5, 0, 0, +1,5, +4,5, +6.
4. Riduci il volume generale di quanto è alto il guadagno maggiore (−6 dB), altrimenti l'audio distorce.
5. Cambia i valori con `Props` del nodo mentre suona, con passaggio di 200 ms. Niente interruzioni.
6. Neutro esclude il filtro del tutto.

Se il filtro non parte: manopola disattivata e "Mixer non disponibile". Il volume deve continuare a funzionare.

Il volume e l'elenco dei dispositivi non devono mai mostrare il nodo del filtro come se fosse un dispositivo.

## Scheda App

Quattro schede 230×238 a x 30/297, y 124/372, `#111110`, raggio 13: manopola con scala 160×190 a 35,10, icona dell'app 26 a 55,200, nome Inter Medium 12.

- Una scheda per ogni app che riproduce o ha riprodotto audio, con "Suoni di sistema" sempre in fondo. In ordine alfabetico: non riordinare mentre si usa.
- Più flussi della stessa app: una sola manopola che li comanda tutti.
- Clic sull'icona: muto dell'app. Icona al 45% con simbolo volume muto.
- Oltre quattro: la zona delle schede scorre.
- Nessuna app: "Nessuna app sta suonando" al centro, resta Suoni di sistema.
- Solo per app con flusso attivo; quando si chiude la scheda sparisce dopo 5 secondi, a meno che il puntatore sia sopra.

Righe 515×48 sotto:

| Riga | y | Chiave |
|---|---|---|
| Permetti il volume oltre il 100% | 626 | `org.gnome.desktop.sound allow-volume-above-100-percent` |
| Suono di avviso › | 682 | `org.gnome.desktop.sound theme-name` e il tema `__custom` di GNOME |
| Suoni degli eventi | 738 | `org.gnome.desktop.sound event-sounds` |

## Finestrella del volume

`772,854 377×89`, metallo, raggio 21, sopra il dock, centrata. Componente `65:83130`; schermate `65:83290`, `65:83321`, `65:83352`, `65:83384`.

- Manopola 60×60 a 14,14, ruotata secondo il valore.
- Etichetta Michroma 9 a 89,18: "VOLUME · CASSE" con il nome del dispositivo.
- 21 tacche 5×21, passo 10, da x 89 y 45. Accese `#EFEADC`; l'ultima accesa è rossa, 5×26 a y 40; spente `#50504C`. Una tacca ogni 5%; allo 0% nessuna è accesa.
- Percentuale Inter Medium 21 a destra.

| Caso | Etichetta | Valore |
|---|---|---|
| volume | VOLUME · nome | 0–100% |
| oltre 100% | uguale | fino a 150%; tacche tutte accese, ultime rosse in proporzione |
| muto | MUTO | 0%, manopola ferma |
| microfono spento | MICROFONO SPENTO | OFF |
| microfono acceso | MICROFONO | livello |
| luminosità | LUMINOSITÀ | percentuale, con icona sole al posto della manopola |
| luminosità tastiera | TASTIERA | come sopra |
| nessuna uscita | NESSUNA USCITA | – |

Comportamento:

- Appare subito premendo i tasti, resta 1,5 secondi dopo l'ultima pressione, svanisce in 100 ms. Tenendo premuto si aggiorna senza lampeggiare.
- Non prende il fuoco e non riceve clic.
- Compare sullo schermo con il puntatore; se il dock è nascosto resta alla stessa distanza dal bordo.
- Non compare se il volume cambia dal nostro pannello, che lo mostra già.
- Compare anche sopra le app a schermo intero e nella schermata di blocco.
- `41:2074` (Luminosità) va ridisegnata nello stesso modo.
- Altre finestrelle della Shell (blocco rotazione, touchpad, espulsione): stesso riquadro con icona e testo, senza tacche.

## È finito quando

- Collegare, scollegare e cambiare dispositivo funziona nei due versi del trascinamento, e `wpctl status` conferma.
- Infilare le cuffie mentre il pannello è aperto aggiorna il cavo.
- Rock e Ambient si sentono, non distorcono al 100% e sopravvivono a un cambio di uscita e a un riavvio.
- Fermare il servizio del filtro non toglie l'audio.
- Il volume dalla tastiera, dal pannello e da `wpctl` restano uguali.
