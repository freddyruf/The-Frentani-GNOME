"""Quello che la scrivania chiede a File: File parte come servizio, senza finestre."""
import ctypes
import json
import os
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk  # noqa: E402


def finestre():
    return [w for w in Gtk.Window.get_toplevels() if w.get_mapped()]


def chiedi(app, cosa, file, altro=''):
    app.activate_action('scrivania', GLib.Variant('(sass)', (cosa, [f.as_uri() for f in file], altro)))


def prova(app, b):
    e, casa = b.esito, b.casa
    e['finestre'] = len(finestre())
    detti, risposta = [], [False]

    def messaggio(titolo, testo, pulsante, premuto=None):
        detti.append([titolo, testo, pulsante])
        if risposta[0] and premuto:
            premuto()
    app.scrivania.messaggio = messaggio
    scrivania, progetti = casa / 'Desktop', casa / 'Desktop/Progetti'
    uno, due, tre = (scrivania / n for n in ('Relazione.pdf', 'Appunti.txt', 'Schizzo.png'))

    def stato():
        return list(app.get_action_state('scrivania-storia').unpack())
    e['stato vuoto'] = stato()

    # Spostare in una cartella; il pulsante Annulla riporta tutto indietro.
    chiedi(app, 'sposta', [uno, due, tre], progetti.as_uri())
    yield lambda: len(detti) == 1
    e['spostati'] = detti[-1]
    e['dentro'] = sorted(f.name for f in progetti.iterdir())
    e['stato'] = stato()
    chiedi(app, 'annulla', [])
    yield lambda: len(detti) == 2
    e['annullato'] = [detti[-1][0], uno.exists() and due.exists() and tre.exists(), stato()]
    chiedi(app, 'ripeti', [])
    yield lambda: len(detti) == 3
    e['ripetuto'] = [detti[-1][0], uno.exists()]
    risposta[0] = True
    chiedi(app, 'annulla', [])
    yield lambda: len(detti) == 4
    chiedi(app, 'sposta', [uno], progetti.as_uri())
    yield lambda: len(detti) == 6  # spostato, poi premuto Annulla
    e['uno solo'] = [detti[-2], uno.exists()]
    risposta[0] = False

    chiedi(app, 'copia', [uno], progetti.as_uri())
    yield lambda: len(detti) == 7
    e['copiato'] = [detti[-1], uno.exists(), (progetti / uno.name).exists()]

    # Rinominare: il nome occupato non sovrascrive mai.
    chiedi(app, 'rinomina', [due], 'Schizzo.png')
    yield lambda: finestre()
    e['nome usato'] = b.scritte()
    b.foto('nome-usato')
    e['non sovrascritto'] = due.exists() and tre.read_text() == 'Schizzo.png'
    b.premi('Chiudi')
    yield lambda: not finestre()
    chiedi(app, 'rinomina', [due], 'Note.txt')
    yield lambda: (scrivania / 'Note.txt').exists()
    e['rinominato'] = [due.exists(), stato()[0]]

    # Eliminare chiede conferma: Annulla ha il fuoco.
    nota = scrivania / 'Note.txt'
    chiedi(app, 'elimina', [nota])
    yield lambda: finestre()
    yield .3
    e['elimina'] = b.scritte()
    e['fuoco'] = b.scritte(b.finestra.get_focus())
    b.foto('elimina')
    e['ancora qui'] = nota.exists()
    b.premi('Elimina')
    yield lambda: not nota.exists()
    yield lambda: not finestre()

    chiedi(app, 'comprimi', [uno, tre])
    yield lambda: finestre()
    yield .3
    b.foto('comprimi')
    b.premi('Crea')
    yield lambda: (scrivania / 'Archivio.zip').exists()
    yield lambda: len(detti) == 8
    e['archivio'] = detti[-1]
    yield lambda: not finestre()

    chiedi(app, 'proprieta', [uno])
    yield lambda: finestre()
    yield .3
    e['proprieta'] = b.scritte()
    b.foto('proprieta')
    b.premi('Chiudi')
    yield lambda: not finestre()

    chiedi(app, 'apri-con', [uno])
    yield lambda: finestre()
    yield .3
    e['apri con'] = b.scritte()
    b.foto('apri-con')
    b.premi('Annulla')
    yield lambda: not finestre()

    # Una cartella nuova con la selezione dentro.
    chiedi(app, 'raccogli', [uno, tre])
    yield lambda: finestre()
    yield .3
    e['raccogli'] = b.scritte()
    b.foto('raccogli')
    campo = b.tutti(Gtk.Entry)[0]
    campo.set_text('Raccolta')
    b.premi('Crea')
    yield lambda: (scrivania / 'Raccolta/Schizzo.png').exists() and (scrivania / 'Raccolta/Relazione.pdf').exists()
    yield lambda: not finestre()

    # Cartella nuova nel punto del clic, e collegamento (trascinare con Alt).
    chiedi(app, 'cartella', [scrivania], '620,310')
    yield lambda: finestre()
    yield .3
    e['cartella'] = [b.scritte()[0], b.tutti(Gtk.Entry)[0].get_text()]
    b.premi('Crea')
    nata = scrivania / 'Senza titolo'
    yield lambda: nata.is_dir()
    yield lambda: not finestre()
    chiedi(app, 'collega', [progetti], nata.as_uri())
    yield lambda: (nata / 'Progetti').is_symlink()

    # Quello che non si capisce non fa niente.
    prima = sorted(f.name for f in scrivania.iterdir())
    chiedi(app, '__init__', [tre])
    yield .2
    e['ignoto'] = prima == sorted(f.name for f in scrivania.iterdir())


def cestino(app, b):
    e, scrivania = b.esito, b.casa / 'Desktop'
    detti = []
    app.scrivania.messaggio = lambda titolo, testo, pulsante, premuto=None: detti.append([titolo, testo, pulsante])
    uno, due = scrivania / 'Relazione.pdf', scrivania / 'Appunti.txt'
    chiedi(app, 'cestina', [uno])
    yield lambda: detti
    e['cestinato'] = [detti[-1], uno.exists()]
    chiedi(app, 'cestina', [uno, due])
    yield lambda: finestre()
    e['non esiste'] = b.scritte()
    b.premi('Chiudi')
    yield lambda: not finestre()


def occupato(operazione, processi):
    """Il segnale come lo manda GIO: da Python l'elenco dei processi non passa."""
    glib, gobject = ctypes.CDLL('libglib-2.0.so.0'), ctypes.CDLL('libgobject-2.0.so.0')
    glib.g_array_new.restype = ctypes.c_void_p
    elenco = ctypes.c_void_p(glib.g_array_new(0, 0, 4))
    glib.g_array_append_vals(elenco, (ctypes.c_int * len(processi))(*processi), len(processi))
    scelte = (ctypes.c_char_p * 3)(b'Unmount Anyway', b'Cancel', None)
    gobject.g_signal_emit_by_name(ctypes.c_void_p(hash(operazione)), b'show-processes', b'Volume is busy', elenco, scelte)


def disco(app, b):
    from gestore_file import dischi
    app.hold()  # qui non passa dall’azione, che tiene acceso il servizio
    e = b.esito
    scelte = []

    class Finto:
        """Un disco in uso: smontarlo chiede che fare con i programmi."""

        def get_name(self):
            return 'Disco dati'

        def unmount_with_operation(self, _modi, operazione, _annulla, fatto):
            self.operazione, self.fatto = operazione, fatto
            operazione.connect('reply', lambda _o, r: scelte.append([r, operazione.get_choice()]))
            occupato(operazione, [os.getpid()])
    finto = Finto()
    dischi.smonta(app.scrivania.ospite, finto, False, lambda *_: None)
    yield lambda: finestre()
    yield .3
    e['occupato'] = b.scritte()
    e['fuoco'] = b.scritte(b.finestra.get_focus())
    b.foto('disco-occupato')
    b.premi('Smonta comunque')
    yield lambda: scelte
    yield lambda: not finestre()
    occupato(finto.operazione, [os.getpid()])
    yield lambda: finestre()
    yield .3
    b.finestra.close()
    yield lambda: len(scelte) == 2
    e['scelte'] = [[int(r), c] for r, c in scelte]


def formatta(app, b):
    """Con un UDisks2 finto sul bus privato (finto_udisks.py): qui non si tocca nessun disco."""
    registro = b.base / 'udisks.json'
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    subprocess.Popen([sys.executable, str(Path(__file__).with_name('finto_udisks.py')), str(registro)])
    from gestore_file import dischi
    e, detti = b.esito, []
    app.hold()
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    yield lambda: bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'NameHasOwner',
                                GLib.Variant('(s)', ('org.freedesktop.UDisks2',)), None, 0, -1, None).unpack()[0]
    # Prima di tutto: il bus «di sistema» che userà File è davvero quello finto.
    assert Gio.bus_get_sync(Gio.BusType.SYSTEM, None).get_guid() == bus.get_guid(), 'bus vero: mi fermo'
    app.scrivania.messaggio = lambda titolo, testo, pulsante, premuto=None: detti.append([titolo, testo, pulsante])
    ospite = app.scrivania.ospite

    def apri(dispositivo):
        ospite.dischi_di_sistema(dispositivo)

    apri('/dev/finto-sistema')
    yield lambda: finestre()
    e['sistema'] = b.scritte()
    b.premi('Chiudi')
    yield lambda: not finestre()

    for nuovo in ('Vietato', 'Vacanze'):
        apri('/dev/finto-chiavetta')
        yield lambda: finestre()
        yield .3
        vai = next(p for p in b.tutti(Gtk.Button, 'distruttivo'))
        nome, conferma = b.tutti(Gtk.Entry)
        e['prima'] = [vai.get_sensitive(), registro.exists()] if nuovo == 'Vietato' else e['prima']
        e['tipi'] = [t.get_string(i) for t in [b.tutti(Gtk.DropDown)[0].get_model()] for i in range(t.get_n_items())]
        nome.set_text('Un nome lunghissimo per ext4')
        conferma.set_text('Disco dati')
        yield .1
        e['nome lungo'] = [vai.get_sensitive(), any('16 lettere' in s for s in b.scritte())]
        nome.set_text(nuovo)
        conferma.set_text('disco dati')
        e['quasi'] = vai.get_sensitive()
        conferma.set_text('Disco dati')
        yield .1
        b.foto('formatta')
        b.premi('Formatta')
        if nuovo == 'Vietato':
            yield lambda: 'Serve la password di un amministratore.' in b.scritte()
            b.premi('Chiudi')
            yield lambda: not finestre()
    yield lambda: detti
    e['detto'] = detti[-1]
    e['chiamate'] = json.loads(registro.read_text())
