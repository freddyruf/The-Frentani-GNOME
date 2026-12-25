// Solo per le prove di test_barra.py: aggiunta in coda a main.js, mai nel programma.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GdkPixbuf from 'gi://GdkPixbuf';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as animazioni from '../../misc/animationUtils.js';
import * as AltTab from '../altTab.js';
import * as Main from '../main.js';
import * as MessageTray from '../messageTray.js';
import * as PopupMenu from '../popupMenu.js';
import {getInputSourceManager} from '../status/keyboard.js';
import {classe, fingiAppInBackground, finestre, pausa, primo, puntatore, rettangolo, tutti} from './sonda.js';

const cartella = GLib.getenv('FRENTANI_SONDA');
const radice = GLib.getenv('FRENTANI_RADICE');

async function scatta(nome) {
    const flusso = Gio.File.new_for_path(`${cartella}/${nome}.png`)
        .replace(null, false, Gio.FileCreateFlags.NONE, null);
    const {width, height} = global.stage;
    if (Main.sessionMode.isLocked)
        await new Shell.Screenshot().screenshot_area(0, 0, width, height, flusso);
    else
        await new Shell.Screenshot().screenshot(false, flusso);
    flusso.close(null);
}

async function finche(vero, volte = 60) {
    for (let i = 0; i < volte && !vero(); i++)
        await pausa(100);
    return vero();
}

const uno = nome => primo(global.stage, nome);
const testi = radice_ => tutti(radice_, a => a instanceof St.Label).map(a => a.text);
const centro = actor => {
    const [x, y, l, a] = rettangolo(actor);
    return [x + l / 2, y + a / 2];
};
const mouse = {};

async function clicSu(actor, quale) {
    await mouse.muovi(...centro(actor));
    await mouse.clic(quale);
    await pausa(300);
}

const campo = () => finestre().find(f => f.title?.startsWith('campo:'));
async function apriCampo(...argomenti) {
    const programma = Gio.Subprocess.new(['gjs', '-m', `${radice}/prove/campo.js`, ...argomenti],
        Gio.SubprocessFlags.NONE);
    await finche(campo);
    await pausa(700);
    Main.activateWindow(campo());
    await finche(() => Main.inputMethod.currentFocus);
    await pausa(300);
    return async () => {
        programma.force_exit();
        await finche(() => !campo());
        await pausa(300);
    };
}

async function provaEmoji() {
    const esito = {};
    const pannello = () => uno('frentani-emoji');
    const tasti = () => tutti(pannello(), classe('frentani-emoji-tasto'));
    const scheda = nome => tutti(pannello(), classe('frentani-emoji-scheda')).find(a => a.accessible_name === nome);
    const cerca = () => tutti(pannello(), classe('frentani-emoji-cerca'))[0];
    const punto = () => mouse.scorciatoia(Clutter.KEY_Control_L, Clutter.KEY_period);

    let chiudi = await apriCampo();
    await punto();
    esito.aperto = await finche(pannello, 10) !== null;
    if (!esito.aperto)
        return esito;
    esito.pannello = rettangolo(pannello());
    esito.categorie = tutti(pannello(), classe('frentani-emoji-scheda')).length;
    esito.titolo = tutti(pannello(), classe('frentani-emoji-titolo'))[0].text;
    esito.prima = tasti()[0].label;
    await scatta('emoji');
    await clicSu(tasti()[0]);
    esito.chiuso = pannello() === null;
    await finche(() => campo().title.length > 'campo:ciao '.length, 20);
    esito.testo = campo().title.replace('campo:', '');

    await punto();
    await pausa(400);
    await clicSu(scheda('Recenti'));
    esito.recenti = tasti().map(a => a.label);
    await scatta('emoji-recenti');
    cerca().set_text('cuore');
    await pausa(300);
    esito.cuore = tasti().slice(0, 12).map(a => a.label);
    await scatta('emoji-cerca');
    cerca().set_text('xyzzy');
    await pausa(300);
    esito.nessuno = testi(pannello()).filter(t => /^(Nessun|Prova)/.test(t));
    await scatta('emoji-nessuna');
    await clicSu(scheda('Persone'));
    await clicSu(tutti(pannello(), classe('frentani-emoji-tono'))[0]);
    await scatta('emoji-toni');
    await clicSu(tutti(uno('frentani-emoji-toni'), classe('frentani-emoji-tasto'))[3]);
    esito.tono = tasti()[0].label;
    await scatta('emoji-persone');
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(300);
    esito.esc = pannello() === null;
    await chiudi();

    chiudi = await apriCampo('app');
    await punto();
    await pausa(500);
    esito.gtk = pannello() !== null;
    await chiudi();
    return esito;
}

const menuAperto = menu => tutti(menu.box, a => a.has_style_class_name?.('popup-menu-item'))
    .map(a => testi(a).join('|'));

async function provaLingua() {
    const esito = {};
    const lingua = Main.panel.statusArea.keyboard;
    esito.tasto = rettangolo(lingua);
    await clicSu(lingua);
    esito.menu = rettangolo(lingua.menu.box);
    esito.voci = menuAperto(lingua.menu);
    esito.punto = tutti(Main.uiGroup, a => a.name === 'frentani-punto').map(rettangolo);
    await scatta('lingua-menu');
    const voce = testo => tutti(lingua.menu.box, a => a.has_style_class_name?.('popup-menu-item'))
        .find(a => testi(a)[0] === testo);
    await clicSu(voce('Mostra disposizione tastiera'));
    await pausa(500);
    esito.disposizione = rettangolo(uno('frentani-disposizione'));
    esito.tasti = tutti(global.stage, a => a.name === 'frentani-disposizione-tasto').map(a => a.text).join('');
    await scatta('lingua-disposizione');
    await mouse.tasto(Clutter.KEY_Escape);
    await pausa(300);
    esito.chiusa = uno('frentani-disposizione') === null;

    // Dal menu le emoji si aprono in ogni app, anche GTK.
    const chiudi = await apriCampo('app');
    await clicSu(lingua);
    await clicSu(voce('Selettore emoji'));
    await pausa(500);
    await clicSu(tutti(uno('frentani-emoji'), classe('frentani-emoji-tasto'))[1]);
    await finche(() => campo().title.length > 'campo:ciao '.length, 20);
    esito.emoji = campo().title;
    await chiudi();

    const gestore = getInputSourceManager();
    const tasti = Clutter.get_default_backend().get_default_seat()
        .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    const tieni = async (tasto, stato) => {
        tasti.notify_keyval(GLib.get_monotonic_time(), tasto, Clutter.KeyState[stato]);
        await pausa(100);
    };
    await tieni(Clutter.KEY_Super_L, 'PRESSED');
    await tieni(Clutter.KEY_space, 'PRESSED');
    await tieni(Clutter.KEY_space, 'RELEASED');
    await pausa(500);
    const lista = tutti(Main.uiGroup, classe('frentani-cambio-lingua'))[0];
    esito.cambio = lista ? rettangolo(lista) : null;
    esito.lingue = lista ? testi(lista) : null;
    await scatta('lingua-cambio');
    await tieni(Clutter.KEY_Super_L, 'RELEASED');
    await pausa(400);
    esito.dopo = gestore.currentSource.id;
    esito.spunta = Object.values(lingua._menuItems).map(v => v._ornament === PopupMenu.Ornament.CHECK);
    gestore.inputSources[0].activate(true);
    await pausa(300);
    return esito;
}

async function provaAccessibilita() {
    const {a11y} = Main.panel.statusArea;
    const impostazioni = new Gio.Settings({schema_id: 'org.gnome.desktop.a11y'});
    impostazioni.set_boolean('always-show-universal-access-status', true);
    await pausa(500);
    await clicSu(a11y);
    const esito = {menu: rettangolo(a11y.menu.box), voci: menuAperto(a11y.menu), tasto: rettangolo(a11y),
        leve: tutti(a11y.menu.box, a => a.name === 'frentani-leva').length};
    const tasti = new Gio.Settings({schema_id: 'org.gnome.desktop.a11y.keyboard'});
    await clicSu(tutti(a11y.menu.box, a => a.has_style_class_name?.('popup-menu-item')).at(-3));
    esito.acceso = tasti.get_boolean('bouncekeys-enable') || tasti.get_boolean('mousekeys-enable');
    a11y.menu.open();
    await pausa(400);
    await scatta('accessibilita');
    a11y.menu.close();
    for (const chiave of ['bouncekeys-enable', 'mousekeys-enable'])
        tasti.reset(chiave);
    impostazioni.reset('always-show-universal-access-status');
    return esito;
}

async function provaArea() {
    const {workspace_manager: aree} = global;
    const chiudi = await apriCampo('app');
    const esito = {};
    Main.wm._workspaceSwitcherPopup = null;
    await mouse.scorciatoia(Clutter.KEY_Super_L, Clutter.KEY_Page_Down);
    await pausa(250);
    const riquadro = uno('frentani-cambio-area');
    esito.riquadro = riquadro ? rettangolo(riquadro) : null;
    esito.nomi = riquadro ? testi(riquadro) : null;
    esito.attiva = aree.get_active_workspace_index();
    await scatta('area');
    await pausa(900);
    esito.sparito = uno('frentani-cambio-area') === null;
    aree.get_workspace_by_index(0).activate(global.get_current_time());
    await pausa(900);
    await chiudi();
    return esito;
}

async function provaBarra() {
    const esito = {};
    const segno = Main.panel.statusArea.dateMenu._indicator;
    const fonte = new MessageTray.Source({title: 'Posta'});
    Main.messageTray.add(fonte);
    fonte.addNotification(new MessageTray.Notification({source: fonte, title: 'Prova', isTransient: false}));
    await pausa(500);
    await finche(() => segno.mapped, 60);
    esito.punto = segno.mapped ? rettangolo(segno) : null;
    await scatta('barra-punto');
    const avvisi = new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'});
    avvisi.set_boolean('show-banners', false);
    await pausa(300);
    esito.zitto = [segno.mapped, segno.icon_name];
    await scatta('barra-zitto');
    avvisi.reset('show-banners');
    fonte.destroy();

    // Un volume finto: quello vero non si tocca.
    const volume = Main.panel.statusArea.quickSettings._volumeOutput;
    const massimo = volume._control.get_vol_max_norm();
    const finto = {volume: massimo / 2, is_muted: false, push_volume() {}, change_is_muted(v) {
        this.is_muted = v;
    }};
    const vero = Object.getOwnPropertyDescriptor(volume._output, 'stream');
    Object.defineProperty(volume._output, 'stream', {get: () => finto, configurable: true});
    volume._output.showOSD = () => (esito.osd = (esito.osd ?? 0) + 1);
    volume._indicator.icon_name = 'audio-volume-high-symbolic';
    volume._indicator.visible = true;
    await pausa(200);
    const topo = Clutter.get_default_backend().get_default_seat()
        .create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    await mouse.muovi(...centro(volume._indicator));
    esito.volume = [];
    for (const verso of ['UP', 'UP', 'DOWN']) {
        topo.notify_discrete_scroll(GLib.get_monotonic_time(), Clutter.ScrollDirection[verso], Clutter.ScrollSource.WHEEL);
        await pausa(200);
        esito.volume.push(Math.round(finto.volume / massimo * 100));
    }
    await mouse.clic(Clutter.BUTTON_MIDDLE);
    await pausa(200);
    esito.muto = finto.is_muted;
    esito.pannelloChiuso = !Main.panel.statusArea.quickSettings.menu.isOpen;
    delete volume._output.stream;
    if (vero)
        Object.defineProperty(volume._output, 'stream', vero);
    return esito;
}

async function provaTastiera() {
    const esito = {};
    const chiudi = await apriCampo('app');
    const lingua = Main.panel.statusArea.keyboard;
    await clicSu(lingua);
    await clicSu(tutti(lingua.menu.box, a => a.has_style_class_name?.('popup-menu-item'))
        .find(a => testi(a)[0] === 'Tastiera su schermo'));
    await pausa(900);
    const {keyboardActor: tastiera} = Main.keyboard;
    esito.aperta = tastiera?.visible ? rettangolo(tastiera) : null;
    const tasti = () => tutti(tastiera, a => a.has_style_class_name?.('keyboard-key') && a.mapped);
    const tasto = nome => tasti().find(a => a.label === nome);
    const maiuscole = () => tasti().find(a => a.child?.icon_name?.match(/shift|caps/));
    esito.posti = Object.fromEntries(['q', 'a', 'z', '?123', 'it', '☺', ' ', 'Invio', 'Nascondi']
        .map(nome => [nome, tasto(nome) && rettangolo(tasto(nome))]));
    await scatta('tastiera-lettere');
    await clicSu(tasto('q'));
    await clicSu(maiuscole());
    await pausa(500);
    await clicSu(tasto('W'));
    await pausa(300);
    esito.unTocco = !!tasto('w');
    await mouse.muovi(...centro(maiuscole()));
    await mouse.clic();
    await mouse.clic();
    await pausa(200);
    esito.fisse = maiuscole().child.icon_name;
    await clicSu(tasto('E'));
    await clicSu(tasto('R'));
    await scatta('tastiera-maiuscole');
    await clicSu(maiuscole());
    await pausa(200);
    await finche(() => campo().title === 'campo:ciao qWER', 20);
    esito.testo = campo().title;
    // Accenti tenendo premuto.
    await mouse.muovi(...centro(tasto('e')));
    await mouse.bottone(Clutter.ButtonState.PRESSED);
    await pausa(500);
    await scatta('tastiera-accenti');
    await mouse.bottone(Clutter.ButtonState.RELEASED);
    const accento = tutti(Main.uiGroup, a => a.extendedKey === 'è' && a.mapped)[0];
    esito.accenti = !!accento;
    if (accento)
        await clicSu(accento);
    await clicSu(tasto('?123'));
    await scatta('tastiera-numeri');
    esito.numeri = tasti().map(a => a.label || '*').join(' ');
    await clicSu(tasto('=/<'));
    await scatta('tastiera-simboli');
    await clicSu(tasto('ABC'));
    await clicSu(tasto('it'));
    await pausa(300);
    await scatta('tastiera-lingue');
    await clicSu(tasto('it'));
    await pausa(300);
    await clicSu(tasto('☺'));
    await pausa(400);
    await scatta('tastiera-emoji');
    await clicSu(tasto('ABC'));
    await clicSu(tasto('Nascondi'));
    await pausa(1200);
    esito.chiusa = !Main.keyboard.keyboardActor;
    esito.finale = campo().title;
    await chiudi();
    return esito;
}

async function provaCattura() {
    const esito = {};
    const ui = Main.screenshotUI;
    // Mai cartelle vere: in prova la casa è temporanea.
    await mouse.tasto(Clutter.KEY_Print);
    await finche(() => ui.visible);
    await pausa(500);
    esito.pannello = rettangolo(uno('frentani-cattura'));
    esito.testi = testi(uno('frentani-cattura'));
    // Il servizio che registra parte solo se c'è: qui il tasto si mostra comunque.
    ui._castButton.visible = true;
    await scatta('cattura');
    const prima = ui._areaSelector.getGeometry();
    await mouse.tasto(Clutter.KEY_Right);
    await mouse.scorciatoia(Clutter.KEY_Shift_L, Clutter.KEY_Down);
    const dopo = ui._areaSelector.getGeometry();
    esito.spostata = dopo.map((v, i) => v - prima[i]);
    await clicSu(ui._showPointerButton);
    esito.puntatore = ui._cursor.visible;
    await clicSu(ui._castButton);
    esito.registra = testi(uno('frentani-cattura')).at(-1);
    await scatta('cattura-video');
    await clicSu(ui._shotButton);
    let salvata = null;
    const id = ui.connect('screenshot-taken', (_u, file) => (salvata = file));
    await clicSu(ui._captureButton);
    await finche(() => salvata);
    ui.disconnect(id);
    esito.cartella = salvata?.get_parent().get_basename();
    const [largo, alto] = GdkPixbuf.Pixbuf.get_file_info(salvata.get_path()).slice(1);
    esito.misure = [largo, alto].join() === dopo.slice(2).join();
    const avviso = await finche(() => Main.messageTray._notification);
    await pausa(500);
    esito.azioni = avviso?.actions.map(a => a.label);
    await scatta('cattura-avviso');
    avviso?.destroy();
    await pausa(500);
    await mouse.tasto(Clutter.KEY_Print);
    await finche(() => ui.visible);
    await mouse.tasto(Clutter.KEY_Escape);
    await finche(() => !ui.visible);
    esito.annullata = !ui.visible;

    // Registrazione finta: l'indicatore e il clic per fermarla.
    ui.stopScreencast = async () => ui._setScreencastInProgress(false);
    ui._setScreencastInProgress(true);
    await pausa(1200);
    const pillola = Main.panel.statusArea.screenRecording;
    esito.pillola = rettangolo(pillola);
    esito.tempo = pillola._label.text;
    await scatta('registrazione');
    await clicSu(pillola);
    esito.fermata = !ui.screencast_in_progress && !pillola.visible;
    delete ui.stopScreencast;
    return esito;
}

async function provaIndicatori() {
    const esito = {};
    const app = Gio.Subprocess.new(['python3', `${radice}/prove/finta_app_barra.py`,
        'Nuvola', 'Chat', 'Scarica', 'Giochi', 'Radio', 'Copie', 'Sette', 'Otto'],
    Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE);
    const ricevuti = [];
    const lettore = new Gio.DataInputStream({base_stream: app.get_stdout_pipe()});
    const leggi = () => lettore.read_line_async(0, null, (flusso, r) => {
        const [riga] = flusso.read_line_finish_utf8(r);
        if (riga !== null) {
            ricevuti.push(riga);
            leggi();
        }
    });
    leggi();
    const icone = () => Object.entries(Main.panel.statusArea).filter(([nome]) => nome.startsWith('appindicator-'))
        .map(([, tasto]) => tasto);
    await finche(() => icone().length === 8);
    await pausa(1500);
    const nome = tasto => tasto._indicator.title;
    const inVista = () => icone().filter(t => t.mapped).map(nome).sort().join();
    const trova = quale => icone().find(t => nome(t) === quale);
    const altre = Main.panel.statusArea['frentani-altre-app'];
    esito.inVista = inVista().split(',').length;
    esito.altre = altre.mapped;
    const uno_ = icone().find(t => t.mapped);
    esito.icona = rettangolo(uno_);
    await mouse.muovi(...centro(uno_));
    await pausa(700);
    const scritta = tutti(Main.uiGroup, a => a.name === 'frentani-suggerimento' && a.visible)[0];
    esito.suggerimento = scritta?.text.replace(nome(uno_), 'X');
    await scatta('indicatori-suggerimento');
    await clicSu(uno_);
    await finche(() => uno_.menu.isOpen, 15);
    await pausa(700);
    esito.menu = rettangolo(uno_.menu.box);
    esito.voci = menuAperto(uno_.menu);
    esito.testa = testi(uno_.menu.box).slice(0, 2);
    const velocita = uno_.menu._getMenuItems().find(v => v.menu);
    await mouse.muovi(...centro(velocita));
    await pausa(500);
    esito.lato = velocita.menu.isOpen ? rettangolo(velocita.menu.actor) : null;
    await scatta('indicatori-menu');
    await clicSu(velocita.menu._getMenuItems()[1]);
    await finche(() => ricevuti.length, 20);
    esito.chiuso = !uno_.menu.isOpen;
    await mouse.muovi(...centro(uno_));
    await mouse.clic(Clutter.BUTTON_MIDDLE);
    await finche(() => ricevuti.length > 1, 20);
    esito.ricevuti = ricevuti.map(r => r.split(' ')[0] + (r.startsWith('attivata') ? ` ${r.split(' ')[1]}` : ''));

    // Una nascosta che chiede attenzione torna in vista.
    const nascosta = nome(icone().find(t => t.visible && !t.mapped));
    app.get_stdin_pipe().write_all(new TextEncoder().encode(`${nascosta} NeedsAttention\n`), null);
    esito.attenzione = await finche(() => trova(nascosta).mapped, 30);
    app.get_stdin_pipe().write_all(new TextEncoder().encode(`${nascosta} Active\n`), null);
    await finche(() => !trova(nascosta).mapped, 30);
    await clicSu(altre);
    await pausa(300);
    esito.elenco = menuAperto(altre.menu).length;
    await scatta('indicatori-altre');
    const scelta = altre.menu._getMenuItems()[0];
    const quale = scelta.label.text;
    await clicSu(scelta);
    await pausa(500);
    esito.scelta = [trova(quale).mapped, trova(quale).menu.isOpen];
    trova(quale).menu.close();
    await pausa(400);
    esito.torna = trova(quale).mapped;
    app.force_exit();
    await finche(() => icone().length === 0);
    esito.sparite = [icone().length, altre.mapped];
    return esito;
}

const iconeDock = () => tutti(uno('frentani-dock-campo'), a => a.name === 'frentani-dock-app');
const iconaDi = id => iconeDock().find(a => a._delegate.app.id === id);

async function provaDock() {
    const esito = {};
    const sistema = Shell.AppSystem.get_default();
    const cartella = GLib.getenv('FRENTANI_SONDA');
    const chiave = 'favorite-apps';
    const prima = global.settings.get_strv(chiave);
    const due = {get_cached_property: () => new GLib.Variant('b', true)};
    const vero = global.get_switcheroo_control;
    global.get_switcheroo_control = () => due;

    // Due finestre della stessa app: menu, sottomenu, scelta.
    const app = sistema.lookup_app('org.frentani.Prova.desktop');
    app.activate();
    await finche(() => app.get_windows().length === 1, 80);
    app.open_new_window(-1);
    await finche(() => app.get_windows().length === 2, 80);
    await pausa(800);
    await clicSu(iconaDi(app.id), Clutter.BUTTON_SECONDARY);
    await pausa(400);
    const menu = () => tutti(Main.uiGroup, a => a.has_style_class_name?.('app-menu') && a.mapped)[0]?._delegate;
    esito.menu = rettangolo(menu().box);
    esito.icona = rettangolo(iconaDi(app.id));
    esito.voci = menu()._getMenuItems().filter(v => v.actor?.visible ?? v.visible)
        .map(v => v.label?.text ?? '-').filter(t => t !== '-');
    const {_frentaniFinestre: aperte} = menu();
    await mouse.muovi(...centro(aperte));
    await pausa(500);
    esito.finestre = testi(aperte.menu.actor);
    esito.lato = rettangolo(aperte.menu.actor);
    await scatta('dock-menu');
    const dietro = app.get_windows()[1];
    await clicSu(aperte.menu._getMenuItems().find(v => v.label.text === dietro.title));
    await pausa(400);
    esito.scelta = global.display.focus_window === dietro;
    // I dettagli aprono la pagina dell'app nelle nostre Impostazioni.
    await clicSu(iconaDi(app.id), Clutter.BUTTON_SECONDARY);
    await pausa(300);
    await clicSu(menu()._frentaniDettagli);
    const impostazioni = () => finestre().find(f => f.get_gtk_application_id() === 'org.frentani.Impostazioni' ||
        f.get_wm_class() === 'org.frentani.Impostazioni');
    esito.dettagli = Boolean(await finche(impostazioni, 100));
    await pausa(1500);
    await scatta('dock-dettagli');
    impostazioni()?.delete(global.get_current_time());
    await finche(() => !impostazioni());
    for (const finestra of app.get_windows())
        finestra.delete(global.get_current_time());
    await finche(() => !app.get_windows().length);
    global.get_switcheroo_control = vero;

    // Un file lasciato su un'app che lo apre, e su una che non lo apre.
    const riceve = 'org.frentani.Riceve.desktop';
    global.settings.set_strv(chiave, [...prima.slice(0, 3), riceve]);
    await pausa(500);
    const trascina = Gio.Subprocess.new(['gjs', '-m', `${radice}/prove/trascina.js`, `${cartella}/nota.txt`],
        Gio.SubprocessFlags.NONE);
    const finestra = () => finestre().find(f => f.title === 'trascina');
    await finche(finestra);
    await pausa(800);
    const r = finestra().get_frame_rect();
    const da = [r.x + r.width / 2, r.y + r.height / 2 + 30];
    const ricevuto = () => GLib.file_test(`${cartella}/ricevuto.txt`, GLib.FileTest.EXISTS);
    await mouse.trascina(da, centro(iconeDock()[0]), async () => {
        esito.rifiuta = !iconeDock()[0].has_style_pseudo_class('drop');
    });
    await pausa(500);
    esito.niente = !ricevuto();
    await mouse.trascina(da, centro(iconaDi(riceve)), async () => {
        await pausa(300);
        esito.accetta = iconaDi(riceve).has_style_pseudo_class('drop');
        await scatta('dock-file');
    });
    await finche(ricevuto, 40);
    esito.ricevuto = ricevuto()
        ? new TextDecoder().decode(GLib.file_get_contents(`${cartella}/ricevuto.txt`)[1]).trim().split('/').at(-1) : null;
    trascina.force_exit();
    await finche(() => !finestra());

    // Quaranta app: niente esce dallo schermo, la rotella scorre.
    const molte = Gio.AppInfo.get_all().filter(a => a.should_show() && sistema.lookup_app(a.get_id()))
        .slice(0, 40).map(a => a.get_id());
    global.settings.set_strv(chiave, molte);
    await pausa(1200);
    esito.quante = iconeDock().length;
    esito.campo = rettangolo(uno('frentani-dock-campo'));
    esito.nero = rettangolo(uno('frentani-dock-blocco'));
    await scatta('dock-40');
    const topo = Clutter.get_default_backend().get_default_seat()
        .create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    await mouse.muovi(global.stage.width / 2, esito.campo[1] + 40);
    const posto = iconeDock()[0].x;
    for (let i = 0; i < 60; i++) {
        topo.notify_discrete_scroll(GLib.get_monotonic_time(), Clutter.ScrollDirection.DOWN, Clutter.ScrollSource.WHEEL);
        await pausa(20);
    }
    await pausa(400);
    const ultima = iconaDi(molte.at(-1));
    esito.scorso = iconeDock()[0].x < posto;
    esito.fine = esito.campo[2] - ultima.x - ultima.width;
    await scatta('dock-40-fine');
    global.settings.set_strv(chiave, prima);
    await pausa(800);
    esito.torna = iconeDock()[0].x;
    return esito;
}

// Una finestra qualunque: con quella le aree di lavoro sono due.
class AltraFinestra {
    async apri() {
        this._programma = Gio.Subprocess.new(['gjs', '-m', `${radice}/prove/trascina.js`, '/dev/null'],
            Gio.SubprocessFlags.NONE);
        await finche(() => finestre().find(f => f.title === 'trascina'));
        await pausa(500);
    }

    chiudi() {
        this._programma.force_exit();
    }
}

async function provaViste() {
    const esito = {};
    const sistema = Shell.AppSystem.get_default();
    const app = sistema.lookup_app('org.frentani.Prova.desktop');
    app.activate();
    await finche(() => app.get_windows().length === 1, 80);
    app.open_new_window(-1);
    await finche(() => app.get_windows().length === 2, 80);
    await pausa(800);

    // Alt+Tab: miniatura e nome; con quaranta voci scorre dentro il 90%.
    const cambio = async (Tipo, nome) => {
        const scambio = new Tipo();
        scambio.show(false, 'switch', 0);
        await pausa(700);
        const lista = scambio._switcherList;
        const letto = {lista: rettangolo(lista), nomi: testi(lista), icone: scambio._items.map(i => rettangolo(i._icon ?? i.icon)),
            caselle: tutti(lista, classe('item-box')).slice(0, 2).map(rettangolo)};
        await scatta(nome);
        scambio.destroy();
        await pausa(300);
        return letto;
    };
    esito.finestre = await cambio(AltTab.WindowSwitcherPopup, 'alt-tab');
    esito.app = await cambio(AltTab.AppSwitcherPopup, 'super-tab');
    class Molte extends AltTab.WindowSwitcherPopup {
        static {
            GObject.registerClass(this);
        }

        _getWindowList() {
            const due = super._getWindowList();
            return Array.from({length: 40}, (_, i) => due[i % due.length]);
        }
    }
    esito.molte = await cambio(Molte, 'alt-tab-40');

    // Attività: barra sulle anteprime, chiudi.
    await mouse.muovi(global.stage.width / 2, 60);
    Main.overview.show();
    await pausa(1500);
    const barre = () => tutti(Main.layoutManager.overviewGroup, a => a.name === 'frentani-anteprima' && a.mapped);
    esito.barre = barre().map(rettangolo);
    esito.anteprime = barre().map(b => rettangolo(b.get_parent().window_container));
    esito.titoli = barre().flatMap(testi);
    await scatta('anteprime');
    const da = barre()[0];
    await clicSu(da.get_last_child());
    await finche(() => app.get_windows().length === 1);
    esito.chiusa = app.get_windows().length === 1;
    await pausa(800);
    esito.restano = barre().length;
    // Una finestra trascinata sull'area di lavoro dopo.
    const miniature = tutti(Main.layoutManager.overviewGroup, classe('workspace-thumbnail')).filter(a => a.mapped);
    esito.miniature = miniature.map(rettangolo);
    if (miniature.length > 1) {
        await mouse.trascina(centro(barre()[0].get_parent()), centro(miniature[1]), async () => {});
        await pausa(900);
        esito.area = app.get_windows()[0].get_workspace().index();
        app.get_windows()[0].change_workspace_by_index(0, false);
        await pausa(600);
    }

    // E un'icona del dock lasciata su un'area apre lì l'app.
    const preferite = global.settings.get_strv('favorite-apps');
    global.settings.set_strv('favorite-apps', [app.id]);
    app.get_windows()[0].delete(global.get_current_time());
    await finche(() => !app.get_windows().length);
    await pausa(600);
    const fuori = new AltraFinestra();
    await fuori.apri();
    if (!Main.overview.visible)
        Main.overview.show();
    await pausa(1200);
    const aree = tutti(Main.layoutManager.overviewGroup, classe('workspace-thumbnail')).filter(a => a.mapped);
    await mouse.trascina(centro(iconaDi(app.id)), centro(aree.at(-1)), async () => {});
    await finche(() => app.get_windows().length, 80);
    esito.dalDock = [app.get_windows()[0]?.get_workspace().index() ?? null, aree.length - 1];
    fuori.chiudi();
    global.settings.set_strv('favorite-apps', preferite);
    await pausa(600);
    if (!Main.overview.visible)
        Main.overview.show();
    await pausa(900);

    // Ricerca: gruppi, primo già scelto, Tab, nessun risultato.
    const {_searchEntry: cerca, _searchController: ricerca, _appDisplay: griglia} = Main.overview._overview.controls;
    const vista = ricerca._searchResults;
    await mouse.tasto(Clutter.KEY_c);
    await mouse.tasto(Clutter.KEY_a);
    await finche(() => !vista.searchInProgress && uno('frentani-ricerca'), 60);
    await pausa(1200);
    esito.ricerca = {
        riquadro: rettangolo(uno('frentani-ricerca')),
        gruppi: tutti(vista, classe('frentani-ricerca-testa')).filter(a => a.mapped).map(a => testi(a)[0]),
        scelto: vista._defaultResult?.has_style_pseudo_class('selected'),
    };
    await scatta('ricerca');
    await mouse.tasto(Clutter.KEY_Tab);
    await pausa(300);
    const gruppo = vista._providers.findIndex(f => global.stage.key_focus && f.display.contains(global.stage.key_focus));
    esito.ricerca.dopoTab = [gruppo, vista._providers.filter(f => f.display.visible).length];
    // Un'estensione di Ubuntu propone sempre la ricerca sul web: qui valgono solo le app.
    vista._searchSettings.set_boolean('disable-external', true);
    await pausa(500);
    vista._providers.filter(f => f.appInfo).forEach(f => vista._unregisterProvider(f));
    cerca.set_text('zzqxw');
    await finche(() => !vista.searchInProgress && vista._statusContainer.visible, 60);
    await pausa(600);
    esito.ricerca.niente = vista._statusText.text;
    await scatta('ricerca-niente');
    cerca.set_text('');
    ricerca.reset();
    await pausa(500);

    // Cartella della griglia.
    Main.overview.dash.showAppsButton.checked = true;
    await pausa(1500);
    const cartella = griglia._orderedItems.find(v => v._folder);
    esito.cartella = Boolean(cartella);
    if (cartella) {
        cartella.open();
        await pausa(900);
        const {_viewBox: riquadro, _view: dentro} = cartella._dialog;
        esito.riquadroCartella = rettangolo(riquadro);
        esito.colonne = dentro._grid.layout_manager.columns_per_page;
        esito.icone = dentro._orderedItems.slice(0, 5).map(rettangolo);
        await scatta('cartella');
        cartella._dialog.popdown();
        await pausa(600);
    }
    Main.overview.hide();
    await pausa(900);
    return esito;
}

const uno_ = (radice_, nome) => tutti(radice_, classe(nome))[0];
async function provaBlocco() {
    const esito = {};
    const fonte = new MessageTray.Source({title: 'Posta', iconName: 'mail-unread-symbolic'});
    Main.messageTray.add(fonte);
    for (const titolo of ['Primo', 'Secondo', 'Terzo']) {
        fonte.addNotification(new MessageTray.Notification({source: fonte, title: titolo, body: 'testo riservato',
            privacyScope: MessageTray.PrivacyScope.USER}));
    }
    Main.screenShield.lock(false);
    await pausa(2500);
    // Dopo il blocco lo schermo si spegne: per la foto lo si riaccende.
    Main.screenShield._shortLightbox.lightOff();
    await pausa(300);
    const dialogo = Main.screenShield._dialog;
    const {_otherUserButton: altro} = dialogo;
    altro.visible = true;
    esito.dock = uno('frentani-dock-campo') !== null;
    esito.velo = dialogo._velo.opacity;
    esito.ora = rettangolo(dialogo._clock._time);
    esito.invito = [rettangolo(dialogo._clock._hint), dialogo._clock._hint.text];
    const riga = tutti(dialogo, classe('unlock-dialog-notification-source')).filter(a => a.mapped)[0];
    esito.avviso = riga ? [rettangolo(riga), testi(riga)] : null;
    await scatta('blocco');
    dialogo._showPrompt();
    await pausa(1500);
    esito.veloSblocco = dialogo._velo.opacity;
    esito.altro = [rettangolo(altro), altro.child.text, altro.reactive];
    esito.utente = [rettangolo(uno_(dialogo, 'user-icon')), rettangolo(uno_(dialogo, 'user-widget-label'))];
    esito.password = rettangolo(dialogo._authPrompt._entry);
    // Si provano i testi, non l'accesso: nessuna password viene inviata.
    const prompt = dialogo._authPrompt;
    prompt.setMessage(GLib.dgettext('gdm', 'Sorry, password authentication didn’t work. Please try again.'), 3);
    let massimo = 0;
    const segue = prompt._entry.connect('notify::translation-x', a => (massimo = Math.max(massimo, Math.abs(a.translation_x))));
    animazioni.wiggle(prompt._entry);
    await pausa(700);
    prompt._entry.disconnect(segue);
    esito.sposta = [Math.round(massimo), prompt._entry.translation_x, St.Settings.get().enable_animations];
    esito.errata = [prompt._message.text, rettangolo(prompt._message)];
    prompt._capsLockWarningLabel.show();
    const maiuscole = prompt._capsLockWarningLabel;
    maiuscole.remove_all_transitions();
    maiuscole.set({height: -1, opacity: 255});
    esito.maiuscole = maiuscole.text;
    await pausa(400);
    await scatta('sblocco');
    prompt.setMessage(GLib.dgettext('gnome-shell', '(or place finger on reader)'), 1);
    esito.impronta = prompt._message.text;
    Main.screenShield.deactivate(false);
    await pausa(800);
    fonte.destroy();
    esito.dockTorna = uno('frentani-dock-campo') !== null;
    return esito;
}

// Lo stile dell'accesso su elementi con le stesse classi di GDM: la schermata vera non parte mai.
async function provaAccesso() {
    const tema = St.ThemeContext.get_for_stage(global.stage).get_theme();
    const foglio = Gio.File.new_for_path(`${radice}/tema/accesso.css`);
    tema.load_stylesheet(foglio);
    const {width, height} = global.stage;
    const schermo = new St.Widget({style_class: 'login-dialog', width, height, layout_manager: new Clutter.BinLayout()});
    const colonna = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, x_expand: true, y_expand: true,
        x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER, style: 'spacing: 21px;'});
    const utente = new St.BoxLayout({style_class: 'user-widget vertical', orientation: Clutter.Orientation.VERTICAL});
    utente.add_child(new St.Bin({style_class: 'user-icon', width: 136, height: 136, x_align: Clutter.ActorAlign.CENTER,
        child: new St.Icon({icon_name: 'avatar-default-symbolic', icon_size: 84})}));
    utente.add_child(new St.Label({style_class: 'user-widget-label', text: 'Utente', x_align: Clutter.ActorAlign.CENTER}));
    const password = new St.Entry({style_class: 'login-dialog-prompt-entry', text: '••••••••'});
    const errore = new St.Label({style_class: 'login-dialog-message login-dialog-message-warning',
        text: 'Password non corretta, riprova', x_align: Clutter.ActorAlign.CENTER});
    const vista = new St.Bin({style_class: 'login-dialog-user-list-view'});
    vista.child = new St.BoxLayout({style_class: 'login-dialog-user-list'});
    const voce = new St.Button({style_class: 'login-dialog-user-list-item',
        child: new St.Label({style_class: 'user-widget-label', text: 'Altra persona'})});
    vista.child.add_child(voce);
    [utente, password, errore, vista].forEach(a => colonna.add_child(a));
    const sotto = new St.BoxLayout({style_class: 'login-dialog-bottom-button-group', x_expand: true, y_expand: true,
        x_align: Clutter.ActorAlign.END, y_align: Clutter.ActorAlign.END});
    for (const icon_name of ['cog-wheel-symbolic', 'org.gnome.Settings-accessibility-symbolic', 'system-shutdown-symbolic'])
        sotto.add_child(new St.Button({style_class: 'login-dialog-button', icon_name}));
    schermo.add_child(colonna);
    schermo.add_child(sotto);
    Main.uiGroup.add_child(schermo);
    await pausa(500);
    const colore = c => [c.red, c.green, c.blue];
    const esito = {fondo: colore(schermo.get_theme_node().get_background_color()), password: rettangolo(password).slice(2),
        errore: colore(errore.get_theme_node().get_foreground_color()), pulsante: rettangolo(sotto.get_first_child()).slice(2)};
    await scatta('accesso');
    schermo.destroy();
    tema.unload_stylesheet(foglio);
    return esito;
}

const PROVE = {
    accesso: provaAccesso,
    viste: provaViste,
    blocco: provaBlocco,
    dock: provaDock,
    indicatori: provaIndicatori,
    cattura: provaCattura,
    tastiera: provaTastiera,
    emoji: provaEmoji, lingua: provaLingua, accessibilita: provaAccessibilita, area: provaArea,
    barra: provaBarra,
};

async function tutto() {
    Object.assign(mouse, puntatore());
    Main.overview.hide();
    await pausa(500);
    const stato = {};
    for (const nome of GLib.getenv('FRENTANI_PARTI').split(',')) {
        await mouse.muovi(200, 500);
        stato[nome] = await PROVE[nome]();
    }
    GLib.file_set_contents(`${cartella}/barra.json`, JSON.stringify(stato));
    global.context.terminate();
}

export function avvia() {
    fingiAppInBackground();
    GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 5000, () => tutto().catch(errore => {
        console.error(`JS ERROR nella prova: ${errore}\n${errore?.stack}`);
        global.context.terminate();
    }));
}
