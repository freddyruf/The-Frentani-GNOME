// Solo per le prove di test_shell_scrivania.py: aggiunta in coda a main.js, mai nel programma.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import NM from 'gi://NM';
import PolkitAgent from 'gi://PolkitAgent';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {CloseDialog} from '../closeDialog.js';
import {InhibitShortcutsDialog} from '../inhibitShortcutsDialog.js';
import * as KbdA11yDialog from '../kbdA11yDialog.js';
import * as Main from '../main.js';
import * as ModalDialog from '../modalDialog.js';
import {luoghi} from '../frentani/luoghi.js';
import {ShellMountOperation} from '../shellMountOperation.js';
import {SwitchMonitorPopup} from '../switchMonitor.js';
import {WelcomeDialog} from '../welcomeDialog.js';
import {classe, fingiAppInBackground, finestre, pausa, puntatore, rettangolo, tutti} from './sonda.js';

const cartella = GLib.getenv('FRENTANI_SONDA');
const posto = `${GLib.get_home_dir()}/Desktop`;
const mouse = {};

async function scatta(nome) {
    const flusso = Gio.File.new_for_path(`${cartella}/${nome}.png`)
        .replace(null, false, Gio.FileCreateFlags.NONE, null);
    await new Shell.Screenshot().screenshot(false, flusso);
    flusso.close(null);
}

async function finche(vero, volte = 60) {
    for (let i = 0; i < volte && !vero(); i++)
        await pausa(100);
    return vero();
}

const testi = radice => tutti(radice, a => a instanceof St.Label && a.mapped).map(a => a.text);
const centro = actor => {
    const [x, y, l, a] = rettangolo(actor);
    return [x + l / 2, y + a / 2];
};
const messaggio = () => tutti(Main.uiGroup, a => a.name === 'frentani-messaggio')[0];
const cE = nome => GLib.file_test(`${posto}/${nome}`, GLib.FileTest.EXISTS);
// Le finestrelle di ding: menu e riquadri.
const POPUP = [Meta.WindowType.POPUP_MENU, Meta.WindowType.DROPDOWN_MENU, Meta.WindowType.MENU,
    Meta.WindowType.OVERRIDE_OTHER];
const finestrelle = () => global.get_window_actors().map(a => a.meta_window)
    .filter(f => POPUP.includes(f.window_type)).map(f => [...(r => [r.x, r.y, r.width, r.height])(f.get_frame_rect())]);
const dialogo = () => finestre().find(f => f.wm_class === 'org.frentani.File');

// Le icone stanno in ordine nella prima colonna: celle da 116 da (40, 56).
const icona = n => [92, 100 + 116 * n];

async function menuDi(n, nome, righe) {
    await mouse.muovi(...icona(n));
    await pausa(150);
    await mouse.clic(Clutter.BUTTON_SECONDARY);
    await pausa(900);
    await scatta(nome);
    const menu = finestrelle();
    if (righe) {
        for (let i = 0; i < righe; i++)
            await mouse.tasto(Clutter.KEY_Down);
        await mouse.tasto(Clutter.KEY_Return);
    } else {
        await mouse.tasto(Clutter.KEY_Escape);
    }
    await pausa(500);
    return menu;
}

async function preparaScrivania() {
    // Uno alla volta: ding li mette in fila come arrivano.
    GLib.mkdir_with_parents(`${posto}/Progetti`, 0o755);
    for (const nome of ['Appunti.txt', 'Relazione.pdf', 'Schizzo.png']) {
        await pausa(1000);
        GLib.file_set_contents(`${posto}/${nome}`, 'prova');
    }
    await pausa(4000);
}

async function provaMenu() {
    const esito = {};
    await preparaScrivania();
    await scatta('icone');
    for (let n = 0; n < 5; n++)
        esito[`menu${n}`] = await menuDi(n, `menu${n}`);
    await mouse.muovi(700, 300);
    await mouse.clic();
    await mouse.clic(Clutter.BUTTON_SECONDARY);
    await pausa(900);
    esito.sfondo = finestrelle();
    await scatta('menu-sfondo');
    // Ordina icone è la seconda voce accesa dopo le quattro rapide.
    await mouse.muovi(790, 433);
    await pausa(700);
    await scatta('menu-ordina');
    await mouse.muovi(790, 467);
    await pausa(700);
    await scatta('menu-dimensione');
    await mouse.tasto(Clutter.KEY_Escape);
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(300);
    await mouse.scorciatoia(Clutter.KEY_Control_L, Clutter.KEY_a);
    await pausa(300);
    esito.molti = await menuDi(2, 'menu-molti');
    return esito;
}

const quale = n => ['Progetti', 'Appunti.txt', 'Relazione.pdf', 'Schizzo.png'].indexOf(n);
async function scegli(nome) {
    await mouse.muovi(900, 600);
    await mouse.clic();
    await mouse.muovi(...icona(quale(nome)));
    await mouse.clic();
    await pausa(400);
}
async function scrivi(testo) {
    for (const c of testo)
        await mouse.tasto(Clutter.unicode_to_keysym(c.codePointAt(0)));
}
async function premi(actor) {
    await mouse.muovi(...centro(actor));
    await mouse.clic();
    await pausa(300);
}

// Dal tasto Canc al messaggio, e Annulla che riporta il file dov'era.
async function provaFile() {
    const esito = {};
    await preparaScrivania();

    await scegli('Relazione.pdf');
    await mouse.tasto(Clutter.KEY_F2);
    await pausa(600);
    await scatta('rinomina');
    esito.rinomina = finestrelle();
    await mouse.scorciatoia(Clutter.KEY_Control_L, Clutter.KEY_a);
    await scrivi('Schizzo.png');
    await pausa(300);
    await scatta('rinomina-usato');
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(300);
    esito.nonRinominato = cE('Relazione.pdf');
    await mouse.scorciatoia(Clutter.KEY_Control_L, Clutter.KEY_a);
    await scrivi('Tesi.pdf');
    await mouse.tasto(Clutter.KEY_Return);
    esito.rinominato = await finche(() => cE('Tesi.pdf') && !cE('Relazione.pdf'));
    await pausa(1500);
    await scatta('rinominato');
    esito.messaggioRinomina = messaggio() ? testi(messaggio()) : null;

    await scegli('Appunti.txt');
    await mouse.tasto(Clutter.KEY_Delete);
    esito.cestinato = await finche(() => !cE('Appunti.txt'));
    await finche(messaggio);
    await pausa(300);
    esito.messaggio = messaggio() && [rettangolo(messaggio()), testi(messaggio())];
    await scatta('messaggio');
    if (messaggio())
        await premi(tutti(messaggio(), classe('frentani-messaggio-tasto'))[0]);
    esito.tornato = await finche(() => cE('Appunti.txt'));
    await pausa(500);
    esito.dopoAnnulla = messaggio() ? testi(messaggio()) : null;
    await scatta('annullato');

    // Otto secondi, poi sparisce da solo.
    await mouse.muovi(900, 600);
    await finche(() => !messaggio(), 100);
    await pausa(1200);
    await scegli('Schizzo.png');
    await mouse.tasto(Clutter.KEY_Delete);
    await finche(messaggio);
    const da = GLib.get_monotonic_time();
    await mouse.muovi(900, 700);
    await finche(() => !messaggio(), 120);
    esito.durata = Math.round((GLib.get_monotonic_time() - da) / 1e5) / 10;
    // Il cestino del dock chiede a File, che apre la sua conferma.
    luoghi({cestino: true}).at(-1).menu.find(([nome]) => nome === 'Svuota cestino')[1]();
    esito.svuota = await finche(dialogo) && dialogo().title;
    await pausa(500);
    await scatta('svuota-cestino');
    await mouse.tasto(Clutter.KEY_Escape);
    return esito;
}

// I dialoghi di File aperti dalla scrivania: nascono davanti e con la tastiera.
const dialogoAperto = async nome => {
    await finche(dialogo);
    await pausa(700);
    await scatta(nome);
    const f = dialogo();
    const r = f?.get_frame_rect();
    return f ? [f.title, f.has_focus(), [r.x, r.y, r.width, r.height]] : null;
};
const chiuso = () => finche(() => !dialogo(), 20);

async function provaDialoghi() {
    const esito = {};
    await preparaScrivania();
    // Cartella nuova dal menu dello sfondo: nome, Invio.
    await mouse.muovi(700, 300);
    await mouse.clic(Clutter.BUTTON_SECONDARY);
    await pausa(800);
    await mouse.muovi(740, 340);
    await mouse.clic();
    esito.cartella = await dialogoAperto('dialogo-cartella');
    await scrivi('Viaggi');
    await mouse.tasto(Clutter.KEY_Return);
    esito.creata = await finche(() => cE('Viaggi'), 30);
    await chiuso();
    await pausa(1500);

    await scegli('Appunti.txt');
    await mouse.scorciatoia(Clutter.KEY_Alt_L, Clutter.KEY_Return);
    esito.proprieta = await dialogoAperto('dialogo-proprieta');
    await mouse.tasto(Clutter.KEY_Escape);
    esito.proprietaEsc = await chiuso();
    await scatta('dialogo-proprieta-esc');

    await scegli('Appunti.txt');
    await mouse.scorciatoia(Clutter.KEY_Shift_L, Clutter.KEY_Delete);
    esito.elimina = await dialogoAperto('dialogo-elimina');
    await mouse.tasto(Clutter.KEY_Escape);
    esito.eliminaEsc = await chiuso() && cE('Appunti.txt');

    await scegli('Appunti.txt');
    await mouse.scorciatoia(Clutter.KEY_Control_L, Clutter.KEY_x);
    await finche(messaggio, 30);
    await pausa(300);
    esito.taglia = messaggio() && testi(messaggio());
    await scatta('messaggio-taglia');
    return esito;
}

async function provaTrascina() {
    const esito = {};
    await preparaScrivania();
    await mouse.trascina(icona(1), icona(0), () => scatta('trascina'));
    esito.spostato = await finche(() => cE('Progetti/Appunti.txt') && !cE('Appunti.txt'), 40);
    await finche(messaggio, 30);
    await pausa(300);
    esito.messaggio = messaggio() && testi(messaggio());
    await scatta('messaggio-spostato');
    if (messaggio())
        await premi(tutti(messaggio(), classe('frentani-messaggio-tasto'))[0]);
    esito.tornato = await finche(() => cE('Appunti.txt') && !cE('Progetti/Appunti.txt'), 40);
    esito.ripristinato = await finche(messaggio, 20) && testi(messaggio());
    // Con Alt si chiede che cosa fare.
    await pausa(1500);
    const [x, y] = icona(2);
    await mouse.muovi(x, y);
    await mouse.bottone(Clutter.ButtonState.PRESSED);
    for (let i = 1; i <= 10; i++)
        await mouse.muovi(x, y - 23 * i);
    mouse.tieni(Clutter.KEY_Alt_L, true);
    await pausa(200);
    for (let i = 0; i < 5; i++)
        await mouse.muovi(x + i, y - 232);
    await mouse.bottone(Clutter.ButtonState.RELEASED);
    await pausa(300);
    mouse.tieni(Clutter.KEY_Alt_L, false);
    await pausa(700);
    await scatta('trascina-alt');
    esito.chiede = finestrelle();
    await mouse.tasto(Clutter.KEY_Down);
    await mouse.tasto(Clutter.KEY_Down);
    await mouse.tasto(Clutter.KEY_Down);
    await mouse.tasto(Clutter.KEY_Return);
    esito.collegato = await finche(() => GLib.file_test(`${posto}/Progetti/Relazione.pdf`, GLib.FileTest.IS_SYMLINK), 30);
    return esito;
}

// I dialoghi della Shell, aperti uno alla volta dalle loro classi vere.
const aperto = () => tutti(Main.uiGroup, a => a instanceof ModalDialog.ModalDialog && a.visible)[0];
const misura = d => {
    const pannello = d.dialogLayout?._dialog ?? d._dialog;
    const pulsanti = (d.dialogLayout ?? d).buttonLayout.get_children();
    return {posto: rettangolo(pannello), testi: testi(d), pulsanti: pulsanti.map(p => [p.label, ...rettangolo(p).slice(2)]),
        fuoco: global.stage.key_focus?.label ?? global.stage.key_focus?.constructor.name};
};
const foto = async (esito, nome, d = aperto()) => {
    await pausa(500);
    esito[nome] = misura(d);
    await scatta(nome);
};
const esc = async () => {
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(400);
    return !aperto();
};

async function provaFinestreShell() {
    const esito = {esc: {}};
    await mouse.muovi(200, 900);

    Main.openRunDialog();
    await foto(esito, 'esegui');
    await scrivi('nonesiste9');
    await mouse.tasto(Clutter.KEY_Return);
    await foto(esito, 'esegui-errore');
    await mouse.tasto(Clutter.KEY_Tab);
    esito.esc.esegui = await esc();

    const accesso = new KbdA11yDialog.KbdA11yDialog();
    accesso._a11ySettings = {set_boolean: (...cosa) => (esito.tasti = cosa)};
    const {STICKY_KEYS_ENABLED: permanenti, SLOW_KEYS_ENABLED: lenti} = Meta.KeyboardA11yFlags;
    accesso._showKbdA11yDialog(null, permanenti, permanenti);
    await foto(esito, 'permanenti');
    esito.esc.permanenti = await esc();
    accesso._showKbdA11yDialog(null, lenti, lenti);
    await foto(esito, 'lenti');
    esito.esc.lenti = await esc();
    accesso._showKbdA11yDialog(null, 0, permanenti);
    await foto(esito, 'permanenti-spenti');
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(400);
    esito.invio = [!aperto(), ...esito.tasti];

    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    app.activate();
    await finche(() => app.get_windows().length);
    await pausa(700);
    const [finestra] = app.get_windows();

    const blocco = new InhibitShortcutsDialog(finestra);
    blocco._dialog.open();
    await foto(esito, 'scorciatoie');
    esito.esc.scorciatoie = await esc();

    const benvenuto = new WelcomeDialog();
    benvenuto.open();
    await foto(esito, 'benvenuto');
    esito.esc.benvenuto = await esc();

    // Dal bus, come lo chiede gsd-media-keys.
    Gio.DBus.session.call('org.gnome.Shell', '/org/gnome/Shell/AudioDeviceSelection', 'org.gnome.Shell.AudioDeviceSelection',
        'Open', new GLib.Variant('(as)', [['headphones', 'headset', 'microphone']]), null, 0, -1, null, null);
    await finche(aperto);
    await foto(esito, 'audio');
    esito.caselle = tutti(aperto(), classe('audio-selection-device')).map(a => rettangolo(a));
    esito.esc.audio = await esc();

    const bloccata = new CloseDialog(finestra);
    bloccata.vfunc_show();
    bloccata.vfunc_focus();
    bloccata.response = r => (esito.bloccataRisposta = r);
    await foto(esito, 'bloccata', bloccata._dialog);
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(200);
    bloccata.vfunc_hide();
    await pausa(400);

    Main.wm._windowMenuManager.showWindowMenuForWindow(finestra, Meta.WindowMenuType.WM, {x: 500, y: 240, width: 0, height: 0});
    await pausa(500);
    const menu = tutti(Main.uiGroup, classe('frentani-menu-finestra'))[0];
    esito.menuFinestra = menu && [rettangolo(menu), testi(menu)];
    await scatta('menu-finestra');
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(300);
    esito.esc.menu = !tutti(Main.uiGroup, classe('frentani-menu-finestra'))[0];
    return esito;
}

// Quelli non disegnati: stesse classi della Shell, richieste finte, nessun servizio vero toccato.
async function provaRichieste() {
    const esito = {esc: {}};
    const parti = Main.componentManager._allComponents;
    await mouse.muovi(200, 900);

    PolkitAgent.Session.prototype.initiate = () => {};
    PolkitAgent.Session.prototype.cancel = () => {};
    const agente = parti.polkitAgent;
    agente.complete = no => (esito.annullata = no);
    agente._onInitiate(null, 'org.freedesktop.udisks2.modify-device', 'È necessario autenticarsi per modificare il disco.',
        '', 'finto', [GLib.get_user_name()]);
    await finche(() => agente._currentDialog._user?.is_loaded, 20);
    const dialogo = agente._currentDialog;
    dialogo._onSessionRequest(null, 'Password: ', false);
    dialogo._userLabel.text = 'Persona di prova';
    dialogo._userAvatar._user = null;  // niente ritratto vero nelle foto
    dialogo._userAvatar.update();
    await finche(aperto);
    await foto(esito, 'autorizzazione');
    await scrivi('segreta');
    esito.attivo = dialogo._okButton.reactive;
    dialogo._onSessionCompleted(null, false);
    dialogo._completed = false;
    dialogo._onSessionCompleted(null, false);
    esito.dopoErrore = dialogo._errorMessageLabel.text;
    dialogo._errorMessageLabel.hide();
    dialogo._completed = false;
    dialogo._onSessionCompleted(null, false);
    await premi(tutti(dialogo, classe('frentani-dettagli-tasto'))[0]);
    await foto(esito, 'autorizzazione-errore');
    esito.esc.autorizzazione = await esc();

    const richiesta = parti.keyring.emit('new-prompt') ?? parti.keyring._currentPrompt;
    richiesta.message = 'Sblocca il portachiavi';
    richiesta.description = 'Un’app vuole usare il portachiavi «Accesso», ma è chiuso.';
    richiesta.warning = 'La password non è giusta';
    richiesta.choice_label = 'Sblocca da solo quando entro';
    richiesta.continue_label = 'Sblocca';
    richiesta.cancel_label = 'Annulla';
    richiesta.password_async(null, () => richiesta.close());
    await finche(aperto);
    await foto(esito, 'portachiavi');
    esito.esc.portachiavi = await esc();

    const rete = NM.SimpleConnection.new();
    const generale = new NM.SettingConnection({id: 'Biblioteca', uuid: 'finto', type: '802-11-wireless'});
    const radio = new NM.SettingWireless({ssid: new GLib.Bytes(new TextEncoder().encode('Biblioteca'))});
    const difesa = new NM.SettingWirelessSecurity({key_mgmt: 'wpa-psk'});
    [generale, radio, difesa].forEach(x => rete.add_setting(x));
    parti.networkAgent._native = {respond: (...x) => (esito.rete = x), set_password() {}};
    parti.networkAgent._handleRequest('finta', rete, '802-11-wireless-security', [], 0);
    await foto(esito, 'rete');
    esito.esc.rete = await esc();

    const disco = {get_drive: () => null};
    const cifrato = new ShellMountOperation(disco);
    cifrato._onAskPassword(null, 'Inserisci la password per «ARCHIVIO»\nServe per aprire il disco cifrato.', '', '',
        Gio.AskPasswordFlags.NEED_PASSWORD | Gio.AskPasswordFlags.SAVING_SUPPORTED);
    await foto(esito, 'disco-cifrato');
    cifrato.mountOp.connect('reply', (_o, r) => {
        esito.disco = r;
        cifrato.close();
    });
    esito.esc.disco = await esc();

    const occupato = new ShellMountOperation(disco);
    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    app.activate();
    await finche(() => app.get_windows().length);
    occupato._onShowProcesses2({
        get_show_processes_pids: () => app.get_pids(), get_show_processes_choices: () => ['Smonta comunque', 'Annulla'],
        get_show_processes_message: () => 'Il disco è in uso\nUn’app tiene aperto un file su «ARCHIVIO».',
    });
    await foto(esito, 'disco-occupato');
    esito.esc.occupato = await esc();
    return esito;
}

async function provaSchermi() {
    const monitor = global.backend.get_monitor_manager();
    Object.defineProperty(monitor, 'has_builtin_panel', {get: () => true});
    const elenco = new SwitchMonitorPopup();
    elenco._finish = function () {
        this.destroy();
    };
    const esito = {si: elenco.show(false, 'switch-monitor', 0)};
    await pausa(600);
    esito.posto = rettangolo(elenco._switcherList);
    esito.caselle = tutti(elenco, classe('item-box')).map(a => rettangolo(a));
    esito.testi = testi(elenco);
    esito.scelto = elenco._selectedIndex;
    await scatta('schermi');
    await mouse.tasto(Clutter.KEY_Right);
    esito.dopo = elenco._selectedIndex;
    await mouse.tasto(Clutter.KEY_Escape);
    return esito;
}

// Il portale vero di GNOME, sul bus privato della prova: qui si guarda che il tema ci arrivi.
async function provaPortale() {
    if (GLib.getenv('FRENTANI_CORTA'))
        mouse.corta = true;
    const esito = {esc: {}};
    let n = 0;
    const chiedi = (dove, interfaccia, metodo, dati) => {
        const via = `/org/freedesktop/portal/desktop/request/prova/${n++}`;
        Gio.DBus.session.call(dove, '/org/freedesktop/portal/desktop', `org.freedesktop.impl.portal.${interfaccia}`,
            metodo, dati(via), null, Gio.DBusCallFlags.NONE, 60000, null,
            (bus, r) => {
                try {
                    esito[`${interfaccia}.${metodo}.${n}`] = Number(bus.call_finish(r).get_child_value(0).get_uint32());
                } catch (e) {
                    esito[`${interfaccia}.${metodo}.${n}`] = `${e}`;
                }
            });
    };
    const gnome = 'org.freedesktop.impl.portal.desktop.gnome';
    const testo = t => new GLib.Variant('s', t);
    const domanda = via => new GLib.Variant('(osssssa{sv})', [via, '', '', 'Usare la fotocamera?',
        '«Videochiamata» vuole usare la fotocamera. La spia resta accesa finché è in uso.', '',
        {icon: testo('org.frentani.File'), grant_label: testo('Consenti'), deny_label: testo('Non consentire')}]);
    for (const nome of ['si', 'no']) {
        chiedi(gnome, 'Access', 'AccessDialog', domanda);
        esito[`aperto-${nome}`] = !!await finche(aperto, 80);
        await pausa(900);
        if (nome === 'si') {
            esito.permesso = rettangolo(aperto().dialogLayout._dialog ?? aperto().dialogLayout);
            esito.fuoco = `${global.stage.key_focus?.label}`;
            await scatta('permesso');
            esito.esc.permesso = await esc();
        } else {
            await mouse.tasto(Clutter.KEY_Return);
            await pausa(2500);
            esito.negato = Main.messageTray.getSources().flatMap(f => f.notifications).map(a => a.title);
            await scatta('permesso-negato');
        }
    }
    if (mouse.corta)
        return esito;
    await pausa(6000);

    const nuove = () => finestre().filter(f => !prima.includes(f));
    let prima = finestre();
    const guarda = async nome => {
        await finche(() => nuove().length, 100);
        await pausa(1500);
        esito[nome] = nuove().map(f => [f.wm_class, f.title, ...(r => [r.width, r.height])(f.get_frame_rect())]);
        await scatta(nome);
        await mouse.tasto(Clutter.KEY_Escape);
        await pausa(700);
        esito.esc[nome] = !nuove().length;
        nuove().forEach(f => f.delete(global.get_current_time()));
        await pausa(500);
        prima = finestre();
    };
    chiedi(gnome, 'AppChooser', 'ChooseApplication', via => new GLib.Variant('(ossasa{sv})',
        [via, '', '', ['org.frentani.File', 'org.frentani.Risorse', 'org.frentani.Prova'], {}]));
    await guarda('scegli-app');
    chiedi(gnome, 'FileChooser', 'OpenFile', via => new GLib.Variant('(osssa{sv})', [via, '', '', 'Apri', {}]));
    await guarda('apri');
    chiedi(gnome, 'FileChooser', 'SaveFile', via => new GLib.Variant('(osssa{sv})',
        [via, '', '', 'Salva', {current_name: testo('Appunti.txt')}]));
    await guarda('salva');
    const sessione = '/org/freedesktop/portal/desktop/session/prova/1';
    const conSessione = (firma, ...resto) => via => new GLib.Variant(firma, [via, sessione, '', ...resto]);
    chiedi(gnome, 'ScreenCast', 'CreateSession', conSessione('(oosa{sv})', {}));
    await pausa(700);
    chiedi(gnome, 'ScreenCast', 'SelectSources', conSessione('(oosa{sv})',
        {types: new GLib.Variant('u', 3), persist_mode: new GLib.Variant('u', 2)}));
    await pausa(700);
    chiedi(gnome, 'ScreenCast', 'Start', conSessione('(oossa{sv})', '', {}));
    await guarda('condivisione');
    return esito;
}

// Cestino e dischi sulla scrivania: si aprono i menu, non si sceglie niente (i dischi sono veri).
async function provaIcone() {
    const esito = {};
    const regole = new Gio.Settings({schema_id: 'org.gnome.shell.extensions.ding'});
    for (const chiave of ['show-trash', 'show-volumes'])
        regole.set_boolean(chiave, true);
    Gio.Settings.sync();
    await pausa(5000);
    await scatta('icone-sistema');
    for (let n = 0; n < 2; n++)
        esito[`menu${n}`] = await menuDi(n, `icona${n}`);

    Main.extensionManager.disableExtension('ding@rastersoft.com');
    await pausa(1500);
    await mouse.muovi(700, 300);
    await mouse.clic(Clutter.BUTTON_SECONDARY);
    await pausa(600);
    const menu = Main.layoutManager._bgManagers[0].backgroundActor._backgroundMenu;
    esito.sfondo = {aperto: menu.isOpen, testi: testi(menu.actor)};
    await scatta('sfondo-senza-icone');
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(300);
    esito.esc = !menu.isOpen;
    return esito;
}

// Affiancamento su qualunque schermo: niente numeri fissi, si misura l'area utile.
async function provaAffianca() {
    const app = Shell.AppSystem.get_default().lookup_app('org.frentani.Prova.desktop');
    app.activate();
    for (let quante = 1; quante <= 6; quante++) {
        await finche(() => app.get_windows().length >= quante);
        if (quante < 6)
            app.open_new_window(-1);
    }
    await pausa(800);
    const trova = nome => tutti(global.stage, a => a.name === nome)[0];
    const rett = f => (r => [r.x, r.y, r.width, r.height])(f.get_frame_rect());
    const area = Main.layoutManager.getWorkAreaForMonitor(0);
    const [largo, alto] = [global.stage.width, global.stage.height];
    const esito = {schermo: [largo, alto], utile: [area.x, area.y, area.width, area.height]};
    const [prima, seconda] = app.get_windows();
    const attiva = async f => {
        f.activate(global.get_current_time());
        await pausa(400);
    };
    await attiva(prima);
    const libera = rett(prima);

    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_t);
    await pausa(500);
    const pannello = trova('frentani-affianca');
    esito.pannello = pannello && rettangolo(pannello);
    esito.finestre = trova('frentani-affianca-finestre')?.get_children().map(rettangolo);
    await scatta('super-t');
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(400);

    // Trascinata al bordo, all'angolo, in alto: anteprima e posto.
    const titolo = f => (r => [r.x + 60, r.y + 15])(f.get_frame_rect());
    const zone = {bordo: [1, Math.round(alto / 2)], angolo: [largo - 2, 40], cima: [Math.round(largo / 2), 35],
        meta: [Math.round(largo / 2), 35]};
    for (const [nome, dove] of Object.entries(zone)) {
        await attiva(prima);
        await mouse.trascina(titolo(prima), dove, async () => {
            // In alto, dopo sei decimi, Tiling Assistant passa da tutto a metà: si lascia prima.
            await pausa(nome === 'cima' ? 250 : 900);
            if (nome !== 'cima')
                await scatta(`anteprima-${nome}`);
        });
        await pausa(1200);
        esito[nome] = rett(prima);
        const assistente = trova('frentani-assistente');
        if (assistente) {
            esito[`assistente-${nome}`] = rettangolo(assistente);
            esito[`carte-${nome}`] = trova('frentani-assistente-carte')?.get_children().map(rettangolo);
            await scatta(`assistente-${nome}`);
            await mouse.tasto(Clutter.KEY_Escape);
            await pausa(500);
            esito[`esc-${nome}`] = !trova('frentani-assistente');
        }
        // Trascinata via torna alla misura di prima.
        await mouse.trascina(titolo(prima), [Math.round(largo / 2), Math.round(alto / 3)], () => pausa(300));
        await pausa(700);
        esito[`via-${nome}`] = rett(prima).slice(2);
    }
    esito.libera = libera.slice(2);

    await attiva(prima);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_Left);
    await pausa(1200);
    await mouse.tasto(Clutter.KEY_Return);
    await pausa(1200);
    const altra = global.display.focus_window;
    esito.coppia = [rett(prima), rett(altra)];
    const confine = Math.round(largo / 2) - 2;
    await mouse.trascina([confine, 400], [confine + Math.round(largo / 10), 400], async () => {
        await pausa(400);
        esito.maniglia = trova('frentani-maniglia') && rettangolo(trova('frentani-maniglia'));
        esito.percentuale = trova('frentani-maniglia-testo')?.text;
        await scatta('maniglia');
    });
    await pausa(700);
    esito.dopo = [rett(prima), rett(altra)];
    await attiva(prima);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_Up);
    await pausa(900);
    esito.su = rett(prima);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_Down);
    await pausa(900);
    esito.giu = rett(prima);
    app.get_windows().filter(f => f !== prima).forEach(f => f.delete(global.get_current_time()));
    await pausa(1200);
    await attiva(prima);
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_t);
    await pausa(500);
    esito.vuoto = trova('frentani-affianca') && rettangolo(trova('frentani-affianca'));
    await scatta('super-t-vuoto');
    await mouse.tasto(Clutter.KEY_Escape);
    return esito;
}

const PROVE = {affianca: provaAffianca, icone: provaIcone, portale: provaPortale, richieste: provaRichieste, schermi: provaSchermi, finestre: provaFinestreShell, dialoghi: provaDialoghi, trascina: provaTrascina, file: provaFile, menu: provaMenu};

async function tutto() {
    Object.assign(mouse, puntatore());
    Main.overview.hide();
    await pausa(500);
    const stato = {};
    for (const nome of GLib.getenv('FRENTANI_PARTI').split(',')) {
        try {
            stato[nome] = await PROVE[nome]();
        } catch (errore) {
            console.error(`JS ERROR nella prova ${nome}: ${errore}\n${errore?.stack}`);
        }
        console.log(`fatta ${nome}`);
        GLib.file_set_contents(`${cartella}/scrivania.json`, JSON.stringify(stato));
    }
    global.context.terminate();
}

export function avvia() {
    fingiAppInBackground();
    GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 5000, tutto);
}
