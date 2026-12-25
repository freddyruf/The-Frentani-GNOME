// Avvisi, gruppi e lettori come in Figma (53:16824, 53:24579, 53:25116, 53:58237).
// Gli oggetti sono quelli di GNOME: qui si spostano le parti e si aggiungono i comandi che mancano.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from '../main.js';
// messageTray per primo: i due file di GNOME si importano a vicenda.
import * as MessageTray from '../messageTray.js';
import * as MessageList from '../messageList.js';
import {formatTime} from '../../misc/dateUtils.js';

import {quando} from './notifiche-logica.js';
import {immagine, metti, pulsante, testo} from './pezzi.js';
import {grande, q, qi} from './scala.js';
import {_, formato} from './testi.js';

const CENTRO = Clutter.ActorAlign.CENTER;
// intestazione alta 26 più lo spazio sotto
const DISEGNO = {testa: 34, striscia: 6, rientro: 13};
const SOGLIA = 89;      // trascinato di lato oltre questa misura, l'avviso si elimina

export const ora = momento => formatTime(momento, {timeOnly: true}).trim();

function scriviTempo(etichetta, prima = '') {
    etichetta._updateText = () => {
        if (etichetta.datetime) {
            etichetta.text = prima + quando(new Date(etichetta.datetime.to_unix() * 1000), new Date(), ora);
        }
    };
    etichetta._updateText();
}

function sposta(figlio, padre, indice = -1) {
    figlio.get_parent()?.remove_child(figlio);
    padre.insert_child_at_index(figlio, indice);
}

// Tab passa dentro un attore che prende già il fuoco: St da solo lo salterebbe.
export function giroColTab(attore, elementi) {
    attore.connect('key-press-event', (_a, evento) => {
        const tasto = evento.get_key_symbol();
        if (tasto !== Clutter.KEY_Tab && tasto !== Clutter.KEY_ISO_Left_Tab)
            return Clutter.EVENT_PROPAGATE;
        const giro = elementi().filter(e => e.mapped && e.can_focus && e.reactive);
        const attuale = giro.findLastIndex(e => e.contains(global.stage.get_key_focus()));
        const indietro = tasto === Clutter.KEY_ISO_Left_Tab || evento.has_shift_modifier();
        const nuovo = giro[attuale + (indietro ? -1 : 1)];
        if (attuale < 0 || !nuovo)
            return Clutter.EVENT_PROPAGATE;
        nuovo.grab_key_focus();
        return Clutter.EVENT_STOP;
    });
}

// Risposta in linea (53:25378): il campo prende il posto dei pulsanti.
function apriRisposta(messaggio, {segnaposto, invia}) {
    const vassoio = Main.messageTray;
    const comparsa = vassoio._banner === messaggio;
    const {notification: nota, _buttonBox: tasti} = messaggio;
    const riga = new St.BoxLayout({style_class: 'frentani-risposta', x_expand: true});
    const campo = new St.Entry({
        style_class: 'frentani-risposta-campo', hint_text: segnaposto || _('Scrivi una risposta'),
        accessible_name: _('Risposta'), can_focus: true, x_expand: true,
    });
    const chiudi = () => {
        messaggio.frentaniRisposta = false;
        messaggio._header.expandButton.visible = !comparsa;
    };
    const spedisci = () => {
        const scritto = campo.text.trim();
        if (!scritto)
            return;
        chiudi();
        invia(scritto);
        if (!nota.resident)
            nota.destroy();
        else
            messaggio.setActionArea(tasti);
        vassoio._updateState();
    };
    campo.clutter_text.connect('activate', spedisci);
    riga.connect('key-press-event', (_r, evento) => {
        if (evento.get_key_symbol() !== Clutter.KEY_Escape)
            return Clutter.EVENT_PROPAGATE;
        chiudi();
        messaggio.setActionArea(tasti);
        riga.destroy();
        vassoio._updateState();
        return Clutter.EVENT_STOP;
    });
    riga.add_child(campo);
    riga.add_child(pulsante('notification-button frentani-principale', _('Invia'), spedisci));
    messaggio.frentaniRisposta = true;
    messaggio.setActionArea(riga);
    messaggio.connect('destroy', () => tasti.get_parent() || tasti.destroy());
    messaggio._header.expandButton.hide();
    global.focus_manager.add_group(riga);
    if (comparsa)
        vassoio._ensureBannerFocused();
    campo.grab_key_focus();
}

function vestiTasti(messaggio) {
    const {expandButton: espandi, closeButton: chiudi} = messaggio._header;
    espandi.can_focus = chiudi.can_focus = true;
    chiudi.accessible_name = _('Chiudi');
    const nome = () => (espandi.accessible_name = messaggio.expanded ? _('Riduci') : _('Espandi'));
    messaggio.connect('expanded', nome);
    messaggio.connect('unexpanded', () => (espandi.accessible_name = _('Espandi')));
    nome();
    // Nei limiti di GNOME il testo aperto si ferma a sei righe; qui si legge tutto e la colonna scorre.
    messaggio._bodyBin.layout_manager.expandLines = 200;
}

const comandiDi = messaggio => [messaggio, messaggio._header.expandButton, messaggio._header.closeButton,
    ...messaggio._actionBin.child?.get_children() ?? []];

// Avviso nel centro: titolo, ora e tasti sulla prima riga, testo sotto.
function vestiAvviso(messaggio) {
    const {_header: testa, titleLabel: titolo} = messaggio;
    const riga = testa.timeLabel.get_parent();
    testa.get_first_child().hide();
    riga.get_first_child().hide();
    sposta(titolo, riga, 0);
    titolo.x_expand = true;
    titolo.y_align = CENTRO;
    testa.timeLabel.x_expand = false;
    testa.timeLabel.y_align = CENTRO;
    scriviTempo(testa.timeLabel);
    vestiTasti(messaggio);

    const trascina = new Clutter.PanGesture({pan_axis: Clutter.PanAxis.X});
    trascina.connect('pan-update', () => {
        messaggio.translation_x = trascina.get_accumulated_delta().get_x();
        messaggio.opacity = 255 - Math.min(155, Math.abs(messaggio.translation_x));
    });
    const lascia = elimina => {
        if (elimina && Math.abs(messaggio.translation_x) > SOGLIA)
            messaggio.close();
        else
            messaggio.ease({translation_x: 0, opacity: 255, duration: 120});
    };
    trascina.connect('end', () => lascia(true));
    trascina.connect('cancel', () => lascia(false));
    messaggio.add_action(trascina);
}

// Avviso a comparsa (53:58237): icona grande, "Origine · adesso", tasti sempre in vista.
function vestiComparsa(messaggio) {
    const {_header: testa, titleLabel: titolo, _bodyBin: corpo, _icon: figura, notification: nota} = messaggio;
    const scatola = messaggio.child;
    const contenuto = corpo.get_parent();
    testa.get_first_child().hide();
    const riga = testa.timeLabel.get_parent();
    riga.y_align = Clutter.ActorAlign.START;
    testa.timeLabel.y_align = CENTRO;
    scriviTempo(testa.timeLabel, '· ');

    const icona = new St.Icon({
        style_class: 'frentani-avviso-icona', icon_size: qi(34), y_align: Clutter.ActorAlign.START,
        gicon: nota.gicon ?? nota.source.icon, fallback_icon_name: 'dialog-information-symbolic',
    });
    figura.opacity = 0;
    figura.set_size(0, 0);
    const colonna = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, x_expand: true,
        style_class: 'frentani-avviso-testi'});
    sposta(riga, colonna);
    sposta(titolo, colonna);
    sposta(corpo, colonna);
    const alto = new St.BoxLayout({style_class: 'frentani-avviso-alto', x_expand: true});
    alto.add_child(icona);
    alto.add_child(colonna);
    testa.closeButton.y_align = Clutter.ActorAlign.START;
    sposta(testa.closeButton, alto);
    scatola.insert_child_at_index(alto, 0);
    testa.hide();
    contenuto.get_parent().hide();
    vestiTasti(messaggio);
    if (nota.actions.length)
        messaggio.expand(false);
}

// Il gruppo chiuso mostra l'avviso più recente e fino a due strisce; aperto, tutti.
const DisposizioneGruppo = GObject.registerClass({
    Properties: {
        'expansion': GObject.ParamSpec.double('expansion', null, null, GObject.ParamFlags.READWRITE, 0, 1, 0),
    },
}, class DisposizioneGruppo extends Clutter.LayoutManager {
    constructor(cover, testa) {
        super();
        this._cover = cover;
        this._testa = testa;
        this._expansion = 0;
    }

    get expansion() {
        return this._expansion;
    }

    set expansion(v) {
        this._expansion = v;
        this.notify('expansion');
        this.layout_changed();
    }

    _avvisi(gruppo) {
        return gruppo.get_children().filter(a => a !== this._cover && a !== this._testa);
    }

    // Posizioni degli avvisi: [y, altezza, rientro], più il fondo del gruppo.
    _misure(gruppo, larghezza) {
        const [TESTA, STRISCIA, RIENTRO] = [q(DISEGNO.testa), q(DISEGNO.striscia), q(DISEGNO.rientro)];
        const altezze = this._avvisi(gruppo).map(a => a.get_preferred_height(larghezza)[1]);
        const e = this._expansion;
        let [aperto, chiuso] = [TESTA, TESTA];
        const posti = altezze.map((alta, i) => {
            const livello = Math.min(i, 2);
            const sotto = TESTA + (altezze[0] ?? 0) + livello * STRISCIA;
            const posto = [(sotto - alta) * (1 - e) + aperto * e, alta, livello * RIENTRO * (1 - e)];
            if (i === 0)
                posto[0] = TESTA;
            aperto += alta;
            chiuso = sotto;
            return posto;
        });
        const spazio = q(altezze.length > 1 ? 11 : 5);
        return {posti, fondo: chiuso * (1 - e) + aperto * e + spazio};
    }

    getExpandedHeight(gruppo, larghezza) {
        const alta = this._avvisi(gruppo)
            .reduce((somma, a) => somma + a.get_preferred_height(larghezza)[1], q(DISEGNO.testa));
        return [alta, alta];
    }

    vfunc_get_preferred_width(gruppo, altezza) {
        return this._avvisi(gruppo).reduce(([min, nat], a) => {
            const [m, n] = a.get_preferred_width(altezza);
            return [Math.max(min, m), Math.max(nat, n)];
        }, [0, 0]);
    }

    vfunc_get_preferred_height(gruppo, larghezza) {
        const {fondo} = this._misure(gruppo, larghezza);
        return [fondo, fondo];
    }

    vfunc_allocate(gruppo, spazio) {
        const larghezza = spazio.x2 - spazio.x1;
        const colloca = (attore, x, y, larga, alta) => attore.allocate(new Clutter.ActorBox({
            x1: spazio.x1 + x, y1: spazio.y1 + y, x2: spazio.x1 + x + larga, y2: spazio.y1 + y + alta}));
        const testa = q(DISEGNO.testa);
        colloca(this._testa, 0, 0, larghezza, q(26));
        if (this._cover.visible)
            colloca(this._cover, 0, testa, larghezza, spazio.y2 - spazio.y1 - testa);
        const {posti} = this._misure(gruppo, larghezza);
        this._avvisi(gruppo).forEach((avviso, i) => {
            const [y, alta, rientro] = posti[i];
            colloca(avviso, rientro, y, larghezza - 2 * rientro, alta);
        });
    }
});

function vestiGruppo(gruppo, vista) {
    const {source: sorgente, _headerBox: testa, _cover: cover} = gruppo;
    gruppo.layout_manager = new DisposizioneGruppo(cover, testa);
    testa.get_children().forEach(a => a.hide());
    testa.add_style_class_name('frentani-gruppo-testa');
    // GNOME nasconde l'intestazione del gruppo chiuso: in Figma resta.
    testa.hide = () => {};
    testa.show();
    const icona = new St.Icon({icon_size: qi(21), y_align: CENTRO, fallback_icon_name: 'application-x-executable-symbolic'});
    sorgente.bind_property('icon', icona, 'gicon', GObject.BindingFlags.SYNC_CREATE);
    const nome = testo('message-group-title');
    nome.x_expand = true;
    nome.y_align = CENTRO;
    sorgente.bind_property_full('title', nome, 'text', GObject.BindingFlags.SYNC_CREATE,
        (_l, valore) => [true, valore || _('App sconosciuta')], null);
    const tutte = pulsante('frentani-gruppo-tasto', '', () =>
        (gruppo._expanded ? gruppo.collapse() : gruppo.expand()).catch(logError));
    const chiudi = pulsante('frentani-gruppo-tasto frentani-gruppo-chiudi', '', () => gruppo.close(),
        {icon_name: 'window-close-symbolic'});
    gruppo.canClose = () => sorgente.notifications.some(n => !n.resident);
    [icona, nome, tutte, chiudi].forEach(a => testa.add_child(a));

    const aggiorna = () => {
        const quanti = sorgente.count;
        tutte.visible = quanti > 1;
        tutte.label = tutte.accessible_name = gruppo._expanded ? _('Comprimi') : formato(_('Mostra tutte ({})'), quanti);
        chiudi.accessible_name = formato(_('Chiudi {}'), nome.text);
        vista.notify('can-clear');
    };
    sorgente.connectObject('notify::count', aggiorna, 'notify::title', aggiorna, gruppo);
    gruppo.connect('notify::expanded', aggiorna);
    aggiorna();
    giroColTab(gruppo, () => [
        ...gruppo.get_children().slice(0, gruppo._expanded ? undefined : 1)
            .filter(a => a !== cover && a !== testa).flatMap(a => comandiDi(a.child)),
        tutte, chiudi]);
}

const minuti = micro => {
    const secondi = Math.max(0, Math.floor(micro / 1e6));
    const ore = Math.floor(secondi / 3600);
    const due = n => String(n).padStart(2, '0');
    return ore ? `${ore}:${due(Math.floor(secondi / 60) % 60)}:${due(secondi % 60)}`
        : `${Math.floor(secondi / 60)}:${due(secondi % 60)}`;
};

// La carta del lettore: copertina, tre comandi, barra indicativa e tempi.
function vestiLettore(messaggio) {
    const {_player: lettore, _header: testa, titleLabel: titolo, _bodyBin: corpo, _icon: copertina} = messaggio;
    const carta = grande(new St.Widget(), 448, 144);
    const origine = testo('frentani-lettore-app');
    lettore.source.bind_property('title', origine, 'text', GObject.BindingFlags.SYNC_CREATE);
    const vecchia = messaggio.child;
    [copertina, titolo, corpo, messaggio._mediaControls].forEach(a => a.get_parent().remove_child(a));
    messaggio.set_child(carta);
    [testa, messaggio._actionBin].forEach(a => sposta(a, carta));
    vecchia.destroy();
    testa.hide();
    copertina.y_expand = false;
    metti(carta, copertina, 13, 13, 89, 89);
    copertina.icon_size = qi(89);
    metti(carta, origine, 115, 13, 320, 16);
    metti(carta, titolo, 115, 31, 320, 20);
    metti(carta, corpo, 115, 54, 320, 18);
    const comandi = metti(carta, messaggio._mediaControls, 115, 77, 144, 34);
    comandi.style_class = 'frentani-lettore-comandi';
    const [prima, pausa, dopo] = [messaggio._prevButton, messaggio._playPauseButton, messaggio._nextButton];
    pausa.add_style_class_name('frentani-lettore-pausa');
    [prima, pausa, dopo].forEach(a => (a.can_focus = true));
    prima.accessible_name = _('Precedente');
    dopo.accessible_name = _('Successivo');
    const barra = metti(carta, new St.Widget({style_class: 'frentani-lettore-barra'}), 13, 120, 422, 3);
    const passata = metti(barra, new St.Widget({style_class: 'frentani-lettore-passata'}), 0, 0, 0, 3);
    const [trascorso, durata] = [testo('frentani-lettore-tempo'), testo('frentani-lettore-tempo')];
    metti(carta, trascorso, 13, 125, 200, 16);
    metti(carta, durata, 235, 125, 200, 16);
    durata.style = 'text-align: right;';

    let orologio = 0, chiesta = false;
    const mostra = posizione => {
        const lunga = Number(lettore._playerProxy?.Metadata?.['mpris:length']?.deepUnpack() ?? 0);
        // Diretta, o lettore che non dice la durata: niente barra.
        barra.visible = trascorso.visible = durata.visible = lunga > 0 && posizione !== null;
        if (!barra.visible)
            return;
        grande(passata, Math.round(422 * Math.min(1, posizione / lunga)), 3);
        trascorso.text = minuti(posizione);
        durata.text = minuti(lunga);
    };
    const leggi = () => {
        if (chiesta || !lettore._busName)
            return;
        chiesta = true;
        Gio.DBus.session.call(lettore._busName, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'Get',
            new GLib.Variant('(ss)', ['org.mpris.MediaPlayer2.Player', 'Position']), null,
            Gio.DBusCallFlags.NO_AUTO_START, 1000, null, (bus, esito) => {
                chiesta = false;
                let posizione = null;
                try {
                    [posizione] = bus.call_finish(esito).recursiveUnpack();
                } catch {
                    // Il lettore non risponde: resta senza barra.
                }
                if (carta.get_stage())
                    mostra(Number.isFinite(posizione) ? posizione : null);
            });
    };
    const ferma = () => {
        if (orologio)
            GLib.source_remove(orologio);
        orologio = 0;
    };
    // Si chiede la posizione solo con il centro aperto e la musica che suona.
    const segui = () => {
        const suona = lettore.status === 'Playing';
        pausa.accessible_name = suona ? _('Pausa') : _('Riproduci');
        if (!lettore.trackCoverUrl)
            messaggio.icon = new Gio.FileIcon({file: immagine('app/musica.svg')});
        ferma();
        if (!carta.mapped)
            return;
        leggi();
        if (suona) {
            orologio = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
                leggi();
                return GLib.SOURCE_CONTINUE;
            });
        }
    };
    mostra(null);
    carta.connect('notify::mapped', segui);
    carta.connect('destroy', ferma);
    lettore.connectObject('changed', segui, messaggio);
    segui();
    giroColTab(messaggio, () => [messaggio, prima, pausa, dopo]);
}

export function sistemaMessaggi(vista) {
    const {NotificationMessage: Avviso, NotificationMessageGroup: Gruppo, Message: Base} = MessageList;

    // I pulsanti degli avvisi: da tastiera, con un nome, e "Rispondi" che apre il campo.
    const aggiungiTasto = Avviso.prototype._addAction;
    Avviso.prototype._addAction = function (azione) {
        aggiungiTasto.call(this, azione);
        const tasto = this._actions.get(azione);
        if (!tasto)
            return;
        this._buttonBox.layout_manager.homogeneous = true;
        tasto.can_focus = true;
        tasto.accessible_name = azione.label;
        tasto.connect('clicked', () => azione.frentaniRisposta && apriRisposta(this, azione.frentaniRisposta));
    };

    // Un Espandi invisibile non deve ricevere clic né fuoco.
    const aggiornaEspandi = Base.prototype._updateExpandButton;
    Base.prototype._updateExpandButton = function () {
        aggiornaEspandi.call(this);
        const {expandButton: tasto} = this._header;
        tasto.reactive = tasto.can_focus = tasto.opacity > 0;
    };

    // In un gruppo chiuso l'avviso in vista si comporta come gli altri: clic, Espandi e Chiudi sono suoi.
    const aggiungi = Gruppo.prototype._addNotification;
    Gruppo.prototype._addNotification = function (nota) {
        aggiungi.call(this, nota);
        const messaggio = this._notificationToMessage.get(nota);
        messaggio.disconnectObject(this);
        messaggio.connectObject('key-focus-in', this._onKeyFocusIn.bind(this), this);
        vestiAvviso(messaggio);
    };

    const metteIn = vista._addMessageAtIndex;
    vista._addMessageAtIndex = function (messaggio, indice) {
        if (messaggio instanceof Gruppo)
            vestiGruppo(messaggio, vista);
        else if (messaggio instanceof MessageList.MediaMessage)
            vestiLettore(messaggio);
        metteIn.call(this, messaggio, indice);
    };

    // Aprire un gruppo non blocca il resto della colonna: niente velo né scorrimento a parte.
    vista._setExpandedGroup = async gruppo => {
        if (gruppo) {
            await gruppo.expand();
            return;
        }
        for (const g of vista._notificationSourceToGroup.values()) {
            if (g._expanded && g._notificationToMessage.size <= 1)
                await g.collapse();
        }
    };

    // "Cancella tutto" lascia gli avvisi che l'app dichiara permanenti.
    vista.clear = () => Main.messageTray.getSources().flatMap(s => [...s.notifications])
        .filter(n => !n.resident).forEach(n => n.destroy(MessageTray.NotificationDestroyedReason.DISMISSED));

    const vassoio = Main.messageTray;
    const mostra = vassoio._showNotification;
    vassoio._showNotification = function () {
        mostra.call(this);
        vestiComparsa(this._banner);
    };
    // Mentre si scrive una risposta l'avviso a comparsa non se ne va.
    const stato = vassoio._updateState;
    vassoio._updateState = function () {
        if (this._banner?.frentaniRisposta && !this._notificationRemoved)
            return;
        const cera = this._notification;
        stato.call(this);
        // Con le animazioni spente l'avviso sparisce qui dentro e GNOME lascia in coda il prossimo.
        if (cera && !this._notification && !this._updatingState)
            stato.call(this);
    };
}

// Con il centro aperto i tempi vanno avanti da soli.
export function aggiornaTempi(vista) {
    for (const gruppo of vista._notificationSourceToGroup.values())
        gruppo._notificationToMessage.forEach(m => m._header.timeLabel._updateText());
}
