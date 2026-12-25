"""Il volume dell'app in PipeWire, per chi in MPRIS non lo offre o fa finta di cambiarlo."""
import json
import os
import subprocess


def _pactl(*argomenti):
    # LC_ALL=C: in italiano pactl scrive i decimali con la virgola e il JSON non si legge.
    return subprocess.run(['pactl', *argomenti], capture_output=True, text=True, timeout=5, check=True,
                          env={**os.environ, 'LC_ALL': 'C'}).stdout


def _antenati(pid):
    """Il processo e chi l'ha avviato: nei browser l'audio esce da un figlio."""
    trovati = []
    while pid > 1 and pid not in trovati:
        trovati.append(pid)
        try:
            with open(f'/proc/{pid}/stat') as stat:
                pid = int(stat.read().rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return trovati


def flusso(pid, nome):
    """(indice, volume da 0 a 1) di quello che l'app sta suonando, oppure None."""
    try:
        elenco = json.loads(_pactl('-f', 'json', 'list', 'sink-inputs'))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    for uguale in (lambda p: pid in _antenati(int(p.get('application.process.id', 0))),
                   # In un Flatpak il numero del processo è un altro.
                   lambda p: p.get('application.name', '').casefold() == nome.casefold()):
        for voce in elenco:
            if uguale(voce.get('properties', {})):
                canale = next(iter(voce['volume'].values()))
                return voce['index'], int(canale['value_percent'].rstrip('%')) / 100
    return None


def metti(pid, nome, valore):
    """Restituisce il volume messo, o None se l'app non sta suonando."""
    trovato = flusso(pid, nome)
    if not trovato:
        return None
    try:
        _pactl('set-sink-input-volume', str(trovato[0]), f'{round(valore * 100)}%')
    except (OSError, subprocess.SubprocessError):
        return None
    return valore
