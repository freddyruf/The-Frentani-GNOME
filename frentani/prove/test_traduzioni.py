import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import traduzioni

RADICE = traduzioni.RADICE


def test_nessun_testo_resta_fuori_dal_catalogo():
    dentro, fuori = traduzioni.testi()
    assert not {t: f for t, f in fuori.items() if t not in traduzioni.esclusi()}
    assert set(dentro) == set(traduzioni.leggi_po(traduzioni.PO / 'frentani.pot'))  # python3 strumenti/traduzioni.py


def test_inglese_completo():
    inglese = traduzioni.leggi_po(traduzioni.PO / 'en.po')
    assert set(inglese) == set(traduzioni.testi()[0])
    vuoti = [k for k, v in inglese.items() if not (all(v) if isinstance(v, tuple) else v)]
    assert not vuoti
    def posti(testo):
        return sorted(re.sub(r'\{\d+', '{', p) for p in re.findall(r'\{[^}]*\}|%[sd]', testo))
    diversi = [k for k, v in inglese.items() if isinstance(k, str) and posti(k) != posti(v)]
    assert not diversi


def test_in_inglese_app_e_shell_parlano_inglese(tmp_path):
    traduzioni.compila(tmp_path / 'share/locale')
    shutil.copytree(RADICE / 'apps', tmp_path / 'apps')
    env = dict(os.environ, LANGUAGE='en', LANG='it_IT.UTF-8', LC_ALL='',
               G_RESOURCE_OVERLAYS=f'/org/gnome/shell={tmp_path}/overlay')

    def parla(*comando):
        return subprocess.run(comando, env=env, capture_output=True, text=True, timeout=30, check=True).stdout.split('\n')

    assert parla(sys.executable, '-c', f'import sys; sys.path.insert(0, "{tmp_path}/apps"); '
                 'from gestore_file.modello import MESI; from testi import _, ngettext; '
                 'print(_("Annulla")); print(MESI[4]); '
                 'print(ngettext("{} elemento", "{} elementi", 2).format(2))')[:3] == ['Cancel', 'May', '2 items']
    script = tmp_path / 'prova.js'
    testi = Path(RADICE / 'shell/js/ui/frentani/testi.js').as_uri()
    script.write_text(f"import {{_, formato}} from '{testi}';\nimport Gettext from 'gettext';\n"
                      "import GLib from 'gi://GLib';\nGLib.setenv('LANGUAGE', 'en', true);\n"
                      "Gettext.setlocale(Gettext.LocaleCategory.ALL, '');\n"
                      "print(_('Annulla')); print(formato(_('Chiudi {}'), 'File'));\n")
    assert parla('gjs', '-m', str(script))[:2] == ['Cancel', 'Close File']
