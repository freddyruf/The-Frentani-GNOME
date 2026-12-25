"""Il resto di File: chiamate dalle altre app, dialoghi, dischi. Vedi banco.py."""
import subprocess

import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk  # noqa: E402,F401


def _file(percorso):
    return Gio.File.new_for_path(str(percorso))


def _nomi(scheda):
    return [i.get_display_name() for i in scheda.tutti()]


def _chiama(metodo, *uri):
    """Una chiamata vera, da un altro processo."""
    return subprocess.Popen(['gdbus', 'call', '--session', '-d', 'org.freedesktop.FileManager1',
                             '-o', '/org/freedesktop/FileManager1', '-m', f'org.freedesktop.FileManager1.{metodo}',
                             str(list(uri)), ''], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def _risposta(processo):
    return processo.stdout.read().strip()


def mostra(app, b):
    """«Mostra nella cartella» delle altre app."""
    e, casa = b.esito, b.casa
    prima = set(app.get_windows())
    p = _chiama('ShowItems', (casa / 'Università/Due più.txt').as_uri(), (casa / 'Università/Uno.txt').as_uri())
    yield lambda: p.poll() is not None
    e['risposta'] = _risposta(p)
    nuove = [f for f in app.get_windows() if f not in prima]
    e['una finestra per cartella'] = len(nuove)
    if not nuove:
        return
    f = nuove[0]
    yield lambda: len(f.scheda().scelti()) == 2
    e['mostrati'] = [f.titolo.get_text(), sorted(i.get_display_name() for i in f.scheda().scelti())]
    p = _chiama('ShowFolders', (casa / 'Progetti').as_uri())
    yield lambda: p.poll() is not None
    yield .3
    e['cartella'] = app.get_windows()[0].scheda().cartella().get_basename()
    p = _chiama('ShowItemProperties', (casa / 'Relazione.pdf').as_uri())
    yield lambda: p.poll() is not None
    yield lambda: app.get_windows()[0].get_visible_dialog()
    yield .3
    e['proprieta'] = b.scritte(app.get_windows()[0].get_visible_dialog())[:3]
    p = _chiama('ShowItems', (casa / 'mai/esistito.txt').as_uri(), 'non un indirizzo')
    yield lambda: p.poll() is not None
    e['inesistente'] = _risposta(p)


def attiva(app, b):
    """Da un'altra app, con File chiuso: il bus lo avvia dal nostro file .service."""
    p = _chiama('ShowItems', (b.casa / 'Relazione.pdf').as_uri())
    yield lambda: p.poll() is not None
    b.esito['risposta'] = _risposta(p)
    q = subprocess.Popen(['gdbus', 'call', '--session', '-d', 'org.frentani.File', '-o', '/org/frentani/File/window/1',
                          '-m', 'org.gtk.Actions.List'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    yield lambda: q.poll() is not None
    b.esito['azioni'] = _risposta(q)


# ---- aiuti ----

def _dialogo(b, titolo, finestra=None):
    """Aspetta che si apra il dialogo con questo titolo."""
    def pronto():
        d = (finestra or b.finestra).get_visible_dialog()
        return d is not None and d.get_title() == titolo and b.scritte(d)
    return pronto


def _riga(b, dentro, nome):
    """L'ultimo pezzo (valore, tendina, levetta) della riga che comincia con questo nome."""
    from comune import Levetta  # noqa: F401
    for r in b.tutti(classe='riga-dialogo', dentro=dentro):
        if r.get_first_child().get_text() == nome:
            return r.get_last_child()
    raise AssertionError(f'manca la riga {nome}: {b.scritte(dentro)}')


def _tendina(b, dentro, nome, scelta):
    t = _riga(b, dentro, nome)
    voci = [t.get_model().get_string(i) for i in range(t.get_model().get_n_items())]
    t.set_selected(voci.index(scelta))


def _menu(b):
    aperti = [m for w in b.app.get_windows() for m in b.tutti(Gtk.Popover, 'menu-frentani', w) if m.get_mapped()]
    return aperti[-1] if aperti else None


def _voci(b):
    return b.scritte(_menu(b))


# ---- pagine, menu e preferenze ----

def pagine(app, b):
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    yield lambda: len(_nomi(s())) == 4
    # Rete: i server salvati e la riga per connettersi, anche se la rete non risponde.
    f.regole['server'] = ['smb://nas.local/']
    f.vai(Gio.File.new_for_uri('network:///'))
    yield .5
    e['rete'] = [t for t in b.scritte(s()) if t in ('Rete', 'nas.local', 'smb://nas.local/', 'Connetti a un server…')]
    b.premi('Connetti a un server…', s())
    yield _dialogo(b, 'Connetti a un server')
    f.get_visible_dialog().force_close()
    yield .3
    f.vai(('recenti', 'File recenti'))
    yield .5
    e['conto vuoto'] = f.conto.get_text()
    # Preferiti: cartelle e file insieme.
    f.vai(_file(casa))
    yield lambda: len(_nomi(s())) == 4
    s().scegli({(casa / 'Appunti.txt').as_uri()})
    yield .2
    f.preferito(True)
    s().scegli({(casa / 'Progetti').as_uri()})
    yield .2
    f.preferito(True)
    yield .2
    b.premi('Mostra', f.avviso)
    yield lambda: sorted(_nomi(s())) == ['Appunti.txt', 'Progetti']
    e['preferiti'] = f.titolo.get_text()
    s().scegli({(casa / 'Appunti.txt').as_uri()})
    yield .2
    f.preferito(False)
    yield lambda: _nomi(s()) == ['Progetti']
    # Il cestino mostra subito da dove viene ogni cosa.
    (casa / 'Vecchio.txt').write_text('x')
    _file(casa / 'Vecchio.txt').trash(None)
    f.vai(Gio.File.new_for_uri('trash:///'))
    yield lambda: 'Vecchio.txt' in _nomi(s())
    e['cestino'] = s().vista
    # Selezione multipla: in basso Annulla e Azioni.
    f.vai(_file(casa))
    yield lambda: len(_nomi(s())) == 4
    s().scegli_tutto()
    yield .2
    e['selezione'] = f.conto.get_text().split(' · ')[0]
    b.premi('Azioni…')
    yield lambda: _menu(b)
    _menu(b).popdown()
    yield .3
    b.premi('Annulla selezione')
    yield .2
    e['nessuno'] = len(s().scelti())


def tastiera(app, b):
    e, f = b.esito, b.finestra
    yield .5
    e['tasti'] = {n: app.get_accels_for_action(f'win.{n}') for n in ('esci', 'menu', 'scorciatoie')}
    f.activate_action('win.menu', None)
    yield lambda: _menu(b)
    e['menu largo'] = _menu(b).get_width() >= 238
    e['menu'] = [v for v in _voci(b) if v in ('Aiuto', 'F1', 'Scorciatoie', 'Ctrl+?')]
    b.premi('Aiuto', _menu(b))
    yield _dialogo(b, 'Scorciatoie')
    f.get_visible_dialog().force_close()
    yield .3


def preferenze(app, b):
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    yield lambda: len(_nomi(s())) == 4
    s().cambia_vista('elenco')
    yield .3
    e['piatta'] = not isinstance(s().scelta.get_model(), Gtk.TreeListModel)
    f.preferenze()
    yield _dialogo(b, 'Preferenze')
    d = f.get_visible_dialog()
    for nome, valore in (('Vista ad albero', 'Sì'), ('Creare collegamenti', 'Mostra nel menu'),
                         ('Eliminazione definitiva', 'Mostra nel menu'), ('Conteggio elementi', 'Sempre'),
                         ('Date', 'Complete'), ('Cerca nelle sottocartelle', 'Mai')):
        _tendina(b, d, nome, valore)
    d.force_close()
    yield .5
    e['albero'] = isinstance(s().scelta.get_model(), Gtk.TreeListModel)
    yield lambda: '3 elementi' in b.scritte(s())
    e['date'] = any(t.count('/') == 2 and ':' in t for t in b.scritte(s()))

    def altro():
        s().scegli({(casa / 'Appunti.txt').as_uri()})
        yield .2
        f.menu_file(s().scelti(), 300, 200)
        yield lambda: _menu(b)
        b.premi('Altro', _menu(b))
        yield .2
        e.setdefault('altro', []).append([v for v in _voci(b) if v in ('Crea collegamento', 'Elimina definitivamente…')])
        _menu(b).popdown()
        yield .3
    yield from altro()
    f.nautilus['show-create-link'] = f.nautilus['show-delete-permanently'] = False
    yield from altro()
    f.casella.set_text('uno')
    yield .8
    e['senza sottocartelle'] = _nomi(s())
    f.casella.set_text('')
    yield .4

    # Colonne: solo per questa cartella, poi si torna a quelle di sempre.
    f.scegli_colonne()
    yield _dialogo(b, 'Colonne visibili')
    d = f.get_visible_dialog()
    e['nome fisso'] = not _riga(b, d, 'Nome').get_sensitive()
    _riga(b, d, 'Proprietario').premi()
    _riga(b, d, 'Preferito').premi()
    _riga(b, d, 'Tipo').premi()
    _riga(b, d, 'Applica solo a questa cartella').premi()
    b.premi('Fine', d)
    yield .5
    e['colonne qui'] = [c.get_title() for c in s().lista.get_columns()]
    e['proprietario'] = GLib.get_user_name() in b.scritte(s())
    f.vai(_file(casa / 'Università'))
    yield .2
    s().cambia_vista('elenco')
    yield .3
    e['colonne altrove'] = [c.get_title() for c in s().lista.get_columns()]
    f.vai(_file(casa))
    yield .4
    f.scegli_colonne()
    yield _dialogo(b, 'Colonne visibili')
    b.premi('Ripristina', f.get_visible_dialog())
    yield .4
    e['ripristinate'] = [c.get_title() for c in s().lista.get_columns()]

    # Didascalie: tre posti in ordine.
    f.scegli_didascalie()
    yield _dialogo(b, 'Didascalie delle icone')
    d = f.get_visible_dialog()
    _tendina(b, d, 'Prima', 'Tipo')
    _tendina(b, d, 'Seconda', 'Dimensione')
    b.premi('Fine', d)
    yield .2
    e['didascalie'] = list(f.regole['didascalie'])


def filtri(app, b):
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    yield .4
    f.casella.set_text('a')
    yield lambda: 'Appunti.txt' in _nomi(s())
    f.filtra_tipo()
    yield _dialogo(b, 'Filtra per tipo di file')
    d = f.get_visible_dialog()
    b.tutti(Gtk.Entry, dentro=d)[0].set_text('pdf')
    yield .3
    nome = Gio.content_type_get_description('application/pdf')
    _riga(b, d, nome).premi()
    b.premi('Aggiungi', d)
    yield lambda: _nomi(s()) == ['Relazione.pdf']
    e['etichetta tipo'] = 'PDF  ✕' in b.scritte(s().filtri)
    f.togli_filtro('tipo')
    yield lambda: 'Appunti.txt' in _nomi(s())
    f.filtra_data()
    yield _dialogo(b, 'Filtra per data')
    d = f.get_visible_dialog()
    e['giorno'] = [t for t in b.scritte(d) if t in ('Giorno singolo', 'Intervallo', 'Data', 'Margine', 'Dal', 'Al')]
    _riga(b, d, 'Data').calendario.set_date(GLib.DateTime.new_now_local().add_days(-10))
    _tendina(b, d, 'Margine', '± 3 giorni')
    b.premi('Filtra', d)
    yield lambda: _nomi(s()) == []
    f.filtra_data()
    yield _dialogo(b, 'Filtra per data')
    d = f.get_visible_dialog()
    _riga(b, d, 'Data').calendario.set_date(GLib.DateTime.new_now_local().add_days(-3))
    _tendina(b, d, 'Margine', '± 3 giorni')
    b.premi('Filtra', d)
    yield lambda: 'Appunti.txt' in _nomi(s())
    f.filtra_data()
    yield _dialogo(b, 'Filtra per data')
    d = f.get_visible_dialog()
    b.premi('Intervallo', d)
    yield .2
    e['intervallo'] = [t for t in b.scritte(d) if t in ('Data', 'Margine', 'Dal', 'Al')]
    _riga(b, d, 'Dal').calendario.set_date(GLib.DateTime.new_now_local().add_days(1))
    b.premi('Filtra', d)
    yield .1
    e['rovescio'] = d.sbaglio.get_text()


def permessi(app, b):
    import os
    e, f, casa = b.esito, b.finestra, b.casa
    d_ = casa / 'Università'
    (d_ / 'Dentro').mkdir()
    (d_ / 'Dentro/fondo.txt').write_text('x')
    (d_ / 'script.sh').write_text('#!/bin/sh\n')
    os.chmod(d_ / 'script.sh', 0o755)
    os.chmod(d_, 0o755)
    yield .4
    f.proprieta_di(_file(d_))
    yield _dialogo(b, 'Proprietà')
    d = f.get_visible_dialog()
    yield lambda: any('elementi, ' in t for t in b.scritte(d))
    e['proprieta'] = {n: _riga(b, d, n).get_text().replace('\xa0', ' ') for n in ('Contenuto', 'Posizione', 'Il tuo accesso')}
    b.premi('Cambia permessi ›', d)
    yield _dialogo(b, 'Permessi dei file contenuti')
    d = f.get_visible_dialog()
    e['di partenza'] = [_riga(b, d, n).get_selected_item().get_string() for n in ('Proprietario, cartelle', 'Gruppo, cartelle')]
    for nome, valore in (('Proprietario, file', 'Lettura e scrittura'), ('Proprietario, cartelle', 'Crea ed elimina file'),
                         ('Gruppo, file', 'Sola lettura'), ('Gruppo, cartelle', 'Accesso ai file'),
                         ('Altri, file', 'Nessuno'), ('Altri, cartelle', 'Nessuno')):
        _tendina(b, d, nome, valore)
    b.premi('Cambia', d)
    modi = lambda: [oct(os.stat(p).st_mode & 0o777)[2:] for p in (  # noqa: E731
        d_, d_ / 'Uno.txt', d_ / 'script.sh', d_ / 'Dentro', d_ / 'Dentro/fondo.txt')]
    yield lambda: modi()[-1] == '640'
    yield .2
    e['modi'] = modi()


def archivio(app, b):
    """Password giusta, sbagliata e mancante, su un archivio vero."""
    from gestore_file import operazioni as op
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    assert not op.comprimi([_file(casa / 'Appunti.txt')], _file(casa / 'Progetti'), 'Segreto', 'zip', 'giusta').errori
    f.vai(_file(casa / 'Progetti'))
    yield lambda: _nomi(s()) == ['Segreto.zip']
    f.estrai([_file(casa / 'Progetti/Segreto.zip')], _file(casa / 'Progetti'))
    yield _dialogo(b, 'Archivio protetto')
    d = f.get_visible_dialog()
    b.tutti(Gtk.PasswordEntry, dentro=d)[0].set_text('sbagliata')
    b.premi('Estrai', d)
    yield lambda: f.get_visible_dialog() not in (d, None) and b.scritte(f.get_visible_dialog())
    d = f.get_visible_dialog()
    e['errata'] = d.sbaglio.get_text()
    e['niente resta'] = _nomi(s())
    b.tutti(Gtk.PasswordEntry, dentro=d)[0].set_text('giusta')
    b.premi('Estrai', d)
    yield lambda: (casa / 'Progetti/Segreto/Appunti.txt').exists()
    e['estratto'] = (casa / 'Progetti/Segreto/Appunti.txt').read_text()


def accesso(app, b):
    """Le domande che fanno i dischi cifrati e i server, con i nostri dialoghi."""
    e, f = b.esito, b.finestra
    from gestore_file.accesso import Accesso
    yield .4
    F = Gio.AskPasswordFlags
    risposte = []

    def chiedi(messaggio, bandiere, utente='', dominio='', disco=False):
        a = Accesso(f, disco)
        a.connect('reply', lambda a, r: risposte.append((r.value_nick, a.get_username(), a.get_domain(), a.get_password(),
                                                          a.get_password_save().value_nick)))
        a.emit('ask-password', messaggio, utente, dominio, bandiere)
        return a
    uno = chiedi('Password richiesta per sbloccare il disco\nLUMIX', F.NEED_PASSWORD | F.SAVING_SUPPORTED, disco=True)
    yield _dialogo(b, 'Disco cifrato')
    d = f.get_visible_dialog()
    e['disco'] = [t for t in b.scritte(d) if t in ('Nome utente', 'Dominio', 'Password', 'Ricorda', 'Sblocca')]
    b.tutti(Gtk.PasswordEntry, dentro=d)[0].set_text('aperti')
    _tendina(b, d, 'Ricorda', 'per sempre')
    b.premi('Sblocca', d)
    yield lambda: len(risposte) == 1
    due = chiedi('Accesso a nas.local', F.NEED_PASSWORD | F.NEED_USERNAME | F.NEED_DOMAIN | F.SAVING_SUPPORTED, 'io', 'WORKGROUP')
    yield _dialogo(b, 'Accesso richiesto')
    d = f.get_visible_dialog()
    e['server'] = [t for t in b.scritte(d) if t in ('Nome utente', 'Dominio', 'Password', 'Ricorda', 'Connetti')]
    b.tutti(Gtk.PasswordEntry, dentro=d)[0].set_text('segreta')
    b.premi('Connetti', d)
    yield lambda: len(risposte) == 2
    tre = chiedi('Accesso a nas.local', F.NEED_PASSWORD)
    yield _dialogo(b, 'Accesso richiesto')
    f.get_visible_dialog().force_close()
    yield lambda: len(risposte) == 3
    e['risposte'] = [list(r) for r in risposte]
    quattro = Accesso(f)
    quattro.connect('reply', lambda a, r: risposte.append((r.value_nick, a.get_choice())))
    quattro.emit('ask-question', 'Il disco è in uso\nVuoi staccarlo lo stesso?', ['Stacca lo stesso', 'Annulla'])
    yield _dialogo(b, 'Il disco è in uso')
    b.premi('Stacca lo stesso', f.get_visible_dialog())
    yield lambda: len(risposte) == 4
    e['domanda'] = list(risposte[-1])
    del uno, due, tre


def formatta(app, b):
    """Dalla finestra di File, con lo UDisks2 finto sul bus privato: nessun disco vero."""
    import os
    import sys
    from pathlib import Path
    e, f, registro = b.esito, b.finestra, b.base / 'udisks.json'
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    subprocess.Popen([sys.executable, str(Path(__file__).with_name('finto_udisks.py')), str(registro)])
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    yield lambda: bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'NameHasOwner',
                                GLib.Variant('(s)', ('org.freedesktop.UDisks2',)), None, 0, -1, None).unpack()[0]
    assert Gio.bus_get_sync(Gio.BusType.SYSTEM, None).get_guid() == bus.get_guid(), 'bus vero: mi fermo'
    f.dischi_di_sistema('/dev/finto-sistema')
    yield _dialogo(b, 'Non si può formattare')
    f.get_visible_dialog().force_close()
    yield .3
    f.dischi_di_sistema('/dev/finto-chiavetta')
    yield _dialogo(b, 'Formatta «Disco dati»')
    d = f.get_visible_dialog()
    nome, conferma = b.tutti(Gtk.Entry, dentro=d)
    nome.set_text('Vacanze')
    conferma.set_text('Disco dati')
    b.premi('Formatta', d)
    yield lambda: 'Apri' in b.scritte(f.avviso)
    e['avviso'] = b.scritte(f.avviso)
    e['registro'] = registro.read_text()


def staccato(app, b):
    """Il posto che si sta guardando sparisce: cartella eliminata, disco vero (di GVfs) smontato."""
    import shutil
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    f.vai(_file(casa / 'Università'))
    yield lambda: len(_nomi(s())) == 3
    shutil.rmtree(casa / 'Università')
    yield lambda: 'La cartella è stata spostata o eliminata' in b.scritte(s().stato)
    b.premi('Cartella superiore', s())
    yield lambda: len(_nomi(s())) == 3
    from gestore_file import operazioni as op
    op.comprimi([_file(casa / 'Appunti.txt'), _file(casa / 'Relazione.pdf')], _file(casa), 'Disco', 'zip')
    # Un indirizzo che non si collega mai: si dice, non si riprova all'infinito.
    uri = GLib.uri_escape_string((casa / 'Disco.zip').as_uri(), None, False)
    f.vai(Gio.File.new_for_uri('archive://' + uri))
    yield lambda: 'Non si riesce ad aprire' in b.scritte(s().stato)
    dentro = Gio.File.new_for_uri('archive://' + GLib.uri_escape_string(uri, None, False))
    f.collega(dentro, s(), vai=True)
    yield lambda: len(_nomi(s())) == 2
    e['montato'] = any('Disco' in t for t in b.scritte(f.laterale))
    fuori = subprocess.Popen(['gio', 'mount', '-u', dentro.get_uri()])
    yield lambda: 'Il disco è stato scollegato' in b.scritte(s().stato)
    yield lambda: fuori.poll() is not None
    e['pulsanti'] = [t for t in b.scritte(s().stato) if t in ('Riprova', 'Cartella personale')]
    b.premi('Cartella personale', s().stato)
    yield lambda: 'Appunti.txt' in _nomi(s())


def errori(app, b):
    """Un file che non si copia: Salta, Riprova, Annulla. E due copie, una dopo l'altra."""
    import os
    import threading
    e, f, casa = b.esito, b.finestra, b.casa
    (casa / 'Molti').mkdir()
    for n in 'abcd':
        (casa / 'Molti' / n).write_text(n)
    os.chmod(casa / 'Molti/b', 0)
    os.chmod(casa / 'Molti/c', 0)
    yield .4
    f.trasferisci('copia', [_file(casa / 'Molti')], _file(casa / 'Progetti'))
    yield _dialogo(b, 'Non riesco a copiare un file')
    d = f.get_visible_dialog()
    e['domanda'] = [t for t in b.scritte(d) if t in ('Annulla', 'Salta', 'Riprova')]
    os.chmod(casa / 'Molti/b', 0o644)
    b.premi('Riprova', d)
    yield lambda: f.get_visible_dialog() not in (d, None) and b.scritte(f.get_visible_dialog())
    e['riprovato'] = (casa / 'Progetti/Molti/b').exists() or not (casa / 'Molti/b').exists()
    b.premi('Salta', f.get_visible_dialog())
    yield _dialogo(b, 'Non tutto è riuscito')
    e['copiati'] = sorted(p.name for p in (casa / 'Progetti/Molti').iterdir())
    f.get_visible_dialog().force_close()
    yield .3
    f.trasferisci('copia', [_file(casa / 'Molti')], _file(casa / 'Università'))
    yield _dialogo(b, 'Non riesco a copiare un file')
    b.premi('Annulla', f.get_visible_dialog())
    yield lambda: f.avviso.get_reveal_child() and b.scritte(f.avviso)[0] == 'Operazione annullata'

    # In coda: la seconda comincia quando la prima ha finito.
    via, passi = threading.Event(), []
    from gestore_file import operazioni as op

    def lunga(ann, avanza, *_):
        passi.append('prima inizia')
        avanza(300, 1000)
        via.wait(20)
        passi.append('prima finisce')
        return op.Esito()
    f.lavora('Copia in Progetti', lunga, 'Copia', coda=True)
    yield .1
    f.lavora('Copia in Università', lambda *_: passi.append('seconda') or op.Esito(), 'Copia', coda=True)
    yield .3
    e['in attesa'] = list(passi)
    yield lambda: 'Dettagli' in b.scritte(f.avviso)
    b.premi('Dettagli', f.avviso)
    yield _dialogo(b, 'Operazioni sui file')
    yield .2
    e['operazioni'] = b.scritte(f.get_visible_dialog())
    b.premi('Metti in pausa', f.get_visible_dialog())
    yield .2
    e['pausa'] = 'Riprendi' in b.scritte(f.get_visible_dialog())
    b.premi('Riprendi', f.get_visible_dialog())
    via.set()
    yield lambda: len(passi) == 3
    e['ordine'] = passi


def etichette(app, b):
    """Un altro programma sposta il file: l'etichetta lo segue appena lo si rivede."""
    e, f, casa, s = b.esito, b.finestra, b.casa, b.finestra.scheda
    yield lambda: len(_nomi(s())) == 4
    f.etichetta([_file(casa / 'Appunti.txt')], 'Studio', True)
    yield .3
    (casa / 'Appunti.txt').rename(casa / 'Progetti/Spostato.txt')
    f.vai(_file(casa / 'Progetti'))
    yield lambda: _nomi(s()) == ['Spostato.txt']
    yield .3
    e['segue'] = f.etichette.di(_file(casa / 'Progetti/Spostato.txt'))
    f.vai(('etichetta', 'Studio'))
    yield lambda: _nomi(s()) == ['Spostato.txt']
    e['vecchia via'] = f.etichette.di(_file(casa / 'Appunti.txt'))


def stretta(app, b):
    """Sotto 720 la barra laterale sta dietro un pulsante."""
    e, f = b.esito, b.finestra
    yield .5
    e['larga'] = [f.laterale.get_visible(), f.b_laterale.get_visible()]
    f.set_default_size(600, 500)
    yield .6
    e['stretta'] = [f.laterale.get_visible(), f.b_laterale.get_visible()]
    b.premi('Barra laterale')
    yield .3
    e['aperta'] = f.laterale.get_visible()
