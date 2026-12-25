"""Smontare e formattare. Il disco del sistema non si formatta mai da qui."""
import os
import re
from pathlib import Path

from gi.repository import Gio, GLib, Gtk

from comune import Dialogo, campo, in_fondo, riga, scatola, tendina, testo
from testi import _


def montato(file):
    return next((mo for mo in Gio.VolumeMonitor.get().get_mounts() if mo.get_root().equal(file)), None)


# ---- smontare ----

def programma(pid):
    """L'app a cui appartiene un processo, altrimenti il suo nome."""
    try:
        gruppo = Path(f'/proc/{pid}/cgroup').read_text().replace('\\x2d', '-')
        nome = Path(f'/proc/{pid}/comm').read_text().strip()
    except OSError:
        return None, _('Processo {}').format(pid)
    for ident in re.findall(r'app-(?:[a-z]+-)?([\w.-]+?)(?:-\d+)?\.scope', gruppo) + [nome]:
        try:
            app = Gio.DesktopAppInfo.new(ident + '.desktop')
        except TypeError:
            continue
        if app:
            return app.get_icon(), app.get_name()
    return None, nome


def smonta(finestra, mount, espelli, fatto):
    """fatto(errore o None). Se il disco è in uso mostra da quali app (Figma 53:48749)."""
    operazione = Gio.MountOperation()
    aperto = []

    def occupato(op_, _messaggio, processi, _scelte):
        op_.stop_emission_by_name('show-processes')  # GIO di suo risponderebbe subito «non gestito».
        # Un secondo avviso aggiorna l'elenco: il dialogo di prima si chiude senza rispondere.
        if aperto:
            aperto.pop().force_close()
        risposta = [False]

        def forza():
            risposta[0] = True
        app = list(dict.fromkeys(nome for _i, nome in map(programma, processi)))
        icone = {nome: icona for icona, nome in map(programma, processi)}
        righe = []
        for nome in app:
            r = scatola(False, 13, Gtk.Image(gicon=icone[nome] or Gio.ThemedIcon.new('application-x-executable'),
                                             pixel_size=21), testo(nome, _('valore'), hexpand=True))
            r.add_css_class('riga-dialogo')
            righe.append(r)
        quante = _('un’app sta usando') if len(app) == 1 else _('alcune app stanno usando')
        dialogo = Dialogo(_('Disco occupato'), _('Impossibile smontare «{}»: {} dei file. Se lo smonti comunque, quello che non hai salvato va perso.').format(mount.get_name(), quante), righe,
                          [(_('Annulla'), None, ''), (_('Smonta comunque'), forza, 'distruttivo')])

        def chiuso(*_):
            if dialogo in aperto:
                aperto.remove(dialogo)
                if risposta[0]:
                    op_.set_choice(0)  # gvfs mette «smonta comunque» per prima e Annulla dopo.
                    op_.reply(Gio.MountOperationResult.HANDLED)
                else:
                    op_.reply(Gio.MountOperationResult.ABORTED)
        dialogo.connect('closed', chiuso)
        aperto.append(dialogo)
        dialogo.present(finestra)

    def basta(*_):
        while aperto:
            aperto.pop().force_close()
    operazione.connect('show-processes', occupato)
    operazione.connect('aborted', basta)

    def finito(mo, esito):
        basta()
        try:
            (mo.eject_with_operation_finish if espelli else mo.unmount_with_operation_finish)(esito)
        except GLib.Error as errore:
            if not errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.FAILED_HANDLED):
                fatto(errore)
            return
        fatto(None)
    chiama = mount.eject_with_operation if espelli else mount.unmount_with_operation
    chiama(Gio.MountUnmountFlags.NONE, operazione, None, finito)


# ---- formattare ----

UDISKS = 'org.freedesktop.UDisks2'
BLOCCO, FILE_SYSTEM, SCAMBIO = f'{UDISKS}.Block', f'{UDISKS}.Filesystem', f'{UDISKS}.Swapspace'
DI_SISTEMA = ('/', '/boot', '/boot/efi', '/home', '/usr', '/var', '/etc', '/opt', '/srv', '/tmp')
# (nome per UDisks2, testo, byte massimi del nome)
TIPI = [('ext4', _('ext4 (solo Linux)'), 16), ('exfat', _('exFAT (tutti i computer)'), 15),
        ('ntfs', _('NTFS (Windows)'), 32), ('vfat', _('FAT (dispositivi vecchi)'), 11)]


class Vietato(Exception):
    """Perché questo disco non si può formattare, in parole semplici."""


def _testo(byte):
    return bytes(byte).rstrip(b'\0').decode(errors='replace')


def oggetti(bus):
    return bus.call_sync(UDISKS, '/org/freedesktop/UDisks2', 'org.freedesktop.DBus.ObjectManager', 'GetManagedObjects',
                         None, GLib.VariantType('(a{oa{sa{sv}}})'), Gio.DBusCallFlags.NONE, 30000, None).unpack()[0]


def _unita(tutti, percorso):
    """Il disco fisico sotto un blocco, anche se cifrato. None se non si capisce (LVM, RAID)."""
    for _ in range(8):
        blocco = tutti.get(percorso, {}).get(BLOCCO)
        if not blocco:
            return None
        if blocco.get('Drive', '/') != '/':
            return blocco['Drive']
        percorso = blocco.get('CryptoBackingDevice', '/')
    return None


def _punti(cose):
    return [_testo(p) for p in cose.get(FILE_SYSTEM, {}).get('MountPoints', [])]


def controlla(tutti, dispositivo):
    """(percorso, blocco) se si può formattare, altrimenti Vietato. Nel dubbio: vietato."""
    percorso, cose = next(((p, c) for p, c in tutti.items() if BLOCCO in c and dispositivo in (
        _testo(c[BLOCCO].get('Device', b'')), _testo(c[BLOCCO].get('PreferredDevice', b'')))), (None, {}))
    if not percorso:
        raise Vietato(_('Il disco non c’è più.'))
    blocco, unita = cose[BLOCCO], _unita(tutti, percorso)
    del_sistema = [p for p, c in tutti.items() if set(_punti(c)) & set(DI_SISTEMA) or c.get(SCAMBIO, {}).get('Active')]
    protette = {_unita(tutti, p) for p in del_sistema}
    if percorso in del_sistema or unita in protette - {None}:
        raise Vietato(_('È il disco del sistema: formattarlo cancellerebbe Ubuntu.'))
    if unita is None or not any('/' in _punti(c) for c in tutti.values()) or (
            None in protette and blocco.get('HintSystem', True)):
        raise Vietato(_('Non riesco a capire se è il disco del sistema. Usa l’app Dischi.'))
    if blocco.get('ReadOnly'):
        raise Vietato(_('Il disco è protetto da scrittura.'))
    if blocco.get('IdUsage') not in ('', 'filesystem') or f'{UDISKS}.PartitionTable' in cose:
        raise Vietato(_('Il disco contiene partizioni o altri dischi. Usa l’app Dischi.'))
    return percorso, blocco


def _impronta(blocco):
    return tuple(blocco.get(k) for k in ('Drive', 'Size', 'IdUUID', 'DeviceNumber'))


def errore_etichetta(nome, massimo):
    if not nome.strip():
        return _('Scrivi un nome.')
    if len(nome.encode()) > massimo:
        return _('Con questo tipo il nome può avere al massimo {} lettere.').format(massimo)
    return None


def esegui_formato(bus, dispositivo, prima, tipo, nome, a_fondo):
    """Smonta, formatta, rimonta: restituisce dove è montato. Da un thread; polkit chiede la password."""
    def chiama(percorso, interfaccia, metodo, dati, tempo=120000):
        return bus.call_sync(UDISKS, percorso, interfaccia, metodo, dati, None,
                             Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, tempo, None)
    tutti = oggetti(bus)
    percorso, blocco = controlla(tutti, dispositivo)
    if _impronta(blocco) != prima:
        raise Vietato(_('Il disco è cambiato: riapri questa finestra.'))
    for _punto in _punti(tutti[percorso]):
        chiama(percorso, FILE_SYSTEM, 'Unmount', GLib.Variant('(a{sv})', ({},)))
    opzioni = {'label': GLib.Variant('s', nome), 'update-partition-type': GLib.Variant('b', True),
               # Senza questa ext4 nasce di root e l'utente non può scriverci.
               'take-ownership': GLib.Variant('b', True)}
    if a_fondo:
        opzioni['erase'] = GLib.Variant('s', 'zero')
    # Azzerare un disco grande dura ore: nessun limite.
    chiama(percorso, BLOCCO, 'Format', GLib.Variant('(sa{sv})', (tipo, opzioni)), GLib.MAXINT)
    try:
        return chiama(percorso, FILE_SYSTEM, 'Mount', GLib.Variant('(a{sv})', ({},))).unpack()[0]
    except GLib.Error:
        return None  # Formattato: si monta da File.


def _spiega(errore):
    if isinstance(errore, Vietato):
        return str(errore)
    nome = Gio.DBusError.get_remote_error(errore) or ''
    if 'NotAuthorized' in nome:
        return _('Serve la password di un amministratore.')
    if 'DeviceBusy' in nome:
        return _('Il disco è in uso: chiudi i file aperti e riprova.')
    return re.sub(r'^GDBus\.Error:[\w.]+: ', '', errore.message)


def formatta(finestra, dispositivo, fatto):
    """Figma 53:48900, più la conferma scrivendo il nome. fatto(nome, dove è montato)."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        tutti = oggetti(bus)
        _percorso, blocco = controlla(tutti, dispositivo)
        tipi = [t for t in TIPI if bus.call_sync(
            UDISKS, '/org/freedesktop/UDisks2/Manager', f'{UDISKS}.Manager', 'CanFormat', GLib.Variant('(s)', (t[0],)),
            None, Gio.DBusCallFlags.NONE, 10000, None).unpack()[0][0]]
    except (GLib.Error, Vietato) as errore:
        Dialogo(_('Non si può formattare'), _spiega(errore)).present(finestra)
        return None
    chiamato = blocco.get('IdLabel') or _('Disco da {}').format(GLib.format_size(blocco.get('Size', 0)))
    nome, conferma = campo(blocco.get('IdLabel') or _('Disco')), campo('', chiamato)
    tipo = tendina([t[1] for t in tipi], cambia=lambda _n: controlla_campi())
    modo = tendina([_('Rapida'), _('Completa (può durare ore)')])

    def ok():
        dove, come, a_fondo = nome.get_text(), tipi[tipo.get_selected()][0], modo.get_selected() == 1
        finestra.app.hold()
        attesa = Dialogo(_('Formatto «{}»').format(chiamato), _('Non scollegare il disco.'), [Gtk.Spinner(spinning=True)],
                         [(_('Nascondi'), None, '')])
        attesa.present(finestra)

        def lavora():
            try:
                return None, esegui_formato(bus, dispositivo, _impronta(blocco), come, dove, a_fondo)
            except (GLib.Error, Vietato) as errore:
                return _spiega(errore), None

        def finito(esito):
            finestra.app.release()
            attesa.force_close()
            if esito[0]:
                Dialogo(_('Il disco non è stato formattato'), esito[0]).present(finestra)
            else:
                fatto(dove, esito[1])
        in_fondo(lavora, finito)

    dialogo = Dialogo(_('Formatta «{}»').format(chiamato), _('Tutti i dati sul volume andranno persi.'),
                      [riga(_('Nome'), nome), riga(_('Tipo'), tipo), riga(_('Cancellazione'), modo),
                       testo(_('Per confermare scrivi: {}').format(chiamato), 'secondario', wrap=True, margin_top=8, selectable=False),
                       riga(_('Conferma'), conferma)],
                      [(_('Annulla'), None, ''), (_('Formatta'), ok, 'distruttivo')])
    vai = dialogo.get_child().get_last_child().get_last_child()

    def controlla_campi(*__):
        sbaglio = errore_etichetta(nome.get_text(), tipi[tipo.get_selected()][2]) if tipi else _('Nessun tipo disponibile.')
        dialogo.errore(sbaglio)
        vai.set_sensitive(not sbaglio and conferma.get_text() == chiamato)
    nome.connect('changed', controlla_campi)
    conferma.connect('changed', controlla_campi)
    controlla_campi()
    dialogo.present(finestra)
    return dialogo
