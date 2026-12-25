"""Banco di prova delle app: un'app vera, in un profilo isolato, disegnata da GTK
senza schermo e comandata dall'interno.
Uso: banco.esegui('gestore_file', passi, cartella) dove passi è il percorso di uno script
con `def prova(app, b)`, un generatore: ogni yield lascia lavorare GTK."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent


def esegui(app, passi, cartella, funzione='prova', aspetto='chiaro', monitor='1920x1080', secondi=60, argomenti=(), prepara=None, env_piu=()):
    sys.path.insert(0, str(RADICE / 'strumenti'))
    import costruisci
    import icone
    import profilo
    base = Path(cartella)
    dati, config, casa = base / 'data', base / 'config', base / 'home'
    for c in (dati, config, casa, base / 'run', base / 'cache'):
        c.mkdir(parents=True, exist_ok=True)
    (base / 'run').chmod(0o700)
    if not (dati / 'fonts').exists():
        (dati / 'fonts').symlink_to(Path.home() / '.local/share/fonts')
    if not (dati / 'icons').exists():
        icone.genera_tema(costruisci.PROGETTO / 'Icone', dati / 'icons')
    profilo.metti_tema(config, dati)
    chiavi = config / 'glib-2.0/settings/keyfile'
    if not chiavi.exists():
        chiavi.parent.mkdir(parents=True)
        chiavi.write_text("[org/gnome/desktop/interface]\nicon-theme='Frentani'\nfont-name='Inter Variable 11'\n"
                          "enable-animations=false\n[org/gnome/shell]\nwelcome-dialog-last-shown-version='999'\n"
                          # Niente ricerca dei computer in rete: resterebbe accesa dopo la prova.
                          "[org/gnome/system/wsdd]\ndisplay-mode='disabled'\n")
    if prepara:
        prepara(casa)
    env = dict(os.environ, HOME=str(casa), XDG_DATA_HOME=str(dati), XDG_CONFIG_HOME=str(config),
               XDG_CACHE_HOME=str(base / 'cache'), XDG_RUNTIME_DIR=str(base / 'run'), GDK_BACKEND='wayland',
               GSETTINGS_BACKEND='keyfile', LANGUAGE='it', GSK_RENDERER='cairo', WAYLAND_DISPLAY='banco',
               ADW_DISABLE_PORTAL='1', ADW_DEBUG_COLOR_SCHEME='prefer-dark' if aspetto == 'scuro' else 'prefer-light',
               ADW_DEBUG_HIGH_CONTRAST='1' if aspetto == 'contrasto' else '0',
               PYTHONPATH=f"{RADICE / 'apps'}:{QUI}", **dict(env_piu))
    # Niente che porti alla sessione vera, audio compreso.
    for via in ('DISPLAY', 'DBUS_SESSION_BUS_ADDRESS', 'PULSE_SERVER', 'PIPEWIRE_RUNTIME_DIR', 'PIPEWIRE_REMOTE'):
        env.pop(via, None)
    # GNOME Shell com'è nel sistema, senza schermo: serve solo a tenere aperte le finestre.
    dentro = f"""env -u WAYLAND_DISPLAY gnome-shell --headless --no-x11 --mode=user --wayland-display=banco \
        --virtual-monitor {monitor} > "$XDG_RUNTIME_DIR/shell.txt" 2>&1 & shell=$!
for i in $(seq 200); do [ -S "$XDG_RUNTIME_DIR/banco" ] && break; sleep .05; done
timeout -k 3 {secondi} "$@"; esito=$?; kill $shell; wait $shell; exit $esito"""
    with profilo.turno():
        fatto = subprocess.run(['dbus-run-session', '--', 'bash', '-c', dentro, 'banco', sys.executable, '-X', 'faulthandler',
                                str(QUI / 'banco.py'), app, str(passi), funzione, str(base), *argomenti],
                               env=env, cwd=RADICE, capture_output=True, text=True, check=False, timeout=secondi + 40)
    rumore = ('dbus-daemon[', 'goa-daemon', 'A connection to the bus')
    errori = '\n'.join(r for r in fatto.stderr.splitlines() if not r.startswith(rumore))
    (base / 'registro.txt').write_text(fatto.stdout + errori)
    esito = base / 'esito.json'
    if not esito.exists():
        raise AssertionError(f'{app}: {fatto.stdout[-1500:]}\n{errori[-4000:]}')
    return json.loads(esito.read_text())


class Banco:
    """Quello che uno script di prova può fare a un'app."""

    def __init__(self, app, base):
        self.app, self.base, self.esito, self.casa = app, base, {}, base / 'home'

    @property
    def finestra(self):
        from gi.repository import Gtk
        # File come servizio della scrivania ha solo dialoghi, che non sono finestre dell'app.
        return self.app.get_active_window() or next(iter(self.app.get_windows()), None) or next(
            (w for w in Gtk.Window.get_toplevels() if w.get_mapped()), None) or Gtk.Window()

    def foto(self, nome):
        self.foto_di(self.finestra, nome)

    def foto_di(self, f, nome):
        """Anche di un menu, che per GTK è una superficie a parte."""
        from gi.repository import Gtk
        carta = Gtk.WidgetPaintable.new(f)
        istantanea = Gtk.Snapshot()
        carta.snapshot(istantanea, f.get_width(), f.get_height())
        f.get_native().get_renderer().render_texture(istantanea.to_node(), None).save_to_png(
            str(self.base / f'{nome}.png'))

    def tutti(self, tipo=None, classe=None, dentro=None):
        fila, trovati = [dentro or self.finestra], []
        while fila:
            w = fila.pop(0)
            if (tipo is None or isinstance(w, tipo)) and (classe is None or w.has_css_class(classe)):
                trovati.append(w)
            figli, figlio = [], w.get_first_child()
            while figlio:
                figli.append(figlio)
                figlio = figlio.get_next_sibling()
            fila[:0] = figli
        return trovati

    def scritte(self, dentro=None):
        from gi.repository import Gtk
        return [e.get_text() for e in self.tutti(Gtk.Label, dentro=dentro) if e.get_mapped() and e.get_text()]

    def premi(self, scritta, dentro=None):
        """Preme il pulsante visibile con questa scritta."""
        from gi.repository import Gtk
        for b in self.tutti(Gtk.Button, dentro=dentro):
            if b.get_mapped() and scritta in ([b.get_label(), b.get_tooltip_text()] + self.scritte(b)):
                assert b.get_sensitive(), f'{scritta} è spento'
                b.emit('clicked')
                return b
        raise AssertionError(f'non vedo il pulsante {scritta!r}: {self.scritte()}')


def _dentro():
    import importlib.util
    import runpy
    import traceback
    app, passi, funzione, base, *argomenti = sys.argv[1:]
    spec = importlib.util.spec_from_file_location('passi', passi)
    modulo = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(RADICE / 'apps'))
    spec.loader.exec_module(modulo)
    from comune import App
    from gi.repository import GLib
    nasci = App.__init__

    def avvio(self):
        banco = Banco(self, Path(base))
        giro = getattr(modulo, funzione)(self, banco)

        def passo():
            try:
                attesa = next(giro)
            except StopIteration:
                (Path(base) / 'esito.json').write_text(json.dumps(banco.esito, ensure_ascii=False, default=str))
                os._exit(0)
            except BaseException:
                traceback.print_exc()
                try:
                    banco.foto('errore')
                except BaseException:
                    pass
                os._exit(1)
            if callable(attesa):
                fine = time.monotonic() + 10

                def aspetta():
                    if attesa():
                        GLib.idle_add(passo)
                        return False
                    if time.monotonic() > fine:
                        print('tempo scaduto alla riga', giro.gi_frame.f_lineno, banco.scritte(), file=sys.stderr)
                        banco.foto('errore')
                        os._exit(1)
                    return True
                GLib.timeout_add(30, aspetta)
            else:
                GLib.timeout_add(int((attesa or .15) * 1000), passo)
            return False
        limite = time.monotonic() + .7  # Un servizio non apre finestre: si parte lo stesso.

        def aperta():
            if any(w.get_mapped() for w in self.get_windows()) or time.monotonic() > limite:
                GLib.timeout_add(100, passo)
                return False
            return True
        GLib.timeout_add(30, aperta)

    def nascita(self, *cose, **altre):
        nasci(self, *cose, **altre)
        self.connect('startup', avvio)  # dopo do_startup: il segnale è RUN_FIRST
    App.__init__ = nascita
    sys.argv = [app, *argomenti]
    runpy.run_module(app, run_name='__main__', alter_sys=False)


if __name__ == '__main__':
    _dentro()
