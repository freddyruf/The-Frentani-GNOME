// La finestrella di volume, luminosità e simili (Figma 65:83290). Prende il
// posto di quella di GNOME con gli stessi comandi.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';

import {angoloManopola} from './audio-logica.js';
import {INDICE} from './manopola.js';
import {fondoMetallo, immagine, metti, testo} from './pezzi.js';
import {_, formato} from './testi.js';

const SCOMPARSA = 1500;
const SVANISCE = 100;

const uscitaInUso = () => {
    const uscita = Main.panel.statusArea.quickSettings?._volumeOutput
        ?.quickSettingsItems[0]?._control?.get_default_sink();
    // PipeWire senza dispositivi ne mette uno finto.
    return uscita?.get_name?.() === 'auto_null' ? null : uscita;
};

function nomeUscita(uscita) {
    return uscita?.get_ports?.().length
        ? uscita.get_port()?.human_port : uscita?.get_description();
}

const Finestrella = {
    crea(indiceSchermo) {
        const actor = new St.Widget({
            name: 'frentani-finestrella', visible: false, reactive: false,
            width: 377, height: 89,
        });
        Main.uiGroup.add_child(actor);
        let dati = {};
        let attesa = 0;

        const ferma = () => {
            if (attesa)
                GLib.source_remove(attesa);
            attesa = 0;
        };
        const nascondi = () => {
            ferma();
            actor.ease({opacity: 0, duration: SVANISCE, onComplete: () => {
                actor.hide();
                global.compositor.enable_unredirect();
            }});
        };

        const disegna = () => {
            actor.destroy_all_children();
            metti(actor, fondoMetallo(), 0, 0, 377, 89);
            const nomi = dati.icona?.get_names?.() ?? [];
            const e = prefisso => nomi.some(n => n.startsWith(prefisso));
            let livello = dati.livello;
            const uscita = uscitaInUso();
            const volume = e('audio-volume');
            // Manca l'uscita, o il microfono è spento: niente tacche accese.
            const nessuna = volume && !uscita && !dati.etichetta;
            const microfonoSpento = e('microphone-sensitivity-muted');
            const muto = e('audio-volume-muted');
            if (nessuna || microfonoSpento || muto)
                livello = 0;
            const percento = livello === null ? null : Math.round(livello * 100);

            let etichetta = dati.etichetta;
            if (nessuna) {
                etichetta = _('Nessuna uscita');
            } else if (volume) {
                const nome = etichetta ?? nomeUscita(uscita);
                etichetta = muto ? _('Muto') : nome ? formato(_('Volume · {}'), nome) : _('Volume');
            } else if (e('microphone')) {
                etichetta = microfonoSpento ? _('Microfono spento') : _('Microfono');
            } else if (e('display-brightness')) {
                etichetta ??= _('Luminosità');
            } else if (e('keyboard-brightness')) {
                etichetta ??= _('Tastiera');
            }

            if (volume) {
                const manopola = metti(actor, new St.Widget({
                    name: 'frentani-manopola',
                    style: `background-image: url("${immagine('rotella.png').get_uri()}");` +
                        'background-size: contain;',
                }), 14, 14, 60, 60);
                manopola.set_pivot_point(0.5, 0.5);
                manopola.rotation_angle_z = INDICE + angoloManopola(
                    // Muto: la manopola resta dov'era.
                    muto && uscita ? uscita.volume / 65536 : livello ?? 0);
            } else if (dati.icona) {
                metti(actor, new St.Icon({gicon: dati.icona, icon_size: 34}), 27, 27, 34, 34);
            }

            const titolo = testo('frentani-finestrella-etichetta',
                (etichetta ?? '').toLocaleUpperCase());
            titolo.name = 'frentani-finestrella-etichetta';
            metti(actor, titolo, 89, livello === null ? 38 : 18, 265, 14);
            if (livello === null)
                return;

            // Una tacca ogni 5%; oltre il 100% le ultime diventano rosse.
            const accese = Math.min(21, Math.round(percento / 5));
            const rosse = percento > 100
                ? 1 + Math.round(20 * (percento - 100) / 100) : accese ? 1 : 0;
            for (let i = 0; i < 21; i++) {
                const rossa = i < accese && i >= accese - rosse;
                const ultima = i === accese - 1;
                const tacca = new St.Widget({
                    name: 'frentani-tacca',
                    style_class: `frentani-tacca ${i < accese ? 'accesa' : ''} ${rossa ? 'rossa' : ''}`,
                });
                metti(actor, tacca, 89 + i * 10, ultima ? 40 : 45, 5, ultima ? 26 : 21);
            }
            const valore = testo('frentani-finestrella-valore',
                nessuna ? '–' : microfonoSpento ? 'OFF' : `${percento}%`);
            valore.name = 'frentani-finestrella-valore';
            metti(actor, valore, 298, 40, 68, 26);
        };

        actor.connect('destroy', ferma);
        return {
            actor,
            setIcon: icona => (dati = {icona, etichetta: null, livello: null}),
            setLabel: etichetta => (dati.etichetta = etichetta ?? null),
            setMaxLevel: () => {},
            setLevel: livello => (dati.livello = livello ?? null),
            show() {
                if (!dati.icona)
                    return;
                disegna();
                const schermo = Main.layoutManager.monitors[indiceSchermo];
                // In Figma finisce 137 px sopra il bordo, sopra il dock.
                actor.set_position(
                    schermo.x + Math.floor((schermo.width - 377) / 2) + 1,
                    schermo.y + schermo.height - 137 - 89);
                actor.remove_all_transitions();
                Main.uiGroup.set_child_above_sibling(actor, null);
                if (!actor.visible) {
                    // Sopra le app a schermo intero, come quella di GNOME.
                    global.compositor.disable_unredirect();
                    actor.opacity = 0;
                    actor.show();
                }
                actor.ease({opacity: 255, duration: SVANISCE});
                ferma();
                attesa = GLib.timeout_add(GLib.PRIORITY_DEFAULT, SCOMPARSA, () => {
                    attesa = 0;
                    nascondi();
                    return GLib.SOURCE_REMOVE;
                });
            },
            cancel() {
                if (attesa)
                    nascondi();
            },
            destroy: () => actor.destroy(),
        };
    },
};

export function sostituisciFinestrella() {
    const gestore = Main.osdWindowManager;
    const rimpiazza = () => {
        gestore._osdWindows.forEach((finestra, i) => {
            if (finestra && !finestra.actor) {
                finestra.destroy();
                gestore._osdWindows[i] = Finestrella.crea(i);
            }
        });
    };
    // GNOME ne aggiunge una per ogni nuovo schermo: si rimpiazza subito dopo.
    Main.layoutManager.connect('monitors-changed', rimpiazza);
    rimpiazza();
    // Una sola, sullo schermo con il puntatore.
    gestore.showAll = (icona, etichetta, livello, massimo) =>
        gestore.showOne(global.display.get_current_monitor(), icona, etichetta, livello, massimo);
}
