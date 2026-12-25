// Il mixer: un filtro PipeWire in un processo a parte, così un suo guasto non
// ferma l'audio. "Neutro" lo spegne del tutto.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {LEGATO, NODO_MIXER, confFiltro, parametri} from './audio-logica.js';
import {salva, stato} from './audio-stato.js';

let processo = null;
let guasto = false;
const ascoltatori = new Set();

export const mixerDisponibile = () => !guasto &&
    !!GLib.find_program_in_path('pipewire') && !!GLib.find_program_in_path('pw-cli');

export function ascoltaMixer(fai) {
    ascoltatori.add(fai);
    return () => ascoltatori.delete(fai);
}

const avvisa = () => ascoltatori.forEach(fai => fai());

function ferma() {
    const vecchio = processo;
    processo = null;
    vecchio?.force_exit();
}

function avvia(preset) {
    const conf = `${GLib.get_user_runtime_dir()}/frentani-mixer.conf`;
    GLib.file_set_contents(conf, confFiltro(preset));
    const nuovo = Gio.Subprocess.new([...LEGATO, 'pipewire', '-c', conf],
        Gio.SubprocessFlags.STDOUT_SILENCE);
    processo = nuovo;
    nuovo.wait_async(null, () => {
        // Uscito senza che lo fermassimo: il mixer non parte.
        if (processo !== nuovo)
            return;
        processo = null;
        guasto = true;
        stato.preset = 'neutro';
        salva();
        avvisa();
    });
}

export function scegliPreset(preset) {
    stato.preset = preset;
    salva();
    try {
        if (preset === 'neutro')
            ferma();
        else if (!processo)
            avvia(preset);
        else
            Gio.Subprocess.new(['pw-cli', 'set-param', NODO_MIXER, 'Props', parametri(preset)],
                Gio.SubprocessFlags.STDOUT_SILENCE);
    } catch (errore) {
        logError(errore);
        guasto = true;
        stato.preset = 'neutro';
    }
    avvisa();
}

// Alla partenza della Shell riprende il preset scelto.
export function riprendiMixer() {
    if (stato.preset !== 'neutro' && mixerDisponibile())
        scegliPreset(stato.preset);
}
