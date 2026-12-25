"""Pilota una Shell di prova senza schermo, un comando alla volta, e la fotografa.
  pilota.py accendi CARTELLA        (in sottofondo: resta accesa mezz'ora o fino a "spegni")
  pilota.py CARTELLA "clic 960 18; attendi 1"
  comandi: foto, muovi/clic/destro X Y, trascina X1 Y1 X2 Y2, tasto Super_L, scrivi testo, attendi S, spegni"""
import contextlib
import shutil
import sys
import threading
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / 'strumenti'))
import costruisci  # noqa: E402
import profilo  # noqa: E402


def rimasti(base):
    """I processi di quella prova ancora vivi: li riconosce dalla cartella nel loro ambiente."""
    trovati = []
    for voce in Path('/proc').glob('[0-9]*'):
        try:
            ambiente = (voce / 'environ').read_bytes()
        except OSError:
            continue
        if f'XDG_CONFIG_HOME={base}/'.encode() in ambiente:
            trovati.append(int(voce.name))
    return trovati


def gabbia(base):
    """La Shell di prova e le sue app non vedono i file dell'utente, la rete, l'audio e i servizi
    veri; chiusa la gabbia muoiono anche i processi che avrebbero lasciato in piedi."""
    # Tutto il lavoro, non solo il codice: i lanciatori puntano alle icone in ../Icone.
    codice, caratteri = QUI.parent.parent, Path.home() / '.local/share/fonts'
    argomenti = ['bwrap', '--die-with-parent', '--unshare-pid', '--unshare-net', '--ro-bind', '/', '/',
                 '--dev', '/dev', '--dev-bind-try', '/dev/dri', '/dev/dri', '--proc', '/proc']
    # Senza /sys/kernel/security il bus privato non chiede ad AppArmor, che nella gabbia rifiuta.
    for coperta in ('/home', '/tmp', '/run/user', '/run/dbus', '/media', '/mnt', '/sys/kernel/security'):
        argomenti += ['--tmpfs', coperta]
    for visibile in (codice, caratteri):
        argomenti += ['--ro-bind-try', str(visibile), str(visibile)]
    return [*argomenti, '--bind', str(base), str(base), '--']


def casa_finta(casa):
    """Qualche cartella e file da spostare, rinominare e buttare."""
    for cartella, file in (('Documenti', ('lettera.txt', 'conti.csv', 'appunti.md')), ('Scaricati', ('ricevuta.txt',)),
                           ('Immagini', ()), ('Musica', ()), ('Video', ())):
        (casa / cartella).mkdir(parents=True, exist_ok=True)
        for nome in file:
            (casa / cartella / nome).write_text(f'{nome} di prova\n')
    (casa / '.config').mkdir(exist_ok=True)


def accendi(base, secondi=1800):
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=True)
    costruisci.costruisci(base / 'build')
    prove = base / 'build/overlay/ui/frentani_prove'
    prove.mkdir(exist_ok=True)
    for sonda in QUI.glob('sonda*.js'):
        shutil.copy(sonda, prove)
    main = base / 'build/overlay/ui/main.js'
    main.write_text(main.read_text() + "import * as Pilota from './frentani_prove/sonda_pilota.js';\nPilota.avvia();\n")
    env, comando = profilo.prepara(base, base / 'build', app_di_prova=True, finestra=QUI / 'finestra.js')
    env.update(FRENTANI_PILOTA=str(base), FRENTANI_RADICE=str(QUI.parent))
    casa_finta(base / 'home')
    # Il bus privato fa anche da bus di sistema, con i servizi finti: dalla prova non esce una
    # richiesta di password vera, e Bluetooth, rete, utenti e stampanti rispondono.
    pronto = base / 'servizi-pronti'
    pronto.unlink(missing_ok=True)
    comando[2:2] = ['sh', '-c', 'export DBUS_SYSTEM_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS"; '
                    'python3 "$1" "$DBUS_SYSTEM_BUS_ADDRESS" "$2" "$3" pilota & '
                    'n=0; while [ ! -e "$3" ] && [ $n -lt 100 ]; do sleep .1; n=$((n+1)); done; shift 3; exec "$@"',
                    'sh', str(QUI / 'servizi_finti.py'), str(base / 'chiamate.jsonl'), str(pronto)]
    comando[:0] = gabbia(base)
    (base / 'run').mkdir(mode=0o700, exist_ok=True)
    profilo.esegui_senza_schermo(env, comando, base / 'registro.txt', secondi=secondi)


def manda(base, riga, attesa=60):
    base = Path(base).resolve()
    numero = 1
    while (base / f'comando-{numero}').exists():
        numero += 1
    (base / 'nuovo').write_text(riga)
    (base / 'nuovo').rename(base / f'comando-{numero}')
    fatto = base / f'fatto-{numero}'
    fine = time.monotonic() + attesa
    while not fatto.exists():
        if time.monotonic() > fine:
            raise TimeoutError(f'la Shell non risponde: vedi {base}/registro.txt')
        time.sleep(.1)
    if riga == 'spegni':
        return None
    if errore := fatto.read_text():
        raise RuntimeError(errore)
    return base / f'passo-{numero}.png'


@contextlib.contextmanager
def acceso(base, secondi):
    filo = threading.Thread(target=accendi, args=(base, secondi))
    filo.start()
    while filo.is_alive() and not (Path(base) / 'registro.txt').exists():
        time.sleep(.1)  # In coda per il suo turno: non conta come attesa.
    try:
        yield lambda riga: manda(base, riga)
        manda(base, 'spegni')
    finally:
        filo.join()


if __name__ == '__main__':
    if sys.argv[1] == 'accendi':
        accendi(sys.argv[2])
    else:
        print(manda(sys.argv[1], sys.argv[2]))
