"""La parte di Impostazioni che non disegna: conti, controlli e formati."""
import datetime
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from impostazioni import logica as l, qr  # noqa: E402


def test_tempo_davanti_allo_schermo(tmp_path):
    giorno = datetime.datetime(2026, 12, 21, 23, 30)
    t = int(giorno.timestamp())
    file = tmp_path / 'storia.json'
    file.write_text(json.dumps([
        {'oldState': 0, 'newState': 1, 'wallTimeSecs': t},             # acceso fino all'1: a cavallo di due giorni
        {'oldState': 1, 'newState': 0, 'wallTimeSecs': t + 5400},
        {'oldState': 0, 'newState': 1, 'wallTimeSecs': t + 9000}]))    # ancora in corso
    tempi = l.tempi_schermo(file, ora=t + 9600)
    assert tempi == {datetime.date(2026, 12, 21): 1800, datetime.date(2026, 12, 22): 4200}
    assert l.tempi_schermo(tmp_path / 'manca.json') == {}
    file.write_text('{rotto')
    assert l.tempi_schermo(file) == {}


@pytest.mark.parametrize('secondi, scritta', [
    (0, 'Mai'), (60, '1 minuto'), (300, '5 minuti'), (90, '1 min 30 s'), (30, '30 secondi'),
    (3600, '1 ora'), (5400, '1 h 30 min'), (7200, '2 ore')])
def test_durata(secondi, scritta):
    assert l.durata(secondi) == scritta


def test_ore_della_luce_notturna():
    assert l.ora_testo(21.5) == '21:30' and l.ora_testo(6.0) == '06:00'
    assert l.ora_numero('21:30') == 21.5
    assert l.ora_numero('25:00') is None and l.ora_numero('ciao') is None and l.ora_numero('7') == 7.0


@pytest.mark.parametrize('ip, maschera, gateway, errore', [
    ('192.168.1.50', '255.255.255.0', '192.168.1.1', None),
    ('192.168.1.50', '24', '', None),
    ('192.168.1.300', '24', '', 'indirizzo'),
    ('192.168.1.50', '255.0.255.0', '', 'maschera'),
    ('192.168.1.50', '24', '10.0.0.1', 'gateway'),
    ('', '24', '', 'indirizzo')])
def test_indirizzo(ip, maschera, gateway, errore):
    prefisso, sbagli = l.controlla_indirizzo(ip, maschera, gateway)
    assert (next(iter(sbagli), None)) == errore
    if not errore:
        assert prefisso == 24


def test_dns_e_percorsi():
    assert l.elenco_ip('9.9.9.9, 1.1.1.1') == ['9.9.9.9', '1.1.1.1']
    assert l.elenco_ip('9.9.9.9 boh') is None
    assert l.elenco_ip('') == []
    assert l.elenco_ip('fe80::1', 6) == ['fe80::1'] and l.elenco_ip('1.1.1.1', 6) is None
    assert l.percorsi('10.0.0.0/24/192.168.1.1; 172.16.0.0/255.255.0.0/192.168.1.2') == [
        ('10.0.0.0', 24, '192.168.1.1'), ('172.16.0.0', 16, '192.168.1.2')]
    assert l.percorsi('storto') is None


def test_scorciatoie():
    assert l.tasti('<Super>l') == 'Super+L'
    assert l.tasti('<Control><Alt>t') == 'Ctrl+Alt+T'
    assert l.tasti('<Super>Page_Down') == 'Super+PagGiù'
    assert l.tasti('') == 'Disattivata'
    assert l.scorciatoia_ammessa('<Super>l') and l.scorciatoia_ammessa('F5') and l.scorciatoia_ammessa('XF86Launch1')
    assert not l.scorciatoia_ammessa('a') and not l.scorciatoia_ammessa('<Shift>a')
    assert l.stessa('<Super>L', '<Super>l') and l.stessa('<Primary><Alt>t', '<Alt><Control>t')
    assert not l.stessa('<Super>l', '<Super>m')


def test_opzioni_della_tastiera():
    opzioni = ['lv3:ralt_switch', 'compose:rctrl', 'ctrl:nocaps']
    assert l.opzione(opzioni, 'compose:') == 'compose:rctrl'
    assert l.metti_opzione(opzioni, 'compose:', '') == ['lv3:ralt_switch', 'ctrl:nocaps']
    assert l.metti_opzione(opzioni, 'compose:', 'compose:menu') == ['lv3:ralt_switch', 'ctrl:nocaps', 'compose:menu']


def test_ordina_e_sposta():
    assert l.sposta(['a', 'b', 'c'], 'c', -1) == ['a', 'c', 'b']
    assert l.sposta(['a', 'b', 'c'], 'a', -1) == ['a', 'b', 'c']


MODO = ('1920x1080@60', 1920, 1080, 60.0, 1.0, [1.0, 1.25, 2.0], {'is-current': True, 'is-preferred': True})
LENTO = ('1280x720@60', 1280, 720, 60.0, 1.0, [1.0], {})
STATO = (7, [(('HDMI-1', 'SAM', 'A', '1'), [MODO, LENTO], {'display-name': 'Samsung 27″'}),
             (('DP-1', 'DEL', 'B', '2'), [MODO, LENTO], {'display-name': 'Dell 27″'})],
         [(0, 0, 1.0, 0, True, [('HDMI-1', 'SAM', 'A', '1')], {}), (1920, 0, 1.0, 0, False, [('DP-1', 'DEL', 'B', '2')], {})],
         {'layout-mode': 1})


def test_schermi_letti_e_rimandati():
    s = l.Schermi(STATO)
    assert [m.nome for m in s.monitor] == ['Samsung 27″', 'Dell 27″'] and s.disposizione == 'estendi'
    assert s.risoluzioni(s.monitor[0]) == [(1920, 1080), (1280, 720)]
    assert s.manda() == [(0, 0, 1.0, 0, True, [('HDMI-1', '1920x1080@60', {})]),
                         (1920, 0, 1.0, 0, False, [('DP-1', '1920x1080@60', {})])]
    assert not s.cambiato


def test_schermi_duplica_solo_e_principale():
    s = l.Schermi(STATO)
    s.disponi('duplica')
    assert s.manda() == [(0, 0, 1.0, 0, True, [('HDMI-1', '1920x1080@60', {}), ('DP-1', '1920x1080@60', {})])]
    s.disponi('solo', s.monitor[1])
    assert s.manda() == [(0, 0, 1.0, 0, True, [('DP-1', '1920x1080@60', {})])]
    s.disponi('estendi')
    s.principale(s.monitor[1])
    assert [v[4] for v in s.manda()] == [False, True] and s.cambiato


def test_schermi_accostati_senza_buchi():
    """Mutter rifiuta schermi staccati, sovrapposti o che non partono da 0,0."""
    s = l.Schermi(STATO)
    s.sposta(s.monitor[1], -2500, 100)
    assert [(v[0], v[1]) for v in s.manda()] == [(1920, 0), (0, 100)]
    s.risolvi(s.monitor[1], (1280, 720))
    s.accosta()
    assert [(v[0], v[1]) for v in s.manda()] == [(1280, 0), (0, 100)]
    s.gira(s.monitor[1], 1)
    s.accosta()
    assert s.misura(s.monitor[1]) == (720, 1280) and s.manda()[0][0] == 720
    s.sposta(s.monitor[1], 800, 100)  # sopra l'altro schermo: torna accanto
    a, b = s.manda()
    assert a[0] + 1920 == b[0] or b[0] + 720 == a[0] or a[1] + 1080 == b[1] or b[1] + 1280 == a[1]


def test_audio():
    d = {'name': 'a', 'volume': {'front-left': {'value': 65536, 'value_percent': '100%'},
                                 'front-right': {'value': 32768, 'value_percent': '50%'}}}
    assert l.volume_audio(d) == (100, -0.5)
    assert l.volumi_canali(['front-left', 'front-right'], 100, -0.5) == ['100%', '50%']
    assert l.volumi_canali(['front-left', 'front-right'], 80, 1) == ['0%', '80%']
    assert l.volumi_canali(['mono'], 80, 0) == ['80%']


def test_nome_utente():
    assert l.nome_da_persona('Ada De Esempio') == 'ada'
    assert l.nome_da_persona('Élodie') == 'elodie'
    assert l.nome_utente_valido('ada') and not l.nome_utente_valido('Ada') and not l.nome_utente_valido('1ada')
    assert not l.nome_utente_valido('root')


def test_forza_password():
    assert l.forza('ciao')[0] < l.forza('ciaociao1')[0] < l.forza('Lampada-8-stelle!')[0]


def test_qr_come_lo_standard():
    """Le tre mire, la linea alternata, i byte di correzione del noto esempio 1-M e la rilettura."""
    m = qr.codice('WIFI:T:WPA;S:Casa;P:sole-ponte-42;;')
    lato = len(m)
    assert (lato - 17) % 4 == 0 and all(len(r) == lato for r in m)
    mira = ['1111111', '1000001', '1011101', '1011101', '1011101', '1000001', '1111111']
    for x, y in ((0, 0), (lato - 7, 0), (0, lato - 7)):
        assert [''.join('01'[v] for v in r[x:x + 7]) for r in m[y:y + 7]] == mira
    assert [m[6][i] for i in range(8, lato - 8)] == [i % 2 == 0 for i in range(8, lato - 8)]
    # Correzione: gli ultimi byte del blocco devono dare resto zero.
    assert qr.resto([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17], 10) == [
        196, 35, 39, 119, 235, 215, 231, 226, 93, 23]
    assert qr.decodifica(m) == 'WIFI:T:WPA;S:Casa;P:sole-ponte-42;;'
    assert qr.wifi('Ca;sa', 'a"b') == r'WIFI:T:WPA;S:Ca\;sa;P:a\"b;;'


@pytest.mark.parametrize('chiave, giusta', [
    ('xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8Dg=', True), ('', False), ('abc=', False),
    ('xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8D', False), ('xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8D!=', False)])
def test_chiave_wireguard(chiave, giusta):
    assert l.chiave_wireguard(chiave) is giusta


def test_reti_con_prefisso():
    assert l.reti_ip('10.8.0.2/24, fd00::2') == [(4, '10.8.0.2', 24), (6, 'fd00::2', 128)]
    assert l.reti_ip('10.8.0/24') is None and l.reti_ip('') == []


def test_stampanti_trovate():
    from impostazioni import stampante_nuova as s
    trovate = s.dispositivi({'device-uri:0': 'socket://10.0.0.9', 'device-info:0': 'Laser', 'device-class:0': 'network',
                             'device-uri:1': 'ipp', 'device-info:1': 'Protocollo', 'device-uri:2': 'usb://Marca/Getto', 'device-info:2': 'Getto',
                             'device-class:2': 'direct', 'device-uri:3': 'dnssd://Laser._ipp._tcp.local/', 'device-info:3': 'Laser',
                             'device-class:3': 'network'})
    assert [(d['nome'], d['diretta'], d['rete']) for d in trovate] == [('Laser', True, True), ('Getto', False, False)]
    assert s.da_indirizzo('192.168.1.60') == 'ipp://192.168.1.60/ipp/print'
    assert s.da_indirizzo('socket://10.0.0.9:9100') == 'socket://10.0.0.9:9100'
    assert s.da_indirizzo('laser ufficio') is None and s.da_indirizzo('laser') is None and s.da_indirizzo('file:///etc/passwd') is None
    assert s.nome_coda('Laser Ufficio à 2', ['Laser-Ufficio-a-2'.lower()]) == 'laser-ufficio-a-2-2'


def test_driver_della_stampante():
    from impostazioni import stampante_nuova as s
    ppd = {n: {'ppd-make-and-model': [m]} for n, m in (('a', 'HP LaserJet 40 x'), ('b', 'HP LaserJet 4 Foomatic/x'),
                                                       ('c', 'HP LaserJet 4 Foomatic/y (recommended)'))}
    assert s.scegli_driver(ppd, 'HP LaserJet 4') == 'c'
    assert s.scegli_driver(ppd, '', 'MFG:HP;MDL:LaserJet 40;') == 'a'
    assert s.scegli_driver(ppd, 'Unknown') is None and s.scegli_driver(ppd, '') is None


def test_posta_mai_senza_certificato_buono(tmp_path):
    """Un server con un certificato fatto in casa non riceve la password."""
    import socket
    import ssl
    import subprocess
    import threading
    from impostazioni import account
    chiave, cert = tmp_path / 'k', tmp_path / 'c'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=localhost', '-addext',
                    'subjectAltName=DNS:localhost', '-keyout', chiave, '-out', cert], check=True, capture_output=True)
    lato = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    lato.load_cert_chain(cert, chiave)
    presa, sentito = socket.create_server(('localhost', 0)), []

    def servi():
        while True:
            try:
                c = lato.wrap_socket(presa.accept()[0], server_side=True)
            except ssl.SSLError:
                continue
            except OSError:
                return
            c.sendall(b'* OK pronto\r\n')
            for riga in c.makefile('rb'):
                sentito.append(riga)
                n = riga.split()[0]
                c.sendall(b'* CAPABILITY IMAP4rev1\r\n' + n + b' OK fatto\r\n' if b'CAPABILITY' in riga else n + b' NO rifiutata\r\n')
    threading.Thread(target=servi, daemon=True).start()
    dove = f'localhost:{presa.getsockname()[1]}'

    def perche(**altro):
        try:
            account.prova_imap(dove, 'ada', 'finta', **altro)
        except ValueError as e:
            return str(e)
    assert 'certificato' in perche() and not sentito
    assert 'ha rifiutato' in perche(contesto=ssl.create_default_context(cafile=cert))
    assert any(b'LOGIN' in r for r in sentito)
    presa.close()


def test_calibrazione_della_tavoletta():
    """La penna letta 2% a destra e 1% stretta in alto: con i margini trovati ogni tocco torna sul bersaglio."""
    letti = lambda x, y: (.02 + x * .97, .01 + y * .98)  # noqa: E731
    sinistra, destra, sopra, sotto = l.area_calibrata([letti(x, y) for x, y in ((.125, .125), (.875, .125), (.125, .875), (.875, .875))])
    x, y = letti(.5, .3)
    assert abs((x - sinistra) / (1 - sinistra - destra) - .5) < 1e-9 and abs((y - sopra) / (1 - sopra - sotto) - .3) < 1e-9
