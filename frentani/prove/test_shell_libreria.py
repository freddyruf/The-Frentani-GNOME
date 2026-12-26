"""La Libreria nella Shell (riquadro suo nel dock, legno fino in fondo), la giunzione solo sulla scrivania
e Applicazioni che segue il tema scuro."""
import pytest
from PIL import Image

from shell_di_prova import circa, gira_gruppi


@pytest.fixture(scope='module')
def libreria(tmp_path_factory):
    base = tmp_path_factory.mktemp('shell-libreria')
    esiti = gira_gruppi(base, 'sonda', [('parte0', 'libreria,giunzione')], 'ultima-libreria-{1}',
                        altre_shell=('[org/gnome/shell/extensions/dash-to-dock]', 'dash-max-icon-size=56'))
    return {**esiti['parte0']['libreria'], 'registro': esiti['registro'], 'foto': base / 'parte0/libreria.png',
            'cartella': base / 'parte0'}


def test_nessun_errore_javascript(libreria):
    assert [r for r in libreria['registro'].splitlines() if 'JS ERROR' in r] == []


def test_riquadro_suo_fuori_dal_campo(libreria):
    prima = libreria['prima']
    campo, riquadro = prima['campo'], prima['riquadro']
    # Fra il campo e Mostra applicazioni; il gruppo intero è al centro.
    assert circa(riquadro, [campo[0] + campo[2] + 8, campo[1], 90, 90], 1), prima
    assert abs((campo[0] + riquadro[0] + 90 + 8 + 90) / 2 - 960) <= 1, prima
    assert 'Libreria' not in prima['nelCampo']


def test_riquadro_bianco_e_icona_senza_bordino(libreria):
    foto = Image.open(libreria['foto']).convert('RGB')
    x, y, _larga, _alta = libreria['aperta']['riquadro']
    # A metà altezza: il riquadro, e dove stava il bordino nero dell'icona (x + 20).
    for dx in (8, 20, 21):
        assert min(foto.getpixel((x + dx, y + 45))) > 200, (dx, foto.getpixel((x + dx, y + 45)))


def test_aperta_resta_fuori_dal_campo_e_senza_trattino(libreria):
    aperta = libreria['aperta']
    assert aperta['finestra'] and aperta['trattini'] == 0 and 'Libreria' not in aperta['nelCampo'], aperta


def test_il_legno_arriva_in_fondo(libreria):
    aperta = libreria['aperta']
    x, y, larga, alta = aperta['legno']
    _fx, fy, _fl, fa = aperta['finestra']
    assert x <= 0 and larga >= 1920 and y <= fy + fa and y + alta >= 1080, aperta
    foto = Image.open(libreria['foto']).convert('RGB')
    # Legno scuro dove prima c'era l'arancione: ai lati del dock, dal filo della finestra al fondo.
    assert all(foto.getpixel((x, y))[0] < 90 for x in (5, 100, 1915) for y in (fy + fa + 1, 1030, 1079))


def senza_filo(percorso):
    """Sotto la barra non c'è arancione: né il filo di luce né la sua sfumatura."""
    foto = Image.open(percorso).convert('RGB')
    for x in (5, 500, 1915):
        for y in range(34, 42):
            r, g, b = foto.getpixel((x, y))
            assert r - b < 30, ((x, y), (r, g, b))


def test_niente_striscia_sotto_la_barra(libreria):
    senza_filo(libreria['foto'])


def test_la_giunzione_resta_sulla_scrivania(libreria):
    foto = Image.open(libreria['cartella'] / 'scrivania.png').convert('RGB')
    assert foto.getpixel((500, 35))[0] < 40    # la fessura scura, appena sotto il legno
    r, _g, b = foto.getpixel((500, 38))
    assert r > 200 and r - b > 60, (r, b)      # il filo di luce


@pytest.mark.parametrize('nome', ['ingrandita', 'griglia-chiara', 'griglia-scura'])
def test_fuori_dalla_scrivania_il_legno_finisce_netto(libreria, nome):
    senza_filo(libreria['cartella'] / f'{nome}.png')
    if nome == 'ingrandita':    # niente fessura: fino a dove comincia la finestra è legno
        foto = Image.open(libreria['cartella'] / f'{nome}.png').convert('RGB')
        assert all(foto.getpixel((x, 33))[0] > 20 for x in (500, 960, 1400))


def test_applicazioni_segue_il_tema_scuro(libreria):
    chiara, scura = (Image.open(libreria['cartella'] / f'griglia-{n}.png').convert('RGB').getpixel((60, 500))
                     for n in ('chiara', 'scura'))
    assert min(chiara) > 200 and max(scura) < 80, (chiara, scura)


@pytest.mark.parametrize('nome', ['ridotta', 'attivita', 'chiusa'])
def test_senza_la_libreria_in_vista_torna_tutto(libreria, nome):
    stato = libreria[nome]
    assert stato['legno'] is None, stato


def test_riportata_in_vista_il_legno_torna(libreria):
    assert libreria['riportata']['legno']
