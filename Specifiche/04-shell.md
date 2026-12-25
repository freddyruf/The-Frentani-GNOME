# Shell: barra, dock, Attività, blocco

Coordinate riferite allo schermo 1920×1080, con Inter 11 e testo al 100%: con altre scelte tutto si ingrandisce o si restringe insieme, vedi [Adattarsi all'utente](01-stile.md#adattarsi-allutente). Colori e componenti: [01-stile.md](01-stile.md), [02-componenti.md](02-componenti.md). Testi e uscite di ogni schermata: [catalogo Shell](catalogo/shell.md).

## Barra superiore

`0,0 1920×32`, sfondo legno scuro bordo. Schermata base: `30:406`.

| Elemento | Posizione | Aspetto | Azione |
|---|---|---|---|
| segno inclinato | 16,7 18×18 | quadrato pieno `#ECEBE7`, ruotato di 5,6° | clic: apre o chiude Attività |
| orologio | centrato, testo a y 8 | "23 dic  12:40", Ubuntu Sans Bold 14, `#ECEBE7` | clic su un'area 140×32: centro notifiche |
| app in background | 1774,7 | due forme 16×16, un quadrato con raggio 5 e un cerchio, opacità 85% | clic: centro di controllo |
| rete | 1828,7 | simbolo 16×16 | come sopra |
| volume | 1858,7 | simbolo 16×16 | come sopra |
| spegnimento | 1888,7 | simbolo 16×16 | come sopra |

Le ultime quattro formano un solo comando che apre il centro di controllo. A sinistra di queste, ogni 32 px e larghi 30×26, stanno gli indicatori delle app (`54:54565`), la lingua della tastiera (`54:56709`) e il menu accessibilità (`115:102984`).

Comportamento:

- Il formato dell'orologio segue `clock-show-date`, `clock-show-weekday`, `clock-show-seconds` e `clock-format`.
- Le icone di stato rispecchiano il sistema: livelli del segnale, volume a quattro livelli, muto, microfono in uso, VPN, batteria con percentuale se `show-battery-percentage`, posizione in uso, registrazione o condivisione dello schermo. L'ordine è quello di GNOME; quelle disegnate restano nelle posizioni indicate e le altre si aggiungono a sinistra.
- Rotella sull'icona del volume: ±5%. Clic centrale: muto.
- Se ci sono avvisi non letti compare un punto rosso 5×5 a destra dell'orologio. Con Non disturbare attivo, al suo posto c'è il simbolo di Non disturbare.
- Nella schermata di blocco restano solo orologio, stato e accessibilità.
- Attività si apre anche con Super, con l'angolo attivo se `enable-hot-corners`, e con tre dita verso l'alto.

### Giunzione

Sotto la barra c'è uno stacco che fa sembrare la scrivania infilata sotto il legno:

| Strato | y | Altezza | Riempimento |
|---|---|---|---|
| smusso | 27 | 3 | `#0F0503` da 0% a 70%, dall'alto in basso |
| fessura | 30 | 4 | `#170603` pieno |
| filo di luce | 34 | 1,5 | `#FFD1B2` 95% → `#FFAD7A` 70% → `#FF8C4D` 35% |
| ombra | 35,5 | 6 | `#0F0503` da 18% a 0% |

La giunzione non riceve clic. L'area libera per le finestre inizia a y 34.

**È un effetto della scrivania, non delle finestre** (deciso dall'utente il 25/12/2026):

- smusso e fessura (fino a y 34) sono il sotto della barra e stanno davanti a tutto: coprono anche i 2 px fra la barra e una finestra ingrandita;
- filo di luce e ombra (da y 34) cadono sulla scrivania: stanno sullo sfondo, dietro a finestre, Libreria e Applicazioni, dove non si vedono mai.

Le testate di legno delle finestre (File) non imitano la giunzione: niente fessura né filo arancione.

## Dock

Componente `13:9` (nelle schermate occupa `557,964 806×104`). Tre blocchi piatti, senza texture:

- campo delle app: `#EFEADC`, raggio 13, alto quanto l'icona più 34 (82 con le icone da 48), margine interno 21 ai due capi;
- riquadro della Libreria, fra il campo e Mostra applicazioni: `#EFEADC` come il campo, quadrato, raggio 13, a 21 dall'uno e dall'altro. Dentro, le custodie senza il fondo bordato dell'icona (`org.frentani.Libreria-riquadro`): niente contorno nero (deciso dall'utente il 25/12/2026). La Libreria non entra mai nel campo, né aperta né tra i preferiti, e non ha trattino; il clic fa quello che fa sulle altre app, il menu non offre "Aggiungi ai preferiti" e l'icona non si trascina;
- blocco nero di Mostra applicazioni: `#1D1D1B`, quadrato, alto uguale, raggio 13, per ultimo;
- ombra dei tre blocchi: nero 30%, 0 8 21;
- icone 48×48 (scelta dell'utente; 34, 56, 64 e 89 dalle Impostazioni) al centro del campo: 17 sopra e 17 sotto, a ogni grandezza e su ogni lato dello schermo (deciso dall'utente il 25/12/2026); passo 61;
- app aperta: trattino 21×5, raggio 2,5, in mezzo ai 17 px sotto l'icona, `#1D1D1B`; `#C0352B` se è in primo piano.

Con otto app e le icone da 48 i tre blocchi sono larghi in tutto 723 (è il gruppo intero a stare al centro dello schermo) e stanno 13 px sopra il bordo dello schermo. La vecchia striscia di carta strappata è scartata.

- Ordine predefinito: File, Browser, Posta, Terminale, Editor di testo, Giradischi, Software, Impostazioni, Mostra applicazioni.
- Il campo delle app si allarga con il numero di icone; l'insieme resta centrato, con 13 px sotto.

| Azione | Risultato |
|---|---|
| clic | app chiusa: avvia. Aperta: porta davanti. Già davanti con una finestra: riduce. Con più finestre: le mostra |
| clic centrale, o Ctrl+clic | nuova finestra |
| rotella | passa tra le finestre dell'app |
| tasto destro | menu (`42:1995`) |
| trascinamento | riordina; portata fuori dal dock si toglie dai preferiti; un'app portata dalla griglia si aggiunge |
| file trascinato sopra | lo apre con quell'app, se la supporta |
| Super+1…9 | app in quella posizione |
| puntatore sopra per 300 ms | nome dell'app in un'etichetta scura sopra l'icona |

Stati da aggiungere (non disegnati):

- app aperta: trattino 13×3 `#1D1D1B` sotto l'icona, uno per finestra fino a tre. App attiva: trattino `#C0352B`;
- avvio in corso: opacità 60% finché non compare la finestra, massimo 15 secondi;
- richiesta di attenzione: il trattino diventa rosso;
- numero di avvisi e avanzamento forniti dalle app (interfaccia `com.canonical.Unity.LauncherEntry`): tondo rosso con numero, barra 3 px sotto l'icona;
- app aperte che non sono preferite: dopo le preferite, separate da una linea verticale 1×34 `#CAD5E9`.

Menu dell'icona: Nuova finestra, azioni proprie dell'app, "Avvia con la scheda dedicata" (solo se ci sono due schede video), Finestre aperte ›, Aggiungi o Rimuovi dai preferiti, Dettagli dell'app, Esci Ctrl+Q.

Preferiti in `org.gnome.shell favorite-apps`. Le opzioni del pannello Ubuntu Desktop (posizione, nascondi automaticamente, grandezza, schermi, dischi e cestino nel dock) usano le chiavi `org.gnome.shell.extensions.dash-to-dock` elencate in [09-impostazioni.md](09-impostazioni.md): il nostro dock deve leggerle anche se l'estensione è spenta.

- Dock fisso: riserva lo spazio fino a y 964. A scomparsa: non riserva niente, esce quando il puntatore preme sul bordo.
- A sinistra o a destra dello schermo: le immagini si ruotano di 90°, le icone no.

## Attività

Schermata `42:1609`. Si apre in 250 ms.

- Velo `#1D1D1B` 78% da y 34 in giù. Barra e dock restano visibili.
- Ricerca `710,70 500×44`, raggio 22, `#000` 50%, testo "Scrivi per cercare…".
- Aree di lavoro in miniatura: 120×68 a y 132, passo 140, centrate. Attiva: riempimento `#EFEADC` 35%; altre 12%; contorno 40%.
- Finestre aperte: anteprime vere, raggio 13, con barra alta 34 che porta icona, titolo e chiudi. Disposizione automatica di GNOME.
- "Tutte le app" `890,890 140×40`, chiaro.

| Azione | Risultato |
|---|---|
| scrivere | passa subito alla ricerca, senza cliccare |
| clic su una finestra | la porta davanti e chiude Attività |
| trascinare una finestra su un'area di lavoro | la sposta |
| trascinare un'icona del dock su un'area | apre lì l'app |
| rotella, Super+PagSu/PagGiù | cambia area di lavoro |
| Esc, Super, clic sul fondo | chiude |

Le aree dinamiche seguono `org.gnome.mutter dynamic-workspaces`: ce n'è sempre una vuota in fondo.

## Griglia delle app

Prima pagina `42:1636`, seconda `60:83793`. Si apre dal dock (Mostra applicazioni), da "Tutte le app" e con Super+A.

- Velo pieno `#EFEADC` da y 34.
- Col Tema scuro (`color-scheme = prefer-dark`) il velo è `#2A2824`, i nomi `#EFEADC`, ricerca e cartelle `#3D3A34`, i quadrati delle pagine vuote bordati `#EFEADC` (deciso dall'utente il 25/12/2026). Il dock resta com'è.
- Ricerca `339,89 1243×55`, `#1D1D1B`, raggio 13, con segno verticale rosso 2 px a sinistra.
- Celle 144×144, raggio 13, icona 89, nome Inter Medium 13 `#1D1D1B`. Prima a 339,178; passo 157 in orizzontale e 178 in verticale; 8 colonne, 3 righe.
- Indicatori di pagina: area 34×34 a y 735. Pagina attuale: quadrato rosso 13×13 inclinato. Altre: quadrato vuoto.
- Cartella (`42:1832`): cella con quattro miniature 34 su fondo `#E3DDCB`. Aperta: `600,260 720×600`, con nome modificabile.

Comportamento: rotella o due dita per cambiare pagina; trascinamento per riordinare, creare cartelle (un'app sopra un'altra) e aggiungere al dock; tasto destro per lo stesso menu del dock; frecce, Invio e lettere da tastiera. L'ordine si salva in `org.gnome.shell app-picker-layout`. Le app nuove hanno un puntino blu fino al primo avvio.

L'elenco viene dalle app installate (`Shell.AppSystem`), senza quelle con `NoDisplay`. L'elenco in Figma è un esempio.

## Ricerca

Schermata `42:1885`. Risultati in `560,165 800×420`, gruppi con intestazione: Applicazioni, File, Calcolatrice, Impostazioni, poi gli altri fornitori nell'ordine scelto nelle Impostazioni.

- App: caselle da 144 con icona 64; il nome occupa tutta la larghezza della casella (118) e cresce con icona e casella.
- Primi risultati entro 100 ms per le app. Gli altri gruppi arrivano quando sono pronti, senza spostare quello già scelto.
- Il primo risultato è già scelto: Invio lo apre. Frecce per muoversi, Tab per passare al gruppo dopo.
- Nessun risultato: "Nessun risultato per «…»".
- Usa i fornitori di ricerca standard (`org.gnome.Shell.SearchProvider2`) e rispetta `org.gnome.desktop.search-providers`.

## Blocco, sblocco, accesso

| Schermata | Figma | Contenuto |
|---|---|---|
| Blocco | `42:2031` | velo `#1D1D1B` 82%; ora Allerta Stencil 144 a y 190; data Inter 24 a y 370; avvisi 400 px a y 520; "Premi un tasto o trascina in alto per sbloccare" a y 940 |
| Sblocco | `42:2110` | velo 90%; immagine utente 136 tonda a 892,330; nome Inter Semi Bold 24 a y 485; password `760,640 400×48`; Cambia utente `860,760 200×44` |
| Password errata | `42:2192` | testo rosso sotto il campo, campo svuotato, leggero spostamento laterale di 8 px (assente con meno movimento) |
| Accesso | `42:2273` | come lo sblocco, con Sessione, Accessibilità, Spegni 168×44 a y 960 |
| Sessione | `42:2359` | elenco delle sessioni installate |

- Il blocco si attiva con Super+L, dopo l'inattività (`org.gnome.desktop.session idle-delay` più `org.gnome.desktop.screensaver lock-delay`), alla sospensione.
- Il testo digitato quando si vede l'orologio entra già nella password.
- Dopo 2 minuti senza attività si torna all'orologio.
- Maiuscole attive: avviso sotto il campo. Lettore di impronte presente: "Oppure usa l'impronta". Password scaduta e altri messaggi del sistema: mostra il testo ricevuto da PAM.
- Avvisi: solo nome dell'app e numero, a meno che l'app abbia il permesso di mostrare i dettagli (`show-in-lock-screen` e la scelta della singola app).
- Il numero di tentativi e le attese li decide il sistema. Non aggiungere scorciatoie, non salvare la password, non scriverla nei registri.

## Cambio finestra

`42:1916`: `660,440 600×200`, metallo, raggio 21. Caselle 155×155, raggio 13; scelta `#EFEADC` 18%; icona 74; nome Inter Medium 14. La larghezza segue il numero di voci, fino al 90% dello schermo, poi scorre.

- Compare 150 ms dopo Alt+Tab; se si rilascia prima, cambia senza mostrarlo.
- Super+Tab: applicazioni. Alt+Tab: finestre, con miniatura al posto dell'icona. Tasto sopra Tab: finestre della stessa app. Maiusc inverte. Esc annulla. Clic e puntatore funzionano.

## Aree di lavoro e lingua

- Cambio area (`54:56256`): `720,760 480×150`, quattro riquadri con i nomi. Compare 600 ms durante il cambio.
- Cambio lingua (`54:56353`): `730,440 460×170`, sigla grande e nome. Super+Spazio avanti, Maiusc+Super+Spazio indietro; si applica al rilascio.
- Menu lingua (`54:57013`): elenco, Selettore emoji Ctrl+., Tastiera su schermo, Mostra disposizione (`54:57509`), Impostazioni tastiera. Compare solo se ci sono almeno due sorgenti.

## Cattura e registrazione

`41:1927`. Pannello `710,740 500×246`: Area, Schermo, Finestra; Foto o Video; levetta "Mostra il puntatore"; Cattura.

- Stamp apre il pannello. Maiusc+Stamp cattura subito lo schermo. Alt+Stamp la finestra. Ctrl+Maiusc+Alt+R avvia la registrazione.
- L'area si trascina e si ridimensiona dai bordi e dagli angoli; frecce per spostarla di 1 px, Maiusc di 10. Invio cattura, Esc annulla.
- La foto va in `Immagini/Schermate` e negli appunti, poi compare l'avviso con Apri, Mostra nei file, Copia. Il video in `Video/Registrazioni`.
- Durante la registrazione: indicatore rosso con tempo nella barra (`41:1950`); clic per fermare.

## Scorciatoie vere

Sono quelle predefinite di GNOME su questo computer. L'utente le cambia in Impostazioni › Tastiera; il codice legge sempre le chiavi, non le scrive fisse.

| Tasti | Azione |
|---|---|
| Super | Attività |
| Super+A | griglia app |
| Super+S | centro di controllo |
| Super+V, Super+M | centro notifiche |
| Super+N | porta il fuoco sull'avviso |
| Super+1…9 | app del dock |
| Super+Tab, Alt+Tab | applicazioni, finestre |
| Super+tasto sopra Tab | finestre della stessa app |
| Super+D | mostra la scrivania |
| Super+H | riduci |
| Alt+F10 | ingrandisci o ripristina |
| Alt+F4 | chiudi |
| Alt+Spazio | menu della finestra |
| Alt+F2 | esegui un comando |
| Super+L | blocca |
| Ctrl+Alt+Canc | esci |
| Ctrl+Alt+T | terminale |
| Super+PagSu/PagGiù | area di lavoro prima o dopo |
| Super+Maiusc+PagSu/PagGiù | sposta la finestra di area |
| Super+Spazio | lingua della tastiera |
| Super+P | cambio schermo |
| Super+O | blocca la rotazione |
| Super+Esc | riprende le scorciatoie catturate da un'app |
| Stamp, Maiusc+Stamp, Alt+Stamp | cattura |
| Ctrl+Maiusc+Alt+R | registra |
| Alt+Super+S | lettore di schermo |
| Alt+Super+8, =, − | ingrandimento |
| tasti volume | ±6%; con Maiusc passo fine; con Alt senza suono |
| tasto microfono, tasti luminosità | muto del microfono, luminosità |

## È finito quando

- Attività, griglia, ricerca, cambio finestra e blocco si usano con la sola tastiera.
- Le schermate elencate coincidono con Figma a 100% e restano leggibili a 125%, 150%, 200%.
- Con 40 app aperte dock e cambio finestra scorrono e non escono dallo schermo.
- Togliere e rimettere uno schermo non lascia barre o dock doppi.
