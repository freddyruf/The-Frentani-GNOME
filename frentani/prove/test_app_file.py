"""File, l'app vera, in un desktop senza schermo."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import pytest

PASSI = Path(__file__).with_name('passi_file.py')


def casa(c):
    for nome in ('Progetti', 'Università'):
        (c / nome).mkdir()
    for nome in ('Relazione.pdf', 'Appunti.txt', 'Bilancio.ods', 'Intervista.mp3', '.segreto', 'File 10.txt'):
        (c / nome).write_text('prova\n')
    (c / 'Intervista.mp3').write_text('prova\n' * 500)


def tanti(c):
    (c / 'Tanti').mkdir()
    for n in range(10000):
        (c / f'Tanti/file {n}.txt').touch()


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    with ThreadPoolExecutor(2) as due:
        uno = due.submit(banco.esegui, 'gestore_file', PASSI, tmp_path_factory.mktemp('file'), prepara=casa)
        altro = due.submit(banco.esegui, 'gestore_file', PASSI, tmp_path_factory.mktemp('tanti'), 'grande', prepara=tanti)
        return {**uno.result(), 'grande': altro.result()}


ATTESI = {
    'ordine': ['Progetti', 'Università', 'Appunti.txt', 'Bilancio.ods', 'File 10.txt', 'Intervista.mp3', 'Relazione.pdf'],
    'indietro': 'Progetti', 'etichetta': ['Appunti.txt'], 'nome scelto': 'Appunti',
    'etichetta segue': ['Studio'], 'avviso': ['«Note.txt» spostato nel cestino', 'Annulla'],
    'il mio resta': 'mia', 'colonne': 2, 'luogo': 'Progetti', 'dati': 'Relazione.pdf',
    'dopo su': ['Cartella personale', 1], 'altra vista': 'icone', 'vista ricordata': 'colonne', 'galleria': True,
    'per dimensione': 'Intervista.mp3', 'nascosti': True, 'cerca dove': 'Università',
    'fine ricerca': 'Cartella personale', 'schede': 2, 'schede dopo': 1, 'vuota': ['La cartella è vuota'],
    'sparita': 'La cartella è stata spostata o eliminata', 'sottomenu': 'Indietro',
}


@pytest.mark.parametrize('cosa', ATTESI)
def test_file(esiti, cosa):
    assert esiti[cosa] == ATTESI[cosa]


def test_cartelle_recenti_nella_barra(esiti):
    assert [r.replace('%C3%A0', 'à') for r in esiti['recenti']] == ['Università', 'Progetti']
    assert esiti['laterale'][:3] == ['Recenti', 'Università', 'Progetti']
    assert {'Preferiti', 'Posizioni', 'Etichette', 'Studio', 'Cestino'} <= set(esiti['laterale'])


def test_messaggi(esiti):
    assert 'esiste' in esiti['nome usato'] or 'già' in esiti['nome usato']
    assert {'Annulla', 'Salta', 'Tieni entrambi', 'Sostituisci'} <= set(esiti['conflitto'])
    assert 'Permesso negato' in esiti['negata'] and 'Apri come amministratore' in esiti['negata']
    assert {'Nuova cartella…', 'Incolla', 'Vista e ordinamento', 'Apri nel terminale'} <= set(esiti['menu sfondo'])


def test_diecimila_elementi(esiti):
    assert esiti['grande']['secondi'] < 2 and esiti['grande']['scorri'] < .5
    assert esiti['grande']['ultimo'] == 'file 9999.txt'
    assert esiti['grande']['icone vive'] < 900
    assert esiti['grande']['icone dopo'] == esiti['grande']['icone vive'] < esiti['grande']['icone in due']
