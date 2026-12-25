import xml.etree.ElementTree as ET

import gi
import pytest
from PIL import Image, ImageChops

import costruisci
import icone

gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf  # noqa: E402

SIMBOLI = sorted((costruisci.PROGETTO / 'Icone/simboli').glob('*.svg'))


def disegna(svg, cartella, nome):
    percorso = cartella / nome
    percorso.write_text(svg)
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(str(percorso), 128, 128)
    dati = Image.frombytes('RGBA', (128, 128), pixbuf.get_pixels(), 'raw', 'RGBA',
                           pixbuf.get_rowstride())
    return dati.getchannel('A')


@pytest.mark.parametrize('simbolo', SIMBOLI, ids=lambda p: p.stem)
def test_simbolo_pieno_uguale_all_originale(simbolo, tmp_path):
    originale = simbolo.read_text()
    pieno = icone.in_forme_piene(originale)
    # La Shell ricolora solo i riempimenti: un tratto resterebbe del colore sbagliato.
    assert not any(e.get('stroke') for e in ET.fromstring(pieno).iter())
    differenza = ImageChops.difference(disegna(originale, tmp_path, 'a.svg'),
                                       disegna(pieno, tmp_path, 'b.svg'))
    diversi = sum(differenza.histogram()[128:])
    assert diversi <= 128 * 128 * 0.01, f'{diversi} pixel diversi'


@pytest.fixture(scope='module')
def tema(tmp_path_factory):
    cartella = tmp_path_factory.mktemp('tema')
    icone.genera_tema(costruisci.PROGETTO / 'Icone', cartella / 'icons')
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gtk
    tema = Gtk.IconTheme()
    tema.set_search_path([str(cartella / 'icons'), '/usr/share/icons'])
    tema.set_theme_name('Frentani')
    return tema


@pytest.mark.parametrize('nome, disegno', [
    ('org.gnome.Nautilus', 'file'),
    ('folder-documents', 'cartella-documenti'),
    ('audio-x-generic', 'file-audio'),
    ('audio-volume-high-symbolic', 'volume-alto'),
    ('network-wired-symbolic', 'rete-cablata'),
    ('system-shutdown-symbolic', 'spegni'),
])
def test_nome_gnome_porta_al_disegno_frentani(tema, nome, disegno):
    from gi.repository import Gtk
    trovata = tema.lookup_icon(nome, None, 64, 1, Gtk.TextDirection.LTR, 0)
    percorso = trovata.get_file().get_path()
    assert '/Frentani/' in percorso and percorso.endswith(f'/{nome}.svg'), percorso
    originale, = (costruisci.PROGETTO / 'Icone').glob(f'*/{disegno}.svg')
    atteso = icone.in_forme_piene(originale.read_text()) if nome.endswith('-symbolic') \
        else originale.read_text()
    assert open(percorso).read() == atteso


# Deciso dall'utente: le app che non sono di sistema tengono la loro icona.
@pytest.mark.parametrize('nome', [
    'discord', 'steam', 'io.github.kolunmi.Bazaar', 'app.zen_browser.zen', 'firefox_firefox',
    'org.mozilla.thunderbird_esr', 'io.github.billsecond.mailcraft', 'com.github.neithern.g4music',
    'org.qbittorrent.qBittorrent', 'org.rncbc.qsynth',
])
def test_le_app_non_di_sistema_tengono_la_loro_icona(tema, nome):
    assert not any(nome in nomi for nomi in icone.TABELLE['app'].values()), nome
    assert nome not in icone.PERCORSI_FISSI


def test_ogni_disegno_della_tabella_esiste():
    for cartella, tabella in icone.TABELLE.items():
        for disegno in tabella:
            assert (costruisci.PROGETTO / 'Icone' / cartella / f'{disegno}.svg').is_file(), disegno


def test_app_con_icona_a_percorso_fisso_riceve_la_nostra(tmp_path):
    sistema = tmp_path / 'sistema'
    sistema.mkdir()
    (sistema / 'snap-store_snap-store.desktop').write_text(
        '[Desktop Entry]\nName=App Center\nIcon=/snap/snap-store/current/icon.png\n'
        'Exec=snap-store\n[Desktop Action nuova]\nName=Nuova\nIcon=altra\n')
    icone.sostituisci_percorsi([sistema, tmp_path / 'assente'], tmp_path / 'uscita')
    testo = (tmp_path / 'uscita/snap-store_snap-store.desktop').read_text()
    assert testo == ('[Desktop Entry]\nName=App Center\nIcon=frentani-software\n'
                     'Exec=snap-store\n[Desktop Action nuova]\nName=Nuova\nIcon=altra\n')
