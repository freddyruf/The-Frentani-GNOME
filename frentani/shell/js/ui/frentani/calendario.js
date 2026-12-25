// Le tre schede sotto il calendario (53:16824): eventi, orologi mondiali, meteo.
// I dati sono quelli della Shell: fonte degli eventi, elenco di Orologi, cliente del meteo.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';

import {ora} from './messaggi.js';
import {SchedaMeteo} from './meteo.js';
import {datiEvento, datiFonte, differenzaOre, orarioEvento, titoloGiorno} from './notifiche-logica.js';
import {pulsante, testo} from './pezzi.js';
import {q, qi} from './scala.js';
import {_, formato} from './testi.js';

const CENTRO = Clutter.ActorAlign.CENTER;
const VERTICALE = Clutter.Orientation.VERTICAL;
const COLORE = '#9db7c9';
const DATI = 'org.gnome.evolution.dataserver';

const chiudi = () => {
    Main.overview.hide();
    Main.panel.closeCalendar();
};

// Riga larga con la freccia: "Aggiungi orologi mondiali…" e simili.
export function rigaInvito(nome, azione) {
    const dentro = new St.BoxLayout({x_expand: true});
    const scritta = testo('frentani-invito-testo', nome);
    scritta.x_expand = true;
    scritta.y_align = CENTRO;
    dentro.add_child(scritta);
    dentro.add_child(new St.Icon({icon_name: 'go-next-symbolic', icon_size: qi(13), y_align: CENTRO}));
    const tasto = new St.Button({
        style_class: 'frentani-invito', child: dentro, can_focus: true, x_expand: true, accessible_name: nome});
    tasto.connect('clicked', azione);
    return tasto;
}

const chiama = (nome, posto, interfaccia, metodo, argomenti = null) => new Promise((bene, male) =>
    Gio.DBus.session.call(nome, posto, interfaccia, metodo, argomenti, null, Gio.DBusCallFlags.NONE, 10000, null,
        (bus, esito) => {
            try {
                bene(bus.call_finish(esito).recursiveUnpack());
            } catch (e) {
                male(e);
            }
        }));

export class Agenda {
    constructor(orologio) {
        this._orologio = orologio;
        this.fonti = new Map();
        const nuova = classe => new St.BoxLayout({style_class: `frentani-scheda-calendario ${classe}`,
            orientation: VERTICALE, x_expand: true});
        this.eventi = nuova('frentani-eventi');
        this.dettaglio = nuova('frentani-dettaglio');
        this.orologi = new St.Bin({x_expand: true});
        this.meteo = new SchedaMeteo(orologio._weatherItem._weatherClient, chiudi);
        const {_eventsItem: eventi, _clocksItem: orologi, _weatherItem: meteo} = orologio;
        const colonna = eventi.get_parent();
        // Quelle di GNOME escono dalla colonna ma restano vive: tengono aggiornati i dati.
        [eventi, orologi, meteo].forEach(a => colonna.remove_child(a));
        [this.eventi, this.dettaglio, this.orologi, this.meteo].forEach(a => colonna.add_child(a));
        this.dettaglio.hide();

        this._giorno = new Date();
        this._soloMese = false;
        const cambiaFonte = orologio._setEventSource;
        orologio._setEventSource = fonte => {
            cambiaFonte.call(orologio, fonte);
            this._ascolta(fonte);
        };
        this._ascolta(orologio._eventSource);
        orologi._settings.connect('changed', () => this._scriviOrologi());
        Shell.AppSystem.get_default().connect('installed-changed', () => this._scriviOrologi());
        orologio._clock.connect('notify::clock', () => orologio.menu.isOpen && this._scriviOrologi());
        this._scriviOrologi();
    }

    _ascolta(fonte) {
        fonte.connect('changed', () => this._scriviEventi());
        fonte.connect('notify::has-calendars', () => {
            this._leggiFonti().catch(logError);
            this._scriviEventi();
        });
        if (fonte.hasCalendars)
            this._leggiFonti().catch(logError);
        this._scriviEventi();
    }

    // Nome e colore di ogni calendario, dal registro di Evolution.
    async _leggiFonti() {
        if (!this._orologio._eventSource.hasCalendars)
            return;
        const [oggetti] = await chiama(`${DATI}.Sources5`, '/org/gnome/evolution/dataserver/SourceManager',
            'org.freedesktop.DBus.ObjectManager', 'GetManagedObjects');
        for (const interfacce of Object.values(oggetti)) {
            const fonte = interfacce[`${DATI}.Source`];
            if (fonte?.UID)
                this.fonti.set(fonte.UID, datiFonte(fonte.Data ?? ''));
        }
        this._scriviEventi();
        this._orologio._calendar._update();
    }

    // Luogo e promemoria: il servizio della Shell non li dà, si chiedono al calendario.
    async dettagli(evento) {
        const [calendario, uid, volta] = evento.id.split('\n');
        const [posto, nome] = await chiama(`${DATI}.Calendar8`, '/org/gnome/evolution/dataserver/CalendarFactory',
            `${DATI}.CalendarFactory`, 'OpenCalendar', new GLib.Variant('(s)', [calendario]));
        await chiama(nome, posto, `${DATI}.Calendar`, 'Open');
        const [ical] = await chiama(nome, posto, `${DATI}.Calendar`, 'GetObject',
            new GLib.Variant('(ss)', [uid, volta ?? '']));
        return datiEvento(ical);
    }

    fonteDi(evento) {
        return this.fonti.get(evento.id.split('\n')[0]) ?? {nome: null, colore: null};
    }

    colore(giorno) {
        const [primo] = this._delGiorno(giorno);
        return primo ? this.fonteDi(primo).colore ?? COLORE : null;
    }

    _delGiorno(giorno) {
        const [a, m, g] = [giorno.getFullYear(), giorno.getMonth(), giorno.getDate()];
        return this._orologio._eventSource.getEvents(new Date(a, m, g), new Date(a, m, g + 1));
    }

    mostra(giorno, soloMese = false) {
        this._giorno = giorno;
        this._soloMese = soloMese;
        this.torna(false);
        this._scriviEventi();
    }

    _scriviEventi() {
        this.eventi.destroy_all_children();
        const giorno = this._giorno, adesso = new Date();
        if (!this._orologio._eventSource.hasCalendars) {
            this.eventi.add_style_class_name('frentani-solo-invito');
            this.eventi.add_child(rigaInvito(_('Collega un calendario'), () => {
                chiudi();
                Shell.AppSystem.get_default().lookup_app('gnome-online-accounts-panel.desktop')?.activate();
            }));
            return;
        }
        this.eventi.remove_style_class_name('frentani-solo-invito');
        const titolo = this._soloMese
            ? GLib.DateTime.new_local(giorno.getFullYear(), giorno.getMonth() + 1, 1, 0, 0, 0).format('%B %Y').toUpperCase()
            : titoloGiorno(giorno, adesso);
        this.eventi.add_child(testo('frentani-scheda-titolo', titolo));
        const eventi = this._soloMese ? [] : this._delGiorno(giorno);
        if (!eventi.length) {
            this.eventi.add_child(testo('frentani-eventi-nessuno',
                this._soloMese ? _('Seleziona un giorno per vedere gli eventi') : _('Nessun evento')));
            return;
        }
        const inizio = new Date(giorno.getFullYear(), giorno.getMonth(), giorno.getDate());
        const fine = new Date(giorno.getFullYear(), giorno.getMonth(), giorno.getDate() + 1);
        const elenco = new St.BoxLayout({orientation: VERTICALE, style_class: 'frentani-eventi-elenco', x_expand: true});
        for (const evento of eventi) {
            const orario = orarioEvento(evento, inizio, fine, ora);
            const nome = evento.summary || _('Senza titolo');
            const riga = new St.BoxLayout({x_expand: true, style_class: 'frentani-evento-dentro'});
            riga.add_child(new St.Widget({width: q(4), height: q(26), y_align: CENTRO,
                style: `background-color: ${this.fonteDi(evento).colore ?? COLORE}; border-radius: 1px;`}));
            const scritta = testo('frentani-evento-nome', nome);
            scritta.x_expand = true;
            const quando = testo('frentani-evento-ora', orario);
            [scritta, quando].forEach(a => (a.y_align = CENTRO));
            riga.add_child(scritta);
            riga.add_child(quando);
            const tasto = new St.Button({style_class: 'frentani-evento', child: riga, can_focus: true,
                x_expand: true, accessible_name: `${nome}, ${orario}`});
            tasto.connect('clicked', () => this._apri(evento, nome, orario));
            tasto.connect('key-focus-in', () => {
                const barra = scorri.vadjustment;
                barra.value = Math.clamp(barra.value, tasto.y + tasto.height - barra.page_size, tasto.y);
            });
            elenco.add_child(tasto);
        }
        // Più di due: l'elenco scorre e la scheda resta alta uguale.
        const scorri = new St.ScrollView({child: elenco, hscrollbar_policy: St.PolicyType.NEVER,
            overlay_scrollbars: true, x_expand: true,
            style_class: eventi.length > 2 ? 'frentani-eventi-scorre' : '', height: Math.min(eventi.length, 2) * q(42) - q(4)});
        this.eventi.add_child(scorri);
    }

    _apri(evento, nome, orario) {
        const casa = this.dettaglio;
        casa.destroy_all_children();
        const titolo = testo('frentani-dettaglio-titolo', nome);
        titolo.clutter_text.line_wrap = true;
        casa.add_child(titolo);
        const giorno = GLib.DateTime.new_from_unix_local(Math.floor(this._giorno.getTime() / 1000)).format('%A %-d %B');
        casa.add_child(testo('frentani-dettaglio-quando', `${giorno} · ${orario}`));
        const dati = new St.BoxLayout({orientation: VERTICALE, style_class: 'frentani-dettaglio-dati'});
        casa.add_child(dati);
        const riga = (chiave, valore) => {
            if (!valore)
                return;
            const scatola = new St.BoxLayout();
            const sinistra = testo('frentani-dettaglio-chiave', chiave);
            sinistra.width = q(110);
            scatola.add_child(sinistra);
            const destra = testo('frentani-evento-nome', valore);
            destra.x_expand = true;
            destra.clutter_text.line_wrap = true;
            scatola.add_child(destra);
            dati.add_child(scatola);
        };
        riga(_('Calendario'), this.fonteDi(evento).nome);
        const attuale = this._aperto = {};
        this.dettagli(evento).then(({luogo, promemoria}) => {
            if (this._aperto !== attuale)
                return;
            riga(_('Luogo'), luogo);
            riga(_('Promemoria'), promemoria);
        }).catch(e => console.debug(`Dettagli dell'evento: ${e.message}`));
        const tasti = new St.BoxLayout({style_class: 'frentani-dettaglio-tasti'});
        const indietro = pulsante('frentani-gruppo-tasto', _('Indietro'), () => this.torna());
        tasti.add_child(indietro);
        const app = this._orologio._eventsItem._calendarApp;
        if (app) {
            tasti.add_child(pulsante('frentani-gruppo-tasto', _('Apri in Calendario'), () => {
                chiudi();
                app.launch([], global.create_app_launch_context(0, -1));
            }));
        }
        casa.add_child(tasti);
        [this.eventi, this.orologi, this.meteo].forEach(a => a.hide());
        casa.show();
        indietro.grab_key_focus();
    }

    torna(fuoco = true) {
        if (!this.dettaglio.visible)
            return;
        this._aperto = null;
        this.dettaglio.hide();
        [this.eventi, this.meteo].forEach(a => a.show());
        this._scriviOrologi();
        if (fuoco)
            this.eventi.navigate_focus(null, St.DirectionType.TAB_FORWARD, false);
    }

    _scriviOrologi() {
        const {_locations: citta, _clocksApp: app} = this._orologio._clocksItem;
        // Senza l'app Orologi non c'è dove scegliere le città.
        this.orologi.visible = !!app && !this.dettaglio.visible;
        this.orologi.child?.destroy();
        const apri = () => {
            chiudi();
            app.activate();
        };
        if (!citta.length) {
            this.orologi.child = rigaInvito(_('Aggiungi orologi mondiali…'), apri);
            this.orologi.child.add_style_class_name('frentani-scheda-calendario');
            return;
        }
        const scheda = new St.BoxLayout({orientation: VERTICALE, x_expand: true, style_class: 'frentani-orologi'});
        scheda.add_child(testo('frentani-scheda-titolo', _('OROLOGI MONDIALI')));
        const locale = GLib.DateTime.new_now_local().get_utc_offset();
        const nomi = [];
        for (let i = 0; i < citta.length; i += 3) {
            const riga = new St.BoxLayout();
            for (const {location} of citta.slice(i, i + 3)) {
                const la = GLib.DateTime.new_now(location.get_timezone());
                const nome = location.get_city_name() || location.get_name();
                const casa = new St.BoxLayout({orientation: VERTICALE, width: q(128)});
                casa.add_child(testo('frentani-evento-nome', nome));
                const sotto = new St.BoxLayout({style_class: 'frentani-orologio-ora'});
                sotto.add_child(testo('frentani-orologio-cifre', ora(la)));
                const scarto = differenzaOre((la.get_utc_offset() - locale) / GLib.TIME_SPAN_MINUTE);
                const differenza = testo('frentani-evento-ora', scarto);
                differenza.y_align = CENTRO;
                sotto.add_child(differenza);
                casa.add_child(sotto);
                riga.add_child(casa);
                nomi.push(`${nome} ${ora(la)}`);
            }
            scheda.add_child(riga);
        }
        const tasto = new St.Button({style_class: 'frentani-scheda-calendario', child: scheda, can_focus: true,
            x_expand: true, accessible_name: formato(_('Orologi mondiali: {}'), nomi.join(', '))});
        tasto.connect('clicked', apri);
        this.orologi.child = tasto;
    }
}
