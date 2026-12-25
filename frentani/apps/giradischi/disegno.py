"""Le parti del giradischi: piano, disco, braccio, manopole. Misure di Figma."""
import math
import zlib

import cairo
from gi.repository import Gdk, GLib, Graphene, Gtk

from .logica import BRACCIO_FINE, BRACCIO_INIZIO

CENTRO = (241, 264)
PERNO = (473, 150)
LUNGA = 270
PIEGA = 20  # gradi della testina rispetto al braccio
RAGGIO_COPERTINA = 116
CAMPI = ((0x24, 0x42, 0x7A), (0xD2, 0x9A, 0x3A), (0xA4, 0x55, 0x3A), (0x4F, 0x7A, 0x5A))


def colore(cr, esadecimale, alfa=1.0):
    cr.set_source_rgba(*((esadecimale >> s & 255) / 255 for s in (16, 8, 0)), alfa)


def cerchio(cr, x, y, r, esadecimale):
    colore(cr, esadecimale)
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.fill()


def rettangolo(cr, x, y, larga, alta, r, esadecimale):
    colore(cr, esadecimale)
    cr.new_sub_path()
    for cx, cy, a in ((x + larga - r, y + r, -90), (x + larga - r, y + alta - r, 0),
                      (x + r, y + alta - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    cr.close_path()
    cr.fill()


def solchi(cr, raggi, alfa):
    cr.set_line_width(1)
    for r in raggi:
        colore(cr, 0xEFEADC, alfa)
        cr.arc(*CENTRO, r, 0, 2 * math.pi)
        cr.stroke()


def piano(cr, vuoto):
    """vuoto: senza sorgente si vede il tappetino, il disco non c'è (68:84156)."""
    rettangolo(cr, 16, 50, 544, 490, 13, 0xC6C3BA)
    cerchio(cr, *CENTRO, 203, 0xB4B3AF)
    cerchio(cr, *CENTRO, 198, 0x201F1C)
    if vuoto:
        solchi(cr, (54, 100, 150), 0.07)
    else:
        cerchio(cr, *CENTRO, 195, 0x141413)
        solchi(cr, range(130, 194, 11), 0.12)
    # Appoggio del braccio e base.
    rettangolo(cr, 508, 220, 7, 46, 3, 0x1D1D1B)
    rettangolo(cr, 508, 259, 26, 7, 3, 0x1D1D1B)
    cerchio(cr, *PERNO, 46, 0x1D1D1B)
    rettangolo(cr, 29, 478, 518, 48, 5, 0x141413)


def piano_piccolo(cr, vuoto):
    """Il piatto della finestra piccola, 105×97 (71:84051)."""
    rettangolo(cr, 0, 0, 105, 97, 5, 0xC6C3BA)
    cerchio(cr, 46, 48, 44.5, 0x201F1C if vuoto else 0x141413)


def braccio_piccolo(cr, gradi):
    # Stesso percorso di quello grande, su un arco più corto.
    a = gradi / BRACCIO_INIZIO * 11 if gradi < BRACCIO_INIZIO else \
        11 + (gradi - BRACCIO_INIZIO) / (BRACCIO_FINE - BRACCIO_INIZIO) * 15
    x, y = 93 - 55 * math.sin(math.radians(a)), 13 + 55 * math.cos(math.radians(a))
    colore(cr, 0xB4B3AF)
    cr.set_line_width(2)
    cr.move_to(93, 13)
    cr.line_to(x, y)
    cr.stroke()
    cerchio(cr, 93, 13, 8, 0x1D1D1B)
    cerchio(cr, 93, 13, 2.5, 0xB4B3AF)
    cerchio(cr, x, y, 4, 0xC0352B)


class Disco(Gtk.Widget):
    """La copertina è disegnata una volta: per girare si ruota solo la texture."""

    def __init__(self):
        super().__init__()
        self.angolo = 0.0
        self.texture = self.vecchia = None
        self.nata = 0
        self.set_size_request(2 * RAGGIO_COPERTINA, 2 * RAGGIO_COPERTINA)
        self.copertina(None, '')

    def copertina(self, immagine, album):
        lato = 2 * RAGGIO_COPERTINA
        superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2 * lato, 2 * lato)
        cr = cairo.Context(superficie)
        cr.scale(2, 2)
        cr.arc(lato / 2, lato / 2, lato / 2, 0, 2 * math.pi)
        cr.clip()
        if immagine:
            # Ritaglio dal centro, senza schiacciare.
            scala = lato / min(immagine.get_width(), immagine.get_height())
            cr.translate((lato - immagine.get_width() * scala) / 2,
                         (lato - immagine.get_height() * scala) / 2)
            cr.scale(scala, scala)
            Gdk.cairo_set_source_pixbuf(cr, immagine, 0, 0)
            cr.paint()
        else:
            # L'etichetta del disco (68:84297); con un album il campo prende un colore suo.
            campo = CAMPI[zlib.crc32(album.encode()) % len(CAMPI)] if album else (0x8D, 0x8A, 0x83)
            cr.set_source_rgb(*(c / 255 for c in campo))
            cr.paint()
            colore(cr, 0xEFEADC)
            cr.set_line_width(2)
            cr.arc(lato / 2, lato / 2, lato * 0.35, 0, 2 * math.pi)
            cr.stroke()
            cerchio(cr, lato * 0.741, lato / 2, 12, 0x1D1D1B)
        superficie.flush()
        self.vecchia, self.nata = self.texture, GLib.get_monotonic_time()
        self.texture = Gdk.MemoryTexture.new(
            2 * lato, 2 * lato, Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED,
            GLib.Bytes.new(bytes(superficie.get_data())), superficie.get_stride())
        if self.vecchia and self.get_mapped() and self.get_settings().get_property('gtk-enable-animations'):
            self.add_tick_callback(self._sfuma)
        else:
            self.vecchia = None
        self.queue_draw()

    def _sfuma(self, *_):
        """Il disco nuovo compare sul vecchio in 200 ms."""
        if GLib.get_monotonic_time() - self.nata > 200_000:
            self.vecchia = None
        self.queue_draw()
        return self.vecchia is not None

    def do_snapshot(self, foto):
        r = RAGGIO_COPERTINA
        foto.save()
        foto.translate(Graphene.Point().init(r, r))
        foto.rotate(self.angolo)
        quadro = Graphene.Rect().init(-r, -r, 2 * r, 2 * r)
        if self.vecchia:
            foto.append_texture(self.vecchia, quadro)
            foto.push_opacity(min((GLib.get_monotonic_time() - self.nata) / 200_000, 1))
        foto.append_texture(self.texture, quadro)
        if self.vecchia:
            foto.pop()
        foto.restore()


class Braccio(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.gradi, self.alzato = 0.0, False
        self.set_draw_func(self._disegna)

    def punta(self):
        """Il centro della testina, dove si afferra."""
        a, b = math.radians(self.gradi), math.radians(self.gradi + PIEGA)
        return (PERNO[0] - (LUNGA - 28) * math.sin(a) - 25 * math.sin(b),
                PERNO[1] + (LUNGA - 28) * math.cos(a) + 25 * math.cos(b))

    def contains_punto(self, x, y):
        return math.dist((x, y), self.punta()) < 38

    def do_contains(self, x, y):
        return self.contains_punto(x, y)

    def _disegna(self, _area, cr, _l, _a):
        cerchio(cr, *CENTRO, 7, 0x1D1D1B)
        cerchio(cr, *CENTRO, 5, 0xB4B3AF)
        cr.translate(*PERNO)
        cr.rotate(math.radians(self.gradi))
        if self.alzato:
            # L'ombra si allunga quando la testina si alza.
            colore(cr, 0x000000, 0.25)
            cr.rectangle(4, 60, 10, LUNGA - 90)
            cr.fill()
        rettangolo(cr, -4, 0, 8, LUNGA - 20, 0, 0x1D1D1B)
        for x in (-4, 4):
            colore(cr, 0xB4B3AF)
            cr.set_line_width(2)
            cr.move_to(x, 0)
            cr.line_to(x, LUNGA - 20)
            cr.stroke()
        rettangolo(cr, -10, 40, 20, 62, 6, 0x1D1D1B)
        # La testina è piegata verso il centro; il pomello rosso serve ad alzarla.
        cr.translate(0, LUNGA - 28)
        cr.rotate(math.radians(PIEGA))
        if self.alzato:
            colore(cr, 0x000000, 0.25)
            cr.rectangle(-7, 8, 32, 54)
            cr.fill()
            cr.scale(1.04, 1.04)
        rettangolo(cr, -4, 48, 8, 8, 2, 0xB4B3AF)
        colore(cr, 0x1D1D1B)
        cr.set_line_width(3)
        cr.move_to(12, 30)
        cr.line_to(26, 38)
        cr.stroke()
        rettangolo(cr, -16, -2, 32, 52, 7, 0xB4B3AF)
        rettangolo(cr, -15, -1, 30, 50, 6, 0x1D1D1B)
        cerchio(cr, -5, 12, 2, 0xB4B3AF)
        cerchio(cr, 5, 12, 2, 0xB4B3AF)
        cerchio(cr, 26, 38, 6, 0xEFEADC)
        cerchio(cr, 26, 38, 5, 0xC0352B)
        cr.identity_matrix()
        cerchio(cr, *PERNO, 24, 0x2C2C29)
        cerchio(cr, *PERNO, 6, 0xB4B3AF)


class Manopola(Gtk.DrawingArea):
    """Volume, casuale, ripeti: un indice che ruota, o una spia. attiva: clic e Invio."""

    def __init__(self, lato, nome, attiva=None):
        super().__init__(focusable=True, accessible_role=Gtk.AccessibleRole.BUTTON if attiva else Gtk.AccessibleRole.METER)
        self.angolo, self.spia, self.lato, self.attiva = 0.0, None, lato, attiva
        self.set_size_request(lato, lato)
        self.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.set_tooltip_text(nome)
        self.set_draw_func(self._disegna)
        self.add_css_class('manopola')
        if attiva:
            clic = Gtk.GestureClick()
            clic.connect('released', lambda *_: attiva())
            self.add_controller(clic)
            tasti = Gtk.EventControllerKey()
            tasti.connect('key-pressed', lambda _c, tasto, *_: tasto in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and (attiva() or True))
            self.add_controller(tasti)

    def _disegna(self, _area, cr, _l, _a):
        r = self.lato / 2
        if self.spia is None:
            cerchio(cr, r, r, r, 0x1D1D1B)
            cr.translate(r, r)
            cr.rotate(math.radians(self.angolo))
            rettangolo(cr, -1.5, -r + 3, 3, r * 0.55, 1, 0xEFEADC)
        else:
            cerchio(cr, r, r, r, 0xB4B3AF)
            cerchio(cr, r, r, r * 0.32, 0xC0352B if self.spia else 0x8D8A83)
