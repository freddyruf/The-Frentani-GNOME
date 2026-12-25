// Il menu di un'app nel dock e nella griglia (42:1995): le azioni sono di GNOME.
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {AppMenu} from '../appMenu.js';
import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import {scorciatoia, vestiMenu, voceConIcona} from './menu-barra.js';
import {_} from './testi.js';

const dueSchede = () => !!global.get_switcheroo_control()?.get_cached_property('HasDualGpu')?.unpack();

// Senza un negozio che li mostri, i dettagli stanno nella pagina dell'app in Impostazioni.
function apriDettagli(app) {
    const sistema = Shell.AppSystem.get_default();
    const impostazioni = sistema.lookup_app('org.frentani.Impostazioni.desktop') ??
        sistema.lookup_app('org.gnome.Settings.desktop');
    try {
        const [, argomenti] = GLib.shell_parse_argv(impostazioni.app_info.get_commandline().replace(/ %[a-zA-Z]/g, ''));
        Gio.Subprocess.new([...argomenti, 'applications', app.id.replace(/\.desktop$/, '')], Gio.SubprocessFlags.NONE);
        Main.overview.hide();
    } catch (e) {
        logError(e, _("Dettagli dell'app"));
    }
}

function veste(menu, lato) {
    vestiMenu(menu, {
        [St.Side.BOTTOM]: (_l, a) => [-6, a - 7],
        [St.Side.RIGHT]: l => [l - 7, -6],
    }[lato] ?? (() => [-6, -6]));

    voceConIcona(menu._newWindowItem, 'list-add-symbolic');
    voceConIcona(menu._onGpuMenuItem, 'list-add-symbolic');
    voceConIcona(menu._detailsItem, 'dialog-information-symbolic');
    scorciatoia(voceConIcona(menu._quitItem, 'system-log-out-symbolic'), 'Ctrl+Q');
    menu._detailsItem.label.text = _("Dettagli dell'app");
    menu._frentaniDettagli = voceConIcona(new PopupMenu.PopupMenuItem(_("Dettagli dell'app")), 'dialog-information-symbolic');
    menu._frentaniDettagli.connect('activate', () => apriDettagli(menu._app));
    menu.addMenuItem(menu._frentaniDettagli, menu._getMenuItems().indexOf(menu._detailsItem));
    menu._quitItem.label.text = _('Esci');

    // Le finestre aperte stanno in un sottomenu a lato invece che in cima.
    const finestre = new PopupMenu.PopupSubMenuMenuItem(_('Finestre aperte'));
    voceConIcona(finestre, 'view-reveal-symbolic');
    menu._frentaniFinestre = finestre;
    const voci = menu._getMenuItems();
    menu.addMenuItem(finestre, voci.indexOf(menu._onGpuMenuItem) + 1);
    menu._windowSection.actor.hide();
    // La linea tra le azioni e i preferiti in Figma non c'è.
    voci[voci.indexOf(menu._toggleFavoriteItem) - 1].destroy();
    const preferito = new St.Icon({style_class: 'frentani-menu-icona'});
    menu._toggleFavoriteItem.setOrnament(PopupMenu.Ornament.HIDDEN);
    menu._toggleFavoriteItem.insert_child_at_index(preferito, 0);
    menu._frentaniPreferito = preferito;
}

export function sistemaMenuApp() {
    const {prototype} = AppMenu;
    const {setApp, _updateFavoriteItem, _updateGpuItem, _updateDetailsVisibility, _updateWindowsSection} = prototype;

    prototype.setApp = function (app) {
        if (app && !this._frentaniFinestre)
            veste(this, this._arrowSide);
        setApp.call(this, app);
        // Le azioni dell'app non hanno un'icona: resta il posto vuoto, allineate alle altre.
        for (const voce of this._actionSection._getMenuItems())
            voce.setOrnament(PopupMenu.Ornament.NONE);
    };
    prototype._updateFavoriteItem = function () {
        _updateFavoriteItem.call(this);
        if (!this._frentaniPreferito || !this._app)
            return;
        const preferita = this._appFavorites.isFavorite(this._app.id);
        this._toggleFavoriteItem.label.text = preferita ? _('Rimuovi dai preferiti') : _('Aggiungi ai preferiti');
        this._frentaniPreferito.icon_name = preferita ? 'list-remove-symbolic' : 'list-add-symbolic';
    };
    prototype._updateGpuItem = function () {
        _updateGpuItem.call(this);
        if (!this._app)
            return;
        this._onGpuMenuItem.visible = dueSchede() &&
            (this._app.state === Shell.AppState.STOPPED || this._app.can_open_new_window());
        this._onGpuMenuItem.label.text = this._getNonDefaultLaunchGpu() === Shell.AppLaunchGpu.DEFAULT
            ? _('Avvia con la scheda integrata') : _('Avvia con la scheda dedicata');
    };
    prototype._updateWindowsSection = function () {
        if (!this._frentaniFinestre) {
            _updateWindowsSection.call(this);
            return;
        }
        if (this._updateWindowsLaterId)
            global.compositor.get_laters().remove(this._updateWindowsLaterId);
        this._updateWindowsLaterId = 0;
        this._openWindowsHeader.hide();
        const {menu} = this._frentaniFinestre;
        menu.removeAll();
        const aperte = this._app?.get_windows().filter(f => !f.skip_taskbar) ?? [];
        this._frentaniFinestre.visible = aperte.length > 0;
        for (const finestra of aperte) {
            const nome = () => finestra.title || this._app.get_name();
            const voce = menu.addAction(nome(), evento => Main.activateWindow(finestra, evento.get_time()));
            voce.setOrnament(PopupMenu.Ornament.HIDDEN);
            finestra.connectObject('notify::title', () => (voce.label.text = nome()), voce);
        }
    };
    prototype._updateDetailsVisibility = function () {
        _updateDetailsVisibility.call(this);
        if (this._frentaniDettagli)
            this._frentaniDettagli.visible = !this._detailsItem.visible && !!this._app?.app_info;
    };
}
