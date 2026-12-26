"""Accesso alla rete (115:103159): la pagina vera di una rete che chiede di entrare, e il suo indirizzo.
La apre la Shell dall'avviso «Accedi alla rete»; si chiude da sola quando la rete funziona."""
import sys
from pathlib import Path

import gi

gi.require_version('WebKit', '6.0')
from gi.repository import Adw, Gio, GLib, Gtk, WebKit  # noqa: E402

from comune import App, scatola, tasto, testo  # noqa: E402
from testi import _  # noqa: E402

QUI = Path(__file__).resolve().parent


class Finestra(Adw.ApplicationWindow):
    def __init__(self, app, indirizzo):
        super().__init__(application=app, title=_('Accesso alla rete'), default_width=620, default_height=521)
        self.add_css_class('accesso-rete')
        self.indirizzo = testo('', 'indirizzo', hexpand=True)
        self.segno = Gtk.Image(icon_name='channel-insecure-symbolic', pixel_size=16, visible=False,
                               tooltip_text=_('Connessione non protetta'))
        barra = scatola(False, 8, self.indirizzo, self.segno)
        barra.add_css_class('barra-indirizzo')

        # Niente resta sul disco: né biscotti né password.
        self.pagina = WebKit.WebView(network_session=WebKit.NetworkSession.new_ephemeral(), vexpand=True)
        self.pagina.connect('notify::uri', self._cambiata)
        self.pagina.connect('load-failed', self._fallita)
        self.pagina.connect('load-failed-with-tls-errors', self._fallita_tls)
        self.pagina.connect('create', self._altra_finestra)
        self.pagina.connect('decide-policy', self._decidi)
        cornice = Gtk.Frame(child=self.pagina, overflow=Gtk.Overflow.HIDDEN)
        self.errore = scatola(True, 13, testo(_('La pagina non si apre'), 'titolo-dialogo'),
                              testo('', 'spiega', wrap=True, justify=Gtk.Justification.CENTER),
                              tasto(_('Riprova'), None, lambda: self.pagina.load_uri(indirizzo), 'primario'),
                              valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        self.vista = Gtk.Stack()
        self.vista.add_named(cornice, 'pagina')
        self.vista.add_named(self.errore, 'errore')
        self.pagina.connect('load-changed', lambda _p, quando: quando == WebKit.LoadEvent.STARTED
                            and self.vista.set_visible_child_name('pagina'))

        testata = scatola(False, 8, testo(_('Accesso alla rete'), 'titolo-dialogo', hexpand=True),
                          tasto(None, 'window-close-symbolic', self.close, 'chiudi-finestra', suggerimento=_('Chiudi'),
                                valign=Gtk.Align.START))
        corpo = scatola(True, 8, Gtk.WindowHandle(child=testata), barra, self.vista)
        corpo.add_css_class('corpo')
        self.set_content(corpo)

        esci = Gtk.ShortcutController(scope=Gtk.ShortcutScope.GLOBAL)
        esci.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string('Escape'),
                                           Gtk.CallbackAction.new(lambda *_: self.close() or True)))
        self.add_controller(esci)

        self.rete = Gio.NetworkMonitor.get_default()
        self.ascolto = self.rete.connect('notify::connectivity', self._rete)
        self.connect('close-request', lambda *_: self.rete.disconnect(self.ascolto))
        self.pagina.load_uri(indirizzo)
        self.pagina.grab_focus()

    def _rete(self, *_):
        if self.rete.get_connectivity() == Gio.NetworkConnectivity.FULL:
            self.close()

    def _cambiata(self, *_):
        uri = self.pagina.get_uri() or ''
        try:
            schema, nome, porta = GLib.Uri.split_network(uri, GLib.UriFlags.NONE)
        except GLib.Error:
            schema, nome, porta = '', uri, -1
        if porta not in (-1, 80, 443):
            nome = f'{nome}:{porta}'
        self.indirizzo.set_text(nome)
        self.indirizzo.set_tooltip_text(uri)
        self.segno.set_visible(schema != 'https')

    def _mostra_errore(self, perche):
        self.errore.get_first_child().get_next_sibling().set_text(perche)
        self.vista.set_visible_child_name('errore')
        return True

    def _fallita(self, _pagina, _quando, _uri, errore):
        # Una pagina che ne apre un'altra, o un file rifiutato, non è un errore.
        if errore.matches(WebKit.NetworkError.quark(), WebKit.NetworkError.CANCELLED) or \
                errore.matches(WebKit.PolicyError.quark(), WebKit.PolicyError.FRAME_LOAD_INTERRUPTED_BY_POLICY_CHANGE):
            return True
        return self._mostra_errore(_('Controlla di essere ancora collegato alla rete, poi riprova.'))

    def _fallita_tls(self, *__):
        return self._mostra_errore(_('Il certificato di questa rete non è valido: i dati scritti qui potrebbero essere letti da altri.'))

    def _altra_finestra(self, _pagina, azione):
        self.pagina.load_request(azione.get_request())

    def _decidi(self, _pagina, decisione, tipo):
        if tipo == WebKit.PolicyDecisionType.RESPONSE and not decisione.is_mime_type_supported():
            decisione.ignore()  # da qui non si scarica niente
            return True
        return False


class AccessoRete(App):
    def __init__(self):
        super().__init__('org.frentani.AccessoRete', [QUI / 'stile.css'], Gio.ApplicationFlags.HANDLES_OPEN)

    def do_activate(self):
        if self.get_active_window():
            self.get_active_window().present()

    def do_open(self, file, _quanti, _nota):
        uri = file[0].get_uri()
        if uri.startswith(('http://', 'https://')):
            for f in self.get_windows():
                f.close()
            Finestra(self, uri).present()


GLib.set_prgname('org.frentani.AccessoRete')
sys.exit(AccessoRete().run(sys.argv))
