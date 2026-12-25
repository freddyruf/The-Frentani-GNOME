// Tastiera su schermo (54:67208): quella di GNOME, con l'aspetto nostro.
import GLib from 'gi://GLib';

import {Keyboard} from '../keyboard.js';
import * as Main from '../main.js';

const DUE_TOCCHI = 400;     // ms

// Dal menu della lingua: si apre adesso e se ne va quando la si nasconde, senza
// cambiare la scelta in Accessibilità.
export function apriTastiera() {
    const {keyboard} = Main;
    keyboard.frentaniRichiesta = true;
    keyboard._syncEnabled();
    // Il menu sta ancora chiudendo: la tastiera si chiuderebbe con lui.
    GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 200, () => {
        keyboard._keyboard?.open(true);
        const id = keyboard.connect('visibility-changed', () => {
            if (keyboard.visible)
                return;
            keyboard.disconnect(id);
            keyboard.frentaniRichiesta = false;
            GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 400, () => keyboard._syncEnabled());
        });
    });
}

// Due tocchi su ⇧ fissano le maiuscole; GNOME lo fa solo tenendolo premuto.
export function sistemaTastiera() {
    Keyboard.prototype.frentaniBlocca = function (tasto) {
        if (tasto.iconName !== 'osk-shift-symbolic')
            return false;
        const adesso = GLib.get_monotonic_time() / 1000;
        if (tasto.level === 'shift') {
            this._frentaniTocco = adesso;
            return false;
        }
        if (this._latched || adesso - (this._frentaniTocco ?? 0) > DUE_TOCCHI)
            return false;
        this._setLatched(true);
        return true;
    };
}
