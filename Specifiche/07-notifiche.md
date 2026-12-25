# Centro notifiche, avvisi, calendario

Schermata `53:16824`. Testi e uscite: [catalogo Notifiche](catalogo/notifiche.md) e [catalogo Avviso](catalogo/avviso.md).

## Pannello

`508,40 904×808`, `#1D1D1B`, raggio 13, ombra 0 13 34 `#000` 34%. Due colonne: notifiche `13,13 448×782`, calendario `482,13 409×782`.

Si apre con un clic sull'orologio, Super+V o Super+M. Aprendolo gli avvisi diventano letti, ma restano finché non si chiudono.

## Colonna notifiche

- Titolo "Notifiche" Allerta Stencil 21 a 8,4; a destra "5 nuove" IBM Plex Mono 12. Conta quelle arrivate dall'ultima apertura; zero: niente testo.
- Lettore, poi gruppi per app, in ordine dall'app con l'avviso più recente.
- In basso, fissi: Non disturbare con levetta 36×44 a y 735; "Cancella tutto" `300,740 148×34`.
- La parte centrale scorre.

### Lettore

`0,42 448×144`, `#24427A`, raggio 13. Copertina 89 a 13,13 raggio 8; app Inter 12 `#9DB7C9`; titolo Semi Bold 15; artista 13; precedente 34×34, pausa 55×34 `#F7F4EA`, successivo; barra `13,120 422×3`; tempi IBM Plex Mono 11.

- Un lettore per ogni sorgente MPRIS, impilati. Senza sorgenti non compare niente e i gruppi salgono.
- Clic su copertina o titolo: apre l'app che suona. La barra è solo indicativa: per spostarsi c'è Giradischi.
- Le regole su posizione, dirette e comandi mancanti sono in [11-giradischi.md](11-giradischi.md).

### Gruppo di un'app

- Intestazione alta 26: icona 21, nome Semi Bold 13, "Mostra tutte (3)" `#2C2C29`, chiudi 34×26 che elimina tutto il gruppo.
- Avviso 448×63 o 72, `#F7F4EA`, raggio 8: titolo Semi Bold 13 a 13,11; ora IBM Plex Mono 11; testo Inter 13 `#5F5C56` a 13,32; Espandi `376,6 29×29`, Chiudi `411,6 29×29`.
- Più avvisi: si vede il più recente, con due strisce da 6 px sotto. "Mostra tutte" apre il gruppo (`53:24579`), "Comprimi" lo richiude.
- Espandi mostra testo completo, immagine e pulsanti dell'avviso (`53:25116`, `53:25638`, `53:25902`).
- Testo su una riga quando è chiuso, con "…". La formattazione ammessa è quella dello standard (grassetto, corsivo, collegamenti); tutto il resto si mostra come testo semplice.
- Tempi: "adesso", "8 min fa", "1 ora fa", poi ora, "ieri", data. Si aggiornano da soli.

| Azione | Risultato |
|---|---|
| clic sull'avviso | azione predefinita dell'app, l'avviso sparisce (a meno che sia permanente) |
| pulsante | invia l'azione all'app |
| Rispondi | campo di testo e Invia (`53:25378`), solo se l'app dichiara la risposta in linea (`inline-reply`) |
| Chiudi, Canc | elimina |
| trascinamento laterale | elimina |

Alcuni avvisi restano anche dopo "Cancella tutto": quelli che l'app dichiara permanenti (per esempio una registrazione in corso).

### Stati

| Stato | Figma |
|---|---|
| vuoto | `53:27661` "Nessuna notifica · Quando arriva qualcosa, lo trovi qui." |
| vuoto con Non disturbare | `53:27836` "Non disturbare è attivo: i nuovi avvisi restano qui in silenzio." |
| Non disturbare | `53:27401` |
| lettore in pausa | `53:26882` |
| meteo e orologi da configurare | `53:28012` |
| meteo non disponibile | `53:28158` |

## Avvisi a comparsa

`736,40 448×150`, `#1D1D1B`, raggio 13: icona 34 a 13,13; origine Inter Medium 11 a 60,13; titolo Semi Bold 13 a 60,29; testo Inter 13 a 60,50; Chiudi `406,10 29×29`; pulsanti 207×34 a y 103. Senza pulsanti è alto circa 128, o meno. Esempio `53:58237`.

- Resta 4 secondi. Urgente: resta finché non si chiude. Con il puntatore sopra non sparisce e si espande.
- Uno alla volta. Altri della stessa app si uniscono nello stesso riquadro.
- Non compare con Non disturbare, a schermo intero o se l'app è già davanti, salvo quelli urgenti. Finisce comunque nel centro.
- Massimo tre pulsanti; con tre la larghezza si divide.
- Regole per app: `org.gnome.desktop.notifications.application` (`enable`, `show-banners`, `show-in-lock-screen`, `force-expanded`, `enable-sound-alerts`, `details-in-lock-screen`).
- Avvisi del sistema disegnati: chiavetta inserita, rimozione sicura, aggiornamenti, disco quasi pieno, cestino svuotato. Nascono dai servizi veri (UDisks2, PackageKit, spazio su disco del demone di GNOME), non da un timer nostro.

Espelli una chiavetta: prima smonta, poi avvisa "Ora puoi rimuovere «…»". Se è occupata usa la finestra `53:48749`.

## Colonna calendario

- Giorno della settimana Inter Medium 13 `#8D8A83`; data Allerta Stencil 34. Seguono il giorno scelto.
- Calendario `0,68 409×314`, `#F7F4EA`, raggio 13: mese Allerta Stencil 18, pulsanti ‹ Oggi › alti 34, iniziali dei giorni IBM Plex Mono 11, giorni 53×36, passo 55 e 39.
- Oggi: fondo `#1D1D1B`. Giorno scelto diverso da oggi: contorno 2 px `#1D1D1B`. Altro mese: testo `#5F5C56` al 70%. Con eventi: segno 7×4 a 23,28, del colore del calendario.
- Primo giorno della settimana e numero della settimana: `org.gnome.desktop.calendar week-start-day` e `show-weekdate`.
- Rotella o PagSu/PagGiù: mese. Frecce: giorno. Inizio: oggi.

Sotto, tre schede:

| Scheda | Posizione | Contenuto | Dati |
|---|---|---|---|
| eventi | 0,390 409×124 `#2C2C29` | "OGGI" o la data; righe 393×38 con striscia 4×26 del colore del calendario, titolo, orario | `org.gnome.Shell.CalendarServer` |
| orologi mondiali | 0,522 409×89 | tre città con ora IBM Plex Mono 18 e differenza "−6 h" | elenco di Orologi: `org.gnome.clocks` |
| meteo | 0,619 409×144 `#9DB7C9` | luogo, temperatura Allerta Stencil 34, descrizione, massima e minima, cinque previsioni | libgweather |

- Eventi: più di due, l'elenco scorre. Tutto il giorno: "Tutto il giorno". Clic su un evento: dettaglio `53:29666` con calendario, luogo, promemoria e Indietro. Nessuno: "Nessun evento". Senza account di calendario: "Collega un calendario" → Impostazioni › Account online.
- Orologi: clic apre Orologi. Vuoto: "Aggiungi orologi mondiali…".
- Meteo: l'originale mostra il meteo solo con l'app Meteo installata, e qui non lo è. Usa libgweather direttamente, con posizione da `org.frentani.shell calendar-weather-location` o, se consentito, dai servizi di posizione. Aggiorna al massimo ogni ora e solo a pannello aperto. Alcuni servizi meteo chiedono un contatto nella richiesta: usa quello del progetto, mai l'email dell'utente. Senza rete: `53:28158` con l'ora dell'ultimo dato.
- I segni del meteo sono forme piatte: cerchio ocra per il sole, forme chiare per le nuvole, cerchio blu tagliato per la luna. Servono anche pioggia (tre barre oltremare), neve, temporale, nebbia, vento: non sono disegnati, falli con le stesse regole e mostrali all'utente.

## È finito quando

- `notify-send` con testo, immagine, azioni e urgenza produce avvisi corretti, e 200 avvisi insieme non rallentano la Shell.
- Rispondere, chiudere e cancellare arrivano all'app giusta.
- Un avviso con testo ostile (codice, 10.000 caratteri) si vede come testo e non rompe la disposizione.
- Cambio di giorno a mezzanotte, ora legale e formato 12 ore sono corretti.
