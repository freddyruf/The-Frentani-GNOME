"""Copertine: file locali o https, al massimo 10 MB in 5 secondi, tenute in cache."""
import hashlib
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

from gi.repository import GdkPixbuf, GLib

from . import logica
from testi import _

LIMITE = 10 * 1024 * 1024
ATTESA = 5


def _scarica(url, file):
    richiesta = urllib.request.Request(url, headers={'User-Agent': _('Giradischi')})
    inizio, dati = time.monotonic(), b''
    with urllib.request.urlopen(richiesta, timeout=ATTESA) as risposta:
        if not risposta.geturl().startswith('https:'):
            return
        if not risposta.headers.get_content_type().startswith('image/'):
            return
        while pezzo := risposta.read(65536):
            dati += pezzo
            if len(dati) > LIMITE or time.monotonic() - inizio > ATTESA:
                return
    file.write_bytes(dati)


def _apri(file):
    try:
        if file.stat().st_size > LIMITE:
            return None
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file), 464, 464, True)
    except (OSError, GLib.Error):
        return None


def carica(url, pronta):
    """Chiama `pronta(url, pixbuf o None)` nel ciclo principale."""
    if not logica.copertina_ammessa(url):
        pronta(url, None)
        return
    if url.startswith('file:'):
        pronta(url, _apri(Path(unquote(urlparse(url).path))))
        return
    cartella = Path(GLib.get_user_cache_dir()) / 'frentani/copertine'
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / hashlib.sha256(url.encode()).hexdigest()

    def lavoro():
        if not file.exists():
            try:
                _scarica(url, file)
            except OSError:
                pass
        GLib.idle_add(lambda: pronta(url, _apri(file)) and False)

    threading.Thread(target=lavoro, daemon=True).start()
