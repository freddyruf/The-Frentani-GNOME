// Lingua della tastiera: menu (54:57013), disposizione (54:57509), cambio (54:56353)
// e cambio di area di lavoro (54:56256).
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import IBus from 'gi://IBus';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as KeyboardStatus from '../status/keyboard.js';
import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import {MonitorWorkspaceSwitcherPopup} from '../workspaceSwitcherPopup.js';

import {apriEmoji} from './emoji.js';
import {scorciatoia, sopra, vestiMenu, voceConIcona} from './menu-barra.js';
import {metti, pulsante, testo} from './pezzi.js';
import {disegno, grande, q} from './scala.js';
import {apriTastiera} from './tastiera.js';
import {tastiDi} from './xkb.js';
import {_, formato} from './testi.js';

const RIGHE = ['TLDE AE01 AE02 AE03 AE04 AE05 AE06 AE07 AE08 AE09 AE10 AE11 AE12',
    'AD01 AD02 AD03 AD04 AD05 AD06 AD07 AD08 AD09 AD10 AD11 AD12',
    'AC01 AC02 AC03 AC04 AC05 AC06 AC07 AC08 AC09 AC10 AC11 BKSL',
    'LSGT AB01 AB02 AB03 AB04 AB05 AB06 AB07 AB08 AB09 AB10'].map(riga => riga.split(' '));
const MORTI = {grave: '`', acute: '´', circumflex: '^', diaeresis: '¨', tilde: '~', cedilla: '¸',
    abovering: '°', caron: 'ˇ', macron: '¯', ogonek: '˛', breve: '˘', abovedot: '˙', doubleacute: '˝'};

function segnoDi(nome) {
    if (!nome)
        return '';
    if (nome.startsWith('dead_'))
        return MORTI[nome.slice(5)] ?? '';
    return IBus.keyval_to_unicode(IBus.keyval_from_name(nome)) || '';
}

// Un pannello al centro sopra un velo; Esc, ✕ o un clic fuori lo chiudono.
export function mostraDisposizione(sorgente) {
    const {x, y, width, height} = Main.layoutManager.primaryMonitor;
    const velo = new St.Widget({name: 'frentani-disposizione-velo', style_class: 'frentani-velo', reactive: true});
    velo.set_position(x, y);
    velo.set_size(width, height);
    const foglio = metti(velo, new St.Widget({
        name: 'frentani-disposizione', style_class: 'frentani-disposizione', reactive: true,
        accessible_name: formato(_('Disposizione tastiera: {}'), sorgente.displayName),
    }), Math.round((disegno(width) - 920) / 2), Math.round((disegno(height) - 400) / 2) - 40, 920, 400);
    let presa = null;
    const chiudi = () => {
        Main.popModal(presa);
        Main.layoutManager.removeChrome(velo);
        velo.destroy();
    };
    metti(foglio, testo('frentani-disposizione-titolo', sorgente.displayName), 34, 21, 800, 30);
    const chiudiTasto = metti(foglio, pulsante('frentani-disposizione-chiudi', '✕', chiudi,
        {accessible_name: _('Chiudi')}), 871, 21, 28, 28);

    const [disposizione, variante] = sorgente.xkbId.split('+');
    const leggi = nome => new TextDecoder().decode(
        GLib.file_get_contents(`/usr/share/X11/xkb/symbols/${nome}`)[1]);
    const tasti = tastiDi(leggi, disposizione, variante);
    RIGHE.forEach((riga, i) => {
        let codici = riga;
        // Le tastiere americane non hanno il tasto accanto al Maiuscole di sinistra.
        if (!tasti.LSGT)
            codici = i === 1 ? [...riga, 'BKSL'] : riga.filter(c => c !== 'LSGT' && (i !== 2 || c !== 'BKSL'));
        codici.forEach((codice, j) => metti(foglio, new St.Label({
            name: 'frentani-disposizione-tasto', style_class: 'frentani-disposizione-tasto',
            text: segnoDi(tasti[codice]),
        }), 34 + i * 24 + j * 64, 70 + i * 64, 56, 56));
    });
    metti(foglio, new St.Widget({style_class: 'frentani-disposizione-tasto'}), 250, 326, 420, 48);

    const fuori = new Clutter.ClickGesture();
    fuori.connect('recognize', () => {
        const {x: cx, y: cy} = fuori.get_coords_abs();
        const [, fx, fy] = foglio.transform_stage_point(cx, cy);
        if (fx < 0 || fy < 0 || fx > foglio.width || fy > foglio.height)
            chiudi();
    });
    velo.add_action(fuori);
    velo.connect('key-press-event', (_a, evento) => {
        if (evento.get_key_symbol() !== Clutter.KEY_Escape)
            return Clutter.EVENT_PROPAGATE;
        chiudi();
        return Clutter.EVENT_STOP;
    });
    Main.layoutManager.addTopChrome(velo);
    presa = Main.pushModal(velo, {actionMode: Shell.ActionMode.POPUP});
    chiudiTasto.grab_key_focus();
}

function sistemaMenu() {
    const lingua = Main.panel.statusArea.keyboard;
    if (!lingua)
        return;
    const {menu} = lingua;
    lingua.add_style_class_name('frentani-tasto-barra');
    vestiMenu(menu);

    const [impostazioni] = menu._getMenuItems().slice(-1);
    lingua._showLayoutItem.destroy();
    // GNOME la nasconde nella schermata di blocco: vale per le tre voci nostre.
    const nostre = new PopupMenu.PopupMenuSection();
    lingua._showLayoutItem = nostre.actor;
    menu.addMenuItem(nostre, menu._getMenuItems().indexOf(impostazioni));
    scorciatoia(voceConIcona(nostre.addAction(_('Selettore emoji'), () => apriEmoji()), 'starred-symbolic'), _('Ctrl+.'));
    voceConIcona(nostre.addAction(_('Tastiera su schermo'), () => apriTastiera()), 'input-keyboard-symbolic');
    voceConIcona(nostre.addAction(_('Mostra disposizione tastiera'), () =>
        mostraDisposizione(KeyboardStatus.getInputSourceManager().currentSource)), 'view-reveal-symbolic');
    voceConIcona(impostazioni, 'emblem-system-symbolic').label.text = _('Impostazioni tastiera');

    // Segno di spunta sulla lingua in uso, niente sulle altre.
    const segna = () => {
        for (const [i, voce] of Object.entries(lingua._menuItems)) {
            const attuale = lingua._indicatorLabels[i].visible;
            voce.setOrnament(attuale ? PopupMenu.Ornament.CHECK : PopupMenu.Ornament.NONE);
            voce.indicator.add_style_class_name('frentani-menu-tasti');
        }
    };
    const gestore = KeyboardStatus.getInputSourceManager();
    for (const segnale of ['sources-changed', 'current-source-changed', 'keymap-changed'])
        gestore.connect(segnale, segna);
    segna();
}

const nomeBreve = nome => nome.replace(/\s*\(.*\)$/, '');

function sistemaCambioLingua() {
    const {prototype} = KeyboardStatus.InputSourcePopup;
    const crea = prototype._init;
    prototype._init = function (...argomenti) {
        crea.apply(this, argomenti);
        const lista = this._switcherList;
        lista.add_style_class_name('frentani-cambio-lingua');
        lista._items.forEach((voce, i) => {
            const nome = voce.child.get_last_child();
            nome.text = nomeBreve(this._items[i].displayName);
        });
        sopra(testo('frentani-cambio-aiuto', _('Super+Spazio · Maiusc+Super+Spazio indietro')),
            lista, (l, a) => [q(21), a - q(34)], this);
    };
}

const RIQUADRO = [96, 54], PASSO = 114;

function nomeArea(area, i) {
    const scelto = new Gio.Settings({schema_id: 'org.gnome.desktop.wm.preferences'})
        .get_strv('workspace-names')[i];
    if (scelto)
        return scelto;
    const [prima] = global.display.get_tab_list(Meta.TabList.NORMAL_ALL, area);
    return prima ? Shell.WindowTracker.get_default().get_window_app(prima)?.get_name() ?? prima.title : _('Vuota');
}

function sistemaCambioArea() {
    const [larga, alta] = RIQUADRO;
    MonitorWorkspaceSwitcherPopup.prototype.redisplay = function (attiva) {
        this._list.destroy_all_children();
        this._list.add_style_class_name('frentani-cambio-area');
        const schermo = Main.layoutManager.primaryMonitor;
        const aree = global.workspace_manager.n_workspaces;
        // Con molte aree si vedono quelle intorno all'attuale.
        const quante = Math.min(aree, Math.floor((disegno(schermo.width) * 0.9 - 24) / PASSO));
        const da = Math.max(0, Math.min(attiva - Math.floor(quante / 2), aree - quante));
        const largo = Math.max(quante * PASSO + 24, 252);
        const foglio = grande(new St.Widget({name: 'frentani-cambio-area'}), largo, 150);
        this._list.add_child(foglio);
        for (let n = 0; n < quante; n++) {
            const i = da + n, x = 21 + n * PASSO;
            const area = global.workspace_manager.get_workspace_by_index(i);
            const riquadro = metti(foglio, new St.Widget({
                name: 'frentani-area', clip_to_allocation: true,
                style_class: `frentani-area${i === attiva ? ' attiva' : ''}`,
            }), x, 21, larga, alta);
            for (const finestra of area.list_windows()) {
                if (finestra.minimized || finestra.skip_taskbar || !finestra.showing_on_its_workspace())
                    continue;
                const r = finestra.get_frame_rect();
                metti(riquadro, new St.Widget({style_class: 'frentani-area-finestra'}),
                    Math.round((r.x - schermo.x) / schermo.width * larga),
                    Math.round((r.y - schermo.y) / schermo.height * alta),
                    Math.max(4, Math.round(r.width / schermo.width * larga)),
                    Math.max(4, Math.round(r.height / schermo.height * alta)));
            }
            metti(foglio, testo(`frentani-area-nome${i === attiva ? ' attiva' : ''}`, nomeArea(area, i)),
                x, 82, larga, 18);
            if (i === attiva)
                metti(foglio, new St.Widget({style_class: 'frentani-punto'}), x + larga / 2 - 4, 104, 8, 8);
        }
        metti(foglio, testo('frentani-cambio-aiuto', _('Super+Pag↑ / Pag↓')), 21, 122, largo - 42, 16);
    };
}

export function sistemaLingua() {
    sistemaMenu();
    sistemaCambioLingua();
    sistemaCambioArea();
}
