import subprocess
from pathlib import Path


def test_logica_del_dock():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('logica_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_dell_audio():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('audio_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_delle_emoji():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('emoji_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_delle_notifiche_e_del_meteo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('notifiche_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_disposizioni_di_tastiera_da_xkb():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('xkb_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_disposizione_della_tastiera_su_schermo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('tastiera_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_del_centro_di_controllo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('controllo_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr

def test_misure_che_seguono_carattere_e_schermo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('misure_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr
