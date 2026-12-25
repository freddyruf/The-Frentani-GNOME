# Catalogo: Controllo

19 schermate. Regole e comportamento: [05-centro-di-controllo.md](../05-centro-di-controllo.md). Come leggere: [indice](00-indice.md).

## In più della metà delle schermate

- ‹Chiudi fuori› → Controllo · 01 Chiuso `30:406`

Mancano in: 01 Chiuso `30:406`, 02 Aperto `30:557`, Conferma spegnimento `41:1885`, Conferma riavvio `41:1899`, Conferma uscita `41:1913`, Volume (tasto su) `65:83290`, Volume (tasto giù) `65:83321`, Volume muto `65:83352`, Microfono spento `65:83384`.

## Frequenti, non presenti ovunque

Per sapere se una schermata li contiene guardala in Figma.

- dopo 5.0s >Controllo · 01 Chiuso
- Scrivania vuota (tasto destro) `300,200,900,600`
- ‹Scrivania vuota (tasto destro)› → Shell · Menu scrivania `42:1984`

## 01 Chiuso

[`30:406`] · 1920×1080

**Riquadri**

- Scrivania vuota (tasto destro) `300,200,900,600`

**Uscite**

- ‹Scrivania vuota (tasto destro)› → Shell · Menu scrivania `42:1984`

## 02 Aperto

[`30:557`] · 1920×1080

**Riquadri**

- Pannello · Centro di controllo `1350,45,557,720`

**Testi**

- Controllo
- mercoledì 23 dicembre
- Profilo energetico: Prestazioni | più veloce, più consumo | Bilanciato | la scelta di tutti i giorni | Risparmio | silenzioso, consuma meno
- [comando] Interruttore · Wi-Fi: Wi-Fi | Attivo
- [comando] Interruttore · Bluetooth: Bluetooth | Disattivo
- [comando] Interruttore · Non disturbare: Non disturbare | Disattivo
- [comando] Interruttore · Luce notturna: Luce notturna | Attivo
- [comando] Interruttore · Tema scuro: Tema scuro | Disattivo
- [comando] Interruttore · Modalità aereo: Modalità aereo | Disattivo
- Luminosità
- 80%
- POWER

**Uscite**

- Impostazioni → Impostazioni · Wi-Fi `43:2784`
- Schermata → Shell · Schermata `41:1927`
- Blocca → Shell · Schermata di blocco `42:2031`
- ‹Pulsante · Spegni› → Controllo · Spegnimento `41:1846`
- 2 app in background  › → Controllo · App in background `41:1828`
- Audio → Controllo · Audio · Cavi `87:86544`
- Rete → Controllo · Rete cablata `41:1716`

## Reti Wi-Fi

[`41:1618`] · 1920×1080

**Riquadri**

- Menu · Wi-Fi `1487,45,420,483`

**Testi**

- Wi-Fi
- Wi-Fi [levetta/scelta]
- Casa | Connessa · protetta [levetta/scelta]

**Uscite**

- Casa 5 GHz | Protetta → Controllo · Password Wi-Fi `41:1666`
- Vicini | Protetta → Controllo · Password Wi-Fi `41:1666`
- Biblioteca | Aperta → Shell · Accesso alla rete `115:103159`
- Rete nascosta… | › → Controllo · Password Wi-Fi `41:1666`
- ‹ Indietro → Controllo · 02 Aperto `30:557`
- Impostazioni Wi-Fi → Impostazioni · Wi-Fi `43:2784`

## Password Wi-Fi

[`41:1666`] · 1920×1080

**Riquadri**

- Menu · Password `1487,45,420,258`

**Testi**

- Password
- La rete «Casa 5 GHz» richiede una password.
- ••••••••
- Mostra password [levetta/scelta]

**Uscite**

- Annulla → Controllo · Reti Wi-Fi `41:1618`
- Connetti → Controllo · Reti Wi-Fi `41:1618`

## Bluetooth

[`41:1682`] · 1920×1080

**Riquadri**

- Menu · Bluetooth `1487,45,420,374`

**Testi**

- Bluetooth
- Bluetooth [levetta/scelta]
- Cuffie | Connesse · batteria 70% [levetta/scelta]

**Uscite**

- Tastiera | Associata | Connetti → Scelta · Tastiera `44:4624` (sopra)
- Controller | Associato | Connetti → Scelta · Controller `44:4636` (sopra)
- ‹ Indietro → Controllo · 02 Aperto `30:557`
- Impostazioni Bluetooth → Impostazioni · Bluetooth `43:2927`

## Rete cablata

[`41:1716`] · 1920×1080

**Riquadri**

- Menu · Rete `1487,45,420,312`

**Testi**

- Rete
- Ethernet | Connessa · 1000 Mb/s [levetta/scelta]

**Uscite**

- VPN | Nessuna attiva | › → Controllo · VPN `41:1751`
- Proxy | Disattivato | › → Impostazioni · Rete `43:2859`
- ‹ Indietro → Controllo · 02 Aperto `30:557`
- Impostazioni di rete → Impostazioni · Rete `43:2859`

## VPN

[`41:1751`] · 1920×1080

**Riquadri**

- Menu · VPN `1487,45,420,301`

**Testi**

- VPN
- Ufficio | Disattivata [levetta/scelta]
- Casa (WireGuard) | Disattivata [levetta/scelta]

**Uscite**

- Importa da file… → Scelta · Importa da file… `44:4648` (sopra)
- ‹ Indietro → Controllo · Rete cablata `41:1716`
- Impostazioni VPN → Impostazioni · Rete `43:2859`

## Audio

[`41:1780`] · 1920×1080

**Riquadri**

- Pannello · Audio `1350,45,557,875`

**Testi**

- Audio
- Uscita
- [comando] Manopola volume uscita: 60%
- Muto uscita: MUTO
- Bilanciamento
- SX
- DX
- MIXER
- Mixer uscita: NEUTRO | ROCK | AMBIENT | 60 | 150 | 400 | 1K | 4K | 12K | Suono senza correzioni

**Uscite**

- ‹ → Controllo · 02 Aperto `30:557`
- App → Controllo · Audio · App `63:83020`
- Impostazioni audio → Impostazioni · Audio `43:3080`
- Cavi → Controllo · Audio · Cavi `87:86544`

## App in background

[`41:1828`] · 1920×1080

**Riquadri**

- Menu · In background `1487,45,420,252`

**Testi**

- In background

**Uscite**

- Steam | In esecuzione in background | Chiudi → Scelta · Steam `44:4657` (sopra)
- Cloud | Sincronizzazione | Chiudi → Scelta · Cloud `44:4669` (sopra)
- ‹ Indietro → Controllo · 02 Aperto `30:557`
- Impostazioni app → Impostazioni · Applicazioni `43:3394`

## Spegnimento

[`41:1846`] · 1920×1080

**Riquadri**

- Menu · Spegni `1567,45,340,450`

**Testi**

- Spegni

**Uscite**

- Sospendi → Shell · Schermata di blocco `42:2031`
- Riavvia… → Controllo · Conferma riavvio `41:1899`
- Spegni… → Controllo · Conferma spegnimento `41:1885`
- Esci… → Controllo · Conferma uscita `41:1913`
- Cambia utente → Shell · Accesso `42:2273`
- Blocca schermo | Super+L → Shell · Schermata di blocco `42:2031`
- ‹ Indietro → Controllo · 02 Aperto `30:557`

## Conferma spegnimento

[`41:1885`] · 1920×1080

**Riquadri**

- Menu · Spegnere? `730,380,460,207`

**Testi**

- Spegnere?
- Il computer si spegnerà da solo tra 60 secondi.
- Installa gli aggiornamenti in sospeso [levetta/scelta]

**Uscite**

- ‹Velo› → Controllo · 01 Chiuso `30:406`
- Annulla → Controllo · 01 Chiuso `30:406`
- Spegni → Avvio · Spegnimento `54:40205`

## Conferma riavvio

[`41:1899`] · 1920×1080

**Riquadri**

- Menu · Riavviare? `730,380,460,207`

**Testi**

- Riavviare?
- Il computer si riavvierà da solo tra 60 secondi.
- Installa gli aggiornamenti in sospeso [levetta/scelta]

**Uscite**

- ‹Velo› → Controllo · 01 Chiuso `30:406`
- Annulla → Controllo · 01 Chiuso `30:406`
- Riavvia → Avvio · Riavvio `54:40215`

## Conferma uscita

[`41:1913`] · 1920×1080

**Riquadri**

- Menu · Uscire? `730,380,460,207`

**Testi**

- Uscire?
- Verrai disconnesso tra 60 secondi. Salva il lavoro aperto.
- Installa gli aggiornamenti in sospeso [levetta/scelta]

**Uscite**

- ‹Velo› → Controllo · 01 Chiuso `30:406`
- Annulla → Controllo · 01 Chiuso `30:406`
- Esci → Shell · Accesso `42:2273`

## Audio · App

[`63:83020`] · 1920×1080

**Riquadri**

- Pannello · Audio `1350,45,557,875`

**Testi**

- Audio
- App
- [comando] Manopola volume App · Musica: 70%
- Musica
- [comando] Manopola volume App · Browser: 50%
- Browser
- [comando] Manopola volume App · Chat: 80%
- Chat
- [comando] Manopola volume App · Suoni di sistema: 40%
- Suoni di sistema
- Permetti il volume oltre il 100% [levetta/scelta]
- Suoni degli eventi [levetta/scelta]

**Uscite**

- ‹Chiudi fuori› → Controllo · 01 Chiuso `30:406`
- ‹ → Controllo · 02 Aperto `30:557`
- Uscita → Controllo · Audio `41:1780`
- Impostazioni audio → Impostazioni · Audio `43:3080`
- Suono di avviso | Predefinito  › → Impostazioni · Audio `43:3080`
- Cavi → Controllo · Audio · Cavi `87:86544`

## Volume (tasto su)

[`65:83290`] · 1920×1080

**Testi**

- Finestrella volume: VOLUME · CASSE | 70%

## Volume (tasto giù)

[`65:83321`] · 1920×1080

**Testi**

- Finestrella volume: VOLUME · CASSE | 50%

## Volume muto

[`65:83352`] · 1920×1080

**Testi**

- Finestrella volume: MUTO | 0%

## Microfono spento

[`65:83384`] · 1920×1080

**Testi**

- Finestrella volume: MICROFONO SPENTO | OFF

## Audio · Cavi

[`87:86544`] · 1920×1080

**Riquadri**

- Pannello · Audio `1350,45,557,875`

**Testi**

- Audio
- USCITA
- Cavo uscita: CASSE | CUFFIE | HDMI | Collegato a Casse
- INGRESSO
- Cavo ingresso: MIC USB | ANALOGICO | WEBCAM | Collegato a Mic USB
- Cavi

**Uscite**

- ‹Chiudi fuori› → Controllo · 01 Chiuso `30:406`
- ‹ → Controllo · 02 Aperto `30:557`
- Uscita → Controllo · Audio `41:1780`
- App → Controllo · Audio · App `63:83020`
- Impostazioni audio → Impostazioni · Audio `43:3080`
