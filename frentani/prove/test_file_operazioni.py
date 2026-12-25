"""Le operazioni sui file: la parte di File dove un errore fa perdere dati."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from gi.repository import Gio  # noqa: E402

from gestore_file import operazioni as op  # noqa: E402


def f(percorso):
    return Gio.File.new_for_path(str(percorso))


def esegui(cosa, origini, dest, **altro):
    return op.esegui(cosa, [f(o) for o in origini], f(dest), **altro)


@pytest.fixture
def casa(tmp_path):
    (tmp_path / 'da').mkdir()
    (tmp_path / 'a').mkdir()
    return tmp_path


@pytest.fixture
def altro_disco():
    with tempfile.TemporaryDirectory(dir='/dev/shm') as cartella:
        yield Path(cartella)


def test_copia_cartella_intera_con_nomi_strani(casa):
    nomi = ['con spazi', 'a\ncapo', '🎶.txt', "apice'e\"virgolette", '-rf']
    for nome in nomi:
        (casa / 'da' / nome).write_text(nome)
    os.symlink('non esiste', casa / 'da' / 'rotto')
    brutto = os.fsencode(casa / 'da') + b'/\xff\xfe'
    open(brutto, 'w').close()
    esito = esegui('copia', [casa / 'da'], casa / 'a')
    assert not esito.errori
    for nome in nomi:
        assert (casa / 'a/da' / nome).read_text() == nome
    assert os.readlink(casa / 'a/da/rotto') == 'non esiste'
    assert os.path.exists(os.fsencode(casa / 'a/da') + b'/\xff\xfe')


def test_spostare_su_un_altro_disco_toglie_l_originale_solo_alla_fine(casa, altro_disco):
    (casa / 'da/x').write_bytes(b'z' * 300000)
    esito = esegui('sposta', [casa / 'da'], altro_disco)
    assert not esito.errori
    assert (altro_disco / 'da/x').stat().st_size == 300000
    assert not (casa / 'da').exists()


def test_se_la_copia_fallisce_l_originale_resta(casa, altro_disco):
    (casa / 'da/buono').write_text('b')
    (casa / 'da/chiuso').write_text('c')
    (casa / 'da/chiuso').chmod(0)
    esito = esegui('sposta', [casa / 'da'], altro_disco)
    assert len(esito.errori) == 1
    assert (casa / 'da/chiuso').exists()
    assert (altro_disco / 'da/buono').read_text() == 'b'


def test_annullare_non_lascia_file_a_meta(casa, altro_disco):
    (casa / 'da/grande').write_bytes(b'0' * 60_000_000)
    annulla = Gio.Cancellable()
    esito = esegui('sposta', [casa / 'da/grande'], altro_disco, annulla=annulla,
                   avanza=lambda *_: annulla.cancel())
    assert esito.annullata
    assert os.listdir(altro_disco) == []
    assert (casa / 'da/grande').stat().st_size == 60_000_000


@pytest.mark.parametrize('scelta,attesi', [
    ('salta', {'x.txt': 'vecchio'}),
    ('entrambi', {'x.txt': 'vecchio', 'x (2).txt': 'nuovo'}),
    ('sostituisci', {'x.txt': 'nuovo'}),
])
def test_conflitto(casa, scelta, attesi):
    (casa / 'da/x.txt').write_text('nuovo')
    (casa / 'a/x.txt').write_text('vecchio')
    esegui('copia', [casa / 'da/x.txt'], casa / 'a', conflitto=lambda *_: (scelta, False))
    assert {p.name: p.read_text() for p in (casa / 'a').iterdir()} == attesi


def test_senza_risposta_al_conflitto_non_sostituisce(casa):
    (casa / 'da/x').write_text('nuovo')
    (casa / 'a/x').write_text('vecchio')
    esegui('sposta', [casa / 'da/x'], casa / 'a')
    assert (casa / 'a/x').read_text() == 'vecchio' and (casa / 'da/x').exists()


def test_unire_cartelle_tiene_quello_che_c_era(casa):
    (casa / 'a/da').mkdir()
    (casa / 'a/da/mio').write_text('mio')
    (casa / 'da/nuovo').write_text('n')
    esegui('sposta', [casa / 'da'], casa / 'a', conflitto=lambda *_: ('unisci', True))
    assert sorted(os.listdir(casa / 'a/da')) == ['mio', 'nuovo']
    assert not (casa / 'da').exists()


def test_spostare_unendo_non_perde_i_file_saltati(casa):
    (casa / 'a/da').mkdir()
    (casa / 'a/da/x').write_text('mio')
    (casa / 'da/x').write_text('altro')
    esegui('sposta', [casa / 'da'], casa / 'a',
           conflitto=lambda _o, _d, cartelle: ('unisci' if cartelle else 'salta', False))
    assert (casa / 'da/x').read_text() == 'altro' and (casa / 'a/da/x').read_text() == 'mio'


def test_una_cartella_non_entra_in_se_stessa(casa):
    (casa / 'da/dentro').mkdir()
    esito = esegui('sposta', [casa / 'da'], casa / 'da/dentro')
    assert 'se stessa' in esito.errori[0][1]
    assert (casa / 'da/dentro').is_dir()


def test_spazio_insufficiente_si_dice_prima(casa, monkeypatch):
    (casa / 'da/x').write_bytes(b'1' * 5000)
    monkeypatch.setattr(op, 'spazio', lambda _d: (100, 'ext4'))
    esito = esegui('copia', [casa / 'da/x'], casa / 'a')
    assert 'Mancano' in esito.errori[0][1] and not os.listdir(casa / 'a')


def test_su_fat_un_file_oltre_4_gb_si_ferma_prima(casa, monkeypatch):
    with open(casa / 'da/x', 'wb') as grande:
        grande.truncate(5 * 1000**3)
    monkeypatch.setattr(op, 'spazio', lambda _d: (10**13, 'msdos'))
    assert '4 GB' in esegui('copia', [casa / 'da/x'], casa / 'a').errori[0][1]


def test_copiare_nella_stessa_cartella_duplica(casa):
    (casa / 'da/x.tar.gz').write_text('1')
    esegui('copia', [casa / 'da/x.tar.gz'], casa / 'da')
    assert (casa / 'da/x (2).tar.gz').read_text() == '1'


@pytest.mark.parametrize('nome,ok', [('', False), ('a/b', False), ('.', False), ('..', False),
                                     ('.nascosto', True), ('à é', True)])
def test_nome_valido(nome, ok):
    assert (op.errore_nome(nome) is None) is ok


def test_rinomina_in_serie():
    nomi = ['a.jpg', 'b.jpg']
    assert op.nomi_nuovi(nomi, 'Foto [n]') == ['Foto 1.jpg', 'Foto 2.jpg']
    assert op.nomi_nuovi(nomi, '[nome] x') == ['a x.jpg', 'b x.jpg']
    assert op.nomi_nuovi(['zia zia.txt'], None, 'zia', 'zio') == ['zio zio.txt']


def test_rinomina_in_serie_non_scambia_i_file(casa):
    (casa / 'da/1').write_text('uno')
    (casa / 'da/2').write_text('due')
    esito = op.rinomina([f(casa / 'da/1'), f(casa / 'da/2')], ['2', '1'])
    assert not esito.errori
    assert (casa / 'da/2').read_text() == 'uno' and (casa / 'da/1').read_text() == 'due'


def test_rinominare_non_copre_un_altro_file(casa):
    (casa / 'da/1').write_text('uno')
    (casa / 'da/2').write_text('due')
    assert op.rinomina([f(casa / 'da/1')], ['2']).errori
    assert (casa / 'da/1').read_text() == 'uno' and (casa / 'da/2').read_text() == 'due'


def test_annulla_e_ripeti(casa):
    storia = op.Storia()
    (casa / 'da/x').write_text('1')
    storia.fatta('Spostamento', esegui('sposta', [casa / 'da/x'], casa / 'a').passi)
    assert storia.annulla()[0] == 'Spostamento'
    assert (casa / 'da/x').exists() and not (casa / 'a/x').exists()
    storia.ripeti()
    assert (casa / 'a/x').exists() and not (casa / 'da/x').exists()


def test_archivio_con_percorsi_fuori_cartella_resta_dentro(casa):
    import zipfile
    with zipfile.ZipFile(casa / 'x.zip', 'w') as z:
        z.writestr('../../fuori', 'male')
        z.writestr(str(casa / 'assoluto'), 'male')
    op.estrai(f(casa / 'x.zip'), f(casa / 'a'))
    assert sorted(os.listdir(casa)) == ['a', 'da', 'x.zip']
    assert os.listdir(casa / 'a') == ['x']


def test_comprimi_ed_estrai(casa):
    (casa / 'da/x').write_text('ciao')
    (casa / 'da/-y').write_text('trattino')
    for tipo in ('zip', 'tar.xz', '7z'):
        fatto = op.comprimi([f(casa / 'da/x'), f(casa / 'da/-y')], f(casa / 'a'), 'pacco', tipo)
        assert not fatto.errori, fatto.errori
        meta = casa / f'fuori-{tipo}'
        meta.mkdir()
        esito = op.estrai(f(casa / f'a/pacco.{tipo}'), f(meta))
        assert not esito.errori, esito.errori
        assert (meta / 'pacco/x').read_text() == 'ciao'
        assert (meta / 'pacco/-y').read_text() == 'trattino'


def test_archivio_con_password(casa):
    (casa / 'da/x').write_text('segreto')
    op.comprimi([f(casa / 'da/x')], f(casa / 'a'), 'p', 'zip', 'giusta')
    sbagliata = op.estrai(f(casa / 'a/p.zip'), f(casa), 'no')
    assert sbagliata.password and sorted(os.listdir(casa)) == ['a', 'da']
    assert not op.estrai(f(casa / 'a/p.zip'), f(casa), 'giusta').errori
    assert (casa / 'p/x').read_text() == 'segreto'


def test_cestino_e_ripristino_in_una_sessione_isolata(tmp_path):
    """Il cestino vero passa da un servizio: qui gira con una casa tutta sua."""
    prova = tmp_path / 'prova.py'
    prova.write_text(f'''
import sys, os
sys.path.insert(0, {str(Path(op.__file__).parents[1])!r})
from gi.repository import Gio
from gestore_file import operazioni as op
x = os.environ['HOME'] + '/sotto/x'
os.makedirs(os.path.dirname(x)); open(x, 'w').write('1')
s = op.Storia()
e = op.cestina([Gio.File.new_for_path(x)])
assert not e.errori, e.errori
s.fatta('Cestino', e.passi)
assert not os.path.exists(x)
os.rmdir(os.path.dirname(x))
print(s.annulla())
assert open(x).read() == '1'
print('BENE')
''')
    casa = tmp_path / 'casa'
    casa.mkdir()
    corsa = tmp_path / 'run'
    corsa.mkdir(mode=0o700)
    env = dict(os.environ, HOME=str(casa), XDG_DATA_HOME=str(casa / '.local/share'),
               XDG_RUNTIME_DIR=str(corsa), GVFS_DISABLE_FUSE='1', GIO_USE_VFS='gvfs')
    fatto = subprocess.run(['dbus-run-session', '--', sys.executable, str(prova)], env=env,
                           capture_output=True, text=True, timeout=30)
    assert 'BENE' in fatto.stdout, fatto.stdout + fatto.stderr
