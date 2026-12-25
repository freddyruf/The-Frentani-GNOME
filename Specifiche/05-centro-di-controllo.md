# Centro di controllo

Schermata `30:557`. Testi e uscite: [catalogo Controllo](catalogo/controllo.md). Le levette sono descritte in [02-componenti.md](02-componenti.md).

## Pannello

`1350,45 557×720`, metallo nero opaco, raggio 21, ombra 0 21 55 `#000` 50%. Margine destro 13. Esce sotto le icone di stato.

Si apre con un clic sulle icone di stato o con Super+S. Si chiude con Esc, un clic fuori, un secondo clic sulle icone, o aprendo un'app.

| Elemento | Posizione | Dettagli |
|---|---|---|
| titolo "Controllo" | 21,17 | Allerta Stencil 34 |
| pulsante Audio | 228,26 64×28 | `#000` 45%, raggio 8 → [Centro audio](06-centro-audio.md) |
| pulsante Rete | 298,26 64×28 | → sottomenu Rete |
| data | allineata a destra, y 31 | Inter 13 `#C9C4B8`, "mercoledì 23 dicembre" |
| sei schede | x 21 e 285; y 76, 178, 280 | 251×89 |
| profilo energetico | 21,382 515×130 | |
| luminosità | y 538 | icona a 34, testo a 71, traccia 170,544 310×5, valore a destra |
| Impostazioni, Schermata, Blocca | 21, 149, 277; y 627 | 120×44, `#000` 45% |
| app in background | 21,680 420×30 | "2 app in background ›" |
| scritta POWER | 468,575 | |
| pulsante di accensione | 461,598 75×101 | fotografia |

## Scheda con levetta

251×89, `#000` 55%, contorno `#FFF` 10% 1 px, raggio 13. Icona 21 a 16,34. Nome Inter Bold 14 a 50,27. Stato Inter 12 a 50,48. Levetta 40×49 a 195,20.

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

## Profilo energetico

Tre righe 400×34 a x 13, y 11/48/85, raggio 8. Scelta: `#EFEADC` con testo `#1D1D1B`. Nome Inter Bold 14 a 41; nota Inter 12 a 170.

| Riga | Nota | Valore di `ActiveProfile` |
|---|---|---|
| Prestazioni | più veloce, più consumo | `performance` |
| Bilanciato | la scelta di tutti i giorni | `balanced` |
| Risparmio | silenzioso, consuma meno | `power-saver` |

Servizio `org.freedesktop.UPower.PowerProfiles` (sistema). Levetta 48×59 a 440,35: su, centro, giù. Un clic sulla levetta passa al profilo dopo. Se il computer offre solo due profili mostra due righe e la levetta senza centro. Se il profilo Prestazioni è limitato dal calore aggiungi alla nota "ora limitato".

## Luminosità

Usa il servizio di luminosità della Shell (`misc/brightnessManager.js`), come l'originale. Senza schermo regolabile la riga non compare e gli elementi sotto salgono. Con più schermi regolabili un `›` apre la lista.

## Pulsanti

- **Impostazioni**: apre l'app Impostazioni.
- **Schermata**: chiude il pannello, attende che sia sparito, apre la cattura.
- **Blocca**: come Super+L.
- **App in background**: sottomenu. Con zero app la riga non c'è.
- **Accensione**: al clic la fotografia si riduce a 72×97 per 90 ms (`33:294`), poi si apre il menu Spegni. Non spegne mai direttamente.

## Sottomenu

Larghi 420, `x 1487`, `y 45`, stesso metallo, raggio 21. Titolo Allerta Stencil 24 a 21,17. Righe 394×44 a x 13 (55 con sottotitolo), `#000` 45%, raggio 8. In fondo due pulsanti 185×40: "‹ Indietro" e il collegamento alle Impostazioni. Oltre 8 righe l'elenco scorre.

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

Elenco da `org.freedesktop.background.Monitor`: nome, messaggio dell'app, Chiudi. Chiudere chiede prima all'app; se dopo 5 secondi è ancora attiva propone "Forza la chiusura". Clic sul nome: apre l'app.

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

- Ogni levetta cambia lo stato vero e lo segue anche se cambia da fuori (`nmcli`, `gsettings`, tasti del portatile).
- Il pannello si apre senza scatti con il Wi‑Fi in ricerca.
- Senza Bluetooth, senza batteria e senza luminosità regolabile non ci sono errori né spazi vuoti strani.
- Tutto si fa da tastiera, e il lettore di schermo dice nome e stato di ogni levetta.
