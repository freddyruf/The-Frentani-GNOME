"""La sessione separata: scelta dei file, valori predefiniti, ritorno alla sessione Ubuntu."""
import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

import costruisci
import sessione

SESSIONE = costruisci.RADICE / 'sessione'
FRENTANI, UBUNTU = 'Frentani:ubuntu:GNOME', 'ubuntu:GNOME'


@pytest.fixture
def casa(tmp_path, monkeypatch):
    """Una casa finta e una Shell finta: niente di vero viene toccato."""
    for nome, dove in {'HOME': 'casa', 'XDG_CONFIG_HOME': 'casa/.config', 'XDG_DATA_HOME': 'casa/.local/share',
                       'XDG_CACHE_HOME': 'casa/.cache', 'XDG_STATE_HOME': 'casa/.local/state',
                       'XDG_RUNTIME_DIR': 'run'}.items():
        (tmp_path / dove).mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv(nome, str(tmp_path / dove))
    (tmp_path / 'run').chmod(0o700)
    # Mai il bus vero dell'utente.
    for nome in ('DCONF_PROFILE', 'DBUS_SESSION_BUS_ADDRESS'):
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setattr(sessione, 'SISTEMA', tmp_path / 'sistema')
    libreria = tmp_path / 'libshell.so'
    libreria.write_text('Shell 50.1')
    monkeypatch.setattr(costruisci, 'LIBSHELL', str(libreria))

    def finta(uscita):
        if 'incompatibile' in libreria.read_text():
            raise costruisci.ShellCambiata('punto di aggancio non trovato')
        shutil.rmtree(uscita, ignore_errors=True)
        for parte in ('share/applications', 'share/icons', 'share/gnome-shell', 'overlay', 'apps'):
            (uscita / parte).mkdir(parents=True)
        shutil.copytree(costruisci.RADICE / 'tema', uscita / 'tema')
    monkeypatch.setattr(costruisci, 'costruisci', finta)
    return tmp_path


def scelta():
    return dict(shlex.split(r)[0].split('=', 1) for r in sessione.scegli().splitlines())


def test_si_usa_la_costruzione_di_sistema_finche_la_shell_e_quella(casa):
    fatta = sessione.crea(sessione.SISTEMA)
    assert scelta()['FRENTANI_BUILD'] == str(fatta) == str((sessione.SISTEMA / 'attuale').resolve())
    assert not (casa / 'casa/.cache/frentani').exists()


def test_se_la_shell_e_cambiata_si_ricostruisce_nella_casa(casa):
    fatta = sessione.crea(sessione.SISTEMA)
    Path(costruisci.LIBSHELL).write_text('Shell 50.2')
    nuova = scelta()['FRENTANI_BUILD']
    assert nuova.startswith(str(casa / 'casa/.cache/frentani')) and nuova != str(fatta)


def test_se_non_si_aggancia_piu_parte_la_shell_di_ubuntu_con_le_nostre_app(casa):
    fatta = sessione.crea(sessione.SISTEMA)
    Path(costruisci.LIBSHELL).write_text('incompatibile')
    s = scelta()
    assert s['FRENTANI_BUILD'] == ''
    # Le voci delle app restano, le estensioni ritoccate no.
    assert s['FRENTANI_DATI'] == str(fatta / 'riserva')
    assert (fatta / 'riserva/applications').is_dir() and not (fatta / 'riserva/gnome-shell').exists()
    assert sessione.motivo() == 'cambiata'
    # L'avviso dice che cosa non ha più trovato, per chi deve correggere.
    avvisi = []
    sessione.avvisa, vero = avvisi.append, sessione.avvisa
    try:
        sessione.spiega()
    finally:
        sessione.avvisa = vero
    assert 'non è ancora compatibile' in avvisi[0] and 'Dettaglio: ' in avvisi[0]
    assert 'punto di aggancio non trovato' in avvisi[0]


def test_dopo_due_avvii_falliti_si_va_sul_sicuro_fino_alla_prossima_costruzione(casa):
    sessione.crea(sessione.SISTEMA)
    assert scelta()['FRENTANI_BUILD'] and scelta()['FRENTANI_BUILD']
    assert scelta()['FRENTANI_BUILD'] == '' and sessione.motivo() == 'non-parte'
    assert scelta()['FRENTANI_BUILD'] == ''
    Path(costruisci.LIBSHELL).write_text('Shell 50.2')
    assert scelta()['FRENTANI_BUILD']


def test_un_avvio_riuscito_azzera_il_conto(casa, monkeypatch):
    sessione.crea(sessione.SISTEMA)
    for _ in range(4):
        monkeypatch.setenv('FRENTANI_BUILD', scelta()['FRENTANI_BUILD'])
        assert os.environ['FRENTANI_BUILD']
        sessione.pronta()


def test_le_costruzioni_vecchie_si_tolgono_ma_non_quella_in_uso(casa):
    prima = sessione.crea(sessione.SISTEMA)
    with subprocess.Popen(['sleep', '20'], env={'FRENTANI_BUILD': str(prima)}) as in_uso:
        Path(costruisci.LIBSHELL).write_text('Shell 50.2')
        sessione.crea(sessione.SISTEMA)
        assert prima.is_dir()
        in_uso.kill()
    Path(costruisci.LIBSHELL).write_text('Shell 50.3')
    ultima = sessione.crea(sessione.SISTEMA)
    assert list((sessione.SISTEMA / 'costruzioni').iterdir()) == [ultima]


def dconf(comando, *altro, profilo=None, ingresso=None):
    env = dict(os.environ, XDG_DATA_DIRS=f"{os.environ['HOME']}/dati:/usr/share")
    if profilo:
        env['DCONF_PROFILE'] = profilo
    return subprocess.run(['dconf', comando, *altro], env=env, input=ingresso, check=True,
                          capture_output=True, text=True).stdout


def test_prima_volta_copia_le_scelte_ma_non_l_aspetto_di_ubuntu(casa):
    sorgente = casa / 'valori'
    sorgente.mkdir()
    (sorgente / 'v').write_text(
        "[org/gnome/desktop/interface]\nicon-theme='Altro'\ngtk-theme='Altro'\ncolor-scheme='prefer-dark'\n"
        "font-name='Ubuntu Sans 13'\nmonospace-font-name='Hack 12'\ntext-scaling-factor=1.25\n"
        "[org/gnome/desktop/input-sources]\nsources=[('xkb', 'it')]\n"
        "[org/gnome/shell]\nfavorite-apps=['org.gnome.Nautilus.desktop', 'steam.desktop']\n")
    vero = casa / 'casa/.config/dconf/user'
    vero.parent.mkdir()
    subprocess.run(['dconf', 'compile', vero, sorgente], check=True)
    prima = vero.read_bytes()
    profili = casa / 'casa/dati/dconf/profile'
    profili.mkdir(parents=True)
    shutil.copy(SESSIONE / 'dconf-profilo', profili / 'frentani')
    sessione.crea(sessione.SISTEMA)
    assert scelta()['DCONF_PROFILE'] == 'frentani'
    nostro = dconf('dump', '/', profilo='frentani')
    assert 'Altro' not in nostro and "color-scheme='prefer-dark'" in nostro and "('xkb', 'it')" in nostro
    assert "favorite-apps=['org.frentani.File.desktop', 'steam.desktop']" in nostro
    # Del carattere resta quello che ha scelto l'utente: la misura, e la famiglia se non è quella di Ubuntu.
    assert "font-name='Inter Variable 13'" in nostro and "monospace-font-name='Hack 12'" in nostro
    assert 'text-scaling-factor=1.25' in nostro
    assert vero.read_bytes() == prima
    # La seconda volta le scelte fatte in Frentani restano.
    fatto = vero.with_name('frentani').read_bytes()
    scelta()
    assert vero.with_name('frentani').read_bytes() == fatto


def test_il_tema_vale_solo_dentro_la_sessione(casa):
    foglio = casa / 'casa/.config/gtk-4.0/gtk.css'
    foglio.parent.mkdir()
    foglio.write_text('label { color: red; }\n')
    sessione.crea(sessione.SISTEMA)
    scelta()
    assert foglio.read_text().startswith('@import') and 'color: red' in foglio.read_text()
    # Il foglio sta nella cartella che sparisce spegnendo: senza corrente non resta in Ubuntu.
    assert str(casa / 'run') in foglio.read_text().splitlines()[0]
    sessione.esci()
    assert foglio.read_text() == 'label { color: red; }\n'
    scelta()
    assert foglio.read_text().startswith('@import')


def test_anche_l_aggancio_fatto_da_impostazioni_si_toglie_uscendo(casa):
    foglio = casa / 'casa/.config/gtk-4.0/gtk.css'
    fatta = sessione.crea(sessione.SISTEMA)
    scelta()
    # Il segno con cui Impostazioni › Aspetto riconosce la riga come nostra.
    assert foglio.read_text().splitlines()[0].endswith('; /* Frentani */')
    foglio.write_text(f'@import url("{(fatta / "tema/gtk-4.0.css").as_uri()}"); /* Frentani */\n')
    editor = casa / 'casa/.local/share/gtksourceview-5/styles'
    editor.mkdir(parents=True)
    (editor / 'frentani.xml').symlink_to(fatta / 'tema/gtksourceview/frentani.xml')
    (editor / 'mio.xml').write_text('mio')
    sessione.esci()
    assert not foglio.exists() and [f.name for f in editor.iterdir()] == ['mio.xml']


def test_il_tema_spento_resta_spento(casa):
    foglio = casa / 'casa/.config/gtk-4.0/gtk.css'
    sessione.crea(sessione.SISTEMA)
    scelta()
    foglio.write_text('')  # l'utente lo spegne da Impostazioni
    sessione.esci()
    scelta()
    assert foglio.read_text() == ''


def test_se_il_tema_non_si_e_acceso_uscire_non_lo_spegne_per_sempre(casa):
    sessione.esci()
    sessione.crea(sessione.SISTEMA)
    scelta()
    assert (casa / 'casa/.config/gtk-4.0/gtk.css').read_text().startswith('@import')


def test_i_servizi_dbus_valgono_solo_nella_sessione(casa):
    """Il bus parte prima di noi e non vede i nostri dati: i servizi vanno nella cartella che rilegge."""
    fatta = sessione.crea(sessione.SISTEMA)
    servizi = fatta / 'share/dbus-1/services'
    servizi.mkdir(parents=True)
    (servizi / 'org.frentani.Prova.service').write_text('[D-BUS Service]\nName=org.frentani.Prova\nExec=/bin/true\n')
    codice = f'''
import sys; sys.path.insert(0, {str(costruisci.RADICE / "strumenti")!r})
from pathlib import Path
import sessione
from gi.repository import Gio, GLib
def nomi():
    return 'org.frentani.Prova' in Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
        'org.freedesktop.DBus', '/', 'org.freedesktop.DBus', 'ListActivatableNames', None, None, 0, 5000, None)[0]
prima = nomi(); sessione.accendi_servizi(Path({str(fatta)!r})); durante = nomi(); sessione.esci(); print(prima, durante, nomi())
'''
    fatto = subprocess.run(['dbus-run-session', '--', 'python3', '-B', '-c', codice], capture_output=True, text=True,
                           check=False, timeout=30)
    assert fatto.stdout.strip() == 'False True False', fatto.stderr


@pytest.fixture(scope='module')
def schemi(tmp_path_factory):
    """Gli schemi del sistema compilati senza e con i nostri valori."""
    cartelle = []
    for nome in ('senza', 'con'):
        cartella = tmp_path_factory.mktemp(nome)
        for file in Path('/usr/share/glib-2.0/schemas').glob('*.*'):
            if file.suffix in ('.xml', '.override'):
                shutil.copy(file, cartella)
        if nome == 'con':
            shutil.copy(SESSIONE / '30_frentani.gschema.override', cartella)
        fatto = subprocess.run(['glib-compile-schemas', cartella], capture_output=True, text=True, check=True)
        assert 'frentani' not in fatto.stderr, fatto.stderr
        cartelle.append(cartella)
    return cartelle


def valori(cartella, desktop):
    env = dict(os.environ, XDG_CURRENT_DESKTOP=desktop, GSETTINGS_BACKEND='memory', GSETTINGS_SCHEMA_DIR=str(cartella))
    uscita = subprocess.run(['gsettings', 'list-recursively'], env=env, capture_output=True, text=True, check=True)
    righe = (r.split(' ', 2) for r in uscita.stdout.splitlines())
    return {f'{schema} {chiave}': valore for schema, chiave, valore in righe}


def test_nella_sessione_ubuntu_non_cambia_nessun_valore(schemi):
    senza, con = schemi
    assert len(valori(con, UBUNTU)) > 1000
    assert valori(senza, UBUNTU) == valori(con, UBUNTU)
    assert valori(senza, 'GNOME-Greeter:GNOME') == valori(con, 'GNOME-Greeter:GNOME')


def test_nella_sessione_frentani_valgono_i_nostri(schemi):
    v = valori(schemi[1], FRENTANI)
    assert v['org.gnome.desktop.interface icon-theme'] == "'Frentani'"
    assert v['org.gnome.desktop.interface font-name'] == "'Inter Variable 11'"
    assert v['org.gnome.shell.extensions.ding start-corner'] == "'top-left'"
    assert v['org.gnome.shell.extensions.tiling-assistant window-gap'] == '8'
    assert v['org.gnome.shell.extensions.tiling-assistant single-screen-gap'] == '8'
    assert "'org.frentani.File.desktop'" in v['org.gnome.shell favorite-apps']
    # Quello che non diciamo noi resta come in Ubuntu.
    assert v['org.gnome.desktop.interface cursor-theme'] == "'Yaru'"
    assert v['org.gnome.desktop.wm.preferences button-layout'] == "':minimize,maximize,close'"


def test_spegnere_il_tema_da_impostazioni_lo_spegne_anche_in_frentani(schemi, casa):
    """In Frentani il nostro tema è il valore predefinito: rimettere quello non basta a spegnerlo."""
    codice = f'''
import sys; sys.path.insert(0, {str(costruisci.RADICE / "apps")!r})
import aggancio_tema as a
from gi.repository import Gio
a.metti_chiavi({str(casa)!r}); a.rimetti_chiavi({str(casa)!r})
print(Gio.Settings.new('org.gnome.desktop.interface').get_string('gtk-theme'),
      Gio.Settings.new('org.gnome.TextEditor').get_string('style-scheme'))
'''
    fatto = subprocess.run(['python3', '-B', '-c', codice], capture_output=True, text=True, check=True, env=dict(
        os.environ, XDG_CURRENT_DESKTOP=FRENTANI, GSETTINGS_BACKEND='keyfile', GSETTINGS_SCHEMA_DIR=str(schemi[1])))
    assert fatto.stdout.split() == ['Yaru', 'Adwaita']


def test_le_cartelle_si_aprono_con_file_solo_in_frentani(casa):
    fatta = sessione.crea(sessione.SISTEMA)
    voci = fatta / 'share/applications'
    (voci / 'org.frentani.File.desktop').write_text(
        '[Desktop Entry]\nType=Application\nName=File\nExec=true %U\nMimeType=inode/directory;\n')
    codice = "import gi; from gi.repository import Gio; print(Gio.AppInfo.get_default_for_type('inode/directory', False).get_id())"

    def predefinita(desktop, dati):
        return subprocess.run(['python3', '-c', codice], capture_output=True, text=True, check=True, env=dict(
            os.environ, XDG_CURRENT_DESKTOP=desktop, XDG_DATA_DIRS=dati)).stdout.strip()
    assert predefinita(FRENTANI, f'{fatta}/share:/usr/share') == 'org.frentani.File.desktop'
    assert predefinita(UBUNTU, '/usr/share') == 'org.gnome.Nautilus.desktop'


def test_le_animazioni_sono_piu_svelte_solo_in_frentani(tmp_path):
    (tmp_path / 'gnome-shell').write_text('#!/bin/sh\necho "$1 $GNOME_SHELL_SLOWDOWN_FACTOR"\n')
    (tmp_path / 'gnome-shell').chmod(0o755)

    def velocita(**env):
        return subprocess.run([SESSIONE / 'frentani-shell'], capture_output=True, text=True, check=True,
                              env={'PATH': f'{tmp_path}:/usr/bin', **env}).stdout.strip()
    assert velocita(FRENTANI_BUILD='/x') == '--mode=frentani 0.7'
    assert velocita(FRENTANI_BUILD='/x', GNOME_SHELL_SLOWDOWN_FACTOR='1') == '--mode=frentani 1'
    assert velocita() == '--mode=ubuntu'


def test_i_file_della_sessione_sono_validi():
    def sbagli(file):
        esito = subprocess.run(['desktop-file-validate', file], capture_output=True, text=True, check=False).stdout
        return [r.split(': ', 1)[1] for r in esito.splitlines()]
    # DesktopNames è di GDM: il controllo lo segna anche nel file di Ubuntu.
    assert sbagli(SESSIONE / 'frentani.desktop') == sbagli('/usr/share/wayland-sessions/ubuntu.desktop')
    for avvio in ('frentani-sessione', 'frentani-shell'):
        subprocess.run(['sh', '-n', SESSIONE / avvio], check=True)
        assert os.access(SESSIONE / avvio, os.X_OK)
