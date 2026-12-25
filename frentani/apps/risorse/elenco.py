"""Gli elenchi di applicazioni e processi: righe che restano le stesse mentre i valori cambiano."""
from gi.repository import Gdk, Gio, GObject, Gtk

from comune import scatola, testo
from testi import _

LARGHEZZA_BARRETTA = 240


class Riga(GObject.Object):
    def __init__(self, dato, icona=None):
        super().__init__()
        self.dato, self.icona = dato, icona


class Cella(Gtk.Box):
    """Una casella: sa di quale riga è finché resta legata."""

    def __init__(self, colonna):
        super().__init__(valign=Gtk.Align.FILL)
        self.colonna, self.riga = colonna, None
        self.scritta = testo('', 'nome-app-riga' if colonna == 'nome' else 'dato', valign=Gtk.Align.CENTER)
        if colonna != 'nome':
            self.append(self.scritta)
            return
        self.immagine = Gtk.Image(pixel_size=21)
        self.barretta = Gtk.Box(halign=Gtk.Align.START, valign=Gtk.Align.END, margin_start=34, margin_bottom=5)
        self.barretta.add_css_class('barretta')
        self.scritta.set_hexpand(True)
        sopra = Gtk.Overlay(child=scatola(False, 13, self.immagine, self.scritta), hexpand=True)
        sopra.add_overlay(self.barretta)
        self.append(sopra)


# nome della colonna: (titolo, larghezza, chiave per ordinare, prima i più grandi)
COLONNE = {
    'nome': (_('Nome'), 0, lambda d: d.nome.lower(), False),
    'pid': ('PID', 90, lambda d: d.pid, False),
    'utente': (_('Utente'), 130, lambda d: d.utente, False),
    'memoria': (_('Memoria'), 130, lambda d: d.memoria, True),
    'cpu': (_('Processore'), 120, lambda d: d.cpu or 0, True),
    'disco': (_('Disco'), 130, lambda d: d.disco or 0, True),
    'swap': (_('Swap'), 110, lambda d: d.swap or 0, True),
    'gpu': (_('Scheda video'), 130, lambda d: d.gpu or 0, True),
    'vram': (_('Memoria video'), 130, lambda d: d.vram or 0, True),
    'nice': (_('Priorità'), 120, lambda d: getattr(d, 'nice', 0), False),
}
SOLO_PROCESSI = {'pid', 'utente', 'nice'}


class Elenco(Gtk.ScrolledWindow):
    def __init__(self, titolo, colonne, scrivi, scelta, apri, menu, menu_colonne):
        """scrivi(colonna, dato) -> testo; scelta(dato o None); menu(dato, x, y)."""
        super().__init__(vexpand=True, hscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
        self.scrivi, self.menu, self.menu_colonne = scrivi, menu, menu_colonne
        self.righe, self.celle, self.cerca, self.sopra = {}, set(), '', False
        self.magazzino = Gio.ListStore(item_type=Riga)
        self.filtro = Gtk.CustomFilter.new(self._passa)
        self.vista = Gtk.ColumnView(reorderable=False, tab_behavior=Gtk.ListTabBehavior.ITEM)
        self.vista.update_property([Gtk.AccessibleProperty.LABEL], [titolo])
        self.colonne = {}
        for nome in ['nome', *colonne]:
            self._colonna(nome, titolo if nome == 'nome' else COLONNE[nome][0])
        self.ordinate = Gtk.SortListModel(model=Gtk.FilterListModel(model=self.magazzino, filter=self.filtro),
                                          sorter=self.vista.get_sorter())
        self.selezione = Gtk.SingleSelection(model=self.ordinate, autoselect=False, can_unselect=True)
        self.selezione.set_selected(Gtk.INVALID_LIST_POSITION)
        self.vista.set_model(self.selezione)
        self.selezione.connect('notify::selected-item', lambda *_: scelta(self.scelto()))
        self.vista.connect('activate', lambda *_: apri())
        self.set_child(self.vista)
        per = 'memoria' if 'memoria' in self.colonne else 'nome'
        self.vista.sort_by_column(self.colonne[per], Gtk.SortType(int(per == 'memoria')))
        dentro = Gtk.EventControllerMotion()
        dentro.connect('enter', lambda *_: setattr(self, 'sopra', True))
        dentro.connect('leave', lambda *_: setattr(self, 'sopra', False))
        self.add_controller(dentro)
        destro = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        destro.connect('pressed', self._destro)
        self.vista.add_controller(destro)

    def _colonna(self, nome, titolo):
        fabbrica = Gtk.SignalListItemFactory()
        fabbrica.connect('setup', lambda _f, voce: voce.set_child(Cella(nome)))
        fabbrica.connect('bind', self._lega)
        fabbrica.connect('unbind', self._slega)
        _t, larga, chiave, _g = COLONNE[nome]

        def confronta(a, b, *_):
            x, y = chiave(a.dato), chiave(b.dato)
            return (x > y) - (x < y)
        colonna = Gtk.ColumnViewColumn(title=titolo, factory=fabbrica, sorter=Gtk.CustomSorter.new(confronta),
                                       expand=not larga, resizable=True)
        if larga:
            colonna.set_fixed_width(larga)
        self.colonne[nome] = colonna
        self.vista.append_column(colonna)

    def _lega(self, _f, voce):
        cella = voce.get_child()
        cella.riga = voce.get_item()
        self.celle.add(cella)
        self._scrivi(cella)

    def _slega(self, _f, voce):
        self.celle.discard(voce.get_child())
        voce.get_child().riga = None

    def _scrivi(self, cella):
        dato = cella.riga.dato
        scritta = self.scrivi(cella.colonna, dato)
        if cella.scritta.get_text() != scritta:
            cella.scritta.set_text(scritta)
        if cella.colonna == 'nome':
            if cella.immagine.get_gicon() is not cella.riga.icona:
                cella.immagine.set_from_gicon(cella.riga.icona)
            cella.immagine.set_visible(bool(cella.riga.icona))
            cella.barretta.set_margin_start(34 if cella.riga.icona else 0)
            cella.barretta.set_size_request(max(3, round(LARGHEZZA_BARRETTA * dato.memoria / self.massimo)), 3)

    def metti(self, dati, icona=lambda d: None):
        self.massimo = max((d.memoria for d in dati), default=1) or 1
        nuove, viste = [], set()
        for d in dati:
            viste.add(d.chiave)
            if riga := self.righe.get(d.chiave):
                riga.dato = d
            else:
                self.righe[d.chiave] = riga = Riga(d, icona(d))
                nuove.append(riga)
        if len(viste) != len(self.righe):
            for n in reversed(range(self.magazzino.get_n_items())):
                riga = self.magazzino.get_item(n)
                if riga.dato.chiave not in viste:
                    del self.righe[riga.dato.chiave]
                    self.magazzino.remove(n)
        if nuove:
            self.magazzino.splice(self.magazzino.get_n_items(), 0, nuove)
        # Col puntatore sopra cambiano i valori, non l'ordine: la riga non scappa.
        if not self.sopra:
            self.vista.get_sorter().changed(Gtk.SorterChange.DIFFERENT)
        for cella in self.celle:
            self._scrivi(cella)

    def scelto(self):
        riga = self.selezione.get_selected_item()
        return riga.dato if riga else None

    def _passa(self, riga):
        return not self.cerca or self.cerca in self.pagliaio(riga.dato)

    def pagliaio(self, d):
        if hasattr(d, 'pid'):
            return f'{d.nome} {d.pid} {d.utente} {d.comando} {d.nome_app}'.lower()
        return ' '.join([d.nome, *(p.nome for p in d.processi)]).lower() if d.id else d.nome.lower()

    def filtra(self, scritta):
        self.cerca = scritta.strip().lower()
        self.filtro.changed(Gtk.FilterChange.DIFFERENT)
        return self.ordinate.get_n_items()

    def _destro(self, _g, _n, x, y):
        w = self.vista.pick(x, y, Gtk.PickFlags.DEFAULT)
        while w and w is not self.vista:
            for candidata in (w, w.get_first_child()):
                if isinstance(candidata, Cella) and candidata.riga:
                    for n in range(self.ordinate.get_n_items()):
                        if self.ordinate.get_item(n) is candidata.riga:
                            self.selezione.set_selected(n)
                    self.menu(self.vista, x, y)
                    return
            w = w.get_parent()
        self.menu_colonne(self.vista, x, y)

    def ordine(self):
        """Nome della colonna che ordina, per il sottotitolo."""
        colonna = self.vista.get_sorter().get_primary_sort_column()
        return next((n for n, c in self.colonne.items() if c == colonna), 'memoria')
