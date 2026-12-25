// Cambio finestra (42:1916): miniatura e nome in caselle da 155, fino al 90% dello schermo.
import Clutter from 'gi://Clutter';
import Pango from 'gi://Pango';
import St from 'gi://St';

import * as Main from '../main.js';
import {SwitcherPopup} from '../switcherPopup.js';

const LARGA = 129, ALTA = 98;

// Chiamata da altTab.js per ogni finestra dell'elenco di Alt+Tab.
export function vestiFinestra(voce, finestra) {
    const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
    const copia = voce._icon.get_first_child();
    if (copia instanceof Clutter.Clone) {
        const [larga, alta] = finestra.get_size();
        const quanto = Math.min(1, LARGA * scala / larga, ALTA * scala / alta);
        copia.set_size(larga * quanto, alta * quanto);
    }
    voce._icon.set_size(LARGA * scala, ALTA * scala);
    voce.label.set({x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.END, y_expand: true});
    voce.label.clutter_text.ellipsize = Pango.EllipsizeMode.END;
    voce.add_child(voce.label);
}

export function sistemaCambio() {
    const {show} = SwitcherPopup.prototype;
    SwitcherPopup.prototype.show = function (...argomenti) {
        const margine = Math.round(Main.layoutManager.primaryMonitor.width * 0.05 /
            St.ThemeContext.get_for_stage(global.stage).scale_factor);
        this.style = `padding: 0 ${margine}px;`;
        return show.apply(this, argomenti);
    };
}
