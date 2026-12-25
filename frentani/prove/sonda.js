// Solo per le prove: aggiunta in coda a main.js, mai nel programma.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import Meta from 'gi://Meta';
import St from 'gi://St';

import * as SystemActions from '../../misc/systemActions.js';
import * as MessageTray from '../messageTray.js';
import * as AltTab from '../altTab.js';
import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import * as QuickSettings from '../quickSettings.js';
import * as Adatta from './sonda-adatta.js';
import * as Libreria from './sonda-libreria.js';
import * as Pannelli from './sonda-pannelli.js';

function geometria(actor) {
    // Posizione dell'allocazione, senza rotazioni: sul quadrato ruotato
    // get_transformed_position() dà NaN.
    const [px, py] = actor.get_parent().get_transformed_position();
    const riquadro = actor.get_allocation_box();
    const x = px + riquadro.x1, y = py + riquadro.y1;
    return [x, y, actor.width, actor.height].map(v => Math.round(v * 10) / 10);
}

function raccogli(actor, trovati) {
    const nome = actor.name;
    if (nome?.startsWith('frentani-') && actor.mapped) {
        (trovati[nome] ??= []).push({
            geometria: geometria(actor),
            rotazione: actor.rotation_angle_z,
            attiva: actor.has_style_class_name?.('attiva') ?? false,
        });
    }
    actor.get_children().forEach(figlio => raccogli(figlio, trovati));
}

function pausa(ms) {
    return new Promise(risolvi => GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, ms, risolvi));
}

async function scatta(percorso, conPuntatore = false) {
    if (GLib.getenv('FRENTANI_DIFETTI'))
        Adatta.annota(percorso);
    const flusso = Gio.File.new_for_path(percorso)
        .replace(null, false, Gio.FileCreateFlags.NONE, null);
    const foto = new Shell.Screenshot(), {width, height} = global.stage;
    if (Main.sessionMode.isLocked)
        await foto.screenshot_area(0, 0, width, height, flusso);
    else
        await foto.screenshot(conPuntatore, flusso);
    flusso.close(null);
}

async function finche(vero, volte = 60) {
    for (let i = 0; i < volte && !vero(); i++)
        await pausa(100);
    return vero();
}

const centro = actor => {
    const [x, y, l, a] = rettangolo(actor);
    return [x + l / 2, y + a / 2];
};

// La Shell ha finito di avviarsi; i due secondi sono per le icone della scrivania e i servizi.
async function avviata() {
    await finche(() => Main.layoutManager && !Main.layoutManager._startingUp, 200);
    await pausa(2000);
}

// Fa le parti chieste a questa Shell e scrive gli esiti man mano: se una si ferma, le altre restano.
async function giraProve(prove, mouse) {
    fingiAppInBackground();
    await avviata();
    Object.assign(mouse, puntatore());
    Main.overview.hide();
    await pausa(500);
    const cartella = GLib.getenv('FRENTANI_SONDA'), stato = {};
    for (const nome of GLib.getenv('FRENTANI_PARTI').split(',')) {
        await mouse.muovi(200, 500);
        try {
            stato[nome] = await prove[nome]();
        } catch (errore) {
            console.error(`JS ERROR nella prova ${nome}: ${errore}\n${errore?.stack}`);
        }
        GLib.file_set_contents(`${cartella}/stato.json`, JSON.stringify(stato));
    }
    global.context.terminate();
}

function primo(actor, nome) {
    if (actor.name === nome)
        return actor;
    for (const figlio of actor.get_children()) {
        const trovato = primo(figlio, nome);
        if (trovato)
            return trovato;
    }
    return null;
}

async function fine() {
    const cartella = GLib.getenv('FRENTANI_SONDA');
    if (GLib.getenv('FRENTANI_VERO')) {
        const vere = {vero: provaVero, giradischi: provaVeroGiradischi, app: provaVeroApp};
        const stato = {};
        for (const nome of GLib.getenv('FRENTANI_PARTI').split(','))
            stato[nome] = await vere[nome](cartella);
        GLib.file_set_contents(`${cartella}/stato.json`, JSON.stringify(stato));
        global.context.terminate();
        return;
    }
    const area = Main.layoutManager.getWorkAreaForMonitor(0);
    const attori = {};
    raccogli(global.stage, attori);
    const stato = {
        attori,
        areaLibera: [area.x, area.y, area.width, area.height],
        panoramica: Main.overview.visible,
        simboli: simboli(Main.panel.statusArea.quickSettings, []),
    };
    await scatta(`${cartella}/schermo.png`);

    // Tasto destro sulla prima icona: si apre il menu dell'app.
    const icona = primo(global.stage, 'frentani-dock-app');
    icona.emit('clicked', Clutter.BUTTON_SECONDARY);
    await pausa(500);
    // Il dock si aggiorna mentre il menu è aperto: il menu deve restare.
    global.display.notify('focus-window');
    Shell.AppSystem.get_default().emit('installed-changed');
    await pausa(300);
    const menu = Main.uiGroup.get_children()
        .filter(a => a.visible && a.has_style_class_name?.('app-menu'));
    stato.menuAperto = menu.length === 1;
    menu[0]?._delegate?.close();

    // Mostra applicazioni: apre la griglia; il dock resta, il dash di GNOME no.
    primo(global.stage, 'frentani-dock-mostra').emit('clicked', Clutter.BUTTON_PRIMARY);
    await pausa(1500);
    const applicazioni = Main.overview._overview.controls._appDisplay;
    stato.fineGriglia = applicazioni.get_transformed_position()[1] + applicazioni.height;
    stato.griglia = {
        aperta: Main.overview.visible,
        applicazioni: Main.overview.dash.showAppsButton.checked,
        dashGnome: Main.overview.dash.mapped,
        dock: primo(global.stage, 'frentani-dock-campo').mapped,
    };
    await scatta(`${cartella}/griglia.png`);

    // Ogni Shell di prova fa solo la sua parte: le parti girano insieme.
    const prove = {
        controllo: provaControllo, spegnimento: provaSpegnimento, finestrella: provaFinestrella,
        audio: provaAudio, notifiche: provaNotifiche, attivita: provaAttivita,
        finestre: provaFinestre, cambio: provaCambio, giradischi: provaGiradischi,
        scrivania: provaScrivania, affianca: provaAffianca, menu: provaMenu, app: provaApp,
        esegui: provaEsegui, blocco: provaBlocco, vero: provaVero,
        ...Pannelli.prove({pausa, scatta, tutti, rettangolo, classe, puntatore}),
        ...Adatta.prove({pausa, primo, rettangolo, scatta}),
        ...Libreria.prove({pausa, finche, primo, rettangolo, scatta, tutti, puntatore}),
    };
    Main.overview.hide();
    await pausa(600);
    for (const nome of GLib.getenv('FRENTANI_PARTI').split(','))
        stato[nome] = await prove[nome](cartella);

    GLib.file_set_contents(`${cartella}/stato.json`, JSON.stringify(stato));
    global.context.terminate();
}

// Il servizio che dice alla Shell quali app girano senza finestre.
function fingiAppInBackground() {
    const xml = `<node><interface name="org.freedesktop.background.Monitor">
        <property name="BackgroundApps" type="aa{sv}" access="read"/>
        <property name="version" type="u" access="read"/></interface></node>`;
    const servizio = Gio.DBusExportedObject.wrapJSObject(xml, {
        BackgroundApps: ['musica', 'posta'].map(
            nome => ({app_id: new GLib.Variant('s', `frentani-prova-${nome}`)})),
        version: 1,
    });
    servizio.export(Gio.DBus.session, '/org/freedesktop/background/monitor');
    Gio.bus_own_name_on_connection(Gio.DBus.session,
        'org.freedesktop.background.Monitor', Gio.BusNameOwnerFlags.NONE, null, null);
}

function simboli(actor, trovati) {
    if (actor instanceof St.Icon && actor.mapped) {
        const [x, y] = actor.get_transformed_position();
        // Il disegno (16×16) sta al centro dello spazio assegnato.
        trovati.push([Math.round(x), Math.round(y + (actor.height - 16) / 2), actor.width, 16]);
    }
    actor.get_children().forEach(figlio => simboli(figlio, trovati));
    return trovati;
}

// Centro di controllo. Si toccano solo interruttori che scrivono nelle
// impostazioni isolate: Wi-Fi, aereo, energia e spegnimento sono quelli veri.
async function provaControllo(cartella) {
    const qs = Main.panel.statusArea.quickSettings;
    const primo_ = indicatore => indicatore.quickSettingsItems[0];
    // Senza schermo manca l'hardware: facciamo come in Figma, solo in apparenza.
    for (const toggle of [qs._network._wirelessToggle, primo_(qs._bluetooth),
        primo_(qs._rfkill), primo_(qs._nightLight)])
        toggle.visible = true;
    qs._network._wirelessToggle.checked = true;
    const energia = primo_(qs._powerProfiles);
    energia.set({visible: true, subtitle: 'Bilanciato'});
    qs._network._wiredToggle?.set({visible: true, checked: true, subtitle: 'Ethernet'});
    // Un'uscita audio finta: quella vera qui non c'è, e non va toccata.
    const uscitaVera = qs._volumeOutput.quickSettingsItems[0];
    const avvisi = [];
    const uscita = {
        visible: true, iconName: '', _stream: {is_muted: false},
        slider: {connect: () => 1, disconnect: () => {}},
        connect: (_segnale, fai) => avvisi.push(fai), disconnect: () => {},
        emit(segnale) {
            if (segnale === 'icon-clicked') {
                this._stream.is_muted = !this._stream.is_muted;
                avvisi.forEach(fai => fai());
            }
        },
    };
    qs._volumeOutput.quickSettingsItems[0] = uscita;

    Main.overview.hide();
    qs.menu.open();
    await pausa(900);
    const misura = nome => {
        const attori = {};
        raccogli(Main.uiGroup, attori);
        return (attori[nome] ?? []).map(a => a.geometria);
    };
    const testi = nome => {
        const trovati = [];
        const cerca = actor => {
            if (actor.name === nome && actor.mapped)
                trovati.push(actor.accessible_name);
            actor.get_children().forEach(cerca);
        };
        cerca(Main.uiGroup);
        return trovati;
    };
    const esito = {
        pannello: misura('frentani-pannello'),
        schede: misura('frentani-scheda'),
        leve: misura('frentani-leva'),
        accensione: misura('frentani-accensione'),
        nomi: testi('frentani-scheda'),
        comandi: tutti(Main.uiGroup, a => a.can_focus && a.mapped && a.accessible_name)
            .map(a => a.accessible_name),
    };
    await scatta(`${cartella}/controllo.png`);

    const premi = actor => actor.emit('clicked', Clutter.BUTTON_PRIMARY);
    const scheda = nome => {
        let trovata = null;
        const cerca = actor => {
            if (actor.name === 'frentani-scheda' && actor.accessible_name === nome)
                trovata = actor;
            actor.get_children().forEach(cerca);
        };
        cerca(Main.uiGroup);
        return trovata;
    };
    const notifiche = new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'});
    const levaAudio = () => tutti(scheda('Audio'), a => a instanceof St.Button && a !== scheda('Audio'))[0];
    const statoAudio = () => [uscita._stream.is_muted, scheda('Audio').checked];
    esito.audioMuto = [statoAudio()];
    for (let i = 0; i < 2; i++) {
        premi(levaAudio());
        await pausa(300);
        esito.audioMuto.push(statoAudio());
    }
    premi(scheda('Non disturbare'));
    await pausa(400);
    esito.nonDisturbare = [notifiche.get_boolean('show-banners'),
        scheda('Non disturbare').checked];
    premi(scheda('Non disturbare'));
    await pausa(400);
    esito.nonDisturbareSpento = [notifiche.get_boolean('show-banners'),
        scheda('Non disturbare').checked];

    // Ogni levetta passa dal centro: contano i fotogrammi disegnati, non i valori intermedi.
    const posizione = leva => leva?.style.match(/levetta-(\w+)/)[1];
    const passaggi = async (trova, fai) => {
        const visti = [posizione(trova())];
        const id = global.stage.connect('after-paint', () => {
            const ora = posizione(trova());
            if (ora && ora !== visti.at(-1))
                visti.push(ora);
        });
        fai();
        await pausa(700);
        global.stage.disconnect(id);
        return visti;
    };
    const levaDi = nome => tutti(scheda(nome), a => a.name === 'frentani-leva')[0];
    const disturbo = () => levaDi('Non disturbare');
    // Il profilo di prova e la Shell senza scheda grafica spengono le animazioni: qui servono.
    const aspetto = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
    const animazioni = si => {
        aspetto.set_boolean('enable-animations', si);
        St.Settings.get()[si ? 'uninhibit_animations' : 'inhibit_animations']();
        return pausa(200);
    };
    await animazioni(true);
    esito.animazioni = St.Settings.get().enable_animations;
    esito.passaggi = {
        scheda: await passaggi(disturbo, () => premi(disturbo().get_parent())),
        // L'interruttore tiene ferma la Shell più a lungo del passaggio.
        occupata: await passaggi(disturbo, () => {
            premi(disturbo().get_parent());
            GLib.usleep(250000);
        }),
    };
    await animazioni(false);

    // NetworkManager risponde dopo 1,4 s: la levetta aspetta al centro e non ripete
    // la richiesta. activate() è finto: il Wi-Fi vero non si tocca.
    const wifi = qs._network._wirelessToggle;
    let richieste = 0;
    wifi.activate = () => richieste++;
    const posto = () => posizione(levaDi('Wi-Fi'));
    premi(levaDi('Wi-Fi').get_parent());
    premi(levaDi('Wi-Fi').get_parent());
    await pausa(400);
    esito.wifiAttesa = [richieste, posto()];
    wifi.checked = false;
    await pausa(400);
    esito.wifiRisposta = posto();
    premi(levaDi('Wi-Fi').get_parent());
    esito.wifiDiNuovo = richieste;
    delete wifi.activate;
    wifi.checked = true;

    // Il dock di Ubuntu, anche se le preferenze copiate lo vogliono, qui non parte.
    const attive = 'enabled-extensions';
    const prima = global.settings.get_value(attive);
    global.settings.set_strv(attive, ['ubuntu-dock@ubuntu.com', 'ding@rastersoft.com']);
    esito.estensioni = Main.extensionManager._getEnabledExtensions();
    global.settings.set_value(attive, prima);

    // Lo stile scuro copre lo schermo con una foto: la levetta deve muoversi prima.
    const interfaccia = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
    const leva = () => {
        const trovati = {};
        const cerca = actor => {
            trovati[actor.name] = actor;
            actor.get_children().forEach(cerca);
        };
        cerca(scheda('Tema scuro'));
        return trovati['frentani-leva'].style.match(/levetta-(\w+)/)[1];
    };
    const scuro = () => interfaccia.get_string('color-scheme') === 'prefer-dark';
    premi(scheda('Tema scuro'));
    esito.scuroSubito = [leva() !== 'giu', scuro(), Main.layoutManager.screenTransition.visible];
    await pausa(1500);
    esito.scuroDopo = [leva(), scuro()];
    premi(scheda('Tema scuro'));
    await pausa(1500);
    esito.scuroTolto = [leva(), scuro()];

    premi(primo(Main.uiGroup, 'frentani-accensione'));
    await pausa(600);
    esito.spegni = testi('frentani-voce');
    await scatta(`${cartella}/spegni.png`);
    premi(primo(Main.uiGroup, 'frentani-indietro'));
    await pausa(400);
    premi(scheda('Rete'));
    await pausa(600);
    esito.rete = misura('frentani-sottomenu');
    qs.menu.close();
    await pausa(400);

    // Nelle pagine interne la riga viene rifatta: la levetta deve passare lo stesso dal centro.
    const indicatore = new QuickSettings.SystemIndicator();
    const interruttore = new QuickSettings.QuickMenuToggle({title: 'Prova', iconName: 'face-smile-symbolic'});
    interruttore.menu.addMenuItem(new PopupMenu.PopupSwitchMenuItem('Voce', false));
    indicatore.quickSettingsItems.push(interruttore);
    qs.addExternalIndicator(indicatore);
    await animazioni(true);
    qs.menu.open();
    await pausa(500);
    premi(scheda('Prova'));
    await pausa(500);
    const voce = () => tutti(Main.uiGroup, a => a.name === 'frentani-voce')[0];
    for (const quale of ['pagina', 'paginaSpenta'])
        esito.passaggi[quale] = await passaggi(() => tutti(voce(), a => a.name === 'frentani-leva')[0], () => premi(voce()));
    qs.menu.close();
    await animazioni(false);
    interruttore.destroy();
    indicatore.destroy();
    qs._volumeOutput.quickSettingsItems[0] = uscitaVera;
    await pausa(400);
    esito.chiuso = misura('frentani-pannello').length === 0 &&
        misura('frentani-sottomenu').length === 0;
    return esito;
}

function tutti(radice, filtro) {
    const trovati = [];
    const cerca = actor => {
        if (actor.mapped && filtro(actor))
            trovati.push(actor);
        actor.get_children().forEach(cerca);
    };
    cerca(radice);
    return trovati;
}

function rettangolo(actor) {
    const [x, y] = actor.get_transformed_position();
    return [x, y, actor.width, actor.height].map(Math.round);
}

const classe = nome => actor => actor.has_style_class_name?.(nome);

// Il menu Spegni com'è in Figma (con tutti i permessi, solo in apparenza) e la
// conferma di GNOME. Non si preme mai nessuna voce che agisce.
async function provaSpegnimento(cartella) {
    const sistema = SystemActions.getDefault();
    for (const nome of ['canSuspend', 'canRestart', 'canPowerOff', 'canLogout',
        'canSwitchUser', 'canLockScreen'])
        Object.defineProperty(sistema, nome, {configurable: true, get: () => true});
    const qs = Main.panel.statusArea.quickSettings;
    qs.menu.open();
    await pausa(600);
    primo(Main.uiGroup, 'frentani-accensione').emit('clicked', Clutter.BUTTON_PRIMARY);
    await pausa(600);
    const esito = {
        menu: rettangolo(primo(Main.uiGroup, 'frentani-sottomenu')),
        voci: tutti(Main.uiGroup, a => a.name === 'frentani-voce')
            .map(a => [a.accessible_name, ...rettangolo(a)]),
    };
    await scatta(`${cartella}/spegni-pieno.png`);
    qs.menu.close();
    await pausa(400);

    Main.endSessionDialog.OpenAsync([1, 0, 60, []], {
        return_value: () => {}, return_error_literal: () => {},
        get_connection: () => Gio.DBus.session, get_sender: () => Gio.DBus.session.unique_name,
    }).catch(logError);
    await pausa(1500);
    const [riquadro] = tutti(Main.uiGroup, classe('end-session-dialog'));
    esito.conferma = riquadro ? rettangolo(riquadro) : null;
    esito.titolo = Main.endSessionDialog._messageDialogContent.title;
    await scatta(`${cartella}/conferma.png`);
    esito.scritte = tutti(Main.uiGroup, classe('modal-dialog-button')).map(tasto => {
        const colore = tasto.get_theme_node().get_foreground_color();
        return [colore.red, colore.green, colore.blue];
    });
    esito.margine = tutti(riquadro, a => a instanceof St.Label && a.text === esito.titolo)
        .map(a => rettangolo(a)[0] + a.get_theme_node().get_padding(St.Side.LEFT) - esito.conferma[0]);
    Main.endSessionDialog.close();
    await pausa(600);
    return esito;
}

async function provaFinestrella(cartella) {
    const icona = nome => Gio.ThemedIcon.new(nome);
    const leggi = () => {
        const [riquadro] = tutti(Main.uiGroup, a => a.name === 'frentani-finestrella');
        const tacche = tutti(Main.uiGroup, a => a.name === 'frentani-tacca');
        const testo = nome => tutti(Main.uiGroup, a => a.name === nome)[0]?.text ?? null;
        return {
            riquadro: riquadro ? rettangolo(riquadro) : null,
            etichetta: testo('frentani-finestrella-etichetta'),
            valore: testo('frentani-finestrella-valore'),
            accese: tacche.filter(a => a.has_style_class_name('accesa')).length,
            rosse: tacche.filter(a => a.has_style_class_name('rossa')).length,
            tacche: tacche.length,
            angolo: tutti(Main.uiGroup, a => a.name === 'frentani-disco')[0]
                ?.rotation_angle_z ?? null,
            cornice: tutti(Main.uiGroup, a => a.name === 'frentani-manopola')[0]
                ?.rotation_angle_z ?? null,
        };
    };
    const mostra = async (nomeIcona, etichetta, livello, massimo) => {
        Main.osdWindowManager.showAll(icona(nomeIcona), etichetta, livello, massimo);
        await pausa(350);
        return leggi();
    };
    const esito = {};
    esito.volume = await mostra('audio-volume-high-symbolic', 'Casse', 0.7, 1);
    await scatta(`${cartella}/finestrella.png`);
    esito.oltre = await mostra('audio-volume-high-symbolic', 'Casse', 1.25, 1.5);
    esito.nessuna = await mostra('audio-volume-medium-symbolic', null, 0.5, 1);
    const uscita = Main.panel.statusArea.quickSettings._volumeOutput.quickSettingsItems[0];
    const vero = uscita._control;
    uscita._control = {get_default_sink: () => ({volume: 65536 * 0.7, get_description: () => 'Casse'})};
    esito.muto = await mostra('audio-volume-muted-symbolic', null, 0, 1);
    await scatta(`${cartella}/finestrella-muto.png`);
    uscita._control = vero;
    esito.microfono = await mostra('microphone-sensitivity-high-symbolic', null, 0.6, 1);
    esito.microfonoSpento = await mostra('microphone-sensitivity-muted-symbolic', null, 0.6, 1);
    await scatta(`${cartella}/finestrella-microfono.png`);
    esito.tastiera = await mostra('keyboard-brightness-symbolic', null, 0.5, 1);
    await scatta(`${cartella}/finestrella-tastiera.png`);
    esito.luce = await mostra('display-brightness-symbolic', null, 0.4, 1);
    esito.altro = await mostra('input-touchpad-symbolic', 'Touchpad spento', null, -1);
    await pausa(2200);
    esito.dopo = leggi().riquadro;
    return esito;
}

// Senza PipeWire il sistema non ha dispositivi: un Gvc finto, come in Figma.
export function gvcFinto() {
    const registro = [];
    const oggetto = extra => {
        const segnali = new Map();
        let numero = 0;
        return {
            connect(nome, fai) {
                segnali.set(++numero, [nome, fai]);
                return numero;
            },
            disconnect: id => segnali.delete(id),
            emit: nome => segnali.forEach(([n, fai]) => n === nome && fai()),
            ...extra,
        };
    };
    const flusso = (nome, volume, extra = {}) => oggetto({
        volume: Math.round(volume * 65536), is_muted: false, is_event_stream: false,
        get_name: () => nome, get_description: () => nome, get_application_id: () => null,
        get_gicon: () => null,
        get_channel_map: () => ({can_balance: () => true}),
        push_volume() {
            this.emit('notify::volume');
        },
        change_is_muted(muto) {
            this.is_muted = muto;
            registro.push(`muto ${nome} ${muto}`);
            this.emit('notify::is-muted');
        },
        ...extra,
    });
    const device = (id, descrizione, porta, icona = 'audio-card', origine = 'Scheda') => ({
        get_id: () => id, get_description: () => descrizione, get_origin: () => origine,
        get_icon_name: () => icona, port_name: porta,
    });
    const uscite = [device(1, 'Speaker', 'analog-output-speaker'),
        device(2, 'Headphones', 'analog-output-headphones'), device(3, 'HDMI', 'hdmi-output-0')];
    const ingressi = [device(11, 'Microfono', 'analog-input-mic', 'audio-input-microphone',
        'X100 Wireless Gaming Headset'),
        device(12, 'Line In', 'analog-input-linein'), device(13, 'HD Webcam', null, 'camera-web')];
    let uscita = uscite[0], ingresso = ingressi[0];
    const casse = flusso('uscita', 0.6), microfono = flusso('ingresso', 0.5);
    const app = [flusso('Musica', 0.7), flusso('Browser', 0.5), flusso('Chat', 0.8)];
    const eventi = flusso('eventi', 0.4, {is_event_stream: true});
    const control = oggetto({
        get_vol_max_norm: () => 65536,
        get_default_sink: () => casse,
        get_default_source: () => microfono,
        get_sink_inputs: () => app,
        get_event_sink_input: () => eventi,
        lookup_output_id: id => uscite.find(d => d.get_id() === id),
        lookup_input_id: id => ingressi.find(d => d.get_id() === id),
        lookup_device_from_stream: f => f === casse ? uscita : ingresso,
        change_output(d) {
            uscita = d;
            registro.push(`uscita ${d.get_id()}`);
            this.emit('active-output-update');
        },
        change_input(d) {
            ingresso = d;
            registro.push(`ingresso ${d.get_id()}`);
            this.emit('active-input-update');
        },
    });
    const elenco = dispositivi => ({
        _control: control, _deviceItems: new Map(dispositivi.map(d => [d.get_id(), null])),
        // La card Audio del pannello ascolta come l'uscita vera di GNOME.
        connect: () => 1, disconnect: () => {}, slider: {connect: () => 1, disconnect: () => {}},
        get visible() {
            return true;
        },
    });
    return {registro, casse, uscite: elenco(uscite), ingressi: elenco(ingressi)};
}

async function provaAudio(cartella) {
    const qs = Main.panel.statusArea.quickSettings;
    const finto = gvcFinto();
    const veri = [qs._volumeOutput.quickSettingsItems[0], qs._volumeInput.quickSettingsItems[0]];
    qs._volumeOutput.quickSettingsItems[0] = finto.uscite;
    qs._volumeInput.quickSettingsItems[0] = finto.ingressi;

    const mouse = puntatore();
    const uno = nome => tutti(Main.uiGroup, a => a.name === nome)[0];
    const premi = nome => uno(nome).emit('clicked', Clutter.BUTTON_PRIMARY);
    const testi = filtro => tutti(Main.uiGroup, filtro).map(a => a.text);
    const collegamenti = () => testi(a => a.has_style_class_name?.('frentani-collegamento'));
    const centro = actor => {
        const [x, y, l, h] = rettangolo(actor);
        return [x + l / 2, y + h / 2];
    };
    const dispositivi = () => tutti(Main.uiGroup, a => a.name === 'frentani-dispositivo');
    const apriScheda = nome => tutti(Main.uiGroup, a => a.name === 'frentani-scheda' && a.accessible_name === nome)[0]
        .emit('clicked', Clutter.BUTTON_PRIMARY);
    const esito = {};

    await mouse.muovi(900, 600);
    qs.menu.open();
    await pausa(600);
    apriScheda('Audio');
    await pausa(600);
    esito.pannello = rettangolo(uno('frentani-sottomenu'));
    esito.primaScheda = uno('frentani-linguetta-uscita').checked;
    esito.volume = rettangolo(uno('frentani-muto'));
    esito.percento = testi(a => a.has_style_class_name?.('frentani-percento'));
    await scatta(`${cartella}/audio-uscita.png`);

    // Muto, e girare la manopola lo toglie.
    premi('frentani-muto');
    await pausa(200);
    esito.muto = finto.casse.is_muted;
    uno('frentani-volume').grab_key_focus();
    await mouse.tasto(Clutter.KEY_Up);
    await pausa(300);
    esito.dopoFreccia = [finto.casse.is_muted, Math.round(finto.casse.volume / 655.36)];
    // PagSu, Inizio e Fine, poi un clic sul 5 della scala (in cima).
    esito.tasti = [];
    for (const tasto of [Clutter.KEY_Page_Up, Clutter.KEY_Home, Clutter.KEY_End]) {
        await mouse.tasto(tasto);
        esito.tasti.push(Math.round(finto.casse.volume / 655.36));
    }
    esito.accessibile = uno('frentani-volume').get_accessible().get_value?.()?.[0] ?? null;
    const [mx, my] = rettangolo(uno('frentani-sottomenu'));
    await mouse.muovi(mx + 201, my + 124);
    await mouse.clic();
    await pausa(200);
    esito.tasti.push(Math.round(finto.casse.volume / 655.36));
    esito.rotella = [uno('frentani-volume'), tutti(uno('frentani-volume'), a => a.name === 'frentani-disco')[0]]
        .map(a => a?.rotation_angle_z ?? null);
    finto.casse.volume = Math.round(0.65 * 65536);
    finto.casse.push_volume();

    // Il mixer non parte senza PipeWire: lo dice e torna Neutro.
    premi('frentani-preset-rock');
    await pausa(1500);
    esito.mixer = uno('frentani-mixer-testo')?.text;

    premi('frentani-linguetta-cavi');
    await pausa(400);
    esito.dispositivi = dispositivi().map(a => [a.accessible_name, ...rettangolo(a)]);
    esito.collegato = collegamenti();
    await scatta(`${cartella}/audio-cavi.png`);

    // Si muove solo la spina del dispositivo: il jack e le schede non spostano il cavo.
    const jack = () => {
        const [x, y] = rettangolo(uno('frentani-cavi-uscita'));
        return [x + 188, y + 156];
    };
    const spina = i => {
        const [x, y] = centro(dispositivi()[i]);
        return [x, y + 48];
    };
    const voci = finto.registro.length;
    await mouse.trascina(jack(), centro(dispositivi()[1]));
    await mouse.trascina(centro(dispositivi()[2]), jack());
    await mouse.muovi(...centro(dispositivi()[1]));
    await mouse.clic();
    await pausa(300);
    esito.fermi = [finto.registro.length - voci, ...collegamenti()];
    // Rilascio a vuoto: la spina torna dov'era.
    await mouse.trascina(spina(0), [jack()[0] + 160, jack()[1]]);
    await pausa(500);
    esito.aVuoto = finto.registro.length - voci;
    await mouse.trascina(spina(0), centro(dispositivi()[1]), () => scatta(`${cartella}/audio-in-mano.png`));
    await pausa(500);
    esito.spostato = [finto.registro.at(-1), collegamenti()[0]];
    // Da tastiera si sceglie il dispositivo: Invio sulla sua scheda.
    dispositivi()[2].grab_key_focus();
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(500);
    esito.daTastiera = [finto.registro.at(-1), collegamenti()[0]];
    // Un clic sulla spina la sfila: resta appoggiata accanto al jack, da lì si riprende.
    await mouse.muovi(...spina(2));
    await mouse.clic();
    await pausa(500);
    esito.staccato = [finto.casse.is_muted, collegamenti()[0]];
    await scatta(`${cartella}/audio-staccato.png`);
    await mouse.trascina([jack()[0] + 105, jack()[1] + 4], centro(dispositivi()[0]));
    await pausa(500);
    esito.ricollegato = [finto.casse.is_muted, collegamenti()[0]];

    premi('frentani-linguetta-app');
    await pausa(500);
    esito.app = tutti(Main.uiGroup, a => a.name === 'frentani-app')
        .map(a => [a.accessible_name, ...rettangolo(a)]);
    await scatta(`${cartella}/audio-app.png`);
    // Il Browser smette: la scheda resta 5 secondi, poi sparisce.
    const suonano = finto.uscite._control.get_sink_inputs();
    suonano.splice(1, 1);
    const nomiApp = () => tutti(Main.uiGroup, a => a.name === 'frentani-app').map(a => a.accessible_name);
    finto.uscite._control.emit('stream-removed');
    await mouse.muovi(300, 900);
    await pausa(1000);
    esito.appFinita = [nomiApp().includes('Browser')];
    await scatta(`${cartella}/audio-app-finita.png`);
    await pausa(5000);
    esito.appFinita.push(nomiApp().includes('Browser'));
    premi('frentani-indietro');
    await pausa(400);
    esito.indietro = !!uno('frentani-pannello');
    qs.menu.close();
    await pausa(400);
    [qs._volumeOutput.quickSettingsItems[0], qs._volumeInput.quickSettingsItems[0]] = veri;
    return esito;
}

// Lo stesso, in forma di piccolo attrezzo per le altre prove.
function puntatore() {
    const posto = Clutter.get_default_backend().get_default_seat();
    const topo = posto.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const tasti = posto.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    const ora = () => GLib.get_monotonic_time();
    const muovi = async (x, y) => {
        topo.notify_absolute_motion(ora(), x, y);
        await pausa(40);
    };
    const bottone = async (stato, quale = Clutter.BUTTON_PRIMARY) => {
        topo.notify_button(ora(), quale, stato);
        await pausa(80);
    };
    return {
        muovi,
        bottone,
        async clic(quale) {
            await bottone(Clutter.ButtonState.PRESSED, quale);
            await bottone(Clutter.ButtonState.RELEASED, quale);
        },
        async tasto(keyval) {
            tasti.notify_keyval(ora(), keyval, Clutter.KeyState.PRESSED);
            await pausa(60);
            tasti.notify_keyval(ora(), keyval, Clutter.KeyState.RELEASED);
            await pausa(60);
        },
        tieni(keyval, giu) {
            tasti.notify_keyval(ora(), keyval, giu ? Clutter.KeyState.PRESSED : Clutter.KeyState.RELEASED);
        },
        async scorciatoia(modificatore, keyval) {
            tasti.notify_keyval(ora(), modificatore, Clutter.KeyState.PRESSED);
            await pausa(60);
            await this.tasto(keyval);
            tasti.notify_keyval(ora(), modificatore, Clutter.KeyState.RELEASED);
            await pausa(60);
        },
        async trascina(da, a, primaDiLasciare = async () => {}) {
            await muovi(...da);
            await bottone(Clutter.ButtonState.PRESSED);
            for (let i = 1; i <= 25; i++)
                await muovi(da[0] + (a[0] - da[0]) * i / 25, da[1] + (a[1] - da[1]) * i / 25);
            await pausa(150);
            await primaDiLasciare();
            await bottone(Clutter.ButtonState.RELEASED);
        },
    };
}

async function provaNotifiche(cartella) {
    const mouse = puntatore();
    await mouse.muovi(900, 900);
    const impostazioni = new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'});
    const uno = nome => tutti(Main.uiGroup, a => a.name === nome)[0];
    const manda = (titolo, icona, avviso, testo) => {
        const sorgente = new MessageTray.Source({title: titolo, iconName: icona});
        Main.messageTray.add(sorgente);
        sorgente.addNotification(new MessageTray.Notification(
            {source: sorgente, title: avviso, body: testo}));
        return sorgente;
    };
    const esito = {};
    const sorgenti = [
        manda('Schermata', 'camera-photo-symbolic', 'Schermata catturata', 'Salvata in Immagini/Schermate.'),
        manda('Software', 'system-software-install-symbolic', 'Aggiornamenti pronti', '7 aggiornamenti si installano al riavvio.'),
        manda('Chat', 'user-available-symbolic', 'Nino Carabba', '<script>x</script> ' + 'lungo '.repeat(400)),
    ];
    await pausa(700);
    const [banner] = tutti(Main.uiGroup, classe('notification-banner'));
    esito.avviso = banner ? rettangolo(banner) : null;
    await scatta(`${cartella}/avviso.png`);

    const orologio = Main.panel.statusArea.dateMenu;
    orologio.menu.open();
    await pausa(900);
    esito.pannello = rettangolo(orologio.menu.box);
    esito.nuove = uno('frentani-nuove').text;
    esito.avvisi = tutti(orologio.menu.box, classe('message')).map(rettangolo);
    esito.data = [orologio._date._dayLabel.text, orologio._date._dateLabel.text];
    esito.mese = orologio._calendar._monthLabel.text;
    esito.iniziali = tutti(orologio._calendar, classe('calendar-day-heading'))
        .sort((a, b) => rettangolo(a)[0] - rettangolo(b)[0]).map(a => a.text);
    esito.giorni = tutti(orologio._calendar, classe('calendar-day'))
        .map(a => [a.label, ...rettangolo(a).slice(0, 1), rettangolo(a)[1], rettangolo(a)[2]]);
    await scatta(`${cartella}/notifiche.png`);
    uno('frentani-disturbo').emit('clicked', Clutter.BUTTON_PRIMARY);
    await pausa(300);
    esito.disturbo = impostazioni.get_boolean('show-banners');
    uno('frentani-disturbo').emit('clicked', Clutter.BUTTON_PRIMARY);
    orologio._messageList._clearButton.emit('clicked', Clutter.BUTTON_PRIMARY);
    await pausa(1500);
    esito.dopoCancella = tutti(orologio.menu.box, classe('message')).length;
    await scatta(`${cartella}/notifiche-vuoto.png`);
    orologio.menu.close();
    Main.messageTray.getSources().forEach(s => sorgenti.includes(s) && s.destroy());
    await pausa(500);
    return esito;
}

async function provaAttivita(cartella) {
    const uno = nome => Main.layoutManager.overviewGroup.get_children().find(a => a.name === nome);
    const controlli = Main.overview._overview.controls;
    const leggi = () => ({
        velo: Main.layoutManager.overviewGroup.style,
        cerca: rettangolo(controlli._searchEntry),
        tutte: uno('frentani-tutte').visible ? rettangolo(uno('frentani-tutte')) : null,
    });
    const esito = {};
    await puntatore().muovi(900, 500);
    Main.overview.show();
    await pausa(1500);
    esito.attivita = leggi();
    await scatta(`${cartella}/attivita.png`);
    uno('frentani-tutte').emit('clicked', Clutter.BUTTON_PRIMARY);
    await pausa(1500);
    esito.griglia = leggi();
    const app = controlli._appDisplay;
    esito.celle = app._grid.get_children().slice(0, 24).map(rettangolo);
    esito.perPagina = [app._grid.layout_manager.columns_per_page, app._grid.layout_manager.rows_per_page];
    esito.pagine = app._pageIndicators.get_children()
        .map(a => a.has_style_class_name('frentani-attuale'));
    await scatta(`${cartella}/griglia.png`);
    Main.overview.hide();
    await pausa(1200);
    controlli._searchEntry.set_text('');
    return esito;
}

async function provaCambio(cartella) {
    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    app.activate();
    await pausa(2500);
    const scambio = new AltTab.AppSwitcherPopup();
    const mostrato = scambio.show(false, 'switch-applications', 0);
    await pausa(900);
    const lista = tutti(Main.uiGroup, classe('switcher-list'))[0];
    const esito = {
        mostrato,
        lista: lista ? rettangolo(lista) : null,
        caselle: tutti(Main.uiGroup, classe('item-box')).map(rettangolo),
    };
    await scatta(`${cartella}/cambio.png`);
    scambio.destroy();
    await pausa(300);
    return esito;
}

async function provaScrivania(cartella) {
    const posto = `${GLib.get_home_dir()}/Desktop`;
    GLib.mkdir_with_parents(`${posto}/Progetti`, 0o755);
    for (const nome of ['Relazione.pdf', 'Appunti.txt', 'Schizzo.png'])
        GLib.file_set_contents(`${posto}/${nome}`, 'prova');
    await pausa(3500);
    const mouse = puntatore();
    await mouse.muovi(900, 500);
    await pausa(300);
    await scatta(`${cartella}/scrivania.png`);
    await mouse.muovi(92, 212);
    await pausa(200);
    await mouse.clic();
    await mouse.muovi(900, 500);
    await pausa(700);
    await scatta(`${cartella}/scrivania-scelta.png`);
    await mouse.muovi(600, 300);
    await pausa(200);
    await mouse.clic(Clutter.BUTTON_SECONDARY);
    await pausa(1200);
    const menu = global.get_window_actors().map(a => a.meta_window)
        .filter(f => [Meta.WindowType.POPUP_MENU, Meta.WindowType.DROPDOWN_MENU,
            Meta.WindowType.MENU, Meta.WindowType.OVERRIDE_OTHER].includes(f.window_type));
    const esito = {menu: menu.map(f => {
        const r = f.get_frame_rect();
        return [r.x, r.y, r.width, r.height];
    })};
    await scatta(`${cartella}/scrivania-menu.png`);
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(500);
    return esito;
}

async function provaAffianca(cartella) {
    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    Main.overview.hide();
    for (let quante = 1; quante <= 3; quante++) {
        if (quante === 1)
            app.activate();
        else
            app.open_new_window(-1);
        for (let i = 0; i < 40 && app.get_windows().length < quante; i++)
            await pausa(200);
    }
    await pausa(800);
    const mouse = puntatore();
    const rett = f => {
        const r = f.get_frame_rect();
        return [r.x, r.y, r.width, r.height];
    };
    const trova = nome => primo(global.stage, nome);
    const esito = {};
    const finestra = app.get_windows()[0];
    finestra.activate(global.get_current_time());
    await pausa(400);

    // Super+T: riquadro con le altre finestre e le posizioni.
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_t);
    await pausa(500);
    const pannello = trova('frentani-affianca');
    esito.pannello = pannello ? rettangolo(pannello) : null;
    esito.finestre = trova('frentani-affianca-finestre')?.get_n_children() ?? 0;
    await scatta(`${cartella}/affianca.png`);
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(500);
    esito.chiusoConEsc = !trova('frentani-affianca');

    // Super+Sinistra: metà schermo, poi l'assistente per l'altra metà.
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_Left);
    await pausa(1200);
    esito.sinistra = rett(finestra);
    const assistente = trova('frentani-assistente');
    esito.assistente = assistente ? rettangolo(assistente) : null;
    esito.carte = trova('frentani-assistente-carte')?.get_children().map(rettangolo) ?? [];
    await scatta(`${cartella}/assistente.png`);
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(1200);
    esito.assistenteChiuso = !trova('frentani-assistente');
    const altra = global.display.focus_window;
    esito.destra = rett(altra);

    // Trascinando il bordo si ridimensionano entrambe e compare la maniglia.
    await mouse.trascina([958, 500], [1190, 500], async () => {
        await pausa(400);
        const maniglia = trova('frentani-maniglia');
        esito.maniglia = maniglia ? rettangolo(maniglia) : null;
        esito.percentuale = trova('frentani-maniglia-testo')?.text ?? null;
        await scatta(`${cartella}/maniglia.png`);
    });
    await pausa(600);
    esito.manigliaVia = !trova('frentani-maniglia');
    esito.dopo = [rett(finestra), rett(altra)];

    // Super+T e Invio: la finestra attiva a sinistra, quella scelta accanto.
    const terza = app.get_windows().find(f => f !== finestra && f !== altra);
    terza.activate(global.get_current_time());
    await pausa(400);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_t);
    await pausa(500);
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(1200);
    esito.coppia = [rett(terza), rett(global.display.focus_window)];
    esito.sceltaDavanti = global.display.focus_window !== terza;

    // Una sola finestra: messaggio e Mostra applicazioni.
    app.get_windows().filter(f => f !== finestra).forEach(f => f.delete(global.get_current_time()));
    await pausa(1200);
    finestra.activate(global.get_current_time());
    await pausa(300);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_t);
    await pausa(500);
    esito.vuoto = trova('frentani-affianca') ? rettangolo(trova('frentani-affianca')) : null;
    await scatta(`${cartella}/affianca-vuoto.png`);
    // Quattro passi con le frecce: Sinistra, Destra, Alto sx, Alto dx.
    for (let i = 0; i < 4; i++)
        await mouse.tasto(Clutter.KEY_Right);
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(1000);
    esito.altoDestra = rett(finestra);
    return esito;
}

async function provaMenu(cartella) {
    Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop')
        .get_windows().forEach(f => f.delete(global.get_current_time()));
    await pausa(1500);
    const menu = Main.layoutManager._bgManagers[0].backgroundActor._backgroundMenu;
    Main.layoutManager.setDummyCursorGeometry(600, 400, 0, 0);
    menu.sourceActor = Main.layoutManager.dummyCursor;
    menu._boxPointer.setPosition(Main.layoutManager.dummyCursor, 0);
    menu.open();
    await pausa(700);
    const esito = {riquadro: rettangolo(menu.box)};
    await scatta(`${cartella}/menu.png`);
    menu.close();
    await pausa(400);
    return esito;
}

async function provaGiradischi(cartella) {
    const qui = Gio.File.new_for_uri(import.meta.url).get_parent();
    const radice = GLib.getenv('FRENTANI_RADICE');
    const lancia = (argomenti, extra = {}) => {
        const avvio = new Gio.SubprocessLauncher({flags: Gio.SubprocessFlags.NONE});
        for (const [chiave, valore] of Object.entries(extra))
            avvio.setenv(chiave, valore, true);
        return avvio.spawnv(argomenti);
    };
    const registro = `${cartella}/lettore.txt`;
    const lettore = lancia(['python3', `${radice}/prove/finto_lettore.py`, registro]);
    await pausa(800);
    const app = lancia(['python3', '-m', 'giradischi'], {
        PYTHONPATH: `${radice}/apps`,
        WAYLAND_DISPLAY: GLib.getenv('WAYLAND_DISPLAY') ?? 'wayland-0',
        GDK_BACKEND: 'wayland',
    });
    const finestra = () => global.get_window_actors().map(a => a.meta_window)
        .find(f => f.title?.startsWith('Giradischi'));
    for (let i = 0; i < 40 && !finestra(); i++)
        await pausa(200);
    const esito = {aperta: Boolean(finestra())};
    if (esito.aperta) {
        const f = finestra();
        // Appena nata non ha ancora un posto: spostarla prima non vale.
        await pausa(600);
        const nata = f.get_frame_rect();
        esito.nata = [nata.x, nata.y];
        f.move_frame(true, 672, 150);
        f.activate(global.get_current_time());
        await pausa(2000);
        const r = f.get_frame_rect();
        esito.riquadro = [r.x, r.y, r.width, r.height];
        await scatta(`${cartella}/giradischi.png`);
        const mouse = puntatore();
        await mouse.muovi(r.x + 200, r.y + 500);
        await pausa(300);
        await mouse.muovi(r.x + 206, r.y + 502);
        await pausa(300);
        await mouse.clic();
        await pausa(600);
        await scatta(`${cartella}/giradischi-pausa.png`);
        await mouse.muovi(r.x + 530, r.y + 170);
        await mouse.clic();
        await pausa(400);
        await mouse.muovi(r.x + 508, r.y + 23);
        await mouse.clic();
        await pausa(1500);
        const piccola = finestra().get_frame_rect();
        esito.piccola = [piccola.x, piccola.y, piccola.width, piccola.height];
        await scatta(`${cartella}/giradischi-piccolo.png`);
    }
    app.force_exit();
    lettore.force_exit();
    await pausa(800);
    const [, byte] = GLib.file_get_contents(registro);
    esito.comandi = new TextDecoder().decode(byte).split('\n').filter(r => r);
    return esito;
}

async function provaEsegui(cartella) {
    Main.openRunDialog();
    await pausa(900);
    const [riquadro] = tutti(Main.layoutManager.modalDialogGroup ?? Main.uiGroup,
        classe('modal-dialog'));
    const esito = {riquadro: riquadro ? rettangolo(riquadro) : null};
    await scatta(`${cartella}/esegui.png`);
    Main.runDialog?.close();
    await puntatore().tasto(Clutter.KEY_Escape);
    await pausa(600);
    return esito;
}

async function provaBlocco(cartella) {
    const esito = {schermo: Boolean(Main.screenShield)};
    if (!Main.screenShield)
        return esito;
    Main.screenShield.lock(false);
    await pausa(2500);
    Main.screenShield._shortLightbox.lightOff();
    const uno = nome => tutti(Main.layoutManager.screenShieldGroup, classe(nome))[0];
    const misura = nome => (uno(nome) ? rettangolo(uno(nome)) : null);
    esito.velo = misura('frentani-velo-blocco');
    esito.ora = misura('unlock-dialog-clock-time');
    esito.data = misura('unlock-dialog-clock-date');
    await scatta(`${cartella}/blocco.png`);
    Main.screenShield._dialog?._showPrompt();
    await pausa(1500);
    esito.password = misura('login-dialog-prompt-entry');
    esito.nome = misura('user-widget-label');
    await scatta(`${cartella}/sblocco.png`);
    Main.screenShield.deactivate(false);
    await pausa(800);
    return esito;
}

// Puntatore e tastiera virtuali: gli eventi passano per la Shell come quelli veri.
async function provaFinestre() {
    const posto = Clutter.get_default_backend().get_default_seat();
    const topo = posto.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const tasti = posto.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    const ora = () => GLib.get_monotonic_time();
    const vai = async (x, y) => {
        topo.notify_absolute_motion(ora(), x, y);
        await pausa(80);
    };
    const clic = async (pulsante = Clutter.BUTTON_PRIMARY) => {
        topo.notify_button(ora(), pulsante, Clutter.ButtonState.PRESSED);
        await pausa(50);
        topo.notify_button(ora(), pulsante, Clutter.ButtonState.RELEASED);
        await pausa(1500);
    };
    const rotella = async () => {
        topo.notify_discrete_scroll(ora(), Clutter.ScrollDirection.DOWN,
            Clutter.ScrollSource.WHEEL);
        await pausa(600);
    };
    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    const nome = () => {
        const etichetta = primo(Main.uiGroup, 'frentani-dock-nome');
        return etichetta?.visible ? etichetta.text : null;
    };
    const guarda = () => {
        const attori = {};
        raccogli(global.stage, attori);
        return {
            finestre: app.get_windows().length,
            davanti: app.get_windows().includes(global.display.focus_window),
            titolo: global.display.focus_window?.title ?? null,
            linea: attori['frentani-dock-linea'] !== undefined,
            segni: (attori['frentani-trattino'] ?? []).map(a => [...a.geometria.slice(2),
                a.attiva ? 'attiva' : '']),
        };
    };
    const esito = {};

    Main.overview.hide();
    await pausa(800);
    const [ferma, fermaY] = primo(global.stage, 'frentani-dock-campo').get_children()
        .find(a => a.name === 'frentani-dock-app').get_transformed_position();
    await vai(ferma + 28, fermaY + 25);
    const subito = nome();
    await pausa(500);
    const dopo = nome();
    await vai(900, 500);
    esito.nome = {subito, dopo, uscito: nome()};

    app.activate();
    await pausa(2500);
    esito.una = guarda();
    const campo = primo(global.stage, 'frentani-dock-campo');
    const tasto = campo.get_children().filter(a => a.name === 'frentani-dock-app').at(-1);
    const [x, y] = tasto.get_transformed_position();
    await vai(x + 28, y + 28);
    await clic();
    esito.ridotta = guarda();
    await clic();
    esito.riportata = guarda();
    // Il dock si è ricentrato: rileggiamo dove sta l'icona.
    const sopra = async () => {
        const [a, b] = tasto.get_transformed_position();
        await vai(a + 28, b + 28);
    };
    await sopra();
    await clic(Clutter.BUTTON_MIDDLE);
    esito.centrale = guarda();
    tasti.notify_keyval(ora(), Clutter.KEY_Control_L, Clutter.KeyState.PRESSED);
    await sopra();
    await clic();
    tasti.notify_keyval(ora(), Clutter.KEY_Control_L, Clutter.KeyState.RELEASED);
    await pausa(300);
    esito.ctrl = guarda();
    for (const n of [1, 2, 3]) {
        await sopra();
        await rotella();
        esito[`rotella${n}`] = guarda();
    }
    await sopra();
    await pausa(600);
    await scatta(`${GLib.getenv('FRENTANI_SONDA')}/finestre.png`);
    await vai(900, 500);

    const preferite = () => global.settings.get_strv('favorite-apps')
        .map(id => id.replace('frentani-prova-', '').replace('.desktop', ''));
    const centro = i => {
        const icona = campo.get_children().filter(a => a.name === 'frentani-dock-app')
            .sort((a, b) => a.x - b.x)[i];
        const [a, b] = icona.get_transformed_position();
        return [a + 28, b + 28];
    };
    const trascina = async (da, a) => {
        await vai(...da);
        topo.notify_button(ora(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.PRESSED);
        await pausa(100);
        for (let i = 1; i <= 40; i++) {
            await vai(da[0] + (a[0] - da[0]) * i / 40, da[1] + (a[1] - da[1]) * i / 40);
        }
        await pausa(200);
        topo.notify_button(ora(), Clutter.BUTTON_PRIMARY, Clutter.ButtonState.RELEASED);
        await pausa(1200);
    };
    // La prima icona dopo la terza.
    let [a, b] = centro(2);
    await trascina(centro(0), [a + 30, b]);
    esito.riordinate = preferite();
    // La prima fuori dal dock, sulla scrivania.
    await trascina(centro(0), [400, 400]);
    esito.tolta = preferite();
    // L'app aperta, non preferita, portata in testa.
    [a, b] = centro(preferite().length);
    const [primaX, primaY] = centro(0);
    await trascina([a, b], [primaX - 30, primaY]);
    esito.aggiunta = preferite();

    // Le opzioni di "Ubuntu Desktop" in Impostazioni.
    const opzioni = new Gio.Settings({schema_id: 'org.gnome.shell.extensions.dash-to-dock'});
    const imposta = async valori => {
        for (const [chiave, valore] of Object.entries(valori)) {
            if (valore === null)
                opzioni.reset(chiave);
            else
                opzioni.set_value(chiave, new GLib.Variant(
                    {boolean: 'b', number: 'i', string: 's'}[typeof valore], valore));
        }
        await pausa(900);
    };
    const dock = () => {
        const attori = {};
        raccogli(global.stage, attori);
        const area = Main.layoutManager.getWorkAreaForMonitor(0);
        return {
            campo: attori['frentani-dock-campo']?.[0].geometria ?? null,
            area: [area.x, area.y, area.width, area.height],
            cestino: (attori['frentani-dock-cestino'] ?? []).length,
        };
    };
    Main.activateWindow(app.get_windows()[0]);
    await imposta({'dock-position': 'LEFT'});
    esito.sinistra = dock();
    await imposta({'show-mounts': true, 'show-trash': true});
    await scatta(`${GLib.getenv('FRENTANI_SONDA')}/sinistra.png`);
    await imposta({'show-mounts': null, 'show-trash': null});
    await imposta({'dock-position': null, 'dash-max-icon-size': 48});
    esito.piccolo = dock();
    await imposta({'dash-max-icon-size': 56, 'extend-height': true});
    esito.pannello = dock();
    await scatta(`${GLib.getenv('FRENTANI_SONDA')}/pannello.png`);
    await imposta({'extend-height': null, 'show-trash': true});
    esito.cestino = dock();
    await vai(900, 500);
    await imposta({'show-trash': null, 'intellihide': false, 'dock-fixed': false});
    esito.nascosto = dock();
    await vai(960, 1079);
    await pausa(300);
    esito.rivelato = dock();
    await vai(900, 500);
    await pausa(800);
    esito.richiuso = dock();
    await imposta({'intellihide': true});
    esito.libero = dock();
    app.get_windows()[0].maximize();
    await pausa(900);
    esito.coperto = dock();
    app.get_windows()[0].unmaximize();
    await imposta({'intellihide': null, 'dock-fixed': null});

    // Un'app comunica avvisi non letti e avanzamento.
    const lancia = valori => Gio.DBus.session.emit_signal(null, '/com/canonical/unity/launcherentry/1',
        'com.canonical.Unity.LauncherEntry', 'Update', new GLib.Variant('(sa{sv})',
            ['application://frentani-prova-posta.desktop', valori]));
    const avvisi = () => {
        const attori = {};
        raccogli(global.stage, attori);
        const etichetta = primo(global.stage, 'frentani-dock-numero');
        return {
            numero: etichetta?.mapped ? etichetta.text : null,
            barra: attori['frentani-dock-avanzamento']?.[0].geometria[2] ?? null,
        };
    };
    lancia({
        count: new GLib.Variant('x', 7), 'count-visible': new GLib.Variant('b', true),
        progress: new GLib.Variant('d', 0.5), 'progress-visible': new GLib.Variant('b', true),
    });
    await pausa(600);
    esito.avvisi = avvisi();
    await scatta(`${GLib.getenv('FRENTANI_SONDA')}/avvisi.png`);
    lancia({'count-visible': new GLib.Variant('b', false),
        'progress-visible': new GLib.Variant('b', false)});
    await pausa(600);
    esito.avvisiSpenti = avvisi();
    return esito;
}

// Nella versione a finestra: audio e app veri, comandati dal puntatore. Non cambia
// volume né dispositivi, che sono quelli dell'utente.
async function provaVero(cartella) {
    const qs = Main.panel.statusArea.quickSettings;
    const mouse = puntatore();
    const {width, height} = Main.layoutManager.primaryMonitor;
    const esito = {schermo: [width, height]};
    // Il tempo più lungo in cui la Shell non risponde, per ogni passo.
    let prima = GLib.get_monotonic_time(), fermo = 0;
    GLib.timeout_add(GLib.PRIORITY_HIGH, 10, () => {
        const ora = GLib.get_monotonic_time();
        fermo = Math.max(fermo, (ora - prima) / 1000);
        prima = ora;
        return GLib.SOURCE_CONTINUE;
    });
    const passo = async (nome, fai) => {
        fermo = 0;
        await fai();
        await pausa(900);
        const attori = {};
        raccogli(Main.uiGroup, attori);
        esito[nome] = {fermo: Math.round(fermo),
            pannello: attori['frentani-pannello']?.[0].geometria,
            sottomenu: attori['frentani-sottomenu']?.[0].geometria};
        await scatta(`${cartella}/vero-${nome}.png`);
    };
    const tocca = nome => {
        const actor = primo(Main.uiGroup, nome) ??
            tutti(Main.uiGroup, a => a.name === 'frentani-scheda' && a.accessible_name === nome)[0];
        const [x, y] = actor.get_transformed_position();
        return mouse.muovi(x + actor.width / 2, y + actor.height / 2)
            .then(() => pausa(250)).then(() => mouse.clic());
    };
    await passo('griglia', async () => {
        await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_a);
        await pausa(800);
    });
    await passo('scrivania', () => Main.overview.hide());
    await passo('controllo', () => qs.menu.open());
    await passo('audio', () => tocca('Audio'));
    if (esito.audio.sottomenu) {
        await passo('cavi', () => tocca('frentani-linguetta-cavi'));
        await passo('app', () => tocca('frentani-linguetta-app'));
        await passo('uscita', () => tocca('frentani-linguetta-uscita'));
    }
    await passo('chiuso', () => qs.menu.close());
    return esito;
}

const finestre = () => global.get_window_actors().map(a => a.meta_window)
    .filter(f => f.window_type === Meta.WindowType.NORMAL && f.title !== null);

// Apre un'app come fa il dock e aspetta la sua finestra.
async function apriApp(id) {
    const app = Shell.AppSystem.get_default().lookup_app(`${id}.desktop`);
    if (!app)
        return null;
    app.activate();
    for (let i = 0; i < 50 && !app.get_windows().length; i++)
        await pausa(200);
    await pausa(1500);
    return app.get_windows()[0] ?? null;
}

// Giradischi con un lettore finto: due foto a distanza, tutto deve essersi mosso.
async function provaVeroGiradischi(cartella) {
    Main.overview.hide();
    const avvio = new Gio.SubprocessLauncher({flags: Gio.SubprocessFlags.NONE});
    const lettore = avvio.spawnv(['python3', `${GLib.getenv('FRENTANI_RADICE')}/prove/finto_lettore.py`,
        `${cartella}/lettore.txt`]);
    await pausa(700);
    Shell.AppSystem.get_default().lookup_app('org.frentani.Giradischi.desktop').activate();
    const finestra = () => finestre().find(f => f.title.startsWith('Giradischi'));
    for (let i = 0; i < 80 && !finestra(); i++)
        await pausa(100);
    finestra()?.move_frame(true, 200, 60);
    for (const n of [1, 2, 3]) {
        await pausa(n === 1 ? 250 : 900);
        await scatta(`${cartella}/vero-giradischi${n}.png`);
    }
    finestra()?.delete(global.get_current_time());
    lettore.force_exit();
    return {aperta: true};
}

// Le app vere, una alla volta, da confrontare con Figma.
// Le nostre app aperte come farebbe l'utente: dal menu, da una cartella, dalle voci di GNOME.
async function provaApp(cartella) {
    const esito = {};
    const guarda = async (nome, parte) => {
        parte();
        const finestra = () => finestre().find(f => f.get_wm_class()?.match(/^org\.frentani\.(?!Prova)/));
        for (let i = 0; i < 80 && !finestra(); i++)
            await pausa(100);
        await pausa(1500);
        const f = finestra();
        const app = f && Shell.WindowTracker.get_default().get_window_app(f);
        esito[nome] = f ? [f.get_wm_class(), app?.get_id(), app?.get_name()] : null;
        await scatta(`${cartella}/app-${nome}.png`);
        f?.delete(global.get_current_time());
        for (let i = 0; i < 30 && finestra(); i++)
            await pausa(100);
        await pausa(500);
    };
    const voce = id => () => Shell.AppSystem.get_default().lookup_app(`${id}.desktop`).activate();
    await guarda('file', voce('org.frentani.File'));
    await guarda('risorse', voce('org.frentani.Risorse'));
    await guarda('impostazioni', voce('org.frentani.Impostazioni'));
    await guarda('audio', voce('gnome-sound-panel'));
    const casa = Gio.File.new_for_path(GLib.get_home_dir());
    await guarda('cartella', () => Gio.AppInfo.launch_default_for_uri(casa.get_uri(), null));

    // "Identifica" negli Schermi: la Shell ascolta anche le nostre Impostazioni.
    const chiama = nome => new Promise(fatto => {
        const chiede = Gio.Subprocess.new(['python3', '-c', `
from gi.repository import Gio, GLib
b = Gio.bus_get_sync(Gio.BusType.SESSION)
b.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName',
            GLib.Variant('(su)', ('${nome}', 0)), None, 0, -1)
b.call_sync('org.gnome.Shell', '/org/gnome/Shell', 'org.gnome.Shell', 'ShowMonitorLabels',
            GLib.Variant('(a{sv})', ({},)), None, 0, -1)
`], Gio.SubprocessFlags.STDERR_SILENCE);
        chiede.wait_async(null, () => fatto(chiede.get_successful()));
    });
    esito.identifica = [await chiama('org.frentani.Impostazioni'), await chiama('org.frentani.Altro')];
    return esito;
}

async function provaVeroApp(cartella) {
    Main.overview.hide();
    const esito = {};
    for (const id of GLib.getenv('FRENTANI_APP').split(',')) {
        const finestra = await apriApp(id);
        const r = finestra?.get_frame_rect();
        esito[id] = r ? [r.x, r.y, r.width, r.height, finestra.get_wm_class()] : null;
        await scatta(`${cartella}/app-${id}.png`);
        finestra?.delete(global.get_current_time());
        await pausa(700);
    }
    return esito;
}

export async function avvia() {
    fingiAppInBackground();
    try {
        await avviata();
        // Senza schermo non c'è audio: accendiamo a mano l'indicatore del volume.
        const volume = Main.panel.statusArea.quickSettings._volumeOutput._indicator;
        volume.icon_name = 'audio-volume-high-symbolic';
        volume.visible = true;
        await pausa(300);
        await fine();
    } catch (errore) {
        // Senza stato.json la prova fallisce subito, con l'errore nel registro.
        logError(errore);
        global.context.terminate();
    }
}

export {avviata, centro, classe, finche, finestre, geometria, giraProve, pausa, primo, puntatore, raccogli, rettangolo,
    scatta, tutti};
