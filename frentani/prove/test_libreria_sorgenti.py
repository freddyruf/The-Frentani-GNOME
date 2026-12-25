"""Dove la Libreria trova i giochi: solo cartelle finte."""
import sys
from pathlib import Path

import finta_casa as finta
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria import sorgenti  # noqa: E402
from libreria.sorgenti import cartelle, heroic, lutris, steam, vdf  # noqa: E402


def test_vdf_con_virgolette_e_annidati():
    assert vdf.testo('"A"\n{ "Path" "C:\\\\x \\"y\\"" // nota\n "b" { "c" "1" } }') == {'a': {'path': 'C:\\x "y"', 'b': {'c': '1'}}}
    assert vdf.testo('') == {} and vdf.testo('"rotto" {') == {'rotto': {}}


def test_steam_solo_giochi_completi(tmp_path):
    finta.steam(tmp_path)
    e = steam.cerca(tmp_path)
    assert [g.titolo for g in e.giochi] == ['Cima', 'Passeggiata']
    cima = e.giochi[0]
    assert (cima.id, cima.comando, cima.sviluppatore) == ('steam:10', ['steam', 'steam://rungameid/10'], 'Studio Uno')
    assert (cima.minuti, cima.ultima, cima.spazio) == (863, 1797771521, 12762096851)
    assert cima.cartella.endswith('/steamapps/common/Cima') and cima.copertina.endswith('10/library_600x900.jpg')
    assert e.giochi[1].copertina.endswith('library_capsule.jpg')
    assert e.in_arrivo == [('In arrivo', .63)]


def test_steam_doppioni_e_flatpak(tmp_path):
    finta.steam(tmp_path)
    altra = tmp_path / '.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps'
    finta.manifesto(altra, 10, 'Cima')
    finta.manifesto(altra, 80, 'Solo Flatpak')
    e = steam.cerca(tmp_path)
    assert [g.id for g in e.giochi].count('steam:10') == 1
    # Due Steam: ognuno avvia i suoi.
    assert next(g for g in e.giochi if g.id == 'steam:80').comando[:3] == ['flatpak', 'run', 'com.valvesoftware.Steam']


def test_steam_disco_staccato(tmp_path):
    disco = tmp_path / 'disco'
    finta.steam(tmp_path, disco)
    assert 'steam:30' in [g.id for g in steam.cerca(tmp_path).giochi]
    disco.rename(tmp_path / 'altrove')
    e = steam.cerca(tmp_path)
    assert 'steam:30' not in [g.id for g in e.giochi] and e.scollegati == {'steam:30'}


def test_steam_che_non_c_e(tmp_path):
    assert steam.cerca(tmp_path).stato == 'non installato'


def test_steam_con_schede_illeggibili_non_si_ferma(tmp_path):
    radice = finta.steam(tmp_path)
    for f in (radice / 'appcache/appinfo').iterdir():
        f.write_bytes(f.read_bytes()[:90])
    # Senza il tipo decide il nome: Proton e il runtime restano fuori.
    assert [g.titolo for g in steam.cerca(tmp_path).giochi] == ['Cima', 'Passeggiata', 'Sfondi vivi']


def test_lutris_senza_installatori(tmp_path):
    finta.lutris(tmp_path)
    e = lutris.cerca(tmp_path)
    assert [g.titolo for g in e.giochi] == ['Cima', 'Vecchia Gloria']
    g = e.giochi[1]
    assert (g.id, g.comando, g.minuti) == ('lutris:2', ['lutris', 'lutris:rungameid/2'], 150)
    assert e.giochi[0].doppione == 'steam:10'


def test_heroic(tmp_path):
    assert heroic.cerca(tmp_path).stato == 'non installato'
    finta.heroic(tmp_path)
    e = heroic.cerca(tmp_path)
    assert [(g.id, g.titolo, g.comando[-1]) for g in e.giochi] == [
        ('heroic:777', 'Il Castello', 'heroic://launch/gog/777'), ('heroic:Quaglia', 'Quaglia', 'heroic://launch/legendary/Quaglia')]


def test_cartelle_personali(tmp_path):
    e = cartelle.cerca(tmp_path, [str(finta.cartelle(tmp_path))])
    assert [(g.titolo, Path(g.comando[0]).name) for g in e.giochi] == [
        ('Isola', 'avvia.sh'), ('Torre', 'torre.x86_64'), ('Volpe', 'Volpe.AppImage')]


def test_trova_mette_insieme_e_toglie_i_doppioni(tmp_path):
    finta.steam(tmp_path)
    finta.lutris(tmp_path)
    esiti = sorgenti.trova(['steam', 'lutris', 'heroic'], tmp_path)
    assert {n: e.stato for n, e in esiti.items()} == {'steam': 'fatto', 'lutris': 'fatto', 'heroic': 'non installato'}
    ids = [g.id for e in esiti.values() for g in e.giochi]
    assert ids == ['steam:10', 'steam:20', 'lutris:2']


def test_una_sorgente_rotta_non_ferma_le_altre(tmp_path, monkeypatch):
    finta.steam(tmp_path)
    (tmp_path / '.local/share/lutris').mkdir(parents=True)
    (tmp_path / '.local/share/lutris/pga.db').write_text('non sono un database')
    esiti = sorgenti.trova(['steam', 'lutris'], tmp_path)
    assert esiti['lutris'].stato == 'errore' and len(esiti['steam'].giochi) == 2


@pytest.mark.parametrize('nome, installa', [('setup.exe', True), ('Setup_x64.exe', True), ('unins000.exe', True), ('install.sh', True),
                                            ('gioco-installer.exe', True), ('gloria.exe', False), ('avvia.sh', False)])
def test_programmi_di_installazione(nome, installa):
    assert sorgenti.installatore(f'/x/{nome}') == installa
