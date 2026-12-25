// Cattura e registrazione (41:1927, 41:1950): i comandi di GNOME sul nostro pannello.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import {Tooltip} from '../screenshot.js';
import {CENTRATO, fondoMetallo, Levetta, metti, pulsante} from './pezzi.js';
import {grande, qi} from './scala.js';
import {_} from './testi.js';

const [LARGO, ALTO] = [500, 246];
const PASSI = {
    [Clutter.KEY_Left]: [-1, 0], [Clutter.KEY_Right]: [1, 0], [Clutter.KEY_Up]: [0, -1], [Clutter.KEY_Down]: [0, 1],
};

// Un tasto di GNOME con dentro la nostra icona e la nostra scritta.
function vesti(tasto, icona, scritta) {
    tasto.style_class = 'frentani-cattura-tasto';
    tasto.accessible_name = scritta;
    const riga = new St.BoxLayout({style_class: 'frentani-cattura-riga', x_align: CENTRATO, y_align: CENTRATO});
    if (icona)
        riga.add_child(new St.Icon({icon_name: icona, icon_size: qi(16)}));
    const etichetta = new St.Label({text: scritta, y_align: Clutter.ActorAlign.CENTER});
    riga.add_child(etichetta);
    tasto.set_child(riga);
    return etichetta;
}

function sposta(foglio, tasto, ...posto) {
    tasto.get_parent().remove_child(tasto);
    metti(foglio, tasto, ...posto);
}

// Frecce: l'area si sposta di 1 px, con Maiusc di 10, senza uscire dallo schermo.
function tastoArea(ui, evento) {
    const passo = PASSI[evento.get_key_symbol()];
    if (!passo || !ui._selectionButton.checked)
        return false;
    const area = ui._areaSelector;
    const quanto = evento.get_state() & Clutter.ModifierType.SHIFT_MASK ? 10 : 1;
    const [x, y, l, a] = area.getGeometry();
    const dx = Math.clamp(x + passo[0] * quanto, 0, area.width - l) - x;
    const dy = Math.clamp(y + passo[1] * quanto, 0, area.height - a) - y;
    area._startX += dx;
    area._lastX += dx;
    area._startY += dy;
    area._lastY += dy;
    area._updateSelectionRect();
    return true;
}

// Apri, Mostra nei file, Copia: la chiama screenshot.js, ritoccato in costruisci.py.
export function azioniAvviso(avviso, file, copia) {
    const lancia = (app, cosa) => {
        try {
            app.launch([cosa], global.create_app_launch_context(0, -1));
        } catch (e) {
            logError(e, 'Apertura della cattura');
        }
    };
    const apri = () => {
        const app = file.query_default_handler(null);
        if (app)
            lancia(app, file);
    };
    avviso.addAction(_('Apri'), apri);
    avviso.addAction(_('Mostra nei file'), () => {
        // Il gestore di file seleziona la cattura nella sua cartella.
        Gio.DBus.session.call('org.freedesktop.FileManager1', '/org/freedesktop/FileManager1',
            'org.freedesktop.FileManager1', 'ShowItems', new GLib.Variant('(ass)', [[file.get_uri()], '']),
            null, Gio.DBusCallFlags.NONE, -1, null, (bus, esito) => {
                try {
                    bus.call_finish(esito);
                } catch {
                    const app = Gio.app_info_get_default_for_type('inode/directory', false);
                    if (app)
                        lancia(app, file.get_parent());
                }
            });
    });
    avviso.addAction(_('Copia'), copia ?? (() => St.Clipboard.get_default().set_content(
        St.ClipboardType.CLIPBOARD, 'text/uri-list', new TextEncoder().encode(`${file.get_uri()}\r\n`))));
}

export function sistemaCattura() {
    const ui = Main.screenshotUI;
    const pannello = ui._panel;
    pannello.x_align = Clutter.ActorAlign.CENTER;
    pannello.style_class = 'frentani-cattura';
    ui._typeButtonContainer.hide();
    ui._bottomRowContainer.hide();
    ui._closeButton.hide();
    // Le scritte sono già sui tasti.
    for (const figlio of ui.get_children()) {
        if (figlio instanceof Tooltip)
            figlio.open = () => {};
    }

    const foglio = grande(new St.Widget({name: 'frentani-cattura'}), LARGO, ALTO);
    pannello.add_child(foglio);
    metti(foglio, fondoMetallo(), 0, 0, LARGO, ALTO);
    vesti(ui._selectionButton, 'screenshot-ui-area-symbolic', _('Area'));
    vesti(ui._screenButton, 'video-display-symbolic', _('Schermo'));
    vesti(ui._windowButton, 'screenshot-ui-window-symbolic', _('Finestra'));
    [ui._selectionButton, ui._screenButton, ui._windowButton].forEach((tasto, i) =>
        sposta(foglio, tasto, 21 + i * 155, 21, 148, 40));
    vesti(ui._shotButton, 'camera-photo-symbolic', _('Foto'));
    vesti(ui._castButton, 'camera-video-symbolic', _('Video'));
    sposta(foglio, ui._shotButton, 21, 77, 226, 40);
    sposta(foglio, ui._castButton, 254, 77, 225, 40);

    const puntatore = ui._showPointerButton;
    puntatore.style_class = 'frentani-cattura-puntatore';
    puntatore.accessible_name = _('Mostra il puntatore');
    const dentro = grande(new St.Widget(), 458, 44);
    metti(dentro, new St.Label({text: _('Mostra il puntatore')}), 13, 14);
    const leva = new Levetta(29, 36);
    metti(dentro, leva.actor, 416, 4);
    puntatore.set_child(dentro);
    const aggiorna = () => leva.porta(puntatore.checked ? 'su' : 'giu');
    puntatore.connect('notify::checked', aggiorna);
    aggiorna();
    sposta(foglio, puntatore, 21, 129, 458, 44);

    metti(foglio, pulsante('frentani-cattura-tasto', _('Annulla'), () => ui.close()), 21, 185, 226, 40);
    const scritta = vesti(ui._captureButton, null, _('Cattura'));
    ui._captureButton.style_class = 'frentani-cattura-tasto frentani-cattura-si';
    ui._captureButton.can_focus = true;
    sposta(foglio, ui._captureButton, 254, 185, 225, 40);
    ui._castButton.connect('notify::checked', () => {
        scritta.text = ui._castButton.checked ? _('Registra') : _('Cattura');
        ui._captureButton.accessible_name = scritta.text;
    });

    ui.frentaniTasto = evento => tastoArea(ui, evento);

    const {screenRecording} = Main.panel.statusArea;
    screenRecording?._box.insert_child_at_index(grande(new St.Widget({
        style_class: 'frentani-registra-punto', y_align: Clutter.ActorAlign.CENTER}), 8, 8), 0);
}
