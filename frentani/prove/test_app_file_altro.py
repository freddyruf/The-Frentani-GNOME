"""Il resto di File, in un desktop senza schermo: chiamate dalle altre app, dialoghi, dischi."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import costruisci
import pytest

PASSI = Path(__file__).with_name('passi_file_altro.py')


def casa(c):
    for nome in ('Progetti', 'Università'):
        (c / nome).mkdir()
    for nome in ('Relazione.pdf', 'Appunti.txt', 'Università/Uno.txt', 'Università/Due più.txt', 'Università/Tre.txt'):
        (c / nome).write_text('prova\n')


def test_mostra_nella_cartella(tmp_path):
    e = banco.esegui('gestore_file', PASSI, tmp_path, 'mostra', prepara=casa)
    assert e['risposta'] == '()'
    assert e['una finestra per cartella'] == 1
    assert e['mostrati'] == ['2 selezionati', ['Due più.txt', 'Uno.txt']]
    assert e['cartella'] == 'Progetti'
    assert e['proprieta'] == ['Proprietà', 'Nome', 'Relazione.pdf']
    assert e['inesistente'] == '()'


def test_mostra_nella_cartella_avvia_file(tmp_path):
    costruisci.applicazioni(tmp_path / 'build')
    servizio = tmp_path / 'build/share/dbus-1/services/org.freedesktop.FileManager1.service'
    assert servizio.is_file()
    dati = f"{tmp_path / 'build/share'}:{os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'}"
    e = banco.esegui('risorse', PASSI, tmp_path / 'banco', 'attiva', prepara=casa, env_piu={'XDG_DATA_DIRS': dati})
    assert e['risposta'] == '()'
    assert "'proprieta'" in e['azioni']


@pytest.fixture(scope='module')
def giro(tmp_path_factory):
    """Tutte le parti, due alla volta: ogni prova aspetta la sua."""
    parti = ('pagine', 'tastiera', 'preferenze', 'filtri', 'permessi', 'archivio', 'accesso', 'staccato', 'errori', 'etichette',
             'stretta', 'formatta')
    with ThreadPoolExecutor(2) as due:
        yield {p: due.submit(banco.esegui, 'gestore_file', PASSI, tmp_path_factory.mktemp(p), p, prepara=casa) for p in parti}


ATTESI = {
    'pagine': {'rete': ['Rete', 'nas.local', 'smb://nas.local/', 'Connetti a un server…'], 'conto vuoto': '0 elementi',
               'preferiti': 'Preferiti', 'cestino': 'elenco', 'selezione': '4 selezionati', 'nessuno': 0},
    'tastiera': {'tasti': {'esci': ['<Control>q'], 'menu': ['F10'], 'scorciatoie': ['<Control>question', 'F1']},
                 'menu largo': True, 'menu': ['Scorciatoie', 'Ctrl+?', 'Aiuto', 'F1']},
    'preferenze': {'piatta': True, 'albero': True, 'date': True,
                   'altro': [['Crea collegamento', 'Elimina definitivamente…'], []], 'senza sottocartelle': [],
                   'nome fisso': True, 'colonne qui': ['Nome', 'Ultima modifica', 'Dimensione', 'Proprietario', 'Preferito'],
                   'proprietario': True, 'colonne altrove': ['Nome', 'Ultima modifica', 'Dimensione', 'Tipo'],
                   'ripristinate': ['Nome', 'Ultima modifica', 'Dimensione', 'Tipo'], 'didascalie': ['tipo', 'dimensione']},
    'filtri': {'etichetta tipo': True, 'giorno': ['Giorno singolo', 'Intervallo', 'Data', 'Margine'],
               'intervallo': ['Dal', 'Al'], 'rovescio': 'La fine viene prima dell’inizio.'},
    'permessi': {'proprieta': {'Contenuto': '6 elementi, 29 byte', 'Posizione': 'Cartella personale',
                               'Il tuo accesso': 'Crea ed elimina file'},
                 'di partenza': ['Crea ed elimina file', 'Accesso ai file'],
                 'modi': ['755', '640', '750', '750', '640']},
    'archivio': {'errata': 'Password non corretta.', 'niente resta': ['Segreto.zip'], 'estratto': 'prova\n'},
    'accesso': {'disco': ['Password', 'Ricorda', 'Sblocca'],
                'server': ['Nome utente', 'Dominio', 'Password', 'Ricorda', 'Connetti'],
                'risposte': [['handled', None, None, 'aperti', 'permanently'],
                             ['handled', 'io', 'WORKGROUP', 'segreta', 'for-session'], ['aborted', None, None, None, 'never']],
                'domanda': ['handled', 0]},
    'staccato': {'montato': True, 'pulsanti': ['Riprova', 'Cartella personale']},
    'errori': {'domanda': ['Annulla', 'Salta', 'Riprova'], 'riprovato': True, 'copiati': ['a', 'b', 'd'],
               'in attesa': ['prima inizia'], 'pausa': True, 'ordine': ['prima inizia', 'prima finisce', 'seconda']},
    'etichette': {'segue': ['Studio'], 'vecchia via': []},
    'stretta': {'larga': [True, False], 'stretta': [False, True], 'aperta': True},
}


@pytest.mark.parametrize('parte', ATTESI)
def test_parti(giro, parte):
    esito = giro[parte].result()
    assert {k: esito.get(k) for k in ATTESI[parte]} == ATTESI[parte]


def test_operazioni_come_in_figma(giro):
    scritte = giro['errori'].result()['operazioni']
    assert scritte[0] == 'Operazioni sui file' and scritte[1].startswith('Copia in Progetti: 30%')
    assert {'In attesa', 'Copia in Università', 'Annulla copia', 'Metti in pausa', 'Chiudi'} <= set(scritte)


def test_formatta_dalla_finestra(giro):
    e = giro['formatta'].result()
    assert e['avviso'] == ['«Vacanze» è pronto all’uso', 'Apri']
    assert '"Format", "ext4"' in e['registro'] and 'sda1' not in e['registro']
