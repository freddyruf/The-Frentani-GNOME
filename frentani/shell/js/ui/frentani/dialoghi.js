// I dialoghi della Shell (42:2368 e seguenti): restano quelli di GNOME, qui cambiano testi,
// ordine dei pulsanti e ciò che manca. L'aspetto sta in stile.css.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import Polkit from 'gi://Polkit';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Dialog from '../dialog.js';
import {InhibitShortcutsDialog} from '../inhibitShortcutsDialog.js';
import {KbdA11yDialog} from '../kbdA11yDialog.js';
import * as Main from '../main.js';
import * as MessageTray from '../messageTray.js';
import * as ModalDialog from '../modalDialog.js';
import {trySpawnCommandLine} from '../../misc/util.js';
import {PopupSeparatorMenuItem} from '../popupMenu.js';
import {WelcomeDialog} from '../welcomeDialog.js';
import {WindowMenu} from '../windowMenu.js';
import {scorciatoia, vestiMenu, voceConIcona} from './menu-barra.js';
import {qi} from './scala.js';
import {_, formato} from './testi.js';

const pulsanti = dialogo => (dialogo.dialogLayout ?? dialogo).buttonLayout;

function aCapo(etichetta) {
    etichetta.clutter_text.set({ellipsize: Pango.EllipsizeMode.NONE, line_wrap: true});
    return etichetta;
}

/* Esegui: gli mancano i pulsanti. Invio, cronologia e Tab li ha già. */
export function vestiEsegui(dialogo) {
    dialogo.addButton({label: _('Annulla'), action: () => dialogo.close()});
    const esegui = dialogo.addButton({
        label: _('Esegui'),
        action: () => {
            dialogo.popModal();
            dialogo._run(dialogo._entryText.get_text(), false);
            if (!dialogo._commandError || !dialogo.pushModal())
                dialogo.close();
        },
    });
    const aggiorna = () => (esegui.reactive = esegui.can_focus = !!dialogo._entryText.get_text().trim());
    dialogo._entryText.connect('text-changed', aggiorna);
    aggiorna();
}

/* Autorizzazione: chi è l'amministratore, quante volte si è provato, che cosa si chiede. */
export function vestiAutorizzazione(dialogo) {
    dialogo._userAvatar.get_parent().orientation = Clutter.Orientation.HORIZONTAL;
    dialogo._userLabel.y_align = Clutter.ActorAlign.CENTER;
    const dettagli = aCapo(new St.Label({style_class: 'frentani-dettagli', visible: false, text: dialogo.actionId}));
    const tasto = new St.Button({
        style_class: 'frentani-dettagli-tasto', label: _('Dettagli'), can_focus: true, toggle_mode: true,
        x_align: Clutter.ActorAlign.START,
    });
    tasto.connect('clicked', () => (dettagli.visible = tasto.checked));
    dialogo.contentLayout.add_child(tasto);
    dialogo.contentLayout.add_child(dettagli);
    Polkit.Authority.get_async(null, (_o, esito) => {
        const autorita = Polkit.Authority.get_finish(esito);
        autorita.enumerate_actions(null, (_a, r) => {
            const azione = autorita.enumerate_actions_finish(r).find(a => a.get_action_id() === dialogo.actionId);
            if (azione && dialogo.state !== ModalDialog.State.CLOSED) {
                dettagli.text = [azione.get_description(), azione.get_vendor_name() && formato(_('Fornita da {}'), azione.get_vendor_name()),
                    dialogo.actionId].filter(riga => riga).join('\n');
            }
        });
    });
}

export function nonRiuscita(dialogo) {
    dialogo._frentaniProve = (dialogo._frentaniProve ?? 0) + 1;
    return formato(_('Password non corretta, riprova.{}'), dialogo._frentaniProve > 1 ? formato(_(' Tentativi: {}.'), dialogo._frentaniProve) : '');
}

/* App bloccata: Attendi è la scelta di partenza, chiudere fa perdere il lavoro. */
export function vestiBloccata(dialogo, finestra) {
    const nome = Shell.WindowTracker.get_default().get_window_app(finestra)?.get_name() ?? finestra.title;
    const [contenuto] = dialogo.contentLayout.get_children();
    contenuto.title = _('L’app non risponde');
    contenuto.description = formato(_('«{}» può essere chiusa oppure puoi attendere.'), nome);
    const [chiudi, attendi] = pulsanti(dialogo).get_children();
    chiudi.label = _('Forza chiusura');
    pulsanti(dialogo).set_child_above_sibling(chiudi, attendi);
    dialogo._setInitialKeyFocus(attendi);
}

export function vestiAudio(dialogo) {
    const [annulla, impostazioni] = pulsanti(dialogo).get_children();
    if (impostazioni)
        pulsanti(dialogo).set_child_above_sibling(annulla, impostazioni);
    dialogo.setInitialKeyFocus(dialogo._selectionBox.get_first_child());
}

export function vestiCambioSchermo(elenco) {
    elenco.add_style_class_name('frentani-cambio-schermo');
    for (const casella of elenco._items)
        casella.child.add_child(new St.Widget({style_class: 'frentani-barra-rossa', x_align: Clutter.ActorAlign.CENTER}));
}

const TASTI = {
    lenti: [_('Hai tenuto premuto Maiusc per otto secondi.'), _('dei tasti lenti')],
    permanenti: [_('Hai premuto Maiusc cinque volte di seguito.'), _('dei tasti permanenti')],
};

function mostraTasti(impostazioni, attivi, quale) {
    const chiave = quale === 'lenti' ? 'slowkeys-enable' : 'stickykeys-enable';
    const [gesto, nome] = TASTI[quale];
    const dialogo = new ModalDialog.ModalDialog();
    dialogo.contentLayout.add_child(new Dialog.MessageDialogContent({
        title: formato(_('Tasti {} {}'), quale, attivi ? 'attivati' : 'disattivati'),
        description: attivi || quale === 'lenti'
            ? formato(_('{} È la scorciatoia {}, che cambia il modo in cui funziona la tastiera.'), gesto, nome)
            : _('Hai premuto due tasti insieme, oppure Maiusc cinque volte di seguito. Così i tasti permanenti si spengono.'),
    }));
    const scegli = valore => () => {
        impostazioni.set_boolean(chiave, valore);
        dialogo.close();
    };
    // Esc torna a com'era prima del gesto fatto per sbaglio.
    dialogo.addButton({label: attivi ? _('Disattiva') : _('Riattiva'), action: scegli(!attivi), key: Clutter.KEY_Escape});
    dialogo.addButton({label: attivi ? _('Lascia attivi') : _('Lascia disattivati'), action: scegli(attivi), default: true});
    dialogo.open();
}

// Voce di GNOME → testo nostro e la scorciatoia vera, se c'è.
const VOCI = {
    'Take Screenshot': [_('Cattura schermata'), 'screenshot-window'],
    'Hide': [_('Riduci'), 'minimize'],
    'Maximize': [_('Ingrandisci'), 'maximize'],
    'Restore': [_('Ripristina'), 'unmaximize'],
    'Move': [_('Sposta'), 'begin-move'],
    'Resize': [_('Ridimensiona'), 'begin-resize'],
    'Always on Top': [_('Sempre in primo piano'), 'always-on-top'],
    'Always on Visible Workspace': [_('Sempre sull’area visibile'), 'toggle-on-all-workspaces'],
    'Move to Workspace Left': [_('Sposta nell’area a sinistra'), 'move-to-workspace-left'],
    'Move to Workspace Right': [_('Sposta nell’area a destra'), 'move-to-workspace-right'],
    'Move to Workspace Up': [_('Sposta nell’area sopra'), 'move-to-workspace-up'],
    'Move to Workspace Down': [_('Sposta nell’area sotto'), 'move-to-workspace-down'],
    'Move to Monitor Left': [_('Sposta sullo schermo a sinistra'), 'move-to-monitor-left'],
    'Move to Monitor Right': [_('Sposta sullo schermo a destra'), 'move-to-monitor-right'],
    'Move to Monitor Up': [_('Sposta sullo schermo sopra'), 'move-to-monitor-up'],
    'Move to Monitor Down': [_('Sposta sullo schermo sotto'), 'move-to-monitor-down'],
    'Close': [_('Chiudi'), 'close'],
};
const SEGNI = {
    Shift: _('Maiusc'), Control: _('Ctrl'), Primary: _('Ctrl'), Escape: _('Esc'), Print: _('Stamp'), space: _('Spazio'),
    Page_Up: '⇞', Page_Down: '⇟', Up: '↑', Down: '↓', Left: '←', Right: '→',
};

/* «<Shift><Super>Page_Down» → «Maiusc+Super+⇟». */
function tasti(comando) {
    const grezzi = Meta.prefs_get_keybinding_label(comando) || (comando === 'maximize' ? ingrandisci() : '');
    return grezzi.replace(/[<>]/g, '+').split('+').filter(t => t)
        .map(t => SEGNI[t] ?? (t.length === 1 ? t.toUpperCase() : t)).join('+');
}

// Super+↑ lo prende l'affiancamento.
function ingrandisci() {
    return Main.extensionManager.lookup('tiling-assistant@ubuntu.com')?.stateObj?.getSettings().get_strv('tile-maximize')[0] ?? '';
}

function vestiMenuFinestra(menu) {
    vestiMenu(menu);
    menu.box.add_style_class_name('frentani-menu-finestra');
    const voci = menu._getMenuItems();
    const nostre = new Map(Object.entries(VOCI).map(([loro, nostra]) =>
        [loro === 'Take Screenshot' ? C_('window-menu', loro) : globalThis._(loro), nostra]));
    for (const voce of voci) {
        const [testo, comando] = nostre.get(voce.label?.text) ?? [];
        if (!testo)
            continue;
        voce.label.text = testo;
        const scritti = tasti(comando);
        if (scritti)
            scorciatoia(voce, scritti);
    }
    // La cattura sta in fondo, prima di Chiudi.
    menu.moveMenuItem(voci[0], voci.length - 2);
}

/* Il menu dello sfondo quando le icone della scrivania sono spente. */
export function vestiMenuSfondo(menu) {
    menu.removeAll();
    menu.box.add_style_class_name('frentani-menu-barra');
    const apri = ident => Shell.AppSystem.get_default().lookup_app(ident)?.activate();
    const voce = (nome, icona, azione) => voceConIcona(menu.addAction(nome, azione), icona);
    if (GLib.find_program_in_path('xdg-terminal-exec')) {
        voce(_('Terminale'), 'utilities-terminal-symbolic', () => trySpawnCommandLine('xdg-terminal-exec'));
        menu.addMenuItem(new PopupSeparatorMenuItem());
    }
    voce(_('Cambia sfondo…'), 'preferences-desktop-wallpaper-symbolic', () => apri('gnome-background-panel.desktop'));
    voce(_('Impostazioni schermo…'), 'display-brightness-symbolic', () => apri('gnome-display-panel.desktop'));
    voce(_('Impostazioni'), 'preferences-system-symbolic', () => apri('org.frentani.Impostazioni.desktop'));
}

/* Permessi (53:59412, 53:59476, 53:59497, 53:59518): icona dell'app, Consenti sopra, fuoco su Nega. */
export function vestiPermesso(dialogo, icona, nega) {
    dialogo.dialogLayout.add_style_class_name('frentani-permesso');
    const testata = new St.Widget({layout_manager: new Clutter.BinLayout(), x_expand: true});
    testata.add_child(new St.Icon({
        gicon: icona, fallback_icon_name: 'dialog-question-symbolic', icon_size: qi(48),
        x_expand: true, x_align: Clutter.ActorAlign.CENTER,
    }));
    const chiudi = new St.Button({
        style_class: 'frentani-permesso-chiudi', icon_name: 'window-close-symbolic', accessible_name: _('Chiudi'),
        can_focus: true, x_expand: true, x_align: Clutter.ActorAlign.END, y_align: Clutter.ActorAlign.START,
    });
    chiudi.connect('clicked', nega);
    testata.add_child(chiudi);
    dialogo.contentLayout.insert_child_at_index(testata, 0);

    const fila = pulsanti(dialogo);
    fila.layout_manager.orientation = Clutter.Orientation.VERTICAL;
    const [no, si] = fila.get_children();
    fila.set_child_at_index(si, 0);
    si.add_style_class_name('frentani-permesso-si');
    dialogo.setInitialKeyFocus(no);
}

/* Negato (53:59537): anche con Esc, che nega. */
export function accessoNegato() {
    const avviso = new MessageTray.Notification({
        source: MessageTray.getSystemSource(), title: _('Accesso negato'), isTransient: true,
        body: _('L’app non può usare questa risorsa. Puoi cambiare idea nelle Impostazioni.'),
        gicon: new Gio.ThemedIcon({name: 'security-high-symbolic'}),
    });
    avviso.addAction(_('Apri Privacy'),
        () => Shell.AppSystem.get_default().lookup_app('gnome-privacy-panel.desktop')?.activate());
    avviso.addAction(_('Va bene'), () => {});
    avviso.source.addNotification(avviso);
}

export function accediAllaRete(indirizzo, contesto) {
    const nostra = Shell.AppSystem.get_default().lookup_app('org.frentani.AccessoRete.desktop')?.app_info;
    if (nostra)
        nostra.launch_uris([indirizzo], contesto);
    else
        Gio.AppInfo.launch_default_for_uri(indirizzo, contesto);
}

export function sistemaDialoghi() {
    KbdA11yDialog.prototype._showKbdA11yDialog = function (_posto, accesi, cambiati) {
        const {SLOW_KEYS_ENABLED: lenti, STICKY_KEYS_ENABLED: permanenti} = Meta.KeyboardA11yFlags;
        if (cambiati & lenti)
            mostraTasti(this._a11ySettings, !!(accesi & lenti), 'lenti');
        else if (cambiati & permanenti)
            mostraTasti(this._a11ySettings, !!(accesi & permanenti), 'permanenti');
    };

    const {_buildLayout: blocco} = InhibitShortcutsDialog.prototype;
    InhibitShortcutsDialog.prototype._buildLayout = function () {
        blocco.call(this);
        const [contenuto] = this._dialog.contentLayout.get_children();
        const nome = this._app?.get_name() ?? this._window.title;
        const riprendi = tasti('restore-shortcuts');
        contenuto.title = _('Consenti blocco delle scorciatoie');
        contenuto.description = formato(_('{} vuole ricevere le scorciatoie di sistema al posto '), nome ? formato(_('L’app {}'), nome) : _('Un’app')) +
            formato(_('della scrivania.{}'), riprendi ? formato(_(' Per riprenderle premi {}.'), riprendi) : '');
        contenuto.get_children().slice(2).forEach(riga => riga.destroy());
    };

    // Al posto del giro di GNOME, che qui non c'è, la guida del sistema.
    const {_buildLayout: benvenuto, _init: nasci} = WelcomeDialog.prototype;
    WelcomeDialog.prototype._init = function () {
        nasci.call(this);
        this._tourAppInfo = Shell.AppSystem.get_default().lookup_app('org.gnome.Yelp.desktop');
    };
    WelcomeDialog.prototype._buildLayout = function () {
        benvenuto.call(this);
        const [contenuto] = this.contentLayout.get_children();
        contenuto.get_first_child().destroy();
        contenuto.title = formato(_('Ti diamo il benvenuto in {}'), GLib.get_os_info('NAME') ?? 'GNOME');
        contenuto.description = _('Se vuoi imparare a muoverti nel sistema, parti dalla guida.');
        const [ignora, guida] = pulsanti(this).get_children();
        ignora.label = _('Ignora');
        guida.label = _('Apri la guida');
        this.setInitialKeyFocus(guida);
    };
    WelcomeDialog.prototype._sendResponse = function (risposta) {
        if (risposta) {
            Gio.AppInfo.launch_default_for_uri('help:gnome-help', global.create_app_launch_context(0, -1));
            Main.overview.hide();
        }
        this.close();
    };

    const {_buildMenu: voci} = WindowMenu.prototype;
    WindowMenu.prototype._buildMenu = function (finestra) {
        voci.call(this, finestra);
        vestiMenuFinestra(this);
    };
}
