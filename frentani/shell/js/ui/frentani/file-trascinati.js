// File lasciati su un'icona del dock: si aprono con quell'app, se li sa aprire.
// La Shell non è una destinazione per i trascinamenti delle app (Wayland): legge
// quello che portano e, quando il pulsante si alza sopra l'icona, apre lei i file.
// shortcut: l'app di partenza vede il trascinamento come annullato, quindi si apre
// sempre il file originale e mai una copia; serve altro solo se Mutter lo permetterà.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';

import * as Main from '../main.js';
import {_} from './testi.js';

const DND = Meta.SelectionType.SELECTION_DND;
const PULSANTI = Clutter.ModifierType.BUTTON1_MASK | Clutter.ModifierType.BUTTON2_MASK |
    Clutter.ModifierType.BUTTON3_MASK;

// Il tasto dell'app sotto il puntatore, se è nel dock.
function appSotto(x, y) {
    let attore = global.stage.get_actor_at_pos(Clutter.PickMode.REACTIVE, x, y);
    while (attore && attore.name !== 'frentani-dock-app')
        attore = attore.get_parent();
    return attore;
}

async function tipi(uri) {
    const file = Gio.File.new_for_uri(uri);
    try {
        const info = await file.query_info_async('standard::content-type', Gio.FileQueryInfoFlags.NONE,
            GLib.PRIORITY_DEFAULT, null);
        return info.get_content_type();
    } catch {
        return null;
    }
}

export function apre(app, elenco) {
    const info = app.app_info;
    if (!info || !(info.supports_uris() || info.supports_files()) || !elenco.length)
        return false;
    const suoi = info.get_supported_types() ?? [];
    return elenco.every(tipo => tipo && suoi.some(suo => Gio.content_type_is_a(tipo, suo)));
}

class Trascinamento {
    constructor(selezione) {
        this._uri = [];
        this._tipi = [];
        this._tasto = null;
        this._leggi(selezione).catch(e => logError(e, 'File trascinati'));
        this._id = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 50, () => this._segui());
    }

    async _leggi(selezione) {
        if (!selezione.get_mimetypes(DND).includes('text/uri-list'))
            return;
        const flusso = Gio.MemoryOutputStream.new_resizable();
        await new Promise((fatto, no) => selezione.transfer_async(DND, 'text/uri-list', -1, flusso, null, (s, r) => {
            try {
                fatto(s.transfer_finish(r));
            } catch (e) {
                no(e);
            }
        }));
        flusso.close(null);
        const testo = new TextDecoder().decode(flusso.steal_as_bytes().toArray());
        const uri = testo.split(/\r?\n/).filter(riga => riga && !riga.startsWith('#'));
        this._tipi = await Promise.all(uri.map(tipi));
        this._uri = uri;
    }

    _evidenzia(tasto) {
        if (tasto === this._tasto)
            return;
        this._tasto?.remove_style_pseudo_class('drop');
        this._tasto = tasto;
        tasto?.add_style_pseudo_class('drop');
    }

    _segui() {
        const [x, y, stato] = global.get_pointer();
        const tasto = this._uri.length ? appSotto(x, y) : null;
        this._evidenzia(tasto && apre(tasto._delegate.app, this._tipi) ? tasto : null);
        if (stato & PULSANTI)
            return GLib.SOURCE_CONTINUE;
        // Il pulsante si è alzato: con Esc invece finisce la selezione a pulsante premuto.
        this._id = 0;
        const app = this._tasto?._delegate.app;
        this._evidenzia(null);
        if (app) {
            try {
                app.app_info.launch_uris(this._uri, global.create_app_launch_context(0, -1));
                Main.overview.hide();
            } catch (e) {
                Main.notifyError(_('Non si apre'), e.message);
            }
        }
        return GLib.SOURCE_REMOVE;
    }

    ferma() {
        const [, , stato] = global.get_pointer();
        if (this._id && !(stato & PULSANTI))
            this._segui();
        if (this._id)
            GLib.source_remove(this._id);
        this._id = 0;
        this._evidenzia(null);
    }
}

export function sistemaFileTrascinati() {
    const selezione = global.display.get_selection();
    let ora = null;
    selezione.connect('owner-changed', (_s, tipo, sorgente) => {
        if (tipo !== DND)
            return;
        ora?.ferma();
        ora = sorgente ? new Trascinamento(selezione) : null;
    });
}
