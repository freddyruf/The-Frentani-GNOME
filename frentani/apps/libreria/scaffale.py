"""Lo scaffale: muro, mensole, oggetti e giochi. Ogni pezzo è un widget, così ha un nome,
prende il fuoco e riceve i clic anche quando è inclinato. Coordinate: la schermata di Figma, 1920×1080."""
import math
from functools import lru_cache
from pathlib import Path

import gi

gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Adw, Gdk, GdkPixbuf, GLib, GObject, Graphene, Gsk, Gtk, Pango  # noqa: E402

from .disposizione import FRONTE, OGGETTI, PIANI, PIANO, POGGIA, VISTA, X0, X1, facce
from testi import _

QUI = Path(__file__).resolve().parent
LARGA, ALTA, BARRA = 1920, 1080, 55
TARGA = 80                        # la targa sta sul fronte della mensola
PLASTICA = '#3A3A36'              # la custodia, dove non c'è stampa
SCAFFALI = ('alto', _('di mezzo'), 'basso')
NOMI_OGGETTI = {'creatura': _('Creatura spaziale'), 'orso': _('Orso'), 'robot': _('Robot'), 'diario': _('Diario'),
                'sfera': _('Sfera di vetro'), 'clessidra': _('Clessidra'), 'scatola': _('Scatola'), 'vinili': _('Pila di vinili'),
                'targa': _('Targa')}
NOMI_POSE = {'fronte': _('di fronte'), 'appoggiata': 'appoggiato', 'coricata': _('coricato'), 'costa': _('di costa'),
             'piatto': _('di piatto')}


def colore(testo, alfa=1.0):
    c = Gdk.RGBA()
    c.parse(testo)
    c.alpha = alfa
    return c


def rettangolo(x, y, w, h):
    return Graphene.Rect().init(x, y, w, h)


def arrotondato(r, raggio):
    esito = Gsk.RoundedRect()
    esito.init_from_rect(r, raggio)
    return esito


@lru_cache(128)
def immagine(file):
    """La copertina, oppure None se il file non si legge."""
    try:
        return Gdk.Texture.new_from_filename(file)
    except GLib.Error:
        return None


@lru_cache(64)
def oggetto(nome, larga):
    file = QUI / f'oggetti/{nome}.svg'
    return Gdk.Texture.new_for_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file), larga, -1, True))


def _scritta(widget, testo, carattere, misura, peso=400):
    strato = widget.create_pango_layout(testo)
    d = Pango.FontDescription(carattere)
    d.set_absolute_size(misura * Pango.SCALE)
    d.set_weight(peso)
    strato.set_font_description(d)
    return strato


def _riempi(s, texture, w, h):
    """Copre tutto il riquadro senza deformare, tagliando al centro."""
    parte = max(w / texture.get_width(), h / texture.get_height())
    lw, lh = texture.get_width() * parte, texture.get_height() * parte
    s.append_scaled_texture(texture, Gsk.ScalingFilter.TRILINEAR, rettangolo((w - lw) / 2, (h - lh) / 2, lw, lh))


def disegna_copertina(s, widget, gioco, file, w, h):
    r = rettangolo(0, 0, w, h)
    s.push_rounded_clip(arrotondato(r, 3 * w / 172))
    texture = immagine(file) if file else None
    if texture:
        _riempi(s, texture, w, h)
    else:
        s.append_color(colore('#8D8A83'), r)
        misura = w * .17
        strato = _scritta(widget, gioco.titolo, 'Allerta Stencil', misura)
        strato.set_width(int(w * .78 * Pango.SCALE))
        strato.set_wrap(Pango.WrapMode.WORD_CHAR)
        strato.set_height(int(h * .8 * Pango.SCALE))
        strato.set_ellipsize(Pango.EllipsizeMode.END)
        s.save()
        s.translate(Graphene.Point().init(w * .12, h * .15))
        s.append_layout(strato, colore('#FFFFFF'))
        s.restore()
    s.pop()


def disegna_costa(s, widget, gioco, file, w, h):
    """La costa in piedi, titolo dall'alto in basso. Di piatto è la stessa, girata con la scatola."""
    r = rettangolo(0, 0, w, h)
    s.push_clip(r)
    s.append_color(colore('#50504C'), r)
    if texture := immagine(file) if file else None:
        _riempi(s, texture, w, h)
        s.append_color(colore('#1D1D1B', .62), r)
    strato = _scritta(widget, gioco.titolo, 'Inter Variable', w * .44, 600)
    strato.set_width(int((h - w * .8) * Pango.SCALE))
    strato.set_ellipsize(Pango.EllipsizeMode.END)
    strato.set_single_paragraph_mode(True)
    _larga, alta = strato.get_pixel_size()
    s.save()
    s.translate(Graphene.Point().init(w / 2 + alta / 2, w * .4))
    s.rotate(90)
    s.append_layout(strato, colore('#EFEADC'))
    s.restore()
    s.pop()


def disegna_scatola(s, widget, gioco, file, misure, assi, k, vista=VISTA):
    """Il gioco in 3D, con lo zero al centro della scatola: copertina, costa e plastica dove si apre."""
    for nome, (w, h), (xx, yx, xy, yy, dx, dy), ombra in facce(misure, assi, vista):
        w, h = w * k, h * k
        s.save()
        s.transform(Gsk.Transform.new().matrix_2d(xx, yx, xy, yy, dx * k, dy * k))
        r = rettangolo(0, 0, w, h)
        s.append_color(colore(PLASTICA), r)
        if nome == 'fronte':
            disegna_copertina(s, widget, gioco, file, w, h)
        elif nome == 'costa':
            disegna_costa(s, widget, gioco, file, w, h)
        elif nome != 'dietro':
            # La riga dove le due metà della custodia si chiudono.
            riga = rettangolo(w * .46, 0, w * .08, h) if nome == 'apre' else rettangolo(0, h * .46, w, h * .08)
            s.append_color(colore('#000000', .55), riga)
        s.append_color(colore('#000000', ombra), r)
        s.restore()


class Pezzo(Gtk.Widget):
    __gtype_name__ = 'FrentaniPezzo'

    def __init__(self, scaffale, posto, gioco):
        super().__init__(css_name='pezzo', focusable=gioco is not None, overflow=Gtk.Overflow.VISIBLE,
                         accessible_role=Gtk.AccessibleRole.BUTTON if gioco else Gtk.AccessibleRole.IMG)
        self.scaffale, self.gioco, self.file, self.preso = scaffale, gioco, '', None
        self.posto = posto
        self.add_css_class('gioco' if gioco else posto.posa)

    def metti(self, posto, gioco, file):
        self.posto, self.gioco, self.file = posto, gioco, file
        dove = _('scaffale {}').format(SCAFFALI[posto.mensola])
        nome = f'{gioco.titolo}, {NOMI_POSE[posto.posa]}, {dove}' if gioco else f'{NOMI_OGGETTI[posto.nome]}, {dove}'
        self.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.set_tooltip_text(gioco.titolo if gioco and posto.posa in ('costa', 'piatto') else None)
        self.queue_draw()

    def do_measure(self, _verso, _altro):
        return 0, 0, -1, -1

    def _figura(self):
        """La sagoma sullo schermo, nelle coordinate del pezzo."""
        p, k = self.posto, self.scaffale.scala
        return [((x - p.x) * k, self.get_height() - (y - p.su) * k) for x, y in p.poligono()]

    def do_contains(self, x, y):
        """Il clic vale sulla scatola, non negli angoli vuoti del suo ingombro: lì può esserci il vicino."""
        if self.posto.posa == 'targa':
            return 0 <= x < self.get_width() and 0 <= y < self.get_height()
        figura = self._figura()
        lati = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for (ax, ay), (bx, by) in zip(figura, figura[1:] + figura[:1])]
        return all(v <= 0 for v in lati) or all(v >= 0 for v in lati)

    def _contorno(self, s):
        """Segue la sagoma. Il colore lo dà lo stile: trasparente quando non serve."""
        tinta = self.get_color()
        if not tinta.alpha or self.posto.posa == 'targa':
            return
        strada = Gsk.PathBuilder.new()
        figura = self._figura()
        strada.move_to(*figura[0])
        for punto in figura[1:]:
            strada.line_to(*punto)
        strada.close()
        # Sta sotto al disegno: se ne vede solo la metà di fuori.
        tratto = Gsk.Stroke.new(13)
        tratto.set_line_join(Gsk.LineJoin.ROUND)
        if self.has_css_class('disponi'):
            tratto.set_dash([13, 8])
        s.append_stroke(strada.to_path(), tratto, tinta)

    def do_snapshot(self, s):
        w, h, p = self.get_width(), self.get_height(), self.posto
        if not w or not h:
            return
        self._contorno(s)
        if self.gioco is None:
            s.append_scaled_texture(oggetto(p.nome, math.ceil(w * self.get_scale_factor())), Gsk.ScalingFilter.TRILINEAR,
                                    rettangolo(0, 0, w, h))
            if p.posa == 'targa':
                misura = h * .76
                strato = _scritta(self, self.scaffale.targa, 'Inter Variable', misura, 700)
                if (larga := strato.get_pixel_size()[0]) > w * .78:   # tra le due fasce blu
                    strato = _scritta(self, self.scaffale.targa, 'Inter Variable', misura * w * .78 / larga, 700)
                larga, alta = strato.get_pixel_size()
                s.translate(Graphene.Point().init((w - larga) / 2, (h - alta) / 2))
                s.append_layout(strato, colore('#17181A'))
        else:
            s.translate(Graphene.Point().init(w / 2, h / 2))
            disegna_scatola(s, self, self.gioco, self.file, p.misure, p.assi, self.scaffale.scala)


class Scaffale(Gtk.Widget):
    __gtype_name__ = 'FrentaniScaffale'
    __gsignals__ = {
        'apri': (GObject.SignalFlags.RUN_FIRST, None, (object,)),            # Pezzo
        'menu': (GObject.SignalFlags.RUN_FIRST, None, (object, float, float)),
        'cambiato': (GObject.SignalFlags.RUN_FIRST, None, ()),               # l'utente ha spostato qualcosa
        'avverti': (GObject.SignalFlags.RUN_FIRST, None, (str,)),
        'pagina': (GObject.SignalFlags.RUN_FIRST, None, (int,)),             # -1, 1
        'targa': (GObject.SignalFlags.RUN_FIRST, None, ()),
        'fine': (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, disposizione, giochi, copertina, targa):
        super().__init__(css_name='scaffale', hexpand=True, vexpand=True, accessible_role=Gtk.AccessibleRole.GROUP)
        self.disposizione, self.giochi, self.copertina, self.targa = disposizione, giochi, copertina, targa
        self.libreria, self.pezzi, self.disponi = 0, {}, False
        self.trovati, self.fuori, self.segno, self.nuovi = None, None, None, set()
        self.legno = Gdk.Texture.new_from_filename(str(QUI.parents[1] / 'tema/legno.jpg'))
        self.scala, self.ox, self.oy = 1, 0, 0
        clic = Gtk.GestureClick(button=0)
        clic.connect('pressed', self._premuto)
        clic.connect('released', self._lasciato)
        self.add_controller(clic)
        lungo = Gtk.GestureLongPress(touch_only=True)
        lungo.connect('pressed', lambda _g, x, y: self._menu_a(x, y))
        self.add_controller(lungo)
        trascina = Gtk.GestureDrag()
        trascina.connect('drag-begin', self._prende)
        trascina.connect('drag-update', self._porta)
        trascina.connect('drag-end', self._posa)
        self.add_controller(trascina)
        cade = Gtk.DropTarget.new(GObject.TYPE_STRING, Gdk.DragAction.COPY)
        cade.connect('drop', self._cade)
        self.add_controller(cade)
        tasti = Gtk.EventControllerKey()
        tasti.connect('key-pressed', self._tasto)
        self.add_controller(tasti)
        Adw.StyleManager.get_default().connect('notify::dark', lambda *_: self.queue_draw())
        self.connect('destroy', lambda *_: [p.unparent() for p in self.pezzi.values()] and self.pezzi.clear())
        self.aggiorna()

    # ---- contenuto ----

    def aggiorna(self):
        """Rifà i pezzi della libreria in vista, tenendo i widget che ci sono già."""
        d = self.disposizione
        vivi = [p for p in d.posti.values() if p.libreria == self.libreria and not p.assente
                and (p.genere == 'oggetto' or p.id in self.giochi)]
        # Ordine di lettura, le pile dal basso; la targa per ultima, perché sta davanti.
        vivi.sort(key=lambda p: (p.posa == 'targa', p.mensola, d.posti[d.pila(p)[0]].centro, p.su))
        ids = {p.id for p in vivi}
        for id_ in [i for i in self.pezzi if i not in ids]:
            self.pezzi.pop(id_).unparent()
        prima = None
        for p in vivi:
            pezzo = self.pezzi.get(p.id)
            gioco = self.giochi.get(p.id) if p.genere == 'gioco' else None
            if not pezzo:
                pezzo = self.pezzi[p.id] = Pezzo(self, p, gioco)
            pezzo.insert_after(self, prima)
            pezzo.metti(p, gioco, self.copertina(gioco) if gioco else '')
            pezzo.set_focusable(gioco is not None or self.disponi)
            sbiadito = self.trovati is not None and p.id not in self.trovati
            pezzo.set_opacity(0 if p.id == self.fuori else .25 if sbiadito else 1)
            pezzo.set_can_target(p.id != self.fuori)
            for classe, vale in (('nuovo', p.id in self.nuovi), ('disponi', self.disponi)):
                (pezzo.add_css_class if vale else pezzo.remove_css_class)(classe)
            prima = pezzo
        self.queue_allocate()
        self.queue_draw()

    def mostra(self, libreria):
        self.libreria = min(max(libreria, 0), self.disposizione.librerie - 1)
        self.aggiorna()

    def col_fuoco(self):
        return next((p for p in self.pezzi.values() if p.is_focus()), None)

    # ---- disegno ----

    def do_measure(self, _verso, _altro):
        return 0, 0, -1, -1

    def do_size_allocate(self, w, h, _base):
        alto = ALTA - BARRA
        self.scala = s = min(w / LARGA, h / alto)
        self.ox, self.oy = (w - LARGA * s) / 2, h - alto * s
        for pezzo in self.pezzi.values():
            cx, cy = pezzo.preso or self.dove(pezzo.posto)
            larga, alta = (max(1, round(m * s)) for m in pezzo.posto.ingombro)
            pezzo.allocate(larga, alta, -1,
                           Gsk.Transform.new().translate(Graphene.Point().init(cx - larga / 2, cy - alta / 2)))

    def dove(self, p):
        """Il centro sullo schermo."""
        base = PIANI[p.mensola] + (TARGA if p.posa == 'targa' else POGGIA - p.su)
        return p.centro * self.scala + self.ox, (base - p.ingombro[1] / 2 - BARRA) * self.scala + self.oy

    def do_snapshot(self, s):
        w, h, k = self.get_width(), self.get_height(), self.scala
        scuro = Adw.StyleManager.get_default().get_dark()
        s.append_color(colore('#2A2824' if scuro else '#EDE9DF'), rettangolo(0, 0, w, h))
        alto = 44 * k
        s.push_clip(rettangolo(0, h - alto, w, alto))
        larga = max(w, self.legno.get_width() * alto / self.legno.get_height())
        s.append_texture(self.legno, rettangolo((w - larga) / 2, h - alto, larga, alto))
        s.pop()
        for piano in PIANI:
            y = (piano - BARRA) * k + self.oy
            x, lunga, fronte = X0 * k + self.ox, (X1 - X0) * k, y + PIANO * k
            ombra = arrotondato(rettangolo(x + 10 * k, y, lunga - 20 * k, (PIANO + FRONTE) * k), 0)
            s.append_outset_shadow(ombra, colore('#000000', .5 if scuro else .25), 0, 21 * k, 0, 21 * k)
            s.append_color(colore('#C8322B'), rettangolo(x, y, lunga, PIANO * k))
            s.append_color(colore('#A82A24'), rettangolo(x, fronte, lunga, FRONTE * k))
        if self.segno:
            p = self.segno
            y = (PIANI[p.mensola] + POGGIA - 8 - p.su - BARRA) * k + self.oy
            s.append_color(colore('#EFEADC' if scuro else '#1D1D1B', .4), rettangolo(p.x * k + self.ox, y, p.ingombro[0] * k, 8 * k))
        figlio = self.get_first_child()
        while figlio:
            self.snapshot_child(figlio, s)
            figlio = figlio.get_next_sibling()

    # ---- puntatore ----

    def _sotto(self, x, y):
        w = self.pick(x, y, Gtk.PickFlags.DEFAULT)
        return w if isinstance(w, Pezzo) else None

    def _menu_a(self, x, y):
        pezzo = self._sotto(x, y)
        if pezzo and pezzo.gioco:
            pezzo.grab_focus()
            self.emit('menu', pezzo, x, y)

    def _premuto(self, gesto, volte, x, y):
        pezzo = self._sotto(x, y)
        if not pezzo:
            return
        if self.disponi:
            pezzo.grab_focus()
            if pezzo.posto.posa == 'targa' and volte == 2:
                self.emit('targa')
        if gesto.get_current_button() == Gdk.BUTTON_SECONDARY:
            self._menu_a(x, y)

    def _lasciato(self, gesto, _volte, x, y):
        pezzo = self._sotto(x, y)
        if pezzo and pezzo.gioco and not self.disponi and gesto.get_current_button() == Gdk.BUTTON_PRIMARY:
            self.emit('apri', pezzo)

    def in_scena(self, x, y):
        """Da un punto dello schermo a (mensola, x di Figma)."""
        fx, fy = (x - self.ox) / self.scala, (y - self.oy) / self.scala + BARRA
        return next((n for n, piano in enumerate(PIANI) if fy < piano + PIANO), 2), fx

    def _prende(self, gesto, x, y):
        self.trascinato = self._sotto(x, y) if self.disponi else None
        if not self.trascinato:
            gesto.set_state(Gtk.EventSequenceState.DENIED)
            return
        self.partenza = self.dove(self.trascinato.posto)

    def _porta(self, _gesto, dx, dy):
        pezzo = self.trascinato
        if not pezzo or (not pezzo.preso and math.hypot(dx, dy) < 5):
            return
        pezzo.preso = self.partenza[0] + dx, self.partenza[1] + dy
        mensola, centro = self.in_scena(*pezzo.preso)
        self.segno = None if self.sul_cassetto(pezzo.preso[0]) else \
            self.disposizione.vicino(pezzo.posto, self.libreria, mensola, centro)
        pezzo.add_css_class('preso')
        self.queue_allocate()
        self.queue_draw()

    def sul_cassetto(self, x):
        return x > self.get_width() - 140

    def _posa(self, _gesto, _dx, _dy):
        pezzo, self.trascinato, self.segno = self.trascinato, None, None
        if not pezzo or not pezzo.preso:
            return
        (x, y), pezzo.preso = pezzo.preso, None
        pezzo.remove_css_class('preso')
        if pezzo.gioco is None and self.sul_cassetto(x):
            self.togli_oggetto(pezzo)
            return
        mensola, centro = self.in_scena(x, y)
        self._prova_a(pezzo, mensola, centro)

    def _cade(self, _dove, nome, x, y):
        if nome not in OGGETTI or not self.disponi:
            return False
        return self.aggiungi_oggetto(nome, *self.in_scena(x, y))

    # ---- cambiamenti ----

    def _prova_a(self, pezzo, mensola, centro):
        p = pezzo.posto
        fatto = self.disposizione.sposta(p.id, self.libreria, mensola, centro - p.ingombro[0] / 2)
        self._finito(fatto, _('Qui non c’è posto.'))
        return fatto

    def _finito(self, fatto, senno):
        self.aggiorna()
        if fatto:
            self.emit('cambiato')
        else:
            self.emit('avverti', senno)

    def aggiungi_oggetto(self, nome, mensola=None, centro=X0):
        fatto = any(self.disposizione.aggiungi_oggetto(nome, self.libreria, m, centro)
                    for m in ((mensola,) if mensola is not None else range(3)))
        self._finito(fatto, _('Qui non c’è posto.'))
        if fatto:
            self.pezzi[f'{nome}@{self.libreria}'].grab_focus()
        return fatto

    def togli_oggetto(self, pezzo):
        self.disposizione.togli(pezzo.posto.id)
        self._finito(True, '')

    def cambia_posa(self, pezzo):
        self._finito(self.disposizione.cambia_posa(pezzo.posto.id), _('Non c’è posto per un’altra posa.'))

    def _sposta_di(self, pezzo, verso_x, verso_y):
        p = pezzo.posto
        if verso_y:
            mensola = p.mensola + verso_y
            if 0 <= mensola < 3:
                self._prova_a(pezzo, mensola, p.centro)
            return
        # Di 13 in 13; se lì torna dov'era, salta l'ostacolo.
        prima = p.x
        for passo in (13, *range(40, X1 - X0, 40)):
            centro = p.centro + verso_x * passo
            if not X0 < centro < X1:
                break
            meta = self.disposizione.vicino(p, self.libreria, p.mensola, centro)
            if meta and (meta.x - prima) * verso_x > 1:
                self._prova_a(pezzo, p.mensola, meta.centro)
                return

    # ---- tastiera ----

    def vicino(self, pezzo, verso_x, verso_y):
        """Il gioco più vicino in quella direzione: conta di più restare sulla linea."""
        x, y = self.dove(pezzo.posto)
        scelta = None
        for altro in self.pezzi.values():
            if altro is pezzo or not altro.get_focusable() or not altro.get_can_target():
                continue
            ax, ay = self.dove(altro.posto)
            avanti, lato = ((ax - x) * verso_x, abs(ay - y)) if verso_x else ((ay - y) * verso_y, abs(ax - x))
            if verso_y and altro.posto.mensola == pezzo.posto.mensola and not (altro.posto.su or pezzo.posto.su):
                continue
            if avanti > 1 and (scelta is None or avanti + 3 * lato < scelta[0]):
                scelta = avanti + 3 * lato, altro
        return scelta and scelta[1]

    def _tasto(self, _c, tasto, _codice, stato):
        nome = Gdk.keyval_name(tasto)
        pezzo = self.col_fuoco()
        frecce = {'Left': (-1, 0), 'Right': (1, 0), 'Up': (0, -1), 'Down': (0, 1)}
        if nome == 'Escape' and self.disponi:
            self.emit('fine')
        elif nome in ('Page_Up', 'Page_Down'):
            self.emit('pagina', -1 if nome == 'Page_Up' else 1)
        elif not pezzo:
            return False
        elif nome in frecce:
            if self.disponi:
                self._sposta_di(pezzo, *frecce[nome])
            elif altro := self.vicino(pezzo, *frecce[nome]):
                altro.grab_focus()
        elif nome == 'Menu' or (nome == 'F10' and stato & Gdk.ModifierType.SHIFT_MASK):
            if not pezzo.gioco:
                return False
            x, y = self.dove(pezzo.posto)
            self.emit('menu', pezzo, x, y)
        elif self.disponi and nome in ('r', 'R'):
            if pezzo.gioco:
                self._finito(self.disposizione.ruota(pezzo.posto.id), _('Per inclinarlo serve un appoggio accanto.'))
            else:
                self.emit('avverti', _('Gli oggetti restano dritti.'))
        elif self.disponi and nome == 'space':
            if pezzo.gioco:
                self.cambia_posa(pezzo)
        elif self.disponi and nome == 'Delete' and not pezzo.gioco:
            self.togli_oggetto(pezzo)
        elif self.disponi and nome in ('Return', 'KP_Enter') and pezzo.posto.posa == 'targa':
            self.emit('targa')
        elif not self.disponi and nome in ('Return', 'KP_Enter', 'space'):
            self.emit('apri', pezzo)
        else:
            return False
        return True
