"""Heroic: Epic (legendary), GOG, Amazon (nile) e i giochi aggiunti lì a mano."""
import json

from . import Esito, Gioco
from testi import _

FLATPAK = 'com.heroicgameslauncher.hgl'
RADICI = (('.config/heroic', ['heroic']), (f'.var/app/{FLATPAK}/config/heroic', ['flatpak', 'run', FLATPAK]))


def _json(file):
    try:
        return json.loads(file.read_text())
    except (OSError, ValueError):
        return {}


def _voci(radice):
    """(runner, id, titolo, cartella, byte)"""
    for nome, v in _json(radice / 'legendaryConfig/legendary/installed.json').items():
        if not v.get('is_dlc'):
            yield 'legendary', nome, v.get('title') or nome, v.get('install_path', ''), v.get('install_size')
    titoli = {g.get('app_name'): g.get('title') for g in _json(radice / 'store_cache/gog_library.json').get('games', [])}
    for v in _json(radice / 'gog_store/installed.json').get('installed', []):
        if not v.get('is_dlc'):
            cartella = v.get('install_path', '')
            yield 'gog', v.get('appName'), titoli.get(v.get('appName')) or cartella.rstrip('/').split('/')[-1], cartella, None
    titoli = {g.get('app_name'): g.get('title') for g in _json(radice / 'store_cache/nile_library.json').get('games', [])}
    amazon = _json(radice / 'nile_config/nile/installed.json')
    for v in amazon if isinstance(amazon, list) else []:
        cartella = v.get('path', '')
        yield 'nile', v.get('id'), titoli.get(v.get('id')) or cartella.rstrip('/').split('/')[-1], cartella, v.get('size')
    for v in _json(radice / 'sideload_apps/library.json').get('games', []):
        if v.get('is_installed'):
            yield 'sideload', v.get('app_name'), v.get('title'), v.get('folder_name', ''), None


def cerca(casa):
    esito = Esito(stato=_('non installato'))
    for dove, comando in RADICI:
        radice = casa / dove
        if not radice.is_dir():
            continue
        esito.stato = 'fatto'
        esito.osserva += [radice / 'legendaryConfig/legendary', radice / 'gog_store', radice / 'sideload_apps']
        for runner, nome, titolo, cartella, spazio in _voci(radice):
            if nome and titolo:
                esito.giochi.append(Gioco(f'heroic:{nome}', 'heroic', titolo, [*comando, f'heroic://launch/{runner}/{nome}'],
                                          cartella, spazio=spazio if isinstance(spazio, int) else None))
    esito.giochi.sort(key=lambda g: g.titolo.casefold())
    return esito
