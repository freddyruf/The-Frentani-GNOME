"""Raccoglie tutto quello che Impostazioni mostra: ogni pagina e il dialogo dietro ogni riga. Con i servizi finti."""
import subprocess


def raccogli(app, b):
    from gi.repository import Gtk
    from impostazioni import finestra, pezzi
    f, visto = b.finestra, b.esito
    # Si leggono solo comandi innocui: quelli che cambiano il sistema chiederebbero la password all'utente vero.
    vero = subprocess.run

    def run(comando, *a, **k):
        if any(c in str(comando) for c in ('pkexec', 'sudo', 'systemctl', 'lpadmin')):
            raise OSError('non in prova')
        return vero(comando, *a, **k)
    subprocess.run = run
    pezzi.apri_app = lambda *a, **k: None
    for m in vars(finestra).values():
        for nome in ('apri', 'apri_gnome'):
            if hasattr(m, '__file__') and hasattr(m, nome):
                setattr(m, nome, lambda *a, **k: None)
    argomenti = {'app': 'org.gnome.Nautilus.desktop', 'notifiche-app': 'org.gnome.Nautilus.desktop', 'user': 1001}

    def tutto(w):
        testi = b.scritte(w)
        for c in b.tutti(Gtk.Widget, dentro=w):
            if c.get_mapped():
                testi += [t for t in (c.get_tooltip_text(), getattr(c, 'nome', None), c.get_placeholder_text() if hasattr(c, 'get_placeholder_text') else None) if isinstance(t, str)]
                if isinstance(c, Gtk.DropDown):
                    m = c.get_model()
                    testi += [m.get_string(i) for i in range(min(m.get_n_items(), 200))] if isinstance(m, Gtk.StringList) else []
        return testi

    def chiudi():
        while f.get_visible_dialog():
            f.get_visible_dialog().force_close()
    for nome, voce in list(pezzi.ELENCO.items()):
        if voce.disegna is None or nome in ('print-queue', 'color-info'):
            continue
        qui = visto[nome] = [voce.titolo]
        try:
            f.vai(nome, argomenti.get(nome))
        except Exception as x:
            qui.append(f'ROTTA {x}')
            continue
        yield .5
        qui += tutto(f.posto)
        quante = sum(1 for w in b.tutti(Gtk.Button, classe='riga', dentro=f.posto))
        for i in range(min(quante, 45)):
            righe = b.tutti(Gtk.Button, classe='riga', dentro=f.posto)
            if i >= len(righe) or not righe[i].get_sensitive():
                continue
            try:
                righe[i].emit('clicked')
            except Exception as x:
                qui.append(f'ROTTA {x}')
            yield .12
            if f.get_visible_dialog():
                qui += tutto(f.get_visible_dialog())
                chiudi()
            if f.pagina is None or f.pagina.voce.nome != nome:
                f.vai(nome, argomenti.get(nome))
                yield .25
        for tasto in [t for t in b.tutti(Gtk.Button, dentro=f.posto) if t.get_label() and t.get_label().endswith('…')]:
            tasto.emit('clicked')
            yield .12
            if f.get_visible_dialog():
                qui += tutto(f.get_visible_dialog())
                chiudi()
        visto[nome] = sorted(set(qui))
