"""Dove trovare i giochi installati. Ogni sorgente ha `cerca(casa)` e legge soltanto."""
import re
from dataclasses import dataclass, field
from pathlib import Path
from testi import _

NOMI = {'steam': _('Steam'), 'lutris': _('Lutris'), 'heroic': _('Heroic'), 'cartelle': _('Cartelle personali'), 'mano': _('Aggiunto a mano')}


@dataclass
class Gioco:
    id: str
    sorgente: str
    titolo: str
    comando: list
    cartella: str = ''
    ultima: int = 0                 # secondi dal 1970, 0 = mai
    minuti: int = 0
    spazio: int | None = None
    sviluppatore: str = ''
    copertina: str = ''             # già su questo computer
    doppione: str = ''              # lo stesso gioco visto da un'altra sorgente
    # Quello che aggiunge la Libreria.
    copertina_mia: str = ''
    descrizione: str = ''
    presente: bool = True
    nascosto: bool = False


@dataclass
class Esito:
    giochi: list = field(default_factory=list)
    stato: str = 'fatto'            # 'fatto' | 'non installato' | 'errore'
    in_arrivo: list = field(default_factory=list)      # (titolo, parte scaricata da 0 a 1)
    scollegati: set = field(default_factory=set)       # id su un disco che adesso manca
    osserva: list = field(default_factory=list)        # cartelle da tenere d'occhio


def installatore(programma):
    nome = Path(str(programma).replace('\\', '/')).stem.lower()
    return bool(re.search(r'setup|install|^unins|redist', nome))


def cerca(nome, casa, cartelle=()):
    from . import cartelle as personali, heroic, lutris, steam
    try:
        if nome == 'cartelle':
            return personali.cerca(casa, cartelle)
        return {'steam': steam, 'lutris': lutris, 'heroic': heroic}[nome].cerca(casa)
    except Exception as errore:  # Un file rovinato di un launcher non deve fermare gli altri.
        print(f'libreria: {nome}: {errore!r}')
        return Esito(stato='errore')


def togli_doppioni(esiti):
    visti = set()
    for esito in esiti.values():
        esito.giochi = [g for g in esito.giochi if g.id not in visti and (g.doppione or g.id) not in visti]
        visti |= {g.id for g in esito.giochi}
    return esiti


def trova(nomi, casa, cartelle=()):
    return togli_doppioni({nome: cerca(nome, casa, cartelle) for nome in nomi})
