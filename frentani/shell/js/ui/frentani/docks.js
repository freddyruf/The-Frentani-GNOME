// Un dock per schermo, secondo le opzioni di "Ubuntu Desktop" in Impostazioni
// (chiavi di dash-to-dock, lette anche se l'estensione è spenta).
import Gio from 'gi://Gio';
import St from 'gi://St';

import * as Main from '../main.js';
import {Avvisi} from './avvisi.js';
import {Dock} from './dock.js';
import {alCambio} from './scala.js';

const SCHEMA = 'org.gnome.shell.extensions.dash-to-dock';

export function avviaDock(layoutManager) {
    const schema = Gio.SettingsSchemaSource.get_default().lookup(SCHEMA, true);
    const settings = schema ? new Gio.Settings({settings_schema: schema}) : null;
    // Vale solo quello che l'utente ha scelto: il resto è il disegno di Figma.
    const scelta = (chiave, disegno) =>
        settings?.get_user_value(chiave)?.deepUnpack() ?? disegno;

    let docks = [], bloccato = false;
    const avvisi = new Avvisi(() => docks.forEach(dock => dock._segna()));
    const rifai = () => {
        docks.forEach(dock => dock.destroy());
        docks = [];
        // Con lo schermo bloccato il dock non c'è: non si aprono app senza password.
        bloccato = Main.sessionMode.isLocked;
        if (bloccato)
            return;
        const posizione = scelta('dock-position', 'BOTTOM');
        const connettore = scelta('preferred-monitor-by-connector', 'primary');
        let preferito = connettore === 'primary' ? -1
            : global.backend.get_monitor_manager().get_monitor_for_connector(connettore);
        if (preferito < 0)
            preferito = layoutManager.primaryIndex;
        const schermi = scelta('multi-monitor', false)
            ? layoutManager.monitors.map((_, i) => i)
            : [preferito];
        docks = schermi.filter(i => layoutManager.monitors[i]).map(schermo =>
            new Dock(layoutManager, {
                schermo,
                posizione: ['LEFT', 'RIGHT'].includes(posizione) ? posizione : 'BOTTOM',
                icona: scelta('dash-max-icon-size', 48),
                pannello: scelta('extend-height', false),
                fisso: scelta('dock-fixed', true),
                intelligente: scelta('intellihide', true),
                cestino: scelta('show-trash', false),
                dischi: scelta('show-mounts', false),
                rete: scelta('show-mounts-network', false),
            }, avvisi));
    };
    settings?.connect('changed', rifai);
    layoutManager.connect('monitors-changed', rifai);
    alCambio(rifai);
    Main.sessionMode.connect('updated', () => bloccato !== Main.sessionMode.isLocked && rifai());
    rifai();

    // Quanto Attività deve lasciare libero sotto per il dock.
    return () => {
        const dock = docks[0]?._opzioni;
        const {scale_factor: scala} = St.ThemeContext.get_for_stage(global.stage);
        return dock?.posizione === 'BOTTOM' ? (dock.icona + 60) * scala : 0;
    };
}
