import time

import pilota
from PIL import Image, ImageChops


def test_il_pilota_clicca_e_fotografa(tmp_path):
    with pilota.acceso(tmp_path, secondi=60) as manda:
        prima = manda('foto').read_bytes()
        dopo = manda('clic 960 18').read_bytes()  # l'orologio: apre il centro notifiche
    assert prima.startswith(b'\x89PNG') and dopo != prima
    time.sleep(1)
    assert pilota.rimasti(tmp_path.resolve()) == []


def test_la_scheda_non_disponibile_apre_lo_stesso_la_sua_pagina(tmp_path):
    titolo = (1360, 60, 1600, 110)  # "Controllo" sul pannello, il nome della pagina nelle altre
    with pilota.acceso(tmp_path, secondi=60) as manda:
        pannello = Image.open(manda('clic 1896 15')).convert('RGB').crop(titolo)
        dopo = Image.open(manda('clic 1700 166; attendi 1')).convert('RGB').crop(titolo)  # Bluetooth ›
    assert ImageChops.difference(pannello, dopo).getbbox()


def test_trascinare_un_file_su_una_cartella_lo_sposta(tmp_path):
    with pilota.acceso(tmp_path, secondi=90) as manda:
        # Tutte le app › File › Documenti, poi lettera.txt sopra «Scaricati» nella barra laterale.
        manda('clic 1229 1026; attendi 2; clic 1637 443; attendi 4; clic 538 312; attendi 2')
        manda('trascina 1076 281 560 337; attendi 2')
    assert (tmp_path / 'home/Scaricati/lettera.txt').exists()
    assert not (tmp_path / 'home/Documenti/lettera.txt').exists()


def test_spazio_apre_l_anteprima_di_un_risultato_di_ricerca(tmp_path):
    centro = (750, 380, 1200, 780)  # vuoto nei risultati, coperto dall'anteprima
    with pilota.acceso(tmp_path, secondi=90) as manda:
        manda('clic 1229 1026; attendi 2; clic 1637 443; attendi 4; clic 1230 187; attendi 1')
        prima = Image.open(manda('scrivi conti; attendi 5; clic 1300 283; attendi 1')).convert('RGB').crop(centro)
        dopo = Image.open(manda('tasto space; attendi 2')).convert('RGB').crop(centro)
    assert ImageChops.difference(prima, dopo).getbbox()


def test_incolla_da_tastiera_in_una_cartella_vuota_appena_aperta(tmp_path):
    with pilota.acceso(tmp_path, secondi=90) as manda:
        manda('attendi 1')  # La casa finta c'è quando il desktop risponde.
        (tmp_path / 'home/Documenti/Progetti').mkdir()
        manda('clic 1229 1026; attendi 2; clic 1637 443; attendi 4; clic 538 312; attendi 2')
        manda('clic 1076 281; attendi 1; tasto Control_L+c; clic 782 281; clic 782 281; attendi 2')
        manda('tasto Control_L+v; attendi 3')
    assert (tmp_path / 'home/Documenti/Progetti/conti.csv').exists()
