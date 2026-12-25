// I menu che escono dalla barra (54:57013, 115:102984): voci di GNOME, aspetto nostro.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import {Levetta, metti} from './pezzi.js';
import {grande, q} from './scala.js';
import {_} from './testi.js';

// Un attore sopra un altro, fuori dalla sua disposizione: lo segue in tutto.
export function sopra(attore, sorgente, posto, chiude = sorgente) {
    const padre = Main.uiGroup;
    padre.add_child(attore);
    const segui = () => {
        const visibile = sorgente.mapped && sorgente.get_paint_opacity() > 0;
        attore.visible = visibile;
        if (!visibile)
            return;
        const [x, y] = sorgente.get_transformed_position();
        const [dx, dy] = posto(sorgente.width, sorgente.height);
        attore.set_position(Math.round(x + dx), Math.round(y + dy));
        attore.opacity = sorgente.get_paint_opacity();
        padre.set_child_above_sibling(attore, null);
    };
    attore.hide();
    const prima = global.stage.connect('before-paint', () => {
        if (sorgente.mapped || attore.visible)
            segui();
    });
    sorgente.connect('notify::mapped', segui);
    attore.connect('destroy', () => global.stage.disconnect(prima));
    chiude.connect('destroy', () => attore.destroy());
    return attore;
}

// Il punto rosso di Sapper sull'angolo del menu da cui esce.
export function puntoRosso(menu, dove = l => [l - q(20), -q(6)]) {
    sopra(grande(new St.Widget({name: 'frentani-punto', style_class: 'frentani-punto'}), 12, 12),
        menu.box, dove, menu.actor);
}

export function vestiMenu(menu, dove) {
    menu.box.add_style_class_name('frentani-menu-barra');
    puntoRosso(menu, dove);
    // Qui stanno i sottomenu: alto zero, così non sposta le voci.
    menu._frentaniLato = new St.Widget({layout_manager: new Clutter.FixedLayout(), width: 1, height: 0});
    menu.box.add_child(menu._frentaniLato);
    sottomenuAlPassaggio(menu);
}

// L'interruttore di GNOME resta, invisibile: comanda ancora lui.
export function levaAlPosto(voce) {
    const interruttore = voce._switch;
    const leva = new Levetta(21, 26);
    const posto = grande(new St.Widget({y_align: Clutter.ActorAlign.CENTER}), 21, 26);
    voce._statusBin.child = null;
    metti(posto, leva.actor, 0, 0);
    metti(posto, interruttore, 0, 0, 21, 26);
    interruttore.opacity = 0;
    voce._statusBin.child = posto;
    const aggiorna = () => leva.porta(interruttore.state ? 'su' : 'giu');
    interruttore.connect('notify::state', aggiorna);
    aggiorna();
}

export function voceConIcona(voce, icona) {
    voce.setOrnament(PopupMenu.Ornament.HIDDEN);
    voce.insert_child_at_index(new St.Icon({
        icon_name: icona, style_class: 'frentani-menu-icona', y_align: Clutter.ActorAlign.CENTER,
    }), 0);
    return voce;
}

export function scorciatoia(voce, tasti) {
    voce.add_child(new St.Label({
        text: tasti, style_class: 'frentani-menu-tasti', x_expand: true,
        x_align: Clutter.ActorAlign.END, y_align: Clutter.ActorAlign.CENTER,
    }));
    return voce;
}

export function sistemaAccessibilita() {
    const {a11y} = Main.panel.statusArea;
    if (!a11y)
        return;
    a11y.add_style_class_name('frentani-tasto-barra');
    vestiMenu(a11y.menu);
    const voci = a11y.menu._getMenuItems();
    for (const voce of voci) {
        voce.setOrnament?.(PopupMenu.Ornament.HIDDEN);
        if (voce instanceof PopupMenu.PopupSwitchMenuItem)
            levaAlPosto(voce);
    }
    voceConIcona(voci.at(-1), 'emblem-system-symbolic').label.text = _('Impostazioni di accessibilità');
}

// Accanto all'orologio: punto rosso con avvisi non letti, simbolo con Non disturbare.
export function sistemaSegnoAvvisi() {
    const {_indicator: segno, menu} = Main.panel.statusArea.dateMenu;
    // Per GNOME un avviso è letto appena la striscia compare; qui quando si apre il centro notifiche.
    let letto = GLib.DateTime.new_now_utc();
    const nonLetti = () => Main.messageTray.getSources().some(fonte => fonte.notifications.some(
        n => n.datetime.compare(letto) > 0 && n !== Main.messageTray._notification));
    menu.connect('open-state-changed', () => {
        letto = GLib.DateTime.new_now_utc();
        aggiorna();
    });
    const aggiorna = () => {
        const zitto = !segno._settings.get_boolean('show-banners');
        segno.visible = zitto || nonLetti();
        segno.icon_name = zitto ? 'notifications-disabled-symbolic' : null;
        segno.accessible_name = zitto ? _('Non disturbare attivo') : _('Avvisi non letti');
        segno[zitto ? 'add_style_class_name' : 'remove_style_class_name']('zitto');
    };
    segno._sync = aggiorna;
    segno._settings.connect('changed::show-banners', aggiorna);
    const {_hideNotificationCompleted: sparita} = Object.getPrototypeOf(Main.messageTray);
    Main.messageTray._hideNotificationCompleted = function () {
        sparita.call(this);
        aggiorna();
    };
    Main.messageTray.connect('queue-changed', aggiorna);
    aggiorna();
}

// Rotella ±5% e clic centrale muto sull'icona del volume.
export function sistemaVolumeInBarra(quickSettings) {
    const pronto = () => {
        const volume = quickSettings._volumeOutput;
        const {_control: controllo, _output: uscita, _indicator: icona} = volume;
        let resto = 0;
        volume._handleScrollEvent = (voce, evento) => {
            if (evento.get_flags() & Clutter.EventFlags.FLAG_POINTER_EMULATED || !voce.stream)
                return Clutter.EVENT_STOP;
            const verso = evento.get_scroll_direction();
            if (verso === Clutter.ScrollDirection.SMOOTH)
                resto -= evento.get_scroll_delta()[1];
            else
                resto += verso === Clutter.ScrollDirection.UP ? 1 : verso === Clutter.ScrollDirection.DOWN ? -1 : 0;
            const scatti = Math.trunc(resto);
            resto -= scatti;
            if (scatti) {
                const massimo = controllo.get_vol_max_norm();
                const nuovo = Math.round(voce.stream.volume / massimo * 20 + scatti) / 20;
                voce.stream.volume = Math.max(0, Math.min(1, nuovo)) * massimo;
                voce.stream.push_volume();
                voce.stream.change_is_muted(nuovo <= 0);
                voce.showOSD();
            }
            return Clutter.EVENT_STOP;
        };
        icona.connect('button-press-event', (_a, evento) => {
            if (evento.get_button() !== Clutter.BUTTON_MIDDLE || !uscita.stream)
                return Clutter.EVENT_PROPAGATE;
            uscita.stream.change_is_muted(!uscita.stream.is_muted);
            uscita.showOSD();
            return Clutter.EVENT_STOP;
        });
    };
    // GNOME riempie il pulsante dopo aver caricato i moduli.
    if (quickSettings._volumeOutput)
        pronto();
    else
        quickSettings._indicators.connect('child-added', () => {
            if (quickSettings._volumeOutput && !quickSettings._frentaniVolume) {
                quickSettings._frentaniVolume = true;
                pronto();
            }
        });
}

// Sottomenu a lato (02-componenti): GNOME li apre dentro il menu, qui accanto.
// Restano figli del menu, altrimenti la presa del puntatore li escluderebbe.
function apriALato(sotto, menu) {
    const {box} = menu;
    const lato = menu._frentaniLato;
    if (sotto.actor.get_parent() !== lato) {
        sotto.actor.get_parent()?.remove_child(sotto.actor);
        lato.add_child(sotto.actor);
        sotto.actor.style_class = 'frentani-sottomenu';
        sotto.actor.clip_to_allocation = false;
    }
    sotto.actor.show();
    const voce = sotto.sourceActor;
    const [x, y] = voce.get_transformed_position();
    // Un attore alto zero non ha una posizione trasformata: si parte dal menu.
    const [bx, by] = box.get_transformed_position();
    const {x1, y1} = lato.get_allocation_box();
    const [lx, ly] = [bx + x1, by + y1];
    const area = Main.layoutManager.findMonitorForActor(voce) ?? Main.layoutManager.primaryMonitor;
    const [, , larga, alta] = sotto.actor.get_preferred_size();
    const interno = voce.get_transformed_extents();
    let sx = Math.max(bx + box.width, interno.get_x() + interno.get_width()) + 4;
    if (sx + larga > area.x + area.width)
        sx = Math.min(bx, x) - larga - 4;
    const cima = area.y + q(34);
    const sy = Math.clamp(y - q(8), cima, Math.max(cima, area.y + area.height - alta - 13));
    sotto.actor.set_position(Math.round(sx - lx), Math.round(sy - ly));
}

export function sistemaSottomenu() {
    const {PopupSubMenu, PopupSubMenuMenuItem} = PopupMenu;
    const aLato = sotto => sotto._getTopMenu().box?.has_style_class_name('frentani-menu-barra');
    const {open, close} = PopupSubMenu.prototype;
    const {activate} = PopupSubMenuMenuItem.prototype;
    PopupSubMenu.prototype.open = function (animate) {
        if (!aLato(this)) {
            open.call(this, animate);
            return;
        }
        if (this.isOpen || this.isEmpty())
            return;
        this.isOpen = true;
        this.emit('open-state-changed', true);
        apriALato(this, this._getTopMenu());
    };
    PopupSubMenu.prototype.close = function (animate) {
        if (!aLato(this)) {
            close.call(this, animate);
            return;
        }
        if (!this.isOpen)
            return;
        this.isOpen = false;
        this.emit('open-state-changed', false);
        if (this._activeMenuItem)
            this._activeMenuItem.active = false;
        this.actor.hide();
    };
    // Il puntatore l'ha già aperto: il clic non deve richiuderlo.
    PopupSubMenuMenuItem.prototype.activate = function (evento) {
        if (aLato(this.menu))
            this.menu.open();
        else
            activate.call(this, evento);
    };
}

// Il sottomenu si apre dopo 200 ms sulla voce e si chiude passando a un'altra.
export function sottomenuAlPassaggio(menu) {
    let attesa = 0;
    const ferma = () => {
        if (attesa)
            GLib.source_remove(attesa);
        attesa = 0;
    };
    menu.connect('active-changed', (_m, voce) => {
        ferma();
        if (!voce)
            return;
        attesa = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 200, () => {
            attesa = 0;
            for (const altra of menu._getMenuItems()) {
                if (altra !== voce && altra.menu?.isOpen)
                    altra.menu.close();
            }
            if (voce.active && voce.sensitive && voce.menu)
                voce.menu.open();
        });
    });
    menu.connect('open-state-changed', (_m, aperto) => {
        if (!aperto)
            ferma();
    });
    menu.actor.connect('destroy', ferma);
}
