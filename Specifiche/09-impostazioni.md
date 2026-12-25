# Impostazioni

App `org.frentani.Impostazioni`. Prima pagina `43:2784`. Ogni testo, dialogo e uscita: [catalogo Impostazioni](catalogo/impostazioni.md) e [catalogo Scelta](catalogo/scelta.md).

Nelle tabelle "chiave" è una chiave GSettings; "servizio" è un nome D-Bus. Le chiavi sono state cercate su questo computer. I nomi dei metodi D-Bus e le chiavi con percorso variabile vanno ricontrollati con `gdbus introspect` e `gsettings list-keys` prima di usarli.

## Finestra

`460,80 1000×860`, `finestra`, raggio 21, ombra 0 21 55 `#000` 45%.

- Barra laterale 260, `laterale`: titolo "Impostazioni" Allerta Stencil 21 a 21,17; voci 244×30, passo 31, da y 55, raggio 8, icona 16 e Inter Medium 13. Scelta: `selezione`.
- Contenuto `294,64 672×780`, scorre. Titolo pagina Allerta Stencil 24 a 294,17. Chiudi `952,13 34×34`.
- Righe, intestazioni, dialoghi: [02-componenti.md](02-componenti.md).
- Sottopagine: stesso spazio, titolo nuovo, "‹ Nome pagina superiore" in fondo. Alt+← torna indietro.
- La finestra si ridimensiona: aggiungi riduci e ingrandisci accanto a Chiudi, assenti nel disegno.
- Manca la ricerca, che GNOME ha: aggiungi una lente accanto al titolo della barra laterale. Ctrl+F. Cerca nei titoli di pagine e righe, comprese parole simili ("schermo" trova Schermi).

Ordine delle voci: Wi‑Fi, Rete, Rete mobile, Bluetooth, Schermi, Audio, Energia, Multitasking, Ubuntu Desktop, Aspetto, Applicazioni, Notifiche, Cerca, Account online, Condivisione, Benessere digitale, Mouse e touchpad, Tastiera, Tavoletta grafica, Colore, Stampanti, Accessibilità, Thunderbolt, Privacy e sicurezza, Sistema.

Rete mobile, Tavoletta grafica e Thunderbolt compaiono solo se l'hardware c'è o c'è stato. Wi‑Fi e Bluetooth restano sempre, con lo stato "non trovato".

## Regole comuni

1. Ogni modifica vale subito, senza "Salva". Fanno eccezione i dialoghi con Applica e gli schermi.
2. L'app ascolta le chiavi: se cambiano da fuori la pagina si aggiorna.
3. Chiave non modificabile (`is_writable` falso): riga disattivata, "Gestita dall'amministratore".
4. Operazioni di sistema: polkit chiede la password da solo. Se l'utente annulla, il valore torna com'era, senza messaggio di errore.
5. Servizio assente: la pagina resta e spiega che cosa manca. Le altre pagine funzionano.
6. Apertura diretta: `frentani-impostazioni wifi`, `… bluetooth`. Mantieni gli stessi nomi di `gnome-control-center`, così la Shell e le app esterne aprono la pagina giusta.
7. Finché una pagina non è pronta apri quella di GNOME (`gnome-control-center <pagina>`) e scrivilo nel resoconto.

## Wi‑Fi `43:2784`

Servizio `org.freedesktop.NetworkManager` con la libreria `NM`. Rilevamento, collegamento e password: stesse regole del [centro di controllo](05-centro-di-controllo.md).

| Riga | Comportamento |
|---|---|
| Wi‑Fi, Modalità aereo | `WirelessEnabled`; `org.gnome.SettingsDaemon.Rfkill` |
| rete connessa › | dettagli: segnale, velocità, sicurezza, indirizzi, "Connetti automaticamente", "A consumo", condividi con codice QR, dimentica |
| Rete nascosta… | nome, tipo di sicurezza, password |
| Attiva hotspot… | nome, password (generabile, minimo 8), banda. Avvisa che il Wi‑Fi in uso si scollega se la scheda non sa fare entrambe le cose |
| Reti conosciute | elenco con ultima connessione e Dimentica |

## Rete `43:2859`

| Riga | Comportamento |
|---|---|
| Ethernet | attiva o disattiva la connessione |
| Dettagli | dialogo a cinque schede: Dettagli, Identità, IPv4, IPv6, Sicurezza |
| Aggiungi VPN | OpenVPN, WireGuard, importa da file. Mostra solo i tipi con il modulo installato |
| Proxy | `org.gnome.system.proxy`: `mode` (`none`, `auto`, `manual`), `autoconfig-url`, `ignore-hosts`; host e porte in `org.gnome.system.proxy.http`, `.https`, `.ftp`, `.socks` |

- Controlla indirizzi, maschera, gateway e DNS mentre si preme Applica. L'errore sta sotto il campo sbagliato, e Applica resta bloccato finché ci sono errori.
- Ogni connessione cablata ha la sua riga. Cavo staccato: "Cavo non collegato".
- PPTP è disegnato con l'avviso "poco sicuro": mostralo solo se `network-manager-pptp` è installato.
- Le password vanno nel portachiavi o in NetworkManager, secondo la scelta fatta.
- Importazione fallita: `53:55719`, con il motivo dato dal modulo.

## Rete mobile `53:36376`

Servizi NetworkManager e `org.freedesktop.ModemManager1`. Dati mobili, roaming, modalità di rete, scelta dell'operatore (la ricerca può durare un minuto: rotellina e Annulla), APN, blocco SIM con PIN, cambio PIN, dettagli del modem.

Il PIN mostra i tentativi rimasti. All'ultimo tentativo avvisa che poi servirà il PUK. A zero chiede PUK e PIN nuovo: non è disegnato. Stati: `53:36497` senza SIM, `53:36590` senza modem.

## Bluetooth `43:2927`

Servizio `org.bluez`. Levetta, "Visibile come «nome»" (solo mentre la pagina è aperta), dispositivi con stato e batteria.

- Dispositivo: Connetti, tipo, indirizzo, Invia file, Dimentica (con conferma).
- Abbinamento: elenco vivo; conferma del codice, codice da digitare, PIN. Rifiuto e tempo scaduto hanno un messaggio.
- Invia file: tramite `obexd`, con avanzamento e annulla.

## Schermi `43:2994`

Servizio `org.gnome.Mutter.DisplayConfig`.

- Risoluzione, frequenza, orientamento, scala, frequenza variabile, HDR: solo i valori che lo schermo dichiara.
- Con più schermi: Estendi, Duplica, Solo esterno; disposizione da trascinare (frecce da tastiera, 10 px); schermo principale con linea rossa; Identifica mostra il numero su ogni schermo per 3 secondi.
- Applica → "Mantenere queste impostazioni?" con 20 secondi, poi si torna indietro (`54:52660`). Esc e nessuna risposta = indietro.
- Luce notturna: `org.gnome.settings-daemon.plugins.color night-light-enabled`, `night-light-schedule-automatic`, `night-light-schedule-from`, `night-light-schedule-to` (ore decimali: 21,5 = 21:30), `night-light-temperature`. Trascinando il cursore lo schermo mostra subito l'effetto.

## Audio `43:3080`

Stessa fonte del [Centro audio](06-centro-audio.md); l'app usa `Wp` oppure `Gvc`.

| Riga | Comanda |
|---|---|
| dispositivo di uscita e di ingresso | dispositivo predefinito |
| volume di uscita | volume; oltre il 100% se permesso |
| bilanciamento | canali |
| volume di ingresso | volume, con indicatore di livello vivo |
| oltre il 100% | `org.gnome.desktop.sound allow-volume-above-100-percent` |
| volume per applicazione | elenco delle app, come nel Centro audio |
| suono di avviso | tema dei suoni; ogni scelta si ascolta subito |
| prova altoparlanti | `54:53073`: un pulsante per altoparlante, "Prova di nuovo" |
| profili | `54:53467`: profilo della scheda (stereo, 5.1, HDMI…) |
| suono di avvio | Se il sistema non ha un comando affidabile nascondi la riga |

L'indicatore del microfono funziona solo a pagina aperta, perché tiene in uso il microfono.

## Energia `43:3165`

| Riga | Chiave o servizio |
|---|---|
| Prestazioni, Bilanciata, Risparmio | `org.freedesktop.UPower.PowerProfiles` |
| Attenua lo schermo | `org.gnome.settings-daemon.plugins.power idle-dim` |
| Spegni lo schermo | `org.gnome.desktop.session idle-delay`, secondi; 0 = mai |
| Sospensione automatica | `org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type`, `sleep-inactive-ac-timeout`, `sleep-inactive-battery-type`, `sleep-inactive-battery-timeout` |
| Il tasto di accensione | `org.gnome.settings-daemon.plugins.power power-button-action` |
| Risparmio con batteria bassa | `org.gnome.settings-daemon.plugins.power power-saver-profile-on-low-battery` |
| Percentuale batteria | `org.gnome.desktop.interface show-battery-percentage` |
| Luminosità automatica | `org.gnome.settings-daemon.plugins.power ambient-enabled`, solo con sensore |

Su un portatile aggiungi in alto la batteria: percentuale, tempo rimasto, salute, batterie delle periferiche, limite di carica se l'hardware lo permette (`org.freedesktop.UPower`). Non è disegnata.

## Multitasking `43:3242`

| Riga | Chiave |
|---|---|
| Angolo attivo | `org.gnome.desktop.interface enable-hot-corners` |
| Bordi attivi | `org.gnome.mutter edge-tiling` |
| Aree dinamiche / Numero fisso | `org.gnome.mutter dynamic-workspaces` |
| Numero di aree | `org.gnome.desktop.wm.preferences num-workspaces`, 1–36 |
| Solo sullo schermo principale / Su tutti | `org.gnome.mutter workspaces-only-on-primary` |
| Includi app di tutte le aree / Solo area corrente | `org.gnome.shell.app-switcher current-workspace-only` |
| Riapri le finestre dopo l'accesso | funzione nuova di GNOME: trova la chiave nella versione installata prima di mostrare la riga |

Le coppie sono scelte esclusive: una levetta accesa spegne l'altra. "Numero di aree" è attivo solo con il numero fisso.

## Ubuntu Desktop `95:96990`

Icone sulla scrivania (schema `org.gnome.shell.extensions.ding`): `icon-size`, `start-corner`, `show-home`, `show-trash`, `show-volumes`.

Dock (schema `org.gnome.shell.extensions.dash-to-dock`):

| Riga | Chiave |
|---|---|
| Nascondi automaticamente | `dock-fixed` (al contrario) e `intellihide` |
| Modalità pannello | `extend-height`: con il nostro dock allunga il campo delle app fino ai bordi |
| Dimensione icone | `org.frentani.shell dock-icon-size`: 34, 48, 56, 64, 89; di partenza 48 |
| Mostra su | `multi-monitor`, `preferred-monitor-by-connector` |
| Posizione | `dock-position` |
| Comportamento | `click-action`, `show-mounts`, `show-mounts-only-mounted`, `show-mounts-network`, `show-trash` |

Affiancamento avanzato (schema `org.gnome.shell.extensions.tiling-assistant`): `enable-tiling-popup`, `disable-tile-groups`, `window-gap`.

## Aspetto `43:3320`

| Riga | Chiave |
|---|---|
| Chiaro / Scuro | `org.gnome.desktop.interface color-scheme` |
| Colore di accento | `org.gnome.desktop.interface accent-color` |
| Sfondo | `org.gnome.desktop.background picture-uri`, `picture-uri-dark`, `picture-options` |
| Dimensione icone del dock | come sopra |

GNOME accetta solo nove colori con nome. Corrispondenza: Vermiglione `red`, Oltremare `blue`, Ocra `yellow`, Verde `green`, Terra di Siena `brown`, Ceruleo `teal`, Grigio `slate`. Le nostre app traducono il nome nel nostro colore; le altre mostrano quello di GNOME.

Lo sfondo ha miniature 120×68: Texture arancione, sfondi di sistema, immagini aggiunte (copiate in `~/.local/share/backgrounds/`), Rimuovi sulle aggiunte.

## Applicazioni `43:3394`

- Elenco di tutte le app installate con ricerca; la pagina di ognuna: apri, dettagli in Software, permessi, tipi di file, scorciatoie globali, spazio, avvio automatico.
- Permessi: per app isolate (Flatpak, snap) levette vere tramite `org.freedesktop.impl.portal.PermissionStore`, `flatpak override`, interfacce snap. Per le altre scrivi: "Questa app non è isolata: può accedere a tutto". Non mostrare levette che non bloccano niente.
- Predefinite: Web, Posta, Calendario, Musica, Video, Foto, con `Gio.AppInfo`.
- Supporti rimovibili: `org.gnome.desktop.media-handling` (`autorun-never`, `autorun-x-content-start-app`, `autorun-x-content-ignore`, `autorun-x-content-open-folder`).
- Cancella cache: solo la cache dell'app, con la quantità scritta nel pulsante di conferma. Mai i dati.

## Notifiche `43:3477`

| Riga | Chiave |
|---|---|
| Non disturbare | `org.gnome.desktop.notifications show-banners`, al contrario |
| Sul blocco schermo | `org.gnome.desktop.notifications show-in-lock-screen` |
| app | `org.gnome.desktop.notifications.application` con percorso dell'app: `enable`, `enable-sound-alerts`, `show-banners`, `force-expanded`, `show-in-lock-screen`, `details-in-lock-screen` |

Con "Notifiche" spento le altre righe dell'app sono disattivate.

## Cerca `43:3549`

`org.gnome.desktop.search-providers`: `disable-external`, `disabled`, `enabled`, `sort-order`. Riordino con ↑ ↓ e trascinamento. Posizioni: le cartelle indicizzate da LocalSearch (`org.freedesktop.Tracker3.Miner.Files`, `index-recursive-directories`, `index-single-directories`; schema da controllare).

## Account online `43:3619`

Servizio `org.gnome.OnlineAccounts` con la libreria Goa. L'accesso avviene **nel browser o nella finestra del fornitore**: la nostra app non vede e non conserva password. Dopo l'accesso: levette per Posta, Calendario, Contatti, File, secondo ciò che offre l'account. Rimuovi chiede conferma. Un account scaduto ha "Accedi di nuovo". Exchange, IMAP, Kerberos hanno moduli da disegnare come il dialogo `54:95993`.

## Condivisione `43:3688`

| Riga | Comanda |
|---|---|
| Nome del computer | `org.freedesktop.hostname1` |
| Condivisione file | `gnome-user-share`, cartella Pubblici, password |
| Condivisione multimediale | `rygel`, cartelle |
| Accesso remoto (SSH) | servizio `ssh`, con polkit; mostra il comando da copiare |
| reti | `org.gnome.SettingsDaemon.Sharing`: attiva solo sulle reti scelte |

Se il programma necessario non è installato: "Serve gnome-user-share" con Installa. Accendendo SSH spiega che il computer diventa raggiungibile dalla rete.

## Benessere digitale `53:34081`

| Riga | Chiave |
|---|---|
| Tempo davanti allo schermo | `org.gnome.desktop.screen-time-limits history-enabled` |
| Limite giornaliero | `daily-limit-enabled`, `daily-limit-seconds` |
| Scala di grigi al limite | `grayscale` |
| Pause | `org.gnome.desktop.break-reminders selected-breaks` (`eyesight`, `movement`) e gli schemi `.eyesight`, `.movement` |

Grafico a barre per settimana e mese. I dati li registra la Shell sul disco locale: trova il file usato da `misc/timeLimitsManager.js` e leggilo, non crearne un altro. Cancella con conferma. Disattivato: `53:34352`.

## Mouse e touchpad `43:3750`

| Riga | Chiave |
|---|---|
| Pulsante principale | `org.gnome.desktop.peripherals.mouse left-handed` |
| Velocità | `org.gnome.desktop.peripherals.mouse speed`, da −1 a 1 |
| Accelerazione | `org.gnome.desktop.peripherals.mouse accel-profile` |
| Scorrimento naturale | `natural-scroll`, separato per mouse e touchpad |
| Touchpad | `org.gnome.desktop.peripherals.touchpad send-events` |
| Tocca per fare clic | `org.gnome.desktop.peripherals.touchpad tap-to-click` |
| Disattiva mentre scrivi | `org.gnome.desktop.peripherals.touchpad disable-while-typing` |
| Clic secondario | `org.gnome.desktop.peripherals.touchpad click-method`: `fingers`, `areas` |
| Metodo di scorrimento | `two-finger-scrolling-enabled`, `edge-scrolling-enabled` |

Prova (`104:99071`): clic, doppio clic, secondario, scorrimento veri.

## Tastiera `43:3826`

- Sorgenti: `org.gnome.desktop.input-sources sources`, `per-window`, `xkb-options`. Almeno una resta sempre. Riordina, aggiungi con ricerca, anteprima.
- Tasto caratteri speciali e Compose: voci `lv3:` e `compose:` in `xkb-options`.
- Scorciatoie (`54:76293`): cerca per nome o premendo i tasti. Schemi `org.gnome.desktop.wm.keybindings`, `org.gnome.shell.keybindings`, `org.gnome.mutter.keybindings`, `org.gnome.settings-daemon.plugins.media-keys`.
- Cattura: Esc annulla, Backspace disattiva. In conflitto (`54:76811`): dice chi la usa, "Sostituisci" la toglie all'altra. Vieta le lettere semplici senza Ctrl, Alt o Super.
- Personalizzate: nome, comando, tasti (`custom-keybindings`).
- Ripristina la singola o tutte, con conferma per tutte.

`Impostazioni · Scorciatoie` (`43:4575`) è superata da `54:76293`.

## Tavoletta grafica `53:34840`

Servizio libwacom; schema `org.gnome.desktop.peripherals.tablet` con percorso del dispositivo, `org.gnome.desktop.peripherals.tablet.stylus` per la penna. Tracciamento, schermo assegnato, mancini, proporzioni, pressione, pulsanti, calibrazione a quattro bersagli, prova con pressione e inclinazione.

## Colore `43:3897`

Servizio `org.freedesktop.ColorManager`. Un gruppo per schermo o stampante, profili, importa `.icc`, rimuovi, informazioni. Calibra solo con un sensore collegato; senza sensore spiega che serve. La calibrazione vera dura minuti e si può annullare.

## Stampanti `43:3958`

CUPS con `python3-cups` o `lp*`, e `org.opensuse.CupsPkHelper.Mechanism` per i permessi. Elenco con stato e coda, aggiunta per rete e USB (le IPP senza driver per prime), driver, dettagli, predefinita, prova di stampa, coda con pausa, riprendi, annulla, rimuovi. Errori con testo comprensibile: carta finita, inceppata, sportello aperto, non raggiungibile.

## Accessibilità `43:4016`

| Riga | Chiave |
|---|---|
| Contrasto elevato | `org.gnome.desktop.a11y.interface high-contrast` |
| Segni acceso/spento | `org.gnome.desktop.a11y.interface show-status-shapes` |
| Animazioni ridotte | `org.gnome.desktop.a11y.interface reduced-motion` |
| Barre di scorrimento | `org.gnome.desktop.interface overlay-scrolling`, al contrario |
| Testo grande | `org.gnome.desktop.interface text-scaling-factor`: 1,25 |
| Dimensione del puntatore | `org.gnome.desktop.interface cursor-size`: 24, 32, 48, 64, 96 |
| Trova il puntatore | `org.gnome.desktop.interface locate-pointer` |
| Lettore schermo | `org.gnome.desktop.a11y.applications screen-reader-enabled` |
| Ingrandimento | `org.gnome.desktop.a11y.applications screen-magnifier-enabled` |
| Tastiera su schermo | `org.gnome.desktop.a11y.applications screen-keyboard-enabled` |
| lente | `org.gnome.desktop.a11y.magnifier`: `mag-factor`, `screen-position`, `lens-mode`, `mouse-tracking`, `scroll-at-edges`, `show-cross-hairs`, `cross-hairs-thickness`, `cross-hairs-length`, `cross-hairs-color`, `invert-lightness`, `color-saturation` |
| Avvisi visivi | `org.gnome.desktop.wm.preferences visual-bell`, `visual-bell-type` |
| Tasti permanenti, lenti, antirimbalzo | `org.gnome.desktop.a11y.keyboard`: `stickykeys-enable`, `slowkeys-enable`, `slowkeys-delay`, `bouncekeys-enable`, `bouncekeys-delay` |
| Tasti del mouse | `org.gnome.desktop.a11y.keyboard mousekeys-enable` |
| Ripetizione | `org.gnome.desktop.peripherals.keyboard`: `repeat`, `delay`, `repeat-interval` |
| Doppio clic | `org.gnome.desktop.peripherals.mouse double-click` |
| Clic simulato, a tempo | `org.gnome.desktop.a11y.mouse`: `secondary-click-enabled`, `secondary-click-time`, `dwell-click-enabled`, `dwell-time`, `dwell-threshold` |
| Focus al passaggio | `org.gnome.desktop.wm.preferences focus-mode` |
| Menu nella barra | `org.gnome.desktop.a11y always-show-universal-access-status` |

"Riduci la trasparenza" (`54:78178`): nel nostro desktop rende pieni i veli e le schede semitrasparenti; serve una chiave nostra se GNOME non ne ha una. L'audio mono va cercato in WirePlumber: se non c'è, nascondi la riga.

## Thunderbolt `53:35760`

Servizio `org.freedesktop.bolt`. Accesso diretto, dispositivi, autorizza, dimentica. Stati: nessun dispositivo `53:35865`, non supportato `53:35958`. Mai autorizzare da soli.

## Privacy e sicurezza `43:4099`

| Pagina | Comanda |
|---|---|
| Blocco schermo | `org.gnome.desktop.session idle-delay`; `org.gnome.desktop.screensaver lock-enabled`, `lock-delay`, `ubuntu-lock-on-suspend`; `org.gnome.desktop.notifications show-in-lock-screen`; `org.gnome.desktop.privacy usb-protection`, `privacy-screen` |
| Posizione | `org.gnome.system.location enabled`; app dal PermissionStore |
| Fotocamere, Microfono | `org.gnome.desktop.privacy disable-camera`, `disable-microphone`, al contrario |
| Cronologia e cestino | `org.gnome.desktop.privacy`: `remember-recent-files`, `recent-files-max-age`, `remove-old-trash-files`, `remove-old-temp-files`, `old-files-age` |
| Telemetria | `com.ubuntu.WhoopsiePreferences`, `ubuntu-insights` |
| Connettività | NetworkManager `ConnectivityCheckEnabled` |
| Centro di sicurezza | apre l'app di Ubuntu |

"Azzera cronologia", "Svuota cestino", "Elimina file temporanei" chiedono conferma. Spegnere la posizione o la fotocamera non ferma le app non isolate: il testo disegnato lo dice già, non toglierlo.

## Sistema `43:4179`

| Pagina | Comanda |
|---|---|
| Regione e lingua `43:4244` | `org.freedesktop.locale1`, `org.freedesktop.Accounts`, `org.gnome.system.locale region`. Vale dal prossimo accesso: proponi Esci |
| Data e ora `43:4304` | `org.freedesktop.timedate1`; `org.gnome.desktop.datetime automatic-timezone`; `org.gnome.desktop.interface clock-format`, `clock-show-weekday`, `clock-show-date`, `clock-show-seconds`; `org.gnome.desktop.calendar show-weekdate`, `week-start-day` |
| Utenti `43:4377` | `org.freedesktop.Accounts`; impronte `net.reactivated.Fprint`; accesso aziendale `realmd`; controllo genitori `malcontent` |
| Desktop remoto `43:4445` | `org.gnome.desktop.remote-desktop.rdp` e `grdctl`; password nel portachiavi |
| Informazioni `43:4509` | `org.freedesktop.hostname1`, `/etc/os-release`, `/proc`, `udev` |

Utenti:

- L'ultimo amministratore non può essere declassato né eliminato. Il proprio account non si elimina mentre è in uso.
- Rimuovendo un utente si chiede se conservare o eliminare i file: "Conserva" è la scelta iniziale.
- La password passa a `passwd` o AccountsService, mai per la riga di comando.
- Aggiungi, Rimuovi e Password: apri i dialoghi `54:92588`, `54:93873`, `54:93176`. L'autorizzazione è quella di polkit.

Desktop remoto: la condivisione usa la porta 3389, l'accesso remoto 3390; mostra quella vera. Il nome utente e la password sono separati da quelli del computer. Spiega che cosa può fare chi si collega.

Informazioni: "Desktop Frentani" con la nostra versione e, sotto, "basato su GNOME 50.1". I dati vengono dal computer: quelli in Figma sono quelli dell'utente al momento del disegno.

## È finito quando

- Per ogni riga: cambio nell'app → il sistema cambia; cambio da fuori → l'app si aggiorna.
- Annullare una richiesta di password lascia tutto coerente.
- Un computer senza Wi‑Fi, Bluetooth, batteria, stampanti e con un solo schermo non mostra errori.
- Nessuna levetta è solo disegnata. Quelle senza un comando reale sono nascoste ed elencate nel resoconto.
