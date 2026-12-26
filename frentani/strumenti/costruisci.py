"""Prepara i file che la Shell carica al posto dei suoi (G_RESOURCE_OVERLAYS).

Il main.js viene preso ogni volta dalla Shell installata, così gli
aggiornamenti di Ubuntu arrivano senza copie vecchie nel progetto.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

import icone
import traduzioni

RADICE = Path(__file__).resolve().parents[1]
PROGETTO = RADICE.parent
LIBSHELL = '/usr/lib/gnome-shell/libshell-18.so'
ESTENSIONI = Path('/usr/share/gnome-shell/extensions')

AGGANCIO = '    overview.init();\n'


class ShellCambiata(Exception):
    """Il punto di aggancio non c'è più: la Shell installata è diversa."""


def aggancia(main_js):
    if main_js.count(AGGANCIO) != 1:
        raise ShellCambiata(f'punto di aggancio non trovato: {AGGANCIO.strip()}')
    importa = ("import * as Frentani from './frentani/index.js';"
               '  // FRENTANI: desktop\n')
    chiama = ('    Frentani.enable({panel, layoutManager, sessionMode, overview});'
              '  // FRENTANI: dopo la Shell di base\n')
    return importa + main_js.replace(AGGANCIO, AGGANCIO + chiama)


# Valori fissi della Shell che il disegno cambia: (file, originale, nuovo).
RITOCCHI = {
    # Il dock di Ubuntu arriva dalle preferenze copiate e si disegna sopra il nostro:
    # qui non parte, e le preferenze restano com'erano.
    'ui/extensionSystem.js': [
        ('return extensions.filter(item => !disabledExtensions.includes(item));',
         'return extensions.filter(item => !disabledExtensions.includes(item) &&\n'
         "            item !== 'ubuntu-dock@ubuntu.com');"),
    ],
    # Blocco: niente sfocatura, un velo scuro sopra lo sfondo (82% → 90%).
    'ui/unlockDialog.js': [
        ('const BLUR_BRIGHTNESS = 0.65;', 'const BLUR_BRIGHTNESS = 1.0;'),
        ('const BLUR_RADIUS = 90;', 'const BLUR_RADIUS = 0;'),
        ('this.add_child(this._backgroundGroup);',
         'this.add_child(this._backgroundGroup);\n'
         '        this._velo = new St.Widget({style_class: \'frentani-velo-blocco\', opacity: 209});\n'
         '        this._velo.add_constraint(new Clutter.BindConstraint(\n'
         '            {source: this, coordinate: Clutter.BindCoordinate.ALL}));\n'
         '        this.add_child(this._velo);'),
        ('this._promptBox.visible = progress > 0;',
         'this._promptBox.visible = progress > 0;\n'
         '        this._velo.opacity = Math.round(209 + 21 * progress);'),
        # Posizioni di Figma: ora a y 190, nome a 485, password a 640.
        ("this._authPrompt.connect('failed', this._fail.bind(this));",
         "this._authPrompt.connect('failed', this._fail.bind(this));\n"
         '            // Il tasto Indietro non deve spostare il campo dal centro.\n'
         '            this._authPrompt._mainBox.translation_x = -q(62);'),
        ("import * as AuthPrompt", "import {postoAvvisi, quantiAvvisi, vestiBlocco, vestiSblocco} from './frentani/blocco.js';\nimport {q} from './frentani/scala.js';\nimport * as AuthPrompt"),
        ("this._authPrompt.connect('cancelled', this._fail.bind(this));",
         "this._authPrompt.connect('cancelled', this._fail.bind(this));\n            vestiSblocco(this._authPrompt);"),
        ('        this.add_child(mainBox);\n', '        this.add_child(mainBox);\n        vestiBlocco(this);\n'),
        # Avvisi a y 520, larghi 400: nome dell'app e quanti sono.
        ('this._notifications.allocate(actorBox);',
         'const [ax, ay, al, aa] = postoAvvisi(width, height, notificationsHeight);\n'
         '        this._notifications.allocate(new Clutter.ActorBox({x1: ax, y1: ay, x2: ax + al, y2: ay + aa}));'),
        ('height - stackHeight - maxNotificationsHeight);', 'height - stackHeight);'),
        ('            text: `${count}`,\n            visible: count > 1,', '            text: quantiAvvisi(count),'),
        ('            obj.countLabel.text = `${count}`;\n            obj.countLabel.visible = count > 1;',
         '            obj.countLabel.text = quantiAvvisi(count);'),
        ('            x_expand: true,\n            y_expand: true,\n            y_align: Clutter.ActorAlign.CENTER,\n        });\n        box.add_child(textBox);',
         '            orientation: Clutter.Orientation.VERTICAL,\n            x_expand: true,\n            y_expand: true,\n            y_align: Clutter.ActorAlign.CENTER,\n        });\n        box.add_child(textBox);'),
        ("style_class: 'unlock-dialog-clock',",
         "style_class: 'unlock-dialog-clock', translation_y: -q(170),"),
        ("style_class: 'unlock-dialog-clock-date',",
         "style_class: 'unlock-dialog-clock-date', translation_y: -q(34),"),
        ('translation_y: FADE_OUT_TRANSLATION * (1 - progress) * scaleFactor,',
         'translation_y: FADE_OUT_TRANSLATION * (1 - progress) * scaleFactor - q(35),'),
        ('translation_y: -FADE_OUT_TRANSLATION * progress * scaleFactor,',
         'translation_y: -FADE_OUT_TRANSLATION * progress * scaleFactor - q(170),'),
    ],
    # Ctrl+. apre le nostre emoji quando c'è un campo di testo attivo.
    'misc/inputMethod.js': [
        ('vfunc_filter_key_event(event) {', 'vfunc_filter_key_event(event) {\n'
         '        if (this.frentaniTasto?.(event))\n            return true;'),
    ],
    # Tastiera su schermo aperta dal menu della lingua, senza accenderla per sempre.
    'ui/keyboard.js': [
        ('const enabled = enableKeyboard || autoEnabled;',
         'const enabled = enableKeyboard || autoEnabled || !!this.frentaniRichiesta;'),
        # L'aspetto di Figma (54:67208): righe, proporzioni 143×83, alta 420 su 1080.
        ("import * as BoxPointer from './boxpointer.js';",
         "import * as BoxPointer from './boxpointer.js';\nimport {disponi} from './frentani/tastiera-logica.js';"),
        ('return JSON.parse(decoder.decode(contents));',
         'return disponi(JSON.parse(decoder.decode(contents)),\n'
         "            InputSourceManager.getInputSourceManager().currentSource?.shortName ?? '');"),
        ('const KEY_SIZE = 2;', 'const KEY_SIZE = 4;'),
        ('this._ratio = relWidth / relHeight;', 'this._ratio = relWidth * 143 / (relHeight * 83);'),
        ('this.height = monitor.height / 3;', 'this.height = Math.round(monitor.height * 420 / 1080);'),
        ('super(actor, 0.5, St.Side.BOTTOM);',
         "super(actor, 0.5, St.Side.BOTTOM);\n        this.box.add_style_class_name('frentani-tastiera-lingue');"),
        ("key = new Key({iconName: 'osk-hide-symbolic', hasAction: true});",
         "key = new Key({label: T_(\'Nascondi\'), hasAction: true});"),
        ("} else if (!this._longPressed && key.action === 'levelSwitch') {",
         "} else if (!this._longPressed && key.action === 'levelSwitch' && !this.frentaniBlocca?.(key)) {"),
        ("            if (key.action || key.keyval)\n                button.keyButton.add_style_class_name('default-key');",
         "            if (key.action || key.keyval)\n                button.keyButton.add_style_class_name('default-key');\n"
         "            if (key.label === T_('Invio'))\n                button.keyButton.add_style_class_name('invio');"),
    ],
    # Cattura (41:1927): frecce sull'area, cartelle e azioni dell'avviso.
    'ui/screenshot.js': [
        ("import * as GrabHelper", "import {azioniAvviso} from './frentani/cattura.js';\nimport * as GrabHelper"),
        ('if (symbol === Clutter.KEY_s || symbol === Clutter.KEY_S) {',
         'if (this.frentaniTasto?.(event))\n            return Clutter.EVENT_STOP;\n\n'
         '        if (symbol === Clutter.KEY_s || symbol === Clutter.KEY_S) {'),
        ("            _('Screenshots'),", "            T_('Schermate'),"),
        ("_('Screencasts'),", "T_('Registrazioni'),"),
        ("""            // Translators: button on the screencast notification.
            notification.addAction(_('Show in Files'), () => {
                const app =
                    Gio.app_info_get_default_for_type('inode/directory', false);

                if (app === null) {
                    // It may be null e.g. in a toolbox without nautilus.
                    log('Error showing in files: no default app set for inode/directory');
                    return;
                }

                app.launch([file], global.create_app_launch_context(0, -1));
            });
""", '            azioniAvviso(notification, file);\n'),
        ("""        // Translators: button on the screenshot notification.
        notification.addAction(_('Show in Files'), () => {
            const app =
                Gio.app_info_get_default_for_type('inode/directory', false);

            if (app === null) {
                // It may be null e.g. in a toolbox without nautilus.
                log('Error showing in files: no default app set for inode/directory');
                return;
            }

            app.launch([file], global.create_app_launch_context(0, -1));
        });
""", """        azioniAvviso(notification, file,
            () => clipboard.set_content(St.ClipboardType.CLIPBOARD, 'image/png', bytes));
"""),
    ],
    # Cambio finestra: icone da 74, miniature con il nome sotto; se sono troppe si scorre.
    'ui/altTab.js': [
        ("import * as SwitcherPopup", "import {vestiFinestra} from './frentani/cambio.js';\nimport {qi} from './frentani/scala.js';\nimport * as SwitcherPopup"),
        ('let iconSize = Main.defaultIconSize;', 'let iconSize = qi(74);'),
        ('iconSize = Main.iconSizes[i];', 'iconSize = qi(74);'),
        ('this._icon.set_size(size * scaleFactor, size * scaleFactor);', 'vestiFinestra(this, mutterWindow);'),
        ('minHeight += labelMin + spacing;\n        natHeight += labelNat + spacing;\n', ''),
        ('labelHeight + themeNode.get_padding(St.Side.BOTTOM);', '0;'),
        ("this._label.set_text(index === -1 ? '' : this.icons[index].label.text);", ''),
    ],
    # Cartella della griglia (42:1832): quattro colonne; le misure in frentani/attivita.js.
    'ui/appDisplay.js': [
        ('columns_per_page: 3,\n            rows_per_page: 3,', 'columns_per_page: 4,\n            rows_per_page: 3,'),
        ('        this._addFolderNameEntry();\n', '        this._addFolderNameEntry();\n        vestiCartella(this);\n'),
        # Dietro la cartella resta il velo chiaro della griglia.
        ('({red: 0, green: 0, blue: 0, alpha: 204})', '({red: 239, green: 234, blue: 220, alpha: 235})'),
        ('({red: 0, green: 0, blue: 0, alpha: 85})', '({red: 239, green: 234, blue: 220, alpha: 128})'),
        ("import * as AppFavorites", "import {vestiCartella} from './frentani/attivita.js';\nimport {qi} from './frentani/scala.js';\nimport * as AppFavorites"),
        # Nei risultati della ricerca l'icona cresce con il nome.
        ("            return new AppIcon(this._appSys.lookup_app(resultMeta['id']), {\n                expandTitleOnHover: false,\n            });",
         "            const trovata = new AppIcon(this._appSys.lookup_app(resultMeta['id']), {\n                expandTitleOnHover: false,\n            });\n"
         "            trovata.icon.setIconSize(qi(64));\n            return trovata;"),
    ],
    # Password errata (42:2192): spostamento di 8 px.
    'misc/animationUtils.js': [('const WIGGLE_OFFSET = 6;', 'const WIGGLE_OFFSET = 8;')],
    # Le nostre Impostazioni possono quello che può quella di GNOME: numeri sugli schermi, tasti da catturare.
    'ui/shellDBus.js': [
        ("            'org.gnome.Settings',", "            'org.gnome.Settings',\n            'org.frentani.Impostazioni',"),
    ],
    # Ubuntu non ha la finestra di GNOME per le reti con pagina di accesso: apre la nostra.
    'ui/status/network.js': [
        ("import * as MessageTray from '../messageTray.js';",
         "import * as MessageTray from '../messageTray.js';\nimport {accediAllaRete} from '../frentani/dialoghi.js';"),
        ('            Gio.AppInfo.launch_default_for_uri(this._checkUri, context);', '            accediAllaRete(this._checkUri, context);'),
        ("_('Sign in to Network')", "T_('Accedi alla rete')"),
    ],
    'ui/backgroundMenu.js': [
        ("import * as PopupMenu from './popupMenu.js';",
         "import * as PopupMenu from './popupMenu.js';\nimport {vestiMenuSfondo} from './frentani/dialoghi.js';"),
        ('        this.actor.hide();', '        this.actor.hide();\n        vestiMenuSfondo(this);'),
    ],
    # Permessi (53:59412): fotocamera, microfono e le altre domande del portale.
    'ui/accessDialog.js': [
        ("import * as CheckBox from './checkBox.js';",
         "import * as CheckBox from './checkBox.js';\nimport {accessoNegato, vestiPermesso} from './frentani/dialoghi.js';"),
        ('''            action: () => this._sendResponse(DialogResponse.OK),
        });''', '''            action: () => this._sendResponse(DialogResponse.OK),
        });
        vestiPermesso(this, options['icon'] ? new Gio.ThemedIcon({name: options['icon']}) : null,
            () => this._sendResponse(DialogResponse.CANCEL));'''),
        ('    _sendResponse(response) {', '''    _sendResponse(response) {
        if (response === DialogResponse.CANCEL)
            accessoNegato();'''),
    ],
    'ui/status/location.js': [
        ("import * as ModalDialog from '../modalDialog.js';",
         "import * as ModalDialog from '../modalDialog.js';\nimport {accessoNegato, vestiPermesso} from '../frentani/dialoghi.js';"),
        ('            new GeolocationDialog(name, reason, this.reqAccuracyLevel);',
         '''            new GeolocationDialog(name, reason, this.reqAccuracyLevel);
        vestiPermesso(this._dialog, this._app.get_icon(), () => this._dialog._onDenyClicked());'''),
        ('    _onDenyClicked() {', '    _onDenyClicked() {\n        accessoNegato();'),
        ("_('Allow location access')", "T_('Usare la tua posizione?')"),
        ("_('The app %s wants to access your location')", "T_('«%s» vuole conoscere la tua posizione.')"),
        ("_('Location access can be changed at any time from the privacy settings')",
         "T_('Puoi cambiarlo in Impostazioni › Privacy.')"),
        ("_('Deny Access')", "T_('Non consentire')"),
        ("_('Grant Access')", "T_('Consenti')"),
    ],
    # Dialoghi della Shell (42:2368, 42:2381, 42:2394, 105:99800, 105:100352): vedi frentani/dialoghi.js.
    'ui/runDialog.js': [
        ("import * as Dialog from './dialog.js';", "import * as Dialog from './dialog.js';\nimport {vestiEsegui} from './frentani/dialoghi.js';"),
        ("const title = _('Run a Command');", "const title = T_('Esegui'), description = T_('Scrivi un comando (Alt+F2).');"),
        ('new Dialog.MessageDialogContent({title})', 'new Dialog.MessageDialogContent({title, description})'),
        ("const defaultDescriptionText = _('Press ESC to close');", "const defaultDescriptionText = '';"),
        ("            this._descriptionLabel.set_text(defaultDescriptionText);\n        });\n",
         "            this._descriptionLabel.set_text(defaultDescriptionText);\n        });\n        vestiEsegui(this);\n"),
    ],
    'ui/components/polkitAgent.js': [
        ("import * as Dialog from '../dialog.js';",
         "import * as Dialog from '../dialog.js';\nimport {nonRiuscita, vestiAutorizzazione} from '../frentani/dialoghi.js';"),
        ("const title = _('Authentication Required');", "const title = T_('Autorizzazione richiesta');"),
        ('        this.contentLayout.add_child(bodyContent);\n',
         '        this.contentLayout.add_child(bodyContent);\n        vestiAutorizzazione(this);\n'),
        ("_('Sorry, that didn’t work. Please try again.')", 'nonRiuscita(this)'),
    ],
    'ui/closeDialog.js': [
        ("import * as Dialog from './dialog.js';", "import * as Dialog from './dialog.js';\nimport {vestiBloccata} from './frentani/dialoghi.js';"),
        ('            default: true,\n', ''),
        ('        global.focus_manager.add_group(this._dialog);\n',
         '        vestiBloccata(this._dialog, this._window);\n        global.focus_manager.add_group(this._dialog);\n'),
    ],
    'ui/audioDeviceSelection.js': [
        ("import * as Dialog from './dialog.js';", "import * as Dialog from './dialog.js';\nimport {vestiAudio} from './frentani/dialoghi.js';"),
        ("title: _('Select Audio Device'),",
         "title: T_('Seleziona dispositivo audio'),\n            description: T_('Hai collegato un jack. Che cosa c’è all’altro capo del cavo?'),"),
        ("            throw new Error('Too few devices for a selection');\n",
         "            throw new Error('Too few devices for a selection');\n        vestiAudio(this);\n"),
    ],
    'ui/switchMonitor.js': [
        ("import * as SwitcherPopup from './switcherPopup.js';",
         "import * as SwitcherPopup from './switcherPopup.js';\nimport {vestiCambioSchermo} from './frentani/dialoghi.js';"),
        ('        this._switcherList = new SwitchMonitorSwitcher(items);\n',
         '        this._switcherList = new SwitchMonitorSwitcher(items);\n        vestiCambioSchermo(this._switcherList);\n'),
    ],
    'ui/inhibitShortcutsDialog.js': [
        ("['org.gnome.Settings.desktop']", "['org.gnome.Settings.desktop', 'org.frentani.Impostazioni.desktop']"),
    ],
}


def ritocca(sorgente, vecchio, nuovo):
    if sorgente.count(vecchio) != 1:
        raise ShellCambiata(f'riga da ritoccare non trovata: {vecchio}')
    return sorgente.replace(vecchio, nuovo)


# Solo testi, misure e colori: se un aggiornamento li cambia resta quello di GNOME, il desktop parte lo stesso.
# La verifica settimanale li segnala comunque.
ESTETICI = {
    'const BLUR_BRIGHTNESS = 0.65;', 'const BLUR_RADIUS = 90;', 'const WIGGLE_OFFSET = 6;', 'const KEY_SIZE = 2;',
    'this._ratio = relWidth / relHeight;', 'this.height = monitor.height / 3;',
    "key = new Key({iconName: 'osk-hide-symbolic', hasAction: true});",
    "            _('Screenshots'),", "_('Screencasts'),", "_('Sign in to Network')",
    '({red: 0, green: 0, blue: 0, alpha: 204})', '({red: 0, green: 0, blue: 0, alpha: 85})',
    "_('Allow location access')", "_('The app %s wants to access your location')",
    "_('Location access can be changed at any time from the privacy settings')",
    "_('Deny Access')", "_('Grant Access')", "const title = _('Authentication Required');",
}


def applica(sorgente, cambi):
    for vecchio, nuovo in cambi:
        try:
            sorgente = ritocca(sorgente, vecchio, nuovo)
        except ShellCambiata as errore:
            if vecchio not in ESTETICI:
                raise
            print(repr(errore), file=sys.stderr)
    return sorgente


# Ritocchi alle estensioni di Ubuntu: si lavora su una copia in share/.
POPUP = "await import('./tilingPopup.js')"
NOSTRO = "await import('./frentani.js')"
RITOCCHI_ESTENSIONI = {
    'tiling-assistant@ubuntu.com': {
        'src/extension/tilingWindowManager.js': [
            (POPUP, NOSTRO),
            # Massimizzata in verticale la finestra ignora la distanza dai bordi.
            ('const verticalMaximize = !maximize &&',
             "const distanza = Util.getScaledGap('single-screen-gap', monitor) ||\n"
             '            Util.useIndividualGaps(monitor);\n'
             '        const verticalMaximize = !distanza && !maximize &&'),
            ('const horizontalMaximize = !maximize &&',
             'const horizontalMaximize = !distanza && !maximize &&'),
        ],
        'src/extension/layoutsManager.js': [(POPUP, NOSTRO)],
        'src/extension/tileEditingMode.js': [(POPUP, NOSTRO)],
        'extension.js': [
            ('        this._altTabOverride = new AltTabOverride();\n',
             '        this._altTabOverride = new AltTabOverride();\n'
             "        const frentani = await import('./src/extension/frentani.js');\n"
             '        this._frentani = new frentani.Affiancamento();\n'),
            ('    disable() {\n        // Save tiled',
             '    disable() {\n        this._frentani?.destroy();\n'
             '        this._frentani = null;\n        // Save tiled'),
        ],
    },
    'ding@rastersoft.com': {
        # Griglia di Figma: celle da 116, prima icona a x 40 e y 56.
        'app/desktopGrid.js': [
            ('var elementSpacing = 2;',
             'var elementSpacing = 6;\nconst CELLA = 116;\n'
             '// Quanto è più grande del nostro il carattere scelto dall’utente: le celle crescono con le etichette.\n'
             'const cresciuto = () => imports.menuFrentani.testo() - 1;'),
            ('        this._maxColumns = Math.floor(this._width / '
             '(Prefs.get_desired_width() + 4 * elementSpacing));\n'
             '        this._maxRows =  Math.floor(this._height / '
             '(Prefs.get_desired_height() + 4 * elementSpacing));\n',
             '        const cella = CELLA + Prefs.get_desired_width() - 120 + Math.round(88 * cresciuto());\n'
             '        const altezza = CELLA + Prefs.get_desired_height() - 106 + Math.round(30 * cresciuto());\n'
             '        this._marginLeft += 34;\n'
             '        this._marginTop += 16;\n'
             '        this._maxColumns = Math.floor((this._width - 34) / cella);\n'
             '        this._maxRows = Math.floor((this._height - 16) / altezza);\n'
             '        this._marginRight += this._width - 34 - this._maxColumns * cella;\n'
             '        this._marginBottom += this._height - 16 - this._maxRows * altezza;\n'
             '        this._width = this._maxColumns * cella;\n'
             '        this._height = this._maxRows * altezza;\n'),
            ('Gdk.DragAction.MOVE | Gdk.DragAction.COPY | Gdk.DragAction.DEFAULT);',
             'Gdk.DragAction.MOVE | Gdk.DragAction.COPY | Gdk.DragAction.ASK | Gdk.DragAction.DEFAULT);'),
            ('Gdk.drag_status(context, Gdk.DragAction.MOVE, time);',
             'Gdk.drag_status(context, DesktopIconsUtil.getModifiersInDnD(context, Gdk.ModifierType.MOD1_MASK)\n'
             '                    ? Gdk.DragAction.ASK : Gdk.DragAction.MOVE, time);'),
        ],
        'app/desktopIconItem.js': [
            # Il riquadro di scelta è 104×104: etichetta da 96 e 4 px per lato.
            ('this.container.set_size_request(width, height);',
             'this.container.set_size_request(width - 4, height - 1);'),
            ('this._label.margin_start = margin;', 'this._label.margin_start = 4;'),
            ('this._label.margin_end = margin;', 'this._label.margin_end = 4;'),
            ('Gdk.DragAction.MOVE | Gdk.DragAction.COPY);',
             'Gdk.DragAction.MOVE | Gdk.DragAction.COPY | Gdk.DragAction.ASK);'),
            ('Gdk.drag_status(context, Gdk.DragAction.MOVE, time);',
             'Gdk.drag_status(context, DesktopIconsUtil.getModifiersInDnD(context, Gdk.ModifierType.MOD1_MASK)\n'
             '                    ? Gdk.DragAction.ASK : Gdk.DragAction.MOVE, time);'),
        ],
        'app/desktopManager.js': [
            # Senza modelli la voce resta, spenta, come chiedono le specifiche.
            ('            this._newDocumentItem.hide();',
             "            this._newDocumentItem.set_sensitive(false);\n"
             "            this._newDocumentItem.set_tooltip_text(imports.menuFrentani.T_('Nessun modello'));"),
            ('            this._newDocumentItem.set_submenu(templates);',
             '            this._newDocumentItem.set_sensitive(true);\n'
             '            this._newDocumentItem.set_tooltip_text(null);\n'
             '            this._newDocumentItem.set_submenu(templates);'),
            # Il nostro stile deve vincere sul colore di selezione del tema.
            ('Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION);\n        cssProvider = undefined;',
             'Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1);\n        cssProvider = undefined;\n'
             '        // Carattere nuovo: la griglia si rifà come quando cambia la grandezza delle icone.\n'
             "        for (const nome of ['gtk-font-name', 'gtk-xft-dpi'])\n"
             "            Gtk.Settings.get_default().connect(`notify::${nome}`,\n"
             "                () => Prefs.desktopSettings.emit('changed::icon-size', 'icon-size'));"),
            ('        this._menu.show_all();\n    }\n\n    _selectAll() {',
             '        this._menu.show_all();\n'
             '        imports.menuFrentani.riordina(this);\n    }\n\n    _selectAll() {'),
            # Cartella nuova: il nome si chiede prima, come in Figma, e si può annullare.
            ("        const baseName = suggestedName ? suggestedName :  _('New Folder');",
             '        if (!suggestedName && opts.rename) {\n'
             "            imports.operazioniFrentani.chiedi('cartella', [this._desktopDir.get_uri()], position.join(','));\n"
             '            return null;\n        }\n'
             "        const baseName = suggestedName ? suggestedName :  _('New Folder');"),
            ("        DBusUtils.extensionControl.activate_action('doCut', this._getClipboardText());",
             '        const tagliati = this._getClipboardText();\n'
             "        DBusUtils.extensionControl.activate_action('doCut', tagliati);\n"
             '        if (tagliati.n_children())\n'
             '            imports.operazioniFrentani.tagliati(tagliati.deepUnpack(),\n'
             "                () => DBusUtils.extensionControl.activate_action('doCopy', tagliati));"),
            ('                this.clearFileCoordinates(fileList, [xDestination, yDestination]);\n',
             '                this.clearFileCoordinates(fileList, [xDestination, yDestination]);\n'
             '                if (context.get_selected_action() === Gdk.DragAction.ASK) {\n'
             '                    imports.menuFrentani.chiediCosaFare(fileList, this._desktopDir.get_uri());\n'
             '                    Gtk.drag_finish(context, true, false, Gtk.get_current_event_time());\n'
             '                    break;\n                }\n'),
        ],
        # I file li sposta, rinomina e cestina la nostra app File.
        'app/dbusUtils.js': [
            ('    extensionControl = Gio.DBusActionGroup.get(',
             '    imports.operazioniFrentani.sostituisci(RemoteFileOperations);\n\n'
             '    extensionControl = Gio.DBusActionGroup.get('),
        ],
        'app/fileItemMenu.js': [
            ('        this._currentFileItem = fileItem;\n\n        let selectedItemsNum',
             '        this._currentFileItem = fileItem;\n'
             '        if (imports.menuFrentani.menuFile(this, fileItem, event, atWidget))\n            return;\n\n'
             '        let selectedItemsNum'),
        ],
        'app/askRenamePopup.js': [
            ('        contentBox.show_all();\n',
             '        imports.menuFrentani.vestiRinomina(this, contentBox, label);\n        contentBox.show_all();\n'),
            ('            this._button.sensitive = true;\n        }\n',
             '            this._button.sensitive = true;\n        }\n        imports.menuFrentani.controllaNome(this);\n'),
        ],
        # Con Alt si chiede che cosa fare: l'estensione conosceva solo Sposta e Copia.
        'app/fileItem.js': [
            ('Gdk.DragAction.MOVE | Gdk.DragAction.COPY | Gdk.DragAction.DEFAULT);',
             'Gdk.DragAction.MOVE | Gdk.DragAction.COPY | Gdk.DragAction.ASK | Gdk.DragAction.DEFAULT);'),
            ('                        if (this._fileExtra != Enums.FileType.USER_DIRECTORY_TRASH) {\n',
             '                        if (this._fileExtra != Enums.FileType.USER_DIRECTORY_TRASH) {\n'
             '                            if (context.get_selected_action() === Gdk.DragAction.ASK) {\n'
             '                                imports.menuFrentani.chiediCosaFare(fileList, this._file.get_uri());\n'
             '                                Gtk.drag_finish(context, true, false, time);\n'
             '                                return;\n                            }\n'),
        ],
    },
}


def estensioni(uscita):
    for nome, ritocchi in RITOCCHI_ESTENSIONI.items():
        copia = uscita / 'share/gnome-shell/extensions' / nome
        shutil.copytree(ESTENSIONI / nome, copia)
        for file, modifiche in ritocchi.items():
            testo = (copia / file).read_text()
            for vecchio, nuovo in modifiche:
                testo = ritocca(testo, vecchio, nuovo)
            (copia / file).write_text(testo)
        aggiunte = RADICE / 'estensioni' / nome
        for file in (f for f in aggiunte.rglob('*') if f.is_file()):
            destinazione = copia / file.relative_to(aggiunte)
            if file.suffix == '.css':
                destinazione.write_text(destinazione.read_text() + '\n/* FRENTANI */\n'
                                        + file.read_text())
            else:
                shutil.copy(file, destinazione)


def originale(nome):
    return subprocess.run(
        ['gresource', 'extract', LIBSHELL, f'/org/gnome/shell/{nome}'],
        check=True, capture_output=True, text=True).stdout


def riempi(sorgente, larghezza, altezza, destinazione):
    """Come il riempimento FILL di Figma: copre il riquadro e taglia al centro."""
    with Image.open(sorgente) as immagine:
        ImageOps.fit(immagine.convert('RGB'), (larghezza, altezza),
                     Image.Resampling.LANCZOS).save(destinazione, quality=95)


def immagini(cartella):
    cartella.mkdir(parents=True)
    texture = PROGETTO / 'Texture'
    riempi(texture / 'Texture legno scuro bordo scrivania 1.png', 3840, 64,
           cartella / 'barra.png')
    # Il legno sotto la Libreria: stessa essenza del suo scaffale, a tutto schermo.
    riempi(texture / 'Texture legno scuro bordo scrivania 1.png', 1920, 1080,
           cartella / 'legno.jpg')
    riempi(texture / 'Texture scrivania arancione.jpg', 3840, 2160,
           cartella / 'sfondo.jpg')
    shutil.copytree(PROGETTO / 'Icone/app', cartella / 'app')
    riempi(texture / 'Texture metallo nero opaco.png', 557, 900, cartella / 'metallo.png')
    riempi(texture / 'Texture metallo nero opaco.png', 800, 960, cartella / 'metallo-grande.png')
    metallo_dialogo(cartella)
    # Il lato maggiore, al triplo di come si vede: la Shell le decodifica alla prima apertura, e grandi la rallentano.
    for nome, lato in {'levetta-su': 132, 'levetta-centrale': 132, 'levetta-giu': 132, 'accensione': 162, 'jack': 150,
                       'tasto-muto': 165, 'rotella': 498, 'rotella-anello': 498, 'scala-volume': 642,
                       'scala-mixer': 528}.items():
        foto = Image.open(PROGETTO / f'Specifiche/risorse/{nome}.png')
        foto.thumbnail((lato, lato), Image.Resampling.LANCZOS)
        foto.save(cartella / f'{nome}.png')


NOMI_EMOJI = '/usr/share/ibus/dicts/emoji-it.dict'
# Le emoji disegnate in Figma aprono ogni categoria; dopo vengono le altre del sistema.
EMOJI = {
    'Faccine': ('Smileys & Emotion', '😀😃😄😁😆😅😂🙂😉😊😇🥰😍😘😋😛😜🤓😎🥳😏😔😢😭😡🤔😴🤖'),
    'Persone': ('People & Body', '👋🤚✋👌✌🤞👈👉👆👇👍👎✊👊👏🙌🙏💪👀🧠👶🧒🧑🧓👩👨🚶🏃'),
    'Natura': ('Animals & Nature', '🌿🌱🌲🌳🌵🌷🌻🌞🌙⭐🔥💧🌈⛄🐶🐱🐭🦊🐻🐼🐸🐵🐔🐧🐦🦋🐝🐢'),
    'Cibo': ('Food & Drink', '🍎🍐🍊🍋🍌🍉🍇🍓🍒🍑🥝🍅🥑🥕🌽🍞🧀🍕🍝🍜🍣🍦🍰🍫☕🍵🍷🍺'),
    'Attività': ('Activities', '⚽🏀🏈⚾🎾🏐🎱🏓🏸⛳🎣🎿🏆🥇🎮🎲🧩🎨🎭🎤🎧🎸🎹🎺🎻🎬'),
    'Viaggi': ('Travel & Places', '🚗🚕🚌🚓🚑🚒🚜🛵🚲🚂🚆🚇✈🚀🚁⛵🚢🗺🏔🌋🏖🏠🏢🏰⛺🌉'),
    'Oggetti': ('Objects', '💡🔦📱💻⌨🖨📷📺📻⏰🔋🔌🔧🔨✂📌📎✏📚📦✉🔑🔒🎁'),
    'Simboli': ('Symbols', '❤🧡💛💚💙💜🖤🤍✅❌❓❗➕➖➗♻⚠🔴🟠🟡🟢🔵🔺🔷'),
    'Bandiere': ('Flags', '🏁🚩🎌🏴🏳'),
}
BANDIERE = ('🇮🇹', '🇫🇷', '🇩🇪', '🇪🇸', '🇬🇧', '🇯🇵', '🇧🇷')
TONI = '🏻🏼🏽🏾🏿'


def emoji():
    """{categoria: [[emoji, nome, parole per la ricerca, [cinque toni della pelle]]]}, dai dati del sistema."""
    import gi
    gi.require_version('IBus', '1.0')
    from gi.repository import IBus

    def nuda(segno):
        return segno.replace('\ufe0f', '')
    # IBus le dà nell'ordine di Unicode, prima la forma a colori (❤️) e poi quella nuda (❤).
    tutte = IBus.EmojiData.load(NOMI_EMOJI)
    note = {nuda(e.get_emoji()) for e in tutte}
    voci = {}
    for dati in tutte:
        segno = nuda(dati.get_emoji())
        if segno in voci or any(tono in segno for tono in TONI):
            continue
        toni = [segno[0] + tono + segno[1:] for tono in TONI]
        voci[segno] = (dati.get_category(), [dati.get_emoji(), dati.get_description(), ' '.join(dati.get_annotations()),
                                             toni if note.issuperset(toni) else []])
    scelte = {categoria: [*prime, *(BANDIERE if categoria == 'Bandiere' else ())]
              for categoria, (_, prime) in EMOJI.items()}
    gia = {segno for prime in scelte.values() for segno in prime}
    return {categoria: [voci[s][1] for s in scelte[categoria]]
            + [voce for s, (sua, voce) in voci.items() if sua == EMOJI[categoria][0] and s not in gia]
            for categoria in EMOJI}


# St non ritaglia gli sfondi: per i dialoghi gli angoli a 21 stanno nell'immagine.
def metallo_dialogo(cartella):
    grande = (460 * 4, 207 * 4)
    forma = Image.new('L', grande, 0)
    ImageDraw.Draw(forma).rounded_rectangle((0, 0, grande[0] - 1, grande[1] - 1), 84, fill=255)
    metallo = Image.open(cartella / 'metallo.png').convert('RGBA').crop((0, 0, 460, 207))
    metallo.putalpha(forma.resize((460, 207), Image.LANCZOS))
    metallo.save(cartella / 'metallo-dialogo.png')


CARTELLE_APP = [Path('/var/lib/snapd/desktop/applications'), Path('/usr/share/applications')]


def costruisci(uscita):
    uscita = Path(uscita)
    overlay = uscita / 'overlay'
    shutil.rmtree(uscita, ignore_errors=True)
    shutil.copytree(RADICE / 'shell/js', overlay)
    (overlay / 'ui/main.js').write_text(aggancia(originale('ui/main.js')))
    for nome, cambi in RITOCCHI.items():
        sorgente = applica(originale(nome), cambi)
        (overlay / nome).parent.mkdir(parents=True, exist_ok=True)
        if 'T_(' in sorgente:
            su = '../' * (len(Path(nome).parts) - 2)
            sorgente = f"import {{_ as T_}} from './{su}frentani/testi.js';\n" + sorgente
        (overlay / nome).write_text(sorgente)
    shutil.copytree(RADICE / 'shell/data', uscita / 'share/gnome-shell')
    schemi = shutil.copytree(RADICE / 'schemi', uscita / 'share/glib-2.0/schemas')
    subprocess.run(['glib-compile-schemas', '--strict', str(schemi)], check=True)
    immagini(overlay / 'ui/frentani/immagini')
    (overlay / 'ui/frentani/emoji.json').write_text(json.dumps(emoji(), ensure_ascii=False))
    icone.genera_tema(PROGETTO / 'Icone', uscita / 'share/icons')
    icone.sostituisci_percorsi(CARTELLE_APP, uscita / 'share/applications')
    applicazioni(uscita)
    estensioni(uscita)
    traduzioni.compila(uscita / 'share/locale')


VOCE = """[Desktop Entry]
Type=Application
Name={nome}
Comment={spiega}
Exec={exec}
Icon={icona}
Categories={categorie}
StartupWMClass={ident}
{altro}"""

def N_(testo):
    """Segna un testo per il catalogo: la traduzione la scrive tradotta() nella voce."""
    return testo


def tradotta(voce):
    """Name e Comment in inglese, che vale per tutti, e accanto quelli in italiano."""
    inglese = traduzioni.leggi_po(traduzioni.PO / 'en.po')
    return re.sub(r'(?m)^(Name|Comment)=(.*)$', lambda m: (
        f'{m[1]}={inglese[m[2]]}\n{m[1]}[it]={m[2]}' if inglese.get(m[2]) else m[0]), voce)


# modulo: (ident, nome, spiegazione, icona, argomenti, categorie, altre righe)
APP = {
    'giradischi': ('org.frentani.Giradischi', N_('Giradischi'), N_('Comanda la musica e i video in riproduzione'),
                   str(PROGETTO / 'Icone/app/giradischi.svg'), '', 'AudioVideo;Audio;', ''),
    'gestore_file': ('org.frentani.File', N_('File'), N_('Apri e metti in ordine file e cartelle'), 'org.frentani.File', ' %U',
                     'GNOME;GTK;Utility;Core;FileManager;',
                     # Dal bus: se File è già acceso si apre subito, senza far partire un altro Python.
                     'DBusActivatable=true\nMimeType=inode/directory;\nKeywords=cartelle;disco;documenti;files;folder;\n'),
    'risorse': ('org.frentani.Risorse', N_('Risorse'), N_('Processore, memoria, dischi e app in funzione'), 'org.frentani.Risorse', '',
                'GNOME;GTK;System;Monitor;', 'Keywords=cpu;ram;memoria;processi;monitor;\n'),
    'impostazioni': ('org.frentani.Impostazioni', N_('Impostazioni'), N_('Regola il computer e il desktop'), 'org.frentani.Impostazioni',
                     '', 'GNOME;GTK;Settings;', 'Keywords=preferenze;opzioni;settings;rete;schermo;\n'),
    'accesso_rete': ('org.frentani.AccessoRete', N_('Accesso alla rete'), N_('Entra nelle reti che chiedono di accedere'),
                     str(PROGETTO / 'Icone/app/connessioni-rete.svg'), ' %u', 'GNOME;GTK;Network;', 'NoDisplay=true\n'),
    'libreria': ('org.frentani.Libreria', N_('Libreria'), N_('I tuoi giochi su uno scaffale'), 'org.frentani.Libreria', '',
                 'GNOME;GTK;Game;', 'Keywords=giochi;steam;lutris;heroic;games;\n'),
}
# Restano installate: servono per quello che le nostre non fanno.
RINOMINA = {'org.gnome.Nautilus': N_('File (GNOME)'), 'org.gnome.Settings': N_('Impostazioni (GNOME)'),
            'net.nokyan.Resources': N_('Risorse (originale)')}


def applicazioni(uscita):
    """Le app nostre: codice, tema, voci nel menu. E le voci di GNOME che devono cambiare."""
    apps = uscita / 'apps'
    shutil.copytree(RADICE / 'apps', apps, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(RADICE / 'tema', uscita / 'tema')
    voci = uscita / 'share/applications'
    voci.mkdir(parents=True, exist_ok=True)

    def avvio(modulo):
        return f'env PYTHONPATH="{apps}" python3 -m {modulo}'
    for modulo, (ident, nome, spiega, icona, argomenti, categorie, altro) in APP.items():
        (voci / f'{ident}.desktop').write_text(tradotta(VOCE.format(
            nome=nome, spiega=spiega, exec=avvio(modulo) + argomenti, icona=icona, categorie=categorie, ident=ident,
            altro=altro)))
    # «Mostra nella cartella» delle altre app: nel profilo Frentani risponde il nostro File, non Nautilus.
    servizi = uscita / 'share/dbus-1/services'
    servizi.mkdir(parents=True, exist_ok=True)
    for nome in ('org.freedesktop.FileManager1', 'org.frentani.File'):  # Il secondo per il cestino del dock.
        (servizi / f'{nome}.service').write_text(
            f'[D-BUS Service]\nName={nome}\nExec=/usr/bin/{avvio("gestore_file")} --gapplication-service\n')
    for cartella in CARTELLE_APP:
        # Il menu rapido, la scrivania e la Shell aprono le pagine da queste voci.
        for pannello in cartella.glob('gnome-*-panel.desktop'):
            testo = pannello.read_text()
            if 'Exec=gnome-control-center ' in testo:
                (voci / pannello.name).write_text(
                    testo.replace('Exec=gnome-control-center ', f'Exec={avvio("impostazioni")} '))
        for ident, nome in RINOMINA.items():
            originale = voci / f'{ident}.desktop'
            originale = originale if originale.is_file() else cartella / originale.name
            if originale.is_file():
                # Le traduzioni del nome di GNOME coprirebbero il nostro.
                testo = re.sub(r'(?m)^Name\[[^]]*\]=.*\n', '', originale.read_text().split('\n[Desktop Action')[0])
                testo = tradotta(re.sub(r'(?m)^Name=.*$', f'Name={nome}', testo, count=1))
                resto = originale.read_text()[len(originale.read_text().split('\n[Desktop Action')[0]):]
                (voci / originale.name).write_text(testo + resto)


def verifica():
    """I punti di GNOME e delle estensioni che non si trovano più, tutti, senza costruire nulla."""
    saltati = []

    def prova(dove, passo, *argomenti):
        try:
            return passo(*argomenti)
        except (ShellCambiata, OSError, subprocess.CalledProcessError) as errore:
            saltati.append(f'{dove}: {errore}')

    prova('ui/main.js', lambda: aggancia(originale('ui/main.js')))
    da_leggere = [(nome, originale, nome, cambi) for nome, cambi in RITOCCHI.items()]
    da_leggere += [(f'{nome}/{file}', lambda f: (ESTENSIONI / f).read_text(), f'{nome}/{file}', cambi)
                   for nome, ritocchi in RITOCCHI_ESTENSIONI.items() for file, cambi in ritocchi.items()]
    for dove, leggi, nome, cambi in da_leggere:
        sorgente = prova(dove, leggi, nome)
        for vecchio, nuovo in cambi if sorgente is not None else []:
            prova(dove, ritocca, sorgente, vecchio, nuovo)
    return saltati


if __name__ == '__main__':
    if sys.argv[1:] == ['--verifica']:
        saltati = verifica()
        print('\n'.join(saltati) or 'ok')
        sys.exit(bool(saltati))
    costruisci(sys.argv[1] if len(sys.argv) > 1 else RADICE / 'build')
