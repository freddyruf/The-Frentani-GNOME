"""Avvia la Shell senza schermo e controlla barra, sfondo e dock contro Figma 30:406."""
import shutil

import pytest

import costruisci
from shell_di_prova import circa, gira_gruppi

# Ogni gruppo gira in una Shell sua. Dentro un gruppo l'ordine conta.
# La più lunga per prima: le altre girano intanto.
PARTI = ('attivita,finestre,cambio,menu,esegui,blocco', 'controllo,spegnimento,finestrella',
         'audio,notifiche', 'avvisi', 'agenda', 'comandi', 'conferme', 'chiavetta', 'giradischi,scrivania', 'affianca,app')


@pytest.fixture(scope='module')
def scrivania(tmp_path_factory):
    base = tmp_path_factory.mktemp('shell')
    esiti = gira_gruppi(base, 'sonda', [(f'parte{n}', parti) for n, parti in enumerate(PARTI)], 'ultima-{1}',
                        # Le misure di queste prove sono quelle con icone da 56.
                        altre_shell=('[org/gnome/shell/extensions/dash-to-dock]', 'dash-max-icon-size=56'))
    stato = {'registro': esiti['registro'], 'cartella': base}
    # Lo stato iniziale è uguale per tutte: vale quello della prima.
    for n in reversed(range(len(PARTI))):
        stato.update(esiti[f'parte{n}'])
        for scatto in (base / f'parte{n}').glob('*.png'):
            shutil.copy(scatto, base)
    return stato


def geometrie(stato, nome):
    return [a['geometria'] for a in stato['attori'].get(nome, [])]


def test_nessun_errore_nel_nostro_codice(scrivania):
    errori = [r for r in scrivania['registro'].split('\n\n') if 'frentani/' in r and 'ERROR' in r]
    assert errori == []


def test_si_parte_dalla_scrivania(scrivania):
    assert scrivania['panoramica'] is False


def test_area_libera_tra_giunzione_e_dock(scrivania):
    assert scrivania['areaLibera'] == [0, 34, 1920, 930]


def test_segno_inclinato(scrivania):
    # Figma: riquadro del quadrato ruotato a 16,5.2, grande 19.7×19.7.
    (segno,) = geometrie(scrivania, 'frentani-segno')
    assert circa(segno, [16, 5, 20, 20], 1), segno


def test_tasto_destro_apre_il_menu_dell_app(scrivania):
    assert scrivania['menuAperto'] is True


def test_mostra_applicazioni_apre_la_griglia_col_nostro_dock(scrivania):
    assert scrivania['griglia'] == {
        'aperta': True, 'applicazioni': True, 'dashGnome': False, 'dock': True}


def test_la_griglia_non_finisce_sotto_il_dock(scrivania):
    assert scrivania['fineGriglia'] <= 964


def test_stato_a_destra_come_in_figma(scrivania):
    # rete, volume, spegnimento
    assert scrivania['simboli'] == [[1828, 7, 16, 16], [1858, 7, 16, 16], [1888, 7, 16, 16]]


def test_una_forma_per_ogni_app_in_background(scrivania):
    assert geometrie(scrivania, 'frentani-in-background') == [[1774, 7, 16, 16], [1798, 7, 16, 16]]


def test_nessun_errore_javascript_nel_registro(scrivania):
    errori = [riga for riga in scrivania['registro'].splitlines() if 'JS ERROR' in riga]
    assert errori == []


def passo(scrivania, nome):
    return scrivania['finestre'][nome]


def test_nome_dell_app_dopo_una_sosta(scrivania):
    assert passo(scrivania, 'nome') == {'subito': None, 'dopo': 'file', 'uscito': None}


def test_app_aperta_ha_il_trattino_rosso_e_la_linea(scrivania):
    una = passo(scrivania, 'una')
    assert una['finestre'] == 1 and una['davanti'] is True and una['linea'] is True
    assert una['segni'] == [[21, 5, 'attiva']]


def test_clic_sull_app_davanti_la_riduce_e_un_altro_la_riporta(scrivania):
    assert passo(scrivania, 'ridotta')['davanti'] is False
    assert passo(scrivania, 'ridotta')['segni'] == [[21, 5, '']]
    assert passo(scrivania, 'riportata')['davanti'] is True


@pytest.mark.parametrize('nome', ['centrale', 'ctrl'])
def test_clic_centrale_e_ctrl_clic_aprono_una_finestra(scrivania, nome):
    atteso = {'centrale': 2, 'ctrl': 3}[nome]
    assert passo(scrivania, nome)['finestre'] == atteso
    assert [s[:2] for s in passo(scrivania, nome)['segni']] == [[13, 3]] * atteso


def test_la_rotella_passa_tra_le_finestre(scrivania):
    titoli = [passo(scrivania, n)['titolo'] for n in ('ctrl', 'rotella1', 'rotella2', 'rotella3')]
    assert len(set(titoli[:3])) == 3 and titoli[3] == titoli[0], titoli


def test_trascinare_riordina_le_preferite(scrivania):
    assert passo(scrivania, 'riordinate')[:4] == ['browser-web', 'posta', 'file', 'terminale']


def test_portata_fuori_dal_dock_non_e_piu_preferita(scrivania):
    tolta = passo(scrivania, 'tolta')
    assert 'browser-web' not in tolta and len(tolta) == 7, tolta


def test_app_trascinata_nel_dock_diventa_preferita(scrivania):
    aggiunta = passo(scrivania, 'aggiunta')
    assert aggiunta[0] == 'org.frentani.Prova' and len(aggiunta) == 8, aggiunta


def test_dock_a_sinistra(scrivania):
    sinistra = passo(scrivania, 'sinistra')
    assert circa([sinistra['campo'][0], sinistra['campo'][2]], [13, 90]), sinistra
    assert sinistra['area'] == [116, 34, 1804, 1046]


def test_grandezza_delle_icone(scrivania):
    assert passo(scrivania, 'piccolo')['campo'][3] == 82


def test_cestino_nel_dock_solo_se_scelto(scrivania):
    assert passo(scrivania, 'piccolo')['cestino'] == 0
    assert passo(scrivania, 'cestino')['cestino'] == 1


def test_a_scomparsa_esce_al_bordo_e_non_riserva_spazio(scrivania):
    assert passo(scrivania, 'nascosto')['campo'] is None
    assert passo(scrivania, 'nascosto')['area'] == [0, 34, 1920, 1046]
    assert passo(scrivania, 'rivelato')['campo'] is not None
    assert passo(scrivania, 'richiuso')['campo'] is None


def test_scomparsa_intelligente_si_nasconde_solo_se_coperto(scrivania):
    assert passo(scrivania, 'libero')['campo'] is not None
    assert passo(scrivania, 'coperto')['campo'] is None


def test_numero_e_avanzamento_comunicati_dall_app(scrivania):
    assert passo(scrivania, 'avvisi') == {'numero': '7', 'barra': 24}
    assert passo(scrivania, 'avvisiSpenti') == {'numero': None, 'barra': None}


def controllo(scrivania, nome):
    return scrivania['controllo'][nome]


def test_pannello_largo_e_spaziato_come_in_ubuntu(scrivania):
    (pannello,) = controllo(scrivania, 'pannello')
    assert circa(pannello, [1507, 45, 400, 486], 1), pannello


def test_schede_e_levette(scrivania):
    posti = [[1507 + 18 + (i % 2) * 188, 45 + 102 + i // 2 * 60, 176, 48] for i in range(9)]
    schede = controllo(scrivania, 'schede')
    assert len(schede) == 9 and all(circa(s, a, 1) for s, a in zip(schede, posti)), schede
    assert circa(controllo(scrivania, 'leve')[0], [1507 + 162, 45 + 112, 22, 28], 1)
    assert controllo(scrivania, 'nomi') == [
        'Wi-Fi', 'Bluetooth', 'Rete', 'Audio', 'Prestazioni', 'Non disturbare', 'Luce notturna',
        'Tema scuro', 'Modalità aereo']


def test_levetta_dell_audio_toglie_e_rimette_il_suono(scrivania):
    assert controllo(scrivania, 'audioMuto') == [[False, True], [True, False], [False, True]]


def test_pulsante_di_accensione_da_solo_in_basso(scrivania):
    (tasto,) = controllo(scrivania, 'accensione')
    assert circa(tasto, [1849, 459, 40, 54], 1), tasto
    # Vuoto sopra (24) e a sinistra: nessuna scheda nella sua fascia.
    assert all(y + h <= tasto[1] - 24 for _x, y, _l, h in controllo(scrivania, 'schede'))


def test_i_comandi_di_ubuntu(scrivania):
    comandi = controllo(scrivania, 'comandi')
    attesi = {'Schermata', 'Impostazioni', 'Blocca', 'Spegni', 'Audio', 'Rete'}
    assert not any('in background' in c for c in comandi), comandi
    assert attesi <= set(comandi), comandi
    assert not {'Silenzia', 'Volume'} & set(comandi), comandi    # il volume sta nel Centro audio


def test_la_scheda_cambia_l_impostazione_vera(scrivania):
    assert controllo(scrivania, 'nonDisturbare') == [False, True]
    assert controllo(scrivania, 'nonDisturbareSpento') == [True, False]
    # La levetta è già mossa quando lo schermo non è ancora cambiato né coperto.
    assert controllo(scrivania, 'scuroSubito') == [True, False, False]
    assert controllo(scrivania, 'scuroDopo') == ['su', True]
    assert controllo(scrivania, 'scuroTolto') == ['giu', False]


@pytest.mark.parametrize('dove, attesi', [
    ('scheda', ['giu', 'centrale', 'su']), ('occupata', ['su', 'centrale', 'giu']),
    ('pagina', ['giu', 'centrale', 'su']), ('paginaSpenta', ['su', 'centrale', 'giu'])])
def test_ogni_levetta_passa_dal_centro(scrivania, dove, attesi):
    assert controllo(scrivania, 'passaggi')[dove] == attesi


def test_levetta_del_wifi_aspetta_al_centro(scrivania):
    assert controllo(scrivania, 'wifiAttesa') == [1, 'centrale']
    assert controllo(scrivania, 'wifiRisposta') == 'giu'
    assert controllo(scrivania, 'wifiDiNuovo') == 2


def test_senza_il_dock_di_ubuntu(scrivania):
    estensioni = controllo(scrivania, 'estensioni')
    assert 'ubuntu-dock@ubuntu.com' not in estensioni
    assert 'ding@rastersoft.com' in estensioni


def test_menu_spegni(scrivania):
    voci = controllo(scrivania, 'spegni')
    assert 'Blocca schermo' in voci or 'Esci…' in voci, voci


def test_sottomenu_rete_e_chiusura(scrivania):
    (menu,) = controllo(scrivania, 'rete')
    assert circa([menu[0], menu[1], menu[2]], [1507, 45, 400], 1), menu
    assert controllo(scrivania, 'chiuso') is True


# Il fondo è un nero metallico quasi grigio: neutro e senza grana.
@pytest.mark.parametrize('x,y', [(1515, 185), (1707, 185), (1899, 185)])
def test_colore_del_pannello(scrivania, x, y):
    from PIL import Image, ImageStat
    nostro = Image.open(scrivania['cartella'] / 'controllo.png').convert('RGB')
    misure = ImageStat.Stat(nostro.crop((x - 4, y - 4, x + 4, y + 4)))
    assert all(38 <= v <= 60 for v in misure.mean), misure.mean
    assert max(misure.mean) - min(misure.mean) <= 8 and max(misure.stddev) < 2, (misure.mean, misure.stddev)


def test_menu_spegni_come_in_figma(scrivania):
    s = scrivania['spegnimento']
    assert circa(s['menu'], [1567, 45, 340, 450], 1), s['menu']
    attese = [('Sospendi', 64, 44), ('Riavvia…', 113, 44), ('Spegni…', 162, 44),
              ('Esci…', 224, 44), ('Cambia utente', 273, 44), ('Blocca schermo', 322, 55)]
    assert [v[0] for v in s['voci']] == [a[0] for a in attese], s['voci']
    for voce, (_, y, alta) in zip(s['voci'], attese):
        assert circa(voce[1:], [1580, 45 + y, 314, alta], 1), voce


def test_conferma_di_spegnimento(scrivania):
    s = scrivania['spegnimento']
    assert s['titolo'] == 'Spegnere?'
    x, _, larga, _ = s['conferma']
    assert circa([x, larga], [730, 460], 2), s['conferma']
    assert circa(s['scritte'][0], [239, 234, 220], 2), s['scritte']
    assert circa(s['scritte'][-1], [29, 29, 27], 2), s['scritte']
    assert s['margine'] and circa(s['margine'][:1], [21], 3), s['margine']


def test_finestrella_del_volume(scrivania):
    f = scrivania['finestrella']['volume']
    assert circa(f['riquadro'], [772, 854, 377, 89], 1), f
    assert (f['etichetta'], f['valore']) == ('VOLUME · CASSE', '70%')
    assert (f['tacche'], f['accese'], f['rosse']) == (21, 14, 1)
    # +54° di corsa, più 90° perché nella foto l'indice guarda a sinistra.
    assert round(f['angolo']) == 144
    # Gira solo il disco: la cornice sta ferma.
    assert f['cornice'] == 0


def test_finestrella_oltre_il_cento_muto_e_altri_casi(scrivania):
    f = scrivania['finestrella']
    assert f['oltre']['valore'] == '125%' and f['oltre']['accese'] == 21
    assert f['oltre']['rosse'] > 1
    # Muto: 0% e nessuna tacca, ma la manopola resta al suo 70%.
    assert (f['muto']['etichetta'], f['muto']['valore'], f['muto']['accese']) == ('MUTO', '0%', 0)
    assert round(f['muto']['angolo']) == 144
    assert (f['nessuna']['etichetta'], f['nessuna']['valore'], f['nessuna']['accese']) == ('NESSUNA USCITA', '–', 0)
    assert (f['microfono']['etichetta'], f['microfono']['valore']) == ('MICROFONO', '60%')
    assert (f['microfonoSpento']['etichetta'], f['microfonoSpento']['valore']) == ('MICROFONO SPENTO', 'OFF')
    assert (f['tastiera']['etichetta'], f['tastiera']['valore']) == ('TASTIERA', '50%')
    assert (f['luce']['etichetta'], f['luce']['valore']) == ('LUMINOSITÀ', '40%')
    assert f['luce']['angolo'] is None
    assert f['altro']['etichetta'] == 'TOUCHPAD SPENTO' and f['altro']['tacche'] == 0
    assert f['dopo'] is None


def test_centro_audio_scheda_uscita(scrivania):
    a = scrivania['audio']
    assert circa(a['pannello'], [1507, 45, 400, 640], 1), a['pannello']
    assert a['primaScheda'] is True and a['percento'] == ['60%']
    assert circa(a['volume'], [1835, 277, 54, 90], 1), a['volume']
    assert a['muto'] is True and a['dopoFreccia'] == [False, 65]
    assert a['mixer'] == 'Mixer non disponibile'


def test_cavi_dispositivi_come_in_figma(scrivania):
    d = scrivania['audio']['dispositivi']
    assert [v[0] for v in d[:3]] == ['Speaker – Scheda, collegato, 1 di 3',
                                     'Headphones – Scheda, 2 di 3', 'HDMI – Scheda, 3 di 3']
    for voce, (x, y) in zip(d, [(12, 110), (144, 110), (276, 110), (12, 360)]):
        assert circa(voce[1:], [1507 + x, 45 + y, 112, 68], 2), voce
    assert scrivania['audio']['collegato'] == ['Collegato a Casse', 'Collegato a X100']


def test_cavi_simboli_dei_dispositivi_disegnati(scrivania):
    from PIL import Image
    nostro = Image.open(scrivania['cartella'] / 'audio-cavi.png').convert('RGB')
    # Il corpo chiaro della cassa e il monitor, come in Figma.
    for punto in [(1569, 170), (1838, 172)]:
        assert circa(list(nostro.getpixel(punto)), [239, 234, 220], 8), (punto, nostro.getpixel(punto))


def test_cavo_si_muove_solo_la_spina_del_dispositivo(scrivania):
    a = scrivania['audio']
    assert a['fermi'] == [0, 'Estrai la spina e portala qui', 'Collegato a X100']
    assert a['aVuoto'] == 0
    assert a['spostato'] == ['uscita 2', 'Collegato a Cuffie']
    assert a['daTastiera'] == ['uscita 3', 'Collegato a HDMI']


def test_cavo_staccato_spegne_l_audio(scrivania):
    a = scrivania['audio']
    assert a['staccato'] == [True, 'Nessun cavo: audio spento']
    assert a['ricollegato'] == [False, 'Collegato a Casse']


def test_scheda_app_in_ordine_con_i_suoni_di_sistema_in_fondo(scrivania):
    app = scrivania['audio']['app']
    assert [v[0] for v in app] == ['Browser', 'Chat', 'Musica', 'Suoni di sistema']
    assert circa(app[0][1:], [1519, 137, 184, 186], 1), app[0]
    assert scrivania['audio']['indietro'] is True


def test_centro_notifiche_dove_sta_in_figma(scrivania):
    n = scrivania['notifiche']
    assert circa(n['pannello'], [508, 40, 904, 808], 2), n['pannello']
    assert n['nuove'] == '3 nuove'
    x, _, larga, _ = n['avvisi'][0]
    assert circa([x, larga], [521, 448], 2), n['avvisi']
    assert n['data'][1].split()[0].isdigit() and len(n['data'][1].split()) == 2
    giorni, mese = n['giorni'], n['mese']
    assert n['iniziali'] == ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'], n['iniziali']
    assert mese[0].isupper() and mese.split()[-1].isdigit(), mese
    assert len(giorni) == 42 and not any(g.startswith('0') for g, *_ in giorni)
    # Sette colonne a passo 55, dentro il calendario.
    assert circa([giorni[1][1] - giorni[0][1]], [55], 2), giorni[:3]
    assert giorni[6][1] + giorni[6][3] <= 508 + 482 + 409, giorni[6]


def test_non_disturbare_e_cancella_tutto(scrivania):
    n = scrivania['notifiche']
    assert n['disturbo'] is False and n['dopoCancella'] == 0


def test_avviso_a_comparsa(scrivania):
    avviso = scrivania['notifiche']['avviso']
    assert avviso and circa([avviso[0], avviso[1], avviso[2]], [736, 40, 448], 2), avviso


def test_avvisi_in_gruppo_si_aprono_e_si_espandono(scrivania):
    a = scrivania['avvisi']
    assert circa([a['chiuso']['riquadro'][2]], [448])
    assert [r[1] - a['aperto'][0][1] for r in a['aperto']] == [0, 71, 142]
    assert a['giroTab'] == ['Espandi', 'Chiudi', 'Mostra tutte (3)', 'Chiudi Chat']
    assert a['espanso']['riquadro'][3] > a['aperto'][0][3] and a['espanso']['tasti'] == [True, True]


def test_risposta_in_linea_arriva_all_app(scrivania):
    a = scrivania['avvisi']
    assert 'capacita True' in a['chat'] and a['campoAttivo']
    assert "NotificationReplied (3, 'ok')" in a['chat']
    assert a['bannerResta'] and a['bannerDetto'] == 'si' and a['bannerVia']


def test_un_lettore_per_ogni_sorgente(scrivania):
    lettori = scrivania['avvisi']['lettori']
    assert len(lettori) == 2 and all(circa([l['riquadro'][3]], [144]) for l in lettori)
    assert scrivania['avvisi']['comandi'] == 'PlayPause ()\nNext ()\n'


def test_cancella_tutto_lascia_i_permanenti(scrivania):
    assert scrivania['avvisi']['dopoCancella'] == ['Resta qui']


def test_eventi_con_dettaglio_e_ritorno(scrivania):
    a = scrivania['agenda']
    assert a['senzaCalendario'] == ['Collega un calendario']
    assert a['eventi'][:3] == ['OGGI', 'Consegna progetto', '15:00 – 16:00']
    assert a['segni'] == ['background-color: #24427a;', 'background-color: #d29a3a;']
    assert a['dettaglio'][0] == 'Consegna progetto' and a['dettaglio'][-1] == '10 minuti prima'
    assert a['tornato'] and a['altroMese'][1] == 'Seleziona un giorno per vedere gli eventi'
    assert a['senzaEventi'][1] == 'Nessun evento'


def test_calendario_da_tastiera(scrivania):
    a = scrivania['agenda']
    destra, pagina_su, inizio = a['tasti']
    assert destra[0] == 16 and pagina_su == [16, a['oggi'][1]] and inizio == a['oggi']
    assert a['fuocoGiorno'] and circa([a['altezzaCalendario'][3]], [309])


def test_orologi_e_meteo_con_tutti_gli_stati(scrivania):
    a = scrivania['agenda']
    assert a['orologi'][0] == 'OROLOGI MONDIALI' and len(a['orologi']) == 10
    assert a['meteoVuoto'] == ['Seleziona una località meteo…']
    assert a['meteo'][:3] == ['METEO · LONDON', '7°', 'Parzialmente nuvoloso'] and len(a['meteo']) == 14
    assert a['meteoAssente'][1] == 'Meteo non disponibile' and a['riprova'] == 1
    assert a['richiesteRiaprendo'] == 1  # riaprire non fa un'altra richiesta
    assert a['scelta'] == 'Naples' and a['salvata'] == 1


def test_wifi_come_in_figma_e_reti_in_ordine(scrivania):
    c = scrivania['comandi']
    assert circa(c['wifi']['riquadro'][:3], [1507, 45, 400])
    assert c['wifi']['righe'] == ['Wi-Fi', 'Casa, Connessa · protetta', 'Casa 5 GHz, Protetta', 'Vicini, Protetta',
                                  'Biblioteca, Aperta', 'Azienda, Protetta', 'Rete nascosta…']
    assert [r[1:] for r in c['wifiRighe'][:3]] == [[109, 376, 44], [171, 376, 55], [231, 376, 55]]
    assert c['wifiSpento'][-1] == 'Accendi il Wi-Fi per vedere le reti.'


def test_sottomenu_da_tastiera_senza_perdere_il_posto(scrivania):
    # Due frecce in giù, poi arriva una rete nuova: il fuoco resta sulla stessa riga.
    assert scrivania['comandi']['fuoco'] == ['Casa 5 GHz, Protetta', 'Casa 5 GHz, Protetta', True]


def test_password_wifi_nel_pannello(scrivania):
    c = scrivania['comandi']
    assert circa(c['password']['riquadro'], [1507, 45, 400, 258])
    assert c['password']['connetti'] is False and c['passwordPronta'] is True
    assert c['sbagliata'][1] == 'Password non corretta' and c['dopoPassword'] == 'Wi-Fi'
    # Sbagliata: la connessione creata si cancella. Nascosta e senza password: nessuna sicurezza.
    assert c['fatte'][:2] == [['Casa 5 GHz', '/ap/Casa 5 GHz', 'wpa-psk', 'sbagliata', False], 'cancellata']
    assert ['orto', None, None, None, True] in c['fatte']
    assert c['scollega'] == ['Casa', 'Sei collegato a questa rete.'] and c['fatte'][-2:] == ['scollega', 'attiva Biblioteca']


def test_bluetooth_con_batteria_e_attesa(scrivania):
    c = scrivania['comandi']
    assert circa(c['bluetooth']['riquadro'], [1507, 45, 400, 374])
    assert c['bluetooth']['testi'][2:4] == ['Cuffie', 'Connesso · batteria 70%']
    assert c['btAttesa'].count('Connessione…') == 2
    assert c['btDopo'][4:8] == ['Tastiera', 'Connesso', 'Controller', 'Non risponde: è acceso e vicino?']


def test_rete_e_vpn_come_in_figma(scrivania):
    c = scrivania['comandi']
    assert circa(c['rete']['riquadro'], [1507, 45, 400, 312])
    assert c['rete']['testi'][1:5] == ['Ethernet', 'Connessa · 1000 Mb/s', 'VPN', 'Nessuna attiva']
    assert circa(c['vpn']['riquadro'], [1507, 45, 400, 301]) and c['vpn']['testi'][-1] == 'Importa da file…'
    assert c['vpnFatta'] == 'vpn Ufficio' and c['tornaARete'] == 'Rete'


def test_schede_in_piu_e_hardware_mancante(scrivania):
    c = scrivania['comandi']
    assert c['schede'][-2:] == ['Tastiera', 'Fotocamera'] and c['fotocamera'][1] == 'In uso'
    assert c['aereo'][1] == 'Non disponibile' and c['notte'][1] == 'Attiva fino alle 23:59'
    assert c['bloccato'] == [['Wi-Fi  ›', 'Bloccato dall’interruttore del computer'], True]
    assert c['tastiera'] == ['Spenta', 'Bassa', 'Alta'] and c['tastieraAlta'] == 100
    assert c['schermi'][1:] == ['Schermo integrato', '40%', 'Monitor', '90%']


def test_conferma_conta_i_secondi_e_parte_dall_azione(scrivania):
    c = scrivania['conferme']
    assert c['spegni']['riquadro'][2] == 460 and c['spegni']['fuoco'] == 'Spegni'
    assert c['spegni']['testi'][1] == 'Il computer si spegnerà da solo tra 60 secondi.'
    assert int(c['dopo'].split()[-2]) < 60


def test_conferma_aggiornamenti_e_batteria(scrivania):
    c = scrivania['conferme']
    assert c['leva'][0] is True and c['leva'][1][2:] == [434, 44] and c['leva'][2] is False
    assert c['batteria'][-1].startswith('Collega l’alimentatore') and c['batteriaLeva'] == [False, False]
    assert 'Installa gli aggiornamenti in sospeso' not in c['esci']


def test_conferma_app_che_lavorano_e_opzioni_di_avvio(scrivania):
    c = scrivania['conferme']
    testi, conto, tasti = c['bloccata']
    assert 'Copia di file in corso' in testi and 'Un’altra persona' in testi
    assert conto == 0 and tasti == ['Annulla', 'Riavvia comunque']
    assert c['alt'] == ['Annulla', 'Opzioni di avvio']


def test_chiavetta_collegata_espulsa_e_occupata(scrivania):
    c = scrivania['chiavetta']
    assert circa(c['collegata']['riquadro'][:3], [736, 40, 448])
    assert c['collegata']['testi'][2] == 'Chiavetta «ARCHIVIO» collegata'
    assert c['collegata']['testi'][3].endswith('liberi') and c['collegata']['tasti'][-1] == 'Espelli'
    assert c['rimuovi']['testi'][2:] == ['Ora puoi rimuovere «ARCHIVIO»', 'La scrittura dei dati è terminata.']
    assert c['occupata']['testi'][2] == '«ARCHIVIO» non si può rimuovere'


def test_manopola_da_tastiera_e_sulla_scala(scrivania):
    # PagSu +10%, Inizio, Fine, clic sul 5 della scala.
    assert scrivania['audio']['tasti'] == [75, 0, 100, 50]
    # A metà corsa l'indice guarda in alto; la cornice non si muove.
    assert [round(v) for v in scrivania['audio']['rotella']] == [0, 90]


def test_app_che_smette_resta_cinque_secondi(scrivania):
    assert scrivania['audio']['appFinita'] == [True, False]


def test_attivita_velo_ricerca_e_tutte_le_app(scrivania):
    a = scrivania['attivita']['attivita']
    assert a['velo'] == 'background-color: rgb(73,45,29);', a['velo']
    assert circa(a['cerca'], [710, 70, 500, 44], 3), a['cerca']
    assert circa(a['tutte'], [890, 890, 140, 40], 3), a['tutte']


def test_griglia_delle_app_come_in_figma(scrivania):
    g = scrivania['attivita']['griglia']
    assert g['velo'] == 'background-color: rgb(239,234,220);' and g['tutte'] is None
    assert circa(g['cerca'], [339, 89, 1243, 55], 3), g['cerca']
    celle = sorted(scrivania['attivita']['celle'], key=lambda c: (c[1], c[0]))  # Come si leggono.
    pagine = scrivania['attivita']['pagine']
    assert not pagine or pagine == [True] + [False] * (len(pagine) - 1), pagine
    # Dieci per riga, in quattro righe, centrate; sotto la ricerca, sopra il dock.
    righe = sorted({y for _, y, _, _ in celle})
    assert len([c for c in celle if c[1] == righe[0]]) == 10, celle
    assert scrivania['attivita']['perPagina'] == [10, 4]
    prima, ultima = celle[0], celle[9]
    assert circa([prima[0]], [1920 - ultima[0] - ultima[2]], 2), (prima, ultima)
    assert prima[1] >= 144, prima
    passo = (righe[1] - righe[0]) if len(righe) > 1 else prima[3]
    assert prima[1] + 3 * passo + prima[3] <= 964, (prima, passo)


def test_cambio_finestra_caselle_da_155(scrivania):
    c = scrivania['cambio']
    assert c['mostrato'] and circa(c['caselle'][0][2:], [155, 155], 2), c


def test_blocco_e_sblocco_come_in_figma(scrivania):
    b = scrivania['blocco']
    assert b['velo'] == [0, 0, 1920, 1080], b
    assert circa([b['ora'][1], b['data'][1]], [190, 370], 16), b
    assert circa(b['password'], [760, 640, 400, 48], 12), b
    assert circa([b['nome'][1]], [485], 16), b


def test_menu_contestuale_scuro(scrivania):
    from PIL import Image
    x, y, larga, alta = scrivania['menu']['riquadro']
    assert larga >= 270 and alta > 60, scrivania['menu']
    foto = Image.open(scrivania['cartella'] / 'menu.png').convert('RGB')
    assert circa(list(foto.getpixel((x + 4, y + alta // 2))), [29, 29, 27], 4)


def test_dialogo_esegui_largo_500_al_centro(scrivania):
    x, _, larga, _ = scrivania['esegui']['riquadro']
    assert circa([x, larga], [710, 500], 3), scrivania['esegui']


def test_dock_modalita_pannello(scrivania):
    pannello = passo(scrivania, 'pannello')
    assert circa(pannello['campo'], [13, 977, 1698, 90]), pannello


@pytest.mark.parametrize('nome, atteso', [
    ('file', 'File'), ('risorse', 'Risorse'), ('impostazioni', 'Impostazioni'),
    ('audio', 'Impostazioni'), ('cartella', 'File')])
def test_le_nostre_app_si_aprono_e_la_shell_le_riconosce(scrivania, nome, atteso):
    ident = f'org.frentani.{atteso}'
    assert scrivania['app'][nome] == [ident, f'{ident}.desktop', atteso]


def test_la_shell_ascolta_le_nostre_impostazioni_e_non_altri(scrivania):
    assert scrivania['app']['identifica'] == [True, False]


def test_giradischi_non_si_apre_nell_angolo_sotto_la_barra(scrivania):
    x, y = scrivania['giradischi']['nata']
    assert x > 0 and y >= 32, (x, y)


def test_giradischi_finestra_di_figma(scrivania):
    g = scrivania['giradischi']
    assert g['aperta'], 'Giradischi non si è aperto'
    assert circa(g['riquadro'], [672, 150, 576, 660], 2), g
    assert circa(g['piccola'], [1539, 946, 360, 113], 3), g


def test_giradischi_comanda_il_lettore(scrivania):
    comandi = scrivania['giradischi']['comandi']
    assert 'PlayPause ()' in comandi and 'Set LoopStatus Playlist' in comandi, comandi


def test_icone_sulla_scrivania_nella_griglia_di_figma(scrivania):
    from PIL import Image
    with Image.open(scrivania['cartella'] / 'scrivania.png') as immagine:
        scatto = immagine.convert('RGB')
    # Il nome del primo file sta su una targhetta scura 96×20 da x 44, y 134.
    dentro, fuori = scatto.getpixel((47, 144)), scatto.getpixel((47, 124))
    assert sum(dentro) < sum(fuori) - 60, (dentro, fuori)
    # Riquadro di scelta 104×104 da x 40, y 172.
    with Image.open(scrivania['cartella'] / 'scrivania-scelta.png') as immagine:
        scelta = immagine.convert('RGB')
    chiaro = [x for x in range(20, 180) if scelta.getpixel((x, 180))[2] > scatto.getpixel((x, 180))[2] + 15]
    assert circa([chiaro[0], chiaro[-1] + 1], [40, 144], 1), (chiaro[0], chiaro[-1])
    # Passo 116: la seconda targhetta sta esattamente una cella più sotto.
    assert sum(scatto.getpixel((47, 260))) < sum(scatto.getpixel((47, 240))) - 60


def test_menu_della_scrivania_largo_come_in_figma(scrivania):
    menu = scrivania['scrivania']['menu']
    assert menu and circa(menu[0][2:3], [270], 4), menu


def test_affianca_con_super_t(scrivania):
    a = scrivania['affianca']
    assert a['pannello'] and circa(a['pannello'], [600, 270, 720, 440], 1), a
    assert a['finestre'] == 2 and a['chiusoConEsc'], a


def test_affianca_senza_altre_finestre(scrivania):
    vuoto = scrivania['affianca']['vuoto']
    assert vuoto and circa(vuoto, [600, 270, 720, 330], 1), vuoto


def test_super_t_affianca_la_finestra_scelta(scrivania):
    a = scrivania['affianca']
    assert a['sceltaDavanti'], a
    assert circa(a['coppia'][0], [8, 42, 948, 914], 2), a
    assert circa(a['coppia'][1], [964, 42, 948, 914], 2), a


def test_super_t_sposta_la_finestra_attiva(scrivania):
    a = scrivania['affianca']
    assert circa(a['altoDestra'], [964, 42, 948, 453], 2), a


def test_mezzo_schermo_con_distanza_8(scrivania):
    a = scrivania['affianca']
    assert circa(a['sinistra'], [8, 42, 948, 914], 2), a
    assert circa(a['destra'], [964, 42, 948, 914], 2), a


def test_assistente_nello_spazio_rimasto(scrivania):
    a = scrivania['affianca']
    assert a['assistente'] and circa(a['assistente'], [964, 42, 948, 914], 2), a
    assert circa(a['carte'][0], [1048, 132, 380, 250], 2), a
    assert circa(a['carte'][1], [1449, 132, 380, 250], 2), a
    assert a['assistenteChiuso']


def test_maniglia_fra_due_finestre(scrivania):
    a = scrivania['affianca']
    assert a['maniglia'] and a['maniglia'][2:] == [12, 100], a
    assert a['percentuale'] == '62% · 38%' and a['manigliaVia'], a
    sinistra, destra = a['dopo']
    assert circa([destra[0] - sinistra[0] - sinistra[2]], [8], 1), a


def test_dock_come_in_figma(scrivania):
    (campo,) = geometrie(scrivania, 'frentani-dock-campo')
    (nero,) = geometrie(scrivania, 'frentani-dock-blocco')
    icone = geometrie(scrivania, 'frentani-dock-app')
    (libreria,) = geometrie(scrivania, 'frentani-dock-libreria')
    assert circa(campo, [572, 977, 581, 90]), campo
    assert circa(libreria, [1161, 977, 90, 90]), libreria
    assert circa(nero, [1259, 977, 90, 90]), nero
    assert len(icone) == 9    # otto nel campo, poi quella della Libreria nel suo riquadro
    for i, icona in enumerate(icone[:8]):
        assert circa(icona, [593 + 69 * i, 994, 56, 56]), (i, icona)
    assert circa(icone[8], [1178, 994, 56, 56]), icone[8]


# Colori presi dalla schermata Figma: legno, smusso, fessura, arancione.
@pytest.mark.parametrize('x,y', [(300, 4), (1500, 16), (300, 31), (300, 36),
                                 (100, 500), (1700, 700), (960, 300),
                                 (630, 983), (1225, 983), (26, 15), (1855, 880),
                                 (1782, 15), (1806, 15),
                                 (645, 1000)])
def test_colore_come_in_figma(scrivania, x, y):
    from PIL import Image
    # Nel dock il campo è più a sinistra di 42 px e il blocco più a destra di 43: in mezzo c'è la Libreria.
    spostato = x + {630: -42, 645: -42, 1225: 43}.get(x, 0) if y > 900 else x
    # La fessura sta 4 px più in basso che in Figma: comincia dove finisce il legno.
    giu = y + 4 if (x, y) in ((300, 31), (300, 36)) else y
    nostro = Image.open(scrivania['cartella'] / 'schermo.png').convert('RGB').getpixel((spostato, giu))
    figma = Image.open(costruisci.RADICE / 'prove/riferimenti/30-406.png').convert('RGB').getpixel((x, y))
    assert circa(nostro, figma, 12), (nostro, figma)
