// Quello che il Centro audio ricorda: scheda, preset e cavi staccati.
import GLib from 'gi://GLib';

const FILE = `${GLib.get_user_state_dir()}/frentani/audio.json`;

function leggi() {
    try {
        const [, dati] = GLib.file_get_contents(FILE);
        return JSON.parse(new TextDecoder().decode(dati));
    } catch {
        return {};
    }
}

export const stato = {scheda: 'uscita', preset: 'neutro', staccato: {}, ...leggi()};

export function salva() {
    GLib.mkdir_with_parents(GLib.path_get_dirname(FILE), 0o700);
    GLib.file_set_contents(FILE, JSON.stringify(stato));
}
