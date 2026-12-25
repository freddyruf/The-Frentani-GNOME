"""Finte app con l'icona nella barra: finta_app_barra.py nome [nome…]. Scrive su stdout ciò che ricevono."""
import sys

import gi
gi.require_version('Dbusmenu', '0.4')
from gi.repository import Dbusmenu, Gio, GLib

XML = """<node><interface name='org.kde.StatusNotifierItem'>
<property name='Category' type='s' access='read'/><property name='Id' type='s' access='read'/>
<property name='Title' type='s' access='read'/><property name='Status' type='s' access='read'/>
<property name='IconName' type='s' access='read'/><property name='Menu' type='o' access='read'/>
<property name='ItemIsMenu' type='b' access='read'/><property name='ToolTip' type='(sa(iiay)ss)' access='read'/>
<method name='Activate'><arg type='i' direction='in'/><arg type='i' direction='in'/></method>
<method name='SecondaryActivate'><arg type='i' direction='in'/><arg type='i' direction='in'/></method>
<method name='Scroll'><arg type='i' direction='in'/><arg type='s' direction='in'/></method>
<signal name='NewStatus'><arg type='s'/></signal></interface></node>"""
INTERFACCIA = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
tenuti = []


def voce(testo, *figlie, **altro):
    v = Dbusmenu.Menuitem.new()
    v.property_set('label', testo) if testo else v.property_set('type', 'separator')
    for nome, valore in altro.items():
        if isinstance(valore, bool):
            v.property_set_bool(nome, valore)
        elif isinstance(valore, int):
            v.property_set_int(nome.replace('_', '-'), valore)
        else:
            v.property_set(nome.replace('_', '-'), valore)
    for figlia in figlie:
        v.child_append(figlia)
    v.connect('item-activated', lambda *_: print('attivata', testo, flush=True))
    return v


def app(nome):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    menu = Dbusmenu.Server.new(f'/menu/{nome}')
    radice = voce('radice',
                  voce('Apri la cartella', icon_name='folder-symbolic'),
                  voce('Sospendi', toggle_type='checkmark', toggle_state=1),
                  voce('Velocità', voce('Piena'), voce('Limitata')),
                  voce(''), voce('Accedi', enabled=False), voce('Esci'))
    menu.set_root(radice)
    tenuti.extend([menu, radice])
    valori = {
        'Category': GLib.Variant('s', 'ApplicationStatus'), 'Id': GLib.Variant('s', nome),
        'Title': GLib.Variant('s', nome), 'Status': GLib.Variant('s', 'Active'),
        'IconName': GLib.Variant('s', 'folder-symbolic'), 'Menu': GLib.Variant('o', f'/menu/{nome}'),
        'ItemIsMenu': GLib.Variant('b', True),
        'ToolTip': GLib.Variant('(sa(iiay)ss)', ('', [], nome, 'Tutto aggiornato')),
    }

    def chiamata(_bus, _chi, percorso, _i, metodo, parametri, invito):
        print(metodo, nome, parametri.unpack(), flush=True)
        invito.return_value(None)

    percorso = f'/icona/{nome}'
    bus.register_object(percorso, INTERFACCIA, chiamata, lambda *a: valori[a[4]], None)
    bus.call_sync('org.kde.StatusNotifierWatcher', '/StatusNotifierWatcher', 'org.kde.StatusNotifierWatcher',
                  'RegisterStatusNotifierItem', GLib.Variant('(s)', (percorso,)), None, 0, -1, None)

    def stato(nuovo):
        valori['Status'] = GLib.Variant('s', nuovo)
        bus.emit_signal(None, percorso, 'org.kde.StatusNotifierItem', 'NewStatus', GLib.Variant('(s)', (nuovo,)))
    return stato


stati = {nome: app(nome) for nome in sys.argv[1:]}
ingresso = GLib.IOChannel.unix_new(0)


# Da stdin: «nome Stato», per chiedere attenzione.
def comando(canale, _condizione):
    riga = canale.readline()
    if not riga:
        return False
    nome, nuovo = riga.split()
    stati[nome](nuovo)
    return True


GLib.io_add_watch(ingresso, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN, comando)
GLib.MainLoop().run()
