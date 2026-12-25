"""Le app con carattere, dimensione del testo e schermo di un altro utente."""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import banco
import pytest

PASSI = Path(__file__).with_name('passi_adatta.py')
sys.path.insert(0, str(banco.RADICE / 'apps/comune'))
from carattere import adatta  # noqa: E402

APP = ('risorse', 'impostazioni', 'gestore_file', 'libreria', 'giradischi')
UTENTI = {'testo grande': ('1920x1080', 'Ubuntu Sans 13', 1.25), 'schermo piccolo': ('1280x720', 'Inter Variable 11', 1.25)}
NOSTRI = {'Allerta Stencil', 'Michroma', 'IBM Plex Mono'}  # Titoli e quadranti restano del disegno.


def test_foglio_di_serie_identico():
    css = '.a { font: 9.75pt "Inter Variable"; padding: 13px; } .b { font-family: \'IBM Plex Mono\'; }'
    assert adatta(css, 'Inter Variable', 'IBM Plex Mono', 11) == css


def test_foglio_segue_famiglie_e_punti():
    css = '.a { font-family: "Ubuntu Sans"; font-size: 11pt; } .b { font-family: "IBM Plex Mono"; } .c { font-family: "Allerta Stencil"; }'
    assert adatta(css, 'Noto "Sans"', 'Hack', 22) == \
        '.a { font-family: "Noto Sans"; font-size: 22pt; } .b { font-family: "Hack"; } .c { font-family: "Allerta Stencil"; }'


@pytest.fixture(scope='module')
def giro(tmp_path_factory):
    tmp_path_factory.getbasetemp()  # Prima dei due fili: la crea chi arriva per primo.

    def gira(utente, app):
        schermo, carattere, testo = UTENTI[utente]
        base = tmp_path_factory.mktemp(app)
        chiavi = base / 'config/glib-2.0/settings/keyfile'
        chiavi.parent.mkdir(parents=True)
        chiavi.write_text(banco.CHIAVI.replace('Inter Variable 11', carattere).replace(
            'enable-animations', f'text-scaling-factor={testo}\nenable-animations'))
        return banco.esegui(app, PASSI, base, monitor=schermo)
    with ThreadPoolExecutor(2) as due:
        yield {(u, a): due.submit(gira, u, a) for u in UTENTI for a in APP}


@pytest.mark.parametrize('app', APP)
@pytest.mark.parametrize('utente', UTENTI)
def test_app(giro, utente, app):
    e = giro[utente, app].result()
    _schermo, carattere, testo = UTENTI[utente]
    famiglia, punti = carattere.rsplit(' ', 1)
    usate = {eval(c)[0]: 0 for c in e['caratteri']}  # noqa: S307  scritte da noi in passi_adatta
    # Di serie File è in Ubuntu Sans, come nel disegno.
    di_serie = app == 'gestore_file' and famiglia == 'Inter Variable'
    assert set(usate) - NOSTRI == {'Ubuntu Sans' if di_serie else famiglia}
    if app != 'giradischi':  # Quello si ingrandisce tutto insieme.
        corpo = round(9.75 * int(punti) / 11 * testo * 96 / 72, 1)
        assert any(re.match(rf"\['.*', {corpo}\]", c) for c in e['caratteri']), (corpo, e['caratteri'])
    # Sta nello schermo, sotto la barra, e nessuna scritta è tagliata o fuori.
    assert e['finestra'][0] <= e['schermo'][0] and e['finestra'][1] <= e['schermo'][1] - 34, e['finestra']
    assert {p: m for p, m in e['male'].items() if m} == {}


def test_giradischi_si_ingrandisce(giro):
    assert giro['testo grande', 'giradischi'].result()['finestra'][0] > 576
    assert giro['schermo piccolo', 'giradischi'].result()['finestra'][0] < 576
