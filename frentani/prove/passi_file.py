"""Quello che si fa davvero con File, comandato dall'interno (vedi banco.py)."""
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk  # noqa: E402


def _file(percorso):
    return Gio.File.new_for_path(str(percorso))


def _nomi(scheda):
    return [i.get_display_name() for i in scheda.tutti()]


def prova(app, b):
    e, casa = b.esito, b.casa
    f = b.finestra
    s = f.scheda
    yield lambda: len(_nomi(s())) == 7
    e['ordine'] = _nomi(s())

    # Cartelle recenti: solo quelle aperte davvero, la più nuova in alto.
    for nome in ('Progetti', 'Università'):
        f.vai(_file(casa / nome))
        yield .2
    e['recenti'] = [Path(u).name for u in f.regole['cartelle-recenti']]
    e['laterale'] = b.scritte(f.laterale)
    s().torna()
    yield .2
    e['indietro'] = f.titolo.get_text()
    f.vai(_file(casa))
    yield .3

    # Etichette: messa dal menu, si ritrova nella barra laterale.
    s().scegli({(casa / 'Appunti.txt').as_uri()})
    yield .1
    f.etichetta([_file(casa / 'Appunti.txt')], 'Studio', True)
    yield .2
    b.premi('Studio', f.laterale)
    yield lambda: _nomi(s()) == ['Appunti.txt']
    e['etichetta'] = _nomi(s())
    f.rinomina_ora = None
    s().scegli({(casa / 'Appunti.txt').as_uri()})
    yield .1

    # Rinominare: il nome già usato si ferma nel dialogo, l'etichetta segue il file.
    f.vai(_file(casa))
    yield .3
    s().scegli({(casa / 'Appunti.txt').as_uri()})
    yield .1
    f.rinomina()
    yield .5
    d = f.get_visible_dialog()
    campo = next(c for c in b.tutti(Gtk.Entry, dentro=d))
    e['nome scelto'] = campo.get_text()[slice(*campo.get_selection_bounds()[-2:])]
    campo.set_text('Relazione.pdf')
    b.premi('Rinomina', d)
    yield .2
    e['nome usato'] = d.sbaglio.get_text()
    campo.set_text('Note.txt')
    b.premi('Rinomina', d)
    yield lambda: (casa / 'Note.txt').exists() and 'Note.txt' in _nomi(s())
    e['etichetta segue'] = f.etichette.di(_file(casa / 'Note.txt'))

    # Cestino e Annulla.
    s().scegli({(casa / 'Note.txt').as_uri()})
    yield .1
    f.cestina()
    yield lambda: not (casa / 'Note.txt').exists() and f.avviso.get_reveal_child()
    e['avviso'] = b.scritte(f.avviso)
    b.premi('Annulla', f.avviso)
    yield lambda: (casa / 'Note.txt').exists()

    # Copia e incolla in un'altra cartella, due volte: la seconda chiede.
    for volta in (1, 2):
        f.vai(_file(casa))
        yield .3
        s().scegli({(casa / 'Relazione.pdf').as_uri()})
        yield .1
        f.copia()
        f.vai(_file(casa / 'Progetti'))
        yield .3
        f.incolla()
        if volta == 1:
            yield lambda: (casa / 'Progetti/Relazione.pdf').exists()
            (casa / 'Progetti/Relazione.pdf').write_text('mia')
        else:
            yield lambda: f.get_visible_dialog() is not None
            yield .2
            e['conflitto'] = b.scritte(f.get_visible_dialog())
            b.premi('Tieni entrambi', f.get_visible_dialog())
            yield lambda: len(list((casa / 'Progetti').glob('Relazione*'))) == 2
            e['il mio resta'] = (casa / 'Progetti/Relazione.pdf').read_text()

    # Taglia e incolla sposta.
    f.vai(_file(casa))
    yield .3
    s().scegli({(casa / 'Bilancio.ods').as_uri()})
    yield .1
    f.taglia()
    f.vai(_file(casa / 'Università'))
    yield .3
    f.incolla()
    yield lambda: (casa / 'Università/Bilancio.ods').exists() and not (casa / 'Bilancio.ods').exists()

    # Colonne: un clic apre la cartella accanto, un file mostra i suoi dati.
    f.vai(_file(casa))
    yield .3
    s().cambia_vista('colonne')
    yield .3
    colonna = s().colonne[-1]['scelta']
    colonna.set_selected(next(i for i in range(colonna.get_n_items())
                              if colonna.get_item(i).get_display_name() == 'Progetti'))
    yield .4
    e['colonne'] = len(s().colonne)
    e['luogo'] = f.titolo.get_text()
    s().scegli({(casa / 'Progetti/Relazione.pdf').as_uri()})
    yield .3
    e['dati'] = b.scritte(s().dati)[0]
    s().su()
    yield .4
    e['dopo su'] = [f.titolo.get_text(), len(s().colonne)]

    # La vista si ricorda per cartella: qui colonne, altrove quella generale.
    f.vai(_file(casa / 'Università'))
    yield .2
    e['altra vista'] = s().vista
    f.vai(_file(casa))
    yield .2
    e['vista ricordata'] = s().vista
    s().cambia_vista('galleria')
    yield .4
    e['galleria'] = len(b.scritte(s().lato)) > 1
    s().cambia_vista('elenco')
    yield .3
    f.ordina('dimensione', True)
    yield .3
    e['per dimensione'] = [n for n in _nomi(s()) if '.' in n][0]
    f.ordina('nome', False)
    f.cambia_nascosti()
    yield .4
    e['nascosti'] = '.segreto' in _nomi(s())
    f.cambia_nascosti()

    # Ricerca nelle sottocartelle, senza maiuscole né accenti.
    s().cambia_vista('icone')
    yield .2
    f.casella.set_text('universita')
    yield lambda: 'Università' in _nomi(s())
    f.casella.set_text('bilancio')
    yield lambda: _nomi(s()) == ['Bilancio.ods']
    e['cerca dove'] = b.scritte(s().lista)[-1]
    f.casella.set_text('')
    yield .4
    e['fine ricerca'] = f.titolo.get_text()

    # Schede.
    f.nuova_scheda(_file(casa / 'Progetti'))
    yield .3
    e['schede'] = f.schede.get_n_pages()
    f.lookup_action('chiudi').activate(None)
    yield .3
    e['schede dopo'] = f.schede.get_n_pages()

    # Cartella vuota, negata, sparita.
    (casa / 'Vuota').mkdir()
    (casa / 'Chiusa').mkdir(mode=0)
    f.vai(_file(casa / 'Vuota'))
    yield .5
    e['vuota'] = b.scritte(s().stato)
    f.vai(_file(casa / 'Chiusa'))
    yield .5
    e['negata'] = b.scritte(s().stato)
    f.vai(_file(casa / 'Mai esistita'))
    yield .5
    e['sparita'] = b.scritte(s().stato)[0]

    # Nuova cartella e creazione dal menu dello sfondo.
    f.vai(_file(casa))
    yield .3
    f.nuova_cartella()
    yield .4
    b.premi('Crea', f.get_visible_dialog())
    yield lambda: (casa / 'Senza titolo').is_dir()
    f.menu_sfondo(400, 300)
    yield .3
    menu = b.tutti(Gtk.Popover, 'menu-frentani')[0]
    e['menu sfondo'] = b.scritte(menu)
    b.premi('Vista e ordinamento', menu)
    yield .2
    e['sottomenu'] = b.scritte(menu)[0]
    menu.popdown()
    yield .2
    GLib.usleep(1)


def grande(app, b):
    """10.000 elementi: la cartella si apre e si scorre."""
    import time
    f = b.finestra
    yield .2
    inizio = time.monotonic()
    f.vai(_file(b.casa / 'Tanti'))
    yield lambda: f.scheda().scelta.get_n_items() == 10000
    b.esito['secondi'] = time.monotonic() - inizio
    yield .3
    inizio = time.monotonic()
    f.scheda()._mostra_posto(9999)
    yield .05
    b.esito['scorri'] = time.monotonic() - inizio
    b.esito['ultimo'] = f.scheda().tutti()[-1].get_display_name()
    # Cambiando cartella le icone di quella prima si liberano.
    import gc
    from gestore_file.scheda import Icona
    for _ in range(3):
        f.vai(_file(b.casa))
        yield .3
        f.vai(_file(b.casa / 'Tanti'))
        yield lambda: f.scheda().scelta.get_n_items() == 10000
    yield .3
    gc.collect()
    b.esito['icone vive'] = sum(isinstance(o, Icona) for o in gc.get_objects())
    # E chiudendo la finestra: File resta acceso, pronto per la prossima.
    altra = app._finestra(_file(b.casa / 'Tanti'))
    yield 1
    b.esito['icone in due'] = sum(isinstance(o, Icona) for o in gc.get_objects())
    altra.close()
    yield .3
    gc.collect()
    b.esito['icone dopo'] = sum(isinstance(o, Icona) for o in gc.get_objects())
