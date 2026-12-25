"""App di chat finta: manda un avviso con risposta in linea e scrive nel registro ciò che le torna."""
import sys

from gi.repository import Gio, GLib

registro = open(sys.argv[1], 'a', buffering=1)
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
POSTO = ('org.freedesktop.Notifications', '/org/freedesktop/Notifications', 'org.freedesktop.Notifications')


def chiama(metodo, argomenti=None):
    return bus.call_sync(*POSTO, metodo, argomenti, None, Gio.DBusCallFlags.NONE, 10000, None).unpack()


bus.signal_subscribe(None, POSTO[2], None, POSTO[1], None, Gio.DBusSignalFlags.NONE,
                     lambda _b, _s, _p, _i, nome, valori: registro.write(f'{nome} {valori.unpack()}\n'))
registro.write(f'capacita {"inline-reply" in chiama("GetCapabilities")[0]}\n')


def manda(titolo, testo, azioni, altro=None):
    ident, = chiama('Notify', GLib.Variant('(susssasa{sv}i)', (
        'Chat', 0, 'user-available-symbolic', titolo, testo, azioni, altro or {}, -1)))
    registro.write(f'id {titolo} {ident}\n')


manda('Resta qui', 'Registrazione in corso.', [], {'resident': GLib.Variant('b', True)})
manda('Prima', 'Ho aggiunto le foto alla cartella condivisa.', [])
manda('Persona', 'Il banco lo montiamo alle 17, ce la fai a passare prima? ' + 'Porto le stampe. ' * 8,
      ['inline-reply', 'Rispondi', 'letto', 'Segna come letto'])
GLib.MainLoop().run()
