// Dischi e cestino in coda al dock, se scelti nelle Impostazioni.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as PopupMenu from '../popupMenu.js';

import {espelli} from './dispositivi.js';
import {_} from './testi.js';

function apri(uri) {
    Gio.AppInfo.launch_default_for_uri_async(uri,
        global.create_app_launch_context(0, -1), null, (_o, risultato) => {
            try {
                Gio.AppInfo.launch_default_for_uri_finish(risultato);
            } catch (errore) {
                logError(errore);
            }
        });
}

// La finestra di conferma è quella di File.
function svuotaCestino() {
    const dati = new GLib.Variant('(sass)', ['svuota', [], '']);
    Gio.DBus.session.call('org.frentani.File', '/org/frentani/File', 'org.gtk.Actions', 'Activate',
        new GLib.Variant('(sava{sv})', ['scrivania', [dati], {}]), null,
        Gio.DBusCallFlags.NONE, -1, null, (bus, risultato) => {
            try {
                bus.call_finish(risultato);
            } catch (errore) {
                logError(errore);
            }
        });
}

function cestinoPieno() {
    try {
        return Gio.File.new_for_uri('trash:///')
            .query_info('trash::item-count', Gio.FileQueryInfoFlags.NONE, null)
            .get_attribute_uint32('trash::item-count') > 0;
    } catch {
        return false;
    }
}

// Voci da mettere nel dock: nome, icona, cosa fa il clic e voci del menu.
export function luoghi({cestino, dischi, rete}) {
    const voci = [];
    if (dischi) {
        for (const mount of Gio.VolumeMonitor.get().get_mounts()) {
            const radice = mount.get_root();
            if (mount.is_shadowed() || (!rete && !radice.is_native()))
                continue;
            voci.push({
                chiave: radice.get_uri(),
                classe: 'frentani-dock-disco',
                nome: mount.get_name(),
                icona: mount.get_icon(),
                apri: () => apri(radice.get_uri()),
                menu: [[_('Apri'), () => apri(radice.get_uri())],
                    ...mount.can_eject() || mount.can_unmount()
                        ? [[mount.can_eject() ? _('Espelli') : _('Smonta'), () => espelli(mount)]] : []],
            });
        }
    }
    if (cestino) {
        const pieno = cestinoPieno();
        voci.push({
            chiave: pieno ? 'cestino-pieno' : 'cestino',
            classe: 'frentani-dock-cestino',
            nome: _('Cestino'),
            icona: new Gio.ThemedIcon({name: pieno ? 'user-trash-full' : 'user-trash'}),
            apri: () => apri('trash:///'),
            menu: [[_('Apri'), () => apri('trash:///')], [_('Svuota cestino'), svuotaCestino]],
        });
    }
    return voci;
}

export function tastoLuogo(voce, lato) {
    const tasto = new St.Button({
        name: voce.classe,
        style_class: 'frentani-dock-tasto',
        accessible_name: voce.nome,
        child: new St.Icon({gicon: voce.icona, icon_size: lato}),
        button_mask: St.ButtonMask.ONE | St.ButtonMask.THREE,
        can_focus: true,
    });
    const {scale_factor: scala} = St.ThemeContext.get_for_stage(global.stage);
    tasto.set_size(lato * scala, lato * scala);
    return tasto;
}

export function menuLuogo(voce, tasto, lato) {
    const menu = new PopupMenu.PopupMenu(tasto, 0.5, lato);
    for (const [testo, azione] of voce.menu)
        menu.addAction(testo, azione);
    return menu;
}
