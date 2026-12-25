"""Account online. Google, Microsoft, Nextcloud, Exchange e Kerberos entrano dalla finestra di GNOME, l'unica che ha
le chiavi per parlare con loro; la posta IMAP e SMTP si collega da qui."""
import imaplib
import re
import smtplib
import ssl

from gi.repository import GLib, Gio, Gtk

from comune import Levetta, in_fondo

from .pezzi import Bus, Modulo, apri_gnome, pagina, riga_dialogo
from testi import _

GOA = Bus('org.gnome.OnlineAccounts', '/org/gnome/OnlineAccounts', sistema=False)
CONTO = 'org.gnome.OnlineAccounts.Account'
FORNITORI = [(_('Google'), 'google'), (_('Microsoft'), 'ms_graph'), (_('Nextcloud'), 'owncloud'), (_('Microsoft Exchange'), 'exchange'),
             ('IMAP e SMTP', 'imap_smtp'), (_('Kerberos (accesso aziendale)'), 'kerberos')]
SERVIZI = [(_('Posta'), 'Mail'), (_('Calendario'), 'Calendar'), (_('Contatti'), 'Contacts'), (_('File'), 'Files'), (_('Foto'), 'Photos'),
           (_('Musica'), 'Music'), (_('Stampanti'), 'Printers'), (_('Accesso'), 'Ticketing')]
OFFRE = {'google': ('Mail', 'Calendar', 'Files'), 'ms_graph': ('Mail', 'Calendar', 'Files')}


def _account(_):
    oggetti = GOA.chiama('GetManagedObjects', interfaccia='org.freedesktop.DBus.ObjectManager')[0]
    esito = []
    for via, facce in oggetti.items():
        a = facce.get(CONTO)
        if a:
            esito.append({'via': via, 'fornitore': a['ProviderName'], 'chi': a['PresentationIdentity'], 'scaduto': a['AttentionNeeded'],
                          'bloccato': a.get('IsLocked', False), 'servizi': [(n, k, not a.get(f'{k}Disabled', False)) for n, k in SERVIZI
                                                                        if f'org.gnome.OnlineAccounts.{k}' in facce or a.get(f'{k}Disabled')]})
    return {'account': sorted(esito, key=lambda a: a['fornitore'])}


@pagina('online-accounts', _('Account online'), dati=_account, ascolta=[(GOA, None)],
        cerca='|'.join(n for n, _ in FORNITORI) + _('##posta calendario'))
def account(p, d):
    if d['account'] and not p.stato.get('aggiungi'):
        p.gruppo(_('I tuoi account'))
        for a in d['account']:
            p.riga(a['fornitore'], a['chi'] + (_(' · richiede un nuovo accesso') if a['scaduto'] else ''), va=lambda a=a: un_account(p, a))
        return p.riga(_('Aggiungi un account…'), va=lambda: (p.stato.update(aggiungi=True), p.ridisegna()))
    p.gruppo(_('Aggiungi un account'))
    for nome, ident in FORNITORI:
        p.riga(nome, va=lambda nome=nome, ident=ident: posta(p) if ident == 'imap_smtp' else accedi(p, nome, ident))
    if d['account']:
        p.pulsanti((_('‹ I tuoi account'), lambda: (p.stato.pop('aggiungi', None), p.ridisegna())))


def un_account(p, a):
    bus = GOA.a(a['via'], CONTO)
    corpo = [riga_dialogo(n, '', Levetta(acceso, lambda v, k=k: bus.metti(f'{k}Disabled', 'b', not v, sbaglio=p.avvisa), n))
             for n, k, acceso in a['servizi']]
    tasti = [] if a['bloccato'] else [(_('Rimuovi account'), lambda: p.conferma(
        _('Rimuovere l’account?'), _('«{}» non sarà più disponibile nelle app. I dati sul server restano.').format(a['chi']), _('Rimuovi'),
        lambda: bus.manda('Remove', sbaglio=p.avvisa)), 'distruttivo')]
    if a['scaduto']:
        tasti.append((_('Accedi di nuovo'), lambda: attesa(p, (a['via'].rsplit('/', 1)[-1],), {}, a['via']), ''))
    p.dialogo(a['chi'], a['fornitore'], corpo, [*tasti, (_('Chiudi'), None, 'primario')], 480)


# Dal fornitore --------------------------------------------------------------------------

def accedi(p, nome, ident):
    spenti = {}
    corpo = [riga_dialogo(n, '', Levetta(True, lambda v, k=k: spenti.__setitem__(k, not v), n))
             for n, k in SERVIZI if k in OFFRE.get(ident, ())]
    nel_browser = ident in ('google', 'ms_graph', 'owncloud')
    p.dialogo(_('Accedi con {}').format(nome) if ident != 'owncloud' else _('Collega un server'),
              _('L’accesso avviene sulla pagina ufficiale del fornitore, nel browser. Questo computer non vede la tua password.')
              if ident in OFFRE else _('Le credenziali si inseriscono nella pagina di accesso del tuo server, non qui.') if nel_browser
              else _('I dati si scrivono nella finestra di GNOME, che li custodisce nel portachiavi.'), corpo,
              [(_('Annulla'), None, ''), (_('Apri il browser') if ident in OFFRE else _('Continua'),
                                       lambda: attesa(p, ('add', ident), spenti), 'primario')], 480)


def attesa(p, dove, spenti, via=None):
    """Aspetta che il servizio annunci l'account nuovo, o che quello scaduto (via) torni buono."""
    filo, ascolti = GOA.filo, []

    def fatto(nuovo):
        for k, spento in spenti.items():
            if spento:
                GOA.a(nuovo, CONTO).metti(f'{k}Disabled', 'b', True, sbaglio=p.avvisa)
        p.stato.pop('aggiungi', None)
        di.close()
        p.aggiorna(100)

    def comparso(_c, _m, _p, _i, _s, valori):
        nuovo, facce = valori.unpack()
        if not via and CONTO in facce:
            fatto(nuovo)

    def cambiato(_c, _m, percorso, _i, _s, valori):
        if via and percorso == via and valori.unpack()[1].get('AttentionNeeded') is False:
            fatto(via)
    for faccia, nome, f in (('org.freedesktop.DBus.ObjectManager', 'InterfacesAdded', comparso),
                            ('org.freedesktop.DBus.Properties', 'PropertiesChanged', cambiato)):
        ascolti.append(filo.signal_subscribe(GOA.nome, faccia, nome, None, None, Gio.DBusSignalFlags.NONE, f))
    di = p.dialogo(_('In attesa dell’accesso'), _('Completa l’accesso nella finestra di GNOME e nel browser. Questa finestra si aggiorna da sola.'),
                   [Gtk.Spinner(spinning=True, height_request=34)], [(_('Annulla'), None, ''), (
                       _('Riprova'), lambda: apri_gnome(p, 'online-accounts', *dove) or True, 'primario')], 480)
    di.connect('closed', lambda *_: [filo.signal_unsubscribe(i) for i in ascolti])
    apri_gnome(p, 'online-accounts', *dove)


# IMAP e SMTP ----------------------------------------------------------------------------

def _host(scritto):
    return None if re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(:\d{1,5})?', scritto) else _('Scrivi il nome del server, per esempio imap.esempio.it.')


def _perche(e, server):
    if isinstance(e, ssl.SSLCertVerificationError):
        return _('Il certificato di {} non è valido: potrebbe non essere il server giusto.').format(server)
    if isinstance(e, (imaplib.IMAP4.error, smtplib.SMTPAuthenticationError)) and not isinstance(e, imaplib.IMAP4.abort):
        return _('{} ha rifiutato il nome utente o la password.').format(server)
    if isinstance(e, smtplib.SMTPNotSupportedError):
        return _('{} non offre una connessione cifrata.').format(server)
    return _('{} non risponde. Controlla l’indirizzo e la connessione.').format(server)


def _prova(server, porte, collega):
    """Prova prima la porta cifrata, poi quella con STARTTLS. Mai in chiaro. Torna (modo, extra)."""
    nome, _, porta = server.partition(':')
    ultimo = None
    for n, modo in porte:
        if porta and int(porta) != n and porta in [str(q) for q, _ in porte]:
            continue
        try:
            return modo, collega(nome, int(porta or n), modo)
        except imaplib.IMAP4.abort as e:
            ultimo = e
        except (imaplib.IMAP4.error, smtplib.SMTPAuthenticationError, ssl.SSLCertVerificationError) as e:
            raise ValueError(_perche(e, nome)) from None
        except (OSError, smtplib.SMTPException) as e:
            ultimo = e
    raise ValueError(_perche(ultimo, nome))


def prova_imap(server, utente, parola, contesto=None):
    contesto = contesto or ssl.create_default_context()

    def collega(nome, porta, modo):
        c = imaplib.IMAP4_SSL(nome, porta, ssl_context=contesto, timeout=15) if modo == 'ssl' else imaplib.IMAP4(nome, porta, timeout=15)
        try:
            if modo == 'tls':
                c.starttls(contesto)
            c.login(utente, parola)
        finally:
            c.shutdown()
    return _prova(server, ((993, 'ssl'), (143, 'tls')), collega)[0]


def prova_smtp(server, utente, parola, contesto=None):
    """Torna (modo, metodi di accesso offerti)."""
    contesto = contesto or ssl.create_default_context()

    def collega(nome, porta, modo):
        c = smtplib.SMTP_SSL(nome, porta, timeout=15, context=contesto) if modo == 'ssl' else smtplib.SMTP(nome, porta, timeout=15)
        try:
            if modo == 'tls':
                c.starttls(context=contesto)
            c.ehlo()
            c.login(utente, parola)
            return c.esmtp_features.get('auth', '').upper().split()
        finally:
            c.close()
    return _prova(server, ((465, 'ssl'), (587, 'tls')), collega)


def dettagli(nome, email, utente, imap, modo_imap, smtp, modo_smtp, accessi):
    """Le stesse chiavi che scrive GNOME: qualunque programma di posta le capisce."""
    si = lambda v: 'true' if v else 'false'  # noqa: E731
    return {'Enabled': 'true', 'EmailAddress': email, 'Name': nome, 'ImapHost': imap, 'ImapUserName': utente, 'ImapUseSsl': si(modo_imap == 'ssl'),
            'ImapUseTls': si(modo_imap == 'tls'), 'ImapAcceptSslErrors': 'false', 'SmtpHost': smtp, 'SmtpUseAuth': 'true',
            'SmtpUserName': utente, 'SmtpAuthLogin': si('LOGIN' in accessi), 'SmtpAuthPlain': si('PLAIN' in accessi or 'LOGIN' not in accessi),
            'SmtpUseSsl': si(modo_smtp == 'ssl'), 'SmtpUseTls': si(modo_smtp == 'tls'), 'SmtpAcceptSslErrors': 'false'}


def posta(p):
    m = Modulo()
    proposti = {}

    def proponi(*_):
        """Dall'indirizzo si indovinano gli altri campi, finché nessuno li ha toccati."""
        scritto = email.get_text().strip()
        dominio = scritto.partition('@')[2]
        for c, v in ((utente, scritto), (imap, dominio and f'imap.{dominio}'), (smtp, dominio and f'smtp.{dominio}')):
            if c.get_text() == proposti.get(c, ''):
                proposti[c] = v
                c.set_text(v)
    nome = m.campo(_('Nome'), GLib.get_real_name() if GLib.get_real_name() != 'Unknown' else '')
    email = m.campo('E-mail', '', 'nome@esempio.it', controlla=lambda v: None if re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', v) else _('Scrivi un indirizzo valido.'))
    parola = m.campo(_('Password'), password=True, controlla=lambda v: None if v else _('Scrivi la password.'))
    utente = m.campo(_('Nome utente'), controlla=lambda v: None if v else _('Scrivi il nome utente.'))
    imap = m.campo(_('Server IMAP'), '', 'imap.esempio.it', controlla=_host)
    smtp = m.campo(_('Server SMTP'), '', 'smtp.esempio.it', controlla=_host)
    email.connect('changed', proponi)

    def collega():
        if not m.vale():
            return True
        n, e, u, i, s = (c.get_text().strip() for c in (nome, email, utente, imap, smtp))
        segreto = parola.get_text()
        pulsante = di.get_default_widget()
        pulsante.set_sensitive(False)
        di.errore('')

        def lavora():
            try:
                modo = prova_imap(i, u, segreto)
                return dettagli(n, e, u, i, modo, s, *prova_smtp(s, u, segreto)), ''
            except ValueError as x:
                return None, str(x)

        def male(perche):
            pulsante.set_sensitive(True)
            di.errore(perche or _('L’account non è stato aggiunto.'))

        def provato(esito):
            quali, perche = esito
            if perche:
                return male(perche)
            segreti = {k: GLib.Variant('s', segreto) for k in ('imap-password', 'smtp-password')}
            GOA.a('/org/gnome/OnlineAccounts/Manager', 'org.gnome.OnlineAccounts.Manager').manda(
                'AddAccount', '(sssa{sv}a{ss})', 'imap_smtp', u, e, segreti, quali, sbaglio=male,
                dopo=lambda *_: (p.stato.pop('aggiungi', None), di.close(), p.aggiorna(100)))
        in_fondo(lavora, provato)
        return True
    di = p.dialogo('IMAP e SMTP', _('La password va solo al tuo server e nel portachiavi.'), [m],
                   [(_('Annulla'), None, ''), (_('Collega'), collega, 'primario')], 480, fuoco=email)
