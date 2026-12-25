"""Apre il desktop in una finestra di prova (serve il pacchetto mutter-dev-bin)."""
import ast
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import costruisci
import profilo


def main():
    if subprocess.run(['dpkg', '-s', 'mutter-dev-bin'], capture_output=True,
                      check=False).returncode:
        sys.exit('Manca mutter-devkit: sudo apt install mutter-dev-bin')
    preferiti = subprocess.run(
        ['gsettings', 'get', 'org.gnome.shell', 'favorite-apps'],
        check=True, capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='frentani-', ignore_cleanup_errors=True) as cartella:
        base = Path(cartella)
        costruisci.costruisci(base / 'build')
        altre = ()
        if preferiti.startswith('['):
            altre = (f'favorite-apps={profilo.preferite_nostre(ast.literal_eval(preferiti))}',)
        env, comando = profilo.prepara(base, base / 'build', altre_shell=altre, animazioni=True)
        env['FRENTANI_BUS_MUSICA'] = os.environ.get('DBUS_SESSION_BUS_ADDRESS', '')
        profilo.nella_sessione(env, base)
        subprocess.run([*comando, '--devkit'], env=env, check=False)


if __name__ == '__main__':
    main()
