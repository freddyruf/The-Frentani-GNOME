"""Giradischi vero, con lettori finti: ogni comando e ogni stato di Figma."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import pytest

PASSI = Path(__file__).with_name('passi_giradischi.py')
PACTL = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
base = Path(__file__).resolve().parents[1]
with open(base / 'pactl.txt', 'a') as f:
    f.write(' '.join(sys.argv[1:]) + '\\n')
if 'list' in sys.argv:
    pid = (base / 'pid').read_text() if (base / 'pid').exists() else '0'
    print(json.dumps([{'index': 3, 'volume': {'mono': {'value_percent': '10%'}}, 'properties': {'application.process.id': '1'}},
        {'index': 7, 'volume': {'front-left': {'value_percent': '45%'}}, 'properties': {'application.process.id': pid}}]))
"""


@pytest.fixture(scope='module')
def giro(tmp_path_factory):
    parti = {p: tmp_path_factory.mktemp(p) for p in ('prova', 'riquadri', 'stati', 'volume')}

    def gira(parte):
        base = parti[parte]
        finti = base / 'finti'
        finti.mkdir()
        (finti / 'pactl').write_text(PACTL)
        (finti / 'pactl').chmod(0o755)
        return banco.esegui('giradischi', PASSI, base, parte, env_piu={'PATH': f"{finti}:{os.environ['PATH']}"})
    with ThreadPoolExecutor(2) as due:
        yield {p: due.submit(gira, p) for p in parti}


def test_disco_braccio_e_comandi(giro):
    e = giro['prova'].result()
    registro = e.pop('registro')
    assert e == {
        'scritte': ['Le Ore Lente · Balconi', '3:45', 'Musica'], 'braccio posato': True, '33 giri': True, '45 giri': True,
        'rallenta': True, 'fermo': [True, True, 0, 0, True], 'volume': .55, 'indice': 14, 'invio casuale': None, 'spia': True,
        'ripeti': [[0, 'Ripeti: tutto'], [45, 'Ripeti: brano'], [-45, 'Ripeti: no']], 'tempo braccio': ['1:52', '0:00'],
        'passi barra': [5, 30]}
    assert "SetPosition ('/brano/1', 100000000)" in registro
    mete = [int(r.split(', ')[1].rstrip(')')) for r in registro if r.startswith('SetPosition')]
    assert any(abs(m - 112_500_000) < 200_000 for m in mete), mete
    assert 'Next ()' in registro and not any(r.startswith('Previous') for r in registro)


def test_riquadri(giro):
    e = giro['riquadri'].result()
    assert e['menu'] == ['Preferenze', 'Scorciatoie da tastiera', 'Informazioni', 'Esci', 'Ctrl+Q']
    # Mai il nome dell'app al posto del titolo mentre arrivano i dati.
    assert set(e['mai a metà']) <= {'Terrazza', 'Onde del mattino'}
    assert e['menu largo'] == 231 and e['tasti al menu'] is False
    assert e['Preferenze'] == ['Preferenze', 'Disco', 'Disco rotante', 'Gira mentre la musica suona', 'Velocità',
                               'Cambia l’aspetto, non la musica', '33 GIRI', '45 GIRI', 'Sorgente', 'Segui la sorgente attiva',
                               'Passa all’app che sta suonando']
    assert e['scelte'] == [False, 45, True]
    assert e['Scorciatoie da tastiera'] == [
        'Scorciatoie da tastiera', 'Riproduci o pausa', 'Spazio', 'Brano precedente', '←', 'Brano successivo', '→',
        'Alza il volume', '↑', 'Abbassa il volume', '↓', 'Chiudi la finestra', 'Ctrl', 'W', 'Esci', 'Ctrl', 'Q']
    assert e['Informazioni'] == ['Giradischi', 'Comanda la musica e i video in riproduzione su questo computer.',
                                 'PROTOTIPO · DESKTOP FRENTANI']
    assert e['esc'] == [[True, True]] * 3
    assert e['sorgenti'][0] == 'SORGENTE'
    assert {'Musica', 'Terrazza', 'Radio', 'Onde del mattino'} <= set(e['sorgenti'])
    assert e['piccola'][:3] == [360, 113, 'Giradischi piccolo'] and e['grande'] == [576, 660, 'Giradischi']


TUTTO = ['indietro', 'pausa', 'avanti', 'volume', 'barra']
STATI = {
    'nessuna': [['Nessuna riproduzione', 'Avvia un brano o un video: comparirà qui'], ['casuale', 'ripeti', 'barra'], []],
    'senza': [['Registrazione 14', 'Artista sconosciuto'], ['casuale', 'ripeti', 'barra', 'tempi', 'disco'], TUTTO[1:]],
    'radio': [['Onde del mattino', 'Radio Collina · in onda'], ['diretta', 'disco'], ['pausa', 'volume']],
    'browser': [['Cortile interno', 'Ada Marne · Pietra e acqua'], ['barra', 'tempi', 'disco'], ['pausa', 'barra']],
    'caricamento': [['Caricamento…', 'Attendi un momento'], ['casuale', 'ripeti', 'tempi', 'carica', 'disco'], ['volume']],
    'pausa': [['Terrazza', 'Le Ore Lente · Balconi'], ['casuale', 'ripeti', 'barra', 'tempi', 'disco'], TUTTO[1:]],
}


@pytest.mark.parametrize('stato', STATI)
def test_stati(giro, stato):
    e = giro['stati'].result()[stato]
    assert [e['scritte'], e['si vede'], e['accesi']] == STATI[stato]


def test_titolo_lungo_e_nessuna_sorgente(giro):
    e = giro['stati'].result()
    assert e['righe'] == 2 and e['non si toccano'] and e['intero']
    assert e['nome'] == 'Nessuna sorgente' and e['elenco vuoto'] == ['SORGENTE', 'Nessuna riproduzione']


def test_volume_dell_app_quando_mpris_non_basta(giro):
    assert giro['volume'].result() == {'letto': .45, 'mostrato': .8, 'prima mpris': True, 'sordo': .3, 'normale': [.9, 0]}
