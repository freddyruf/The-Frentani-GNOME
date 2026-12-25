// Solo per le prove: esegue i comandi di pilota.py, uno alla volta, e fotografa.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';

import * as Main from '../main.js';
import {gvcFinto, pausa, puntatore} from './sonda.js';

const cartella = GLib.getenv('FRENTANI_PILOTA');

async function esegui(mouse, riga) {
    const [verbo, ...resto] = riga.split(' ');
    const n = resto.map(Number);
    if (verbo === 'muovi' || verbo === 'clic' || verbo === 'destro') {
        await mouse.muovi(n[0], n[1]);
        if (verbo !== 'muovi')
            await mouse.clic(verbo === 'destro' ? Clutter.BUTTON_SECONDARY : undefined);
    } else if (verbo === 'trascina') {
        await mouse.trascina(n.slice(0, 2), n.slice(2, 4));
    } else if (verbo === 'tasto') {
        // "Super_L", "Control_L+n": i nomi sono quelli di Clutter.KEY_*.
        const tasti = resto[0].split('+').map(nome => Clutter[`KEY_${nome}`]);
        tasti.slice(0, -1).forEach(t => mouse.tieni(t, true));
        await mouse.tasto(tasti.at(-1));
        tasti.slice(0, -1).forEach(t => mouse.tieni(t, false));
    } else if (verbo === 'scrivi') {
        for (const c of resto.join(' '))
            await mouse.tasto(Clutter.unicode_to_keysym(c.codePointAt(0)));
    } else if (verbo === 'attendi') {
        await pausa(n[0] * 1000);
    } else if (verbo !== 'foto') {
        throw new Error(`comando sconosciuto: ${riga}`);
    }
}

async function fotografa(percorso) {
    const flusso = Gio.File.new_for_path(percorso).replace(null, false, Gio.FileCreateFlags.NONE, null);
    await new Shell.Screenshot().screenshot(true, flusso);
    flusso.close(null);
}

export async function avvia() {
    const mouse = puntatore();
    await pausa(5000);
    // La prova non vede l'audio vero: tre uscite e tre ingressi finti.
    const audio = gvcFinto(), qs = Main.panel.statusArea.quickSettings;
    qs._volumeOutput.quickSettingsItems[0] = audio.uscite;
    qs._volumeInput.quickSettingsItems[0] = audio.ingressi;
    for (let numero = 1; ; numero++) {
        const comando = `${cartella}/comando-${numero}`;
        while (!GLib.file_test(comando, GLib.FileTest.EXISTS))
            await pausa(100);
        let errore = '';
        const testo = new TextDecoder().decode(GLib.file_get_contents(comando)[1]);
        if (testo === 'spegni') {
            GLib.file_set_contents(`${cartella}/fatto-${numero}`, '');
            global.context.terminate();
            return;
        }
        try {
            for (const riga of testo.split(';'))
                await esegui(mouse, riga.trim());
            await pausa(700);
            await fotografa(`${cartella}/passo-${numero}.png`);
        } catch (e) {
            errore = String(e);
        }
        GLib.file_set_contents(`${cartella}/fatto-${numero}`, errore);
    }
}
