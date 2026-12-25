"""Che cosa si vede in File: date, tipi, recenti, etichette, ricerca. Niente finestre."""
import json
import os
import re
import time
import unicodedata
from collections import deque
from datetime import datetime
from pathlib import Path

from gi.repository import Gio, GLib

from .operazioni import LINK
from testi import _

ATTRIBUTI = ('standard::name,standard::display-name,standard::type,standard::size,standard::icon,'
             'standard::content-type,standard::is-hidden,standard::is-backup,standard::is-symlink,'
             'standard::target-uri,standard::sort-order,time::modified,time::created,time::access,'
             'thumbnail::path,thumbnail::is-valid,access::can-write,access::can-execute,'
             'trash::orig-path,trash::deletion-date,recent::modified,mountable::can-mount,'
             'owner::user,xattr::xdg.tags')
# L'etichetta dei file scelti con «Aggiungi ai preferiti»: non si vede tra quelle colorate.
PREFERITO = _('Preferito')
MESI = _('gen feb mar apr mag giu lug ago set ott nov dic').split()
CARTELLA = Gio.FileType.DIRECTORY


dettagliate = False  # Preferenza «Date», la stessa di Nautilus.


def data_breve(quando, ora=None):
    if quando is None:
        return '—'
    if dettagliate:
        return f'{quando:%d/%m/%Y %H:%M}'
    ora = ora or datetime.now()
    giorni = (ora.date() - quando.date()).days
    if giorni in (0, 1):
        return f"{_('Oggi') if giorni == 0 else _('Ieri')} {quando:%H:%M}"
    breve = f'{quando.day} {MESI[quando.month - 1]}'
    return breve if quando.year == ora.year else f'{breve} {quando.year}'


def momento(info, chiave='time::modified'):
    if chiave == 'trash::deletion-date':
        data = info.get_deletion_date()
        return datetime.fromtimestamp(data.to_unix()) if data else None
    secondi = info.get_attribute_int64(chiave) if chiave.startswith('recent') \
        else info.get_attribute_uint64(chiave)
    return datetime.fromtimestamp(secondi) if secondi else None


GENERICI = {
    'x-office-spreadsheet': _('Foglio di calcolo'), 'x-office-presentation': _('Presentazione'),
    'x-office-document': _('Documento'), 'image-x-generic': _('Immagine'), 'audio-x-generic': _('Audio'),
    'video-x-generic': _('Video'), 'text-x-script': _('Codice'), 'package-x-generic': _('Archivio'),
    'font-x-generic': _('Carattere'), 'application-x-executable': _('Programma'),
}
TIPI = {'application/pdf': 'PDF', 'inode/directory': _('Cartella'), 'text/plain': _('Testo'),
        'application/zip': _('Archivio'), 'inode/symlink': _('Collegamento')}


def tipo_breve(mime):
    if mime in TIPI:
        return TIPI[mime]
    generico = Gio.content_type_get_generic_icon_name(mime or '') or ''
    if generico in GENERICI:
        return GENERICI[generico]
    if 'x-python' in (mime or '') or 'script' in (mime or '') or (mime or '').startswith('text/x-c'):
        return _('Codice')
    if Gio.content_type_is_a(mime or '', 'application/x-executable'):
        return _('Programma')
    return Gio.content_type_get_description(mime) if mime else _('File')


ARCHIVI = ('application/zip', 'application/x-tar', 'application/x-7z-compressed', 'application/vnd.rar',
           'application/x-rar', 'application/gzip', 'application/x-bzip2', 'application/x-xz',
           'application/zstd', 'application/x-cd-image', 'application/x-compressed-tar')


def e_archivio(mime):
    return any(Gio.content_type_is_a(mime or '', t) for t in ARCHIVI) \
        and not (mime or '').startswith('application/vnd.o')


def e_programma(info):
    mime = info.get_content_type() or ''
    return info.get_file_type() == Gio.FileType.REGULAR and Gio.content_type_can_be_executable(mime) \
        and info.get_attribute_boolean('access::can-execute')


def file_di(info):
    return info.get_attribute_object('standard::file')


def info_di(file, annulla=None, modo=Gio.FileQueryInfoFlags.NONE):
    info = file.query_info(ATTRIBUTI, modo, annulla)
    info.set_attribute_object('standard::file', file)
    return info


def aggiungi_recente(recenti, uri, preferiti=()):
    if uri in preferiti:
        return list(recenti)
    return [uri, *(r for r in recenti if r != uri)][:5]


def catena(file, casa):
    """Le cartelle da mostrare in colonna, da quella personale (o dal disco) in giù."""
    fuori = [file]
    while not fuori[0].equal(casa) and (sopra := fuori[0].get_parent()):
        fuori.insert(0, sopra)
    return fuori


# ---- segnalibri (gli stessi di GNOME) ----

def segnalibri():
    file = Path(GLib.get_user_config_dir()) / 'gtk-3.0/bookmarks'
    righe = file.read_text().splitlines() if file.exists() else []
    return [tuple((r.split(' ', 1) + [''])[:2]) for r in righe if r.strip()]


def scrivi_segnalibri(voci):
    file = Path(GLib.get_user_config_dir()) / 'gtk-3.0/bookmarks'
    file.parent.mkdir(parents=True, exist_ok=True)
    provvisorio = file.with_name('bookmarks.frentani')
    provvisorio.write_text(''.join(f'{u} {n}'.strip() + '\n' for u, n in voci))
    os.replace(provvisorio, file)


# ---- etichette ----

class Etichette:
    """Un elenco nostro dice quali file le portano; dove si può, sono anche scritte
    nel file (user.xdg.tags), così le vedono altri programmi.
    shortcut: un file spostato da un altro programma ritrova l'etichetta solo quando si
    rivede la sua cartella; serve un indice del sistema (LocalSearch) se darà fastidio."""

    def __init__(self, archivio):
        self.archivio = Path(archivio)
        self.dati = {}
        if self.archivio.exists():
            try:
                self.dati = json.loads(self.archivio.read_text())
            except ValueError:
                os.replace(self.archivio, f'{self.archivio}.rovinato')

    def _salva(self):
        self.archivio.parent.mkdir(parents=True, exist_ok=True)
        provvisorio = self.archivio.with_suffix('.tmp')
        provvisorio.write_text(json.dumps(self.dati, ensure_ascii=False, indent=1))
        os.replace(provvisorio, self.archivio)

    def di(self, file):
        return list(self.dati.get(file.get_uri(), []))

    def adotta(self, info):
        """Il file porta scritte etichette che non conosciamo: l'ha spostato o segnato un altro."""
        scritte, file = info.get_attribute_as_string('xattr::xdg.tags'), file_di(info)
        if not scritte or file.get_uri() in self.dati:
            return
        # Gio scrive le lettere accentate come \\xc3\\xa0.
        nomi = [n for n in re.sub(rb'\\x([0-9a-fA-F]{2})', lambda t: bytes([int(t[1], 16)]), scritte.encode())
                .decode('utf-8', 'replace').split(',') if n]
        for uri in [u for u, suoi in self.dati.items() if suoi == nomi]:
            if not Gio.File.new_for_uri(uri).query_exists(None):
                del self.dati[uri]
        self.dati[file.get_uri()] = nomi
        self._salva()

    def metti(self, file, nome, si):
        nomi = [n for n in self.di(file) if n != nome] + ([nome] if si else [])
        self._scrivi(file, nomi)
        self._salva()

    def _scrivi(self, file, nomi):
        if nomi:
            self.dati[file.get_uri()] = nomi
        else:
            self.dati.pop(file.get_uri(), None)
        try:
            if nomi:
                file.set_attribute_string('xattr::xdg.tags', ','.join(nomi), LINK, None)
            elif file.is_native():
                os.removexattr(file.get_path(), 'user.xdg.tags')
        except (GLib.Error, OSError):
            pass  # File system senza attributi: resta il nostro elenco.

    def spostato(self, da, a):
        vecchio, nuovo = da.get_uri(), a.get_uri()
        for uri in [u for u in self.dati if u == vecchio or u.startswith(vecchio + '/')]:
            self.dati[nuovo + uri[len(vecchio):]] = self.dati.pop(uri)
        self._salva()

    def rinomina(self, vecchia, nuova):
        """nuova None = toglila da tutti i file."""
        for uri, nomi in list(self.dati.items()):
            if vecchia in nomi:
                nomi = [nuova if n == vecchia else n for n in nomi if nuova or n != vecchia]
                self._scrivi(Gio.File.new_for_uri(uri), nomi)
        self._salva()

    def con(self, nome):
        file = [Gio.File.new_for_uri(u) for u, nomi in self.dati.items() if nome in nomi]
        return [f for f in file if f.query_exists(None)]


# ---- ricerca ----

SALTA = {'/proc', '/sys', '/dev', '/run', '/snap', '/tmp', '/var/lib/docker'}
GRUPPI = {
    'cartelle': lambda m: m == 'inode/directory',
    'documenti': lambda m: m == 'application/pdf' or m.startswith('text/') or 'document' in m
    or 'office' in m or 'spreadsheet' in m or 'presentation' in m,
    'immagini': lambda m: m.startswith('image/'), 'audio': lambda m: m.startswith('audio/'),
    'video': lambda m: m.startswith('video/'), 'archivi': e_archivio,
}


def semplice(testo):
    """Senza accenti né maiuscole: «citta» trova «Città»."""
    if testo.isascii():
        return testo.lower()
    piatto = unicodedata.normalize('NFD', testo.casefold())
    return ''.join(c for c in piatto if not unicodedata.combining(c))


def _contiene(info, parole):
    if info.get_file_type() != Gio.FileType.REGULAR or info.get_size() >= 10_000_000:
        return False
    try:
        dati = file_di(info).load_contents(None)[1]
    except GLib.Error:
        return False
    return b'\0' not in dati[:4096] and all(p in semplice(dati.decode('utf-8', 'replace')) for p in parole)


def _dentro(cartella, nascosti, annulla):
    """(nome, è una cartella, posto) di ogni voce. Sul disco legge solo i nomi e il posto è un percorso:
    aprire ogni file con Gio per saperne tutto rendeva la ricerca trenta volte più lenta."""
    if isinstance(cartella, str):
        try:
            with os.scandir(cartella) as elenco:
                voci = [(v.name, v.is_dir(follow_symlinks=False), v.path) for v in elenco]
        except OSError:
            return
        segreti = set()
        if not nascosti and any(nome == '.hidden' for nome, *_ in voci):
            try:
                segreti = set(Path(cartella, '.hidden').read_text(errors='surrogateescape').splitlines())
            except OSError:
                pass
        for nome, e_cartella, percorso in voci:
            if nascosti or not (nome[0] == '.' or nome in segreti or nome[-1] == '~' and not e_cartella):
                yield nome, e_cartella, percorso
        return
    try:
        elenco = cartella.enumerate_children('standard::name,standard::display-name,standard::type,'
                                             'standard::is-hidden,standard::is-backup', LINK, annulla)
        while info := elenco.next_file(annulla):
            if nascosti or not (info.get_is_hidden() or info.get_is_backup()):
                yield info.get_display_name(), info.get_file_type() == CARTELLA, elenco.get_child(info)
    except GLib.Error:
        return


def cerca(radici, testo, trovati, annulla, nascosti=False, sotto=True, contenuto=False,
          tipo=None, giorni=None, dal=None, al=None, massimo=5000):
    """Chiama trovati([info…]) ogni decimo di secondo. Non segue i collegamenti: niente giri a vuoto."""
    parole = semplice(testo).split()
    limite = datetime.now().timestamp() - giorni * 86400 if giorni else dal
    coda = deque(r.get_path() if r.is_native() else r for r in radici)
    quanti, gruppo, ultimo = 0, [], time.monotonic()
    # Le altre radici si cercano per conto loro: «tutto il computer» non ripassa dalla cartella personale.
    salta = SALTA.union(coda)
    while coda and quanti < massimo and not annulla.is_cancelled():
        for nome, e_cartella, posto in _dentro(coda.popleft(), nascosti, annulla):
            if sotto and e_cartella and posto not in salta:
                coda.append(posto)
            nome = semplice(nome)
            col_nome = all(p in nome for p in parole)
            if not (col_nome or contenuto):
                continue
            try:
                info = info_di(Gio.File.new_for_path(posto) if isinstance(posto, str) else posto, annulla, LINK)
            except GLib.Error:
                continue  # Sparito intanto.
            mime = info.get_content_type() or ''
            if tipo and not (GRUPPI[tipo](mime) if tipo in GRUPPI
                             else any(Gio.content_type_is_a(mime, t) for t in tipo)):
                continue
            data = info.get_attribute_uint64('time::modified')
            if (limite and data < limite) or (al and data > al) or not (col_nome or _contiene(info, parole)):
                continue
            gruppo.append(info)
        if gruppo and (not coda or time.monotonic() - ultimo > .1):
            quanti += len(gruppo)
            trovati(gruppo)
            gruppo, ultimo = [], time.monotonic()
    if gruppo and not annulla.is_cancelled():
        trovati(gruppo)
