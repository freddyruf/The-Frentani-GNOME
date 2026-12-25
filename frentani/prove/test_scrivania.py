"""La scrivania comanda File, che le presta operazioni, dialoghi e Annulla."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import finto_udisks
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
PASSI = Path(__file__).with_name('passi_scrivania.py')


def casa(c):
    (c / 'Desktop/Progetti').mkdir(parents=True)
    for nome in ('Relazione.pdf', 'Appunti.txt', 'Schizzo.png'):
        (c / 'Desktop' / nome).write_text(nome)
    (c.parent / 'config/user-dirs.dirs').write_text('XDG_DESKTOP_DIR="$HOME/Desktop"\n')


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    nomi = ('prova', 'cestino', 'disco', 'formatta')
    cartelle = [tmp_path_factory.mktemp(n) for n in nomi]

    def gira(cartella, nome):
        return banco.esegui('gestore_file', PASSI, cartella, nome, prepara=casa, argomenti=['--gapplication-service'])
    with ThreadPoolExecutor(2) as due:
        return dict(zip(nomi, due.map(gira, cartelle, nomi)))


ATTESI = {
    'finestre': 0, 'stato vuoto': ['', ''],
    'spostati': ['3 elementi spostati in Progetti', 'Scrivania → Progetti', 'Annulla'],
    'dentro': ['Appunti.txt', 'Relazione.pdf', 'Schizzo.png'], 'stato': ['Spostamento', ''],
    'annullato': ['Ripristinato', True, ['', 'Spostamento']],
    'ripetuto': ['Spostamento: ripetuto', False],
    'uno solo': [['«Relazione.pdf» spostato in Progetti', 'Scrivania → Progetti', 'Annulla'], True],
    'copiato': [['«Relazione.pdf» copiato in Progetti', 'Scrivania → Progetti', 'Annulla'], True, True],
    'non sovrascritto': True, 'rinominato': [False, 'Rinomina'], 'fuoco': ['Annulla'], 'ancora qui': True,
    'archivio': ['«Archivio.zip» creato', 'Si trova sulla scrivania', 'Mostra'], 'ignoto': True,
    'cartella': ['Nuova cartella', 'Senza titolo'],
}


@pytest.mark.parametrize('cosa', ATTESI)
def test_scrivania(esiti, cosa):
    assert esiti['prova'][cosa] == ATTESI[cosa]


def test_dialoghi_della_scrivania(esiti):
    e = esiti['prova']
    assert any('esiste già' in s for s in e['nome usato']), e['nome usato']
    assert 'Eliminare definitivamente?' in e['elimina']
    assert '«Note.txt» non passerà dal cestino e non potrà essere recuperato.' in e['elimina']
    assert {'Proprietà', 'Relazione.pdf', 'Permessi'} <= set(e['proprieta'])
    assert 'Apri con' in e['apri con']
    assert 'Nuova cartella con la selezione' in e['raccogli']


def test_cestino(esiti):
    e = esiti['cestino']
    assert e['cestinato'] == [['«Relazione.pdf» spostato nel cestino', 'Puoi ripristinarlo dal cestino', 'Annulla'], False]
    assert any('Non esiste più' in s for s in e['non esiste']), e['non esiste']


def test_disco_occupato(esiti):
    e = esiti['disco']
    assert e['occupato'][0] == 'Disco occupato'
    assert 'Impossibile smontare «Disco dati»: un’app sta usando dei file.' in e['occupato'][1]
    assert {'Annulla', 'Smonta comunque'} <= set(e['occupato'])
    assert e['fuoco'] == ['Annulla']
    # Per GIO la prima scelta è «smonta comunque»; chiudere la finestra vale Annulla (ABORTED = 1).
    assert e['scelte'][0] == [0, 0] and e['scelte'][1][0] == 1


def test_formatta_con_udisks_finto(esiti):
    e = esiti['formatta']
    assert 'È il disco del sistema: formattarlo cancellerebbe Ubuntu.' in e['sistema']
    assert e['prima'] == [False, False] and e['quasi'] is False and e['nome lungo'] == [False, True]
    assert len(e['tipi']) == 3  # FAT non si può creare: non compare.
    assert e['detto'] == ['Formattazione completata', '«Vacanze» è pronto all’uso', 'Apri']
    # La prima volta la password è stata negata: niente Mount. Mai una chiamata al disco di sistema.
    assert [c[:2] for c in e['chiamate']] == [
        ['sdb1', 'Unmount'], ['sdb1', 'Format'], ['sdb1', 'Unmount'], ['sdb1', 'Format'], ['sdb1', 'Mount']]
    assert e['chiamate'][3][2:] == ['ext4', {'label': 'Vacanze', 'update-partition-type': True, 'take-ownership': True}]


def dischi_finti(**cambi):
    """I due dischi del finto UDisks2, con qualche valore cambiato: sistema_X o chiavetta_X."""
    tutti = finto_udisks.dischi()
    for chiave, valore in cambi.items():
        disco, nome = chiave.split('_', 1)
        tutti[f"{finto_udisks.BASE}/block_devices/{'sda1' if disco == 'sistema' else 'sdb1'}"][
            'org.freedesktop.UDisks2.Block'][nome] = valore
    return tutti


@pytest.mark.parametrize(('dispositivo', 'cambi', 'motivo'), [
    ('/dev/finto-sistema', {}, 'del sistema'),
    ('/dev/finto-chiavetta', {'chiavetta_Drive': f'{finto_udisks.BASE}/drives/Sistema'}, 'del sistema'),
    # Radice su LVM: non si sa che disco è, quindi nessun disco interno.
    ('/dev/finto-chiavetta', {'sistema_Drive': '/', 'chiavetta_HintSystem': True}, 'capire'),
    ('/dev/finto-chiavetta', {'chiavetta_Drive': '/'}, 'capire'),
    ('/dev/finto-chiavetta', {'chiavetta_ReadOnly': True}, 'protetto'),
    ('/dev/finto-chiavetta', {'chiavetta_IdUsage': 'crypto'}, 'partizioni'),
    ('/dev/altro', {}, 'non c’è più')])
def test_dischi_vietati(dispositivo, cambi, motivo):
    from gestore_file import dischi
    with pytest.raises(dischi.Vietato, match=motivo):
        dischi.controlla(dischi_finti(**cambi), dispositivo)


def test_radice_cifrata_riconosciuta():
    from gestore_file import dischi
    tutti, base = dischi_finti(sistema_Drive='/'), f'{finto_udisks.BASE}/block_devices'
    tutti[f'{base}/sda1']['org.freedesktop.UDisks2.Block']['CryptoBackingDevice'] = f'{base}/sda3'
    tutti[f'{base}/sda3'] = {'org.freedesktop.UDisks2.Block': {
        'Device': b'/dev/finto-cifrato\0', 'Drive': f'{finto_udisks.BASE}/drives/Sistema', 'IdUsage': 'crypto'}}
    with pytest.raises(dischi.Vietato, match='del sistema'):
        dischi.controlla(tutti, '/dev/finto-cifrato')
    assert dischi.controlla(tutti, '/dev/finto-chiavetta')[0].endswith('sdb1')
