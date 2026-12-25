// La Libreria nella Shell (riquadro nel dock, legno sotto lo scaffale), la giunzione e la griglia scura.
import Gio from 'gi://Gio';
import Shell from 'gi://Shell';

import * as Main from '../main.js';
import {ControlsState} from '../overviewControls.js';

export function prove({pausa, finche, primo, rettangolo, scatta, tutti, puntatore}) {
    async function libreria(cartella) {
        const mouse = puntatore();
        const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Libreria.desktop');
        const guarda = () => {
            const campo = primo(global.stage, 'frentani-dock-campo');
            const riquadro = primo(global.stage, 'frentani-dock-libreria');
            const legno = primo(global.stage, 'frentani-libreria-legno');
            const giunzione = primo(global.stage, 'frentani-giunzione');
            const finestra = app.get_windows()[0];
            const f = finestra && !finestra.minimized ? finestra.get_frame_rect() : null;
            return {
                campo: rettangolo(campo),
                riquadro: riquadro ? rettangolo(riquadro) : null,
                nelCampo: campo.get_children().filter(a => a.name === 'frentani-dock-app').map(a => a.accessible_name),
                trattini: tutti(global.stage, a => a.name === 'frentani-trattino').length,
                legno: legno?.visible ? rettangolo(legno) : null,
                giunzione: Math.round(giunzione.height),
                finestra: f ? [f.x, f.y, f.width, f.height] : null,
            };
        };
        // Un clic vero sul riquadro; se manca (prova che deve fallire) si apre l'app lo stesso.
        const clic = async () => {
            const riquadro = primo(global.stage, 'frentani-dock-libreria');
            if (!riquadro) {
                app.activate();
            } else {
                const [x, y, l, a] = rettangolo(riquadro);
                await mouse.muovi(x + l / 2, y + a / 2);
                await mouse.clic();
                await mouse.muovi(200, 500);
            }
            await pausa(1500);
        };
        const esito = {prima: guarda()};
        await clic();
        await finche(() => app.get_windows().length > 0, 100);
        await pausa(2500);
        esito.aperta = guarda();
        await scatta(`${cartella}/libreria.png`);
        await clic();
        esito.ridotta = guarda();
        await clic();
        esito.riportata = guarda();
        Main.overview.show();
        await pausa(1200);
        esito.attivita = guarda();
        Main.overview.hide();
        await pausa(800);
        app.request_quit();
        await pausa(1200);
        esito.chiusa = guarda();
        return esito;
    }
    // La giunzione sulla scrivania, sopra un'app ingrandita e nella griglia, chiara e scura.
    async function giunzione(cartella) {
        await scatta(`${cartella}/scrivania.png`);
        const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
        app.activate();
        await finche(() => app.get_windows().length > 0, 100);
        await pausa(800);
        app.get_windows()[0].maximize();
        await pausa(1500);
        await scatta(`${cartella}/ingrandita.png`);
        app.request_quit();
        await pausa(1200);
        const interfaccia = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        for (const [schema, nome] of [['default', 'chiara'], ['prefer-dark', 'scura']]) {
            interfaccia.set_string('color-scheme', schema);
            await pausa(800);
            Main.overview.show(ControlsState.APP_GRID);
            await pausa(2000);
            await scatta(`${cartella}/griglia-${nome}.png`);
            Main.overview.hide();
            await pausa(1000);
        }
        interfaccia.reset('color-scheme');
        return true;
    }
    return {libreria, giunzione};
}
