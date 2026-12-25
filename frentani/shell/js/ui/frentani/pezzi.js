// Pezzi comuni dei pannelli sul metallo: fondo, levetta, pulsanti, righe.
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';
import Cairo from 'cairo';

import {grande, misura, q} from './scala.js';

export function immagine(nome) {
    return Gio.File.new_for_uri(import.meta.url).get_parent()
        .resolve_relative_path(`immagini/${nome}`);
}

function rettangoloSmussato(cr, larghezza, altezza, r) {
    cr.newSubPath();
    cr.arc(larghezza - r, r, r, -Math.PI / 2, 0);
    cr.arc(larghezza - r, altezza - r, r, 0, Math.PI / 2);
    cr.arc(r, altezza - r, r, Math.PI / 2, Math.PI);
    cr.arc(r, r, r, Math.PI, 3 * Math.PI / 2);
    cr.closePath();
}

// Il fondo dei pannelli: nero metallico quasi grigio, con gli angoli a 21.
export function fondoMetallo() {
    const fondo = new St.DrawingArea();
    fondo.connect('repaint', () => {
        const cr = fondo.get_context();
        const [larghezza, altezza] = fondo.get_surface_size();
        const luce = new Cairo.LinearGradient(0, 0, 0, altezza);
        [[0, 0x38, 0x39, 0x3c], [0.45, 0x2d, 0x2e, 0x31], [1, 0x27, 0x28, 0x2a]]
            .forEach(([dove, r, g, b]) => luce.addColorStopRGBA(dove, r / 255, g / 255, b / 255, 1));
        rettangoloSmussato(cr, larghezza, altezza, q(21));
        cr.setSource(luce);
        cr.fill();
        cr.$dispose();
    });
    return fondo;
}

// Fondo di una scheda: nero 55%, contorno chiaro e, se accesa, la luce calda
// che scende dal bordo superiore.
export function fondoScheda(accesa, raggio = 13) {
    const fondo = new St.DrawingArea();
    fondo.connect('repaint', () => {
        const cr = fondo.get_context();
        const [larghezza, altezza] = fondo.get_surface_size();
        rettangoloSmussato(cr, larghezza, altezza, q(raggio));
        cr.setSourceRGBA(0, 0, 0, 0.55);
        cr.fillPreserve();
        if (accesa()) {
            cr.save();
            cr.clipPreserve();
            cr.translate(larghezza / 2, 0);
            cr.scale(larghezza * 0.6, altezza);
            const luce = new Cairo.RadialGradient(0, 0, 0, 0, 0, 1);
            const [r, g, b] = [255 / 255, 181 / 255, 92 / 255];
            luce.addColorStopRGBA(0, r, g, b, 0.55);
            luce.addColorStopRGBA(0.5, r, g, b, 0.2);
            luce.addColorStopRGBA(1, r, g, b, 0);
            cr.setSource(luce);
            cr.paint();
            cr.restore();
        }
        rettangoloSmussato(cr, larghezza, altezza, q(raggio));
        cr.setSourceRGBA(1, 1, 1, 0.1);
        cr.setLineWidth(1);
        cr.stroke();
        cr.$dispose();
    });
    return fondo;
}

export function testo(classe, contenuto = '') {
    const etichetta = new St.Label({style_class: classe, text: contenuto});
    etichetta.clutter_text.ellipsize = Pango.EllipsizeMode.END;
    return etichetta;
}

// Posizione e misure sono quelle del disegno: le ingrandisce scala.js.
export function metti(padre, figlio, x, y, larga, alta) {
    misura(figlio, larga === undefined ? {x, y} : {x, y, larga, alta});
    padre.add_child(figlio);
    return figlio;
}

export function pulsante(classe, etichetta, azione, params = {}) {
    const tasto = new St.Button({
        style_class: classe, can_focus: true, accessible_name: etichetta,
        label: etichetta, ...params,
    });
    tasto.connect('clicked', azione);
    return tasto;
}

// La levetta: su = acceso. Il passaggio si ferma al centro per 90 ms, contati dal
// fotogramma che lo mostra: se la Shell è occupata il centro si vede lo stesso.
export class Levetta {
    constructor(larghezza, altezza) {
        this._posizione = this._prima = this._corsa = null;
        this._attesa = 0;
        this.actor = grande(new St.Widget({name: 'frentani-leva'}), larghezza, altezza);
        this.actor.connect('destroy', () => {
            this._corsa?.stop();
            this._basta();
        });
    }

    _basta() {
        if (this._attesa)
            GLib.source_remove(this._attesa);
        this._attesa = 0;
    }

    _disegna(posizione) {
        this.actor.style = `background-image: url("${immagine(`levetta-${posizione}.png`).get_uri()}");` +
            'background-size: contain;';
    }

    // posizione: 'su', 'centrale' o 'giu'
    porta(posizione) {
        this._basta();
        if (posizione === this._posizione)
            return;
        const prima = this._posizione;
        this._posizione = posizione;
        if (prima === null || !this.actor.mapped || !St.Settings.get().enable_animations) {
            this._corsa?.stop();
            this._corsa = null;
            this._disegna(posizione);
        } else if (!this._corsa && prima === 'centrale') {
            this._disegna(posizione);
        } else if (!this._corsa) {
            this._prima = prima;
            this._disegna('centrale');
            this._corsa = new Clutter.Timeline({actor: this.actor, duration: 90});
            this._corsa.connect('completed', () => {
                this._corsa = null;
                this._disegna(this._posizione);
            });
            this._corsa.start();
        }
    }

    // Finché non arriva la risposta sta al centro; dopo 5 s torna dov'era.
    aspetta(origine = this._posizione, scade = GLib.get_monotonic_time() + 5e6) {
        this.porta('centrale');
        this._sospesa = {origine, scade};
        const resta = Math.max(0, (scade - GLib.get_monotonic_time()) / 1000);
        this._attesa = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, resta, () => {
            this._attesa = 0;
            this.porta(origine);
        });
    }

    get inAttesa() {
        return this._attesa !== 0;
    }

    // L'ultima posizione che si è vista per intero, e la risposta che manca.
    get stato() {
        return {vista: this._corsa ? this._prima : this._posizione, ...this.inAttesa ? this._sospesa : {}};
    }

    // La pagina è stata rifatta: la levetta nuova riparte da dov'era la vecchia.
    riparti({vista, origine, scade}) {
        const fine = this._posizione;
        if (origine === fine) {
            this.aspetta(origine, scade);
        } else if (vista !== fine) {
            this._posizione = vista;
            this.porta(fine);
        }
    }
}

export function ruoloInterruttore(tasto) {
    tasto.accessible_role = Atk.Role.TOGGLE_BUTTON;
}

export const CENTRATO = Clutter.ActorAlign.CENTER;
