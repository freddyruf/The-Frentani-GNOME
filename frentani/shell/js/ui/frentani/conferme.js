// Le conferme di spegnimento, riavvio e uscita (41:1885, 41:1899, 41:1913) restano quelle di
// GNOME: qui cambiano testi, conto alla rovescia al secondo, levetta degli aggiornamenti
// e comportamento quando un'app impedisce la chiusura.
import {EndSessionDialog} from '../endSessionDialog.js';

import {testoConferma} from './controllo-logica.js';
import {Levetta, ruoloInterruttore} from './pezzi.js';
import {_} from './testi.js';

const TITOLI = [_('Uscire?'), _('Spegnere?'), _('Riavviare?'), _('Riavviare?')];
const AZIONI = [_('Esci'), _('Spegni'), _('Riavvia'), _('Riavvia e installa')];
const COMUNQUE = [_('Esci comunque'), _('Spegni comunque'), _('Riavvia comunque'), _('Riavvia comunque')];

// La casella di GNOME diventa la riga con la levetta: lo stato resta il suo.
function vestiCasella(casella) {
    casella.style_class = 'frentani-aggiorna';
    casella._box.hide();
    casella._label.x_expand = true;
    ruoloInterruttore(casella);
    const leva = new Levetta(36, 44);
    casella.child.add_child(leva.actor);
    const aggiorna = () => leva.porta(casella.checked ? 'su' : 'giu');
    casella.connect('notify::checked', aggiorna);
    aggiorna();
}

export function sistemaConferme() {
    const {_sync: sync, _updateButtons: pulsanti} = EndSessionDialog.prototype;

    EndSessionDialog.prototype._updateButtons = function () {
        pulsanti.call(this);
        const [annulla, azione, avvio] = this.dialogLayout.buttonLayout.get_children();
        annulla.label = _('Annulla');
        azione.label = AZIONI[this._type];
        if (avvio)
            avvio.label = _('Opzioni di avvio');
        this._frentaniAzione = azione;
        this.setInitialKeyFocus(azione);
        if (!this._frentaniVestita) {
            this._frentaniVestita = true;
            vestiCasella(this._checkBox);
            this._applicationSection.title = 'APP CHE STANNO ANCORA LAVORANDO';
            this._sessionSection.title = 'ALTRE PERSONE COLLEGATE';
        }
        this._checkBox.setLabel(_('Installa gli aggiornamenti in sospeso'));
        this._batteryWarning.text = _('Collega l’alimentatore prima di installare gli aggiornamenti.');
    };

    EndSessionDialog.prototype._sync = function (...args) {
        sync.apply(this, args);
        const titolo = TITOLI[this._type];
        if (!titolo || !this._frentaniAzione)
            return;
        const contenuto = this._messageDialogContent;
        contenuto.title = titolo;
        // Con la batteria bassa la levetta resta spenta, e si dice perché.
        const scarica = this._checkBox.visible && this._isBatteryLow();
        this._checkBox.reactive = this._checkBox.can_focus = !scarica;
        this._batteryWarning.visible ||= scarica;
        const bloccata = this._applicationSection.list.get_n_children() > 0;
        this._applicationSection.visible = bloccata;
        this._frentaniAzione.label = (bloccata ? COMUNQUE : AZIONI)[this._type];
        if (bloccata) {
            this._stopTimer();
            contenuto.description = _('Salva il lavoro aperto prima di continuare.');
        } else {
            contenuto.description = testoConferma(this._type,
                Math.max(0, Math.ceil(this._secondsLeft || this._totalSecondsToStayOpen)));
        }
    };
}
