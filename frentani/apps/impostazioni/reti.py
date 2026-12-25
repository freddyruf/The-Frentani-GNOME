"""Wi-Fi, reti cablate, VPN e proxy, con la libreria di NetworkManager."""
import datetime
import secrets
import socket
import uuid
from pathlib import Path

import gi
gi.require_version('NM', '1.0')
from gi.repository import Gio, GLib, Gtk, NM

from comune import Levetta, campo, chiavi, scatola, svuota, tasto, testo

from .dispositivi import RADIO
from .logica import chiave_wireguard, controlla_indirizzo, elenco_ip, percorsi, piano, reti_ip
from .pezzi import Chiave, Modulo, Tondo, messaggio, pagina, segmenti
from .qr import codice, wifi as testo_qr
from testi import _

TIPO = NM.DeviceType
_cliente = None


def cliente():
    global _cliente
    if _cliente is None:
        try:
            _cliente = NM.Client.new(None)
        except GLib.Error:
            return None
    return _cliente


def pronta(p):
    c = cliente()
    if not c or not c.get_nm_running():
        p.vuoto(_('NetworkManager non risponde'), _('Il servizio che gestisce le reti è fermo.'))
        return None
    return c


def fatto(p, finisci, dopo=None):
    """Risposta di una chiamata asincrona: errore in basso, o si va avanti."""
    def risposta(oggetto, esito, *_):
        try:
            valore = getattr(oggetto, finisci)(esito)
        except GLib.Error as e:
            if p.viva:
                p.avvisa(messaggio(e))
            return
        if dopo:
            dopo(valore)
        if p.viva:
            p.aggiorna(100)
    return risposta


def ssid(cosa):
    s = cosa.get_ssid() if cosa else None
    return NM.utils_ssid_to_utf8(s.get_data()) if s else ''


def nuova(tipo, nome, *impostazioni, automatica=True):
    c = NM.SimpleConnection.new()
    c.add_setting(NM.SettingConnection(id=nome, uuid=str(uuid.uuid4()), type=tipo, autoconnect=automatica))
    for s in impostazioni:
        c.add_setting(s)
    return c


# Wi-Fi ------------------------------------------------------------------------

F, S = getattr(NM, '80211ApFlags'), getattr(NM, '80211ApSecurityFlags')


def sicurezza(ap):
    """('aperta'|'wep'|'psk'|'sae'|'azienda'|'owe', nome)."""
    insieme = ap.get_wpa_flags() | ap.get_rsn_flags()
    if insieme & S.KEY_MGMT_802_1X:
        return 'azienda', _('WPA Enterprise')
    if insieme & S.KEY_MGMT_SAE:
        return ('psk', 'WPA2 / WPA3') if insieme & S.KEY_MGMT_PSK else ('sae', 'WPA3')
    if insieme & S.KEY_MGMT_PSK:
        return 'psk', 'WPA2' if ap.get_rsn_flags() else 'WPA'
    if insieme & (S.KEY_MGMT_OWE | S.KEY_MGMT_OWE_TM):
        return 'owe', _('Aperta cifrata')
    return ('wep', 'WEP') if ap.get_flags() & F.PRIVACY else ('aperta', _('Aperta'))


def segnale(forza):
    return (_('Debole'), _('Discreto'), _('Buono'), _('Ottimo'))[(forza > 30) + (forza > 55) + (forza > 80)]


def quando(secondi):
    if not secondi:
        return _('Mai usata')
    giorni = (datetime.date.today() - datetime.date.fromtimestamp(secondi)).days
    if giorni < 31:
        return {0: _('Usata oggi'), 1: _('Usata ieri')}.get(max(giorni, 0), f'Usata {giorni} giorni fa')
    return _('Usata il ') + GLib.DateTime.new_from_unix_local(secondi).format('%-d %B %Y')


def salvate(c):
    return [x for x in c.get_connections() if x.get_setting_wireless() and x.get_setting_wireless().get_mode() != 'ap']


@pagina('wifi', _('Wi-Fi'), cerca=_('Modalità aereo|Rete nascosta…|Attiva hotspot…|Reti conosciute##wireless internet password'))
def pagina_wifi(p):
    c = pronta(p)
    if not c:
        return
    schede = [d for d in c.get_devices() if d.get_device_type() == TIPO.WIFI]
    p.lega(c, 'notify::wireless-enabled', lambda *_: p.aggiorna())
    p.lega(c, 'notify::active-connections', lambda *_: p.aggiorna())
    p.lega(c, 'connection-added', lambda *_: p.aggiorna())
    p.lega(c, 'connection-removed', lambda *_: p.aggiorna())
    p.lega(c, 'device-added', lambda *_: p.aggiorna())
    p.lega(c, 'device-removed', lambda *_: p.aggiorna())
    aereo = RADIO.leggi()

    def modo_aereo():
        if aereo.get('HasAirplaneMode'):
            p.levetta(_('Modalità aereo'), accesa=aereo['AirplaneMode'], sotto=_('Spegne Wi-Fi, Bluetooth e rete mobile'),
                      cambia=lambda v: RADIO.metti('AirplaneMode', 'b', v, dopo=lambda *_: p.aggiorna(300), sbaglio=p.avvisa))
    if not schede:
        modo_aereo()
        return p.vuoto(_('Nessuna scheda Wi-Fi'), _('Collega un adattatore Wi-Fi per vedere le reti disponibili.'))

    def accendi(v):
        c.dbus_set_property('/org/freedesktop/NetworkManager', 'org.freedesktop.NetworkManager', 'WirelessEnabled',
                            GLib.Variant('b', v), -1, None, fatto(p, 'dbus_set_property_finish'))
    if not c.wireless_get_enabled():
        modo_aereo()
        fermo = not c.wireless_hardware_get_enabled()
        return p.vuoto(_('Wi-Fi disattivato'), _('È spento dall’interruttore del computer.') if fermo else
                       _('Attiva il Wi-Fi per vedere le reti disponibili.'), None if fermo else _('Attiva Wi-Fi'),
                       lambda: accendi(True))
    scheda = next((d for d in schede if d.get_path() == p.stato.get('scheda')), schede[0])
    p.lega(scheda, 'state-changed', lambda d, nuovo, vecchio, perche: (_non_riuscita(p, d, nuovo, perche), p.aggiorna()))
    p.lega(scheda, 'access-point-added', lambda *_: p.aggiorna(1000))
    p.lega(scheda, 'access-point-removed', lambda *_: p.aggiorna(1000))
    if 'giro' not in p.stato:
        def guarda():
            attuale = next((d for d in c.get_devices() if d.get_path() == scheda.get_path()), None)
            if attuale:
                attuale.request_scan_async(None, lambda d, e: None)  # se è troppo presto NetworkManager rifiuta: va bene
            return True
        guarda()
        p.stato['giro'] = GLib.timeout_add_seconds(15, guarda)
        p.alla_fine(lambda: GLib.source_remove(p.stato['giro']))
    p.levetta(_('Wi-Fi'), accesa=True, cambia=accendi)
    modo_aereo()
    if len(schede) > 1:
        p.scelta(_('Scheda'), [(d.get_product() or d.get_iface(), d.get_path()) for d in schede], attuale=scheda.get_path(),
                 cambia=lambda v: (p.stato.update(scheda=v), p.ridisegna()))
    attiva = scheda.get_active_connection()
    remota = attiva.get_connection() if attiva else None
    if remota and remota.get_setting_wireless() and remota.get_setting_wireless().get_mode() == 'ap':
        return _hotspot_attivo(p, c, attiva, remota)
    p.gruppo(_('Reti visibili'))
    ora, reti = scheda.get_active_access_point(), {}
    for ap in scheda.get_access_points():
        chiave = (ssid(ap), sicurezza(ap)[0])
        if chiave[0] and (chiave not in reti or ap is ora or reti[chiave] is not ora and
                          ap.get_strength() > reti[chiave].get_strength()):
            reti[chiave] = ap
    note = salvate(c)
    # Fasce di segnale, non il numero: se no le righe si scambierebbero di posto di continuo.
    for (nome, tipo), ap in sorted(reti.items(), key=lambda r: (r[1] is not ora, -(r[1].get_strength() // 25), r[0][0].lower())):
        mia = next((x for x in note if ap.connection_valid(x) and ssid(x.get_setting_wireless()) == nome), None)
        if ap is ora:
            stato = _('Connessa') if attiva and attiva.get_state() == NM.ActiveConnectionState.ACTIVATED else _('Connessione…')
            punto = Tondo(True, lambda: None, stato)
            punto.set_can_target(False)
            punto.set_focusable(False)
            p.riga(nome, stato, punto, va=lambda ap=ap: dettagli(p, c, scheda, remota, ap))
        else:
            valore = _('Salvata') if mia else {'aperta': _('Aperta'), 'owe': _('Aperta')}.get(tipo, 'Protetta')
            p.riga(nome, valore, va=lambda ap=ap, mia=mia, tipo=tipo: collega(p, c, scheda, ap, mia, tipo))
    if not reti:
        p.nota(_('Cerco le reti qui intorno…'))
    p.pulsanti((_('Rete nascosta…'), lambda: rete_nascosta(p, c, scheda)),
               *[(_('Attiva hotspot…'), lambda: hotspot(p, c, scheda))] * bool(scheda.get_capabilities() & NM.DeviceWifiCapabilities.AP),
               (_('Reti conosciute'), lambda: conosciute(p, c)))


def _non_riuscita(p, d, stato, perche):
    # La password la chiede la Shell, come in GNOME; qui si spiega solo quando si arrende.
    if stato == NM.DeviceState.FAILED:
        R = NM.DeviceStateReason
        if int(perche) == int(R.NO_SECRETS) and 'prova' in p.stato and not p.finestra.get_visible_dialog():
            nome, ancora = p.stato['prova']
            return p.dialogo(_('Connessione non riuscita'), _('La password per «{}» non è corretta.').format(nome), (),
                             [(_('Annulla'), None, ''), (_('Riprova'), ancora, 'primario')], 420)
        p.finestra.avvisa({int(R.NO_SECRETS): _('Collegamento annullato: manca la password giusta.'),
                           int(R.SSID_NOT_FOUND): _('La rete non è più raggiungibile.'),
                           int(R.IP_CONFIG_UNAVAILABLE): _('La rete non ha dato un indirizzo a questo computer.')}.get(
                               int(perche), _('Collegamento non riuscito.')))


def collega(p, c, scheda, ap, mia, tipo):
    p.stato['prova'] = ssid(ap), lambda: collega(p, c, scheda, ap, mia, tipo)
    if mia:
        c.activate_connection_async(mia, scheda, ap.get_path(), None, fatto(p, 'activate_connection_finish'))
    elif tipo == 'azienda':
        nome = ssid(ap)
        nuovo = nuova('802-11-wireless', nome, NM.SettingWireless(ssid=ap.get_ssid()),
                      NM.SettingWirelessSecurity(key_mgmt='wpa-eap'))
        azienda(p, nome, nuovo, lambda x: c.add_and_activate_connection_async(
            x, scheda, ap.get_path(), None, fatto(p, 'add_and_activate_connection_finish')))
    else:
        # Vuota: NetworkManager la completa da quello che vede e la Shell chiede la password.
        c.add_and_activate_connection_async(None, scheda, ap.get_path(), None, fatto(p, 'add_and_activate_connection_finish'))


def azienda(p, titolo, con, usa):
    m = Modulo()
    salva = scheda_8021x(m, con, sempre=True)

    def connetti():
        if not m.vale():
            return True
        salva()
        usa(con)
    p.dialogo(titolo, _('Rete aziendale: i dati li dà chi la amministra.'), [m], [(_('Annulla'), None, ''), (_('Connetti'), connetti, 'primario')], 640)


def rete_nascosta(p, c, scheda):
    m = Modulo()
    note = salvate(c)
    if note:
        def scelta(v):
            if v:
                di.close()
                c.activate_connection_async(v, scheda, None, None, fatto(p, 'activate_connection_finish'))
        m.scelta(_('Connessione'), [(_('Nuova…'), None)] + [(x.get_id(), x) for x in note if x.get_setting_wireless().get_hidden()], None, scelta)
    nome = m.campo(_('Nome della rete (SSID)'), controlla=lambda v: None if 0 < len(v.encode()) <= 32 else _('Da 1 a 32 caratteri.'))
    tipo = m.scelta(_('Sicurezza'), [(_('WPA2/WPA3 Personal'), 'wpa-psk'), (_('WPA3 Personal'), 'sae'), (_('WPA Enterprise'), 'wpa-eap'),
                                  (_('Nessuna'), '')], 'wpa-psk', lambda v: segreto.set_visible(v in ('wpa-psk', 'sae')))
    segreto = m.sezione()
    parola = segreto.campo(_('Password'), password=True, controlla=lambda v: None if NM.utils_wpa_psk_valid(v) else
                           _('Servono da 8 a 63 caratteri.'))

    def connetti():
        if not m.vale():
            return True
        s = NM.SettingWireless(ssid=GLib.Bytes.new(nome.get_text().strip().encode()), hidden=True)
        con = nuova('802-11-wireless', nome.get_text().strip(), s)

        def usa(x):
            c.add_and_activate_connection_async(x, scheda, None, None, fatto(p, 'add_and_activate_connection_finish'))
        if tipo.valore:
            w = NM.SettingWirelessSecurity(key_mgmt=tipo.valore)
            if tipo.valore != 'wpa-eap':
                w.props.psk = parola.get_text()
            con.add_setting(w)
        azienda(p, nome.get_text().strip(), con, usa) if tipo.valore == 'wpa-eap' else usa(con)
    di = p.dialogo(_('Rete Wi-Fi nascosta'), '', [m], [(_('Annulla'), None, ''), (_('Connetti'), connetti, 'primario')], 480, fuoco=nome)


PAROLE = ('faro ocra miele sole ponte vela pino sale luce sasso vento lana noce mare tetto riso campo stella legno fiume '
          'gatto nuvola pane chiave porto neve foglia treno arco tazza').split()


def genera_parola():
    return '-'.join(secrets.choice(PAROLE) for _ in range(4)) + f'-{secrets.randbelow(90) + 10}'


def crea_hotspot(nome, parola, banda=''):
    s = NM.SettingWireless(ssid=GLib.Bytes.new(nome.encode()), mode='ap')
    if banda:
        s.props.band = banda
    w = NM.SettingWirelessSecurity(key_mgmt='wpa-psk', psk=parola)
    w.add_proto('rsn')
    w.add_pairwise('ccmp')
    w.add_group('ccmp')
    return nuova('802-11-wireless', _('Hotspot'), s, w, NM.SettingIP4Config(method='shared'), NM.SettingIP6Config(method='ignore'),
                 automatica=False)


def hotspot(p, c, scheda):
    m = Modulo()
    prima = next((x for x in c.get_connections() if x.get_setting_wireless() and x.get_setting_wireless().get_mode() == 'ap'), None)
    m.nota(_('Il computer smetterà di usare il Wi-Fi per navigare e condividerà l’altra connessione.') if scheda.get_active_connection()
           else _('Gli altri dispositivi useranno la connessione di questo computer.'))
    nome = m.campo(_('Nome della rete'), ssid(prima.get_setting_wireless()) if prima else socket.gethostname().split('.')[0],
                   controlla=lambda v: None if 0 < len(v.encode()) <= 32 else _('Da 1 a 32 caratteri.'))
    m.dato(_('Sicurezza'), _('WPA2 Personal'))
    parola = m.campo(_('Password (almeno 8 caratteri)'), genera_parola(),
                     controlla=lambda v: None if NM.utils_wpa_psk_valid(v) else _('Servono da 8 a 63 caratteri.'))
    bande = [(_('Automatica'), ''), (_('2,4 GHz'), 'bg')]
    if scheda.get_capabilities() & NM.DeviceWifiCapabilities.FREQ_5GHZ:
        bande.append((_('5 GHz'), 'a'))
    banda = m.scelta(_('Banda'), bande, '')

    def attiva():
        if not m.vale():
            return True
        con = crea_hotspot(nome.get_text().strip(), parola.get_text(), banda.valore)

        def poi():
            c.add_and_activate_connection_async(con, scheda, None, None, fatto(p, 'add_and_activate_connection_finish'))
        if prima:  # uno solo: il nuovo prende il posto di quello di prima
            prima.delete_async(None, fatto(p, 'delete_finish', lambda _: poi()))
        else:
            poi()
    p.dialogo(_('Attiva hotspot'), '', [m], [(_('Genera password'), lambda: parola.set_text(genera_parola()) or True, ''),
                                          (_('Annulla'), None, ''), (_('Attiva'), attiva, 'primario')], 480)


def _hotspot_attivo(p, c, attiva, remota):
    nome = ssid(remota.get_setting_wireless())
    p.riga(_('Hotspot Wi-Fi attivo'), nome, tasto(_('Disattiva'), None, lambda: c.deactivate_connection_async(
        attiva, None, fatto(p, 'deactivate_connection_finish')), 'tasto-frentani', valign=Gtk.Align.CENTER))
    r = p.riga(_('Password'), valore='••••••••', mono=True, va=lambda: con_segreti(
        p, remota, lambda x: r.dentro.valore.set_text(x.get_setting_wireless_security().get_psk() or '')))
    p.riga(_('Codice QR'), va=lambda: codice_qr(p, remota))
    p.nota(_('Gli altri dispositivi useranno la connessione cablata di questo computer.'))


SEGRETI = ('802-11-wireless-security', '802-1x', 'vpn', 'wireguard', 'gsm')


def con_segreti(p, remota, dopo):
    """dopo(copia) con le password dentro: senza, salvare la copia le cancellerebbe."""
    copia = NM.SimpleConnection.new_clone(remota)
    da_leggere = [n for n in SEGRETI if remota.get_setting_by_name(n)]

    def avanti():
        if not da_leggere:
            if p.viva:
                dopo(copia)
            return
        nome = da_leggere.pop()

        def letti(r, esito):
            try:
                copia.update_secrets(nome, r.get_secrets_finish(esito))
            except GLib.Error as e:
                if e.matches(NM.AgentManagerError.quark(), NM.AgentManagerError.NOSECRETS) or 'No agents' in e.message:
                    return avanti()  # la password non è salvata: la si chiede ogni volta
                return p.avvisa(_('Password non leggibile: ') + messaggio(e))
            avanti()
        remota.get_secrets_async(nome, None, letti)
    avanti()


def codice_qr(p, remota):
    def mostra(x):
        s, w = ssid(x.get_setting_wireless()), x.get_setting_wireless_security()
        parola = (w.get_psk() or w.get_wep_key(0) or '') if w else ''
        punti = codice(testo_qr(s, parola, 'SAE' if w and w.get_key_mgmt() == 'sae' else 'WPA' if not w or w.get_psk() else 'WEP'))
        lato = 233

        def disegna(_, cr, *__):
            n = len(punti) + 8
            k = lato // n
            fuori = (lato - k * n) // 2 + 4 * k
            cr.set_source_rgb(1, 1, 1)
            cr.paint()
            cr.set_source_rgb(0, 0, 0)
            for y, riga in enumerate(punti):
                for i, nero in enumerate(riga):
                    if nero:
                        cr.rectangle(fuori + i * k, fuori + y * k, k, k)
            cr.fill()
        area = Gtk.DrawingArea(content_width=lato, content_height=lato, halign=Gtk.Align.CENTER, accessible_role=Gtk.AccessibleRole.IMG)
        area.update_property([Gtk.AccessibleProperty.LABEL], [_('Codice QR della rete {}').format(s)])
        area.set_draw_func(disegna)
        p.dialogo(_('Condividi «{}»').format(s), _('Inquadralo con il telefono per collegarti senza digitare la password.'), [area], None, 360)
    con_segreti(p, remota, mostra)


def conosciute(p, c):
    lista = scatola(True, 4)

    def riempi(*__):
        svuota(lista)
        for x in sorted(salvate(c), key=lambda x: -x.get_setting_connection().get_timestamp()):
            if piano(cerca.get_text()) in piano(x.get_id()):
                via = tasto(_('Dimentica'), None, lambda x=x: dimentica(p, x, riempi), 'tasto-frentani', valign=Gtk.Align.CENTER)
                riga = scatola(False, 13, scatola(True, 0, testo(x.get_id(), 'nome-riga'), testo(
                    quando(x.get_setting_connection().get_timestamp()), 'sotto-riga'), hexpand=True), via)
                riga.add_css_class('riga-dialogo')
                lista.append(riga)
        if not lista.get_first_child():
            lista.append(testo(_('Nessuna rete salvata.'), 'secondario'))
    cerca = Gtk.SearchEntry(placeholder_text=_('Cerca reti salvate'), search_delay=80)
    cerca.add_css_class('casella')
    cerca.connect('search-changed', riempi)
    riempi()
    p.dialogo(_('Reti conosciute'), '', [cerca, lista], None, 480, fuoco=cerca)


def dimentica(p, x, dopo=lambda: None):
    p.conferma(_('Dimenticare la rete?'), _('La password salvata verrà eliminata e dovrai inserirla di nuovo.'), _('Dimentica'),
               lambda: x.delete_async(None, fatto(p, 'delete_finish', lambda _: dopo())))


# Il dialogo a schede -----------------------------------------------------------------

def scheda_dettagli(m, con, d, ap=None, fuori=None):
    if ap:
        m.dato(_('Segnale'), segnale(ap.get_strength()))
        m.dato(_('Velocità di collegamento'), _('{:.0f} Mb/s').format(d.get_bitrate() / 1000))
        m.dato(_('Sicurezza'), sicurezza(ap)[1])
    elif d:
        m.dato(_('Stato'), (_('Connessa') if d.get_active_connection() else _('Non connessa')) + (
            _(' · {} Mb/s').format(d.get_speed()) if isinstance(d, NM.DeviceEthernet) and d.get_speed() else ''))
    for nome, conf in ((_('Indirizzo IPv4'), d and d.get_ip4_config()), (_('Indirizzo IPv6'), d and d.get_ip6_config())):
        if conf:
            m.dato(nome, ', '.join(a.get_address() for a in conf.get_addresses()))
    if d:
        m.dato(_('Indirizzo hardware'), d.get_hw_address())
    if conf4 := d and d.get_ip4_config():
        m.dato(_('Router predefinito'), conf4.get_gateway())
        m.dato('DNS', ', '.join(conf4.get_nameservers()))
    if ap:
        m.dato(_('Frequenza'), _('{:.1f} GHz').format(ap.get_frequency() / 1000).replace('.', ','))
    s = con.get_setting_connection()
    auto = m.leva(_('Connetti automaticamente'), s.get_autoconnect())
    utenti = m.leva(_('Disponibile ad altri utenti'), s.get_num_permissions() == 0)
    consumo = m.leva(_('Connessione a consumo'), s.get_metered() in (NM.Metered.YES, NM.Metered.GUESS_YES),
                     _('Limita gli aggiornamenti in background'))
    metro = consumo.accesa
    if fuori:
        b = tasto(None, None, fuori, 'riga-scelta')
        b.set_child(scatola(False, 8, testo(_('Condividi con codice QR'), hexpand=True), testo('›', 'valore-riga')))
        m.append(b)

    def salva():
        s.props.autoconnect = auto.accesa
        if utenti.accesa != (s.get_num_permissions() == 0):
            if utenti.accesa:
                s.props.permissions = []
            else:
                s.add_permission('user', GLib.get_user_name(), None)
        if consumo.accesa != metro:
            s.props.metered = NM.Metered.YES if consumo.accesa else NM.Metered.NO
    return salva


def _mac(v):
    return None if not v or NM.utils_hwaddr_valid(v, 6) or v in ('random', 'stable', 'permanent', 'preserve') \
        else _('Serve un indirizzo come 3C:52:00:AA:10:7E')


def scheda_identita(m, con, d):
    s, w = con.get_setting_connection(), con.get_setting_wired() or con.get_setting_wireless()
    nome = m.campo(_('Nome'), s.get_id(), controlla=lambda v: None if v else _('Scrivi un nome.'))
    if w:
        mac = m.scelta(_('Indirizzo MAC'), [(_('Qualsiasi scheda'), None)] + [(v, v) for v in dict.fromkeys(filter(None, (
            w.get_mac_address(), d and (d.get_permanent_hw_address() or d.get_hw_address()))))], w.get_mac_address())
        clone = m.campo(_('Indirizzo MAC clonato'), w.get_cloned_mac_address() or '', _('lascia vuoto per non cambiarlo'), controlla=_mac)
        mtu = m.campo('MTU', str(w.get_mtu() or ''), _('Automatica'), controlla=lambda v: None if not v or v.isdigit() and
                      576 <= int(v) <= 9000 else _('Un numero da 576 a 9000, o vuoto.'))

    def salva():
        s.props.id = nome.get_text().strip()
        if w:
            w.props.mac_address = mac.valore
            w.props.cloned_mac_address = clone.get_text().strip() or None
            w.props.mtu = int(mtu.get_text().strip() or 0)
    return salva


METODI = {4: [(_('Automatico (DHCP)'), 'auto'), (_('Solo link-local'), 'link-local'), (_('Manuale'), 'manual'), (_('Disattivato'), 'disabled'),
              (_('Condivisa con altri computer'), 'shared')],
          6: [(_('Automatico'), 'auto'), (_('Automatico, solo DHCP'), 'dhcp'), (_('Solo link-local'), 'link-local'), (_('Manuale'), 'manual'),
              (_('Disattivato'), 'disabled'), (_('Condivisa con altri computer'), 'shared')]}


def scheda_ip(m, con, versione):
    famiglia = socket.AF_INET if versione == 4 else socket.AF_INET6
    s = con.get_setting_ip4_config() if versione == 4 else con.get_setting_ip6_config()
    if not s:
        s = NM.SettingIP4Config(method='auto') if versione == 4 else NM.SettingIP6Config(method='auto')
        con.add_setting(s)
    metodo, righe = [s.get_method()], []
    if metodo[0] == 'ignore':
        metodo[0] = 'disabled'

    def mostra(v):
        metodo[0] = v
        manuale.set_visible(v == 'manual')
        comune.set_visible(v in ('auto', 'dhcp', 'manual'))
        leve.set_visible(v in ('auto', 'dhcp'))
        dns_mano.set_visible(v == 'manual' or not dns_auto.accesa)

    def indirizzo(ip='', maschera='', gateway=None):
        n = len(righe)
        if n:
            manuale_righe.nota(_('Indirizzo {}').format(n + 1))
        posto = {}

        def controlla(campo_):
            def f(_):
                if n and not posto['indirizzo'].get_text().strip():
                    return None  # una riga in più lasciata vuota non conta
                gw = righe[0]['gateway'].get_text() if n == 0 else ''
                return controlla_indirizzo(posto['indirizzo'].get_text(), posto['maschera'].get_text(), gw, versione)[1].get(campo_)
            return f
        posto['indirizzo'] = manuale_righe.campo(_('Indirizzo'), ip, controlla=controlla('indirizzo'))
        posto['maschera'] = manuale_righe.campo(_('Maschera di rete') if versione == 4 else _('Prefisso'), maschera, controlla=controlla('maschera'))
        righe.append(posto)
        if gateway is not None:
            posto['gateway'] = manuale_righe.campo(_('Gateway'), gateway, controlla=controlla('gateway'))
    m.nota(_('Metodo IPv{}').format(versione), 'nome-campo')
    scelte = scatola(True, 4)
    sopra = Modulo(m._cambiato)
    m.append(sopra)
    m.append(scelte)
    manuale = m.sezione()
    manuale_righe = manuale.sezione()
    manuale.append(tasto(_('Aggiungi indirizzo'), None, lambda: indirizzo(), 'tasto-frentani', halign=Gtk.Align.START))
    leve = m.sezione()
    dns_auto = leve.leva('DNS automatico', not s.get_ignore_auto_dns(), cambia=lambda v: dns_mano.set_visible(not v))
    vie_auto = leve.leva(_('Percorsi automatici'), not s.get_ignore_auto_routes())
    comune = m.sezione()
    dns_mano = comune.sezione()
    dns = dns_mano.campo(_('Server DNS (separati da virgole)'), ', '.join(s.get_dns(i) for i in range(s.get_num_dns())),
                         '9.9.9.9, 1.1.1.1' if versione == 4 else '2620:fe::fe', controlla=lambda v: None if elenco_ip(v, versione) is not None
                         else _('Uno degli indirizzi non è IPv{}.').format(versione))
    vie_ora = '; '.join(f'{r.get_dest()}/{r.get_prefix()}/{r.get_next_hop() or ""}' for r in
                        (s.get_route(i) for i in range(s.get_num_routes())))
    vie = comune.campo(_('Percorsi (destinazione / maschera / gateway; …)'), vie_ora, _('nessun percorso statico'),
                       controlla=lambda v: None if v == vie_ora or percorsi(v, versione) is not None else
                       _('Scrivili così: ') + ('10.0.0.0/255.0.0.0/192.168.1.1' if versione == 4 else 'fd00::/64/fe80::1'))
    solo = comune.leva(_('Solo per le risorse della sua rete'), s.get_never_default(), _('Non usarla per andare su Internet'))
    presenti = [s.get_address(i) for i in range(s.get_num_addresses())]
    for n, a in enumerate(presenti or [None]):
        maschera = '' if not a else NM.utils_ip4_prefix_to_netmask_str(a.get_prefix()) if versione == 4 else str(a.get_prefix())
        indirizzo(a.get_address() if a else '', maschera, (s.get_gateway() or '') if n == 0 else None)
    sopra.tondi(METODI[versione], metodo[0], mostra)

    def salva():
        s.props.method = metodo[0]
        s.clear_addresses()
        s.props.gateway = None
        if metodo[0] == 'manual':
            for r in righe:
                ip = r['indirizzo'].get_text().strip()
                if ip:
                    prefisso, _ = controlla_indirizzo(ip, r['maschera'].get_text(), '', versione)
                    s.add_address(NM.IPAddress.new(famiglia, ip, prefisso))
            s.props.gateway = righe[0]['gateway'].get_text().strip() or None
        con_dns = comune.get_visible() and dns_mano.get_visible()
        s.clear_dns()
        for ip in elenco_ip(dns.get_text(), versione) or [] if con_dns else []:
            s.add_dns(ip)
        s.props.ignore_auto_dns = metodo[0] in ('auto', 'dhcp') and not dns_auto.accesa
        s.props.ignore_auto_routes = metodo[0] in ('auto', 'dhcp') and not vie_auto.accesa
        s.props.never_default = comune.get_visible() and solo.accesa
        if not comune.get_visible():
            s.clear_routes()
        elif vie.get_text().strip() != vie_ora:
            s.clear_routes()
            for rete, prefisso, verso in percorsi(vie.get_text(), versione):
                s.add_route(NM.IPRoute.new(famiglia, rete, prefisso, verso, -1))
    return salva


def _file_di(byte):
    """'file:///via\\0' → '/via'."""
    v = byte.get_data().rstrip(b'\0').decode(errors='replace') if byte else ''
    return v.removeprefix('file://')


def scheda_8021x(m, con, sempre=False):
    s = con.get_setting_802_1x()
    acceso = m.leva(_('Autenticazione 802.1x'), bool(s), cambia=lambda v: dentro.set_visible(v)) if not sempre else None
    dentro = m.sezione()
    dentro.set_visible(sempre or bool(s))
    s = s or NM.Setting8021x()
    eap = s.get_eap_method(0) if s.get_num_eap_methods() else 'peap'

    def cambia(v):
        interna.set_visible(v in ('peap', 'ttls'))
        ca_.set_visible(v != 'pwd')
        chiavi_.set_visible(v == 'tls')
        parola_.set_visible(v != 'tls')
    tipo = dentro.scelta(_('Autenticazione'), [(_('TLS protetto (PEAP)'), 'peap'), (_('TLS con tunnel (TTLS)'), 'ttls'), ('TLS', 'tls'),
                                            (_('Password (PWD)'), 'pwd')], eap, lambda v: cambia(v))
    interna, ca_ = dentro.sezione(), dentro.sezione()
    anonima = interna.campo(_('Identità anonima'), s.get_anonymous_identity() or '', 'facoltativa')
    seconda = interna.scelta(_('Autenticazione interna'), [(_('MSCHAPv2'), 'mschapv2'), ('MD5', 'md5'), ('GTC', 'gtc'), ('PAP', 'pap')],
                             s.get_phase2_auth() or 'mschapv2')
    ca = ca_.file(_('Certificato CA'), _file_di(s.props.ca_cert))
    utente = dentro.campo(_('Nome utente'), s.get_identity() or '', controlla=lambda v: None if v else _('Scrivi il nome utente.'))
    chiavi_, parola_ = dentro.sezione(), dentro.sezione()
    cert = chiavi_.file(_('Certificato utente'), _file_di(s.props.client_cert), True)
    chiave = chiavi_.file(_('Chiave privata'), _file_di(s.props.private_key), True)
    parola_chiave = chiavi_.campo(_('Password della chiave'), s.get_private_key_password() or '', password=True)
    parola = parola_.campo(_('Password'), s.get_password() or '', password=True)
    cambia(eap)

    def salva():
        con.remove_setting(NM.Setting8021x)
        if acceso and not acceso.accesa:
            return
        n = NM.Setting8021x(identity=utente.get_text().strip())
        n.add_eap_method(tipo.valore)
        via, formato = NM.Setting8021xCKScheme.PATH, NM.Setting8021xCKFormat.UNKNOWN
        try:
            if tipo.valore != 'pwd' and ca.valore:
                n.set_ca_cert(ca.valore, via, formato)
            if tipo.valore == 'tls':
                n.set_client_cert(cert.valore, via, formato)
                n.set_private_key(chiave.valore, parola_chiave.get_text(), via, formato)
            else:
                n.props.password = parola.get_text() or None
                n.props.password_flags = NM.SettingSecretFlags.NONE if parola.get_text() else NM.SettingSecretFlags.NOT_SAVED
        except GLib.Error as e:
            raise ValueError(_('Il certificato o la chiave non si leggono: ') + e.message) from e
        if tipo.valore in ('peap', 'ttls'):
            n.props.anonymous_identity = anonima.get_text().strip() or None
            n.props.phase2_auth = seconda.valore
        con.add_setting(n)
    return salva


def scheda_sicurezza_wifi(m, con):
    s = con.get_setting_wireless_security()
    ora = s.get_key_mgmt() if s else ''
    if ora in ('none', 'ieee8021x'):
        m.dato(_('Sicurezza'), _('WEP: vecchia e poco sicura'))
        return lambda: None

    def cambia(v):
        personale.set_visible(v in ('wpa-psk', 'sae'))
        impresa.set_visible(v == 'wpa-eap')
    tipo = m.scelta(_('Sicurezza'), [(_('WPA2/WPA3 Personal'), 'wpa-psk'), (_('WPA3 Personal'), 'sae'), (_('WPA Enterprise'), 'wpa-eap'),
                                  (_('Nessuna'), '')], ora, lambda v: cambia(v))
    personale, impresa = m.sezione(), m.sezione()
    parola = personale.campo(_('Password'), (s.get_psk() if s else '') or '', password=True, controlla=lambda v: None if
                             NM.utils_wpa_psk_valid(v) else _('Servono da 8 a 63 caratteri.'))
    salva_impresa = scheda_8021x(impresa, con, sempre=True)
    cambia(ora)

    def salva():
        con.remove_setting(NM.SettingWirelessSecurity)
        if tipo.valore:
            n = NM.SettingWirelessSecurity(key_mgmt=tipo.valore)
            if tipo.valore != 'wpa-eap':
                n.props.psk = parola.get_text()
            con.add_setting(n)
        if tipo.valore == 'wpa-eap':
            salva_impresa()
        else:
            con.remove_setting(NM.Setting8021x)
    return salva


def a_schede(p, titolo, con, voci, usa, pulsanti=(), azione=_('Applica')):
    """voci = [(nome, fai(modulo) → salva)]. usa(con) quando tutto è giusto."""
    pila = Gtk.Stack(hhomogeneous=True, vhomogeneous=False, interpolate_size=False)
    schede = []
    for nome, fai in voci:
        m = Modulo(lambda: applica_.set_sensitive(True) if all(not s.provato or s.vale() for __, s, __ in schede)
                   else applica_.set_sensitive(False))
        schede.append([nome, m, None])
        pila.add_named(m, nome)

    def applica():
        for nome, m, __ in schede:
            if not m.vale():
                linguette.scegli(nome)
                applica_.set_sensitive(False)
                return True
        try:
            for *__, salva in schede:
                salva()
            con.normalize(None)
            con.verify()
        except ValueError as e:
            return d.errore(str(e))
        except GLib.Error as e:
            return d.errore(_('NetworkManager non accetta questi dati: ') + messaggio(e))
        usa(con)

    def scegli(nome):
        pila.set_visible_child_name(nome)
    linguette = segmenti([(n, n) for n, __ in voci], voci[0][0], lambda n: pila.get_visible_child() and scegli(n))
    linguette.set_visible(len(voci) > 1)
    d = p.dialogo(titolo, '', [linguette, pila], [*pulsanti, (_('Annulla'), None, ''), (azione, applica, 'primario')], 640)
    applica_ = d.get_default_widget()
    for s, (__, fai) in zip(schede, voci):
        s[2] = fai(s[1])
    d.moduli = {n: m for n, m, __ in schede}
    return d


def salva_remota(p, c, remota, con, d=None):
    """Salva e, se la connessione è in uso e cambia davvero, la riapre."""
    uguale = NM.SettingCompareFlags.EXACT
    cambiata = any(not s.compare(remota.get_setting_by_name(s.get_name()), uguale) if remota.get_setting_by_name(s.get_name()) else True
                   for s in con.get_settings() if s.get_name() not in ('connection', 'proxy')) or \
        any(not con.get_setting_by_name(s.get_name()) for s in remota.get_settings())

    def poi(_):
        attiva = next((a for a in c.get_active_connections() if a.get_connection() is remota), None)
        if cambiata and attiva:
            c.activate_connection_async(remota, d, None, None, fatto(p, 'activate_connection_finish'))
    remota.update2(con.to_dbus(NM.ConnectionSerializationFlags.ALL), NM.SettingsUpdate2Flags.TO_DISK, None, None,
                   fatto(p, 'update2_finish', poi))


def dettagli(p, c, d, remota, ap=None):
    """Dettagli, Identità, IPv4, IPv6, Sicurezza (53:53439)."""
    if not remota:
        return
    senza_filo = remota.get_setting_wireless()

    def apri(con):
        voci = [(_('Dettagli'), lambda m: scheda_dettagli(m, con, d, ap, (lambda: codice_qr(p, remota)) if senza_filo and
                                                       con.get_setting_802_1x() is None else None)),
                (_('Identità'), lambda m: scheda_identita(m, con, d)), (_('IPv4'), lambda m: scheda_ip(m, con, 4)),
                (_('IPv6'), lambda m: scheda_ip(m, con, 6)),
                (_('Sicurezza'), lambda m: scheda_sicurezza_wifi(m, con) if senza_filo else scheda_8021x(m, con))]
        via = (_('Dimentica rete'), lambda: dimentica(p, remota), 'distruttivo') if senza_filo else (_('Elimina profilo'), lambda: elimina(p, remota), 'distruttivo')
        a_schede(p, ssid(senza_filo) if senza_filo else _('Ethernet'), con, voci, lambda x: salva_remota(p, c, remota, x, d), [via])
    con_segreti(p, remota, apri)


def elimina(p, remota):
    p.conferma(_('Eliminare il profilo?'), _('«{}» e le sue impostazioni verranno rimosse.').format(remota.get_id()), _('Elimina'),
               lambda: remota.delete_async(None, fatto(p, 'delete_finish')))


# Rete ------------------------------------------------------------------------------------

@pagina('network', _('Rete'), cerca=_('Ethernet|Dettagli e indirizzo IP|Aggiungi VPN…|Proxy di rete##cablata dns ip vpn wireguard openvpn'))
def rete(p):
    c = pronta(p)
    if not c:
        return
    for segnale_ in ('notify::active-connections', 'connection-added', 'connection-removed', 'device-added', 'device-removed'):
        p.lega(c, segnale_, lambda *_: p.aggiorna())
    cablate = [d for d in c.get_devices() if d.get_device_type() == TIPO.ETHERNET]
    if cablate:
        p.gruppo(_('Cablata'))
    for d in cablate:
        p.lega(d, 'state-changed', lambda *_: p.aggiorna())
        p.lega(d, 'notify::carrier', lambda *_: p.aggiorna())
        attiva, profili = d.get_active_connection(), d.get_available_connections()
        stato = _('Cavo non collegato') if not d.get_carrier() else _('{} Mb/s').format(d.get_speed()) if attiva and d.get_speed() else \
            _('Collegamento…') if attiva else _('Disattivata')
        p.levetta(_('Ethernet') if len(cablate) == 1 else d.get_product() or d.get_iface(), accesa=bool(attiva), sotto=stato,
                  attiva=d.get_carrier() and d.get_managed(), cambia=lambda v, d=d: c.activate_connection_async(
                      None, d, None, None, fatto(p, 'activate_connection_finish')) if v else d.disconnect_async(
                          None, fatto(p, 'disconnect_finish')))
        ora = attiva.get_connection() if attiva else profili[0] if profili else None
        if len(profili) > 1:
            p.scelta(_('Profilo'), [(x.get_id(), x.get_uuid()) for x in profili], attuale=ora.get_uuid(), cambia=lambda u, d=d: (
                c.activate_connection_async(c.get_connection_by_uuid(u), d, None, None, fatto(p, 'activate_connection_finish'))))
        if ora:
            p.riga(_('Dettagli e indirizzo IP'), _('IPv4, IPv6, DNS e sicurezza'), va=lambda d=d, x=ora: dettagli(p, c, d, x))
        p.riga(_('Aggiungi un profilo…'), _('Per esempio uno per casa e uno per l’ufficio'), va=lambda d=d: nuovo_profilo(p, c, d))
    p.gruppo('VPN')
    for x in c.get_connections():
        if x.get_connection_type() in ('vpn', 'wireguard'):
            attiva = next((a for a in c.get_active_connections() if a.get_uuid() == x.get_uuid()), None)
            if attiva:
                p.lega(attiva, 'notify::state', lambda *_: p.aggiorna())

            def cambia(v, x=x, attiva=attiva):
                if v:
                    c.activate_connection_async(x, None, None, None, fatto(p, 'activate_connection_finish'))
                elif attiva:
                    c.deactivate_connection_async(attiva, None, fatto(p, 'deactivate_connection_finish'))
            p.riga(x.get_id(), _('Collegata') if attiva and attiva.get_state() == NM.ActiveConnectionState.ACTIVATED else
                   _('Collegamento…') if attiva else nome_vpn(x),
                   [tasto(_('Dettagli'), None, lambda x=x: modifica_vpn(p, c, x), 'tasto-frentani', valign=Gtk.Align.CENTER),
                    Levetta(bool(attiva), cambia, x.get_id())])
    p.riga(_('Aggiungi VPN…'), va=lambda: aggiungi_vpn(p, c))
    p.gruppo(_('Proxy'))
    modo = Chiave(PROXY, 'mode')
    r = p.riga(_('Proxy di rete'), _('Automatico, manuale o disattivato'), valore=' ', va=lambda: proxy(p))
    p.segui(modo, lambda: r.dentro.valore.set_text({'none': _('Disattivato'), 'auto': _('Automatico'), 'manual': _('Manuale')}[modo.valore]))


def nuovo_profilo(p, c, d):
    con = nuova('802-3-ethernet', _('Connessione cablata {}').format(sum(x.get_connection_type() == '802-3-ethernet' for x in c.get_connections()) + 1),
                NM.SettingWired())
    a_schede(p, _('Nuovo profilo'), con, [(_('Identità'), lambda m: scheda_identita(m, con, d)), (_('IPv4'), lambda m: scheda_ip(m, con, 4)),
                                       (_('IPv6'), lambda m: scheda_ip(m, con, 6)), (_('Sicurezza'), lambda m: scheda_8021x(m, con))],
             lambda x: aggiungi(p, c, x), azione=_('Aggiungi'))


def aggiungi(p, c, con):
    c.add_connection_async(con, True, None, fatto(p, 'add_connection_finish'))


# VPN -------------------------------------------------------------------------------------

OPENVPN, PPTP = 'org.freedesktop.NetworkManager.openvpn', 'org.freedesktop.NetworkManager.pptp'


def moduli_vpn():
    return {i.get_service(): i for i in NM.VpnPluginInfo.list_load()}


def nome_vpn(x):
    if x.get_connection_type() == 'wireguard':
        return _('WireGuard')
    servizio = x.get_setting_vpn().get_service_type().rsplit('.', 1)[-1]
    return {'openvpn': _('OpenVPN'), 'pptp': 'PPTP'}.get(servizio, servizio)


def aggiungi_vpn(p, c):
    ci_sono = moduli_vpn()
    voci = []
    if OPENVPN in ci_sono:
        voci.append((_('OpenVPN'), _('Compatibile con server OpenVPN'), lambda: vpn(p, _('Aggiungi OpenVPN'), nuova(
            'vpn', 'VPN', NM.SettingVpn(service_type=OPENVPN), automatica=False), scheda_openvpn, lambda x: aggiungi(p, c, x))))
    voci.append((_('WireGuard'), _('Tunnel moderno con coppia di chiavi'), lambda: vpn(p, _('Aggiungi WireGuard'), nuova(
        'wireguard', _('WireGuard'), NM.SettingWireGuard(), NM.SettingIP4Config(method='disabled'), NM.SettingIP6Config(method='disabled'),
        automatica=False), scheda_wireguard, lambda x: aggiungi(p, c, x))))
    if PPTP in ci_sono:
        voci.append(('PPTP', _('Protocollo datato, poco sicuro'), lambda: vpn(p, _('Aggiungi PPTP'), nuova(
            'vpn', 'VPN PPTP', NM.SettingVpn(service_type=PPTP), automatica=False), scheda_pptp, lambda x: aggiungi(p, c, x))))
    voci.append((_('Importa da file…'), '.ovpn, .conf', lambda: importa(p, c)))
    corpo = []
    for nome, sotto, fai in voci:
        b = tasto(None, None, lambda fai=fai: (d.close(), fai()), 'riga-scelta', _('alta'))
        b.set_child(scatola(False, 8, scatola(True, 0, testo(nome, 'nome-riga'), testo(sotto, 'sotto-riga'), hexpand=True),
                            testo('›', 'valore-riga')))
        corpo.append(b)
    d = p.dialogo(_('Aggiungi VPN'), '', corpo, [(_('Annulla'), None, '')], 480)


def vpn(p, titolo, con, scheda, usa, pulsanti=(), azione=_('Aggiungi')):
    voci = [(_('Identità'), lambda m: scheda(m, con))]
    if con.get_connection_type() != 'wireguard':  # WireGuard prende gli indirizzi dal suo modulo
        voci += [(_('IPv4'), lambda m: scheda_ip(m, con, 4)), (_('IPv6'), lambda m: scheda_ip(m, con, 6))]
    return a_schede(p, titolo, con, voci, usa, pulsanti, azione)


def modifica_vpn(p, c, remota):
    tipo = 'wireguard' if remota.get_connection_type() == 'wireguard' else remota.get_setting_vpn().get_service_type()
    scheda = {'wireguard': scheda_wireguard, OPENVPN: scheda_openvpn, PPTP: scheda_pptp}.get(tipo, lambda m, con: scheda_identita(m, con, None))
    con_segreti(p, remota, lambda con: vpn(p, remota.get_id(), con, scheda, lambda x: salva_remota(p, c, remota, x),
                                           [(_('Elimina'), lambda: elimina(p, remota), 'distruttivo')], _('Applica')))


def _nome_vpn(m, con):
    return m.campo(_('Nome'), con.get_id(), controlla=lambda v: None if v else _('Scrivi un nome.'))


def _obbligo(perche):
    return lambda v: None if v else perche


def _parola_vpn(m, s):
    """Vuota = la si chiede a ogni connessione."""
    c = m.campo(_('Password'), s.get_secret('password') or '', password=True)
    m.nota(_('Se la lasci vuota viene chiesta a ogni connessione.'))

    def salva():
        s.remove_secret('password')
        if c.get_text():
            s.add_secret('password', c.get_text())
        s.add_data_item('password-flags', '0' if c.get_text() else '2')
    return salva


def scheda_openvpn(m, con):
    s = con.get_setting_vpn()
    nome = _nome_vpn(m, con)
    gateway = m.campo(_('Gateway'), s.get_data_item('remote') or '', 'vpn.esempio.it', controlla=_obbligo(_('Scrivi l’indirizzo del server.')))

    def cambia(v):
        certificati.set_visible(v != 'password')
        utente_.set_visible(v != 'tls')
    ora = s.get_data_item('connection-type') or 'password-tls'
    tipi = [(_('Password con certificati (TLS)'), 'password-tls'), (_('Certificati (TLS)'), 'tls'), (_('Password'), 'password')]
    if ora not in dict((v, n) for n, v in tipi):
        tipi.append((_('Chiave statica'), ora))
    tipo = m.scelta(_('Tipo di autenticazione'), tipi, ora, lambda v: cambia(v))
    ca = m.file(_('Certificato CA'), s.get_data_item('ca') or '', ora != 'static-key')
    certificati, utente_ = m.sezione(), m.sezione()
    cert = certificati.file(_('Certificato utente'), s.get_data_item('cert') or '', ora != 'static-key')
    chiave = certificati.file(_('Chiave privata'), s.get_data_item('key') or '', ora != 'static-key')
    utente = utente_.campo(_('Nome utente'), s.get_data_item('username') or '', controlla=_obbligo(_('Scrivi il nome utente.')))
    parola = _parola_vpn(utente_, s)
    cambia(ora)

    def salva():
        con.get_setting_connection().props.id = nome.get_text().strip()
        for k, v in (('remote', gateway.get_text().strip()), ('connection-type', tipo.valore), ('ca', ca.valore),
                     ('cert', cert.valore if tipo.valore != 'password' else ''), ('key', chiave.valore if tipo.valore != 'password' else ''),
                     ('username', utente.get_text().strip() if tipo.valore != 'tls' else '')):
            s.remove_data_item(k)
            if v:
                s.add_data_item(k, v)
        if tipo.valore in ('password', 'password-tls'):
            parola()
    return salva


def scheda_pptp(m, con):
    s = con.get_setting_vpn()
    m.nota(_('PPTP è un protocollo datato: chi intercetta il traffico può decifrarlo. Usalo solo se non c’è altro.'))
    nome = _nome_vpn(m, con)
    gateway = m.campo(_('Gateway'), s.get_data_item('gateway') or '', 'vpn.esempio.it', controlla=_obbligo(_('Scrivi l’indirizzo del server.')))
    utente = m.campo(_('Nome utente'), s.get_data_item('user') or '')
    parola = _parola_vpn(m, s)
    dominio = m.campo(_('Dominio NT'), s.get_data_item('domain') or '', 'facoltativo')
    nuovo = not s.get_data_item('gateway')

    def salva():
        con.get_setting_connection().props.id = nome.get_text().strip()
        for k, v in (('gateway', gateway.get_text().strip()), ('user', utente.get_text().strip()), ('domain', dominio.get_text().strip())):
            s.remove_data_item(k)
            if v:
                s.add_data_item(k, v)
        if nuovo:  # almeno la cifratura che PPTP ha
            for k in ('require-mppe', 'refuse-pap', 'refuse-chap', 'refuse-eap'):
                s.add_data_item(k, 'yes')
        parola()
    return salva


def scheda_wireguard(m, con):
    s = con.get_setting_by_name('wireguard')
    ip = {socket.AF_INET: con.get_setting_ip4_config(), socket.AF_INET6: con.get_setting_ip6_config()}
    chiave_giusta = lambda v: None if chiave_wireguard(v) else _('Serve una chiave WireGuard: 44 caratteri che finiscono con =.')
    nome = _nome_vpn(m, con)
    privata = m.campo(_('Chiave privata'), s.get_private_key() or '', password=True, controlla=chiave_giusta)
    ora = [f'{a.get_address()}/{a.get_prefix()}' for i in ip.values() if i for a in (i.get_address(n) for n in range(i.get_num_addresses()))]
    indirizzi = m.campo(_('Indirizzi'), ', '.join(ora), '10.8.0.2/32', controlla=lambda v: None if reti_ip(v) else
                        _('Serve almeno un indirizzo, per esempio 10.8.0.2/32.'))
    dns = m.campo('DNS', ', '.join(i.get_dns(n) for i in ip.values() if i for n in range(i.get_num_dns())), 'facoltativo',
                  controlla=lambda v: None if all(elenco_ip(x, 4) or elenco_ip(x, 6) for x in v.replace(',', ' ').split()) else
                  _('Uno degli indirizzi non è giusto.'))
    porta = m.campo(_('Porta di ascolto'), str(s.get_listen_port() or ''), 'automatica', controlla=lambda v: None if not v or v.isdigit()
                    and 0 < int(v) < 65536 else _('Un numero da 1 a 65535, o vuoto.'))
    pari = []
    sezione = m.sezione()

    def peer(x=None):
        riga = sezione.sezione()
        vuota = len(pari) > 0 and x is None
        pari.append(riga)
        riga.vecchio = x
        riga.nota(_('Peer {}').format(len(pari)), 'nome-campo')

        def se(f):
            return lambda v: None if vuota and not riga.pubblica.get_text().strip() else f(v)
        riga.pubblica = riga.campo(_('Chiave pubblica'), x.get_public_key() if x else '', controlla=se(chiave_giusta))
        riga.dove = riga.campo(_('Endpoint'), (x.get_endpoint() or '') if x else '', 'casa.esempio.it:51820', controlla=se(
            lambda v: None if not v or NM.WireGuardPeer.new().set_endpoint(v, False) else _('Scrivilo come nome:porta.')))
        riga.ammessi = riga.campo('IP consentiti', ', '.join(x.get_allowed_ip(n) for n in range(x.get_allowed_ips_len())) if x else
                                  '0.0.0.0/0, ::/0', controlla=se(lambda v: None if reti_ip(v) else _('Per esempio 0.0.0.0/0, ::/0')))
        riga.condivisa = riga.campo(_('Chiave condivisa'), (x.get_preshared_key() or '') if x else '', 'facoltativa', password=True,
                                    controlla=lambda v: None if not v else chiave_giusta(v))
    for n in range(s.get_peers_len()):
        peer(s.get_peer(n))
    if not pari:
        peer()
    m.append(tasto(_('Aggiungi peer'), None, lambda: peer(), 'tasto-frentani', halign=Gtk.Align.START))

    def salva():
        k = con.get_setting_connection()
        k.props.id = nome.get_text().strip()
        if not k.get_interface_name():
            k.props.interface_name = 'wg-' + k.get_uuid()[:8]
        s.props.private_key = privata.get_text().strip()
        s.props.listen_port = int(porta.get_text().strip() or 0)
        s.clear_peers()
        for r in pari:
            if not r.pubblica.get_text().strip():
                continue
            x = r.vecchio.new_clone(True) if r.vecchio else NM.WireGuardPeer.new()
            x.set_public_key(r.pubblica.get_text().strip(), False)
            x.set_endpoint(r.dove.get_text().strip() or None, False)
            x.clear_allowed_ips()
            for _, i, prefisso in reti_ip(r.ammessi.get_text()):
                x.append_allowed_ip(f'{i}/{prefisso}', False)
            x.set_preshared_key(r.condivisa.get_text().strip() or None, False)
            x.set_preshared_key_flags(NM.SettingSecretFlags.NONE)
            s.append_peer(x)
        voluti, server = reti_ip(indirizzi.get_text()), dns.get_text().replace(',', ' ').split()
        for famiglia, tipo, versione in ((socket.AF_INET, NM.SettingIP4Config, 4), (socket.AF_INET6, NM.SettingIP6Config, 6)):
            i = ip[famiglia]
            if not i:
                i = ip[famiglia] = tipo()
                con.add_setting(i)
            i.clear_addresses()
            i.clear_dns()
            miei = [v for v in voluti if v[0] == versione]
            i.props.method = 'manual' if miei else 'disabled'
            for _, indirizzo, prefisso in miei:
                i.add_address(NM.IPAddress.new(famiglia, indirizzo, prefisso))
            for d in server if miei else []:
                if elenco_ip(d, versione):
                    i.add_dns(d)
            if miei and i.get_num_dns():
                i.props.dns_priority = i.props.dns_priority or -50  # le ricerche passano dal tunnel
    return salva


def leggi_vpn(file):
    """Connessione da un .ovpn o .conf; GLib.Error con il motivo del modulo."""
    if Path(file).suffix == '.conf' and '[Interface]' in Path(file).read_text(errors='replace'):
        return NM.conn_wireguard_import(str(file))
    ultimo = None
    for info in moduli_vpn().values():
        try:
            return info.load_editor_plugin().import_(str(file))
        except GLib.Error as e:
            if ultimo is None or info.get_service() == OPENVPN:
                ultimo = e
    raise ultimo or GLib.Error(_('nessun modulo VPN installato'))


def importa(p, c):
    def scelto(f, esito):
        try:
            file = Path(f.open_finish(esito).get_path())
        except (GLib.Error, TypeError):
            return
        try:
            con = leggi_vpn(file)
            if not con.get_id():
                con.get_setting_connection().props.id = file.stem
            con.normalize(None)
        except (GLib.Error, OSError) as e:
            p.dialogo(_('Impossibile importare'), _('Il file «{}» non contiene una configurazione VPN valida.').format(file.name),
                      [testo(_('Errore: {}').format(e.message if isinstance(e, GLib.Error) else e), 'errore', wrap=True)],
                      [(_('Chiudi'), None, ''), (_('Scegli un altro file'), lambda: importa(p, c), 'primario')], 480)
            return
        aggiungi(p, c, con)
        p.finestra.avvisa(_('«{}» importata').format(con.get_id()))
    Gtk.FileDialog(title=_('Importa da file')).open(p.finestra, None, scelto)


# Proxy ------------------------------------------------------------------------------------

PROXY = 'org.gnome.system.proxy'


def proxy(p):
    casa = chiavi(PROXY)
    m, modo, tipi = Modulo(), [casa.get_string('mode')], {}
    pagine = {'none': Modulo(), 'auto': Modulo(), 'manual': Modulo()}
    pagine['none'].nota(_('Le applicazioni si collegano direttamente a Internet.'))
    url = pagine['auto'].campo(_('URL di configurazione'), casa.get_string('autoconfig-url'), 'http://proxy.esempio.it/wpad.dat')
    pagine['auto'].nota(_('Se vuoto si usa la scoperta automatica (WPAD). Sconsigliata su reti pubbliche.'))
    for nome, tipo in ((_('Proxy HTTP'), 'http'), (_('Proxy HTTPS'), 'https'), (_('Proxy FTP'), 'ftp'), (_('Host SOCKS'), 'socks')):
        k = chiavi(f'{PROXY}.{tipo}')
        host, porta = campo(k.get_string('host'), 'nessuno'), campo(str(k.get_int('port') or ''), 'porta')
        porta.set_width_chars(6)
        porta.set_hexpand(False)
        porta.update_property([Gtk.AccessibleProperty.LABEL], [f'{nome}, porta'])
        host.update_property([Gtk.AccessibleProperty.LABEL], [f'{nome}, indirizzo'])
        riga = scatola(False, 8, host, testo(':'), porta)
        riga.add_css_class('riga-dialogo')
        pagine['manual'].append(testo(_('{} · porta').format(nome), 'nome-campo'))
        pagine['manual'].append(riga)
        tipi[nome] = (k, host, porta)
    ignora = pagine['manual'].campo(_('Ignora questi host'), ', '.join(casa.get_strv('ignore-hosts')))

    def cambia(v):
        modo[0] = v
        for n, x in pagine.items():
            x.set_visible(n == v)
    m.append(segmenti([(_('Disattivato'), 'none'), (_('Automatico'), 'auto'), (_('Manuale'), 'manual')], modo[0], cambia))
    for x in pagine.values():
        m.append(x)

    def applica():
        if modo[0] == 'manual':
            for nome, (__, host, porta) in tipi.items():
                n = porta.get_text().strip()
                if host.get_text().strip() and not (n.isdigit() and 0 < int(n) < 65536):
                    return d.errore(_('{}: serve una porta da 1 a 65535.').format(nome))
            if not any(h.get_text().strip() for __, h, __ in tipi.values()):
                return d.errore(_('Scrivi almeno un proxy.'))
            for k, host, porta in tipi.values():
                k.set_string('host', host.get_text().strip())
                k.set_int('port', int(porta.get_text().strip() or 0) if host.get_text().strip() else 0)
            casa.set_strv('ignore-hosts', [h for h in ignora.get_text().replace(',', ' ').split()])
        elif modo[0] == 'auto':
            casa.set_string('autoconfig-url', url.get_text().strip())
        casa.set_string('mode', modo[0])
    d = p.dialogo(_('Proxy di rete'), '', [m], [(_('Annulla'), None, ''), (_('Applica'), applica, 'primario')], 640)
