"""Risorse, l'app vera, in un desktop senza schermo."""
import signal
from pathlib import Path

import banco
import pytest


@pytest.fixture(scope='module')
def esito(tmp_path_factory):
    return banco.esegui('risorse', Path(__file__).with_name('passi_risorse.py'), tmp_path_factory.mktemp('risorse'))


@pytest.mark.parametrize('nome, atteso', [
    ('tutti', True), ('ricerca', '1 risultato per «X»'),
    ('pulsanti', ['Informazioni', 'Priorità', 'Azioni ⌃', 'Termina']), ('scelta resta', True), ('nice', 10),
    ('nessun core', True), ('core', [1]), ('vivo prima', True), ('finito', -signal.SIGTERM),
    ('forzato', -signal.SIGKILL), ('processo uno', True), ('colonne', ['Applicazione', 'Processore', 'Scheda video']),
    ('sistema spento', True), ('info', ['Processo principale', 'Swap', 'Avviata da'])])
def test_risorse(esito, nome, atteso):
    assert esito[nome] == atteso


def test_barra(esito):
    assert esito['voci'][:4] == ['Applicazioni', 'Processi', 'Processore', 'Memoria']


def test_ordine_per_memoria(esito):
    assert esito['ordinati'] == sorted(esito['ordinati'], reverse=True)


def test_avvisi(esito):
    assert esito['sospeso'][0].endswith('· Sospesa')
    assert esito['conferma'][0].startswith('Terminare') and 'verrà chiuso' in esito['conferma'][1]
    assert 'La sessione si chiuderà' in esito['sessione']
    assert esito['nessun risultato']


def test_pagine_e_unita(esito):
    assert all(len(scritte) > 5 for scritte in esito['pagine'].values())
    totale, sotto = esito['memoria']
    assert sotto == f'{totale} utilizzabili' and esito['binarie'].endswith('GiB')


def test_scheda_non_amd(esito):
    scritte = esito['altra scheda']
    assert 'i915' in scritte and scritte.count('Non disponibile') >= 9
    assert not [t for t in scritte if t in ('0%', '0 W', '0 °C', '0 MHz')]


def test_tasti(esito):
    assert esito['tasti'] == [True, True, True]


def test_core_su_schermo_piccolo(tmp_path):
    e = banco.esegui('risorse', Path(__file__).with_name('passi_risorse.py'), tmp_path, 'core', monitor='1366x768')
    ok, fondo, alta = e['fondo']
    assert ok and fondo <= alta - 8
