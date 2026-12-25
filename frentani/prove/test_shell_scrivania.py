"""Scrivania, finestre, dialoghi e permessi: ogni parte in una Shell di prova."""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest

import costruisci
import profilo

SONDA = "import * as Sonda from './frentani_prove/sonda_scrivania.js';\nSonda.avvia();\n"
# Il Nautilus del portale non deve cercare i computer in rete: resterebbe acceso dopo la prova.
SENZA_RETE = ['[org/gnome/system/wsdd]', "display-mode='disabled'"]
# (nome, parti, schermo). Due schermi: il secondo sta dopo lo spazio.
GRUPPI = [
    ('file', 'file', '1920x1080'),
    ('trascina', 'trascina', '1920x1080'),
    ('dialoghi', 'dialoghi,richieste', '1920x1080'),
    ('finestre', 'finestre', '1366x768'),
    ('portale', 'portale', '1920x1080'),
    ('icone', 'icone', '1920x1080'),
    ('piccolo', 'affianca', '1366x768'),
    ('verticale', 'affianca', '1080x1920'),
    ('due', 'schermi', '1920x1080 1920x1080'),
]


def prova_gruppo(base, build, parti, schermo):
    shutil.copytree(build, base / 'build', symlinks=True)
    env, comando = profilo.prepara(base, base / 'build', app_di_prova=True, altre_shell=SENZA_RETE,
                                   finestra=costruisci.RADICE / 'prove/finestra.js')
    env.update(FRENTANI_SONDA=str(base), FRENTANI_RADICE=str(costruisci.RADICE), FRENTANI_PARTI=parti, LANGUAGE='it')
    registro = profilo.esegui_senza_schermo(env, comando, base / 'registro.txt', secondi=110, schermo=schermo)
    assert (base / 'scrivania.json').is_file(), f'{parti}: {registro[-4000:]}'
    return json.loads((base / 'scrivania.json').read_text()), registro


@pytest.fixture(scope='module')
def esiti(tmp_path_factory):
    base = tmp_path_factory.mktemp('scrivania')
    costruisci.costruisci(base / 'build')
    prove = base / 'build/overlay/ui/frentani_prove'
    prove.mkdir()
    for sonda in (costruisci.RADICE / 'prove').glob('sonda*.js'):
        shutil.copy(sonda, prove)
    main = base / 'build/overlay/ui/main.js'
    main.write_text(main.read_text() + SONDA)
    with ThreadPoolExecutor(2) as insieme:
        fatti = list(insieme.map(lambda g: prova_gruppo(base / g[0], base / 'build', g[1], g[2]), GRUPPI))
    esiti = {nome: stato for (nome, _, _), (stato, _) in zip(GRUPPI, fatti, strict=True)}
    esiti['registro'] = '\n'.join(registro for _, registro in fatti)
    for nome, _, _ in GRUPPI:
        for foto in (base / nome).glob('*.png'):
            shutil.copy(foto, costruisci.RADICE / f'prove/ultima-scrivania-{nome}-{foto.name}')
    return esiti


def test_nessun_errore_nel_registro(esiti):
    assert [r for r in esiti['registro'].splitlines() if 'JS ERROR' in r] == []


def test_rinomina_rifiuta_un_nome_usato(esiti):
    e = esiti['file']['file']
    assert e['nonRinominato'] and e['rinominato']


def test_cestino_con_annulla_per_otto_secondi(esiti):
    e = esiti['file']['file']
    assert e['cestinato'] and e['tornato']
    posto, _testi = e['messaggio']
    assert posto[0] == 735 and posto[2] == 450
    assert 7 <= e['durata'] <= 9.5


def test_trascinare_in_una_cartella_e_annullare(esiti):
    e = esiti['trascina']['trascina']
    assert e['spostato'] and e['tornato'] and e['collegato']
    assert e['ripristinato'][0] == 'Ripristinato'


def test_dialoghi_dei_file_si_chiudono_con_esc(esiti):
    e = esiti['dialoghi']['dialoghi']
    assert e['creata'] and e['proprietaEsc'] and e['eliminaEsc']


def test_dialoghi_non_disegnati_si_chiudono_con_esc(esiti):
    e = esiti['dialoghi']['richieste']
    assert all(e['esc'].values()) and len(e['esc']) == 5, e['esc']
    assert e['autorizzazione']['posto'][2] == 500


@pytest.mark.parametrize('nome', ['esegui', 'permanenti', 'lenti', 'scorciatoie', 'benvenuto', 'audio'])
def test_dialoghi_della_shell(esiti, nome):
    e = esiti['finestre']['finestre']
    assert e[nome]['posto'][2] == 500
    assert [p[1:] for p in e[nome]['pulsanti']] == [[210, 44], [210, 44]]
    assert e['esc'][nome]


def test_esegui_dice_se_il_comando_non_esiste(esiti):
    assert 'Comando non trovato' in esiti['finestre']['finestre']['esegui-errore']['testi']


def test_app_bloccata_esc_attende(esiti):
    e = esiti['finestre']['finestre']
    assert e['bloccata']['fuoco'] == 'Attendi' and e['bloccataRisposta'] == 0


def test_permesso_fuoco_su_nega_ed_esc_nega(esiti):
    e = esiti['portale']['portale']
    assert e['permesso'][2] == 480 and e['fuoco'] == 'Non consentire'
    assert e['esc']['permesso'] and 'Accesso negato' in e['negato']
    assert [v for k, v in e.items() if k.startswith('Access.')] == [1, 1]


def test_apri_e_salva_del_portale_si_aprono(esiti):
    e = esiti['portale']['portale']
    assert e['apri'][0][1] == 'Apri' and e['salva'][0][1] == 'Salva'


def test_menu_dello_sfondo_con_le_icone_spente(esiti):
    e = esiti['icone']['icone']
    assert e['sfondo']['testi'] == ['Terminale', 'Cambia sfondo…', 'Impostazioni schermo…', 'Impostazioni'] and e['esc']


@pytest.mark.parametrize('nome', ['piccolo', 'verticale'])
def test_affiancamento_su_ogni_schermo(esiti, nome):
    e = esiti[nome]['affianca']
    x, y, largo, alto = e['utile']
    meta, quarto = (largo - 24) // 2, (alto - 24) // 2
    assert e['bordo'] == [x + 8, y + 8, meta, alto - 16]
    assert e['assistente-bordo'] == [x + 16 + meta, y + 8, meta, alto - 16]
    assert e['angolo'] == [x + 16 + meta, y + 8, meta, quarto]
    assert e['cima'] == e['utile'] == e['su']
    assert all(e[f'via-{z}'] == e['libera'] for z in ('bordo', 'angolo', 'cima', 'meta'))
    assert e['esc-bordo'] and e['percentuale'] == '60% · 40%'
    sinistra, destra = e['dopo']
    assert sinistra[0] + sinistra[2] + 8 == destra[0]
    # Le carte stanno dentro lo spazio rimasto, anche se è basso.
    _x, ay, _l, aa = e['assistente-meta']
    assert e['carte-meta'][0][1] + e['carte-meta'][0][3] <= ay + aa


def test_cambio_schermo(esiti):
    e = esiti['due']['schermi']
    assert e['si'] and e['posto'][2] == 642 and e['dopo'] != e['scelto']


def test_svuota_cestino_dal_dock_apre_file(esiti):
    assert esiti['file']['file']['svuota'] == 'Svuotare il cestino?'
