// La Libreria è una schermata. Finché è lei in vista il legno scende sotto lo scaffale fino in
// fondo, dietro al dock.
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import {LIBRERIA} from './logica.js';

export function sistemaLibreria(layoutManager) {
    const legno = new St.Widget({
        name: 'frentani-libreria-legno', style_class: 'frentani-libreria-legno', visible: false});
    global.window_group.add_child(legno);

    // La finestra della Libreria, se è lei la più in alto fra quelle che riempiono lo schermo.
    const inVista = () => {
        if (Main.overview.visible)
            return null;
        const spazio = global.workspace_manager.get_active_workspace();
        const prima = global.display.sort_windows_by_stacking(spazio.list_windows()).reverse()
            .find(f => f.get_monitor() === layoutManager.primaryIndex && f.showing_on_its_workspace() &&
                (f.is_maximized() || f.is_fullscreen()));
        return prima && Shell.WindowTracker.get_default().get_window_app(prima)?.id === LIBRERIA
            ? prima : null;
    };

    const aggiorna = () => {
        const attore = inVista()?.get_compositor_private();
        legno.visible = !!attore;
        if (!attore)
            return;
        const schermo = layoutManager.primaryMonitor;
        legno.set_position(schermo.x, schermo.y);
        legno.set_size(schermo.width, schermo.height);
        global.window_group.set_child_below_sibling(legno, attore);
    };

    global.display.connect('restacked', aggiorna);
    for (const segnale of ['map', 'destroy', 'minimize', 'unminimize', 'size-changed'])
        global.window_manager.connect(segnale, () => aggiorna());
    global.workspace_manager.connect('active-workspace-changed', aggiorna);
    Main.overview.connect('showing', aggiorna);
    Main.overview.connect('hidden', aggiorna);
    layoutManager.connect('monitors-changed', aggiorna);
}
