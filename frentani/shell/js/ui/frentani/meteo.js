// Scheda del meteo (53:16824, 53:28012, 53:28158). GNOME la mostra solo con l'app Meteo:
// qui si usa lo stesso cliente della Shell, con la località scelta nel nostro schema.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import GWeather from 'gi://GWeather';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {ora} from './messaggi.js';
import {descrizioneMeteo, riassunto} from './notifiche-logica.js';
import {immagine, pulsante, testo} from './pezzi.js';
import {q, qi} from './scala.js';
import {_, formato} from './testi.js';

const CENTRO = Clutter.ActorAlign.CENTER;
const VERTICALE = Clutter.Orientation.VERTICAL;
const UN_ORA = 3600;
const LUOGO = 'calendar-weather-location', AUTOMATICO = 'calendar-weather-automatic';

const segno = (nome, lato) => new St.Icon({
    icon_size: qi(lato), gicon: new Gio.FileIcon({file: immagine(`../segni/${nome}.svg`)})});

const gradi = previsione => previsione.get_value_temp(GWeather.TemperatureUnit.DEFAULT)[1];

// Il catalogo può essere solo in inglese: le città italiane con un altro nome si trovano lo stesso.
const IN_INGLESE = {roma: 'rome', milano: 'milan', torino: 'turin', napoli: 'naples', firenze: 'florence',
    venezia: 'venice', genova: 'genoa', padova: 'padua', mantova: 'mantua', siracusa: 'syracuse'};

// Le città del catalogo di libgweather, lette una volta sola: niente richieste in rete.
let catalogo = null;
function cerca(scritto) {
    if (!catalogo) {
        catalogo = [];
        const scendi = (luogo, paese) => {
            const livello = luogo.get_level();
            if (livello === GWeather.LocationLevel.COUNTRY)
                paese = luogo.get_name();
            if (livello === GWeather.LocationLevel.CITY)
                catalogo.push({luogo, paese, nome: luogo.get_name()});
            for (let figlio = luogo.next_child(null); figlio; figlio = luogo.next_child(figlio))
                scendi(figlio, paese);
        };
        scendi(GWeather.Location.get_world(), '');
    }
    const chiave = GLib.str_to_ascii(scritto, null).toLowerCase();
    const inizia = c => {
        const nome = GLib.str_to_ascii(c.nome, null).toLowerCase();
        return nome.startsWith(chiave) || nome === IN_INGLESE[chiave];
    };
    return catalogo.filter(inizia).slice(0, 4);
}

export const SchedaMeteo = GObject.registerClass(
class SchedaMeteo extends St.Bin {
    _init(cliente, chiudi) {
        super._init({x_expand: true});
        this._chiudi = chiudi;
        this._richiesta = 0;
        const schema = Gio.SettingsSchemaSource.get_default().lookup('org.frentani.shell', true);
        this._impostazioni = schema ? new Gio.Settings({settings_schema: schema}) : null;
        this._posizione = new Gio.Settings({schema_id: 'org.gnome.system.location'});
        cliente.connect('changed', () => cliente === this._cliente && this._scrivi());
        this.usa(cliente);
        this._impostazioni?.connect('changed', () => this._applica());
        this._applica();
        // Un'altra richiesta solo a pannello aperto e non prima di un'ora.
        this.connect('notify::mapped', () => {
            if (!this.mapped)
                return;
            const adesso = GLib.get_monotonic_time() / 1e6;
            if (this._cliente.hasLocation && (!this._richiesta || adesso - this._richiesta > UN_ORA)) {
                this._richiesta = adesso;
                this._cliente.update();
            }
        });
    }

    usa(cliente) {
        this._cliente = cliente;
        this._cerca = false;
        this._scrivi();
    }

    // La località scelta passa al cliente della Shell; senza scelta, niente richieste.
    _applica() {
        if (!this._impostazioni)
            return;
        const [scelta] = this._impostazioni.get_value(LUOGO).deepUnpack();
        const luogo = scelta ? GWeather.Location.get_world().deserialize(scelta) : null;
        const daSolo = this._impostazioni.get_boolean(AUTOMATICO) && this._posizione.get_boolean('enabled');
        if (daSolo)
            this._cercaPosizione().catch(e => console.warn(`Posizione per il meteo: ${e.message}`));
        else
            this._cliente._setLocation(luogo);
    }

    async _cercaPosizione() {
        const {default: Geoclue} = await import('gi://Geoclue');
        const servizio = await new Promise((bene, male) => Geoclue.Simple.new('org.gnome.Shell',
            Geoclue.AccuracyLevel.CITY, null, (_o, esito) => {
                try {
                    bene(Geoclue.Simple.new_finish(esito));
                } catch (e) {
                    male(e);
                }
            }));
        const {latitude, longitude} = servizio.location;
        // Al servizio meteo va la città più vicina, non il punto esatto.
        this._cliente._setLocation(GWeather.Location.get_world().find_nearest_city(latitude, longitude));
    }

    _scrivi() {
        if (this._cerca)
            return;
        this.child?.destroy();
        const {info} = this._cliente;
        if (!this._cliente.hasLocation) {
            this.child = this._invito();
            return;
        }
        const scheda = new St.BoxLayout({orientation: VERTICALE, x_expand: true, style_class: 'frentani-meteo'});
        const luogo = info.location?.get_city_name() || info.location?.get_name() || '';
        const titolo = testo('frentani-meteo-titolo', formato(_('METEO · {}'), luogo.toUpperCase()));
        if (info.is_valid()) {
            this.child = this._previsioni(scheda, titolo, luogo, info);
            return;
        }
        scheda.add_child(titolo);
        this.child = scheda;
        if (this._cliente.loading) {
            scheda.add_child(testo('frentani-meteo-grande', _('Cerco le previsioni…')));
            return;
        }
        scheda.add_child(testo('frentani-meteo-grande', _('Meteo non disponibile')));
        const ultimo = this._cliente._lastUpdate;
        scheda.add_child(testo('frentani-meteo-nota', (info.network_error()
            ? _('Connettiti alla rete per aggiornare le previsioni.') : _('Il servizio non ha dato previsioni.')) +
            (ultimo ? formato(_(' Ultimo dato: {}.'), ora(ultimo)) : '')));
        const riprova = pulsante('frentani-meteo-tasto', _('Riprova'), () => this._cliente._loadInfo());
        riprova.x_align = Clutter.ActorAlign.START;
        scheda.add_child(riprova);
    }

    _previsioni(scheda, titolo, luogo, info) {
        const previsioni = info.get_forecast_list().map(p => ({
            istante: p.get_value_update()[1], gradi: gradi(p), icona: p.get_icon_name()}));
        const tempo = riassunto({gradi: gradi(info), icona: info.get_icon_name()}, previsioni, new Date());
        const descrizione = descrizioneMeteo(tempo.segno);
        const alto = new St.BoxLayout();
        const sinistra = new St.BoxLayout({orientation: VERTICALE, x_expand: true});
        sinistra.add_child(titolo);
        const adesso = new St.BoxLayout({style_class: 'frentani-meteo-adesso'});
        const numero = testo('frentani-meteo-gradi', `${tempo.gradi}°`);
        numero.width = q(67);
        adesso.add_child(numero);
        const note = new St.BoxLayout({orientation: VERTICALE, y_align: CENTRO});
        note.add_child(testo('frentani-meteo-descrizione', descrizione));
        note.add_child(testo('frentani-meteo-estremi', formato(_('max {}° · min {}°'), tempo.massima, tempo.minima)));
        adesso.add_child(note);
        sinistra.add_child(adesso);
        alto.add_child(sinistra);
        alto.add_child(segno(tempo.segno, 55));
        scheda.add_child(alto);
        if (tempo.prossime.length) {
            const riga = new St.BoxLayout({style_class: 'frentani-meteo-ore'});
            for (const p of tempo.prossime) {
                const casa = new St.BoxLayout({orientation: VERTICALE, x_expand: true, x_align: CENTRO});
                const parti = [testo('frentani-meteo-ora', ora(new Date(p.istante * 1000))), segno(p.segno, 21),
                    testo('frentani-meteo-ora frentani-meteo-forte', `${p.gradi}°`)];
                parti.forEach(a => {
                    a.x_align = CENTRO;
                    casa.add_child(a);
                });
                riga.add_child(casa);
            }
            scheda.add_child(riga);
        }
        const tasto = new St.Button({style_class: 'frentani-meteo-guscio', child: scheda, can_focus: true, x_expand: true,
            accessible_name: formato(_('Meteo a {}: {}°, {}, massima {}°, minima {}°'), luogo, tempo.gradi, descrizione, tempo.massima, tempo.minima)});
        // Con l'app Meteo si apre quella; senza, da qui si cambia città.
        tasto.connect('clicked', () => {
            const app = Shell.AppSystem.get_default().lookup_app('org.gnome.Weather.desktop');
            if (!app) {
                this._scegli();
                return;
            }
            this._chiudi();
            app.activate();
        });
        return tasto;
    }

    _invito() {
        const dentro = new St.BoxLayout({x_expand: true});
        const nome = _('Seleziona una località meteo…');
        const scritta = testo('frentani-invito-testo', nome);
        scritta.x_expand = true;
        dentro.add_child(scritta);
        dentro.add_child(new St.Icon({icon_name: 'go-next-symbolic', icon_size: qi(13), y_align: CENTRO}));
        const tasto = new St.Button({style_class: 'frentani-invito frentani-scheda-calendario', child: dentro,
            can_focus: true, x_expand: true, accessible_name: nome});
        tasto.connect('clicked', () => this._scegli());
        return tasto;
    }

    // Scelta della città, nella scheda stessa: la chiave resta sul computer.
    _scegli() {
        if (!this._impostazioni)
            return;
        this._cerca = true;
        this.child?.destroy();
        const scheda = new St.BoxLayout({orientation: VERTICALE, x_expand: true,
            style_class: 'frentani-scheda-calendario frentani-meteo-cerca'});
        scheda.add_child(testo('frentani-scheda-titolo', _('LOCALITÀ DEL METEO')));
        const riga = new St.BoxLayout({style_class: 'frentani-dettaglio-tasti'});
        const campo = new St.Entry({style_class: 'frentani-risposta-campo', hint_text: _('Cerca una città'),
            accessible_name: _('Cerca una città'), can_focus: true, x_expand: true});
        const esci = () => {
            this._cerca = false;
            this._scrivi();
            this.child.navigate_focus(null, St.DirectionType.TAB_FORWARD, false);
        };
        riga.add_child(campo);
        riga.add_child(pulsante('frentani-gruppo-tasto frentani-alto', _('Annulla'), esci));
        scheda.add_child(riga);
        const elenco = new St.BoxLayout({orientation: VERTICALE});
        scheda.add_child(elenco);
        const salva = (luogo, automatico) => {
            this._cerca = false;
            this._richiesta = GLib.get_monotonic_time() / 1e6;
            if (luogo)
                this._impostazioni.set_value(LUOGO, new GLib.Variant('av', [luogo.serialize()]));
            this._impostazioni.set_boolean(AUTOMATICO, automatico);
            if (luogo)
                this._cliente._setLocation(luogo);
            this._scrivi();
        };
        const voce = (nome, fai) => {
            const tasto = pulsante('frentani-evento frentani-citta', nome, fai, {x_expand: true});
            tasto.x_align = Clutter.ActorAlign.FILL;
            tasto.child.x_align = Clutter.ActorAlign.START;
            elenco.add_child(tasto);
        };
        let trovate = [];
        const mostra = () => {
            elenco.destroy_all_children();
            const scritto = campo.text.trim();
            trovate = scritto.length < 2 ? [] : cerca(scritto);
            trovate.forEach(c => voce(`${c.nome}, ${c.paese}`, () => salva(c.luogo, false)));
            if (scritto.length >= 2 && !trovate.length)
                elenco.add_child(testo('frentani-eventi-nessuno', _('Nessuna città con questo nome')));
            if (!scritto && this._posizione.get_boolean('enabled'))
                voce(_('Usa la posizione del computer'), () => salva(null, true));
        };
        campo.clutter_text.connect('text-changed', mostra);
        campo.clutter_text.connect('activate', () =>
            // Dopo l'evento: salvare toglie il campo mentre sta ancora rispondendo a Invio.
            trovate.length && GLib.idle_add_once(GLib.PRIORITY_DEFAULT, () => salva(trovate[0].luogo, false)));
        mostra();
        this.child = scheda;
        campo.grab_key_focus();
    }
});
