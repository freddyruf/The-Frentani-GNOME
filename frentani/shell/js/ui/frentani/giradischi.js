// La finestra piccola di Giradischi sta in basso a destra, sopra le altre:
// su Wayland un'app non può deciderlo da sé.
import * as Main from '../main.js';

const APP = 'org.frentani.Giradischi';

function sistema(finestra) {
    const {width, height} = finestra.get_frame_rect();
    if (width === 360 && height === 113) {
        const schermo = Main.layoutManager.monitors[finestra.get_monitor()] ??
            Main.layoutManager.primaryMonitor;
        finestra.move_frame(true, schermo.x + schermo.width - 381, schermo.y + schermo.height - 134);
        finestra.make_above();
    } else if (finestra.is_above()) {
        finestra.unmake_above();
    }
}

export function sistemaGiradischi() {
    global.display.connect('window-created', (_schermo, finestra) => {
        finestra.connect('size-changed', () => {
            if (finestra.get_gtk_application_id() === APP)
                sistema(finestra);
        });
    });
}
