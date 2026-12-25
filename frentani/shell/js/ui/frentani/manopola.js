// La manopola fotografata: si gira trascinando, con la rotella o con le frecce.
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import Graphene from 'gi://Graphene';
import St from 'gi://St';

import {immagine} from './pezzi.js';
import {grande, q} from './scala.js';

// Segue il puntatore fino al rilascio. muovi(dx, dy) e fine(dx, dy) in pixel.
export function trascina(actor, evento, muovi, fine = () => {}) {
    const [x0, y0] = evento.get_coords();
    const presa = global.stage.grab(actor);
    const id = actor.connect('captured-event', (_a, e) => {
        const tipo = e.type();
        if (tipo === Clutter.EventType.MOTION || tipo === Clutter.EventType.BUTTON_RELEASE) {
            const [x, y] = e.get_coords();
            if (tipo === Clutter.EventType.MOTION) {
                muovi(x - x0, y - y0);
            } else {
                actor.disconnect(id);
                presa.dismiss();
                fine(x - x0, y - y0);
            }
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    });
}

// Nella foto a riposo l'indice guarda a sinistra.
export const INDICE = 90;

// Un passo è il 5%: PagSu e PagGiù ne fanno due, Inizio e Fine vanno in fondo.
const PASSI = new Map([
    [Clutter.KEY_Up, 1], [Clutter.KEY_Right, 1], [Clutter.KEY_Down, -1], [Clutter.KEY_Left, -1],
    [Clutter.KEY_Page_Up, 2], [Clutter.KEY_Page_Down, -2],
    [Clutter.KEY_Home, -Infinity], [Clutter.KEY_End, Infinity],
]);

// Il lettore di schermo legge e cambia il valore, in percentuale. Torna chi avvisare.
export function valoreAccessibile(actor, leggi, scrivi, minimo = 0) {
    const voce = St.GenericAccessible.new_for_actor(actor);
    actor.set_accessible(voce);
    voce.connect('get-current-value', () => Math.round(leggi() * 100));
    voce.connect('get-minimum-value', () => minimo);
    voce.connect('get-maximum-value', () => 100);
    voce.connect('get-minimum-increment', () => 5);
    voce.connect('set-current-value', (_v, valore) => scrivi(valore / 100));
    return () => voce.notify('accessible-value');
}

export function passiDaEvento(evento) {
    if (evento.type() === Clutter.EventType.KEY_PRESS)
        return PASSI.get(evento.get_key_symbol()) ?? 0;
    switch (evento.get_scroll_direction()) {
    case Clutter.ScrollDirection.UP: return 1;
    case Clutter.ScrollDirection.DOWN: return -1;
    case Clutter.ScrollDirection.SMOOTH: return -evento.get_scroll_delta()[1];
    default: return 0;
    }
}

// Dove cade un clic sulla scala, da 0 (in basso a sinistra) a 1 (in basso a destra).
export function posizioneSuScala(evento, cx, cy) {
    const [x, y] = evento.get_coords();
    const gradi = Math.atan2(x - cx, cy - y) * 180 / Math.PI;
    return Math.min(1, Math.max(0, (gradi + 135) / 270));
}

// La cornice sta ferma, gira solo il disco.
export function foto(nome, lato) {
    const sfondo = file => `background-image: url("${immagine(file).get_uri()}"); background-size: contain;`;
    const actor = grande(new St.Widget({name: nome, style: sfondo('rotella-anello.png')}), lato, lato);
    const disco = grande(new St.Widget({name: 'frentani-disco', style: sfondo('rotella.png')}), lato, lato);
    disco.set_pivot_point(0.5, 0.5);
    actor.add_child(disco);
    return {actor, disco};
}

// valore(): 0..1 sulla corsa; cambia(v) riceve la nuova posizione.
export function manopola({nome, classe, lato, angolo, valore, cambia, passo = 0.05, scala = true}) {
    const {actor, disco} = foto(classe, lato);
    actor.set({reactive: true, can_focus: true, track_hover: true,
        accessible_name: nome, accessible_role: Atk.Role.SLIDER});
    const gira = () => {
        disco.rotation_angle_z = angolo() + INDICE;
        avvisa();
    };
    const metti = v => {
        cambia(Math.min(1, Math.max(0, v)));
        gira();
    };
    const avvisa = valoreAccessibile(actor, valore, metti);
    actor.connect('button-press-event', (_a, evento) => {
        const da = valore();
        actor.grab_key_focus();
        // La foto è tonda: fuori dal cerchio si clicca sulla scala.
        const raggio = q(lato) / 2;
        const centro = actor.apply_transform_to_point(new Graphene.Point3D({x: raggio, y: raggio, z: 0}));
        const [x, y] = evento.get_coords();
        if (scala && Math.hypot(x - centro.x, y - centro.y) > raggio) {
            metti(posizioneSuScala(evento, centro.x, centro.y));
            return Clutter.EVENT_STOP;
        }
        trascina(actor, evento, (dx, dy) => metti(da + (dx - dy) / 200));
        return Clutter.EVENT_STOP;
    });
    for (const segnale of ['scroll-event', 'key-press-event']) {
        actor.connect(segnale, (_a, evento) => {
            const passi = passiDaEvento(evento);
            if (!passi)
                return Clutter.EVENT_PROPAGATE;
            metti(valore() + passi * passo);
            return Clutter.EVENT_STOP;
        });
    }
    gira();
    actor.aggiorna = gira;
    return actor;
}
