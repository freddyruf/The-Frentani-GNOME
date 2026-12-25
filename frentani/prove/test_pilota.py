import os
import time

import finta_casa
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
    titolo = (1520, 52, 1700, 96)  # "Controllo" sul pannello, il nome della pagina nelle altre
    with pilota.acceso(tmp_path, secondi=60) as manda:
        pannello = Image.open(manda('clic 1896 15')).convert('RGB').crop(titolo)
        dopo = Image.open(manda('clic 1763 171; attendi 1')).convert('RGB').crop(titolo)  # Bluetooth ›
    assert ImageChops.difference(pannello, dopo).getbbox()


def test_trascinare_un_file_su_una_cartella_lo_sposta(tmp_path):
    with pilota.acceso(tmp_path, secondi=90) as manda:
        # Tutte le app › File › Documenti, poi lettera.txt sopra «Scaricati» nella barra laterale.
        manda('clic 1281 1026; attendi 2; clic 1637 443; attendi 4; clic 538 312; attendi 2')
        manda('trascina 1076 281 560 337; attendi 2')
    assert (tmp_path / 'home/Scaricati/lettera.txt').exists()
    assert not (tmp_path / 'home/Documenti/lettera.txt').exists()


def test_spazio_apre_l_anteprima_di_un_risultato_di_ricerca(tmp_path):
    centro = (750, 380, 1200, 780)  # vuoto nei risultati, coperto dall'anteprima
    with pilota.acceso(tmp_path, secondi=90) as manda:
        manda('clic 1281 1026; attendi 2; clic 1637 443; attendi 4; clic 1230 187; attendi 1')
        prima = Image.open(manda('scrivi conti; attendi 5; clic 1300 283; attendi 1')).convert('RGB').crop(centro)
        dopo = Image.open(manda('tasto space; attendi 2')).convert('RGB').crop(centro)
    assert ImageChops.difference(prima, dopo).getbbox()


def test_incolla_da_tastiera_in_una_cartella_vuota_appena_aperta(tmp_path):
    with pilota.acceso(tmp_path, secondi=90) as manda:
        manda('attendi 1')  # La casa finta c'è quando il desktop risponde.
        (tmp_path / 'home/Documenti/Progetti').mkdir()
        manda('clic 1281 1026; attendi 2; clic 1637 443; attendi 4; clic 538 312; attendi 2')
        manda('clic 1076 281; attendi 1; tasto Control_L+c; clic 782 281; clic 782 281; attendi 2')
        manda('tasto Control_L+v; attendi 3')
    assert (tmp_path / 'home/Documenti/Progetti/conti.csv').exists()


def test_i_pulsanti_di_un_gioco_in_libreria_rispondono_al_puntatore(tmp_path, monkeypatch):
    lanci = tmp_path / 'lanci.txt'
    (tmp_path / 'bin').mkdir()
    (tmp_path / 'bin/steam').write_text(f'#!/bin/sh\necho "$*" >> {lanci}\n')
    (tmp_path / 'bin/steam').chmod(0o755)
    monkeypatch.setenv('PATH', f'{tmp_path}/bin:{os.environ["PATH"]}')
    pannello = (1000, 330, 1500, 700)  # titolo, numeri e pulsanti del gioco venuto davanti
    with pilota.acceso(tmp_path, secondi=90) as manda:
        manda('attendi 1')  # La casa finta c'è quando il desktop risponde.
        finta_casa.steam(tmp_path / 'home')
        # Libreria › Cerca i miei giochi › Vai alla libreria, poi il gioco cercato per nome.
        manda('clic 1178 1026; attendi 8; clic 800 576; attendi 6; clic 788 820; attendi 1')
        davanti = Image.open(manda('clic 963 61; scrivi Cima; tasto Return; attendi 3')).convert('RGB').crop(pannello)
        manda('clic 1100 380; attendi 2')  # Un clic sulle scritte non rimette a posto il gioco.
        manda('clic 1116 671; attendi 3')  # Gioca
        assert lanci.exists() and 'steam://rungameid/10' in lanci.read_text()
        dopo = Image.open(manda('clic 1394 671; attendi 3')).convert('RGB').crop(pannello)  # Rimetti a posto
    assert ImageChops.difference(davanti, dopo).getbbox()
