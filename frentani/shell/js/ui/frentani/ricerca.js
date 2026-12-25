// Ricerca (42:1885): un solo riquadro, gruppi con intestazione, Tab da un gruppo all'altro.
// I risultati arrivano dai fornitori standard, come in GNOME.
import Clutter from 'gi://Clutter';
import St from 'gi://St';

import * as Main from '../main.js';
import {_, formato} from './testi.js';

const GRUPPI = [
    [null, _('Applicazioni')],
    ['org.gnome.Nautilus.desktop', _('File')],
    ['org.gnome.Calculator.desktop', _('Calcolatrice')],
    ['org.gnome.Settings.desktop', _('Impostazioni')],
];
const posto = fornitore => {
    const i = GRUPPI.findIndex(([id]) => id === (fornitore.appInfo?.get_id() ?? null));
    return i < 0 ? GRUPPI.length : i;
};

function vestiGruppo(fornitore) {
    const {display: gruppo} = fornitore;
    if (gruppo._frentani)
        return;
    gruppo._frentani = true;
    const nome = GRUPPI[posto(fornitore)]?.[1] ?? fornitore.appInfo.get_name();
    const riga = new St.BoxLayout({style_class: 'frentani-ricerca-testa', x_expand: true});
    riga.add_child(new St.Label({text: nome.toUpperCase(), x_expand: true, y_align: Clutter.ActorAlign.CENTER}));
    gruppo.insert_child_at_index(riga, 0);
    if (!gruppo.providerInfo)
        return;
    // Il nome dell'app sta nell'intestazione: a destra solo gli altri risultati.
    gruppo.providerInfo.hide();
    const altri = new St.Button({style_class: 'frentani-ricerca-altri', can_focus: true, visible: false});
    altri.connect('clicked', () => gruppo.providerInfo.emit('clicked', Clutter.BUTTON_PRIMARY));
    altri.connect('key-focus-in', () => gruppo._keyFocusIn(altri));
    riga.add_child(altri);
    gruppo._setMoreCount = quanti => {
        altri.label = quanti === 1 ? _('Un altro ›') : formato(_('Altri {} ›'), quanti);
        altri.visible = quanti > 0;
    };
}

export function sistemaRicerca() {
    const {_searchController: controllo} = Main.overview._overview.controls;
    const vista = controllo._searchResults;

    const riordina = () => {
        vista._providers.forEach(vestiGruppo);
        // L'ordine tra gli altri fornitori resta quello scelto nelle Impostazioni.
        vista._providers.sort((a, b) => posto(a) - posto(b));
        vista._providers.forEach((f, i) => vista._content.set_child_at_index(f.display, i));
    };
    const registra = vista._registerProvider;
    vista._registerProvider = function (fornitore) {
        registra.call(this, fornitore);
        riordina();
    };
    riordina();

    vista._scrollView.set({x_expand: false, x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.START});
    vista._scrollView.name = 'frentani-ricerca';
    vista._scrollView.style_class = 'frentani-ricerca';

    const progresso = vista._updateSearchProgress;
    vista._updateSearchProgress = function () {
        progresso.call(this);
        if (this._statusContainer.visible) {
            this._statusText.text = this.searchInProgress
                ? _('Ricerca in corso…') : formato(_('Nessun risultato per «{}»'), this._terms.join(' '));
        }
    };

    // Tab passa al primo risultato del gruppo dopo, Maiusc+Tab a quello prima.
    const cambiaGruppo = verso => {
        const primi = vista._providers.filter(f => f.display.visible)
            .map(f => [f.display, f.display.getFirstResult()]).filter(([, primo]) => primo);
        if (!primi.length)
            return;
        const fuoco = global.stage.key_focus;
        const ora = primi.findIndex(([gruppo]) => fuoco && gruppo.contains(fuoco));
        // Dal campo di ricerca è già scelto il primo gruppo.
        const [, scelto] = primi[(Math.max(ora, 0) + verso + primi.length) % primi.length];
        scelto.grab_key_focus();
    };
    const muovi = vista.navigateFocus;
    vista.navigateFocus = function (direzione) {
        if (direzione === St.DirectionType.TAB_FORWARD || direzione === St.DirectionType.TAB_BACKWARD)
            cambiaGruppo(direzione === St.DirectionType.TAB_FORWARD ? 1 : -1);
        else
            muovi.call(this, direzione);
    };
    vista.connect('captured-event', (_attore, evento) => {
        if (evento.type() !== Clutter.EventType.KEY_PRESS)
            return Clutter.EVENT_PROPAGATE;
        const tasto = evento.get_key_symbol();
        if (tasto !== Clutter.KEY_Tab && tasto !== Clutter.KEY_ISO_Left_Tab)
            return Clutter.EVENT_PROPAGATE;
        cambiaGruppo(tasto === Clutter.KEY_Tab ? 1 : -1);
        return Clutter.EVENT_STOP;
    });
}
