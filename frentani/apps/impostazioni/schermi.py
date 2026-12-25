"""Schermi e luce notturna."""
from gi.repository import Gdk, GLib, Gtk

from comune import campo, carattere, quanto

from .logica import Schermi, ora_numero, ora_testo
from .pezzi import Bus, Chiave, pagina
from testi import _

MUTTER = Bus('org.gnome.Mutter.DisplayConfig', '/org/gnome/Mutter/DisplayConfig', sistema=False)
COLORE = Bus('org.gnome.SettingsDaemon.Color', '/org/gnome/SettingsDaemon/Color', sistema=False)
SHELL = Bus('org.gnome.Shell', '/org/gnome/Shell', sistema=False)
NOTTE = 'org.gnome.settings-daemon.plugins.color'
GIRI = [(_('Orizzontale'), 0), (_('Verticale a destra'), 1), (_('Orizzontale capovolto'), 2), (_('Verticale a sinistra'), 3)]
TINTE = ((.141, .259, .478), (.616, .718, .788), (.824, .604, .227), (.31, .478, .353), (.643, .333, .227))


def _hz(modo):
    return f'{modo[3]:.2f}'.rstrip('0').rstrip('.').replace('.', ',') + _(' Hz')


class Tavolo(Gtk.DrawingArea):
    """Gli schermi in scala: si trascinano, o si spostano di 10 px con le frecce."""

    def __init__(self, s, scelto, cambia):
        super().__init__(content_height=233, focusable=True, accessible_role=Gtk.AccessibleRole.IMG)
        self.add_css_class('tavolo')
        self.s, self.scelto, self.cambia = s, scelto, cambia
        self.mosso = None  # (monitor, x, y) mentre si trascina
        self.update_property([Gtk.AccessibleProperty.LABEL], [_('Disposizione degli schermi: ') + ', '.join(
            f'{s.monitor.index(m) + 1} {m.nome}' for m in s.accesi)])
        self.set_draw_func(self._disegna)
        presa = Gtk.GestureDrag()
        presa.connect('drag-begin', self._inizio)
        presa.connect('drag-update', self._muovi)
        presa.connect('drag-end', self._fine)
        self.add_controller(presa)
        tasti = Gtk.EventControllerKey()
        tasti.connect('key-pressed', self._tasto)
        self.add_controller(tasti)

    def _riquadri(self):
        """[(monitor, x, y, larga, alta)] nelle unità della scrivania."""
        esito = []
        for m in self.s.accesi[:1] if self.s.disposizione == 'duplica' else self.s.accesi:
            x, y = self.mosso[1:] if self.mosso and self.mosso[0] is m else (m.x, m.y)
            esito.append((m, x, y, *self.s.misura(m)))
        return esito

    def _scala(self, larga, alta):
        # Durante il trascinamento la scala resta ferma: conta la disposizione di partenza.
        r = [(m.x, m.y, *self.s.misura(m)) for m in self.s.accesi]
        sx, su = min(x for x, *_ in r), min(y for _, y, *_ in r)
        dx, giu = max(x + l for x, _, l, _ in r), max(y + a for _, y, _, a in r)
        k = min((larga - 89) / (dx - sx), (alta - 55) / (giu - su), .13)
        return k, (larga - (dx - sx) * k) / 2 - sx * k, (alta - (giu - su) * k) / 2 - su * k

    def _disegna(self, _, c, larga, alta):
        k, ox, oy = self._scala(larga, alta)
        for m, x, y, l, a in self._riquadri():
            n = self.s.monitor.index(m)
            x, y, l, a = round(ox + x * k) + 2, round(oy + y * k) + 2, round(l * k) - 4, round(a * k) - 4
            c.rectangle(x, y, l, a)
            c.set_source_rgb(*TINTE[n % len(TINTE)])
            c.fill_preserve()
            c.set_source_rgb(.114, .114, .106)
            c.set_line_width(4 if m is self.scelto and len(self.s.accesi) > 1 else 2)
            c.stroke()
            if m is self.s.primo:
                c.set_source_rgb(.753, .208, .169)
                c.rectangle(x, y + a + 5, l, 5)
                c.fill()
            chiaro = n % len(TINTE) != 1 and n % len(TINTE) != 2
            c.set_source_rgb(*((.97, .957, .918) if chiaro else (.114, .114, .106)))
            for scritta, tipo, corpo, giu in (
                    ('1 2' if self.s.disposizione == 'duplica' else str(n + 1), 'Allerta Stencil', 34, a / 2 + 2),
                    (m.nome, carattere()[0], 11 * quanto(), a / 2 + 10 + 11 * quanto())):
                c.select_font_face(tipo)
                c.set_font_size(corpo)
                while scritta and c.text_extents(scritta).width > l - 13:
                    scritta = scritta[:-2].rstrip('…') + '…' if len(scritta) > 3 else ''
                c.move_to(x + (l - c.text_extents(scritta).x_advance) / 2, y + giu)
                c.show_text(scritta)

    def _inizio(self, _, px, py):
        k, ox, oy = self._scala(self.get_width(), self.get_height())
        x, y = (px - ox) / k, (py - oy) / k
        self.preso = next((m for m, mx, my, l, a in self._riquadri() if mx <= x < mx + l and my <= y < my + a), None)

    def _muovi(self, _, dx, dy):
        if self.preso and self.s.disposizione == 'estendi' and len(self.s.accesi) > 1:
            k = self._scala(self.get_width(), self.get_height())[0]
            self.mosso = (self.preso, self.preso.x + dx / k, self.preso.y + dy / k)
            self.queue_draw()

    def _fine(self, _, dx, dy):
        if self.mosso and abs(dx) + abs(dy) > 3:
            self.s.sposta(*self.mosso)
        self.mosso = None
        if self.preso:
            self.cambia(self.preso)

    def _tasto(self, _, tasto_, *__):
        passo = {Gdk.KEY_Left: (-10, 0), Gdk.KEY_Right: (10, 0), Gdk.KEY_Up: (0, -10), Gdk.KEY_Down: (0, 10)}.get(tasto_)
        if not passo or self.s.disposizione != 'estendi' or len(self.s.accesi) < 2:
            return False
        self.s.sposta(self.scelto, self.scelto.x + passo[0], self.scelto.y + passo[1])
        self.cambia(self.scelto)
        return True


@pagina('display', _('Schermi'), ascolta=[(MUTTER, MUTTER.percorso)],
        dati=lambda _: {'stato': MUTTER.chiama('GetCurrentState')},
        cerca=_('Risoluzione|Frequenza di aggiornamento|Orientamento|Scala|Più schermi|Schermo principale|'
              'Frequenza variabile|HDR|Luce notturna|Orario|Temperatura colore##monitor schermo display proiettore'))
def schermi(p, d):
    if p.stato.get('da') is not d['stato']:
        # Una richiesta nuova di Mutter vale più delle modifiche non applicate: i modi possono essere cambiati.
        p.stato.update(da=d['stato'], s=Schermi(d['stato']), scelto=None)
    s = p.stato['s']
    if not s.accesi:
        return p.vuoto(_('Nessuno schermo'), _('Il sistema non segnala nessuno schermo collegato.'))
    scelto = next((m for m in s.accesi if m is p.stato['scelto']), None) or s.primo or s.accesi[0]

    def cambia(f):
        try:
            f()
        except ValueError as e:
            return p.finestra.avvisa(str(e))
        s.accosta()
        p.ridisegna()

    def scegli(m):
        p.stato['scelto'] = m
        p.ridisegna()
    if len(s.monitor) > 1:
        fuori = next((m for m in s.monitor if not m.altro.get('is-builtin')), s.monitor[-1])
        interno = any(m.altro.get('is-builtin') for m in s.monitor)
        p.linguette([(_('Estendi'), 'estendi'), (_('Duplica'), 'duplica'), (_('Solo esterno') if interno else _('Uno solo'), 'solo')],
                    s.disposizione, lambda come: cambia(lambda: s.disponi(come, scelto if come == 'solo' and not interno
                                                                          else fuori)))
        p.aggiungi(Tavolo(s, scelto, scegli))
        if s.disposizione == 'estendi':
            p.nota(_('Trascina gli schermi per disporli · la linea rossa indica il principale'))
            p.scelta(_('Schermo principale'), [(_('Schermo {} · {}').format(s.monitor.index(m) + 1, m.nome), m) for m in s.accesi],
                     attuale=s.primo, cambia=lambda m: cambia(lambda: s.principale(m)))
        elif s.disposizione == 'solo' and not interno:
            p.scelta(_('Schermo in uso'), [(m.nome, m) for m in s.monitor], attuale=scelto,
                     cambia=lambda m: cambia(lambda: s.disponi('solo', m)))
        p.gruppo(' + '.join(m.nome for m in s.accesi) if s.disposizione == 'duplica'
                 else _('Schermo {} · {}').format(s.monitor.index(scelto) + 1, scelto.nome))
    insieme = s.accesi if s.disposizione == 'duplica' else [scelto]

    def tutti(f):
        return lambda v: cambia(lambda: [f(m, v) for m in insieme])
    comuni = [r for r in s.risoluzioni(scelto) if all(r in s.risoluzioni(m) for m in insieme)]
    p.scelta(_('Risoluzione comune') if len(insieme) > 1 else _('Risoluzione'),
             [(f'{l} × {a}', (l, a)) for l, a in sorted(comuni, reverse=True)],
             attuale=(scelto.modo[1], scelto.modo[2]), cambia=tutti(s.risolvi))
    variabile = scelto.modo[6].get('refresh-rate-mode') == 'variable'
    if len(insieme) == 1:
        stesso_tipo = [m for m in s.frequenze(scelto) if (m[6].get('refresh-rate-mode') == 'variable') == variabile]
        p.scelta(_('Frequenza di aggiornamento'), [(_hz(m), m[0]) for m in stesso_tipo], attuale=scelto.modo[0],
                 cambia=lambda ident: cambia(lambda: s.risolvi(
                     scelto, scelto.modo[1:3], next(m for m in stesso_tipo if m[0] == ident))))
        p.scelta(_('Orientamento'), GIRI, attuale=scelto.giro, cambia=lambda g: cambia(lambda: s.gira(scelto, g)),
                 altro=lambda v: _('Specchiato'))
        scale = sorted(scelto.modo[5])
        if len(scale) > 1:
            def scala(v):
                if scale[round(v)] != scelto.scala:
                    scelto.scala = scale[round(v)]
                    s.accosta()
                    bottoni()
            r = p.cursore(_('Scala'), 0, len(scale) - 1, passo=1, cambia=scala, scritta=lambda v: f'{scale[round(v)] * 100:.0f} %',
                          valore=min(range(len(scale)), key=lambda i: abs(scale[i] - scelto.scala)))
            r.cursore.set_round_digits(0)
        gemello = next((m for m in s.frequenze(scelto) if (m[6].get('refresh-rate-mode') == 'variable') != variabile), None)
        if gemello or variabile:
            p.levetta(_('Frequenza variabile'), accesa=variabile, attiva=bool(gemello),
                      cambia=lambda _: cambia(lambda: s.risolvi(scelto, scelto.modo[1:3], gemello)))
        modi = scelto.altro.get('supported-color-modes', [])
        if 1 in modi:
            def hdr(v):
                scelto.altro['color-mode'] = int(v)
            p.levetta('HDR', accesa=scelto.altro.get('color-mode') == 1, cambia=lambda v: cambia(lambda: hdr(v)))

    p.gruppo(_('Luce notturna'))
    _luce(p, breve=True)

    def applica():
        pezzi = [(x, y, k, g, primo, [(c, m, {n: GLib.Variant('u', v) for n, v in e.items()}) for c, m, e in dentro])
                 for x, y, k, g, primo, dentro in s.manda()]
        # Metodo 2: la Shell chiede «Mantenere queste impostazioni?» e dopo 20 secondi torna indietro da sola.
        MUTTER.manda('ApplyMonitorsConfig', '(uua(iiduba(ssa{sv}))a{sv})', s.serie, 2, pezzi, {}, sbaglio=p.avvisa)

    def annulla():
        p.stato['da'] = None
        p.ridisegna()
    fila = [(_('Applica'), applica), (_('Annulla'), annulla)]
    if len(s.monitor) > 1:
        fila.append((_('Identifica'), lambda: identifica(p, s)))
    p.pulsanti(*fila)
    tasti = p.colonna.get_last_child()

    def bottoni():
        for n in (0, 1):
            tasti.get_child_at_index(n).get_child().set_sensitive(s.cambiato)
        applica_ = tasti.get_child_at_index(0).get_child()
        (applica_.add_css_class if s.cambiato else applica_.remove_css_class)('primario')
    bottoni()


def identifica(p, s):
    """Il numero su ogni schermo per 3 secondi (54:52369)."""
    etichette = {m.connettore: GLib.Variant('i', s.monitor.index(m) + 1) for m in s.monitor}
    SHELL.manda('ShowMonitorLabels', '(a{sv})', etichette, sbaglio=p.avvisa,
                dopo=lambda *_: GLib.timeout_add(3000, lambda: SHELL.manda('HideMonitorLabels') and None))


def _luce(p, breve=False):
    accesa = Chiave(NOTTE, 'night-light-enabled')
    p.levetta(_('Luce notturna'), accesa, '' if breve else _('Colori più caldi la sera, per affaticare meno gli occhi'))
    auto = Chiave(NOTTE, 'night-light-schedule-automatic')
    dalle, alle = Chiave(NOTTE, 'night-light-schedule-from'), Chiave(NOTTE, 'night-light-schedule-to')
    righe = []
    if breve:
        r = p.riga(_('Orario'), valore=' ', va=lambda: p.finestra.vai('night-light'))
        for k in (auto, dalle, alle):
            p.segui(k, lambda: r.dentro.valore.set_text(
                _('Dal tramonto all’alba') if auto.valore else f'{ora_testo(dalle.valore)} – {ora_testo(alle.valore)}'))
        righe.append(r)
    else:
        p.gruppo(_('Orario'))
        righe += p.tondi([(_('Dal tramonto all’alba'), '', True), (_('Orario manuale'), '', False)], auto)
        sole = COLORE.leggi()
        if sole.get('Sunset') and sole.get('Sunrise'):
            oggi = p.riga(_('Oggi'), valore=f"{ora_testo(sole['Sunset'])} – {ora_testo(sole['Sunrise'])}", mono=True)
            p.segui(auto, lambda: oggi.set_visible(auto.valore))
            righe.append(oggi)
        for nome, chiave in ((_('Dalle'), dalle), (_('Alle'), alle)):
            c = campo(ora_testo(chiave.valore))
            c.set_width_chars(6)
            c.set_hexpand(False)
            c.set_valign(Gtk.Align.CENTER)
            c.update_property([Gtk.AccessibleProperty.LABEL], [_('{}, ore e minuti').format(nome)])

            def scritto(*_, c=c, chiave=chiave):
                ora = ora_numero(c.get_text())
                if ora is None:
                    c.add_css_class('error')
                elif ora_testo(ora) != ora_testo(chiave.valore):
                    c.remove_css_class('error')
                    chiave.metti(ora)
            c.connect('activate', scritto)
            fuoco = Gtk.EventControllerFocus()
            fuoco.connect('leave', scritto)
            c.add_controller(fuoco)
            r = p.riga(nome, fine=c)
            p.segui(chiave, lambda c=c, chiave=chiave: c.set_text(ora_testo(chiave.valore)))
            p.segui(auto, lambda r=r: r.set_visible(not auto.valore))
            righe.append(r)
        p.gruppo(_('Temperatura colore'))

    def prova(v):
        COLORE.manda('NightLightPreview', '(u)', 5)  # lo schermo mostra subito l'effetto, anche di giorno
        calore.metti(v)
    calore = Chiave(NOTTE, 'night-light-temperature')
    # Il cursore va verso il caldo: a destra meno kelvin.
    r = p.cursore(_('Temperatura colore') if breve else _('Più calda'), 0, 4700, valore=6500 - calore.valore,
                  cambia=lambda v: prova(round(6500 - v)), passo=100, scritta=lambda v: f'{6500 - v:.0f} K')
    p.segui(calore, lambda: r.cursore.metti(6500 - calore.valore))
    righe.append(r)
    p.segui(accesa, lambda: [x.set_sensitive(accesa.valore) for x in righe])


@pagina('night-light', _('Luce notturna'), 'display', cerca=_('Dal tramonto all’alba|Orario manuale'))
def luce(p):
    _luce(p)
