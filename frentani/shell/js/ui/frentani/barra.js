// Barra superiore: segno inclinato al posto di Attività e giunzione col legno.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';

import {BARRA_LIBERA, GIUNZIONE} from './misure.js';
import {alCambio, disegno, grande, ingrandisci, q} from './scala.js';

function segnoInclinato(attivita) {
    attivita.get_children().forEach(figlio => figlio.hide());
    // Un disegno vettoriale: ruotare un attore lascia i bordi scalettati.
    const segno = new St.Icon({
        name: 'frentani-segno',
        gicon: new Gio.FileIcon({
            file: Gio.File.new_for_uri(import.meta.url).get_parent()
                .resolve_relative_path('immagini-fisse/segno.svg'),
        }),
        x_align: Clutter.ActorAlign.START,
        y_align: Clutter.ActorAlign.START,
    });
    // Il contenitore dei pulsanti della barra dispone solo il primo figlio.
    attivita.insert_child_at_index(segno, 0);
}

// "inizio": la y del disegno da cui parte l'area; ciò che ne resta fuori viene tagliato.
function disegnaGiunzione(area, inizio) {
    const cr = area.get_context();
    const larghezza = disegno(area.get_surface_size()[0]);
    ingrandisci(cr);
    const Cairo = imports.cairo;
    for (const {y, altezza, colori} of GIUNZIONE.strati) {
        const alto = y - inizio;
        const sfumatura = new Cairo.LinearGradient(0, alto, 0, alto + altezza);
        for (const [posizione, r, g, b, a] of colori)
            sfumatura.addColorStopRGBA(posizione, r / 255, g / 255, b / 255, a);
        cr.setSource(sfumatura);
        cr.rectangle(0, alto, larghezza, altezza);
        cr.fill();
    }
    cr.$dispose();
}

export function creaBarra({panel, layoutManager}) {
    segnoInclinato(panel.statusArea.activities);

    // La barra è alta 32, ma le finestre cominciano a y 34.
    layoutManager.panelBox.orientation = Clutter.Orientation.VERTICAL;
    layoutManager.panelBox.add_child(
        grande(new St.Widget({reactive: false}), 1, BARRA_LIBERA - 32));

    // La giunzione è in due pezzi. Fino a y 34 è il sotto della barra (smusso e fessura) e sta davanti
    // a tutto; da lì in giù è la luce che cade sulla scrivania: sta sullo sfondo, dietro alle finestre.
    const striscia = (nome, da) => {
        const area = new St.DrawingArea({name: nome, reactive: false});
        area.connect('repaint', () => disegnaGiunzione(area, da));
        return area;
    };
    const fessura = striscia('frentani-giunzione', GIUNZIONE.y);
    const luce = striscia('frentani-giunzione-luce', BARRA_LIBERA);
    layoutManager.addTopChrome(fessura, {trackFullscreen: true});
    layoutManager._backgroundGroup.add_child(luce);

    const colloca = () => {
        const schermo = layoutManager.primaryMonitor;
        if (!schermo)
            return;
        fessura.set_position(schermo.x, schermo.y + q(GIUNZIONE.y));
        fessura.set_size(schermo.width, q(BARRA_LIBERA) - q(GIUNZIONE.y));
        luce.set_position(schermo.x, schermo.y + q(BARRA_LIBERA));
        luce.set_size(schermo.width, q(GIUNZIONE.y + GIUNZIONE.altezza) - q(BARRA_LIBERA));
    };
    layoutManager.connect('monitors-changed', colloca);
    alCambio(colloca);
    colloca();
}
