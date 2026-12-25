"""Accesso alla rete: la finestra vera con una pagina servita sul computer stesso."""
from pathlib import Path

import banco


def test_accesso_rete(tmp_path):
    e = banco.esegui('accesso_rete', Path(__file__).with_name('passi_rete.py'), tmp_path, argomenti=['--gapplication-service'])
    assert e['solo web'] and e['indirizzo'] and e['chiusa']
    assert e['non scarica'] == ['pagina', 'Rete']
    assert 'La pagina non si apre' in e['errore'] and 'Riprova' in e['errore']
