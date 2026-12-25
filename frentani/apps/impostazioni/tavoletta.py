"""Tavoletta grafica: le chiavi che legge Mutter, una casa per ogni dispositivo (53:34840)."""
import ctypes
import string

from gi.repository import Gdk, GLib, Gtk

from comune import scatola, tasto, testo

from . import tastiera
from .logica import area_calibrata
from .pezzi import Chiave, pagina
from .schermi import MUTTER
from testi import _

BASE = 'org.gnome.desktop.peripherals.tablet'
CASA = '/org/gnome/desktop/peripherals/'
CURVE = [(0, 75, 25, 100), (0, 50, 50, 100), (0, 25, 75, 100), (0, 0, 100, 100), (25, 0, 100, 75), (50, 0, 100, 50), (75, 0, 100, 25)]
AZIONI = [(_('Predefinito'), 'default'), (_('Clic centrale'), 'middle'), (_('Clic destro'), 'right'), (_('Indietro'), 'back'), (_('Avanti'), 'forward'),
          (_('Cambia schermo'), 'switch-monitor')]
BERSAGLI = [(.125, .125), (.875, .125), (.125, .875), (.875, .875)]


def tavolette():
    """[{nome, id 'vvvv:pppp'}] delle penne collegate adesso."""
    trovate = {}
    for t in Gdk.Display.get_default().get_default_seat().get_devices(Gdk.SeatCapabilities.TABLET_STYLUS):
        if t.get_vendor_id() and t.get_product_id():
            ident = f'{t.get_vendor_id()}:{t.get_product_id()}'.lower()
            trovate.setdefault(ident, {'nome': t.get_name().removesuffix(' Pen').removesuffix(' stylus'), 'id': ident})
    return list(trovate.values())


def scheda(ident):
    """Da libwacom: (tasti sulla tavoletta, ha uno schermo dentro). (0, False) se non la conosce."""
    try:
        w = ctypes.CDLL('libwacom.so.9')
    except OSError:
        return 0, False
    for nome, torna, prende in (('database_new', ctypes.c_void_p, []), ('new_from_usbid', ctypes.c_void_p, [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]), ('get_num_buttons', ctypes.c_int, [ctypes.c_void_p]),
            ('get_integration_flags', ctypes.c_int, [ctypes.c_void_p]), ('destroy', None, [ctypes.c_void_p]),
            ('database_destroy', None, [ctypes.c_void_p])):
        f = getattr(w, f'libwacom_{nome}')
        f.restype, f.argtypes = torna, prende
    base = w.libwacom_database_new()
    if not base:
        return 0, False
    dispositivo = w.libwacom_new_from_usbid(base, *(int(n, 16) for n in ident.split(':')), None)
    esito = (w.libwacom_get_num_buttons(dispositivo), bool(w.libwacom_get_integration_flags(dispositivo) & 1)) if dispositivo else (0, False)
    if dispositivo:
        w.libwacom_destroy(dispositivo)
    w.libwacom_database_destroy(base)
    return esito


def _schermi(_):
    try:
        monitor = MUTTER.chiama('GetCurrentState')[1]
    except GLib.Error:
        monitor = []
    return {'schermi': [(p.get('display-name', c), [v, q, s]) for (c, v, q, s), _, p in monitor]}


@pagina('wacom', _('Tavoletta grafica'), c_e=lambda: bool(tavolette()), dati=_schermi,
        cerca=_('Modalità di tracciamento|Orientamento per mancini|Assegna allo schermo|Mantieni le proporzioni|Sensibilità della punta|'
              'Mappa pulsanti…|Prova la penna##wacom penna stilo'))
def tavoletta(p, d):
    trovate = tavolette()
    if not trovate:
        p.vuoto(_('Nessuna tavoletta rilevata'), _('Collega o accendi la tavoletta grafica. Se è Bluetooth, abbinala prima dal pannello Bluetooth.'),
                _('Impostazioni Bluetooth'), lambda: p.finestra.vai('bluetooth'))
        return p.pulsanti((_('Cerca di nuovo'), p.aggiorna))
    for t in trovate:
        _una(p, d, t)


def _una(p, d, t):
    casa = f"{CASA}tablets/{t['id']}/"
    p.riga(t['nome'], _('Collegata'))
    quanti, dentro = scheda(t['id'])

    def chiave(nome, *f):
        return Chiave(BASE, nome, *f, percorso=casa)
    p.gruppo(_('Tavoletta'))
    modo = chiave('mapping')
    come = p.scelta(_('Modalità di tracciamento'), [(_('Assoluta (penna)'), 'absolute'), (_('Relativa (mouse)'), 'relative')], modo, sotto=' ')
    p.segui(modo, lambda: come.dentro.get_first_child().get_last_child().set_text(_('La tavoletta corrisponde allo schermo') if modo.valore == 'absolute'
                                                     else _('La penna sposta il puntatore come un mouse')))
    p.levetta(_('Orientamento per mancini'), chiave('left-handed'))
    righe = [p.scelta(_('Assegna allo schermo'), [(_('Tutti gli schermi'), ['', '', '']), *d['schermi']], chiave('output'),
                      altro=lambda __: _('Uno schermo non collegato')), p.levetta(_('Mantieni le proporzioni'), chiave('keep-aspect'))]
    p.segui(modo, lambda: [r.set_sensitive(modo.valore == 'absolute') for r in righe])
    p.gruppo(_('Penna'))

    def penna(nome, *f):
        return Chiave(f'{BASE}.stylus', nome, *f, percorso=f"{CASA}stylus/default-{t['id']}/")
    for nome, quale in ((_('Sensibilità della punta'), 'pressure-curve'), (_('Sensibilità della gomma'), 'eraser-pressure-curve')):
        p.cursore(nome, 0, 6, penna(quale, lambda v: min(range(7), key=lambda i: sum(abs(a - b) for a, b in zip(CURVE[i], v))),
                                    lambda v: CURVE[round(v)]), scritta=lambda v: (_('Morbida'), _('Media'), _('Rigida'))[(v > 2.5) + (v > 3.5)], passo=1)
    for nome, quale in ((_('Pulsante inferiore'), 'button-action'), (_('Pulsante superiore'), 'secondary-button-action')):
        p.scelta(nome, AZIONI, penna(quale))
    p.pulsanti(*([(_('Mappa pulsanti…'), lambda: mappa(p, casa, quanti))] if quanti else []),
               *([(_('Calibra…'), lambda: Calibra(p, chiave('area')))] if dentro else []),
               (_('Prova la penna'), lambda: p.finestra.vai('wacom-test')))


def _azione(casa):
    azione, tasti = (Chiave(f'{BASE}.pad-button', n, percorso=casa) for n in ('action', 'keybinding'))
    return {'none': _('Nessuna'), 'help': _('Mostra guida a schermo'), 'switch-monitor': _('Cambia schermo')}.get(
        azione.valore) or tastiera.tasti(tasti.valore) or _('Nessuna')


def mappa(p, casa, quanti):
    def riga(n):
        dove = f'{casa}button{string.ascii_uppercase[n]}/'
        azione, tasti = (Chiave(f'{BASE}.pad-button', k, percorso=dove) for k in ('action', 'keybinding'))
        valore = testo(_azione(dove), 'valore-riga')
        b = tasto(None, None, None, 'riga-scelta')
        b.set_child(scatola(False, 8, testo(_('Tasto {}').format(n + 1), hexpand=True), valore, testo('›', 'valore-riga')))

        def scelta(v):
            if v == 'keybinding':
                finta = tastiera.Voce(tasti.casa, 'keybinding', _('Tasto {}').format(n + 1), '', percorso='nuova')
                tastiera.Cattura(p, finta, lambda s: (tasti.metti(s), azione.metti('keybinding' if s else 'none'), valore.set_text(_azione(dove))),
                                 _('Tasto {}').format(n + 1))
            else:
                azione.metti(v)
                valore.set_text(_azione(dove))
        b.connect('clicked', lambda *__: p.scegli(_('Tasto {}').format(n + 1), [
            (_('Nessuna'), 'none'), (_('Tasti da tastiera…'), 'keybinding'), (_('Cambia schermo'), 'switch-monitor'), (_('Mostra guida a schermo'), 'help')],
            azione.valore, scelta))
        return b
    corpo = [riga(n) for n in range(min(quanti, 26))]
    elenco = Gtk.ScrolledWindow(child=scatola(True, 5, *corpo), propagate_natural_height=True, max_content_height=377,
                                hscrollbar_policy=Gtk.PolicyType.NEVER)
    p.dialogo(_('Mappa pulsanti'), _('Scegli che cosa fa ogni tasto della tavoletta.'), [elenco], [(_('Fine'), None, 'primario')], 480)


class Calibra(Gtk.Window):
    """Quattro bersagli a tutto schermo. Solo per le tavolette con lo schermo dentro."""

    def __init__(self, p, area):
        super().__init__(transient_for=p.finestra, modal=True, title=_('Calibrazione'), css_classes=['calibra'])
        self.area, self.prima, self.presi = area, area.valore, []
        area.metti([0, 0, 0, 0])  # si misura senza la correzione di prima
        self.tela = Gtk.DrawingArea(hexpand=True, vexpand=True)
        self.tela.set_draw_func(self._disegna)
        self.detto = testo('', 'secondario', xalign=.5)
        centro = scatola(True, 13, testo(_('Tocca il centro del bersaglio rosso con la penna'), 'titolo-vuoto', xalign=.5), self.detto,
                         tasto(_('Annulla'), None, self.close, 'tasto-frentani', halign=Gtk.Align.CENTER),
                         halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        sopra = Gtk.Overlay(child=self.tela)
        sopra.add_overlay(centro)
        self.set_child(sopra)
        tocco = Gtk.GestureStylus()
        tocco.connect('down', lambda _, x, y: self.tocca(x / self.tela.get_width(), y / self.tela.get_height()))
        self.tela.add_controller(tocco)
        esc = Gtk.ShortcutController()
        esc.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string('Escape'), Gtk.CallbackAction.new(lambda *_: self.close() or True)))
        self.add_controller(esc)
        self.connect('close-request', self._chiusa)
        self._scrivi()
        self.fullscreen()
        self.present()

    def _scrivi(self):
        self.detto.set_text(_('Bersaglio {} di 4 · Esc per annullare').format(len(self.presi) + 1))
        self.tela.queue_draw()

    def _disegna(self, _, c, larga, alta):
        c.set_line_width(2)
        for n, (x, y) in enumerate(BERSAGLI):
            x, y = round(x * larga), round(y * alta)
            c.set_source_rgb(*((.753, .208, .169) if n == len(self.presi) else (.553, .541, .514)))
            c.arc(x, y, 21, 0, 6.2832)
            c.stroke()
            if n == len(self.presi):
                c.set_source_rgb(.937, .918, .863)
            for dx, dy in ((34, 0), (0, 34)):
                c.move_to(x - dx, y - dy)
                c.line_to(x + dx, y + dy)
                c.stroke()

    def tocca(self, x, y):
        bx, by = BERSAGLI[len(self.presi)]
        if abs(x - bx) > .1 or abs(y - by) > .1:
            return self.detto.set_text(_('Troppo lontano dal bersaglio: riprova. Esc per annullare'))
        self.presi.append((x, y))
        if len(self.presi) == 4:
            self.prima = area_calibrata(self.presi)
            self.close()
        else:
            self._scrivi()

    def _chiusa(self, *_):
        self.area.metti(self.prima)
        return False


@pagina('wacom-test', _('Prova la penna'), 'wacom', c_e=lambda: bool(tavolette()))
def prova(p):
    tratti = []
    tela = Gtk.DrawingArea(hexpand=True, height_request=377)
    tela.add_css_class('bersaglio')

    def disegna(_, c, *__):
        colore = tela.get_color()
        c.set_source_rgba(colore.red, colore.green, colore.blue, 1)
        c.set_line_cap(1)
        for tratto in tratti:
            for (x0, y0, _), (x1, y1, forza) in zip(tratto, tratto[1:]):
                c.set_line_width(1 + 12 * forza)
                c.move_to(x0, y0)
                c.line_to(x1, y1)
                c.stroke()
    tela.set_draw_func(disegna)
    penna = Gtk.GestureStylus()

    def punto(g, x, y):
        c_e, forza = g.get_axis(Gdk.AxisUse.PRESSURE)
        forza = forza if c_e else .5
        tratti[-1].append((x, y, forza))
        pressione.set_text(f'{forza * 100:.0f} %')
        gradi = [g.get_axis(a) for a in (Gdk.AxisUse.XTILT, Gdk.AxisUse.YTILT)]
        if all(c for c, _ in gradi):
            inclinata.set_text('x {:.0f}°  y {:.0f}°'.format(*(v * 90 for _, v in gradi)).replace('-', '−'))
        tela.queue_draw()
    penna.connect('down', lambda g, x, y: (tratti.append([]), punto(g, x, y)))
    penna.connect('motion', lambda g, x, y: tratti and punto(g, x, y))
    tela.add_controller(penna)
    p.aggiungi(tela)
    pressione = p.riga(_('Pressione'), valore='—').dentro.valore
    inclinata = p.riga(_('Inclinazione'), valore='—').dentro.valore
    p.pulsanti((_('Cancella'), lambda: (tratti.clear(), tela.queue_draw())))
