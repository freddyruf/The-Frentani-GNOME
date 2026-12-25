// Numeri e avanzamento che le app comunicano al dock (LauncherEntry di Unity).
import Gio from 'gi://Gio';

export class Avvisi {
    constructor(cambiato) {
        this.voci = new Map();
        this._segnale = Gio.DBus.session.signal_subscribe(null,
            'com.canonical.Unity.LauncherEntry', 'Update', null, null,
            Gio.DBusSignalFlags.NONE, (_bus, mittente, _percorso, _nome, _s, parametri) => {
                const [uri, valori] = parametri.recursiveUnpack();
                const app = uri.replace('application://', '');
                this.voci.set(app, {...this.voci.get(app), ...valori, mittente});
                cambiato();
            });
        // Se l'app si chiude i suoi numeri spariscono.
        this._uscite = Gio.DBus.session.signal_subscribe('org.freedesktop.DBus',
            'org.freedesktop.DBus', 'NameOwnerChanged', null, null,
            Gio.DBusSignalFlags.NONE, (_bus, _m, _p, _n, _s, parametri) => {
                const [nome, , nuovo] = parametri.deepUnpack();
                if (nuovo)
                    return;
                for (const [app, voce] of this.voci) {
                    if (voce.mittente === nome) {
                        this.voci.delete(app);
                        cambiato();
                    }
                }
            });
    }
}
