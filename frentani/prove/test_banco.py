"""Il banco non tocca la sessione vera e non lascia niente acceso."""
import time
from pathlib import Path

import banco
import pytest

PASSI = Path(__file__).with_name('passi_banco.py')


def rimasti(base):
    """I processi nati con le cartelle di questa prova."""
    vivi = []
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if f'XDG_RUNTIME_DIR={base}/run'.encode() in (p / 'environ').read_bytes():
                vivi.append(f"{p.name} {(p / 'cmdline').read_bytes().replace(bytes(1), b' ').decode()[:120]}")
        except OSError:
            pass  # Finito nel frattempo, o di un altro utente.
    return vivi


def test_sessione_privata_e_niente_acceso(tmp_path, monkeypatch):
    # Indirizzi inventati: se passano questi, passerebbero anche quelli veri.
    for via in ('PULSE_SERVER', 'PIPEWIRE_RUNTIME_DIR', 'PIPEWIRE_REMOTE'):
        monkeypatch.setenv(via, str(tmp_path / 'audio-di-fuori'))
    ambiente = banco.esegui('gestore_file', PASSI, tmp_path)['ambiente']
    assert ambiente['HOME'] == str(tmp_path / 'home') and ambiente['XDG_RUNTIME_DIR'] == str(tmp_path / 'run')
    assert not [v for v in ambiente if 'audio-di-fuori' in ambiente[v]]
    time.sleep(1)
    assert rimasti(tmp_path) == []


def test_anche_se_la_prova_si_blocca(tmp_path):
    with pytest.raises(AssertionError):
        banco.esegui('gestore_file', PASSI, tmp_path, 'eterna', secondi=6)
    time.sleep(1)
    assert rimasti(tmp_path) == []
