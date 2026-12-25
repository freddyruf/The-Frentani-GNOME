# Scrivania, menu, affiancamento, finestre di sistema

Cataloghi: [Scrivania](catalogo/scrivania.md), [Finestre](catalogo/finestre.md), [Selettori](catalogo/selettori.md), [Indicatori](catalogo/indicatori.md), [Emoji](catalogo/emoji.md), [Tastiera su schermo](catalogo/tastiera-su-schermo.md), [Permesso](catalogo/permesso.md), [Condivisione](catalogo/condivisione.md).

## Icone sulla scrivania

Schermata `53:31453`. Le gestisce l'estensione `ding`, che è un processo separato in GTK: si cambia aspetto e testi, non il motore.

- Icona 104×104, prime posizioni x 40 e 156, y 56, 172, 288, 404 (passo 116). Nome Inter 13 `#EFEADC` su due righe al massimo, con ombra sottile per leggerlo sull'arancione. Con un carattere più grande la cella cresce (88 di larghezza e 30 di altezza per ogni 100% in più), così il nome ha lo stesso spazio.
- Scelta: fondo `#1D1D1B` 45%, raggio 8.
- Contenuto: file di `~/Scrivania`, più Home, Cestino e dischi se attivi (`show-home`, `show-trash`, `show-volumes`).
- Ordine e posizione: `start-corner`, `arrangeorder`, `keep-arranged`, `keep-stacked`, `icon-size`.

| Azione | Risultato | Figma |
|---|---|---|
| clic, doppio clic | sceglie, apre | `53:31522` |
| Ctrl o Maiusc + clic, rettangolo | scelta multipla | `53:31872` |
| F2 | rinomina in un riquadro accanto all'icona | `53:32209` |
| nome già usato | errore, Rinomina disattivato | `53:32286` |
| trascinare su una cartella | sposta; con Ctrl copia, con Alt chiede | `53:31943` |
| trascinare sul Cestino | sposta nel cestino | `53:32144` |
| Canc | cestino | |
| Maiusc+Canc | elimina, con conferma | `53:47770` |
| Ctrl+X, C, V, Z | taglia, copia, incolla, annulla | |

Dopo uno spostamento o un cestino compare un messaggio `735,50 450×74` con **Annulla** funzionante per 8 secondi. Nel prototipo un clic sull'icona apre il menu e uno sul nome rinomina: nel software il menu è solo sul tasto destro.

Le operazioni sui file seguono le regole di [10-file.md](10-file.md), compresi conflitti ed errori.

### Dischi

- Smonta con file in uso (`53:48749`): elenca le app che lo occupano. "Smonta comunque" avvisa che i dati non salvati si perdono.
- Formatta (`53:48900`): nome, tipo, cancellazione. Chiedi di scrivere il nome del disco per confermare: il disegno ha solo il pulsante, ma l'azione non si annulla. Mai disponibile per il disco di sistema. Si fa con UDisks2 e polkit.

## Menu della scrivania

`48:4674`, largo 270. Quattro azioni rapide 55×55: Cartella, Incolla, Tutto, Terminale. Poi:

| Voce | Azione |
|---|---|
| Nuovo documento › | modelli in `~/Modelli`. Vuota: "Nessun modello" disattivato |
| Ordina icone › | per nome, data, tipo, dimensione; allinea; tieni in ordine |
| Dimensione icone › | piccola, normale, grande, molto grande |
| Mostra in File | apre `~/Scrivania` |
| Cambia sfondo… | Impostazioni › Aspetto |

Incolla è disattivato se gli appunti non contengono file. Se le icone sulla scrivania sono spente restano solo Terminale e Cambia sfondo, con una voce Impostazioni schermo.

## Menu di una finestra

`42:1943`. Si apre con il tasto destro sulla barra del titolo o Alt+Spazio.

Riduci Super+H, Ingrandisci o Ripristina Super+↑, Sposta Alt+F7, Ridimensiona Alt+F8, Sempre in primo piano ✓, Sempre sull'area visibile ✓, Sposta nell'area a sinistra o destra, Sposta sullo schermo a … (con più schermi), Cattura schermata, Chiudi Alt+F4.

Le voci non permesse alla finestra (per esempio Ridimensiona per una di misura fissa) sono disattivate.

## Affiancamento

Lo fa l'estensione `tiling-assistant`, con il nostro aspetto. Spazio utile: da y 34 a 964. Distanza 8 (`window-gap`).

| Zona | Rettangolo |
|---|---|
| metà sinistra, destra | `8,42 948×914`, `964,42 948×914` |
| quarti | 948×453 a y 42 e 503 |

- Trascinando la barra al bordo compare l'anteprima `#EFEADC` 20% con contorno 2 px `#EFEADC`, raggio 13 (`53:61682`). Bordo alto: ingrandisce. Angoli: quarti.
- Rilasciando si apre l'assistente nello spazio rimasto (`53:61902`): fondo `#1D1D1B` 86%, "Scegli la finestra da affiancare", anteprime 380×250. Esc non affianca. Si disattiva con `enable-tiling-popup`.
- Con due finestre, la maniglia 12×100 fra loro ridimensiona entrambe; un'etichetta mostra "62% · 38%" (`53:62206`). Minimo: quello delle finestre.
- Super+T (`53:62545`): riquadro `600,270 720×440` con le altre finestre e sei posizioni. Senza altre finestre: `53:62627`.
- Tastiera: Super+← e → per le metà, Super+↑ ingrandisce, Super+↓ ripristina.
- Trascinare via una finestra affiancata la riporta alla misura di prima.
- Misure diverse da 1920×1080: dividi lo spazio utile, non usare i numeri fissi.

## Indicatori delle app

Icone 30×26 nella barra, da sinistra verso le icone di stato (`54:54565`). Vengono dalle app tramite `StatusNotifierItem` e da `ubuntu-appindicators`.

- Clic: menu dell'app, largo 270, a y 38, con l'aspetto comune. Clic centrale: azione secondaria. Rotella: la riceve l'app.
- Suggerimento dopo 300 ms (`54:54653`).
- Icone a colori: mostrale come sono, al 16×16. Quelle simboliche si ricolorano in `#ECEBE7`.
- Più di sei: le altre vanno in un menu "…". Una che chiede attenzione resta visibile.
- I menu in Figma (Nuvola, Chat, Scaricamenti, Giochi) sono esempi del contenuto che forniscono le app.

## Cambio schermo

`105:99800`, `640,447 641×186`. Quattro scelte 144×144, raggio 13: Duplica, Unisci schermi, Solo esterno, Solo integrato. Scelta: `#EFEADC` 14% e barra rossa 34×5 sotto l'icona.

Super+P apre, altre pressioni o frecce scorrono, il rilascio o Invio applica. Con un solo schermo non compare. Usa `org.gnome.Mutter.DisplayConfig`. Se dopo 20 secondi l'utente non conferma "Mantieni", torna com'era: vale per i cambi di risoluzione fatti nelle Impostazioni.

## Dialoghi della Shell

Larghi 500, a x 710, centrati in verticale. Due pulsanti 210×44.

| Finestra | Figma | Quando |
|---|---|---|
| Esegui | `42:2368` | Alt+F2. Cronologia con ↑, completamento con Tab, errore "Comando non trovato" |
| Autorizzazione | `42:2381` | polkit. Mostra chi chiede e che cosa, l'utente amministratore, l'errore, i tentativi. Dettagli apribili |
| App non risponde | `42:2394` | Attendi, Forza la chiusura. Sta sopra la finestra bloccata |
| Dispositivo audio | `105:100352` | jack inserito |
| Blocco scorciatoie | `105:100451` | un'app vuole i tasti del sistema. Consenti, Nega. Ricorda la risposta per quell'app |
| Tasti permanenti | `105:100547` | cinque volte Maiusc |
| Tasti lenti | `105:100643` | Maiusc per otto secondi |
| Benvenuto | `105:100739` | primo accesso |
| Installa estensione | `115:103272` | richiesta dal sito delle estensioni |
| Accesso alla rete | `115:103159` | rete con pagina di accesso; mostra la pagina vera e il suo indirizzo |

Durante un'autorizzazione il resto dello schermo non riceve tasti né clic, e la password non finisce mai nei registri.

Vanno trattati con lo stesso aspetto anche i dialoghi di GNOME non disegnati: password del portachiavi, rete e VPN, montaggio di un disco cifrato, associazione Bluetooth, chiusura forzata.

## Permessi e condivisione

Vengono da `xdg-desktop-portal` e dalla richiesta snap. Aspetto nostro, decisioni del portale.

- File `53:59412`, opzioni `53:59438`, posizione `53:59476`, fotocamera `53:59497`, microfono `53:59518`, negato `53:59537`.
- Il testo dice nome dell'app, risorsa e motivo se fornito. Fuoco iniziale su Nega. Esc nega.
- Condivisione schermo `53:59236`: scheda Schermo intero o Finestra, anteprime, "Ricorda questa scelta". Durante la condivisione, indicatore nella barra con "Interrompi" (`53:59401`).
- Chi realizza le finestre del portale: `xdg-desktop-portal-gnome` le disegna in GTK. **Prima versione:** lasciale a lui, con il tema. **Versione completa:** un nostro servizio portale. È un punto aperto.

Apri e Salva ([catalogo Apri](catalogo/apri.md), [catalogo Salva](catalogo/salva.md)): stesso discorso; la versione completa riusa i componenti di File.

## Emoji

Pannello dal menu lingua o Ctrl+. dove l'app lo permette ([catalogo](catalogo/emoji.md)): ricerca, categorie, recenti, tonalità della pelle. Inserisce nel campo che aveva il fuoco. Le app GTK hanno già un loro selettore: non sostituirlo. Usa i caratteri emoji del sistema.

## Tastiera su schermo

Schermate da `54:67208`. Aspetto sopra `ui/keyboard.js`: conserva disposizioni, suggerimenti e apertura automatica.

- Lettere, maiuscole (un tocco), blocco maiuscole (due tocchi), numeri, simboli, accenti tenendo premuto 250 ms, lingua, emoji, nascondi.
- Si apre quando un campo riceve il fuoco al tocco, o sempre se attivata in Accessibilità.
- La finestra con il campo si sposta perché il testo resti visibile.
- Nei campi password niente suggerimenti e niente ingrandimento della lettera se il sistema lo chiede.

## Primo avvio, aggiornamento, avvio

- Primo avvio ([catalogo](catalogo/primo-avvio.md)): 11 passi con barra laterale. È il ruolo di `gnome-initial-setup`. Serve solo quando il desktop verrà distribuito ad altri: **non realizzarlo nella prima versione**.
- Avvio, spegnimento, riavvio ([catalogo](catalogo/avvio.md)) e installazione al riavvio ([catalogo](catalogo/aggiornamento.md)) sono temi di Plymouth: un errore può coprire i messaggi di avvio, quindi fuori dalla prima versione.

## È finito quando

- Trascinare, annullare e gestire i conflitti dà lo stesso risultato sulla scrivania e in File.
- Ogni dialogo si chiude con Esc senza effetti e restituisce il fuoco.
- L'affiancamento funziona a 1366×768, su schermo verticale e con due schermi a scala diversa.
