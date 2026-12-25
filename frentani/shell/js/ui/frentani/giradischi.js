// La finestra piccola di Giradischi sta in basso a destra, sopra le altre:
// su Wayland un'app non può deciderlo da sé.
import * as Main from '../main.js';

const APP = 'org.frentani.Giradischi';

function sistema(finestra) {
    const {width, height} = finestra.get_frame_rect();
    // 360×113, più grande se lo è il testo: si riconosce dalle proporzioni.
    if (Math.abs(width / height - 360 / 113) < 0.05) {
        const schermo = Main.layoutManager.monitors[finestra.get_monitor()] ??
            Main.layoutManager.primaryMonitor;
        finestra.move_frame(true, schermo.x + schermo.width - width - 21, schermo.y + schermo.height - height - 21);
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
