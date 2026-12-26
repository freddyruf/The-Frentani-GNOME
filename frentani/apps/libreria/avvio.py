"""Avviare un gioco, sapere se gira, fermarlo.

Come si riconosce un gioco acceso, guardando i processi dell'utente:
- Steam lancia ogni gioco sotto `reaper SteamLaunch AppId=<numero>`;
- Lutris lo tiene sotto un processo che si chiama `lutris-wrapper: <titolo>`;
- Heroic mette HEROIC_APP_NAME nell'ambiente;
- gli altri li avvia la Libreria, con FRENTANI_GIOCO nell'ambiente."""
import os
import re
import shlex
import shutil
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path
from testi import _

SEGNO = 'FRENTANI_GIOCO'


class SenzaLauncher(Exception):
    pass


@dataclass
class Partita:
    processo: subprocess.Popen
    registro: Path


@dataclass
class Vivo:
    pid: set
    da: float       # secondi dal 1970


def _flatpak_c_e(app):
    return subprocess.run(['flatpak', 'info', app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode == 0


def disponibile(comando):
    if not shutil.which(comando[0]):
        return False
    return comando[:2] != ['flatpak', 'run'] or _flatpak_c_e(comando[2])


def comando(scritto):
    """Da una riga scritta a mano a una lista di argomenti. Nessuna shell: $, ; e | sono testo."""
    scritto = scritto.strip()
    if Path(scritto).is_file():
        pezzi = [scritto]
    else:
        try:
            pezzi = shlex.split(scritto)
        except ValueError:
            raise ValueError(_('C’è una virgoletta aperta e non chiusa.')) from None
    if not pezzi:
        raise ValueError(_('Scrivi il programma da avviare.'))
    pezzi[0] = os.path.expanduser(pezzi[0])
    if not shutil.which(pezzi[0]):
        raise ValueError(_('Il file c’è ma non si può avviare: manca il permesso di esecuzione.') if Path(pezzi[0]).is_file()
                         else _('Non trovo il programma «{}».').format(pezzi[0]))
    return pezzi


def avvia(gioco, registri):
    if not disponibile(gioco.comando):
        raise SenzaLauncher(gioco.comando[0])
    registri.mkdir(parents=True, exist_ok=True)
    registro = registri / (re.sub(r'\W+', '-', gioco.id)[-80:] + '.txt')
    ambiente = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', SEGNO)}
    if gioco.sorgente in ('mano', 'cartelle'):
        ambiente[SEGNO] = gioco.id
    with open(registro, 'wb') as uscita:
        try:
            processo = subprocess.Popen(gioco.comando, stdin=subprocess.DEVNULL, stdout=uscita, stderr=subprocess.STDOUT,
                                        env=ambiente, start_new_session=True,
                                        cwd=gioco.cartella if Path(gioco.cartella or '-').is_dir() else None)
        except OSError as errore:
            raise SenzaLauncher(str(errore)) from errore
    return Partita(processo, registro)


def chiave(gioco):
    """Con che nome `in_corso` chiama questo gioco."""
    return f'lutris={gioco.titolo}' if gioco.sorgente == 'lutris' else gioco.id


def _di_chi(cartella):
    argomenti = (cartella / 'cmdline').read_bytes().split(b'\0')
    if b'SteamLaunch' in argomenti:
        for a in argomenti:
            if a.startswith(b'AppId='):
                return f'steam:{a[6:].decode()}'
    if argomenti[0].startswith(b'lutris-wrapper: '):
        return f'lutris={argomenti[0][16:].decode(errors="replace").strip()}'
    if len(argomenti) > 2 and argomenti[1].endswith(b'/lutris-wrapper'):  # manca python3-setproctitle
        return f'lutris={argomenti[2].decode(errors="replace")}'
    if b'HEROIC_APP_NAME=' in (ambiente := (cartella / 'environ').read_bytes()) or SEGNO.encode() in ambiente:
        for voce in ambiente.split(b'\0'):
            nome, _, valore = voce.decode(errors='replace').partition('=')
            if nome == SEGNO:
                return valore
            if nome == 'HEROIC_APP_NAME':
                return f'heroic:{valore}'
    return None


def in_corso(proc=Path('/proc')):
    """{chiave: Vivo} dei giochi accesi, con tutti i loro processi."""
    partito, padri, nomi = {}, {}, {}
    for cartella in proc.iterdir():
        if not cartella.name.isdigit():
            continue
        pid = int(cartella.name)
        try:
            if cartella.stat().st_uid != os.getuid():
                continue
            campi = (cartella / 'stat').read_text(errors='replace').rpartition(')')[2].split()
            if campi[0] == 'Z':
                continue
            padri[pid], partito[pid] = int(campi[1]), int(campi[19])
            if di := _di_chi(cartella):
                nomi[pid] = di
        except (OSError, IndexError):
            continue  # Finito mentre lo guardavamo, o non nostro.
    try:
        acceso = int(re.search(r'btime (\d+)', (proc / 'stat').read_text()).group(1))
    except (OSError, AttributeError):
        acceso = 0
    esito = {}
    for pid in padri:
        su, visti = pid, set()
        while su in padri and su not in nomi and su not in visti:
            visti.add(su)
            su = padri[su]
        if su in nomi:
            da = acceso + partito[su] / os.sysconf('SC_CLK_TCK')
            vivo = esito.setdefault(nomi[su], Vivo(set(), da))
            vivo.pid.add(pid)
            vivo.da = min(vivo.da, da)
    return esito


def ancora_vivi(vivi, proc=Path('/proc')):
    """Ogni gioco già visto ha ancora un processo: basta guardare quelli, senza rileggerli tutti."""
    return all(any((proc / str(p)).exists() for p in v.pid) for v in vivi.values())


def ferma(nome, forza=False):
    """Chiede di chiudersi ai processi del gioco, letti in questo momento. Mai al launcher."""
    vivo = in_corso().get(nome)
    for pid in vivo.pid if vivo else ():
        try:
            os.kill(pid, signal.SIGKILL if forza else signal.SIGTERM)
        except ProcessLookupError:
            pass
