"""Sceglie i file con cui parte la sessione Frentani, e li rifà quando Ubuntu cambia la Shell.

costruisci  all'installazione e quando apt tocca Shell, estensioni o app (amministratore)
scegli      prima di gnome-session: scrive le variabili per frentani-sessione
pronta      la Shell è partita
esci        la Shell si è chiusa
"""
import ast
import compileall
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import costruisci
import profilo

SISTEMA = Path(os.environ.get('FRENTANI_SISTEMA', '/var/lib/frentani'))
FILE = costruisci.RADICE / 'sessione'
RIGA = re.compile(r'@import url\("file://[^"]*/tema/gtk-4\.0\.css"\);(?: /\* Frentani \*/)?\n?')
TENTATIVI = 2

# Accento scelto dall'utente -> (fondo, testo sopra). Senza scelta resta il nero del disegno.
ACCENTI = {'red': ('#C0352B', '#FFFFFF'), 'blue': ('#24427A', '#F7F4EA'), 'yellow': ('#D29A3A', '#1D1D1B'),
           'green': ('#4F7A5A', '#FFFFFF'), 'brown': ('#A4553A', '#FFFFFF'), 'teal': ('#9DB7C9', '#1D1D1B'),
           'slate': ('#8D8A83', '#1D1D1B')}


def cartella(variabile, ripiego):
    return Path(os.environ.get(variabile) or Path.home() / ripiego)


def nella_casa():
    return cartella('XDG_CACHE_HOME', '.cache') / 'frentani'


def stato(nome):
    posto = cartella('XDG_STATE_HOME', '.local/state') / 'frentani'
    posto.mkdir(parents=True, exist_ok=True)
    return posto / nome


def leggi(file):
    try:
        return Path(file).read_text()
    except OSError:
        return ''


# Costruzioni ------------------------------------------------------------------

def impronta_shell():
    """Cambia quando cambiano la Shell installata, le estensioni che ritocchiamo o i nostri file."""
    somma = hashlib.sha256()
    radici = [Path(costruisci.LIBSHELL), *(costruisci.ESTENSIONI / e for e in costruisci.RITOCCHI_ESTENSIONI),
              *(costruisci.RADICE / c for c in ('apps', 'estensioni', 'schemi', 'sessione', 'shell', 'strumenti', 'tema'))]
    for radice in radici:
        for file in sorted(radice.rglob('*')) if radice.is_dir() else [radice]:
            if file.is_file() and '__pycache__' not in file.parts:
                somma.update(str(file).encode() + file.read_bytes())
    return somma.hexdigest()


def impronta_app():
    somma = hashlib.sha256()
    for voci in costruisci.CARTELLE_APP:
        for voce in sorted(voci.glob('*.desktop')):
            if voce.is_file():
                somma.update(f'{voce}{voce.stat().st_mtime_ns}'.encode())
    return somma.hexdigest()


def crea(radice):
    shell = impronta_shell()
    nome = hashlib.sha256((shell + impronta_app()).encode()).hexdigest()[:16]
    uscita = radice / 'costruzioni' / nome
    if leggi(uscita / 'impronta') != shell:
        costruisci.costruisci(uscita)
        completa(uscita)
        # Per ultima: una costruzione interrotta non vale.
        (uscita / 'impronta').write_text(shell)
    nuovo = radice / 'attuale.nuovo'
    nuovo.unlink(missing_ok=True)
    nuovo.symlink_to(uscita)
    nuovo.replace(radice / 'attuale')
    usate = in_uso()
    for vecchia in (radice / 'costruzioni').iterdir():
        if vecchia != uscita and vecchia.name.encode() not in usate:
            shutil.rmtree(vecchia, ignore_errors=True)
    return uscita


def in_uso():
    """Gli ambienti dei processi aperti: una sessione in corso legge ancora la sua costruzione."""
    ambienti = b''
    for ambiente in Path('/proc').glob('[0-9]*/environ'):
        try:
            ambienti += ambiente.read_bytes()
        except OSError:
            pass
    return ambienti


def completa(uscita):
    """Quello che nella finestra di prova mette profilo.py, qui va fra i dati della sola sessione."""
    dati = uscita / 'share'
    for posto, nostro in (('themes/Frentani/gtk-3.0', 'gtk-3.0'), ('gtksourceview-5/styles', 'gtksourceview')):
        shutil.copytree(uscita / 'tema' / nostro, dati / posto)
    shutil.copy(FILE / 'frentani-mimeapps.list', dati / 'applications')
    # Con la Shell di Ubuntu servono ancora app e icone, ma non le estensioni ritoccate.
    riserva = uscita / 'riserva'
    riserva.mkdir()
    for parte in dati.iterdir():
        if parte.name != 'gnome-shell':
            (riserva / parte.name).symlink_to(parte)
    compileall.compile_dir(uscita / 'apps', quiet=2)


# Avvio ------------------------------------------------------------------------

def scegli():
    corrente = cartella_corrente()
    for nome in ('motivo', 'dettaglio'):
        (corrente / nome).unlink(missing_ok=True)
    sistema, scelta, perche = SISTEMA / 'attuale', None, ''
    try:
        scelta = sistema.resolve() if leggi(sistema / 'impronta') == impronta_shell() else crea(nella_casa())
    except (Exception, SystemExit) as errore:
        print(f'Frentani: la Shell installata non va bene: {errore!r}', file=sys.stderr)
        perche = 'cambiata'
        (corrente / 'dettaglio').write_text(str(errore)[:200])
    if scelta:
        nome, _, volte = leggi(stato('avvii')).partition(' ')
        volte = int(volte) if nome == scelta.name and volte.isdigit() else 0
        if volte >= TENTATIVI:
            scelta, perche = None, 'non-parte'
        else:
            stato('avvii').write_text(f'{scelta.name} {volte + 1}')
    if perche:
        (corrente / 'motivo').write_text(perche)
    base = scelta or (sistema.resolve() if sistema.exists() else None)
    variabili = {'FRENTANI_BUILD': scelta or '',
                 'FRENTANI_DATI': base / ('share' if scelta else 'riserva') if base else ''}
    for lavoro in (prima_volta, lambda: base and accendi_tema(base), lambda: base and accendi_servizi(base)):
        try:
            if lavoro() == 'profilo':
                variabili['DCONF_PROFILE'] = 'frentani'
        except (OSError, ValueError, subprocess.SubprocessError) as errore:
            # Preferenze, tema o servizi mancanti non devono impedire l'accesso.
            print(f'Frentani: {errore!r}', file=sys.stderr)
    return '\n'.join(f'{nome}={shlex.quote(str(valore))}' for nome, valore in variabili.items())


def cartella_corrente():
    posto = Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}') / 'frentani'
    posto.mkdir(exist_ok=True)
    return posto


def motivo():
    return leggi(cartella_corrente() / 'motivo')


# Servizi D-Bus ------------------------------------------------------------------

SEGNO = '# Frentani\n'


def servizi():
    return Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}') / 'dbus-1/services'


def accendi_servizi(costruzione):
    """Il bus parte prima della sessione e non conosce i nostri dati: legge però questa cartella,
    che sparisce spegnendo. Così «Mostra nella cartella» apre File in Frentani e Nautilus in Ubuntu."""
    nostri = list((costruzione / 'share/dbus-1/services').glob('*.service'))
    if nostri:
        servizi().mkdir(parents=True, exist_ok=True)
        for file in nostri:
            (servizi() / file.name).write_text(SEGNO + file.read_text())
        rileggi_servizi()


def spegni_servizi():
    nostri = [f for f in servizi().glob('*.service') if leggi(f).startswith(SEGNO)]
    for file in nostri:
        file.unlink()
    if nostri:
        rileggi_servizi()


def rileggi_servizi():
    if os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
        subprocess.run(['gdbus', 'call', '--session', '--timeout', '5', '--dest', 'org.freedesktop.DBus', '--object-path',
                        '/org/freedesktop/DBus', '--method', 'org.freedesktop.DBus.ReloadConfig'],
                       check=False, capture_output=True, timeout=10)


AVVISI = {
    'cambiata': 'Un aggiornamento di Ubuntu ha cambiato il desktop e Frentani non è ancora compatibile. '
                'Per ora vedi l’aspetto di Ubuntu: app e documenti funzionano come sempre.',
    'non-parte': 'Frentani non è riuscito a partire per due volte. Per ora vedi l’aspetto di Ubuntu: '
                 'app e documenti funzionano come sempre.',
}


def pronta():
    if os.environ.get('FRENTANI_BUILD'):
        stato('avvii').unlink(missing_ok=True)
        return
    # systemd considera avviata la Shell quando finiamo: l'avviso, che può aspettare, va in un figlio.
    if os.fork() == 0:
        try:
            spiega()
        finally:
            os._exit(0)


def spiega():
    dettaglio = leggi(cartella_corrente() / 'dettaglio')
    avvisa(AVVISI.get(motivo(), AVVISI['non-parte']) + (f'\nDettaglio: {dettaglio}' if dettaglio else ''))


def avvisa(testo):
    from gi.repository import Gio, GLib
    Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
        'org.freedesktop.Notifications', '/org/freedesktop/Notifications', 'org.freedesktop.Notifications', 'Notify',
        GLib.Variant('(susssasa{sv}i)', ('Frentani', 0, 'dialog-warning-symbolic', 'Desktop Frentani non attivo', testo,
                                         [], {'urgency': GLib.Variant('y', 2)}, 0)),
        None, Gio.DBusCallFlags.NONE, 30000, None)


# Preferenze -------------------------------------------------------------------

def nostre_chiavi():
    """Percorsi dconf dei valori predefiniti di Frentani."""
    from gi.repository import Gio
    fonte, percorso, chiavi = Gio.SettingsSchemaSource.get_default(), None, set()
    for riga in leggi(FILE / '30_frentani.gschema.override').splitlines():
        if trovato := re.match(r'\[(.+):Frentani\]', riga):
            schema = fonte.lookup(trovato[1], True)
            percorso = schema and schema.get_path()
        elif percorso and (trovato := re.match(r'([a-z0-9-]+)=', riga)):
            chiavi.add(percorso + trovato[1])
    return chiavi


def prima_volta():
    """Frentani ha le sue preferenze: parte da quelle di Ubuntu, senza l'aspetto, e non le tocca più."""
    archivio = cartella('XDG_CONFIG_HOME', '.config') / 'dconf/frentani'
    if archivio.exists():
        return 'profilo'
    env = {k: v for k, v in os.environ.items() if k != 'DCONF_PROFILE'}
    chiavi, gruppo, righe = nostre_chiavi(), '/', []
    for riga in subprocess.run(['dconf', 'dump', '/'], env=env, check=True, capture_output=True,
                               text=True).stdout.splitlines():
        if riga.startswith('['):
            gruppo = f"/{riga[1:-1].strip('/')}/".replace('//', '/')
        nome, uguale, valore = riga.partition('=')
        if gruppo + nome == '/org/gnome/shell/favorite-apps' and valore.startswith('['):
            riga = f'{nome}={profilo.preferite_nostre(ast.literal_eval(valore))}'
        elif uguale and gruppo + nome in chiavi:
            if not nome.endswith(('font-name', 'titlebar-font')):
                continue
            # Chi ha cambiato carattere o misura li ritrova; se la famiglia è quella di Ubuntu vale la nostra.
            riga = riga.replace('Ubuntu Sans Mono', 'IBM Plex Mono').replace('Ubuntu Sans', 'Inter Variable')
        righe.append(riga)
    sorgente = cartella_corrente() / 'preferenze'
    sorgente.mkdir(exist_ok=True)
    (sorgente / 'valori').write_text('\n'.join(righe) + '\n')
    archivio.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['dconf', 'compile', archivio, sorgente], check=True)
    shutil.rmtree(sorgente)
    return 'profilo'


# Tema delle altre app -----------------------------------------------------------

def foglio_utente():
    return cartella('XDG_CONFIG_HOME', '.config') / 'gtk-4.0/gtk.css'


def tavolozza():
    return cartella('XDG_DATA_HOME', '.local/share') / 'org.gnome.Ptyxis/palettes/frentani.palette'


def accento():
    scelto = subprocess.run(['dconf', 'read', '/org/gnome/desktop/interface/accent-color'], check=False,
                            env=dict(os.environ, DCONF_PROFILE='frentani'), capture_output=True, text=True).stdout
    return regola_accento(scelto.strip().strip("'"))


def regola_accento(nome):
    if nome not in ACCENTI:
        return ''
    fondo, sopra = ACCENTI[nome]
    return ('@media (prefers-contrast: no-preference) {\n  :root {\n'
            f'    --accent-bg-color: {fondo}; --accent-fg-color: {sopra};\n'
            '    --accent-color: oklab(from var(--accent-bg-color) var(--standalone-color-oklab));\n  }\n}\n')


def accendi_tema(costruzione):
    if leggi(stato('tema')) == 'spento':
        return
    tema = cartella_corrente() / 'tema/gtk-4.0.css'
    tema.parent.mkdir(exist_ok=True)
    tema.write_text(f'@import url("{(costruzione / "tema/gtk-4.0.css").as_uri()}");\n{accento()}')
    foglio = foglio_utente()
    foglio.parent.mkdir(parents=True, exist_ok=True)
    # Il commento è il segno con cui Impostazioni › Aspetto riconosce la riga.
    foglio.write_text(f'@import url("{tema.as_uri()}"); /* Frentani */\n' + RIGA.sub('', leggi(foglio)))
    tavolozza().parent.mkdir(parents=True, exist_ok=True)
    tavolozza().unlink(missing_ok=True)
    tavolozza().symlink_to(costruzione / 'tema/ptyxis/frentani.palette')


def esci():
    """Toglie servizi e tema: nella sessione Ubuntu tutto torna come prima."""
    spegni_servizi()
    foglio, tema = foglio_utente(), cartella_corrente() / 'tema/gtk-4.0.css'
    testo = leggi(foglio)
    resto = RIGA.sub('', testo)
    if resto != testo:
        stato('tema').write_text('acceso')
        if resto:
            foglio.write_text(resto)
        else:
            foglio.unlink()
    elif tema.exists():
        # L'avevamo acceso noi e la riga non c'è più: l'utente l'ha spento.
        stato('tema').write_text('spento')
    tema.unlink(missing_ok=True)
    # Collegamenti nostri o di Impostazioni: portano a una costruzione che prima o poi sparisce.
    dati = cartella('XDG_DATA_HOME', '.local/share')
    for posto in ('themes/Frentani/gtk-3.0', 'gtksourceview-5/styles', 'org.gnome.Ptyxis/palettes'):
        for file in (dati / posto).glob('*'):
            if file.is_symlink() and '/tema/' in os.readlink(file):
                file.unlink()


if __name__ == '__main__':
    match sys.argv[1:]:
        case ['costruisci']:
            os.umask(0o022)
            print(crea(SISTEMA))
        case ['scegli']:
            print(scegli())
        case ['pronta']:
            pronta()
        case ['esci']:
            esci()
        case _:
            sys.exit(__doc__)
