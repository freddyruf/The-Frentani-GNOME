import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from giradischi import logica  # noqa: E402


def sorgente(nome, stato='Paused', partita=0.0, **altro):
    return logica.Sorgente(nome=nome, stato=stato, partita=partita, **altro)


def test_scegli_chi_suona_e_fra_piu_d_una_l_ultima_partita():
    a, b = sorgente('a', 'Playing', 10), sorgente('b', 'Playing', 20)
    assert logica.scegli([a, b], None, 100).nome == 'b'


def test_scegli_tutte_in_pausa_l_ultima_che_ha_suonato():
    assert logica.scegli([sorgente('a', partita=5), sorgente('b', partita=9)], None, 100).nome == 'b'


def test_un_avviso_di_pochi_secondi_non_ruba_il_posto():
    musica, avviso = sorgente('musica', 'Playing', 10), sorgente('avviso', 'Playing', 99)
    assert logica.scegli([musica, avviso], None, 100).nome == 'musica'
    assert logica.scegli([musica, avviso], None, 103).nome == 'avviso'


def test_la_scelta_a_mano_resta_finche_l_app_esiste():
    a, b = sorgente('a'), sorgente('b', 'Playing', 1)
    assert logica.scegli([a, b], 'a', 100).nome == 'a'
    assert logica.scegli([b], 'a', 100).nome == 'b'
    assert logica.scegli([], None, 100) is None


@pytest.mark.parametrize('secondi,testo', [(0, '0:00'), (72, '1:12'), (3725, '1:02:05'), (None, '–:––')])
def test_tempo(secondi, testo):
    assert logica.tempo(secondi) == testo


@pytest.mark.parametrize('durata,diretta', [(None, True), (0, True), (10 ** 9, True), (225, False)])
def test_diretta(durata, diretta):
    assert sorgente('a', durata=durata).diretta is diretta


def test_la_posizione_si_stima_solo_mentre_suona():
    s = sorgente('a', 'Playing', posizione=10, letta=100, velocita=2, durata=60)
    assert s.adesso(105) == 20
    assert s.adesso(1000) == 60
    s.stato = 'Paused'
    assert s.adesso(105) == 10


def test_braccio_si_posa_piano_e_arriva():
    # Dal riposo al primo solco: ci mette circa un secondo, poi si ferma lì.
    gradi, fotogrammi = 0.0, 0
    while gradi != 27.0 and fotogrammi < 300:
        nuovo = logica.insegui(gradi, 27.0, 1 / 60)
        assert gradi < nuovo <= 27.0
        gradi, fotogrammi = nuovo, fotogrammi + 1
    assert 30 < fotogrammi < 150
    assert logica.insegui(30.0, 0.0, 10) == 0.0


def test_testina_oscilla_col_disco():
    assert logica.oscilla(0) == 0
    assert logica.oscilla(90) == -logica.oscilla(270) > 0
    assert max(abs(logica.oscilla(a)) for a in range(360)) <= 0.6


def test_braccio_da_inizio_a_fine_e_a_riposo():
    assert logica.braccio(0) == logica.BRACCIO_INIZIO
    assert logica.braccio(1) == logica.BRACCIO_FINE
    assert logica.braccio(None) == logica.BRACCIO_RIPOSO


def test_giro_del_disco():
    assert logica.gira(350, 0.1, 33) == pytest.approx(10)
    assert logica.gira(0, 1, 45) == pytest.approx(270)


def test_sottotitolo_senza_artista_non_lascia_il_punto():
    assert logica.sottotitolo('Ada', 'Acqua') == 'Ada · Acqua'
    assert logica.sottotitolo('', 'Acqua') == 'Acqua'
    assert logica.sottotitolo('', '') == ''


def test_dai_dati_mpris():
    s = logica.Sorgente(nome='x')
    s.aggiorna({'PlaybackStatus': 'Playing', 'CanSeek': True, 'CanGoNext': False,
                'Position': 72_000_000, 'Metadata': {
                    'xesam:title': 'Terrazza', 'xesam:artist': ['Le Ore Lente'],
                    'xesam:album': 'Balconi', 'mpris:length': 225_000_000,
                    'mpris:trackid': '/brano/1'}}, ora=50)
    assert (s.titolo, s.artista, s.durata, s.posizione, s.partita) == (
        'Terrazza', 'Le Ore Lente', 225, 72, 50)
    assert s.puo_cercare and not s.puo_successivo


def test_senza_titolo_usa_il_nome_del_file():
    s = logica.Sorgente(nome='x', app='Video')
    s.aggiorna({'Metadata': {'xesam:url': 'file:///tmp/Registrazione%2014.ogg'}}, ora=0)
    assert s.titolo == 'Registrazione 14'
    s.aggiorna({'Metadata': {}}, ora=0)
    assert s.titolo == 'Video'


@pytest.mark.parametrize('url,ammessa', [
    ('https://esempio.it/a.png', True), ('file:///tmp/a.png', True),
    ('http://esempio.it/a.png', False), ('data:image/png;base64,AA', False), ('', False)])
def test_copertine_ammesse(url, ammessa):
    assert logica.copertina_ammessa(url) is ammessa


def test_ascolta_la_musica_del_desktop_vero_da_un_bus_separato(tmp_path):
    # Fuori c'è il lettore; dentro, su un altro bus, Giradischi come lo apre avvia.py.
    radice = Path(__file__).resolve().parents[1]
    dentro = tmp_path / 'dentro.py'
    dentro.write_text("""
from gi.repository import GLib
from giradischi import mpris
ciclo = GLib.MainLoop()
GLib.timeout_add(2500, ciclo.quit)
def cambiato():
    if any(s.titolo == "Terrazza" for s in sorgenti.sorgenti.values()):
        print('trovata', flush=True)
        ciclo.quit()
sorgenti = mpris.Mpris(cambiato)
ciclo.run()
""")
    comando = (f'"{sys.executable}" "{radice}/prove/finto_lettore.py" "{tmp_path}/registro" & sleep 0.6; '
               f'FRENTANI_BUS_MUSICA="$DBUS_SESSION_BUS_ADDRESS" dbus-run-session -- '
               f'"{sys.executable}" -W ignore "{dentro}"; kill $!')
    corsa = tmp_path / 'run'
    corsa.mkdir(mode=0o700)
    env = {**os.environ, 'PYTHONPATH': str(radice / 'apps'), 'HOME': str(tmp_path), 'XDG_RUNTIME_DIR': str(corsa)}
    env.pop('DBUS_SESSION_BUS_ADDRESS', None)
    esito = subprocess.run(['dbus-run-session', '--', 'sh', '-c', comando], capture_output=True, text=True,
                           env=env, timeout=20)
    assert 'trovata' in esito.stdout, esito.stderr
