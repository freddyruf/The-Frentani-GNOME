"""Impostazioni, l'app vera, in un desktop senza schermo."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import pytest

DUE = '1920x1080 --virtual-monitor 1600x900'


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    def gira(nome):
        base = tmp_path_factory.getbasetemp() / f'imp-{nome}'
        try:
            esito = banco.esegui('impostazioni', Path(__file__).with_name('passi_impostazioni.py'), base, nome,
                                 monitor=DUE if nome == 'schermi' else '1920x1080')
        except AssertionError as sbaglio:  # le altre tre parti restano valide
            return nome, {}, f'Traceback {sbaglio}'
        return nome, esito, (base / 'registro.txt').read_text()
    # Due alla volta: di più caricherebbe troppo il computer.
    with ThreadPoolExecutor(2) as fila:
        return {n: (e, r) for n, e, r in fila.map(gira, ('pagine', 'comandi', 'audio', 'schermi'))}


@pytest.mark.parametrize('nome', ['pagine', 'comandi', 'audio', 'schermi'])
def test_nessun_errore_nel_registro(esiti, nome):
    assert 'Traceback' not in esiti[nome][1], esiti[nome][1][-3000:]


def test_ogni_pagina_si_apre(esiti):
    assert esiti['pagine'][0]['rotte'] == {}
    assert esiti['pagine'][0]['senza soggetto'] == 'applications'
    assert esiti['pagine'][0]['pannelli di GNOME senza pagina'] == []


@pytest.mark.parametrize('prova, nome, atteso', [
    ('comandi', 'levetta scrive', True), ('comandi', 'levetta segue', True), ('comandi', 'cerca', [['display', 'Risoluzione']]),
    ('comandi', 'cerca un nome vecchio', True), ('comandi', 'sale', 'keyboard'),
    ('comandi', 'proxy vuoto', True), ('comandi', 'proxy', ['manual', 'proxy.esempio.it', 8080]), ('comandi', 'proxy riga', 'Manuale'),
    ('comandi', 'chiave sbagliata', True), ('comandi', 'dialogo chiuso', True),
    ('comandi', 'wireguard', ['xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8Dg=', 'casa.esempio.it:51820', 2, 'manual',
                              '10.8.0.2', 24, '10.8.0.1', 'fd00::2']),
    ('comandi', 'password', ['', 'La password attuale non è giusta.', 'Password rifiutata: BAD PASSWORD: too short']),
    ('audio', 'senza servizio', True), ('audio', 'uscita', 'Casse'), ('audio', 'volume', True), ('audio', 'volume da fuori', 75),
    ('schermi', 'linguette', ['Estendi', 'Duplica', 'Uno solo', 'Schermo principale', 'Identifica']),
    ('schermi', 'fermo', False), ('schermi', 'orientamenti', 4), ('schermi', 'cambiato', True), ('schermi', 'mutter approva', True),
    ('schermi', 'annullato', False)])
def test_impostazioni(esiti, prova, nome, atteso):
    assert esiti[prova][0][nome] == atteso


@pytest.mark.parametrize('nome, atteso', [
    ('gateway fuori rete', [True, False]), ('ip a mano', ['manual', 24, '192.168.1.1', 2, '10.0.0.0', 8])])
def test_ip_a_mano(esiti, nome, atteso):
    if nome not in esiti['comandi'][0]:
        pytest.skip('questo computer non ha una scheda cablata')
    assert esiti['comandi'][0][nome] == atteso
