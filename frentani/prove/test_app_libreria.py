"""La Libreria, l'app vera, in un desktop senza schermo e con una casa finta."""
from pathlib import Path

from PIL import Image
import banco
import passi_libreria
import pytest

PASSI = Path(__file__).with_name('passi_libreria.py')
QUI = Path(__file__).resolve().parents[1]
PIENI = ['Cima', 'Il Castello', 'Isola', 'Passeggiata', 'Quaglia', 'Torre', 'Vecchia Gloria', 'Volpe']


@pytest.fixture(scope='module')
def cartella(tmp_path_factory):
    return tmp_path_factory.mktemp('libreria')


@pytest.fixture(scope='module')
def esito(cartella):
    return banco.esegui('libreria', PASSI, cartella, prepara=passi_libreria.casa_piena, secondi=55)


def test_ricerca_dei_giochi(esito):
    assert esito['01'][0][0] == 'La tua libreria è vuota' and esito['01'][1] == 'Nessun gioco, per ora'
    assert esito['titoli'] == PIENI
    assert '2 giochi trovati' in esito['02'] and '8 di 8 giochi' in esito['02']
    assert esito['conto'].startswith('8 giochi installati') and 'In arrivo in arrivo, 63%' in esito['conto']


def test_niente_rete_e_nessun_launcher(esito):
    assert esito['richieste senza chiave'] == []
    assert [c[0].rsplit('/', 1)[-1] for c in esito['lanci']] == ['steam', 'avvia.sh', 'avvia.sh']


@pytest.mark.parametrize('nome', ['frecce', 'freccia muove il fuoco', 'fuoco su Gioca', 'resta ferma', 'posa cambiata', '13 senza nome',
                                  '13 senza programma', 'annulla lo lascia vivo', 'frecce spostano', 'resta il fuoco', 'trascina', 'posato',
                                  'orso tolto', 'orso rimesso', 'mia copertina', 'tolto', 'rimesso dalle impostazioni', 'stesso posto',
                                  'disinstallato', 'targa in vista', 'fuoco allo scaffale', 'targa neutra o del sistema',
                                  'disco parte', 'disco finito'])
def test_funziona(esito, nome):
    assert esito[nome] is True


@pytest.mark.parametrize('nome, atteso', [
    ('posto vuoto', 0), ('rimesso', [1, True]), ('22', [True]), ('08', ['Il Castello']), ('08 opacità', [.25, 1]),
    ('ricerca finita', [None, False, '']), ('13', [True, True]), ('altro posto', [True, True]), ('lasciato', [False, True]),
    ('04 contorno', ['Il mio gioco']), ('06 avvio', 'Aggiunto a mano · Avvio in corso…'), ('06', 'Aggiunto a mano · In esecuzione da poco'),
    ('fermato', [True, True, []]), ('registro', 'guasto\n'), ('targa', ['PROVA', 'PROVA']), ('disponi finito', [False, 'Disponi']),
    ('heroic spento', []), ('heroic torna', ['Il Castello', 'Quaglia']), ('librerie', [True, True, False]),
    ('cerca in altra libreria', 0), ('gioca spento', [True]), ('scritta spenta', 1)])
def test_valori(esito, nome, atteso):
    assert esito[nome] == atteso


def test_menu(esito):
    voci = ['Gioca', 'Dettagli', 'Sposta', 'Cambia posa', 'Altro posto a caso', 'Cambia copertina…', 'Apri cartella del gioco',
            'Rimuovi dalla libreria…']
    assert esito['menu'] == voci and esito['menu dettaglio'] == [v for v in voci if v != 'Dettagli']


@pytest.mark.parametrize('schermata, scritte', [
    ('05', ['Cima', 'Steam · Installato · Studio Uno', '14 h', '12,8\xa0GB', 'Gioca', 'Altro…', 'Rimetti a posto']),
    ('09', ['Nessun «Hades» sugli scaffali', 'Aggiungi «Hades»', 'Cancella ricerca']),
    ('04', ['Aggiunto', 'Il mio gioco', 'Lascialo qui', 'Altro posto', 'Lo sposto io']),
    ('interrompi', ['Interrompere Il mio gioco?', 'Annulla', 'Interrompi']),
    ('11', ['Copertina di Cima', 'Scegli un file…', 'Usa questa']),
    ('14', ['Dove cercare i giochi', 'Steam', 'Lutris', 'Heroic (Epic, GOG)', 'Cartelle personali', 'Scarica da SteamGridDB e IGDB',
            'Posto a caso per i nuovi giochi', 'Appoggiali agli oggetti', 'Cerca giochi ora', 'Fatto']),
    ('16', ['Togliere Passeggiata dalla libreria?', 'Annulla', 'Togli dallo scaffale']),
    ('18', ['Launcher non trovato', 'Steam non è installato o non si avvia.', 'Ho capito']),
    ('19', ['Il gioco non è partito', 'Riprova', 'Apri registro', 'Chiudi']),
    ('20', ['Niente rete', 'Riprova ora']), ('21', ['Manca la chiave', 'Apri impostazioni', 'Non ora']),
    ('chiave errata', ['Chiave non valida']), ('installato adesso', ['Nuovo gioco', 'In arrivo', 'Lascialo qui'])])
def test_schermate(esito, schermata, scritte):
    assert [t for t in scritte if t not in esito[schermata]] == [], esito[schermata]


def test_disponi_e_seconda_libreria(esito):
    assert esito['12'][:2] == ['Fine', True] and 'Esc termina' in esito['12'][2]
    assert esito['17'][0] == 1 and 'libreria 2 di' in esito['17'][1]


def test_dopo_il_riavvio(esito, cartella):
    (cartella / 'esito.json').unlink()
    e = banco.esegui('libreria', PASSI, cartella, 'riaperta')
    assert e['stessi posti'] is True and e['targa'] == 'PROVA'


@pytest.mark.parametrize('aspetto, monitor', [('chiaro', '1920x1080'), ('scuro', '1920x1080'), ('chiaro', '1366x768')])
def test_foto(tmp_path_factory, aspetto, monitor):
    e = banco.esegui('libreria', PASSI, tmp_path_factory.mktemp(f'foto-{aspetto}-{monitor}'), 'foto', aspetto, monitor)
    larga, alta = e['dentro']
    assert larga <= int(monitor.split('x')[0]) and alta <= int(monitor.split('x')[1])
    assert e['pulsanti in vista'] is True


def test_come_una_schermata_di_sistema(tmp_path):
    e = banco.esegui('libreria', PASSI, tmp_path, 'sistema')
    with Image.open(tmp_path / 'sistema.png') as foto:     # angoli pieni: non ha la sagoma di una finestra
        assert [foto.getpixel(p)[3] for p in ((0, 0), (0, foto.height - 1))] == [255, 255]
    assert e['di finestra'] == [] and e['comandi'] == ['Disponi', 'Aggiungi', 'Impostazioni']
    assert e['ingrandita'] is True and e['resta ingrandita'] is True
    assert e['un passo alla volta'] == ['', False, True, False, 0]
    assert e['esc da vuota'] == 1 and e['esc chiude prima il dialogo'] is True and e['esc alla fine'] == 1


def test_volo_e_poi_fermo(tmp_path):
    def accese(_casa):
        file = tmp_path / 'config/glib-2.0/settings/keyfile'
        file.write_text(file.read_text().replace('enable-animations=false', 'enable-animations=true'))
    e = banco.esegui('libreria', PASSI, tmp_path, 'volo', prepara=accese)
    assert 0 < e['a metà'] < 1 and .5 < e['durata'] < 1.3
    assert e['ferma'] and e['interrotta riparte da lì']


def test_oggetti_come_gli_originali_e_nessun_nome_nel_codice():
    originali = {f.name: f.read_text() for f in (QUI.parent / 'Libreria/oggetti').glob('*.svg')}
    nostri = {f.name: f.read_text() for f in (QUI / 'apps/libreria/oggetti').glob('*.svg')}
    assert nostri == originali
    assert '<text' not in ''.join(nostri.values())
