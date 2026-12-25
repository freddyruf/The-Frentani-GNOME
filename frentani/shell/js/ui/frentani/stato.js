// La parte destra della barra: app in background, poi rete, volume e spegnimento.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import {loadInterfaceXML} from '../../misc/dbusUtils.js';

import {sostituisciMenu} from './controllo.js';

const NOME = 'org.freedesktop.background.Monitor';
const Monitor = Gio.DBusProxy.makeProxyWrapper(loadInterfaceXML(NOME));

// Una forma per app: in Figma un quadrato smussato e un cerchio, alternati.
function inBackground() {
    const scatola = new St.BoxLayout({
        name: 'frentani-sfondo-app',
        style_class: 'panel-status-indicators-box',
        visible: false,
    });
    let monitor = null;
    const aggiorna = () => {
        const app = monitor?.BackgroundApps ?? [];
        scatola.destroy_all_children();
        app.forEach((_, i) => scatola.add_child(new St.Widget({
            name: 'frentani-in-background',
            style_class: i % 2 ? 'tonda' : 'quadra',
            y_align: Clutter.ActorAlign.CENTER,
        })));
        scatola.visible = app.length > 0 && !Main.sessionMode.isLocked;
    };
    new Monitor(Gio.DBus.session, NOME, '/org/freedesktop/background/monitor',
        proxy => {
            monitor = proxy;
            proxy?.connect('g-properties-changed', aggiorna);
            proxy?.connect('notify::g-name-owner', aggiorna);
            aggiorna();
        }, null, Gio.DBusProxyFlags.DO_NOT_AUTO_START);
    Main.sessionMode.connect('updated', aggiorna);
    return scatola;
}

// GNOME riempie il pulsante dopo aver caricato i moduli: aspettiamo che ci siano,
// poi mettiamo in fondo, nell'ordine di Figma, quelli disegnati. Gli altri
// indicatori restano alla loro sinistra.
export function ordinaStato(quickSettings) {
    quickSettings.name = 'frentani-controllo';
    const indicatori = quickSettings._indicators;
    indicatori.name = 'frentani-stato';

    let attesa = 0;
    const disponi = () => {
        attesa = 0;
        const fondo = [inBackground(), quickSettings._network,
            quickSettings._volumeOutput, quickSettings._system];
        indicatori.add_child(fondo[0]);
        for (const attore of fondo.filter(Boolean))
            indicatori.set_child_above_sibling(attore, null);
        sostituisciMenu(quickSettings);
        return GLib.SOURCE_REMOVE;
    };
    const programma = () => {
        attesa ||= GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, disponi);
    };
    if (quickSettings._system) {
        programma();
    } else {
        const id = indicatori.connect('child-added', () => {
            indicatori.disconnect(id);
            programma();
        });
    }
}
