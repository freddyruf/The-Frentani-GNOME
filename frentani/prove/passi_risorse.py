"""Gira dentro Risorse: usa solo processi creati qui."""
import os
import subprocess


def prova(app, b):
    from risorse import dati
    f, e = b.finestra, b.esito
    segno = f'bersaglio-{os.getpid()}'  # Unico: la shell che lancia le prove non deve contenerlo.
    figlio = subprocess.Popen(['python3', '-c', 'import time; time.sleep(99)', segno])
    sordo = subprocess.Popen(['python3', '-c', 'import signal,time; signal.signal(15, signal.SIG_IGN); time.sleep(99)',
                              'frentani-sordo'])

    def scegli(testo, pid):
        f.vai('processi')
        f.casella.set_text(testo)
        f._cercato()
        for n in range(f.elenco_processi.ordinate.get_n_items()):
            if f.elenco_processi.ordinate.get_item(n).dato.pid == pid:
                f.elenco_processi.selezione.set_selected(n)
        assert f.scelta and f.scelta.pid == pid, (pid, f.scelta, b.scritte())
    try:
        yield 1
        e['voci'] = b.scritte(f.lista)[::2]
        f.vai('processi')
        yield .5
        e['tutti'] = f.elenco_processi.ordinate.get_n_items() - len(os.listdir('/proc')) > -200
        e['ordinati'] = [f.elenco_processi.ordinate.get_item(n).dato.memoria for n in range(20)]
        scegli(segno, figlio.pid)
        yield .3
        e['ricerca'] = f.sotto.get_text().replace(segno, 'X')
        e['pulsanti'] = [t for t in ('Informazioni', 'Priorità', 'Azioni ⌃', 'Termina') if t in b.scritte()]
        f.battito(ripeti=False)
        e['scelta resta'] = f.scelta.pid == figlio.pid
        b.premi('Priorità')
        yield .3
        b.premi('Bassa', f.get_visible_dialog())
        yield .5
        e['nice'] = os.getpriority(os.PRIO_PROCESS, figlio.pid)
        f.affinita()
        yield .3
        b.premi('Nessuno', f.get_visible_dialog())
        b.premi('Applica', f.get_visible_dialog())
        e['nessun core'] = 'Serve almeno un core.' in b.scritte(f.get_visible_dialog())
        b.tutti(classe='core', dentro=f.get_visible_dialog())[1].set_active(True)
        b.premi('Applica', f.get_visible_dialog())
        yield .4
        e['core'] = sorted(os.sched_getaffinity(figlio.pid))
        f.lookup_action('sospendi').activate(None)
        yield .5
        e['sospeso'] = [t for t in b.scritte() if 'Sospesa' in t][:1]
        f.lookup_action('continua').activate(None)
        yield .5
        f.termina()
        yield .3
        e['conferma'] = b.scritte(f.get_visible_dialog())
        e['vivo prima'] = figlio.poll() is None
        b.premi('Termina', f.get_visible_dialog())
        yield .6
        e['finito'] = figlio.poll()
        scegli('frentani-sordo', sordo.pid)
        f.termina()
        yield .3
        b.premi('Termina', f.get_visible_dialog())
        yield lambda: 'Forza chiusura' in b.scritte()
        b.premi('Forza chiusura')
        yield lambda: sordo.poll() is not None
        e['forzato'] = sordo.poll()
        # Il desktop avverte, il processo 1 non si tocca.
        processi = f.sistema.processi()
        f.scelta = next(p for p in processi if p.nome == 'gnome-shell')
        f.termina()
        yield .3
        e['sessione'] = b.scritte(f.get_visible_dialog())[1]
        f.get_visible_dialog().close()
        yield .4
        f.scelta = next(p for p in processi if p.pid == 1)
        f.termina()
        yield .3
        e['processo uno'] = f.get_visible_dialog() is None
        f.casella.set_text('nulla-' + str(os.getpid() * 7))
        f._cercato()
        yield .3
        e['nessun risultato'] = [t for t in b.scritte() if 'Nessun' in t]
        f.fine_ricerca()
        e['pagine'] = {}
        for v in list(f.voci)[2:] + ['core']:
            f.vai(v)
            yield .3
            e['pagine'][v] = b.scritte(f.contenuto)
        # Una scheda che non è amdgpu non dà percentuale né sensori: si dice, non si scrive 0.
        vere, finta = f.sistema.schede, b.base / 'scheda'
        finta.mkdir()
        f.sistema.schede = lambda: [(finta, 'i915')]
        f.battito(ripeti=False)
        f.vai('cpu')
        f.contenuto.remove(f.pagine.pop('gpu0')[0])  # Era costruita per la scheda vera.
        f.vai('gpu0')
        f.battito(ripeti=False)
        yield .3
        e['altra scheda'] = b.scritte(f.contenuto)
        b.foto('altra-scheda')
        f.sistema.schede = vere
        f.vai('cpu')
        f.contenuto.remove(f.pagine.pop('gpu0')[0])
        f.battito(ripeti=False)
        f.vai('memoria')
        m = dati.Sistema().memoria()
        e['memoria'] = [f.unita.byte(m['totale']), f.sotto.get_text()]
        azioni = [f'win.{n}' for n in f.list_actions()]
        e['tasti'] = [any(t in app.get_accels_for_action(a) for a in azioni) for t in ('F1', 'F10', '<Control>q')]
        app.regole['dati-binari'] = True
        app.regole['colonne-app'] = ['cpu', 'gpu']
        yield .5
        e['binarie'] = f.adesso.get_text()
        f.vai('app')
        yield .5
        e['colonne'] = [c.get_title() for c in f.elenco_app.vista.get_columns()]
        e['sistema spento'] = None
        for n in range(f.elenco_app.ordinate.get_n_items()):
            if f.elenco_app.ordinate.get_item(n).dato.id == '':
                f.elenco_app.selezione.set_selected(n)
                e['sistema spento'] = not f.fila_app[1].get_sensitive()
        f.informazioni()
        yield .4
        e['info'] = [t for t in b.scritte(f.get_visible_dialog()) if t in ('Processo principale', 'Swap', 'Avviata da')]
    finally:
        for p in (figlio, sordo):
            p.kill()
            p.wait()


def core(app, b):
    """Su uno schermo da 1366x768 il ritorno ai totali si vede senza scorrere."""
    f = b.finestra
    yield 1
    f.vai('core')
    yield .5
    torna = next(t for t in b.tutti() if getattr(t, 'get_label', lambda: '')() == '‹ Totale')
    ok, r = torna.compute_bounds(f)
    b.esito['fondo'] = [ok, r.get_y() + r.get_height(), f.get_height()]
    b.foto('core')
