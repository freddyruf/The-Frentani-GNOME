// Prove dei pannelli: notifiche, calendario, centro di controllo, conferme.
// Solo servizi finti o bus privato: rete, Bluetooth, volume e spegnimento non si toccano.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import * as MessageTray from '../messageTray.js';

export function prove({pausa, scatta, tutti, rettangolo, classe, puntatore}) {
    const testi = radice => tutti(radice, a => a instanceof St.Label && a.mapped && a.text).map(a => a.text);
    const tasto = (radice, nome) => tutti(radice, a => a instanceof St.Button && a.mapped &&
        (a.accessible_name === nome || a.label === nome))[0];
    const premi = (radice, nome) => {
        const trovato = tasto(radice, nome);
        if (!trovato)
            throw new Error(`manca il tasto ${nome}`);
        trovato.emit('clicked', Clutter.BUTTON_PRIMARY);
    };
    const leggi = percorso => new TextDecoder().decode(GLib.file_get_contents(percorso)[1]);
    const lancia = (...argomenti) => Gio.Subprocess.new(['python3', ...argomenti], Gio.SubprocessFlags.NONE);
    const radiceProve = `${GLib.getenv('FRENTANI_RADICE')}/prove`;

    async function avvisi(cartella) {
        const mouse = puntatore();
        await mouse.muovi(900, 900);
        const esito = {};
        const registro = `${cartella}/chat.txt`;
        await pausa(1500);
        const chat = lancia(`${radiceProve}/finto_chat.py`, registro);
        const lettori = ['uno', 'due'].map(n => lancia(`${radiceProve}/finto_lettore.py`, `${cartella}/${n}.txt`, n));
        await pausa(3500);
        const vassoio = Main.messageTray;
        esito.banner = vassoio._banner ? {
            riquadro: rettangolo(vassoio._banner), testi: testi(vassoio._banner),
            tasti: tutti(vassoio._banner, a => a instanceof St.Button && a.mapped && a !== vassoio._banner && a.opacity)
                .map(a => [a.accessible_name, ...rettangolo(a)]),
        } : null;
        await scatta(`${cartella}/avviso-azioni.png`);

        const orologio = Main.panel.statusArea.dateMenu;
        const lista = orologio._messageList, vista = lista._messageView;
        orologio.menu.open();
        await pausa(900);
        await scatta(`${cartella}/gruppi.png`);
        const gruppo = () => vista.messages.find(m => m.source?.title === 'Chat');
        esito.lettori = tutti(vista, classe('media-message')).map(a => ({riquadro: rettangolo(a), testi: testi(a)}));
        esito.chiuso = {testi: testi(gruppo()), riquadro: rettangolo(gruppo()),
            avviso: rettangolo(gruppo().get_first_child().child)};
        premi(gruppo(), 'Mostra tutte (3)');
        await pausa(500);
        esito.aperto = tutti(gruppo(), classe('message')).map(rettangolo);
        esito.apertoTasto = !!tasto(gruppo(), 'Comprimi');
        await scatta(`${cartella}/gruppo-aperto.png`);
        premi(gruppo(), 'Comprimi');
        await pausa(500);

        // Con la tastiera: dall'avviso, Tab porta a Espandi, Chiudi e agli altri comandi.
        const avviso = gruppo().get_first_child().child;
        avviso.grab_key_focus();
        esito.giroTab = [];
        for (let i = 0; i < 4; i++) {
            await mouse.tasto(Clutter.KEY_Tab);
            esito.giroTab.push(global.stage.get_key_focus()?.accessible_name);
        }
        premi(avviso, 'Espandi');
        await pausa(500);
        esito.espanso = {riquadro: rettangolo(avviso), tasti: ['Rispondi', 'Segna come letto'].map(n => !!tasto(avviso, n))};
        await scatta(`${cartella}/avviso-espanso.png`);
        premi(avviso, 'Rispondi');
        await pausa(300);
        esito.campoAttivo = global.stage.get_key_focus() instanceof Clutter.Text;
        for (const c of 'ok')
            await mouse.tasto(c.charCodeAt(0));
        await scatta(`${cartella}/risposta.png`);
        premi(avviso, 'Invia');
        await pausa(900);
        esito.dopoRisposta = gruppo().source.notifications.map(n => n.title);

        // Trascinato di lato l'avviso si elimina; di poco, torna al suo posto.
        const primoAvviso = () => gruppo().get_first_child().child;
        const [x, y, larghezza] = rettangolo(primoAvviso());
        await mouse.trascina([x + 60, y + 45], [x + 100, y + 45]);
        await pausa(500);
        esito.dopoPoco = gruppo().source.notifications.length;
        await mouse.trascina([x + 60, y + 45], [x + larghezza - 60, y + 45]);
        await pausa(700);
        esito.dopoTrascinato = gruppo().source.notifications.map(n => n.title);

        premi(tutti(vista, classe('media-message'))[0], 'Pausa');
        premi(tutti(vista, classe('media-message'))[0], 'Successivo');
        await pausa(400);
        esito.comandi = ['uno', 'due'].map(n => leggi(`${cartella}/${n}.txt`)).join('');
        esito.pausa = testi(tutti(vista, classe('media-message'))[0]);

        lista._clearButton.emit('clicked', Clutter.BUTTON_PRIMARY);
        await pausa(900);
        esito.dopoCancella = vassoio.getSources().flatMap(s => s.notifications).map(n => n.title);
        esito.cancellaSpento = lista._clearButton.reactive;
        esito.chat = leggi(registro).split('\n');
        chat.force_exit();
        lettori.forEach(l => l.force_exit());
        vassoio.getSources().forEach(s => s.destroy());
        await pausa(800);
        await scatta(`${cartella}/notifiche-vuoto.png`);
        esito.vuoto = testi(lista._placeholder);
        orologio.menu.close();
        await pausa(400);

        // Risposta direttamente dall'avviso a comparsa: resta finché si scrive.
        const sorgente = new MessageTray.Source({title: 'Prova', iconName: 'user-available-symbolic'});
        vassoio.add(sorgente);
        const nota = new MessageTray.Notification({source: sorgente, title: 'Da avviso', body: 'corto'});
        let detto = null;
        Object.assign(nota.addAction('Rispondi', () => {}), {
            activate: () => {}, frentaniRisposta: {invia: t => (detto = t)}});
        sorgente.addNotification(nota);
        await pausa(700);
        premi(vassoio._banner, 'Rispondi');
        await pausa(5000);
        esito.bannerResta = !!vassoio._banner;
        for (const c of 'si')
            await mouse.tasto(c.charCodeAt(0));
        await scatta(`${cartella}/avviso-risposta.png`);
        await mouse.tasto(Clutter.KEY_Return);
        await pausa(900);
        esito.bannerDetto = detto;
        esito.bannerVia = !vassoio._banner;
        return esito;
    }

    // Agenda, orologi e meteo finti: nessuna richiesta in rete.
    async function agenda(cartella) {
        const esito = {};
        const mouse = puntatore();
        await mouse.muovi(900, 930);
        const orologio = Main.panel.statusArea.dateMenu;
        const {frentani} = orologio;
        const oggi = new Date();
        const alle = (h, m = 0, giorni = 0) =>
            new Date(oggi.getFullYear(), oggi.getMonth(), oggi.getDate() + giorni, h, m);
        const evento = (id, summary, date, end) => ({id: `${id}\n${id}\n`, summary, date, end});
        const eventi = [evento('lavoro', 'Consegna progetto', alle(15), alle(16)),
            evento('casa', 'Spesa per la cena', alle(18, 30), alle(19, 15)),
            evento('casa', 'Terzo impegno', alle(20), alle(21)),
            evento('casa', 'Festa', alle(0, 0, 1), alle(0, 0, 2))];
        const vera = orologio._eventSource;
        await pausa(1500);
        Object.defineProperty(vera, 'hasCalendars', {value: false, configurable: true});
        orologio.menu.open();
        await pausa(700);
        esito.senzaCalendario = testi(frentani.eventi);
        esito.meteoVuoto = testi(frentani.meteo);
        orologio.menu.close();
        Object.defineProperty(vera, 'hasCalendars', {value: true, configurable: true});
        vera.getEvents = (da, a) => eventi.filter(e => e.date < a && e.end > da);
        vera.hasEvents = giorno => vera.getEvents(giorno, new Date(giorno.getTime() + 86400000)).length > 0;
        frentani.fonti.set('lavoro', {nome: 'Lavoro', colore: '#24427a'});
        frentani.fonti.set('casa', {nome: 'Casa', colore: '#d29a3a'});
        frentani.dettagli = async () => ({luogo: 'Studio, sala grande', promemoria: '10 minuti prima'});
        vera.emit('changed');

        const {default: GWeather} = await import('gi://GWeather');
        const mondo = GWeather.Location.get_world();
        const citta = [[51.5, -0.12], [40.7, -74], [35.7, 139.7]].map(p => mondo.find_nearest_city(...p));
        new Gio.Settings({schema_id: 'org.gnome.shell.world-clocks'}).set_value('locations',
            new GLib.Variant('av', citta.map(c => c.serialize())));

        const ora = Math.floor(Date.now() / 1000);
        const cielo = ['weather-clear', 'weather-overcast', 'weather-showers', 'weather-snow', 'weather-storm',
            'weather-fog', 'weather-windy', 'weather-clear-night', 'weather-few-clouds-night'];
        const previsione = (dopo, gradi, icona) => ({
            get_value_update: () => [true, ora + dopo], get_value_temp: () => [true, gradi], get_icon_name: () => icona});
        let valido = true, richieste = 0;
        const finto = {
            hasLocation: true, loading: false, update: () => richieste++, _loadInfo: () => richieste++,
            info: {is_valid: () => valido, network_error: () => !valido, location: citta[0],
                ...previsione(0, 7, 'weather-few-clouds'),
                get_forecast_list: () => cielo.slice(0, 5).map((c, i) => previsione(3600 + i * 7200, 8 - i, c))},
        };
        frentani.meteo.usa(finto);
        orologio.menu.open();
        await pausa(900);
        esito.eventi = testi(frentani.eventi);
        esito.schede = [frentani.eventi, frentani.orologi, frentani.meteo].map(rettangolo);
        esito.pannello = rettangolo(orologio.menu.box);
        esito.orologi = testi(frentani.orologi);
        esito.meteo = testi(frentani.meteo);
        esito.segni = tutti(orologio._calendar, a => a.name === 'frentani-segno-evento').map(a => a.style);
        await scatta(`${cartella}/agenda.png`);
        orologio.menu.close();
        orologio.menu.open();
        await pausa(400);
        esito.richiesteRiaprendo = richieste;

        premi(frentani.eventi, 'Consegna progetto, 15:00 – 16:00');
        await pausa(500);
        esito.dettaglio = testi(frentani.dettaglio);
        esito.dettaglioCalendario = !!tasto(frentani.dettaglio, 'Apri in Calendario');
        await scatta(`${cartella}/evento.png`);
        premi(frentani.dettaglio, 'Indietro');
        await pausa(300);
        esito.tornato = frentani.eventi.visible && !frentani.dettaglio.visible;

        const calendario = orologio._calendar;
        calendario._forwardButton.emit('clicked', Clutter.BUTTON_PRIMARY);
        await pausa(300);
        esito.altroMese = testi(frentani.eventi);
        calendario._buttons.find(b => b._date.getDate() === 15).emit('clicked', Clutter.BUTTON_PRIMARY);
        await pausa(200);
        esito.senzaEventi = testi(frentani.eventi);
        await scatta(`${cartella}/altro-mese.png`);
        calendario._buttons.find(b => b._date.getDate() === 15).grab_key_focus();
        for (const chiave of [Clutter.KEY_Right, Clutter.KEY_Page_Up, Clutter.KEY_Home]) {
            await mouse.tasto(chiave);
            (esito.tasti ??= []).push([calendario._selectedDate.getDate(), calendario._selectedDate.getMonth()]);
        }
        esito.fuocoGiorno = calendario._buttons.some(b => b.has_key_focus());
        esito.altezzaCalendario = rettangolo(calendario);
        esito.oggi = [oggi.getDate(), oggi.getMonth()];

        valido = false;
        frentani.meteo.usa(finto);
        await pausa(300);
        esito.meteoAssente = testi(frentani.meteo);
        await scatta(`${cartella}/meteo-assente.png`);
        const prima = richieste;
        premi(frentani.meteo, 'Riprova');
        esito.riprova = richieste - prima;

        // Tutti i segni insieme, per guardarli.
        valido = true;
        finto.info.get_forecast_list = () => cielo.slice(4).map((c, i) => previsione(3600 + i * 7200, 8 - i, c));
        frentani.meteo.usa(finto);
        await pausa(300);
        await scatta(`${cartella}/meteo-segni.png`);

        // Scelta della città: ricerca nel catalogo del computer.
        frentani.meteo.usa({...finto, hasLocation: false, _setLocation: l => (esito.scelta = l.get_city_name())});
        premi(frentani.meteo, 'Seleziona una località meteo…');
        await pausa(300);
        for (const c of 'napoli')
            await mouse.tasto(c.charCodeAt(0));
        await pausa(2500);
        esito.cerca = testi(frentani.meteo);
        await scatta(`${cartella}/meteo-cerca.png`);
        await mouse.tasto(Clutter.KEY_Return);
        await pausa(300);
        const fonte = Gio.SettingsSchemaSource.get_default().lookup('org.frentani.shell', true);
        esito.salvata = !!fonte && new Gio.Settings({settings_schema: fonte})
            .get_value('calendar-weather-location').n_children();
        orologio.menu.close();
        await pausa(300);
        return esito;
    }

    // Oggetti finti al posto di quelli di NetworkManager e bluez: qui la rete vera non si tocca.
    function finto(proprieta = {}) {
        const ascolti = new Map();
        let n = 0;
        return Object.assign({
            connect: (segnale, fai) => (ascolti.set(++n, [segnale, fai]), n),
            disconnect: id => ascolti.delete(id),
            manda(segnale, ...dati) {
                [...ascolti.values()].filter(([nome]) => nome === segnale).forEach(([, fai]) => fai(this, ...dati));
            },
        }, proprieta);
    }

    async function comandi(cartella) {
        const {default: NM} = await import('gi://NM');
        const mouse = puntatore();
        await mouse.muovi(900, 600);
        const qs = Main.panel.statusArea.quickSettings;
        const esito = {};
        const primo = indicatore => indicatore.quickSettingsItems[0];
        const pagina = () => tutti(qs.menu.box, a => a.name === 'frentani-sottomenu')[0];
        const righe = () => tutti(pagina(), a => a.name === 'frentani-voce').map(a => a.accessible_name);
        const chiaveFuoco = () => global.stage.get_key_focus()?.accessible_name;
        const scheda = nome => tutti(qs.menu.box, a => a.name === 'frentani-scheda' && a.accessible_name === nome)[0];
        const premiScheda = async nome => {
            scheda(nome).emit('clicked', Clutter.BUTTON_PRIMARY);
            await pausa(500);
        };

        // Wi-Fi: una rete connessa, una doppia, una aperta, una aziendale.
        const wifi = qs._network._wirelessToggle;
        const fatte = [], attive = [];
        const client = finto({
            wireless_enabled: true, wireless_hardware_enabled: true, get_permission_result: () => 0,
            deactivate_connection_async: () => fatte.push('scollega'),
            add_and_activate_connection_async(connessione, _d, posto, _c, fatto) {
                const sicura = connessione.get_setting_wireless_security();
                attive.push(finto({connection: {delete_async: () => fatte.push('cancellata')}}));
                fatte.push([connessione.get_id(), posto, sicura?.key_mgmt ?? null, sicura?.psk ?? null,
                    connessione.get_setting_wireless().hidden]);
                fatto(this, null);
            },
            add_and_activate_connection_finish: () => attive.at(-1),
        });
        const device = finto({state: NM.DeviceState.ACTIVATED, active_connection: {}, lastScan: 0,
            async request_scan_async() {
                this.lastScan++;
            }});
        const T = NM.UtilsSecurityType;
        const rete = (name, signal_strength, altro = {}) => finto({name, signal_strength, is_active: false,
            secure: true, icon_name: 'network-wireless-signal-good-symbolic', _securityType: T.WPA2_PSK,
            _bestAp: {get_path: () => `/ap/${name}`, rsn_flags: 0}, _ssid: new GLib.Bytes(new TextEncoder().encode(name)),
            hasConnections: () => false, activate: () => fatte.push(`attiva ${name}`), ...altro});
        const reti = [rete('Vicini', 40), rete('Casa 5 GHz', 60), rete('Vicini', 30),
            rete('Biblioteca', 20, {secure: false, _securityType: T.NONE}),
            rete('Azienda', 10, {_securityType: T.WPA2_ENTERPRISE}),
            rete('Casa', 70, {is_active: true, hasConnections: () => true})];
        wifi._client = client;
        wifi._items = new Map([[device, {_networkItems: new Map(reti.map(r => [r, null])), name: 'Wi-Fi'}]]);
        wifi.visible = true;

        // Bluetooth: cuffie collegate, tastiera che risponde, controller spento.
        const bt = primo(qs._bluetooth);
        const dispositivo = (alias, connected, batteria = 0) => finto({alias, connected, battery_percentage: batteria,
            get_object_path: () => `/bt/${alias}`});
        const dispositivi = [dispositivo('Controller', false), dispositivo('Tastiera', false), dispositivo('Cuffie', true, 70)];
        const clientBt = finto({active: true, _proxy: {BluetoothHardwareAirplaneMode: false},
            getDevices: () => dispositivi, toggleActive: () => fatte.push('bluetooth'),
            async toggleDevice(d) {
                await pausa(600);
                if (d.alias === 'Tastiera')
                    d.connected = !d.connected;
            }});
        bt._client = clientBt;
        bt.visible = true;

        // Tastiera illuminata a tre livelli, due schermi regolabili, fotocamera in uso.
        const tastiera = primo(qs._backlight);
        tastiera._proxy = {Steps: 3, Brightness: 50};
        tastiera.visible = true;
        const luce = primo(qs._brightness);
        luce.visible = luce.menuEnabled = true;
        const scale = [{name: 'Schermo integrato', value: 0.4}, {name: 'Monitor', value: 0.9}];
        Object.defineProperty(Main.brightnessManager, 'scales', {configurable: true, get: () => scale});
        qs._camera._indicator.visible = true;

        const notte = primo(qs._nightLight);
        notte.visible = true;
        notte._settings.set_boolean('night-light-schedule-automatic', false);
        notte._settings.set_double('night-light-schedule-from', 0);
        notte._settings.set_double('night-light-schedule-to', 23.99);
        notte.checked = true;

        qs.menu.open();
        await pausa(900);
        const testiScheda = nome => testi(scheda(nome));
        esito.schede = tutti(qs.menu.box, a => a.name === 'frentani-scheda').map(a => a.accessible_name);
        esito.notte = testiScheda('Luce notturna');
        esito.fotocamera = testiScheda('Fotocamera');
        esito.aereo = testiScheda('Modalità aereo');
        await scatta(`${cartella}/schede-in-piu.png`);

        await premiScheda('Wi-Fi');
        esito.wifi = {riquadro: rettangolo(pagina()), righe: righe(), testi: testi(pagina())};
        esito.wifiRighe = tutti(pagina(), a => a.name === 'frentani-voce').map(rettangolo);
        await scatta(`${cartella}/wifi.png`);

        // Le frecce scendono e il ridisegno non perde il posto.
        await mouse.tasto(Clutter.KEY_Down);
        await mouse.tasto(Clutter.KEY_Down);
        const primaDi = chiaveFuoco();
        device.manda('access-point-added');
        await pausa(700);
        esito.fuoco = [primaDi, chiaveFuoco(), device.lastScan > 0];

        premi(pagina(), 'Casa 5 GHz, Protetta');
        await pausa(400);
        esito.password = {riquadro: rettangolo(pagina()), testi: testi(pagina()), connetti: tasto(pagina(), 'Connetti').reactive};
        for (const c of 'sbagliata')
            await mouse.tasto(c.charCodeAt(0));
        esito.passwordPronta = tasto(pagina(), 'Connetti').reactive;
        await scatta(`${cartella}/wifi-password.png`);
        await mouse.tasto(Clutter.KEY_Return);
        await pausa(200);
        const S = NM.ActiveConnectionState, M = NM.ActiveConnectionStateReason;
        attive.at(-1).manda('state-changed', S.DEACTIVATED, M.NO_SECRETS);
        await pausa(300);
        esito.sbagliata = testi(pagina());
        await scatta(`${cartella}/wifi-password-errata.png`);
        premi(pagina(), 'Connetti');
        await pausa(200);
        attive.at(-1).manda('state-changed', S.ACTIVATED, 0);
        await pausa(400);
        esito.dopoPassword = testi(pagina())[0];

        premi(pagina(), 'Rete nascosta…');
        await pausa(400);
        for (const c of 'orto')
            await mouse.tasto(c.charCodeAt(0));
        await scatta(`${cartella}/wifi-nascosta.png`);
        premi(pagina(), 'Connetti');
        await pausa(200);
        attive.at(-1).manda('state-changed', S.ACTIVATED, 0);
        await pausa(400);

        premi(pagina(), 'Casa, Connessa · protetta');
        await pausa(400);
        esito.scollega = testi(pagina());
        premi(pagina(), 'Disconnetti');
        await pausa(400);
        premi(pagina(), 'Biblioteca, Aperta');
        client.wireless_enabled = false;
        client.manda('notify::wireless-enabled');
        await pausa(700);
        esito.wifiSpento = testi(pagina());
        esito.fatte = [...fatte];
        premi(pagina(), '‹ Indietro');
        await pausa(400);

        await premiScheda('Bluetooth');
        esito.bluetooth = {riquadro: rettangolo(pagina()), testi: testi(pagina())};
        await scatta(`${cartella}/bluetooth.png`);
        premi(pagina(), 'Connetti Tastiera');
        premi(pagina(), 'Connetti Controller');
        await pausa(400);
        esito.btAttesa = testi(pagina());
        await pausa(900);
        esito.btDopo = testi(pagina());
        premi(pagina(), '‹ Indietro');
        await pausa(400);

        await premiScheda(tastiera.title);
        esito.tastiera = righe();
        premi(pagina(), 'Alta');
        await pausa(500);
        esito.tastieraAlta = tastiera._proxy.Brightness;
        premi(pagina(), '‹ Indietro');
        await pausa(400);
        premi(qs.menu.box, '›');
        await pausa(400);
        esito.schermi = testi(pagina());
        await scatta(`${cartella}/schermi.png`);
        premi(pagina(), '‹ Indietro');
        await pausa(400);

        // Rete: un cavo collegato, uno staccato; due VPN salvate.
        const cavo = (name, state, speed, carrier) => [finto({state, speed, carrier}),
            {name, activate: () => fatte.push(`cavo ${name}`)}];
        qs._network._wiredToggle._items = new Map([cavo('Ethernet', NM.DeviceState.ACTIVATED, 1000, true)]);
        const vpn = (name, is_active) => finto({name, is_active, state: is_active ? 2 : 0,
            activate: () => fatte.push(`vpn ${name}`)});
        qs._network._vpnToggle._items = new Map([['a', vpn('Ufficio', false)], ['b', vpn('Casa (WireGuard)', false)]]);
        qs._network._vpnToggle._client = client;
        premi(qs.menu.box, 'Rete');
        await pausa(400);
        esito.rete = {riquadro: rettangolo(pagina()), testi: testi(pagina())};
        await scatta(`${cartella}/rete.png`);
        premi(pagina(), 'VPN, Nessuna attiva');
        await pausa(400);
        esito.vpn = {riquadro: rettangolo(pagina()), testi: testi(pagina())};
        await scatta(`${cartella}/vpn.png`);
        premi(pagina(), 'Ufficio, Disattivata');
        esito.vpnFatta = fatte.at(-1);
        premi(pagina(), '‹ Indietro');
        await pausa(400);
        esito.tornaARete = testi(pagina())[0];
        premi(pagina(), '‹ Indietro');
        await pausa(400);

        const sfondo = tutti(qs.menu.box, classe('frentani-sfondo-riga'))[0];
        esito.sfondoRiga = sfondo?.accessible_name;
        sfondo.emit('clicked', Clutter.BUTTON_PRIMARY);
        await pausa(400);
        esito.sfondo = {riquadro: rettangolo(pagina()), testi: testi(pagina())};
        const chiudi = tutti(pagina(), a => a instanceof St.Button && a.accessible_name?.startsWith('Chiudi '))[0];
        const nome = chiudi.accessible_name.slice(7);
        await scatta(`${cartella}/in-background.png`);
        chiudi.emit('clicked', Clutter.BUTTON_PRIMARY);
        await pausa(500);
        esito.chiusura = !!tasto(pagina(), `Chiusura… ${nome}`);
        await pausa(5200);
        esito.forza = !!tasto(pagina(), `Forza la chiusura ${nome}`);
        await scatta(`${cartella}/forza-chiusura.png`);
        qs.menu.close();
        await pausa(400);

        // Interruttore fisico: la scheda lo dice e non si tocca.
        client.wireless_hardware_enabled = false;
        qs.menu.open();
        await pausa(700);
        esito.bloccato = [testiScheda('Wi-Fi'), scheda('Wi-Fi').reactive];
        qs.menu.close();
        await pausa(300);
        return esito;
    }

    // Le conferme si aprono e si annullano: nessuna viene mai accettata.
    async function conferme(cartella) {
        const mouse = puntatore();
        await mouse.muovi(300, 900);
        const dialogo = Main.endSessionDialog;
        dialogo._confirm = async segnale => {
            throw new Error(`conferma non voluta: ${segnale}`);
        };
        const esito = {};
        const apri = async (tipo, secondi = 60) => {
            dialogo.OpenAsync([tipo, 0, secondi, []], {return_value: () => {}, return_error_literal: () => {}}).catch(logError);
            await pausa(900);
        };
        const guarda = () => {
            const riquadro = tutti(Main.uiGroup, classe('end-session-dialog'))[0];
            return {riquadro: rettangolo(riquadro), testi: testi(riquadro),
                tasti: tutti(riquadro, classe('modal-dialog-button')).map(a => a.label), fuoco: global.stage.get_key_focus()?.label};
        };
        const annulla = async () => {
            await mouse.tasto(Clutter.KEY_Escape);
            await pausa(500);
        };
        await apri(1);
        esito.spegni = guarda();
        await pausa(2000);
        esito.dopo = guarda().testi[1];
        await scatta(`${cartella}/conferma-spegni.png`);
        await annulla();
        esito.annullata = dialogo.state;

        dialogo._getUpdateState = async () => 'scheduled';
        await apri(1);
        esito.aggiorna = guarda();
        await scatta(`${cartella}/conferma-aggiornamenti.png`);
        const leva = tutti(Main.uiGroup, classe('frentani-aggiorna'))[0];
        esito.leva = [leva.checked, rettangolo(leva)];
        await mouse.muovi(1140, 492);
        await mouse.clic(Clutter.BUTTON_PRIMARY);
        await pausa(300);
        esito.leva.push(leva.checked);
        await annulla();

        dialogo._isBatteryLow = () => true;
        await apri(1);
        esito.batteria = guarda().testi;
        esito.batteriaLeva = [dialogo._checkBox.checked, dialogo._checkBox.reactive];
        await scatta(`${cartella}/conferma-batteria.png`);
        await annulla();
        delete dialogo._isBatteryLow;
        await apri(0);
        esito.esci = guarda().testi;
        await scatta(`${cartella}/conferma-esci.png`);
        await annulla();

        dialogo._getUpdateState = async () => 'unknown';
        dialogo._canRebootToBootLoaderMenu = true;
        await apri(2);
        esito.riavvia = guarda();
        const evento = tipo => ({type: () => tipo, get_key_symbol: () => Clutter.KEY_Alt_L});
        dialogo._onCapturedEvent(dialogo, evento(Clutter.EventType.KEY_PRESS));
        await pausa(200);
        esito.alt = guarda().tasti;
        dialogo._onCapturedEvent(dialogo, evento(Clutter.EventType.KEY_RELEASE));

        // Un'app che lavora: il conto si ferma e il pulsante lo dice.
        const app = Shell.AppSystem.get_default().get_installed().map(a => a.get_id())
            .find(id => id.startsWith('org.frentani.'));
        const blocca = {GetAppIdSync: () => [app], GetFlagsSync: () => [1], GetReasonSync: () => ['Copia di file in corso']};
        dialogo._applications.push(blocca);
        dialogo._onInhibitorLoaded(blocca);
        const {ListSectionItem} = await import('../dialog.js');
        dialogo._sessions.push({});
        dialogo._sessionSection.list.add_child(new ListSectionItem({
            icon_actor: new St.Icon({icon_name: 'avatar-default-symbolic'}), title: 'Un’altra persona'}));
        dialogo._sync();
        await pausa(1500);
        esito.bloccata = [guarda().testi, dialogo._timerId, guarda().tasti];
        await scatta(`${cartella}/conferma-bloccata.png`);
        await annulla();
        return esito;
    }

    // Una chiavetta finta: nessun disco vero viene toccato.
    async function chiavetta(cartella) {
        const mouse = puntatore();
        await mouse.muovi(300, 900);
        const esito = {};
        const smistatore = Main.componentManager._allComponents.autorunManager._dispatcher;
        const chiavettaFinta = occupata => ({
            get_name: () => 'ARCHIVIO', get_drive: () => null, get_volume: () => null,
            get_root: () => Gio.File.new_for_path(cartella),
            can_eject: () => true, can_unmount: () => true,
            eject_with_operation(_f, _op, _c, fatto) {
                esito.espulsa = true;
                pausa(100).then(() => {
                    smistatore.removeMount(this);
                    fatto(this, null);
                });
            },
            eject_with_operation_finish() {
                if (occupata)
                    throw new Error('Il disco è in uso.');
            },
        });
        const guarda = () => {
            const riquadro = Main.messageTray._banner;
            return riquadro && {riquadro: rettangolo(riquadro), testi: testi(riquadro),
                tasti: tutti(riquadro, a => a instanceof St.Button && a.label).map(a => a.label)};
        };
        const premiEspelli = async () => {
            let tasto;
            for (let i = 0; i < 30 && !tasto; i++) {
                await mouse.muovi(300 + i, 900);
                await pausa(300);
                tasto = Main.messageTray._banner && tutti(Main.messageTray._banner, a => a.label === 'Espelli')[0];
            }
            tasto.emit('clicked', 1);
            await pausa(1700);
        };
        const app = Gio.AppInfo.get_default_for_type('inode/directory', false);
        smistatore._addNotification(chiavettaFinta(false), [app]);
        await pausa(1200);
        esito.collegata = guarda();
        await scatta(`${cartella}/chiavetta.png`);
        await premiEspelli();
        esito.rimuovi = guarda();
        await scatta(`${cartella}/chiavetta-rimuovi.png`);
        smistatore._addNotification(chiavettaFinta(true), [app]);
        await premiEspelli();
        esito.occupata = guarda();
        return esito;
    }

    return {avvisi, agenda, comandi, conferme, chiavetta};
}
