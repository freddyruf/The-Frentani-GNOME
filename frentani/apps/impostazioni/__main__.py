import sys
from pathlib import Path

from gi.repository import Gio, GLib

from comune import App

QUI = Path(__file__).resolve().parent


class Impostazioni(App):
    def __init__(self):
        super().__init__('org.frentani.Impostazioni', [QUI / 'stile.css'], Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def do_command_line(self, riga):
        """Gli stessi nomi di gnome-control-center: `impostazioni system about`."""
        self.mostra([a for a in riga.get_arguments()[1:] if not a.startswith('-')])
        return 0

    def do_activate(self):
        self.mostra([])

    def mostra(self, nomi):
        from .finestra import ALTRI_NOMI, Finestra
        from .pezzi import ELENCO
        f = self.get_active_window() or Finestra(self)
        # L'ultimo nome che conosciamo è la pagina più precisa.
        nome = next((n for n in reversed(nomi) if ALTRI_NOMI.get(n, n) in ELENCO), None)
        # `applications <app>`, come gnome-control-center: la pagina di quell'app.
        if len(nomi) == 2 and nomi[0] == 'applications' and nome == 'applications':
            f.vai('app', nomi[1].removesuffix('.desktop') + '.desktop')
        elif nome:
            f.vai(nome)
        elif not f.pagina:
            f.vai('wifi')
        f.present()


GLib.set_prgname('org.frentani.Impostazioni')
sys.exit(Impostazioni().run(sys.argv))
