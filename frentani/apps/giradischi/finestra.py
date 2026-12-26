"""La finestra di Giradischi: 576×660, e quella piccola 360×113, ingrandite insieme al testo dell'utente."""
import math
from pathlib import Path

from gi.repository import Gdk, Gio, GLib, Graphene, Gsk, Gtk, Pango

from comune import impostazioni, in_fondo, quanto, scatola

from . import copertine, disegno, logica, volume
from .mpris import RADICE, Mpris, ora
from testi import _

QUI = Path(__file__).parent
RIPETI = {'None': (-45, _('Ripeti: no')), 'Playlist': (0, _('Ripeti: tutto')), 'Track': (45, _('Ripeti: brano'))}


def etichetta(testo, classe, **altro):
    scritta = Gtk.Label(label=testo, ellipsize=Pango.EllipsizeMode.END, **altro)
    scritta.add_css_class(classe)
    return scritta


def bottone(classe, nome, azione, icona=None, testo=None, segno=None):
    tasto = Gtk.Button(icon_name=icona) if icona else Gtk.Button(label=testo)
    if segno:
        tasto.set_child(scatola(css_classes=[segno], halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER))
    tasto.add_css_class(classe)
    if not testo:
        tasto.set_tooltip_text(nome)
    tasto.update_property([Gtk.AccessibleProperty.LABEL], [nome])
    tasto.connect('clicked', lambda *_: azione())
    return tasto


def metti(fisso, figlio, x, y, larga=None, alta=None):
    if larga:
        figlio.set_size_request(larga, alta)
    fisso.put(figlio, x, y)
    return figlio


def ingrandito(figlio, scala):
    """Tutto insieme, disegni, scritte e tocchi: dentro restano le misure di Figma."""
    fisso = Gtk.Fixed()
    fisso.put(figlio, 0, 0)
    fisso.set_child_transform(figlio, Gsk.Transform().scale(scala, scala))
    return fisso


class Finestra(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('Giradischi'), decorated=False, resizable=False)
        self.add_css_class('giradischi')
        # Con l'hinting a 8 px il Michroma perde le stanghe in alto di R, P, T, E.
        carattere = Gtk.Settings.get_default()
        carattere.set_property('gtk-font-rendering', Gtk.FontRendering.MANUAL)
        carattere.set_property('gtk-xft-hinting', 0)
        self.impostazioni = impostazioni('org.frentani.giradischi', QUI)
        self.aperto = self.velo = None
        self.spinta = 0  # Il motore del disco: 0 fermo, 1 a regime.
        # Volume in PipeWire: sorgenti che ne hanno bisogno (nome → processo) e valore da mettere.
        self.con_flusso, self.cercati, self.voluto, self.controllo = {}, set(), None, 0
        self.a_mano = None
        self.attuale = None
        self.mostrato = self.di_chi = None
        self.url = None
        self.immagine = None
        self.attesa_brano = 0
        self.battito = 0
        self.ultimo_fotogramma = None
        self.trascina_braccio = None
        # Dove sta il braccio senza oscillazione, e dove deve andare.
        self.base_braccio = self.meta_braccio = logica.BRACCIO_RIPOSO
        # Su uno schermo basso rimpicciolisce per stare fra la barra e il dock.
        # shortcut: si sceglie all'apertura; seguirla dal vivo se qualcuno cambia spesso il testo.
        alta = min((s.get_geometry().height for s in self.get_display().get_monitors()), default=1080)
        self.scala = max(.6, min(quanto(), (alta - 130) / 660))
        self.pile = Gtk.Stack(hhomogeneous=False, vhomogeneous=False)
        self.pile.add_named(self._grande(), 'grande')
        self.pile.add_named(self._piccola(), 'piccola')
        self.sopra = Gtk.Overlay(child=Gtk.WindowHandle(child=self.pile))
        self.set_child(ingrandito(self.sopra, self.scala))

        tasti = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        tasti.connect('key-pressed', self._tasto)
        self.add_controller(tasti)
        self.impostazioni.connect('changed', lambda *_: self.aggiorna())
        self.connect('notify::suspended', lambda *_: self._muovi())
        self.connect('map', lambda *_: self._muovi())

        self.mpris = Mpris(self.aggiorna)
        self.orologio = GLib.timeout_add(500, self._passa)
        self.aggiorna()

    # ---- costruzione ----

    def _grande(self):
        fisso = Gtk.Fixed()
        fisso.set_size_request(576, 660)
        self.fondo = Gtk.DrawingArea()
        self.fondo.set_draw_func(lambda _a, cr, *_: disegno.piano(cr, not self.attuale))
        metti(fisso, self.fondo, 0, 0, 576, 660)
        self.disco = disegno.Disco()
        cx, cy = disegno.CENTRO
        metti(fisso, self.disco, cx - disegno.RAGGIO_COPERTINA, cy - disegno.RAGGIO_COPERTINA)
        clic = Gtk.GestureClick()
        clic.connect('released', lambda *_: self.comando('PlayPause'))
        self.disco.add_controller(clic)

        self.braccio = disegno.Braccio()
        metti(fisso, self.braccio, 0, 0, 576, 660)
        trascina = Gtk.GestureDrag()
        trascina.connect('drag-begin', self._prendi_braccio)
        trascina.connect('drag-update', self._muovi_braccio)
        trascina.connect('drag-end', self._lascia_braccio)
        self.braccio.add_controller(trascina)

        self.casuale = disegno.Manopola(44, _('Casuale'), self._cambia_casuale)
        self.casuale.spia = False
        metti(fisso, self.casuale, 38, 62)
        self.volume = disegno.Manopola(52, _('Volume'))
        metti(fisso, self.volume, 449, 66)
        self.ripeti = disegno.Manopola(28, _('Ripeti'), self._cambia_ripeti)
        metti(fisso, self.ripeti, 516, 156)
        rotella = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        rotella.connect('scroll', lambda _c, _x, y: self._alza(-0.05 * y) or True)
        self.volume.add_controller(rotella)
        giro = Gtk.GestureDrag()
        giro.connect('drag-begin', lambda *_: setattr(self, 'volume_iniziale',
                                                      self.attuale and self.attuale.volume))
        giro.connect('drag-update', lambda _g, x, y: self.volume_iniziale is not None and
                     self._volume(self.volume_iniziale + (x - y) / 150))
        self.volume.add_controller(giro)
        self.scritte = {}
        for nome, x, y, larga in (('CASUALE', 30, 112, 60), ('VOLUME', 445, 53, 60),
                                  ('RIPETI', 500, 188, 60)):
            self.scritte[nome] = metti(fisso, etichetta(nome, 'scritta'), x, y, larga, 12)

        self.indietro = bottone('tasto', _('Brano precedente'), lambda: self.comando('Previous'),
                                'media-skip-backward-symbolic')
        self.pausa = bottone('tasto', _('Riproduci o pausa'), lambda: self.comando('PlayPause'),
                             'media-playback-start-symbolic')
        self.avanti = bottone('tasto', _('Brano successivo'), lambda: self.comando('Next'),
                              'media-skip-forward-symbolic')
        metti(fisso, self.indietro, 37, 484, 89, 36)
        metti(fisso, self.pausa, 134, 484, 144, 36)
        metti(fisso, self.avanti, 286, 484, 89, 36)
        sorgente = bottone('tasto', _('Scegli la sorgente'), self._elenco, testo='SORGENTE')
        sorgente.add_css_class('sorgente')
        self.tasto_sorgente = metti(fisso, sorgente, 419, 484, 120, 36)

        menu = bottone('tondo', _('Menu'), self._menu, 'open-menu-symbolic')
        self.tasto_menu = metti(fisso, menu, 15, 8, 30, 30)
        metti(fisso, bottone('tondo', _('Finestra piccola'), self.rimpicciolisci, segno='segno-piccola'), 493, 8, 30, 30)
        metti(fisso, bottone('chiudi-finestra', _('Chiudi'), self.close, 'window-close-symbolic'), 531, 8, 30, 30)
        self.nome = bottone('nome', _('Apri l’app'), self._alza_app, testo='')
        metti(fisso, self.nome, 188, 8, 200, 30)

        self.titolo = etichetta('', 'titolo', justify=Gtk.Justification.CENTER)
        self.titolo.set_wrap(True)
        self.titolo.set_lines(2)
        self.titolo.set_max_width_chars(1)
        self.artista = etichetta('', 'artista', max_width_chars=1)
        # Uno sotto l'altro: con un titolo di due righe l'artista scende.
        metti(fisso, scatola(True, 2, self.titolo, self.artista, valign=Gtk.Align.CENTER), 24, 550, 528, 66)
        self.trascorso = metti(fisso, etichetta('', 'piccolo', xalign=1), 14, 620, 60, 14)
        self.totale = metti(fisso, etichetta('', 'piccolo', xalign=0), 504, 620, 60, 14)
        self.barra = Gtk.Scale(adjustment=Gtk.Adjustment(upper=1, step_increment=5, page_increment=30),
                               draw_value=False)
        self.barra.add_css_class('posizione')
        self.barra.connect('change-value', self._cerca)
        metti(fisso, self.barra, 80, 618, 416, 18)
        self.carica = Gtk.ProgressBar(pulse_step=.12)
        metti(fisso, self.carica, 80, 625, 416, 4)
        self.diretta = metti(fisso, etichetta('IN DIRETTA', 'scritta'), 238, 618, 100, 18)
        self.diretta.add_css_class('diretta')
        return fisso

    def _piccola(self):
        fisso = Gtk.Fixed()
        fisso.set_size_request(360, 113)
        self.piatto = Gtk.DrawingArea()
        self.piatto.set_draw_func(lambda _a, cr, *_: disegno.piano_piccolo(cr, not self.attuale))
        metti(fisso, self.piatto, 8, 8, 105, 97)
        self.disco_piccolo = disegno.Disco()
        ridotto = Gtk.Fixed(overflow=Gtk.Overflow.HIDDEN)
        ridotto.put(self.disco_piccolo, 0, 0)
        scala = 54 / (2 * disegno.RAGGIO_COPERTINA)
        ridotto.set_child_transform(self.disco_piccolo, Gsk.Transform().translate(
            Graphene.Point().init(19, 21)).scale(scala, scala))
        metti(fisso, ridotto, 8, 8, 105, 97)
        self.braccio_piccolo = Gtk.DrawingArea()
        self.braccio_piccolo.set_draw_func(lambda _a, cr, *_: disegno.braccio_piccolo(cr, self.braccio.gradi))
        metti(fisso, self.braccio_piccolo, 8, 8, 105, 97)
        self.titolo_piccolo = metti(fisso, etichetta('', 'titolo-piccolo', xalign=0, max_width_chars=1),
                                    126, 13, 160, 18)
        self.artista_piccolo = metti(fisso, etichetta('', 'piccolo', xalign=0, max_width_chars=1),
                                     126, 34, 160, 16)
        metti(fisso, bottone('tondo', _('Ingrandisci'), self.ingrandisci, segno='segno-grande'),
              296, 8, 26, 26)
        metti(fisso, bottone('chiudi-finestra', _('Chiudi'), self.close, 'window-close-symbolic'), 326, 8, 26, 26)
        self.tasti_piccoli = []
        for x, larga, nome, metodo, icona in (
                (126, 55, _('Brano precedente'), 'Previous', 'media-skip-backward-symbolic'),
                (189, 89, _('Riproduci o pausa'), 'PlayPause', 'media-playback-start-symbolic'),
                (286, 55, _('Brano successivo'), 'Next', 'media-skip-forward-symbolic')):
            tasto = bottone('tasto', nome, lambda m=metodo: self.comando(m), icona)
            self.tasti_piccoli.append(metti(fisso, tasto, x, 66, larga, 34))
        return fisso

    def rimpicciolisci(self):
        self.add_css_class('piccola')
        self.pile.set_visible_child_name('piccola')
        self.set_title(_('Giradischi piccolo'))
        self.set_default_size(round(360 * self.scala), round(113 * self.scala))

    def ingrandisci(self):
        self.remove_css_class('piccola')
        self.pile.set_visible_child_name('grande')
        self.set_title(_('Giradischi'))
        self.set_default_size(round(576 * self.scala), round(660 * self.scala))

    # ---- riquadri ----

    def _riquadro(self, sopra, figli, lato=Gtk.PositionType.BOTTOM):
        scorre = Gtk.ScrolledWindow(child=scatola(True, 0, *figli), propagate_natural_height=True, max_content_height=330,
                                    hscrollbar_policy=Gtk.PolicyType.NEVER)
        riquadro = Gtk.Popover(child=ingrandito(scorre, self.scala), has_arrow=False, position=lato,
                               halign=Gtk.Align.START if lato == Gtk.PositionType.BOTTOM else Gtk.Align.END)
        riquadro.add_css_class('giradischi')
        # Figlio della finestra: dentro un pulsante ne prenderebbe lo stile.
        riquadro.set_parent(self)
        dentro = scorre.get_child()
        scorre.set_size_request(max(217, dentro.measure(Gtk.Orientation.HORIZONTAL, -1)[1]),
                                min(330, dentro.measure(Gtk.Orientation.VERTICAL, -1)[1]))
        r = sopra.compute_bounds(self)[1]
        punto = Gdk.Rectangle()
        punto.x, punto.y, punto.width, punto.height = (int(v) for v in (r.origin.x, r.origin.y, r.size.width, r.size.height))
        riquadro.set_pointing_to(punto)
        riquadro.connect('closed', lambda r: GLib.idle_add(r.unparent) and None)
        riquadro.popup()
        return riquadro

    def _voce(self, testo, azione, dentro=None, scelta=False):
        def fai():
            self.aperto.popdown()
            azione()
        tasto = bottone('voce', testo, fai, testo=testo)
        if scelta:
            tasto.add_css_class('scelta')
            tasto.update_state([Gtk.AccessibleState.CHECKED], [1])
        if dentro:
            tasto.set_child(dentro)
        else:
            tasto.get_child().set_xalign(0)
        return tasto

    def _menu(self):
        esci = scatola(False, 13, etichetta(_('Esci'), 'voce-nome', xalign=0, hexpand=True), etichetta('Ctrl+Q', 'piccolo'))
        self.aperto = self._riquadro(self.tasto_menu, [
            self._voce(_('Preferenze'), self._preferenze),
            self._voce(_('Scorciatoie da tastiera'), self._scorciatoie),
            self._voce(_('Informazioni'), self._informazioni), Gtk.Separator(),
            self._voce(_('Esci'), self.get_application().quit, esci)])

    def _elenco(self):
        def scegli(nome):
            self.a_mano = nome
            self.aggiorna()
        voci = []
        for s in self.mpris.sorgenti.values():
            scelta = s is self.attuale
            due = scatola(True, 0, etichetta(s.app, 'voce-nome', xalign=0), etichetta(s.titolo, 'piccolo', xalign=0),
                          hexpand=True)
            riga = scatola(False, 8, due)
            if scelta:
                riga.append(scatola(css_classes=['punto'], valign=Gtk.Align.CENTER))
            voci.append(self._voce(f'{s.app}: {s.titolo}', lambda n=s.nome: scegli(n), riga, scelta))
        self.aperto = self._riquadro(self.tasto_sorgente, [
            etichetta('SORGENTE', 'capo', xalign=0),
            *(voci or [etichetta(_('Nessuna riproduzione'), 'voce-nome', xalign=0, css_classes=['voce-nome', 'niente'])])],
            Gtk.PositionType.TOP)

    # ---- finestre in metallo ----

    def _metallo(self, titolo, alta, *corpo):
        """Una finestra 420 dentro Giradischi, con il velo sotto. Si chiude con Esc, ✕ o un clic fuori."""
        chiudi = bottone('tondo', _('Chiudi'), self.chiudi_velo, 'window-close-symbolic')
        testata = Gtk.CenterBox(end_widget=chiudi)
        if titolo:
            testata.set_center_widget(etichetta(titolo, 'voce-nome'))
        pannello = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                           accessible_role=Gtk.AccessibleRole.DIALOG)
        pannello.update_property([Gtk.AccessibleProperty.LABEL], [titolo or _('Informazioni')])
        pannello.add_css_class('metallo')
        pannello.set_size_request(420, alta)
        for pezzo in (testata, *corpo):
            pannello.append(pezzo)
        velo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        velo.add_css_class('velo')
        pannello.set_vexpand(True)
        velo.append(pannello)
        clic = Gtk.GestureClick()

        def fuori(_gesto, _n, x, y):
            if not pannello.compute_bounds(velo)[1].contains_point(Graphene.Point().init(x, y)):
                self.chiudi_velo()
        clic.connect('released', fuori)
        velo.add_controller(clic)
        # Sotto il velo la tastiera non arriva.
        self.fuoco_prima = self.get_focus()
        self.pile.set_can_focus(False)
        self.velo = velo
        self.sopra.add_overlay(velo)
        chiudi.grab_focus()

    def chiudi_velo(self):
        if self.velo:
            self.sopra.remove_overlay(self.velo)
            self.velo = None
            self.pile.set_can_focus(True)
            (self.fuoco_prima or self.tasto_menu).grab_focus()

    @staticmethod
    def _righe(*righe):
        """(nome, sotto, widget…) su fondo nero."""
        gruppo = scatola(True)
        gruppo.add_css_class('gruppo')
        for n, (nome, sotto, *pezzi) in enumerate(righe):
            if n:
                gruppo.append(Gtk.Separator())
            scritte = scatola(True, 2, etichetta(nome, 'voce-nome', xalign=0), hexpand=True, valign=Gtk.Align.CENTER)
            if sotto:
                scritte.append(etichetta(sotto, 'piccolo', xalign=0))
            riga = scatola(False, 8, scritte, *pezzi)
            riga.add_css_class('riga')
            gruppo.append(riga)
        return gruppo

    def _preferenze(self):
        def levetta(chiave, nome):
            leva = Gtk.Switch(valign=Gtk.Align.CENTER)
            leva.update_property([Gtk.AccessibleProperty.LABEL], [nome])
            self.impostazioni.bind(chiave, leva, 'active', Gio.SettingsBindFlags.DEFAULT)
            return leva
        lento, svelto = Gtk.ToggleButton(label=_('33 GIRI')), Gtk.ToggleButton(label=_('45 GIRI'))
        svelto.set_group(lento)
        (svelto if self.impostazioni.get_int('giri') == 45 else lento).set_active(True)
        svelto.connect('toggled', lambda b: self.impostazioni.set_int('giri', 45 if b.get_active() else 33))
        giri = scatola(False, 0, lento, svelto, valign=Gtk.Align.CENTER)
        giri.add_css_class('giri')
        self._metallo(_('Preferenze'), 310, etichetta(_('Disco'), 'capitolo', xalign=0), self._righe(
            (_('Disco rotante'), _('Gira mentre la musica suona'), levetta('disco-rotante', _('Disco rotante'))),
            (_('Velocità'), _('Cambia l’aspetto, non la musica'), giri)), etichetta(_('Sorgente'), 'capitolo', xalign=0), self._righe(
            (_('Segui la sorgente attiva'), _('Passa all’app che sta suonando'), levetta('segui-attiva', _('Segui la sorgente attiva')))))

    def _scorciatoie(self):
        def tasti(*nomi):
            return [etichetta(n, 'cappuccio', valign=Gtk.Align.CENTER) for n in nomi]
        self._metallo(_('Scorciatoie da tastiera'), 371, self._righe(
            (_('Riproduci o pausa'), '', *tasti(_('Spazio'))), (_('Brano precedente'), '', *tasti('←')),
            (_('Brano successivo'), '', *tasti('→')), (_('Alza il volume'), '', *tasti('↑')),
            (_('Abbassa il volume'), '', *tasti('↓')), (_('Chiudi la finestra'), '', *tasti(_('Ctrl'), 'W')),
            (_('Esci'), '', *tasti(_('Ctrl'), 'Q'))))

    def _informazioni(self):
        self._metallo('', 233, etichetta(_('Giradischi'), 'grande'), Gtk.Label(
            label=_('Comanda la musica e i video in riproduzione su questo computer.'), wrap=True, max_width_chars=44,
            justify=Gtk.Justification.CENTER, css_classes=['voce-nome', 'presenta']),
            etichetta('PROTOTIPO · DESKTOP FRENTANI', 'capo', css_classes=['capo', 'firma']))

    # ---- comandi ----

    def comando(self, metodo):
        s = self.attuale
        if not s:
            return
        ammesso = {'PlayPause': s.puo_pausa, 'Previous': s.puo_precedente, 'Next': s.puo_successivo}
        if ammesso[metodo]:
            self.mpris.comando(s.nome, metodo)

    def _alza_app(self):
        if self.attuale and self.attuale.puo_alzare:
            self.mpris.comando(self.attuale.nome, 'Raise', interfaccia=RADICE)

    def _cambia_casuale(self):
        s = self.attuale
        if s and s.casuale is not None:
            self.mpris.imposta(s.nome, 'Shuffle', GLib.Variant('b', not s.casuale))

    def _cambia_ripeti(self):
        s = self.attuale
        if s and s.ripeti in RIPETI:
            ordine = list(RIPETI)
            nuovo = ordine[(ordine.index(s.ripeti) + 1) % 3]
            self.mpris.imposta(s.nome, 'LoopStatus', GLib.Variant('s', nuovo))

    def _volume(self, valore):
        s = self.attuale
        if not s or s.volume is None:
            return
        valore = min(max(valore, 0.0), 1.0)
        if s.nome in self.con_flusso:
            s.volume = valore
            self.aggiorna()
            self._volume_flusso(s, valore)
            return
        prima = s.volume
        self.mpris.imposta(s.nome, _('Volume'), GLib.Variant('d', valore))
        if self.controllo:
            GLib.source_remove(self.controllo)

        def controlla():
            self.controllo = 0
            self.mpris.leggi(s.nome, _('Volume'), lambda letto: self._sordo(s, valore) if abs(letto - valore) > .02 and
                             abs(letto - prima) < .001 else None)
        # Alcuni browser accettano il comando e non fanno niente.
        self.controllo = GLib.timeout_add(300, controlla)

    def _sordo(self, s, valore):
        def pronto(pid):
            self.con_flusso[s.nome] = pid
            if s is self.attuale:
                self._volume(valore)
        self.mpris.processo(s.nome, pronto)

    def _volume_flusso(self, s, valore):
        """Girando la manopola arrivano molti valori: ne parte uno alla volta, poi l'ultimo."""
        fermo, self.voluto = self.voluto is None, (s, valore)
        if not fermo:
            return

        def fatto(messo):
            ultimo = self.voluto
            self.voluto = None
            if ultimo != (s, valore):
                self._volume_flusso(*ultimo)
            elif messo is None:
                self._cerca_flusso(s)
        in_fondo(lambda: volume.metti(self.con_flusso[s.nome], s.app, valore), fatto)

    def _cerca_flusso(self, s):
        """MPRIS non dice il volume: lo si legge da quello che l'app sta suonando."""
        def pronto(pid):
            def trovato(flusso):
                if flusso:
                    self.con_flusso[s.nome] = pid
                s.volume = flusso[1] if flusso else None
                self.aggiorna()
            in_fondo(lambda: volume.flusso(pid, s.app), trovato)
        self.mpris.processo(s.nome, pronto)

    def _alza(self, quanto):
        if self.attuale and self.attuale.volume is not None:
            self._volume(self.attuale.volume + quanto)

    def _cerca(self, _barra, _tipo, valore):
        if self.attuale:
            self.mpris.vai(self.attuale, valore)
        return False

    def _prendi_braccio(self, gesto, x, y):
        s = self.attuale
        if not (s and s.puo_cercare and not s.diretta):
            gesto.set_state(Gtk.EventSequenceState.DENIED)
            return
        gesto.set_state(Gtk.EventSequenceState.CLAIMED)
        # Si muove di quanto si muove la mano: afferrarlo di lato non lo sposta.
        self.trascina_braccio = (x, y, self._gradi(x, y) - self.braccio.gradi)

    @staticmethod
    def _gradi(x, y):
        px, py = disegno.PERNO
        return math.degrees(math.atan2(px - x, y - py))

    def _muovi_braccio(self, _gesto, dx, dy):
        if not self.trascina_braccio:
            return
        x, y, scarto = self.trascina_braccio
        self.braccio.gradi = min(max(self._gradi(x + dx, y + dy) - scarto, 0), logica.BRACCIO_FINE)
        self.braccio.queue_draw()
        frazione = (self.braccio.gradi - logica.BRACCIO_INIZIO) / (
            logica.BRACCIO_FINE - logica.BRACCIO_INIZIO)
        self.trascorso.set_label(logica.tempo(max(frazione, 0) * self.attuale.durata))

    def _lascia_braccio(self, *_):
        if not self.trascina_braccio:
            return
        self.trascina_braccio = None
        self.base_braccio = self.braccio.gradi
        s = self.attuale
        if s and self.braccio.gradi < logica.BRACCIO_INIZIO - 4:
            self.mpris.comando(s.nome, 'Pause')
        elif s:
            frazione = (self.braccio.gradi - logica.BRACCIO_INIZIO) / (
                logica.BRACCIO_FINE - logica.BRACCIO_INIZIO)
            self.mpris.vai(s, frazione * s.durata)
        self._passa()

    def _tasto(self, _controllo, tasto, _codice, stato):
        if self.aperto and self.aperto.get_mapped():
            return False  # La tastiera è del menu.
        if self.velo and tasto == Gdk.KEY_Escape:
            self.chiudi_velo()
            return True
        if stato & Gdk.ModifierType.CONTROL_MASK:
            if tasto == Gdk.KEY_q:
                self.get_application().quit()
            elif tasto == Gdk.KEY_w:
                self.close()
            else:
                return False
            return True
        if self.velo:
            return False
        azioni = {Gdk.KEY_space: lambda: self.comando('PlayPause'),
                  Gdk.KEY_Left: lambda: self.comando('Previous'),
                  Gdk.KEY_Right: lambda: self.comando('Next'),
                  Gdk.KEY_Up: lambda: self._alza(0.05),
                  Gdk.KEY_Down: lambda: self._alza(-0.05)}
        # Sulla barra le frecce spostano il brano.
        if tasto not in azioni or (self.barra.has_focus() and tasto != Gdk.KEY_space):
            return False
        azioni[tasto]()
        return True

    # ---- stato ----

    def aggiorna(self):
        if not self.impostazioni.get_boolean('segui-attiva') and not self.a_mano and self.attuale:
            self.a_mano = self.attuale.nome
        s = logica.scegli(list(self.mpris.sorgenti.values()), self.a_mano, ora())
        if self.a_mano and self.a_mano not in self.mpris.sorgenti:
            self.a_mano = None
        self.attuale = s
        suona = bool(s and s.stato == 'Playing')
        caricamento = bool(s and s.stato != 'Stopped' and not s.titolo)

        self.nome.set_label(s.app if s else _('Nessuna sorgente'))
        self.nome.set_sensitive(bool(s and s.puo_alzare))
        icona = f'media-playback-{"pause" if suona else "start"}-symbolic'
        for tasto, piccolo, ammesso in (
                (self.indietro, self.tasti_piccoli[0], bool(s and s.puo_precedente)),
                (self.pausa, self.tasti_piccoli[1], bool(s and s.puo_pausa and not caricamento)),
                (self.avanti, self.tasti_piccoli[2], bool(s and s.puo_successivo))):
            tasto.set_sensitive(ammesso)
            piccolo.set_sensitive(ammesso)
        self.pausa.set_icon_name(icona)
        self.tasti_piccoli[1].set_icon_name(icona)

        if s and s.volume is None and suona and (s.nome, s.partita) not in self.cercati:
            self.cercati.add((s.nome, s.partita))
            self._cerca_flusso(s)
        for pezzo in (self.fondo, self.piatto):
            pezzo.queue_draw()
        for pezzo in (self.disco, self.disco_piccolo):
            pezzo.set_visible(bool(s))
        (self.remove_css_class if s else self.add_css_class)('vuoto')

        self.casuale.set_visible(not s or s.casuale is not None)
        self.scritte['CASUALE'].set_visible(self.casuale.get_visible())
        self.casuale.spia = bool(s and s.casuale)
        self.casuale.queue_draw()
        for manopola in (self.casuale, self.ripeti):
            manopola.set_sensitive(bool(s))
        self.ripeti.set_visible(not s or s.ripeti in RIPETI)
        self.scritte['RIPETI'].set_visible(self.ripeti.get_visible())
        if s and self.ripeti.get_visible():
            self.ripeti.angolo, nome = RIPETI[s.ripeti]
            self.ripeti.set_tooltip_text(nome)
            self.ripeti.queue_draw()
        volume = s.volume if s else None
        self.volume.set_sensitive(volume is not None)
        # Senza un volume da mostrare l'indice sta in mezzo, come in Figma.
        self.volume.angolo = -135 + 270 * min(.5 if volume is None else volume, 1)
        self.volume.queue_draw()

        if not s:
            self._scrivi((_('Nessuna riproduzione'), _('Avvia un brano o un video: comparirà qui'), '', ''))
        elif caricamento:
            self._scrivi((_('Caricamento…'), _('Attendi un momento'), '', ''))
        else:
            sotto = logica.sottotitolo(s.artista, s.album or (_('in onda') if s.diretta and s.titolo else ''))
            self._scrivi((s.titolo or s.app, sotto or (_('Artista sconosciuto') if s.titolo else ''), s.copertina, s.album))
        self._passa()
        self._muovi()

    def _scrivi(self, dati):
        """Alcune app mandano i dati a pezzi: titolo e copertina aspettano 800 ms."""
        if dati == self.mostrato:
            return
        if self.attesa_brano:
            GLib.source_remove(self.attesa_brano)
            self.attesa_brano = 0

        def fai():
            self.attesa_brano = 0
            self.mostrato = dati
            titolo, sotto, url, album = dati
            largo = self.titolo.create_pango_layout(titolo)
            self.titolo.remove_css_class('lungo')
            if largo.get_pixel_size()[0] > 528:
                self.titolo.add_css_class('lungo')
            for scritta in (self.titolo, self.titolo_piccolo):
                scritta.set_label(titolo)
                scritta.set_tooltip_text(titolo)
            for scritta in (self.artista, self.artista_piccolo):
                scritta.set_label(sotto)
            self.url = url
            copertine.carica(url, lambda u, i, a=album: self._copertina(u, i, a))
            return GLib.SOURCE_REMOVE

        # Un'altra sorgente si mostra subito: l'attesa serve solo ai dati a pezzi della stessa.
        di_chi, self.di_chi = self.di_chi, self.attuale and self.attuale.nome
        if self.mostrato is None or di_chi != self.di_chi or self.mostrato[0] == _('Caricamento…'):
            fai()
        else:
            self.attesa_brano = GLib.timeout_add(800, fai)

    def _copertina(self, url, immagine, album):
        if url == self.url:
            self.disco.copertina(immagine, album)
            self.disco_piccolo.copertina(immagine, album)

    def _passa(self):
        """Tempi, barra e braccio."""
        s = self.attuale
        diretta = bool(s and s.diretta and s.titolo)
        carica = bool(s and s.stato != 'Stopped' and not s.titolo)
        self.barra.set_visible(not diretta and not carica)
        self.carica.set_visible(carica)
        if carica:
            self.carica.pulse()
        for parte in (self.trascorso, self.totale):
            parte.set_visible(bool(s) and not diretta)
        self.diretta.set_visible(diretta)
        frazione = None
        if s and not s.diretta:
            posizione = s.adesso(ora())
            frazione = posizione / s.durata
            self.barra.get_adjustment().set_upper(s.durata)
            self.barra.set_value(posizione)
            self.trascorso.set_label(logica.tempo(posizione))
            self.totale.set_label(logica.tempo(s.durata))
        else:
            self.barra.set_value(0)
            self.trascorso.set_label(logica.tempo(None))
            self.totale.set_label(logica.tempo(None))
        self.barra.set_sensitive(bool(s and s.puo_cercare and not s.diretta))
        if not self.trascina_braccio:
            gradi = logica.braccio(0.5 if diretta else frazione)
            alzato = bool(s and s.stato != 'Playing')
            self.meta_braccio = gradi
            if alzato != self.braccio.alzato:
                self.braccio.alzato = alzato
                self.braccio.queue_draw()
            if not self._animato():
                self.base_braccio = gradi
                self._posa_braccio(gradi)
            self._muovi()
        return GLib.SOURCE_CONTINUE

    def _posa_braccio(self, gradi):
        if gradi != self.braccio.gradi:
            self.braccio.gradi = gradi
            self.braccio.queue_draw()
            self.braccio_piccolo.queue_draw()

    def _animato(self):
        return not self.is_suspended() and \
            Gtk.Settings.get_default().get_property('gtk-enable-animations')

    def _deve_girare(self):
        return bool(self.attuale and self.attuale.stato == 'Playing' and self._animato()
                    and self.impostazioni.get_boolean('disco-rotante'))

    def _muovi(self):
        """L'orologio dei fotogrammi resta acceso solo mentre si muove qualcosa."""
        serve = self._deve_girare() or (self.spinta and self._animato()) or (self._animato() and not self.trascina_braccio
                                        and self.base_braccio != self.meta_braccio)
        if serve and not self.battito:
            self.ultimo_fotogramma = None
            self.battito = self.add_tick_callback(self._fotogramma)
        elif not serve and self.battito:
            self.remove_tick_callback(self.battito)
            self.battito = 0

    def _fotogramma(self, _finestra, orologio):
        adesso = orologio.get_frame_time() / 1e6
        if self.ultimo_fotogramma is not None:
            passati = adesso - self.ultimo_fotogramma
            gira = self._deve_girare()
            self.spinta = logica.avvia(self.spinta, gira, passati)
            if self.spinta:
                giri = 45 if self.impostazioni.get_int('giri') == 45 else 33
                for disco in (self.disco, self.disco_piccolo):
                    disco.angolo = logica.gira(disco.angolo, passati * self.spinta, giri)
                    disco.queue_draw()
            if self.trascina_braccio:
                self.base_braccio = self.braccio.gradi
            else:
                self.base_braccio = logica.insegui(self.base_braccio, self.meta_braccio, passati)
                sul_disco = gira and self.base_braccio >= logica.BRACCIO_INIZIO
                self._posa_braccio(self.base_braccio
                                   + (logica.oscilla(self.disco.angolo) if sul_disco else 0))
            if not gira and not self.spinta and self.base_braccio == self.meta_braccio:
                self.battito = 0
                return GLib.SOURCE_REMOVE
        self.ultimo_fotogramma = adesso
        return GLib.SOURCE_CONTINUE
