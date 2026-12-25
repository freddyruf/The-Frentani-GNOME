// Pezzi comuni dei pannelli sul metallo: fondo, levetta, pulsanti, righe.
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';
import Cairo from 'cairo';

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

let metallo = null;

// Cairo legge solo file veri: la texture sta nelle risorse, la si copia una volta.
function caricaPng(nome) {
    const copia = Gio.File.new_for_path(`${GLib.get_user_runtime_dir()}/frentani-${nome}`);
    const [, dati] = immagine(nome).load_contents(null);
    copia.replace_contents(dati, null, false, Gio.FileCreateFlags.PRIVATE, null);
    return Cairo.ImageSurface.createFromPNG(copia.get_path());
}

// Il fondo dei pannelli: metallo nero opaco con gli angoli a 21.
export function fondoMetallo() {
    const fondo = new St.DrawingArea();
    fondo.connect('repaint', () => {
        metallo ??= caricaPng('metallo.png');
        const cr = fondo.get_context();
        const [larghezza, altezza] = fondo.get_surface_size();
        rettangoloSmussato(cr, larghezza, altezza, 21);
        cr.setSourceSurface(metallo, 0, 0);
        cr.fill();
        cr.$dispose();
    });
    return fondo;
}

// Fondo di una scheda: nero 55%, contorno chiaro e, se accesa, la luce calda
// che scende dal bordo superiore.
export function fondoScheda(accesa) {
    const fondo = new St.DrawingArea();
    fondo.connect('repaint', () => {
        const cr = fondo.get_context();
        const [larghezza, altezza] = fondo.get_surface_size();
        rettangoloSmussato(cr, larghezza, altezza, 13);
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
        rettangoloSmussato(cr, larghezza, altezza, 13);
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

export function metti(padre, figlio, x, y, larghezza, altezza) {
    figlio.set_position(x, y);
    if (larghezza !== undefined)
        figlio.set_size(larghezza, altezza);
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

// La levetta: su = acceso. Il passaggio passa dal centro per 90 ms.
export class Levetta {
    constructor(larghezza, altezza) {
        this._posizione = null;
        this._attesa = 0;
        this.actor = new St.Widget({
            name: 'frentani-leva', width: larghezza, height: altezza,
        });
        this.actor.connect('destroy', () => this._ferma());
    }

    _ferma() {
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
        if (posizione === this._posizione)
            return;
        const prima = this._posizione;
        this._posizione = posizione;
        this._ferma();
        const salta = prima === null || prima === 'centrale' || posizione === 'centrale' ||
            !St.Settings.get().enable_animations;
        if (salta) {
            this._disegna(posizione);
            return;
        }
        this._disegna('centrale');
        this._attesa = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 90, () => {
            this._attesa = 0;
            this._disegna(posizione);
            return GLib.SOURCE_REMOVE;
        });
    }
}

export function ruoloInterruttore(tasto) {
    tasto.accessible_role = Atk.Role.TOGGLE_BUTTON;
}

export const CENTRATO = Clutter.ActorAlign.CENTER;
