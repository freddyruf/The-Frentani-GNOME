// Aspetto di blocco e sblocco (42:2031, 42:2110, 42:2192): solo posizioni e testi.
// Chi verifica la password è sempre GNOME: qui non si legge né si cambia niente di suo.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import {_, formato} from './testi.js';

const DAL_FONDO = 140;

export const quantiAvvisi = quanti => (quanti === 1 ? _('1 nuovo avviso') : formato(_('{} nuovi avvisi'), quanti));

const TESTI = () => new Map([
    [GLib.dgettext('gdm', 'Sorry, password authentication didn’t work. Please try again.'),
        _('Password non corretta, riprova')],
    [GLib.dgettext('gnome-shell', '(or swipe finger across reader)'), _('Oppure usa l\'impronta')],
    [GLib.dgettext('gnome-shell', '(or place finger on reader)'), _('Oppure usa l\'impronta')],
]);

// Avvisi a y 520, larghi 400, fino al suggerimento in fondo (Figma: schermo alto 1080).
export function postoAvvisi(larga, alta, altiAvvisi) {
    const y = Math.round(alta * 520 / 1080);
    return [Math.round((larga - 400) / 2), y, 400, Math.max(0, Math.min(altiAvvisi, alta - DAL_FONDO - 21 - y))];
}

export function vestiSblocco(prompt) {
    const testi = TESTI();
    const {_message: messaggio, _capsLockWarningLabel: maiuscole} = prompt;
    const cambia = () => {
        const nostro = testi.get(messaggio.text);
        if (nostro)
            messaggio.text = nostro;
    };
    messaggio.connect('notify::text', cambia);
    cambia();
    // Vicini al campo: sotto c'è Cambia utente.
    messaggio.translation_y = maiuscole.translation_y = -13 * St.ThemeContext.get_for_stage(global.stage).scale_factor;
    maiuscole.text = _('Maiuscole attive');
}

export function vestiBlocco(dialogo) {
    const {_clock: orologio, _otherUserButton: altro, _notificationsBox: avvisi, _menuButtons: tasti} = dialogo;

    // Il suggerimento si vede subito, in fondo allo schermo.
    const {_hint: invito} = orologio;
    orologio.remove_child(invito);
    invito.opacity = 255;
    dialogo.add_child(invito);
    orologio._updateHint = () => (invito.text = _('Premi un tasto o trascina in alto per sbloccare'));
    orologio._updateHint();

    // Cambia utente è un pulsante con il nome, sotto la password.
    tasti.remove_child(altro);
    altro.set({child: new St.Label({text: _('Cambia utente'), x_align: Clutter.ActorAlign.CENTER}),
        x_align: Clutter.ActorAlign.FILL, y_align: Clutter.ActorAlign.FILL});
    dialogo.add_child(altro);

    const metti = () => {
        const {x, y, width, height} = Main.layoutManager.primaryMonitor;
        const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        altro.set_position(x + Math.round(width / 2) - 100 * scala, y + Math.round(height * 760 / 1080));
        invito.set_position(x + Math.round((width - invito.get_preferred_width(-1)[1]) / 2), y + height - DAL_FONDO * scala);
    };
    Main.layoutManager.connectObject('monitors-changed', metti, altro);
    invito.connect('style-changed', metti);
    dialogo.connect('notify::mapped', metti);
    metti();

    const passaggio = dialogo._setTransitionProgress;
    dialogo._setTransitionProgress = function (quanto) {
        passaggio.call(this, quanto);
        altro.opacity = 255 * quanto;
        invito.translation_y = -21 * quanto;
        invito.visible = quanto < 1;
        invito.get_parent().set_child_above_sibling(invito, null);
        // Con il campo della password gli avvisi lasciano il posto.
        avvisi.opacity = 255 * (1 - quanto);
        avvisi.reactive = quanto < 1;
    };
    dialogo._setTransitionProgress(dialogo._adjustment.value);
}
