"""Il foglio della schermata di accesso: si carica nella Shell senza errori. GDM non viene toccato."""
import shutil

import accesso
import costruisci
import profilo
import servizi_finti

DISEGNA = """
import GioP from 'gi://Gio';
import GLibP from 'gi://GLib';
import StP from 'gi://St';
import ShellP from 'gi://Shell';
import ClutterP from 'gi://Clutter';
GLibP.timeout_add(0, 3500, () => {
    const base = GLibP.getenv('FRENTANI_ACCESSO');
    GioP.resources_register(GioP.Resource.load(`${base}/gdm-theme.gresource`));
    overview.hide();
    const foglio = GioP.File.new_for_uri('resource:///org/gnome/shell/theme/gdm.css');
    StP.ThemeContext.get_for_stage(global.stage).set_theme(new StP.Theme({application_stylesheet: foglio}));
    panel.add_style_class_name('login-screen');
    const fondo = new StP.Widget({name: 'lockDialogGroup', width: 1920, height: 1080});
    const dialogo = new StP.BoxLayout({style_class: 'login-dialog', vertical: true});
    dialogo.set_position(748, 300);
    const utente = new StP.BoxLayout({style_class: 'user-widget vertical', vertical: true, x_align: ClutterP.ActorAlign.CENTER});
    const icona = new StP.Bin({style_class: 'user-icon', x_align: ClutterP.ActorAlign.CENTER});
    icona.child = new StP.Icon({icon_name: 'avatar-default-symbolic'});
    utente.add_child(icona);
    utente.add_child(new StP.Label({text: 'Utente', style_class: 'user-widget-label', x_align: ClutterP.ActorAlign.CENTER}));
    dialogo.add_child(utente);
    dialogo.add_child(new StP.PasswordEntry({style_class: 'login-dialog-prompt-entry', text: 'password'}));
    dialogo.add_child(new StP.Label({text: 'Password errata', style_class: 'login-dialog-message login-dialog-message-warning'}));
    dialogo.add_child(new StP.Button({style_class: 'login-dialog-button', x_align: ClutterP.ActorAlign.CENTER,
        child: new StP.Icon({icon_name: 'emblem-system-symbolic', style: 'icon-size: 16px; padding: 14px;'})}));
    fondo.add_child(dialogo);
    layoutManager.uiGroup.insert_child_below(fondo, layoutManager.panelBox);
    GLibP.timeout_add(0, 1500, () => {
        const uscita = GioP.File.new_for_path(`${base}/accesso.png`).replace(null, false, 0, null);
        new ShellP.Screenshot().screenshot(false, uscita, () => { uscita.close(null); global.context.terminate(); });
        return false;
    });
    return false;
});
"""


def test_il_foglio_di_accesso_si_carica_nella_shell(tmp_path):
    accesso.prepara(tmp_path / 'gdm-theme.gresource')
    main = tmp_path / 'build/overlay/ui/main.js'
    main.parent.mkdir(parents=True)
    main.write_text(costruisci.originale('ui/main.js') + DISEGNA)
    sfondo = tmp_path / 'build/overlay/ui/frentani/immagini/sfondo.jpg'
    sfondo.parent.mkdir(parents=True)
    sfondo.touch()
    env, comando = profilo.prepara(tmp_path, tmp_path / 'build')
    env['FRENTANI_ACCESSO'] = str(tmp_path)
    comando = [c.replace('--mode=frentani', '--mode=user') for c in comando]
    with servizi_finti.servizi(tmp_path / 'finti') as (finti, _):
        registro = profilo.esegui_senza_schermo({**env, **finti}, comando, tmp_path / 'registro.txt')
    assert (tmp_path / 'accesso.png').is_file(), registro[-3000:]
    assert 'JS ERROR' not in registro, registro[-3000:]
    assert 'parsing' not in registro.lower(), registro[-3000:]
    shutil.copy(tmp_path / 'accesso.png', costruisci.RADICE / 'prove/ultima-accesso.png')


def test_gli_altri_file_del_tema_di_ubuntu_restano_uguali(tmp_path):
    accesso.prepara(tmp_path / 'g')
    nostri, loro = accesso.elenco(tmp_path / 'g'), accesso.elenco(accesso.YARU)
    assert set(nostri) - set(loro) == {f'{accesso.TEMA}/frentani-barra.png'}
    for nome in loro:
        if nome != f'{accesso.TEMA}/gdm.css':
            assert accesso.estrai(tmp_path / 'g', nome) == accesso.estrai(accesso.YARU, nome)
