// Scheda Cavi: un cavo unisce il jack (il computer) al dispositivo in uso.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';
import Cairo from 'cairo';

import {curvaCavo} from './audio-logica.js';
import {immagine, metti, testo} from './pezzi.js';
import {_, formato} from './testi.js';

// Il colore dice la zona solo sul bordo della scheda: il cavetto è uguale per tutti.
const COLORI = {uscita: [0xd2, 0x9a, 0x3a], ingresso: [0x9d, 0xb7, 0xc9]};
const PORTA_Y = 89;
const JACK = [257, 215];       // centro della presa del jack
const SCALA = 0.8;             // jack, spine e cavo rispetto ai disegni
const CODA = 60 * SCALA;       // dalla bocca di una spina diritta a dove esce il cavo
const GOMITO = 46 * SCALA;     // dal centro della presa a dove esce il cavo
const TELA = 140 * SCALA;      // lato delle tele delle spine
const SCATTO = 34;

const colore = (cr, [r, g, b], a = 1) => cr.setSourceRGBA(r / 255, g / 255, b / 255, a);

// Treccia nera e crema: ombra, anima, punti scuri, punti chiari, riflesso.
// [dx, dy, spessore, rgba, tratteggio, scarto]
const TRECCIA = [
    [5, 9, 10, [0, 0, 0, 0.45], [], 0],
    [0, 0, 11, [0.29, 0.278, 0.251, 1], [], 0],
    [0, 0, 11, [0, 0, 0, 0.34], [2.5, 3.5], 0],
    [0, 0, 2.5, [0.937, 0.918, 0.863, 0.4], [3, 3], 3],
    [-1.6, -1.2, 1.8, [1, 1, 1, 0.2], [], 0],
];

function cavo(cr, da, a) {
    const [p0, c1, c2, p1] = curvaCavo(da, a);
    for (const [dx, dy, spesso, rgba, tratti, scarto] of TRECCIA) {
        cr.moveTo(p0[0] + dx * SCALA, p0[1] + dy * SCALA);
        cr.curveTo(c1[0] + dx * SCALA, c1[1] + dy * SCALA, c2[0] + dx * SCALA, c2[1] + dy * SCALA,
            p1[0] + dx * SCALA, p1[1] + dy * SCALA);
        cr.setSourceRGBA(...rgba);
        cr.setLineWidth(spesso * SCALA);
        cr.setDash(tratti.map(t => t * SCALA), scarto * SCALA);
        cr.setLineCap(tratti.length ? Cairo.LineCap.BUTT : Cairo.LineCap.ROUND);
        cr.stroke();
    }
    cr.setDash([], 0);
}

const SIMBOLI = {
    'audio-speakers': 'casse', 'audio-headphones': 'cuffie', 'video-display': 'schermo',
    'audio-input-microphone': 'microfono', 'audio-jack': 'jack', 'camera-web': 'webcam',
};

const dentro = ([x, y], [rx, ry, larga, alta]) =>
    x >= rx && x <= rx + larga && y >= ry && y <= ry + alta;

// dati: {lato, dispositivi: [{id, nome, descrizione, icona, attivo}], staccato,
//        collega(id), stacca(), inMano(vero/falso)}
export function zonaCavi(dati) {
    const {lato, dispositivi, staccato} = dati;
    const tinta = COLORI[lato];
    const zona = new St.Widget({
        name: `frentani-cavi-${lato}`, reactive: true, can_focus: true,
        width: 515, height: 330,
    });

    // Quello in uso è sempre tra i primi tre visibili.
    const elenco = dispositivi.length > 3
        ? [...dispositivi].sort((a, b) => b.attivo - a.attivo) : dispositivi;
    let primo = 0;
    const quanti = Math.min(3, elenco.length);
    const inizio = [0, 182, 91, 0][quanti];
    const schede = new Map();
    const posto = i => inizio + (i - primo) * (quanti === 3 ? 182.5 : 183);
    const porta = id => {
        const i = elenco.findIndex(d => d.id === id);
        return [Math.min(515, Math.max(0, Math.round(posto(i) + 75))), PORTA_Y];
    };
    const attivo = elenco.find(d => d.attivo);
    const collegato = !staccato && attivo;

    let presa = null;   // {da: 'jack' | id, punto: [x, y], mosso, origine}
    const disegno = new St.DrawingArea({width: 515, height: 330});

    const stato = testo('frentani-collegamento');
    stato.add_style_class_name('frentani-centrato');
    const scritta = () => {
        if (!elenco.length)
            return formato(_('Nessun dispositivo di {}'), lato);
        if (presa?.mosso)
            return presa.da === 'jack' ? _('Rilascia su un dispositivo') : _('Rilascia sul jack');
        if (!collegato)
            return formato(_('Nessun cavo: {}'), lato === 'uscita' ? _('audio spento') : _('microfono spento'));
        return formato(_('Collegato a {}'), attivo.nome);
    };

    // Il dispositivo su cui sta la spina che si ha in mano, se è un bersaglio.
    const bersaglio = punto => {
        if (presa.da === 'jack') {
            return elenco.find((d, i) => i >= primo && i < primo + 3 &&
                (Math.hypot(punto[0] - porta(d.id)[0], punto[1] - PORTA_Y) < SCATTO ||
                    dentro(punto, [posto(i), 0, 150, 89])));
        }
        return Math.hypot(punto[0] - JACK[0], punto[1] - JACK[1]) < SCATTO ||
            dentro(punto, [202, 170, 110, 90])
            ? elenco.find(d => d.id === presa.da) : undefined;
    };

    // Spina tenuta in mano: inclinata verso dove la si porta, in su verso un
    // dispositivo, in giù verso il jack. La si tiene 20 px sotto la bocca.
    const inMano = () => {
        const daJack = presa.da === 'jack';
        const fisso = daJack ? [JACK[0], JACK[1] + GOMITO]
            : [porta(presa.da)[0], PORTA_Y + CODA];
        const [mx, my] = presa.punto;
        const piega = Math.max(-40, Math.min(40, (mx - fisso[0]) / 6));
        const gradi = daJack ? piega : 180 - piega;
        const giro = gradi * Math.PI / 180;
        const asse = [-Math.sin(giro), Math.cos(giro)];
        const bocca = [mx - 20 * SCALA * asse[0], my - 20 * SCALA * asse[1]];
        return {daJack, fisso, gradi, bocca,
            coda: [bocca[0] + CODA * asse[0], bocca[1] + CODA * asse[1]]};
    };
    // Il dispositivo a cui il cavo è unito ora, anche solo in anteprima.
    const unito = () => presa?.mosso ? bersaglio(presa.punto) : collegato ? attivo : null;

    const ridisegna = () => {
        stato.text = scritta();
        for (const [id, scheda] of schede) {
            const d = elenco.find(e => e.id === id);
            const acceso = (collegato && d.attivo) ||
                (presa?.mosso && presa.da === 'jack');
            scheda.style = acceso
                ? `border-color: rgb(${tinta.join(',')});` : 'border-color: transparent;';
        }
        posaSpine();
        disegno.queue_repaint();
    };

    const spina = nome => new St.Icon({
        gicon: new Gio.FileIcon({file: immagine(`../immagini-fisse/spina-${nome}.svg`)}),
        icon_size: TELA, visible: false,
    });
    const spine = {infilata: spina('infilata'), gomito: spina('gomito'), mano: spina('mano')};
    spine.mano.set_pivot_point(0.5, 0.5);
    // Le tele delle spine hanno l'origine al centro.
    const posa = (quale, x, y, gradi = 0) => {
        quale.set_position(Math.round(x - TELA / 2), Math.round(y - TELA / 2));
        quale.rotation_angle_z = gradi;
        quale.visible = true;
    };

    disegno.connect('repaint', () => {
        const cr = disegno.get_context();
        for (const [i, d] of elenco.entries()) {
            if (i < primo || i >= primo + 3)
                continue;
            const [x, y] = porta(d.id);
            cr.arc(x, y, 7, 0, 2 * Math.PI);
            colore(cr, [5, 5, 5]);
            cr.fillPreserve();
            colore(cr, [0x8d, 0x8a, 0x83]);
            cr.setLineWidth(2);
            cr.stroke();
        }
        const d = unito();
        if (d) {
            cavo(cr, [porta(d.id)[0], PORTA_Y + CODA], [JACK[0], JACK[1] + GOMITO]);
        } else if (presa?.mosso) {
            const {coda, fisso} = inMano();
            cavo(cr, coda, fisso);
        }
        cr.$dispose();
    });

    // Le spine stanno sopra il cavo disegnato.
    const posaSpine = () => {
        Object.values(spine).forEach(s => s.hide());
        const d = unito();
        if (d) {
            posa(spine.infilata, porta(d.id)[0], PORTA_Y);
            posa(spine.gomito, ...JACK);
        } else if (presa?.mosso) {
            const {daJack, fisso, gradi, bocca} = inMano();
            posa(spine.mano, ...bocca, gradi);
            if (daJack)
                posa(spine.gomito, ...JACK);
            else
                posa(spine.infilata, fisso[0], PORTA_Y);
        }
    };

    const disponi = () => {
        for (const [i, d] of elenco.entries()) {
            const scheda = schede.get(d.id);
            scheda.visible = i >= primo && i < primo + 3;
            scheda.set_position(Math.round(posto(i)), 0);
        }
        ridisegna();
    };

    for (const [i, d] of elenco.entries()) {
        const contenuto = new St.Widget({width: 146, height: 85});
        const disegnato = SIMBOLI[d.icona];
        metti(contenuto, new St.Icon({icon_size: 42, ...disegnato
            ? {gicon: new Gio.FileIcon({file: immagine(`../immagini-fisse/dispositivo-${disegnato}.svg`)})}
            : {icon_name: `${d.icona}-symbolic`}}), 52, 8, 42, 42);
        const nome = testo('frentani-dispositivo-nome', d.nome.toLocaleUpperCase());
        nome.add_style_class_name('frentani-centrato');
        metti(contenuto, nome, 4, 60, 138, 16);
        const scheda = new St.Button({
            name: 'frentani-dispositivo', style_class: 'frentani-dispositivo',
            child: contenuto, can_focus: true, width: 150, height: 89,
            accessible_name: `${d.descrizione}${collegato && d.attivo ? ', collegato' : ''}, ` +
                formato(_('{} di {}'), i + 1, elenco.length),
        });
        scheda.connect('clicked', () => {
            if (!(collegato && d.attivo))
                dati.collega(d.id);
        });
        scheda.connect('key-press-event', (_a, evento) => {
            if (evento.get_key_symbol() !== Clutter.KEY_Delete || !(collegato && d.attivo))
                return Clutter.EVENT_PROPAGATE;
            dati.stacca();
            return Clutter.EVENT_STOP;
        });
        schede.set(d.id, scheda);
    }

    // Jack, disegno dei cavi sopra ogni cosa, testo.
    metti(zona, new St.Icon({
        gicon: new Gio.FileIcon({file: immagine('jack.png')}), icon_size: 90 * SCALA,
    }), JACK[0] - 45 * SCALA, JACK[1] - 45 * SCALA, 90 * SCALA, 90 * SCALA);
    schede.forEach(s => zona.add_child(s));
    metti(zona, disegno, 0, 0);
    Object.values(spine).forEach(sp => zona.add_child(sp));
    metti(zona, stato, 0, 292, 515, 17);

    if (elenco.length > 3) {
        [['‹', -1, -6], ['›', 1, 497]].forEach(([segno, passo, x]) => {
            const freccia = new St.Button({style_class: 'frentani-freccia', label: segno,
                can_focus: true, accessible_name: passo < 0 ? _('Precedenti') : _('Successivi')});
            freccia.connect('clicked', () => {
                primo = Math.min(elenco.length - 3, Math.max(0, primo + passo));
                disponi();
            });
            metti(zona, freccia, x, 98, 24, 34);
        });
    }

    const locale = evento => {
        const [x, y] = evento.get_coords();
        const [, lx, ly] = zona.transform_stage_point(x, y);
        return [lx, ly];
    };

    // Da dove si prende il cavo nel punto premuto.
    const inizioPresa = punto => {
        if (collegato) {
            const [px] = porta(attivo.id);
            if (dentro(punto, [px - 13, PORTA_Y - 6, 26, CODA + 8]))
                return {da: 'jack', spina: true};
            // La spina a gomito copre la presa: tirandola si porta il cavo su un altro dispositivo.
            if (dentro(punto, [JACK[0] - 28, JACK[1] - 28, 56, 28 + GOMITO]))
                return {da: 'jack', spina: true};
        }
        const i = elenco.findIndex((_d, n) => n >= primo && n < primo + 3 &&
            dentro(punto, [posto(n), 0, 150, 100]));
        if (i >= 0)
            return {da: elenco[i].id};
        if (elenco.length && dentro(punto, [202, 170, 110, 90]))
            return {da: 'jack'};
        return null;
    };

    const molla = () => {
        presa.grab.dismiss();
        presa = null;
        dati.inMano(false);
        ridisegna();
    };

    zona.connect('captured-event', (_a, evento) => {
        const tipo = evento.type();
        if (tipo === Clutter.EventType.BUTTON_PRESS && !presa) {
            const punto = locale(evento);
            const da = inizioPresa(punto);
            if (!da)
                return Clutter.EVENT_PROPAGATE;
            presa = {...da, punto, origine: punto, mosso: false,
                grab: global.stage.grab(zona)};
            zona.grab_key_focus();
            dati.inMano(true);
            return Clutter.EVENT_STOP;
        }
        if (!presa)
            return Clutter.EVENT_PROPAGATE;
        if (tipo === Clutter.EventType.MOTION) {
            presa.punto = locale(evento);
            presa.mosso ||= Math.hypot(presa.punto[0] - presa.origine[0],
                presa.punto[1] - presa.origine[1]) > 6;
            ridisegna();
        } else if (tipo === Clutter.EventType.BUTTON_RELEASE) {
            const {da, mosso, spina: diSpina} = presa;
            const trovato = mosso ? bersaglio(locale(evento)) : null;
            molla();
            if (trovato) {
                if (!(collegato && trovato.attivo))
                    dati.collega(trovato.id);
            } else if (!mosso && diSpina) {
                dati.stacca();
            } else if (!mosso && da !== 'jack' && !(collegato && da === attivo.id)) {
                dati.collega(da);
            }
        } else if (tipo === Clutter.EventType.KEY_PRESS &&
            evento.get_key_symbol() === Clutter.KEY_Escape) {
            molla();
        }
        return Clutter.EVENT_STOP;
    });
    zona.connect('destroy', () => {
        presa?.grab.dismiss();
        presa = null;
    });

    disponi();
    return zona;
}
