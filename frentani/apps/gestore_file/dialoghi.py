"""I dialoghi di File. Ogni funzione riceve la finestra e ne apre uno."""
import os
import stat

from gi.repository import Gdk, Gio, GLib, Gtk

from comune import Dialogo, Levetta, campo, in_fondo, riga, scatola, svuota, tasto, tendina, testo

from . import modello as m
from . import operazioni as op
from testi import _, ngettext


def _quanti(file):
    return f'«{op.nome(file[0])}»' if len(file) == 1 else ngettext('{} elemento', '{} elementi', len(file)).format(len(file))


def _quanti_nomi(file):
    return f'«{GLib.filename_display_name(file[0].get_basename())}»' if len(file) == 1 else ngettext('{} elemento', '{} elementi', len(file)).format(len(file))


def nome(finestra, titolo, valore, verbo, fatto):
    """Chiede un nome; fatto(nome) può restituire il testo di un errore."""
    c = campo(valore)

    def ok():
        scritto = c.get_text()
        errore = op.errore_nome(scritto) or fatto(scritto)
        return dialogo.errore(errore)

    def cambia(*__):
        scritto = c.get_text()
        dialogo.errore(_('Comincia con un punto: sarà un elemento nascosto.') if scritto.startswith('.')
                       and not valore.startswith('.') else None)
    dialogo = Dialogo(titolo, corpo=[riga(_('Nome'), c)],
                      pulsanti=[(_('Annulla'), None, ''), (verbo, ok, 'primario')], fuoco=c)
    c.connect('changed', cambia)
    dialogo.present(finestra)
    # Dopo che il dialogo ha dato il fuoco al campo, che seleziona tutto.
    GLib.timeout_add(60, lambda: c.select_region(0, len(op.dividi(valore)[0])) and None)
    return dialogo


def rinomina_serie(finestra, file):
    nomi = [op.nome(f) for f in file]
    modello, trova, metti = campo('[nome] [n]'), campo(), campo()
    anteprima = testo('', 'secondario', lines=4, wrap=True)

    def nuovi():
        return op.nomi_nuovi(nomi, modello.get_text(), trova.get_text(), metti.get_text())

    def mostra(*__):
        attesi = nuovi()
        anteprima.set_text('\n'.join(f'{a}  →  {b}' for a, b in list(zip(nomi, attesi))[:3])
                           + ('\n…' if len(nomi) > 3 else ''))
        sbaglio = next((op.errore_nome(n) for n in attesi if op.errore_nome(n)), None)
        dialogo.errore(sbaglio or (_('Due elementi avrebbero lo stesso nome.') if len(set(attesi)) < len(attesi) else None))

    def usa_trova(*_):
        if trova.get_text():
            modello.set_text('')
        mostra()

    def ok():
        esito = op.rinomina(file, nuovi())
        if esito.errori:
            return dialogo.errore(esito.errori[0][1])
        finestra.finita(_('Rinomina'), esito)
        return None
    dialogo = Dialogo(_('Rinomina {} elementi').format(len(file)),
                      _('Usa un modello oppure trova e sostituisci. Nel modello: [n] numero, [nome] nome di prima, [data] oggi.'),
                      [riga(_('Modello'), modello), riga(_('Trova'), trova), riga(_('Sostituisci'), metti), anteprima],
                      [(_('Annulla'), None, ''), (_('Rinomina'), ok, 'primario')], fuoco=modello)
    modello.connect('changed', mostra)
    trova.connect('changed', usa_trova)
    metti.connect('changed', mostra)
    mostra()
    dialogo.present(finestra)


def conflitto(finestra, origine, dest, cartelle, rispondi):
    tutti = Gtk.CheckButton(label=_('Applica a tutti'))

    def dati(file):
        try:
            info = m.info_di(file)
        except GLib.Error:
            return '—'
        grande = '' if info.get_file_type() == m.CARTELLA else GLib.format_size(info.get_size()) + ' · '
        return grande + m.data_breve(m.momento(info)).lower()
    risposta = ['salta']

    def scegli(cosa):
        def fai():
            risposta[0] = cosa
        return fai
    dialogo = Dialogo(_('Unire le cartelle?') if cartelle else _('Sostituire il file?'),
                      _('«{}» esiste già in questa cartella.').format(op.nome(dest))
                      + ('' if cartelle else _(' Quello sostituito va nel cestino.')),
                      [riga(_('Esistente'), dati(dest)), riga(_('Nuovo'), dati(origine)), tutti],
                      [(_('Annulla'), scegli('annulla'), ''), (_('Salta'), scegli('salta'), ''),
                       (_('Tieni entrambi'), scegli('entrambi'), ''),
                       (_('Unisci'), scegli('unisci'), 'primario') if cartelle
                       else (_('Sostituisci'), scegli('sostituisci'), 'primario')], larga=480)
    salta = dialogo.get_child().get_last_child().get_first_child().get_next_sibling()
    dialogo.set_focus(salta)
    # Chiudere con Esc vale Salta: è la scelta che non tocca niente.
    dialogo.connect('closed', lambda *_: rispondi((risposta[0], tutti.get_active())))
    dialogo.present(finestra)


def conferma(finestra, titolo, spiega, verbo, azione, distrugge=True):
    Dialogo(titolo, spiega, pulsanti=[(_('Annulla'), None, ''), (verbo, azione, 'distruttivo' if distrugge else 'primario')]
            ).present(finestra)


def errori(finestra, titolo, elenco):
    righe = [testo(f'{op.nome(f)}: {motivo}', wrap=True, lines=3, tooltip_text=f.get_parse_name()) for f, motivo in elenco[:50]]
    Dialogo(titolo, _('Gli altri elementi sono a posto.') if len(elenco) > 1 else '', righe).present(finestra)


def apri_con(finestra, info):
    mime = info.get_content_type()
    app = {a.get_id(): a for a in Gio.AppInfo.get_recommended_for_type(mime) + Gio.AppInfo.get_fallback_for_type(mime)}
    di_serie = Gio.AppInfo.get_default_for_type(mime, False)
    tutte = list(app.values()) or [a for a in Gio.AppInfo.get_all() if a.should_show()]
    elenco = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
    elenco.add_css_class('scelte')

    def riempi(app_):
        elenco.remove_all()
        for a in app_:
            r = scatola(False, 13, Gtk.Image(gicon=a.get_icon(), pixel_size=21), testo(a.get_name(), hexpand=True))
            if di_serie and a.equal(di_serie):
                r.append(testo(_('predefinita ✓'), 'secondario'))
            fila = Gtk.ListBoxRow(child=r)
            fila.app = a
            elenco.append(fila)
        elenco.select_row(elenco.get_row_at_index(0))
    riempi(tutte)
    sempre = Gtk.CheckButton(label=_('Usa sempre per questo tipo di file'))
    altre = tasto(_('Mostra tutte le applicazioni'), None, lambda: riempi(sorted(
        (a for a in Gio.AppInfo.get_all() if a.should_show()), key=lambda a: a.get_name().casefold())), 'text-button')

    def ok():
        scelta = elenco.get_selected_row()
        if not scelta:
            return dialogo.errore(_('Scegli un’applicazione.'))
        if sempre.get_active():
            scelta.app.set_as_default_for_type(mime)
        finestra.lancia(scelta.app, [m.file_di(i) for i in finestra.scheda().scelti()] or [m.file_di(info)])
        return None
    dialogo = Dialogo(_('Apri con'), _('Scegli l’applicazione per i file {}.').format(m.tipo_breve(mime)), [elenco, altre, sempre],
                      [(_('Annulla'), None, ''), (_('Apri'), ok, 'primario')])
    elenco.connect('row-activated', lambda *_: dialogo._premi(ok))
    dialogo.present(finestra)


def comprimi(finestra, file):
    base = op.dividi(op.nome(file[0]))[0] if len(file) == 1 else _('Archivio')
    c, tipi, parola = campo(base), ['zip', 'tar.xz', '7z'], campo(password=True)
    riga_parola = riga(_('Password'), parola)
    formato = tendina(['.zip', '.tar.xz', '.7z'], cambia=lambda n: riga_parola.set_visible(n == 0))

    def ok():
        errore = op.errore_nome(c.get_text())
        if errore:
            return dialogo.errore(errore)
        nome_, tipo, segreto = c.get_text(), tipi[formato.get_selected()], parola.get_text()
        finestra.lavora(_('Compressione di {}').format(_quanti(file)), lambda ann, *_: op.comprimi(
            file, file[0].get_parent(), nome_, tipo, segreto if tipo == 'zip' else '', ann), _('Compressione'), coda=True)
        return None
    dialogo = Dialogo(_('Crea archivio'), '', [riga(_('Nome'), c), riga(_('Formato'), formato), riga_parola],
                      [(_('Annulla'), None, ''), (_('Crea'), ok, 'primario')], fuoco=c)
    dialogo.present(finestra)


def password_archivio(finestra, archivio, dest, errata):
    c = campo(password=True)
    dialogo = Dialogo(_('Archivio protetto'), _('«{}» chiede una password.').format(op.nome(archivio)), [riga(_('Password'), c)],
                      [(_('Annulla'), None, ''), (_('Estrai'), lambda: finestra.estrai([archivio], dest, c.get_text()), 'primario')],
                      fuoco=c)
    if errata:
        dialogo.errore(_('Password non corretta.'))
    dialogo.present(finestra)


def posizione(finestra):
    qui = finestra.scheda().cartella()
    c = campo((qui.get_path() or qui.get_uri()) if qui else GLib.get_home_dir())
    completa = Gio.FilenameCompleter.new()
    completa.set_dirs_only(True)

    def tab(_k, tasto_, *_):
        if tasto_ == Gdk.KEY_Tab:
            scritto = os.path.expanduser(c.get_text())
            coda = completa.get_completion_suffix(scritto)
            if coda:
                c.set_text(scritto + coda)
                c.set_position(-1)
            return True
        return False
    tasti = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
    tasti.connect('key-pressed', tab)
    c.add_controller(tasti)

    def ok():
        scritto = c.get_text().strip()
        file = Gio.File.new_for_uri(scritto) if '://' in scritto else Gio.File.new_for_path(
            os.path.expanduser(scritto))
        if file.is_native():
            tipo = file.query_file_type(Gio.FileQueryInfoFlags.NONE, None)
            if tipo == Gio.FileType.UNKNOWN:
                return dialogo.errore(_('Questa posizione non esiste.'))
            if tipo != m.CARTELLA:
                finestra.vai(file.get_parent())
                finestra.scheda().scegli({file.get_uri()})
                return None
        finestra.vai(file)
        return None
    dialogo = Dialogo(_('Vai alla posizione'), _('Tab completa il nome.'), [riga(_('Percorso'), c)],
                      [(_('Annulla'), None, ''), (_('Vai'), ok, 'primario')], fuoco=c)
    dialogo.present(finestra)
    # Aperta su una cartella: prepara il primo completamento.
    completa.get_completion_suffix(c.get_text() + '/')


def connetti(finestra):
    c = campo('sftp://', 'smb, sftp, ftp, dav, nfs')

    def controlla(*__):
        chiaro = c.get_text().startswith(('ftp://', 'http://', 'dav://'))
        dialogo.errore(_('Con questo indirizzo la password viaggia in chiaro.') if chiaro else None)

    def ok():
        scritto = c.get_text().strip()
        if '://' not in scritto or scritto.endswith('://'):
            return dialogo.errore(_('Scrivi un indirizzo completo, per esempio smb://nas.local'))
        finestra.collega(Gio.File.new_for_uri(scritto), finestra.scheda(), vai=True)
        return None
    dialogo = Dialogo(_('Connetti a un server'), '', [riga(_('Indirizzo'), c)],
                      [(_('Annulla'), None, ''), (_('Connetti'), ok, 'primario')], fuoco=c)
    c.connect('changed', controlla)
    dialogo.present(finestra)


def modello(finestra):
    c = campo('*')

    def ok():
        presi = finestra.scheda().scegli_modello(c.get_text())
        return dialogo.errore(None if presi else _('Nessun elemento corrisponde.'))
    dialogo = Dialogo(_('Seleziona corrispondenti'), _('* sta per qualsiasi testo, ? per una lettera. Esempio: *.png'),
                      [riga(_('Modello'), c)], [(_('Annulla'), None, ''), (_('Seleziona'), ok, 'primario')], fuoco=c)
    dialogo.present(finestra)


def colonne(finestra):
    """Colonne dell'elenco, per tutte le cartelle o solo per questa (113:100541)."""
    from .scheda import COLONNE
    scheda, regole = finestra.scheda(), finestra.regole
    qui = scheda.cartella().get_uri() if scheda.cartella() else None
    ora, leve = scheda.colonne_visibili(), {}
    fissa = Levetta(True, lambda _s: None, _('Nome'))
    fissa.set_sensitive(False)
    corpo = [riga(_('Nome'), fissa)]
    for chiave, (nome_, _larga) in COLONNE.items():
        leve[chiave] = Levetta(chiave in ora, lambda _s: None, nome_)
        corpo.append(riga(nome_, leve[chiave]))
    solo = Levetta(qui in regole['colonne-cartelle'], lambda _s: None, _('Applica solo a questa cartella'))
    if qui:
        corpo.append(riga(_('Applica solo a questa cartella'), solo))
    for r in corpo:
        r.get_first_child().remove_css_class('nome-riga')

    def salva(scelte, solo_qui):
        cartelle = {k: v for k, v in regole['colonne-cartelle'].items() if k != qui}
        if solo_qui:
            cartelle[qui] = scelte
        else:
            regole['colonne'] = scelte
        regole['colonne-cartelle'] = cartelle

    def ripristina():
        salva(regole.get_default_value('colonne').unpack(), False)
    # Restano nell'ordine in cui l'utente le ha già.
    Dialogo(_('Colonne visibili'), _('Colonne mostrate nella vista elenco.'), corpo, [
        (_('Ripristina'), ripristina, ''),
        (_('Fine'), lambda: salva([c for c in dict.fromkeys([*ora, *leve]) if leve[c].accesa], solo.accesa), 'primario')]).present(finestra)


def didascalie(finestra):
    """Tre posti, in ordine (113:100791)."""
    from .scheda import COLONNE
    chiavi, ora = [None, *COLONNE], list(finestra.regole['didascalie'])
    posti = [tendina([_('Nessuna'), *(n for n, _l in COLONNE.values())], chiavi.index(c) if c in chiavi else 0)
             for c in (ora + [None] * 3)[:3]]

    def ok():
        scelte = [chiavi[t.get_selected()] for t in posti]
        finestra.regole['didascalie'] = list(dict.fromkeys(c for c in scelte if c))
    Dialogo(_('Didascalie delle icone'), _('Informazioni sotto il nome dei file. Ingrandendo le icone ne compaiono di più.'),
            [riga(n, t) for n, t in zip((_('Prima'), _('Seconda'), _('Terza')), posti)],
            [(_('Annulla'), None, ''), (_('Fine'), ok, 'primario')]).present(finestra)


class Giorno(Gtk.MenuButton):
    """Una data scritta per esteso; il clic apre il calendario."""

    def __init__(self):
        self.calendario = Gtk.Calendar()
        super().__init__(popover=Gtk.Popover(child=self.calendario, has_arrow=False), has_frame=False)
        self.set_child(testo('', _('valore')))
        self.calendario.connect('day-selected', self._scelto)
        self.calendario.connect('notify', lambda *_: self._scrivi())
        self._scrivi()

    def _scelto(self, *_):
        self._scrivi()
        self.popdown()

    def _scrivi(self):
        self.get_child().set_text(self.calendario.get_date().format('%-d %B %Y'))

    def secondi(self, giorni=0):
        """La mezzanotte con cui comincia, o quella di qualche giorno prima o dopo."""
        d = self.calendario.get_date().add_days(giorni)
        return GLib.DateTime.new_local(d.get_year(), d.get_month(), d.get_day_of_month(), 0, 0, 0).to_unix()


MARGINI = [('nessuno', 0), ('± 1 giorno', 1), ('± 3 giorni', 3), ('± 7 giorni', 7), ('± 30 giorni', 30)]


def filtro_data(finestra):
    """Giorno singolo con un margine, oppure intervallo (113:101252, 113:101485)."""
    giorno, dal, al = Giorno(), Giorno(), Giorno()
    margine = tendina([n for n, _ in MARGINI], 2)
    singolo = [riga(_('Data'), giorno), riga(_('Margine'), margine)]
    intervallo = [riga(_('Dal'), dal), riga(_('Al'), al)]
    scelte = scatola(False, 8, homogeneous=True)
    bottoni = {}

    def mostra(quale):
        for nome_, b in bottoni.items():
            (b.add_css_class if nome_ == quale else b.remove_css_class)('primario')
            b.update_state([Gtk.AccessibleState.PRESSED], [int(nome_ == quale)])
        for r in singolo + intervallo:
            r.set_visible(r in (singolo if quale == _('Giorno singolo') else intervallo))
        dialogo.errore(None)
    for nome_ in (_('Giorno singolo'), _('Intervallo')):
        bottoni[nome_] = tasto(nome_, None, lambda nome_=nome_: mostra(nome_), 'text-button')
        scelte.append(bottoni[nome_])

    def ok():
        if singolo[0].get_visible():
            largo = MARGINI[margine.get_selected()][1]
            inizio, fine = giorno.secondi(-largo), giorno.secondi(largo + 1)
        else:
            inizio, fine = dal.secondi(), al.secondi(1)
        if fine <= inizio:
            return dialogo.errore(_('La fine viene prima dell’inizio.'))
        finestra._filtro(giorni=None, dal=inizio, al=fine - 1)
        return None
    dialogo = Dialogo(_('Filtra per data'), '', [scelte, *singolo, *intervallo],
                      [(_('Annulla'), None, ''), (_('Filtra'), ok, 'primario')])
    mostra(_('Giorno singolo'))
    dialogo.present(finestra)


def filtro_tipo(finestra):
    """Uno o più tipi precisi (113:101850). All'inizio quelli dei file trovati."""
    cerca, elenco, scelti = campo(suggerimento='pdf, foglio, png…'), scatola(True, 8), []
    tutti = [(t, Gio.content_type_get_description(t) or t) for t in Gio.content_types_get_registered()]
    qui = {i.get_content_type() for i in finestra.scheda().tutti()}

    def cambia(tipo, si):
        scelti.append(tipo) if si else scelti.remove(tipo)

    def mostra(*_):
        parole = m.semplice(cerca.get_text()).split()
        buoni = [(t, n) for t, n in tutti if t in scelti or (
            all(p in m.semplice(f'{n} {t}') for p in parole) if parole else t in qui)]
        svuota(elenco)
        for tipo, nome_ in sorted(buoni, key=lambda v: (v[0] not in scelti, v[1].casefold()))[:30]:
            r = riga(nome_, Levetta(tipo in scelti, lambda si, tipo=tipo: cambia(tipo, si), nome_))
            r.get_first_child().remove_css_class('nome-riga')
            r.set_tooltip_text(tipo)
            elenco.append(r)

    def ok():
        if not scelti:
            return dialogo.errore(_('Scegli almeno un tipo.'))
        finestra._filtro(tipo=tuple(scelti))
        return None
    dialogo = Dialogo(_('Filtra per tipo di file'), '', [riga(_('Cerca'), cerca), elenco],
                      [(_('Annulla'), None, ''), (_('Aggiungi'), ok, 'primario')], fuoco=cerca)
    cerca.connect('changed', mostra)
    mostra()
    dialogo.present(finestra)


def sbaglio(finestra, file, motivo, rispondi):
    """Un file non va: si salta, si riprova o ci si ferma. Esc vale Salta."""
    tutti, risposta = Gtk.CheckButton(label=_('Salta anche i prossimi senza chiedere')), ['salta']

    def scegli(cosa):
        return lambda: risposta.__setitem__(0, cosa)
    dialogo = Dialogo(_('Non riesco a copiare un file'), f'«{op.nome(file)}»: {motivo}', [tutti], [
        (_('Annulla'), scegli('annulla'), ''), (_('Salta'), scegli('salta'), ''), (_('Riprova'), scegli('riprova'), 'primario')])
    dialogo.connect('closed', lambda *_: rispondi((risposta[0], risposta[0] == 'salta' and tutti.get_active())))
    dialogo.present(finestra)


def proprieta(finestra, file):
    """Uno o più elementi. La dimensione delle cartelle arriva dopo."""
    infos = [m.info_di(f) for f in file]
    info, uno = infos[0], len(file) == 1
    cartella = uno and info.get_file_type() == m.CARTELLA
    grande = testo(_('calcolo…'), _('valore'), hexpand=True)
    annulla = Gio.Cancellable()

    def pesa():
        try:
            misure = [op.misura(f, annulla) for f in file]
        except GLib.Error:
            return None
        return sum(x[0] for x in misure), sum(x[1] for x in misure)

    def pesato(esito):
        if esito:
            byte = GLib.format_size(esito[0])
            dentro = esito[1] - uno  # La cartella non conta se stessa.
            grande.set_text(byte if uno and not cartella else ngettext('{} elemento', '{} elementi', dentro).format(dentro) + f', {byte}')
    sopra = file[0].get_parent()
    dove = '—' if not sopra else finestra.nome_luogo(sopra) if cartella \
        else sopra.get_parse_name().replace(GLib.get_home_dir(), '~', 1)
    corpo = [riga(_('Nome'), info.get_display_name() if uno else ngettext('{} elemento', '{} elementi', len(file)).format(len(file)))]
    if uno:
        corpo.append(riga(_('Tipo'), Gio.content_type_get_description(info.get_content_type() or '') or '—'))
        if info.get_is_symlink():
            corpo.append(riga(_('Collegato a'), os.readlink(file[0].get_path()) if file[0].get_path() else '—'))
    corpo += [riga(_('Contenuto') if cartella else _('Dimensione'), grande), riga(_('Posizione'), dove)]
    if uno:
        corpo.append(riga(_('Modificato'), m.data_breve(m.momento(info))))
        creato = m.momento(info, 'time::created')
        if creato:
            corpo.append(riga(_('Creato'), m.data_breve(creato)))
        if cartella:
            liberi = op.spazio(file[0])[0]
            corpo.append(riga(_('Spazio libero'), GLib.format_size(liberi) if liberi is not None else '—'))
            if file[0].is_native():
                mio = 7 if os.access(file[0].get_path(), os.W_OK | os.X_OK) else 5 if os.access(
                    file[0].get_path(), os.X_OK) else 4 if os.access(file[0].get_path(), os.R_OK) else 0
                corpo.append(riga(_('Il tuo accesso'), dict(LIVELLI_CARTELLA)[mio]))
                if _si_puo_dentro(file[0].get_path()):
                    cambia = tasto(_('Cambia permessi ›'), None, lambda: (dialogo.close(), permessi_dentro(finestra, file[0])),
                                   _('collegamento'))
                    cambia.get_child().set_halign(Gtk.Align.START)
                    corpo.append(riga(_('File contenuti'), cambia))
    pulsanti = [(_('Chiudi'), None, 'primario')]
    if uno and info.get_file_type() == Gio.FileType.REGULAR:
        pulsanti.insert(0, (_('Apri con'), lambda: apri_con(finestra, info), ''))
    if uno and file[0].is_native():
        pulsanti.insert(0, (_('Permessi'), lambda: permessi(finestra, file[0]), ''))
    dialogo = Dialogo(_('Proprietà'), corpo=corpo, pulsanti=pulsanti)
    dialogo.connect('closed', lambda *_: annulla.cancel())
    dialogo.present(finestra)
    in_fondo(pesa, pesato)


INTOCCABILI = ('/', '/usr', '/etc', '/bin', '/lib', '/boot', '/home', GLib.get_home_dir())
LIVELLI = [_('Nessuno'), _('Sola lettura'), _('Lettura e scrittura')]


def livello(modo, giro):
    """giro: 6 proprietario, 3 gruppo, 0 altri."""
    bit = (modo >> giro) & 7
    return 2 if bit & 6 == 6 else 1 if bit & 4 else 0


def con_livello(modo, giro, scelta, cartella):
    """Per le cartelle leggere vuol dire anche poterci entrare."""
    bit = [0, 4, 6][scelta]
    vecchio = (modo >> giro) & 1
    esegui = (1 if scelta else 0) if cartella else (vecchio if scelta else 0)
    return modo & ~(7 << giro) | (bit | esegui) << giro


def permessi(finestra, file):
    percorso = file.get_path()
    com_e = os.stat(percorso)
    cartella = stat.S_ISDIR(com_e.st_mode)
    mio = com_e.st_uid == os.getuid()
    modo = [stat.S_IMODE(com_e.st_mode)]

    def scrivi(nuovo):
        try:
            os.chmod(percorso, nuovo)
            modo[0] = nuovo
            dialogo.errore(None)
        except OSError as errore:
            dialogo.errore(errore.strerror)
    import grp
    import pwd

    def chi(modulo, numero):
        try:
            return modulo(numero)[0]
        except KeyError:
            return str(numero)
    corpo = []
    for nome_, giro in ((_('Proprietario ({})').format(chi(pwd.getpwuid, com_e.st_uid)), 6),
                        (_('Gruppo ({})').format(chi(grp.getgrgid, com_e.st_gid)), 3), (_('Altri'), 0)):
        t = tendina(LIVELLI, livello(modo[0], giro),
                    lambda n, giro=giro: scrivi(con_livello(modo[0], giro, n, cartella)))
        t.set_sensitive(mio)
        r = riga(nome_, t)
        r.get_first_child().set_width_chars(24)
        corpo.append(r)
    if not cartella:
        t = tendina([_('No'), _('Sì')], int(bool(modo[0] & 0o100)), lambda n: scrivi(
            modo[0] | ((modo[0] & 0o444) >> 2) if n else modo[0] & ~0o111))
        t.set_sensitive(mio)
        r = riga(_('Eseguibile'), t)
        r.get_first_child().set_width_chars(24)
        corpo.append(r)
    pulsanti = [(_('‹ Proprietà'), lambda: proprieta(finestra, [file]), ''), (_('Chiudi'), None, 'primario')]
    if cartella and _si_puo_dentro(percorso):
        pulsanti.insert(1, (_('File contenuti…'), lambda: permessi_dentro(finestra, file), ''))
    dialogo = Dialogo(_('Permessi'), '' if mio else _('Solo il proprietario può cambiarli.'), corpo, pulsanti)
    dialogo.present(finestra)


# (bit, nome) per i file e per le cartelle.
LIVELLI_FILE = [(0, _('Nessuno')), (4, _('Sola lettura')), (6, _('Lettura e scrittura'))]
LIVELLI_CARTELLA = [(0, _('Nessuno')), (4, _('Solo i nomi dei file')), (5, _('Accesso ai file')), (7, _('Crea ed elimina file'))]


def _si_puo_dentro(percorso):
    return percorso not in INTOCCABILI and os.stat(percorso).st_uid == os.getuid()


def permessi_dentro(finestra, file):
    """Sei scelte, che valgono per tutto l'albero (113:102311)."""
    percorso = file.get_path()
    modo = stat.S_IMODE(os.stat(percorso).st_mode)
    corpo, tendine = [], []
    for chi, giro in ((_('Proprietario'), 6), (_('Gruppo'), 3), (_('Altri'), 0)):
        for cosa, livelli in (('file', LIVELLI_FILE), ('cartelle', LIVELLI_CARTELLA)):
            bit = (modo >> giro) & 7
            vicino = max(n for n, (b, _) in enumerate(livelli) if b & bit == b)
            t = tendina([n for _b, n in livelli], vicino)
            tendine.append((cosa, giro, livelli, t))
            corpo.append(riga(f'{chi}, {cosa}', t))
            corpo[-1].get_first_child().set_width_chars(22)

    def ok():
        nuovo = {'file': 0, 'cartelle': 0}
        for cosa, giro, livelli, t in tendine:
            nuovo[cosa] |= livelli[t.get_selected()][0] << giro
        finestra.lavora(_('Cambio dei permessi'), lambda ann, *_: applica_dentro(percorso, nuovo['cartelle'], nuovo['file'], ann), None)
    Dialogo(_('Permessi dei file contenuti'), _('Valgono per tutto ciò che si trova in «{}». I programmi restano eseguibili.').format(op.nome(file)),
            corpo, [(_('Annulla'), None, ''), (_('Cambia'), ok, 'primario')], larga=460).present(finestra)


def applica_dentro(radice, modo_cartelle, modo_file, annulla):
    """La cartella di partenza resta com'è. Le altre si chiudono solo alla fine, dopo averle percorse."""
    esito, viste = op.Esito(), []

    def cambia(percorso, modo):
        try:
            os.chmod(percorso, modo)
        except OSError as errore:
            esito.errori.append((Gio.File.new_for_path(percorso), errore.strerror))
    for dove, cartelle, file in os.walk(radice):
        if annulla.is_cancelled():
            esito.annullata = True
            break
        for nome_ in cartelle:
            sua = os.path.join(dove, nome_)
            if not os.path.islink(sua):
                viste.append(sua)
                cambia(sua, modo_cartelle | 0o700)
        for nome_ in file:
            suo = os.path.join(dove, nome_)
            if not os.path.islink(suo):
                # Chi può leggere un programma può anche avviarlo.
                esegue = os.stat(suo).st_mode & 0o100
                cambia(suo, modo_file | ((modo_file & 0o444) >> 2 if esegue else 0))
    for sua in reversed(viste):
        cambia(sua, modo_cartelle)
    return esito


def etichetta(finestra, vecchia):
    colori = [(_('Oltremare'), '#24427A'), (_('Ocra'), '#D29A3A'), (_('Verde'), '#4F7A5A'), (_('Grigio'), '#8D8A83'),
              (_('Vermiglione'), '#C0352B'), (_('Ceruleo'), '#9DB7C9'), (_('Terra di Siena'), '#A4553A')]
    tutte = [tuple(e) for e in finestra.regole['etichette']]
    attuale = dict(tutte).get(vecchia, colori[len(tutte) % len(colori)][1])
    c = campo(vecchia or '')
    t = tendina([n for n, _ in colori], next((i for i, (_, h) in enumerate(colori) if h == attuale), 0))

    def ok():
        scritto = c.get_text().strip()
        if not scritto or ',' in scritto:
            return dialogo.errore(_('Scrivi un nome, senza virgole.'))
        if scritto == m.PREFERITO:
            return dialogo.errore(_('Questo nome serve ai Preferiti.'))
        if scritto != vecchia and scritto in dict(tutte):
            return dialogo.errore(_('Questa etichetta c’è già.'))
        nuova = (scritto, colori[t.get_selected()][1])
        if vecchia:
            finestra.etichette.rinomina(vecchia, scritto)
            finestra.regole['etichette'] = [nuova if n == vecchia else (n, h) for n, h in tutte]
        else:
            finestra.regole['etichette'] = tutte + [nuova]
        return None
    dialogo = Dialogo(_('Modifica etichetta') if vecchia else _('Nuova etichetta'), '', [riga(_('Nome'), c), riga(_('Colore'), t)],
                      [(_('Annulla'), None, ''), (_('Salva'), ok, 'primario')], fuoco=c)
    dialogo.present(finestra)
