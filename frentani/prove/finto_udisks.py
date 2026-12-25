"""Un UDisks2 finto: un disco di sistema e una chiavetta. Annota le chiamate, non tocca niente.
Parte solo se il bus «di sistema» è quello privato della prova."""
import json
import os
import sys

from gi.repository import Gio, GLib

BASE = '/org/freedesktop/UDisks2'
XML = """<node>
<interface name="org.freedesktop.DBus.ObjectManager"><method name="GetManagedObjects">
 <arg type="a{oa{sa{sv}}}" direction="out"/></method></interface>
<interface name="org.freedesktop.UDisks2.Manager"><method name="CanFormat">
 <arg type="s" direction="in"/><arg type="(bs)" direction="out"/></method></interface>
<interface name="org.freedesktop.UDisks2.Block"><method name="Format">
 <arg type="s" direction="in"/><arg type="a{sv}" direction="in"/></method></interface>
<interface name="org.freedesktop.UDisks2.Filesystem">
 <method name="Mount"><arg type="a{sv}" direction="in"/><arg type="s" direction="out"/></method>
 <method name="Unmount"><arg type="a{sv}" direction="in"/></method></interface></node>"""


def _valore(v):
    if isinstance(v, bytes):
        return GLib.Variant('ay', v)
    if isinstance(v, list):
        return GLib.Variant('aay', v)
    if isinstance(v, bool):
        return GLib.Variant('b', v)
    return GLib.Variant('t' if isinstance(v, int) else 'o' if v.startswith('/') else 's', v)


def dischi():
    blocco = 'org.freedesktop.UDisks2.Block'
    return {
        f'{BASE}/block_devices/sda1': {
            blocco: {'Device': b'/dev/finto-sistema\0', 'Drive': f'{BASE}/drives/Sistema', 'HintSystem': True,
                     'IdUsage': 'filesystem', 'IdLabel': 'Ubuntu', 'IdUUID': 'a', 'Size': 500, 'CryptoBackingDevice': '/'},
            'org.freedesktop.UDisks2.Filesystem': {'MountPoints': [b'/\0']}},
        f'{BASE}/block_devices/sdb1': {
            blocco: {'Device': b'/dev/finto-chiavetta\0', 'Drive': f'{BASE}/drives/Chiavetta', 'HintSystem': False,
                     'IdUsage': 'filesystem', 'IdLabel': 'Disco dati', 'IdUUID': 'b', 'Size': 32 * 10**9,
                     'CryptoBackingDevice': '/'},
            'org.freedesktop.UDisks2.Filesystem': {'MountPoints': [b'/media/finta\0']}}}


def servi(registro):
    sistema = os.environ['DBUS_SYSTEM_BUS_ADDRESS']
    assert sistema == os.environ['DBUS_SESSION_BUS_ADDRESS'] and '/run/dbus' not in sistema, 'mai sul bus vero'
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    chiamate = []

    def arriva(_bus, _chi, percorso, _interfaccia, metodo, dati, invito):
        if metodo == 'GetManagedObjects':
            invito.return_value(GLib.Variant('(a{oa{sa{sv}}})', ({p: {
                i: {k: _valore(v) for k, v in cose.items()} for i, cose in c.items()} for p, c in dischi().items()},)))
            return
        if metodo == 'CanFormat':
            invito.return_value(GLib.Variant('((bs))', ((dati.unpack()[0] != 'vfat', ''),)))
            return
        chiamate.append([percorso.rsplit('/', 1)[1], metodo, *dati.unpack()])
        with open(registro, 'w') as f:
            json.dump(chiamate, f)
        if metodo == 'Format' and dati.unpack()[1]['label'] == 'Vietato':
            invito.return_dbus_error('org.freedesktop.UDisks2.Error.NotAuthorizedDismissed', 'Not authorized')
        else:
            invito.return_value(GLib.Variant('(s)', ('/media/finta',)) if metodo == 'Mount' else None)
    info = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces}
    bus.register_object(BASE, info['org.freedesktop.DBus.ObjectManager'], arriva, None, None)
    bus.register_object(f'{BASE}/Manager', info['org.freedesktop.UDisks2.Manager'], arriva, None, None)
    for percorso in dischi():
        for nome in ('Block', 'Filesystem'):
            bus.register_object(percorso, info[f'org.freedesktop.UDisks2.{nome}'], arriva, None, None)
    Gio.bus_own_name_on_connection(bus, 'org.freedesktop.UDisks2', Gio.BusNameOwnerFlags.NONE, None, None)
    GLib.MainLoop().run()


if __name__ == '__main__':
    servi(sys.argv[1])
