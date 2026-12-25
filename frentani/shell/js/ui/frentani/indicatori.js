// Le icone delle app nella barra (54:54565): le gestisce ubuntu-appindicators,
// qui prendono posto, menu, suggerimento e il resto in «…».
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import * as PanelMenu from '../panelMenu.js';
import * as PopupMenu from '../popupMenu.js';
import {indicatoriInVista} from './logica.js';
import {vestiMenu} from './menu-barra.js';
import {testo} from './pezzi.js';
import {q} from './scala.js';
import {_} from './testi.js';

const RUOLO = 'appindicator-';
const RITARDO = 300;        // ms, suggerimento

let tutti = [];
let resto = null;

const nomeDi = tasto => tasto._indicator?.title || tasto._indicator?.accessibleName || tasto.accessible_name || _('App');

// Il suggerimento dell'app: [titolo, descrizione]. Molte app non lo danno.
function chiediSuggerimento(tasto, quando) {
    const proxy = tasto._indicator?._proxy;
    if (!proxy)
        return;
    Gio.DBus.session.call(proxy.g_name, proxy.g_object_path, 'org.freedesktop.DBus.Properties', 'Get',
        new GLib.Variant('(ss)', [proxy.g_interface_name, 'ToolTip']), null, Gio.DBusCallFlags.NONE, 1000, null,
        (bus, esito) => {
            let dati = [];
            try {
                dati = bus.call_finish(esito).recursiveUnpack()[0];
            } catch {
                // Senza suggerimento basta il nome.
            }
            const semplice = t => typeof t === 'string' ? t.replace(/<[^>]*>/g, '').trim() : '';
            quando(semplice(dati[2]), semplice(dati[3]));
        });
}

function suggerimento(tasto) {
    const etichetta = testo('frentani-suggerimento');
    etichetta.name = 'frentani-suggerimento';
    etichetta.hide();
    Main.uiGroup.add_child(etichetta);
    let attesa = 0;
    const via = () => {
        if (attesa)
            GLib.source_remove(attesa);
        attesa = 0;
        etichetta.hide();
    };
    tasto.connect('notify::hover', () => {
        via();
        if (!tasto.hover || tasto.menu?.isOpen)
            return;
        attesa = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, RITARDO, () => {
            attesa = 0;
            chiediSuggerimento(tasto, (titolo, descrizione) => {
                if (!tasto.hover || tasto.menu?.isOpen)
                    return;
                etichetta.text = [titolo || nomeDi(tasto), descrizione].filter(Boolean).join(' · ');
                etichetta.show();
                const [x, y] = tasto.get_transformed_position();
                const schermo = Main.layoutManager.primaryMonitor;
                etichetta.set_position(Math.round(Math.clamp(x + (tasto.width - etichetta.width) / 2,
                    schermo.x + 8, schermo.x + schermo.width - etichetta.width - 8)), Math.round(y + q(43)));
            });
        });
    });
    tasto.menu?.connect('open-state-changed', via);
    tasto.connect('destroy', () => {
        via();
        etichetta.destroy();
    });
}

function testa(tasto) {
    const {menu} = tasto;
    const nome = testo('frentani-indicatore-nome');
    const stato = testo('frentani-indicatore-stato');
    const righe = new St.BoxLayout({
        name: 'frentani-indicatore-testa', style_class: 'frentani-indicatore-testa',
        orientation: Clutter.Orientation.VERTICAL,
    });
    righe.add_child(nome);
    righe.add_child(stato);
    menu.box.insert_child_at_index(righe, 0);
    menu.connect('open-state-changed', (_m, aperto) => {
        if (!aperto)
            return;
        nome.text = nomeDi(tasto);
        stato.hide();
        chiediSuggerimento(tasto, (titolo, descrizione) => {
            stato.text = descrizione || (titolo !== nome.text ? titolo : '');
            stato.visible = stato.text !== '';
        });
    });
}

function aggiorna() {
    const attivi = tutti.filter(t => t.visible);
    const inVista = indicatoriInVista(attivi.map(t => ({
        attenzione: t._indicator?.status === 'NeedsAttention', scelto: t._frentaniScelto,
    })));
    attivi.forEach((t, i) => (t.container.visible = inVista[i]));
    resto.nascosti = attivi.filter((_, i) => !inVista[i]);
    resto.visible = resto.container.visible = resto.nascosti.length > 0;
}

function creaResto(panel) {
    resto = new PanelMenu.Button(0.5, _('Altre app'));
    resto.nascosti = [];
    resto.add_style_class_name('frentani-tasto-barra');
    resto.add_child(new St.Icon({icon_name: 'view-more-symbolic', style_class: 'system-status-icon'}));
    vestiMenu(resto.menu);
    resto.menu.connect('open-state-changed', (menu, aperto) => {
        if (!aperto)
            return;
        menu.removeAll();
        for (const tasto of resto.nascosti) {
            // La si porta nella barra e si apre lì il suo menu, finché serve.
            const voce = menu.addAction(nomeDi(tasto), () => {
                tasto._frentaniScelto = true;
                aggiorna();
                GLib.idle_add_once(GLib.PRIORITY_DEFAULT_IDLE, () => tasto.menu?.open());
            });
            voce.setOrnament(PopupMenu.Ornament.HIDDEN);
            const icona = new St.Icon({style_class: 'frentani-menu-icona'});
            const nome = tasto._indicator?.icon.name;
            if (nome)
                icona.gicon = Gio.icon_new_for_string(nome);
            else
                icona.icon_name = 'application-x-executable-symbolic';
            voce.insert_child_at_index(icona, 0);
        }
    });
    // PopupMenu non apre un menu vuoto: la prima volta serve una voce.
    resto.menu.addAction('', () => {});
    panel.addToStatusArea('frentani-altre-app', resto, 0, 'right');
}

function sistema(tasto) {
    tutti.push(tasto);
    tasto.add_style_class_name('frentani-tasto-barra');
    // L'estensione scrive i suoi margini sul tasto: valgono i nostri.
    tasto.set_style(null);
    tasto._updateCompactMode = () => {};
    suggerimento(tasto);
    if (tasto.menu?.box) {
        vestiMenu(tasto.menu);
        testa(tasto);
        tasto.menu.connect('open-state-changed', (_m, aperto) => {
            if (aperto || !tasto._frentaniScelto)
                return;
            tasto._frentaniScelto = false;
            aggiorna();
        });
    }
    tasto.connect('notify::visible', aggiorna);
    const stato = tasto._indicator?.connect('status', aggiorna);
    tasto.connect('destroy', () => {
        if (stato)
            tasto._indicator.disconnect(stato);
        tutti = tutti.filter(t => t !== tasto);
        aggiorna();
    });
    aggiorna();
}

export function sistemaIndicatori(panel) {
    const {addToStatusArea} = panel;
    creaResto(panel);
    aggiorna();
    panel.addToStatusArea = function (ruolo, tasto, ...altro) {
        const fatto = addToStatusArea.call(this, ruolo, tasto, ...altro);
        if (ruolo.startsWith(RUOLO) && !tutti.includes(tasto))
            sistema(tasto);
        return fatto;
    };
}
