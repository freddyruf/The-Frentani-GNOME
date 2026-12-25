"""Il gioco viene davanti: la copertina vola dal suo posto, poi tutto resta fermo."""
import time

from gi.repository import Adw, GLib, Graphene, Gtk, Pango

from comune import scatola, tasto, testo

from .scaffale import BARRA, arrotondato, colore, disegna_copertina, disegna_costa, rettangolo
from .sorgenti import NOMI
from testi import _

DAVANTI = (650, 595.7, 440, 660, -4)      # centro, misure, gradi
VOLO = 700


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
        self.titolo = testo('', 'titolo-gioco', wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=3,
                            accessible_role=Gtk.AccessibleRole.HEADING)
        self.riga = testo('', 'riga-gioco', wrap=True)
        self.frase = testo('', wrap=True, lines=6, wrap_mode=Pango.WrapMode.WORD_CHAR)
        self.riquadro = scatola(True, 0, self.frase, margin_start=28, margin_top=34)
        self.riquadro.add_css_class('info')
        self.schede = {}
        fila = scatola(False, 20, margin_top=34)
        for nome, giu in ((_('Ore giocate'), 8), (_('Ultima partita'), 32), (_('Spazio su disco'), 0)):
            valore = self.schede[nome] = testo('', _('dato'), ellipsize=Pango.EllipsizeMode.NONE)
            pezzo = scatola(True, 4, testo(nome, 'secondario', ellipsize=Pango.EllipsizeMode.NONE), valore,
                            margin_top=giu, valign=Gtk.Align.START, width_request=126)
            pezzo.add_css_class('info')
            fila.append(pezzo)
        self.b_gioca = tasto(_('Gioca'), None, gioca, 'tasto-frentani', 'primario', width_request=180)
        self.b_altro = tasto(_('Altro…'), None, lambda: altro(self.b_altro), 'tasto-frentani', width_request=100)
        self.b_posto = tasto(_('Rimetti a posto'), None, self.chiudi, 'tasto-frentani')
        self.nota = testo('', 'riga-gioco', 'nota-gioco', wrap=True, visible=False, margin_top=21)
        dentro = scatola(True, 0, self.titolo, self.riga, self.riquadro, fila,
                         scatola(False, 13, self.b_gioca, self.b_altro, self.b_posto, margin_start=12, margin_top=44), self.nota,
                         margin_end=21, margin_bottom=34, valign=Gtk.Align.CENTER)
        self.info = Gtk.ScrolledWindow(child=dentro, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.info.add_css_class('davanti')
        self.info.set_parent(self)
        clic = Gtk.GestureClick()
        clic.connect('released', lambda *_: self.chiudi())
        self.add_controller(clic)
        # Un clic sulle info non rimette a posto il gioco.
        ferma = Gtk.GestureClick()
        ferma.connect('pressed', lambda g, *_: g.set_state(Gtk.EventSequenceState.CLAIMED))
        dentro.add_controller(ferma)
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
            self._anima(0)

    # ---- dati ----

    def aggiorna(self, gioco, stato, acceso, nota=''):
        self.gioco = gioco
        lungo = len(gioco.titolo)
        self.titolo.set_text(gioco.titolo)
        for classe, vale in (('medio', 12 < lungo <= 24), ('lungo', lungo > 24)):
            (self.titolo.add_css_class if vale else self.titolo.remove_css_class)(classe)
        self.riga.set_text(' · '.join(x for x in (NOMI[gioco.sorgente], stato, gioco.sviluppatore) if x))
        self.frase.set_text(gioco.descrizione)
        self.riquadro.set_visible(bool(gioco.descrizione))
        self.schede[_('Ore giocate')].set_text(durata(gioco.minuti))
        self.schede[_('Ultima partita')].set_text(quando(gioco.ultima))
        self.schede[_('Spazio su disco')].set_text(GLib.format_size(gioco.spazio) if gioco.spazio else '—')
        self.b_gioca.set_label(_('Interrompi') if acceso else _('Gioca'))
        self.nota.set_text(nota)
        self.nota.set_visible(bool(nota))
        self.update_property([Gtk.AccessibleProperty.LABEL], [_('Dettagli di {}').format(gioco.titolo)])

    # ---- disegno ----

    def do_measure(self, _verso, _altro):
        return 0, 0, -1, -1

    def do_size_allocate(self, w, h, _base):
        s, ox = self.scaffale.scala, self.scaffale.ox
        x = max(892 * s + ox + 34, min(1024 * s + ox, w - 580))
        self.info.measure(Gtk.Orientation.HORIZONTAL, -1)
        self.info.size_allocate(_quadro(x, 0, max(1, min(w - x, 569)), h), -1)

    def do_snapshot(self, s):
        if not self.pezzo:
            return
        w, h, t = self.get_width(), self.get_height(), self.t
        s.append_color(colore('#1D1D1B', .85 * t), rettangolo(0, 0, w, h))
        k = self.scaffale
        fine = (DAVANTI[0] * k.scala + k.ox, (DAVANTI[1] - BARRA) * k.scala + k.oy, DAVANTI[2] * k.scala, DAVANTI[3] * k.scala,
                DAVANTI[4])
        inizio = list(k.dove(self.pezzo.posto))
        spina = self.pezzo.posto.posa in ('costa', 'piatto')
        if self.pezzo.posto.posa == 'piatto':
            inizio[2:] = inizio[3], inizio[2], -90
        if not self.vola:
            inizio, spina = fine, False
        x, y, larga, alta, angolo = (a + (b - a) * t for a, b in zip(inizio, fine))
        s.save()
        if not self.vola:
            s.push_opacity(t)
        s.translate(Graphene.Point().init(x, y))
        s.rotate(angolo)
        s.translate(Graphene.Point().init(-larga / 2, -alta / 2))
        s.append_outset_shadow(arrotondato(rettangolo(0, 0, larga, alta), 3), colore('#000000', .5 * t), 0, 21 * t, 0, 34 * t)
        if spina and t < .5:
            disegna_costa(s, self, self.gioco, self.file, larga, alta)
            s.push_opacity(t * 2)
            disegna_copertina(s, self, self.gioco, self.file, larga, alta)
            s.pop()
        else:
            disegna_copertina(s, self, self.gioco, self.file, larga, alta)
        if not self.vola:
            s.pop()
        s.restore()
        self.snapshot_child(self.info, s)


def _quadro(x, y, w, h):
    from gi.repository import Gdk
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = round(x), round(y), round(w), round(h)
    return r
