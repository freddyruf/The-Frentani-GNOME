import pytest

import costruisci

ORIGINALE = """import * as Layout from './layout.js';

async function _initializeUI() {
    layoutManager.init();
    overview.init();
}
"""


def test_aggancia_chiama_frentani_dopo_overview_init():
    nuovo = costruisci.aggancia(ORIGINALE)
    prima, dopo = nuovo.split('overview.init();')
    assert 'Frentani.enable(' not in prima
    assert 'Frentani.enable(' in dopo
    assert "from './frentani/index.js'" in nuovo
    assert nuovo.count('// FRENTANI:') == 2


def test_aggancia_si_ferma_se_la_shell_e_cambiata():
    with pytest.raises(costruisci.ShellCambiata):
        costruisci.aggancia('async function _initializeUI() {}')


def test_costruisci_prepara_overlay_e_modo(tmp_path):
    costruisci.costruisci(tmp_path)
    main = (tmp_path / 'overlay/ui/main.js').read_text()
    assert 'Frentani.enable(' in main
    assert (tmp_path / 'overlay/ui/frentani/index.js').is_file()
    modo = (tmp_path / 'share/gnome-shell/modes/frentani.json').read_text()
    assert 'ubuntu-dock@ubuntu.com' not in modo
    assert 'ding@rastersoft.com' in modo


def test_costruisci_ritaglia_le_texture(tmp_path):
    from PIL import Image
    costruisci.costruisci(tmp_path)
    immagini = tmp_path / 'overlay/ui/frentani/immagini'
    assert Image.open(immagini / 'barra.png').size == (1920, 32)
    assert Image.open(immagini / 'sfondo.jpg').size == (1920, 1080)
    assert (immagini / 'app/mostra-applicazioni.svg').is_file()


def test_ritocca_cambia_la_riga_o_si_ferma():
    assert costruisci.ritocca('a = 1;\n', 'a = 1;', 'a = 2;') == 'a = 2;\n'
    with pytest.raises(costruisci.ShellCambiata):
        costruisci.ritocca('a = 3;\n', 'a = 1;', 'a = 2;')


def test_costruisci_rimpicciolisce_le_icone_del_cambio_finestra(tmp_path):
    costruisci.costruisci(tmp_path)
    assert 'let iconSize = 74;' in (tmp_path / 'overlay/ui/altTab.js').read_text()


def test_costruisci_mette_il_velo_sulla_schermata_di_blocco(tmp_path):
    costruisci.costruisci(tmp_path)
    blocco = (tmp_path / 'overlay/ui/unlockDialog.js').read_text()
    assert 'frentani-velo-blocco' in blocco and 'const BLUR_RADIUS = 0;' in blocco


def test_costruisci_installa_giradischi(tmp_path):
    from pathlib import Path
    costruisci.costruisci(tmp_path)
    voce = (tmp_path / 'share/applications/org.frentani.Giradischi.desktop').read_text()
    assert '-m giradischi' in voce and (tmp_path / 'apps/giradischi/__main__.py').is_file()
    icona = next(r[5:] for r in voce.splitlines() if r.startswith('Icon='))
    assert Path(icona).is_file()


def test_copia_delle_estensioni_ritoccata_senza_toccare_quelle_di_sistema(tmp_path):
    costruisci.costruisci(tmp_path)
    ding = tmp_path / 'share/gnome-shell/extensions/ding@rastersoft.com'
    assert 'CELLA = 116' in (ding / 'app/desktopGrid.js').read_text()
    assert 'menuFrentani.riordina(this)' in (ding / 'app/desktopManager.js').read_text()
    assert (ding / 'app/menuFrentani.js').is_file()
    assert '.file-label' in (ding / 'app/stylesheet.css').read_text().split('/* FRENTANI */')[1]
    assert 'CELLA' not in (costruisci.ESTENSIONI / 'ding@rastersoft.com/app/desktopGrid.js').read_text()


def test_le_nostre_app_hanno_la_voce_e_partono(tmp_path):
    costruisci.costruisci(tmp_path)
    voci = tmp_path / 'share/applications'
    file = (voci / 'org.frentani.File.desktop').read_text()
    assert 'MimeType=inode/directory;' in file and '-m gestore_file %U' in file
    assert 'Icon=org.frentani.Risorse' in (voci / 'org.frentani.Risorse.desktop').read_text()
    for modulo in costruisci.APP:
        assert (tmp_path / 'apps' / modulo / '__main__.py').is_file()
    # comune cerca il tema accanto ad apps
    assert (tmp_path / 'tema/gtk-4.0.css').is_file()


def test_i_pannelli_di_gnome_aprono_le_nostre_impostazioni(tmp_path):
    costruisci.costruisci(tmp_path)
    voci = tmp_path / 'share/applications'
    audio = (voci / 'gnome-sound-panel.desktop').read_text()
    assert 'Exec=gnome-control-center' not in audio and '-m impostazioni sound\n' in audio
    assert '-m impostazioni system about\n' in (voci / 'gnome-about-panel.desktop').read_text()


def test_le_app_di_gnome_restano_con_un_altro_nome(tmp_path):
    costruisci.costruisci(tmp_path)
    voce = (tmp_path / 'share/applications/org.gnome.Nautilus.desktop').read_text()
    assert 'Name=File (GNOME)\n' in voce and 'Exec=nautilus --new-window %U' in voce


def test_il_dock_dell_utente_passa_alle_nostre_app():
    import profilo
    assert profilo.preferite_nostre(['org.gnome.Nautilus.desktop', 'firefox.desktop', 'org.gnome.Settings.desktop']) == [
        'org.frentani.File.desktop', 'firefox.desktop', 'org.frentani.Impostazioni.desktop']


def test_emoji_del_sistema_con_nomi_italiani_e_toni():
    dati = costruisci.emoji()
    assert list(dati) == ['Faccine', 'Persone', 'Natura', 'Cibo', 'Attività', 'Viaggi', 'Oggetti', 'Simboli', 'Bandiere']
    assert dati['Faccine'][0][0] == '😀' and dati['Simboli'][0][0] == '❤️' and dati['Simboli'][0][1] == 'cuore rosso'
    assert dati['Persone'][0][3] == ['👋🏻', '👋🏼', '👋🏽', '👋🏾', '👋🏿']
    tutte = [voce[0] for voci in dati.values() for voce in voci]
    assert len(tutte) > 1500 and len(tutte) == len(set(tutte))


def test_la_finestra_di_prova_non_usa_la_cartella_di_servizio_vera(monkeypatch, tmp_path):
    import profilo
    # Con quella vera il portale dei file dell'anteprima prende il posto di quello di
    # sistema, e le app Flatpak non partono più.
    monkeypatch.setenv('XDG_RUNTIME_DIR', '/run/user/1000')
    monkeypatch.setenv('WAYLAND_DISPLAY', 'wayland-0')
    env = {}
    profilo.nella_sessione(env, tmp_path)
    assert env['XDG_RUNTIME_DIR'] == str(tmp_path / 'run')
    assert env['WAYLAND_DISPLAY'] == '/run/user/1000/wayland-0'
    assert env['PIPEWIRE_RUNTIME_DIR'] == '/run/user/1000'
    assert env['PULSE_SERVER'] == 'unix:/run/user/1000/pulse/native'
