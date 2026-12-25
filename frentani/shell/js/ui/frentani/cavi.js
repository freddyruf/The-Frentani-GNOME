// Scheda Cavi: un cavo unisce il jack (il computer) al dispositivo in uso. Dalla parte
// del jack è fisso: si muove solo la spina che va nel dispositivo.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';
import Cairo from 'cairo';

import {curvaCavo} from './audio-logica.js';
import {immagine, metti, testo} from './pezzi.js';
import {disegno as delDisegno, grande, ingrandisci, misura, q, qi} from './scala.js';
import {_, formato} from './testi.js';

// Il colore dice la zona solo sul bordo della scheda: il cavetto è uguale per tutti.
const COLORI = {uscita: [0xd2, 0x9a, 0x3a], ingresso: [0x9d, 0xb7, 0xc9]};
const PORTA_Y = 68;
const JACK = [188, 156];       // centro della presa del jack
const SCALA = 0.55;            // jack, spine e cavo rispetto ai disegni
const CODA = 60 * SCALA;       // dalla bocca di una spina diritta a dove esce il cavo
const GOMITO = 46 * SCALA;     // dal centro della presa a dove esce il cavo
const TELA = 140 * SCALA;      // lato delle tele delle spine
const SCATTO = 26;
const APPOGGIO = [282, 158, -78];   // la spina sfilata, accanto al jack: bocca e gradi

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
    const zona = grande(new St.Widget({
        name: `frentani-cavi-${lato}`, reactive: true, can_focus: true,
    }), 376, 224);

    // Quello in uso è sempre tra i primi tre visibili.
    const elenco = dispositivi.length > 3
        ? [...dispositivi].sort((a, b) => b.attivo - a.attivo) : dispositivi;
    let primo = 0;
    const quanti = Math.min(3, elenco.length);
    const inizio = [0, 132, 66, 0][quanti];
    const schede = new Map();
    const posto = i => inizio + (i - primo) * 132;
    const porta = id => {
        const i = elenco.findIndex(d => d.id === id);
        return [Math.min(376, Math.max(0, Math.round(posto(i) + 56))), PORTA_Y];
    };
    const attivo = elenco.find(d => d.attivo);
    const collegato = !staccato && attivo;

    let presa = null;   // la spina in mano: {punto: [x, y], mosso, origine, freccia, grab}
    let spiega = false;
    const disegno = new St.DrawingArea();

    const stato = testo('frentani-collegamento');
    stato.add_style_class_name('frentani-centrato');
    const scritta = () => {
        if (!elenco.length)
            return formato(_('Nessun dispositivo di {}'), lato);
        if (presa?.mosso)
            return _('Rilascia su un dispositivo');
        if (spiega)
            return _('Estrai la spina e portala qui');
        if (!collegato)
            return formato(_('Nessun cavo: {}'), lato === 'uscita' ? _('audio spento') : _('microfono spento'));
        return formato(_('Collegato a {}'), attivo.nome);
    };

    // Il dispositivo su cui sta la spina che si ha in mano, se è un bersaglio.
    const bersaglio = punto => elenco.find((d, i) => i >= primo && i < primo + 3 &&
        (Math.hypot(punto[0] - porta(d.id)[0], punto[1] - PORTA_Y) < SCATTO ||
            dentro(punto, [posto(i), 0, 112, 68])));

    // Spina libera: appoggiata accanto al jack, o in mano, inclinata verso dove la
    // si porta. La si tiene 20 px sotto la bocca.
    const libera = () => {
        const [mx, my] = presa?.punto ?? [];
        const gradi = presa?.mosso ? Math.max(-40, Math.min(40, (mx - JACK[0]) / 4)) : APPOGGIO[2];
        const giro = gradi * Math.PI / 180;
        const asse = [-Math.sin(giro), Math.cos(giro)];
        const bocca = presa?.mosso
            ? [mx - 20 * SCALA * asse[0], my - 20 * SCALA * asse[1]] : APPOGGIO.slice(0, 2);
        return {gradi, bocca, coda: [bocca[0] + CODA * asse[0], bocca[1] + CODA * asse[1]]};
    };
    // Il dispositivo a cui il cavo è unito ora, anche solo in anteprima.
    const unito = () => presa?.mosso ? bersaglio(presa.punto) : collegato ? attivo : null;

    const ridisegna = () => {
        stato.text = scritta();
        for (const [id, scheda] of schede) {
            const d = elenco.find(e => e.id === id);
            const acceso = (collegato && d.attivo) || presa?.mosso;
            scheda.style = acceso
                ? `border-color: rgb(${tinta.join(',')});` : 'border-color: transparent;';
        }
        posaSpine();
        disegno.queue_repaint();
    };

    const spina = nome => new St.Icon({
        gicon: new Gio.FileIcon({file: immagine(`../immagini-fisse/spina-${nome}.svg`)}),
        icon_size: qi(TELA), visible: false,
    });
    const spine = {infilata: spina('infilata'), gomito: spina('gomito'), mano: spina('mano')};
    spine.mano.set_pivot_point(0.5, 0.5);
    // Le tele delle spine hanno l'origine al centro.
    const posa = (quale, x, y, gradi = 0) => {
        misura(quale, {x: Math.round(x - TELA / 2), y: Math.round(y - TELA / 2)});
        quale.rotation_angle_z = gradi;
        quale.visible = true;
    };

    disegno.connect('repaint', () => {
        const cr = disegno.get_context();
        ingrandisci(cr);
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
        if (elenco.length)
            cavo(cr, d ? [porta(d.id)[0], PORTA_Y + CODA] : libera().coda, [JACK[0], JACK[1] + GOMITO]);
        cr.$dispose();
    });

    // Le spine stanno sopra il cavo disegnato.
    const posaSpine = () => {
        Object.values(spine).forEach(s => s.hide());
        if (!elenco.length)
            return;
        posa(spine.gomito, ...JACK);
        const d = unito();
        if (d) {
            posa(spine.infilata, porta(d.id)[0], PORTA_Y);
        } else {
            const {gradi, bocca} = libera();
            posa(spine.mano, ...bocca, gradi);
        }
    };

    const disponi = () => {
        for (const [i, d] of elenco.entries()) {
            const scheda = schede.get(d.id);
            scheda.visible = i >= primo && i < primo + 3;
            misura(scheda, {x: Math.round(posto(i)), y: 0});
        }
        ridisegna();
    };

    for (const [i, d] of elenco.entries()) {
        const contenuto = grande(new St.Widget(), 108, 64);
        const disegnato = SIMBOLI[d.icona];
        metti(contenuto, new St.Icon({icon_size: qi(30), ...disegnato
            ? {gicon: new Gio.FileIcon({file: immagine(`../immagini-fisse/dispositivo-${disegnato}.svg`)})}
            : {icon_name: `${d.icona}-symbolic`}}), 39, 6, 30, 30);
        const nome = testo('frentani-dispositivo-nome', d.nome.toLocaleUpperCase());
        nome.add_style_class_name('frentani-centrato');
        metti(contenuto, nome, 2, 43, 104, 16);
        const scheda = grande(new St.Button({
            name: 'frentani-dispositivo', style_class: 'frentani-dispositivo',
            child: contenuto, can_focus: true,
            accessible_name: `${d.descrizione}${collegato && d.attivo ? ', collegato' : ''}, ` +
                formato(_('{} di {}'), i + 1, elenco.length),
        }), 112, 68);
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
        gicon: new Gio.FileIcon({file: immagine('jack.png')}), icon_size: qi(90 * SCALA),
    }), JACK[0] - 45 * SCALA, JACK[1] - 45 * SCALA, 90 * SCALA, 90 * SCALA);
    schede.forEach(s => zona.add_child(s));
    metti(zona, disegno, 0, 0, 376, 224);
    Object.values(spine).forEach(sp => zona.add_child(sp));
    metti(zona, stato, 0, 204, 376, 17);

    const scorri = passo => {
        primo = Math.min(elenco.length - 3, Math.max(0, primo + passo));
        disponi();
    };
    if (elenco.length > 3) {
        [['‹', -1, -8], ['›', 1, 362]].forEach(([segno, passo, x]) => {
            const freccia = new St.Button({style_class: 'frentani-freccia', label: segno,
                can_focus: true, accessible_name: passo < 0 ? _('Precedenti') : _('Successivi')});
            freccia.connect('clicked', () => scorri(passo));
            metti(zona, freccia, x, 76, 22, 32);
        });
    }

    const locale = evento => {
        const [x, y] = evento.get_coords();
        const [, lx, ly] = zona.transform_stage_point(x, y);
        return [delDisegno(lx), delDisegno(ly)];
    };

    // La spina si prende dov'è: nel dispositivo o appoggiata.
    const sullaSpina = ([x, y]) => {
        if (collegato)
            return dentro([x, y], [porta(attivo.id)[0] - 14, PORTA_Y - 5, 28, CODA + 10]);
        const {bocca, coda} = libera();
        const [larga, alta] = [0, 1].map(i => Math.abs(bocca[i] - coda[i]));
        return !!elenco.length && dentro([x, y], [Math.min(bocca[0], coda[0]) - 24,
            Math.min(bocca[1], coda[1]) - 14, larga + 48, alta + 28]);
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
            if (sullaSpina(punto)) {
                presa = {punto, origine: punto, mosso: false, freccia: 0, grab: global.stage.grab(zona)};
                zona.grab_key_focus();
                dati.inMano(true);
                return Clutter.EVENT_STOP;
            }
            // Il mouse sulla scheda non sposta il cavo; da tastiera Invio sceglie il dispositivo.
            const scheda = elenco.find((d, i) => i >= primo && i < primo + 3 && dentro(punto, [posto(i), 0, 112, 76]));
            if (!scheda)
                return Clutter.EVENT_PROPAGATE;
            spiega = !(collegato && scheda.attivo);
            ridisegna();
            return Clutter.EVENT_STOP;
        }
        if (!presa)
            return Clutter.EVENT_PROPAGATE;
        if (tipo === Clutter.EventType.MOTION) {
            presa.punto = locale(evento);
            presa.mosso ||= Math.hypot(presa.punto[0] - presa.origine[0],
                presa.punto[1] - presa.origine[1]) > 6;
            // Con la spina in mano sulle frecce compaiono gli altri dispositivi.
            const [x, y] = presa.punto;
            const freccia = elenco.length > 3 && y >= 68 && y <= 116 ? (x >= 358) - (x <= 18) : 0;
            const passa = freccia && freccia !== presa.freccia;
            presa.freccia = freccia;
            if (passa)
                scorri(freccia);
            else
                ridisegna();
        } else if (tipo === Clutter.EventType.BUTTON_RELEASE) {
            const {mosso} = presa;
            const trovato = mosso ? bersaglio(locale(evento)) : null;
            spiega = false;
            molla();
            if (trovato && !(collegato && trovato.attivo))
                dati.collega(trovato.id);
            else if (!mosso && collegato)
                dati.stacca();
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
