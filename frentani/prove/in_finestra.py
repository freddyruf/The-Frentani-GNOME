"""Prova nella versione grafica: apre il desktop in una finestra, con audio, app e
scheda grafica veri, e lo comanda da solo.
Uso: in_finestra.py vero|giradischi|app [1920x1080] [chiaro|scuro|contrasto]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / 'strumenti'))
import costruisci  # noqa: E402
import profilo  # noqa: E402

ASPETTI = {
    'chiaro': (),
    'scuro': ('[org/gnome/desktop/interface]', "color-scheme='prefer-dark'"),
    'contrasto': ('[org/gnome/desktop/a11y/interface]', 'high-contrast=true'),
}
SONDA = "import * as Sonda from './frentani_prove/sonda.js';\nSonda.avvia();\n"


def prova(parti, misura='1920x1080', aspetto='chiaro', secondi=75):
    uscita = QUI / 'finestra' / aspetto
    uscita.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='frentani-', ignore_cleanup_errors=True) as cartella:
        base = Path(cartella)
        costruisci.costruisci(base / 'build')
        prove = base / 'build/overlay/ui/frentani_prove'
        prove.mkdir()
        shutil.copy(QUI / 'sonda.js', prove)
        main = base / 'build/overlay/ui/main.js'
        main.write_text(main.read_text() + SONDA)
        env, comando = profilo.prepara(base, base / 'build', animazioni=True,
                                       altre_shell=ASPETTI[aspetto])
        # Una cartella con qualcosa dentro, per vedere File come in Figma.
        for nome in ('Progetti', 'Università', 'Foto'):
            (base / 'home' / nome).mkdir()
        for nome in ('Relazione.pdf', 'Appunti.txt', 'Bilancio.ods', 'Intervista.mp3', 'genera.py'):
            (base / 'home' / nome).write_text('prova\n')
        profilo.nella_sessione(env, base)
        env.update(FRENTANI_SONDA=str(base), FRENTANI_RADICE=str(QUI.parent),
                   FRENTANI_PARTI=parti, FRENTANI_VERO='1')
        with profilo.turno(), open(uscita / 'registro.txt', 'w') as registro:
            subprocess.run(['timeout', '-k', '5', str(secondi), *comando, '--devkit',
                            '--virtual-monitor', misura],
                           env=env, stdout=registro, stderr=subprocess.STDOUT, check=False)
        for foto in base.glob('*.png'):
            shutil.copy(foto, uscita)
        stato = base / 'stato.json'
        return json.loads(stato.read_text()) if stato.exists() else None


if __name__ == '__main__':
    esito = prova(*sys.argv[1:4])
    if esito is None:
        sys.exit(f'La Shell non è arrivata in fondo: vedi {QUI}/finestra')
    print(json.dumps({k: esito[k] for k in sys.argv[1].split(',')}, ensure_ascii=False, indent=1))
