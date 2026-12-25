"""I pezzi con cui si scrivono le pagine: righe bianche, levette, scelte, cursori."""
import os
import subprocess

from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Pango

from comune import Dialogo, Levetta, campo, chiavi, in_fondo, scatola, svuota, tasto, testo
from testi import _

ELENCO = {}  # nome della pagina → Voce, nell'ordine in cui le pagine sono scritte


class Voce:
    """Una pagina: titolo, pagina superiore, funzione che la disegna, dati da leggere prima."""

    def __init__(self, nome, titolo, disegna, sopra=None, dati=None, ascolta=(), cerca='', c_e=None, gnome=None, di_chi=False):
        self.nome, self.titolo, self.disegna, self.sopra, self.dati = nome, titolo, disegna, sopra, dati
        self.ascolta, self.cerca, self.c_e, self.gnome = ascolta, cerca, c_e, gnome
        self.di_chi = di_chi  # ha senso solo con un argomento: quale app, quale stampante


def pagina(nome, titolo, sopra=None, **altro):
    """`cerca`: righe della pagina separate da |, dopo ## le parole simili."""
    def registra(disegna):
        ELENCO[nome] = Voce(nome, titolo, disegna, sopra, **altro)
        return disegna
    return registra


# Servizi ------------------------------------------------------------------

class Bus:
    """Un oggetto D-Bus. Le letture si fanno in `dati`, che gira fuori dal filo principale."""

    def __init__(self, nome, percorso, interfaccia=None, sistema=True):
        self.nome, self.percorso, self.interfaccia, self.sistema = nome, percorso, interfaccia or nome, sistema

    @property
    def filo(self):
        return Gio.bus_get_sync(Gio.BusType.SYSTEM if self.sistema else Gio.BusType.SESSION)

    def a(self, percorso=None, interfaccia=None):
        return Bus(self.nome, percorso or self.percorso, interfaccia or self.interfaccia, self.sistema)

    def chiama(self, metodo, firma=None, *valori, interfaccia=None, secondi=10):
        esito = self.filo.call_sync(self.nome, self.percorso, interfaccia or self.interfaccia, metodo,
                                    GLib.Variant(firma, valori) if firma else None, None,
                                    Gio.DBusCallFlags.NONE, secondi * 1000)
        return esito.unpack()

    def leggi(self):
        """Tutte le proprietà; {} se il servizio non c'è."""
        try:
            return self.chiama('GetAll', '(s)', self.interfaccia, interfaccia='org.freedesktop.DBus.Properties')[0]
        except GLib.Error:
            return {}

    def manda(self, metodo, firma=None, *valori, dopo=None, sbaglio=None, interfaccia=None, secondi=120):
        """Senza fermare la finestra. Annullare la password non è un errore: si torna com'era."""
        def finito(filo, esito):
            try:
                risposta = filo.call_finish(esito).unpack()
            except GLib.Error as e:
                if sbaglio:
                    sbaglio(None if rifiutato(e) else messaggio(e))
                return
            if dopo:
                dopo(*risposta)
        self.filo.call(self.nome, self.percorso, interfaccia or self.interfaccia, metodo,
                       GLib.Variant(firma, valori) if firma else None, None,
                       Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, secondi * 1000, None, finito)

    def metti(self, proprieta, firma, valore, dopo=None, sbaglio=None):
        self.manda('Set', '(ssv)', self.interfaccia, proprieta, GLib.Variant(firma, valore), dopo=dopo,
                   sbaglio=sbaglio, interfaccia='org.freedesktop.DBus.Properties')


def rifiutato(errore):
    nome = Gio.DBusError.get_remote_error(errore) or ''
    testo_ = errore.message.lower()
    return any(p in nome for p in ('NotAuthorized', 'PermissionDenied', 'AccessDenied', 'InteractiveAuthorization')) \
        or any(p in testo_ for p in ('not authorized', 'not authorised', 'dismissed', 'permission denied'))


def messaggio(errore):
    return errore.message.split(': ', 1)[-1] if errore.message.startswith('GDBus.Error') else errore.message


def esegui(comando, ingresso=None, secondi=20, vero_errore=False):
    """Uscita di un programma, '' se non riesce. Con vero_errore torna (riuscito, testo)."""
    try:
        fatto = subprocess.run(comando, input=ingresso, capture_output=True, text=True, timeout=secondi, check=False,
                               env=dict(os.environ, LC_ALL='C.UTF-8'))
    except (OSError, subprocess.TimeoutExpired) as e:
        return (False, str(e)) if vero_errore else ''
    if vero_errore:
        return fatto.returncode == 0, (fatto.stderr or fatto.stdout).strip()
    return fatto.stdout if fatto.returncode == 0 else ''


def apri(comando):
    """Avvia un programma e lo lascia andare per conto suo."""
    contesto = Gdk.Display.get_default().get_app_launch_context()
    Gio.AppInfo.create_from_commandline(GLib.shell_quote(comando[0]) + ''.join(
        ' ' + GLib.shell_quote(p) for p in comando[1:]), None, Gio.AppInfoCreateFlags.NONE).launch([], contesto)


# Chiavi -------------------------------------------------------------------

class Chiave:
    """Una chiave GSettings vista come la vede la riga: da = lettura, a = scrittura."""

    def __init__(self, schema, nome, da=None, a=None, percorso=None):
        self.nome, self.da, self.a = nome, da, a
        if percorso:
            trovato = Gio.SettingsSchemaSource.get_default().lookup(schema, True)
            self.casa = Gio.Settings.new_full(trovato, None, percorso) if trovato else None
        else:
            self.casa = chiavi(schema)
        self.c_e = bool(self.casa and self.casa.props.settings_schema.has_key(nome))

    @property
    def libera(self):
        return self.casa.is_writable(self.nome)

    @property
    def valore(self):
        v = self.casa.get_value(self.nome).unpack()
        return self.da(v) if self.da else v

    def metti(self, valore):
        tipo = self.casa.props.settings_schema.get_key(self.nome).get_value_type().dup_string()
        self.casa.set_value(self.nome, GLib.Variant(tipo, self.a(valore) if self.a else valore))


def contraria(schema, nome):
    return Chiave(schema, nome, lambda v: not v, lambda v: not v)


# Pagina -------------------------------------------------------------------

class Tondo(Gtk.CheckButton):
    """Scelta esclusiva: cerchio da 21 con il punto pieno."""

    def __init__(self, acceso, clic, nome):
        super().__init__(active=acceso, valign=Gtk.Align.CENTER, halign=Gtk.Align.END)
        self.add_css_class('tondo')
        self.clic = clic
        self.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.connect('toggled', lambda *_: self.get_active() and self.clic())


class Cursore(Gtk.Scale):
    """Traccia da 5 e pomello da 21. Manda i valori al massimo ogni 50 ms, più l'ultimo."""

    def __init__(self, minimo, massimo, valore, cambia, passo=None, nome=''):
        passo = passo or (massimo - minimo) / 20
        super().__init__(adjustment=Gtk.Adjustment(lower=minimo, upper=massimo, value=valore, step_increment=passo,
                                                   page_increment=passo * 2), draw_value=False, hexpand=True,
                         valign=Gtk.Align.CENTER)
        self.add_css_class('cursore')
        self.cambia, self.attesa, self.zitto = cambia, 0, False
        self.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.connect('value-changed', self._mosso)

    def _mosso(self, *_):
        if not self.zitto and not self.attesa:
            self.attesa = GLib.timeout_add(50, self._manda)

    def _manda(self):
        self.attesa = 0
        self.cambia(self.get_value())
        return False

    @property
    def in_mano(self):
        return bool(self.attesa or self.get_state_flags() & Gtk.StateFlags.ACTIVE)

    def metti(self, valore):
        if not self.in_mano:
            self.zitto = True
            self.set_value(valore)
            self.zitto = False


class Pagina(Gtk.ScrolledWindow):
    def __init__(self, finestra, voce, argomento=None):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.finestra, self.voce, self.argomento = finestra, voce, argomento
        self.colonna = scatola(True, 4)
        self.colonna.add_css_class('colonna-pagina')
        from gi.repository import Adw
        self.set_child(Adw.Clamp(child=self.colonna, maximum_size=900, tightening_threshold=900))
        self.legami, self.ascolti, self.attesa, self.dati, self.viva = [], [], 0, None, True
        self.da_rifare = False
        self.stato = {}  # quello che una pagina ricorda fra un ridisegno e l'altro
        for bus, percorso in voce.ascolta:
            filo = bus.filo
            self.ascolti.append((filo, filo.signal_subscribe(
                bus.nome, None, None, percorso, None, Gio.DBusSignalFlags.NONE,
                lambda *_: self.aggiorna())))
        self.rileggi(True)

    def lascia(self):
        """La pagina non si vede più: basta ascoltare."""
        self.viva = False
        for filo, n in self.ascolti:
            filo.signal_unsubscribe(n)
        self._sciogli()
        for f in self.stato.pop('alla fine', []):
            f()

    def alla_fine(self, f):
        self.stato.setdefault(_('alla fine'), []).append(f)

    def _sciogli(self):
        for oggetto, n in self.legami:
            GObject.Object.disconnect(oggetto, n)  # NM.Device.disconnect scollega la rete
        self.legami = []

    def lega(self, oggetto, segnale, f):
        """Collega un segnale finché la pagina non viene ridisegnata."""
        self.legami.append((oggetto, oggetto.connect(segnale, f)))

    def aggiorna(self, attesa=250):
        """Rilegge i dati fra poco; più richieste insieme valgono una."""
        if self.viva and not self.attesa:
            self.attesa = GLib.timeout_add(attesa, self._ora)

    def _ora(self):
        self.attesa = 0
        if self.viva:
            self.rileggi()
        return False

    def rileggi(self, sempre=False):
        if not self.voce.dati:
            self.ridisegna()
            return

        def arrivati(dati):
            if self.viva and (sempre or self.da_rifare or dati != self.dati):
                if any(c.in_mano for c in self._cursori()):
                    self.aggiorna()  # Non si toglie di mano il cursore a chi lo sta muovendo.
                    return
                self.dati, self.da_rifare = dati, False
                self.ridisegna()

        def leggi():
            try:
                return self.voce.dati(self.argomento)
            except GLib.Error as e:
                return {'manca': messaggio(e)}
        in_fondo(leggi, arrivati)

    def _cursori(self, dentro=None):
        figlio = (dentro or self.colonna).get_first_child()
        while figlio:
            if isinstance(figlio, Cursore):
                yield figlio
            yield from self._cursori(figlio)
            figlio = figlio.get_next_sibling()

    def ridisegna(self):
        posto, fuoco = self.get_vadjustment().get_value(), self._dove_fuoco()
        self._sciogli()
        svuota(self.colonna)
        if isinstance(self.dati, dict) and self.dati.get('manca'):
            self.vuoto(_('Non disponibile'), self.dati['manca'])
        else:
            self.voce.disegna(self, self.dati) if self.voce.dati else self.voce.disegna(self)
        if self.voce.sopra and not self.stato.get('ritorno'):
            self.pulsanti()
        self.stato.pop('ritorno', None)
        GLib.idle_add(lambda: self.get_vadjustment().set_value(posto) and None)
        if fuoco is not None:
            righe = list(self._con_fuoco())
            if fuoco < len(righe):
                righe[fuoco].grab_focus()

    def _con_fuoco(self, dentro=None):
        figlio = (dentro or self.colonna).get_first_child()
        while figlio:
            if figlio.get_focusable():
                yield figlio
            yield from self._con_fuoco(figlio)
            figlio = figlio.get_next_sibling()

    def _dove_fuoco(self):
        attuale = self.finestra.get_focus()
        return next((n for n, w in enumerate(self._con_fuoco()) if w is attuale), None)

    # Pezzi

    def gruppo(self, scritta):
        self.colonna.append(testo(scritta, 'gruppo', accessible_role=Gtk.AccessibleRole.HEADING))

    def nota(self, scritta, *classi):
        e = testo(scritta, 'nota', *classi, wrap=True, ellipsize=Pango.EllipsizeMode.NONE)
        self.colonna.append(e)
        return e

    def vuoto(self, titolo, spiega='', azione=None, clic=None):
        """Lo stato 'non c'è niente': titolo, perché, che cosa si può fare."""
        box = scatola(True, 8, testo(titolo, 'titolo-vuoto', xalign=.5), valign=Gtk.Align.CENTER, vexpand=True)
        box.add_css_class('vuoto')
        if spiega:
            box.append(testo(spiega, 'secondario', wrap=True, xalign=.5, justify=Gtk.Justification.CENTER,
                             ellipsize=Pango.EllipsizeMode.NONE, max_width_chars=60))
        if azione:
            box.append(tasto(azione, None, clic, 'tasto-frentani', 'primario', halign=Gtk.Align.CENTER, margin_top=8))
        self.colonna.append(box)

    def pulsanti(self, *voci, in_mezzo=False):
        """(testo, azione, tipo). Nelle sottopagine il primo è '‹ Pagina superiore', se non sono in mezzo."""
        fila = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, row_spacing=8,
                           max_children_per_line=9, halign=Gtk.Align.START, margin_top=8, homogeneous=False)
        fila.add_css_class('pulsanti')
        if self.voce.sopra and not in_mezzo and not self.stato.get('ritorno'):
            self.stato['ritorno'] = True
            fila.append(tasto('‹ ' + self.finestra.titolo_di(self.voce.sopra), None, self.finestra.sali, 'tasto-frentani'))
        for scritta, azione, *tipo in voci:
            fila.append(tasto(scritta, None, azione, 'tasto-frentani', *tipo))
        figlio = fila.get_first_child()
        while figlio:
            figlio.set_focusable(False)
            figlio = figlio.get_next_sibling()
        self.colonna.append(fila)

    def riga(self, nome, sotto='', fine=None, va=None, attiva=True, valore='', icona=None, mono=False):
        """Riga bianca. Con `va` è un pulsante e finisce con ›."""
        scritte = scatola(True, 1, testo(nome, 'nome-riga'), valign=Gtk.Align.CENTER, hexpand=True)
        if sotto:
            scritte.append(testo(sotto, 'sotto-riga', tooltip_text=sotto))
        dentro = scatola(False, 13)
        if icona:
            dentro.append(icona if isinstance(icona, Gtk.Widget) else Gtk.Image(gicon=icona, pixel_size=32))
        dentro.append(scritte)
        if valore or va:
            e = testo(str(valore), 'valore-riga', *(['dato'] if mono else []), xalign=1, tooltip_text=str(valore) or None)
            coda = scatola(False, 8, e)
            if va and not fine:
                coda.append(testo('›', 'valore-riga'))
            dentro.append(coda)
            dentro.valore = e
        for pezzo in fine if isinstance(fine, (list, tuple)) else [fine] if fine else []:
            dentro.append(pezzo)
        if va:
            box = Gtk.Button(child=dentro)
            box.connect('clicked', lambda *_: va())
            box.update_property([Gtk.AccessibleProperty.LABEL], [', '.join(filter(None, (nome, sotto, str(valore))))])
        else:
            box = scatola(False, 0, dentro)
            dentro.set_hexpand(True)
        box.add_css_class('riga')
        if sotto:
            box.add_css_class('alta')
        box.dentro, box.nome = dentro, nome
        box.set_sensitive(attiva)
        self.colonna.append(box)
        return box

    def _bloccata(self, chiave, sotto):
        return sotto if chiave.libera else _("Gestita dall'amministratore")

    def segui(self, chiave, f):
        """f() adesso e a ogni cambio della chiave, anche da fuori."""
        self.lega(chiave.casa, f'changed::{chiave.nome}', lambda *_: f())
        f()

    def levetta(self, nome, chiave=None, sotto='', accesa=None, cambia=None, attiva=True, **altro):
        """Con una Chiave si lega da sola; altrimenti accesa + cambia(valore)."""
        if chiave and not chiave.c_e:
            return None
        lev = Levetta(chiave.valore if chiave else accesa, chiave.metti if chiave else cambia, nome)
        riga = self.riga(nome, self._bloccata(chiave, sotto) if chiave else sotto, lev,
                         attiva=attiva and (not chiave or chiave.libera), **altro)
        riga.levetta = lev
        if chiave:
            self.segui(chiave, lambda: lev.metti(chiave.valore))
        # Tutta la riga è cliccabile, come nel resto di GNOME.
        clic = Gtk.GestureClick()
        clic.connect('released', lambda g, *_: lev.premi())
        riga.dentro.get_first_child().add_controller(clic)
        return riga

    def tondi(self, voci, chiave=None, attuale=None, cambia=None, attiva=True):
        """Righe esclusive: voci = [(nome, sotto, valore)]."""
        if chiave and not chiave.c_e:
            return []
        primo, righe = None, []
        for nome, sotto, valore in voci:
            t = Tondo((chiave.valore if chiave else attuale) == valore,
                      lambda v=valore: chiave.metti(v) if chiave else cambia(v), nome)
            if primo:
                t.set_group(primo)
            elif len(voci) == 1:  # da solo GTK lo disegnerebbe quadrato, come una spunta
                t.compagno = Gtk.CheckButton()
                t.set_group(t.compagno)
            primo = primo or t
            riga = self.riga(nome, sotto, t, attiva=attiva and (not chiave or chiave.libera))
            riga.tondo, riga.valore = t, valore
            clic = Gtk.GestureClick()
            clic.connect('released', lambda g, *_, t=t: t.set_active(True))
            riga.dentro.get_first_child().add_controller(clic)
            righe.append(riga)
        if chiave:
            def cambiata():
                for r in righe:
                    # Senza rimandare indietro il valore appena letto.
                    r.tondo.clic, prima = (lambda: None), r.tondo.clic
                    r.tondo.set_active(chiave.valore == r.valore)
                    r.tondo.clic = prima
            self.segui(chiave, cambiata)
        return righe

    def scelta(self, nome, voci, chiave=None, sotto='', attuale=None, cambia=None, altro=str, attiva=True, prova=None):
        """Riga con il valore e ›; apre il pannello nero delle scelte. voci = [(testo, valore)]."""
        if chiave and not chiave.c_e:
            return None

        def scritta(v):
            return next((t for t, x in voci if x == v), None) or altro(v)

        def adesso():
            return chiave.valore if chiave else attuale
        riga = self.riga(nome, self._bloccata(chiave, sotto) if chiave else sotto, valore=scritta(adesso()),
                         va=lambda: self.scegli(nome, voci, adesso(), chiave.metti if chiave else cambia, prova),
                         attiva=attiva and (not chiave or chiave.libera))
        if chiave:
            self.segui(chiave, lambda: riga.dentro.valore.set_text(scritta(chiave.valore)))
        return riga

    def scegli(self, titolo, voci, attuale, cambia, prova=None):
        """prova(valore): la scelta si sente o si vede subito e il pannello resta aperto."""
        tasti = []

        def fatto(valore):
            cambia(valore)
            if prova:
                prova(valore)
                for t, v in tasti:
                    (t.add_css_class if v == valore else t.remove_css_class)('scelto')
            else:
                d.close()
        for scritta, valore in voci:
            t = tasto(None, None, lambda v=valore: fatto(v), 'riga-scelta')
            t.set_child(scatola(False, 8, testo(scritta, hexpand=True), testo('●', 'segno-scelto')))
            t.update_property([Gtk.AccessibleProperty.LABEL], [scritta])
            if valore == attuale:
                t.add_css_class('scelto')
            tasti.append((t, valore))
        d = Dialogo(titolo, '', [t for t, _ in tasti], [(_('Chiudi') if prova else _('Annulla'), None, 'primario')], 360,
                    fuoco=next((t for t, v in tasti if v == attuale), None))
        d.present(self.finestra)
        return d

    def cursore(self, nome, minimo, massimo, chiave=None, valore=None, cambia=None, sotto='', scritta=None, passo=None,
                attiva=True):
        """scritta(valore): il numero accanto al cursore, vivo mentre si trascina."""
        if chiave and not chiave.c_e:
            return None
        cur = Cursore(minimo, massimo, chiave.valore if chiave else valore, None, passo, nome)
        cur.set_size_request(320, -1)
        cur.set_hexpand(False)
        numero = testo('', 'valore-riga', _('dato'), xalign=1, width_chars=8, visible=bool(scritta))

        def mosso(v):
            chiave.metti(v) if chiave else cambia(v)
        cur.cambia = mosso
        if scritta:
            def scrivi(*_):
                numero.set_text(scritta(cur.get_value()))
            cur.connect('value-changed', scrivi)
            scrivi()
        riga = self.riga(nome, self._bloccata(chiave, sotto) if chiave else sotto, [cur, numero],
                         attiva=attiva and (not chiave or chiave.libera))
        riga.add_css_class('con-cursore')
        riga.cursore = cur
        if chiave:
            self.segui(chiave, lambda: cur.metti(chiave.valore))
        return riga

    def linguette(self, voci, attuale, cambia, attiva=True):
        """Il selettore a segmenti: voci = [(testo, valore)]."""
        fila = scatola(False, 0, homogeneous=True)
        fila.add_css_class('linguette')
        for scritta, valore in voci:
            t = tasto(scritta, None, lambda v=valore: cambia(v))
            t.set_sensitive(attiva)
            if valore == attuale:
                t.add_css_class('scelta')
                t.update_state([Gtk.AccessibleState.SELECTED], [1])
            fila.append(t)
        self.colonna.append(fila)
        return fila

    def aggiungi(self, widget):
        self.colonna.append(widget)
        return widget

    def casella(self, suggerimento, cambia, valore=''):
        c = Gtk.SearchEntry(placeholder_text=suggerimento, text=valore, search_delay=150)
        c.add_css_class('casella')
        c.connect('search-changed', lambda *_: cambia(c.get_text().strip()))
        self.colonna.append(c)
        return c

    # Dialoghi

    def dialogo(self, *a, **k):
        d = Dialogo(*a, **k)
        # L'altezza segue il contenuto quando si passa da una linguetta all'altra; la larghezza resta quella.
        larga, dentro = d.get_content_width(), d.get_child()
        d.set_child(None)
        dentro.set_size_request(larga, -1)
        d.set_child(Adw.Clamp(child=dentro, maximum_size=larga, tightening_threshold=larga))
        d.set_follows_content_size(True)
        d.present(self.finestra)
        return d

    def conferma(self, titolo, spiega, azione, fai, tipo='distruttivo'):
        return self.dialogo(titolo, spiega, (), [(_('Annulla'), None, ''), (azione, fai, tipo)], 420)

    def avvisa(self, scritta):
        """scritta vuota = l'utente ha annullato la password: si rilegge e basta."""
        if scritta:
            self.finestra.avvisa(scritta)
        self.da_rifare = True  # i dati non sono cambiati, ma la levetta mossa sì
        self.aggiorna(50)

    def chiedi(self, titolo, nome, valore, fai, controlla=None, spiega='', azione=_('Salva'), suggerimento=''):
        c = campo(valore, suggerimento)

        def salva():
            sbaglio = controlla(c.get_text().strip()) if controlla else None
            if sbaglio:
                return d.errore(sbaglio)
            fai(c.get_text().strip())
        d = self.dialogo(titolo, spiega, campi((nome, c)), [(_('Annulla'), None, ''), (azione, salva, 'primario')],
                         420, fuoco=c)
        return d

    def gnome(self, scritta, sotto='', pagina_=None):
        """Quello che non abbiamo ancora disegnato noi si apre in quelle di GNOME."""
        return self.riga(scritta, sotto or _('Si apre nelle Impostazioni di GNOME'),
                         va=lambda: apri_gnome(self, pagina_ or self.voce.gnome))


def apri_gnome(p, pagina_, *altro):
    # Il comando vero, non il nostro collegamento: XDG_CURRENT_DESKTOP deve contenere GNOME.
    apri(['gnome-control-center', pagina_, *altro])


def campi(*coppie):
    """Etichetta piccola sopra, campo nero sotto (53:54003)."""
    esito = []
    for nome, widget in coppie:
        esito.append(testo(nome, 'nome-campo', mnemonic_widget=widget))
        if isinstance(widget, (Gtk.Entry, Gtk.PasswordEntry, Gtk.DropDown)):
            widget.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        box = scatola(False, 0, widget)
        widget.set_hexpand(True)
        box.add_css_class('riga-dialogo')
        esito.append(box)
    return esito


def riga_dialogo(nome, sotto='', fine=None):
    """Riga nera con il nome a sinistra e un comando a destra."""
    scritte = scatola(True, 0, testo(nome, 'nome-riga'), hexpand=True, valign=Gtk.Align.CENTER)
    if sotto:
        scritte.append(testo(sotto, 'sotto-riga', tooltip_text=sotto))
    box = scatola(False, 13, scritte, *([fine] if fine else []))
    box.add_css_class('riga-dialogo')
    return box


def segmenti(voci, ora, cambia):
    """Le linguette dentro un dialogo: voci = [(testo, valore)]. Alla fine chiama cambia(ora)."""
    fila = scatola(False, 0, homogeneous=True)
    fila.add_css_class('linguette')

    def scegli(v):
        for (_, valore), b in zip(voci, tasti):
            (b.add_css_class if valore == v else b.remove_css_class)('scelta')
            b.update_state([Gtk.AccessibleState.SELECTED], [int(valore == v)])
        cambia(v)
    tasti = [tasto(scritta, None, lambda v=v: scegli(v)) for scritta, v in voci]
    for b in tasti:
        fila.append(b)
    fila.scegli = scegli
    scegli(ora)
    return fila


class Modulo(Gtk.Box):
    """I campi di un dialogo lungo. L'errore sta sotto il campo; `muta` avverte quando qualcosa cambia."""

    def __init__(self, muta=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.controlli, self.sezioni, self.provato = [], [], False
        self.muta = muta or (lambda: None)

    def sezione(self):
        s = Modulo(self._cambiato)
        self.sezioni.append(s)
        self.append(s)
        return s

    def _cambiato(self, *_):
        if self.provato:
            self.vale()
        self.muta()

    def vale(self):
        """Controlla tutto quello che si vede e scrive gli errori."""
        self.provato, giusto = True, True
        for controlla, c, sbaglio in self.controlli:
            perche = controlla(c.get_text().strip()) or ''
            sbaglio.set_text(perche)
            sbaglio.set_visible(bool(perche))
            (c.add_css_class if perche else c.remove_css_class)('error')
            giusto = giusto and not perche
        return all([s.vale() for s in self.sezioni if s.get_visible()]) and giusto

    def campo(self, nome, valore='', suggerimento='', password=False, controlla=None):
        c = campo(valore, suggerimento, password)
        for w in campi((nome, c)):
            self.append(w)
        c.connect('changed', self._cambiato)
        if controlla:
            sbaglio = testo('', 'errore', wrap=True, visible=False, ellipsize=Pango.EllipsizeMode.NONE)
            self.append(sbaglio)
            self.controlli.append((controlla, c, sbaglio))
        return c

    def leva(self, nome, accesa, sotto='', cambia=None):
        leva = Levetta(accesa, lambda v: (cambia and cambia(v), self._cambiato()), nome)
        self.append(riga_dialogo(nome, sotto, leva))
        return leva

    def dato(self, nome, valore):
        if valore:
            self.append(riga_dialogo(nome, '', testo(valore, 'valore-riga', _('dato'), selectable=True)))

    def nota(self, scritta, *classi):
        self.append(testo(scritta, *(classi or ('secondario',)), wrap=True, ellipsize=Pango.EllipsizeMode.NONE))

    def scelta(self, nome, voci, ora, cambia=None):
        """Menu a tendina; .valore è quello scelto."""
        t = Gtk.DropDown.new_from_strings([n for n, _ in voci])
        t.set_selected(next((i for i, v in enumerate(voci) if v[1] == ora), 0))
        t.valore = voci[t.get_selected()][1]

        def scelto(*_):
            t.valore = voci[t.get_selected()][1]
            if cambia:
                cambia(t.valore)
            self._cambiato()
        t.connect('notify::selected', scelto)
        t.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        self.append(riga_dialogo(nome, '', t))
        return t

    def tondi(self, voci, ora, cambia):
        primo = None
        for nome, valore in voci:
            t = Tondo(valore == ora, lambda v=valore: (cambia(v), self._cambiato()), nome)
            t.set_group(primo)
            primo = primo or t
            riga = riga_dialogo(nome, '', t)
            clic = Gtk.GestureClick()
            clic.connect('released', lambda g, *_, t=t: t.set_active(True))
            riga.add_controller(clic)
            self.append(riga)
        cambia(ora)

    def file(self, nome, valore, obbligatorio=False):
        """Un file da scegliere; .valore è il percorso."""
        b = tasto(None, None, None, 'riga-scelta')
        scritta = testo('', 'valore-riga')
        b.set_child(scatola(False, 8, testo(nome, hexpand=True), scritta, testo('▾', 'valore-riga')))

        def metti(via):
            b.valore = via or ''
            scritta.set_text(os.path.basename(b.valore) or _('nessuno — scegli un file'))
            self._cambiato()

        def scelto(f, esito):
            try:
                metti(f.open_finish(esito).get_path())
            except GLib.Error:
                pass
        b.connect('clicked', lambda *_: Gtk.FileDialog(title=nome).open(b.get_root(), None, scelto))
        metti(valore)
        b.get_text = lambda: b.valore
        self.append(b)
        if obbligatorio:
            sbaglio = testo('', 'errore', visible=False)
            self.append(sbaglio)
            self.controlli.append((lambda v: None if v and os.path.exists(v) else _('Scegli un file che esiste.'), b, sbaglio))
        return b
