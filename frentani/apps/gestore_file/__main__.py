import os
import sys
import threading
from pathlib import Path

from gi.repository import Gio, GLib

from comune import App, impostazioni

from .modello import Etichette
from .operazioni import Storia

QUI = Path(__file__).resolve().parent
# «Mostra nella cartella» delle altre app.
GESTORE = 'org.freedesktop.FileManager1'
METODI = ''.join(f'<method name="{m}"><arg type="as" direction="in"/><arg type="s" direction="in"/></method>'
                 for m in ('ShowItems', 'ShowFolders', 'ShowItemProperties'))


class File(App):
    def __init__(self):
        super().__init__('org.frentani.File', [QUI / 'stile.css'], Gio.ApplicationFlags.HANDLES_OPEN)
        # Chiusa l'ultima finestra resta pronto dieci minuti: riaprendolo non si aspettano Python e GTK.
        # shortcut: ogni finestra chiusa lascia ~2 MB finché vive; se pesasse, abbassare i minuti.
        self.set_inactivity_timeout(10 * 60 * 1000)

    def do_dbus_register(self, bus, percorso):
        nodo = Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="{GESTORE}">{METODI}</interface></node>')
        bus.register_object_with_closures2('/org/freedesktop/FileManager1', nodo.interfaces[0], self._chiamata, None, None)
        Gio.bus_own_name_on_connection(bus, GESTORE, Gio.BusNameOwnerFlags.NONE, None, None)
        return App.do_dbus_register(self, bus, percorso)

    def _chiamata(self, _bus, _chi, _percorso, _interfaccia, metodo, argomenti, risposta):
        file = [Gio.File.new_for_uri(u) for u in argomenti.unpack()[0] if '://' in u]
        gruppi = {}
        for f in file:
            sopra = None if metodo == 'ShowFolders' else f.get_parent()
            gruppi.setdefault((sopra or f).get_uri(), []).append(f if sopra else None)
        for cartella, dentro in gruppi.items():
            finestra = self._finestra(Gio.File.new_for_uri(cartella))
            if dentro[0]:
                finestra.scheda().scegli({f.get_uri() for f in dentro}, 100)
                if metodo == 'ShowItemProperties':
                    finestra.proprieta_di(*dentro)
        risposta.return_value(None)

    def do_startup(self):
        App.do_startup(self)
        self.regole = impostazioni('org.frentani.file', QUI)
        self.etichette = Etichette(Path(GLib.get_user_data_dir()) / 'frentani/etichette.json')
        self.storia, self.taglio = Storia(), set()
        self.coda = threading.Lock()  # Una copia alla volta.
        from .scrivania import Scrivania
        self.scrivania = Scrivania(self)
        if self.get_flags() & Gio.ApplicationFlags.IS_SERVICE:
            # Avviato dal bus starebbe nell'unità del bus: con una sua, Risorse lo mostra tra le app.
            from gi.repository import GnomeDesktop
            GnomeDesktop.start_systemd_scope(self.get_application_id(), os.getpid(), None, None, None, None)

    def do_activate(self):
        self._apri(None)

    def do_open(self, file, _quanti, _nota):
        for f in file:
            self._apri(f)

    def _finestra(self, cartella):
        from .finestra import Finestra
        finestra = Finestra(self, cartella)
        finestra.present()
        return finestra

    def _apri(self, file):
        scegli = None
        if file and file.query_file_type(Gio.FileQueryInfoFlags.NONE, None) == Gio.FileType.REGULAR:
            file, scegli = file.get_parent(), file.get_uri()
        finestra = self._finestra(file)
        if scegli:
            finestra.scheda().scegli({scegli})


GLib.set_prgname('org.frentani.File')
sys.exit(File().run(sys.argv))
