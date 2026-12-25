"""Lutris: il suo database, aperto in sola lettura, e i file dei giochi."""
import sqlite3
from urllib.parse import quote

from . import Esito, Gioco, installatore
from testi import _

FLATPAK = 'net.lutris.Lutris'
RADICI = (('.local/share/lutris', '.config/lutris', ['lutris']),
          (f'.var/app/{FLATPAK}/data/lutris', f'.var/app/{FLATPAK}/config/lutris', ['flatpak', 'run', FLATPAK]))


def _programma(file):
    # Lutris usa PyYAML: se c'è lui c'è anche questo.
    try:
        import yaml
        gioco = (yaml.safe_load(file.read_text()) or {}).get('game') or {}
        return str(gioco.get('exe') or gioco.get('main_file') or '')
    except Exception:
        return ''


def cerca(casa):
    esito = Esito(stato=_('non installato'))
    for dati, regole, comando in RADICI:
        radice = casa / dati
        if not (radice / 'pga.db').is_file():
            continue
        esito.stato = 'fatto'
        esito.osserva += [radice, radice / 'games']
        db = sqlite3.connect(f'file:{quote(str(radice / "pga.db"))}?mode=ro', uri=True, timeout=2)
        db.row_factory = sqlite3.Row
        try:
            righe = db.execute('SELECT * FROM games WHERE installed = 1').fetchall()
        finally:
            db.close()
        for r in righe:
            file = next((f for c in (radice, casa / regole) if (f := c / f'games/{r["configpath"]}.yml').is_file()), None)
            programma = _programma(file) if file else ''
            if not r['name'] or installatore(programma):
                continue
            copertina = next((str(f) for e in ('jpg', 'png') if (f := radice / f'coverart/{r["slug"]}.{e}').is_file()), '')
            esito.giochi.append(Gioco(
                f'lutris:{r["id"]}', 'lutris', r['name'], [*comando, f'lutris:rungameid/{r["id"]}'], r['directory'] or '',
                int(r['lastplayed'] or 0), round((r['playtime'] or 0) * 60), copertina=copertina,
                doppione=f'steam:{r["service_id"]}' if r['service'] == 'steam' and r['service_id'] else ''))
    esito.giochi.sort(key=lambda g: g.titolo.casefold())
    return esito
