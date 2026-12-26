import pytest

import costruisci

ORIGINALE = """import * as Layout from './layout.js';

async function _initializeUI() {
    layoutManager.init();
    overview.init();
}
"""


@pytest.fixture(scope='module')
def fatta(tmp_path_factory):
    """Una costruzione sola: le prove la leggono e basta."""
    cartella = tmp_path_factory.mktemp('fatta')
    costruisci.costruisci(cartella)
    return cartella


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


def test_costruisci_prepara_overlay_e_modo(fatta):
    main = (fatta / 'overlay/ui/main.js').read_text()
    assert 'Frentani.enable(' in main
    assert (fatta / 'overlay/ui/frentani/index.js').is_file()
    modo = (fatta / 'share/gnome-shell/modes/frentani.json').read_text()
    assert 'ubuntu-dock@ubuntu.com' not in modo
    assert 'ding@rastersoft.com' in modo


def test_costruisci_ritaglia_le_texture(fatta):
    from PIL import Image
    immagini = fatta / 'overlay/ui/frentani/immagini'
    assert Image.open(immagini / 'barra.png').size == (3840, 64)
    assert Image.open(immagini / 'sfondo.jpg').size == (3840, 2160)
    # La Shell le decodifica alla prima apertura del pannello: piccole, o si sente l'attesa.
    assert max(Image.open(immagini / 'levetta-su.png').size) == 132
    assert max(Image.open(immagini / 'accensione.png').size) == 162
    assert (immagini / 'app/mostra-applicazioni.svg').is_file()


def test_ritocca_cambia_la_riga_o_si_ferma():
    assert costruisci.ritocca('a = 1;\n', 'a = 1;', 'a = 2;') == 'a = 2;\n'
    with pytest.raises(costruisci.ShellCambiata):
        costruisci.ritocca('a = 3;\n', 'a = 1;', 'a = 2;')


def test_costruisci_rimpicciolisce_le_icone_del_cambio_finestra(fatta):
    assert 'let iconSize = qi(74);' in (fatta / 'overlay/ui/altTab.js').read_text()


def test_costruisci_mette_il_velo_sulla_schermata_di_blocco(fatta):
    blocco = (fatta / 'overlay/ui/unlockDialog.js').read_text()
    assert 'frentani-velo-blocco' in blocco and 'const BLUR_RADIUS = 0;' in blocco


def test_costruisci_installa_giradischi(fatta):
    from pathlib import Path
    voce = (fatta / 'share/applications/org.frentani.Giradischi.desktop').read_text()
    assert '-m giradischi' in voce and (fatta / 'apps/giradischi/__main__.py').is_file()
    icona = next(r[5:] for r in voce.splitlines() if r.startswith('Icon='))
    assert Path(icona).is_file()


def test_copia_delle_estensioni_ritoccata_senza_toccare_quelle_di_sistema(fatta):
    ding = fatta / 'share/gnome-shell/extensions/ding@rastersoft.com'
    assert 'CELLA = 116' in (ding / 'app/desktopGrid.js').read_text()
    assert 'menuFrentani.riordina(this)' in (ding / 'app/desktopManager.js').read_text()
    assert (ding / 'app/menuFrentani.js').is_file()
    assert '.file-label' in (ding / 'app/stylesheet.css').read_text().split('/* FRENTANI */')[1]
    assert 'CELLA' not in (costruisci.ESTENSIONI / 'ding@rastersoft.com/app/desktopGrid.js').read_text()


def test_le_nostre_app_hanno_la_voce_e_partono(fatta):
    voci = fatta / 'share/applications'
    file = (voci / 'org.frentani.File.desktop').read_text()
    assert 'MimeType=inode/directory;' in file and '-m gestore_file %U' in file
    # Riaperto dal bus, File già acceso non fa partire un altro Python.
    assert 'DBusActivatable=true' in file
    assert 'Icon=org.frentani.Risorse' in (voci / 'org.frentani.Risorse.desktop').read_text()
    for modulo in costruisci.APP:
        assert (fatta / 'apps' / modulo / '__main__.py').is_file()
    # comune cerca il tema accanto ad apps
    assert (fatta / 'tema/gtk-4.0.css').is_file()


def test_i_pannelli_di_gnome_aprono_le_nostre_impostazioni(fatta):
    voci = fatta / 'share/applications'
    audio = (voci / 'gnome-sound-panel.desktop').read_text()
    assert 'Exec=gnome-control-center' not in audio and '-m impostazioni sound\n' in audio
    assert '-m impostazioni system about\n' in (voci / 'gnome-about-panel.desktop').read_text()


def test_le_app_di_gnome_restano_con_un_altro_nome(fatta):
    voce = (fatta / 'share/applications/org.gnome.Nautilus.desktop').read_text()
    assert 'Name[it]=File (GNOME)\n' in voce and voce.count('Name[it]=') == 1 and 'Exec=nautilus --new-window %U' in voce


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


def test_il_profilo_di_prova_non_eredita_la_sessione_frentani(tmp_path, monkeypatch):
    # Le prove lanciate da dentro Frentani leggevano il database vero della sessione.
    import profilo
    monkeypatch.setenv('DCONF_PROFILE', 'frentani')
    monkeypatch.setenv('FRENTANI_BUILD', '/var/lib/frentani/attuale')
    monkeypatch.setenv('FRENTANI_DATI', '/var/lib/frentani/attuale/share')
    env, _ = profilo.prepara(tmp_path, tmp_path / 'build')
    assert not [k for k in ('DCONF_PROFILE', 'FRENTANI_BUILD', 'FRENTANI_DATI') if k in env]


def test_la_verifica_elenca_tutti_i_punti_saltati(monkeypatch):
    assert costruisci.verifica() == []
    monkeypatch.setitem(costruisci.RITOCCHI, 'ui/panel.js', [('riga che non c’è 1', ''), ('riga che non c’è 2', '')])
    monkeypatch.setattr(costruisci, 'AGGANCIO', '    nonCePiu();\n')
    saltati = costruisci.verifica()
    assert len(saltati) == 3 and all('panel.js' in s or 'main.js' in s for s in saltati), saltati


def test_un_ritocco_solo_estetico_che_salta_non_ferma_la_costruzione():
    vecchio = 'const WIGGLE_OFFSET = 6;'
    assert costruisci.applica('const WIGGLE_OFFSET = 7;', [(vecchio, 'x')]) == 'const WIGGLE_OFFSET = 7;'
    assert costruisci.applica(vecchio, [(vecchio, 'x')]) == 'x'
    with pytest.raises(costruisci.ShellCambiata):
        costruisci.applica('altro', [('una riga che serve', 'x')])
    tutti = {v for cambi in costruisci.RITOCCHI.values() for v, _ in cambi}
    assert costruisci.ESTETICI <= tutti, costruisci.ESTETICI - tutti
