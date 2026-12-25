"""Una scheda di File: una posizione, la sua cronologia e le quattro viste."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gi

gi.require_version('GnomeDesktop', '4.0')
from gi.repository import Gdk, Gio, GLib, GnomeDesktop, GObject, Gtk, Pango  # noqa: E402

from comune import scatola, svuota, tasto, testo  # noqa: E402

from . import modello as m  # noqa: E402
from testi import _, ngettext  # noqa: E402

GRANDEZZE = [34, 55, 69, 89, 144]
COLONNE = {'data': (_('Ultima modifica'), 140), 'dimensione': (_('Dimensione'), 97), 'tipo': (_('Tipo'), 137),
           'creazione': (_('Creato'), 140), 'aperto': (_('Aperto'), 140), 'permessi': (_('Permessi'), 110),
           'proprietario': (_('Proprietario'), 110), 'preferito': (_('Preferito'), 80), 'posizione': (_('Posizione'), 200)}
CASA = Gio.File.new_for_path(GLib.get_home_dir())
officina = ThreadPoolExecutor(2)
miniature = None


def miniatura(info, fatto):
    """fatto(percorso) quando la miniatura c'è. Le disegnano i programmi di sistema,
    chiusi in un ambiente isolato."""
    global miniature
    file = m.file_di(info)
    pronta = info.get_attribute_byte_string('thumbnail::path')
    if pronta and info.get_attribute_boolean('thumbnail::is-valid'):
        fatto(pronta)
        return
    if not file.is_native() or not info.get_content_type():
        return
    if miniature is None:
        miniature = GnomeDesktop.DesktopThumbnailFactory.new(GnomeDesktop.DesktopThumbnailSize.LARGE)
    uri, mime, data = file.get_uri(), info.get_content_type(), info.get_attribute_uint64('time::modified')
    percorso = miniature.lookup(uri, data)
    if percorso:
        fatto(percorso)
        return
    if not miniature.can_thumbnail(uri, mime, data):
        return

    def disegna():
        try:
            figura = miniature.generate_thumbnail(uri, mime, None)
            miniature.save_thumbnail(figura, uri, data, None)
            GLib.idle_add(lambda: fatto(miniature.lookup(uri, data)) and None)
        except GLib.Error:
            miniature.create_failed_thumbnail(uri, data, None)
    officina.submit(disegna)


conti = {}


def conta(info, fatto):
    """fatto('3 elementi') per una cartella; il conto si fa in un filo a parte."""
    file = m.file_di(info)
    chiave = (file.get_uri(), info.get_attribute_uint64('time::modified'))

    def scritta(n):
        return ngettext('{} elemento', '{} elementi', n).format(n) if n is not None else '—'

    def guarda():
        try:
            elenco = file.enumerate_children('standard::name,standard::is-hidden', Gio.FileQueryInfoFlags.NONE, None)
            conti[chiave] = sum(not i.get_is_hidden() for i in elenco)
        except GLib.Error:
            conti[chiave] = None  # Chiusa a chiave.
        GLib.idle_add(lambda: fatto(scritta(conti[chiave])) and None)
    if chiave in conti:
        fatto(scritta(conti[chiave]))
    else:
        officina.submit(guarda)


def valore(info, chiave):
    if chiave == 'dimensione':
        return '—' if info.get_file_type() == m.CARTELLA else GLib.format_size(info.get_size())
    if chiave == 'tipo':
        return m.tipo_breve(info.get_content_type())
    if chiave == 'permessi':
        return _('Modificabile') if info.get_attribute_boolean('access::can-write') else _('Sola lettura')
    if chiave == 'proprietario':
        return info.get_attribute_string('owner::user') or '—'
    if chiave == 'posizione':
        sopra = m.file_di(info).get_parent()
        return sopra.get_parse_name() if sopra else ''
    quale = {'data': 'time::modified', 'creazione': 'time::created', 'aperto': 'time::access'}[chiave]
    return m.data_breve(m.momento(info, quale))


def elenco_di(file):
    elenco = Gtk.DirectoryList.new(m.ATTRIBUTI, file)
    elenco.set_monitored(True)
    return elenco


trattenuti = []


def lascia(elenchi):
    # GTK 4.22 va in crash se una DirectoryList sparisce, o cambia cartella, con un avviso
    # di modifica ancora in volo: smettono di guardare subito, spariscono con calma.
    elenchi = [e for e in elenchi if isinstance(e, Gtk.DirectoryList)]
    for elenco in elenchi:
        elenco.set_monitored(False)
    trattenuti.append(elenchi)
    GLib.timeout_add_seconds(10, lambda: trattenuti.remove(elenchi))


def fabbrica(monta, lega):
    fatta = Gtk.SignalListItemFactory()
    fatta.connect('setup', monta)
    fatta.connect('bind', lega)
    return fatta


class Icona(Gtk.Overlay):
    """L'icona del tema oppure la miniatura, alla grandezza data."""

    def __init__(self, lato):
        super().__init__(width_request=lato, height_request=lato, halign=Gtk.Align.CENTER)
        self.lato = lato
        self.segno = Gtk.Image(pixel_size=lato)
        self.foto = Gtk.Picture(visible=False, can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN)
        self.set_child(self.segno)
        self.add_overlay(self.foto)
        self.info = None

    def mostra(self, info, anteprime=True):
        self.info = info
        self.foto.set_visible(False)
        self.segno.set_visible(True)
        self.segno.set_from_gicon(info.get_icon() or Gio.ThemedIcon.new('text-x-generic'))
        if anteprime and self.lato >= 34:
            miniatura(info, lambda percorso: self._arrivata(info, percorso))

    def _arrivata(self, info, percorso):
        # La cella intanto può essere passata a un altro file.
        if info is self.info and percorso:
            self.foto.set_filename(percorso)
            self.foto.set_visible(True)
            self.segno.set_visible(False)


class Scheda(Gtk.Box):
    __gsignals__ = {
        'cambiata': (GObject.SignalFlags.RUN_FIRST, None, ()),
        'scelta': (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, finestra):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        self.finestra = finestra
        self.regole = finestra.regole
        self.luogo = None
        self.indietro, self.avanti = [], []
        self.vista = 'icone'
        self.sorgente = self.scelta = None
        self.annulla_ricerca = None
        self.colonne, self.rami = [], []
        self.attesa = 0
        self.staccata = self.collegata = False
        self.testata = scatola(False, 8)
        self.testata.add_css_class('testata')
        self.filtri = scatola(False, 5, visible=False)
        self.filtri.add_css_class('filtri')
        self.corpo = Gtk.Stack(vexpand=True, hexpand=True, focusable=True)
        self.posto = Gtk.Box()
        self.stato = scatola(True, 13, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        self.corpo.add_named(self.posto, 'vista')
        self.corpo.add_named(self.stato, 'stato')
        self.server = scatola(True, 5, visible=False)
        self.server.add_css_class('server')
        for pezzo in (self.testata, self.filtri, self.server, self.corpo):
            self.append(pezzo)
        tasti = Gtk.EventControllerKey()
        tasti.connect('key-pressed', self._tasto)
        self.corpo.add_controller(tasti)
        # Spazio va preso prima della lista, che lo userebbe per togliere la selezione.
        spazio = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        spazio.connect('key-pressed', self._spazio)
        self.corpo.add_controller(spazio)
        fuori = Gtk.GestureClick(button=3)
        fuori.connect('pressed', self._destro_sfondo)
        self.corpo.add_controller(fuori)
        lascia = self._accetta(lambda: self.cartella())
        self.corpo.add_controller(lascia)
        self.scritte, self.scritte_quando = '', 0

    # ---- posizione ----

    def cartella(self):
        """La cartella vera che si sta guardando, oppure None (ricerca, etichette…)."""
        return self.luogo if isinstance(self.luogo, Gio.File) else None

    def vai(self, luogo, storia=True):
        if storia and self.luogo is not None and not self._uguale(luogo, self.luogo):
            self.indietro.append(self.luogo)
            self.avanti.clear()
        self.luogo, self.staccata, self.collegata = luogo, False, False
        if isinstance(luogo, Gio.File):
            ricordate = self.regole['viste-cartelle'].unpack() if hasattr(self.regole['viste-cartelle'], 'unpack') \
                else dict(self.regole['viste-cartelle'])
            # Nel cestino serve vedere da dove viene ogni cosa.
            self.vista = ricordate.get(luogo.get_uri(), 'elenco' if luogo.has_uri_scheme('trash') else self.regole['vista'])
        else:
            self.vista = 'elenco' if luogo[0] in ('cerca', 'recenti') else 'icone'
        self.apri()
        # Senza fuoco sui file Ctrl+V, Ctrl+A, Canc… non arrivano (barra laterale, cartella vuota).
        if not isinstance(self.finestra.get_focus(), Gtk.Editable):
            self.corpo.grab_focus()

    @staticmethod
    def _uguale(a, b):
        if isinstance(a, Gio.File) and isinstance(b, Gio.File):
            return a.equal(b)
        return a == b

    def torna(self, passi=1):
        for _ in range(min(passi, len(self.indietro))):
            self.avanti.append(self.luogo)
            self.luogo = self.indietro.pop()
        self.vai(self.luogo, storia=False)

    def prosegui(self):
        if self.avanti:
            self.indietro.append(self.luogo)
            self.vai(self.avanti.pop(), storia=False)

    def titolo(self):
        if isinstance(self.luogo, Gio.File):
            return self.finestra.nome_luogo(self.luogo)
        return {'cerca': _('Risultati'), 'recenti': _('File recenti'), 'applicazioni': _('Applicazioni'),
                'preferiti': _('Preferiti')}.get(self.luogo[0], self.luogo[-1])

    # ---- modello ----

    def apri(self):
        self.sciogli()
        self._testata()
        luogo = self.luogo
        if isinstance(luogo, Gio.File) and not self.staccata:
            self.sorgente = elenco_di(luogo)
        else:
            self.sorgente = Gio.ListStore(item_type=Gio.FileInfo)
            if not self.staccata:
                self._riempi(luogo)
        self.scelta = self._catena(self.sorgente)
        self._costruisci()
        self.sorgente.connect('items-changed', lambda *_: self._stato())
        if isinstance(self.sorgente, Gtk.DirectoryList):
            self.sorgente.connect('notify::loading', lambda *_: self._stato())
        self.attesa = GLib.timeout_add(300, self._tardi)
        self._stato()
        self.emit('cambiata')

    def sciogli(self):
        if self.annulla_ricerca:
            self.annulla_ricerca.cancel()
            self.annulla_ricerca = None
        if self.attesa:
            GLib.source_remove(self.attesa)
            self.attesa = 0
        lascia([self.sorgente, *self.rami, *(c['sorgente'] for c in self.colonne)])
        self.colonne, self.rami = [], []
        svuota(self.posto)
        self.lista = None

    def _riempi(self, luogo):
        aggiungi = lambda elenco: self.sorgente.splice(self.sorgente.get_n_items(), 0, elenco)
        if luogo[0] == 'applicazioni':
            for app in sorted(Gio.AppInfo.get_all(), key=lambda a: a.get_name().casefold()):
                if app.should_show():
                    info = Gio.FileInfo()
                    info.set_name(app.get_id() or app.get_name())
                    info.set_display_name(app.get_name())
                    info.set_icon(app.get_icon() or Gio.ThemedIcon.new('application-x-executable'))
                    info.set_content_type('application/x-desktop')
                    info.set_file_type(Gio.FileType.SHORTCUT)
                    info.set_is_hidden(False)
                    info.set_attribute_boolean('standard::is-backup', False)
                    info.set_attribute_object('standard::file', Gio.File.new_for_uri('applications:///' + (app.get_id() or '')))
                    info.app = app
                    self.sorgente.append(info)
        elif luogo[0] in ('etichetta', 'preferiti'):
            cartelle = [Gio.File.new_for_uri(u) for u, _ in m.segnalibri()] if luogo[0] == 'preferiti' else []
            for file in cartelle + self.finestra.etichette.con(m.PREFERITO if luogo[0] == 'preferiti' else luogo[1]):
                try:
                    self.sorgente.append(m.info_di(file))
                except GLib.Error:
                    pass
        elif luogo[0] == 'recenti':
            for voce in sorted(Gtk.RecentManager.get_default().get_items(),
                               key=lambda v: -v.get_visited().to_unix())[:200]:
                try:
                    if voce.exists():
                        info = m.info_di(Gio.File.new_for_uri(voce.get_uri()))
                        self.sorgente.append(info)
                except GLib.Error:
                    pass
        elif luogo[0] == 'cerca':
            self._cerca(luogo)

    def _cerca(self, luogo):
        _, scritta, radice, filtri = luogo
        ovunque = radice is None
        radici = [CASA, Gio.File.new_for_path('/')] if ovunque else [radice]
        annulla = self.annulla_ricerca = Gio.Cancellable()
        sorgente = self.sorgente

        def arrivati(gruppo):
            def metti():
                if not annulla.is_cancelled():
                    sorgente.splice(sorgente.get_n_items(), 0, gruppo)
            GLib.idle_add(metti)

        def gira():
            m.cerca(radici, scritta, arrivati, annulla,
                    nascosti=self.finestra.nascosti(), **dict(filtri))
            GLib.idle_add(lambda: finita() and None)

        def finita():
            if self.annulla_ricerca is annulla:
                self.annulla_ricerca = None
                self._stato()
        officina_ricerca.submit(gira)

    def _ordine(self):
        """Chiavi calcolate una volta per file: 10.000 elementi si ordinano in un attimo."""
        inverso = Gtk.SortType.DESCENDING if self.regole['ordine-inverso'] else Gtk.SortType.ASCENDING
        tutto = Gtk.MultiSorter()

        def numero(calcola, verso=Gtk.SortType.ASCENDING):
            espressione = Gtk.ClosureExpression.new(GObject.TYPE_DOUBLE, lambda i: float(calcola(i)), None)
            tutto.append(Gtk.NumericSorter(expression=espressione, sort_order=verso))

        if self.finestra.cartelle_prima():
            numero(lambda i: i.get_file_type() != m.CARTELLA)
        quale = self.regole['ordina-per']
        if quale == 'data':
            numero(lambda i: i.get_attribute_uint64('time::modified'), inverso)
        elif quale == 'creazione':
            numero(lambda i: i.get_attribute_uint64('time::created'), inverso)
        elif quale == 'dimensione':
            numero(lambda i: -1 if i.get_file_type() == m.CARTELLA else i.get_size(), inverso)

        def scritta(calcola, contrario=False):
            espressione = Gtk.ClosureExpression.new(GObject.TYPE_STRING, calcola, None)
            ordina = Gtk.StringSorter(expression=espressione, collation=Gtk.Collation.FILENAME, ignore_case=True)
            if contrario:
                ordina = Gtk.CustomSorter.new(lambda a, b, s=ordina: -int(s.compare(a, b)))
            tutto.append(ordina)
        if quale == 'tipo':
            scritta(lambda i: m.tipo_breve(i.get_content_type()), self.regole['ordine-inverso'])
        scritta(lambda i: i.get_display_name(), quale == 'nome' and self.regole['ordine-inverso'])
        return tutto

    def _ordinato(self, sorgente):
        # Le preferenze si leggono una volta per vista, qui e sotto: se cambiano la vista si rifà.
        filtrato = sorgente if self.finestra.nascosti() else Gtk.FilterListModel.new(
            sorgente, Gtk.CustomFilter.new(lambda info: not (info.get_is_hidden() or info.get_is_backup())))
        if not isinstance(self.luogo, Gio.File) and self.luogo[0] in ('recenti', 'applicazioni'):
            return filtrato
        return Gtk.SortListModel.new(filtrato, self._ordine())

    def _catena(self, sorgente, una=False):
        ordinato = self._ordinato(sorgente)
        if self.vista == 'elenco' and isinstance(self.luogo, Gio.File) and not una and self.finestra.albero() \
                and not self.luogo.has_uri_scheme('trash'):
            def figli(info):
                if info.get_file_type() != m.CARTELLA:
                    return None
                self.rami.append(elenco_di(m.file_di(info)))
                return self._ordinato(self.rami[-1])
            ordinato = Gtk.TreeListModel.new(ordinato, False, False, figli)
        scelta = Gtk.SingleSelection(model=ordinato, autoselect=False, can_unselect=True) if una \
            else Gtk.MultiSelection.new(ordinato)
        scelta.connect('selection-changed', lambda *_: self.emit('scelta'))
        return scelta

    @staticmethod
    def info_di(elemento):
        return elemento.get_item() if isinstance(elemento, Gtk.TreeListRow) else elemento

    def scelti(self):
        """Le Gio.FileInfo selezionate."""
        modello = self.scelta
        if self.vista == 'colonne' and self.colonne:
            modello = next((c['scelta'] for c in reversed(self.colonne)
                            if c['scelta'].get_selected_item()), self.colonne[-1]['scelta'])
            preso = modello.get_selected_item()
            return [preso] if preso else []
        if not modello:
            return []
        if isinstance(modello, Gtk.SingleSelection):
            preso = modello.get_selected_item()
            return [preso] if preso else []
        insieme = modello.get_selection()
        return [self.info_di(modello.get_item(insieme.get_nth(i))) for i in range(insieme.get_size())]

    def tutti(self):
        return [self.info_di(self.scelta.get_item(i)) for i in range(self.scelta.get_n_items())]

    def scegli(self, uri, attesa=20):
        """Seleziona e porta in vista questi file, appena compaiono nell'elenco."""
        posti = [i for i in range(self.scelta.get_n_items())
                 if m.file_di(self.info_di(self.scelta.get_item(i))).get_uri() in uri]
        if not posti:
            if attesa:
                GLib.timeout_add(50, lambda: self.scegli(uri, attesa - 1) and None)
            return
        if isinstance(self.scelta, Gtk.MultiSelection):
            self.scelta.unselect_all()
        for posto in posti:
            self.scelta.select_item(posto, False)
        self._mostra_posto(posti[0])

    def _mostra_posto(self, posto, prendi=True):
        lista = getattr(self, 'lista', None)
        if isinstance(lista, Gtk.ColumnView):
            lista.scroll_to(posto, None, Gtk.ListScrollFlags.FOCUS if prendi else Gtk.ListScrollFlags.NONE, None)
        elif lista:
            lista.scroll_to(posto, Gtk.ListScrollFlags.FOCUS if prendi else Gtk.ListScrollFlags.NONE, None)

    # ---- stati ----

    def _tardi(self):
        self.attesa = 0
        self._stato()

    def _stato(self):
        carica = self.annulla_ricerca is not None or (
            isinstance(self.sorgente, Gtk.DirectoryList) and self.sorgente.is_loading())
        errore = self.sorgente.get_error() if isinstance(self.sorgente, Gtk.DirectoryList) else None
        if self.scelta.get_n_items() or (self.vista == 'colonne' and not errore and not self.staccata):
            self.corpo.set_visible_child_name('vista')
        elif carica and self.attesa:
            pass  # Meno di 300 ms: niente rotellina.
        else:
            svuota(self.stato)
            if self.staccata:
                self._stato_staccata()
            elif not errore and not carica and self._sparita():
                self._stato_errore(GLib.Error.new_literal(Gio.io_error_quark(), _('Un altro programma l’ha tolta da qui.'),
                                                          Gio.IOErrorEnum.NOT_FOUND))
            elif errore:
                self._stato_errore(errore)
            elif carica:
                self.stato.append(Gtk.Spinner(spinning=True, width_request=34, height_request=34))
                self.stato.append(testo(_('Caricamento…'), _('vuota'), xalign=.5))
                self.stato.append(tasto(_('Interrompi'), None, self.interrompi, 'tasto-frentani', halign=Gtk.Align.CENTER))
            else:
                cestino = isinstance(self.luogo, Gio.File) and self.luogo.has_uri_scheme('trash')
                cerca = not isinstance(self.luogo, Gio.File) and self.luogo[0] == 'cerca'
                self.stato.append(testo(_('Il cestino è vuoto') if cestino else _('Nessun risultato') if cerca
                                        else _('Nessun computer trovato nella rete') if self._e('network')
                                        else _('La cartella è vuota') if isinstance(self.luogo, Gio.File)
                                        else _('Non c’è ancora niente'), _('vuota'), xalign=.5))
                if cerca and self.luogo[2] is not None:
                    self.stato.append(tasto(_('Cerca in tutto il computer'), None,
                                            lambda: self.finestra.cerca_ovunque(), 'tasto-frentani'))
            self.corpo.set_visible_child_name('stato')
        self.emit('scelta')

    def _e(self, schema):
        return isinstance(self.luogo, Gio.File) and self.luogo.has_uri_scheme(schema)

    def _sparita(self):
        return self._e('file') and not self.luogo.query_exists(None)

    def scollegata(self):
        """Il disco è stato staccato mentre lo si guardava: non si ricollega da solo."""
        self.staccata = True
        self.apri()

    def _stato_staccata(self):
        self.stato.append(testo(_('Il disco è stato scollegato'), _('vuota'), xalign=.5))
        self.stato.append(testo(_('Se stava scrivendo, controlla gli ultimi file.'), 'secondario', xalign=.5))
        self.stato.append(scatola(False, 8, tasto(_('Riprova'), None, lambda: self.vai(self.luogo, False), 'tasto-frentani'),
                                  tasto(_('Cartella personale'), None, lambda: self.vai(CASA), 'tasto-frentani'),
                                  halign=Gtk.Align.CENTER))

    def _stato_errore(self, errore):
        negato = errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.PERMISSION_DENIED)
        manca = errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.NOT_FOUND)
        smontato = errore.matches(Gio.io_error_quark(), Gio.IOErrorEnum.NOT_MOUNTED)
        if smontato and not self.collegata:  # Una volta sola: se non basta si dice l'errore.
            self.collegata = True
            self.finestra.collega(self.luogo, self)
            self.stato.append(testo(_('Collegamento…'), _('vuota'), xalign=.5))
            return
        self.stato.append(testo(_('Permesso negato') if negato else _('La cartella è stata spostata o eliminata')
                                if manca else _('Non si riesce ad aprire'), _('vuota'), xalign=.5))
        self.stato.append(testo(_('Non hai i permessi per vedere questa cartella.') if negato else
                                errore.message, 'secondario', xalign=.5))
        fila = scatola(False, 8, tasto(_('Riprova'), None, lambda: self.vai(self.luogo, False), 'tasto-frentani'),
                       halign=Gtk.Align.CENTER)
        if negato and self.luogo.is_native():
            fila.append(tasto(_('Apri come amministratore'), None, lambda: self.vai(
                Gio.File.new_for_uri('admin://' + self.luogo.get_uri()[7:])), 'tasto-frentani'))
        if manca and self.luogo.get_parent():
            fila.append(tasto(_('Cartella superiore'), None, lambda: self.vai(self.luogo.get_parent()), 'tasto-frentani'))
        self.stato.append(fila)

    def interrompi(self):
        if self.annulla_ricerca:
            self.annulla_ricerca.cancel()
            self.annulla_ricerca = None
            self._stato()
        elif isinstance(self.sorgente, Gtk.DirectoryList):
            elenco = self.sorgente
            elenco.set_monitored(False)
            GLib.timeout_add(500, lambda: elenco.set_file(None))

    # ---- testata delle posizioni speciali ----

    def _testata(self):
        svuota(self.testata)
        svuota(self.filtri)
        self.filtri.set_visible(False)
        speciale = None
        if isinstance(self.luogo, Gio.File):
            if self.luogo.has_uri_scheme('trash'):
                speciale = (_('Cestino'), tasto(_('Svuota cestino…'), None, self.finestra.svuota_cestino, 'tasto-frentani'))
            elif self.luogo.has_uri_scheme('network'):
                speciale = (_('Rete'), None)
        elif self.luogo[0] == 'recenti':
            speciale = (_('File recenti'), tasto(_('Svuota cronologia'), None, self.finestra.svuota_recenti, 'tasto-frentani'))
        elif self.luogo[0] in ('applicazioni', 'etichetta', 'preferiti'):
            speciale = (self.titolo(), None)
        elif self.luogo[0] == 'cerca':
            self._filtri()
        self.testata.set_visible(bool(speciale))
        if speciale:
            self.testata.append(testo(speciale[0], 'titolo-luogo', hexpand=True))
            if speciale[1]:
                self.testata.append(speciale[1])
        svuota(self.server)
        self.server.set_visible(self._e('network'))
        if self._e('network'):
            for uri in self.regole['server']:
                file = Gio.File.new_for_uri(uri)
                self._riga_server(uri.split('://', 1)[-1].strip('/'), uri, lambda file=file: self.vai(file), uri)
            self._riga_server(_('Connetti a un server…'), 'smb, sftp, ftp, dav', self.finestra.connetti)

    def _riga_server(self, nome, sotto, clic, uri=None):
        riga = Gtk.Button(child=scatola(False, 13, testo(nome, 'nome-server', hexpand=True), testo(sotto, 'didascalia')))
        riga.add_css_class('server')
        riga.connect('clicked', lambda *_: clic())
        if uri:
            destro = Gtk.GestureClick(button=3)

            def premuto(gesto, _n, x, y):
                gesto.set_state(Gtk.EventSequenceState.CLAIMED)
                self.finestra.menu([('go-next-symbolic', _('Apri'), '', clic), (
                    'list-remove-symbolic', _('Dimentica questo server'), '', lambda: self.finestra.dimentica_server(uri))], riga, x, y)
            destro.connect('pressed', premuto)
            riga.add_controller(destro)
        self.server.append(riga)

    def _filtri(self):
        __, _scritta, radice, filtri = self.luogo
        partenza = self.finestra.cerca_da
        self.filtri.append(testo(_('Cerca in:'), 'secondario'))
        for nome, dove in ((_('Questo computer'), None), (self.finestra.nome_luogo(partenza), partenza)):
            b = tasto(nome, None, lambda dove=dove: self.finestra.cerca_in(dove), 'pastiglia')
            if (radice is None) == (dove is None):
                b.add_css_class('scelta')
            self.filtri.append(b)
        for chiave, _valore in filtri:
            if chiave in ('dal', 'al') and chiave == 'al' and any(k == 'dal' for k, __ in filtri):
                continue
            nome = self.finestra.nome_filtro(chiave, dict(filtri))
            self.filtri.append(tasto(f'{nome}  ✕', None, lambda chiave=chiave: self.finestra.togli_filtro(chiave),
                                     'pastiglia', suggerimento=_('Togli il filtro {}').format(nome)))
        self.filtri.append(tasto(_('Filtri'), None, lambda: self.finestra.menu_filtri(), 'pastiglia'))
        self.filtri.set_visible(True)

    # ---- viste ----

    def cambia_vista(self, vista):
        if isinstance(self.luogo, Gio.File):
            tutte = dict(self.regole['viste-cartelle'])
            tutte.pop(self.luogo.get_uri(), None)
            if vista != self.regole['vista']:
                tutte[self.luogo.get_uri()] = vista
            self.regole['viste-cartelle'] = tutte
        presi = {m.file_di(i).get_uri() for i in self.scelti()}
        self.vista = vista
        self.apri()
        if presi:
            self.scegli(presi)

    def _costruisci(self):
        getattr(self, f'_vista_{self.vista}')()

    def _scorre(self, figlio, **altro):
        return Gtk.ScrolledWindow(child=figlio, hexpand=True, vexpand=True, **altro)

    def _cella(self, voce, widget, porta=True):
        """Tasto destro, trascinamento e rilascio: uguali in tutte le viste.
        I gesti chiedono la cella a GTK: nominando `widget` si terrebbero in vita a vicenda, e la memoria crescerebbe."""
        def info():
            return self.info_di(voce.get_item()) if voce.get_item() else None

        def destro(gesto, _n, x, y):
            gesto.set_state(Gtk.EventSequenceState.CLAIMED)
            if not self._e_scelto(info()):
                self._solo(voce.get_position(), info())
            dove = gesto.get_widget().compute_point(self.finestra, _punto(x, y))[1]
            self.finestra.menu_file(self.scelti(), dove.x, dove.y)
        clic = Gtk.GestureClick(button=3)
        clic.connect('pressed', destro)
        widget.add_controller(clic)
        mezzo = Gtk.GestureClick(button=2)
        mezzo.connect('pressed', lambda *_: info().get_file_type() == m.CARTELLA
                      and self.finestra.nuova_scheda(m.file_di(info())))
        widget.add_controller(mezzo)

        prendi = Gtk.DragSource(actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE | Gdk.DragAction.ASK)

        def prepara(_sorgente, _x, _y):
            if not info():
                return None
            if not self._e_scelto(info()):
                self._solo(voce.get_position(), info())
            return self.finestra.contenuto([m.file_di(i) for i in self.scelti()])

        def inizia(sorgente, _tratto):
            sorgente.set_icon(Gtk.WidgetPaintable.new(sorgente.get_widget()), 8, 8)
        prendi.connect('prepare', prepara)
        prendi.connect('drag-begin', inizia)
        widget.add_controller(prendi)
        # Sopra un file si trascina il file: la selezione a rettangolo di GTK si prenderebbe il gesto.
        sopra = Gtk.EventControllerMotion()

        def rettangolo(controllo, si):
            cella = controllo.get_widget()
            vista = cella.get_ancestor(Gtk.GridView) or cella.get_ancestor(Gtk.ColumnView)
            if vista:
                vista.set_enable_rubberband(si)
        sopra.connect('enter', lambda controllo, *_: rettangolo(controllo, False))
        sopra.connect('leave', lambda controllo: rettangolo(controllo, True))
        widget.add_controller(sopra)
        if porta:
            widget.add_controller(self._accetta(
                lambda: m.file_di(info()) if info() and info().get_file_type() == m.CARTELLA else None))

    def _accetta(self, dove):
        lascia = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE | Gdk.DragAction.ASK)
        lascia.connect('accept', lambda _t, drop: dove() is not None and drop.get_formats().contain_gtype(Gdk.FileList))

        def lasciato(bersaglio, valore, x, y):
            drop = bersaglio.get_current_drop()
            meta = dove()
            if meta is None:
                return False
            return self.finestra.lasciati(valore.get_files(), meta, drop.get_actions() if drop else 0)
        lascia.connect('drop', lasciato)
        self.finestra.proponi(lascia, dove)
        return lascia

    def _e_scelto(self, info):
        return any(i is info for i in self.scelti())

    def _solo(self, posto, info):
        if self.vista == 'colonne':
            for colonna in self.colonne:
                if posto < colonna['scelta'].get_n_items() and colonna['scelta'].get_item(posto) is info:
                    colonna['scelta'].set_selected(posto)
        else:
            self.scelta.select_item(posto, True)

    def _apri_posto(self, _lista, posto):
        info = self.info_di(self.scelta.get_item(posto))
        self.finestra.apri([info])

    def _vista_icone(self):
        lato = GRANDEZZE[self.regole['grandezza']]
        larga = max(110, lato + 66)
        quali = self.regole['didascalie'][:1 + self.regole['grandezza'] // 2]
        anteprime = self.finestra.anteprime()

        def monta(_f, voce):
            icona = Icona(lato)
            nome = testo('', 'nome', lines=2, wrap=True, xalign=.5, justify=Gtk.Justification.CENTER,
                         wrap_mode=Pango.WrapMode.WORD_CHAR, max_width_chars=1, width_request=larga - 16)
            sotto = testo('', 'didascalia', xalign=.5, visible=False, lines=3, max_width_chars=1)
            punti = testo('', xalign=.5, visible=False)
            cella = scatola(True, 13, icona, scatola(True, 2, nome, sotto, punti),
                            width_request=larga, halign=Gtk.Align.CENTER)
            cella.add_css_class('cella')
            cella.pezzi = (icona, nome, sotto, punti)
            voce.set_child(cella)
            self._cella(voce, cella)

        def lega(_f, voce):
            info = self.info_di(voce.get_item())
            icona, nome, sotto, punti = voce.get_child().pezzi
            icona.mostra(info, anteprime)
            icona.set_opacity(.5 if self.finestra.tagliato(m.file_di(info)) else 1)
            nome.set_text(info.get_display_name())
            nome.set_tooltip_text(info.get_display_name())
            voce.set_accessible_label(info.get_display_name())
            sotto.set_visible(bool(quali))
            self._scrivi(voce, sotto, info, quali)
            self._punti(info, punti)
        # GTK prepara subito 30 righe per max_columns: solo le colonne che stanno sullo schermo, o la cartella si apre piano.
        schermo = max(s.get_geometry().width for s in self.get_display().get_monitors())
        self.lista = Gtk.GridView(model=self.scelta, factory=fabbrica(monta, lega), max_columns=schermo // larga, enable_rubberband=True,
                                  single_click_activate=self.finestra.clic_singolo())
        self.lista.add_css_class('icone')
        self.lista.connect('activate', self._apri_posto)
        rotella = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)

        def gira(controllo, _dx, dy):
            if controllo.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
                self.finestra.ingrandisci(-1 if dy > 0 else 1)
                return True
            return False
        rotella.connect('scroll', gira)
        scorre = self._scorre(self.lista, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.lista.add_controller(rotella)
        self.posto.append(scorre)

    def colonne_visibili(self):
        solo_qui = self.regole['colonne-cartelle'] if isinstance(self.luogo, Gio.File) else {}
        return list(solo_qui.get(self.luogo.get_uri(), self.regole['colonne']) if solo_qui else self.regole['colonne'])

    def _scrivi(self, voce, scritta, info, chiavi):
        """Un valore per riga. Quanti elementi ha una cartella arriva dopo."""
        def righe(quanti):
            return '\n'.join(quanti if c == 'dimensione' and quanti else self._valore(info, c) for c in chiavi)
        scritta.set_text(righe(None))
        if 'dimensione' in chiavi and info.get_file_type() == m.CARTELLA and self.finestra.conta_elementi():
            def contato(quanti):
                if voce.get_item() and self.info_di(voce.get_item()) is info:
                    scritta.set_text(righe(quanti))
            conta(info, contato)

    def _valore(self, info, chiave):
        if chiave == 'preferito':
            return '★' if self.finestra.e_preferito(m.file_di(info)) else ''
        return valore(info, chiave)

    def _punti(self, info, dove):
        self.finestra.etichette.adotta(info)
        nomi = self.finestra.etichette.di(m.file_di(info))
        colori = dict(self.regole['etichette']) if nomi else {}
        presi = [colori[n] for n in nomi if n in colori]
        dove.set_markup(' '.join(f'<span color="{GLib.markup_escape_text(c)}">●</span>' for c in presi))
        dove.set_visible(bool(presi))

    def _vista_elenco(self):
        if not isinstance(self.luogo, Gio.File) and self.luogo[0] == 'cerca':
            self._vista_risultati()
            return
        lista = self.lista = Gtk.ColumnView(model=self.scelta, enable_rubberband=True, show_row_separators=False,
                                            single_click_activate=self.finestra.clic_singolo())
        lista.add_css_class('elenco')
        cestino = isinstance(self.luogo, Gio.File) and self.luogo.has_uri_scheme('trash')

        def monta_nome(_f, voce):
            icona, nome, punti = Icona(21), testo('', 'nome', hexpand=True), testo('', visible=False)
            riga = scatola(False, 10, icona, nome, punti)
            apre = Gtk.TreeExpander(child=riga, indent_for_icon=True)
            apre.pezzi = (icona, nome, punti)
            voce.set_child(apre)
            self._cella(voce, apre)

        def lega_nome(_f, voce):
            apre, elemento = voce.get_child(), voce.get_item()
            info = self.info_di(elemento)
            if isinstance(elemento, Gtk.TreeListRow):
                apre.set_list_row(elemento)
            icona, nome, punti = apre.pezzi
            icona.mostra(info, False)
            nome.set_text(info.get_display_name())
            nome.set_tooltip_text(info.get_display_name())
            self._punti(info, punti)

        def colonna(titolo, larga, monta, lega, chiave):
            c = Gtk.ColumnViewColumn(title=titolo, factory=fabbrica(monta, lega), resizable=True, id=chiave)
            if larga:
                c.set_fixed_width(larga)
            else:
                c.set_expand(True)
            if chiave in ('nome', 'data', 'dimensione', 'tipo', 'creazione'):
                # Fa solo comparire la freccia: ordina il nostro modello, sotto.
                c.set_sorter(Gtk.CustomSorter.new(lambda *_: 0))
            lista.append_column(c)
            return c

        colonne = {'nome': colonna(_('Nome'), 0, monta_nome, lega_nome, 'nome')}
        if cestino:
            altre = {'origine': (_('Posizione originale'), 260), 'eliminato': (_('Eliminato'), 140)}
            quali = list(altre)
        else:
            altre, quali = COLONNE, self.colonne_visibili()
        for chiave in quali:
            titolo, larga = altre[chiave]

            def monta(_f, voce):
                scritta = testo('', _('valore'))
                voce.set_child(scritta)
                self._cella(voce, scritta)

            def lega(_f, voce, chiave=chiave):
                info = self.info_di(voce.get_item())
                if chiave == 'origine':
                    dove = info.get_attribute_byte_string('trash::orig-path') or ''
                    scritta = str(Path(dove).parent).replace(GLib.get_home_dir(), '~', 1)
                elif chiave == 'eliminato':
                    scritta = m.data_breve(m.momento(info, 'trash::deletion-date'))
                else:
                    self._scrivi(voce, voce.get_child(), info, [chiave])
                    return
                voce.get_child().set_text(scritta)
            colonne[chiave] = colonna(titolo, larga, monta, lega, chiave)
        attuale = colonne.get(self.regole['ordina-per'])
        if attuale:
            lista.sort_by_column(attuale, Gtk.SortType.DESCENDING if self.regole['ordine-inverso']
                                 else Gtk.SortType.ASCENDING)

        def ordina(ordine, _cambio):
            chiave = ordine.get_primary_sort_column()
            if chiave:
                GLib.idle_add(lambda: self.finestra.ordina(
                    chiave.get_id(), ordine.get_primary_sort_order() == Gtk.SortType.DESCENDING) and None)
        lista.get_sorter().connect('changed', ordina)
        lista.connect('activate', self._apri_posto)
        self.posto.append(self._scorre(lista))

    def _vista_risultati(self):
        anteprime = self.finestra.anteprime()

        def monta(_f, voce):
            icona, nome, dove = Icona(34), testo('', 'nome'), testo('', 'didascalia')
            cella = scatola(False, 13, icona, scatola(True, 1, nome, dove, valign=Gtk.Align.CENTER))
            cella.add_css_class('risultato')
            cella.pezzi = (icona, nome, dove)
            voce.set_child(cella)
            self._cella(voce, cella)

        def lega(_f, voce):
            info = voce.get_item()
            icona, nome, dove = voce.get_child().pezzi
            icona.mostra(info, anteprime)
            nome.set_text(info.get_display_name())
            sopra = m.file_di(info).get_parent()
            pezzi = [self.finestra.nome_luogo(f) for f in m.catena(sopra, CASA)] if sopra else []
            dove.set_text(' › '.join(pezzi[1:] or pezzi))
        self._lista_semplice(monta, lega, 'risultati')

    def _lista_semplice(self, monta, lega, classe, orizzontale=False):
        self.lista = Gtk.ListView(model=self.scelta, factory=fabbrica(monta, lega),
                                  single_click_activate=self.finestra.clic_singolo() and not orizzontale,
                                  orientation=Gtk.Orientation.HORIZONTAL if orizzontale else Gtk.Orientation.VERTICAL)
        self.lista.add_css_class(classe)
        self.lista.connect('activate', self._apri_posto)
        scorre = self._scorre(self.lista)
        self.posto.append(scorre)
        return scorre

    # ---- colonne ----

    def _vista_colonne(self):
        self.fila = scatola()
        self.scorre_colonne = self._scorre(self.fila, vscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scorre_colonne.add_css_class('colonne')
        self.posto.append(self.scorre_colonne)
        self.dati = None
        if not isinstance(self.luogo, Gio.File):
            self._colonna(self.sorgente)
            return
        catena = m.catena(self.luogo, CASA) if self.luogo.is_native() else [self.luogo]
        for n, file in enumerate(catena):
            ultima = n == len(catena) - 1
            self._colonna(self.sorgente if ultima else elenco_di(file),
                          None if ultima else catena[n + 1])

    def _colonna(self, sorgente, segna=None):
        """segna: la cartella da mostrare scelta, senza che valga come un clic."""
        scelta = self._catena(sorgente, una=True)
        dati = {'sorgente': sorgente, 'scelta': scelta, 'apre': segna}

        def monta(_f, voce):
            icona, nome = Icona(21), testo('', 'nome', hexpand=True)
            freccia = Gtk.Image(icon_name='go-next-symbolic', pixel_size=12)
            cella = scatola(False, 8, icona, nome, freccia)
            cella.pezzi = (icona, nome, freccia)
            voce.set_child(cella)
            self._cella(voce, cella)

        def lega(_f, voce):
            info = voce.get_item()
            icona, nome, freccia = voce.get_child().pezzi
            icona.mostra(info, False)
            nome.set_text(info.get_display_name())
            nome.set_tooltip_text(info.get_display_name())
            freccia.set_visible(info.get_file_type() == m.CARTELLA)
        lista = Gtk.ListView(model=scelta, factory=fabbrica(monta, lega))
        lista.connect('activate', lambda _l, posto: self.finestra.apri([scelta.get_item(posto)])
                      if scelta.get_item(posto).get_file_type() != m.CARTELLA else None)
        scorre = Gtk.ScrolledWindow(child=lista, width_request=178, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        scorre.add_css_class('colonna')
        dati.update(lista=lista, scorre=scorre)
        self.colonne.append(dati)
        self.fila.append(scorre)

        def trova(*_):
            if segna is None or scelta.get_selected_item():
                return
            for i in range(scelta.get_n_items()):
                if m.file_di(scelta.get_item(i)).equal(segna):
                    scelta.set_selected(i)
                    lista.scroll_to(i, Gtk.ListScrollFlags.NONE, None)
                    return
        scelta.connect('items-changed', trova)
        scelta.connect('notify::selected-item', lambda *_: self._colonna_scelta(dati))

    def _colonna_scelta(self, dati):
        info = dati['scelta'].get_selected_item()
        if dati not in self.colonne or info is None:
            return
        # Scelta da noi per far vedere la strada: la colonna dopo è già quella giusta.
        if dati['apre'] and m.file_di(info).equal(dati['apre']):
            return
        dati['apre'] = m.file_di(info) if info.get_file_type() == m.CARTELLA else None
        n = self.colonne.index(dati)
        for tolta in self.colonne[n + 1:]:
            self.fila.remove(tolta['scorre'])
            lascia([tolta['sorgente']])
        del self.colonne[n + 1:]
        if self.dati:
            self.fila.remove(self.dati)
            self.dati = None
        file = m.file_di(info)
        cartella = file if info.get_file_type() == m.CARTELLA else file.get_parent()
        if isinstance(self.luogo, Gio.File) and cartella and not cartella.equal(self.luogo):
            self.indietro.append(self.luogo)
            self.avanti.clear()
            self.luogo = cartella
        if info.get_file_type() == m.CARTELLA:
            self.sorgente = elenco_di(file)
            self._colonna(self.sorgente)
            self.scelta = self.colonne[-1]['scelta']
            self.sorgente.connect('items-changed', lambda *_: self.emit('scelta'))
        else:
            self.scelta = dati['scelta']
            self.dati = self._scheda_dati(info)
            self.fila.append(self.dati)
        GLib.timeout_add(60, lambda: self._in_fondo_alle_colonne())
        self.emit('cambiata')
        self.emit('scelta')

    def _in_fondo_alle_colonne(self):
        barra = self.scorre_colonne.get_hadjustment()
        barra.set_value(barra.get_upper())

    def _scheda_dati(self, info):
        icona = Icona(89)
        icona.mostra(info, self.finestra.anteprime())
        icona.set_margin_top(34)
        dimensione = valore(info, 'dimensione')
        colonna = scatola(True, 5, icona, testo(info.get_display_name(), 'titolo-dati', margin_top=21, wrap=True, lines=3),
                          testo(f"{valore(info, 'tipo')} · {dimensione}", 'didascalia'), width_request=200)
        dati = Gtk.Grid(column_spacing=13, margin_top=13)
        for r, (nome, chiave) in enumerate(((_('Creato'), 'creazione'), (_('Modificato'), 'data'), (_('Aperto'), 'aperto'))):
            dati.attach(testo(nome, 'didascalia'), 0, r, 1, 1)
            dati.attach(testo(valore(info, chiave), 'didascalia'), 1, r, 1, 1)
        colonna.append(dati)
        colonna.add_css_class('dati')
        return colonna

    # ---- galleria ----

    def _vista_galleria(self):
        self.grande = scatola(True, hexpand=True, vexpand=True)
        self.grande.add_css_class('quadro')
        self.lato = scatola(True, 5, width_request=170)
        self.lato.add_css_class('lato')
        sopra = scatola(False, 21, self.grande, self.lato, vexpand=True)
        sopra.add_css_class('galleria')

        def monta(_f, voce):
            icona = Icona(34)
            cella = scatola(False, 0, icona)
            cella.add_css_class('mini')
            cella.icona = icona
            voce.set_child(cella)
            self._cella(voce, cella)

        def lega(_f, voce):
            voce.get_child().icona.mostra(voce.get_item(), self.finestra.anteprime())
            voce.get_child().set_tooltip_text(voce.get_item().get_display_name())
            voce.set_accessible_label(voce.get_item().get_display_name())
        striscia = self._lista_semplice(monta, lega, 'striscia', orizzontale=True)
        striscia.set_vexpand(False)
        striscia.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        self.posto.remove(striscia)
        self.posto.append(scatola(True, 0, sopra, striscia, hexpand=True))
        self.scelta.connect('selection-changed', lambda *_: self._quadro())

        def primo(*_):
            if self.scelta.get_n_items() and self.scelta.get_selection().is_empty():
                self.scelta.select_item(0, True)
        self.scelta.connect('items-changed', lambda *_: GLib.idle_add(primo))
        primo()

    def _quadro(self):
        presi = self.scelti()
        if not presi or self.vista != 'galleria':
            return
        info = presi[0]
        svuota(self.grande)
        svuota(self.lato)
        file, mime = m.file_di(info), info.get_content_type() or ''
        misure = None
        if mime.startswith('image/') and file.is_native() and info.get_size() < 60_000_000:
            foto = Gtk.Picture.new_for_file(file)
            foto.set_can_shrink(True)
            foto.set_vexpand(True)
            foto.set_alternative_text(info.get_display_name())
            self.grande.append(foto)
            figura = foto.get_paintable()
            if figura:
                misure = f'{figura.get_intrinsic_width()} × {figura.get_intrinsic_height()}'
        else:
            icona = Icona(144)
            icona.mostra(info, self.finestra.anteprime())
            icona.set_vexpand(True)
            self.grande.append(icona)
        self.lato.append(testo(info.get_display_name(), 'titolo-dati', wrap=True, lines=3))
        self.lato.append(testo(f"{valore(info, 'tipo')} · {valore(info, 'dimensione')}", 'didascalia'))
        etichette = ', '.join(self.finestra.etichette.di(file))
        for nome, scritta in ((_('Dimensioni'), misure), (_('Modificato'), valore(info, 'data')), (_('Etichette'), etichette)):
            if scritta:
                self.lato.append(testo(nome, 'didascalia', margin_top=13))
                self.lato.append(testo(scritta, 'didascalia'))

    # ---- mouse e tastiera ----

    def _destro_sfondo(self, gesto, _n, x, y):
        punto = self.corpo.compute_point(self.finestra, _punto(x, y))[1]
        self.finestra.menu_sfondo(punto.x, punto.y)

    def _spazio(self, _controllo, tasto_, _codice, stato):
        if tasto_ != Gdk.KEY_space or stato & Gtk.accelerator_get_default_mod_mask() \
                or isinstance(self.finestra.get_focus(), Gtk.Editable):
            return False
        self.finestra.anteprima()
        return True

    def _tasto(self, _controllo, tasto_, _codice, stato):
        puliti = stato & Gtk.accelerator_get_default_mod_mask()
        nome = Gdk.keyval_name(tasto_)
        maiusc, ctrl = Gdk.ModifierType.SHIFT_MASK, Gdk.ModifierType.CONTROL_MASK
        f = self.finestra
        azioni = {
            ('Delete', 0): f.cestina, ('KP_Delete', 0): f.cestina, ('Delete', maiusc): f.elimina,
            ('F2', 0): f.rinomina, ('space', 0): f.anteprima, ('BackSpace', 0): self.su,
            ('Return', ctrl): lambda: f.apri_schede(self.scelti()),
            ('Return', maiusc): lambda: f.apri_finestre(self.scelti()),
            ('c', ctrl): f.copia, ('x', ctrl): f.taglia, ('v', ctrl): f.incolla, ('a', ctrl): self.scegli_tutto,
            ('m', ctrl): f.incolla_collegamento, (_('Menu'), 0): self._menu_tastiera, ('F10', maiusc): self._menu_tastiera,
        }
        azione = azioni.get((nome, int(puliti)))
        if azione:
            azione()
            return True
        if self.vista == 'colonne' and nome in ('Left', 'Right') and not puliti:
            return self._colonna_a_lato(1 if nome == 'Right' else -1)
        lettera = Gdk.keyval_to_unicode(tasto_)
        if lettera > 32 and not (puliti & ~maiusc):
            self._salta_a(chr(lettera))
            return True
        return False

    def _menu_tastiera(self):
        presi = self.scelti()
        largo, alto = self.finestra.get_width(), self.finestra.get_height()
        if presi:
            self.finestra.menu_file(presi, largo / 2, alto / 3)
        else:
            self.finestra.menu_sfondo(largo / 2, alto / 3)

    def _colonna_a_lato(self, verso):
        fuoco = self.finestra.get_focus()
        n = next((i for i, c in enumerate(self.colonne) if fuoco and fuoco.is_ancestor(c['scorre'])), None)
        if n is None or not 0 <= n + verso < len(self.colonne):
            return True
        nuova = self.colonne[n + verso]
        if nuova['scelta'].get_n_items():
            if nuova['scelta'].get_selected() == Gtk.INVALID_LIST_POSITION:
                nuova['scelta'].set_selected(0)
            nuova['lista'].scroll_to(nuova['scelta'].get_selected(), Gtk.ListScrollFlags.FOCUS, None)
        return True

    def _salta_a(self, lettera):
        ora = GLib.get_monotonic_time()
        self.scritte = lettera if ora - self.scritte_quando > 1_000_000 else self.scritte + lettera
        self.scritte_quando = ora
        cerca = m.semplice(self.scritte)
        for i in range(self.scelta.get_n_items()):
            if m.semplice(self.info_di(self.scelta.get_item(i)).get_display_name()).startswith(cerca):
                self.scelta.select_item(i, True)
                self._mostra_posto(i)
                return

    def su(self):
        if isinstance(self.luogo, Gio.File) and (sopra := self.luogo.get_parent()):
            qui = self.luogo.get_uri()
            self.vai(sopra)
            self.scegli({qui})

    def scegli_tutto(self):
        if isinstance(self.scelta, Gtk.MultiSelection):
            self.scelta.select_all()

    def scegli_niente(self):
        if isinstance(self.scelta, Gtk.MultiSelection):
            self.scelta.unselect_all()

    def inverti(self):
        if isinstance(self.scelta, Gtk.MultiSelection):
            tutti = Gtk.Bitset.new_range(0, self.scelta.get_n_items())
            dentro = tutti.copy()
            dentro.subtract(self.scelta.get_selection())
            self.scelta.set_selection(dentro, tutti)

    def scegli_modello(self, disegno):
        import fnmatch
        presi = Gtk.Bitset.new_empty()
        for i, info in enumerate(self.tutti()):
            if fnmatch.fnmatch(info.get_display_name().casefold(), disegno.casefold()):
                presi.add(i)
        if isinstance(self.scelta, Gtk.MultiSelection):
            self.scelta.set_selection(presi, Gtk.Bitset.new_range(0, self.scelta.get_n_items()))
        return presi.get_size()


def _punto(x, y):
    from gi.repository import Graphene
    p = Graphene.Point()
    p.x, p.y = x, y
    return p


officina_ricerca = ThreadPoolExecutor(2)
