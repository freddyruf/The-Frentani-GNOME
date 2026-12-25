"""Profilo isolato: le prove non toccano le impostazioni vere dell'utente."""
import contextlib
import fcntl
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Ordine del dock in Figma (30:406). Per le prove: app finte che chiedono le
# icone con gli stessi nomi delle app vere.
APP_DI_PROVA = {
    'file': 'org.gnome.Nautilus', 'browser-web': 'app.zen_browser.zen',
    'posta': 'org.mozilla.thunderbird_esr', 'terminale': 'org.gnome.Ptyxis',
    'editor-testo': 'org.gnome.TextEditor', 'musica': str(Path(__file__).resolve().parents[2] / 'Icone/app/giradischi.svg'),
    'software': 'io.github.kolunmi.Bazaar', 'impostazioni': 'org.gnome.Settings',
}


# Nel desktop di prova le app di GNOME che abbiamo rifatto lasciano il posto alle nostre.
NOSTRE = {'org.gnome.Nautilus.desktop': 'org.frentani.File.desktop',
          'org.gnome.Settings.desktop': 'org.frentani.Impostazioni.desktop',
          'net.nokyan.Resources.desktop': 'org.frentani.Risorse.desktop'}


def preferite_nostre(preferite):
    return list(dict.fromkeys(NOSTRE.get(p, p) for p in preferite))


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from aggancio_tema import attacca as metti_tema  # noqa: E402  la stessa che usa Impostazioni › Aspetto

IMPOSTAZIONI_TEMA = [
    '[org/gnome/desktop/interface]',
    "font-name='Inter Variable 11'",
    "document-font-name='Inter Variable 11'",
    "monospace-font-name='IBM Plex Mono 11'",
    "gtk-theme='Frentani'",
    '[org/gnome/Ptyxis]',
    "default-profile-uuid='frentani'",
    "profile-uuids=['frentani']",
    "interface-style='system'",
    '[org/gnome/Ptyxis/Profiles/frentani]',
    "label='Frentani'",
    "palette='frentani'",
    '[org/gnome/TextEditor]',
    "style-scheme='frentani'",
    'show-line-numbers=true',
]


def prepara(base, build, app_di_prova=False, finestra=None, altre_shell=(), animazioni=False):
    base, build = Path(base), Path(build)
    cartelle = {nome: base / nome for nome in ('home', 'config', 'data', 'cache', 'run')}
    for cartella in cartelle.values():
        cartella.mkdir(parents=True, exist_ok=True)
    cartelle['run'].chmod(0o700)
    (cartelle['home'] / 'Desktop').mkdir(exist_ok=True)

    # I caratteri installati per l'utente devono vedersi anche nel profilo isolato.
    caratteri = Path.home() / '.local/share/fonts'
    if caratteri.is_dir() and not (cartelle['data'] / 'fonts').exists():
        (cartelle['data'] / 'fonts').symlink_to(caratteri)

    sfondo = (build / 'overlay/ui/frentani/immagini/sfondo.jpg').resolve().as_uri()
    valori = [
        '[org/gnome/desktop/background]',
        f"picture-uri='{sfondo}'",
        f"picture-uri-dark='{sfondo}'",
        "picture-options='zoom'",
        *IMPOSTAZIONI_TEMA[:5],
        f'enable-animations={str(animazioni).lower()}',
        "icon-theme='Frentani'",
        *IMPOSTAZIONI_TEMA[5:],
        '[org/gnome/settings-daemon/plugins/color]',
        'night-light-enabled=true',
        '[org/gnome/shell/extensions/ding]',
        "show-home=false",
        "start-corner='top-left'",
        '[org/gnome/shell/extensions/tiling-assistant]',
        'window-gap=8',
        'single-screen-gap=8',
        '[org/gnome/shell]',
        "welcome-dialog-last-shown-version='999'",
    ]
    if app_di_prova:
        applicazioni = cartelle['data'] / 'applications'
        applicazioni.mkdir(exist_ok=True)
        for nome, icona in APP_DI_PROVA.items():
            (applicazioni / f'frentani-prova-{nome}.desktop').write_text(
                f'[Desktop Entry]\nType=Application\nName={nome}\n'
                f'Exec=true\nIcon={icona}\n')
        preferiti = ', '.join(f"'frentani-prova-{n}.desktop'" for n in APP_DI_PROVA)
        valori.append(f'favorite-apps=[{preferiti}]')
        if finestra:
            # Non preferita: compare nel dock solo quando è aperta.
            (applicazioni / 'org.frentani.Prova.desktop').write_text(
                '[Desktop Entry]\nType=Application\nName=Prova finestre\n'
                f'Exec=gjs -m "{finestra}"\nIcon=org.gnome.Calculator\n')
        (cartelle['home'] / '.config').mkdir(exist_ok=True)
    metti_tema(cartelle['config'], cartelle['data'])
    # Le cartelle si aprono con il nostro File, solo in questo profilo.
    (cartelle['config'] / 'mimeapps.list').write_text(
        '[Default Applications]\ninode/directory=org.frentani.File.desktop\n')
    # dconf, come nel sistema vero: con un file semplice la Shell e le icone
    # della scrivania si cancellano a vicenda le impostazioni.
    sorgente = base / 'impostazioni'
    sorgente.mkdir(exist_ok=True)
    (sorgente / 'valori').write_text('\n'.join([*valori, *altre_shell]) + '\n')
    (cartelle['config'] / 'dconf').mkdir(exist_ok=True)
    subprocess.run(['dconf', 'compile', str(cartelle['config'] / 'dconf/user'),
                    str(sorgente)], check=True)

    dati = os.environ.get('XDG_DATA_DIRS', '/usr/local/share:/usr/share')
    # Le variabili della sessione Frentani porterebbero la prova sulle preferenze vere.
    env = {k: v for k, v in os.environ.items() if k not in (
        'DISPLAY', 'WAYLAND_DISPLAY', 'DCONF_PROFILE', 'FRENTANI_BUILD', 'FRENTANI_DATI')}
    env.update(
        HOME=str(cartelle['home']),
        XDG_CONFIG_HOME=str(cartelle['config']),
        XDG_DATA_HOME=str(cartelle['data']),
        XDG_CACHE_HOME=str(cartelle['cache']),
        XDG_DATA_DIRS=f"{(build / 'share').resolve()}:{dati}",
        XDG_CURRENT_DESKTOP='Frentani:ubuntu:GNOME',
        GSETTINGS_BACKEND='dconf',
        G_RESOURCE_OVERLAYS=f"/org/gnome/shell={(build / 'overlay').resolve()}",
    )
    comando = ['dbus-run-session', '--', 'gnome-shell', '--wayland', '--mode=frentani']
    return env, comando


def nella_sessione(env, base):
    """La finestra di prova si apre nella sessione vera (schermo e audio), ma con una
    cartella di servizio sua: con quella vera il portale dei file dell'anteprima prende il
    posto di quello di sistema, e poi le app Flatpak non partono più."""
    vera = Path(os.environ['XDG_RUNTIME_DIR'])
    env.update(XDG_RUNTIME_DIR=str(Path(base) / 'run'),
               WAYLAND_DISPLAY=str(vera / os.environ.get('WAYLAND_DISPLAY', 'wayland-0')),
               PIPEWIRE_RUNTIME_DIR=str(vera), PULSE_SERVER=f'unix:{vera}/pulse/native')
    if 'DISPLAY' in os.environ:
        env['DISPLAY'] = os.environ['DISPLAY']


@contextlib.contextmanager
def turno(posti=2):
    """Al massimo due Shell di prova alla volta su tutto il computer: ognuna usa 27 dei 128
    osservatori inotify dell'utente, e finirli guasterebbe i programmi aperti."""
    file = [open(Path(os.environ.get('XDG_RUNTIME_DIR', tempfile.gettempdir())) / f'frentani-prova-{n}', 'w')
            for n in range(posti)]
    try:
        while True:
            for f in file:
                with contextlib.suppress(BlockingIOError):
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    yield
                    return
            time.sleep(.3)
    finally:
        for f in file:
            f.close()


def esegui_senza_schermo(env, comando, registro, secondi=40, schermo='1920x1080'):
    env = dict(env, XDG_RUNTIME_DIR=str(Path(env['HOME']).parent / 'run'))
    with turno(), open(registro, 'w') as uscita:
        subprocess.run(
            ['timeout', '-k', '5', str(secondi), *comando, '--headless', '--no-x11',
             *(x for misura in schermo.split() for x in ('--virtual-monitor', misura)), '--wayland-display=frentani-prova'],
            env=env, stdout=uscita, stderr=subprocess.STDOUT, check=False)
    return Path(registro).read_text(errors='replace')
