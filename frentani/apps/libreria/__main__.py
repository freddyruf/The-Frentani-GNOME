import sys
from pathlib import Path

from gi.repository import GLib

from comune import App, impostazioni

QUI = Path(__file__).resolve().parent


class Libreria(App):
    def __init__(self):
        super().__init__('org.frentani.Libreria', [QUI / 'stile.css'])

    def do_startup(self):
        App.do_startup(self)
        self.regole = impostazioni('org.frentani.libreria', QUI)

    def do_activate(self):
        from .finestra import Finestra
        (self.get_active_window() or Finestra(self)).present()


GLib.set_prgname('org.frentani.Libreria')
sys.exit(Libreria().run(sys.argv))
