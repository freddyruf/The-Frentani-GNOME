"""Giradischi comandato da dentro, con lettori finti sul bus privato."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version('Gdk', '4.0')
gi.require_version('Gtk', '4.0')
from gi.repository import Gdk, Gtk  # noqa: E402

SENZA_COPERTINA = {'mpris:trackid': '/brano/9', 'mpris:length': 302_000_000, 'xesam:title': 'Registrazione 14'}
RADIO = {'Identity': 'Radio', 'CanGoNext': False, 'Shuffle': None, 'LoopStatus': None, 'CanSeek': False,
         'Metadata': {'mpris:trackid': '/radio', 'xesam:title': 'Onde del mattino', 'xesam:artist': ['Radio Collina']}}
BROWSER = {'Identity': 'Video nel browser', 'CanGoNext': False, 'Shuffle': None, 'LoopStatus': None, 'Volume': None,
           'Metadata': {'mpris:trackid': '/video', 'mpris:length': 176_000_000, 'xesam:title': 'Cortile interno',
                        'xesam:artist': ['Ada Marne'], 'xesam:album': 'Pietra e acqua'}}
LUNGO = {'Metadata': {'mpris:trackid': '/brano/8', 'mpris:length': 225_000_000,
                      'xesam:title': 'Terrazza al tramonto, con i panni stesi e la radio del vicino ancora accesa '
                                     '(versione integrale, dal vivo in cortile)',
                      'xesam:artist': ['Le Ore Lente con l’Orchestra del Quartiere Vecchio'],
                      'xesam:album': 'Balconi, cortili e scale di servizio'}}


def lettore(b, nome, **cambi):
    """Avvia un lettore finto; restituisce il processo e il registro dei comandi."""
    registro = b.base / f'{nome}.txt'
    return subprocess.Popen([sys.executable, '-W', 'ignore', str(Path(__file__).with_name('finto_lettore.py')), str(registro), nome,
                             json.dumps(cambi)]), registro


def _tasto(f, tasto, stato=0):
    return f._tasto(None, tasto, 0, Gdk.ModifierType(stato))


def _animazioni(si):
    Gtk.Settings.get_default().set_property('gtk-enable-animations', si)


def prova(app, b):
    """Il disco, il braccio e ogni comando."""
    from giradischi import disegno, logica
    e, f = b.esito, b.finestra
    _animazioni(True)
    _p, registro = lettore(b, 'musica')
    letto = lambda: registro.read_text().splitlines() if registro.exists() else []  # noqa: E731
    yield lambda: f.titolo.get_text() == 'Terrazza'
    e['scritte'] = [f.artista.get_text(), f.totale.get_text(), f.nome.get_label()]
    yield 2
    e['braccio posato'] = f.braccio.gradi >= logica.BRACCIO_INIZIO
    a, ora = f.disco.angolo, time.monotonic()
    yield 1
    giro = ((f.disco.angolo - a) % 360) / (time.monotonic() - ora)
    e['33 giri'] = 170 < giro < 230
    f.impostazioni['giri'] = 45
    yield .2
    a, ora = f.disco.angolo, time.monotonic()
    yield 1
    e['45 giri'] = 235 < ((f.disco.angolo - a) % 360) / (time.monotonic() - ora) < 305
    # Pausa: rallenta, si ferma, l'angolo resta, la testina si alza.
    b.premi('Riproduci o pausa')
    yield lambda: f.attuale.stato == 'Paused'
    e['rallenta'] = 0 < f.spinta < 1 or f.spinta == 1
    yield 1
    a = f.disco.angolo
    yield .3
    e['fermo'] = [f.disco.angolo == a, a != 0, f.spinta, f.battito, f.braccio.alzato]
    _tasto(f, Gdk.KEY_space)
    yield lambda: f.attuale.stato == 'Playing'
    b.premi('Brano successivo')
    _tasto(f, Gdk.KEY_Left)  # Il lettore non torna indietro: non deve partire niente.
    _tasto(f, Gdk.KEY_Up)
    yield lambda: f.attuale.volume > .5
    e['volume'] = round(f.attuale.volume, 2)
    e['indice'] = round(f.volume.angolo)
    # Le manopole si usano anche con Invio.
    f.casuale.grab_focus()
    e['invio casuale'] = f.casuale.attiva()
    yield lambda: f.attuale.casuale
    e['spia'] = f.casuale.spia
    for atteso in ('Playlist', 'Track', 'None'):
        f.ripeti.attiva()
        yield lambda atteso=atteso: f.attuale.ripeti == atteso
        e.setdefault('ripeti', []).append([round(f.ripeti.angolo), f.ripeti.get_tooltip_text()])
    f._cerca(None, None, 100)
    # Il braccio: a metà del disco è metà brano; fuori dal disco è pausa.
    import math

    def punta(gradi):
        r = math.radians(gradi)
        return disegno.PERNO[0] - disegno.LUNGA * math.sin(r), disegno.PERNO[1] + disegno.LUNGA * math.cos(r)

    class Gesto:
        def set_state(self, stato):
            self.stato = stato
    x, y = punta(f.braccio.gradi)
    for meta in ((logica.BRACCIO_INIZIO + logica.BRACCIO_FINE) / 2, 5):
        f._prendi_braccio(Gesto(), x, y)
        nx, ny = punta(meta)
        f._muovi_braccio(None, nx - x, ny - y)
        e.setdefault('tempo braccio', []).append(f.trascorso.get_text())
        f._lascia_braccio()
        yield .3
    yield lambda: any(r.startswith('Pause') for r in letto())
    e['registro'] = letto()
    # Barra: PagSu e PagGiù 30 secondi, frecce 5.
    e['passi barra'] = [f.barra.get_adjustment().get_step_increment(), f.barra.get_adjustment().get_page_increment()]


def riquadri(app, b):
    """Menu, finestre in metallo, scelta della sorgente, finestra piccola."""
    e, f = b.esito, b.finestra
    visti = []
    f.titolo.connect('notify::label', lambda t, _p: visti.append(t.get_text()))
    lettore(b, 'musica')
    lettore(b, 'radio', **RADIO)
    yield lambda: len(f.mpris.sorgenti) == 2 and all(s.titolo for s in f.mpris.sorgenti.values())
    yield .3

    def menu():
        b.premi('Menu')
        yield lambda: f.aperto.get_mapped()
        yield .2
    yield from menu()
    e['mai a metà'] = visti
    e['menu'] = b.scritte(f.aperto)
    e['menu largo'] = f.aperto.get_first_child().get_width()
    # Con il menu aperto la tastiera è sua: Spazio e frecce non comandano la musica.
    e['tasti al menu'] = _tasto(f, Gdk.KEY_space)
    b.foto_di(f.aperto, 'menu')
    for nome in ('Preferenze', 'Scorciatoie da tastiera', 'Informazioni'):
        b.premi(nome, f.aperto)
        yield lambda: f.velo
        yield .2
        e[nome] = b.scritte(f.velo)
        b.foto(nome.split()[0].lower())
        if nome == 'Preferenze':
            leve = b.tutti(Gtk.Switch, dentro=f.velo)
            leve[0].set_active(False)
            b.premi('45 GIRI', f.velo)
            yield .1
            e['scelte'] = [f.impostazioni['disco-rotante'], f.impostazioni['giri'], f.impostazioni['segui-attiva']]
            leve[0].set_active(True)
            b.premi('33 GIRI', f.velo)
        e.setdefault('esc', []).append([_tasto(f, Gdk.KEY_Escape), f.velo is None])
        yield .2
        if nome != 'Informazioni':
            yield from menu()
    b.premi('SORGENTE')
    yield lambda: f.aperto.get_mapped()
    yield .2
    e['sorgenti'] = b.scritte(f.aperto)
    b.foto_di(f.aperto, 'sorgenti')
    altra = 'Radio' if f.attuale.app == 'Musica' else 'Musica'
    b.premi(altra, f.aperto)
    yield lambda: f.nome.get_label() == altra
    b.premi('Finestra piccola')
    yield .5
    e['piccola'] = [f.get_width(), f.get_height(), f.get_title(), f.titolo_piccolo.get_text()]
    b.foto('piccola')
    b.premi('Ingrandisci')
    yield .5
    e['grande'] = [f.get_width(), f.get_height(), f.get_title()]


def stati(app, b):
    """Una sorgente per volta, in ogni stato disegnato."""
    e, f = b.esito, b.finestra
    yield .8

    def vede():
        pezzi = {'casuale': f.casuale, 'ripeti': f.ripeti, 'barra': f.barra, 'tempi': f.trascorso, 'diretta': f.diretta,
                 'carica': f.carica, 'disco': f.disco}
        return {'scritte': [f.titolo.get_text(), f.artista.get_text()], 'si vede': [n for n, w in pezzi.items() if w.get_visible()],
                'accesi': [n for n, w in (('indietro', f.indietro), ('pausa', f.pausa), ('avanti', f.avanti), ('volume', f.volume),
                                          ('barra', f.barra)) if w.get_sensitive()]}
    e['nessuna'] = vede()
    e['nome'] = f.nome.get_label()
    b.foto('nessuna')
    b.premi('SORGENTE')
    yield lambda: f.aperto.get_mapped()
    e['elenco vuoto'] = b.scritte(f.aperto)
    f.aperto.popdown()
    yield .3
    for nome, cambi in (('senza', {'Metadata': SENZA_COPERTINA}), ('radio', RADIO), ('browser', BROWSER), ('lungo', LUNGO),
                        ('caricamento', {'Metadata': None, 'CanGoNext': False}), ('pausa', {'PlaybackStatus': 'Paused'})):
        p, _r = lettore(b, nome, **cambi)
        yield lambda: f.attuale and f.attuale.nome.endswith(nome)
        yield 1.2
        e[nome] = vede()
        b.foto(nome)
        if nome == 'lungo':
            e['righe'] = f.titolo.get_layout().get_line_count()
            t, a, barra = (w.compute_bounds(f)[1] for w in (f.titolo, f.artista, f.barra))
            e['non si toccano'] = t.origin.y + t.size.height <= a.origin.y + 1 and a.origin.y + a.size.height <= barra.origin.y + 1
            e['intero'] = f.titolo.get_tooltip_text() == LUNGO['Metadata']['xesam:title']
        p.kill()
        yield lambda: f.attuale is None


def volume(app, b):
    """Un browser che non ha il volume, o fa finta: si usa quello dell'app in PipeWire (qui un pactl finto)."""
    e, f, chiamate = b.esito, b.finestra, b.base / 'pactl.txt'
    assert os.environ['PATH'].split(':')[0].endswith('finti')
    p, _r = lettore(b, 'browser', **BROWSER)
    (b.base / 'pid').write_text(str(p.pid))
    yield lambda: f.volume.get_sensitive()
    e['letto'] = round(f.attuale.volume, 2)
    f._volume(.8)
    yield lambda: 'set-sink-input-volume 7 80%' in chiamate.read_text()
    e['mostrato'] = round(f.attuale.volume, 2)
    p.kill()
    yield lambda: f.attuale is None
    p, registro = lettore(b, 'sordo', sordo=True)
    (b.base / 'pid').write_text(str(p.pid))
    yield lambda: f.attuale and f.attuale.titolo
    f._volume(.3)
    yield lambda: 'set-sink-input-volume 7 30%' in chiamate.read_text()
    e['prima mpris'] = 'Set Volume 0.3' in registro.read_text()
    e['sordo'] = round(f.attuale.volume, 2)
    p.kill()
    yield lambda: f.attuale is None
    # Un lettore normale non passa mai da pactl.
    prima = chiamate.read_text().count('set-sink')
    lettore(b, 'musica')
    yield lambda: f.attuale and f.attuale.titolo
    f._volume(.9)
    yield 1
    e['normale'] = [round(f.attuale.volume, 2), chiamate.read_text().count('set-sink') - prima]
