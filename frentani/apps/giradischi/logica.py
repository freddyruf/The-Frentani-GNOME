"""Regole di Giradischi (Specifiche/11-giradischi.md), senza GTK né D-Bus."""
import math
from dataclasses import dataclass
from urllib.parse import unquote, urlparse
from testi import _

# Gradi del braccio: sul bordo del disco, sull'etichetta, fuori dal disco.
BRACCIO_INIZIO, BRACCIO_FINE, BRACCIO_RIPOSO = 20.45, 36.25, 0.0
GRADI_AL_SECONDO = {33: 200, 45: 270}
ATTESA_NUOVA = 3.0
DURATA_DIRETTA = 24 * 3600


@dataclass
class Sorgente:
    nome: str
    app: str = ''
    stato: str = 'Stopped'
    partita: float = 0.0
    titolo: str = ''
    artista: str = ''
    album: str = ''
    copertina: str = ''
    brano: str = ''
    durata: float | None = None
    posizione: float = 0.0
    letta: float = 0.0
    velocita: float = 1.0
    volume: float | None = None
    casuale: bool | None = None
    ripeti: str | None = None
    puo_pausa: bool = True
    puo_precedente: bool = True
    puo_successivo: bool = True
    puo_cercare: bool = False
    puo_alzare: bool = False

    @property
    def diretta(self):
        return not self.durata or self.durata >= DURATA_DIRETTA

    def adesso(self, ora):
        """La posizione non manda segnali: si stima con l'orologio."""
        posizione = self.posizione
        if self.stato == 'Playing':
            posizione += (ora - self.letta) * self.velocita
        return posizione if self.diretta else min(max(posizione, 0), self.durata)

    def aggiorna(self, dati, ora):
        """`dati`: proprietà del Player MPRIS già spacchettate, anche solo alcune."""
        if 'Position' in dati:
            self.posizione, self.letta = dati['Position'] / 1e6, ora
        nuovo = dati.get('PlaybackStatus')
        if nuovo and nuovo != self.stato:
            if 'Position' not in dati:
                self.posizione, self.letta = self.adesso(ora), ora
            if nuovo == 'Playing':
                self.partita = ora
            self.stato = nuovo
        for chiave, campo in (('Rate', 'velocita'), (_('Volume'), 'volume'),
                              ('Shuffle', 'casuale'), ('LoopStatus', 'ripeti'),
                              ('CanPause', 'puo_pausa'), ('CanGoPrevious', 'puo_precedente'),
                              ('CanGoNext', 'puo_successivo'), ('CanSeek', 'puo_cercare')):
            if chiave in dati:
                setattr(self, campo, dati[chiave])
        if 'Metadata' in dati:
            self._brano(dati['Metadata'], ora, 'Position' in dati)

    def _brano(self, meta, ora, con_posizione):
        identificativo = str(meta.get('mpris:trackid', ''))
        if identificativo != self.brano and not con_posizione:
            self.posizione, self.letta = 0.0, ora
        self.brano = identificativo
        artisti = meta.get('xesam:artist') or []
        self.artista = artisti if isinstance(artisti, str) else ', '.join(artisti)
        self.album = meta.get('xesam:album', '')
        self.copertina = meta.get('mpris:artUrl', '')
        durata = meta.get('mpris:length')
        self.durata = durata / 1e6 if durata else None
        percorso = unquote(urlparse(meta.get('xesam:url', '')).path)
        file = percorso.rstrip('/').rsplit('/', 1)[-1].rsplit('.', 1)[0]
        self.titolo = meta.get('xesam:title') or file or self.app


def scegli(sorgenti, a_mano, ora):
    for s in sorgenti:
        if s.nome == a_mano:
            return s
    suonano = [s for s in sorgenti if s.stato == 'Playing']
    if suonano:
        # Chi è partita da poco (un avviso) non ruba il posto.
        stabili = [s for s in suonano if ora - s.partita >= ATTESA_NUOVA]
        return max(stabili or suonano, key=lambda s: s.partita)
    return max(sorgenti, key=lambda s: s.partita, default=None)


def tempo(secondi):
    if secondi is None:
        return '–:––'
    ore, resto = divmod(int(secondi), 3600)
    minuti, secondi = divmod(resto, 60)
    return f'{ore}:{minuti:02}:{secondi:02}' if ore else f'{minuti}:{secondi:02}'


def braccio(frazione):
    if frazione is None:
        return BRACCIO_RIPOSO
    return BRACCIO_INIZIO + (BRACCIO_FINE - BRACCIO_INIZIO) * min(max(frazione, 0), 1)


def insegui(gradi, meta, secondi):
    """Il braccio va verso `meta` rallentando; non salta mai."""
    manca = meta - gradi
    passo = max(abs(manca) * 4, 6) * secondi
    return meta if abs(manca) <= passo else gradi + math.copysign(passo, manca)


def oscilla(angolo):
    """Il solco non è mai centrato: a ogni giro la testina va e viene."""
    return 0.5 * math.sin(math.radians(angolo))


def avvia(spinta, gira, secondi):
    """Il motore parte e si ferma in 400 ms: 0 fermo, 1 a regime."""
    return min(spinta + secondi / 0.4, 1) if gira else max(spinta - secondi / 0.4, 0)


def gira(angolo, secondi, giri):
    return (angolo + GRADI_AL_SECONDO[giri] * secondi) % 360


def sottotitolo(artista, album):
    return ' · '.join(p for p in (artista, album) if p)


def copertina_ammessa(url):
    return urlparse(url).scheme in ('https', 'file')
