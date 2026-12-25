// Risposta in linea (07-notifiche.md): la dichiara la Shell, la chiede l'app con l'azione "inline-reply".
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import * as Main from '../main.js';
import {_} from './testi.js';

const POSTO = '/org/freedesktop/Notifications';
const NOME = 'org.freedesktop.Notifications';
const AZIONE = 'inline-reply';

export function abilitaRisposte() {
    const servizio = Main.notificationDaemon._fdoNotificationDaemon;
    // Le app parlano con un servizio che gira a parte e che inoltra solo i segnali che conosce:
    // al suo posto parte il nostro, uguale più la risposta.
    try {
        Gio.Subprocess.new(['gjs', '-m', import.meta.url.replace(/[^/]*$/, 'servizio-notifiche.js'), '--replace'],
            Gio.SubprocessFlags.NONE);
    } catch (e) {
        logError(e, 'Risposta in linea non disponibile');
        return;
    }

    const capacita = servizio.GetCapabilities;
    servizio.GetCapabilities = () => [...capacita.call(servizio), AZIONE];

    const notifica = servizio.NotifyAsync;
    servizio.NotifyAsync = (parametri, invocazione) => {
        const [, sostituisce, , , , azioni, indizi] = parametri;
        const chiavi = azioni.filter((_a, i) => i % 2 === 0);
        const dove = chiavi.indexOf(AZIONE);
        if (dove >= 0 && !azioni[dove * 2 + 1])
            azioni[dove * 2 + 1] = _('Rispondi');
        const ident = servizio._notifications.has(sostituisce) ? sostituisce : servizio._nextNotificationId;
        const segnaposto = indizi['x-kde-reply-placeholder-text']?.deepUnpack();
        notifica.call(servizio, parametri, invocazione);
        const nota = servizio._notifications.get(ident);
        if (dove < 0 || !nota)
            return;
        const azione = nota.actions[chiavi.slice(0, dove).filter(c => c !== 'default').length];
        azione.activate = () => {};
        azione.frentaniRisposta = {
            segnaposto,
            // Solo al servizio, che la passa all'app: nessun altro sul bus deve leggere la risposta.
            invia: testo => Gio.DBus.session.emit_signal('org.gnome.Shell.Notifications', POSTO, NOME, 'NotificationReplied',
                new GLib.Variant('(us)', [ident, testo])),
        };
    };
}
