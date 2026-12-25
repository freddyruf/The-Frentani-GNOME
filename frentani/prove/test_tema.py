"""Il tema delle app: si carica senza errori e si legge."""
import re
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gtk  # noqa: E402

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / 'strumenti'))
import profilo  # noqa: E402

TEMA = RADICE / 'tema'
CSS = (TEMA / 'gtk-4.0.css').read_text()


def luce(colore):
    canali = [int(colore[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canali)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrasto(a, b):
    chiaro, scuro = sorted((luce(a), luce(b)), reverse=True)
    return (chiaro + 0.05) / (scuro + 0.05)


def variabili():
    chiare, scure = (dict(re.findall(r'--([\w-]+): (#\w{6})', blocco))
                     for blocco in re.findall(r':root \{(.*?)\}', CSS, re.S))
    return chiare, {**chiare, **scure}


def test_il_foglio_si_carica_senza_errori(tmp_path):
    profilo.metti_tema(tmp_path / 'config', tmp_path / 'data')
    errori = []
    foglio = Gtk.CssProvider()
    foglio.connect('parsing-error', lambda _f, dove, e: errori.append(f'{dove.to_string()} {e.message}'))
    foglio.load_from_path(str(tmp_path / 'config/gtk-4.0/gtk.css'))
    assert not errori
    assert '--window-bg-color' in foglio.to_string() or 'boxed-list' in foglio.to_string()


def test_testo_leggibile_in_chiaro_e_scuro():
    for v in variabili():
        for parte in ('window', 'view', 'headerbar', 'sidebar', 'card', 'popover', 'dialog', 'accent'):
            assert contrasto(v[f'{parte}-fg-color'], v[f'{parte}-bg-color']) >= 7, parte
        for parola in ('accent-color', 'destructive-color', 'success-color', 'warning-color'):
            assert contrasto(v[parola], v['window-bg-color']) >= 4.5, parola


def test_con_contrasto_elevato_il_foglio_non_vale():
    fuori = re.sub(r'/\*.*?\*/', '', CSS, flags=re.S)
    assert all('prefers-contrast: no-preference' in m for m in re.findall(r'^@media.*$', fuori, re.M))
    assert not re.search(r'^[^\s@}]', fuori, re.M)


def test_colori_del_terminale_leggibili():
    v = dict(re.findall(r'^(\w+)=(#\w{6})$', (TEMA / 'ptyxis/frentani.palette').read_text(), re.M))
    for i in range(16):
        assert contrasto(v[f'Color{i}'], v['Background']) >= 4.5, i


def test_il_tema_non_cancella_il_foglio_di_chi_lo_ha(tmp_path):
    suo = tmp_path / 'config/gtk-4.0/gtk.css'
    suo.parent.mkdir(parents=True)
    suo.write_text('label { color: red; }\n')
    profilo.metti_tema(tmp_path / 'config', tmp_path / 'data')
    profilo.metti_tema(tmp_path / 'config', tmp_path / 'data')
    righe = suo.read_text().splitlines()
    assert righe[0].startswith('@import') and righe[1:] == ['label { color: red; }']


def test_il_tema_gtk3_si_carica_senza_errori():
    # In un altro processo: GTK 3 e 4 non convivono.
    codice = '''
import sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
foglio = Gtk.CssProvider()
foglio.connect("parsing-error", lambda f, d, e: print(d.get_start_line(), e.message))
foglio.load_from_path(sys.argv[1])
'''
    for nome in ('gtk.css', 'gtk-dark.css'):
        esito = subprocess.run([sys.executable, '-W', 'ignore', '-c', codice, str(TEMA / 'gtk-3.0' / nome)],
                               capture_output=True, text=True)
        assert (esito.returncode, esito.stdout) == (0, ''), esito


def test_i_nomi_dei_colori_esistono_in_questa_libadwaita():
    libreria = '/usr/lib/x86_64-linux-gnu/libadwaita-1.so.0'
    veri = set()
    for file in subprocess.run(['gresource', 'list', libreria], capture_output=True, text=True, check=True).stdout.split():
        if file.endswith('.css'):
            veri |= set(re.findall(r'--([a-z][a-z0-9-]*):', subprocess.run(
                ['gresource', 'extract', libreria, file], capture_output=True, text=True, check=True).stdout))
    nostri = {'tasto', 'tasto-sopra', 'scelto', 'sul-scelto'}
    assert set(re.findall(r'--([a-z][a-z0-9-]*):', CSS)) - nostri <= veri


def test_collegamenti_miniature_e_scelte_leggibili():
    for v in variabili():
        assert contrasto(v['thumbnail-fg-color'], v['thumbnail-bg-color']) >= 7
        assert contrasto(v['active-toggle-fg-color'], v['active-toggle-bg-color']) >= 7
        # I collegamenti di Yaru sono rossi: qui il rosso è per errori e azioni.
        for fondo in ('window', 'view', 'card', 'popover', 'dialog'):
            assert contrasto(v['yaru-link-color'], v[f'{fondo}-bg-color']) >= 4.5, fondo


def test_accento_scelto_leggibile():
    import sessione
    for nome, (fondo, sopra) in sessione.ACCENTI.items():
        assert contrasto(fondo, sopra) >= 4.5, nome
        assert 'prefers-contrast: no-preference' in sessione.regola_accento(nome)
    assert sessione.regola_accento('') == ''


def test_gtk3_ed_editor_leggibili():
    for nome in ('gtk.css', 'gtk-dark.css'):
        v = dict(re.findall(r'@define-color theme_(\w+) (#\w{6})', (TEMA / 'gtk-3.0' / nome).read_text()))
        for sopra, sotto in (('fg_color', 'bg_color'), ('text_color', 'base_color'),
                             ('selected_fg_color', 'selected_bg_color')):
            assert contrasto(v[sopra], v[sotto]) >= 7, (nome, sopra)
    for nome in ('frentani.xml', 'frentani-scuro.xml'):
        testo = (TEMA / 'gtksourceview' / nome).read_text()
        v = dict(re.findall(r'<color name="(\w+)" value="(#\w{6})"', testo))
        for stile, sopra, sotto in re.findall(r'<style name="([\w:-]+)" foreground="(\w+)"(?: background="(\w+)")?', testo):
            if stile != 'cursor':
                assert contrasto(v[sopra], v[sotto or 'fondo']) >= 4.5, (nome, stile)


def test_il_tema_si_attacca_e_si_stacca(tmp_path):
    import aggancio_tema as a
    config, dati = tmp_path / 'config', tmp_path / 'data'
    suo = config / 'gtk-4.0/gtk.css'
    suo.parent.mkdir(parents=True)
    suo.write_text('label { color: red; }\n')
    stile = dati / 'gtksourceview-5/styles/frentani.xml'
    stile.parent.mkdir(parents=True)
    stile.write_text('quello di un altro')
    assert not a.attaccato(config)
    a.attacca(config, dati)
    assert a.attaccato(config) and (dati / 'themes/Frentani/gtk-3.0/gtk.css').is_symlink()
    a.stacca(config, dati)
    assert not a.attaccato(config) and suo.read_text() == 'label { color: red; }\n'
    # Via solo i collegamenti nostri: il file di un altro con lo stesso nome resta.
    assert stile.read_text() == 'quello di un altro'
    assert not (dati / 'themes/Frentani').exists() and not list((dati / 'org.gnome.Ptyxis/palettes').glob('*'))


def test_senza_foglio_suo_non_resta_niente(tmp_path):
    import aggancio_tema as a
    a.attacca(tmp_path / 'c', tmp_path / 'd')
    a.stacca(tmp_path / 'c', tmp_path / 'd')
    assert not (tmp_path / 'c/gtk-4.0/gtk.css').exists()


def test_nessun_filo_arancione_sotto_le_testate():
    # La giunzione sta sulla scrivania: le finestre delle app non la imitano.
    for foglio in (CSS, (TEMA.parent / 'apps/gestore_file/stile.css').read_text()):
        assert '#FFD1B' not in foglio.upper()
