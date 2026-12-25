// L'affiancamento di Figma: assistente (53:61902), Super+T (53:62545) e
// maniglia (53:62206). Il motore resta quello di Tiling Assistant.
import {Clutter, GObject, Meta, Shell, St} from '../dependencies/gi.js';
import {Main} from '../dependencies/shell.js';
import {ensureActorVisibleInScrollView} from 'resource:///org/gnome/shell/misc/animationUtils.js';

import {Orientation, Settings} from '../common.js';
import {Rect, Util} from './utility.js';
import {disegno, q, qi} from 'resource:///org/gnome/shell/ui/frentani/scala.js';
import {_} from 'resource:///org/gnome/shell/ui/frentani/testi.js';
import {TilingWindowManager as Twm} from './tilingWindowManager.js';

const CARTA = [380, 250];
const PASSO = 401;
const POSTI = [
    [_('Sinistra'), 'tile-left-half', [0, 0, 0.5, 1]], [_('Destra'), 'tile-right-half', [0.5, 0, 0.5, 1]],
    [_('Alto sx'), 'tile-topleft-quarter', [0, 0, 0.5, 0.5]],
    [_('Alto dx'), 'tile-topright-quarter', [0.5, 0, 0.5, 0.5]],
    [_('Basso sx'), 'tile-bottomleft-quarter', [0, 0.5, 0.5, 0.5]],
    [_('Basso dx'), 'tile-bottomright-quarter', [0.5, 0.5, 0.5, 0.5]],
    [_('Tutto'), 'tile-maximize', [0, 0, 1, 1]],
];

// Posizioni e misure sono quelle del disegno: q() le porta alla grandezza scelta dall'utente.
function riquadro(classe, x, y, width, height, altro = {}) {
    return new St.Widget({style_class: classe, x: q(x), y: q(y), width: q(width), height: q(height), ...altro});
}

function scritta(text, classe, x, y, width, altro = {}) {
    return new St.Label({text, style_class: classe, x: q(x), y: q(y), width: q(width), ...altro});
}

// Al centro dello spazio dato; se il testo è lungo finisce con i puntini.
function centrata(text, classe, x, y, width) {
    return new St.Bin({x: q(x), y: q(y), width: q(width), child: new St.Label({text, style_class: classe,
        x_align: Clutter.ActorAlign.CENTER, x_expand: true})});
}

function tasto(classe, nome, x, y, width, height, azione) {
    const bottone = new St.Button({style_class: classe, x: q(x), y: q(y), width: q(width), height: q(height),
        accessible_name: nome, can_focus: true});
    bottone.connect('clicked', azione);
    return bottone;
}

function appDi(finestra) {
    return Shell.WindowTracker.get_default().get_window_app(finestra);
}

// Riquadro sopra tutto: prende tastiera e puntatore, si chiude con Esc o fuori.
const Sopra = GObject.registerClass(
class FrentaniSopra extends St.Widget {
    _init(schermo, params) {
        super._init({reactive: true, x: schermo.x, y: schermo.y,
            width: schermo.width, height: schermo.height, ...params});
        this.voci = [];
        this.scelta = 0;
        this.colonne = 1;
        this.connect('button-press-event', () => {
            this.chiudi();
            return Clutter.EVENT_STOP;
        });
        this.connect('touch-event', (_a, evento) => {
            if (evento.type() === Clutter.EventType.TOUCH_BEGIN)
                this.chiudi();
            return Clutter.EVENT_STOP;
        });
        this.connect('destroy', () => this._lascia());
    }

    apri() {
        Main.layoutManager.uiGroup.add_child(this);
        this._presa = Main.pushModal(this, {actionMode: Shell.ActionMode.POPUP});
        this.grab_key_focus();
    }

    _lascia() {
        if (this._presa)
            Main.popModal(this._presa);
        this._presa = null;
    }

    chiudi() {
        this._lascia();
        this.destroy();
    }

    evidenzia(indice) {
        this.voci[this.scelta]?.attore.remove_style_class_name('frentani-affianca-scelta');
        this.scelta = Math.min(Math.max(indice, 0), this.voci.length - 1);
        const voce = this.voci[this.scelta];
        voce?.attore.add_style_class_name('frentani-affianca-scelta');
        if (voce?.scorre)
            ensureActorVisibleInScrollView(voce.scorre, voce.attore);
    }

    vfunc_key_press_event(evento) {
        const passi = {
            [Clutter.KEY_Left]: -1, [Clutter.KEY_Right]: 1, [Clutter.KEY_Tab]: 1,
            [Clutter.KEY_ISO_Left_Tab]: -1,
            [Clutter.KEY_Up]: -this.colonne, [Clutter.KEY_Down]: this.colonne,
        };
        const simbolo = evento.get_key_symbol();
        if (simbolo === Clutter.KEY_Escape)
            this.chiudi();
        else if ([Clutter.KEY_Return, Clutter.KEY_KP_Enter, Clutter.KEY_space].includes(simbolo))
            this.voci[this.scelta]?.azione();
        else if (simbolo in passi)
            this.evidenzia(this.scelta + passi[simbolo]);
        return Clutter.EVENT_STOP;
    }
});

// Stesso nome e stessi segnali della finestra di Tiling Assistant che sostituisce.
export const TilingSwitcherPopup = GObject.registerClass({
    Signals: {'closed': {param_types: [GObject.TYPE_BOOLEAN]}},
}, class FrentaniAssistente extends Sopra {
    _init(finestre, libero, seguito = true, senzaAnimazione = false) {
        const schermo = Main.layoutManager.monitors.find(m =>
            libero.x >= m.x && libero.x < m.x + m.width &&
            libero.y >= m.y && libero.y < m.y + m.height) ?? Main.layoutManager.primaryMonitor;
        super._init(schermo, {style_class: 'frentani-affianca'});
        this.tiledWindow = null;
        this._finestre = finestre;
        this._libero = libero;
        this._seguito = seguito;
        this._senzaAnimazione = senzaAnimazione;
    }

    show(gruppo) {
        if (!this._finestre.length)
            return false;
        this._monitor = gruppo[0]?.get_monitor() ?? global.display.get_current_monitor();
        this._disegna();
        this.apri();
        this.opacity = 0;
        this.ease({opacity: 255, duration: 200, mode: Clutter.AnimationMode.EASE_OUT_QUAD});
        return true;
    }

    _disegna() {
        const area = global.workspace_manager.get_active_workspace()
            .get_work_area_for_monitor(this._monitor);
        const bordo = Util.getScaledGap('single-screen-gap', this._monitor);
        const mezzo = Util.getScaledGap('window-gap', this._monitor) / 2;
        const {x, y, width, height} = this._libero;
        const x1 = x + (x <= area.x ? bordo : mezzo);
        const y1 = y + (y <= area.y ? bordo : mezzo);
        const x2 = x + width - (x + width >= area.x + area.width ? bordo : mezzo);
        const y2 = y + height - (y + height >= area.y + area.height ? bordo : mezzo);
        const larga = disegno(x2 - x1), alta = disegno(y2 - y1);

        const pannello = riquadro('frentani-assistente', disegno(x1 - this.x), disegno(y1 - this.y), larga, alta,
            {name: 'frentani-assistente', reactive: true});
        pannello.connect('button-press-event', (_a, evento) => {
            // Il tasto destro annulla, come nell'originale.
            if (evento.get_button() !== Clutter.BUTTON_PRIMARY)
                this.chiudi();
            return Clutter.EVENT_STOP;
        });
        this.add_child(pannello);
        pannello.add_child(centrata(_('Scegli la finestra da affiancare'),
            'frentani-affianca-titolo', 0, 35, larga));

        this.colonne = Math.min(this._finestre.length > 1 ? Math.max(this._finestre.length, 2) : 2,
            Math.max(1, Math.floor((larga - 26 + PASSO - CARTA[0]) / PASSO)));
        // Nello spazio stretto o basso le carte rimpiccioliscono invece di uscire.
        const carta = Math.min(CARTA[0], larga - 26);
        const alto = Math.min(CARTA[1], Math.max(alta - 90 - 73, 100));
        const icone = Math.min(64, alto - 34 - 13 - 34);
        const righe = Math.ceil(this._finestre.length / this.colonne);
        const larghe = this.colonne * (carta + 21) - 21;
        const griglia = riquadro('', 0, 0, larghe, righe * (alto + 21) - 21,
            {name: 'frentani-assistente-carte'});
        const scorre = new St.ScrollView({
            x: q(Math.floor((larga - larghe) / 2)), y: q(90),
            width: q(larghe), height: q(Math.max(alta - 90 - 73, 100)),
            hscrollbar_policy: St.PolicyType.NEVER, vscrollbar_policy: St.PolicyType.EXTERNAL,
            child: new St.Viewport({layout_manager: new Clutter.FixedLayout()}),
        });
        scorre.child.add_child(griglia);
        pannello.add_child(scorre);

        this._finestre.forEach((finestra, i) => {
            const app = appDi(finestra);
            const nome = [finestra.title, app?.get_name()].filter(Boolean).join(' — ');
            const azione = () => this._affianca(finestra);
            const voce = tasto('frentani-assistente-carta', nome,
                (i % this.colonne) * (carta + 21), Math.floor(i / this.colonne) * (alto + 21),
                carta, alto, azione);
            const dentro = riquadro('', 0, 0, carta, alto);
            dentro.add_child(riquadro('frentani-assistente-fascia', 0, 0, carta, 34));
            const icona = app?.create_icon_texture(qi(icone));
            if (icona) {
                icona.set_position(q((carta - icone) / 2), q(34 + Math.round((alto - 68 - icone) * 63 / 118)));
                dentro.add_child(icona);
            }
            dentro.add_child(centrata(nome, '', 13, alto - 34, carta - 26));
            voce.set_child(dentro);
            griglia.add_child(voce);
            this.voci.push({attore: voce, azione, scorre});
        });

        const esc = tasto('frentani-assistente-esc', _('Non affiancare'), (larga - 200) / 2, alta - 52,
            200, 34, () => this.chiudi());
        esc.label = _('Esc · non affiancare');
        pannello.add_child(esc);
    }

    chiudi() {
        if (this._chiuso)
            return;
        this._chiuso = true;
        this._lascia();
        this.emit('closed', !this.tiledWindow);
        super.chiudi();
    }

    _affianca(finestra) {
        // Maiusc o Alt: solo metà dello spazio libero, come nell'originale.
        let posto = this._libero;
        const maiusc = Util.isModPressed(Clutter.ModifierType.SHIFT_MASK);
        if (maiusc || Util.isModPressed(Clutter.ModifierType.MOD1_MASK)) {
            const largo = posto.width >= posto.height * 1.25;
            posto = posto.getUnitAt(maiusc ? 0 : 1, posto[largo ? 'width' : 'height'] / 2,
                largo ? Orientation.V : Orientation.H);
        }
        this.tiledWindow = finestra;
        this._lascia();
        finestra.change_workspace(global.workspace_manager.get_active_workspace());
        // Prima attiva e poi affianca: è l'ordine che Tiling Assistant richiede.
        Twm.clearTilingProps(finestra.get_id());
        finestra.activate(global.get_current_time());
        Twm.tile(finestra, posto, {monitorNr: this._monitor,
            openTilingPopup: this._seguito, skipAnim: this._senzaAnimazione});
        this.chiudi();
    }
});

const Affianca = GObject.registerClass(
class FrentaniAffianca extends Sopra {
    _init() {
        const attiva = global.display.focus_window;
        const monitor = attiva?.get_monitor() ?? global.display.get_current_monitor();
        const schermo = global.display.get_monitor_geometry(monitor);
        super._init(schermo, {style_class: 'frentani-affianca frentani-affianca-velo'});
        this._attiva = attiva;
        this._area = attiva?.get_work_area_for_monitor(monitor);
        const altre = Twm.getWindows(Settings.getBoolean('tiling-popup-all-workspace'))
            .filter(f => f !== attiva);

        const alta = altre.length ? 440 : 330;
        const pannello = riquadro('frentani-affianca-pannello',
            Math.max(0, Math.round((disegno(schermo.width) - 720) / 2)),
            Math.max(0, Math.min(Math.round(disegno(schermo.height) / 4), disegno(schermo.height) - alta)),
            720, alta, {name: 'frentani-affianca', reactive: true});
        pannello.connect('button-press-event', () => Clutter.EVENT_STOP);
        this.add_child(pannello);
        pannello.add_child(scritta(_('Affianca'), 'frentani-affianca-titolo', 21, 22, 300));
        pannello.add_child(scritta(_('Super+T'), 'frentani-affianca-tasti', 620, 28, 80));

        if (altre.length)
            this._finestre(pannello, altre);
        else
            this._vuoto(pannello);
        this._posti(pannello, altre.length ? 236 : 200);
        this.evidenzia(0);
    }

    _finestre(pannello, altre) {
        const fila = riquadro('', 0, 0, altre.length * 231 - 15, 150, {name: 'frentani-affianca-finestre'});
        const scorre = new St.ScrollView({x: q(21), y: q(68), width: q(678), height: q(150),
            hscrollbar_policy: St.PolicyType.EXTERNAL, vscrollbar_policy: St.PolicyType.NEVER,
            child: new St.Viewport({layout_manager: new Clutter.FixedLayout()})});
        scorre.child.add_child(fila);
        pannello.add_child(scorre);
        altre.forEach((finestra, i) => {
            const app = appDi(finestra);
            // Due finestre della stessa app si distinguono dal titolo.
            const doppia = altre.filter(f => appDi(f) === app).length > 1;
            const nome = (doppia ? finestra.title : app?.get_name()) ?? finestra.title ?? '';
            const azione = () => this._conAttiva(finestra);
            const voce = tasto('frentani-affianca-finestra', nome, i * 231, 0, 216, 150, azione);
            const dentro = riquadro('', 0, 0, 216, 150);
            const icona = app?.create_icon_texture(qi(64));
            if (icona) {
                icona.set_position(q(76), q(32));
                dentro.add_child(icona);
            }
            dentro.add_child(centrata(nome, '', 8, 116, 200));
            voce.set_child(dentro);
            fila.add_child(voce);
            this.voci.push({attore: voce, azione, scorre});
        });
    }

    _vuoto(pannello) {
        pannello.add_child(centrata(_('Nessun’altra finestra aperta'),
            'frentani-affianca-vuoto', 0, 90, 720));
        pannello.add_child(centrata(_('Apri un’app per affiancarla a questa.'),
            'frentani-affianca-nota', 0, 115, 720));
        const azione = () => {
            this.chiudi();
            Main.overview.showApps();
        };
        const mostra = tasto('frentani-affianca-mostra', _('Mostra applicazioni'), 260, 146, 200, 34, azione);
        mostra.label = _('Mostra applicazioni');
        pannello.add_child(mostra);
        this.voci.push({attore: mostra, azione});
    }

    _posti(pannello, y) {
        pannello.add_child(scritta(_('Posizione della finestra attiva'), 'frentani-affianca-nota', 21, y, 400));
        const mobile = Boolean(this._attiva?.allows_move() &&
            (this._attiva.allows_resize() || Twm.isMaximized(this._attiva)));
        POSTI.forEach(([nome, comando, [zx, zy, zl, za]], i) => {
            const azione = () => {
                this.chiudi();
                Twm.tile(this._attiva, Twm.getTileFor(comando, this._rettangolo(), this._attiva.get_monitor()));
            };
            const voce = tasto('frentani-affianca-posto', nome, 21 + i * 98, y + 26, 90, 90, azione);
            const dentro = riquadro('', 0, 0, 90, 90);
            const schermo = riquadro('frentani-affianca-schermo', 8, 6, 73, 55);
            schermo.add_child(riquadro('frentani-affianca-zona', 3 + Math.round(zx * 73), 3 + Math.round(zy * 55),
                Math.round(zl * 73) - 6, Math.round(za * 55) - 6));
            dentro.add_child(schermo);
            dentro.add_child(centrata(nome, '', 0, 68, 90));
            voce.set_child(dentro);
            voce.reactive = mobile;
            pannello.add_child(voce);
            if (mobile)
                this.voci.push({attore: voce, azione});
        });
    }

    _rettangolo() {
        return new Rect(this._area);
    }

    // La finestra attiva resta dov'è se è già affiancata, altrimenti va a
    // sinistra; quella scelta prende lo spazio accanto.
    async _conAttiva(finestra) {
        const attiva = this._attiva;
        this.chiudi();
        if (!attiva) {
            finestra.activate(global.get_current_time());
            return;
        }
        const area = this._rettangolo();
        const monitorNr = attiva.get_monitor();
        if (!attiva.isTiled) {
            await Twm.tile(attiva, Twm.getDefaultTileFor('tile-left-half', area),
                {monitorNr, openTilingPopup: false});
        }
        const posto = Twm.getBestFreeRect([attiva.tiledRect], {monitorNr});
        finestra.change_workspace(global.workspace_manager.get_active_workspace());
        Twm.clearTilingProps(finestra.get_id());
        finestra.activate(global.get_current_time());
        Twm.tile(finestra, posto, {monitorNr, openTilingPopup: false});
    }
});

// Fra due finestre affiancate, mentre si trascina il bordo.
class Maniglia {
    constructor() {
        global.display.connectObject(
            'grab-op-begin', (_d, finestra, presa) => this._inizia(finestra, presa & ~1024),
            'grab-op-end', () => this._finisci(), this);
    }

    _inizia(finestra, presa) {
        this._finisci();
        const lati = {
            [Meta.GrabOp.RESIZING_E]: ['x', 1], [Meta.GrabOp.RESIZING_W]: ['x', 0],
            [Meta.GrabOp.RESIZING_S]: ['y', 1], [Meta.GrabOp.RESIZING_N]: ['y', 0],
        };
        if (!finestra?.isTiled || !(presa in lati))
            return;
        const [asse, fine] = lati[presa];
        const misura = asse === 'x' ? 'width' : 'height';
        const bordo = r => fine ? r[asse] + r[misura] : r[asse];
        const opposto = r => fine ? r[asse] : r[asse] + r[misura];
        const qui = finestra.tiledRect;
        const accanto = Twm.getTileGroupFor(finestra).some(
            f => f !== finestra && Math.abs(opposto(f.tiledRect) - bordo(qui)) <= 5);
        if (!accanto)
            return;

        const verticale = asse === 'x';
        this._barra = riquadro('frentani-maniglia', 0, 0, verticale ? 12 : 100, verticale ? 100 : 12,
            {name: 'frentani-maniglia'});
        this._testo = scritta('', 'frentani-maniglia-testo', 0, 0, 120,
            {name: 'frentani-maniglia-testo', height: q(30)});
        Main.layoutManager.uiGroup.add_child(this._barra);
        Main.layoutManager.uiGroup.add_child(this._testo);
        const area = finestra.get_work_area_current_monitor();
        const mezzo = Settings.getInt('window-gap') / 2;
        const segui = () => {
            const r = finestra.get_frame_rect();
            const linea = bordo(r) + (fine ? mezzo : -mezzo);
            const prima = Math.round(100 * (linea - area[asse]) / area[misura]);
            this._testo.text = `${prima}% · ${100 - prima}%`;
            const x = verticale ? linea : r.x + r.width / 2;
            const y = verticale ? r.y + r.height / 2 : linea;
            this._barra.set_position(Math.round(x - this._barra.width / 2),
                Math.round(y - this._barra.height / 2));
            this._testo.set_position(Math.round(x - q(60)), Math.round(y + this._barra.height / 2 + q(10)));
        };
        segui();
        this._finestra = finestra;
        finestra.connectObject('size-changed', segui, 'position-changed', segui, this);
    }

    _finisci() {
        this._finestra?.disconnectObject(this);
        this._finestra = null;
        this._barra?.destroy();
        this._testo?.destroy();
        this._barra = this._testo = null;
    }

    destroy() {
        this._finisci();
        global.display.disconnectObject(this);
    }
}

export class Affiancamento {
    constructor() {
        this._maniglia = new Maniglia();
        // Se Super+T è già di qualcun altro la presa non riesce, e resta sua.
        this._azione = global.display.grab_accelerator('<Super>t', Meta.KeyBindingFlags.NONE);
        if (this._azione !== Meta.KeyBindingAction.NONE) {
            Main.wm.allowKeybinding(Meta.external_binding_name_for_action(this._azione),
                Shell.ActionMode.NORMAL);
            global.display.connectObject('accelerator-activated', (_d, azione) => {
                if (azione === this._azione)
                    new Affianca().apri();
            }, this);
        }
    }

    destroy() {
        this._maniglia.destroy();
        global.display.disconnectObject(this);
        if (this._azione !== Meta.KeyBindingAction.NONE)
            global.display.ungrab_accelerator(this._azione);
    }
}
