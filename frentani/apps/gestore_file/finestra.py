"""La finestra di File: testata di legno, barra laterale, schede, operazioni."""
import os
import subprocess
import threading
from pathlib import Path

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from comune import (Dialogo, Menu, chiavi, in_fondo, riga, scatola, svuota, tasto, tendina,
                    testo)

from . import dialoghi, dischi
from . import modello as m
from . import operazioni as op
from .accesso import Accesso
from .laterale import Laterale
from .scheda import CASA, GRANDEZZE, Icona, Scheda
from testi import _, ngettext

QUI = Path(__file__).resolve().parent
VISTE = [('icone', 'view-grid-symbolic', _('Icone')), ('elenco', 'view-list-symbolic', _('Elenco')),
         ('colonne', 'frentani-colonne-symbolic', _('Colonne')), ('galleria', 'frentani-galleria-symbolic', _('Galleria'))]
ORDINI = [('nome', _('Nome')), ('data', _('Ultima modifica')), ('dimensione', _('Dimensione')), ('tipo', _('Tipo')),
          ('creazione', _('Data di creazione'))]
SCORCIATOIE = [
    (_('Nuova scheda'), 'Ctrl+T'), (_('Chiudi scheda'), 'Ctrl+W'), (_('Nuova finestra'), 'Ctrl+N'), (_('Cerca'), 'Ctrl+F'),
    (_('Posizione'), 'Ctrl+L'), (_('File nascosti'), 'Ctrl+H'), (_('Rinomina'), 'F2'), (_('Anteprima'), _('Spazio')),
    (_('Nuova cartella'), _('Ctrl+Maiusc+N')), (_('Annulla, Ripeti'), _('Ctrl+Z, Ctrl+Maiusc+Z')), (_('Proprietà'), 'Ctrl+I'),
    (_('Aggiungi ai preferiti'), 'Ctrl+D'), (_('Viste'), 'Ctrl+1 … 4'), (_('Grandezza'), _('Ctrl++, Ctrl+−, Ctrl+0')),
    (_('Barra laterale'), 'F9'), (_('Indietro, Avanti, Su'), 'Alt+← → ↑'), (_('Sposta nel cestino'), _('Canc')),
    (_('Elimina per sempre'), _('Maiusc+Canc')), (_('Menu'), 'F10'), (_('Esci'), 'Ctrl+Q')]


class Finestra(Adw.ApplicationWindow):
    def __init__(self, app, luogo=None):
        super().__init__(application=app, title=_('File'))
        self.add_css_class('frentani')
        self.add_css_class('file')
        self.app = app
        self.regole = app.regole
        self.etichette, self.storia, self.taglio = app.etichette, app.storia, app.taglio
        self.nautilus = chiavi('org.gnome.nautilus.preferences')
        self.lista_gnome = chiavi('org.gnome.nautilus.list-view')
        self.scelte_gtk = chiavi('org.gtk.gtk4.Settings.FileChooser')
        self.privacy = chiavi('org.gnome.desktop.privacy')
        larga, alta, piena = self.regole['finestra']
        self.set_default_size(larga, alta)
        self.set_size_request(480, 360)
        if piena:
            self.maximize()
        self.cerca_da = CASA
        self.lavori = []
        self.zitta = False

        self.schede = Adw.TabView(vexpand=True)
        self.schede.connect('notify::selected-page', lambda *_: self._aggiorna())
        self.schede.connect('close-page', self._chiudi_pagina)
        self.schede.connect('create-window', lambda *_: Finestra(self.app, ()).mostra().schede)
        barra = Adw.TabBar(view=self.schede, autohide=True, end_action_widget=tasto(
            None, 'list-add-symbolic', lambda: self.nuova_scheda(), 'flat', suggerimento=_('Nuova scheda')))
        self.percorso = scatola(False, 0, hexpand=True)
        self.conto = testo('', 'conto')
        # In basso e non sopra i file: comparendo lì li sposterebbe sotto il puntatore.
        self.b_scelti = scatola(False, 5, tasto(_('Annulla'), None, lambda: self.scheda().scegli_niente(), 'pezzo',
                                                suggerimento=_('Annulla selezione')),
                                tasto(_('Azioni…'), None, self._azioni_scelti, 'pezzo'), visible=False)
        sotto = scatola(False, 13, Gtk.ScrolledWindow(child=self.percorso, vscrollbar_policy=Gtk.PolicyType.NEVER,
                                                      hscrollbar_policy=Gtk.PolicyType.EXTERNAL, hexpand=True),
                        self.conto, self.b_scelti)
        sotto.add_css_class('percorso')
        contenuto = scatola(True, 0, barra, self.schede, sotto, hexpand=True)
        self.avviso = Gtk.Revealer(halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=47,
                                   transition_type=Gtk.RevealerTransitionType.SLIDE_UP, visible=False)
        self.avviso.connect('notify::child-revealed', lambda r, _: r.set_visible(
            r.get_reveal_child() or r.get_child_revealed()))
        sopra = Gtk.Overlay(child=contenuto)
        sopra.add_overlay(self.avviso)

        self.laterale = Laterale(self)
        self.diviso = Gtk.Paned(start_child=self.laterale, end_child=sopra, resize_start_child=False,
                                shrink_start_child=False, shrink_end_child=False,
                                position=self.regole['larghezza-barra'])
        self.diviso.connect('notify::position', self._larghezza)
        self.regole.bind('barra-laterale', self.laterale, 'visible', Gio.SettingsBindFlags.GET)
        tutto = scatola(True, 0, self._testata(), self.diviso)
        self.set_content(tutto)
        stretta = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 719px'))
        stretta.connect('apply', lambda *_: (self.laterale.set_visible(False), self.b_laterale.set_visible(True)))
        stretta.connect('unapply', lambda *_: (self.laterale.set_visible(self.regole['barra-laterale']),
                                               self.b_laterale.set_visible(False)))
        self.add_breakpoint(stretta)

        self._azioni()
        lato = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        lato.connect('pressed', self._tasti_del_mouse)
        self.add_controller(lato)
        self.connect('close-request', self._chiudi)
        # Una chiave cambiata da qui o da Nautilus: la vista si rifà.
        self._date()
        per_vista = ('ordina-per', 'ordine-inverso', 'colonne', 'colonne-cartelle', 'didascalie', 'grandezza', 'etichette',
                     'server')
        self.fili = [(self.regole, self.regole.connect(f'changed::{c}', self._rifai)) for c in per_vista]
        self.fili += self.laterale.fili
        self.fili.append((self.laterale.dischi, self.laterale.dischi.connect('mount-removed', self._staccato)))
        for gruppo, nomi in ((self.nautilus, ('click-policy', 'show-image-thumbnails', 'show-directory-item-counts',
                                              'date-time-format')),
                             (self.lista_gnome, ('use-tree-view',)),
                             (self.scelte_gtk, ('show-hidden', 'sort-directories-first'))):
            if gruppo:
                self.fili += [(gruppo, gruppo.connect(f'changed::{n}', self._rifai)) for n in nomi]
        if luogo != ():
            self.nuova_scheda(luogo or CASA)

    def mostra(self):
        self.present()
        return self

    # ---- testata ----

    def _testata(self):
        self.b_indietro = tasto(None, 'go-previous-symbolic', lambda: self.scheda().torna(), 'legno', suggerimento=_('Indietro'))
        self.b_avanti = tasto(None, 'go-next-symbolic', lambda: self.scheda().prosegui(), 'legno', suggerimento=_('Avanti'))
        for b, lista in ((self.b_indietro, lambda: self.scheda().indietro), (self.b_avanti, lambda: self.scheda().avanti)):
            lungo = Gtk.GestureLongPress()
            lungo.connect('pressed', lambda _g, _x, _y, b=b, lista=lista: self._cronologia(b, lista()))
            b.add_controller(lungo)
        self.titolo = testo('', 'titolo', width_request=130, hexpand=True, margin_start=13)
        gruppo = scatola()
        gruppo.add_css_class('viste')
        self.b_viste = {}
        primo = None
        for vista, icona, nome in VISTE:
            b = Gtk.ToggleButton(icon_name=icona, tooltip_text=f'{nome} (Ctrl+{len(self.b_viste) + 1})', group=primo)
            b.update_property([Gtk.AccessibleProperty.LABEL], [_('Vista {}').format(nome)])
            primo = primo or b
            b.connect('toggled', lambda b, vista=vista: b.get_active() and not self.zitta and self.scheda().cambia_vista(vista))
            self.b_viste[vista] = b
            gruppo.append(b)
        self.b_azioni = tasto(None, 'view-more-symbolic', self._menu_azioni, 'legno', suggerimento=_('Azioni'))
        self.casella = Gtk.SearchEntry(placeholder_text=_('Cerca'), width_request=140, max_width_chars=22, search_delay=50)
        self.casella.connect('search-changed', self._cercato)
        self.casella.connect('stop-search', lambda *_: self._fine_ricerca())
        self.casella.connect('activate', lambda *_: self.scheda().corpo.child_focus(Gtk.DirectionType.TAB_FORWARD))
        self.b_laterale = tasto(None, 'sidebar-show-symbolic', self.cambia_laterale, 'legno', suggerimento=_('Barra laterale'),
                                visible=False)
        sinistra = scatola(False, 1, self.b_laterale, self.b_indietro, self.b_avanti, self.titolo, width_request=270, hexpand=False)
        riga_ = scatola(False, 17, sinistra, gruppo, self.b_azioni, scatola(hexpand=True), self.casella,
                        Gtk.WindowControls(side=Gtk.PackType.END))
        riga_.prepend(Gtk.WindowControls(side=Gtk.PackType.START, visible=False))
        testata = Gtk.WindowHandle(child=riga_)
        testata.add_css_class('testata-legno')
        return testata

    def _cronologia(self, sopra, luoghi):
        avanti = sopra is self.b_avanti
        voci = [('folder-symbolic', self.nome_luogo(l) if isinstance(l, Gio.File) else l[0].capitalize(), '',
                 lambda n=n: [self.scheda().prosegui() for _ in range(n)] if avanti else self.scheda().torna(n))
                for n, l in enumerate(reversed(luoghi), 1)][:12]
        if voci:
            Menu(sopra, voci)

    def menu(self, voci, sopra=None, x=None, y=None):
        return Menu(sopra or self, voci, x, y)

    # ---- posizione e schede ----

    def scheda(self):
        pagina = self.schede.get_selected_page()
        return pagina.get_child() if pagina else None

    def luogo(self):
        scheda = self.scheda() if hasattr(self, 'schede') else None
        return scheda.luogo if scheda else None

    def nome_luogo(self, file):
        if file.equal(CASA):
            return _('Cartella personale')
        uri = file.get_uri()
        fissi = {'file:///': _('Disco di sistema'), 'trash:///': _('Cestino'), 'network:///': _('Rete')}
        if uri in fissi:
            return fissi[uri]
        for nome, _i, luogo, segno in self.laterale.preferiti() if hasattr(self, 'laterale') else ():
            if isinstance(luogo, Gio.File) and not segno and luogo.equal(file):
                return nome
        return op.nome(file)

    def vai(self, luogo):
        self._pulisci_casella()
        self.scheda().vai(luogo)
        self._ricorda(luogo)

    def _ricorda(self, luogo):
        if not isinstance(luogo, Gio.File) or not luogo.is_native() or luogo.equal(CASA) or luogo.get_path() == '/':
            return
        if self.privacy and not self.privacy['remember-recent-files']:
            return
        preferiti = [l.get_uri() for _, _, l, _ in self.laterale.preferiti() if isinstance(l, Gio.File)]
        nuovi = m.aggiungi_recente(self.regole['cartelle-recenti'], luogo.get_uri(), preferiti)
        if nuovi != list(self.regole['cartelle-recenti']):
            self.regole['cartelle-recenti'] = nuovi

    def nuova_scheda(self, luogo=None):
        scheda = Scheda(self)
        scheda.connect('cambiata', lambda s: self._aggiorna() if s is self.scheda() else None)
        scheda.connect('scelta', lambda s: self._conta() if s is self.scheda() else None)
        attuale = self.scheda()
        luogo = luogo or (attuale and attuale.cartella()) or CASA
        scheda.vai(luogo)
        pagina = self.schede.append(scheda)
        self.schede.set_selected_page(pagina)
        self._ricorda(luogo)
        self._aggiorna()

    def nuova_finestra(self, luogo=None):
        Finestra(self.app, luogo or self.scheda().cartella()).present()

    def _chiudi_pagina(self, vista, pagina):
        pagina.get_child().sciogli()
        vista.close_page_finish(pagina, True)
        if not vista.get_n_pages():
            self.close()
        return True

    def _chiudi(self, *_):
        larga, alta = self.get_default_size()
        self.regole['finestra'] = (larga, alta, self.is_maximized())
        for chi, filo in self.fili:
            chi.disconnect(filo)
        self.fili = []
        for n in range(self.schede.get_n_pages()):
            self.schede.get_nth_page(n).get_child().sciogli()
        return False

    def _larghezza(self, *_):
        larga = self.diviso.get_position()
        if self.laterale.get_visible():
            if larga > 377:
                self.diviso.set_position(377)
            elif larga >= 180:
                self.regole['larghezza-barra'] = larga

    def _date(self):
        m.dettagliate = bool(self.nautilus and self.nautilus['date-time-format'] == 'detailed')

    def _rifai(self, *_):
        self._date()
        if not getattr(self, '_in_arrivo', 0):
            def ora():
                self._in_arrivo = 0
                for i in range(self.schede.get_n_pages()):
                    scheda = self.schede.get_nth_page(i).get_child()
                    presi = {m.file_di(x).get_uri() for x in scheda.scelti()}
                    scheda.apri()
                    if presi:
                        scheda.scegli(presi)
            self._in_arrivo = GLib.idle_add(ora)

    def _aggiorna(self):
        scheda = self.scheda()
        if not scheda or scheda.luogo is None:
            return
        titolo = scheda.titolo()
        self.titolo.set_text(titolo)
        self.set_title(titolo)
        for i in range(self.schede.get_n_pages()):
            pagina = self.schede.get_nth_page(i)
            if pagina.get_child().luogo is not None:
                pagina.set_title(pagina.get_child().titolo())
        self.b_indietro.set_sensitive(bool(scheda.indietro))
        self.b_avanti.set_sensitive(bool(scheda.avanti))
        self.zitta = True
        self.b_viste[scheda.vista].set_active(True)
        self.zitta = False
        self.laterale.segna(self.cerca_da if scheda.titolo() == _('Risultati') else scheda.luogo)
        self._percorso()
        self._conta()

    def _percorso(self):
        svuota(self.percorso)
        scheda = self.scheda()
        luogo = scheda.luogo
        if isinstance(luogo, Gio.File):
            if luogo.is_native():
                pezzi = [(_('Computer'), Gio.File.new_for_path('/'))]
                pezzi += [(self.nome_luogo(f), f) for f in m.catena(luogo, CASA) if f.get_path() != '/']
            else:
                catena = [luogo]
                while sopra := catena[0].get_parent():
                    catena.insert(0, sopra)
                pezzi = [(self.nome_luogo(f), f) for f in catena]
        elif luogo[0] == 'cerca':
            pezzi = [(_('Ricerca'), None), (self.nome_luogo(luogo[2]) if luogo[2] else _('Questo computer'), luogo[2]),
                     (f'«{luogo[1]}»', None)]
        else:
            pezzi = [(_('Computer'), Gio.File.new_for_path('/')), (scheda.titolo(), None)]
        presi = scheda.scelti() if scheda.vista == 'colonne' else []
        if presi and presi[0].get_file_type() != m.CARTELLA:
            pezzi.append((presi[0].get_display_name(), None))
        for n, (nome, file) in enumerate(pezzi):
            if n:
                self.percorso.append(Gtk.Image(icon_name='go-next-symbolic', pixel_size=10))
            b = Gtk.Button(child=testo(nome, max_width_chars=28), sensitive=file is not None)
            b.add_css_class('pezzo')
            if file:
                b.connect('clicked', lambda _b, file=file: self.vai(file))
                lascia = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
                lascia.connect('drop', lambda t, v, _x, _y, file=file: self.lasciati(
                    v.get_files(), file, t.get_current_drop().get_actions()))
                self.proponi(lascia, lambda file=file: file)
                b.add_controller(lascia)
                destro = Gtk.GestureClick(button=3)
                destro.connect('pressed', lambda _g, _n, x, y, b=b, file=file: Menu(b, [
                    ('list-add-symbolic', _('Apri in una nuova scheda'), '', lambda: self.nuova_scheda(file)),
                    ('edit-copy-symbolic', _('Copia posizione'), '', lambda: self.get_clipboard().set(
                        file.get_path() or file.get_uri())),
                    ('document-edit-symbolic', _('Modifica posizione'), 'Ctrl+L', lambda: dialoghi.posizione(self)),
                    ('utilities-terminal-symbolic', _('Apri nel terminale'), '', lambda: self.terminale(file), file.is_native()),
                    ('dialog-information-symbolic', _('Proprietà'), '', lambda: self.proprieta_di(file))], x, y))
                b.add_controller(destro)
            self.percorso.append(b)

    def _conta(self):
        scheda = self.scheda()
        if not scheda or scheda.scelta is None:  # Un elenco vuoto vale False.
            return
        presi = scheda.scelti()
        self.b_scelti.set_visible(len(presi) > 1)
        if len(presi) > 1 or (presi and scheda.vista != 'colonne'):
            somma = sum(i.get_size() for i in presi if i.get_file_type() == Gio.FileType.REGULAR)
            scritta = ngettext('{} selezionato', '{} selezionati', len(presi)).format(len(presi))
            if somma:
                scritta += f' · {GLib.format_size(somma)}'
            self.titolo.set_text(ngettext('{} selezionato', '{} selezionati', len(presi)).format(len(presi)) if len(presi) > 1 else scheda.titolo())
        else:
            self.titolo.set_text(scheda.titolo())
            n = scheda.scelta.get_n_items()
            scritta = ngettext('{} elemento', '{} elementi', n).format(n)
            luogo = scheda.cartella()
            if luogo and luogo.is_native():
                liberi = op.spazio(luogo)[0]
                if liberi is not None:
                    scritta += _(' · {} disponibili').format(GLib.format_size(liberi))
        self.conto.set_text(scritta)
        if scheda.vista == 'colonne':
            self._percorso()

    # ---- preferenze lette da chi usa la finestra ----

    def nascosti(self):
        return bool(self.scelte_gtk and self.scelte_gtk['show-hidden'])

    def cartelle_prima(self):
        return not self.scelte_gtk or self.scelte_gtk['sort-directories-first']

    def albero(self):
        return bool(self.lista_gnome and self.lista_gnome['use-tree-view'])

    def _locale(self, chiave):
        """Le preferenze «Solo file locali, Sempre, Mai» di Nautilus."""
        come = self.nautilus[chiave] if self.nautilus else 'local-only'
        luogo = self.scheda().cartella() if self.scheda() else None
        return come == 'always' or (come == 'local-only' and (luogo is None or luogo.is_native()))

    def conta_elementi(self):
        return self._locale('show-directory-item-counts')

    def clic_singolo(self):
        return bool(self.nautilus and self.nautilus['click-policy'] == 'single')

    def anteprime(self):
        return self._locale('show-image-thumbnails')

    def tagliato(self, file):
        return file.get_uri() in self.taglio

    # ---- azioni e scorciatoie ----

    def _azioni(self):
        s = self.scheda
        azioni = {
            'finestra': (lambda: self.nuova_finestra(), '<Control>n'), 'scheda': (lambda: self.nuova_scheda(), '<Control>t'),
            'chiudi': (lambda: self.schede.close_page(self.schede.get_selected_page()), '<Control>w'),
            'cerca': (lambda: self.casella.grab_focus(), '<Control>f'), 'posizione': (lambda: dialoghi.posizione(self), '<Control>l'),
            'nascosti': (self.cambia_nascosti, '<Control>h'), 'annulla': (lambda: self._storia(False), '<Control>z'),
            'ripeti': (lambda: self._storia(True), '<Control><Shift>z'), 'cartella': (self.nuova_cartella, '<Control><Shift>n'),
            'preferito': (lambda: self.preferito(True) if self._scelti() else self.aggiungi_preferito(s().cartella()), '<Control>d'),
            'esci': (self.app.quit, '<Control>q'), 'menu': (self._menu_azioni, 'F10'),
            'proprieta': (self.proprieta, '<Control>i|<Alt>Return'), 'ricarica': (lambda: s().apri(), 'F5|<Control>r'),
            'inverti': (lambda: s().inverti(), '<Control><Shift>i'), 'modello': (lambda: dialoghi.modello(self), '<Control>s'),
            'laterale': (self.cambia_laterale, 'F9'), 'indietro': (lambda: s().torna(), '<Alt>Left'),
            'avanti': (lambda: s().prosegui(), '<Alt>Right'), 'su': (lambda: s().su(), '<Alt>Up'),
            'casa': (lambda: self.vai(CASA), '<Alt>Home'), 'preferenze': (self.preferenze, '<Control>comma'),
            'scorciatoie': (self.scorciatoie, '<Control>question|F1'),
            'piu': (lambda: self.ingrandisci(1), '<Control>plus|<Control>equal|<Control>KP_Add'),
            'meno': (lambda: self.ingrandisci(-1), '<Control>minus|<Control>KP_Subtract'),
            'normale': (lambda: self.regole.reset('grandezza'), '<Control>0'),
        }
        for n, (vista, _i, _n) in enumerate(VISTE, 1):
            azioni[f'vista{n}'] = (lambda vista=vista: s().cambia_vista(vista), f'<Control>{n}')
        for nome, (fai, accordi) in azioni.items():
            azione = Gio.SimpleAction.new(nome, None)
            azione.connect('activate', lambda _a, _p, fai=fai: fai())
            self.add_action(azione)
            self.app.set_accels_for_action(f'win.{nome}', accordi.split('|'))

    def _tasti_del_mouse(self, gesto, *_):
        if gesto.get_current_button() == 8:
            self.scheda().torna()
        elif gesto.get_current_button() == 9:
            self.scheda().prosegui()

    def cambia_nascosti(self):
        if self.scelte_gtk:
            self.scelte_gtk['show-hidden'] = not self.scelte_gtk['show-hidden']

    def cambia_laterale(self):
        self.laterale.set_visible(not self.laterale.get_visible())
        if self.get_width() >= 720:
            self.regole['barra-laterale'] = self.laterale.get_visible()

    def ingrandisci(self, verso):
        self.regole['grandezza'] = max(0, min(len(GRANDEZZE) - 1, self.regole['grandezza'] + verso))

    def ordina(self, chiave, inverso):
        if chiave in dict(ORDINI) and (chiave, inverso) != (self.regole['ordina-per'], self.regole['ordine-inverso']):
            self.regole['ordina-per'], self.regole['ordine-inverso'] = chiave, inverso

    # ---- menu ----

    def _menu_vista(self):
        per, inverso = self.regole['ordina-per'], self.regole['ordine-inverso']

        def segno(vero):
            return 'object-select-symbolic' if vero else ''
        return [('zoom-in-symbolic', _('Ingrandisci'), _('Ctrl++'), lambda: self.ingrandisci(1)),
                ('zoom-out-symbolic', _('Riduci'), _('Ctrl+−'), lambda: self.ingrandisci(-1)), None,
                *[(segno(per == k), nome, '', lambda k=k: self.ordina(k, k in ('data', 'creazione', 'dimensione')))
                  for k, nome in ORDINI],
                (segno(inverso), _('Ordine inverso'), '', lambda: self.ordina(per, not inverso)), None,
                (segno(self.nascosti()), _('Mostra file nascosti'), 'Ctrl+H', self.cambia_nascosti),
                ('', _('Colonne visibili…'), '', self.scegli_colonne), ('', _('Didascalie delle icone…'), '', self.scegli_didascalie),
                ('view-refresh-symbolic', _('Ricarica'), 'F5', lambda: self.scheda().apri())]

    def _menu_azioni(self):
        su = self.storia
        Menu(self.b_azioni, [
            ('window-new-symbolic', _('Nuova finestra'), 'Ctrl+N', self.nuova_finestra),
            ('list-add-symbolic', _('Nuova scheda'), 'Ctrl+T', self.nuova_scheda), None,
            ('edit-undo-symbolic', _('Annulla {}').format(su.indietro[-1][0].lower()) if su.indietro else _('Annulla'), 'Ctrl+Z',
             lambda: self._storia(False), bool(su.indietro)),
            ('edit-redo-symbolic', _('Ripeti {}').format(su.avanti[-1][0].lower()) if su.avanti else _('Ripeti'), _('Ctrl+Maiusc+Z'),
             lambda: self._storia(True), bool(su.avanti)), None,
            ('starred-symbolic', _('Aggiungi ai preferiti'), 'Ctrl+D',
             lambda: self.aggiungi_preferito(self.scheda().cartella()), self.scheda().cartella() is not None),
            ('view-grid-symbolic', _('Vista e ordinamento'), '', self._menu_vista()), None,
            ('emblem-system-symbolic', _('Preferenze'), 'Ctrl+,', self.preferenze),
            ('input-keyboard-symbolic', _('Scorciatoie'), 'Ctrl+?', self.scorciatoie),
            ('help-browser-symbolic', _('Aiuto'), 'F1', self.scorciatoie),
            ('dialog-information-symbolic', _('Informazioni su File'), '', self.informazioni)])

    def _punti_etichette(self, file):
        fila = scatola(False, 8, margin_start=34, margin_top=4, margin_bottom=8)
        for nome, colore in self.regole['etichette']:
            messa = all(nome in self.etichette.di(f) for f in file)
            b = Gtk.Button(tooltip_text=nome)
            b.update_property([Gtk.AccessibleProperty.LABEL], [f"{_('Togli') if messa else _('Metti')} {nome}"])
            scritta = Gtk.Label()
            scritta.set_markup(f'<span color="{GLib.markup_escape_text(colore)}" size="x-large">{"◉" if messa else "●"}</span>')
            b.set_child(scritta)
            b.add_css_class('punto')

            def premi(b, nome=nome, messa=messa):
                b.get_ancestor(Gtk.Popover).popdown()
                self.etichetta(file, nome, not messa)
            b.connect('clicked', premi)
            fila.append(b)
        return fila

    def menu_file(self, infos, x, y):
        if not infos:
            return
        file = [m.file_di(i) for i in infos]
        uno, info = len(infos) == 1, infos[0]
        if hasattr(info, 'app'):
            Menu(self, [('folder-open-symbolic', _('Apri'), '', lambda: self.apri(infos))], x, y)
            return
        if file[0].has_uri_scheme('trash'):
            Menu(self, [('edit-undo-symbolic', _('Ripristina'), '', lambda: self.ripristina(file)),
                        ('edit-delete-symbolic', _('Elimina definitivamente…'), _('Maiusc+Canc'), self.elimina),
                        ('dialog-information-symbolic', _('Proprietà'), '', self.proprieta)], x, y)
            return
        cartella = info.get_file_type() == m.CARTELLA
        mime = info.get_content_type() or ''
        qui = file[0].get_parent()
        scrivo = not qui or qui.query_info('access::can-write', op.LINK, None).get_attribute_boolean('access::can-write')
        app = Gio.AppInfo.get_recommended_for_type(mime)[:6] if not cartella else []
        con = [('', a.get_name(), '', lambda a=a: self.lancia(a, file)) for a in app]
        con += [None] if con else []
        con.append(('view-more-symbolic', _('Altra app…'), '', lambda: dialoghi.apri_con(self, info)))
        voci = [('go-next-symbolic', _('Apri'), _('Invio'), lambda: self.apri(infos))]
        if cartella:
            voci += [('list-add-symbolic', _('Apri in una nuova scheda'), '', lambda: self.apri_schede(infos)),
                     ('window-new-symbolic', _('Apri in una nuova finestra'), '', lambda: self.apri_finestre(infos))]
        else:
            voci.append(('view-more-symbolic', _('Apri con'), '', con))
        if uno and m.e_programma(info):
            voci.append(('system-run-symbolic', _('Esegui come programma…'), '', lambda: self.esegui(info)))
        if uno and m.e_archivio(mime):
            voci += [('package-x-generic-symbolic', _('Estrai qui'), '', lambda: self.estrai(file, qui), scrivo),
                     ('package-x-generic-symbolic', _('Estrai in…'), '', lambda: self._destinazione(
                         _('Estrai'), lambda meta: self.estrai(file, meta)))]
        voci += [None, ('view-reveal-symbolic', _('Anteprima rapida'), _('Spazio'), self.anteprima, uno),
                 ('dialog-information-symbolic', _('Ottieni informazioni'), 'Ctrl+I', self.proprieta),
                 ('document-edit-symbolic', _('Rinomina'), 'F2', self.rinomina, scrivo),
                 ('edit-copy-symbolic', _('Duplica'), '', self.duplica, scrivo),
                 ('package-x-generic-symbolic', _('Comprimi…'), '', lambda: dialoghi.comprimi(self, file), scrivo), None,
                 ('edit-cut-symbolic', _('Taglia'), 'Ctrl+X', self.taglia, scrivo),
                 ('edit-copy-symbolic', _('Copia'), 'Ctrl+C', self.copia)]
        altro = [('', _('Sposta in…'), '', lambda: self._destinazione(_('Sposta'), lambda d: self.trasferisci('sposta', file, d)), scrivo),
                 ('', _('Copia in…'), '', lambda: self._destinazione(_('Copia'), lambda d: self.trasferisci('copia', file, d)))]
        if self.nel_menu('show-create-link'):
            altro.append(('', _('Crea collegamento'), '', lambda: self.finita(_('Collegamento'), op.collega(file, qui)), scrivo))
        altro.append(('', _('Invia per e-mail…'), '', lambda: self.email(file), not any(i.get_file_type() == m.CARTELLA for i in infos)))
        if cartella and uno:
            altro.append(('', _('Apri nel terminale'), '', lambda: self.terminale(file[0]), file[0].is_native()))
        gia = all(self.e_preferito(f) for f in file)
        altro.append(('starred-symbolic', _('Togli dai preferiti') if gia else _('Aggiungi ai preferiti'), '', lambda: self.preferito(not gia)))
        if self.nel_menu('show-delete-permanently'):
            altro.append(('edit-delete-symbolic', _('Elimina definitivamente…'), _('Maiusc+Canc'), self.elimina, scrivo))
        voci += [('view-more-symbolic', _('Altro'), '', altro),
                 ('user-trash-symbolic', _('Sposta nel cestino'), _('Canc'), self.cestina, scrivo)]
        if self.regole['etichette']:
            voci += [None, testo(_('Etichette'), 'intestazione', margin_start=34), self._punti_etichette(file)]
        Menu(self, voci, x, y)

    def nel_menu(self, chiave):
        return not self.nautilus or self.nautilus[chiave]

    def _azioni_scelti(self):
        sopra = self.b_scelti.compute_bounds(self)[1]
        self.menu_file(self.scheda().scelti(), sopra.origin.x, sopra.origin.y)

    def menu_sfondo(self, x, y):
        qui = self.scheda().cartella()
        if qui is None:
            return
        if qui.has_uri_scheme('trash'):
            Menu(self, [('edit-delete-symbolic', _('Svuota cestino…'), '', self.svuota_cestino)], x, y)
            return
        try:
            scrivo = qui.query_info('access::can-write', op.LINK, None).get_attribute_boolean('access::can-write')
        except GLib.Error:
            scrivo = False
        nuovi = [('text-x-generic', _('Documento di testo'), '', lambda: self._nuovo_file(_('Documento.txt')))]
        modelli = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_TEMPLATES)
        if modelli and modelli != GLib.get_home_dir() and os.path.isdir(modelli):
            nuovi += [('text-x-generic', op.dividi(n)[0], '', lambda n=n: self._nuovo_file(
                n, Gio.File.new_for_path(os.path.join(modelli, n)))) for n in sorted(os.listdir(modelli))
                if os.path.isfile(os.path.join(modelli, n))][:12]
        nuovi.append(('', _('File vuoto'), '', lambda: self._nuovo_file(_('Senza titolo'))))
        formati = self.get_clipboard().get_formats()
        incolla = scrivo and (formati.contain_gtype(Gdk.FileList) or formati.contain_mime_type('x-special/gnome-copied-files')
                              or formati.contain_mime_type('image/png'))
        Menu(self, [
            ('folder-new-symbolic', _('Nuova cartella…'), _('Ctrl+Maiusc+N'), self.nuova_cartella, scrivo),
            ('document-new-symbolic', _('Nuovo documento'), '', nuovi, scrivo), None,
            ('edit-paste-symbolic', _('Incolla'), 'Ctrl+V', self.incolla, incolla),
            *([('edit-paste-symbolic', _('Incolla come collegamento'), 'Ctrl+M', self.incolla_collegamento, incolla)]
              if self.nel_menu('show-create-link') else []), None,
            ('edit-select-all-symbolic', _('Seleziona tutto'), 'Ctrl+A', self.scheda().scegli_tutto),
            ('', _('Seleziona corrispondenti…'), 'Ctrl+S', lambda: dialoghi.modello(self)), None,
            ('view-grid-symbolic', _('Vista e ordinamento'), '', self._menu_vista()),
            ('utilities-terminal-symbolic', _('Apri nel terminale'), '', lambda: self.terminale(qui), qui.is_native()),
            ('dialog-information-symbolic', _('Proprietà'), '', lambda: self.proprieta_di(qui))], x, y)

    # ---- aprire ----

    def lancia(self, app, file):
        try:
            app.launch(file, self.get_display().get_app_launch_context())
        except GLib.Error as errore:
            self.di(_('{} non si apre: {}').format(app.get_name(), errore.message))

    def apri(self, infos):
        cartelle = [i for i in infos if i.get_file_type() in (m.CARTELLA, Gio.FileType.MOUNTABLE)
                    or (i.get_file_type() == Gio.FileType.SHORTCUT and not hasattr(i, 'app'))]
        if len(cartelle) == 1 and len(infos) == 1:
            meta = cartelle[0].get_attribute_string('standard::target-uri')
            self.vai(Gio.File.new_for_uri(meta) if meta else m.file_di(cartelle[0]))
            return
        self.apri_schede(cartelle)
        for info in infos:
            if info in cartelle:
                continue
            if hasattr(info, 'app'):
                self.lancia(info.app, [])
                continue
            file, mime = m.file_di(info), info.get_content_type() or ''
            if file.has_uri_scheme('trash'):
                self.di(_('Per aprirlo, prima ripristinalo.'))
                continue
            if mime == 'application/x-desktop':
                self._apri_desktop(info)
                continue
            app = Gio.AppInfo.get_default_for_type(mime, not file.is_native())
            if app and app.get_id() == 'org.gnome.Nautilus.desktop' and m.e_archivio(mime):
                self.estrai([file], file.get_parent())
            elif app:
                self.lancia(app, [file])
                if not self.privacy or self.privacy['remember-recent-files']:
                    Gtk.RecentManager.get_default().add_item(file.get_uri())
            else:
                dialoghi.apri_con(self, info)

    def _apri_desktop(self, info):
        """Un .desktop può nascondere qualsiasi comando: serve un sì, una volta sola."""
        file = m.file_di(info)
        app = Gio.DesktopAppInfo.new_from_filename(file.get_path()) if file.get_path() else None
        if not app:
            dialoghi.apri_con(self, info)
            return
        self._fidati(info, _('«{}» avvierà: {}').format(app.get_name(), app.get_commandline()), lambda: self.lancia(app, []))

    def _fidati(self, info, spiega, fai):
        firma = f"{m.file_di(info).get_uri()}#{info.get_attribute_uint64('time::modified')}"
        if firma in self.regole['programmi-fidati']:
            fai()
            return

        def si():
            self.regole['programmi-fidati'] = [*self.regole['programmi-fidati'], firma][-200:]
            fai()
        dialoghi.conferma(self, _('Avviare il programma?'), spiega + _('\nFallo solo se sai da dove viene.'), _('Avvia'), si, False)

    def esegui(self, info):
        percorso = m.file_di(info).get_path()
        self._fidati(info, _('«{}» si aprirà nel Terminale.').format(info.get_display_name()),
                     lambda: self._terminale(os.path.dirname(percorso), [percorso]))

    def terminale(self, file):
        self._terminale(file.get_path(), [])

    def _terminale(self, cartella, comando):
        ptyxis = ['ptyxis', '--new-window', '-d', cartella, *(['--', *comando] if comando else [])]
        generico = ['x-terminal-emulator', *(['-e', *comando] if comando else [])]
        for prova in (ptyxis, generico):
            if GLib.find_program_in_path(prova[0]):
                subprocess.Popen(prova, cwd=cartella, start_new_session=True)
                return
        self.di(_('Non trovo un terminale.'))

    def apri_schede(self, infos):
        for info in infos:
            if info.get_file_type() == m.CARTELLA:
                self.nuova_scheda(m.file_di(info))

    def apri_finestre(self, infos):
        for info in infos:
            if info.get_file_type() == m.CARTELLA:
                self.nuova_finestra(m.file_di(info))

    def email(self, file):
        descrittori = Gio.UnixFDList.new()
        try:
            numeri = []
            for f in file:
                with open(f.get_path(), 'rb') as aperto:
                    numeri.append(descrittori.append(aperto.fileno()))
            opzioni = GLib.Variant('(sa{sv})', ('', {'attachment_fds': GLib.Variant('ah', numeri)}))
        except OSError as errore:
            self.di(errore.strerror)
            return
        self.app.get_dbus_connection().call_with_unix_fd_list(
            'org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop', 'org.freedesktop.portal.Email',
            'ComposeEmail', opzioni, None, Gio.DBusCallFlags.NONE, -1, descrittori, None,
            lambda c, e: self._email_partita(c, e))

    def _email_partita(self, connessione, esito):
        try:
            connessione.call_with_unix_fd_list_finish(esito)
        except GLib.Error as errore:
            self.di(_('Non riesco ad aprire la posta: {}').format(errore.message))

    # ---- ricerca ----

    def _pulisci_casella(self):
        self.zitta = True
        self.casella.set_text('')
        self.zitta = False

    def _cercato(self, *_):
        if self.zitta:
            return
        scritto, scheda = self.casella.get_text().strip(), self.scheda()
        dentro = not isinstance(scheda.luogo, Gio.File) and scheda.luogo[0] == 'cerca'
        if not scritto:
            if dentro:
                self._fine_ricerca()
            return
        if dentro:
            if scritto != scheda.luogo[1]:
                scheda.luogo = ('cerca', scritto, *scheda.luogo[2:])
                scheda.vai(scheda.luogo, storia=False)
        else:
            self.cerca_da = scheda.cartella() or CASA
            come = self.nautilus['recursive-search'] if self.nautilus else 'always'
            fondo = come == 'always' or (come == 'local-only' and self.cerca_da.is_native())
            scheda.vai(('cerca', scritto, self.cerca_da, () if fondo else (('sotto', False),)))

    def _fine_ricerca(self):
        self._pulisci_casella()
        scheda = self.scheda()
        if not isinstance(scheda.luogo, Gio.File) and scheda.luogo[0] == 'cerca':
            scheda.torna()

    def cerca_in(self, radice):
        scheda = self.scheda()
        scheda.vai((*scheda.luogo[:2], radice, scheda.luogo[3]), storia=False)

    def cerca_ovunque(self):
        self.cerca_in(None)

    def _filtro(self, **cambi):
        scheda = self.scheda()
        filtri = {k: v for k, v in {**dict(scheda.luogo[3]), **cambi}.items() if v is not None}
        scheda.vai((*scheda.luogo[:3], tuple(filtri.items())), storia=False)

    def togli_filtro(self, chiave):
        self._filtro(**({'dal': None, 'al': None} if chiave in ('dal', 'al') else {chiave: None}))

    @staticmethod
    def nome_filtro(chiave, filtri):
        def giorno(quando):
            return GLib.DateTime.new_from_unix_local(int(quando)).format('%-d/%-m/%Y')
        if chiave == 'giorni':
            return {1: _('Ultime 24 ore'), 7: _('Ultima settimana'), 30: _('Ultimo mese'), 365: _('Ultimo anno')}[filtri['giorni']]
        if chiave in ('dal', 'al'):
            return ' '.join(x for x in (_('dal ') + giorno(filtri['dal']) if 'dal' in filtri else '',
                                        _('al ') + giorno(filtri['al']) if 'al' in filtri else '') if x)
        if chiave == 'tipo':
            tipo = filtri['tipo']
            return tipo.capitalize() if tipo in m.GRUPPI else ', '.join(m.tipo_breve(t) for t in tipo)
        return {'contenuto': _('Anche nel contenuto'), 'sotto': _('Senza sottocartelle')}[chiave]

    def menu_filtri(self):
        ora = dict(self.scheda().luogo[3])

        def v(nome, attivo, **cambi):
            return ('object-select-symbolic' if attivo else '', nome, '', lambda: self._filtro(**cambi))
        Menu(self.casella, [
            v(_('Quando: qualsiasi data'), not {'giorni', 'dal', 'al'} & set(ora), giorni=None, dal=None, al=None),
            v(_('Quando: ultima settimana'), ora.get('giorni') == 7, giorni=7, dal=None, al=None),
            v(_('Quando: ultimo mese'), ora.get('giorni') == 30, giorni=30, dal=None, al=None),
            ('', _('Data precisa o intervallo…'), '', self.filtra_data), None,
            v(_('Tipo: qualsiasi'), 'tipo' not in ora, tipo=None),
            *[v(_('Tipo: {}').format(t), ora.get('tipo') == t, tipo=t) for t in m.GRUPPI],
            ('', _('Altro tipo di file…'), '', self.filtra_tipo), None,
            v(_('Cerca nel contenuto'), 'contenuto' in ora, contenuto=None if 'contenuto' in ora else True),
            v(_('Cerca nelle sottocartelle'), 'sotto' not in ora, sotto=None if 'sotto' in ora else False)])

    def filtra_data(self):
        dialoghi.filtro_data(self)

    def filtra_tipo(self):
        dialoghi.filtro_tipo(self)

    # ---- operazioni ----

    def di(self, scritta, pulsante=None, azione=None, resta=False):
        """La striscia nera in basso (45:6409)."""
        dentro = scatola(False, 21, testo(scritta, hexpand=True, max_width_chars=52, tooltip_text=scritta))
        dentro.add_css_class('avviso')
        if pulsante:
            def premi():
                self.avviso.set_reveal_child(False)
                azione()
            dentro.append(tasto(pulsante, None, premi))
        self.avviso.set_child(dentro)
        self.avviso.set_visible(True)
        self.avviso.set_reveal_child(True)
        dentro.announce(scritta, Gtk.AccessibleAnnouncementPriority.MEDIUM)
        if not resta:
            GLib.timeout_add_seconds(6, lambda: self.avviso.set_reveal_child(False)
                                     if self.avviso.get_child() is dentro else None)
        return dentro

    def lavora(self, titolo, lavoro, nome, poi=None, coda=False):
        """lavoro(annulla, avanza, conflitto, pausa, sbaglio) gira in un thread. nome entra in Annulla.
        coda: le copie aspettano che finisca quella prima."""
        annulla, pausa = Gio.Cancellable(), op.Pausa()
        stato = {'fatti': 0, 'totale': 0, 'inizio': GLib.get_monotonic_time(), 'finito': False, 'striscia': None,
                 'titolo': titolo, 'attende': coda, 'annulla': annulla}
        self.lavori.append(stato)
        self.app.hold()  # Chiudere la finestra non interrompe la copia.

        def avanza(fatti, totale):
            stato['fatti'], stato['totale'] = fatti, totale

        def domanda(apri):
            """Il lavoro aspetta la risposta; senza finestre salta tutto."""
            pronto, risposta = threading.Event(), []

            def chiedi():
                finestra = self if self.get_mapped() else self.app.get_active_window() or self
                if not finestra.get_mapped():
                    risposta.append(('salta', True))
                    pronto.set()
                    return
                apri(finestra, lambda r: (risposta.append(r), pronto.set()))
            GLib.idle_add(lambda: chiedi() and None)
            pronto.wait()
            return risposta[0]

        def conflitto(origine, dest, cartelle):
            return domanda(lambda finestra, r: dialoghi.conflitto(finestra, origine, dest, cartelle, r))

        def sbaglio(file, motivo):
            return domanda(lambda finestra, r: dialoghi.sbaglio(finestra, file, motivo, r))

        def manca():
            passati = (GLib.get_monotonic_time() - stato['inizio']) / 1e6
            velocita = stato['fatti'] / max(passati, .1)
            return int((stato['totale'] - stato['fatti']) / velocita) if velocita else 0

        def scritta():
            if stato['attende']:
                return _('{}: in attesa').format(titolo)
            if not stato['totale']:
                return f'{titolo}…'
            resto = manca()
            return (_('{}… {} di {}').format(titolo, GLib.format_size(stato['fatti']), GLib.format_size(stato['totale']))
                    + (f' · {resto} s' if resto >= 1 else ''))

        def striscia():
            if stato['finito']:
                return False
            if stato['striscia'] is None or self.avviso.get_child() is not stato['striscia']:
                if stato['striscia'] is None or not self.avviso.get_reveal_child():
                    stato['striscia'] = self.di(scritta(), _('Dettagli'), lambda: self._dettagli(titolo, stato, annulla, pausa, manca), True)
            else:
                stato['striscia'].get_first_child().set_text(scritta())
            return True
        GLib.timeout_add(1000, lambda: striscia() and GLib.timeout_add(500, striscia) and False)

        def finito(esito):
            stato['finito'] = True
            self.lavori.remove(stato)
            if stato['striscia'] is not None and self.avviso.get_child() is stato['striscia']:
                self.avviso.set_reveal_child(False)
            self.app.release()
            if poi and poi(esito):
                return
            self.finita(nome, esito, len(esito.passi) > 1 or stato['striscia'] is not None)

        def gira():
            if coda:
                while not self.app.coda.acquire(timeout=.2):
                    if annulla.is_cancelled():
                        return op.Esito(annullata=True)
                stato.update(attende=False, inizio=GLib.get_monotonic_time())
            try:
                return lavoro(annulla, avanza, conflitto, pausa, sbaglio)
            finally:
                if coda:
                    self.app.coda.release()
        in_fondo(gira, finito)

    def _dettagli(self, titolo, stato, annulla, pausa, manca):
        barra, dice = Gtk.ProgressBar(valign=Gtk.Align.CENTER), testo('', 'secondario')
        attesa = scatola(True, 8)

        def ferma():
            pausa.set() if not pausa.is_set() else pausa.clear()
            b = dialogo.get_child().get_last_child().get_first_child().get_next_sibling()
            b.set_label(_('Metti in pausa') if pausa.is_set() else _('Riprendi'))
            return True

        def smetti():
            pausa.set()
            annulla.cancel()
        for altro in self.lavori:
            if altro['attende'] and altro is not stato:
                via = tasto(None, 'window-close-symbolic', lambda altro=altro: altro['annulla'].cancel(), 'flat',
                            suggerimento=_('Togli dalla coda'))
                r = riga(_('In attesa'), altro['titolo'])
                r.append(via)
                r.altro = altro
                attesa.append(r)
        verbo = titolo.split()[0].lower()
        dialogo = Dialogo(_('Operazioni sui file'), '', [dice, riga(_('Avanzamento'), barra), attesa], [
            (_('Annulla {}').format(verbo), smetti, ''), (_('Metti in pausa'), ferma, ''), (_('Chiudi'), None, 'primario')])

        def segui():
            if stato['finito']:
                dialogo.force_close()
                return False
            barra.set_fraction(stato['fatti'] / stato['totale'] if stato['totale'] else 0)
            parte = f": {stato['fatti'] * 100 // stato['totale']}%" if stato['totale'] else '…'
            resto = manca()
            dice.set_text(titolo + parte + (_(' · circa {} secondi').format(resto) if resto >= 1 else ''))
            for r in list(attesa):
                r.set_visible(r.altro['attende'] and not r.altro['annulla'].is_cancelled())
            return dialogo.get_mapped() or dialogo.get_parent() is not None
        dialogo.present(self)
        segui()
        GLib.timeout_add(300, segui)

    def finita(self, nome, esito, racconta=False):
        """Registra per Annulla, sceglie i nuovi arrivati e racconta gli errori."""
        for passo in esito.passi:
            if passo[0] == 'spostato':
                self.etichette.spostato(passo[1], passo[2])
        if nome:
            self.storia.fatta(nome, esito.passi)
        nuovi = {p[-1].get_uri() for p in esito.passi if p[0] in ('creato', 'spostato')}
        if nuovi and self.scheda():
            self.scheda().scegli(nuovi)
        if esito.errori:
            dialoghi.errori(self, _('Non tutto è riuscito') if esito.passi else _('Non è riuscito'), esito.errori)
        elif esito.annullata:
            self.di(_('Operazione annullata'))
        elif racconta and nome:
            n = len(esito.passi)
            self.di(f'{nome}: ' + ngettext('{} elemento', '{} elementi', n).format(n), _('Annulla'), lambda: self._storia(False))
        return esito

    def _storia(self, avanti):
        def fai():
            return self.storia.ripeti() if avanti else self.storia.annulla()

        def fatto(esito):
            if esito is None:
                self.di(_('Non c’è niente da ripetere') if avanti else _('Non c’è niente da annullare'))
                return
            titolo, sbagli = esito
            if sbagli:
                dialoghi.errori(self, _('Non tutto è riuscito'), sbagli)
            else:
                self.di(f"{titolo}: {'ripetuto' if avanti else 'annullato'}")
        in_fondo(fai, fatto)

    def trasferisci(self, cosa, file, dest):
        verbo = _('Copia') if cosa == 'copia' else _('Spostamento')
        self.lavora(_('{} di {} file').format(verbo, len(file)), lambda ann, avanza, conflitto, pausa, sbaglio: op.esegui(
            cosa, file, dest, conflitto, avanza, ann, pausa, sbaglio), verbo, coda=True)

    def proponi(self, lascia, dove):
        """Il bersaglio dice subito se quel rilascio sposta o copia."""
        def quale(t, *_):
            valore = t.get_value()
            return op.azione_preferita(valore.get_files() if valore else [], dove())
        lascia.set_preload(True)
        lascia.connect('enter', quale)
        lascia.connect('motion', quale)

    def lasciati(self, file, dest, azioni):
        """Stesso disco sposta, altro disco copia. Ctrl copia, Maiusc sposta."""
        if dest.has_uri_scheme('trash'):
            self._cestina(file)
            return True
        file = [f for f in file if not (f.get_parent() and f.get_parent().equal(dest)) and not f.equal(dest)]
        if not file:
            return False
        if azioni == Gdk.DragAction.COPY:
            cosa = 'copia'
        elif azioni == Gdk.DragAction.MOVE:
            cosa = 'sposta'
        elif azioni == Gdk.DragAction.ASK:
            self.menu([('edit-copy-symbolic', _('Copia qui'), '', lambda: self.trasferisci('copia', file, dest)),
                       ('edit-cut-symbolic', _('Sposta qui'), '', lambda: self.trasferisci('sposta', file, dest)),
                       ('insert-link-symbolic', _('Collega qui'), '', lambda: self.finita(_('Collegamento'), op.collega(file, dest)))])
            return True
        else:
            cosa = 'sposta' if op.azione_preferita(file, dest) == Gdk.DragAction.MOVE else 'copia'
        self.trasferisci(cosa, file, dest)
        return True

    @staticmethod
    def contenuto(file, taglia=False):
        elenco = Gdk.FileList.new_from_list(file)
        testo_ = '\n'.join(['cut' if taglia else 'copy', *(f.get_uri() for f in file)])
        return Gdk.ContentProvider.new_union([
            Gdk.ContentProvider.new_for_bytes('x-special/gnome-copied-files', GLib.Bytes.new(testo_.encode())),
            Gdk.ContentProvider.new_for_value(elenco)])

    def _scelti(self):
        return [m.file_di(i) for i in self.scheda().scelti() if not hasattr(i, 'app')]

    def _in_memoria(self, taglia):
        file = self._scelti()
        if file:
            self.get_clipboard().set_content(self.contenuto(file, taglia))
            self.taglio.clear()
            if taglia:
                self.taglio.update(f.get_uri() for f in file)
                self._rifai()

    def copia(self):
        self._in_memoria(False)

    def taglia(self):
        self._in_memoria(True)

    def _leggi_memoria(self, fatto):
        blocco = self.get_clipboard()
        formati = blocco.get_formats()
        if formati.contain_mime_type('x-special/gnome-copied-files'):
            def letto(b, esito):
                flusso, _tipo = b.read_finish(esito)

                def tutto(f, e):
                    dati = f.read_bytes_finish(e).get_data().decode()
                    righe = [r.strip() for r in dati.splitlines() if r.strip()]
                    fatto([Gio.File.new_for_uri(u) for u in righe[1:]], righe[0] == 'cut')
                flusso.read_bytes_async(1 << 20, 0, None, tutto)
            blocco.read_async(['x-special/gnome-copied-files'], 0, None, letto)
        elif formati.contain_gtype(Gdk.FileList):
            blocco.read_value_async(Gdk.FileList, 0, None,
                                    lambda b, e: fatto(b.read_value_finish(e).get_files(), False))
        elif formati.contain_mime_type('image/png'):
            blocco.read_texture_async(None, lambda b, e: self._incolla_immagine(b.read_texture_finish(e)))

    def _incolla_immagine(self, figura):
        qui = self.scheda().cartella()
        if qui and figura:
            file = op.libero(qui.get_child(_('Immagine incollata.png')))
            esito = op.Esito()
            if figura.save_to_png(file.get_path()):
                esito.passi.append(('creato', file))
            else:
                esito.errori.append((file, _('Non riesco a salvarla qui.')))
            self.finita(_('Incolla'), esito)

    def incolla(self):
        qui = self.scheda().cartella()
        if not qui:
            return

        def letti(file, taglio):
            self.trasferisci('sposta' if taglio else 'copia', file, qui)
            if taglio:
                self.taglio.clear()
                self.get_clipboard().set_content(None)
        self._leggi_memoria(letti)

    def incolla_collegamento(self):
        qui = self.scheda().cartella()
        if qui:
            self._leggi_memoria(lambda file, _t: self.finita(_('Collegamento'), op.collega(file, qui)))

    def duplica(self):
        file = self._scelti()
        self.lavora(_('Copia di {} file').format(len(file)), lambda ann, avanza, _c, pausa, sbaglio: op.duplica(
            file, avanza=avanza, annulla=ann, pausa=pausa, sbaglio=sbaglio), _('Duplicazione'), coda=True)

    def cestina(self):
        self._cestina(self._scelti())

    def _cestina(self, file):
        if not file:
            return
        if file[0].has_uri_scheme('trash'):
            self.elimina()
            return

        def poi(esito):
            senza = [f for f, motivo in esito.errori if motivo == _('senza cestino')]
            if senza:
                self.storia.fatta(_('Cestino'), esito.passi)
                dialoghi.conferma(self, _('Eliminare per sempre?'), _('Il disco non ha un cestino: {} non si potrà recuperare.').format(dialoghi._quanti(senza)), _('Elimina'), lambda: self._elimina(senza))
                return True
            if not esito.errori:
                self.storia.fatta(_('Cestino'), esito.passi)
                self.di(ngettext('{} spostato nel cestino', '{} spostati nel cestino', len(file)).format(dialoghi._quanti_nomi(file)), _('Annulla'),
                        lambda: self._storia(False))
                return True
            return False
        self.lavora(_('Spostamento nel cestino'), lambda *_: op.cestina(file), _('Cestino'), poi)

    def elimina(self):
        file = self._scelti()
        if file:
            quanti = _('«{}» non si potrà recuperare.').format(op.nome(file[0])) if len(file) == 1 \
                else _('{} elementi non si potranno recuperare.').format(len(file))
            dialoghi.conferma(self, _('Eliminare per sempre?'), quanti, _('Elimina'), lambda: self._elimina(file))

    def _elimina(self, file):
        self.lavora(_('Eliminazione di {} elementi').format(len(file)), lambda ann, *_: op.elimina(file, ann), None)

    def svuota_cestino(self):
        def conta():
            try:
                tutti = op.nel_cestino()
                return [f for f, _ in tutti], sum(op.misura(f)[0] for f, _ in tutti)
            except GLib.Error:
                return [], 0

        def chiedi(esito):
            file, byte = esito
            if not file:
                self.di(_('Il cestino è già vuoto'))
                return
            dialoghi.conferma(self, _('Svuotare il cestino?'), ngettext('{} elemento, {}: saranno eliminati per sempre.',
                              '{} elementi, {}: saranno eliminati per sempre.', len(file)).format(
                                  len(file), GLib.format_size(byte)), _('Svuota'), lambda: self._elimina(file))
        in_fondo(conta, chiedi)

    def ripristina(self, file):
        self.lavora(_('Ripristino'), lambda *_: op.ripristina(file), _('Ripristino'))

    def estrai(self, file, dest, password=''):
        def poi(esito):
            if esito.password:
                dialoghi.password_archivio(self, file[0], dest, bool(password))
                return True
            return False
        self.lavora(_('Estrazione'), lambda ann, *_: op.estrai(file[0], dest, password, ann), _('Estrazione'), poi)

    def rinomina(self):
        file = self._scelti()
        if len(file) > 1:
            dialoghi.rinomina_serie(self, file)
        elif file:
            def fatto(nuovo):
                esito = op.rinomina(file, [nuovo])
                if esito.errori:
                    return esito.errori[0][1]
                self.finita(_('Rinomina'), esito)
                return None
            cartella = file[0].query_file_type(op.LINK, None) == m.CARTELLA
            dialoghi.nome(self, _('Rinomina cartella') if cartella else _('Rinomina file'), op.nome(file[0]), _('Rinomina'), fatto)

    def _crea(self, titolo, proposta, testo_=None, modello=None):
        qui = self.scheda().cartella()
        if not qui:
            return

        def fatto(nome):
            esito = op.crea(qui, nome, testo_, modello)
            if esito.errori:
                return esito.errori[0][1]
            self.finita(titolo, esito)
            return None
        dialoghi.nome(self, titolo, GLib.filename_display_name(op.libero(qui.get_child(proposta)).get_basename()), _('Crea'), fatto)

    def nuova_cartella(self):
        self._crea(_('Nuova cartella'), _('Senza titolo'))

    def _nuovo_file(self, nome, modello=None):
        self._crea(_('Nuovo documento'), nome, '', modello)

    def _destinazione(self, verbo, fatto):
        scelta = Gtk.FileDialog(title=_('Scegli la destinazione'), accept_label=verbo, initial_folder=self.scheda().cartella())

        def scelto(d, esito):
            try:
                fatto(d.select_folder_finish(esito))
            except GLib.Error:
                pass  # Annullato.
        scelta.select_folder(self, None, scelto)

    def etichetta(self, file, nome, si):
        for f in file:
            self.etichette.metti(f, nome, si)
        self._rifai()

    def modifica_etichetta(self, nome):
        dialoghi.etichetta(self, nome)

    def elimina_etichetta(self, nome):
        def si():
            self.etichette.rinomina(nome, None)
            self.regole['etichette'] = [tuple(e) for e in self.regole['etichette'] if e[0] != nome]
        dialoghi.conferma(self, _('Eliminare l’etichetta?'), _('«{}» sparisce da tutti i file. I file restano dove sono.').format(nome), _('Elimina'), si)

    # ---- preferiti e dischi ----

    def aggiungi_preferito(self, file):
        if file is None:
            return
        voci = m.segnalibri()
        gia = [l.get_uri() for _, _, l, _ in self.laterale.preferiti() if isinstance(l, Gio.File)]
        if file.get_uri() not in gia:
            m.scrivi_segnalibri([*voci, (file.get_uri(), '')])
            self.laterale.riempi()
            self.di(_('«{}» è nei preferiti').format(self.nome_luogo(file)), _('Mostra'), self._mostra_preferiti)

    def _mostra_preferiti(self):
        self.vai(('preferiti', _('Preferiti')))

    def e_preferito(self, file):
        return m.PREFERITO in self.etichette.di(file) or file.get_uri() in dict(m.segnalibri())

    def preferito(self, si):
        """Le cartelle vanno nella barra laterale; i file solo nella pagina Preferiti."""
        cartelle = [m.file_di(i) for i in self.scheda().scelti() if i.get_file_type() == m.CARTELLA]
        file = [f for f in self._scelti() if f not in cartelle]
        for f in file:
            self.etichette.metti(f, m.PREFERITO, si)
        for f in cartelle:
            self.aggiungi_preferito(f) if si else self.togli_preferito(f.get_uri())
        if file and si:
            self.di(_('{}: nei preferiti').format(dialoghi._quanti(file)), _('Mostra'), self._mostra_preferiti)
        self._rifai()

    def togli_preferito(self, uri):
        m.scrivi_segnalibri([v for v in m.segnalibri() if v[0] != uri])
        self.laterale.riempi()

    def rinomina_preferito(self, uri):
        def fatto(nome):
            m.scrivi_segnalibri([(u, nome if u == uri else n) for u, n in m.segnalibri()])
            self.laterale.riempi()
        prima = dict(m.segnalibri()).get(uri) or op.nome(Gio.File.new_for_uri(uri))
        dialoghi.nome(self, _('Rinomina preferito'), prima, _('Rinomina'), fatto)

    def monta(self, volume):
        def fatto(v, esito):
            try:
                v.mount_finish(esito)
                self.vai(v.get_mount().get_root())
            except GLib.Error as errore:
                self._non_montato(errore)
        volume.mount(Gio.MountMountFlags.NONE, Accesso(self, True), None, fatto)

    def _non_montato(self, errore):
        if not errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.FAILED_HANDLED):
            self.di(_('Non riesco a collegarlo: {}').format(errore.message))

    def collega(self, luogo, scheda, vai=False):
        """Monta la rete quando serve. Un server scritto a mano si ricorda quando risponde."""
        def fatto(f, esito):
            try:
                f.mount_enclosing_volume_finish(esito)
            except GLib.Error as errore:
                if not errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.ALREADY_MOUNTED):
                    self._non_montato(errore)
                    if not vai:
                        scheda.apri()
                    return
            if vai and not luogo.has_uri_scheme('archive') and luogo.get_uri() not in self.regole['server']:
                self.regole['server'] = [luogo.get_uri(), *self.regole['server']][:20]
            scheda.vai(luogo) if vai else scheda.apri()
        luogo.mount_enclosing_volume(Gio.MountMountFlags.NONE, Accesso(self), None, fatto)

    def connetti(self):
        dialoghi.connetti(self)

    def dimentica_server(self, uri):
        self.regole['server'] = [u for u in self.regole['server'] if u != uri]

    def _staccato(self, _dischi, mount):
        radice = mount.get_root()
        for i in range(self.schede.get_n_pages()):
            scheda = self.schede.get_nth_page(i).get_child()
            if scheda.cartella() and (scheda.cartella().equal(radice) or scheda.cartella().has_prefix(radice)):
                scheda.scollegata()

    def smonta(self, mount, espelli):
        nome, radice = mount.get_name(), mount.get_root()
        for i in range(self.schede.get_n_pages()):
            scheda = self.schede.get_nth_page(i).get_child()
            if scheda.cartella() and (scheda.cartella().equal(radice) or scheda.cartella().has_prefix(radice)):
                scheda.vai(CASA)

        def fatto(errore):
            if errore:
                self._non_montato(errore)
            else:
                self.di(_('Ora puoi rimuovere {} in sicurezza').format(nome) if espelli else _('«{}» smontato').format(nome), _('Chiudi'), lambda: None)
        self.di(_('Finisco di scrivere su «{}»…').format(nome), resta=True)
        dischi.smonta(self, mount, espelli, fatto)

    def dischi_di_sistema(self, dispositivo):
        """Il pulsante Formatta… del menu e di Proprietà."""
        def fatto(nome, luogo):
            self.di(_('«{}» è pronto all’uso').format(nome), _('Apri') if luogo else '',
                    lambda: self.vai(Gio.File.new_for_path(luogo)))
        dischi.formatta(self, dispositivo, fatto)

    def proprieta_disco(self, mount, volume):
        info = mount.get_root().query_filesystem_info('filesystem::*', None)
        totale, liberi = (info.get_attribute_uint64(f'filesystem::{k}') for k in ('size', 'free'))
        dispositivo = volume.get_identifier('unix-device') if volume else None
        pulsanti = [(_('Chiudi'), None, 'primario')]
        if dispositivo:
            pulsanti.insert(0, (_('Formatta…'), lambda: self.dischi_di_sistema(dispositivo), ''))
        Dialogo(mount.get_name(), corpo=[
            riga(_('Capacità'), GLib.format_size(totale)), riga(_('Usato'), GLib.format_size(totale - liberi)),
            riga(_('Libero'), GLib.format_size(liberi)), riga(_('File system'), info.get_attribute_string('filesystem::type') or '—')],
            pulsanti=pulsanti).present(self)

    def svuota_recenti(self):
        def si():
            Gtk.RecentManager.get_default().purge_items()
            self.scheda().apri()
        dialoghi.conferma(self, _('Svuotare la cronologia?'), _('Spariscono i nomi dei file recenti da tutte le app. I file restano.'), _('Svuota'), si)

    # ---- proprietà, anteprima, preferenze ----

    def proprieta(self):
        file = self._scelti() or ([self.scheda().cartella()] if self.scheda().cartella() else [])
        if file:
            dialoghi.proprieta(self, file)

    def proprieta_di(self, *file):
        try:
            dialoghi.proprieta(self, list(file))
        except GLib.Error as errore:
            self.di(op.spiega(errore))

    def anteprima(self):
        if self.scheda().scelti():
            Anteprima(self).present(self)

    def scegli_colonne(self):
        dialoghi.colonne(self)

    def scegli_didascalie(self):
        dialoghi.didascalie(self)

    def preferenze(self):
        corpo = []

        def scelta(nome, gruppo, chiave, voci):
            if gruppo and gruppo.props.settings_schema.has_key(chiave):
                valori = [v for v, _ in voci]
                attuale = gruppo[chiave]
                corpo.append(riga(nome, tendina([n for _, n in voci], valori.index(attuale) if attuale in valori else 0,
                                                lambda n: gruppo.__setitem__(chiave, valori[n]))))
        si_no = [(True, _('Sì')), (False, _('No'))]
        dove = [('local-only', _('Solo file locali')), ('always', _('Sempre')), ('never', _('Mai'))]
        scelta(_('Cartelle prima dei file'), self.scelte_gtk, 'sort-directories-first', si_no)
        scelta(_('File nascosti'), self.scelte_gtk, 'show-hidden', [(True, _('Mostra')), (False, _('Nascondi'))])
        scelta(_('Vista ad albero'), self.lista_gnome, 'use-tree-view', si_no)
        scelta(_('Apertura'), self.nautilus, 'click-policy', [('double', _('Doppio clic')), ('single', _('Clic singolo'))])
        nel_menu = [(True, _('Mostra nel menu')), (False, _('Nascondi'))]
        scelta(_('Creare collegamenti'), self.nautilus, 'show-create-link', nel_menu)
        scelta(_('Eliminazione definitiva'), self.nautilus, 'show-delete-permanently', nel_menu)
        scelta(_('Anteprime'), self.nautilus, 'show-image-thumbnails', dove)
        scelta(_('Conteggio elementi'), self.nautilus, 'show-directory-item-counts', dove)
        scelta(_('Cerca nelle sottocartelle'), self.nautilus, 'recursive-search', dove)
        scelta(_('Date'), self.nautilus, 'date-time-format', [('simple', _('Brevi')), ('detailed', _('Complete'))])
        scelta(_('Vista di partenza'), self.regole, 'vista', [(v, n) for v, _i, n in VISTE])
        for r in corpo:
            r.get_first_child().set_width_chars(22)
        di_serie = Gio.AppInfo.get_default_for_type('inode/directory', False)
        nostra = next((a for a in Gio.AppInfo.get_all_for_type('inode/directory')
                       if a.get_id() == 'org.frentani.File.desktop'), None)
        if nostra and di_serie and not nostra.equal(di_serie):
            corpo.append(tasto(_('Apri sempre le cartelle con questa app'), None, lambda: (
                nostra.set_as_default_for_type('inode/directory'), self.di(_('Le cartelle ora si aprono qui'))), 'text-button'))
        Dialogo(_('Preferenze'), _('Valgono anche per File di GNOME.'), corpo, larga=460).present(self)

    def scorciatoie(self):
        Dialogo(_('Scorciatoie'), corpo=[riga(n, t) for n, t in SCORCIATOIE], larga=460).present(self)

    def informazioni(self):
        Dialogo(_('File'), _('Gestisci e organizza i tuoi file.'), [riga(_('Progetto'), 'Desktop Frentani'),
                                                           riga(_('Basato su'), 'GTK 4, GVfs, gnome-autoar')]).present(self)


class Anteprima(Adw.Dialog):
    """Spazio (14:1151). Guarda soltanto: non esegue niente di quello che mostra."""

    def __init__(self, finestra):
        super().__init__(content_width=377, content_height=542)
        self.add_css_class('anteprima')
        self.finestra = finestra
        self.titolo = testo('', hexpand=True)
        self.posto = Gtk.Box(vexpand=True, hexpand=True)
        self.posto.add_css_class('foglio')
        self.film = None
        chiudi = tasto(None, 'window-close-symbolic', self.close, 'chiudi-finestra', suggerimento=_('Chiudi'))
        corpo = scatola(True, 13, scatola(False, 13, chiudi, self.titolo), self.posto,
                        testo(_('Spazio per chiudere'), 'piede'))
        corpo.add_css_class('corpo-anteprima')
        self.set_child(corpo)
        tasti = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        tasti.connect('key-pressed', self._tasto)
        self.add_controller(tasti)
        self.connect('closed', lambda *_: self.film and self.film.set_playing(False))
        self._mostra()

    def _tasto(self, _k, tasto_, *_):
        if tasto_ == Gdk.KEY_space:
            self.close()
            return True
        passo = {Gdk.KEY_Left: -1, Gdk.KEY_Up: -1, Gdk.KEY_Right: 1, Gdk.KEY_Down: 1}.get(tasto_)
        if not passo:
            return False
        scheda = self.finestra.scheda()
        tutti, presi = scheda.tutti(), scheda.scelti()
        if presi and presi[0] in tutti:
            nuovo = tutti.index(presi[0]) + passo
            if 0 <= nuovo < len(tutti):
                scheda.scelta.select_item(nuovo, True)
                scheda._mostra_posto(nuovo, False)
                self._mostra()
        return True

    def _mostra(self):
        svuota(self.posto)
        if self.film:
            self.film.set_playing(False)
            self.film = None
        info = self.finestra.scheda().scelti()[0]
        file, mime = m.file_di(info), info.get_content_type() or ''
        self.titolo.set_text(info.get_display_name())
        if mime.startswith('image/') and info.get_size() < 60_000_000:
            foto = Gtk.Picture.new_for_file(file)
            foto.set_can_shrink(True)
            foto.set_vexpand(True)
            foto.set_hexpand(True)
            self.posto.append(foto)
        elif mime.startswith(('audio/', 'video/')):
            self.film = Gtk.MediaFile.new_for_file(file)
            dentro = scatola(True, 13, hexpand=True, valign=Gtk.Align.CENTER)
            if mime.startswith('video/'):
                dentro.append(Gtk.Picture(paintable=self.film, can_shrink=True, height_request=210))
            else:
                icona = Icona(144)
                icona.mostra(info)
                dentro.append(icona)
            dentro.append(Gtk.MediaControls(media_stream=self.film))
            self.posto.append(dentro)
        elif Gio.content_type_is_a(mime, 'text/plain') and info.get_file_type() == Gio.FileType.REGULAR:
            try:
                flusso = file.read(None)
                dati = flusso.read_bytes(65536, None).get_data()
                flusso.close(None)
            except GLib.Error as errore:
                dati = op.spiega(errore).encode()
            vista = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                                 left_margin=13, right_margin=13, top_margin=13)
            vista.get_buffer().set_text(dati.decode('utf-8', 'replace').replace('\0', '�'))
            self.posto.append(Gtk.ScrolledWindow(child=vista, vexpand=True, hexpand=True))
        else:
            icona = Icona(233 if mime == 'application/pdf' else 144)
            icona.mostra(info)
            dati = testo(f'{m.tipo_breve(mime)}', 'dato', xalign=.5)
            self.posto.append(scatola(True, 13, icona, dati, hexpand=True, valign=Gtk.Align.CENTER))

            def pesa():
                try:
                    return op.misura(file)
                except GLib.Error:
                    return None
            in_fondo(pesa, lambda p: p and dati.set_text(
                f'{m.tipo_breve(mime)} · {GLib.format_size(p[0])}'
                + (ngettext(' · {} elemento', ' · {} elementi', p[1] - 1).format(p[1] - 1) if info.get_file_type() == m.CARTELLA else '')))
