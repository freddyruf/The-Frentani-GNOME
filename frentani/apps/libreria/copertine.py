"""Copertine: la mia, quella già sul computer, SteamGridDB, IGDB. Senza chiavi non parte nessuna richiesta.

SteamGridDB API v2: https://www.steamgriddb.com/api/v2 (Authorization: Bearer).
IGDB v4: https://api-docs.igdb.com, gettone di Twitch, 4 richieste al secondo, uso non commerciale."""
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

import gi

gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf, GLib  # noqa: E402
from testi import _  # noqa: E402

CACHE = Path(GLib.get_user_cache_dir()) / 'la-mia-libreria'
SITI = {'cdn2.steamgriddb.com', 'images.igdb.com'}
LIMITE = 10 * 1024 * 1024
ATTESA = 10
apri = urllib.request.urlopen
_gettone = {}


class SenzaChiave(Exception):
    pass


class ChiaveErrata(Exception):
    pass


class SenzaRete(Exception):
    pass


class NonTrovata(Exception):
    pass


def _file(gioco, cosa=''):
    return CACHE / 'copertine' / hashlib.sha1((gioco.id + cosa).encode()).hexdigest()


def sul_computer(gioco):
    """Il percorso della copertina, '' se serve quella di ripiego."""
    return next((str(f) for f in (gioco.copertina_mia, gioco.copertina, _file(gioco)) if f and Path(f).is_file()), '')


def _chiedi(url, testate=None, corpo=None):
    richiesta = urllib.request.Request(url, corpo, {'User-Agent': 'LaMiaLibreria', 'Accept': '*/*', **(testate or {})})
    inizio, dati = time.monotonic(), b''
    try:
        with apri(richiesta, timeout=ATTESA) as risposta:
            if not risposta.geturl().startswith('https:'):
                raise NonTrovata(url)
            while pezzo := risposta.read(65536):
                dati += pezzo
                if len(dati) > LIMITE or time.monotonic() - inizio > 3 * ATTESA:
                    raise NonTrovata(_('troppo grande'))
    except urllib.error.HTTPError as errore:
        raise {401: ChiaveErrata, 403: ChiaveErrata, 400: ChiaveErrata if 'oauth2' in url else NonTrovata,
               404: NonTrovata}.get(errore.code, SenzaRete)(f'{errore.code}') from errore
    except OSError as errore:  # URLError e TimeoutError sono OSError.
        raise SenzaRete(str(errore)) from errore
    return dati


def _json(*cose):
    try:
        return json.loads(_chiedi(*cose))
    except ValueError as errore:
        raise NonTrovata(_('risposta illeggibile')) from errore


def _steamgriddb(gioco, chiave):
    base, testate = 'https://www.steamgriddb.com/api/v2', {'Authorization': f'Bearer {chiave}'}
    if gioco.id.startswith('steam:'):
        dove = f'steam/{gioco.id[6:]}'
    else:
        trovati = _json(f'{base}/search/autocomplete/{quote(gioco.titolo, safe="")}', testate).get('data') or []
        if not trovati:
            return []
        dove = f'game/{int(trovati[0]["id"])}'
    filtri = urlencode({'dimensions': '600x900', 'types': 'static', 'nsfw': 'false', 'humor': 'false'})
    return [v['url'] for v in _json(f'{base}/grids/{dove}?{filtri}', testate).get('data') or [] if v.get('url')]


def _igdb(gioco, chiavi):
    chi, segreto = chiavi['igdb-id'], chiavi['igdb-segreto']
    if _gettone.get('chi') != (chi, segreto) or _gettone['scade'] < time.time():
        g = _json('https://id.twitch.tv/oauth2/token', {}, urlencode(
            {'client_id': chi, 'client_secret': segreto, 'grant_type': 'client_credentials'}).encode())
        _gettone.update(chi=(chi, segreto), gettone=g['access_token'], scade=time.time() + g.get('expires_in', 0) - 60)
    titolo = ''.join(x for x in gioco.titolo if x not in '"\\;' and x.isprintable())
    return _json('https://api.igdb.com/v4/games', {'Client-ID': chi, 'Authorization': f'Bearer {_gettone["gettone"]}'},
                 f'search "{titolo}"; fields name,summary,cover.image_id; limit 4;'.encode())


def ha_igdb(chiavi):
    return bool(chiavi.get('igdb-id') and chiavi.get('igdb-segreto'))


def varianti(gioco, chiavi, bastano=3):
    """Gli indirizzi delle copertine possibili, la migliore per prima. IGDB si chiede solo se ne mancano."""
    if not chiavi.get('steamgriddb') and not ha_igdb(chiavi):
        raise SenzaChiave
    esito, guasto = [], None
    if chiavi.get('steamgriddb'):
        try:
            esito = _steamgriddb(gioco, chiavi['steamgriddb'])
        except NonTrovata:
            pass
        except (SenzaRete, ChiaveErrata) as errore:
            guasto = errore
    if len(esito) < bastano and ha_igdb(chiavi):
        try:
            esito += [f'https://images.igdb.com/igdb/image/upload/t_cover_big_2x/{v["cover"]["image_id"]}.jpg'
                      for v in _igdb(gioco, chiavi) if v.get('cover')]
        except (NonTrovata, SenzaRete, ChiaveErrata) as errore:
            guasto = guasto or errore
    if not esito:
        raise guasto or NonTrovata(gioco.titolo)
    return esito


def descrizione(gioco, chiavi):
    if not ha_igdb(chiavi):
        return ''
    try:
        return next((v['summary'] for v in _igdb(gioco, chiavi) if v.get('summary')), '')
    except (NonTrovata, SenzaRete, ChiaveErrata):
        return ''


def _immagine(dati, file, lato=1800):
    """Controlla che sia davvero un'immagine e la salva, non più grande del necessario."""
    try:
        carica = GdkPixbuf.PixbufLoader()
        carica.write(dati)
        carica.close()
        p = carica.get_pixbuf()
        larga, alta = p.get_width(), p.get_height()
        if max(larga, alta) > lato:
            parte = lato / max(larga, alta)
            p = p.scale_simple(round(larga * parte), round(alta * parte), GdkPixbuf.InterpType.BILINEAR)
        file.parent.mkdir(parents=True, exist_ok=True)
        prima = file.with_suffix('.parte')
        p.savev(str(prima), 'png', [], [])
        prima.replace(file)
    except (GLib.Error, AttributeError) as errore:
        raise NonTrovata(_('non è un’immagine')) from errore
    return str(file)


def prendi(url, gioco, cosa=''):
    if urlparse(url).scheme != 'https' or urlparse(url).hostname not in SITI:
        raise NonTrovata(url)
    return _immagine(_chiedi(url), _file(gioco, cosa))


def scarica(gioco, chiavi):
    return prendi(varianti(gioco, chiavi, 1)[0], gioco)


def importa(file, gioco, cartella):
    """Copia un'immagine scelta dall'utente tra i dati della Libreria."""
    try:
        dati = Path(file).read_bytes()
    except OSError as errore:
        raise NonTrovata(str(errore)) from errore
    # Un nome nuovo ogni volta: quella di prima può essere ancora disegnata.
    segno = hashlib.sha1(gioco.id.encode() + dati).hexdigest()
    return _immagine(dati, Path(cartella) / f'{segno}.png')
