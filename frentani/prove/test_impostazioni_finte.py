"""Impostazioni con servizi di sistema finti: modem, Thunderbolt, impronte, accesso remoto. Niente di vero viene toccato."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import pytest
from servizi_finti import servizi

PARTI = {'mobile': 'tutto', 'sim_chiusa': 'sim chiusa', 'senza': 'niente', 'accessori': 'tutto', 'stampa': 'tutto', 'conti': 'niente',
         'tema': 'niente', 'aiuti': 'niente', 'disegno': 'niente'}


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    def gira(nome):
        base = tmp_path_factory.getbasetemp() / f'finte-{nome}'
        try:
            with servizi(base / 'bus', PARTI[nome]) as (env, _):
                return nome, banco.esegui('impostazioni', Path(__file__).with_name('passi_impostazioni_finte.py'), base, nome, env_piu=env)
        except AssertionError as sbaglio:
            return nome, {'sbaglio': str(sbaglio)}
    with ThreadPoolExecutor(2) as fila:
        return dict(fila.map(gira, PARTI))


@pytest.mark.parametrize('prova, nome, atteso', [
    ('mobile', 'in elenco', True), ('mobile', 'modi', [[8, 0]]), ('mobile', 'apn sbagliato', True), ('mobile', 'apn', 'nuovo.esempio'),
    ('mobile', 'roaming', True), ('mobile', 'pin corto', True), ('mobile', 'pin cambiato', ['1234', '9999']),
    ('mobile', 'chiede il pin', 'Blocco SIM con PIN'), ('mobile', 'levetta tornata', True),
    ('sim_chiusa', 'tentativi', ['Inserisci il PIN della SIM. Restano 3 tentativi.']),
    ('sim_chiusa', 'dopo 1', ['PIN errato. Restano 2 tentativi.']),
    ('sim_chiusa', 'dopo 2', ['PIN errato. Resta 1 tentativo: se sbagli servirà il PUK dell’operatore.']),
    ('sim_chiusa', 'puk', ['12345678', '4321']),
    ('accessori', 'autorizza da solo', None), ('accessori', 'autorizza', ['aa', 'auto', '']), ('accessori', 'accesso diretto', ['disabled']),
    ('accessori', 'impronta', [['Device.Claim', ''], ['Device.EnrollStart', 'right-index-finger'], ['Device.EnrollStop'], ['Device.Release']]),
    ('accessori', 'non chiede la password da solo', True), ('accessori', 'annullata', True), ('accessori', 'password generata', True), ('accessori', 'impronta di cifratura', True),
    ('accessori', 'accesso remoto', ['Server.SetCredentials', 'Server.ImportCertificate', 'Server.Enable']),
    ('stampa', 'senza scelta', False), ('stampa', 'driver mancante', True), ('stampa', 'a mano', 'socket://192.168.1.61'),
    ('stampa', 'con driver', ['getto-casa', 'usb://Esempio/Getto?serial=1',
                              'foomatic-db-compressed-ppds:0/ppd/foomatic-ppd/Generic-PCL_3_Printer-pcl3.ppd', 'Getto Casa', '']),
    ('conti', 'vuoto rifiutato', True), ('conti', 'proposti', ['ada@esempio.it', 'imap.esempio.it', 'smtp.esempio.it']),
    ('conti', 'gnome', [['online-accounts', 'add', 'google'], ['online-accounts', 'account_1']]), ('conti', 'rientrato', True),
    ('conti', 'imap', [['imap_smtp', 'ada@esempio.it', 'ada@esempio.it'], ['imap-password', 'smtp-password'], 'imap.esempio.it', 'true', 'true']),
    ('aiuti', 'mono', ['wpctl', 'settings', '--save', 'node.features.audio.mono', 'true']), ('aiuti', 'puntatore', 'DMZ-White'),
    ('aiuti', 'orca', ['Italian+female', 80, True]), ('aiuti', 'avvio', True), ('aiuti', 'avvio tolto', True), ('aiuti', 'dock', False), ('aiuti', 'riprova', 'riprova'),
    ('aiuti', 'globali', [['Premi per parlare', 'Ctrl+M']]),
    ('disegno', 'modo', ['relative', True, False]), ('disegno', 'penna', ['back', [75, 0, 100, 25]]), ('disegno', 'tasto 2', 'switch-monitor'),
    ('disegno', 'lontano', 0), ('disegno', 'area', [.02, -.02, 0, 0]), ('disegno', 'annullata', True),
    ('tema', 'accesa', True), ('tema', 'resta il mio', True), ('tema', 'riaccesa', True)])
def test_finte(esiti, prova, nome, atteso):
    assert 'sbaglio' not in esiti[prova], esiti[prova]['sbaglio'][-3000:]
    assert esiti[prova][nome] == atteso


def test_rete_mobile_mostra_i_dati(esiti):
    e = esiti['mobile']
    assert {'Operatore Esempio', 'Rete di casa · segnale buono · 4G', '4G (preferita), 3G, 2G', 'internet.esempio'} <= set(e['righe'])
    assert {'Automatica', 'Operatore Esempio', '4G · di casa', '3G · non consentita'} <= set(e['reti'])
    assert {'WWAN LTE', '21.3.8', '350000000000000'} <= set(e['dettagli'])


def test_senza_modem(esiti):
    assert 'Nessun modem' in esiti['senza']['modem']
