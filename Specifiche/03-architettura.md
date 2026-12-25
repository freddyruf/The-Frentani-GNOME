# Architettura, compilazione e prove

Legenda usata qui e negli altri documenti:

- **verificato**: controllato sul computer dell'utente il 23/12/2026;
- **da provare**: previsto in base al codice o alla documentazione, non ancora eseguito.

## Ambiente verificato

| Componente | Versione |
|---|---|
| gnome-shell | 50.1-0ubuntu1.5 |
| mutter / libmutter-18 | 50.1 |
| gjs | 1.88.0 |
| GTK / libadwaita | 4.22.4 / 1.9.1 |
| PipeWire tramite WirePlumber | 0.5.13 |
| python3-gi | 3.56.2 |
| nautilus / gnome-control-center | 50.2.2 / 50.3 |
| estensioni Ubuntu | 50.26.04.8 |

Presenti: `meson`, `ninja`, `wpctl`, `pactl`, `pw-cli`. Assenti: `mutter-dev-bin`, `libmutter-18-dev`, `blueprint-compiler`, i sorgenti nei repository (`deb-src` non attivo). Mancano anche i caratteri elencati in [01-stile.md](01-stile.md).

L'installazione dei pacchetti di sviluppo richiede la password di amministratore: mostra all'utente il comando, non eseguirlo di nascosto.

## Struttura proposta

```
frentani/
  shell/            copia dei sorgenti di gnome-shell 50.1 con le nostre modifiche
    js/ui/frentani/   codice nuovo: tutto ciò che si può tenere separato
    data/theme/frentani/   fogli di stile e texture
  apps/
    comune/         libreria Python: colori, caratteri, componenti GTK, traduzioni
    file/  risorse/  giradischi/  impostazioni/  libreria/
  tema/             GTK 3 e 4, icone, cursori, suoni, caratteri
  sessione/         file di sessione e unità systemd
  schemi/           org.frentani.*.gschema.xml
  po/               traduzioni
  prove/            prove automatiche
  pacchetto/        file per creare i .deb
```

Il Centro audio è una delle sei app decise dall'utente, ma vive **dentro la Shell**: si apre nel centro di controllo, come richiesto. Non è un processo a parte.

Tieni i nomi `org.gnome.Shell` sul D-Bus: portali, schermate e molte app li cercano. Le app nuove usano `org.frentani.File`, `org.frentani.Risorse`, `org.frentani.Giradischi`, `org.frentani.Impostazioni`, `org.frentani.Libreria`.

## Regola per il fork

GNOME Shell pubblica una versione nuova ogni sei mesi. Meno righe originali tocchi, meno costa aggiornare.

1. Il codice nuovo va in `js/ui/frentani/`. Nei file originali lascia solo il punto di aggancio.
2. Ogni aggancio ha il commento `// FRENTANI: motivo`, così `grep FRENTANI` li trova tutti.
3. Riusa i servizi già scritti (rete, Bluetooth, volume, notifiche) e cambia solo la parte visibile.
4. Non toccare mai: autenticazione, `gdm/authPrompt.js` nella logica, `misc/loginManager.js`, controllo dei permessi, schermata di blocco nella parte che verifica la password. Lì si cambia solo il foglio di stile e la disposizione.
5. Tieni il lavoro in git con un ramo che contiene l'originale. Le modifiche devono potersi riapplicare con `git rebase`.

## Metodo scelto il 24/12/2026: file sostituiti, senza compilare

L'utente ha scelto di non compilare la Shell. All'avvio `G_RESOURCE_OVERLAYS`
fa caricare alla Shell installata i nostri file al posto dei suoi
(`frentani/strumenti/costruisci.py`). Il `main.js` viene riletto a ogni
costruzione dalla Shell installata e riceve una sola riga di aggancio; tutto il
resto sta in `js/ui/frentani/`. **Verificato** con la Shell 50.1 senza schermo.

Limiti: si possono cambiare solo JavaScript, fogli di stile e immagini, non le
librerie in C. Se un aggiornamento di Ubuntu cambia il punto di aggancio la
costruzione si ferma con un errore. Le sezioni che seguono restano valide solo
se si tornerà alla compilazione.

Prove: `python3 -m pytest frentani/prove`. Finestra di prova (serve
`mutter-dev-bin`): `python3 frentani/strumenti/avvia.py`.

### Come è fatta la sessione

`frentani/sessione/` (file), `strumenti/sessione.py` (scelte), `strumenti/impacchetta.py` (pacchetto).

- I file ricavati dalla Shell stanno in `/var/lib/frentani/attuale`. Li rifà il pacchetto
  all'installazione e, con un trigger di dpkg, quando cambiano Shell, estensioni o app.
- All'accesso si confronta l'impronta della Shell. Se è diversa si ricostruisce in `~/.cache/frentani`;
  se l'aggancio non c'è più, o dopo due avvii falliti, parte la Shell di Ubuntu con un avviso.
- `G_RESOURCE_OVERLAYS` è solo nell'unità della nostra Shell. Le altre variabili passano da
  gnome-session a D-Bus e systemd, e si tolgono all'uscita.
- Le preferenze sono in un archivio dconf separato (`~/.config/dconf/frentani`): senza, le scelte
  già fatte in Ubuntu (icone, sfondo, dock) coprirebbero i valori predefiniti di Frentani.
- Il tema delle altre app si aggancia a `gtk.css` all'accesso e si toglie all'uscita.
- I servizi D-Bus («Mostra nella cartella» apre File) si copiano all'accesso in `$XDG_RUNTIME_DIR/dbus-1/services`
  e si tolgono all'uscita: il bus dell'utente parte prima della sessione e non vede i nostri `XDG_DATA_DIRS`.

## Compilazione

Servono i sorgenti della stessa versione del mutter installato. Una differenza di versione impedisce l'avvio.

Pacchetti da far installare all'utente (**da provare**: `libmutter-18-dev` è disponibile nella versione 50.1-0ubuntu2.6 e può aggiornare anche mutter):

```bash
sudo apt install mutter-dev-bin libmutter-18-dev ubuntu-dev-tools sassc gettext
```

Le altre dipendenze sono nel campo `Build-Depends` di `debian/control` dei sorgenti. Poi, senza privilegi:

```bash
pull-lp-source gnome-shell 50.1-0ubuntu1.5
```

```bash
meson setup build --prefix=/opt/frentani --buildtype=debugoptimized
```

```bash
ninja -C build
```

Usa `/opt/frentani` come destinazione. **Mai `/usr`.** I sorgenti Ubuntu contengono già modifiche proprie: parti da quelli, non dalla versione di GNOME.

Se `meson` non trova una libreria, installa quella giusta. Non eliminare il controllo.

## Provare senza rischi

Dalla prova più sicura alla meno sicura:

1. **Prove automatiche** senza schermo: `gnome-shell --headless` con uno schermo virtuale, e i test in `tests/` dei sorgenti.
2. **Finestra di prova** nella sessione normale. Richiede `mutter-dev-bin` (**da provare**). GNOME 50 non ha più l'opzione `--nested`.

   ```bash
   dbus-run-session -- /opt/frentani/bin/gnome-shell --devkit --mode=frentani
   ```

3. **Sessione separata** scelta alla schermata di accesso.
4. Solo alla fine: schermata di accesso (GDM).

Nella finestra di prova usa una configurazione a parte, per non cambiare le impostazioni vere dell'utente: `XDG_CONFIG_HOME` e `XDG_DATA_HOME` in una cartella temporanea, `GSETTINGS_BACKEND=keyfile`.

Se un file JavaScript ha un errore la Shell può non avviarsi. Prima di installare controlla che la finestra di prova parta e che il registro non contenga errori (`journalctl --user -b -g JS`).

## Modo "frentani"

La Shell legge un file di modo che stabilisce tema, estensioni e che cosa sta nella barra. Copia `data/modes` e crea `frentani.json`, partendo da `ubuntu.json` (**verificato**: `parentMode` `user`, foglio di stile `Yaru/gnome-shell.css`, sette estensioni attive).

| Estensione Ubuntu | Nel modo frentani |
|---|---|
| ubuntu-dock | no: il dock è nostro, in `js/ui/frentani/dock.js` |
| ubuntu-appindicators | sì: indicatori delle app nella barra |
| ding (icone sulla scrivania) | sì, con foglio di stile nostro |
| tiling-assistant | sì, con foglio di stile nostro |
| snapd-prompting | sì: richieste di permesso delle app snap |
| snapd-search-provider, web-search-provider | sì |

Le estensioni scelte dall'utente continuano a funzionare. Quelle che modificano centro di controllo o dock possono non trovare gli elementi originali: è accettabile, ma non devono bloccare l'avvio.

## Sessione separata

File da installare (**da provare**; la struttura ricalca quella della sessione Ubuntu, che è **verificata**):

- `/usr/share/wayland-sessions/frentani.desktop`: `Name=Frentani`, `Exec=/usr/bin/gnome-session --session=frentani`, `DesktopNames=Frentani;ubuntu;GNOME`, `X-GDM-SessionRegisters=true`;
- `/usr/share/gnome-session/sessions/frentani.session`: `[GNOME Session]`, `Name=Frentani`;
- `/usr/lib/systemd/user/gnome-session@frentani.target.d/frentani.session.conf`: `Requires=gnome-session-services.target` e `Requires=org.gnome.Shell@frentani.service`;
- `/usr/lib/systemd/user/org.gnome.Shell@frentani.service.d/percorso.conf`: svuota `ExecStart` e lo imposta a `/opt/frentani/bin/gnome-shell --mode=%i`.

L'unità originale esegue `/usr/bin/gnome-shell --mode=%i` e non si riavvia da sola (`Restart=no`): se la Shell si chiude, si torna all'accesso. Per questo la sessione **Ubuntu** deve restare intatta e scelta come predefinita finché l'utente non decide altro.

I valori predefiniti del nostro desktop vanno in un file `.gschema.override` con sezioni riservate alla sessione, per esempio `[org.gnome.desktop.interface:Frentani]`. Così la sessione Ubuntu conserva i suoi.

## Quali file toccare

| Parte | File originale | Intervento |
|---|---|---|
| barra superiore | `ui/panel.js`, `ui/panelMenu.js` | ordine delle icone, segno inclinato, legno e giunzione |
| centro di controllo | `ui/quickSettings.js`, `ui/status/*.js` | nuova disposizione. Riusa gli oggetti di stato, non la griglia originale |
| Centro audio | `ui/status/volume.js` | nuovo pannello che usa lo stesso `Gvc.MixerControl` |
| orologio e notifiche | `ui/dateMenu.js`, `ui/calendar.js`, `ui/messageList.js`, `ui/mpris.js` | nuova disposizione |
| avvisi a comparsa | `ui/messageTray.js` | aspetto |
| finestrella del volume | `ui/osdWindow.js` | nuova finestrella |
| Attività, griglia, dock | `ui/overviewControls.js`, `ui/appDisplay.js`, `ui/dash.js`, `ui/workspaceThumbnail.js`, `ui/search.js` | aspetto e misure; il dock è nuovo |
| cambio finestra | `ui/altTab.js`, `ui/switcherPopup.js` | aspetto |
| cambio schermo | `ui/switchMonitor.js` | aspetto |
| menu | `ui/popupMenu.js`, `ui/boxpointer.js`, `ui/backgroundMenu.js`, `ui/windowMenu.js` | aspetto, azioni rapide |
| spegnimento | `ui/status/system.js`, `ui/endSessionDialog.js`, `misc/systemActions.js` | menu e conferme |
| dialoghi | `ui/modalDialog.js`, `ui/dialog.js` e quelli che li usano | aspetto |
| blocco e sblocco | `ui/unlockDialog.js`, `ui/screenShield.js` | solo aspetto |
| accesso | `gdm/loginDialog.js` | solo aspetto, per ultimo |
| tastiera su schermo | `ui/keyboard.js` | aspetto |
| cattura schermata | `ui/screenshot.js` | aspetto |

Questi file esistono nella versione 50.1 (**verificato**).

## Limiti di St da conoscere

St è la libreria grafica interna della Shell. Il suo CSS è più povero di quello del web:

- le texture si mettono con `background-image` e `background-size: cover`;
- non c'è un modo semplice di mettere sopra una texture una seconda sfumatura: usa un elemento figlio;
- la sfumatura radiale nasce sempre dal centro. Per la luce calda che scende dall'alto usa un'immagine preparata, o disegna con Cairo in uno `St.DrawingArea`;
- niente `backdrop-filter`. Non serve: il disegno non ha sfocature;
- per ruotare usa `rotation_angle_z` e `set_pivot_point(0.5, 0.5)`;
- carica le immagini una volta e riusale. Ridisegnare una texture grande a ogni fotogramma rallenta tutto il desktop, perché la Shell è anche il compositore;
- nessuna operazione lenta nel ciclo principale: file, rete e D-Bus sempre in forma asincrona.

## App

GTK 4 con Python 3 e PyGObject, come nella specifica di Libreria. Usa libadwaita per finestre adattabili, dialoghi e navigazione, con il nostro foglio di stile sopra. I moduli `Gtk`, `Adw`, `NM` e `Gst` per Python sono presenti (**verificato**); `Wp` (WirePlumber) è disponibile nel pacchetto `gir1.2-wp-0.5`.

- Stato e logica separati dall'interfaccia, così si provano senza schermo.
- Lavori lunghi con `Gio` asincrono o thread. Gli aggiornamenti dell'interfaccia tornano con `GLib.idle_add`.
- Elenchi lunghi: `Gtk.ListView`, `Gtk.GridView`, `Gtk.ColumnView` con `Gio.ListModel`. Mai un widget per ogni riga di un elenco da 10.000 elementi.
- Un'istanza per app (`Gtk.Application` con identificativo). Riaprire porta davanti la finestra; File ne apre una nuova.
- Preferenze in GSettings, dati in `$XDG_DATA_HOME`, cache in `$XDG_CACHE_HOME`, segreti nel portachiavi con libsecret.

## Schemi nostri

| Schema | Chiavi |
|---|---|
| `org.frentani.shell` | `dock-icon-size` (48), `calendar-weather-location` |
| `org.frentani.audio` | `mixer-preset` (`neutro`, `rock`, `ambient`), `mixer-enabled`, `unplugged-output`, `unplugged-input` |
| `org.frentani.giradischi` | `disco-rotante`, `giri` (33, 45), `segui-sorgente`, `finestra-piccola` |
| `org.frentani.risorse` | `intervallo`, `unita-dati`, `unita-temperatura`, `rete-in-bit`, `dischi-virtuali`, `interfacce-virtuali`, `processore-per-core`, `griglia-grafici` |
| `org.frentani.file` | `vista`, `ordina-per`, `ordine-inverso`, `colonne`, `didascalie`, `cartelle-recenti`, `etichette` |

Dove esiste già una chiave di GNOME usa quella, non una copia. Così Impostazioni, Shell e altre app restano d'accordo.

## Aggiornamenti di Ubuntu

Quando Ubuntu aggiorna mutter la Shell in `/opt/frentani` può smettere di avviarsi. Il pacchetto deve dichiarare la dipendenza dalla versione esatta di `libmutter-18-0`. In più, all'avvio, un controllo confronta le versioni: se non corrispondono, avvisa e propone la sessione Ubuntu.

## Schermata di accesso

GDM usa la Shell di sistema, con un utente diverso e prima dell'accesso. Un errore lì impedisce di entrare. Perciò:

- si affronta per ultima;
- prima prova: cambiare solo il foglio di stile, non il codice;
- serve un modo provato di tornare indietro da una console di testo (Ctrl+Alt+F3), scritto e consegnato all'utente prima dell'installazione.
