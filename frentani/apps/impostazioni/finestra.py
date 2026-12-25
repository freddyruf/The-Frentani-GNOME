"""La finestra di Impostazioni: elenco, ricerca, passaggio da una pagina all'altra."""

from gi.repository import Adw, Gdk, GLib, Gtk

from comune import scatola, svuota, tasto, testo

from . import accessori, account, dispositivi, mobile, pagine, programmi, reti, schermi, sistema, suono, tastiera, tavoletta  # noqa: F401  registrano le pagine
from .logica import piano
from .pezzi import ELENCO, Pagina, apri_gnome
from testi import _

ORDINE = ['wifi', 'network', 'wwan', 'bluetooth', 'display', 'sound', 'power', 'multitasking', 'ubuntu', 'background',
          'applications', 'notifications', 'search', 'online-accounts', 'sharing', 'wellbeing', 'mouse', 'keyboard',
          'wacom', 'color', 'printers', 'universal-access', 'thunderbolt', 'privacy', 'system']
# Nomi vecchi o alternativi di gnome-control-center e quelli delle sue sottopagine.
ALTRI_NOMI = {'appearance': 'background', 'default-apps': 'applications', 'removable-media': 'supporti',
              'region': 'region', 'info-overview': 'about', 'info': 'about', 'user-accounts': 'users',
              'lock': 'screen', 'usage': 'history', 'diagnostics': 'telemetria', 'camera': 'cameras',
              'microphones': 'microphone', 'bolt': 'thunderbolt', 'desktop-sharing': 'remote-desktop',
              'location-access': 'location'}


def cerca(parole):
    """[(pagina, riga o '')], prima i titoli delle pagine."""
    pezzi = piano(parole).split()
    titoli, righe = [], []
    if not pezzi:
        return []
    for voce in ELENCO.values():
        if voce.di_chi or voce.c_e and not voce.c_e():
            continue
        nomi, _, simili = voce.cerca.partition('##')
        if all(p in piano(voce.titolo) for p in pezzi):
            titoli.append((voce, ''))
        trovate = [n.strip() for n in nomi.split('|') if n.strip() and all(p in piano(n) for p in pezzi)]
        righe += [(voce, n) for n in trovate]
        if not trovate and titoli[-1:] != [(voce, '')] and all(p in piano(simili) for p in pezzi):
            titoli.append((voce, ''))
    return titoli + righe


class Finestra(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('Impostazioni'))
        self.add_css_class('frentani')
        self.add_css_class('impostazioni')
        schermo = self.get_display().get_monitors().get_item(0)
        alta = schermo.get_geometry().height if schermo else 1080
        self.set_default_size(1000, min(860, alta - 100))
        self.set_size_request(720, 400)
        self.pagina, self.storia = None, []

        self.lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE)
        self.lista.add_css_class('voci')
        self.lista.connect('row-activated', self._scelta)
        self.casella = Gtk.SearchEntry(placeholder_text=_('Cerca nelle impostazioni'), search_delay=100, visible=False)
        self.casella.add_css_class('casella')
        self.casella.connect('search-changed', lambda *_: self._elenco())
        self.casella.connect('stop-search', lambda *_: self.ricerca(False))
        self.casella.connect('activate', lambda *_: self._primo())
        self.lente = tasto(None, 'edit-find-symbolic', lambda: self.ricerca(not self.casella.get_visible()),
                           'piatto', suggerimento=_('Cerca (Ctrl+F)'), valign=Gtk.Align.CENTER)
        testa = Gtk.WindowHandle(child=scatola(False, 0, testo(_('Impostazioni'), 'nome-app', hexpand=True), self.lente))
        laterale = scatola(True, 0, testa, self.casella, Gtk.ScrolledWindow(
            child=self.lista, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True))
        laterale.add_css_class('laterale')
        laterale.set_size_request(260, -1)

        self.titolo = testo('', 'titolo-pagina', hexpand=True)
        testata = scatola(False, 8, self.titolo, Gtk.WindowControls(side=Gtk.PackType.END, valign=Gtk.Align.START))
        testata.add_css_class('testata')
        self.posto = Adw.Bin(vexpand=True, hexpand=True)
        self.avvisi = Adw.ToastOverlay(child=scatola(True, 0, Gtk.WindowHandle(child=testata), self.posto), hexpand=True)
        self.set_content(scatola(False, 0, laterale, self.avvisi))
        self._elenco()

        tasti = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        tasti.connect('key-pressed', self._tasto)
        self.add_controller(tasti)
        self.connect('close-request', lambda *_: self.pagina and self.pagina.lascia() and False)

    # Elenco e ricerca

    def _visibili(self):
        # Una pagina aperta da un collegamento resta in elenco anche se l'hardware non c'è.
        aperta = self.pagina and self._radice(self.pagina.voce.nome)
        return [ELENCO[n] for n in ORDINE if n == aperta or not ELENCO[n].c_e or ELENCO[n].c_e()]

    @staticmethod
    def _radice(nome):
        while ELENCO[nome].sopra:
            nome = ELENCO[nome].sopra
        return nome

    def _elenco(self):
        svuota(self.lista)
        parole = self.casella.get_text().strip() if self.casella.get_visible() else ''
        trovate = cerca(parole) if parole else [(v, '') for v in self._visibili()]
        for voce, riga in trovate:
            scritte = scatola(True, 0, testo(riga or voce.titolo), valign=Gtk.Align.CENTER)
            if riga or parole and voce.sopra:
                scritte.append(testo(voce.titolo if riga else self.titolo_di(voce.sopra), 'dove'))
            r = Gtk.ListBoxRow(child=scritte)
            r.voce = voce
            self.lista.append(r)
        if not trovate:
            self.lista.append(Gtk.ListBoxRow(child=testo(_('Nessun risultato'), 'secondario'), selectable=False,
                                             activatable=False))
        self._segna()

    def ricerca(self, aperta):
        self.casella.set_visible(aperta)
        self.casella.set_text('')
        self._elenco()
        (self.casella if aperta else self.lista).grab_focus()

    def _primo(self):
        prima = self.lista.get_row_at_index(0)
        if hasattr(prima, 'voce'):
            self._scelta(None, prima)

    def _scelta(self, _, riga):
        if hasattr(riga, 'voce'):
            self.vai(riga.voce.nome)

    def _segna(self):
        if not self.pagina:
            return
        nome = self.pagina.voce.nome if self.casella.get_visible() else self._radice(self.pagina.voce.nome)
        n = 0
        self.lista.unselect_all()
        while riga := self.lista.get_row_at_index(n):
            if getattr(riga, 'voce', None) is ELENCO[nome]:
                self.lista.select_row(riga)
                GLib.idle_add(lambda: riga.get_mapped() and self.lista.get_parent().scroll_to(riga, None))  # schermi bassi
                break
            n += 1

    # Pagine

    def titolo_di(self, nome):
        return ELENCO[nome].titolo

    def vai(self, nome, argomento=None, storia=True):
        """argomento: quello che distingue pagine uguali (quale app, quale rete)."""
        voce = ELENCO[ALTRI_NOMI.get(nome, nome)]
        if voce.di_chi and argomento is None:
            voce = ELENCO[voce.sopra]
        if voce.disegna is None:
            apri_gnome(None, voce.gnome)
            return
        if self.pagina:
            if storia:
                self.storia.append((self.pagina.voce.nome, self.pagina.argomento))
            self.pagina.lascia()
        self.titolo.set_text(voce.titolo)
        self.pagina = Pagina(self, voce, argomento)
        self.posto.set_child(self.pagina)
        radice = ELENCO[self._radice(voce.nome)]
        if not self.casella.get_visible() and radice.c_e and not radice.c_e():
            self._elenco()
        else:
            self._segna()

    def sali(self):
        """Alla pagina superiore; da una pagina principale, a quella vista prima."""
        if self.pagina.voce.sopra:
            sopra = self.pagina.voce.sopra
            if self.storia and self.storia[-1][0] == sopra:
                self.vai(*self.storia.pop(), storia=False)
            else:
                self.vai(sopra, storia=False)
        elif self.storia:
            self.vai(*self.storia.pop(), storia=False)

    def avvisa(self, scritta):
        self.avvisi.add_toast(Adw.Toast(title=GLib.markup_escape_text(scritta), timeout=6))

    def _tasto(self, _, tasto_, __, stato):
        modi = stato & Gtk.accelerator_get_default_mod_mask()
        if self.get_visible_dialog():
            return False
        if modi == Gdk.ModifierType.ALT_MASK and tasto_ == Gdk.KEY_Left:
            self.sali()
        elif modi == Gdk.ModifierType.CONTROL_MASK and tasto_ == Gdk.KEY_f:
            self.ricerca(True)
        elif modi == Gdk.ModifierType.CONTROL_MASK and tasto_ in (Gdk.KEY_q, Gdk.KEY_w):
            self.close()
        else:
            return False
        return True
