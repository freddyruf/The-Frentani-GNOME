"""Pannelli della barra, tastiera, emoji, indicatori, dock e blocco: ogni parte in una Shell di prova."""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest

import costruisci
import profilo

SONDA = "import * as Sonda from './frentani_prove/sonda_barra.js';\nSonda.avvia();\n"
SORGENTI = ['[org/gnome/desktop/input-sources]',
            "sources=[('xkb', 'it'), ('xkb', 'us'), ('xkb', 'de')]"]
# (nome, parti, schermo). Dentro un gruppo l'ordine conta.
GRUPPI = [
    ('grande', 'emoji,lingua,accessibilita,area,cattura', '1920x1080'),
    ('tastiera', 'tastiera,barra,indicatori', '1920x1080'),
    ('dock', 'dock,blocco,accesso', '1920x1080'),
    ('viste', 'viste', '1920x1080'),
    ('viste768', 'viste', '1366x768'),
    ('piccola', 'lingua,area,tastiera', '1366x768'),
]


def prepara_build(cartella):
    costruisci.costruisci(cartella)
    overlay = cartella / 'overlay'
    prove = overlay / 'ui/frentani_prove'
    prove.mkdir()
    for sonda in (costruisci.RADICE / 'prove').glob('sonda*.js'):
        shutil.copy(sonda, prove)
    main = overlay / 'ui/main.js'
    main.write_text(main.read_text() + SONDA)


def prova_gruppo(base, build, parti, schermo='1920x1080', animazioni=False):
    # Ognuna ha la sua copia: all'avvio "ding" chiude i processi con lo stesso percorso.
    shutil.copytree(build, base / 'build', symlinks=True)
    env, comando = profilo.prepara(base, base / 'build', app_di_prova=True, altre_shell=SORGENTI,
                                   finestra=costruisci.RADICE / 'prove/finestra.js', animazioni=animazioni)
    # Un'app che riceve file di testo e scrive ciò che le arriva; e un file da trascinare.
    (base / 'riceve.sh').write_text(f'#!/bin/sh\necho "$@" > "{base}/ricevuto.txt"\n')
    (base / 'riceve.sh').chmod(0o755)
    (base / 'data/applications/org.frentani.Riceve.desktop').write_text(
        f'[Desktop Entry]\nType=Application\nName=Riceve\nExec="{base}/riceve.sh" %U\n'
        'Icon=org.gnome.TextEditor\nMimeType=text/plain;\n')
    (base / 'nota.txt').write_text('prova\n')
    env.update(FRENTANI_SONDA=str(base), FRENTANI_RADICE=str(costruisci.RADICE), FRENTANI_PARTI=parti,
               FRENTANI_SCHERMO=schermo, LANGUAGE='it')
    registro = profilo.esegui_senza_schermo(env, comando, base / 'registro.txt', secondi=110, schermo=schermo)
    assert (base / 'barra.json').is_file(), f'{parti}: {registro[-4000:]}'
    return json.loads((base / 'barra.json').read_text()), registro


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    base = tmp_path_factory.mktemp('barra')
    prepara_build(base / 'build')
    # Due alla volta, come in test_shell.py.
    with ThreadPoolExecutor(2) as insieme:
        fatti = list(insieme.map(lambda g: prova_gruppo(base / g[0], base / 'build', g[1], g[2]), GRUPPI))
    esiti = {nome: stato for (nome, _, _), (stato, _) in zip(GRUPPI, fatti, strict=True)}
    esiti['registro'] = '\n'.join(registro for _, registro in fatti)
    for nome, _, _ in GRUPPI:
        for foto in (base / nome).glob('*.png'):
            shutil.copy(foto, costruisci.RADICE / f'prove/ultima-barra-{nome}-{foto.name}')
    return esiti


def circa(vero, atteso, tolleranza=2):
    return all(abs(v - a) <= tolleranza for v, a in zip(vero, atteso, strict=True))


def test_nessun_errore_nel_registro(esiti):
    assert [r for r in esiti['registro'].splitlines() if 'JS ERROR' in r] == []


# Emoji.
def test_pannello_emoji_come_in_figma(esiti):
    e = esiti['grande']['emoji']
    assert circa(e['pannello'], [760, 470, 400, 430]), e
    assert e['categorie'] == 10 and e['titolo'] == 'Faccine'
    assert e['prima'] == '😀'


def test_ctrl_punto_apre_le_emoji_e_la_scelta_finisce_nel_campo(esiti):
    e = esiti['grande']['emoji']
    assert e['aperto'] is True
    assert e['testo'] == 'ciao 😀', e
    assert e['chiuso'] is True


def test_emoji_ricerca_recenti_e_toni(esiti):
    e = esiti['grande']['emoji']
    assert '❤️' in e['cuore']
    assert e['nessuno'] == ['Nessuna emoji trovata', "Prova con un'altra parola."]
    assert e['recenti'][0] == '😀'
    assert e['tono'] == '👋🏽'


def test_nelle_app_gtk_resta_il_loro_selettore(esiti):
    assert esiti['grande']['emoji']['gtk'] is False


# Menu della barra, lingua, area.
@pytest.mark.parametrize('gruppo', ['grande', 'piccola'])
def test_menu_della_lingua(esiti, gruppo):
    e = esiti[gruppo]['lingua']
    assert e['menu'][2] == 270
    assert e['voci'] == ['Italiana|it', 'Inglese (USA)|en', 'Tedesca|de', '', 'Selettore emoji|Ctrl+.',
                         'Tastiera su schermo', 'Mostra disposizione tastiera', 'Impostazioni tastiera']
    assert e['emoji'] == 'campo:ciao 😃'
    assert e['dopo'] == 'us' and e['spunta'] == [False, True, False]
    assert e['lingue'] == ['it', 'Italiana', 'en', 'Inglese', 'de', 'Tedesca']


def test_mostra_disposizione(esiti):
    e = esiti['grande']['lingua']
    assert e['disposizione'] == [500, 300, 920, 400]
    assert e['tasti'] == "\\1234567890'ìqwertyuiopè+asdfghjklòàù<zxcvbnm,.-"
    assert e['chiusa'] is True


def test_menu_accessibilita(esiti):
    e = esiti['grande']['accessibilita']
    assert e['menu'][2] == 270 and e['leve'] == 10 and len(e['voci']) == 12
    assert e['voci'][-1] == 'Impostazioni di accessibilità'
    assert e['acceso'] is True


def test_cambio_area(esiti):
    e = esiti['grande']['area']
    assert e['riquadro'][1] == 760 and e['riquadro'][3] == 150
    assert e['nomi'] == ['org.frentani.Campo', 'Vuota', 'Super+Pag↑ / Pag↓']
    assert e['attiva'] == 1 and e['sparito'] is True


def test_accanto_all_orologio_e_volume(esiti):
    e = esiti['tastiera']['barra']
    assert e['punto'] and e['punto'][2:] == [5, 5]
    assert e['zitto'] == [True, 'notifications-disabled-symbolic']
    assert e['volume'] == [55, 60, 55] and e['muto'] is True and e['pannelloChiuso'] is True


# Tastiera su schermo.
@pytest.mark.parametrize('gruppo, posto', [('tastiera', [0, 660, 1920, 420]), ('piccola', [0, 469, 1366, 299])])
def test_tastiera_su_schermo(esiti, gruppo, posto):
    e = esiti[gruppo]['tastiera']
    assert circa(e['aperta'], posto), e
    assert all(e['posti'].values()), e
    assert e['unTocco'] is True and e['fisse'] == 'osk-caps-lock-symbolic'
    assert e['finale'] == 'campo:ciao qWERè', e
    assert e['chiusa'] is True


# Cattura e registrazione.
def test_pannello_di_cattura(esiti):
    e = esiti['grande']['cattura']
    assert e['pannello'] == [710, 740, 500, 246]
    assert e['spostata'] == [1, 10, 0, 0]
    assert e['puntatore'] is True and e['registra'] == 'Registra'
    assert e['cartella'] == 'Schermate' and e['misure'] is True
    assert e['azioni'] == ['Apri', 'Mostra nei file', 'Copia']
    assert e['annullata'] is True


def test_registrazione_in_corso(esiti):
    e = esiti['grande']['cattura']
    assert e['tempo'] == '0:01' and e['fermata'] is True
    assert circa(e['pillola'][2:], [88, 25])


# Indicatori delle app.
def test_indicatori_delle_app(esiti):
    e = esiti['tastiera']['indicatori']
    assert e['inVista'] == 6 and e['altre'] is True
    assert circa(e['icona'][2:], [30, 26]), e
    assert e['suggerimento'] == 'X · Tutto aggiornato'
    assert e['menu'][2] == 270 and e['testa'][1] == 'Tutto aggiornato'
    assert e['lato'][0] + e['lato'][2] <= e['menu'][0], 'il sottomenu sta a lato'
    assert e['ricevuti'] == ['attivata Limitata', 'SecondaryActivate']


def test_indicatori_oltre_i_sei(esiti):
    e = esiti['tastiera']['indicatori']
    assert e['attenzione'] is True
    assert e['elenco'] == 2 and e['scelta'] == [True, True] and e['torna'] is False
    assert e['sparite'] == [0, False]


# Dock.
def test_menu_del_dock_come_in_figma(esiti):
    e = esiti['dock']['dock']
    assert e['menu'][2] == 270
    assert e['menu'][1] + e['menu'][3] <= 978, 'il menu non copre il dock'
    assert e['voci'] == ['Nuova finestra', 'Avvia con la scheda dedicata', 'Finestre aperte', 'Aggiungi ai preferiti',
                         '', "Dettagli dell'app", '', 'Esci']
    assert sorted(e['finestre']) == ['Prova 1', 'Prova 2'] and e['scelta'] is True
    assert e['lato'][0] >= e['menu'][0] + 270 and e['dettagli'] is True


def test_file_trascinato_su_un_app(esiti):
    e = esiti['dock']['dock']
    assert e['rifiuta'] is True and e['niente'] is True
    assert e['accetta'] is True and e['ricevuto'] == 'nota.txt'


def test_quaranta_app_scorrono_dentro_lo_schermo(esiti):
    e = esiti['dock']['dock']
    assert e['quante'] == 40
    assert e['campo'][0] >= 0 and e['nero'][0] + e['nero'][2] <= 1920
    assert e['scorso'] is True and e['fine'] == 21 and e['torna'] == 21


# Attività, cambio finestra, ricerca, cartelle.
@pytest.mark.parametrize('gruppo, larga', [('viste', 1920), ('viste768', 1366)])
def test_anteprime_con_barra_da_34(esiti, gruppo, larga):
    e = esiti[gruppo]['viste']
    assert e['titoli'] == ['Prova 1', 'Prova 2']
    for barra, finestra in zip(e['barre'], e['anteprime']):
        assert circa([barra[0], barra[1], barra[2]], [finestra[0], finestra[1] - 34, finestra[2]])
    assert e['chiusa'] is True and e['restano'] == 1
    assert len(e['miniature']) == 2 and e['area'] == 1
    assert e['dalDock'] == [1, 1], 'app aperta nell\'area su cui si lascia'


@pytest.mark.parametrize('gruppo, larga', [('viste', 1920), ('viste768', 1366)])
def test_cambio_finestra_con_miniature(esiti, gruppo, larga):
    e = esiti[gruppo]['viste']
    assert circa(e['finestre']['caselle'][0][2:], [155, 155]) and e['finestre']['lista'][3] == 200
    assert 'Prova 1' in e['finestre']['nomi'] and circa(e['app']['icone'][0][2:], [74, 74])
    assert circa([e['molte']['lista'][2]], [round(larga * 0.9)], 4) and len(e['molte']['icone']) == 40


@pytest.mark.parametrize('gruppo, larga', [('viste', 1920), ('viste768', 1366)])
def test_ricerca_a_gruppi(esiti, gruppo, larga):
    r = esiti[gruppo]['viste']['ricerca']
    x, y, l, _ = r['riquadro']
    assert l == 800 and circa([x], [(larga - 800) / 2])
    assert r['gruppi'][0] == 'APPLICAZIONI' and r['scelto'] is True
    assert r['dopoTab'][0] > 0, 'Tab passa al gruppo dopo'
    assert r['niente'] == 'Nessun risultato per «zzqxw»'


@pytest.mark.parametrize('gruppo, alta', [('viste', 1080), ('viste768', 768)])
def test_cartella_della_griglia(esiti, gruppo, alta):
    e = esiti[gruppo]['viste']
    assert e['riquadroCartella'][2:] == [720, 600] and e['colonne'] == 4
    assert e['riquadroCartella'][1] >= 34 and e['riquadroCartella'][1] + 600 <= alta - 102


# Blocco.
def test_blocco_senza_dock_e_con_avvisi(esiti):
    e = esiti['dock']['blocco']
    assert e['dock'] is False and e['dockTorna'] is True
    assert [e['velo'], e['veloSblocco']] == [209, 230]
    assert circa([e['ora'][1], e['invito'][0][1]], [190, 940])
    assert e['invito'][1] == 'Premi un tasto o trascina in alto per sbloccare'
    assert circa(e['avviso'][0], [760, 520, 400, 66]) and e['avviso'][1] == ['Posta', '2 nuovi avvisi']


def test_sblocco_messaggi_e_cambia_utente(esiti):
    e = esiti['dock']['blocco']
    assert circa(e['altro'][0], [860, 760, 200, 44]) and e['altro'][1:] == ['Cambia utente', True]
    assert circa(e['utente'][0], [892, 330, 136, 136], 6) and circa(e['password'], [760, 640, 400, 48])
    assert e['errata'][0] == 'Password non corretta, riprova'
    assert e['maiuscole'] == 'Maiuscole attive' and e['impronta'] == "Oppure usa l'impronta"
    assert e['sposta'][:2] == [0, 0], 'con meno movimento il campo resta fermo'


def test_foglio_di_stile_dell_accesso(esiti):
    e = esiti['dock']['accesso']
    assert e['fondo'] == [29, 29, 27] and e['password'] == [400, 48] and e['errore'] == [255, 147, 132]
