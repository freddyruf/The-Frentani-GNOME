"""La barra laterale: Recenti, Preferiti, Posizioni, Etichette."""
from pathlib import Path

from gi.repository import Gdk, Gio, GLib, Gtk

from comune import scatola, svuota, testo

from . import modello as m
from testi import _

SPECIALI = GLib.UserDirectory


def cartelle_principali(speciale=GLib.get_user_special_dir, casa=None):
    """[(nome, icona, percorso)] di Documenti, Scaricati, Immagini, Musica e Video."""
    casa = casa or GLib.get_home_dir()
    trovate = []
    for nome, quale, icona, di_riserva in (
            (_('Documenti'), SPECIALI.DIRECTORY_DOCUMENTS, 'folder-documents', ('Documenti', 'Documents')),
            (_('Scaricati'), SPECIALI.DIRECTORY_DOWNLOAD, 'folder-download-symbolic', ('Scaricati', 'Downloads')),
            (_('Immagini'), SPECIALI.DIRECTORY_PICTURES, 'folder-pictures-symbolic', ('Immagini', 'Pictures')),
            (_('Musica'), SPECIALI.DIRECTORY_MUSIC, 'folder-music-symbolic', ('Musica', 'Music')),
            (_('Video'), SPECIALI.DIRECTORY_VIDEOS, 'folder-videos-symbolic', ('Video', 'Videos'))):
        percorso = speciale(quale)
        # Se la cartella è stata spostata, Ubuntu lascia il suo posto puntato sulla casa.
        if not percorso or Path(percorso) == Path(casa):
            percorso = next((str(Path(casa, n)) for n in di_riserva if Path(casa, n).is_dir()), None)
        if percorso:
            trovate.append((nome, icona, percorso))
    return trovate


class Laterale(Gtk.ScrolledWindow):
    def __init__(self, finestra):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER, width_request=180)
        self.add_css_class('laterale')
        self.finestra, self.regole = finestra, finestra.regole
        self.colonna = scatola(True)
        self.set_child(self.colonna)
        self.voci = []
        self.dischi = Gio.VolumeMonitor.get()
        # La finestra li stacca chiudendosi: vivono più di lei, che continuerebbe a ridisegnarsi per nessuno.
        self.fili = [(chi, chi.connect(segnale, lambda *_: self.riempi())) for chi, segnali in (
            (self.dischi, ('mount-added', 'mount-removed', 'mount-changed', 'volume-added',
                           'volume-removed', 'volume-changed', 'drive-connected', 'drive-disconnected')),
            (self.regole, ('changed::cartelle-recenti', 'changed::etichette', 'changed::gruppi-chiusi')),
        ) for segnale in segnali]
        # Rilascio su un punto vuoto: la cartella entra nei Preferiti.
        lascia = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        lascia.connect('drop', lambda _t, valore, *_: self._nuovi_preferiti(valore.get_files()))
        self.colonna.add_controller(lascia)
        self.riempi()

    def _nuovi_preferiti(self, file):
        presi = [f for f in file if f.query_file_type(Gio.FileQueryInfoFlags.NONE, None) == m.CARTELLA]
        for f in presi:
            self.finestra.aggiungi_preferito(f)
        return bool(presi)

    def preferiti(self):
        """[(nome, icona, posizione, tolto dai segnalibri?)]"""
        fissi = [(_('File recenti'), 'document-open-recent-symbolic', ('recenti', _('File recenti')), None)]
        scrivania = GLib.get_user_special_dir(SPECIALI.DIRECTORY_DESKTOP)
        if scrivania and scrivania != GLib.get_home_dir():
            fissi.append((_('Scrivania'), 'user-desktop', Gio.File.new_for_path(scrivania), None))
        fissi += [(nome, icona, Gio.File.new_for_path(percorso), None) for nome, icona, percorso in cartelle_principali()]
        fissi.append((_('Applicazioni'), 'view-list-symbolic', ('applicazioni', _('Applicazioni')), None))
        gia = {p.get_uri() for _, _, p, _ in fissi if isinstance(p, Gio.File)}
        for uri, nome in m.segnalibri():
            if uri not in gia:
                file = Gio.File.new_for_uri(uri)
                fissi.append((nome or GLib.filename_display_name(file.get_basename() or uri),
                              'folder', file, uri))
        return fissi

    def riempi(self):
        barra = self.get_vadjustment().get_value()
        svuota(self.colonna)
        self.voci = []
        gruppi = [(_('Preferiti'), self._preferiti), (_('Posizioni'), self._posizioni), (_('Etichette'), self._etichette)]
        privacy = self.finestra.privacy
        if self.regole['cartelle-recenti'] and (not privacy or privacy['remember-recent-files']):
            gruppi.insert(0, (_('Recenti'), self._recenti))
        for nome, metti in gruppi:
            chiuso = nome in self.regole['gruppi-chiusi']
            titolo = Gtk.Button(child=testo(nome), tooltip_text=_('Apri il gruppo') if chiuso else _('Chiudi il gruppo'))
            titolo.add_css_class('gruppo')
            titolo.connect('clicked', lambda _b, nome=nome: self._chiudi(nome))
            self.colonna.append(titolo)
            if not chiuso:
                metti()
        self.segna()
        GLib.idle_add(lambda: self.get_vadjustment().set_value(barra) and None)

    def _chiudi(self, nome):
        chiusi = list(self.regole['gruppi-chiusi'])
        chiusi.remove(nome) if nome in chiusi else chiusi.append(nome)
        self.regole['gruppi-chiusi'] = chiusi

    def _riga(self, nome, icona, luogo, clic=None, menu=None, espelli=None, spento=False, punto=None):
        dentro = scatola(False, 8)
        if punto:
            segno = testo('', width_request=16, xalign=.5)
            segno.set_markup(f'<span color="{GLib.markup_escape_text(punto)}" size="large">●</span>')
        else:
            segno = Gtk.Image(pixel_size=16)
            segno.set_from_gicon(icona) if isinstance(icona, Gio.Icon) else segno.set_from_icon_name(icona)
            segno.set_opacity(.6 if spento else 1)
        dentro.append(segno)
        dentro.append(testo(nome, hexpand=True))
        riga = Gtk.Button(child=dentro, tooltip_text=nome)
        riga.add_css_class('voce')
        riga.connect('clicked', lambda *_: clic() if clic else self.finestra.vai(luogo))
        tutta = Gtk.Overlay(child=riga)
        if espelli:
            fuori = Gtk.Button(icon_name='media-eject-symbolic', halign=Gtk.Align.END, valign=Gtk.Align.CENTER,
                               tooltip_text=_('Espelli {}').format(nome), margin_end=5)
            fuori.add_css_class('espelli')
            fuori.connect('clicked', lambda *_: espelli())
            tutta.add_overlay(fuori)
        if menu:
            destro = Gtk.GestureClick(button=3)

            def premuto(gesto, _n, x, y):
                gesto.set_state(Gtk.EventSequenceState.CLAIMED)
                self.finestra.menu(menu(), riga, x, y)
            destro.connect('pressed', premuto)
            riga.add_controller(destro)
        if isinstance(luogo, Gio.File):
            lascia = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
            lascia.connect('drop', lambda t, valore, *_: self.finestra.lasciati(
                valore.get_files(), luogo, t.get_current_drop().get_actions()))
            self.finestra.proponi(lascia, lambda: luogo)
            riga.add_controller(lascia)
        elif luogo and luogo[0] == 'etichetta':
            lascia = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
            lascia.connect('drop', lambda _t, valore, *_: self.finestra.etichetta(
                valore.get_files(), luogo[1], True) or True)
            riga.add_controller(lascia)
        self.colonna.append(tutta)
        self.voci.append((riga, luogo))

    def _menu_cartella(self, file, segnalibro=None):
        f = self.finestra
        return [('list-add-symbolic', _('Apri in una nuova scheda'), '', lambda: f.nuova_scheda(file)),
                ('window-new-symbolic', _('Apri in una nuova finestra'), '', lambda: f.nuova_finestra(file)),
                *([('list-remove-symbolic', _('Rimuovi dai preferiti'), '', lambda: f.togli_preferito(segnalibro)),
                   ('document-edit-symbolic', _('Rinomina…'), '', lambda: f.rinomina_preferito(segnalibro))]
                  if segnalibro else []), None,
                ('dialog-information-symbolic', _('Proprietà'), '', lambda: f.proprieta_di(file))]

    def _recenti(self):
        for uri in self.regole['cartelle-recenti']:
            file = Gio.File.new_for_uri(uri)
            self._riga(self.finestra.nome_luogo(file), 'folder', file, menu=lambda file=file: self._menu_cartella(file))

    def _preferiti(self):
        for nome, icona, luogo, segno in self.preferiti():
            self._riga(nome, icona, luogo, menu=(lambda luogo=luogo, segno=segno: self._menu_cartella(luogo, segno))
                       if isinstance(luogo, Gio.File) else None)

    def _posizioni(self):
        nuovo = Gio.File.new_for_path
        casa = nuovo(GLib.get_home_dir())
        self._riga(_('Cartella personale'), 'avatar-default-symbolic', casa, menu=lambda: self._menu_cartella(casa))
        self._riga(_('Disco di sistema'), 'drive-harddisk-symbolic', nuovo('/'), menu=lambda: self._menu_cartella(nuovo('/')))
        visti = set()
        for volume in self.dischi.get_volumes():
            mount = volume.get_mount()
            if mount:
                visti.add(mount.get_root().get_uri())
            self._disco(mount or volume, volume, mount)
        for mount in self.dischi.get_mounts():
            if mount.get_root().get_uri() not in visti and not mount.is_shadowed():
                self._disco(mount, mount.get_volume(), mount)
        self._riga(_('Rete'), 'network-workgroup-symbolic', Gio.File.new_for_uri('network:///'))
        self._riga(_('Cestino'), 'user-trash-symbolic', Gio.File.new_for_uri('trash:///'), menu=lambda: [
            ('edit-delete-symbolic', _('Svuota cestino…'), '', self.finestra.svuota_cestino)])

    def _disco(self, cosa, volume, mount):
        f = self.finestra
        luogo = mount.get_root() if mount else None
        si_stacca = bool(mount and (mount.can_eject() or (mount.can_unmount() and mount.get_drive()
                                                        and mount.get_drive().is_removable())))
        dispositivo = volume.get_identifier('unix-device') if volume else None
        formatta = [('drive-harddisk-symbolic', _('Formatta…'), '', lambda: f.dischi_di_sistema(dispositivo))] \
            if dispositivo else []

        def menu():
            if not mount:
                return [('folder-open-symbolic', _('Collega'), '', lambda: f.monta(volume)), *formatta]
            return [('folder-open-symbolic', _('Apri'), '', lambda: f.vai(luogo)),
                    ('list-add-symbolic', _('Apri in una nuova scheda'), '', lambda: f.nuova_scheda(luogo)), None,
                    ('media-eject-symbolic', _('Smonta'), '', lambda: f.smonta(mount, False), mount.can_unmount()),
                    ('media-eject-symbolic', _('Espelli'), '', lambda: f.smonta(mount, True), mount.can_eject()),
                    *formatta, None,
                    ('dialog-information-symbolic', _('Proprietà'), '', lambda: f.proprieta_disco(mount, volume))]
        self._riga(cosa.get_name(), cosa.get_symbolic_icon(), luogo,
                   clic=None if mount else (lambda: f.monta(volume)), menu=menu, spento=not mount,
                   espelli=(lambda: f.smonta(mount, mount.can_eject())) if si_stacca else None)

    def _etichette(self):
        for nome, colore in self.regole['etichette']:
            self._riga(nome, None, ('etichetta', nome), punto=colore, menu=lambda nome=nome: [
                ('document-edit-symbolic', _('Modifica…'), '', lambda: self.finestra.modifica_etichetta(nome)),
                ('list-remove-symbolic', _('Elimina etichetta…'), '', lambda: self.finestra.elimina_etichetta(nome))])
        self._riga(_('Nuova etichetta…'), 'list-add-symbolic', None, clic=lambda: self.finestra.modifica_etichetta(None))

    def segna(self, luogo=None):
        """Una voce sola accesa. I Preferiti vincono sui Recenti, come in Figma."""
        luogo = luogo or self.finestra.luogo()
        scelta = None
        for riga, suo in self.voci:
            riga.remove_css_class('scelta')
            if suo is not None and luogo is not None and type(suo) is type(luogo) and (
                    suo.equal(luogo) if isinstance(suo, Gio.File) else suo == luogo):
                scelta = riga
        if scelta:
            scelta.add_css_class('scelta')
