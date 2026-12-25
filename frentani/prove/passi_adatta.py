"""Gira dentro ogni app: caratteri, finestra e scritte con le impostazioni di un altro utente."""


def misura(b):
    from gi.repository import Gtk, Pango
    f = b.finestra
    larga, male = f.get_width(), []
    for e in b.tutti(Gtk.Label):
        if not e.get_mapped() or not e.get_text().strip():
            continue
        scorre, su = False, e
        while su := su.get_parent():
            scorre = scorre or isinstance(su, Gtk.ScrolledWindow)
        dentro, r = e.compute_bounds(f)
        # Le parole vere dentro la loro casella, e la casella dentro la finestra.
        l, a = e.get_layout().get_pixel_size()
        scala = r.get_width() / max(1, e.get_width())
        if a > e.get_height() + 2 or (l > e.get_width() + 2 and e.get_ellipsize() == Pango.EllipsizeMode.NONE):
            male.append(f'tagliato «{e.get_text()[:40]}» {e.get_width()}×{e.get_height()} vuole {l}×{a}')
        # Sul Giradischi le scritte sono stampate: mai con i puntini.
        if f.has_css_class('giradischi') and e.get_layout().is_ellipsized():
            male.append(f'troncato «{e.get_text()[:40]}»')
        if not scorre and (r.get_x() < -2 or r.get_x() + e.get_width() * scala > larga + 2):
            male.append(f'fuori «{e.get_text()[:40]}»')
    return male


def carattere(e):
    d = e.get_pango_context().get_font_description()
    return [d.get_family(), round(d.get_size() / 1024 * (96 / 72 if not d.get_size_is_absolute() else 1), 1)]


def pagine(app, f):
    if app.get_application_id().endswith('Risorse'):
        return list(f.voci)
    if app.get_application_id().endswith('Impostazioni'):
        from impostazioni.pezzi import ELENCO
        return [n for n, v in ELENCO.items() if v.disegna and not v.di_chi]
    return []


def prova(app, b):
    from gi.repository import Gtk
    yield 1.2
    f, e = b.finestra, b.esito
    b.foto('inizio')
    schermo = f.get_display().get_monitors().get_item(0).get_geometry()
    e['schermo'] = [schermo.width, schermo.height]
    e['minima'] = [f.measure(Gtk.Orientation.HORIZONTAL, -1)[0], f.measure(Gtk.Orientation.VERTICAL, -1)[0]]
    e['finestra'] = [f.get_width(), f.get_height()]
    e['caratteri'] = {str(carattere(s)): s.get_text()[:30] for s in b.tutti(Gtk.Label) if s.get_mapped() and s.get_text()}
    e['male'] = {'inizio': misura(b)}
    for nome in pagine(app, f):
        f.vai(nome)
        yield .4
        b.foto(f'pagina-{nome}')
        e['male'][nome] = misura(b)
