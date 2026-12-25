// Il centro di controllo di Figma (30:557). Gli interruttori veri restano quelli
// di GNOME: qui si disegnano e si comandano.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import {Slider} from '../slider.js';
import * as SystemActions from '../../misc/systemActions.js';

import {Levetta, fondoMetallo, fondoScheda, immagine, metti,
    ruoloInterruttore, testo} from './pezzi.js';
import {paginaAudio} from './audio.js';
import {luceNotturna} from './controllo-logica.js';
import {paginaMenu, paginaSpegni} from './pagine.js';
import {paginaBluetooth, paginaLuminosita, paginaRete, paginaTastiera, paginaWifi} from './sottomenu.js';
import {_, formato} from './testi.js';

const primo = indicatore => indicatore?.quickSettingsItems[0] ?? null;

// Misure delle impostazioni rapide di Ubuntu: margine, spazio, pastiglia.
const LARGO = 400, MARGINE = 18, SPAZIO = 12, SCHEDA = [176, 48], RIGA = 36;
const RAGGIO = 8;    // uno solo per tutte le schede del pannello

// Le schede fisse, nell'ordine di Ubuntu.
function schedeFisse(qs) {
    return [
        [_('Wi-Fi'), 'network-wireless', qs._network?._wirelessToggle],
        [_('Bluetooth'), 'bluetooth-active', primo(qs._bluetooth)],
        // Come in Ubuntu c'è solo se il computer ha i profili di energia.
        ...primo(qs._powerProfiles)?.visible
            ? [[_('Prestazioni'), 'power-profile-balanced', primo(qs._powerProfiles)]] : [],
        [_('Non disturbare'), 'notifications-disabled', primo(qs._doNotDisturb)],
        [_('Luce notturna'), 'night-light', primo(qs._nightLight)],
        [_('Tema scuro'), 'dark-mode', primo(qs._darkMode)],
        [_('Modalità aereo'), 'airplane-mode', primo(qs._rfkill)],
    ].map(([nome, icona, toggle]) => ({nome, icona: `${icona}-symbolic`, toggle,
        fissa: toggle !== primo(qs._powerProfiles) || !toggle}));
}

// Gli interruttori che GNOME mostra solo quando servono (rotazione, hotspot,
// fotocamera, posizione, estensioni...) diventano schede in più.
function schedeInPiu(qs, originale, fisse) {
    // Cavo, VPN, energia e app in background hanno già il loro posto nel pannello.
    const escluse = new Set([...fisse.map(s => s.toggle), qs._network?._wiredToggle,
        qs._network?._vpnToggle, primo(qs._powerProfiles), primo(qs._backgroundApps)]);
    // Per la fotocamera e lo schermo condiviso GNOME ha solo un segno nella barra.
    const usi = [
        [_('Fotocamera'), 'camera-web-symbolic', qs._camera?._indicator, null],
        [_('Schermo condiviso'), 'screen-shared-symbolic', qs._remoteAccess?._indicator,
            () => qs._remoteAccess._handles?.forEach(h => h.stop())],
    ].filter(([, , segno]) => segno?.visible)
        .map(([nome, icona, segno, ferma]) => ({nome, icona, segno, ferma, fissa: true}));
    return originale._grid.get_children()
        .filter(t => 'checked' in t && 'title' in t && t.visible && !escluse.has(t))
        .map(toggle => ({toggle, fissa: false})).concat(usi);
}

// Un interruttore fisico si può solo segnalare: dal software non si riaccende.
function bloccato(toggle, qs) {
    if (!toggle)
        return false;
    if (toggle === qs._network?._wirelessToggle)
        return toggle._client?.wireless_hardware_enabled === false;
    if (toggle === primo(qs._bluetooth))
        return !!toggle._client._proxy.BluetoothHardwareAirplaneMode;
    return toggle === primo(qs._rfkill) && !!toggle._manager.hwAirplaneMode;
}

function cambia(toggle) {
    // I pulsanti a due stati legati alle impostazioni non reagiscono al segnale.
    if (toggle.toggle_mode)
        toggle.checked = !toggle.checked;
    else
        toggle.emit('clicked', Clutter.BUTTON_PRIMARY);
}

function cerca(radice, filtro) {
    if (filtro(radice))
        return radice;
    for (const figlio of radice.get_children()) {
        const trovato = cerca(figlio, filtro);
        if (trovato)
            return trovato;
    }
    return null;
}

const FRECCE = {
    [Clutter.KEY_Up]: St.DirectionType.UP, [Clutter.KEY_Down]: St.DirectionType.DOWN,
    [Clutter.KEY_Left]: St.DirectionType.LEFT, [Clutter.KEY_Right]: St.DirectionType.RIGHT,
};

export class Controllo {
    constructor(quickSettings, originale) {
        this._qs = quickSettings;
        this._originale = originale;
        this._ciclo = [];
        this._cercatore = null;

        // Il pannello esce in un punto fisso: appoggiato a destra, 13 px dal bordo.
        this._appiglio = new St.Widget({width: 0, height: 0});
        Main.uiGroup.add_child(this._appiglio);
        this.menu = new PopupMenu.PopupMenu(this._appiglio, 1.0, St.Side.TOP);
        this.menu.actor.add_style_class_name('frentani-menu');
        this._radice = new St.Widget({name: 'frentani-radice', reactive: true});
        this.menu.box.add_child(this._radice);
        // Le frecce passano da un comando all'altro; i cursori se le tengono.
        this._radice.connect('key-press-event', (_r, evento) => {
            const direzione = FRECCE[evento.get_key_symbol()];
            return direzione !== undefined &&
                this._radice.navigate_focus(global.stage.get_key_focus(), direzione, false);
        });
        const apri = this.menu.open.bind(this.menu);
        this.menu.open = animazione => {
            const schermo = Main.layoutManager.primaryMonitor;
            this._appiglio.set_position(schermo.x + schermo.width - 13, schermo.y + 45);
            apri(animazione);
        };
        this._chiediIbernazione();
        this.menu.connect('open-state-changed', (_menu, aperto) => {
            if (aperto)
                this._pannello();
            else
                this._svuota();
        });
    }

    // Iberna compare solo se logind dice che si può; "challenge" chiede la password da sé.
    _chiediIbernazione() {
        const chiama = (metodo, argomenti, fatto) => Gio.DBus.system.call('org.freedesktop.login1',
            '/org/freedesktop/login1', 'org.freedesktop.login1.Manager', metodo, argomenti, null,
            Gio.DBusCallFlags.NONE, -1, null, fatto);
        chiama('CanHibernate', null, (bus, esito) => {
            try {
                const [risposta] = bus.call_finish(esito).deepUnpack();
                if (risposta === 'yes' || risposta === 'challenge')
                    this._iberna = () => chiama('Hibernate', new GLib.Variant('(b)', [true]), null);
            } catch (e) {
                console.debug(`Ibernazione: ${e.message}`);
            }
        });
    }

    _svuota(resta = null) {
        if (this._attesa)
            GLib.source_remove(this._attesa);
        this._attesa = 0;
        this._attuale = null;
        for (const [oggetto, id] of this._ciclo) {
            // NM.Device ha un disconnect() suo, che scollega la rete.
            if (oggetto instanceof GObject.Object)
                GObject.Object.prototype.disconnect.call(oggetto, id);
            else
                oggetto.disconnect(id);
        }
        this._ciclo = [];
        if (this._cercatore && this._cercatore !== resta) {
            this._cercatore._stopScanning();
            this._cercatore = null;
        }
        this._radice.destroy_all_children();
    }

    _segui(oggetto, segnale, fai) {
        this._ciclo.push([oggetto, oggetto.connect(segnale, fai)]);
    }

    _pagina(actor, larghezza, altezza) {
        const {height} = Main.layoutManager.primaryMonitor;
        const spazio = Math.floor((height - 58) / St.ThemeContext.get_for_stage(global.stage).scale_factor);
        if (altezza <= spazio) {
            this._radice.set_size(larghezza, altezza);
            this._radice.add_child(actor);
            return;
        }
        // Schermo basso: la pagina scorre.
        const dentro = new St.BoxLayout();
        dentro.add_child(actor);
        this._radice.set_size(larghezza, spazio);
        metti(this._radice, new St.ScrollView({
            child: dentro, hscrollbar_policy: St.PolicyType.NEVER, style_class: 'frentani-scorre',
        }), 0, 0, larghezza, spazio);
    }

    // Una pagina è una funzione che costruisce l'attore dalle azioni: per ridisegnarla
    // la si richiama. `cercatore` è il Wi-Fi di GNOME, che cerca reti finché la pagina è aperta.
    // Il suo menu non va dichiarato aperto: prenderebbe la tastiera al posto del pannello.
    _vai(crea, cercatore = null, prima = null) {
        const seguiti = [];
        const azioni = {
            indietro: () => this._pannello(),
            precedente: () => prima ? this._vai(...prima) : this._pannello(),
            chiudi: () => this.menu.close(),
            impostazioni: desktop => {
                this.menu.close();
                Main.overview.hide();
                Shell.AppSystem.get_default().lookup_app(desktop)?.activate();
            },
            vai: altra => this._vai(altra, null, [crea, cercatore, prima]),
            segui: (oggetto, segnale, fai) => oggetto && seguiti.push([oggetto, oggetto.connect(segnale, fai)]),
            ridisegna: () => {
                // I segnali arrivano a raffica: un ridisegno solo, e dopo che la levetta è passata.
                if (this._attuale !== crea || this._attesa)
                    return;
                this._attesa = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 120, () => {
                    this._attesa = 0;
                    this._vai(crea, cercatore, prima);
                });
            },
        };
        // Prima si costruisce: se fallisce resta il pannello di prima, non un
        // menu vuoto che tiene fermi mouse e tastiera.
        const actor = crea(azioni);
        const rinnova = this._attuale === crea;
        const fuoco = rinnova ? global.stage.get_key_focus()?.chiave : null;
        const altezza = rinnova ? cerca(this._radice, a => a.name === 'frentani-scorri')?.vadjustment.value : 0;
        this._svuota(cercatore);
        this._attuale = crea;
        this._ciclo.push(...seguiti);
        if (cercatore && !this._cercatore)
            cercatore._startScanning();
        this._cercatore = cercatore;
        this._pagina(actor, actor.width, actor.height);
        const scorri = cerca(actor, a => a.name === 'frentani-scorri');
        if (altezza && scorri)
            scorri.vadjustment.value = altezza;
        const ritrovato = fuoco && cerca(actor, a => a.chiave === fuoco && a.can_focus);
        if (ritrovato ?? actor.primo)
            (ritrovato ?? actor.primo).grab_key_focus();
        else
            actor.navigate_focus(null, St.DirectionType.TAB_FORWARD, false);
    }

    // Le pagine disegnate per nome dell'interruttore; per gli altri il menu di GNOME in righe.
    _sottomenu(titolo, toggle) {
        const qs = this._qs;
        const pagine = new Map([
            [qs._network?._wirelessToggle, paginaWifi],
            [primo(qs._bluetooth), paginaBluetooth],
            [primo(qs._backlight), paginaTastiera],
        ]);
        const crea = pagine.get(toggle)?.(toggle, cambia) ?? paginaMenu(titolo, toggle.menu);
        this._vai(crea, toggle === qs._network?._wirelessToggle ? toggle : null);
    }

    // Audio e Rete non sono interruttori di GNOME: `propria` dice come si leggono,
    // come si spengono e quale pannello aprono.
    _schedaAudio() {
        const origine = primo(this._qs._volumeOutput);
        const acceso = () => !!origine?.visible && !origine._stream?.is_muted;
        return this._scheda({nome: _('Audio'), icona: 'audio-volume-high-symbolic', fissa: true, propria: {
            acceso,
            presente: () => !!origine?.visible,
            stato: () => acceso() ? _('Attivo') : _('Disattivo'),
            premi: () => origine.emit('icon-clicked'),    // toglie e rimette il suono
            apri: () => this._vai(azioni => paginaAudio(this._qs, azioni)),
            ascolta: [[origine, 'notify::icon-name'], [origine?.slider, 'notify::value']],
        }});
    }

    _schedaRete() {
        const cavo = this._qs._network?._wiredToggle;
        const presente = () => !!cavo?.visible;
        return this._scheda({nome: _('Rete'), icona: 'network-wired-symbolic', fissa: true, propria: {
            acceso: () => presente() && cavo.checked,
            presente,
            stato: () => cavo.subtitle || (cavo.checked ? _('Attivo') : _('Disattivo')),
            premi: () => cambia(cavo),
            apri: () => this._vai(paginaRete(this._qs._network, cambia)),
            ascolta: ['checked', 'visible', 'subtitle'].map(p => [cavo, `notify::${p}`]),
        }});
    }

    _scheda({nome, icona, toggle, fissa, segno, ferma, propria}) {
        const scheda = new St.Button({
            name: 'frentani-scheda', style_class: 'frentani-scheda', can_focus: true,
        });
        ruoloInterruttore(scheda);
        const dentro = new St.Widget({width: SCHEDA[0], height: SCHEDA[1]});
        scheda.set_child(dentro);
        const acceso = () => propria ? propria.acceso()
            : segno ? segno.visible : !!toggle?.visible && !!toggle.checked;
        const fondo = metti(dentro, fondoScheda(acceso, RAGGIO), 0, 0, ...SCHEDA);

        const simbolo = metti(dentro, new St.Icon({icon_size: 16}), 12, 16, 16, 16);
        const titolo = metti(dentro, testo('frentani-nome'), 34, 7, 108, 17);
        const stato = metti(dentro, testo('frentani-stato-testo'), 34, 27, 108, 15);
        const leva = new Levetta(22, 28);
        const tastoLeva = new St.Button({child: leva.actor, can_focus: false});
        metti(dentro, tastoLeva, 144, 10, 22, 28);

        // Le pagine disegnate (Wi-Fi, Bluetooth, tastiera) si aprono anche da spente o non disponibili.
        const conPagina = () => !!toggle && [this._qs._network?._wirelessToggle,
            primo(this._qs._bluetooth), primo(this._qs._backlight)].includes(toggle);
        const conMenu = () => !!propria || !!toggle?.menu && (toggle.menuEnabled !== false || conPagina());
        // Per lo stile scuro GNOME copre lo schermo con una foto di com'era: la
        // levetta deve arrivare in fondo prima, o si muove sotto la foto.
        let attesa = false;
        // Il Wi-Fi risponde dopo più di un secondo (la radio si accende): intanto la
        // levetta sta al centro e non si ripete la richiesta. 5 s se non risponde.
        let richiesta = 0, era = false;
        const arrivata = () => {
            if (richiesta)
                GLib.source_remove(richiesta);
            richiesta = 0;
        };
        scheda.connect('destroy', arrivata);
        const premi = () => {
            if (propria)
                return propria.premi();
            if (segno) {
                ferma?.();
                return;
            }
            if (toggle === this._qs._network?._wirelessToggle) {
                if (richiesta)
                    return;
                era = toggle.checked;
                richiesta = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 5000, () => {
                    richiesta = 0;
                    aggiorna();
                    return GLib.SOURCE_REMOVE;
                });
                leva.porta('centrale');
                return cambia(toggle);
            }
            if (icona !== 'dark-mode-symbolic')
                return cambia(toggle);
            if (attesa)
                return;
            attesa = true;
            leva.porta(toggle.checked ? 'giu' : 'su');
            // Anche se intanto il pannello si chiude, il tema va cambiato.
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
                attesa = false;
                cambia(toggle);
                return GLib.SOURCE_REMOVE;
            });
        };
        const aggiorna = () => {
            const presente = propria ? propria.presente()
                : segno ? !!ferma : !!toggle?.visible && !bloccato(toggle, this._qs);
            const chiamato = nome ?? toggle.title;
            titolo.text = conMenu() ? `${chiamato}  ›` : chiamato;
            stato.text = propria ? presente ? propria.stato() : _('Non disponibile')
                : segno ? ferma ? _('Tocca per interrompere') : _('In uso')
                : bloccato(toggle, this._qs) ? _('Bloccato dall’interruttore del computer')
                    : !presente ? _('Non disponibile')
                        : this._stato(toggle) || (toggle.checked ? _('Attivo') : _('Disattivo'));
            simbolo.icon_name = fissa ? icona : toggle.icon_name;
            if (!fissa && toggle.gicon)
                simbolo.gicon = toggle.gicon;
            if (richiesta && toggle.checked !== era)
                arrivata();
            if (!richiesta)
                leva.porta(acceso() ? 'su' : 'giu');
            tastoLeva.reactive = presente;
            scheda.reactive = scheda.can_focus = presente || !!propria || conPagina();
            scheda.opacity = presente || segno ? 255 : 128;
            scheda.accessible_name = chiamato;
            scheda.checked = acceso();
            fondo.queue_repaint();
        };
        tastoLeva.connect('clicked', premi);
        scheda.connect('clicked', () => {
            if (propria)
                propria.apri();
            else if (conMenu())
                this._sottomenu(nome ?? toggle.title, toggle);
            else
                premi();
        });
        for (const [oggetto, segnale] of propria?.ascolta ?? []) {
            if (oggetto)
                this._segui(oggetto, segnale, aggiorna);
        }
        if (segno)
            this._segui(segno, 'notify::visible', () => this._pannello());
        if (toggle) {
            for (const proprieta of ['checked', 'visible', 'subtitle', 'title', 'reactive'])
                this._segui(toggle, `notify::${proprieta}`, aggiorna);
        }
        aggiorna();
        return scheda;
    }

    // Testi che GNOME non dà, o dà in un altro modo.
    _stato(toggle) {
        if (toggle === primo(this._qs._bluetooth)) {
            const quanti = [...toggle._client.getDevices()].filter(d => d.connected).length;
            return quanti > 1 ? formato(_('{} dispositivi'), quanti) : toggle.subtitle;
        }
        if (toggle === primo(this._qs._nightLight) && toggle.checked) {
            const c = toggle._settings;
            const adesso = GLib.DateTime.new_now_local();
            return luceNotturna({programmata: true, automatica: c.get_boolean('night-light-schedule-automatic'),
                dalle: c.get_double('night-light-schedule-from'), alle: c.get_double('night-light-schedule-to'),
                ora: adesso.get_hour() + adesso.get_minute() / 60});
        }
        return toggle.subtitle;
    }

    _tondo(nome, icona, fai) {
        const tasto = new St.Button({
            style_class: 'frentani-tondo', can_focus: true, accessible_name: nome,
            child: new St.Icon({icon_name: icona, icon_size: 16})});
        tasto.connect('clicked', fai);
        return tasto;
    }

    // Come in Ubuntu: Schermata e Impostazioni a sinistra, Blocca a destra.
    _sistema(pannello, y) {
        const fuori = fai => () => {
            this.menu.close();
            Main.overview.hide();
            fai();
        };
        metti(pannello, this._tondo(_('Schermata'), 'camera-photo-symbolic', fuori(() => {
            // Al fotogramma dopo il pannello è già sparito, come fa GNOME.
            global.compositor.get_laters().add(Meta.LaterType.BEFORE_REDRAW, () => {
                Main.screenshotUI.open().catch(logError);
                return GLib.SOURCE_REMOVE;
            });
        })), MARGINE, y, RIGA, RIGA);
        metti(pannello, this._tondo(_('Impostazioni'), 'emblem-system-symbolic', fuori(() =>
            Shell.AppSystem.get_default().lookup_app('org.frentani.Impostazioni.desktop')?.activate())),
        MARGINE + RIGA + SPAZIO, y, RIGA, RIGA);
        metti(pannello, this._tondo(_('Blocca'), 'system-lock-screen-symbolic',
            fuori(() => SystemActions.getDefault().activateLockScreen())),
        LARGO - MARGINE - RIGA, y, RIGA, RIGA);
    }

    // Icona, cursore e freccia: il cursore è quello di GNOME visto da qui.
    _cursore(pannello, y, {origine, nome, icona, freccia}) {
        const attivo = !!origine?.visible;
        metti(pannello, icona, MARGINE, y, RIGA, RIGA);
        const cursore = new Slider(origine?.slider.value ?? 0);
        cursore.add_style_class_name('frentani-cursore');
        cursore.accessible_name = nome;
        cursore.reactive = cursore.can_focus = attivo;
        cursore.opacity = attivo ? 255 : 128;
        const largo = LARGO - 2 * MARGINE - RIGA - 4 - (freccia ? RIGA + 4 : 0);
        metti(pannello, cursore, MARGINE + RIGA + 4, y + 1, largo, 34);
        if (freccia)
            metti(pannello, freccia, LARGO - MARGINE - RIGA, y, RIGA, RIGA);
        if (!origine)
            return;
        cursore.connect('notify::value', () => {
            if (Math.abs(origine.slider.value - cursore.value) > 0.001)
                origine.slider.value = cursore.value;
        });
        this._segui(origine.slider, 'notify::value', () => {
            if (Math.abs(origine.slider.value - cursore.value) > 0.001)
                cursore.value = origine.slider.value;
        });
    }

    _luminosita(pannello, y) {
        const origine = primo(this._qs._brightness);
        if (!origine?.visible)
            return y;
        const segno = new St.Bin({child: new St.Icon({icon_name: 'display-brightness-symbolic', icon_size: 16})});
        // Più schermi regolabili: GNOME offre l'elenco.
        let schermi = null;
        if (origine.menuEnabled) {
            schermi = this._tondo(_('Schermi'), 'go-next-symbolic', () => this._vai(paginaLuminosita()));
            schermi.name = 'frentani-schermi';
        }
        this._cursore(pannello, y, {origine, nome: _('Luminosità'), icona: segno, freccia: schermi});
        return y + RIGA + SPAZIO;
    }

    _accensione(pannello, y) {
        const foto = new St.Widget({
            style: `background-image: url("${immagine('accensione.png').get_uri()}");` +
                'background-size: contain;',
        });
        const tasto = new St.Button({
            name: 'frentani-accensione', style_class: 'frentani-accensione',
            child: foto, can_focus: true, accessible_name: _('Spegni'),
        });
        foto.set_size(40, 54);
        metti(pannello, tasto, LARGO - MARGINE - 40, y, 40, 54);
        // La foto si ritrae finché il tasto è premuto.
        tasto.connect('notify::pressed', () => foto.set_size(...tasto.pressed ? [38, 52] : [40, 54]));
        tasto.connect('clicked', () => this._vai(azioni => paginaSpegni(azioni, this._iberna)));
    }

    _pannello() {
        this._svuota();
        const pannello = new St.Widget({name: 'frentani-pannello', reactive: true});
        const fondo = metti(pannello, fondoMetallo(), 0, 0);

        metti(pannello, testo('frentani-titolo-piccolo', _('Controllo')), 14, 11, 130, 32);
        const oggi = GLib.DateTime.new_now_local().format('%a %-d %B');
        const data = metti(pannello, testo('frentani-data frentani-a-destra', oggi), 272, 19, 116, 16);
        data.clutter_text.x_align = Clutter.ActorAlign.END;

        this._sistema(pannello, 54);
        // Il volume si regola dal Centro audio e dai tasti.
        const sopra = this._luminosita(pannello, 102);

        const fisse = schedeFisse(this._qs);
        const tutte = [...fisse, ...schedeInPiu(this._qs, this._originale, fisse)]
            .map(scheda => this._scheda(scheda));
        tutte.splice(2, 0, this._schedaRete(), this._schedaAudio());
        tutte.forEach((scheda, i) => metti(pannello, scheda,
            MARGINE + i % 2 * (SCHEDA[0] + SPAZIO), sopra + Math.floor(i / 2) * (SCHEDA[1] + SPAZIO), ...SCHEDA));

        // Il pulsante di accensione sta da solo in basso a destra, con il vuoto attorno.
        const y = sopra + Math.ceil(tutte.length / 2) * (SCHEDA[1] + SPAZIO) + SPAZIO;
        this._accensione(pannello, y);
        const altezza = y + 54 + MARGINE;
        fondo.set_size(LARGO, altezza);
        pannello.set_size(LARGO, altezza);
        this._pagina(pannello, LARGO, altezza);
    }
}

export function sostituisciMenu(quickSettings) {
    const originale = quickSettings.menu;
    Main.panel.menuManager.removeMenu(originale);
    originale.actor.hide();
    // setMenu distruggerebbe il menu di GNOME, che tiene vivi gli interruttori.
    quickSettings.menu = null;
    const controllo = new Controllo(quickSettings, originale);
    quickSettings.setMenu(controllo.menu);
    // Le estensioni aggiungono i loro indicatori al menu di GNOME.
    quickSettings.addExternalIndicator = (indicatore, colonne = 1) => {
        quickSettings._indicators.insert_child_below(indicatore,
            quickSettings._indicators.get_child_at_index(0));
        indicatore.quickSettingsItems.forEach(t => originale.addItem(t, colonne));
    };
    return controllo;
}
