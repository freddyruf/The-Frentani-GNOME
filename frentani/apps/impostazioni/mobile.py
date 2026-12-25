"""Rete mobile: ModemManager per il modem e la SIM, NetworkManager per la connessione dati."""
import gi

gi.require_version('NM', '1.0')
from gi.repository import GLib, Gtk, NM

from comune import in_fondo, scatola, testo

from .pezzi import Bus, Modulo, Tondo, messaggio, pagina, rifiutato, riga_dialogo
from .reti import cliente, con_segreti, fatto, salva_remota
from testi import _

MODEM = Bus('org.freedesktop.ModemManager1', '/org/freedesktop/ModemManager1', 'org.freedesktop.ModemManager1.Modem')
SIM = 'org.freedesktop.ModemManager1.Sim'
RETE3G = 'org.freedesktop.ModemManager1.Modem.Modem3gpp'
PIN, PUK = 2, 4  # MMModemLock
GENERAZIONI = ((16, '5G'), (8, '4G'), (4, '3G'), (2, '2G'))


def _modem(_):
    try:
        oggetti = MODEM.chiama('GetManagedObjects', interfaccia='org.freedesktop.DBus.ObjectManager')[0]
    except GLib.Error:
        return {'modem': None}
    # shortcut: si mostra il primo modem; una scelta serve solo a chi ne ha due.
    trovati = sorted((via, f) for via, f in oggetti.items() if MODEM.interfaccia in f)
    if not trovati:
        return {'modem': None}
    via, facce = trovati[0]
    return {'modem': facce[MODEM.interfaccia], 'rete': facce.get(RETE3G, {}), 'via': via}


def nome_modo(modo):
    """(consentiti, preferito) di ModemManager → '4G (preferita), 3G, 2G'."""
    consentiti, preferito = modo
    voci = [n + (' (preferita)' if g == preferito else '') for g, n in GENERAZIONI if consentiti & g]
    return _('Solo ') + voci[0] if len(voci) == 1 else ', '.join(voci) or _('Automatica')


def nome_tecnica(bit):
    return next((n for maschera, n in ((1 << 15, '5G'), (1 << 14 | 3 << 16, '4G'), (0x3e0 | 0x3c00, '3G'), (0x1e, '2G'))
                 if bit & maschera), '')


def tentativi(n):
    return _('Resta 1 tentativo: se sbagli servirà il PUK dell’operatore.') if n == 1 else _('Restano {} tentativi.').format(n)


def _pin_valido(v):
    return None if v.isdigit() and 4 <= len(v) <= 8 else _('Il PIN ha da 4 a 8 cifre.')


def _perche(errore):
    return 'PIN errato.' if 'ncorrect password' in errore else errore


def _connessione(d):
    """(dispositivo, profilo dati) di NetworkManager per questo modem."""
    c = cliente()
    disp = next((x for x in c.get_devices() if x.get_device_type() == NM.DeviceType.MODEM and x.get_udi() == d['via']), None) if c else None
    return disp, next((x for x in disp.get_available_connections() if x.get_setting_gsm()), None) if disp else None


def c_e_un_modem():
    c = cliente()
    return bool(c) and any(x.get_device_type() == NM.DeviceType.MODEM for x in c.get_devices())


@pagina('wwan', _('Rete mobile'), dati=_modem, ascolta=[(MODEM, None)], c_e=c_e_un_modem,
        cerca=_('Dati mobili|Roaming dati|Modalità di rete|Scegli rete|Nome punto di accesso (APN)|Blocco SIM con PIN|Cambia PIN…|'
              'Dettagli modem##sim internet chiavetta wwan operatore'))
def mobile(p, d):
    m = d['modem']
    if not m:
        return p.vuoto(_('Nessun modem'), _('Non è stato trovato un modem WWAN. Collega una chiavetta o un modem USB.'))
    if m['UnlockRequired'] in (PIN, PUK):
        return p.vuoto('SIM bloccata', _('Per usare la rete mobile serve il PIN della SIM.') if m['UnlockRequired'] == PIN else
                       _('Il PIN è stato sbagliato troppe volte: serve il PUK, scritto sulla tessera della SIM.'), _('Sblocca…'), lambda: sblocca(p, d))
    if m['Sim'] == '/' or m['State'] == -1 and m['StateFailedReason'] == 2:
        return p.vuoto(_('Nessuna SIM'), _('Inserisci una SIM nel computer spento e riaccendilo per usare la rete mobile.'))
    bus, r = MODEM.a(d['via']), d['rete']
    disp, dati = _connessione(d)
    if disp:
        p.lega(disp, 'state-changed', lambda *_: p.aggiorna())
    accesi = bool(disp and disp.get_active_connection())

    def accendi(v):
        c = cliente()
        con_segreti(p, dati, lambda con: (setattr(con.get_setting_connection().props, 'autoconnect', v), salva_remota(p, c, dati, con)))
        if v:
            c.activate_connection_async(dati, disp, None, None, fatto(p, 'activate_connection_finish'))
        elif disp.get_active_connection():
            disp.disconnect_async(None, fatto(p, 'disconnect_finish'))
    p.levetta(_('Dati mobili'), accesa=accesi, cambia=accendi, attiva=bool(dati), sotto='' if dati else _('Prima scegli un punto di accesso (APN)'))
    dove = {1: _('Rete di casa'), 5: _('In roaming'), 2: _('Cerco la rete'), 3: _('Rete non consentita')}.get(r.get('RegistrationState'), 'Nessuna rete')
    forza = m['SignalQuality'][0]
    segnale = _('segnale ') + ('ottimo' if forza > 75 else 'buono' if forza > 45 else 'debole' if forza > 15 else 'assente')
    p.riga(_('Operatore'), ' · '.join(filter(None, (dove, r.get('RegistrationState') in (1, 5) and segnale, nome_tecnica(m['AccessTechnologies'])))),
           valore=r.get('OperatorName') or '—')

    def roaming(v):
        con_segreti(p, dati, lambda con: (setattr(con.get_setting_gsm().props, 'home_only', not v), salva_remota(p, cliente(), dati, con)))
    p.levetta(_('Roaming dati'), accesa=bool(dati) and not dati.get_setting_gsm().get_home_only(), cambia=roaming, attiva=bool(dati),
              sotto=_('Può comportare costi aggiuntivi'))
    p.gruppo(_('Rete'))
    p.scelta(_('Modalità di rete'), [(nome_modo(v), v) for v in dict.fromkeys(map(tuple, m['SupportedModes']))], attuale=tuple(m['CurrentModes']),
             cambia=lambda v: bus.manda('SetCurrentModes', '((uu))', v, sbaglio=p.avvisa), altro=nome_modo)
    a_mano = dati and dati.get_setting_gsm().get_network_id()
    p.riga(_('Scegli rete'), valore=(r.get('OperatorName') or a_mano) if a_mano else _('Automatica'), va=lambda: scegli_rete(p, d, dati, a_mano))
    p.riga(_('Nome punto di accesso (APN)'), valore=(dati.get_setting_gsm().get_apn() if dati else '') or _('Automatico'), va=lambda: apn(p, disp, dati))
    p.gruppo('SIM e utilizzo')
    chiusa = bool(r.get('EnabledFacilityLocks', 0) & 1)
    p.levetta(_('Blocco SIM con PIN'), accesa=chiusa, sotto=_('Richiedi il PIN all’avvio'), cambia=lambda v: blocco(p, d, v))
    p.riga(_('Cambia PIN…'), va=lambda: cambia_pin(p, d), attiva=chiusa, sotto='' if chiusa else _('Prima attiva il blocco con PIN'))
    p.riga(_('Dettagli modem'), va=lambda: p.dialogo(_('Dettagli modem'), '', [riga_dialogo(n, '', testo(v, 'valore-riga', _('dato'), selectable=True)) for n, v in (
        (_('Produttore'), m['Manufacturer']), (_('Modello'), m['Model']), (_('Firmware'), m['Revision']), ('IMEI', m['EquipmentIdentifier'])) if v]))


def _manda_pin(p, d, di, metodo, firma, *valori):
    """Alla SIM; l'errore resta nel dialogo, con i tentativi rimasti."""
    def male(perche):
        def letti(nuovi):
            m = nuovi.get('modem') or {}
            di.dopo_errore(_perche(perche or _('Non autorizzato.')), m)
        in_fondo(lambda: _modem(None), letti)
    MODEM.a(d['modem']['Sim'], SIM).manda(metodo, firma, *valori, dopo=lambda *_: (di.close(), p.aggiorna(100)), sbaglio=male)
    return True


def _resta(m):
    return m.get('UnlockRetries', {}).get(PIN)


def sblocca(p, d):
    m, puk = d['modem'], d['modem']['UnlockRequired'] == PUK
    disp, dati = _connessione(d)
    mod = Modulo()
    if puk:
        codice = mod.campo('PUK', password=True, controlla=lambda v: None if v.isdigit() and len(v) == 8 else _('Il PUK ha 8 cifre.'))
        nuovo, __ = _due_pin(mod)
        spiega = _('Serve il PUK, scritto sulla tessera della SIM, e un PIN nuovo.') + (
            _(' Tentativi rimasti: {}.').format(m['UnlockRetries'][PUK]) if PUK in m['UnlockRetries'] else '')
    else:
        codice = mod.campo('PIN', password=True, controlla=_pin_valido)
        ricorda = mod.leva(_('Ricorda il PIN'), False) if dati else None
        resta = _resta(m)
        spiega = _('Inserisci il PIN della SIM.') + (f' {tentativi(resta)}' if resta else '')

    def vai():
        if not mod.vale():
            return True
        if puk:
            return _manda_pin(p, d, di, 'SendPuk', '(ss)', codice.get_text(), nuovo.get_text())
        pin = codice.get_text()

        def ricordalo():
            if ricorda and ricorda.accesa:
                con_segreti(p, dati, lambda con: (setattr(con.get_setting_gsm().props, 'pin', pin), salva_remota(p, cliente(), dati, con)))
        di.connect('closed', lambda *__: di.fatto and ricordalo())
        di.fatto = True
        return _manda_pin(p, d, di, 'SendPin', '(s)', pin)

    def dopo_errore(perche, nuovo_):
        di.fatto = False
        if nuovo_.get('UnlockRequired') == PUK and not puk:
            di.close()
            return sblocca(p, {**d, 'modem': nuovo_})
        resta = _resta(nuovo_)
        di.errore(perche + (f' {tentativi(resta)}' if resta and perche == 'PIN errato.' and not puk else ''))
    di = p.dialogo('SIM bloccata', spiega, [mod], [(_('Annulla'), None, ''), (_('Sblocca'), vai, 'primario')], 480, fuoco=codice)
    di.dopo_errore, di.fatto = dopo_errore, False


def _due_pin(mod):
    nuovo = mod.campo(_('Nuovo PIN'), password=True, controlla=_pin_valido)
    return nuovo, mod.campo(_('Ripeti il nuovo PIN'), password=True, controlla=lambda v: None if v == nuovo.get_text() else _('I due PIN non sono uguali.'))


def _con_errore(di):
    def dopo_errore(perche, m):
        resta = _resta(m)
        di.errore(perche + (f' {tentativi(resta)}' if resta and perche == 'PIN errato.' else ''))
    di.dopo_errore = dopo_errore


def cambia_pin(p, d):
    mod = Modulo()
    vecchio = mod.campo('PIN attuale', password=True, controlla=_pin_valido)
    nuovo, __ = _due_pin(mod)
    di = p.dialogo(_('Cambia PIN'), '', [mod], [(_('Annulla'), None, ''), (_('Cambia'), lambda: not mod.vale() or _manda_pin(
        p, d, di, 'ChangePin', '(ss)', vecchio.get_text(), nuovo.get_text()), 'primario')], 480, fuoco=vecchio)
    _con_errore(di)


def blocco(p, d, si):
    mod = Modulo()
    pin = mod.campo('PIN', password=True, controlla=_pin_valido)
    di = p.dialogo(_('Blocco SIM con PIN'), _('Scrivi il PIN della SIM per ') + ('attivare' if si else 'togliere') + _(' il blocco.'), [mod],
                   [(_('Annulla'), None, ''), (_('Attiva') if si else _('Togli'), lambda: not mod.vale() or _manda_pin(
                       p, d, di, 'EnablePin', '(sb)', pin.get_text(), si), 'primario')], 480, fuoco=pin)
    _con_errore(di)
    di.connect('closed', lambda *_: p.avvisa(''))


def scegli_rete(p, d, dati, a_mano):
    """La ricerca può durare un minuto: intanto si può annullare."""
    lista, scelto = scatola(True, 8), [a_mano or '']
    primo = []

    def voce(nome, sotto, codice, attiva=True):
        t = Tondo(codice == scelto[0], lambda: scelto.__setitem__(0, codice), nome)
        t.set_group(primo[0] if primo else None)
        primo.append(t)
        r = riga_dialogo(nome, sotto, t)
        r.set_sensitive(attiva)
        lista.append(r)

    def cerca():
        try:
            return MODEM.a(d['via'], RETE3G).chiama('Scan', secondi=180)[0]
        except GLib.Error as e:
            return '' if rifiutato(e) else messaggio(e)

    def trovate(reti):
        if not di.get_root():
            return
        attesa.set_visible(False)
        if isinstance(reti, str):
            return di.errore(_('La ricerca non è riuscita. ') + reti)
        for r in reti:
            stato = {2: _('di casa') if d['rete'].get('RegistrationState') == 1 else _('in uso'), 3: _('non consentita')}.get(r.get('status'), 'disponibile')
            voce(r.get('operator-long') or r.get('operator-short') or r['operator-code'],
                 ' · '.join(filter(None, (nome_tecnica(r.get('access-technology', 0)), stato))), r['operator-code'], r.get('status') != 3)
        if not reti:
            lista.append(testo(_('Nessuna rete trovata.'), 'secondario'))

    def applica():
        MODEM.a(d['via'], RETE3G).manda('Register', '(s)', scelto[0], sbaglio=p.avvisa, dopo=lambda *_: p.aggiorna(300))
        if dati:  # NetworkManager la ricorda anche dopo il riavvio
            con_segreti(p, dati, lambda con: (setattr(con.get_setting_gsm().props, 'network_id', scelto[0] or None),
                                              salva_remota(p, cliente(), dati, con)))
    voce(_('Automatica'), '', '')
    rotella = Gtk.Spinner(spinning=True)
    attesa = riga_dialogo(_('Ricerca di altre reti…'), '', rotella)
    di = p.dialogo(_('Scegli rete'), '', [lista, attesa], [(_('Annulla'), None, ''), (_('Applica'), applica, 'primario')], 480)
    in_fondo(cerca, trovate)


def apn(p, disp, dati):
    def mostra(con):
        g, mod = con.get_setting_gsm(), Modulo()
        nome = mod.campo(_('Nome'), con.get_id(), controlla=lambda v: None if v else _('Scrivi un nome.'))
        punto = mod.campo('APN', g.get_apn() or '', controlla=lambda v: _('Senza spazi, al massimo 64 caratteri.') if ' ' in v or len(v) > 64 else
                          None if v else _('Scrivi il punto di accesso: lo dà l’operatore.'))
        utente = mod.campo(_('Nome utente'), g.get_username() or '', 'facoltativo')
        parola = mod.campo(_('Password (facoltativa)'), g.get_password() or '', password=True)

        def salva():
            if not mod.vale():
                return True
            con.get_setting_connection().props.id = nome.get_text().strip()
            g.props.apn, g.props.auto_config = punto.get_text().strip(), False
            g.props.username, g.props.password = utente.get_text().strip() or None, parola.get_text() or None
            if dati:
                salva_remota(p, cliente(), dati, con)
            else:
                cliente().add_connection_async(con, True, None, fatto(p, 'add_connection_finish'))
        p.dialogo(_('Punto di accesso'), '', [mod], [(_('Annulla'), None, ''), (_('Salva'), salva, 'primario')], 480, fuoco=punto)
    if dati:
        return con_segreti(p, dati, mostra)
    from .reti import nuova
    mostra(nuova('gsm', _('Rete mobile'), NM.SettingGsm(auto_config=True, home_only=True)))
