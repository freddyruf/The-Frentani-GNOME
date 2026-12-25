"""Lettore MPRIS finto: scrive nel registro i comandi che riceve.
finto_lettore.py registro [nome] [json]: il json cambia le proprietà ({"CanGoNext": false}), le toglie
({"Shuffle": null}) o cambia i dati del brano ({"Metadata": {"xesam:title": "…"}}).
"sordo": true accetta il volume senza cambiarlo, come alcuni browser."""
import json
import re
import sys

from gi.repository import Gio, GLib

XML = """<node>
<interface name="org.mpris.MediaPlayer2"><property name="Identity" type="s" access="read"/>
<property name="CanRaise" type="b" access="read"/></interface>
<interface name="org.mpris.MediaPlayer2.Player">
<method name="PlayPause"/><method name="Pause"/><method name="Next"/><method name="Previous"/>
<method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method>
<property name="PlaybackStatus" type="s" access="read"/><property name="Metadata" type="a{sv}" access="read"/>
<property name="Position" type="x" access="read"/><property name="Volume" type="d" access="readwrite"/>
<property name="Shuffle" type="b" access="readwrite"/><property name="LoopStatus" type="s" access="readwrite"/>
<property name="CanSeek" type="b" access="read"/><property name="CanPlay" type="b" access="read"/>
<property name="CanGoNext" type="b" access="read"/><property name="CanGoPrevious" type="b" access="read"/>
</interface></node>"""
PLAYER = 'org.mpris.MediaPlayer2.Player'
cambi = json.loads((sys.argv[3:] or ['{}'])[0])
sordo = cambi.pop('sordo', False)
registro = open(sys.argv[1], 'a', buffering=1)
stato = {'PlaybackStatus': GLib.Variant('s', 'Playing'), 'Position': GLib.Variant('x', 72_000_000),
         'Volume': GLib.Variant('d', 0.5), 'Shuffle': GLib.Variant('b', False),
         'LoopStatus': GLib.Variant('s', 'None'), 'CanSeek': GLib.Variant('b', True), 'CanPlay': GLib.Variant('b', True),
         'CanGoNext': GLib.Variant('b', True), 'CanGoPrevious': GLib.Variant('b', False),
         'Metadata': GLib.Variant('a{sv}', {
             'mpris:trackid': GLib.Variant('o', '/brano/1'), 'mpris:length': GLib.Variant('x', 225_000_000),
             'xesam:title': GLib.Variant('s', 'Terrazza'), 'xesam:artist': GLib.Variant('as', ['Le Ore Lente']),
             'xesam:album': GLib.Variant('s', 'Balconi')}),
         'Identity': GLib.Variant('s', 'Musica'), 'CanRaise': GLib.Variant('b', False)}
TIPI = {'mpris:trackid': 'o', 'mpris:length': 'x', 'xesam:artist': 'as'}
for nome, valore in cambi.items():
    if valore is None:
        del stato[nome]
        XML = re.sub(f'<property name="{nome}"[^>]*/>', '', XML)
    elif nome == 'Metadata':
        stato[nome] = GLib.Variant('a{sv}', {k: GLib.Variant(TIPI.get(k, 's'), v) for k, v in valore.items()})
    else:
        stato[nome] = GLib.Variant(stato[nome].get_type_string(), valore)


def cambiato(bus, nome, valore):
    stato[nome] = valore
    bus.emit_signal(None, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'PropertiesChanged',
                    GLib.Variant('(sa{sv}as)', (PLAYER, {nome: valore}, [])))


def chiamata(bus, _m, _p, _i, metodo, argomenti, invocazione):
    registro.write(f'{metodo} {argomenti.unpack()}\n')
    if metodo == 'PlayPause':
        suona = stato['PlaybackStatus'].unpack() == 'Playing'
        cambiato(bus, 'PlaybackStatus', GLib.Variant('s', 'Paused' if suona else 'Playing'))
    invocazione.return_value(None)


def scrivi(bus, _m, _p, _i, nome, valore):
    registro.write(f'Set {nome} {valore.unpack()}\n')
    if not (sordo and nome == 'Volume'):
        cambiato(bus, nome, valore)
    return True


bus = Gio.bus_get_sync(Gio.BusType.SESSION)
for interfaccia in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
    bus.register_object_with_closures2('/org/mpris/MediaPlayer2', interfaccia, chiamata,
                                       lambda _b, _m, _p, _i, nome: stato[nome], scrivi)
Gio.bus_own_name_on_connection(bus, f'org.mpris.MediaPlayer2.{(sys.argv[2:] or ["finto"])[0]}', Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
