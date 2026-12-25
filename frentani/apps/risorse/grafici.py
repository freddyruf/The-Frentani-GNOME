"""Grafico a barre (60 letture, l'ultima rossa) e riquadri con nome e valore."""
from gi.repository import Gdk, Graphene, Gtk

from comune import scatola, testo
from testi import _

PUNTI = 60


def colore(hex_, alfa=1.0):
    c = Gdk.RGBA()
    c.parse(hex_)
    c.alpha = alfa
    return c


ROSSO, BIANCO = colore('#C0352B'), colore('#FFFFFF', .42)


class Barre(Gtk.Widget):
    """valori: deque di numeri o None. sopra: seconda serie, già compresa nella prima."""
    __gtype_name__ = 'FrentaniBarre'

    def __init__(self, tipo, valori, massimo=None, sopra=None, griglia=True, quante=PUNTI, dici=None):
        super().__init__(css_name='grafico', hexpand=True, vexpand=True, has_tooltip=True,
                         accessible_role=Gtk.AccessibleRole.IMG)
        self.add_css_class(tipo)
        self.valori, self.sopra, self.massimo, self.griglia, self.quante = valori, sopra, massimo, griglia, quante
        self.dici = dici or str
        self.passo = 1.0
        self.connect('query-tooltip', self._suggerimento)

    def scala(self):
        if self.massimo:
            return self.massimo
        alto = max((v for v in self.valori if v is not None), default=0)
        tetto = 1000.0
        while tetto < alto:  # 1, 2, 5, 10… così la scala non balla a ogni lettura.
            tetto *= 2 if str(int(tetto))[0] in '15' else 2.5
        return tetto

    def do_snapshot(self, s):
        larga, alta = self.get_width(), self.get_height()
        if self.griglia:
            tenue = self.get_color()
            tenue.alpha = .13
            for parte in (.25, .5, .75):
                s.append_color(tenue, Graphene.Rect().init(0, round(alta * (1 - parte)), larga, 1))
        passo, tetto, tinta = larga / self.quante, self.scala(), self.get_color()
        valori = list(self.valori)[-self.quante:]
        altre = list(self.sopra)[-self.quante:] if self.sopra is not None else []
        for n, v in enumerate(valori):
            if v is None:
                continue
            h = max(2 if v else 1, alta * min(1, v / tetto))
            x = passo * (n + self.quante - len(valori))
            s.append_color(ROSSO if n == len(valori) - 1 else tinta, Graphene.Rect().init(x, alta - h, passo * .76, h))
            if altre and altre[n]:
                h = alta * min(1, altre[n] / tetto)
                s.append_color(BIANCO, Graphene.Rect().init(x, alta - h, passo * .76, h))

    def _suggerimento(self, _w, x, _y, _tastiera, nuvola):
        valori = list(self.valori)[-self.quante:]
        n = int(x / max(1, self.get_width()) * self.quante) - (self.quante - len(valori))
        if not 0 <= n < len(valori) or valori[n] is None:
            return False
        fa = (len(valori) - 1 - n) * self.passo
        nuvola.set_text(f'{self.dici(valori[n])} · {"adesso" if not fa else f"{fa:g} s fa".replace(".", ",")}')
        return True

    def racconta(self, nome):
        noti = [v for v in self.valori if v is not None]
        if noti:
            self.update_property([Gtk.AccessibleProperty.LABEL], [
                _('{}: adesso {}, minimo {}, massimo {}').format(nome, self.dici(noti[-1]), self.dici(min(noti)), self.dici(max(noti)))])


class Scheda(Gtk.Box):
    """Il riquadro bianco con titolo, valore, barre e durata."""

    def __init__(self, nome, barre, alta, piccola=False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=5, height_request=alta)
        self.add_css_class('scheda-grafico')
        self.nome, self.barre = nome, barre
        self.valore, self.fondo = testo('', _('valore'), xalign=1), testo('', 'fondo')
        self.append(scatola(False, 8, testo(nome, hexpand=True), self.valore))
        self.append(barre)
        if piccola:
            self.add_css_class('piccola')
        else:
            barre.set_margin_start(5)
            barre.set_margin_end(5)
            self.append(self.fondo)

    def aggiorna(self, valore, passo):
        self.valore.set_text(valore)
        self.barre.passo = passo
        durata = passo * PUNTI
        quanto = f'{durata:g} s' if durata <= 60 else f'{durata / 60:g} min'
        scala = '' if self.barre.massimo else _(' · scala {}').format(self.barre.dici(self.barre.scala()))
        self.fondo.set_text(_('ultimi {}{}').format(quanto, scala))
        self.barre.racconta(self.nome)
        self.barre.queue_draw()


class Riquadri(Gtk.FlowBox):
    """Quattro per riga da 220×55; di meno quando la finestra è stretta."""

    def __init__(self, nomi, clic=None):
        super().__init__(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=8, row_spacing=8,
                         max_children_per_line=4, min_children_per_line=2)
        self.valori = {}
        for nome in nomi:
            v = testo('—', _('valore'), selectable=nome.startswith('Indirizzo'))
            dentro = scatola(True, 3, testo(nome, 'nome'), v)
            if clic and nome in clic:
                pezzo = Gtk.Button(child=dentro)
                pezzo.connect('clicked', lambda *_, f=clic[nome]: f())
            else:
                pezzo = dentro
            pezzo.add_css_class('riquadro')
            self.append(Gtk.FlowBoxChild(child=pezzo, focusable=False))
            self.valori[nome] = v

    def metti(self, valori):
        for nome, valore in valori.items():
            if self.valori[nome].get_text() != valore:
                self.valori[nome].set_text(valore)
                self.valori[nome].set_tooltip_text(valore)
