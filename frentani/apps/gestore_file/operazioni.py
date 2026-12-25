"""Copiare, spostare, rinominare, cestinare, comprimere: tutto sincrono, da
chiamare in un thread. Niente comandi di shell: solo Gio e gnome-autoar."""
import re
import threading
import time
from dataclasses import dataclass, field

import gi

gi.require_version('GnomeAutoar', '0.1')
from gi.repository import GLib, Gdk, Gio, GnomeAutoar  # noqa: E402
from testi import _  # noqa: E402

LINK = Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS
CARTELLA = Gio.FileType.DIRECTORY
COPIA = Gio.FileCopyFlags.NOFOLLOW_SYMLINKS | Gio.FileCopyFlags.ALL_METADATA
FAT = ('msdos', 'vfat', 'fat')
LIMITE_FAT = 2**32 - 1


@dataclass
class Esito:
    # Ogni passo: ('creato', file) oppure ('spostato', da, a) oppure ('cestinato', file, ora).
    passi: list = field(default_factory=list)
    errori: list = field(default_factory=list)
    annullata: bool = False
    password: bool = False
    saltati: int = 0


def nome(file):
    try:
        return file.query_info('standard::display-name', LINK, None).get_display_name()
    except GLib.Error:
        return GLib.filename_display_name(file.get_basename() or file.get_uri())


def spiega(errore):
    """Il motivo in parole semplici, senza sigle tecniche."""
    codici = Gio.IOErrorEnum
    for codice, testo in ((codici.PERMISSION_DENIED, _('Non hai i permessi per farlo.')),
                          (codici.NO_SPACE, _('Lo spazio sul disco è finito.')),
                          (codici.READ_ONLY, _('Il disco è di sola lettura.')),
                          (codici.NOT_FOUND, _('Non esiste più.')),
                          (codici.EXISTS, _('Esiste già un elemento con questo nome.'))):
        if errore.matches(Gio.io_error_quark(), codice):
            return testo
    return errore.message


def errore_nome(testo):
    if not testo:
        return _('Scrivi un nome.')
    if '/' in testo:
        return _('Il nome non può contenere «/».')
    if testo in ('.', '..'):
        return _('«{}» è un nome riservato.').format(testo)
    if len(testo.encode()) > 255:
        return _('Il nome è troppo lungo.')
    return None


def dividi(testo):
    """('x', '.tar.gz'): il punto iniziale dei file nascosti non conta."""
    trovato = re.match(r'(.+?)((?:\.tar)?\.[^.\s]{1,10})$', testo)
    return trovato.groups() if trovato else (testo, '')


def libero(file):
    """Il primo nome non occupato: «Relazione (2).pdf»."""
    if not file.query_exists(None):
        return file
    grezzo = GLib.filename_display_name(file.get_basename())
    base, coda = dividi(grezzo)
    if file.query_file_type(LINK, None) == CARTELLA:
        base, coda = grezzo, ''
    n = 2
    trovato = re.match(r'(.+) \((\d+)\)$', base)
    if trovato:
        base, n = trovato[1], int(trovato[2]) + 1
    while True:
        prova = file.get_parent().get_child(f'{base} ({n}){coda}')
        if not prova.query_exists(None):
            return prova
        n += 1


def figli(cartella, annulla=None, attributi='standard::name,standard::type,standard::size'):
    elenco = cartella.enumerate_children(attributi, LINK, annulla)
    try:
        while info := elenco.next_file(annulla):
            yield elenco.get_child(info), info
    finally:
        elenco.close(None)


def misura(file, annulla=None):
    """(byte, elementi, file più grande) di tutto l'albero."""
    info = file.query_info('standard::type,standard::size', LINK, annulla)
    if info.get_file_type() != CARTELLA:
        return info.get_size(), 1, info.get_size()
    byte, quanti, massimo = 0, 1, 0
    try:
        for figlio, _info in figli(file, annulla):
            b, q, m = misura(figlio, annulla)
            byte, quanti, massimo = byte + b, quanti + q, max(massimo, m)
    except GLib.Error as errore:
        if errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
            raise
    return byte, quanti, massimo


def spazio(cartella):
    """(byte liberi o None, tipo di file system)"""
    try:
        info = cartella.query_filesystem_info('filesystem::free,filesystem::type', None)
    except GLib.Error:
        return None, ''
    liberi = info.get_attribute_uint64('filesystem::free') \
        if info.has_attribute('filesystem::free') else None
    return liberi, info.get_attribute_string('filesystem::type') or ''


def azione_preferita(file, dest):
    """Cosa proporre mentre si trascina: spostare sullo stesso disco, copiare altrimenti.
    Senza proposta Wayland copia sempre; Ctrl e Maiusc continuano a decidere."""
    try:
        if file and dest and _disco(file[0]) == _disco(dest):
            return Gdk.DragAction.MOVE
    except GLib.Error:
        pass
    return Gdk.DragAction.COPY


def _disco(file):
    return file.query_info('id::filesystem', LINK, None).get_attribute_string('id::filesystem')


def _misura_leggibile(byte):
    return GLib.format_size(byte)


class _Lavoro:
    def __init__(self, sposta, conflitto, avanza, annulla, pausa, sbaglio=None):
        self.sposta = sposta
        self.sbaglio = sbaglio
        self.chiedi = conflitto
        self.avanza = avanza or (lambda *_: None)
        self.annulla = annulla or Gio.Cancellable()
        self.pausa = pausa
        self.esito = Esito()
        self.sempre = {}
        self.fatti = self.totale = 0

    def _passo(self, ora, _totale, *_):
        self.avanza(self.fatti + ora, self.totale)
        if self.pausa:
            self.pausa.wait()

    def _decidi(self, origine, dest, cartelle):
        if cartelle in self.sempre:
            return self.sempre[cartelle]
        scelta, tutti = self.chiedi(origine, dest, cartelle) if self.chiedi else ('salta', False)
        if tutti:
            self.sempre[cartelle] = scelta
        return scelta

    def trasferisci(self, origine, dest, radice=True):
        """True se l'originale è arrivato tutto a destinazione."""
        self.annulla.set_error_if_cancelled()
        info = origine.query_info('standard::type,standard::size', LINK, self.annulla)
        cartella = info.get_file_type() == CARTELLA
        rimpiazza = False
        if dest.query_exists(None) or dest.query_file_type(LINK, None) == Gio.FileType.SYMBOLIC_LINK:
            if origine.equal(dest):
                if self.sposta:
                    return False
                dest = libero(dest)
            else:
                entrambe = cartella and dest.query_file_type(LINK, None) == CARTELLA
                scelta = self._decidi(origine, dest, entrambe)
                if scelta == 'annulla':
                    self.annulla.cancel()
                    self.annulla.set_error_if_cancelled()
                if scelta == 'salta' or (scelta == 'sostituisci' and origine.has_prefix(dest)):
                    self.esito.saltati += 1
                    return False
                if scelta == 'entrambi':
                    dest = libero(dest)
                elif entrambe and scelta == 'unisci':
                    return self._albero(origine, dest, nuova=False)
                else:
                    rimpiazza = True
        if rimpiazza:
            # Quello di prima va nel cestino: "Sostituisci" si può ancora rimediare.
            try:
                dest.trash(None)
                rimpiazza = False
            except GLib.Error:
                if dest.query_file_type(LINK, None) == CARTELLA:
                    raise
        if self.sposta:
            try:
                modo = COPIA | Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE
                if rimpiazza:
                    modo |= Gio.FileCopyFlags.OVERWRITE
                origine.move(dest, modo, self.annulla, None)
                self.esito.passi.append(('spostato', origine, dest))
                self.fatti += info.get_size()
                return True
            except GLib.Error as errore:
                if not any(errore.matches(Gio.io_error_quark(), c) for c in (
                        Gio.IOErrorEnum.NOT_SUPPORTED, Gio.IOErrorEnum.WOULD_RECURSE)):
                    raise
        if cartella:
            return self._albero(origine, dest, nuova=True, radice=radice)
        self._file(origine, dest, info.get_size(), rimpiazza)
        if self.sposta:
            origine.delete(self.annulla)
            self.esito.passi.append(('spostato', origine, dest))
        elif radice:
            self.esito.passi.append(('creato', dest))
        return True

    def _albero(self, origine, dest, nuova, radice=True):
        if nuova:
            dest.make_directory(self.annulla)
            if radice and not self.sposta:
                self.esito.passi.append(('creato', dest))
        tutto = True
        for figlio, _info in list(figli(origine, self.annulla)):
            # Dentro una cartella nuova basta annullare quella; unendo, ogni pezzo.
            tutto &= self.tenta(figlio, dest.get_child(figlio.get_basename()),
                                radice=not nuova)
        try:
            if nuova:
                origine.copy_attributes(dest, Gio.FileCopyFlags.ALL_METADATA, None)
        except GLib.Error:
            pass  # exFAT e simili non hanno permessi: il contenuto è a posto.
        if self.sposta and tutto:
            origine.delete(self.annulla)
        return tutto

    def _file(self, origine, dest, grande, rimpiazza):
        """Prima un file provvisorio, poi il nome vero: a metà non resta niente."""
        provvisorio = dest.get_parent().get_child(f'.frentani-{GLib.uuid_string_random()}')
        try:
            origine.copy(provvisorio, COPIA, self.annulla, self._passo)
            copiato = provvisorio.query_info('standard::type,standard::size', LINK, None)
            if copiato.get_file_type() == Gio.FileType.REGULAR and copiato.get_size() != \
                    origine.query_info('standard::size', LINK, None).get_size():
                raise GLib.Error.new_literal(Gio.io_error_quark(), _('La copia non è completa.'),
                                             Gio.IOErrorEnum.PARTIAL_INPUT)
            modo = COPIA | (Gio.FileCopyFlags.OVERWRITE if rimpiazza else Gio.FileCopyFlags.NONE)
            provvisorio.move(dest, modo, None, None)
        except GLib.Error:
            try:
                provvisorio.delete(None)
            except GLib.Error:
                pass
            raise
        self.fatti += grande
        self._passo(0, 0)

    def tenta(self, origine, dest, radice=True):
        while True:
            try:
                return self.trasferisci(origine, dest, radice)
            except GLib.Error as errore:
                if errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                    raise
                scelta, tutti = self.sbaglio(origine, spiega(errore)) if self.sbaglio else ('salta', True)
                if tutti:
                    self.sbaglio = None
                if scelta == 'annulla':
                    self.annulla.cancel()
                    self.annulla.set_error_if_cancelled()
                if scelta == 'salta':
                    self.esito.errori.append((origine, spiega(errore)))
                    return False


def _controlla(origini, dest, sposta, annulla):
    """Errori che si sanno già prima di toccare qualcosa, e i byte da copiare."""
    errori, buoni, byte, massimo = [], [], 0, 0
    for origine in origini:
        if dest.equal(origine) or dest.has_prefix(origine):
            errori.append((origine, _('Una cartella non si può mettere dentro se stessa.')))
            continue
        try:
            stesso = sposta and _disco(origine) == _disco(dest)
            if not stesso:
                b, _quanti, m = misura(origine, annulla)
                byte, massimo = byte + b, max(massimo, m)
        except GLib.Error as errore:
            if errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                raise
            errori.append((origine, spiega(errore)))
            continue
        buoni.append(origine)
    liberi, tipo = spazio(dest)
    if liberi is not None and byte > liberi:
        manca = _misura_leggibile(byte - liberi)
        return [(o, _('Mancano {} sul disco di destinazione.').format(manca)) for o in buoni], [], 0
    if tipo in FAT and massimo > LIMITE_FAT:
        return [(o, _('Questo disco (FAT) non accetta file più grandi di 4 GB.')) for o in buoni], [], 0
    return errori, buoni, byte


def esegui(cosa, origini, dest, conflitto=None, avanza=None, annulla=None, pausa=None, sbaglio=None):
    """cosa: 'copia' o 'sposta'. conflitto(origine, dest, sono_cartelle) risponde
    (salta|sostituisci|entrambi|unisci|annulla, vale_per_tutti); sbaglio(file, motivo)
    risponde (salta|riprova|annulla, vale_per_tutti)."""
    lavoro = _Lavoro(cosa == 'sposta', conflitto, avanza, annulla, pausa, sbaglio)
    try:
        lavoro.esito.errori, buoni, lavoro.totale = _controlla(
            origini, dest, lavoro.sposta, lavoro.annulla)
        for origine in buoni:
            lavoro.tenta(origine, dest.get_child(origine.get_basename()))
    except GLib.Error as errore:
        if not errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
            raise
        lavoro.esito.annullata = True
    return lavoro.esito


def duplica(origini, **altro):
    unito = Esito()
    for origine in origini:
        uno = esegui('copia', [origine], origine.get_parent(), **altro)
        unito.passi += uno.passi
        unito.errori += uno.errori
    return unito


def crea(cartella, nome_nuovo, testo=None, modello=None):
    esito = Esito()
    file = cartella.get_child_for_display_name(nome_nuovo)
    try:
        if modello:
            modello.copy(file, Gio.FileCopyFlags.NONE, None, None)
        elif testo is None:
            file.make_directory(None)
        else:
            file.create(Gio.FileCreateFlags.NONE, None).close(None)
        esito.passi.append(('creato', file))
    except GLib.Error as errore:
        esito.errori.append((file, spiega(errore)))
    return esito


def collega(origini, dest):
    esito = Esito()
    for origine in origini:
        try:
            file = libero(dest.get_child(origine.get_basename()))
            file.make_symbolic_link(origine.get_path(), None)
            esito.passi.append(('creato', file))
        except (GLib.Error, TypeError) as errore:
            esito.errori.append((origine, spiega(errore) if isinstance(errore, GLib.Error)
                                 else _('Il collegamento si fa solo tra file del computer.')))
    return esito


def nomi_nuovi(nomi, modello=None, trova='', metti=''):
    """[n] il numero, [nome] il nome di prima, [data] oggi. L'estensione resta."""
    fuori = []
    for n, vecchio in enumerate(nomi, 1):
        base, coda = dividi(vecchio)
        if modello:
            base = modello.replace('[nome]', base).replace('[data]', time.strftime('%Y-%m-%d'))
            base = base.replace('[n]', str(n).zfill(len(str(len(nomi)))))
        elif trova:
            base = base.replace(trova, metti)
        fuori.append(base + coda)
    return fuori


def rinomina(file, nomi):
    """Uno o molti. Se due si scambiano il nome passa da nomi provvisori."""
    esito = Esito()
    coppie = [(f, f.get_parent().get_child_for_display_name(n)) for f, n in zip(file, nomi)]
    coppie = [(a, b) for a, b in coppie if not a.equal(b)]
    vecchi = {a.get_uri() for a, _ in coppie}
    if len({b.get_uri() for _, b in coppie}) < len(coppie):
        return Esito(errori=[(coppie[0][0], _('Due elementi avrebbero lo stesso nome.'))])
    for vecchio, nuovo in coppie:
        if nuovo.get_uri() not in vecchi and nuovo.query_exists(None):
            return Esito(errori=[(vecchio, _('«{}» esiste già.').format(nome(nuovo)))])
    if any(b.get_uri() in vecchi for _, b in coppie):
        provvisori = [(a, a.get_parent().get_child(f'.frentani-{GLib.uuid_string_random()}'), b)
                      for a, b in coppie]
        giri = [(a, p) for a, p, _ in provvisori] + [(p, b) for _, p, b in provvisori]
    else:
        giri = coppie
    for da, a in giri:
        try:
            da.move(a, COPIA | Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE, None, None)
            esito.passi.append(('spostato', da, a))
        except GLib.Error as errore:
            esito.errori.append((da, spiega(errore)))
            # Meglio come prima che metà e metà.
            for prima, dopo in reversed(esito_spostati(esito)):
                try:
                    dopo.move(prima, COPIA | Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE, None, None)
                except GLib.Error as altro:
                    esito.errori.append((dopo, spiega(altro)))
            esito.passi = []
            break
    return esito


def esito_spostati(esito):
    return [(p[1], p[2]) for p in esito.passi if p[0] == 'spostato']


def cestina(file):
    """In errori finisce anche chi sta su un disco senza cestino: mai eliminare in silenzio."""
    esito = Esito()
    for uno in file:
        try:
            ora = GLib.DateTime.new_now_local().to_unix()
            uno.trash(None)
            esito.passi.append(('cestinato', uno, ora))
        except GLib.Error as errore:
            senza = errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.NOT_SUPPORTED)
            esito.errori.append((uno, _('senza cestino') if senza else spiega(errore)))
    return esito


def elimina(file, annulla=None):
    """Per sempre. Un collegamento si elimina senza seguirlo."""
    esito = Esito()

    def via(uno):
        # Nel cestino il servizio elimina da sé tutto il ramo.
        if uno.query_file_type(LINK, None) == CARTELLA and not uno.has_uri_scheme('trash'):
            for figlio, _info in list(figli(uno, annulla)):
                via(figlio)
        uno.delete(annulla)

    for uno in file:
        try:
            via(uno)
        except GLib.Error as errore:
            if errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                esito.annullata = True
                break
            esito.errori.append((uno, spiega(errore)))
    return esito


def nel_cestino():
    cestino = Gio.File.new_for_uri('trash:///')
    return list(figli(cestino, None, 'standard::*,trash::orig-path,trash::deletion-date'))


def ripristina(cestinati):
    """Rimette al loro posto file di trash:///, ricreando le cartelle mancanti."""
    esito = Esito()
    for file in cestinati:
        try:
            info = file.query_info('trash::orig-path', LINK, None)
            posto = Gio.File.new_for_path(info.get_attribute_byte_string('trash::orig-path'))
            try:
                posto.get_parent().make_directory_with_parents(None)
            except GLib.Error as errore:
                if not errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.EXISTS):
                    raise
            posto = libero(posto)
            file.move(posto, COPIA, None, None)
            esito.passi.append(('ripristinato', posto))
        except GLib.Error as errore:
            esito.errori.append((file, spiega(errore)))
    return esito


def _ritrova(originale, ora):
    """Il file nel cestino che stava lì, cestinato all'ora più vicina."""
    trovati = []
    for file, info in nel_cestino():
        if info.get_attribute_byte_string('trash::orig-path') == originale.get_path():
            data = info.get_deletion_date()
            trovati.append((abs((data.to_unix() if data else 0) - ora), file))
    return min(trovati, key=lambda t: t[0])[1] if trovati else None


class Storia:
    """Annulla e Ripeti. Annullare una copia la manda nel cestino, non la elimina."""

    def __init__(self):
        self.indietro, self.avanti = [], []
        self.cambiata = lambda: None

    def fatta(self, titolo, passi):
        if passi:
            self.indietro.append((titolo, passi))
            self.avanti.clear()
            self.cambiata()

    def _rovescia(self, passi):
        nuovi, errori = [], []
        for passo in reversed(passi):
            try:
                if passo[0] in ('creato', 'ripristinato'):
                    ora = GLib.DateTime.new_now_local().to_unix()
                    passo[1].trash(None)
                    nuovi.append(('cestinato', passo[1], ora))
                elif passo[0] == 'spostato':
                    esito = Esito()
                    if passo[1].query_exists(None):
                        esito.errori.append((passo[2], _('Al suo posto ora c’è un altro elemento.')))
                    else:
                        lavoro = _Lavoro(True, None, None, None, None)
                        lavoro.tenta(passo[2], passo[1])
                        esito = lavoro.esito
                    errori += esito.errori
                    if not esito.errori:
                        nuovi.append(('spostato', passo[2], passo[1]))
                else:
                    file = _ritrova(passo[1], passo[2])
                    if not file:
                        errori.append((passo[1], _('Non è più nel cestino.')))
                        continue
                    esito = ripristina([file])
                    nuovi += esito.passi
                    errori += esito.errori
            except GLib.Error as errore:
                errori.append((passo[1], spiega(errore)))
        return nuovi, errori

    def _muovi(self, da, a):
        if not da:
            return None
        titolo, passi = da.pop()
        nuovi, errori = self._rovescia(passi)
        if nuovi:
            a.append((titolo, nuovi))
        self.cambiata()
        return titolo, errori

    def annulla(self):
        return self._muovi(self.indietro, self.avanti)

    def ripeti(self):
        return self._muovi(self.avanti, self.indietro)


# ---- archivi ----

FORMATI = {'zip': (GnomeAutoar.Format.ZIP, GnomeAutoar.Filter.NONE),
           'tar.xz': (GnomeAutoar.Format.TAR, GnomeAutoar.Filter.XZ),
           '7z': (getattr(GnomeAutoar.Format, '7ZIP'), GnomeAutoar.Filter.NONE)}


def _autoar(lavoro, fatto, annulla):
    esito = Esito()
    lavoro.connect('error', lambda _l, errore: esito.errori.append((fatto, _errore_archivio(errore, esito))))
    lavoro.connect('cancelled', lambda _l: setattr(esito, 'annullata', True))
    lavoro.start(annulla)
    return esito


def _errore_archivio(errore, esito):
    if errore.matches(GnomeAutoar.Extractor.quark(), GnomeAutoar.PASSPHRASE_REQUIRED_ERRNO) \
            or 'passphrase' in errore.message.lower():
        esito.password = True
        return _('Password non corretta.')
    if errore.matches(GnomeAutoar.Extractor.quark(), GnomeAutoar.NOT_AN_ARCHIVE_ERRNO):
        return _('Non è un archivio.')
    return spiega(errore)


def comprimi(file, dest, nome_archivio, tipo, password='', annulla=None):
    formato, filtro = FORMATI[tipo]
    meta = libero(dest.get_child_for_display_name(f'{nome_archivio}.{tipo}'))
    provvisorio = dest.get_child(f'.frentani-{GLib.uuid_string_random()}.{tipo}')
    lavoro = GnomeAutoar.Compressor.new(file, provvisorio, formato, filtro, False)
    lavoro.set_output_is_dest(True)
    if password and tipo == 'zip':
        lavoro.set_passphrase(password)
    esito = _autoar(lavoro, meta, annulla)
    try:
        if esito.errori or esito.annullata:
            provvisorio.delete(None)
        else:
            provvisorio.move(meta, COPIA, None, None)
            esito.passi.append(('creato', meta))
    except GLib.Error as errore:
        esito.errori.append((meta, spiega(errore)))
    return esito


def estrai(archivio, dest, password='', annulla=None):
    """Prima in una cartella provvisoria: password sbagliata = non resta niente."""
    provvisoria = dest.get_child(f'.frentani-{GLib.uuid_string_random()}')
    try:
        provvisoria.make_directory(None)
    except GLib.Error as errore:
        return Esito(errori=[(archivio, spiega(errore))])
    lavoro = GnomeAutoar.Extractor.new(archivio, provvisoria)
    if password:
        lavoro.set_passphrase(password)
    esito = _autoar(lavoro, archivio, annulla)
    if not esito.errori and not esito.annullata:
        trovati = [f for f, _ in figli(provvisoria)]
        if not trovati:
            esito.errori.append((archivio, _('L’archivio è vuoto o contiene percorsi non ammessi.')))
        for file in trovati:
            try:
                meta = libero(dest.get_child(file.get_basename()))
                file.move(meta, COPIA, None, None)
                esito.passi.append(('creato', meta))
            except GLib.Error as errore:
                esito.errori.append((file, spiega(errore)))
    if not esito.passi or not list(figli(provvisoria)):
        elimina([provvisoria])
    return esito


class Pausa(threading.Event):
    """Attiva = si lavora."""

    def __init__(self):
        super().__init__()
        self.set()
