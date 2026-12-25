// Dock in blocchi piatti: campo chiaro delle app, riquadro chiaro della Libreria e blocco nero.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as AppFavorites from '../appFavorites.js';
import {AppMenu} from '../appMenu.js';
import * as DND from '../dnd.js';
import * as Main from '../main.js';
import {ControlsState} from '../overviewControls.js';
import * as PopupMenu from '../popupMenu.js';

import {luoghi, menuLuogo, tastoLuogo} from './luoghi.js';
import {appDelDock, azioneClic, disposizione, LIBRERIA, posizioneRilascio, ruota, trattini} from './logica.js';
import {BARRA_LIBERA} from './misure.js';
import {qi} from './scala.js';
import {_} from './testi.js';

function blocco(nome) {
    return new St.Widget({name: nome, style_class: nome, reactive: true});
}

// Le icone hanno la grandezza scelta in Impostazioni: il dock segue solo la scala dello schermo.
const scala = () => St.ThemeContext.get_for_stage(global.stage).scale_factor;

function sistema(actor, [x, y, larghezza, altezza]) {
    const s = scala();
    actor.set_position(x * s, y * s);
    if (larghezza !== undefined)
        actor.set_size(larghezza * s, altezza * s);
}

function premi(app) {
    const finestre = app.get_windows();
    const davanti = finestre.includes(global.display.focus_window);
    const azione = azioneClic({
        aperta: app.state !== Shell.AppState.STOPPED,
        finestre: finestre.length,
        davanti,
    });
    if (azione === 'riduci') {
        finestre[0].minimize();
        return;
    }
    if (azione === 'mostra-finestre') {
        Main.overview.show();
        return;
    }
    app.activate();
    Main.overview.hide();
}

// Un dock su uno schermo. Le opzioni non cambiano mentre è in vita: quando
// cambiano viene distrutto e rifatto (vedi docks.js).
export class Dock {
    constructor(layoutManager, opzioni, avvisi) {
        this._avvisi = avvisi;
        this._layoutManager = layoutManager;
        this._opzioni = opzioni;
        this._menus = new Map();
        this._tasti = new Map();
        this._luoghi = [];
        this._monitor = Gio.VolumeMonitor.get();
        this._segni = [];
        this._sosta = 0;
        this._attesa = 0;
        this._ronda = 0;
        this._rivelato = false;
        this._scarto = 0;
        this._nome = new St.Label({
            name: 'frentani-dock-nome', style_class: 'frentani-dock-nome', visible: false,
        });
        Main.uiGroup.add_child(this._nome);

        this._contenitore = new St.Widget({name: 'frentani-dock', reactive: false});
        this._campo = blocco('frentani-dock-campo');
        this._blocco = blocco('frentani-dock-blocco');
        this._libreria = blocco('frentani-dock-libreria');
        this._contenitore.add_child(this._campo);
        this._contenitore.add_child(this._libreria);
        this._contenitore.add_child(this._blocco);
        this._blocco.add_child(this._mostraApplicazioni());

        layoutManager.addChrome(this._contenitore, {
            affectsStruts: opzioni.fisso,
            trackFullscreen: true,
        });
        // Qui si lasciano le icone: dal dock stesso o dalla griglia delle app.
        this._campo._delegate = {
            handleDragOver: source => this._accetta(source)
                ? DND.DragMotionResult.MOVE_DROP : DND.DragMotionResult.CONTINUE,
            acceptDrop: (source, _attore, x, y) =>
                this._lascia(source, (this._disp.lato ? y : x) / scala()),
        };
        // Con troppe app la rotella fa scorrere il dock invece di girare tra le finestre.
        this._campo.connect('captured-event', (_attore, evento) => {
            if (evento.type() !== Clutter.EventType.SCROLL || !this._disp.scorre)
                return Clutter.EVENT_PROPAGATE;
            const verso = {[Clutter.ScrollDirection.UP]: -1, [Clutter.ScrollDirection.DOWN]: 1,
                [Clutter.ScrollDirection.LEFT]: -1, [Clutter.ScrollDirection.RIGHT]: 1}[evento.get_scroll_direction()];
            const delta = evento.get_scroll_direction() === Clutter.ScrollDirection.SMOOTH
                ? evento.get_scroll_delta()[1] || evento.get_scroll_delta()[0] : verso ?? 0;
            this._scorri(this._scarto + delta * (this._opzioni.icona + 13));
            return Clutter.EVENT_STOP;
        });
        layoutManager.trackChrome(this._campo);
        layoutManager.trackChrome(this._blocco);
        layoutManager.trackChrome(this._libreria);
        this._menuManager = new PopupMenu.PopupMenuManager(this._campo);

        AppFavorites.getAppFavorites().connectObject('changed', () => this._riempi(), this);
        Shell.AppSystem.get_default().connectObject(
            'app-state-changed', () => this._riempi(),
            'installed-changed', () => this._riempi(), this);
        global.display.connectObject(
            'notify::focus-window', () => this._segna(),
            'window-demands-attention', () => this._segna(),
            'window-marked-urgent', () => this._segna(), this);
        if (opzioni.dischi) {
            this._monitor.connectObject('mount-added', () => this._riempi(),
                'mount-removed', () => this._riempi(), this);
        }
        if (opzioni.cestino) {
            this._cestino = Gio.File.new_for_uri('trash:///')
                .monitor_directory(Gio.FileMonitorFlags.NONE, null);
            this._cestino.connectObject('changed', () => this._riempi(), this);
        }
        this._riempi();
        if (!opzioni.fisso)
            this._scomparsa();
    }

    destroy() {
        for (const id of ['_sosta', '_attesa', '_ronda']) {
            if (this[id])
                GLib.source_remove(this[id]);
            this[id] = 0;
        }
        for (const oggetto of [AppFavorites.getAppFavorites(), Shell.AppSystem.get_default(),
            global.display, global.window_manager, global.workspace_manager, Main.overview])
            oggetto.disconnectObject(this);
        for (const menu of this._menus.values())
            menu.destroy();
        this._monitor.disconnectObject(this);
        this._cestino?.disconnectObject(this);
        this._cestino?.cancel();
        this._togliLuoghi();
        for (const actor of [this._bordo, this._contenitore]) {
            if (actor) {
                this._layoutManager.removeChrome(actor);
                actor.destroy();
            }
        }
        this._nome.destroy();
    }

    get _schermo() {
        const {x, y, width, height} = this._layoutManager.monitors[this._opzioni.schermo];
        const primario = this._opzioni.schermo === this._layoutManager.primaryIndex;
        const s = scala();
        return {x: x / s, y: y / s, width: width / s, height: height / s, sotto: primario ? qi(BARRA_LIBERA) : 0};
    }

    // Dock a scomparsa: esce se il puntatore tocca il bordo; con "intelligente"
    // resta anche finché nessuna finestra gli sta sotto.
    _scomparsa() {
        const {x, y, width, height} = this._schermo;
        this._bordo = new St.Widget({name: 'frentani-dock-bordo', reactive: true});
        sistema(this._bordo, {
            BOTTOM: [x, y + height - 1, width, 1],
            LEFT: [x, y, 1, height],
            RIGHT: [x + width - 1, y, 1, height],
        }[this._opzioni.posizione]);
        this._layoutManager.addChrome(this._bordo, {trackFullscreen: true});
        this._bordo.connect('enter-event', () => {
            this._rivelato = true;
            this._mostraONascondi();
            this._ronda ||= GLib.timeout_add(GLib.PRIORITY_DEFAULT, 300, () => this._controlla());
            return Clutter.EVENT_PROPAGATE;
        });

        const dopo = () => {
            this._attesa ||= GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                this._attesa = 0;
                this._mostraONascondi();
                return GLib.SOURCE_REMOVE;
            });
        };
        global.display.connectObject('restacked', dopo, 'grab-op-end', dopo, this);
        global.window_manager.connectObject('map', dopo, 'destroy', dopo,
            'size-changed', dopo, 'minimize', dopo, 'unminimize', dopo, this);
        global.workspace_manager.connectObject('active-workspace-changed', dopo, this);
        Main.overview.connectObject('showing', dopo, 'hidden', dopo, this);
        dopo();
    }

    _sopraIlDock() {
        const [x, y] = global.get_pointer();
        const [dx, dy] = this._contenitore.get_transformed_position();
        return x >= dx && x <= dx + this._contenitore.width &&
            y >= dy && y <= dy + this._contenitore.height;
    }

    _controlla() {
        if (this._sopraIlDock() || [...this._menus.values(), ...this._luoghi.map(l => l.menu)].some(m => m.isOpen))
            return GLib.SOURCE_CONTINUE;
        this._ronda = 0;
        this._rivelato = false;
        this._mostraONascondi();
        return GLib.SOURCE_REMOVE;
    }

    _finestraSotto() {
        const [x, y, larghezza, altezza] = this._disp.contenitore.map(n => n * scala());
        const area = global.workspace_manager.get_active_workspace();
        return area.list_windows().some(finestra => {
            if (finestra.minimized || finestra.get_window_type() === Meta.WindowType.DESKTOP)
                return false;
            const r = finestra.get_frame_rect();
            return r.x < x + larghezza && r.x + r.width > x &&
                r.y < y + altezza && r.y + r.height > y;
        });
    }

    _mostraONascondi() {
        const visibile = this._opzioni.fisso || this._rivelato || Main.overview.visible ||
            (this._opzioni.intelligente && !this._finestraSotto());
        this._campo.visible = visibile;
        this._blocco.visible = visibile;
        this._libreria.visible = visibile && !!this._disp.libreria;
        if (!visibile)
            this._nascondiNome();
    }

    _mostraApplicazioni() {
        const icona = new St.Icon({
            gicon: new Gio.FileIcon({
                file: Gio.File.new_for_uri(import.meta.url).get_parent()
                    .resolve_relative_path('immagini/app/mostra-applicazioni.svg'),
            }),
            icon_size: this._opzioni.icona,
        });
        const tasto = new St.Button({
            name: 'frentani-dock-mostra',
            style_class: 'frentani-dock-tasto',
            accessible_name: _('Mostra applicazioni'),
            child: icona,
            can_focus: true,
        });
        tasto.connect('clicked', () => {
            if (Main.overview.visible)
                Main.overview.hide();
            else
                Main.overview.show(ControlsState.APP_GRID);
        });
        return tasto;
    }

    _icona(app) {
        const tasto = new St.Button({
            name: 'frentani-dock-app',
            style_class: 'frentani-dock-tasto',
            accessible_name: app.get_name(),
            // Sul suo riquadro chiaro la Libreria ha le sole custodie, senza il fondo bordato dell'icona.
            child: app.id === LIBRERIA ? new St.Icon({
                icon_name: 'org.frentani.Libreria-riquadro', fallback_icon_name: 'org.frentani.Libreria',
                icon_size: this._opzioni.icona,
            }) : app.create_icon_texture(this._opzioni.icona),
            button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO | St.ButtonMask.THREE,
            can_focus: true,
        });
        tasto.set_size(this._opzioni.icona * scala(), this._opzioni.icona * scala());
        // La Libreria sta ferma nel suo riquadro.
        if (app.id !== LIBRERIA)
            this._trascinabile(app, tasto);
        tasto.connect('clicked', (_tasto, pulsante) => {
            this._nascondiNome();
            const nuova = pulsante === Clutter.BUTTON_MIDDLE ||
                (global.get_pointer()[2] & Clutter.ModifierType.CONTROL_MASK);
            if (pulsante === Clutter.BUTTON_SECONDARY)
                this._apriMenu(app, tasto);
            else if (nuova && app.state === Shell.AppState.RUNNING && app.can_open_new_window())
                app.open_new_window(-1);
            else
                premi(app);
        });
        tasto.connect('popup-menu', () => this._apriMenu(app, tasto));
        tasto.connect('scroll-event', (_tasto, evento) => {
            const verso = {
                [Clutter.ScrollDirection.UP]: -1,
                [Clutter.ScrollDirection.DOWN]: 1,
            }[evento.get_scroll_direction()];
            if (verso)
                this._ruota(app, verso);
            return Clutter.EVENT_STOP;
        });
        tasto.connect('notify::hover', () => {
            this._nascondiNome();
            if (!tasto.hover)
                return;
            this._sosta = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 300, () => {
                this._sosta = 0;
                this._mostraNome(app, tasto);
                return GLib.SOURCE_REMOVE;
            });
        });
        tasto.connect('key-focus-in', () => {
            const i = this._ordine.indexOf(app);
            if (i < 0)
                return;
            const [x, y] = this._disp.icone[i];
            const [, , larga, alta] = this._disp.campo;
            const [inizio, lungo] = this._disp.lato ? [y, alta] : [x, larga];
            if (inizio < 21)
                this._scorri(this._scarto + inizio - 21);
            else if (inizio + this._opzioni.icona + 21 > lungo)
                this._scorri(this._scarto + inizio + this._opzioni.icona + 21 - lungo);
        });
        tasto.connect('destroy', () => this._nascondiNome());
        app.connectObject('windows-changed', () => this._segna(), tasto);
        return tasto;
    }

    _trascinabile(app, tasto) {
        tasto._delegate = {
            app,
            getDragActor: () => app.create_icon_texture(this._opzioni.icona),
            getDragActorSource: () => tasto,
        };
        const trascinamento = DND.makeDraggable(tasto);
        trascinamento.connect('drag-begin', () => {
            this._nascondiNome();
            Main.overview.beginItemDrag(tasto._delegate);
        });
        trascinamento.connect('drag-cancelled', () => {
            Main.overview.cancelledItemDrag(tasto._delegate);
            // Lasciata fuori dal dock: non è più preferita (GNOME offre "Annulla").
            const preferiti = AppFavorites.getAppFavorites();
            if (!this._sopraIlDock() && preferiti.isFavorite(app.id))
                preferiti.removeFavorite(app.id);
        });
        trascinamento.connect('drag-end', () => Main.overview.endItemDrag(tasto._delegate));
    }

    _accetta(source) {
        return !!source.app && source.app.id !== LIBRERIA && !source.app.is_window_backed() &&
            global.settings.is_writable('favorite-apps');
    }

    _lascia(source, x) {
        if (!this._accetta(source))
            return false;
        const preferiti = AppFavorites.getAppFavorites();
        const elenco = preferiti.getFavorites();
        const da = elenco.indexOf(source.app);
        const posto = posizioneRilascio(x + this._scarto, elenco.length, da, this._opzioni.icona);
        if (da < 0)
            preferiti.addFavoriteAtPos(source.app.id, posto);
        else if (da !== posto)
            preferiti.moveFavoriteToPos(source.app.id, posto);
        return true;
    }

    _scorri(dove) {
        const scarto = Math.round(Math.max(0, Math.min(this._disp.scorre, dove)));
        if (scarto === this._scarto)
            return;
        this._scarto = scarto;
        this._nascondiNome();
        this._riempi();
    }

    // L'ordine di apertura resta fermo mentre si gira; quello di uso no.
    _ruota(app, verso) {
        const finestre = app.get_windows()
            .sort((a, b) => a.get_stable_sequence() - b.get_stable_sequence());
        const i = ruota(finestre.length,
            finestre.indexOf(global.display.focus_window), verso);
        if (i >= 0)
            Main.activateWindow(finestre[i]);
    }

    _mostraNome(app, tasto) {
        if (this._menus.get(tasto)?.isOpen)
            return;
        this._nome.text = app.get_name();
        this._nome.show();
        const [x, y] = tasto.get_transformed_position();
        const {width: l, height: a} = this._nome;
        const [nx, ny] = {
            BOTTOM: [x + (tasto.width - l) / 2, y - a - 21],
            LEFT: [x + tasto.width + 21, y + (tasto.height - a) / 2],
            RIGHT: [x - l - 21, y + (tasto.height - a) / 2],
        }[this._opzioni.posizione];
        this._nome.set_position(Math.round(nx), Math.round(ny));
    }

    _nascondiNome() {
        if (this._sosta)
            GLib.source_remove(this._sosta);
        this._sosta = 0;
        this._nome.hide();
    }

    _apriMenu(app, tasto) {
        this._nascondiNome();
        let menu = this._menus.get(tasto);
        if (!menu) {
            // Il menu delle app di GNOME: nuova finestra, azioni, preferiti, dettagli.
            menu = new AppMenu(tasto, this._latoMenu, {favoritesSection: app.id !== LIBRERIA});
            menu.setApp(app);
            menu.actor.add_style_class_name('frentani-menu-dock');
            menu.actor.hide();
            Main.uiGroup.add_child(menu.actor);
            this._menuManager.addMenu(menu);
            this._menus.set(tasto, menu);
        }
        menu.open();
    }

    // Le icone e i loro menu restano gli stessi finché l'app è nel dock:
    // ricrearli a ogni aggiornamento chiuderebbe il menu aperto.
    _riempi() {
        const sistemaApp = Shell.AppSystem.get_default();
        const libreria = sistemaApp.lookup_app(LIBRERIA);
        // La Libreria ha il suo riquadro: nel campo non compare, né aperta né tra le preferite.
        const nelCampo = app => app.id !== LIBRERIA;
        const preferite = AppFavorites.getAppFavorites().getFavorites().filter(nelCampo);
        const {altre} = appDelDock(preferite, sistemaApp.get_running());
        const tutte = [...preferite, ...altre.filter(nelCampo)];

        for (const [app, tasto] of this._tasti) {
            if (app !== libreria && !tutte.includes(app)) {
                this._menus.get(tasto)?.destroy();
                this._menus.delete(tasto);
                tasto.destroy();
                this._tasti.delete(app);
            }
        }
        const altri = luoghi(this._opzioni);
        this._disp = disposizione(this._opzioni.posizione, this._opzioni.icona,
            preferite.length, tutte.length + altri.length, this._schermo, this._opzioni.pannello, this._scarto, !!libreria);
        if (this._scarto > this._disp.scorre) {
            this._scarto = this._disp.scorre;
            this._riempi();
            return;
        }

        sistema(this._contenitore, this._disp.contenitore);
        sistema(this._campo, this._disp.campo);
        sistema(this._blocco, this._disp.blocco);
        // Si taglia solo nel verso in cui scorre: l'ombra sopra e sotto resta.
        const [, , larga, alta] = this._disp.campo;
        if (!this._disp.scorre)
            this._campo.remove_clip();
        else if (this._disp.lato)
            this._campo.set_clip(-34, 0, larga * scala() + 68, alta * scala());
        else
            this._campo.set_clip(0, -34, larga * scala(), alta * scala() + 68);
        // Il blocco cresce con le icone: Mostra applicazioni resta al centro.
        sistema(this._blocco.first_child, [17, 17]);
        this._libreria.visible = !!libreria && this._campo.visible;
        if (libreria) {
            let tasto = this._tasti.get(libreria);
            if (!tasto) {
                tasto = this._icona(libreria);
                this._tasti.set(libreria, tasto);
                this._libreria.add_child(tasto);
            }
            tasto.opacity = libreria.state === Shell.AppState.STARTING ? 153 : 255;
            sistema(this._libreria, this._disp.libreria);
            sistema(tasto, [17, 17]);
        }

        this._linea?.destroy();
        this._linea = null;
        if (this._disp.linea) {
            this._linea = new St.Widget({
                name: 'frentani-dock-linea', style_class: 'frentani-dock-linea'});
            sistema(this._linea, this._disp.linea);
            this._campo.add_child(this._linea);
        }
        tutte.forEach((app, i) => {
            let tasto = this._tasti.get(app);
            if (!tasto) {
                tasto = this._icona(app);
                this._tasti.set(app, tasto);
                this._campo.add_child(tasto);
            }
            sistema(tasto, this._disp.icone[i]);
        });
        this._ordine = tutte;
        this._togliLuoghi();
        altri.forEach((voce, i) => {
            const tasto = tastoLuogo(voce, this._opzioni.icona);
            sistema(tasto, this._disp.icone[tutte.length + i]);
            this._campo.add_child(tasto);
            const menu = menuLuogo(voce, tasto, this._latoMenu);
            menu.actor.add_style_class_name('frentani-menu-dock');
            menu.actor.hide();
            Main.uiGroup.add_child(menu.actor);
            this._menuManager.addMenu(menu);
            tasto.connect('clicked', (_t, pulsante) => {
                this._nascondiNome();
                if (pulsante === Clutter.BUTTON_SECONDARY)
                    menu.open();
                else
                    voce.apri();
            });
            tasto.connect('popup-menu', () => menu.open());
            this._luoghi.push({tasto, menu});
        });
        this._segna();
    }

    get _latoMenu() {
        return {BOTTOM: St.Side.BOTTOM, LEFT: St.Side.LEFT, RIGHT: St.Side.RIGHT}[
            this._opzioni.posizione];
    }

    _togliLuoghi() {
        for (const {tasto, menu} of this._luoghi) {
            menu.destroy();
            tasto.destroy();
        }
        this._luoghi = [];
    }

    _mostraAvvisi(app, i) {
        const voce = this._avvisi.voci.get(app.id);
        if (!voce)
            return;
        const [x, y] = this._disp.icone[i];
        const lato = this._opzioni.icona;
        const aggiungi = actor => {
            this._campo.add_child(actor);
            this._segni.push(actor);
        };
        if (voce['count-visible'] && voce.count > 0) {
            const numero = new St.Label({
                name: 'frentani-dock-numero', style_class: 'frentani-dock-numero',
                text: voce.count > 99 ? '99+' : `${voce.count}`,
            });
            sistema(numero, [x + lato - 13, y - 8]);
            aggiungi(numero);
        }
        if (voce['progress-visible']) {
            const fondo = new St.Widget({style_class: 'frentani-dock-avanzamento-fondo'});
            sistema(fondo, [x + 4, y + lato + 2, lato - 8, 3]);
            aggiungi(fondo);
            const barra = new St.Widget({
                name: 'frentani-dock-avanzamento', style_class: 'frentani-dock-avanzamento'});
            const fatto = Math.max(0, Math.min(1, voce.progress ?? 0));
            sistema(barra, [x + 4, y + lato + 2, Math.round((lato - 8) * fatto), 3]);
            aggiungi(barra);
        }
    }

    // Segni sotto le app aperte: rossi per quella in primo piano o che chiama.
    _segna() {
        this._segni.forEach(segno => segno.destroy());
        this._segni = [];
        this._ordine.forEach((app, i) => {
            const tasto = this._tasti.get(app);
            // Mentre parte l'icona è sbiadita, finché non compare la finestra.
            tasto.opacity = app.state === Shell.AppState.STARTING ? 153 : 255;
            this._mostraAvvisi(app, i);
            if (app.state === Shell.AppState.STOPPED)
                return;
            const finestre = app.get_windows();
            const rosso = finestre.some(f => f === global.display.focus_window ||
                f.demands_attention || f.urgent) ||
                this._avvisi.voci.get(app.id)?.urgent;
            for (const tratto of trattini(finestre.length)) {
                const segno = new St.Widget({
                    name: 'frentani-trattino',
                    style_class: rosso ? 'frentani-trattino attiva' : 'frentani-trattino',
                });
                sistema(segno, this._disp.segno(tratto, i));
                this._campo.add_child(segno);
                this._segni.push(segno);
            }
        });
    }
}
