/* Le operazioni sui file della scrivania le fa la nostra app File (gestore_file/scrivania.py),
 * con i suoi dialoghi e il suo Annulla, al posto di Nautilus. */
/* exported sostituisci, chiedi, tagliati */
'use strict';
// Il catalogo «frentani» sta accanto all'overlay della Shell (vedi frentani/testi.js).
const overlay = /\/org\/gnome\/shell=([^:]+)/.exec(imports.gi.GLib.getenv('G_RESOURCE_OVERLAYS') || '');
if (overlay)
    imports.gettext.bindtextdomain('frentani', `${imports.gi.GLib.path_get_dirname(overlay[1])}/share/locale`);
var _ = testo => imports.gettext.domain('frentani').gettext(testo);
const ngettext = (uno, molti, n) => imports.gettext.domain('frentani').ngettext(uno, molti, n);

const {Gio, GioUnix, GLib} = imports.gi;
const DesktopIconsUtil = imports.desktopIconsUtil;
const Enums = imports.enums;

const NOME = 'org.frentani.File';
let presente = false, avviata = false, coda = [];

Gio.bus_watch_name(Gio.BusType.SESSION, NOME, Gio.BusNameWatcherFlags.NONE, () => {
    presente = true;
    coda.splice(0).forEach(dati => attiva(dati));
}, () => {
    presente = avviata = false;
});

function attiva(dati) {
    Gio.DBus.session.call(NOME, '/org/frentani/File', 'org.gtk.Actions', 'Activate',
        new GLib.Variant('(sava{sv})', ['scrivania', [dati], {}]), null,
        Gio.DBusCallFlags.NO_AUTO_START, -1, null, (bus, esito) => {
            try {
                bus.call_finish(esito);
            } catch (e) {
                console.error(e, 'Frentani: File non risponde');
            }
        });
}

function avvia() {
    if (avviata)
        return;
    avviata = true;
    // Avviata da qui e non dal bus: così ha lo stesso schermo della scrivania.
    const app = GioUnix.DesktopAppInfo.new(`${NOME}.desktop`);
    const [, argomenti] = GLib.shell_parse_argv(app.get_commandline().replace(/ %[a-zA-Z]/g, ''));
    DesktopIconsUtil.trySpawn(GLib.get_home_dir(), [...argomenti, '--gapplication-service'],
        DesktopIconsUtil.getFilteredEnviron());
}

function chiedi(cosa, indirizzi = [], altro = '') {
    const dati = new GLib.Variant('(sass)', [cosa, indirizzi, altro]);
    if (presente) {
        attiva(dati);
        return;
    }
    coda.push(dati);
    avvia();
}

function storia() {
    if (!presente)
        return ['', ''];
    try {
        const [[, , stato]] = Gio.DBus.session.call_sync(NOME, '/org/frentani/File', 'org.gtk.Actions', 'Describe',
            new GLib.Variant('(s)', ['scrivania-storia']), new GLib.VariantType('((bgav))'),
            Gio.DBusCallFlags.NO_AUTO_START, 300, null).deepUnpack();
        return stato[0].deepUnpack();
    } catch (e) {
        return ['', ''];
    }
}

function tagliati(indirizzi, annulla) {
    Gio.DBus.session.call('org.gnome.Shell', '/org/frentani/Messaggio', 'org.frentani.Messaggio', 'Mostra',
        new GLib.Variant('(sss)', [ngettext('%d elemento pronto da incollare', '%d elementi pronti da incollare', indirizzi.length)
                .replace('%d', indirizzi.length),
            ngettext('Incollalo in una cartella con Ctrl+V', 'Incollali in una cartella con Ctrl+V', indirizzi.length), _('Annulla')]),
        new GLib.VariantType('(b)'), Gio.DBusCallFlags.NO_AUTO_START, 60000, null, (bus, esito) => {
            try {
                if (bus.call_finish(esito).deepUnpack()[0])
                    annulla();
            } catch (e) {
                console.error(e, 'Frentani: messaggio non mostrato');
            }
        });
}

/* Stessi nomi delle chiamate a Nautilus: il resto dell'estensione non cambia. */
function sostituisci(operazioni) {
    Object.assign(operazioni, {
        isAvailable: true,
        MoveURIsRemote: (file, dove) => chiedi('sposta', file, dove),
        CopyURIsRemote: (file, dove) => chiedi('copia', file, dove),
        RenameURIRemote: (file, nome) => chiedi('rinomina', [file], nome),
        TrashURIsRemote: file => chiedi('cestina', file),
        DeleteURIsRemote: file => chiedi('elimina', file),
        EmptyTrashRemote: () => chiedi('svuota'),
        UndoRemote: () => chiedi('annulla'),
        RedoRemote: () => chiedi('ripeti'),
        ShowItemPropertiesRemote: file => file?.length && chiedi('proprieta', file),
        ShowItemsRemote: file => chiedi('mostra', file),
        UndoStatus() {
            const [indietro, avanti] = storia();
            return indietro ? Enums.UndoStatus.UNDO : avanti ? Enums.UndoStatus.REDO : Enums.UndoStatus.NONE;
        },
    });
}
