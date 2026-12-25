import sys
from pathlib import Path

from comune import App

from .finestra import Finestra


class Giradischi(App):
    def __init__(self):
        super().__init__('org.frentani.Giradischi', [Path(__file__).parent / 'stile.css'], a_misura=True)

    def do_activate(self):
        (self.get_active_window() or Finestra(self)).present()


sys.exit(Giradischi().run(sys.argv[:1]))
