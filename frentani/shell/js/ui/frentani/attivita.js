// Attività, griglia e ricerca restano quelle di GNOME: qui velo, posizioni e
// il bottone "Tutte le app" di Figma (42:1609 e 42:1636).
import Clutter from 'gi://Clutter';
import St from 'gi://St';

import * as Main from '../main.js';
import {_} from './testi.js';

// #1D1D1B al 78% sulla scrivania arancione, poi il bianco caldo pieno.
const VELO = [73, 45, 29];
const CHIARO = [239, 234, 220];
const COLONNE = 10, RIGHE = 4;
// Quanto scende il campo di ricerca nella griglia.
const CERCA_GIU = 43;

// Chiamata da appDisplay.js: nome della cartella in alto a sinistra (42:1832).
export function vestiCartella(dialogo) {
    const {_entryBox: testa, _folderNameLabel: nome, _entry: campo} = dialogo;
    // Sugli schermi bassi sale quanto basta per non finire sotto il dock.
    const {height} = Main.layoutManager.primaryMonitor;
    const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
    dialogo._viewBox.style = `margin-bottom: ${Math.max(0, 2 * (431 - height / scala / 2))}px;`;
    testa.get_first_child().hide();
    nome.get_parent().x_align = Clutter.ActorAlign.FILL;
    nome.x_align = Clutter.ActorAlign.START;
    campo.clutter_text.x_align = Clutter.ActorAlign.START;
}

export function sistemaAttivita() {
    const controlli = Main.overview._overview.controls;
    const {_stateAdjustment: stato, _appDisplay: app, _searchEntry: cerca,
        _searchController: ricerca, _workspacesDisplay: spazi,
        _thumbnailsBox: miniature} = controlli;
    const velo = Main.layoutManager.overviewGroup;

    // Alte 68, subito sotto la ricerca.
    miniature._maxThumbnailScale = 90 / 1048;
    // Le aree di lavoro si vedono sempre, anche con una sola in uso.
    miniature._updateShouldShow = () => {};
    miniature._shouldShow = true;
    miniature.notify('should-show');
    cerca.hint_text = _('Scrivi per cercare…');

    // Pagina attuale: quadrato rosso inclinato; le altre vuote.
    const pagine = app._pageIndicators;
    pagine._updateIndicator = (segno, pagina) => {
        const attuale = Math.round(pagine._currentPosition) === pagina;
        if (attuale)
            segno.add_style_class_name('frentani-attuale');
        else
            segno.remove_style_class_name('frentani-attuale');
        segno.child.rotation_angle_z = attuale ? 6 : 0;
    };

    const griglia = app._grid.layout_manager;
    // 10×4 su ogni schermo: con righe o colonne libere GNOME ne sceglie meno.
    griglia._fixedCols = COLONNE;
    griglia._fixedRows = RIGHE;
    const adatta = griglia.adaptToSize.bind(griglia);
    griglia.adaptToSize = (larga, alta) => {
        const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        // Celle da 144 con 13 px fra una e l'altra: sotto, si passa a quelle da 94.
        const fitta = alta / scala < RIGHE * 144 + (RIGHE - 1) * 13 ||
            larga / scala < COLONNE * 144 + (COLONNE - 1) * 13;
        griglia.fixed_icon_size = fitta ? 55 : 89;
        if (fitta)
            velo.add_style_class_name('frentani-fitta');
        else
            velo.remove_style_class_name('frentani-fitta');
        adatta(larga, alta);
    };

    // La griglia va dalla ricerca al dock: lo spazio delle aree di lavoro, che
    // qui non si vedono, non resta vuoto.
    const disposizione = controlli.layout_manager;
    const riquadro = disposizione._getAppDisplayBoxForState.bind(disposizione);
    disposizione._getAppDisplayBoxForState = (vista, box, altaCerca, altoDash, aree, spazio) => {
        const app_ = riquadro(vista, box, altaCerca, altoDash, aree, spazio);
        if (vista === 2) {
            const fondo = app_.y2;
            app_.set_origin(app_.x1, app_.y1 - aree.get_height() - spazio + CERCA_GIU);
            app_.set_size(app_.get_width(), fondo - app_.y1);
        }
        return app_;
    };

    const tutte = new St.Button({
        name: 'frentani-tutte', style_class: 'frentani-tutte', label: _('Tutte le app'),
        can_focus: true, visible: false});
    tutte.connect('clicked', () => {
        Main.overview.dash.showAppsButton.checked = true;
    });
    velo.add_child(tutte);

    const aggiorna = () => {
        // La ricerca ha lo stesso fondo chiaro della griglia (42:1885).
        const quanto = ricerca.searchActive ? 1 : Math.min(Math.max(stato.value - 1, 0), 1);
        const colore = VELO.map((c, i) => Math.round(c + (CHIARO[i] - c) * quanto));
        velo.style = `background-color: rgb(${colore.join(',')});`;

        const chiara = quanto > 0.5;
        for (const [attore, classe] of [[velo, 'frentani-griglia'], [cerca, 'frentani-cerca-grande']]) {
            if (chiara)
                attore.add_style_class_name(classe);
            else
                attore.remove_style_class_name(classe);
        }
        if (!ricerca.searchActive) {
            spazi.opacity = Math.round(255 * (1 - quanto));
            miniature.opacity = spazi.opacity;
        }
        cerca.translation_y = 24 + (CERCA_GIU - 24) * quanto;

        const {primaryMonitor} = Main.layoutManager;
        tutte.set_position(primaryMonitor.x + Math.round(primaryMonitor.width / 2) - 70,
            primaryMonitor.y + primaryMonitor.height - 190);
        tutte.visible = Main.overview.visible && stato.value > 0.99 && stato.value < 1.01 &&
            !ricerca.searchActive;
        velo.set_child_above_sibling(tutte, null);
    };
    stato.connect('notify::value', aggiorna);
    ricerca.connect('notify::search-active', aggiorna);
    Main.overview.connect('shown', aggiorna);
    Main.overview.connect('hidden', aggiorna);
}
