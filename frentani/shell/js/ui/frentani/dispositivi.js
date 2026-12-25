// Chiavette e dischi: gli avvisi «collegata» (53:58237) e «puoi rimuovere» (53:58256).
// Chi li scopre e li monta resta GNOME: qui cambiano testi e pulsanti.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {Component as AutorunManager} from '../components/autorunManager.js';
import * as Main from '../main.js';
import * as MessageTray from '../messageTray.js';
import {ShellMountOperation} from '../shellMountOperation.js';
import {_, formato} from './testi.js';

function avviso(title, body) {
    const source = new MessageTray.Source({
        title: _('Dispositivi'), iconName: 'drive-removable-media-symbolic'});
    Main.messageTray.add(source);
    return new MessageTray.Notification({source, title, body});
}

// Prima smonta, poi lo dice. Se qualcosa lo usa, GNOME mostra la finestra con le app.
export function espelli(mount) {
    const nome = mount.get_name();
    const metodo = mount.can_eject() ? 'eject_with_operation' : 'unmount_with_operation';
    const operazione = new ShellMountOperation(mount);
    operazione._showUnmountNotificationDone = () => operazione._notification?.destroy();
    mount[metodo](Gio.MountUnmountFlags.NONE, operazione.mountOp, null, (_m, esito) => {
        operazione.close();
        operazione._notification?.destroy();
        let fatto;
        try {
            mount[`${metodo}_finish`](esito);
            fatto = avviso(formato(_('Ora puoi rimuovere «{}»'), nome), _('La scrittura dei dati è terminata.'));
            fatto.addAction(_('Va bene'), () => {});
        } catch (errore) {
            if (errore.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.FAILED_HANDLED))
                return;
            fatto = avviso(formato(_('«{}» non si può rimuovere'), nome), errore.message);
        }
        fatto.source.addNotification(fatto);
    });
}

function apri(app, mount) {
    try {
        app.launch([mount.get_root()], global.create_app_launch_context(0, -1));
    } catch (errore) {
        logError(errore);
    }
}

function collegata(mount, apps) {
    if (this._notifications.has(mount))
        return;
    const nuovo = avviso(formato(_('Chiavetta «{}» collegata'), mount.get_name()), _('Pronta da usare.'));
    const file = Gio.AppInfo.get_default_for_type('inode/directory', false);
    nuovo.connect('activated', () => file && apri(file, mount));
    // Al massimo tre pulsanti, e uno è Espelli.
    for (const app of apps.filter(a => a).slice(0, 2))
        nuovo.addAction(formato(_('Apri con {}'), app.get_name()), () => apri(app, mount));
    if (mount.can_eject() || mount.can_unmount())
        nuovo.addAction(_('Espelli'), () => espelli(mount));
    nuovo.connect('destroy', () => this._notifications.delete(mount));
    this._notifications.set(mount, nuovo);

    const spazio = ['filesystem::size', 'filesystem::free'];
    mount.get_root().query_filesystem_info_async(spazio.join(','), GLib.PRIORITY_DEFAULT, null,
        (radice, esito) => {
            try {
                const info = radice.query_filesystem_info_finish(esito);
                const [totale, libero] = spazio.map(s => GLib.format_size(info.get_attribute_uint64(s)));
                nuovo.body = formato(_('{} · {} liberi'), totale, libero);
            } catch {
                // Senza misure resta il testo di prima.
            }
            if (this._notifications.get(mount) === nuovo)
                nuovo.source.addNotification(nuovo);
        });
}

export function sistemaDispositivi() {
    const {enable} = AutorunManager.prototype;
    AutorunManager.prototype.enable = function () {
        this._dispatcher._addNotification = collegata;
        enable.call(this);
    };
}
