// Anteprime delle finestre in Attività (42:1609): sopra ognuna una barra alta 34
// con icona, titolo e chiudi, sempre visibile. Disposizione e azioni sono di GNOME.
import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {WindowPreview} from '../windowPreview.js';
import {Workspace} from '../workspace.js';
import {WorkspaceThumbnail} from '../workspaceThumbnail.js';
import {_} from './testi.js';

const ALTA = 34, SOTTO = 13;

const scala = () => St.ThemeContext.get_for_stage(global.stage).scale_factor;

function creaBarra(vista) {
    const {_icon: icona, _title: titolo, _closeButton: chiudi} = vista;
    icona.destroy();
    const app = Shell.WindowTracker.get_default().get_window_app(vista.metaWindow);
    vista._icon = app.create_icon_texture(21);

    // Prosegue dietro la finestra: gli angoli tondi delle app non lasciano buchi.
    const barra = new St.BoxLayout({
        name: 'frentani-anteprima', style_class: 'frentani-anteprima', reactive: true, height: (ALTA + SOTTO) * scala()});
    for (const attore of [titolo, chiudi]) {
        attore.clear_constraints();
        vista.remove_child(attore);
        attore.y_align = Clutter.ActorAlign.CENTER;
    }
    titolo.set({visible: true, x_expand: true, style_class: 'frentani-anteprima-titolo'});
    chiudi.set({visible: vista._windowCanClose(), style_class: 'frentani-anteprima-chiudi',
        accessible_name: _('Chiudi')});
    vista._icon.y_align = Clutter.ActorAlign.CENTER;
    for (const attore of [vista._icon, titolo, chiudi])
        barra.add_child(attore);

    vista.insert_child_at_index(barra, 0);
    // Larga quanto l'anteprima: la finestra qui dentro prende la misura solo dopo.
    barra.translation_y = -ALTA * scala();
    barra.add_constraint(new Clutter.BindConstraint({source: vista, coordinate: Clutter.BindCoordinate.WIDTH}));
    vista._frentaniBarra = barra;
    vista._updateIconScale();
}

// Su Wayland la finestra di un'app avviata qui si apre nell'area attiva: va portata
// in quella su cui si è lasciata l'icona.
function portaLaPrimaFinestra(app, area) {
    const dove = {};
    const basta = () => {
        clearTimeout(scade);
        app.disconnectObject(dove);
    };
    const gia = new Set(app.get_windows());
    const scade = setTimeout(basta, 15000);
    app.connectObject('windows-changed', () => {
        const nuova = app.get_windows().find(f => !gia.has(f));
        if (!nuova)
            return;
        basta();
        nuova.change_workspace(area);
        area.activate_with_focus(nuova, global.get_current_time());
    }, dove);
}

export function sistemaAnteprime() {
    const accetta = WorkspaceThumbnail.prototype.acceptDropInternal;
    WorkspaceThumbnail.prototype.acceptDropInternal = function (cosa, ...resto) {
        const area = this.metaWorkspace;
        if (cosa.app)
            portaLaPrimaFinestra(cosa.app, area);
        return accetta.call(this, cosa, ...resto);
    };
    // Lo sfondo dell'area sfuma nel velo: in Attività non resta un riquadro arancione.
    const creaArea = Workspace.prototype._init;
    Workspace.prototype._init = function (...argomenti) {
        creaArea.apply(this, argomenti);
        const {_background: sfondo, _overviewAdjustment: stato} = this;
        if (!sfondo || !stato)
            return;
        const sfuma = () => (sfondo.opacity = 255 * Math.max(0, 1 - stato.value));
        stato.connectObject('notify::value', sfuma, sfondo);
        sfuma();
    };

    const {prototype} = WindowPreview;
    const {_init, _updateIconScale} = prototype;

    prototype._init = function (...argomenti) {
        _init.apply(this, argomenti);
        creaBarra(this);
    };
    // La barra compare con Attività e se ne va con lei.
    prototype._updateIconScale = function () {
        if (!this._frentaniBarra) {
            _updateIconScale.call(this);
            return;
        }
        const {initialState, finalState, currentState} = this._overviewAdjustment.getStateTransitionParams();
        const qui = initialState === 1 || finalState === 1;
        this._frentaniBarra.opacity = qui ? 255 * (1 - Math.abs(1 - currentState)) : 0;
    };
    prototype._adjustOverlayOffsets = () => {};
    prototype.overlapHeights = () => [0, 0];
    prototype.chromeHeights = () => [ALTA * scala(), 0];
    prototype.chromeWidths = () => [0, 0];
    prototype.showOverlay = function () {
        if (!this._overlayEnabled || this._overlayShown)
            return;
        this._overlayShown = true;
        this._restack();
        this._closeButton.visible = this._windowCanClose();
        this._frentaniBarra.add_style_pseudo_class('hover');
        this.emit('show-chrome');
    };
    prototype.hideOverlay = function () {
        if (!this._overlayShown)
            return;
        this._overlayShown = false;
        this._restack();
        this._frentaniBarra.remove_style_pseudo_class('hover');
    };
}
