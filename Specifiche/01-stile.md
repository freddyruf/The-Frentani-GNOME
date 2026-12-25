# Stile

Due riferimenti guidano ogni scelta. Da Le Corbusier viene la costruzione: forme semplici, ordine, campi di colore piatti. Da Richard Sapper viene il carattere: nero essenziale, un solo dettaglio rosso, un meccanismo che si capisce guardandolo.

## Regole

1. Un solo accento rosso per finestra o pannello, dove c'è l'azione principale o il punto attivo. Il rosso degli errori e dei pulsanti che distruggono conta come accento.
2. Superfici piatte. Niente sfumature, vetro, sfocature, contorni luminosi. Le eccezioni sono solo quelle elencate in [Materiali](#materiali).
3. Misure dalla serie **8, 13, 21, 34, 55, 89**. Le righe usano anche 4 come distacco.
4. Raggi: 5 (piccoli segni, righe di elenco), 8 (pulsanti, righe), 13 (schede, finestre, menu), 21 (pannelli grandi).
5. Niente loghi di terzi. Per le app di terzi installate si usa l'icona che forniscono loro.
6. Il colore non è mai l'unico segnale: accompagnalo con testo, forma o posizione.

## Colori: base

| Nome | Codice | Valore |
|---|---|---|
| nero avorio | `nero` | `#1D1D1B` |
| bianco caldo | `bianco` | `#EFEADC` |
| vermiglione | `rosso` | `#C0352B` |
| oltremare | `blu` | `#24427A` |
| ceruleo | `ceruleo` | `#9DB7C9` |
| ocra | `ocra` | `#D29A3A` |
| verde | `verde` | `#4F7A5A` |
| terra di Siena | `siena` | `#A4553A` |
| grigio | `grigio` | `#8D8A83` |

## Colori: finestre

Usa sempre il nome del ruolo, mai il valore scritto a mano. La colonna "scuro" è **definita qui e approvata dall'utente**; in Figma è la pagina "10 · Stile scuro", con le variabili della raccolta "Finestre scure".

Nella pagina scura restano chiari, di proposito, i contenuti: pagine dei documenti, anteprime di stampa, immagini. Sui campi ocra e ceruleo il testo è `#1D1D1B`.

| Ruolo | Chiaro | Scuro | Uso |
|---|---|---|---|
| `finestra` | `#F7F4EA` | `#24231F` | fondo del contenuto |
| `laterale` | `#E3DDCB` | `#1A1917` | barra laterale, barra del titolo |
| `riga` | `#FFFFFF` | `#302E29` | schede, righe, campi di testo |
| `riga-alterna` | `#EDE8D8` | `#2A2824` | righe pari degli elenchi |
| `pulsante` | `#E3DDCB` | `#3D3A34` | pulsante normale |
| `testo` | `#1D1D1B` | `#EFEADC` | testo principale |
| `testo-secondario` | `#5F5C56` | `#B5B0A3` | sottotitoli, valori, date |
| `segno` | `#8D8A83` | `#7A766B` | linee, segni, elementi spenti. **Mai testo.** |
| `primario` | `#1D1D1B` | `#EFEADC` | fondo del pulsante principale |
| `su-primario` | `#F7F4EA` | `#1D1D1B` | testo sopra `primario` |
| `selezione` | `#1D1D1B` | `#EFEADC` | riga scelta nella barra laterale (testo `su-primario`) |
| `distruttivo` | `#C0352B` | `#C0352B` | fondo dei pulsanti che eliminano (testo bianco) |
| `errore-testo` | `#C0352B` | `#E8776B` | messaggi di errore. Nello scuro non metterlo su `pulsante`. |
| `velo` | `#1D1D1B` 45% | `#000000` 60% | dietro ai dialoghi |

### Correzioni al disegno

In Figma il testo secondario è `#6F6C66`. Su `#E3DDCB` il contrasto è 3,86 e su `#EDE8D8` 4,27: troppo poco per testi piccoli (serve 4,5). Il ruolo qui sopra usa `#5F5C56`, che dà da 4,91 a 6,66 su tutti i fondi chiari. Anche `#8D8A83` su fondo chiaro (3,13) va sostituito quando è testo.

### Contrasti già calcolati

| Testo su fondo | Rapporto | Esito |
|---|---|---|
| `#1D1D1B` su `#F7F4EA` | 15,34 | ok |
| `#5F5C56` su `#F7F4EA` / `#E3DDCB` / `#EDE8D8` / bianco | 6,05 / 4,91 / 5,44 / 6,66 | ok |
| `#EFEADC` su `#C0352B` | 4,62 | ok |
| `#C0352B` su `#F7F4EA` | 5,04 | ok |
| `#EFEADC` su `#24231F` / `#302E29` / `#3D3A34` | 13,09 / 11,28 / 9,43 | ok |
| `#B5B0A3` su `#24231F` / `#302E29` / `#3D3A34` | 7,27 / 6,27 / 5,24 | ok |
| `#E8776B` su `#24231F` / `#302E29` / `#3D3A34` | 5,45 / 4,70 / 3,93 | non sul pulsante |
| `#8D8A83` su `#1D1D1B` | 4,90 | ok |
| `#8D8A83` su `#2C2C29` | 4,07 | no: usa `#A8A59C` |
| `#C0352B` su `#1D1D1B` | 3,04 | solo segni, mai testo |
| `#EFEADC` su `#4F7A5A` / `#A4553A` | 4,10 / 4,44 | solo testo grande o icone |
| `#1D1D1B` su `#D29A3A` | 6,77 | ok |

Nello scuro, per grafici e segni, l'oltremare `#24427A` sparisce: usa `#8FAAD9`. Verde `#7FB08C`, terra di Siena `#D98A6C`, ocra e ceruleo invariati.

## Colori: Shell

Non cambiano con lo stile scuro.

| Ruolo | Valore | Uso |
|---|---|---|
| `icona-barra` | `#ECEBE7` | orologio e icone della barra |
| `pannello` | `#1D1D1B` | menu, centro notifiche, avvisi |
| `pannello-grigio` | sfumatura `#38393C` → `#2D2E31` → `#27282A` | centro di controllo, Centro audio, sottomenu, finestrella del volume, cattura |
| `pannello-metallo` | texture metallo nero opaco | Giradischi, cambio finestra, conferme, cartelle, ricerca |
| `scheda` | `#000000` 55% | schede sul metallo |
| `scheda-riga` | `#000000` 45% | righe dei sottomenu sul metallo |
| `scheda-piena` | `#111110` | schede del Centro audio |
| `tasto` | `#2C2C29` | pulsanti e schede sopra `pannello` |
| `testo` | `#EFEADC` | testo |
| `testo-secondario` | `#C9C4B8` | sottotitoli sul metallo |
| `testo-debole` | `#A8A59C` | date e valori su `#2C2C29` (in Figma talvolta `#8D8A83`) |
| `spento` | `#50504C` | spie e tacche spente |
| `scelto` | `#EFEADC` con testo `#1D1D1B` | voce scelta |
| `linea` | `#EFEADC` 15% | separatori |
| `contorno` | `#FFFFFF` 10%, 1 px | contorno delle schede sul metallo |

## Caratteri

| Carattere | Dove | Pesi |
|---|---|---|
| Ubuntu Sans | barra superiore, barra strumenti e barra laterale di File | Bold |
| Allerta Stencil | titoli di pannelli e finestre, numeri grandi | Regular |
| Inter | tutto il resto | Regular, Medium, Semi Bold, Bold |
| IBM Plex Mono | orari, valori, scorciatoie, tabelle di numeri | Regular, Medium |
| Michroma | etichette stampate degli apparecchi (Centro audio, Giradischi, finestrella del volume) | Regular |

Sul computer dell'utente al 23/12/2026 è installato **solo Ubuntu Sans**. Gli altri vanno distribuiti con il progetto in `/usr/share/fonts/truetype/frentani/` (o `~/.local/share/fonts/` durante lo sviluppo). Inter e IBM Plex si trovano nei pacchetti `fonts-inter` e `fonts-ibm-plex`; Allerta Stencil e Michroma vanno presi da Google Fonts. Sono indicati come OFL: verifica la licenza nel file scaricato e includila.

Se un carattere manca il ripiego è `Ubuntu Sans`, poi `sans-serif`; per IBM Plex Mono è `Ubuntu Sans Mono`, poi `monospace`.

| Stile | Carattere | Misura |
|---|---|---|
| titolo pannello | Allerta Stencil | 34 |
| titolo sottomenu, pagina | Allerta Stencil | 24 |
| titolo finestra, barra laterale | Allerta Stencil | 21 |
| orologio di blocco | Allerta Stencil | 144 |
| etichetta forte | Inter Bold o Semi Bold | 14 |
| etichetta | Inter Medium | 13–14 |
| testo | Inter Regular | 13 |
| nota | Inter Regular | 12 |
| intestazione di gruppo | Inter Bold | 13 |
| valore numerico | IBM Plex Mono | 11–13 |
| etichetta apparecchio | Michroma | 7–12 |

Le misure sono in pixel a scala 100%, con Inter 11. Nel codice seguono carattere e dimensione del testo scelti dall'utente: in St e nelle nostre app converti in `pt` (1 px = 0,75 pt a 96 dpi), nel tema delle altre app e nella scrivania in `rem` (1 rem = 11 pt). Vedi [Adattarsi all'utente](#adattarsi-allutente).

Le etichette Michroma da 7 e 8 px sono troppo piccole per essere l'unico testo utile: ogni valore che indicano deve comparire anche nel nome accessibile e nel suggerimento al passaggio del mouse.

## Materiali

File originali nelle cartelle del progetto. Per l'uso esporta copie ridimensionate: gli originali sono fino a 2688 px.

| Materiale | File | Uso | Come |
|---|---|---|---|
| texture arancione | `Texture/Texture scrivania arancione.jpg` | sfondo predefinito | riempi lo schermo mantenendo le proporzioni |
| legno scuro bordo | `Texture/Texture legno scuro bordo scrivania 1.png` | barra superiore; barra strumenti di File | riempi, vena orizzontale |
| legno scuro | `Texture/Texture legno scuro scrivania 2.png` | libreria, dettagli | riempi |
| metallo nero opaco | `Texture/Texture metallo nero opaco.png` | Giradischi, cambio finestra, conferme, cartelle, ricerca | riempi |
| metallo spazzolato | `Texture/Texture metallo nero spazzolato.png` | **non usare**: l'utente l'ha scartato perché a strisce | |

La sfumatura è ammessa solo in: giunzione della barra, luce calda delle schede accese, alone delle spie accese, metallo del disco nel Giradischi.

### Immagini ritagliate pronte

In [risorse/](risorse/) ci sono i ritagli con fondo trasparente usati in Figma, già centrati:

| File | Misura | Uso |
|---|---|---|
| `levetta-su.png` | 516×634 | acceso |
| `levetta-centrale.png` | 516×634 | posizione di passaggio, o "Bilanciato" |
| `levetta-giu.png` | 516×634 | spento |
| `accensione.png` | 413×556 | pulsante di spegnimento nel centro di controllo |
| `accensione-originale.png` | 422×811 | stesso pulsante con più contorno; solo se serve un altro ritaglio |
| `rotella.png` | 429×429 | disco della manopola (357 al centro della tela), l'unico che gira: l'indice punta a sinistra quando la rotazione è 0 |
| `rotella-anello.png` | 429×429 | cornice della manopola (419), ferma, disegnata sotto il disco |
| `scala-volume.png` | 517×555 | cornice con tacche da 0 a 10 e scritta VOLUME |
| `scala-mixer.png` | 455×448 | cornice con le tre tacche del mixer |
| `jack.png` | 312×262 | presa audio |
| `spina-infilata.svg`, `spina-gomito.svg`, `spina-mano.svg` | 140×140 | spine del cavo audio, origine al centro |
| `tasto-muto.png` | 211×290 | tasto del muto |

Prepara ogni immagine a 1×, 2× e 3× della misura mostrata. Non ingrandire oltre l'originale.

## Icone

- App: [Icone/app/](../Icone/app/), 43 disegni. Tela 128, riquadro 112 con margine 8, raggio 13.
- Cartelle e file: [Icone/luoghi-file/](../Icone/luoghi-file/), 25 disegni con la stessa sagoma e un segno diverso.
- Simboli: [Icone/simboli/](../Icone/simboli/), 64 disegni su griglia 16, un colore, tratto 1,5–2.
- Il tema sostituisce solo le icone delle app di sistema (tabella in `strumenti/icone.py`): le app installate tengono la loro.
- Si rigenerano con `Icone/genera.py`. Aggiungi lì le nuove icone, non disegnarle a parte.

Per installarle come tema GNOME:

1. crea il tema `Frentani` in `/usr/share/icons/Frentani/` con `index.theme` che eredita da `Yaru` e `hicolor`;
2. rinomina i file con i nomi dello standard freedesktop (`file.svg` → `org.gnome.Nautilus.svg`, `wifi.svg` → `network-wireless-signal-excellent-symbolic.svg`…) e tieni la tabella dei nomi in un file, così il passaggio è ripetibile;
3. converti i tratti dei simboli in forme piene: GTK ricolora bene solo quelle;
4. controlla con `gtk4-icon-browser` a 16, 24, 48 e 128 px.

I simboli mancanti (per esempio i livelli intermedi del segnale Wi‑Fi) ereditano da Yaru finché non sono disegnati. Segnalali, non inventarli di nascosto.

## Adattarsi all'utente

Le misure del disegno valgono a 1920×1080, scala 100%, Inter 11, testo al 100%: con queste scelte il desktop deve restare identico a Figma. Con altre si ingrandisce o si restringe. Nel codice non compaiono mai misure di un computer preciso, nomi di schermi, dispositivi o cartelle personali.

**Che cosa si segue** (tutto da Impostazioni di Ubuntu, a sessione aperta, senza riavvio):

| Scelta dell'utente | Chiave | Effetto |
|---|---|---|
| carattere dell'interfaccia | `font-name` | la famiglia prende il posto di Inter e Ubuntu Sans; i punti ingrandiscono tutto (13 su 11 = 118%) |
| carattere a larghezza fissa | `monospace-font-name` | prende il posto di IBM Plex Mono |
| dimensione del testo | `text-scaling-factor` | ingrandisce tutto insieme ai punti |
| scala dello schermo | `scaling-factor`, Mutter | si lavora in unità logiche, mai in pixel fisici |
| grandezza delle icone del dock | `dash-max-icon-size` | resta quella scelta, qualunque sia il testo |
| grandezza delle icone della scrivania | `icon-size` di DING | celle da 116 più lo spazio per le etichette ingrandite |
| lingua | `LANG` | italiano a chi usa l'italiano, inglese a tutti gli altri |

Allerta Stencil e Michroma sono parte del disegno: crescono ma non cambiano famiglia.

**Shell.** Si ingrandisce tutta insieme, scritte e misure: `ingrandimento = punti ÷ 11 × dimensione del testo`. Lo schermo mette un limite, `(larghezza − 26) ÷ 920` e `(altezza − 26) ÷ 490`, perché il centro notifiche e i pannelli devono entrare interi; non si scende sotto 0,75. A 1280×720 il testo al 150% diventa quindi 136%.

- Il codice scrive solo misure del disegno e le passa a `q()` (attori) o `qi()` (icone, stili in linea), in `shell/js/ui/frentani/scala.js`. Un numero scritto a mano è un errore.
- `misura()` ricorda le misure sull'attore, che le riprende quando cambia una scelta.
- Il foglio di stile resta uno: se le scelte non sono quelle del disegno se ne scrive una copia adattata in `$XDG_RUNTIME_DIR/frentani-stile.css`.
- Il pannello aperto si chiude quando cambia una scelta: alla riapertura ha le misure nuove.

**App.** Le finestre GTK crescono già con il testo. Dei fogli cambiano solo punti e famiglie (`apps/comune/carattere.py`); margini e raggi restano quelli del disegno. Ciò che si disegna con Cairo chiede `carattere()` e `quanto()`. Il Giradischi è un oggetto: si ingrandisce intero, vedi [11](11-giradischi.md).

**Schermi.**

- pannelli e menu restano ancorati al bordo da cui escono, con margine 13;
- se un pannello è più alto dello spazio disponibile, scorre il contenuto e restano fermi titolo e pulsanti finali;
- griglia delle app: 10×4 se le celle ci stanno, altrimenti meno colonne o righe e più pagine;
- finestre delle app: si aprono più piccole dello schermo; quando sono strette la barra laterale diventa una pagina a parte con "Indietro";
- dock: se le icone non entrano si riducono, poi scorrono;
- schermi verticali e più schermi: barra e pannelli sullo schermo principale, sfondo su tutti. Legno e texture sono fino a 3840 px di larghezza;
- testo ingrandito: le righe crescono in altezza, i testi vanno a capo, niente viene tagliato. Finiscono con i puntini solo i nomi lunghi nella griglia e gli avvisi chiusi, come nel disegno.

**Alla prima accensione** i caratteri che la persona ha scelto da sé restano i suoi. Si sostituiscono solo quelli predefiniti di Ubuntu.
