"""Cartelle personali: una AppImage, oppure una cartella con dentro il programma del gioco."""
import os
from pathlib import Path

from . import Esito, Gioco, installatore
from testi import _

AVVII = ('avvia.sh', 'start.sh', 'run.sh', 'launch.sh')


def _programma(cartella):
    file = [f for f in sorted(cartella.iterdir()) if f.is_file() and os.access(f, os.X_OK) and not installatore(f.name)]
    for scelto in ([f for f in file if f.name.lower() in AVVII], [f for f in file if f.suffix in ('.x86_64', '.x86', '.AppImage')],
                   [f for f in file if f.stem.lower() == cartella.name.lower()]):
        if scelto:
            return scelto[0]
    return None


def cerca(casa, cartelle):
    esito = Esito(stato=_('non installato'))
    for scritta in cartelle:
        cartella = Path(str(casa / scritta[2:]) if scritta.startswith('~/') else scritta)
        if not cartella.is_dir():
            continue
        esito.stato = 'fatto'
        esito.osserva.append(cartella)
        for dentro in sorted(cartella.iterdir(), key=lambda f: f.name.casefold()):
            try:
                if dentro.is_dir():
                    programma = _programma(dentro)
                else:
                    programma = dentro if dentro.suffix == '.AppImage' and os.access(dentro, os.X_OK) else None
            except OSError:
                continue
            if programma and not installatore(programma.name):
                titolo = dentro.name if dentro.is_dir() else dentro.stem
                esito.giochi.append(Gioco(f'cartelle:{dentro}', 'cartelle', titolo.replace('_', ' '), [str(programma)],
                                          str(programma.parent)))
    return esito
