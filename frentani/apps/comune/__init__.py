"""Quello che le app Frentani hanno in comune: stile, impostazioni, menu, dialoghi."""
import re
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402
from testi import _  # noqa: E402

from .carattere import PUNTI, adatta  # noqa: E402

QUI = Path(__file__).resolve().parent
TEMA = QUI.parents[1] / 'tema'


def impostazioni(nome, cartella):
    """Schema installato, altrimenti compilato dalla cartella dell'app."""
    fonte = Gio.SettingsSchemaSource.get_default()
    if not fonte.lookup(nome, True):
        meta = Path(GLib.get_user_runtime_dir()) / nome
        meta.mkdir(exist_ok=True)
        GLib.spawn_sync(None, ['glib-compile-schemas', f'--targetdir={meta}', str(cartella)],
                        None, GLib.SpawnFlags.SEARCH_PATH, None)
        fonte = Gio.SettingsSchemaSource.new_from_directory(str(meta), fonte, False)
    return Gio.Settings.new_full(fonte.lookup(nome, True), None, None)


def chiavi(nome):
    """Impostazioni di GNOME, oppure None se lo schema qui non c'è."""
    schema = Gio.SettingsSchemaSource.get_default().lookup(nome, True)
    return Gio.Settings.new_full(schema, None, None) if schema else None


def carattere():
    """Famiglia, famiglia a larghezza fissa, punti e dimensione del testo scelti dall'utente."""
    gtk = Gtk.Settings.get_default()
    normale = Pango.FontDescription(gtk.get_property('gtk-font-name'))
    fissa = Pango.FontDescription(Adw.StyleManager.get_default().get_monospace_font_name())
    return (normale.get_family(), fissa.get_family(), normale.get_size() / Pango.SCALE or PUNTI,
            max(gtk.get_property('gtk-xft-dpi') / 1024 / 96, .5))


def quanto():
    """Di quanto è più grande il testo rispetto al disegno."""
    _famiglia, _fissa, punti, testo_ = carattere()
    return punti / PUNTI * testo_


def metti_stile(*fogli, a_misura=False):
    """a_misura: la finestra si ingrandisce tutta insieme, le scritte restano quelle del disegno."""
    aspetto = Adw.StyleManager.get_default()
    for n, foglio in enumerate((TEMA / 'gtk-4.0.css', QUI / 'stile.css', *fogli)):
        stile = Gtk.CssProvider()

        def segui(*_, stile=stile):
            # Ogni foglio va avvisato a parte: da solo resta sempre chiaro.
            stile.set_property('prefers-color-scheme', Gtk.InterfaceColorScheme.DARK if aspetto.get_dark()
                               else Gtk.InterfaceColorScheme.LIGHT)
            stile.set_property('prefers-contrast', Gtk.InterfaceContrast.MORE if aspetto.get_high_contrast()
                               else Gtk.InterfaceContrast.NO_PREFERENCE)
        aspetto.connect('notify::dark', segui)
        aspetto.connect('notify::high-contrast', segui)
        segui()
        # Senza un file di partenza le immagini vogliono l'indirizzo intero.
        css = re.sub(r'url\("([^"]+)"\)', lambda m, da=foglio: f'url("{(Path(da).parent / m[1]).resolve().as_uri()}")',
                     Path(foglio).read_text())

        def scrivi(*_, stile=stile, css=css):
            famiglia, fissa, punti, testo_ = carattere()
            stile.load_from_string(adatta(css, famiglia, fissa, PUNTI / testo_ if a_misura else punti))
        gtk = Gtk.Settings.get_default()
        for chiave in ('gtk-font-name', *(['gtk-xft-dpi'] if a_misura else [])):
            gtk.connect(f'notify::{chiave}', scrivi)
        aspetto.connect('notify::monospace-font-name', scrivi)
        scrivi()
        # Sopra il foglio utente: è lo stesso tema, ma generico.
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), stile,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION if n == 0 else Gtk.STYLE_PROVIDER_PRIORITY_USER + n)


def testo(scritta='', *classi, **altro):
    altro.setdefault('ellipsize', Pango.EllipsizeMode.END)
    altro.setdefault('xalign', 0)
    etichetta = Gtk.Label(label=scritta, **altro)
    for classe in classi:
        etichetta.add_css_class(classe)
    return etichetta


def tasto(scritta=None, icona=None, clic=None, *classi, suggerimento=None, **altro):
    pulsante = Gtk.Button(**altro)
    if icona:
        pulsante.set_icon_name(icona)
    elif scritta is not None:
        pulsante.set_label(scritta)
    for classe in classi:
        pulsante.add_css_class(classe)
    if suggerimento:
        pulsante.set_tooltip_text(suggerimento)
        pulsante.update_property([Gtk.AccessibleProperty.LABEL], [suggerimento])
    if clic:
        pulsante.connect('clicked', lambda *_: clic())
    return pulsante


def scatola(verticale=False, spazio=0, *figli, **altro):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if verticale else Gtk.Orientation.HORIZONTAL,
                  spacing=spazio, **altro)
    for figlio in figli:
        box.append(figlio)
    return box


def svuota(contenitore):
    while figlio := contenitore.get_first_child():
        contenitore.remove(figlio)


SEPARA = None


class Menu(Gtk.Popover):
    """Il menu nero di Figma (48:4674). Voci: None = linea, un widget così com'è,
    oppure (icona, testo, scorciatoia, azione o elenco di voci, attiva)."""

    def __init__(self, sopra, voci, x=None, y=None):
        super().__init__(has_arrow=False, halign=Gtk.Align.START)
        self.add_css_class('menu-frentani')
        punto, radice = Gdk.Rectangle(), sopra.get_root()
        if x is None and radice:
            # Figlio della finestra: dentro un pulsante prenderebbe il suo stile (e la sua larghezza).
            r = sopra.compute_bounds(radice)[1]
            punto.x, punto.y, punto.width, punto.height = (int(v) for v in (
                r.origin.x, r.origin.y, r.size.width, r.size.height))
            sopra = radice
        elif x is not None:
            punto.x, punto.y, punto.width, punto.height = int(x), int(y), 1, 1
        self.set_parent(sopra)
        if punto.width:
            self.set_pointing_to(punto)
        self.set_position(Gtk.PositionType.BOTTOM)
        self.pagine = []
        self.scorre = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                         propagate_natural_height=True, max_content_height=640)
        self.set_child(self.scorre)
        self._pagina(voci)
        # Staccarlo subito, dentro il segnale, confonde GTK.
        self.connect('closed', lambda *_: GLib.idle_add(lambda: self.unparent() and None))
        self.popup()

    def _pagina(self, voci):
        colonna = scatola(True)
        if self.pagine:
            colonna.append(self._voce('go-previous-symbolic', _('Indietro'), '', self._indietro, True))
        self.pagine.append(voci)
        for voce in voci:
            if voce is SEPARA:
                colonna.append(Gtk.Separator())
            elif isinstance(voce, Gtk.Widget):
                if voce.get_parent():
                    voce.unparent()
                colonna.append(voce)
            else:
                colonna.append(self._voce(*voce))
        self.scorre.set_child(colonna)
        prima = next((f for f in _figli(colonna) if isinstance(f, Gtk.Button) and f.get_sensitive()), None)
        if prima and len(self.pagine) > 1:
            prima.grab_focus()

    def _voce(self, icona, scritta, scorciatoia='', azione=None, attiva=True):
        dentro = scatola(False, 10)
        segno = Gtk.Image(icon_name=icona or None, pixel_size=16)
        dentro.append(segno)
        dentro.append(testo(scritta, hexpand=True))
        if isinstance(azione, list):
            dentro.append(Gtk.Image(icon_name='go-next-symbolic', pixel_size=12))
        elif scorciatoia:
            dentro.append(testo(scorciatoia, 'scorciatoia'))
        pulsante = Gtk.Button(child=dentro, sensitive=attiva)
        pulsante.update_property([Gtk.AccessibleProperty.LABEL], [scritta])

        def clic(*_):
            if isinstance(azione, list):
                self._pagina(azione)
            elif azione == self._indietro:
                azione()
            else:
                self.popdown()
                if azione:
                    GLib.idle_add(lambda: azione() and None)
        pulsante.connect('clicked', clic)
        return pulsante

    def _indietro(self):
        self.pagine.pop()
        self._pagina(self.pagine.pop())


def _figli(contenitore):
    figlio = contenitore.get_first_child()
    while figlio:
        yield figlio
        figlio = figlio.get_next_sibling()


def riga(nome, valore):
    """Riga bianca di un dialogo: valore testo oppure widget."""
    pezzo = valore if isinstance(valore, Gtk.Widget) else testo(
        valore, 'valore', hexpand=True, selectable=True, focusable=False, tooltip_text=valore)
    pezzo.set_hexpand(True)
    box = scatola(False, 13, testo(nome, 'nome-riga', width_chars=14), pezzo)
    box.add_css_class('riga-dialogo')
    return box


class Dialogo(Adw.Dialog):
    """Titolo in Allerta Stencil, righe bianche, pulsanti in fondo. Pulsanti:
    (testo, azione, tipo) con tipo '' | 'primario' | 'distruttivo'. L'azione che
    restituisce True lascia aperto il dialogo."""

    def __init__(self, titolo, spiega='', corpo=(), pulsanti=None, larga=420, fuoco=None):
        super().__init__(content_width=larga, title=titolo)
        self.add_css_class('dialogo-frentani')
        colonna = scatola(True, 8)
        colonna.add_css_class('corpo-dialogo')
        colonna.append(testo(titolo, 'titolo-dialogo', wrap=True, ellipsize=Pango.EllipsizeMode.NONE))
        if spiega:
            colonna.append(testo(spiega, 'spiega', wrap=True, ellipsize=Pango.EllipsizeMode.NONE,
                                 wrap_mode=Pango.WrapMode.WORD_CHAR))
        self.sbaglio = testo('', 'errore', wrap=True, ellipsize=Pango.EllipsizeMode.NONE, visible=False)
        dentro = scatola(True, 8, *corpo)
        scorre = Gtk.ScrolledWindow(child=dentro, hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=480, visible=bool(corpo))
        colonna.append(scorre)
        colonna.append(self.sbaglio)
        fila = scatola(False, 8, homogeneous=True, margin_top=5)
        pulsanti = pulsanti or [(_('Chiudi'), None, 'primario')]
        for scritta, azione, tipo in pulsanti:
            p = tasto(scritta, None, lambda azione=azione: self._premi(azione), *(tipo.split()))
            fila.append(p)
            if fuoco is None and tipo == 'distruttivo':
                fuoco = fila.get_first_child()
            if tipo == 'primario':
                self.set_default_widget(p)
        colonna.append(fila)
        self.set_child(colonna)
        if fuoco:
            self.set_focus(fuoco)
        else:
            # Senza una finestra sotto nessuno ha la tastiera, e neanche Esc funzionerebbe.
            self.connect_after('map', lambda *_: GLib.idle_add(self._primo_fuoco))

    def _primo_fuoco(self):
        if self.get_root() and not self.get_root().get_focus():
            self.set_focus(self.get_default_widget() or self.get_child().get_last_child().get_first_child())
        return False

    def _premi(self, azione):
        if azione and azione() is True:
            return
        self.close()

    def errore(self, scritta):
        self.sbaglio.set_text(scritta or '')
        self.sbaglio.set_visible(bool(scritta))
        return bool(scritta)


def campo(valore='', suggerimento='', password=False):
    if password:
        c = Gtk.PasswordEntry(show_peek_icon=True, activates_default=True, hexpand=True)
    else:
        c = Gtk.Entry(activates_default=True, hexpand=True, placeholder_text=suggerimento or None)
    c.set_text(valore)
    c.add_css_class('campo')
    return c


def tendina(voci, scelta=0, cambia=None):
    t = Gtk.DropDown.new_from_strings(voci)
    t.set_selected(scelta)
    if cambia:
        t.connect('notify::selected', lambda *_: cambia(t.get_selected()))
    return t


class Levetta(Gtk.Button):
    """La levetta della Tizio: su = acceso, passando dal centro (90 ms dal fotogramma che lo mostra)."""

    def __init__(self, accesa, cambia, nome=''):
        super().__init__(focus_on_click=False, valign=Gtk.Align.CENTER, halign=Gtk.Align.END,
                         accessible_role=Gtk.AccessibleRole.SWITCH)
        self.add_css_class('levetta')
        self.immagine = Gtk.Image(pixel_size=37)
        self.set_child(self.immagine)
        self.cambia, self.accesa = cambia, None
        self.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.metti(accesa, subito=True)
        self.connect('clicked', lambda *_: self.premi())

    def premi(self):
        self.metti(not self.accesa)
        self.cambia(self.accesa)

    def metti(self, accesa, subito=False):
        accesa = bool(accesa)
        if accesa == self.accesa:
            return
        self.accesa = accesa
        self.update_state([Gtk.AccessibleState.CHECKED], [int(accesa)])
        fine = 'su' if accesa else 'giu'
        if subito or not self.get_mapped() or not self.get_settings().get_property('gtk-enable-animations'):
            self._mostra(fine)
            return
        self._mostra('centrale')
        inizio = []

        def passa(_levetta, orologio):
            inizio.append(orologio.get_frame_time())
            if inizio[-1] - inizio[0] < 90000:
                return True
            self._mostra('su' if self.accesa else 'giu')
            return False
        self.add_tick_callback(passa)

    def _mostra(self, posa):
        self.immagine.set_from_file(str(QUI / f'levetta-{posa}.png'))


def in_fondo(lavoro, dopo=None):
    """Esegue lavoro in un thread e passa il risultato a dopo, nel filo principale."""
    import threading

    def gira():
        esito = lavoro()
        if dopo:
            GLib.idle_add(lambda: dopo(esito) and None)
    threading.Thread(target=gira, daemon=True).start()


class App(Adw.Application):
    def __init__(self, nome, fogli=(), flags=Gio.ApplicationFlags.DEFAULT_FLAGS, a_misura=False):
        super().__init__(application_id=nome, flags=flags)
        self.fogli, self.a_misura = fogli, a_misura

    def do_startup(self):
        Adw.Application.do_startup(self)
        metti_stile(*self.fogli, a_misura=self.a_misura)
