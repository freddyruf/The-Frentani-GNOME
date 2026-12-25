"""Thunderbolt, impronte, sicurezza del dispositivo e accesso remoto: ognuno ha il suo servizio di sistema."""
import os
import socket
import tempfile
from pathlib import Path

from gi.repository import Gio, GLib, Gtk

from comune import Levetta, in_fondo, scatola, tasto, testo

from .pezzi import Bus, esegui, messaggio, pagina, rifiutato, riga_dialogo
from testi import _

# Thunderbolt ------------------------------------------------------------------------

BOLT = Bus('org.freedesktop.bolt', '/org/freedesktop/bolt', 'org.freedesktop.bolt1.Manager')
DISPOSITIVO = 'org.freedesktop.bolt1.Device'


def _bolt(_):
    d = {'gestore': BOLT.leggi(), 'domini': [], 'dispositivi': []}
    if d['gestore']:
        d['domini'] = BOLT.chiama('ListDomains')[0]
        d['dispositivi'] = [BOLT.a(via, DISPOSITIVO).leggi() | {'via': via} for via in BOLT.chiama('ListDevices')[0]]
    return d


def stato_bolt(x):
    if x['Status'] == 'disconnected':
        return _('Non connesso') + (' · ricordato' if x['Stored'] else '')
    return {'connected': _('In attesa di autorizzazione'), 'authorizing': _('Autorizzazione in corso…'), 'connecting': _('Connessione…'),
            'auth-error': _('Autorizzazione non riuscita')}.get(x['Status'], 'Autorizzato')


@pagina('thunderbolt', _('Thunderbolt'), dati=_bolt, ascolta=[(BOLT, None)], cerca=_('Accesso diretto##usb4 dock egpu bolt'),
        c_e=lambda: any(Path('/sys/bus/thunderbolt/devices').glob('*')))
def thunderbolt(p, d):
    if not d['domini']:
        return p.vuoto(_('Thunderbolt non disponibile'), _('Questo computer non ha un controller Thunderbolt, oppure è disattivato nelle '
                       'impostazioni del firmware.'))
    p.levetta(_('Accesso diretto'), accesa=d['gestore'].get('AuthMode') == 'enabled',
              sotto=_('Consente a dock ed eGPU di usare direttamente la memoria'),
              cambia=lambda v: BOLT.metti('AuthMode', 's', 'enabled' if v else 'disabled', sbaglio=p.avvisa))
    veri = [x for x in d['dispositivi'] if x.get('Type') != 'host']
    if not veri:
        return p.vuoto(_('Nessun dispositivo'), _('Collega un dispositivo Thunderbolt o USB4: comparirà qui per essere autorizzato.'))
    p.gruppo(_('Dispositivi'))
    for x in sorted(veri, key=lambda x: x['Status'] == 'disconnected'):
        nome = x.get('Label') or ' '.join(filter(None, (x['Vendor'], x['Name'])))
        # Mai da soli: chi collega il dispositivo deve dire di sì.
        p.riga(nome, stato_bolt(x), va=lambda x=x, n=nome: (_autorizza if x['Status'] in ('connected', 'auth-error') else _un_bolt)(p, x, n))


def _autorizza(p, x, nome):
    ricorda = Levetta(True, lambda v: None, _('Ricorda questo dispositivo'))

    def vai():
        if ricorda.accesa:
            BOLT.manda('EnrollDevice', '(sss)', x['Uid'], 'auto', '', sbaglio=p.avvisa)
        else:
            BOLT.a(x['via'], DISPOSITIVO).manda('Authorize', '(s)', '', sbaglio=p.avvisa)
    p.dialogo(_('Autorizzare il dispositivo?'), _('«{}» potrà accedere al computer. Autorizza solo dispositivi di cui ti fidi.').format(nome),
              [riga_dialogo(_('Ricorda questo dispositivo'), '', ricorda)], [(_('Non ora'), None, ''), (_('Autorizza'), vai, 'primario')], 480)


def _un_bolt(p, x, nome):
    quando = x.get('StoreTime') or x.get('AuthorizeTime')
    corpo = [riga_dialogo(n, '', testo(v, 'valore-riga', _('dato'))) for n, v in (
        (_('Stato'), _('Autorizzato') if x['Stored'] or x['Status'] == 'authorized' else stato_bolt(x)), (_('Identificativo'), x['Uid']),
        (_('Prima autorizzazione'), GLib.DateTime.new_from_unix_local(quando).format('%-d %b %Y') if quando else '')) if v]
    if x['Stored']:
        corpo.append(riga_dialogo(_('Autorizza automaticamente'), '', Levetta(
            x['Policy'] == 'auto', lambda v: BOLT.a(x['via'], DISPOSITIVO).metti('Policy', 's', 'auto' if v else 'manual', sbaglio=p.avvisa),
            _('Autorizza automaticamente'))))
    p.dialogo(nome, '', corpo, [*([(_('Dimentica dispositivo'), lambda: BOLT.manda(
        'ForgetDevice', '(s)', x['Uid'], dopo=lambda *_: p.aggiorna(50), sbaglio=p.avvisa), 'distruttivo')] if x['Stored'] else []),
        (_('Chiudi'), None, 'primario')], 480)


# Impronte ---------------------------------------------------------------------------

DITO = Bus('net.reactivated.Fprint', '/net/reactivated/Fprint/Manager', 'net.reactivated.Fprint.Manager')
LETTORE = 'net.reactivated.Fprint.Device'
DITA = [(f'{n} {"destr" if lato == "right" else "sinistr"}{fine}', f'{lato}-{k}') for lato in ('right', 'left') for n, k, fine in (
    ('Indice', 'index-finger', 'o'), (_('Pollice'), 'thumb', 'o'), (_('Medio'), 'middle-finger', 'o'), (_('Anulare'), 'ring-finger', 'o'),
    (_('Mignolo'), 'little-finger', 'o'))]
CONSIGLI = {'enroll-retry-scan': _('Riprova: il dito non si è letto bene.'), 'enroll-swipe-too-short': _('Troppo breve: tieni il dito più a lungo.'),
            'enroll-finger-not-centered': _('Metti il dito al centro.'), 'enroll-remove-and-retry': _('Solleva il dito e riprova.'),
            'enroll-too-fast': _('Troppo veloce: appoggia il dito con calma.'), 'enroll-duplicate': _('Questo dito è già registrato.'),
            'enroll-data-full': _('Il lettore è pieno: elimina prima un’impronta.'), 'enroll-disconnected': _('Il lettore si è scollegato.')}


def lettore():
    """(percorso, dita registrate) oppure None. Chi non ha il lettore non vede niente."""
    try:
        via = DITO.chiama(_('GetDefaultDevice'))[0]
    except GLib.Error:
        return None
    try:
        return via, DITO.a(via, LETTORE).chiama('ListEnrolledFingers', '(s)', '')[0]
    except GLib.Error:  # nessuna impronta è un errore, per fprintd
        return via, []


def riga_impronta(p, d):
    via, dita = d['dito']
    p.riga(_('Impronta digitale'), valore=f'{len(dita)} registrate' if len(dita) > 1 else _('Registrata') if dita else _('Non impostata'),
           va=lambda: impronta(p, via, dita))


def impronta(p, via, dita):
    prime, altre = [DITA[0], DITA[1], DITA[5]], [x for x in DITA if x not in (DITA[0], DITA[1], DITA[5])]

    def scelta(nome, dito):
        b = tasto(None, None, lambda: (di.close(), scansione(p, via, nome, dito)), 'riga-scelta')
        b.set_child(scatola(False, 8, testo(nome, hexpand=True), testo('registrata' if dito in dita else '›', 'valore-riga')))
        return b
    corpo = [scelta(*x) for x in prime]
    altro = Gtk.DropDown.new_from_strings([_('Altro dito…')] + [n for n, _ in altre])
    altro.connect('notify::selected', lambda *_: altro.get_selected() and (di.close(), scansione(p, via, *altre[altro.get_selected() - 1])))
    corpo.append(altro)
    via_tutte = [(_('Elimina impronte'), lambda: p.conferma(
        _('Eliminare le impronte?'), _('Per entrare servirà di nuovo la password.'), _('Elimina'), lambda: _con_lettore(
            p, via, lambda bus, basta: bus.manda('DeleteEnrolledFingers2', dopo=lambda *_: basta(), sbaglio=lambda e: basta(e or ' ')))),
        'distruttivo')] if dita else []
    di = p.dialogo(_('Accesso con impronta'), _('Scegli il dito da registrare.'), corpo, [*via_tutte, (_('Annulla'), None, '')], 480)


def _con_lettore(p, via, fai):
    """Prende il lettore, chiama fai(bus, basta) e lo rilascia quando si chiama basta(errore)."""
    bus = DITO.a(via, LETTORE)

    def basta(perche=''):
        bus.manda('Release')
        p.avvisa(perche.strip())
    bus.manda('Claim', '(s)', '', dopo=lambda *_: fai(bus, basta), sbaglio=lambda e: p.avvisa(e))


def scansione(p, via, nome, dito):
    passi = DITO.a(via, LETTORE).leggi().get('num-enroll-stages', 0)

    def fai(bus, basta):
        fatti, finito, filo = [0], [False], bus.filo

        def frase():
            return _('Appoggia e solleva il dito sul lettore più volte.') + (
                _(' Passaggio {} di {}.').format(min(fatti[0] + 1, passi), passi) if passi > 0 else '')
        scritta = testo(frase(), wrap=True, ellipsize=0)
        barra = Gtk.ProgressBar()
        di = p.dialogo(nome, '', [scritta, barra], [(_('Annulla'), None, '')], 480)

        def chiudi(perche=''):
            if finito[0]:
                return
            finito[0] = True
            filo.signal_unsubscribe(ascolto)
            bus.manda('EnrollStop', dopo=lambda *_: basta(perche), sbaglio=lambda _: basta(perche))
            di.close()

        def arrivato(_c, _m, _p, _i, _s, valori):
            esito, ultimo = valori.unpack()
            if esito == 'enroll-stage-passed':
                fatti[0] += 1
                scritta.set_text(frase())
                barra.set_fraction(min(1, fatti[0] / passi) if passi > 0 else 0)
                di.errore('')
            elif esito == 'enroll-completed':
                chiudi()
                p.dialogo(_('Impronta registrata'), _('Ora puoi sbloccare lo schermo e autorizzare con il dito.'), (), [(_('Fine'), None, 'primario')])
            elif ultimo:
                chiudi(CONSIGLI.get(esito, _('La registrazione non è riuscita.')))
            else:
                di.errore(CONSIGLI.get(esito, CONSIGLI['enroll-retry-scan']))
        ascolto = filo.signal_subscribe(bus.nome, LETTORE, 'EnrollStatus', via, None, Gio.DBusSignalFlags.NONE, arrivato)
        di.connect('closed', lambda *_: chiudi())
        bus.manda('EnrollStart', '(s)', dito, sbaglio=lambda e: chiudi(e or ' '))
    _con_lettore(p, via, fai)


# Sicurezza del dispositivo -------------------------------------------------------------

FWUPD = Bus('org.freedesktop.fwupd', '/')
ESITI = {1: _('Attivo'), 2: _('Non attivo'), 3: _('Valido'), 4: _('Non valido'), 5: _('Bloccato'), 6: _('Non bloccato'), 7: _('Cifrato'), 8: _('Non cifrato'),
         9: _('Alterato'), 10: _('Integro'), 11: _('Trovato'), 12: _('Non trovato'), 13: _('Supportato'), 14: _('Non supportato')}


def avvio_protetto(cartella='/sys/firmware/efi/efivars'):
    """True, False, o None se il computer non usa UEFI."""
    for f in Path(cartella).glob('SecureBoot-8be4df61-*'):
        try:
            return f.read_bytes()[-1] == 1
        except (OSError, IndexError):
            pass
    return None


def _sicurezza(_):
    try:
        voci = FWUPD.chiama('GetHostSecurityAttrs')[0]
    except GLib.Error:
        voci = []
    return {'avvio': avvio_protetto(), 'livello': FWUPD.leggi().get('HostSecurityId', ''),
            'voci': [{k: v.get(k) for k in ('Name', 'Description', 'HsiResult', 'Flags')} for v in voci if not v.get('Flags', 0) & 2]}


@pagina('device-security', _('Sicurezza del dispositivo'), 'privacy', dati=_sicurezza, cerca=_('Avvio protetto##secure boot firmware hsi'))
def sicurezza(p, d):
    p.riga(_('Avvio protetto'), _('All’accensione parte solo un sistema firmato'),
           valore={True: _('Attivo'), False: _('Non attivo'), None: _('Non disponibile')}[d['avvio']])
    if not d['voci']:
        return p.nota(_('Gli altri controlli del firmware non sono disponibili su questo computer.'))
    p.gruppo(_('Dettagli tecnici'))
    if d['livello']:
        p.riga(_('Livello di sicurezza'), valore=d['livello'].split(' ')[0], mono=True)
    for v in sorted(d['voci'], key=lambda v: (v['Flags'] or 0) & 1):
        spiega = ' '.join((v['Description'] or '').split())
        p.riga(v['Name'] or _('Controllo'), valore=ESITI.get(v['HsiResult'], 'Sconosciuto'), va=lambda v=v, s=spiega: p.dialogo(
            v['Name'], s or _('Nessuna spiegazione disponibile.')))

    def copia():
        p.get_clipboard().set('\n'.join([d['livello']] + [f"{v['Name']}: {ESITI.get(v['HsiResult'], '?')}" for v in d['voci']]))
        p.finestra.avvisa(_('Dettagli copiati'))
    p.pulsanti((_('Copia'), copia))


# Accesso remoto: il servizio di sistema di gnome-remote-desktop ---------------------------

REMOTO = Bus('org.gnome.RemoteDesktop.Configuration', '/org/gnome/RemoteDesktop/Configuration',
             'org.gnome.RemoteDesktop.Configuration.Rdp.Server')


def _remoto(_):
    # Nome e password non si leggono qui: il servizio chiederebbe la password dell'amministratore solo ad aprire la pagina.
    return {'server': REMOTO.leggi()}


def crea_certificato(cartella):
    chiave, cert = Path(cartella) / 'rdp-tls.key', Path(cartella) / 'rdp-tls.crt'
    ok, perche = esegui(['openssl', 'req', '-x509', '-newkey', 'rsa:4096', '-nodes', '-days', '730', '-subj',
                         f'/CN={socket.gethostname()}', '-keyout', str(chiave), '-out', str(cert)], secondi=60, vero_errore=True)
    if ok:
        chiave.chmod(0o600)
    return (cert, chiave, '') if ok else (None, None, perche)


def _importa_certificato(dopo, sbaglio):
    """Il file si passa aperto, non per nome: il servizio gira con un altro utente."""
    posto = tempfile.TemporaryDirectory(dir=GLib.get_user_runtime_dir())

    def pronti(tre):
        cert, chiave, perche = tre
        if perche:
            posto.cleanup()
            return sbaglio(perche)
        lista = Gio.UnixFDList.new()
        numeri = []
        for f in (cert, chiave):
            n = os.open(f, os.O_RDONLY)
            numeri.append(lista.append(n))
            os.close(n)

        def finito(filo, esito):
            posto.cleanup()
            try:
                filo.call_with_unix_fd_list_finish(esito)
            except GLib.Error as e:
                return sbaglio(None if rifiutato(e) else messaggio(e))
            dopo()
        REMOTO.filo.call_with_unix_fd_list(
            REMOTO.nome, REMOTO.percorso, REMOTO.interfaccia, 'ImportCertificate',
            GLib.Variant('((sh)(sh))', ((str(cert), numeri[0]), (str(chiave), numeri[1]))), None,
            Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 120000, lista, None, finito)
    in_fondo(lambda: crea_certificato(posto.name), pronti)


@pagina('remote-login', _('Accesso remoto'), 'remote-desktop', dati=_remoto, ascolta=[(REMOTO, REMOTO.percorso)], cerca=_('Accesso remoto##rdp'))
def accesso_remoto(p, d):
    from .sistema import dati_rdp, genera_parola
    s = d['server']
    if not s:
        return p.vuoto(_('Accesso remoto non disponibile'), _('Il servizio di gnome-remote-desktop non risponde.'))
    p.nota(_('Entra nel tuo account da un altro dispositivo quando il computer è libero.'))
    chi = p.stato.get('chi')

    def salva(nome, parola, dopo=lambda: None):
        nuovi = {'username': nome, 'password': parola}
        REMOTO.manda('SetCredentials', '(a{sv})', {k: GLib.Variant('s', v) for k, v in nuovi.items()}, sbaglio=p.avvisa,
                     dopo=lambda *_: (p.stato.update(chi=nuovi), dopo(), p.ridisegna()))

    def chiedi(dopo):
        REMOTO.manda('GetCredentials', sbaglio=p.avvisa, dopo=lambda c: (p.stato.update(chi=c), dopo(c)))

    def cambia(v):
        if not v:
            return REMOTO.manda('Disable', sbaglio=p.avvisa, dopo=lambda *_: p.aggiorna(100))

        def accendi():
            REMOTO.manda('Enable', sbaglio=p.avvisa, dopo=lambda *_: p.aggiorna(100))

        def certificato():
            accendi() if s['TlsFingerprint'] else _importa_certificato(accendi, p.avvisa)

        def con(c):
            certificato() if c.get('password') else salva(c.get('username') or GLib.get_user_name(), genera_parola(), certificato)
        con(chi) if chi else chiedi(con)
    p.levetta(_('Accesso remoto'), accesa=s['Enabled'], cambia=cambia)
    dati_rdp(p, chi, salva, str(s['Port']), lambda: s['TlsFingerprint'].upper(), mostra=lambda: chiedi(lambda _: p.ridisegna()))
