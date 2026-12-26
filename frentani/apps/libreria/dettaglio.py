"""Il gioco viene davanti: la scatola vola dal suo posto girandosi e si ferma a cavallo di una pagina
chiara, dove stanno le info; poi tutto resta fermo."""
import time

from gi.repository import Adw, GLib, Graphene, Gsk, Gtk, Pango

from comune import scatola, tasto, testo

from . import disco
from .disposizione import VISTA, assi
from .scaffale import BARRA, arrotondato, colore, disegna_copertina, disegna_scatola, rettangolo
from .sorgenti import NOMI
from testi import _

DAVANTI = (760, 595.7, 820, .12, 0, 0, 24, -4)      # centro, altezza, quanto si vede da sopra, angoli: si vede anche la costa
VOLO = 700
TESTI, LARGHI = 406, 610     # quanto a destra della custodia cominciano le info, e quanto sono larghe


def quando(secondi, ora=None):
    if not secondi:
        return 'mai'
    oggi = GLib.DateTime.new_from_unix_local(int(ora or time.time()))
    allora = GLib.DateTime.new_from_unix_local(int(secondi))
    giorni = GLib.Date.new_dmy(oggi.get_day_of_month(), GLib.DateMonth(oggi.get_month()), oggi.get_year()).get_julian() \
        - GLib.Date.new_dmy(allora.get_day_of_month(), GLib.DateMonth(allora.get_month()), allora.get_year()).get_julian()
    if giorni < 1:
        return 'oggi'
    if giorni < 14:
        return 'ieri' if giorni == 1 else _('{} giorni fa').format(giorni)
    if giorni < 60:
        return _('{} settimane fa').format(giorni // 7)
    return _('{} mesi fa').format(giorni // 30) if giorni < 730 else _('{} anni fa').format(giorni // 365)


def durata(minuti):
    return f'{minuti} min' if minuti < 60 else f'{round(minuti / 60)} h'


def da_quanto(secondi):
    minuti = int(secondi // 60)
    if minuti < 1:
        return _('In esecuzione da poco')
    if minuti < 60:
        return _('In esecuzione da 1 minuto') if minuti == 1 else _('In esecuzione da {} minuti').format(minuti)
    ore = minuti // 60
    return _('In esecuzione da 1 ora') if ore == 1 else _('In esecuzione da {} ore').format(ore)


class Dettaglio(Gtk.Widget):
    __gtype_name__ = 'FrentaniDettaglio'

    def __init__(self, scaffale, gioca, altro, chiuso):
        super().__init__(visible=False, focusable=True, accessible_role=Gtk.AccessibleRole.GROUP)
        self.scaffale, self.chiuso = scaffale, chiuso
        self.gioco, self.pezzo, self.file, self.t, self.vola = None, None, '', 0.0, True
        self.lancio, self.parte, self.in_attesa = None, None, False   # millisecondi del disco che parte
        self.titolo = testo('', 'titolo-gioco', wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=3,
                            accessible_role=Gtk.AccessibleRole.HEADING)
        self.riga = testo('', 'riga-gioco', wrap=True)
        self.frase = testo('', wrap=True, lines=6, wrap_mode=Pango.WrapMode.WORD_CHAR)
        self.riquadro = scatola(True, 0, self.frase, margin_top=34, margin_bottom=34)
        self.schede = {}
        fila = scatola(False, 21)
        fila.set_homogeneous(True)
        fila.add_css_class('dati')
        for nome in (_('Ore giocate'), _('Ultima partita'), _('Spazio su disco')):
            valore = self.schede[nome] = testo('', 'dato')
            fila.append(scatola(True, 4, testo(nome, 'secondario'), valore))
        self.b_gioca = tasto(_('Gioca'), None, gioca, 'gioca', width_request=240, hexpand=True)
        self.b_altro = tasto(_('Altro…'), None, lambda: altro(self.b_altro), 'a-parole')
        self.b_posto = tasto(_('Rimetti a posto'), None, self.chiudi, 'a-parole')
        self.nota = testo('', 'riga-gioco', 'nota-gioco', wrap=True, visible=False, margin_top=21)
        dentro = scatola(True, 0, self.titolo, self.riga, self.riquadro, fila,
                         scatola(False, 13, self.b_gioca, self.b_altro, self.b_posto, margin_top=55), self.nota,
                         margin_start=5, margin_end=5, margin_top=21, margin_bottom=34, valign=Gtk.Align.CENTER)
        self.info = Gtk.ScrolledWindow(child=dentro, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.info.add_css_class('davanti')
        self.info.set_parent(self)
        clic = Gtk.GestureClick()
        # Un clic sulle info non rimette a posto il gioco. Si guarda dove cade: un gesto che
        # «prende» il clic sulle info lo toglierebbe anche ai loro pulsanti.
        def fuori(_gesto, _n, x, y):
            # Si rimette a posto dal buio e dalla custodia: la pagina non chiude.
            cx, _y, scala = self._davanti()
            if x < cx + self.pezzo.posto.misure[0] * DAVANTI[2] / self.pezzo.posto.misure[1] * scala / 2:
                sotto = self.pick(x, y, Gtk.PickFlags.DEFAULT)
                if not (sotto and (sotto == dentro or sotto.is_ancestor(dentro))):
                    self.chiudi()

        clic.connect('released', fuori)
        self.add_controller(clic)
        self.moto = None
        self.connect('destroy', lambda *_: self.info.unparent())

    # ---- movimento ----

    def _anima(self, fine):
        if self.moto:
            self.moto.pause()
        self.vola = self.get_settings().get_property('gtk-enable-animations')
        meta = Adw.CallbackAnimationTarget.new(self._passo)
        # Interrotta a metà, riparte da dov'è.
        self.moto = Adw.TimedAnimation.new(self, self.t, fine, VOLO if self.vola else 150, meta)
        self.moto.set_easing(Adw.Easing.EASE_OUT_CUBIC if self.vola else Adw.Easing.LINEAR)
        # Con le animazioni spente resta una dissolvenza: niente si muove.
        self.moto.set_follow_enable_animations_setting(False)
        self.moto.connect('done', self._arrivato)
        self.moto.play()

    def _passo(self, t):
        self.t = t
        self.info.set_opacity(max(0, (t - .6) / .4) if self.vola else t)
        self.queue_draw()

    def _arrivato(self, *_):
        if self.t > .99 and self.in_attesa:
            self.lancia()
        if self.t < .01:
            pezzo, self.pezzo, self.gioco = self.pezzo, None, None
            self.set_visible(False)
            self.scaffale.fuori = None
            self.scaffale.aggiorna()
            self.chiuso(pezzo)

    @property
    def aperto(self):
        return self.pezzo is not None

    def apri(self, pezzo, file):
        self.pezzo, self.gioco, self.file = pezzo, pezzo.gioco, file
        self.scaffale.fuori = pezzo.posto.id
        self.scaffale.aggiorna()
        self.set_visible(True)
        self.info.set_opacity(0)
        self.info.get_vadjustment().set_value(0)
        self._anima(1)
        self.b_gioca.grab_focus()

    def chiudi(self):
        if self.pezzo:
            self.ferma_lancio()
            self._anima(0)

    # ---- il disco ----

    def lancia(self):
        """Il disco esce dalla custodia e il lettore, al bordo destro, se lo prende."""
        if not self.pezzo or not self.get_settings().get_property('gtk-enable-animations'):
            return
        if self.t < 1:          # la custodia è ancora in volo: parte quando arriva
            self.in_attesa = True
            return
        self.ferma_lancio()

        def passo(ms):
            self.lancio = ms
            self.queue_draw()
        self.parte = Adw.TimedAnimation.new(self, 0, disco.DURATA, disco.DURATA, Adw.CallbackAnimationTarget.new(passo))
        self.parte.set_easing(Adw.Easing.LINEAR)   # i tempi li dà disco.moto
        self.parte.connect('done', lambda *_: self.ferma_lancio())
        self.parte.play()

    def ferma_lancio(self):
        self.in_attesa = False
        parte, self.parte = self.parte, None
        if parte:
            parte.pause()
        self.lancio = None
        self.queue_draw()

    # ---- dati ----

    def aggiorna(self, gioco, stato, acceso, nota=''):
        self.gioco = gioco
        lungo = len(gioco.titolo)
        self.titolo.set_text(gioco.titolo)
        for classe, vale in (('medio', 7 < lungo <= 14), ('lungo', lungo > 14)):
            (self.titolo.add_css_class if vale else self.titolo.remove_css_class)(classe)
        self.riga.set_text(' · '.join(x for x in (NOMI[gioco.sorgente], stato, gioco.sviluppatore) if x))
        self.frase.set_text(gioco.descrizione)
        self.riquadro.set_visible(bool(gioco.descrizione))
        self.schede[_('Ore giocate')].set_text(durata(gioco.minuti))
        self.schede[_('Ultima partita')].set_text(quando(gioco.ultima))
        self.schede[_('Spazio su disco')].set_text(GLib.format_size(gioco.spazio) if gioco.spazio else '—')
        self.b_gioca.set_label(_('Interrompi') if acceso else _('Gioca'))
        self.b_gioca.get_child().set_xalign(0)      # la scritta sta accanto al punto rosso
        self.nota.set_text(nota)
        self.nota.set_visible(bool(nota))
        self.update_property([Gtk.AccessibleProperty.LABEL], [_('Dettagli di {}').format(gioco.titolo)])

    # ---- disegno ----

    def do_measure(self, _verso, _altro):
        return 0, 0, -1, -1

    def _davanti(self):
        """Dove si ferma la custodia (il centro) e la scala dello scaffale."""
        k = self.scaffale
        return DAVANTI[0] * k.scala + k.ox, (DAVANTI[1] - BARRA) * k.scala + k.oy, k.scala

    def do_size_allocate(self, w, h, _base):
        cx, _y, s = self._davanti()
        x = cx + TESTI * s
        self.info.measure(Gtk.Orientation.HORIZONTAL, -1)
        self.info.size_allocate(_quadro(x, 0, max(1, min(w - x - 21, LARGHI)), h), -1)

    def do_snapshot(self, s):
        if not self.pezzo:
            return
        w, h, t = self.get_width(), self.get_height(), self.t
        s.append_color(colore('#1D1D1B', .85 * t), rettangolo(0, 0, w, h))
        k = self.scaffale
        posto = self.pezzo.posto
        larga, alta, _spessa = misure = posto.misure
        cx0, cy0, scala0 = self._davanti()
        # La pagina chiara comincia a metà della custodia, che le sta a cavallo.
        s.append_color(colore('#EFEADC', t), rettangolo(cx0, 0, w - cx0, h))
        fine = (cx0, cy0, DAVANTI[2] / alta * scala0, *DAVANTI[3:])
        inizio = (*k.dove(posto), k.scala, VISTA, *posto.angoli) if self.vola else fine
        x, y, scala, vista, *angoli = (a + (b - a) * t for a, b in zip(inizio, fine))
        self.snapshot_child(self.info, s)     # sotto il disco, che le passa davanti
        d = larga * scala * .9
        cx = fessura = None
        if self.lancio is not None:
            cx, fessura = disco.moto(self.lancio, x, w, d, larga * scala)
            if self.lancio <= disco.ESCE:      # sta ancora uscendo: la custodia lo copre
                self._disco(s, cx, y, d, w)
        s.save()
        if not self.vola:
            s.push_opacity(t)
        s.translate(Graphene.Point().init(x, y))
        # L'ombra segue la sagoma vera della custodia: sulla pagina chiara un rettangolo si vede.
        ombra = Gsk.Shadow()
        ombra.color, ombra.dx, ombra.dy, ombra.radius = colore('#000000', .4 * t), 0, 21 * t, 34 * t
        s.push_shadow([ombra])
        disegna_scatola(s, self, self.gioco, self.file, misure, assi(*angoli), scala, vista)
        s.pop()
        if not self.vola:
            s.pop()
        s.restore()
        if cx is not None:
            if self.lancio > disco.ESCE:
                self._disco(s, cx, y, d, w)
            # La bocca del lettore, sul bordo destro.
            r = rettangolo(w - 13, y - d * .55, 13, d * 1.1)
            s.push_rounded_clip(arrotondato(r, 6))
            s.append_color(colore('#0B0B0A', fessura), r)
            s.append_color(colore('#8D8A83', fessura), rettangolo(w - 13, y - d * .55, 2, d * 1.1))
            s.pop()

    def _disco(self, s, cx, cy, d, bordo):
        """Il CD con la copertina stampata sopra: bordo d'argento, anello chiaro e foro al centro.
        Oltre la fessura non si vede più."""
        def cerchio(diametro, pieno):
            s.push_rounded_clip(arrotondato(rettangolo((d - diametro) / 2, (d - diametro) / 2, diametro, diametro), diametro / 2))
            pieno()
            s.pop()

        def tinta(testo, diametro):
            cerchio(diametro, lambda: s.append_color(colore(testo), rettangolo(0, 0, d, d)))

        s.push_clip(rettangolo(0, 0, bordo - 7, self.get_height()))
        s.save()
        s.translate(Graphene.Point().init(cx - d / 2, cy - d / 2))
        s.append_outset_shadow(arrotondato(rettangolo(0, 0, d, d), d / 2), colore('#000000', .45), 0, 13, 0, 34)
        tinta('#C9C9C4', d)
        cerchio(d * .96, lambda: disegna_copertina(s, self, self.gioco, self.file, d, d))
        tinta('#D8D7D0', d * .30)
        tinta('#8D8A83', d * .17)
        tinta('#EFEADC', d * .125)         # il foro, sul chiaro della pagina
        s.restore()
        s.pop()


def _quadro(x, y, w, h):
    from gi.repository import Gdk
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = round(x), round(y), round(w), round(h)
    return r
