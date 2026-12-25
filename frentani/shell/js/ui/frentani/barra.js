// Barra superiore: segno inclinato al posto di Attività e giunzione col legno.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';

import {BARRA_LIBERA, GIUNZIONE} from './misure.js';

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

function disegnaGiunzione(area) {
    const cr = area.get_context();
    const [larghezza] = area.get_surface_size();
    const Cairo = imports.cairo;
    for (const {y, altezza, colori} of GIUNZIONE.strati) {
        const alto = y - GIUNZIONE.y;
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
        new St.Widget({height: BARRA_LIBERA - 32, reactive: false}));

    const giunzione = new St.DrawingArea({
        name: 'frentani-giunzione',
        reactive: false,
        height: GIUNZIONE.altezza,
    });
    giunzione.connect('repaint', disegnaGiunzione);
    layoutManager.addTopChrome(giunzione,
        {trackFullscreen: true});

    const colloca = () => {
        const schermo = layoutManager.primaryMonitor;
        if (!schermo)
            return;
        giunzione.set_position(schermo.x, schermo.y + GIUNZIONE.y);
        giunzione.width = schermo.width;
    };
    layoutManager.connect('monitors-changed', colloca);
    colloca();
}
