# Componenti, stati e comportamento comune

I nomi dei colori sono quelli di [01-stile.md](01-stile.md). I componenti valgono in due tecnologie: **St/Clutter** (dentro la Shell) e **GTK 4** (app). L'aspetto deve coincidere.

## Stati comuni

In Figma è disegnato quasi solo lo stato di riposo. Gli altri seguono questa tabella.

| Stato | Su fondo chiaro | Su fondo scuro o metallo |
|---|---|---|
| riposo | come da disegno | come da disegno |
| puntatore sopra | aggiungi `#1D1D1B` 6% sopra il fondo | aggiungi `#EFEADC` 8% |
| premuto | `#1D1D1B` 12% | `#EFEADC` 14% |
| fuoco da tastiera | contorno 2 px `#24427A` (scuro: `#8FAAD9`), distacco 2 px | contorno 2 px `#EFEADC`, distacco 2 px |
| scelto | fondo `#1D1D1B`, testo `#F7F4EA` | fondo `#EFEADC`, testo `#1D1D1B` |
| disattivato | opacità 45%, nessuna reazione, motivo nel suggerimento | uguale |
| in attesa | rotellina 16 px al posto dell'icona, comando bloccato | uguale |
| errore | testo `errore-testo` sotto il campo, contorno 2 px `rosso` | uguale |

Il contorno del fuoco compare solo quando si naviga da tastiera.

## Levetta

È l'interruttore del sistema. Tre immagini: giù, centro, su. **Su = acceso.**

| Uso | Misura | Figma |
|---|---|---|
| scheda del centro di controllo | 22×28 | `30:305` |
| Impostazioni e Non disturbare | circa 30×37 in riga da 42; 36×44 nel componente | `41:1615` |

Passaggio: giù → centro per 90 ms → su, senza dissolvenza. Stesso percorso al contrario. Con animazioni disattivate salta la posizione centrale.

Comportamento:

- clic, Invio o Spazio sulla levetta **o in qualsiasi punto della riga o scheda** la cambia;
- si può trascinare in verticale: scatta oltre metà corsa;
- cambia subito e chiede l'operazione al sistema. Se il sistema risponde con un errore la levetta torna indietro e compare un avviso con il motivo;
- se l'operazione dura più di 300 ms il testo di stato dice "Attivazione…" o "Disattivazione…";
- il testo accanto dice sempre lo stato. La posizione della levetta non basta;
- ruolo accessibile: interruttore, con nome uguale all'etichetta e stato acceso o spento.

La posizione al centro è quella di passaggio, mentre il sistema risponde.

## Interruttore piccolo

44×24 (`53:16775`), per le app e gli elenchi fitti dove la levetta è troppo grande. Stesso comportamento.

## Casella e scelta singola

- Casella `53:16776` 18×18, raggio 5. Spazio la cambia.
- Scelta singola `44:4581` 21×21. Le frecce spostano la scelta dentro il gruppo, Tab esce dal gruppo.
- L'etichetta fa parte dell'area cliccabile.

## Pulsante

| Tipo | Altezza | Fondo | Testo |
|---|---|---|---|
| normale in finestra | 36 | `pulsante` | Inter Medium 13 `testo` |
| principale | 36 | `primario` | `su-primario` |
| distruttivo | 36 | `distruttivo` | bianco |
| Shell | 40–44 | `#000` 45% o `#111110` | Inter Medium 13 `#EFEADC` |
| piccolo quadrato | 28, 29 o 34 | `pulsante` / `tasto` | solo icona 16 |

Raggio 8. Se il testo non entra, il pulsante si allarga; se non può, il testo va a capo. Non troncare mai un'azione. Un pulsante con sola icona ha sempre suggerimento e nome accessibile. L'area cliccabile è almeno 34×34 anche se il disegno è più piccolo.

## Riga di impostazione

Fondo `riga`, raggio 8, distacco 4 tra righe. Altezza 42; 46 con cursore; 52 con sottotitolo.

- Etichetta Inter Medium 14 a x 13. Sottotitolo Inter 12.
- Valore a destra, Inter 13, seguito da due spazi e `›` se apre qualcosa.
- Levetta a destra, centrata.
- Etichetta e valore non si sovrappongono mai: prima si accorcia il valore con "…" (testo intero nel suggerimento), poi la riga cresce.

## Campo di testo

Fondo `riga`, raggio 8, altezza 36 (48 per la password di sblocco), testo a 13 dal bordo. Il testo suggerito usa `testo-secondario`. Gli errori compaiono dopo che si lascia il campo o si preme il pulsante, non mentre si scrive. Le password hanno il pulsante per mostrarle.

## Cursore

Traccia 5 px, pomello 21, parte percorsa piena. Area cliccabile alta 34.

- Trascinamento, clic sulla traccia, rotella (±5%), frecce (±5%), PagSu/PagGiù (±10%), Inizio, Fine.
- Il valore scritto a destra si aggiorna mentre si trascina.
- Manda i valori al sistema al massimo ogni 50 ms, più quello finale.

## Manopola

Due immagini sovrapposte: `rotella-anello.png` ferma e sopra `rotella.png`, che ruota. Scala in senso orario da 0 (in basso a sinistra) a 10 (in basso a destra), arco 270°.

Rotazione rispetto all'immagine originale, in senso orario: **−45° + 270° × valore**, con valore da 0 a 1. In Figma il segno è opposto (0% = 45, 60% = −117).

- Trascinamento circolare intorno al centro; in alternativa, verticale: 200 px = tutta la corsa.
- Rotella, frecce, PagSu/PagGiù, Inizio, Fine come il cursore.
- Clic su una tacca: va a quel valore.
- Non saltare da 100 a 0 superando il fondo corsa: blocca.
- Ruolo accessibile: cursore, con valore in percentuale.

## Menu

Figma `48:4674`, voce `48:4666`, azione rapida `48:4671`.

- Largo 270, fondo `#1D1D1B`, raggio 13, ombra 0 13 34 `#000` 34%, margine interno 8.
- Voce 254×34, raggio 8: icona 16 a 8,9; testo Inter 13 a x 34; scorciatoia IBM Plex Mono 10 a destra. Sopra la voce: `#EFEADC` con testo `#1D1D1B`.
- Separatore: 1 px `linea`, 8 sopra e sotto.
- `›` apre un sottomenu a lato, con ritardo di 200 ms. Se non c'è spazio a destra si apre a sinistra.
- Il menu resta sempre dentro lo schermo: se non entra sotto il puntatore si apre sopra.
- Tastiera: frecce, Invio, Esc chiude un livello, → entra nel sottomenu, ← ne esce, le iniziali saltano alla voce.
- Voci non disponibili: visibili e disattivate quando l'azione può tornare utile, assenti quando non ha senso per l'elemento.

## Finestra delle app

Raggio 13 (Impostazioni e pannelli: 21). Ombra 0 13 34 `#000` 30–34%. Barra del titolo alta 44, fondo `laterale`: icona 24, titolo Inter Semi Bold 13 a 45,14; pulsanti senza fondo nell'ordine **riduci** (cerchio ocra 15), **ingrandisci** (triangolo ceruleo 16×14), **chiudi** (quadrato rosso 13), area 24, gli stessi del Browser. File ha una barra propria di 55.

- Doppio clic sulla barra e trascinamento seguono le impostazioni di GNOME.
- Rispetta `org.gnome.desktop.wm.preferences button-layout` se l'utente sposta i pulsanti.
- Ingrandita o affiancata: raggio 0 sui lati che toccano il bordo, nessuna ombra.
- Finestra non attiva: titolo e icone al 60%.
- Dimensione e stato si ricordano alla riapertura.

## Dialogo

Largo 360, 420, 460, 480 o 640. Raggio 13 nelle app, 21 nella Shell. Titolo Allerta Stencil 21–24, testo Inter 13, pulsanti in basso: Annulla a sinistra, azione a destra.

- Il fuoco iniziale va sul primo campo. Se l'azione distrugge dati va su Annulla.
- Esc annulla. Invio conferma, tranne nelle azioni che distruggono.
- Il testo dice che cosa succede, con quantità e nome ("Eliminare 3 elementi per sempre?"). I pulsanti hanno un verbo, mai "Sì" e "OK".
- Tutto il resto della finestra è sotto il velo e non risponde.
- Alla chiusura il fuoco torna all'elemento di partenza.

Le finestre `Scelta · …` sono larghe 360, con righe 334×36 ogni 42 px da y 55 e "Annulla" chiaro in fondo. Un clic sulla riga applica e chiude. La scelta attuale è segnata con ✓.

## Stati di una pagina

Ogni elenco o pagina che legge dati ne ha quattro. Se uno non è disegnato costruiscilo così:

| Stato | Contenuto |
|---|---|
| caricamento | niente per i primi 300 ms, poi rotellina e testo breve. Mai numeri finti. |
| vuoto | icona 55 a contorno, frase di che cosa manca, seconda frase su quando comparirà, azione se esiste |
| errore | che cosa non è riuscito, motivo comprensibile, "Riprova". I dettagli tecnici si aprono a parte. |
| pronto | il disegno |

## Movimento

| Movimento | Durata | Curva |
|---|---|---|
| levetta | 90 ms al centro, contati dal fotogramma che lo mostra | scatto |
| comparsa di menu | 150 ms | rallenta alla fine |
| apertura dei pannelli della Shell | 200 ms, opacità e 8 px di discesa | rallenta alla fine |
| chiusura | 100–150 ms | accelera |
| Attività | 250 ms | come GNOME |
| finestrella del volume, scomparsa | 100 ms | lineare |
| passaggio di pagina nella griglia | 300 ms | rallenta alla fine |
| disco del Giradischi | 1,8 s a giro a 33 giri, 1,33 s a 45 | lineare |

- La Shell riproduce questi tempi al 70% (`GNOME_SHELL_SLOWDOWN_FACTOR=0.7` in `sessione/frentani-shell`): 200 ms diventano 140. Vale solo nella sessione Frentani; la levetta resta a 90 ms.
- Un comando risponde alla pressione: nessuna attesa prima di aprire una pagina o un menu.
- Niente rimbalzi, niente movimenti continui decorativi. Il disco gira perché la musica suona.
- Se `org.gnome.desktop.interface enable-animations` è falso, o `org.gnome.desktop.a11y.interface reduced-motion` chiede meno movimento: cambi istantanei, disco fermo, nessuna discesa dei pannelli.
- Un'animazione può sempre essere interrotta: riparte dalla posizione attuale.

## Tastiera

- Tab e Maiusc+Tab seguono l'ordine di lettura: prima barra laterale, poi contenuto, dall'alto in basso.
- Nei gruppi (schede, scelte, elenchi, griglie) Tab entra ed esce, le frecce si muovono dentro.
- Esc chiude l'ultimo livello aperto, uno alla volta.
- Ogni cosa che si fa trascinando ha un'alternativa da tastiera o da menu. Le alternative sono scritte nei singoli documenti.
- In tutte le app nostre: Ctrl+W chiude la finestra, Ctrl+Q esce, Ctrl+F cerca, F1 aiuto, F10 menu, Ctrl+, preferenze, Ctrl+? scorciatoie, Alt+← indietro.

## Accessibilità

- Nome, ruolo, stato e valore per ogni comando: `Gtk.Accessible` in GTK, `accessible_name` e `accessible_role` in St.
- Le fotografie (levette, manopole, prese) sono decorative: il nome lo dà il comando.
- I cambi di stato importanti (batteria, dispositivo collegato, errore) si annunciano al lettore di schermo.
- Con contrasto elevato (`org.gnome.desktop.a11y.interface high-contrast`): texture sostituite da `#000000`, testo bianco, contorni 2 px bianchi su ogni comando.
- `show-status-shapes` attivo: aggiungi I e O alle levette e agli interruttori.
- Prova con Orca, con il testo al 200% e senza mouse.

## Testi e lingua

- Lingua di partenza: italiano. Ogni testo passa da gettext (`_()`, `ngettext` per i plurali), dominio `frentani`. Chi non usa l'italiano legge l'inglese. I nomi degli stili non passano mai da `_()`: tradotti, non troverebbero più il loro foglio. Nella Shell mantieni i testi originali in inglese dove esistono già, così arrivano le traduzioni di GNOME, e aggiungi i nuovi al nostro dominio.
- Non comporre frasi unendo pezzi. Usa segnaposto con nome: `_('Collegato a {dispositivo}')`.
- Date, ore, numeri e unità dal formato della lingua del sistema (`GLib.DateTime`, `Intl`, `locale`). L'orario segue `clock-format`.
- Prevedi testi più lunghi del 40% e lingue da destra a sinistra: usa inizio e fine, non sinistra e destra. Le scale delle manopole e i comandi di riproduzione non si specchiano.
- Frasi brevi e concrete, solo la prima lettera maiuscola. "Impossibile sincronizzare: server non raggiungibile", non "Errore 0x80".
- Riporta i testi del [catalogo](catalogo/00-indice.md) così come sono, tranne gli errori elencati in [00-LEGGIMI-PRIMA.md](00-LEGGIMI-PRIMA.md).
