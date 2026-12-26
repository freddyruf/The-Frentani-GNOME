"""Gira dentro la Libreria: casa finta, nessuna rete, nessun gioco e nessun launcher avviati."""
import json
import os
import time
import urllib.error
from pathlib import Path

import finta_casa


def casa_piena(casa):
    finta_casa.steam(casa)
    finta_casa.lutris(casa)
    finta_casa.heroic(casa)
    finta_casa.cartelle(casa)


def _ferma_la_rete(e):
    """Se qualcosa prova a uscire, si vede nell'esito."""
    from libreria import copertine, portachiavi
    e['richieste'] = []

    def apri(richiesta, timeout=None):
        e['richieste'].append(richiesta.full_url)
        raise urllib.error.URLError('niente rete')
    copertine.apri = apri
    portachiavi.leggi = lambda: {}
    copertine.CACHE = Path(os.environ['XDG_CACHE_HOME']) / 'la-mia-libreria'


def _riempi(f, n, primo=1):
    from libreria.sorgenti import Gioco
    nomi = ['Alba', 'Bosco', 'Città d’inverno', 'Dune', 'Eco', 'Faro', 'Ghiaccio', 'Isola lontana', 'Lampo', 'Mare aperto', 'Notte',
            'Orizzonte', 'Ponte', 'Quercia', 'Rotta', 'Sabbia', 'Tempesta', 'Ultimo treno', 'Vento', 'Zolfo']
    colori = [(36, 66, 122), (192, 53, 43), (79, 122, 90), (210, 154, 58), (29, 29, 27), (157, 183, 201)]
    giochi = []
    for i in range(primo, primo + n):
        file = f.dati / f'finte/{i}.png'
        if i % 5:
            finta_casa.immagine(file, colori[i % 6])
        nome = nomi[(i - 1) % 20] + (f' {(i - 1) // 20 + 1}' if i > 20 else '')
        giochi.append(Gioco(f'mano:{i}', 'mano', nome, ['true'], copertina=str(file) if i % 5 else '', minuti=i * 37))
    f.archivio.salva(*giochi)
    f._metti([g.id for g in giochi])
    f._salva_posti()


def _avviso(f, b):
    return b.scritte(f.posto_avviso) if f.posto_avviso.get_visible() else []


def _tasto(f, nome, stato=0):
    from gi.repository import Gdk
    return f.scaffale._tasto(None, Gdk.keyval_from_name(nome), 0, Gdk.ModifierType(stato))


def prova(app, b):
    from gi.repository import Gtk
    from libreria import avvio, dialoghi
    f, e = b.finestra, b.esito
    _ferma_la_rete(e)
    s, d = f.scaffale, f.dettaglio
    lanci, aperti = [], []
    vero_avvia = avvio.avvia
    avvio.avvia = lambda g, dove: lanci.append(g.comando) or vero_avvia(g, dove)
    f.apri_file = lambda p: aperti.append(str(p))
    # 01 e targa
    yield lambda: f.posto_scheda.get_visible()
    e['01'] = b.scritte(f.posto_scheda), f.conto.get_text()
    e['targa neutra o del sistema'] = bool(s.targa)
    yield .15
    b.foto('01')
    # 02
    b.premi('Cerca i miei giochi')
    yield lambda: b.scritte(f.posto_scheda)[:1] == ['Gli scaffali sono pronti']
    e['02'] = b.scritte(f.posto_scheda)
    yield .15
    b.foto('02')
    b.premi('Vai alla libreria')
    yield .3
    e['titoli'] = sorted(g.titolo for g in s.giochi.values())
    e['conto'] = f.conto.get_text()
    e['manca la chiave'] = _avviso(f, b)
    f.togli_avviso()
    yield .15
    b.foto('03')
    e['nomi letti'] = [p.gioco.titolo for p in s.pezzi.values() if p.gioco]
    e['targa in vista'] = 'targa@0' in s.pezzi
    # Tastiera: con le frecce si arriva a tutti.
    primo = next(p for p in s.pezzi.values() if p.gioco)
    primo.grab_focus()
    visti, fila = {primo.posto.id}, [primo]
    while fila:
        p = fila.pop()
        for verso in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            altro = s.vicino(p, *verso)
            if altro and altro.posto.id not in visti:
                visti.add(altro.posto.id)
                fila.append(altro)
    e['frecce'] = len(visti) == len(s.giochi)
    _tasto(f, 'Right' if s.vicino(primo, 1, 0) else 'Left')
    e['freccia muove il fuoco'] = s.col_fuoco() is not None and s.col_fuoco() is not primo
    # 05 dettaglio
    f.mostra_gioco('steam:10')
    _tasto(f, 'Return')
    yield lambda: d.t == 1
    e['05'] = b.scritte(d)
    e['fuoco su Gioca'] = d.b_gioca.is_focus()
    e['posto vuoto'] = s.pezzi['steam:10'].get_opacity()
    yield .15
    b.foto('05')
    ferma = d.t, d.moto.get_state().value_nick
    yield .5
    e['resta ferma'] = (d.t, d.moto.get_state().value_nick) == ferma == (1, 'finished')
    # 10 menu
    b.premi('Altro…')
    yield .3
    e['menu dettaglio'] = b.scritte(f.menu)
    f.menu.popdown()
    f._esc()
    yield lambda: not d.aperto
    yield .1
    e['rimesso'] = s.pezzi['steam:10'].get_opacity(), s.pezzi['steam:10'].is_focus()
    _tasto(f, 'F10', 1)
    yield .3
    e['menu'] = b.scritte(f.menu)
    e['gioca spento'] = [t.get_sensitive() for t in b.tutti(Gtk.Button, dentro=f.menu)][:1]
    yield .15
    b.foto('10')
    b.premi('Apri cartella del gioco', f.menu)
    yield .3
    e['22'] = [a.endswith('/steamapps/common/Cima') for a in aperti]
    # Cambia posa e altro posto
    prima = s.pezzi['steam:10'].posto.posa
    f.menu_gioco(s.giochi['steam:10'], s, 10, 10)
    yield .2
    b.premi('Cambia posa', f.menu)
    yield .3
    e['posa cambiata'] = s.pezzi['steam:10'].posto.posa != prima
    # 08 e 09
    f.casella.set_text('càst')
    yield .3
    e['08'] = [s.giochi[i].titolo for i in s.trovati]
    e['08 opacità'] = sorted({round(p.get_opacity(), 2) for p in s.pezzi.values()})
    yield .15
    b.foto('08')
    f.casella.set_text('Hades')
    yield .3
    e['09'] = b.scritte(f.posto_scheda)
    yield .15
    b.foto('09')
    b.premi('Cancella ricerca')
    yield .2
    e['ricerca finita'] = s.trovati, f.posto_scheda.get_visible(), f.casella.get_text()
    # 18: Steam qui non c'è nel PATH della prova
    f.apri('steam:10')
    yield lambda: d.t == 1
    via, os.environ['PATH'] = os.environ['PATH'], '/non/esiste'
    b.premi('Gioca', d)
    yield lambda: f.posto_avviso.get_visible()
    os.environ['PATH'] = via
    e['18'] = _avviso(f, b)
    yield .15
    b.foto('18')
    b.premi('Ho capito')
    d.chiudi()
    yield lambda: not d.aperto
    # 13 a mano
    b.premi('Aggiungi')
    yield .3
    dialogo = f.get_visible_dialog()
    nome, comando = b.tutti(Gtk.Entry, 'campo', dialogo)
    b.premi('Mettilo sullo scaffale', dialogo)
    e['13 senza nome'] = 'Scrivi il nome del gioco.' in b.scritte(dialogo)
    nome.set_text('Il mio gioco')
    comando.set_text('/non/esiste')
    b.premi('Mettilo sullo scaffale', dialogo)
    e['13 senza programma'] = any('Non trovo' in t for t in b.scritte(dialogo))
    yield .15
    b.foto('13')
    file = finta_casa.programma(b.casa / 'Mio Gioco/avvia.sh', '#!/bin/sh\necho ciao\nsleep 60 & sleep 60\n')
    comando.set_text(str(file))
    b.premi('Mettilo sullo scaffale', dialogo)
    yield .4
    mio = next(g for g in s.giochi.values() if g.titolo == 'Il mio gioco')
    e['13'] = mio.comando == [str(file)], f.get_visible_dialog() is None
    e['04'] = _avviso(f, b)
    e['04 contorno'] = [p.gioco.titolo for p in s.pezzi.values() if p.has_css_class('nuovo')]
    yield .15
    b.foto('04')
    prima = d.scaffale.disposizione.posti[mio.id].x, s.disposizione.posti[mio.id].mensola
    b.premi('Altro posto')
    yield .2
    e['altro posto'] = (s.disposizione.posti[mio.id].x, s.disposizione.posti[mio.id].mensola) != prima, f.posto_avviso.get_visible()
    b.tutti(Gtk.Button, dentro=f.posto_avviso)[0].grab_focus()
    b.premi('Lascialo qui')
    e['fuoco allo scaffale'] = s.col_fuoco() is not None
    e['lasciato'] = f.posto_avviso.get_visible(), s.nuovi == set()
    # 06 in esecuzione, vero processo innocuo creato qui
    f.apri(mio.id)
    yield lambda: d.t == 1
    animazioni = f.get_settings().get_property('gtk-enable-animations')
    f.get_settings().set_property('gtk-enable-animations', True)
    b.premi('Gioca', d)
    e['06 avvio'] = d.riga.get_text()
    e['disco parte'] = d.parte is not None
    yield lambda: d.parte is None
    e['disco finito'] = d.lancio is None and d.aperto
    f.get_settings().set_property('gtk-enable-animations', animazioni)
    yield lambda: d.b_gioca.get_label() == 'Interrompi'
    e['06'] = d.riga.get_text()
    yield .15
    b.foto('06')
    b.premi('Interrompi', d)
    yield .3
    e['interrompi'] = b.scritte(f.get_visible_dialog())
    b.premi('Annulla', f.get_visible_dialog())
    yield .3
    e['annulla lo lascia vivo'] = mio.id in avvio.in_corso()
    f._gioca_o_ferma()
    yield .3
    b.premi('Interrompi', f.get_visible_dialog())
    yield lambda: d.b_gioca.get_label() == 'Gioca'
    e['fermato'] = mio.id not in avvio.in_corso(), f.archivio.giochi[mio.id].ultima > time.time() - 60, _avviso(f, b)
    d.chiudi()
    yield lambda: not d.aperto
    # 19
    file.write_text('#!/bin/sh\necho guasto\nexit 3\n')
    f.gioca(mio)
    yield .3
    f._guarda_giochi()
    yield lambda: f.posto_avviso.get_visible()
    e['19'] = _avviso(f, b)
    yield .15
    b.foto('19')
    aperti.clear()
    b.premi('Apri registro')
    e['registro'] = Path(aperti[0]).read_text()
    b.premi('Chiudi', f.posto_avviso)
    # 12 Disponi
    b.premi('Disponi')
    yield .3
    e['12'] = f.b_disponi.get_label(), f.cassetto.get_visible(), f.aiuto.get_text()
    yield .15
    b.foto('12')
    pezzo = s.pezzi['steam:20']
    pezzo.grab_focus()
    p = pezzo.posto
    x, m = p.x, p.mensola
    _tasto(f, 'Right') and _tasto(f, 'Right')
    dopo = s.disposizione.posti['steam:20']
    if (dopo.x, dopo.mensola) == (x, m):
        _tasto(f, 'Left')
        dopo = s.disposizione.posti['steam:20']
    e['frecce spostano'] = (dopo.x, dopo.mensola) != (x, m)
    _tasto(f, 'Down') if dopo.mensola < 2 else _tasto(f, 'Up')
    yield .1
    e['resta il fuoco'] = s.col_fuoco() is pezzo
    # Trascinamento
    p = pezzo.posto
    s._prende(_Gesto(), *s.dove(pezzo.posto)[:2])
    meta = s.dove(pezzo.posto)
    # Si trascina su un posto libero di un altro ripiano: dove capiti dipende dalla disposizione a caso.
    libero = next(q for mensola in (2, 1, 0) if mensola != p.mensola for centro in range(200, 1800, 100)
                  if (q := s.disposizione.vicino(p, s.libreria, mensola, centro)) and q.mensola == mensola)
    s._porta(None, s.dove(libero)[0] - meta[0], s.dove(libero)[1] - meta[1])
    yield .1
    e['trascina'] = s.segno is not None and pezzo.preso is not None
    yield .15
    b.foto('12-trascina')
    s._posa(None, 0, 0)
    yield .1
    e['posato'] = pezzo.preso is None and s.disposizione.posti['steam:20'].mensola != p.mensola and s.dove(pezzo.posto) != meta
    # Un oggetto nel cassetto e ritorno
    orso = s.pezzi['orso@0']
    orso.grab_focus()
    _tasto(f, 'Delete')
    yield .1
    e['orso tolto'] = 'orso@0' not in s.pezzi
    b.premi('Orso', f.cassetto)
    yield .1
    e['orso rimesso'] = 'orso@0' in s.pezzi
    # Targa
    s.pezzi['targa@0'].grab_focus()
    _tasto(f, 'Return')
    yield .3
    campo = b.tutti(Gtk.Entry, 'campo', f.get_visible_dialog())[0]
    campo.set_text('PROVA')
    b.premi('Salva', f.get_visible_dialog())
    yield .3
    e['targa'] = s.targa, f.archivio['targa']
    f._esc()
    e['disponi finito'] = s.disponi, f.b_disponi.get_label()
    # 11
    dialoghi.scegli_copertina(f, s.giochi['steam:10'])
    yield .6
    e['11'] = b.scritte(f.get_visible_dialog())
    yield .15
    b.foto('11')
    f.get_visible_dialog().close()
    yield .3
    mia = b.casa / 'mia.png'
    finta_casa.immagine(mia, (200, 200, 0))
    f.nuova_copertina(f.archivio.giochi['steam:10'], str(mia))
    e['mia copertina'] = s.pezzi['steam:10'].file.startswith(str(f.dati / 'copertine'))
    mia.write_text('no')
    f.nuova_copertina(f.archivio.giochi['steam:10'], str(mia))
    # 14
    b.premi('Impostazioni')
    yield .4
    e['14'] = b.scritte(f.get_visible_dialog())
    yield .15
    b.foto('14')
    levette = b.tutti(classe='levetta', dentro=f.get_visible_dialog())
    levette[2].premi()
    yield .5
    e['scritta spenta'] = list(b.scritte(f.get_visible_dialog())).count('Disattivo')
    e['heroic spento'] = sorted(g.titolo for g in s.giochi.values() if g.sorgente == 'heroic')
    posto = s.disposizione.posti['heroic:777']
    posto = posto.x, posto.mensola
    levette[2].premi()
    yield .5
    e['heroic torna'] = sorted(g.titolo for g in s.giochi.values() if g.sorgente == 'heroic')
    e['stesso posto'] = (s.disposizione.posti['heroic:777'].x, s.disposizione.posti['heroic:777'].mensola) == posto
    f.get_visible_dialog().close()
    yield .3
    # 16
    f.chiedi_rimuovi(s.giochi['steam:20'])
    yield .3
    e['16'] = b.scritte(f.get_visible_dialog())
    yield .15
    b.foto('16')
    b.premi('Togli dallo scaffale', f.get_visible_dialog())
    yield .3
    f.cerca()
    yield .5
    e['tolto'] = 'steam:20' not in s.giochi
    dialoghi.impostazioni(f)
    yield .3
    b.premi('Rimettili', f.get_visible_dialog())
    yield .6
    f.get_visible_dialog().close()
    yield .3
    e['rimesso dalle impostazioni'] = 'steam:20' in s.pezzi
    # Osserva: un gioco appare e sparisce mentre l'app è aperta.
    steamapps = b.casa / '.steam/debian-installation/steamapps'
    f.togli_avviso()
    finta_casa.manifesto(steamapps, 60, 'In arrivo')
    yield lambda: 'steam:60' in s.giochi
    yield .2
    e['installato adesso'] = _avviso(f, b)
    (steamapps / 'appmanifest_60.acf').unlink()
    yield lambda: 'steam:60' not in s.giochi
    e['disinstallato'] = 'steam:60' in s.disposizione.posti
    # 20 e 21, con chiave ma senza rete
    from libreria import copertine, portachiavi
    portachiavi.leggi = lambda: {'steamgriddb': 'finta'}
    e['richieste senza chiave'] = list(e['richieste'])
    f.togli_avviso()
    f.copertine_mancanti(ancora=True)
    yield lambda: f.posto_avviso.get_visible()
    e['20'] = _avviso(f, b)
    yield .15
    b.foto('20')

    def rifiuta(richiesta, timeout=None):
        raise urllib.error.HTTPError(richiesta.full_url, 401, '', {}, None)
    copertine.apri = rifiuta
    f.togli_avviso()
    f.copertine_mancanti(ancora=True)
    yield lambda: f.posto_avviso.get_visible()
    e['chiave errata'] = _avviso(f, b)
    portachiavi.leggi = lambda: {}
    f.togli_avviso()
    f.copertine_mancanti(ancora=True)
    yield lambda: f.posto_avviso.get_visible()
    e['21'] = _avviso(f, b)
    f.togli_avviso()
    # 17 seconda libreria
    _riempi(f, 45, 100)
    yield .4
    e['librerie'] = s.disposizione.librerie > 1, f.avanti.get_visible(), f.indietro.get_sensitive()
    yield .15
    b.foto('17')
    _tasto(f, 'Page_Down')
    e['17'] = s.libreria, f.conto.get_text()
    yield .2
    b.foto('17-seconda')
    f.casella.set_text('cima')
    yield .3
    e['cerca in altra libreria'] = s.libreria
    f.fine_ricerca()
    e['lanci'] = lanci
    posti = {i: (p.x, p.mensola, p.libreria, p.posa) for i, p in s.disposizione.posti.items()}
    (b.base / 'posti.json').write_text(json.dumps(posti))
    f._chiudi()  # quello che succede alla chiusura; chiudere davvero fermerebbe la prova


class _Gesto:
    def set_state(self, _stato):
        pass


def riaperta(app, b):
    """Secondo avvio: tutto dov'era."""
    f, e = b.finestra, b.esito
    _ferma_la_rete(e)
    yield .8
    prima = json.loads((b.base / 'posti.json').read_text())
    adesso = {i: [p.x, p.mensola, p.libreria, p.posa] for i, p in f.disposizione.posti.items()}
    e['stessi posti'] = prima == adesso or {i: (prima.get(i), adesso.get(i)) for i in prima | adesso if prima.get(i) != adesso.get(i)}
    e['targa'] = f.scaffale.targa


def foto(app, b):
    """Una libreria credibile per il confronto con Figma, in chiaro, scuro e su schermo piccolo."""
    from libreria import dialoghi
    f, e = b.finestra, b.esito
    _ferma_la_rete(e)
    yield .3
    f.togli_scheda()
    yield .2
    b.foto('vuota')
    _riempi(f, 14)
    yield .4
    b.foto('03')
    e['dentro'] = f.get_width(), f.get_height()
    f.apri('mano:8')
    yield lambda: f.dettaglio.t == 1
    yield .2
    ok, r = f.dettaglio.b_posto.compute_bounds(f.dettaglio)
    e['pulsanti in vista'] = ok and 0 < r.get_width() and r.get_x() + r.get_width() <= f.dettaglio.get_width()
    f._sappi('mano:8', descrizione='Un’isola piccola, una barca e un faro da riaccendere. Si esplora con calma, senza nemici né fretta.',
             spazio=12762096851, sviluppatore='Studio Uno')
    yield .3
    b.foto('05')
    f.dettaglio.chiudi()
    yield lambda: not f.dettaglio.aperto
    f.disponi(True)
    yield .3
    b.foto('12')
    f.disponi(False)
    dialoghi.impostazioni(f)
    yield .4
    b.foto('14')
    f.get_visible_dialog().close()
    yield .3
    dialoghi.scegli_copertina(f, f.scaffale.giochi['mano:8'])
    yield .4
    b.foto('11')
    f.get_visible_dialog().close()
    yield .3
    f.menu_gioco(f.scaffale.giochi['mano:8'], f.scaffale, 1040, 75)
    yield .3
    b.foto('10')
    f.menu.popdown()


def sistema(app, b):
    """Come Applicazioni: niente barra né pulsanti di finestra, sempre a tutto spazio, Esc esce."""
    from gi.repository import Adw, Gtk
    from libreria import dialoghi
    f, e = b.finestra, b.esito
    _ferma_la_rete(e)
    yield .5
    chiusa = []
    f.close = lambda: chiusa.append(True)     # chiudere davvero fermerebbe la prova
    e['ingrandita'] = f.is_maximized()
    f._esc()                                  # libreria vuota: la scheda non si toglie, si esce
    e['esc da vuota'] = len(chiusa)
    f.togli_scheda()
    _riempi(f, 6)
    yield .3
    e['di finestra'] = [type(w).__name__ for w in b.tutti() if isinstance(w, (Gtk.WindowControls, Gtk.WindowHandle, Adw.HeaderBar))]
    e['comandi'] = [t for t in ('Disponi', 'Aggiungi', 'Impostazioni') if t in b.scritte()]
    b.foto('sistema')
    f.unmaximize()                            # Super+Giù, o trascinata con Super
    yield .5
    e['resta ingrandita'] = f.is_maximized()
    chiusa.clear()
    f.casella.set_text('zz')
    yield .3
    f._esc()
    f.disponi(True)
    f._esc()
    f._nuovi(['mano:1'])
    f.avviso_prima = f.posto_scheda.get_visible() or f.posto_avviso.get_visible()
    f._esc()
    yield .2
    e['un passo alla volta'] = f.casella.get_text(), f.scaffale.disponi, f.avviso_prima, f.posto_avviso.get_visible(), len(chiusa)
    dialoghi.impostazioni(f)
    yield .4
    f._esc()
    yield .4
    e['esc chiude prima il dialogo'] = f.get_visible_dialog() is None and not chiusa
    f._esc()
    e['esc alla fine'] = len(chiusa)


def volo(app, b):
    """Animazioni accese: 0,7 secondi, poi niente si muove."""
    f, e = b.finestra, b.esito
    _ferma_la_rete(e)
    yield .3
    f.togli_scheda()
    _riempi(f, 14)
    yield .4
    d, t0 = f.dettaglio, time.monotonic()
    f.apri('mano:8')
    yield .25
    e['a metà'] = d.t
    b.foto('volo')
    yield lambda: d.t == 1
    e['durata'] = time.monotonic() - t0
    yield .3
    ferme = [d.t]
    b.foto('ferma1')
    yield 1
    b.foto('ferma2')
    e['ferma'] = ferme == [d.t] and (b.base / 'ferma1.png').read_bytes() == (b.base / 'ferma2.png').read_bytes()
    d.chiudi()
    yield .2
    meta = d.t
    d._anima(1)
    yield .05
    e['interrotta riparte da lì'] = 0 < meta < 1 and d.t >= meta - .05
