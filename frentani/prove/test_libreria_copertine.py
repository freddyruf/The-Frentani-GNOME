"""Copertine: nessuna richiesta di rete, le risposte sono finte."""
import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest
from finta_casa import immagine

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria import copertine as c  # noqa: E402
from libreria.sorgenti import Gioco  # noqa: E402

CIMA = Gioco('steam:10', 'steam', 'Cima', ['steam', 'steam://rungameid/10'])
MIO = Gioco('mano:1', 'mano', 'Città/Uno', ['x'])
CHIAVI = {'steamgriddb': 'segreta-1', 'igdb-id': 'io', 'igdb-segreto': 'segreta-2'}


class Rete:
    """Risponde solo a quello che la prova prevede."""

    def __init__(self, tmp, **risposte):
        immagine(tmp / 'rete.png')
        self.immagine, self.risposte, self.chieste = (tmp / 'rete.png').read_bytes(), risposte, []

    def __call__(self, richiesta, timeout=None):
        self.chieste.append(richiesta)
        for pezzo, risposta in self.risposte.items():
            if pezzo in richiesta.full_url:
                if isinstance(risposta, Exception):
                    raise risposta
                corpo = self.immagine if risposta == 'immagine' else json.dumps(risposta).encode()
                esito = io.BytesIO(corpo)
                esito.geturl = lambda: richiesta.full_url
                return esito
        raise AssertionError(f'richiesta non prevista: {richiesta.full_url}')


@pytest.fixture
def rete(tmp_path, monkeypatch):
    def prepara(**risposte):
        finta = Rete(tmp_path, **risposte)
        monkeypatch.setattr(c, 'apri', finta)
        return finta
    monkeypatch.setattr(c, 'CACHE', tmp_path / 'cache')
    return prepara


def errore(codice):
    return urllib.error.HTTPError('https://x', codice, '', {}, None)


def test_prima_la_mia_poi_quella_sul_computer_senza_rete(tmp_path, rete):
    finta = rete()
    for nome in ('mia.png', 'steam.png'):
        immagine(tmp_path / nome)
    g = Gioco('steam:10', 'steam', 'Cima', ['x'], copertina=str(tmp_path / 'steam.png'), copertina_mia=str(tmp_path / 'mia.png'))
    assert c.sul_computer(g).endswith('mia.png')
    (tmp_path / 'mia.png').unlink()
    assert c.sul_computer(g).endswith('steam.png')
    assert finta.chieste == []


def test_senza_chiavi_non_chiede_niente(rete):
    finta = rete()
    with pytest.raises(c.SenzaChiave):
        c.scarica(CIMA, {})
    assert finta.chieste == []


def test_steamgriddb_per_appid_e_cache(rete):
    finta = rete(grids={'success': True, 'data': [{'url': 'https://cdn2.steamgriddb.com/grid/a.png', 'thumb': 't'}]}, cdn2='immagine')
    file = c.scarica(CIMA, CHIAVI)
    assert Path(file).is_file() and c.sul_computer(CIMA) == file
    assert '/grids/steam/10?' in finta.chieste[0].full_url and 'dimensions=600x900' in finta.chieste[0].full_url
    assert finta.chieste[0].get_header('Authorization') == 'Bearer segreta-1'
    # La chiave non va a chi tiene le immagini.
    assert finta.chieste[1].get_header('Authorization') is None


def test_steamgriddb_per_nome(rete):
    finta = rete(autocomplete={'success': True, 'data': [{'id': 7, 'name': 'Città Uno'}]},
                 grids={'success': True, 'data': [{'url': 'https://cdn2.steamgriddb.com/grid/a.png'}]}, cdn2='immagine')
    assert c.scarica(MIO, {'steamgriddb': 'k'})
    assert finta.chieste[0].full_url.endswith('/search/autocomplete/Citt%C3%A0%2FUno') and '/grids/game/7?' in finta.chieste[1].full_url


def test_poi_igdb_con_descrizione(rete):
    finta = rete(grids={'success': True, 'data': []}, oauth2={'access_token': 'gettone', 'expires_in': 99},
                 games=[{'name': 'Cima', 'cover': {'image_id': 'co1'}, 'summary': 'Una montagna.'}], images='immagine')
    assert c.scarica(CIMA, CHIAVI)
    assert finta.chieste[2].get_header('Client-id') == 'io' and b'search "Cima"' in finta.chieste[2].data
    assert 'segreta-2' not in finta.chieste[1].full_url  # va nel corpo, non nell'indirizzo
    assert c.descrizione(CIMA, CHIAVI) == 'Una montagna.'


def test_un_titolo_non_puo_cambiare_la_domanda(rete):
    finta = rete(oauth2={'access_token': 'g', 'expires_in': 99}, games=[])
    with pytest.raises(c.NonTrovata):
        c.scarica(Gioco('mano:2', 'mano', 'A"; fields *; \\', ['x']), {'igdb-id': 'io', 'igdb-segreto': 's'})
    assert finta.chieste[1].data.count(b'"') == 2


@pytest.mark.parametrize('guasto, atteso', [
    (errore(401), c.ChiaveErrata), (errore(403), c.ChiaveErrata), (errore(404), c.NonTrovata), (errore(500), c.SenzaRete),
    (urllib.error.URLError('giù'), c.SenzaRete), (TimeoutError(), c.SenzaRete)])
def test_errori_della_rete(rete, guasto, atteso):
    rete(grids=guasto)
    with pytest.raises(atteso):
        c.scarica(CIMA, {'steamgriddb': 'k'})


def test_niente_immagini_da_altri_siti_ne_file_che_non_lo_sono(rete):
    rete(grids={'success': True, 'data': [{'url': 'https://altrove.example/a.png'}]})
    with pytest.raises(c.NonTrovata):
        c.scarica(CIMA, {'steamgriddb': 'k'})
    rete(grids={'success': True, 'data': [{'url': 'https://cdn2.steamgriddb.com/a.png'}]}, cdn2={'non': 'immagine'})
    with pytest.raises(c.NonTrovata):
        c.scarica(CIMA, {'steamgriddb': 'k'})


def test_copertina_da_un_file_mio(tmp_path):
    immagine(tmp_path / 'grande.png', larga=3000, alta=2000)
    file = c.importa(tmp_path / 'grande.png', CIMA, tmp_path / 'dati')
    from PIL import Image
    assert max(Image.open(file).size) <= 1800 and Path(file).parent == tmp_path / 'dati'
    (tmp_path / 'finta.png').write_text('testo')
    with pytest.raises(c.NonTrovata):
        c.importa(tmp_path / 'finta.png', CIMA, tmp_path / 'dati')


def test_portachiavi_che_manca():
    """Senza bus non c'è portachiavi: si va avanti senza chiavi, e salvare dice perché non riesce."""
    import os
    import subprocess
    fatto = subprocess.run([sys.executable, '-c', 'from libreria import portachiavi as p; print(p.leggi(), bool(p.scrivi({"steamgriddb": "x"})))'],
                           env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS='unix:path=/non/esiste', PYTHONPATH=str(Path(__file__).resolve().parents[1] / 'apps')),
                           capture_output=True, text=True, check=False)
    assert fatto.stdout == '{} True\n', fatto.stderr
