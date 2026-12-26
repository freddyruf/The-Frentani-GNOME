// Attività, griglia e ricerca restano quelle di GNOME: qui velo, posizioni e
// il bottone "Tutte le app" di Figma (42:1609 e 42:1636).
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import St from 'gi://St';

import * as Main from '../main.js';
import {alCambio, disegno, q, qi} from './scala.js';
import {_} from './testi.js';

// #1D1D1B al 78% sulla scrivania arancione, poi la parete: bianco caldo, o quella scura col Tema scuro.
const VELO = [73, 45, 29];
const CHIARO = [239, 234, 220];
const SCURO = [42, 40, 36];
const COLONNE = 10, RIGHE = 4;
// Quanto scende il campo di ricerca nella griglia.
const CERCA_GIU = 43;
// Spazio del dock in basso.
const DOCK = 131;

// Chiamata da appDisplay.js: nome della cartella in alto a sinistra (42:1832).
export function vestiCartella(dialogo) {
    const {_entryBox: testa, _folderNameLabel: nome, _entry: campo} = dialogo;
    // 720×600 fra la barra e il dock: sugli schermi bassi sale, e se non basta si accorcia.
    const colloca = () => {
        const {width, height} = Main.layoutManager.primaryMonitor;
        const scala = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const alta = Math.min(q(600), height - q(34) - DOCK * scala);
        dialogo._viewBox.set_size(Math.min(q(720), width - q(26)), alta);
        dialogo._viewBox.style = `margin-bottom: ${Math.max(0, (alta - height) / scala + 2 * DOCK)}px;`;
    };
    colloca();
    dialogo.connect('notify::mapped', () => dialogo.mapped && colloca());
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

    // Pagina attuale: quadrato rosso inclinato (disegnato: ruotare un elemento lascia i bordi a scalini); le altre vuote.
    const pagine = app._pageIndicators;
    pagine._updateIndicator = (segno, pagina) => {
        const attuale = Math.round(pagine._currentPosition) === pagina;
        if (attuale)
            segno.add_style_class_name('frentani-attuale');
        else
            segno.remove_style_class_name('frentani-attuale');
    };

    const griglia = app._grid.layout_manager;
    // 10×4 finché ci stanno: con righe o colonne libere GNOME ne sceglie meno.
    const adatta = griglia.adaptToSize.bind(griglia);
    griglia.adaptToSize = (larga, alta) => {
        // Celle da 144 con 13 px fra una e l'altra: sotto, si passa a quelle da 94,
        // e se nemmeno quelle ci stanno a meno colonne e righe.
        const serve = (quante, cella, fra) => q(quante * cella + (quante - 1) * fra);
        const fitta = alta < serve(RIGHE, 144, 13) || larga < serve(COLONNE, 144, 13);
        const stanno = (quante, spazio, fra) => {
            while (fitta && quante > 1 && serve(quante, 94, fra) > spazio)
                quante--;
            return quante;
        };
        griglia._fixedCols = stanno(COLONNE, larga, 13);
        griglia._fixedRows = stanno(RIGHE, alta, 8);
        griglia.fixed_icon_size = qi(fitta ? 55 : 89);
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
            app_.set_origin(app_.x1, app_.y1 - aree.get_height() - spazio + q(CERCA_GIU));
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

    const interfaccia = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
    const aggiorna = () => {
        // La ricerca ha lo stesso fondo della griglia (42:1885).
        const quanto = ricerca.searchActive ? 1 : Math.min(Math.max(stato.value - 1, 0), 1);
        const scuro = interfaccia.get_string('color-scheme') === 'prefer-dark';
        const colore = VELO.map((c, i) => Math.round(c + ((scuro ? SCURO : CHIARO)[i] - c) * quanto));
        velo.style = `background-color: rgb(${colore.join(',')});`;

        const chiara = quanto > 0.5;
        const veste = (attore, classe, si) => si
            ? attore.add_style_class_name(classe) : attore.remove_style_class_name(classe);
        veste(velo, 'frentani-griglia', chiara && !scuro);
        veste(cerca, 'frentani-cerca-grande', chiara);
        veste(velo, 'frentani-scura', scuro);
        veste(cerca, 'frentani-scura', scuro);
        if (!ricerca.searchActive) {
            spazi.opacity = Math.round(255 * (1 - quanto));
            miniature.opacity = spazi.opacity;
        }
        cerca.translation_y = q(24 + (CERCA_GIU - 24) * quanto);

        const {primaryMonitor} = Main.layoutManager;
        cerca.style = chiara ? `width: ${qi(Math.min(1215, disegno(primaryMonitor.width) - 60))}px;` : '';
        tutte.set_position(primaryMonitor.x + Math.round(primaryMonitor.width / 2) - q(70),
            primaryMonitor.y + primaryMonitor.height - 150 - q(40));
        tutte.visible = Main.overview.visible && stato.value > 0.99 && stato.value < 1.01 &&
            !ricerca.searchActive;
        velo.set_child_above_sibling(tutte, null);
    };
    stato.connect('notify::value', aggiorna);
    interfaccia.connect('changed::color-scheme', aggiorna);
    ricerca.connect('notify::search-active', aggiorna);
    Main.overview.connect('shown', aggiorna);
    Main.overview.connect('hidden', aggiorna);
    alCambio(() => {
        // GNOME rifà i conti solo se cambia la pagina.
        griglia._pageWidth = 0;
        griglia.layout_changed();
        aggiorna();
    });
}
