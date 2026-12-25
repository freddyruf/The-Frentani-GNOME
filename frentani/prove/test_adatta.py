"""La Shell con schermi, scale, caratteri e dimensioni del testo di altri utenti: niente tagliato, sovrapposto o fuori."""
import json

import pytest
from shell_di_prova import circa, gira_gruppi
from test_barra import SORGENTI, file_di_prova

DOCK = ['[org/gnome/shell/extensions/dash-to-dock]', 'dash-max-icon-size=56']


def utente(*chiavi):
    return ['[org/gnome/desktop/interface]', *chiavi, *DOCK]


GRANDE, PICCOLO, DOPPIO = utente('text-scaling-factor=1.5'), utente('text-scaling-factor=1.25'), utente('scaling-factor=uint32 2')
GRUPPI = [
    ('testo', 'controllo,spegnimento,finestrella,agenda', '1920x1080', GRANDE),
    ('testo-audio', 'audio,comandi', '1920x1080', GRANDE),
    ('carattere', 'notifiche,avvisi', '1920x1080', utente("font-name='Ubuntu Sans 13'")),
    ('piccolo', 'controllo,spegnimento,audio,cambio', '1280x720', PICCOLO),
    ('piccolo-avvisi', 'agenda,conferme,notifiche', '1280x720', PICCOLO),
    ('doppio', 'controllo,agenda,menu,esegui', '3840x2160', DOPPIO),
    ('verticale', 'attivita,cambio,comandi', '1080x1920', utente()),
    ('vivo', 'misure', '1920x1080', utente()),
]
BARRA = [
    ('barra-testo', 'emoji,lingua,accessibilita', '1920x1080', GRANDE + SORGENTI),
    ('barra-cattura', 'area,cattura,tastiera', '1920x1080', GRANDE + SORGENTI),
    ('barra-piccola', 'barra,indicatori,blocco,accesso', '1280x720', PICCOLO + SORGENTI),
    ('barra-viste', 'viste', '1920x1080', GRANDE + SORGENTI),
]
SCRIVANIA = [
    ('affianca-testo', 'affianca', '1920x1080', GRANDE),
    ('affianca-piccolo', 'affianca', '1280x720', PICCOLO),
    ('dialoghi-testo', 'finestre', '1920x1080', GRANDE),
]
# I nomi lunghi nella griglia e gli avvisi chiusi, di una riga, finiscono con i puntini anche nel disegno.
CON_I_PUNTINI = {'griglia', 'notifiche', 'gruppi', 'gruppo-aperto', 'area', 'cartella'}


@pytest.fixture(scope='module')
def giro(tmp_path_factory):
    base, esiti, registri = tmp_path_factory.mktemp('adatta'), {}, []
    sonde = ('sonda', GRUPPI, None), ('sonda_barra', BARRA, file_di_prova), ('sonda_scrivania', SCRIVANIA, None)
    # Una sonda diversa vuole una copia sua della Shell. Nomi corti: quelli dei socket hanno un limite.
    for posto, (sonda, gruppi, prepara) in zip((base / 'a', base / 'b', base / 'c'), sonde, strict=True):
        posto.mkdir()
        uno = gira_gruppi(posto, sonda, gruppi, 'ultima-adatta-{}-{}', FRENTANI_DIFETTI='1', prepara=prepara)
        registri.append(uno.pop('registro'))
        esiti |= {n: (e, posto / n) for n, e in uno.items()}
    return esiti, '\n'.join(registri)


@pytest.mark.parametrize('gruppo', [g[0] for g in GRUPPI + BARRA + SCRIVANIA])
def test_ogni_scritta_al_suo_posto(giro, gruppo):
    trovati = json.loads((giro[0][gruppo][1] / 'difetti.json').read_text())
    assert trovati
    assert {scatto: male for scatto, difetti in trovati.items() if (
        male := [d for d in difetti if scatto not in CON_I_PUNTINI or not d.startswith(('troncato', 'tagliato'))])} == {}


def test_cambia_a_scrivania_accesa(giro):
    e = giro[0]['vivo'][0]['misure']
    prima, testo, carattere = e['prima'], e['testo'], e['carattere']
    assert e['chiuso']
    assert (prima['barra'], testo['barra'], carattere['barra']) == (32, 48, 38)
    assert (prima['sotto'], testo['sotto'], carattere['sotto']) == (34, 51, 40)
    assert circa(testo['pannello'][2:], [1.5 * n for n in prima['pannello'][2:]])
    assert circa(carattere['pannello'][2:], [13 / 11 * n for n in prima['pannello'][2:]])
    assert carattere['famiglia'] == 'Ubuntu Sans'
    # Le icone del dock hanno la grandezza scelta in Impostazioni.
    assert testo['dock'] == prima['dock']
    assert e['dopo'] == prima


def test_nessun_errore(giro):
    assert 'JS ERROR' not in giro[1]
