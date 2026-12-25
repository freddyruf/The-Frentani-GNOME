"""Il .deb: si estrae in una cartella temporanea e si prova da lì. Non si installa niente."""
import json
import os
import pwd
import re
import shutil
import socket
import subprocess
from pathlib import Path

import pytest

import costruisci
import impacchetta
import profilo
import servizi_finti

SONDA = """
import GioP from 'gi://Gio';
import GLibP from 'gi://GLib';
import ShellP from 'gi://Shell';
GLibP.timeout_add(0, 8000, () => {
    const base = GLibP.getenv('PROVA');
    const faccia = new GioP.Settings({schema_id: 'org.gnome.desktop.interface'});
    const stato = {
        modo: sessionMode.currentMode,
        dock: layoutManager.uiGroup.get_children().length > 0 && !!panel.get_stage() && JSON.stringify(
            layoutManager._trackedActors.map(a => `${a.actor.style_class ?? ''} ${a.actor.name ?? ''}`)),
        icone: faccia.get_string('icon-theme'), carattere: faccia.get_string('font-name'),
        schema: faccia.get_string('color-scheme'),
        preferite: global.settings.get_strv('favorite-apps'),
        trovate: ShellP.AppSystem.get_default().get_installed().map(a => a.get_id()).filter(i => i.includes('frentani')),
        estensioni: [...extensionManager._extensions.values()].map(e => [e.uuid, e.state, e.path]),
        avvisi: messageTray.getSources().flatMap(s => s.notifications.map(n => n.title)),
    };
    GLibP.file_set_contents(`${base}/stato.json`, JSON.stringify(stato));
    const uscita = GioP.File.new_for_path(`${base}/sessione.png`).replace(null, false, 0, null);
    new ShellP.Screenshot().screenshot(false, uscita, () => { uscita.close(null); global.context.terminate(); });
    return false;
});
"""


@pytest.fixture(scope='module')
def deb(tmp_path_factory):
    return impacchetta.impacchetta(tmp_path_factory.mktemp('deb'))


@pytest.fixture(scope='module')
def radice(deb, tmp_path_factory):
    cartella = tmp_path_factory.mktemp('estratto')
    subprocess.run(['dpkg-deb', '-x', deb, cartella], check=True)
    return cartella


def campo(deb, nome):
    return subprocess.run(['dpkg-deb', '-f', deb, nome], capture_output=True, text=True, check=True).stdout.strip()


def test_tutto_e_di_root_e_niente_va_sopra_ai_file_di_ubuntu(deb, radice):
    righe = subprocess.run(['dpkg-deb', '-c', deb], capture_output=True, text=True, check=True).stdout.splitlines()
    assert all(r.split()[1] == 'root/root' for r in righe)
    file = [f'/{f.relative_to(radice)}' for f in radice.rglob('*') if not f.is_dir()]
    presi = subprocess.run(['dpkg-query', '-S', *file], capture_output=True, text=True, check=False).stdout
    assert [r for r in presi.splitlines() if not r.startswith('desktop-frentani')] == []


def test_nessun_dato_personale(radice):
    io = pwd.getpwuid(os.getuid())
    nome = io.pw_gecos.split(',')[0]
    parole = {'/home/', io.pw_name, socket.gethostname(), *(p for p in re.split(r'\W+', nome) if len(p) > 3)}
    posta = subprocess.run(['git', 'config', '--global', 'user.email'], capture_output=True, text=True, check=False).stdout
    parole |= {posta.strip()} - {''}
    trovati = []
    for file in (f for f in radice.rglob('*') if f.is_file()):
        dentro = file.read_bytes().lower() + str(file.relative_to(radice)).lower().encode()
        for parola in parole:
            if parola.lower().encode() in dentro:
                trovati.append((str(file.relative_to(radice)), 'percorso' if parola == '/home/' else 'nome'))
    assert trovati == []


def test_le_app_non_di_sistema_tengono_la_loro_icona(radice, tmp_path):
    disegni = {f.stem for f in (radice / 'usr/share/frentani/Icone/app').iterdir()}
    assert 'file' in disegni and 'mostra-applicazioni' in disegni
    assert not disegni & {'chat', 'giochi', 'browser-web', 'posta', 'torrent', 'sintetizzatore'}


def test_le_dipendenze_dichiarano_ogni_libreria_delle_app(deb, radice):
    dichiarate = campo(deb, 'Depends') + campo(deb, 'Recommends')
    moduli = set()
    for file in (radice / 'usr/share/frentani/frentani').rglob('*.py'):
        for riga in re.findall(r'from gi\.repository import ([\w, ]+)', file.read_text()):
            moduli |= {m.strip() for m in riga.split(',')}
    mancanti = []
    for modulo in moduli:
        trovati = sorted(Path('/usr/lib/x86_64-linux-gnu/girepository-1.0').glob(f'{modulo}-*.typelib'))
        padroni = {subprocess.run(['dpkg-query', '-S', t], capture_output=True, text=True, check=True).stdout.split(':')[0]
                   for t in trovati}
        # Le librerie di base arrivano con GTK.
        if not any(p in dichiarate or p.startswith(('gir1.2-glib', 'gir1.2-pango', 'gir1.2-freedesktop', 'libgirepository'))
                   for p in padroni):
            mancanti.append((modulo, padroni))
    assert mancanti == []


def test_voci_unita_e_script_sono_validi(deb, radice, tmp_path):
    unita = tmp_path / 'unita'
    shutil.copytree('/usr/lib/systemd/user', unita, symlinks=True)
    shutil.copytree(radice / 'usr/lib/systemd/user', unita, dirs_exist_ok=True)
    for conf in unita.rglob('frentani.shell.conf'):
        # Gli eseguibili sono nella cartella estratta, non nel sistema.
        conf.write_text(conf.read_text().replace('/usr/libexec/frentani', f'{radice}/usr/libexec/frentani'))
    esito = subprocess.run(['systemd-analyze', '--user', 'verify', 'gnome-session@frentani.target',
                            'org.gnome.Shell@frentani.service'], capture_output=True, text=True, check=False,
                           env=dict(os.environ, SYSTEMD_UNIT_PATH=str(unita)))
    # Il percorso della prova può contenere «frentani»: contano solo i nomi delle unità.
    assert 'rentani' not in esito.stderr.replace(str(unita), ''), esito.stderr
    assert esito.returncode == 0, esito.stderr
    controllo = tmp_path / 'controllo'
    subprocess.run(['dpkg-deb', '-e', deb, controllo], check=True)
    for script in ('postinst', 'prerm', 'postrm'):
        subprocess.run(['sh', '-n', controllo / script], check=True)
        assert os.access(controllo / script, os.X_OK)


def ambiente(radice, base):
    """La sessione come la prepara GDM, ma in una casa finta, senza systemd e senza schermo."""
    finti = base / 'bin'
    finti.mkdir(parents=True)
    (finti / 'systemctl').write_text('#!/bin/sh\necho "$@" >> "$PROVA/systemctl.txt"\n')
    (finti / 'gnome-session').write_text(
        '#!/bin/sh\nenv > "$PROVA/ambiente.txt"\n'
        f'timeout -k 5 45 "{radice}/usr/libexec/frentani/frentani-shell" --headless --no-x11 --wayland '
        '--virtual-monitor 1920x1080 --wayland-display=frentani-prova\n')
    for f in finti.iterdir():
        f.chmod(0o755)
    schemi = base / 'schemi'
    schemi.mkdir()
    for cartella in (Path('/usr/share/glib-2.0/schemas'), radice / 'usr/share/glib-2.0/schemas'):
        for file in cartella.iterdir():
            if file.suffix in ('.xml', '.override'):
                (schemi / file.name).write_text(file.read_text().replace('/var/lib/frentani', str(base / 'sistema')))
    # Niente ricerca dei computer in rete: resterebbe accesa dopo la prova.
    (schemi / '99_prova.gschema.override').write_text("[org.gnome.system.wsdd]\ndisplay-mode='disabled'\n")
    subprocess.run(['glib-compile-schemas', schemi], capture_output=True, check=True)
    casa = base / 'casa'
    for c in ('.config', '.cache', '.local/share', '.local/state', 'Desktop', '../run'):
        (casa / c).mkdir(parents=True, exist_ok=True)
    (base / 'run').chmod(0o700)
    env = {k: os.environ[k] for k in ('LANG', 'USER', 'LOGNAME') if k in os.environ}
    env.update(HOME=str(casa), XDG_RUNTIME_DIR=str(base / 'run'), PATH=f'{finti}:/usr/bin:/bin', PROVA=str(base),
               XDG_CURRENT_DESKTOP=FRENTANI, DESKTOP_SESSION='frentani', XDG_SESSION_TYPE='wayland',
               GSETTINGS_SCHEMA_DIR=str(schemi), FRENTANI_SISTEMA=str(base / 'sistema'),
               XDG_DATA_DIRS=f'{radice}/usr/share:/usr/local/share:/usr/share')
    return env


FRENTANI = 'Frentani:ubuntu:GNOME'


def strumento(radice, env, comando):
    return subprocess.run(['python3', '-B', radice / 'usr/share/frentani/frentani/strumenti/sessione.py', comando],
                          env=env, capture_output=True, text=True, check=False)


def avvia(radice, env, base):
    (base / 'stato.json').unlink(missing_ok=True)
    with servizi_finti.servizi(base / 'finti') as (finti, _), profilo.turno():
        env = {**env, **finti}
        fatto = subprocess.run(['dbus-run-session', '--', radice / 'usr/libexec/frentani/frentani-sessione'], env=env,
                               capture_output=True, text=True, check=False, timeout=100, errors='replace')
    registro = fatto.stdout + fatto.stderr
    (base / 'registro.txt').write_text(registro)
    stato = base / 'stato.json'
    return json.loads(stato.read_text()) if stato.exists() else None, registro


def test_la_sessione_parte_dai_file_del_pacchetto(radice, tmp_path):
    env = ambiente(radice, tmp_path)
    fatto = strumento(radice, env, 'costruisci')
    assert fatto.returncode == 0, fatto.stderr
    costruzione = Path(fatto.stdout.strip())
    main = costruzione / 'overlay/ui/main.js'
    main.write_text(main.read_text() + SONDA)
    stato, registro = avvia(radice, env, tmp_path)
    assert stato, registro[-4000:]
    shutil.copy(tmp_path / 'sessione.png', costruisci.RADICE / 'prove/ultima-sessione.png')
    assert stato['modo'] == 'frentani' and 'frentani-dock' in stato['dock']
    assert stato['icone'] == 'Frentani' and stato['carattere'] == 'Inter Variable 11'
    assert 'org.frentani.File.desktop' in stato['preferite'] and 'org.frentani.File.desktop' in stato['trovate']
    ding = next(e for e in stato['estensioni'] if e[0] == 'ding@rastersoft.com')
    assert ding[1] == 1 and ding[2].startswith(str(tmp_path / 'sistema'))
    assert not any('ubuntu-dock' in e[0] and e[1] == 1 for e in stato['estensioni'])
    assert 'JS ERROR' not in registro, [r for r in registro.splitlines() if 'JS ERROR' in r]
    # Le variabili arrivano a gnome-session, che le passa a D-Bus e systemd. Quella degli overlay no.
    ambienti = (tmp_path / 'ambiente.txt').read_text()
    assert 'DCONF_PROFILE=frentani\n' in ambienti and f'XDG_DATA_DIRS={costruzione}/share:' in ambienti
    assert 'G_RESOURCE_OVERLAYS' not in ambienti


def test_con_una_shell_cambiata_parte_quella_di_ubuntu_e_avvisa(radice, tmp_path):
    altra = tmp_path / 'altra'
    shutil.copytree(radice, altra, symlinks=True)
    codice = altra / 'usr/share/frentani/frentani/strumenti/costruisci.py'
    env = ambiente(altra, tmp_path)
    assert strumento(altra, env, 'costruisci').returncode == 0
    codice.write_text(codice.read_text().replace("AGGANCIO = '    overview.init();", "AGGANCIO = '    nonCePiu();"))
    fatto = strumento(altra, env, 'costruisci')
    assert fatto.returncode != 0 and (tmp_path / 'sistema/attuale').exists()
    overlay = tmp_path / 'solo-sonda/ui'
    overlay.mkdir(parents=True)
    (overlay / 'main.js').write_text(costruisci.originale('ui/main.js') + SONDA)
    env['G_RESOURCE_OVERLAYS'] = f'/org/gnome/shell={overlay.parent}'
    avviso = tmp_path / 'bin/gnome-session'
    avviso.write_text(avviso.read_text().replace(
        'timeout', f'(sleep 5; python3 -B "{codice.parent}/sessione.py" pronta) &\ntimeout', 1))
    stato, registro = avvia(altra, env, tmp_path)
    assert stato, registro[-4000:]
    shutil.copy(tmp_path / 'sessione.png', costruisci.RADICE / 'prove/ultima-sessione-riserva.png')
    assert stato['modo'] == 'ubuntu' and 'org.frentani.File.desktop' in stato['trovate']
    assert 'Desktop Frentani non attivo' in stato['avvisi']
    assert not any(str(tmp_path / 'sistema') in e[2] for e in stato['estensioni'])


def test_una_shell_che_non_parte_porta_alla_riserva_al_terzo_accesso(radice, tmp_path):
    env = ambiente(radice, tmp_path)
    costruzione = Path(strumento(radice, env, 'costruisci').stdout.strip())
    (costruzione / 'overlay/ui/frentani/index.js').write_text('questo non è JavaScript')
    for _ in range(2):
        stato, registro = avvia(radice, env, tmp_path)
        assert stato is None and f'FRENTANI_BUILD={costruzione}\n' in (tmp_path / 'ambiente.txt').read_text()
    scelta = strumento(radice, env, 'scegli').stdout
    assert "FRENTANI_BUILD=''" in scelta


@pytest.mark.parametrize('modulo', costruisci.APP)
def test_le_app_partono_dal_pacchetto(radice, tmp_path, modulo):
    env = ambiente(radice, tmp_path)
    costruzione = Path(strumento(radice, env, 'costruisci').stdout.strip())
    voce = (costruzione / f'share/applications/{costruisci.APP[modulo][0]}.desktop').read_text()
    comando = re.search(r'(?m)^Exec=(.*?)( %\w)?$', voce)[1]
    if modulo == 'accesso_rete':  # senza un indirizzo si chiude subito, apposta
        comando += ' http://127.0.0.1:9/'
    dentro = f"""gnome-shell --headless --no-x11 --mode=user --wayland-display=banco --virtual-monitor 1280x800 >/dev/null 2>&1 & shell=$!
for i in $(seq 100); do [ -S "$XDG_RUNTIME_DIR/banco" ] && break; sleep .1; done; sleep 1
WAYLAND_DISPLAY=banco GDK_BACKEND=wayland GSK_RENDERER=cairo timeout -k 2 5 {comando}; esito=$?; kill $shell; exit $esito"""
    env.update(XDG_DATA_DIRS=f"{costruzione}/share:{env['XDG_DATA_DIRS']}", GSETTINGS_BACKEND='memory')
    with servizi_finti.servizi(tmp_path / 'finti') as (finti, _), profilo.turno():
        fatto = subprocess.run(['dbus-run-session', '--', 'sh', '-c', dentro], env={**env, **finti}, capture_output=True, text=True,
                               check=False, timeout=60)
    # 124: era ancora aperta quando il tempo è finito.
    assert fatto.returncode == 124, fatto.stderr[-3000:]
    assert 'Traceback' not in fatto.stderr, fatto.stderr[-3000:]


# Il sistema vero in sola lettura, con sopra una cartella temporanea: qui si può installare davvero.
def sistema_finto(base):
    # Senza rete, senza bus, senza la casa dell'utente.
    comando = ['bwrap', '--unshare-all', '--die-with-parent', '--clearenv', '--setenv', 'PATH', '/usr/sbin:/usr/bin:/sbin:/bin', '--uid', '0', '--gid', '0']
    for cima, dentro in {'usr': ('share', 'lib/systemd', 'lib/gnome-shell', 'libexec', 'bin'), 'etc': ('alternatives',),
                         'var': ('lib/dpkg', 'cache/fontconfig', 'log')}.items():
        sopra = base / cima
        # Le cartelle rifatte sopra sono nostre, quindi dpkg ci può scrivere. I file restano quelli veri.
        for radice in dentro:
            for dove, cartelle, _file in os.walk(f'/{cima}/{radice}'):
                (sopra / Path(dove).relative_to(f'/{cima}')).mkdir(parents=True, exist_ok=True)
        (base / f'{cima}-lavoro').mkdir()
        comando += ['--overlay-src', f'/{cima}', '--overlay', sopra, base / f'{cima}-lavoro', f'/{cima}']
    for file in ('lib/dpkg/lock', 'lib/dpkg/lock-frontend', 'lib/dpkg/triggers/Lock', 'log/dpkg.log', 'log/alternatives.log'):
        (base / 'var' / file).touch()
    # File che si riscrivono sul posto: serve una copia nostra.
    for file in ('var/lib/dpkg/status', 'var/lib/dpkg/triggers/File', 'var/lib/dpkg/triggers/Unincorp',
                 'var/lib/dpkg/alternatives/gdm-theme.gresource',
                 'usr/share/gnome-shell/extensions/ding@rastersoft.com/extension.js'):
        shutil.copyfile(f'/{file}', base / file)
    for c in ('bin', 'sbin', 'lib', 'lib64'):
        comando += ['--symlink', f'usr/{c}', f'/{c}']
    return [*comando, '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '--tmpfs', '/run', '--tmpfs', '/root',
            '--setenv', 'HOME', '/root']


GIRO = r"""
export LC_ALL=C.UTF-8 DEBIAN_FRONTEND=noninteractive
foto() { find /usr /etc /var/lib -xdev \( -path /var/lib/dpkg -o -name __pycache__ -o -path /var/lib/apparmor \) -prune -o \( -type f -o -type l \) -print 2>/dev/null | sort; }
foto > /tmp/prima
dpkg -i /pacchetto.deb > /tmp/installa 2>&1 || { cat /tmp/installa; exit 10; }
cat /tmp/installa
A=$(readlink /var/lib/frentani/attuale); [ -f "$A/overlay/ui/frentani/index.js" ] || exit 11
XDG_CURRENT_DESKTOP=Frentani:ubuntu:GNOME GSETTINGS_BACKEND=memory gsettings get org.gnome.desktop.interface icon-theme | grep -q Frentani || exit 12
XDG_CURRENT_DESKTOP=ubuntu:GNOME GSETTINGS_BACKEND=memory gsettings get org.gnome.desktop.interface icon-theme | grep -q "'Yaru'" || exit 13
fc-list | grep -q truetype/frentani/Michroma || exit 14
# Ubuntu aggiorna la Shell: dpkg chiama il nostro trigger.
echo '// nuova' >> /usr/share/gnome-shell/extensions/ding@rastersoft.com/extension.js
dpkg-trigger --no-await /usr/share/gnome-shell/extensions && dpkg --triggers-only desktop-frentani || exit 15
B=$(readlink /var/lib/frentani/attuale); [ "$A" != "$B" ] && [ ! -d "$A" ] || exit 16
# Una Shell che non riconosciamo non deve fermare apt, e l'ultima costruzione resta.
mv /usr/lib/gnome-shell/libshell-18.so /tmp/ && dpkg-trigger --no-await /usr/lib/gnome-shell
dpkg --triggers-only desktop-frentani || exit 17
[ -d "$(readlink /var/lib/frentani/attuale)" ] || exit 18
mv /tmp/libshell-18.so /usr/lib/gnome-shell/
# Schermata di accesso: come nella guida, accesa e poi tolta dalla disinstallazione.
L=/usr/share/gnome-shell/gdm-theme.gresource
update-alternatives --install $L gdm-theme.gresource /usr/share/frentani/accesso/gdm-theme.gresource 5
readlink -f $L | grep -q Yaru || exit 19
update-alternatives --set gdm-theme.gresource /usr/share/frentani/accesso/gdm-theme.gresource
readlink -f $L | grep -q frentani || exit 20
update-alternatives --auto gdm-theme.gresource; readlink -f $L | grep -q Yaru || exit 21
update-alternatives --set gdm-theme.gresource /usr/share/frentani/accesso/gdm-theme.gresource
dpkg -r desktop-frentani || exit 22
readlink -f $L | grep -q Yaru || exit 23
foto > /tmp/dopo; diff /tmp/prima /tmp/dopo || exit 24
"""


@pytest.mark.skipif(Path('/var/lib/frentani').exists(),
                    reason='Frentani è installato qui: il sistema finto lo eredita e dpkg non può sovrascriverlo')
def test_installa_aggiorna_e_disinstalla_in_un_sistema_finto(deb, tmp_path):
    fatto = subprocess.run([*sistema_finto(tmp_path), '--ro-bind', deb, '/pacchetto.deb', 'sh', '-c', GIRO],
                           capture_output=True, text=True, check=False, timeout=120)
    assert fatto.returncode == 0, (fatto.returncode, fatto.stdout[-3000:], fatto.stderr[-3000:])
