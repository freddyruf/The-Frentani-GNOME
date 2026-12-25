/* Il menu della scrivania di Figma (48:4674): quattro azioni rapide e poi le voci.
 * Si riusano le voci dell'estensione, con i loro collegamenti: cambia solo l'ordine. */
/* exported testo, riordina, menuFile, vestiRinomina, controllaNome, chiediCosaFare */
'use strict';
// Il catalogo «frentani» sta accanto all'overlay della Shell (vedi frentani/testi.js).
const overlay = /\/org\/gnome\/shell=([^:]+)/.exec(imports.gi.GLib.getenv('G_RESOURCE_OVERLAYS') || '');
if (overlay)
    imports.gettext.bindtextdomain('frentani', `${imports.gi.GLib.path_get_dirname(overlay[1])}/share/locale`);
var _ = testo => imports.gettext.domain('frentani').gettext(testo);
var T_ = _; // per i ritocchi ai file dell'estensione
function formato(testo, ...valori) {
    let i = 0;
    return testo.replace(/\{\}/g, () => String(valori[i++]));
}

const {Gdk, Gio, Gtk, Pango} = imports.gi;
const Prefs = imports.preferences;
const DesktopIconsUtil = imports.desktopIconsUtil;
const DBusUtils = imports.dbusUtils;
const Operazioni = imports.operazioniFrentani;

const DIMENSIONI = [['tiny', _('Piccola')], ['small', _('Normale')], ['standard', _('Grande')], ['large', _('Molto grande')]];

// Quanto è grande il carattere dell'utente rispetto a Inter 11, dimensione del testo compresa.
function testo() {
    const {gtk_font_name: nome, gtk_xft_dpi: punti} = Gtk.Settings.get_default();
    const corpo = Pango.FontDescription.from_string(nome).get_size() / Pango.SCALE || 11;
    return corpo / 11 * (punti > 0 ? punti / 1024 / 96 : 1);
}

function vesti(voce, icona, testo, verticale = false, scorciatoia = '') {
    const figlio = voce.get_child();
    if (figlio)
        voce.remove(figlio);
    const riga = new Gtk.Box({
        orientation: verticale ? Gtk.Orientation.VERTICAL : Gtk.Orientation.HORIZONTAL,
        spacing: verticale ? 8 : 13,
    });
    const immagine = new Gtk.Image({icon_name: icona, pixel_size: 16});
    riga.pack_start(immagine, false, false, 0);
    riga.pack_start(new Gtk.Label({label: testo, xalign: verticale ? 0.5 : 0}), true, true, 0);
    if (scorciatoia) {
        const tasti = new Gtk.Label({label: scorciatoia});
        tasti.get_style_context().add_class('scorciatoia');
        riga.pack_end(tasti, false, false, 0);
    }
    voce.add(riga);
    voce.get_accessible().set_name(testo);
    riga.show_all();
}

function dimensioni() {
    const menu = DesktopIconsUtil.createDesktopMenu();
    let gruppo = null;
    for (const [valore, testo] of DIMENSIONI) {
        const voce = new Gtk.RadioMenuItem({label: testo});
        if (gruppo)
            voce.join_group(gruppo);
        gruppo = gruppo ?? voce;
        voce.set_active(Prefs.desktopSettings.get_string('icon-size') === valore);
        voce.connect('toggled', () => {
            if (voce.get_active())
                Prefs.desktopSettings.set_string('icon-size', valore);
        });
        menu.add(voce);
    }
    menu.show_all();
    return menu;
}

/* Ordina icone (48:4850): i quattro ordini, poi in ordine da sole e allineate. */
function ordini(gestore, menu, allinea) {
    const {_radioName: nome, _radioTimeName: data, _radioSizeName: dimensione, _radioKindName: tipo,
        _radioDescName: rovescio, _keepArrangedMenuItem: sempre, _keepStackedMenuItem: pile} = gestore;
    menu.get_children().forEach(v => menu.remove(v));
    [[nome, _('Per nome')], [data, _('Per data')], [dimensione, _('Per dimensione')], [tipo, _('Per tipo')],
        [sempre, _('Disposizione automatica')], [allinea, _('Allinea alla griglia')], [pile, _('Raggruppa per tipo')]].forEach(([voce, testo]) => {
        voce.label = testo;
        menu.add(voce);
        voce.show();
    });
    menu.insert(new Gtk.SeparatorMenuItem({visible: true}), 4);
    // Fuori dal disegno: si vedono solo se sono già in uso, per poterli togliere.
    for (const [voce, visibile] of [[pile, gestore.keepStacked], [sempre, !gestore.keepStacked], [allinea, !gestore.keepStacked]])
        voce.set({visible: visibile, no_show_all: !visibile});
    if (rovescio.get_active()) {
        rovescio.label = _('Per nome, dalla Z');
        menu.insert(rovescio, 1);
        rovescio.show();
    }
    // Scegliere l'ordine già attivo rimette a posto le icone spostate a mano.
    [nome, data, dimensione, tipo].filter(v => v.get_active())
        .forEach(v => v.connect('activate', () => v.get_active() && !gestore.keepStacked && gestore.doSorts(true)));
}

function riordina(gestore) {
    const menu = gestore._menu;
    const voci = menu.get_children().filter(v => !(v instanceof Gtk.SeparatorMenuItem));
    // Se un aggiornamento cambia il menu, resta quello dell'estensione.
    if (voci.length !== 13) {
        print(`Frentani: menu della scrivania diverso dal previsto (${voci.length} voci)`);
        return;
    }
    const [cartella, documento, incolla, annulla, ripeti, tutto, allinea, ordina,
        mostra, terminale, sfondo, impostazioni, schermo] = voci;
    menu.get_children().forEach(v => menu.remove(v));

    [[cartella, 'list-add-symbolic', _('Cartella')], [incolla, 'edit-paste-symbolic', _('Incolla')],
        [tutto, 'object-select-symbolic', _('Tutto')], [terminale, 'utilities-terminal-symbolic', _('Terminale')]]
        .forEach(([voce, icona, testo], colonna) => {
            vesti(voce, icona, testo, true);
            voce.get_style_context().add_class('rapida');
            menu.attach(voce, colonna, colonna + 1, 0, 1);
        });

    const dimensione = new Gtk.MenuItem();
    dimensione.set_submenu(dimensioni());
    vesti(documento, 'document-edit-symbolic', _('Nuovo documento  ›'));
    vesti(ordina, 'pan-down-symbolic', _('Ordina icone  ›'));
    vesti(dimensione, 'checkbox-symbolic', _('Dimensione icone  ›'));
    vesti(annulla, 'edit-undo-symbolic', _('Annulla'), false, _('Ctrl+Z'));
    vesti(ripeti, 'edit-redo-symbolic', _('Ripeti'), false, _('Ctrl+Maiusc+Z'));
    vesti(mostra, 'mark-location-symbolic', _('Mostra in File'));
    vesti(sfondo, 'weather-clear-night-symbolic', _('Cambia sfondo…'));
    vesti(schermo, 'display-brightness-symbolic', _('Impostazioni schermo…'));
    vesti(impostazioni, 'emblem-system-symbolic', _('Impostazioni'));

    ordini(gestore, ordina.get_submenu(), allinea);

    let riga = 1;
    const metti = voce => {
        menu.attach(voce, 0, 4, riga, riga + 1);
        riga++;
    };
    const linea = () => metti(new Gtk.SeparatorMenuItem());
    linea();
    [annulla, ripeti, documento, ordina, dimensione, mostra].forEach(metti);
    linea();
    [sfondo, schermo, impostazioni].forEach(metti);
    menu.show_all();
}

/* I menu di un file, una cartella, il cestino, un disco, più elementi (53:32364 e seguenti). */
function menuFile(voci, icona, evento, sullIcona) {
    // Le pile per tipo di file restano col menu dell'estensione.
    if (icona.isStackMarker)
        return false;
    const gestore = voci._desktopManager;
    const scelti = gestore.getCurrentSelection(false) ?? [icona];
    const indirizzi = scelti.map(i => i.uri);
    const uno = scelti.length === 1;
    const speciali = scelti.some(i => i.isSpecial);
    voci._menu?.destroy();
    const menu = voci._menu = DesktopIconsUtil.createDesktopMenu(['fileitemmenu']);
    menu.connect_after('selection-done', () => {
        menu.destroy();
        if (voci._menu === menu)
            voci._menu = null;
    });

    let riga = 0;
    const metti = voce => {
        menu.attach(voce, 0, 6, riga, riga + 1);
        riga++;
        return voce;
    };
    const linea = () => metti(new Gtk.SeparatorMenuItem());
    const voce = (simbolo, testo, azione, tasti = '') => {
        const nuova = new Gtk.MenuItem();
        vesti(nuova, simbolo, testo, false, tasti);
        nuova.connect('activate', azione);
        return metti(nuova);
    };
    const chiedi = (cosa, altro) => () => Operazioni.chiedi(cosa, indirizzi, altro);
    const terminale = () => voce('utilities-terminal-symbolic', _('Apri nel terminale'),
        () => DesktopIconsUtil.launchTerminal(icona.path ?? icona.file.get_path(), null));
    const proprieta = () => voce('dialog-information-symbolic', _('Proprietà'), chiedi('proprieta'), _('Alt+Invio'));

    if (!speciali) {
        [['edit-cut-symbolic', _('Taglia'), () => gestore.doCut()], ['edit-copy-symbolic', _('Copia'), () => gestore.doCopy()],
            ['user-trash-symbolic', _('Cestina'), () => gestore.doTrash()]].forEach(([simbolo, testo, azione], n) => {
            const rapida = new Gtk.MenuItem();
            vesti(rapida, simbolo, testo, true);
            rapida.get_style_context().add_class('rapida');
            rapida.connect('activate', azione);
            menu.attach(rapida, n * 2, n * 2 + 2, 0, 1);
        });
        riga = 1;
        linea();
    }
    voce('pan-end-symbolic', _('Apri'), () => voci._doMultiOpen(), _('Invio'));

    if (icona.isTrash && uno) {
        voce('user-trash-symbolic', _('Svuota cestino…'), () => gestore.doEmptyTrash());
    } else if (icona.isDrive && uno) {
        if (icona.file.get_path())
            terminale();
        linea();
        if (icona.canUnmount)
            voce('media-playback-stop-symbolic', _('Smonta'), chiedi('smonta'));
        if (icona.canEject)
            voce('media-eject-symbolic', _('Espelli'), chiedi('espelli'));
        if (icona._custom?.get_volume?.()?.get_identifier('unix-device'))
            voce('drive-harddisk-symbolic', _('Formatta…'), chiedi('formatta'));
    } else if (!speciali) {
        const cartelle = scelti.some(i => i.isDirectory);
        if (uno && !icona.isDirectory) {
            voce('view-more-symbolic', _('Apri con…'), chiedi('apri-con'));
            if (icona.attributeCanExecute && !icona.isValidDesktopFile && icona.execLine &&
                Gio.content_type_can_be_executable(icona.attributeContentType))
                voce('system-run-symbolic', _('Esegui come programma'), () => DesktopIconsUtil.spawnCommandLine(`"${icona.execLine}"`));
            if (icona.trustedDesktopFile && DBusUtils.discreteGpuAvailable)
                voce('video-display-symbolic', _('Avvia con la scheda grafica dedicata'), () => icona.doDiscreteGpu());
            if (icona.isValidDesktopFile && !gestore.writableByOthers && !icona.writableByOthers)
                voce('security-high-symbolic', icona.trustedDesktopFile ? _('Non consentire l’avvio') : _('Consenti l’avvio'),
                    () => icona.onAllowDisallowLaunchingClicked());
            if (gestore.autoAr.fileIsCompressed(icona.fileName))
                voce('extract-archive-symbolic', _('Estrai qui'), chiedi('estrai'));
        }
        if (uno && icona.isDirectory) {
            terminale();
            gestore._updateClipBoard();
            const appunti = gestore._clipboardFiles, taglia = gestore._isCut;
            voce('edit-paste-symbolic', _('Incolla nella cartella'),
                () => Operazioni.chiedi(taglia ? 'sposta' : 'copia', appunti, icona.uri)).set_sensitive(!!appunti?.length);
        }
        if (uno && icona.canRename)
            voce('document-edit-symbolic', _('Rinomina…'), () => gestore.doRename(icona, false), 'F2');
        if (!uno)
            voce('folder-new-symbolic', _('Cartella con la selezione'), chiedi('raccogli'));
        voce('package-x-generic-symbolic', _('Comprimi…'), chiedi('comprimi'));
        // xdg-email allega solo file.
        if (!cartelle)
            voce('mail-send-symbolic', _('Invia per e-mail…'), () => voci._mailFilesFromSelection());
        const script = voci._scriptsMonitor.createMenu();
        if (script)
            voce('system-run-symbolic', _('Script  ›'), () => {}).set_submenu(script);
        linea();
        voce('dialog-warning-symbolic', _('Elimina definitivamente…'), chiedi('elimina'), _('Maiusc+Canc'));
    } else if (uno) {
        terminale();
    }
    proprieta();
    menu.show_all();
    if (sullIcona)
        menu.popup_at_widget(icona.container, Gdk.Gravity.CENTER, Gdk.Gravity.NORTH_WEST, evento);
    else
        menu.popup_at_pointer(evento);
    return true;
}

/* Il riquadro di F2 (53:32209): titolo, nome, errore sotto, Annulla e Rinomina. */
function vestiRinomina(riquadro, griglia, titolo) {
    riquadro._popover.get_style_context().add_class('rinomina-frentani');
    titolo.label = riquadro._fileItem.isDirectory ? _('Rinomina cartella') : _('Rinomina file');
    titolo.get_style_context().add_class('titolo');
    griglia.set({row_spacing: 8, column_spacing: 8, margin: 13, column_homogeneous: true});
    griglia.remove(riquadro._textArea);
    griglia.remove(riquadro._button);
    griglia.attach(riquadro._textArea, 0, 1, 2, 1);
    riquadro._errore = new Gtk.Label({xalign: 0, no_show_all: true, wrap: true, max_width_chars: 36});
    riquadro._errore.get_style_context().add_class('errore');
    griglia.attach(riquadro._errore, 0, 2, 2, 1);
    const annulla = new Gtk.Button({label: _('Annulla')});
    riquadro.connectSignal(annulla, 'clicked', () => riquadro.closeWindow());
    griglia.attach(annulla, 0, 3, 1, 1);
    riquadro._button.label = _('Rinomina');
    griglia.attach(riquadro._button, 1, 3, 1, 1);
    riquadro._textArea.get_accessible().set_name(titolo.label);
}

function controllaNome(riquadro) {
    const testo = riquadro._textArea.text, uguale = testo === riquadro._fileItem.fileName;
    let errore = '';
    if (testo.includes('/'))
        errore = _('Il nome non può contenere «/».');
    else if (testo === '.' || testo === '..')
        errore = formato(_('«{}» è un nome riservato.'), testo);
    else if (testo && !uguale && !riquadro._button.sensitive)
        errore = riquadro._fileItem.isDirectory ? _('Esiste già una cartella con questo nome.') : _('Esiste già un file con questo nome.');
    riquadro._errore.label = errore;
    riquadro._errore.visible = !!errore;
    if (errore)
        riquadro._button.sensitive = false;
    const stile = riquadro._textArea.get_style_context();
    errore ? stile.add_class('sbagliato') : stile.remove_class('sbagliato');
}

/* Trascinando con Alt si sceglie qui che cosa fare. */
function chiediCosaFare(indirizzi, dove) {
    const menu = DesktopIconsUtil.createDesktopMenu();
    let riga = 0;
    for (const [cosa, simbolo, testo] of [['sposta', 'edit-cut-symbolic', _('Sposta qui')],
        ['copia', 'edit-copy-symbolic', _('Copia qui')], ['collega', 'insert-link-symbolic', _('Crea collegamento')]]) {
        const voce = new Gtk.MenuItem();
        vesti(voce, simbolo, testo);
        voce.connect('activate', () => Operazioni.chiedi(cosa, indirizzi, dove));
        menu.attach(voce, 0, 1, riga, riga + 1);
        riga++;
    }
    menu.connect_after('selection-done', () => menu.destroy());
    menu.show_all();
    menu.popup_at_pointer(null);
}
