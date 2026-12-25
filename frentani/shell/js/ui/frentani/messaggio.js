// Il messaggio in alto dopo un'azione sui file (Figma 53:32097): due righe e un
// pulsante, 8 secondi. Lo chiedono File e la scrivania dal bus, e sanno se è stato premuto.
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';

import * as Main from '../main.js';

const DURATA = 8000;
const INTERFACCIA = `<node><interface name="org.frentani.Messaggio"><method name="Mostra">
<arg type="s" direction="in" name="titolo"/><arg type="s" direction="in" name="testo"/>
<arg type="s" direction="in" name="pulsante"/><arg type="b" direction="out" name="premuto"/>
</method></interface></node>`;

let oggetto = null;  // va tenuto: senza un riferimento sparisce dal bus alla prima pulizia della memoria
let ora = null;  // {riquadro, chiudi} del messaggio sullo schermo

export function mostra(titolo, testo, pulsante, fatto = () => {}) {
    ora?.chiudi(false);
    if (Main.sessionMode.isLocked) {
        fatto(false);
        return null;
    }
    const riquadro = new St.BoxLayout({
        name: 'frentani-messaggio', style_class: 'frentani-messaggio', reactive: true, track_hover: true,
        accessible_role: Atk.Role.NOTIFICATION, accessible_name: testo ? `${titolo}. ${testo}` : titolo,
    });
    const scritte = new St.BoxLayout({
        orientation: Clutter.Orientation.VERTICAL, x_expand: true, y_align: Clutter.ActorAlign.CENTER,
        style_class: 'frentani-messaggio-scritte',
    });
    for (const [scritta, classe] of [[titolo, 'frentani-messaggio-titolo'], [testo, 'frentani-messaggio-testo']]) {
        if (!scritta)
            continue;
        const riga = new St.Label({text: scritta, style_class: classe});
        riga.clutter_text.ellipsize = Pango.EllipsizeMode.MIDDLE;
        scritte.add_child(riga);
    }
    riquadro.add_child(scritte);

    let attesa = 0;
    const chiudi = premuto => {
        if (ora?.riquadro !== riquadro)
            return;
        ora = null;
        GLib.source_remove(attesa);
        Main.ctrlAltTabManager.removeGroup(riquadro);
        Main.layoutManager.removeChrome(riquadro);
        riquadro.destroy();
        fatto(premuto);
    };
    if (pulsante) {
        const tasto = new St.Button({
            label: pulsante, style_class: 'frentani-messaggio-tasto', can_focus: true, y_align: Clutter.ActorAlign.CENTER,
        });
        tasto.connect('clicked', () => chiudi(true));
        riquadro.add_child(tasto);
    }
    riquadro.connect('key-press-event', (_a, evento) => {
        if (evento.get_key_symbol() !== Clutter.KEY_Escape)
            return Clutter.EVENT_PROPAGATE;
        chiudi(false);
        return Clutter.EVENT_STOP;
    });

    Main.layoutManager.addTopChrome(riquadro);
    const {x, width} = Main.layoutManager.primaryMonitor;
    const area = Main.layoutManager.getWorkAreaForMonitor(Main.layoutManager.primaryIndex);
    riquadro.set_position(x + Math.floor((width - riquadro.width) / 2), area.y + 16);
    // Ctrl+Alt+Tab ci porta la tastiera, come alla barra.
    if (pulsante)
        Main.ctrlAltTabManager.addGroup(riquadro, titolo, 'edit-undo-symbolic');
    // Non sparisce sotto il puntatore né mentre ha la tastiera.
    attesa = GLib.timeout_add(GLib.PRIORITY_DEFAULT, DURATA, () => {
        const fuoco = global.stage.key_focus;
        if (riquadro.hover || (fuoco && riquadro.contains(fuoco)))
            return GLib.SOURCE_CONTINUE;
        chiudi(false);
        return GLib.SOURCE_REMOVE;
    });
    ora = {riquadro, chiudi};
    return riquadro;
}

export function ascoltaMessaggi() {
    oggetto = Gio.DBusExportedObject.wrapJSObject(INTERFACCIA, {
        MostraAsync([titolo, testo, pulsante], invito) {
            mostra(titolo, testo, pulsante, premuto => invito.return_value(GLib.Variant.new('(b)', [premuto])));
        },
    });
    oggetto.export(Gio.DBus.session, '/org/frentani/Messaggio');
}
