import os
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from gi.repository import Gio  # noqa: E402

from gestore_file import modello as m  # noqa: E402

ORA = datetime(2026, 12, 24, 15, 0)


@pytest.mark.parametrize('quando,testo', [
    (datetime(2026, 12, 24, 11, 40), 'Oggi 11:40'), (datetime(2026, 12, 23, 18, 2), 'Ieri 18:02'),
    (datetime(2026, 12, 3, 9, 0), '3 dic'), (datetime(2025, 11, 28, 9, 0), '28 nov 2025'),
    (None, '—')])
def test_data_breve_come_in_figma(quando, testo):
    assert m.data_breve(quando, ORA) == testo


@pytest.mark.parametrize('mime,testo', [
    ('application/pdf', 'PDF'), ('text/plain', 'Testo'), ('image/png', 'Immagine'),
    ('audio/mpeg', 'Audio'), ('video/mp4', 'Video'), ('text/x-python', 'Codice'),
    ('application/zip', 'Archivio'), ('inode/directory', 'Cartella'),
    ('application/vnd.oasis.opendocument.spreadsheet', 'Foglio di calcolo'),
    ('application/vnd.oasis.opendocument.presentation', 'Presentazione')])
def test_tipo_breve_come_in_figma(mime, testo):
    assert m.tipo_breve(mime) == testo


def test_recenti_cinque_senza_doppioni_ne_preferiti():
    r = []
    for x in 'abcdefa':
        r = m.aggiungi_recente(r, x, preferiti=['c'])
    assert r == ['a', 'f', 'e', 'd', 'b']


def test_etichette_seguono_il_file(tmp_path):
    casa = m.Etichette(tmp_path / 'etichette.json')
    x = tmp_path / 'x'
    x.write_text('1')
    f = Gio.File.new_for_path(str(x))
    casa.metti(f, 'Studio', True)
    casa.metti(f, 'Lavoro', True)
    assert casa.di(f) == ['Studio', 'Lavoro']
    y = Gio.File.new_for_path(str(tmp_path / 'y'))
    x.rename(tmp_path / 'y')
    casa.spostato(f, y)
    di_nuovo = m.Etichette(tmp_path / 'etichette.json')
    assert di_nuovo.di(y) == ['Studio', 'Lavoro'] and di_nuovo.di(f) == []
    di_nuovo.metti(y, 'Studio', False)
    assert [g.get_path() for g in di_nuovo.con('Lavoro')] == [str(tmp_path / 'y')]
    assert di_nuovo.con('Studio') == []
    os.unlink(tmp_path / 'y')
    assert di_nuovo.con('Lavoro') == []


def test_un_archivio_etichette_rovinato_si_mette_da_parte(tmp_path):
    (tmp_path / 'e.json').write_text('{rotto')
    m.Etichette(tmp_path / 'e.json')
    assert (tmp_path / 'e.json.rovinato').read_text() == '{rotto'


def trova(cartella, testo, **filtri):
    fuori = []
    m.cerca([Gio.File.new_for_path(str(cartella))], testo, fuori.extend, Gio.Cancellable(), **filtri)
    return sorted(i.get_name() for i in fuori)


def test_cerca(tmp_path):
    (tmp_path / 'a/b').mkdir(parents=True)
    (tmp_path / 'a/b/Relazione città.txt').write_text('dentro c’è il GATTO')
    (tmp_path / 'relazione.pdf').write_text('x')
    (tmp_path / '.relazione').write_text('x')
    os.symlink(tmp_path, tmp_path / 'a/giro')
    assert trova(tmp_path, 'relazione') == ['Relazione città.txt', 'relazione.pdf']
    assert trova(tmp_path, 'citta relaz') == ['Relazione città.txt']
    assert trova(tmp_path, 'relazione', nascosti=True) == ['.relazione', 'Relazione città.txt', 'relazione.pdf']
    assert trova(tmp_path, 'relazione', sotto=False) == ['relazione.pdf']
    assert trova(tmp_path, 'gatto', contenuto=True) == ['Relazione città.txt']
    assert trova(tmp_path, 'relazione', tipo='cartelle') == []
    os.utime(tmp_path / 'relazione.pdf', (0, 0))
    assert trova(tmp_path, 'relazione', giorni=7) == ['Relazione città.txt']


def test_cerca_salta_i_nomi_nascosti_dalla_cartella_e_le_copie(tmp_path):
    for nome in ('.hidden', 'nota segreta', 'nota~', 'nota'):
        (tmp_path / nome).write_text('nota segreta\n')
    assert trova(tmp_path, 'nota') == ['nota']
    assert trova(tmp_path, 'nota', nascosti=True) == ['nota', 'nota segreta', 'nota~']


def test_cerca_apre_solo_i_file_trovati_e_ogni_cartella_una_volta(tmp_path, monkeypatch):
    casa = tmp_path / 'casa'
    casa.mkdir()
    for n in range(300):
        (casa / f'altro {n}.txt').touch()
    (casa / 'nota.txt').touch()
    guardati, gruppi, info_di = [], [], m.info_di
    monkeypatch.setattr(m, 'info_di', lambda file, *altro: guardati.append(file.get_basename()) or info_di(file, *altro))
    m.cerca([Gio.File.new_for_path(str(p)) for p in (casa, tmp_path)], 'nota', gruppi.append, Gio.Cancellable())
    assert guardati == ['nota.txt']
    assert [i.get_name() for g in gruppi for i in g] == ['nota.txt']


def test_cerca_si_ferma_se_annullata(tmp_path):
    (tmp_path / 'nota').touch()
    fuori, annulla = [], Gio.Cancellable()
    annulla.cancel()
    m.cerca([Gio.File.new_for_path(str(tmp_path))], 'nota', fuori.extend, annulla)
    assert fuori == []


def test_catena_delle_colonne_parte_da_casa():
    casa = Gio.File.new_for_path('/home/x')
    def catena(p):
        return [f.get_path() for f in m.catena(Gio.File.new_for_path(p), casa)]
    assert catena('/home/x/a/b') == ['/home/x', '/home/x/a', '/home/x/a/b']
    assert catena('/usr/share') == ['/', '/usr', '/usr/share']
