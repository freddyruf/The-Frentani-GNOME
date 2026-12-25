# Centro di controllo

Schermata `30:557`. Testi e uscite: [catalogo Controllo](catalogo/controllo.md). Le levette sono descritte in [02-componenti.md](02-componenti.md).

## Pannello

`1507,45 400×486`, nero metallico quasi grigio (sfumatura verticale `#38393C` in alto, `#2D2E31` a 45%, `#27282A` in basso, senza texture), raggio 21, ombra 0 21 55 `#000` 50%. Margine destro 13. Lo stesso fondo vale per Centro audio, sottomenu, menu Spegni, finestrella del volume e barra della cattura.

In testa ci sono il titolo e la data. Sotto, misure delle impostazioni rapide di Ubuntu (margini 18, spazi 12) e schede tutte uguali, con la levetta; il pulsante di accensione è in basso a destra, senza scritta. Il cursore del volume e la riga delle app in background non ci sono.

Si apre con un clic sulle icone di stato o con Super+S. Si chiude con Esc, un clic fuori, un secondo clic sulle icone, o aprendo un'app.

| Elemento | Posizione | Dettagli |
|---|---|---|
| titolo «Controllo» | 14,11 | Allerta Stencil 24 |
| data | a destra, y 19 | Inter 13 `#C9C4B8` |
| Schermata, Impostazioni, Blocca | y 54; x 18, 66, 346 | 36×36, `#000` 45%, raggio 8 |
| luminosità | y 102 | solo con uno schermo regolabile; con più schermi `›` apre l'elenco. Sposta in giù di 48 quello che segue |
| griglia | x 18 e 206; y 102, 162, 222, 282, 342 | schede 176×48 |
| accensione | 342,414 40×54 | fotografia; da sola in basso a destra, con 24 di vuoto sopra e niente a sinistra |

Ordine della griglia: Wi‑Fi, Bluetooth, Rete, Audio, Prestazioni, Non disturbare, Luce notturna, Tema scuro, Modalità aereo, poi le schede che compaiono solo quando servono.

## Scheda con levetta

176×48, `#000` 55%, contorno `#FFF` 10% 1 px, raggio 8. Icona 16 a 12,16. Nome Inter Bold 14 a 34,7. Stato Inter 11 a 34,27, su una riga sola. Levetta 22×28 a 144,10.

Scheda accesa: luce calda che scende dall'alto, **solo dentro la scheda**, senza bordo aggiuntivo. È una sfumatura radiale `#FFB55C` 55% → 20% a metà → 0%, con il centro sul bordo superiore. In St usa un'immagine preparata.

| Scheda | Icona | Accende | Clic su nome o icona | Testo di stato |
|---|---|---|---|---|
| Wi‑Fi | `wifi` | NetworkManager `WirelessEnabled` | sottomenu Wi‑Fi | nome della rete se connesso, altrimenti Attivo, Disattivo, "Connessione…" |
| Bluetooth | `bluetooth` | `org.gnome.SettingsDaemon.Rfkill BluetoothAirplaneMode` e bluez `Powered` | sottomenu Bluetooth | nome del dispositivo, o "2 dispositivi" |
| Non disturbare | `non-disturbare` | `org.gnome.desktop.notifications show-banners`, al contrario | | Attivo / Disattivo |
| Luce notturna | `luce-notturna` | `org.gnome.settings-daemon.plugins.color night-light-enabled` | | "Attiva fino alle 6:00" se è programmata |
| Tema scuro | `stile-scuro` | `org.gnome.desktop.interface color-scheme`: `prefer-dark` o `default` | | Attivo / Disattivo |
| Modalità aereo | `modalita-aereo` | `org.gnome.SettingsDaemon.Rfkill AirplaneMode` | | |

La levetta cambia lo stato; nome e icona aprono il sottomenu dove esiste, e un `›` accanto al nome lo segnala. Dove non c'è sottomenu tutta la scheda cambia lo stato.

Hardware mancante: la scheda resta, disattivata, con "Non disponibile". Se il blocco è un interruttore fisico: "Bloccato dall'interruttore del computer". Wi-Fi, Bluetooth e tastiera restano cliccabili anche così: la scheda apre la loro pagina (solo la levetta è ferma).

Altre funzioni che GNOME mostra solo quando servono (rotazione automatica, retroilluminazione della tastiera, fotocamera in uso, tethering Bluetooth, modem, accesso remoto) non sono disegnate. Aggiungi una scheda identica in fondo alla griglia quando la funzione esiste: il pannello cresce e, se non entra, scorre la parte delle schede.

La modalità aereo spegne Wi‑Fi e Bluetooth e all'uscita ripristina lo stato di prima.

## Rete e Audio

Schede come le altre: la scheda apre il pannello, la levetta spegne.

- **Rete**: apre il sottomenu Rete (cavo e VPN). La levetta collega e scollega il cavo; senza cavo dice "Non disponibile" e la scheda si apre lo stesso.
- **Audio**: apre il [Centro audio](06-centro-audio.md). La levetta toglie e rimette il suono dell'uscita.

## Prestazioni

C'è solo se il computer ha i profili di energia (`org.freedesktop.UPower.PowerProfiles`). La levetta passa tra Bilanciato e l'ultimo profilo usato, come in GNOME; con tre profili il nome apre l'elenco.

## Pulsanti

- **Schermata**: chiude il pannello, attende che sia sparito, apre la cattura.
- **Impostazioni**: apre l'app Impostazioni.
- **Blocca**: come Super+L.
- **Accensione**: mentre è premuta la fotografia si riduce a 38×52 (`33:294`); al rilascio il menu Spegni si apre subito, senza attese. Non spegne mai direttamente.

## Sottomenu

Larghi 400, `x 1507`, `y 45`, stesso metallo, raggio 21. Titolo Allerta Stencil 24 a 20,14. Righe 376×44 a x 12 (55 con sottotitolo), `#000` 45%, raggio 8. In fondo due pulsanti 184×40: "‹ Indietro" e il collegamento alle Impostazioni. Oltre 8 righe l'elenco scorre.

### Wi‑Fi `41:1618`

Levetta generale, elenco delle reti, "Rete nascosta…".

- Ordine: connessa, conosciute, altre per segnale. Una sola riga per nome, con il segnale migliore.
- Sottotitolo: "Connessa · protetta", "Protetta", "Aperta".
- Clic: rete conosciuta o aperta, si collega. Protetta: password (`41:1666`). Connessa: propone di scollegare.
- Password: campo nascosto, "Mostra password", Connetti attivo da 8 caratteri per WPA. Errore: "Password non corretta" e il campo resta aperto.
- Rete aziendale 802.1X: apre la pagina delle Impostazioni.
- Rete con pagina di accesso: finestra `115:103159`.
- Aggiorna la ricerca all'apertura. Usa NetworkManager con la libreria `NM`, già impiegata in `ui/status/network.js`.

### Bluetooth `41:1682`

Levetta generale, dispositivi associati con batteria se disponibile, Connetti o Disconnetti. L'associazione di dispositivi nuovi si fa nelle Impostazioni.

### Rete `41:1716` e VPN `41:1751`

Connessioni cablate con levetta e velocità, VPN ›, Proxy ›. Nella VPN una levetta per ogni connessione salvata e "Importa da file…" (OpenVPN, WireGuard). Password mancante: usa la finestra di richiesta della Shell.

### App in background `41:1828`

Tolta dal pannello il 25/12/2026 per scelta dell'utente, insieme alla sua pagina. Resta il disegno in Figma.

## Spegni

Menu `41:1846`, `1567,45 340×450`:

| Voce | Posizione y | Azione |
|---|---|---|
| Sospendi | 64 | subito |
| Riavvia… | 113 | conferma `41:1899` |
| Spegni… | 162 | conferma `41:1885` |
| Esci… | 224 | conferma `41:1913` |
| Cambia utente | 273 | solo se esiste più di un utente |
| Blocca schermo, Super+L | 322 | subito |
| ‹ Indietro | 387 | centro di controllo |

Le azioni passano da `misc/systemActions.js`, che nasconde quelle vietate dal sistema. L'ibernazione compare solo se `org.freedesktop.login1` risponde che è possibile.

### Conferme

`730,380 460×207`, velo `#000` 60%. Titolo a 21,17; testo a 21,64; pulsanti 205×40.

- Conto alla rovescia vero da 60 secondi, aggiornato ogni secondo: "Il computer si spegnerà da solo tra 45 secondi." Allo zero esegue.
- "Installa gli aggiornamenti in sospeso" con levetta: solo se ce ne sono di pronti (PackageKit). Con batteria bassa: "Collega l'alimentatore prima di installare gli aggiornamenti", levetta spenta. **Non** mostrarla per Esci: in Figma c'è per errore.
- App che impediscono la chiusura: elenco con icona, nome e motivo (`org.gnome.SessionManager`, inibitori). Il pulsante diventa "Spegni comunque" e il conto si ferma.
- Altri utenti collegati: elencali con un avviso.
- Fuoco iniziale: sull'azione, come in GNOME. Esc annulla.
- Alt premuto su Riavvia: "Opzioni di avvio", se il sistema lo permette.

## È finito quando

- Ogni levetta, anche nelle pagine interne, passa sempre dalla posizione centrale: quando la pagina viene rifatta la levetta nuova riparte da dov'era quella vecchia. Se la risposta tarda resta al centro, al massimo 5 s.
- Ogni levetta cambia lo stato vero e lo segue anche se cambia da fuori (`nmcli`, `gsettings`, tasti del portatile).
- Il pannello si apre senza scatti con il Wi‑Fi in ricerca.
- Senza Bluetooth, senza batteria e senza Wi-Fi non ci sono errori né spazi vuoti strani.
- Tutto si fa da tastiera, e il lettore di schermo dice nome e stato di ogni levetta.
