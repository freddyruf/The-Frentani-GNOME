// L'ingrandimento vivo: tutte le misure del disegno passano di qui e seguono
// carattere, dimensione del testo, scala e schermo dell'utente.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import {adattaStile, CARATTERE, ingrandimento, leggiCarattere} from './misure.js';

const interfaccia = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
const chiAscolta = [];
let quanto = 1;     // per icone e fogli di stile: St aggiunge da sé la scala dello schermo
let vero = 1;       // per posizioni e misure degli attori

// Dal disegno ai pixel, e ritorno.
export const q = n => vero === 1 ? n : Math.round(n * vero);
export const qi = n => quanto === 1 ? n : Math.round(n * quanto);
export const disegno = n => n / vero;
// Per disegnare con Cairo alle misure di Figma.
export const ingrandisci = cr => cr.scale(vero, vero);

function applica(attore) {
    const {x, y, larga, alta} = attore.misureFrentani;
    if (x !== undefined)
        attore.set_position(q(x), q(y));
    if (larga !== undefined)
        attore.set_size(q(larga), q(alta));
}

// Le misure del disegno restano sull'attore: se cambia l'ingrandimento le riprende.
export function misura(attore, misure) {
    attore.misureFrentani = {...attore.misureFrentani, ...misure};
    applica(attore);
    return attore;
}

export const grande = (attore, larga, alta) => misura(attore, {larga, alta});

// Per ciò che resta in vita e non passa da `misura`: barra, dock.
export const alCambio = fai => chiAscolta.push(fai);

function calcola() {
    const {primaryMonitor: schermo} = Main.layoutManager;
    const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
    const {famiglia, punti} = leggiCarattere(interfaccia.get_string('font-name'));
    const testo = interfaccia.get_double('text-scaling-factor');
    if (schermo)
        quanto = ingrandimento({punti, testo, larga: schermo.width / scala, alta: schermo.height / scala});
    vero = quanto * scala;
    return {quanto, testo, famiglia, fissa: leggiCarattere(interfaccia.get_string('monospace-font-name')).famiglia, vero};
}

const nostro = Gio.File.new_for_uri(import.meta.url).get_parent().get_child('stile.css');
let caricato = null;

function vesti(scelte) {
    const serie = scelte.quanto === scelte.testo && scelte.quanto === 1 &&
        scelte.famiglia === CARATTERE.famiglia && scelte.fissa === CARATTERE.fissa;
    let foglio = nostro;
    if (!serie) {
        try {
            const css = new TextDecoder().decode(nostro.load_contents(null)[1]);
            foglio = Gio.File.new_for_path(`${GLib.get_user_runtime_dir()}/frentani-stile.css`);
            foglio.replace_contents(adattaStile(css, {...scelte, cartella: nostro.get_parent().get_uri()}),
                null, false, Gio.FileCreateFlags.REPLACE_DESTINATION, null);
        } catch (e) {
            logError(e, 'Foglio di stile adattato');
            foglio = nostro;
        }
    }
    const tema = St.ThemeContext.get_for_stage(global.stage).get_theme();
    if (caricato)
        tema.unload_stylesheet(caricato);
    tema.load_stylesheet(foglio);
    caricato = foglio;
}

function rimisura(attore) {
    if (attore.misureFrentani)
        applica(attore);
    attore.get_children().forEach(rimisura);
}

export function seguiMisure() {
    let scelte = calcola();
    vesti(scelte);
    const aggiorna = () => {
        const nuove = calcola();
        if (JSON.stringify(nuove) === JSON.stringify(scelte))
            return;
        scelte = nuove;
        // I pannelli si rifanno a ogni apertura: quello aperto si chiude.
        Main.panel.menuManager.activeMenu?.close();
        vesti(scelte);
        rimisura(Main.uiGroup);
        chiAscolta.forEach(fai => fai());
    };
    for (const chiave of ['font-name', 'monospace-font-name', 'text-scaling-factor'])
        interfaccia.connect(`changed::${chiave}`, aggiorna);
    Main.layoutManager.connect('monitors-changed', aggiorna);
    St.ThemeContext.get_for_stage(global.stage).connect('notify::scale-factor', aggiorna);
}
