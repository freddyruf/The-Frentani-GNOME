"""Prepara il tema della schermata di accesso. Non lo attiva: LEGGIMI.md spiega come, e come tornare indietro.

È quello di Ubuntu con il nostro foglio in fondo: nessun codice cambia.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import costruisci

YARU = Path('/usr/share/gnome-shell/theme/Yaru/gnome-shell-theme.gresource')
TEMA = '/org/gnome/shell/theme'


def elenco(gresource):
    return subprocess.run(['gresource', 'list', gresource], check=True, capture_output=True, text=True).stdout.split()


def estrai(gresource, nome):
    return subprocess.run(['gresource', 'extract', gresource, nome], check=True, capture_output=True).stdout


def prepara(uscita):
    with tempfile.TemporaryDirectory() as cartella:
        base = Path(cartella)
        nomi = [n.removeprefix(f'{TEMA}/') for n in elenco(YARU)]
        for nome in nomi:
            (base / nome).parent.mkdir(parents=True, exist_ok=True)
            (base / nome).write_bytes(estrai(YARU, f'{TEMA}/{nome}'))
        with open(base / 'gdm.css', 'a') as foglio:
            foglio.write((costruisci.RADICE / 'sessione/accesso.css').read_text())
        costruisci.riempi(costruisci.PROGETTO / 'Texture/Texture legno scuro bordo scrivania 1.png', 3840, 64,
                          base / 'frentani-barra.png')
        file = ''.join(f'<file>{n}</file>' for n in [*nomi, 'frentani-barra.png'])
        (base / 'tema.xml').write_text(f'<gresources><gresource prefix="{TEMA}">{file}</gresource></gresources>')
        subprocess.run(['glib-compile-resources', f'--sourcedir={base}', f'--target={uscita}', base / 'tema.xml'],
                       check=True)


if __name__ == '__main__':
    prepara(sys.argv[1])
