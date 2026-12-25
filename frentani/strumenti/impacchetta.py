"""Crea il pacchetto .deb senza privilegi: python3 impacchetta.py [cartella]"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

import accesso
import costruisci
import icone

RADICE, PROGETTO = costruisci.RADICE, costruisci.PROGETTO
CASA = 'usr/share/frentani'
UNITA = 'usr/lib/systemd/user'
# file di sessione/ -> posto nel sistema
SESSIONE = {
    'frentani.desktop': 'usr/share/wayland-sessions/frentani.desktop',
    'frentani.session': 'usr/share/gnome-session/sessions/frentani.session',
    'frentani.session.conf': f'{UNITA}/gnome-session@frentani.target.d/frentani.session.conf',
    'frentani.shell.conf': f'{UNITA}/org.gnome.Shell@frentani.service.d/frentani.shell.conf',
    'frentani-sessione': 'usr/libexec/frentani/frentani-sessione',
    'frentani-shell': 'usr/libexec/frentani/frentani-shell',
    '30_frentani.gschema.override': 'usr/share/glib-2.0/schemas/30_frentani.gschema.override',
    'dconf-profilo': 'usr/share/dconf/profile/frentani',
}


def copia(da, a):
    a.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(da, a)


def immagini(casa, codice):
    """Solo le immagini nominate nel codice: gli originali sono fino a 5376 px, qui bastano i 3840 di uno schermo 4K."""
    for nome in set(re.findall(r'Texture [\w ]+\.(?:png|jpg)', codice)):
        uscita = casa / 'Texture' / nome
        uscita.parent.mkdir(exist_ok=True)
        with Image.open(PROGETTO / 'Texture' / nome) as immagine:
            if 'legno' in nome:  # Della tavola si vede solo la striscia della barra.
                immagine = ImageOps.fit(immagine, (3840, 64), Image.Resampling.LANCZOS)
            immagine.thumbnail((3840, 3840), Image.Resampling.LANCZOS)
            immagine.convert('RGB').save(uscita, quality=95)
    for file in (PROGETTO / 'Specifiche/risorse').glob('*.png'):
        if file.stem in codice and file.stem != 'accensione-originale':
            copia(file, casa / 'Specifiche/risorse' / file.name)
    shutil.copytree(PROGETTO / 'Icone', casa / 'Icone', ignore=shutil.ignore_patterns('*.py', '__pycache__', '*.png', 'foglio-*'))
    # Le app non di sistema tengono la loro icona (scelta dell'utente): i disegni che le imitano restano fuori.
    for file in (casa / 'Icone/app').glob('*.svg'):
        if file.stem not in icone.TABELLE['app'] and f'{file.stem}.svg' not in codice:
            file.unlink()


def riempi(radice):
    casa = radice / CASA
    for parte in ('apps', 'estensioni', 'po', 'schemi', 'sessione', 'shell', 'strumenti', 'tema'):
        shutil.copytree(RADICE / parte, casa / 'frentani' / parte,
                        ignore=shutil.ignore_patterns('__pycache__', 'impacchetta.py', 'avvia.py', '*.pyc'))
    immagini(casa, '\n'.join(f.read_text() for f in (casa / 'frentani').rglob('*') if f.suffix in ('.py', '.js', '.css')))
    (casa / 'accesso').mkdir()
    accesso.prepara(casa / 'accesso/gdm-theme.gresource')
    for nome, posto in SESSIONE.items():
        copia(RADICE / 'sessione' / nome, radice / posto)
    for schema in RADICE.glob('[!b]*/**/*.gschema.xml'):
        copia(schema, radice / 'usr/share/glib-2.0/schemas' / schema.name)
    documenti = radice / 'usr/share/doc/desktop-frentani'
    for file in (RADICE / 'caratteri').iterdir():
        copia(file, (radice / 'usr/share/fonts/truetype/frentani' if file.suffix == '.ttf' else documenti) / file.name)
    for file in ('LEGGIMI.md', 'DIRITTI.md', 'pacchetto/copyright'):
        copia(RADICE / file, documenti / Path(file).name)


def impacchetta(uscita):
    uscita = Path(uscita)
    uscita.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as cartella:
        radice = Path(cartella) / 'pacchetto'
        riempi(radice)
        peso = sum(f.stat().st_size for f in radice.rglob('*') if f.is_file()) // 1024
        for voce in [radice, *radice.rglob('*')]:
            voce.chmod(0o755 if voce.is_dir() or voce.parent.name == 'frentani' and voce.parts[-3] == 'libexec' else 0o644)
        controllo = radice / 'DEBIAN'
        controllo.mkdir(mode=0o755)
        for nome, modo in (('control', 0o644), ('triggers', 0o644), ('postinst', 0o755), ('prerm', 0o755), ('postrm', 0o755)):
            copia(RADICE / 'pacchetto' / nome, controllo / nome)
            (controllo / nome).chmod(modo)
        testo = (controllo / 'control').read_text()
        (controllo / 'control').write_text(testo.replace('Section:', f'Installed-Size: {peso}\nSection:'))
        versione = re.search(r'(?m)^Version: (.+)$', testo)[1]
        deb = uscita / f'desktop-frentani_{versione}_all.deb'
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', radice, deb], check=True, stdout=subprocess.DEVNULL)
    return deb


if __name__ == '__main__':
    print(impacchetta(sys.argv[1] if len(sys.argv) > 1 else RADICE / 'pacchetto/uscita'))
