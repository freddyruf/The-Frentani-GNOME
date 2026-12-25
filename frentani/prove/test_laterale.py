import re
import sys
from pathlib import Path

from gi.repository import GLib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps"))

from gestore_file.laterale import cartelle_principali  # noqa: E402


def test_le_cartelle_principali_ci_sono_anche_se_scaricati_punta_alla_casa(tmp_path):
    for nome in ('Documenti', 'Scaricati', 'Immagini', 'Musica', 'Video'):
        (tmp_path / nome).mkdir()
    quali = GLib.UserDirectory
    note = {quali.DIRECTORY_DOCUMENTS: 'Documenti', quali.DIRECTORY_PICTURES: 'Immagini',
            quali.DIRECTORY_MUSIC: 'Musica', quali.DIRECTORY_VIDEOS: 'Video'}
    # Come sul computer dell'utente: XDG_DOWNLOAD_DIR="$HOME/".
    dove = lambda q: f'{tmp_path}/{note.get(q, "")}'
    trovate = [percorso for _, _, percorso in cartelle_principali(dove, str(tmp_path))]
    assert trovate == [str(tmp_path / n) for n in ('Documenti', 'Scaricati', 'Immagini', 'Musica', 'Video')]


def test_trascinando_sullo_stesso_disco_si_propone_di_spostare(tmp_path):
    from gi.repository import Gdk, Gio
    from gestore_file.operazioni import azione_preferita
    (tmp_path / 'qui').mkdir()
    (tmp_path / 'lettera.txt').write_text('x')
    file = [Gio.File.new_for_path(str(tmp_path / 'lettera.txt'))]
    assert azione_preferita(file, Gio.File.new_for_path(str(tmp_path / 'qui'))) == Gdk.DragAction.MOVE
    assert azione_preferita(file, Gio.File.new_for_path('/proc')) == Gdk.DragAction.COPY
    assert azione_preferita([], None) == Gdk.DragAction.COPY


def test_i_testi_seguono_la_grandezza_scelta_in_accessibilita():
    # I pixel restano fissi con «Testo grande»; i punti no.
    radice = Path(__file__).resolve().parents[1]
    fogli = [f for d in ('apps', 'tema', 'shell') for f in (radice / d).rglob('*.css')]
    assert fogli
    fissi = [f'{f.name}: {r.strip()}' for f in fogli for r in f.read_text().splitlines()
             if re.search(r'font(-size)?:[^;}]*\d+px', r)]
    assert not fissi, fissi[:5]
