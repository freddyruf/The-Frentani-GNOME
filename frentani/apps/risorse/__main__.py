import sys
from pathlib import Path

from gi.repository import GLib

from comune import App, impostazioni

QUI = Path(__file__).resolve().parent


class Risorse(App):
    def __init__(self):
        super().__init__('org.frentani.Risorse', [QUI / 'stile.css'])

    def do_startup(self):
        App.do_startup(self)
        self.regole = impostazioni('org.frentani.risorse', QUI)

    def do_activate(self):
        from .finestra import Finestra
        (self.get_active_window() or Finestra(self)).present()


GLib.set_prgname('org.frentani.Risorse')
sys.exit(Risorse().run(sys.argv))
