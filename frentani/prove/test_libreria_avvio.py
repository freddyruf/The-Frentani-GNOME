"""Avviare, sapere se un gioco gira, fermarlo. Processi finti o creati qui; nessun gioco, nessun launcher."""
import os
import sys
import time
from pathlib import Path

import pytest
from finta_casa import programma

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria import avvio  # noqa: E402
from libreria.sorgenti import Gioco  # noqa: E402


def processo(proc, pid, comando, padre=1, ambiente='', partito=100):
    c = proc / str(pid)
    c.mkdir(parents=True)
    (c / 'cmdline').write_bytes(b'\0'.join(p.encode() for p in comando) + b'\0')
    (c / 'environ').write_bytes(ambiente.encode() + b'\0')
    (c / 'stat').write_text(f'{pid} (no) me (x) S {padre} ' + ' '.join(['0'] * 17) + f' {partito} 0 0')


def test_riconosce_i_giochi_di_ogni_sorgente(tmp_path):
    (tmp_path / 'stat').write_text('cpu 1\nbtime 1000\n')
    processo(tmp_path, 10, ['/x/reaper', 'SteamLaunch', 'AppId=1588550', '--', '/x/proton'])
    processo(tmp_path, 11, ['cima.exe'], padre=10)
    processo(tmp_path, 20, ['lutris-wrapper: Vecchia Gloria'])
    processo(tmp_path, 21, ['/usr/bin/python3', '/usr/share/lutris/bin/lutris-wrapper', 'Senza Nome', '0', '0', 'x'])
    processo(tmp_path, 30, ['castello.exe'], ambiente='A=1\0HEROIC_APP_NAME=777')
    processo(tmp_path, 40, ['/g/avvia.sh'], ambiente='FRENTANI_GIOCO=mano:1', partito=500)
    processo(tmp_path, 50, ['grep', 'SteamLaunch'])
    vivi = avvio.in_corso(tmp_path)
    assert {n: sorted(v.pid) for n, v in vivi.items()} == {
        'steam:1588550': [10, 11], 'lutris=Vecchia Gloria': [20], 'lutris=Senza Nome': [21],
        'heroic:777': [30], 'mano:1': [40]}
    assert vivi['mano:1'].da == 1000 + 500 / os.sysconf('SC_CLK_TCK')
    assert avvio.chiave(Gioco('lutris:2', 'lutris', 'Vecchia Gloria', [])) == 'lutris=Vecchia Gloria'
    assert avvio.chiave(Gioco('steam:1588550', 'steam', 'C', [])) == 'steam:1588550'


def test_avvia_vede_e_ferma_un_programma(tmp_path, monkeypatch):
    monkeypatch.setenv('PYTHONPATH', '/della/libreria')
    file = programma(tmp_path / 'Gioco Mio/avvia.sh', '#!/bin/sh\necho "voce: $1 [$PYTHONPATH]"\nsleep 60 & sleep 60\n')
    g = Gioco('mano:1', 'mano', 'Mio', [str(file), 'a; touch rotto'], str(file.parent))
    partita = avvio.avvia(g, tmp_path / 'registri')
    fine = time.monotonic() + 5
    while 'mano:1' not in (vivi := avvio.in_corso()) or len(vivi['mano:1'].pid) < 3:
        assert time.monotonic() < fine
        time.sleep(.05)
    assert partita.registro.read_text() == 'voce: a; touch rotto []\n' and not (file.parent / 'rotto').exists()
    avvio.ferma('mano:1')
    partita.processo.wait(5)
    while 'mano:1' in avvio.in_corso():
        assert time.monotonic() < fine
        time.sleep(.05)


def test_programma_che_manca_o_che_esce_con_un_errore(tmp_path):
    with pytest.raises(avvio.SenzaLauncher):
        avvio.avvia(Gioco('steam:1', 'steam', 'X', ['non-esiste-davvero', 'steam://rungameid/1']), tmp_path)
    file = programma(tmp_path / 'male.sh', '#!/bin/sh\necho guasto >&2\nexit 3\n')
    partita = avvio.avvia(Gioco('mano:2', 'mano', 'Y', [str(file)]), tmp_path)
    assert partita.processo.wait(5) == 3 and 'guasto' in partita.registro.read_text()


def test_flatpak_controlla_che_l_app_ci_sia(monkeypatch):
    monkeypatch.setattr(avvio.shutil, 'which', lambda n: '/usr/bin/' + n)
    monkeypatch.setattr(avvio, '_flatpak_c_e', lambda app: False)
    assert not avvio.disponibile(['flatpak', 'run', 'com.valvesoftware.Steam', 'x'])
    monkeypatch.setattr(avvio, '_flatpak_c_e', lambda app: True)
    assert avvio.disponibile(['flatpak', 'run', 'com.valvesoftware.Steam', 'x'])


@pytest.mark.parametrize('scritto, atteso', [
    ('/bin/true --a "due parole"', ['/bin/true', '--a', 'due parole']), ('true', ['true']),
    ("/bin/true $(rm x); echo", ['/bin/true', '$(rm', 'x);', 'echo'])])
def test_comando_scritto_a_mano(scritto, atteso):
    assert avvio.comando(scritto) == atteso


@pytest.mark.parametrize('scritto', ['', '   ', '/non/esiste', '/bin/true "aperta'])
def test_comando_che_non_va(scritto):
    with pytest.raises(ValueError):
        avvio.comando(scritto)


def test_percorso_con_spazi_senza_virgolette(tmp_path):
    file = programma(tmp_path / 'Il Mio Gioco/avvia.sh')
    assert avvio.comando(str(file)) == [str(file)]
