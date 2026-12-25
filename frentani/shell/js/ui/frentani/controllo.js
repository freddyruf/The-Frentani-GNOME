// Il centro di controllo di Figma (30:557). Gli interruttori veri restano quelli
// di GNOME: qui si disegnano e si comandano.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import {Slider} from '../slider.js';
import * as SystemActions from '../../misc/systemActions.js';

import {CENTRATO, Levetta, fondoMetallo, fondoScheda, immagine, metti, pulsante,
    ruoloInterruttore, testo} from './pezzi.js';
import {paginaAudio} from './audio.js';
import {luceNotturna, dopoLaLuminosita} from './controllo-logica.js';
import {paginaMenu, paginaSpegni} from './pagine.js';
import {paginaBluetooth, paginaLuminosita, paginaRete, paginaSfondo, paginaTastiera, paginaWifi} from './sottomenu.js';
import {_, formato} from './testi.js';

const primo = indicatore => indicatore?.quickSettingsItems[0] ?? null;

// Le sei schede di Figma, nell'ordine in cui stanno.
function schedeFisse(qs) {
    return [
        [_('Wi-Fi'), 'network-wireless', qs._network?._wirelessToggle],
        [_('Bluetooth'), 'bluetooth-active', primo(qs._bluetooth)],
        [_('Non disturbare'), 'notifications-disabled', primo(qs._doNotDisturb)],
        [_('Luce notturna'), 'night-light', primo(qs._nightLight)],
        [_('Tema scuro'), 'dark-mode', primo(qs._darkMode)],
        [_('Modalità aereo'), 'airplane-mode', primo(qs._rfkill)],
    ].map(([nome, icona, toggle]) => ({nome, icona: `${icona}-symbolic`, toggle, fissa: true}));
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
                this._attesa = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 250, () => {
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

    _scheda({nome, icona, toggle, fissa, segno, ferma}) {
        const scheda = new St.Button({
            name: 'frentani-scheda', style_class: 'frentani-scheda', can_focus: true,
        });
        ruoloInterruttore(scheda);
        const dentro = new St.Widget({width: 251, height: 89});
        scheda.set_child(dentro);
        const acceso = () => segno ? segno.visible : !!toggle?.visible && !!toggle.checked;
        const fondo = metti(dentro, fondoScheda(acceso), 0, 0, 251, 89);

        const simbolo = metti(dentro, new St.Icon({icon_size: 21}), 16, 34, 21, 21);
        const titolo = metti(dentro, testo('frentani-nome'), 50, 27, 136, 17);
        const stato = metti(dentro, testo('frentani-stato-testo'), 50, 48, 140, 32);
        stato.clutter_text.line_wrap = true;
        const leva = new Levetta(40, 49);
        const tastoLeva = new St.Button({child: leva.actor, can_focus: false});
        metti(dentro, tastoLeva, 195, 20, 40, 49);

        // Le pagine disegnate (Wi-Fi, Bluetooth, tastiera) si aprono anche da spente o non disponibili.
        const conPagina = () => !!toggle && [this._qs._network?._wirelessToggle,
            primo(this._qs._bluetooth), primo(this._qs._backlight)].includes(toggle);
        const conMenu = () => !!toggle?.menu && (toggle.menuEnabled !== false || conPagina());
        // Per lo stile scuro GNOME copre lo schermo con una foto di com'era: la
        // levetta deve arrivare in fondo prima, o si muove sotto la foto.
        let attesa = false;
        const premi = () => {
            if (segno) {
                ferma?.();
                return;
            }
            if (icona !== 'dark-mode-symbolic')
                return cambia(toggle);
            if (attesa)
                return;
            attesa = true;
            leva.porta(toggle.checked ? 'giu' : 'su');
            // Anche se intanto il pannello si chiude, il tema va cambiato.
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, 200, () => {
                attesa = false;
                cambia(toggle);
                return GLib.SOURCE_REMOVE;
            });
        };
        const aggiorna = () => {
            const presente = segno ? !!ferma : !!toggle?.visible && !bloccato(toggle, this._qs);
            const chiamato = nome ?? toggle.title;
            titolo.text = conMenu() ? `${chiamato}  ›` : chiamato;
            stato.text = segno ? ferma ? _('Tocca per interrompere') : _('In uso')
                : bloccato(toggle, this._qs) ? _('Bloccato dall’interruttore del computer')
                    : !presente ? _('Non disponibile')
                        : this._stato(toggle) || (toggle.checked ? _('Attivo') : _('Disattivo'));
            simbolo.icon_name = fissa ? icona : toggle.icon_name;
            if (!fissa && toggle.gicon)
                simbolo.gicon = toggle.gicon;
            leva.porta(acceso() ? 'su' : 'giu');
            tastoLeva.reactive = presente;
            scheda.reactive = scheda.can_focus = presente || conPagina();
            scheda.opacity = presente || segno ? 255 : 128;
            scheda.accessible_name = chiamato;
            scheda.checked = acceso();
            fondo.queue_repaint();
        };
        tastoLeva.connect('clicked', premi);
        scheda.connect('clicked', () => {
            if (conMenu())
                this._sottomenu(nome ?? toggle.title, toggle);
            else
                premi();
        });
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

    _profili(pannello, y) {
        const proxy = primo(this._qs._powerProfiles)?._proxy;
        if (!proxy?.g_name_owner || !proxy.Profiles?.length)
            return y;
        const righe = [
            ['performance', _('Prestazioni'), _('più veloce, più consumo'), 'power-profile-performance', 'su'],
            ['balanced', _('Bilanciato'), _('la scelta di tutti i giorni'), 'power-profile-balanced', 'centrale'],
            ['power-saver', _('Risparmio'), _('silenzioso, consuma meno'), 'power-profile-power-saver', 'giu'],
        ].filter(([id]) => proxy.Profiles.some(p => p.Profile.unpack() === id));
        const altezza = 19 + righe.length * 37;
        const blocco = metti(pannello, new St.Widget(), 21, y, 515, altezza);
        metti(blocco, fondoScheda(() => false), 0, 0, 515, altezza);
        const leva = new Levetta(48, 59);
        const prossimo = () => {
            const i = righe.findIndex(([id]) => id === proxy.ActiveProfile);
            proxy.ActiveProfile = righe[(i + 1) % righe.length][0];
        };
        metti(blocco, new St.Button({child: leva.actor, can_focus: true,
            accessible_name: _('Profilo successivo')}), 440, Math.round((altezza - 59) / 2), 48, 59)
            .connect('clicked', prossimo);
        const tasti = righe.map(([id, nome, nota, icona], i) => {
            const riga = new St.Button({
                style_class: 'frentani-profilo', can_focus: true, accessible_name: nome});
            const dentro = new St.Widget({width: 400, height: 34});
            riga.set_child(dentro);
            metti(dentro, new St.Icon({icon_name: `${icona}-symbolic`, icon_size: 16}), 11, 9, 16, 16);
            metti(dentro, testo('frentani-nome', nome), 41, 8, 120, 17);
            metti(dentro, testo('frentani-stato-testo', id === 'performance' &&
                proxy.PerformanceDegraded ? formato(_('{}, ora limitato'), nota) : nota), 170, 10, 220, 15);
            riga.connect('clicked', () => (proxy.ActiveProfile = id));
            metti(blocco, riga, 13, 11 + i * 37, 400, 34);
            return [riga, id];
        });
        const aggiorna = () => {
            for (const [riga, id] of tasti)
                riga.checked = id === proxy.ActiveProfile;
            leva.porta(righe.find(([id]) => id === proxy.ActiveProfile)?.[4] ?? 'centrale');
        };
        this._segui(proxy, 'g-properties-changed', aggiorna);
        aggiorna();
        return y + altezza + 26;
    }

    _luminosita(pannello, y) {
        const origine = primo(this._qs._brightness);
        if (!origine?.visible)
            return y;
        metti(pannello, new St.Icon({icon_name: 'display-brightness-symbolic', icon_size: 21}),
            34, y - 2, 21, 21);
        metti(pannello, testo('frentani-nome', _('Luminosità')), 71, y, 90, 17);
        // Con più schermi regolabili serve posto per la freccia che apre l'elenco.
        const tolto = origine.menuEnabled ? 32 : 0;
        const cursore = new Slider(origine.slider.value);
        cursore.add_style_class_name('frentani-cursore');
        cursore.accessible_name = _('Luminosità');
        metti(pannello, cursore, 160, y - 8, 330 - tolto, 34);
        const valore = metti(pannello, testo('frentani-data'), 509 - tolto, y, 40, 16);
        const scrivi = () => (valore.text = `${Math.round(cursore.value * 100)}%`);
        cursore.connect('notify::value', () => {
            if (Math.abs(origine.slider.value - cursore.value) > 0.001)
                origine.slider.value = cursore.value;
            scrivi();
        });
        this._segui(origine.slider, 'notify::value', () => {
            if (Math.abs(origine.slider.value - cursore.value) > 0.001)
                cursore.value = origine.slider.value;
        });
        scrivi();
        // Più schermi regolabili: GNOME offre l'elenco.
        if (origine.menuEnabled) {
            metti(pannello, pulsante('frentani-piccolo', '›',
                () => this._vai(paginaLuminosita())), 512, y - 5, 24, 26);
        }
        return y + 62;
    }

    _pulsanti(pannello, y) {
        const azioni = [
            [_('Impostazioni'), 'emblem-system-symbolic', () => Shell.AppSystem.get_default()
                .lookup_app('org.frentani.Impostazioni.desktop')?.activate()],
            [_('Schermata'), 'camera-photo-symbolic', () => {
                // La cattura parte quando il pannello è sparito.
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 250, () => {
                    Main.screenshotUI.open().catch(logError);
                    return GLib.SOURCE_REMOVE;
                });
            }],
            [_('Blocca'), 'system-lock-screen-symbolic',
                () => SystemActions.getDefault().activateLockScreen()],
        ];
        azioni.forEach(([nome, icona, fai], i) => {
            const contenuto = new St.BoxLayout({x_align: CENTRATO, style_class: 'frentani-con-icona'});
            contenuto.add_child(new St.Icon({icon_name: icona, icon_size: 16}));
            contenuto.add_child(new St.Label({text: nome, y_align: CENTRATO}));
            const tasto = new St.Button({
                style_class: 'frentani-azione', child: contenuto, can_focus: true,
                accessible_name: nome});
            tasto.connect('clicked', () => {
                this.menu.close();
                Main.overview.hide();
                fai();
            });
            metti(pannello, tasto, 21 + i * 128, y, 120, 44);
        });
    }

    _appInSfondo(pannello, y) {
        const origine = primo(this._qs._backgroundApps);
        if (!origine)
            return;
        const scritta = new St.Label({x_align: Clutter.ActorAlign.START, y_align: CENTRATO});
        const riga = new St.Button({
            style_class: 'frentani-sfondo-riga', can_focus: true, child: scritta});
        riga.connect('clicked', () => this._vai(paginaSfondo(origine)));
        metti(pannello, riga, 21, y, 420, 30);
        const aggiorna = () => {
            const n = origine._appsSection.numMenuItems;
            scritta.text = formato(_('{} app in background  ›'), n);
            riga.accessible_name = scritta.text;
            riga.visible = n > 0;
        };
        this._segui(origine, 'notify::title', aggiorna);
        aggiorna();
    }

    _accensione(pannello, y) {
        metti(pannello, testo('frentani-power', _('POWER')), 468, y - 23, 70, 16);
        const foto = new St.Widget({
            style: `background-image: url("${immagine('accensione.png').get_uri()}");` +
                'background-size: contain;',
        });
        const tasto = new St.Button({
            name: 'frentani-accensione', style_class: 'frentani-accensione',
            child: foto, can_focus: true, accessible_name: _('Spegni'),
        });
        foto.set_size(75, 101);
        metti(pannello, tasto, 461, y, 75, 101);
        tasto.connect('clicked', () => {
            // La foto si ritrae come un tasto premuto, poi si apre il menu.
            foto.set_size(72, 97);
            const attesa = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 90, () => {
                tasto.disconnect(distrutto);
                this._vai(azioni => paginaSpegni(azioni, this._iberna));
                return GLib.SOURCE_REMOVE;
            });
            const distrutto = tasto.connect('destroy', () => GLib.source_remove(attesa));
        });
    }

    _pannello() {
        this._svuota();
        const pannello = new St.Widget({name: 'frentani-pannello', reactive: true});
        const fondo = metti(pannello, fondoMetallo(), 0, 0);

        metti(pannello, testo('frentani-titolo', _('Controllo')), 21, 14, 200, 46);
        const audio = pulsante('frentani-scorciatoia', _('Audio'),
            () => this._vai(azioni => paginaAudio(this._qs, azioni)));
        audio.name = 'frentani-audio';
        metti(pannello, audio, 228, 26, 64, 28);
        const rete = pulsante('frentani-scorciatoia', _('Rete'),
            () => this._vai(paginaRete(this._qs._network, cambia)));
        rete.name = 'frentani-rete';
        metti(pannello, rete, 298, 26, 64, 28);
        const oggi = GLib.DateTime.new_now_local().format('%A %-d %B');
        const data = metti(pannello, testo('frentani-data frentani-a-destra', oggi),
            366, 31, 170, 16);
        data.clutter_text.x_align = Clutter.ActorAlign.END;

        const fisse = schedeFisse(this._qs);
        const tutte = [...fisse, ...schedeInPiu(this._qs, this._originale, fisse)];
        tutte.forEach((scheda, i) => metti(pannello, this._scheda(scheda),
            21 + (i % 2) * 264, 76 + Math.floor(i / 2) * 102, 251, 89));

        let y = 76 + Math.ceil(tutte.length / 2) * 102;
        y = this._profili(pannello, y);
        // In Figma la luminosità sta 26 px sotto il blocco dei profili.
        y = dopoLaLuminosita(y, this._luminosita(pannello, y));
        this._pulsanti(pannello, y + 27);
        this._appInSfondo(pannello, y + 80);
        this._accensione(pannello, y - 2 > 0 ? y - 2 : y);
        const altezza = y + 120;
        fondo.set_size(557, altezza);
        pannello.set_size(557, altezza);
        this._pagina(pannello, 557, altezza);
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
