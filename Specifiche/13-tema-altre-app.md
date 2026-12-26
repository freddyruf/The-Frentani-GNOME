# Tema per le altre app

Terminale, Editor di testo, Calcolatrice, Orologi, Immagini, Documenti, Software, Dischi, Caratteri, Registri, Aiuto e le altre app di GNOME **non si riscrivono**. Prendono colori, caratteri e icone. In Figma sono disegnate per intero ([catalogo](catalogo/00-indice.md)): usa quei disegni per i colori e per capire l'intenzione, non come schermate da ottenere.

## Che cosa si può ottenere

| Tipo di app | Metodo | Risultato |
|---|---|---|
| GTK 4 con libadwaita | foglio `~/.config/gtk-4.0/gtk.css` che ridefinisce i colori con nome | buono: colori, raggi, caratteri |
| GTK 4 senza libadwaita, GTK 3 | tema completo `Frentani` in `/usr/share/themes/` | buono |
| Qt | impostazioni del portale: chiaro/scuro e carattere | parziale |
| Flatpak | leggono le impostazioni ma non il nostro foglio, salvo permesso | solo chiaro/scuro, accento, carattere |
| snap | come Flatpak; molte includono Yaru | uguale |
| Electron, browser | chiaro/scuro | minimo |

libadwaita non promette che un foglio esterno continui a funzionare: ridefinisci **solo i colori con nome e poche regole**, non l'intera struttura. Ogni versione nuova va riprovata. L'utente deve poterlo spegnere da Impostazioni › Aspetto (riga da aggiungere: "Applica i colori alle altre app").

Se `~/.config/gtk-4.0/gtk.css` esiste già non sovrascriverlo: importane uno nostro con una riga `@import`, e toglila quando l'opzione si spegne.

## Colori con nome

| Nome libadwaita | Chiaro | Scuro |
|---|---|---|
| `--window-bg-color` | `#F7F4EA` | `#24231F` |
| `--window-fg-color` | `#1D1D1B` | `#EFEADC` |
| `--view-bg-color` | `#FFFFFF` | `#302E29` |
| `--view-fg-color` | `#1D1D1B` | `#EFEADC` |
| `--headerbar-bg-color` | `#F7F4EA` (come nelle schermate; i tasti sono `#E3DDCB`) | `#1A1917` |
| `--headerbar-fg-color` | `#1D1D1B` | `#EFEADC` |
| `--sidebar-bg-color` | `#E3DDCB` | `#1A1917` |
| `--card-bg-color` | `#FFFFFF` | `#302E29` |
| `--popover-bg-color` | `#F7F4EA` | `#302E29` |
| `--dialog-bg-color` | `#F7F4EA` | `#24231F` |
| `--accent-bg-color` | `#1D1D1B` | `#EFEADC` |
| `--accent-fg-color` | `#F7F4EA` | `#1D1D1B` |
| `--accent-color` | `#24427A` | `#8FAAD9` |
| `--destructive-bg-color` | `#C0352B` | `#C0352B` |
| `--destructive-color`, `--error-color` | `#C0352B` | `#E8776B` |
| `--success-color` | `#4F7A5A` | `#7FB08C` |
| `--warning-color` | `#A4553A` | `#D29A3A` |

Controlla i nomi nella documentazione della versione installata (1.9.1). Se l'utente sceglie un colore di accento, `--accent-bg-color` segue quello.

Misure del testo in `rem`, mai in `px` o `pt`: seguono il carattere scelto. La famiglia si scrive solo per Allerta Stencil.

Raggi: finestre 13, pulsanti e campi 8, schede 13. Pulsanti della finestra: cerchio ocra, triangolo ceruleo, quadrato rosso, senza fondo (vedi 02-componenti), anche in GTK 3.

Scritto in `frentani/tema/` (GTK 4, GTK 3, GtkSourceView, Ptyxis) e agganciato da `strumenti/profilo.py`, `metti_tema`. Prova: `prove/test_tema.py`.

## Resto del tema

| Parte | Impostazione |
|---|---|
| carattere dell'interfaccia | `org.gnome.desktop.interface font-name`: Inter 11, se la persona non ne ha già scelto uno |
| documenti | `org.gnome.desktop.interface document-font-name`: Inter 11 |
| a larghezza fissa | `org.gnome.desktop.interface monospace-font-name`: IBM Plex Mono 11, se la persona non ne ha già scelto uno |
| icone | `org.gnome.desktop.interface icon-theme`: Frentani |
| GTK 3 | `org.gnome.desktop.interface gtk-theme`: Frentani |

Questi valori vanno come predefiniti **della sola sessione Frentani** (vedi [03-architettura.md](03-architettura.md)): nella sessione Ubuntu non deve cambiare niente.

- Terminale: carta scura `#1D1D1B`, testo `#EFEADC`, 16 colori presi dalla nostra tavolozza, ognuno con contrasto almeno 4,5 sul fondo. Aggiungi un profilo, non modificare quello dell'utente.
- Editor di testo: schema di colori GtkSourceView `frentani` e `frentani-scuro`.
- Suoni e cursore: restano quelli di Yaru.

## Schermate disegnate senza app corrispondente

Browser, Posta, Chat, Download, Torrent, Desktop remoto, Sintetizzatore, Sfondi animati hanno solo l'icona. Ogni icona si assegna all'app installata del tipo giusto; se non c'è, non compare. Per ogni app che l'utente ha installato e non ha un nostro disegno resta la sua icona originale.

## È finito quando

- Le app di GNOME installate restano leggibili in chiaro e scuro: nessun testo su fondo uguale, campi e selezioni visibili.
- Con contrasto elevato attivo il nostro foglio si toglie di mezzo.
- Uscendo e rientrando nella sessione Ubuntu tutto è come prima.
