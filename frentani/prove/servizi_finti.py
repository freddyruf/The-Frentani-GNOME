"""Servizi di sistema finti su un bus privato, scritti con Gio: modem, Thunderbolt, impronte, utenti,
accesso remoto e un NetworkManager piccolo. Il bus di sistema vero non viene toccato.

    with servizi(cartella) as (env, chiamate):
        banco.esegui(..., env_piu=env)
    chiamate()  → [[metodo, valori…]] nell'ordine in cui sono arrivate"""
import contextlib
import json
import subprocess
import sys
import time
from pathlib import Path


CON_CHI_LO_AVVIA = ['setpriv', '--pdeathsig', 'TERM']  # il figlio muore anche se chi l'ha avviato viene ucciso


@contextlib.contextmanager
def servizi(cartella, scena='tutto'):
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    presa, diario, pronto = cartella / 'sistema', cartella / 'chiamate.jsonl', cartella / 'pronto'
    for f in (presa, diario, pronto):
        f.unlink(missing_ok=True)
    env = {'DBUS_SYSTEM_BUS_ADDRESS': f'unix:path={presa}', 'CHIAMATE_FINTE': str(diario)}
    fila = [subprocess.Popen([*CON_CHI_LO_AVVIA, 'dbus-daemon', '--session', '--nofork', '--nopidfile', f"--address={env['DBUS_SYSTEM_BUS_ADDRESS']}"],
                             stderr=subprocess.DEVNULL)]
    try:
        aspetta(presa)
        fila.append(subprocess.Popen([*CON_CHI_LO_AVVIA, sys.executable, __file__, str(presa), str(diario), str(pronto), scena]))
        aspetta(pronto)
        yield env, lambda: [json.loads(r) for r in diario.read_text().splitlines()] if diario.exists() else []
    finally:
        for p in reversed(fila):
            p.terminate()
            p.wait(5)


def aspetta(file):
    fine = time.monotonic() + 10
    while not file.exists():
        if time.monotonic() > fine:
            raise AssertionError(f'servizi finti: manca {file.name}')
        time.sleep(.05)


class Finti:
    def __init__(self, presa, diario):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib, self.diario = Gio, GLib, Path(diario)
        self.filo = Gio.DBusConnection.new_for_address_sync(
            presa if '=' in presa else f'unix:path={presa}', Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        self.oggetti = {}  # (percorso, faccia) → {proprietà: [firma, valore]}

    def nomi(self, *nomi):
        for n in nomi:
            self.Gio.bus_own_name_on_connection(self.filo, n, self.Gio.BusNameOwnerFlags.REPLACE, None, None)

    def segna(self, *cosa):
        with self.diario.open('a') as f:
            f.write(json.dumps(cosa, default=str) + '\n')

    def segnale(self, percorso, faccia, nome, firma, *valori):
        self.filo.emit_signal(None, percorso, faccia, nome, self.GLib.Variant(firma, valori))

    def cambia(self, percorso, faccia, **nuovi):
        p = self.oggetti[percorso, faccia]
        for k, v in nuovi.items():
            p[k][1] = v
        self.segnale(percorso, 'org.freedesktop.DBus.Properties', 'PropertiesChanged', '(sa{sv}as)', faccia,
                     {k: self.GLib.Variant(p[k][0], v) for k, v in nuovi.items()}, [])

    def oggetto(self, percorso, faccia, proprieta=None, metodi=None):
        """proprieta = {nome: (firma, valore)}; metodi = {nome: (firma dentro, firma fuori, f)}: f torna una tupla o un errore."""
        self.oggetti[percorso, faccia] = p = {k: list(v) for k, v in (proprieta or {}).items()}
        metodi = metodi or {}

        def argomenti(firma, verso):
            return ''.join(f'<arg type="{t}" direction="{verso}"/>' for t in self.GLib.Variant.split_signature(f'({firma})'))
        xml = f'<node><interface name="{faccia}">' + ''.join(
            f'<method name="{n}">{argomenti(d, "in")}{argomenti(f, "out")}</method>' for n, (d, f, _) in metodi.items()) + ''.join(
            f'<property name="{n}" type="{f}" access="readwrite"/>' for n, (f, _) in p.items()) + '</interface></node>'
        nome = faccia.rsplit('.', 1)[-1]

        def chiamato(_c, _m, _p, _i, metodo, valori, risposta, *_):
            valori = valori.unpack()
            self.segna(f'{nome}.{metodo}', *valori)
            fuori, f = metodi[metodo][1:]
            esito = f(*valori) if f else ()
            if isinstance(esito, str):
                risposta.return_dbus_error(*(esito.split('|') if '|' in esito else (esito, 'errore finto')))
            else:
                risposta.return_value(self.GLib.Variant(f'({fuori})', esito or ()) if fuori else None)

        def scritto(_c, _m, _p, _i, prop, valore):
            self.segna(f'{nome}.{prop} =', valore.unpack())
            self.cambia(percorso, faccia, **{prop: valore.unpack()})
            return True
        self.filo.register_object(percorso, self.Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0], chiamato,
                                  lambda _c, _m, _p, _i, prop: self.GLib.Variant(*p[prop]), scritto)

    def gestore(self, percorso, sotto):
        """ObjectManager con tutti gli oggetti sotto quel percorso."""
        def tutti():
            esito = {}
            for (via, faccia), p in self.oggetti.items():
                if via.startswith(sotto) and faccia != 'org.freedesktop.DBus.ObjectManager':
                    esito.setdefault(via, {})[faccia] = {k: self.GLib.Variant(*v) for k, v in p.items()}
            return (esito,)
        self.oggetto(percorso, 'org.freedesktop.DBus.ObjectManager', metodi={'GetManagedObjects': ('', 'a{oa{sa{sv}}}', tutti)})


MM, NM, BOLT, DITO, RDP = ('org.freedesktop.ModemManager1', 'org.freedesktop.NetworkManager', 'org.freedesktop.bolt',
                           'net.reactivated.Fprint', 'org.gnome.RemoteDesktop')


def modem(f, scena):
    m, s = f'/{MM.replace(".", "/")}/Modem/0', f'/{MM.replace(".", "/")}/SIM/0'
    chiusa, senza = scena == 'sim chiusa', scena == 'senza sim'
    stato = {'pin': '1234', 'resta': 3}
    acceso = {'State': 8, 'UnlockRequired': 1}

    def pin(p):
        if p == stato['pin']:
            f.cambia(m, MM + '.Modem', **acceso, UnlockRetries={2: 3, 4: 10})
            return ()
        stato['resta'] -= 1
        f.cambia(m, MM + '.Modem', UnlockRetries={2: stato['resta'], 4: 10}, UnlockRequired=2 if stato['resta'] else 4)
        return f'{MM}.Error.MobileEquipment.IncorrectPassword|Incorrect password'

    def cambia_pin(vecchio, nuovo):
        if vecchio != stato['pin']:
            return f'{MM}.Error.MobileEquipment.IncorrectPassword|Incorrect password'
        stato['pin'] = nuovo
        return ()
    f.oggetto(m, MM + '.Modem', {
        'Manufacturer': ('s', 'Modem generico'), 'Model': ('s', 'WWAN LTE'), 'Revision': ('s', '21.3.8'),
        'EquipmentIdentifier': ('s', '350000000000000'), 'State': ('i', -1 if senza else 2 if chiusa else 8),
        'StateFailedReason': ('u', 2 if senza else 0), 'UnlockRequired': ('u', 2 if chiusa else 1),
        'UnlockRetries': ('a{uu}', {2: 3, 4: 10}), 'SignalQuality': ('(ub)', (62, True)), 'AccessTechnologies': ('u', 1 << 14),
        'CurrentModes': ('(uu)', (14, 8)), 'SupportedModes': ('a(uu)', [(14, 8), (8, 0), (6, 4), (2, 0)]),
        'Sim': ('o', '/' if senza else s)},
        {'SetCurrentModes': ('(uu)', '', lambda v: f.cambia(m, MM + '.Modem', CurrentModes=v))})
    V = f.GLib.Variant
    f.oggetto(m, MM + '.Modem.Modem3gpp', {'OperatorName': ('s', 'Operatore Esempio'), 'OperatorCode': ('s', '00101'),
                                           'RegistrationState': ('u', 1), 'EnabledFacilityLocks': ('u', 1)},
              {'Register': ('s', '', None), 'Scan': ('', 'aa{sv}', lambda: ([
                  {'status': V('u', 2), 'operator-long': V('s', 'Operatore Esempio'), 'operator-code': V('s', '00101'),
                   'access-technology': V('u', 1 << 14)},
                  {'status': V('u', 3), 'operator-long': V('s', 'Rete Due'), 'operator-code': V('s', '00102'),
                   'access-technology': V('u', 1 << 5)}],))})
    f.oggetto(s, MM + '.Sim', {'Active': ('b', True)}, {
        'SendPin': ('s', '', pin), 'SendPuk': ('ss', '', lambda _, n: f.cambia(m, MM + '.Modem', **acceso)),
        'ChangePin': ('ss', '', cambia_pin),
        'EnablePin': ('sb', '', lambda p, si: f.cambia(m, MM + '.Modem.Modem3gpp', EnabledFacilityLocks=int(si))
                      if p == stato['pin'] else f'{MM}.Error.MobileEquipment.IncorrectPassword|Incorrect password')})
    f.gestore('/' + MM.replace('.', '/'), f'/{MM.replace(".", "/")}/')
    f.nomi(MM)


def rete(f):
    base = '/org/freedesktop/NetworkManager'
    d, c, a = f'{base}/Devices/1', f'{base}/Settings/1', f'{base}/ActiveConnection/1'
    V = f.GLib.Variant
    dati = {'connection': {'id': V('s', 'Dati Esempio'), 'uuid': V('s', '11111111-2222-3333-4444-555555555555'),
                           'type': V('s', 'gsm')}, 'gsm': {'apn': V('s', 'internet.esempio'), 'home-only': V('b', True)}}

    def aggiorna(nuovi, *_):
        dati.clear()
        dati.update({k: {n: v if isinstance(v, V) else V('i' if type(v) is int and v < 0 else {bool: 'b', str: 's', int: 'u'}.get(type(v), 'as'), v)
                         for n, v in s.items()} for k, s in nuovi.items() if k in ('connection', 'gsm')})
        f.segnale(c, NM + '.Settings.Connection', 'Updated', '()')
        return ({},)
    f.oggetto(base, NM, {
        'Devices': ('ao', [d]), 'AllDevices': ('ao', [d]), 'NetworkingEnabled': ('b', True), 'WirelessEnabled': ('b', True),
        'WirelessHardwareEnabled': ('b', True), 'WwanEnabled': ('b', True), 'WwanHardwareEnabled': ('b', True),
        'ActiveConnections': ('ao', []), 'Version': ('s', '1.52.0'), 'State': ('u', 70), 'Connectivity': ('u', 4),
        'PrimaryConnection': ('o', '/'), 'ActivatingConnection': ('o', '/'), 'Startup': ('b', False)},
        {'ActivateConnection': ('ooo', 'o', lambda *_: (a,)), 'GetPermissions': ('', 'a{ss}', lambda: ({},))})
    f.oggetto(f'{base}/Settings', NM + '.Settings', {'Connections': ('ao', [c]), 'Hostname': ('s', 'esempio'), 'CanModify': ('b', True)})
    f.oggetto(c, NM + '.Settings.Connection', {'Unsaved': ('b', False), 'Flags': ('u', 0), 'Filename': ('s', '')}, {
        'GetSettings': ('', 'a{sa{sv}}', lambda: (dati,)), 'GetSecrets': ('s', 'a{sa{sv}}', lambda _: ({},)),
        'Update2': ('a{sa{sv}}ua{sv}', 'a{sv}', aggiorna), 'Update': ('a{sa{sv}}', '', lambda n: aggiorna(n) and ())})
    f.oggetto(d, NM + '.Device', {
        'Udi': ('s', f'/{MM.replace(".", "/")}/Modem/0'), 'Interface': ('s', 'cdc-wdm0'), 'IpInterface': ('s', ''), 'Driver': ('s', 'finto'),
        'Capabilities': ('u', 1), 'State': ('u', 30), 'StateReason': ('(uu)', (30, 0)), 'ActiveConnection': ('o', '/'),
        'Managed': ('b', True), 'Autoconnect': ('b', True), 'DeviceType': ('u', 8), 'AvailableConnections': ('ao', [c]),
        'Real': ('b', True), 'Path': ('s', '')}, {'Disconnect': ('', '', None)})
    f.oggetto(d, NM + '.Device.Modem', {'ModemCapabilities': ('u', 8), 'CurrentCapabilities': ('u', 8)})
    f.gestore('/org/freedesktop', base)
    f.nomi(NM)


def thunderbolt(f, scena):
    base, faccia = '/org/freedesktop/bolt', 'org.freedesktop.bolt1'
    ssd, video = f'{base}/devices/ssd', f'{base}/devices/video'
    vuota = scena == 'senza dispositivi'

    def arruola(uid, politica, _bandiere):
        f.cambia(ssd, faccia + '.Device', Status='authorized', Stored=True, Policy=politica)
        return (ssd,)
    f.oggetto(base, faccia + '.Manager', {'AuthMode': ('s', 'enabled'), 'SecurityLevel': ('s', 'user'), 'Probing': ('b', False)}, {
        'ListDomains': ('', 'ao', lambda: ([base + '/domains/0'],)),
        'ListDevices': ('', 'ao', lambda: ([] if vuota else [ssd, video],)), 'EnrollDevice': ('sss', 'o', arruola),
        'ForgetDevice': ('s', '', None)})
    for via, uid, nome, stato, noto in ((ssd, 'aa', 'Disco esterno SSD', 'connected', False),
                                        (video, '7a21c0d451f8', 'Monitor 4K', 'disconnected', True)):
        f.oggetto(via, faccia + '.Device', {
            'Uid': ('s', uid), 'Name': ('s', nome), 'Vendor': ('s', ''), 'Label': ('s', ''), 'Type': ('s', 'peripheral'), 'Status': ('s', stato),
            'Stored': ('b', noto), 'Policy': ('s', 'auto' if noto else 'default'), 'StoreTime': ('t', 1793700000 if noto else 0),
            'AuthorizeTime': ('t', 0)}, {'Authorize': ('s', '', lambda _: f.cambia(ssd, faccia + '.Device', Status='authorized'))})
    f.nomi(BOLT)


def impronte(f):
    base, lettore = '/net/reactivated/Fprint/Manager', '/net/reactivated/Fprint/Device/0'
    dita = []
    f.oggetto(base, DITO + '.Manager', metodi={'GetDefaultDevice': ('', 'o', lambda: (lettore,)), 'GetDevices': ('', 'ao', lambda: ([lettore],))})

    def leggi(dito):
        passi = iter(['enroll-stage-passed', 'enroll-swipe-too-short', 'enroll-stage-passed', 'enroll-completed'])

        def uno():
            esito = next(passi)
            f.segnale(lettore, DITO + '.Device', 'EnrollStatus', '(sb)', esito, esito == 'enroll-completed')
            if esito == 'enroll-completed':
                dita.append(dito)
            return esito != 'enroll-completed'
        f.GLib.timeout_add(500, uno)
    f.oggetto(lettore, DITO + '.Device', {'name': ('s', 'Lettore di prova'), 'num-enroll-stages': ('i', 3), 'scan-type': ('s', 'press')}, {
        'ListEnrolledFingers': ('s', 'as', lambda _: (dita,) if dita else DITO + '.Error.NoEnrolledPrints'), 'Claim': ('s', '', None),
        'Release': ('', '', None), 'EnrollStart': ('s', '', leggi), 'EnrollStop': ('', '', None),
        'DeleteEnrolledFinger': ('s', '', lambda d: dita.remove(d)), 'DeleteEnrolledFingers2': ('', '', lambda: dita.clear())})
    f.nomi(DITO)


def utenti(f):
    import os
    import pwd
    base, faccia = '/org/freedesktop/Accounts', 'org.freedesktop.Accounts'
    io = pwd.getpwuid(os.getuid()).pw_name
    vie = []
    for uid, nome, vero, tipo in ((os.getuid(), io, 'Persona Prova', 1), (4242, 'ada', 'Ada Esempio', 0)):
        via = f'{base}/User{uid}'
        vie.append(via)
        f.oggetto(via, faccia + '.User', {
            'Uid': ('t', uid), 'UserName': ('s', nome), 'RealName': ('s', vero), 'AccountType': ('i', tipo), 'AutomaticLogin': ('b', False),
            'IconFile': ('s', ''), 'Language': ('s', 'it_IT.UTF-8'), 'PasswordMode': ('i', 0), 'SystemAccount': ('b', False)},
            {'SetIconFile': ('s', '', None)})
        for parte, props in (('SessionLimits', {'LimitType': ('u', 0), 'DailySchedule': ('(uu)', (0, 86400)), 'DailyLimit': ('u', 0)}),
                             ('AppFilter', {'AppFilter': ('(bas)', (False, [])), 'AllowUserInstallation': ('b', True),
                                            'AllowSystemInstallation': ('b', True)})):
            f.oggetto(via, 'com.endlessm.ParentalControls.' + parte, props)
    f.oggetto(base, faccia, metodi={'ListCachedUsers': ('', 'ao', lambda: (vie,))})
    f.nomi(faccia)


def accesso_remoto(f):
    via, faccia = '/org/gnome/RemoteDesktop/Configuration', RDP + '.Configuration.Rdp.Server'
    chi = {}
    V = f.GLib.Variant
    f.oggetto(via, faccia, {'Enabled': ('b', False), 'Port': ('i', 3389), 'TlsCert': ('s', ''), 'TlsKey': ('s', ''),
                            'TlsFingerprint': ('s', '')}, {
        'Enable': ('', '', lambda: f.cambia(via, faccia, Enabled=True)), 'Disable': ('', '', lambda: f.cambia(via, faccia, Enabled=False)),
        'GetCredentials': ('', 'a{sv}', lambda: ({k: V('s', v) for k, v in chi.items()},)),
        'SetCredentials': ('a{sv}', '', lambda n: chi.update(n)),
        'ImportCertificate': ('(sh)(sh)', '', lambda *_: f.cambia(via, faccia, TlsFingerprint='aa:bb:cc', TlsCert='/finto.crt'))})
    f.nomi(RDP + '.Configuration')


def sicurezza(f):
    V = f.GLib.Variant

    def voce(ident, nome, bandiere, esito, livello, vale):
        return {'AppstreamId': V('s', ident), 'Name': V('s', nome), 'Flags': V('t', bandiere), 'HsiResult': V('u', esito),
                'HsiLevel': V('u', livello), 'Summary': V('s', nome), 'Description': V('s', 'Spiegazione di ' + nome),
                'HsiResultSuccess': V('u', vale)}
    f.oggetto('/', 'org.freedesktop.fwupd', {'HostSecurityId': ('s', 'HSI:1 (v2.1.6)')}, {
        'GetHostSecurityAttrs': ('', 'aa{sv}', lambda: ([
            voce('org.fwupd.hsi.Uefi.SecureBoot', 'Avvio protetto UEFI', 1, 1, 1, 1),
            voce('org.fwupd.hsi.Kernel.Lockdown', 'Blocco del kernel', 0, 2, 0, 1)],))})
    f.nomi('org.freedesktop.fwupd')


def stampa(f):
    trovate = {}
    for n, (uri, info, classe, modello) in enumerate((
            ('dnssd://Laser%20Ufficio._ipp._tcp.local/?uuid=1', 'Laser Ufficio', 'network', 'Esempio Laser 1'),
            ('usb://Esempio/Getto?serial=1', 'Getto Casa', 'direct', 'Generic PCL 3 Printer'),
            ('socket://192.168.1.61', 'Plotter Studio', 'network', 'Unknown'), ('ipp', 'Internet Printing Protocol', 'network', 'Unknown'))):
        trovate |= {f'device-uri:{n}': uri, f'device-info:{n}': info, f'device-class:{n}': classe, f'device-make-and-model:{n}': modello}
    f.oggetto('/', 'org.opensuse.CupsPkHelper.Mechanism', metodi={
        'DevicesGet': ('iiasas', 'sa{ss}', lambda *_: ('', trovate)), 'PrinterAdd': ('sssss', 's', lambda *_: ('',)),
        'PrinterAddWithPpdFile': ('sssss', 's', lambda *_: ('',)), 'PrinterSetEnabled': ('sb', 's', lambda *_: ('',)),
        'PrinterSetAcceptJobs': ('sbs', 's', lambda *_: ('',))})
    f.nomi('org.opensuse.CupsPkHelper.Mechanism')


def conti(f):
    base, conto = '/org/gnome/OnlineAccounts', 'org.gnome.OnlineAccounts.Account'
    fili = []

    def aggiungi(fornitore, identita, presenta, segreti, dettagli, scaduto=False):
        via = f'{base}/Accounts/account_{len(fili)}'
        fili.append(via)
        f.oggetto(via, 'org.gnome.OnlineAccounts.Mail', {'EmailAddress': ('s', presenta)})
        f.oggetto(via, conto, {'ProviderName': ('s', fornitore), 'PresentationIdentity': ('s', presenta), 'AttentionNeeded': ('b', scaduto),
                               'MailDisabled': ('b', False), 'CalendarDisabled': ('b', False), 'IsLocked': ('b', False)},
                  {'Remove': ('', '', lambda: ())})
        f.segnale(base, 'org.freedesktop.DBus.ObjectManager', 'InterfacesAdded', '(oa{sa{sv}})', via, {conto: {}})
        return (via,)
    f.gestore(base, base + '/Accounts')
    f.oggetto(base + '/Manager', 'org.gnome.OnlineAccounts.Manager', metodi={'AddAccount': ('sssa{sv}a{ss}', 'o', aggiungi)})
    # Quello che fa la finestra di GNOME quando l'accesso va a buon fine.
    f.oggetto('/prova', 'prova.Accesso', metodi={
        'Entra': ('', '', lambda: aggiungi('Google', 'x', 'utente@esempio.it', {}, {}) and ()),
        'Scade': ('', '', lambda: f.cambia(fili[-1], conto, AttentionNeeded=True)),
        'Rientra': ('', '', lambda: f.cambia(fili[-1], conto, AttentionNeeded=False))})
    f.nomi('org.gnome.OnlineAccounts')


def bluetooth(f):
    """Un adattatore e tre apparecchi, più il «modo aereo» che la Shell usa per accenderlo."""
    radice, A, D = '/org/bluez/hci0', 'org.bluez.Adapter1', 'org.bluez.Device1'
    rf, RF = '/org/gnome/SettingsDaemon/Rfkill', 'org.gnome.SettingsDaemon.Rfkill'
    V = f.GLib.Variant

    def cerca(si):
        return lambda *_: f.cambia(radice, A, Discovering=si)
    f.oggetto('/org/bluez', 'org.bluez.AgentManager1', metodi={
        'RegisterAgent': ('os', '', None), 'RequestDefaultAgent': ('o', '', None), 'UnregisterAgent': ('o', '', None)})
    f.oggetto(radice, A, {
        'Address': ('s', '00:11:22:33:44:55'), 'AddressType': ('s', 'public'), 'Name': ('s', 'computer'), 'Alias': ('s', 'computer'),
        'Class': ('u', 0x10c), 'Powered': ('b', False), 'PowerState': ('s', 'off'), 'Discoverable': ('b', False),
        'DiscoverableTimeout': ('u', 0), 'Pairable': ('b', True), 'Discovering': ('b', False)}, {
        'StartDiscovery': ('', '', cerca(True)), 'StopDiscovery': ('', '', cerca(False)),
        'SetDiscoveryFilter': ('a{sv}', '', None), 'RemoveDevice': ('o', '', None)})
    for nome, mac, icona, classe, noto in (('Cuffie Studio', 'AA:00:00:00:00:01', 'audio-headset', 0x240404, True),
                                          ('Mouse da viaggio', 'AA:00:00:00:00:02', 'input-mouse', 0x580, True),
                                          ('Telefono', 'AA:00:00:00:00:03', 'phone', 0x20c, False)):
        via = f'{radice}/dev_{mac.replace(":", "_")}'

        def collega(si, via=via):
            def fai(*_):
                if not f.oggetti[radice, A]['Powered'][1]:
                    return 'org.bluez.Error.NotReady|adattatore spento'
                # Come BlueZ: lo stato è già cambiato quando il metodo risponde.
                f.cambia(via, D, Connected=si, **({'Paired': True} if si else {}))
                return ()
            return fai
        f.oggetto(via, D, {
            'Address': ('s', mac), 'AddressType': ('s', 'public'), 'Name': ('s', nome), 'Alias': ('s', nome), 'Icon': ('s', icona),
            'Class': ('u', classe), 'Appearance': ('q', 0), 'Paired': ('b', noto), 'Bonded': ('b', noto), 'Trusted': ('b', noto),
            'Blocked': ('b', False), 'Connected': ('b', False), 'LegacyPairing': ('b', False), 'Adapter': ('o', radice),
            'UUIDs': ('as', ['0000110b-0000-1000-8000-00805f9b34fb']), 'ServicesResolved': ('b', False)}, {
            'Connect': ('', '', collega(True)), 'Disconnect': ('', '', collega(False)), 'Pair': ('', '', collega(True)),
            'CancelPairing': ('', '', None)})
    f.gestore('/', '/org/bluez')
    f.oggetto(rf, RF, {n: ('b', v) for n, v in (
        ('AirplaneMode', False), ('HardwareAirplaneMode', False), ('HasAirplaneMode', True), ('ShouldShowAirplaneMode', True),
        ('BluetoothAirplaneMode', True), ('BluetoothHardwareAirplaneMode', False), ('BluetoothHasAirplaneMode', True),
        ('WwanAirplaneMode', False), ('WwanHardwareAirplaneMode', False), ('WwanHasAirplaneMode', False))})

    def segui():
        acceso = not (f.oggetti[rf, RF]['BluetoothAirplaneMode'][1] or f.oggetti[rf, RF]['AirplaneMode'][1])
        if acceso != f.oggetti[radice, A]['Powered'][1]:
            f.cambia(radice, A, Powered=acceso, PowerState='on' if acceso else 'off')
            if not acceso:
                for via, faccia in list(f.oggetti):
                    if faccia == D:
                        f.cambia(via, D, Connected=False)
        return True
    f.GLib.timeout_add(150, segui)
    f.nomi('org.bluez', RF)


def _finti(presa, diario, pronto, scena):
    import warnings
    warnings.simplefilter('ignore', DeprecationWarning)  # register_object, il solo modo da Python
    f = Finti(presa, diario)
    if scena == 'conti':  # sul bus di sessione
        conti(f)
    elif scena not in ('niente',):
        modem(f, scena)
        rete(f)
        thunderbolt(f, scena)
        impronte(f)
        utenti(f)
        accesso_remoto(f)
        sicurezza(f)
        stampa(f)
        if scena == 'pilota':
            bluetooth(f)
    f.filo.flush_sync()
    f.GLib.timeout_add(100, lambda: Path(pronto).touch())
    f.GLib.MainLoop().run()


if __name__ == '__main__':
    _finti(*sys.argv[1:])
