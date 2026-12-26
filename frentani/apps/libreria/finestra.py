"""La finestra della Libreria: scaffale, schede e avvisi. Senza barra, come Applicazioni di GNOME."""
import os
import time
import unicodedata
from dataclasses import replace
from pathlib import Path

from gi.repository import Adw, Gio, GLib, Gtk, Pango

from comune import Menu, SEPARA, in_fondo, scatola, svuota, tasto, testo

from . import avvio, copertine, dialoghi, portachiavi, sorgenti
from .archivio import Archivio
from .dettaglio import Dettaglio, da_quanto
from .disposizione import Disposizione
from .scaffale import SCAFFALI, Scaffale
from .sorgenti import NOMI
from testi import _, ngettext

MESE = 30 * 86400
PAZIENZA = 120          # secondi di attesa prima di dire che il gioco non si vede


def piatto(scritta):
    """Senza maiuscole né accenti, per cercare."""
    return ''.join(c for c in unicodedata.normalize('NFD', scritta.casefold()) if not unicodedata.combining(c))


def nome_sulla_targa():
    """Dal sistema, al primo avvio. Se il sistema non lo sa, un testo neutro."""
    nome = (GLib.get_real_name() or '').split()
    return nome[0].upper()[:18] if nome and nome[0] != 'Unknown' else 'I MIEI GIOCHI'


class Finestra(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('La mia libreria'))
        self.add_css_class('frentani')
        self.add_css_class('libreria')
        self.regole = app.regole
        self.set_size_request(900, 560)
        # È una schermata, non una finestra: occupa sempre lo spazio fra barra in alto e dock.
        self.maximize()
        self.connect('notify::maximized', lambda *_: self.is_maximized() or self.maximize())
        self.dati = Path(GLib.get_user_data_dir()) / 'la-mia-libreria'
        self.archivio = Archivio(self.dati / 'libreria.db')
        posti = self.archivio.posti()
        self.disposizione = Disposizione(posti.values() if posti else None)
        if self.disposizione.rinnova(caso=self.regole['posto-a-caso'], appoggia=self.regole['appoggia']):
            self.archivio.salva_posti(self.disposizione)
        if not self.archivio['targa']:
            self.archivio['targa'] = nome_sulla_targa()
        self.esiti, self.vivi, self.partenze, self.note = {}, {}, {}, {}
        self.spie, self.filo_spie, self.cercando, self.pannello, self.detto = [], 0, False, None, set()
        self.da_rivedere = False

        self.scaffale = Scaffale(self.disposizione, {}, copertine.sul_computer, self.archivio['targa'])
        self.dettaglio = Dettaglio(self.scaffale, self._gioca_o_ferma, self._menu_dettaglio, self._rimesso)
        self.sopra = Gtk.Overlay(child=self.scaffale)
        self.indietro = tasto(None, 'go-previous-symbolic', lambda: self.pagina(-1), 'pagina', suggerimento=_('Libreria precedente'),
                              halign=Gtk.Align.START, valign=Gtk.Align.CENTER, margin_start=13)
        self.avanti = tasto(None, 'go-next-symbolic', lambda: self.pagina(1), 'pagina', suggerimento=_('Libreria successiva'),
                            halign=Gtk.Align.END, valign=Gtk.Align.CENTER, margin_end=13)
        self.cassetto = dialoghi.cassetto(self)
        self.aiuto = testo('', 'scheda', 'suggerimento', halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=53, visible=False)
        self.posto_scheda = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, visible=False)
        self.posto_avviso = Gtk.Box(halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=23, margin_end=40, visible=False)
        for strato in (self.indietro, self.avanti, self.cassetto, self.aiuto, self.posto_scheda, self.dettaglio, self.posto_avviso):
            self.sopra.add_overlay(strato)
        self.tostapane = Adw.ToastOverlay(child=self.sopra)
        self.set_content(scatola(True, 0, self._comandi(), self.tostapane))
        self._azioni()
        s = self.scaffale
        s.connect('apri', lambda _s, pezzo: self.apri(pezzo.gioco.id))
        s.connect('menu', lambda _s, pezzo, x, y: self.menu_gioco(pezzo.gioco, self.scaffale, x, y))
        s.connect('cambiato', lambda *_: self._salva_posti())
        s.connect('avverti', lambda _s, scritta: self.di(scritta))
        s.connect('pagina', lambda _s, verso: self.pagina(verso))
        s.connect('targa', lambda *_: dialoghi.targa(self))
        s.connect('fine', lambda *_: self.disponi(False))
        self.connect('notify::focus-widget', lambda *_: self._aiuta())
        self.connect('close-request', self._chiudi)
        self.connect('notify::suspended', lambda *_: self._guarda_giochi())
        self.dischi = Gio.VolumeMonitor.get()
        for segnale in ('mount-added', 'mount-removed'):
            self.dischi.connect(segnale, lambda *_: self._cambiato_qualcosa())
        self.aggiorna()
        self.filo_giochi = GLib.timeout_add_seconds(3, lambda: self._guarda_giochi() or True)
        if self.archivio.giochi:
            self.cerca()
            self._fuoco_sul_primo()
        else:
            self._benvenuto()

    # ---- comandi in cima, sul muro ----

    def _comandi(self):
        self.conto = testo('', 'conto')
        self.casella = Gtk.SearchEntry(placeholder_text=_('Cerca un gioco'), valign=Gtk.Align.CENTER, width_request=240, max_width_chars=48,
                                       hexpand=True, search_delay=80)
        self.casella.update_property([Gtk.AccessibleProperty.LABEL], [_('Cerca un gioco')])
        self.casella.connect('search-changed', lambda *_: self._cercato())
        self.casella.connect('activate', lambda *_: self._apri_trovato())
        self.casella.connect('stop-search', lambda *_: self.fine_ricerca())
        self.b_disponi = tasto(_('Disponi'), None, lambda: self.disponi(not self.scaffale.disponi), 'comando', valign=Gtk.Align.CENTER)
        comandi = Gtk.CenterBox(
            start_widget=self.conto,
            center_widget=Adw.Clamp(child=self.casella, maximum_size=400, valign=Gtk.Align.CENTER, margin_start=13, margin_end=13),
            end_widget=scatola(False, 10, self.b_disponi, tasto(_('Aggiungi'), None, self.aggiungi, 'comando', valign=Gtk.Align.CENTER),
                               tasto(_('Impostazioni'), None, self.impostazioni, 'comando', valign=Gtk.Align.CENTER)))
        comandi.add_css_class('in-cima')
        return comandi

    def _azioni(self):
        for nome, tasti, azione in (
                ('cerca', ['<Control>f'], self.casella.grab_focus), ('disponi', ['<Control>d'], lambda: self.disponi(not self.scaffale.disponi)),
                ('aggiungi', ['<Control>n'], self.aggiungi), ('impostazioni', ['<Control>comma'], self.impostazioni),
                ('scorciatoie', ['<Control>question', 'F1'], lambda: dialoghi.scorciatoie(self)),
                ('chiudi', ['<Control>w', '<Control>q'], self.close), ('esci', ['Escape'], self._esc)):
            a = Gio.SimpleAction(name=nome)
            a.connect('activate', lambda _a, _v, azione=azione: azione() and None)
            self.add_action(a)
            self.get_application().set_accels_for_action(f'win.{nome}', tasti)

    def _esc(self):
        """Un livello alla volta."""
        if self.get_visible_dialog():
            self.get_visible_dialog().close()
        elif self.dettaglio.aperto:
            self.dettaglio.chiudi()
        elif self.scaffale.disponi:
            self.disponi(False)
        elif self.casella.get_text():
            self.fine_ricerca()
        elif self.posto_avviso.get_visible():
            self.togli_avviso()
        elif self.posto_scheda.get_visible() and (self.pannello or self.archivio.sullo_scaffale()):
            self.togli_scheda()
        else:
            self.close()                      # non ha il pulsante: Esc esce, come da Applicazioni

    def _conta(self):
        n = len(self.archivio.sullo_scaffale())
        scritta = _('Nessun gioco, per ora') if not n else _('1 gioco installato') if n == 1 else _('{} giochi installati').format(n)
        for esito in self.esiti.values():
            for titolo, parte in esito.in_arrivo[:1]:
                scritta += _(' · {} in arrivo, {}%').format(titolo, round(parte * 100))
        if self.disposizione.librerie > 1:
            scritta += _(' · libreria {} di {}').format(self.scaffale.libreria + 1, self.disposizione.librerie)
        self.conto.set_text(scritta)

    # ---- scaffale ----

    def aggiorna(self):
        self.scaffale.giochi = {g.id: g for g in self.archivio.sullo_scaffale()}
        self.scaffale.mostra(self.scaffale.libreria)
        self._conta()
        quante, qui = self.disposizione.librerie, self.scaffale.libreria
        for b, vale in ((self.indietro, qui > 0), (self.avanti, qui < quante - 1)):
            b.set_visible(quante > 1)
            b.set_sensitive(vale)
        if self.cassetto.get_visible():
            self.cassetto.riempi()

    def _salva_posti(self):
        self.archivio.salva_posti(self.disposizione)
        self.aggiorna()

    def pagina(self, verso):
        if 0 <= self.scaffale.libreria + verso < self.disposizione.librerie:
            self.vai(self.scaffale.libreria + verso)

    def vai(self, libreria):
        self.scaffale.mostra(libreria)
        self.aggiorna()
        self.annuncia(_('Libreria {} di {}').format(self.scaffale.libreria + 1, self.disposizione.librerie))

    def mostra_gioco(self, id_):
        """Porta in vista la libreria dove sta e gli dà il fuoco."""
        self.vai(self.disposizione.posti[id_].libreria) if self.disposizione.posti[id_].libreria != self.scaffale.libreria else None
        pezzo = self.scaffale.pezzi.get(id_)
        if pezzo:
            pezzo.grab_focus()
        return pezzo

    def _metti(self, ids):
        for id_ in ids:
            g = self.archivio.giochi[id_]
            self.disposizione.metti(id_, recente=g.ultima > time.time() - MESE, caso=self.regole['posto-a-caso'],
                                    appoggia=self.regole['appoggia'])

    # ---- 12 Disponi ----

    def disponi(self, acceso):
        if acceso and self.dettaglio.aperto:
            self.dettaglio.chiudi()
        if acceso:
            self.fine_ricerca()
            self.togli_scheda()
        self.scaffale.disponi = acceso
        self.b_disponi.set_label(_('Fine') if acceso else _('Disponi'))
        (self.b_disponi.add_css_class if acceso else self.b_disponi.remove_css_class)('attivo')
        self.cassetto.set_visible(acceso)
        self.aiuto.set_visible(acceso)
        self.aggiorna()
        self._aiuta()
        if acceso and not self.scaffale.col_fuoco():
            primo = next(iter(self.scaffale.pezzi.values()), None)
            if primo:
                primo.grab_focus()

    def _aiuta(self):
        pezzo = self.scaffale.col_fuoco()
        if pezzo and pezzo.gioco is None:
            scritta = _('Trascina o usa le frecce per spostare · Canc toglie · Esc termina')
            if pezzo.posto.posa == 'targa':
                scritta = _('Trascina o usa le frecce per spostare · Invio cambia la scritta · Canc toglie · Esc termina')
        else:
            scritta = _('Trascina per spostare · R ruota · Spazio cambia posa · Esc termina')
        self.aiuto.set_text(scritta)

    def nuova_targa(self, scritta):
        self.scaffale.targa = self.archivio['targa'] = scritta.strip() or nome_sulla_targa()
        self.scaffale.aggiorna()

    # ---- 01, 02 e ricerca dei giochi ----

    def _scheda(self, titolo, spiega, pulsanti, larga, corpo=()):
        """Una scheda in mezzo allo scaffale: 01, 02, 09."""
        svuota(self.posto_scheda)
        scheda = scatola(True, 8, width_request=larga, accessible_role=Gtk.AccessibleRole.GROUP)
        scheda.add_css_class('scheda')
        scheda.append(testo(titolo, 'titolo-scheda', accessible_role=Gtk.AccessibleRole.HEADING, wrap=True))
        if spiega:
            scheda.append(testo(spiega, 'testo-scheda', wrap=True, max_width_chars=52, ellipsize=Pango.EllipsizeMode.NONE))
        for pezzo in corpo:
            scheda.append(pezzo)
        fila = scatola(False, 12, margin_top=13)
        for n, (scritta, azione) in enumerate(pulsanti):
            fila.append(tasto(scritta, None, azione, 'tasto-frentani', *(['primario'] if not n else [])))
        scheda.append(fila)
        self.posto_scheda.append(scheda)
        self.posto_scheda.set_visible(True)
        self.posto_scheda.set_valign(Gtk.Align.CENTER)
        self.posto_scheda.set_margin_bottom(0)
        return scheda

    def togli_scheda(self):
        self.pannello = None
        self._lascia(self.posto_scheda)
        svuota(self.posto_scheda)
        self.posto_scheda.set_visible(False)

    def _benvenuto(self, cercato=False):
        scheda = self._scheda(_('La tua libreria è vuota'), _('Non ho trovato giochi installati. Quando ne installi uno compare qui da solo.') if cercato else
                     _('Cerco i giochi già installati su questo computer, scarico le copertine e li metto sugli scaffali, '
                     'ognuno al suo posto.'),
                     [(_('Cerca di nuovo') if cercato else _('Cerca i miei giochi'), self.scansione), (_('Aggiungine uno a mano'), self.aggiungi)], 534)
        scheda.get_last_child().get_first_child().grab_focus()

    def scansione(self):
        """02: la ricerca che si vede."""
        self.cassetto.get_visible() and self.disponi(False)
        self.togli_avviso()
        self.conto_scheda = testo('', 'testo-scheda', xalign=1)
        self.avanzamento = Gtk.ProgressBar()
        self.avanzamento.update_property([Gtk.AccessibleProperty.LABEL], [_('Ricerca dei giochi')])
        griglia = Gtk.Grid(row_spacing=8, column_spacing=21, margin_top=5)
        self.righe = {}
        for n, (chiave, nome) in enumerate([(k, NOMI[k]) for k in ('steam', 'lutris', 'heroic', 'cartelle')]
                                           + [('copertine', _('Copertine (SteamGridDB, IGDB)'))]):
            cosa, stato = testo('', 'testo-scheda', hexpand=True), testo('—', 'testo-scheda', width_chars=8)
            for c, w in enumerate((testo(nome, width_chars=30), cosa, stato)):
                griglia.attach(w, c, n, 1, 1)
            self.righe[chiave] = cosa, stato
        self._scheda(_('Sto riempiendo gli scaffali…'), '', [(_('Vai alla libreria'), self.togli_scheda)], 534,
                     [self.conto_scheda, self.avanzamento, griglia])
        self.posto_scheda.set_valign(Gtk.Align.END)
        self.posto_scheda.set_margin_bottom(110)
        self.pannello = self.posto_scheda.get_first_child()
        self.cerca()

    def _riga(self, chiave, cosa, stato):
        if self.pannello:
            self.righe[chiave][0].set_text(cosa)
            self.righe[chiave][1].set_text(stato)

    def cerca(self):
        """Guarda una sorgente alla volta, fuori dal filo principale."""
        if self.cercando:
            self.da_rivedere = True
            return
        self.cercando = True
        nomi = [n for n in ('steam', 'lutris', 'heroic', 'cartelle') if self.regole[n]]
        for n in ('steam', 'lutris', 'heroic', 'cartelle'):
            self._riga(n, _('in attesa') if n in nomi else 'spento', '—')
        esiti, casa, elenco = {}, Path.home(), list(self.regole['elenco-cartelle'])

        def prossima():
            if not nomi:
                self._trovati(sorgenti.togli_doppioni(esiti))
                return
            nome = nomi.pop(0)
            self._riga(nome, '', _('In corso'))

            def dopo(esito):
                esiti[nome] = esito
                n = len(esito.giochi)
                cosa = {'errore': _('non riesco a leggerlo'), _('non installato'): _('non c’è') if nome == 'cartelle' else _('non installato')}.get(
                    esito.stato, _('nessun gioco') if not n else _('1 gioco trovato') if n == 1 else _('{} giochi trovati').format(n))
                self._riga(nome, cosa, _('Fatto') if esito.stato == 'fatto' else '—')
                prossima()
            in_fondo(lambda: sorgenti.cerca(nome, casa, elenco), dopo)
        prossima()

    def _trovati(self, esiti):
        primo_giro = not self.archivio.giochi
        self.esiti = esiti
        nuovi, tornati, spariti = self.archivio.aggiorna(esiti)
        d = self.disposizione
        cambiati = d.assenti(set(spariti))
        d.presenti({i for i in tornati if i in d.posti})
        # Chi era stato tolto a mano e rimesso non ha più un posto.
        nuovi_posti = nuovi + [i for i in self.scaffale_senza_posto() if i not in nuovi]
        if self.dettaglio.aperto and self.dettaglio.gioco.id in spariti:
            self.dettaglio.chiudi()
        staccati = [i for i in spariti if any(i in e.scollegati for e in esiti.values())]
        self._osserva()
        if self.pannello:
            self._riempi(list(nuovi_posti), len(nuovi_posti), 0)
        else:
            self._metti(nuovi_posti)
            self.archivio.salva_posti(d)
            if nuovi_posti and not primo_giro:
                self._nuovi(nuovi_posti)
            self._finita_ricerca()
        if staccati:
            self.avviso(_('Disco non collegato'), _('I giochi su quel disco tornano quando lo ricolleghi.'), [(_('Ho capito'), None)])
        if cambiati:
            self.annuncia(_('Ho raddrizzato i giochi che si appoggiavano a quelli spariti.'))

    def scaffale_senza_posto(self):
        return [g.id for g in self.archivio.sullo_scaffale() if g.id not in self.disposizione.posti]

    def _riempi(self, restano, tutti, fatti):
        """Lo scaffale si riempie sotto gli occhi, un gioco alla volta."""
        if restano:
            self._metti(restano[:1])
            fatti += 1
        self.aggiorna()
        if self.pannello:
            self.avanzamento.set_fraction(fatti / tutti if tutti else 1)
            scritta = _('{} di {} giochi').format(fatti, tutti) if tutti else _('nessun gioco nuovo')
            self.conto_scheda.set_text(scritta)
            if tutti:
                self.conto.set_text(scritta)
        if restano[1:]:
            GLib.timeout_add(120 if self.pannello and self.get_settings().get_property('gtk-enable-animations') else 1,
                             lambda: self._riempi(restano[1:], tutti, fatti) and None)
            return
        self.archivio.salva_posti(self.disposizione)
        self._finita_ricerca()

    def _finita_ricerca(self):
        self.cercando = False
        self.aggiorna()
        if self.pannello:
            titolo = self.pannello.get_first_child()
            titolo.set_text(_('Gli scaffali sono pronti') if self.archivio.sullo_scaffale() else _('Non ho trovato giochi'))
            self.annuncia(titolo.get_text())
        elif not self.archivio.sullo_scaffale():
            self._benvenuto(cercato=True)
        elif not self.casella.get_text():
            self.togli_scheda()
        self.copertine_mancanti()
        if self.da_rivedere:
            self.da_rivedere = False
            self.cerca()

    def _osserva(self):
        """Tiene d'occhio le cartelle dei launcher finché l'app è aperta."""
        cartelle = {str(c) for e in self.esiti.values() for c in e.osserva if Path(c).is_dir()}
        if cartelle == {nome for nome, _s in self.spie}:
            return
        for _nome, spia in self.spie:
            spia.cancel()
        self.spie = []
        for nome in cartelle:
            spia = Gio.File.new_for_path(nome).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
            spia.connect('changed', lambda *_: self._cambiato_qualcosa())
            self.spie.append((nome, spia))

    def _cambiato_qualcosa(self):
        if not self.filo_spie:
            # Mentre scarica, Steam riscrive i suoi file di continuo: basta guardare ogni tanto.
            self.filo_spie = GLib.timeout_add(1500, self._rivedi)

    def _rivedi(self):
        self.filo_spie = 0
        self.cerca()
        return False

    # ---- 04 Nuovo gioco ----

    def _nuovi(self, ids, titolo=_('Nuovo gioco'), perche=_('Scaricamento finito')):
        giochi = [self.archivio.giochi[i] for i in ids]
        uno = len(ids) == 1
        self.scaffale.nuovi = set(ids)
        p = self.disposizione.posti[ids[0]]
        if uno and p.libreria != self.scaffale.libreria and not self.dettaglio.aperto:
            self.scaffale.libreria = p.libreria
        dove = _('sullo scaffale {}').format(SCAFFALI[p.mensola]) if uno else _('sugli scaffali')

        def altro():
            for i in ids:
                self.disposizione.altro_posto(i, caso=True, appoggia=self.regole['appoggia'])
            self.archivio.salva_posti(self.disposizione)
            self._nuovi(ids, titolo, perche)
            self.aggiorna()

        def io():
            self.scaffale.nuovi = set()
            self.disponi(True)
            self.mostra_gioco(ids[0])
        self.avviso(giochi[0].titolo if uno else _('{} giochi nuovi').format(len(ids)),
                    f'{perche}: {_("l’ho messo") if uno else _("li ho messi")} {dove}.' if uno else
                    _('{}: li ho messi {}.').format(", ".join(g.titolo for g in giochi[:4]) + ("…" if len(ids) > 4 else ""), dove),
                    [(_('Lascialo qui') if uno else _('Lasciali qui'), None), (_('Altro posto') if uno else _('Altri posti'), lambda: altro() or True),
                     (_('Lo sposto io') if uno else _('Li sposto io'), io)], sopra=titolo if uno else _('Nuovi giochi'), tieni_nuovi=True)

    # ---- avvisi: 04, 15, 18-21 ----

    def avviso(self, titolo, spiega, pulsanti, sopra='', tieni_nuovi=False):
        """Un avviso alla volta, in alto a destra. Un'azione che restituisce True lo lascia aperto."""
        svuota(self.posto_avviso)
        if not tieni_nuovi:
            self.scaffale.nuovi = set()
        scheda = scatola(True, 5, width_request=400 if sopra else 420, accessible_role=Gtk.AccessibleRole.ALERT)
        scheda.add_css_class('scheda')
        scheda.add_css_class('avviso')
        if sopra:
            scheda.add_css_class('nuovo-gioco')
            scheda.append(testo(sopra, 'gruppo'))
        scheda.append(testo(titolo, 'titolo-scheda', accessible_role=Gtk.AccessibleRole.HEADING, wrap=True, lines=2))
        scheda.append(testo(spiega, 'testo-scheda', wrap=True, max_width_chars=50, ellipsize=Pango.EllipsizeMode.NONE))
        fila = scatola(False, 10, margin_top=21)

        def premi(azione):
            if not (azione and azione() is True) and scheda.get_parent():
                self.togli_avviso()
        for n, (scritta, azione) in enumerate(pulsanti):
            fila.append(tasto(scritta, None, lambda a=azione: premi(a), 'tasto-frentani', *(['primario'] if not n else [])))
        scheda.append(fila)
        self.posto_avviso.append(scheda)
        self.posto_avviso.set_visible(True)
        self.annuncia(f'{titolo}. {spiega}')

    def _lascia(self, posto):
        """Se il fuoco è in quello che sta per sparire, torna allo scaffale."""
        if self.get_focus() and self.get_focus().is_ancestor(posto):
            self._fuoco_sul_primo()

    def togli_avviso(self):
        self._lascia(self.posto_avviso)
        svuota(self.posto_avviso)
        self.posto_avviso.set_visible(False)
        if self.scaffale.nuovi:
            self.scaffale.nuovi = set()
            self.scaffale.aggiorna()

    def di(self, scritta):
        self.tostapane.add_toast(Adw.Toast(title=scritta, use_markup=False, timeout=3))

    def annuncia(self, scritta):
        self.announce(scritta, Gtk.AccessibleAnnouncementPriority.MEDIUM)

    # ---- copertine: 11, 15, 20, 23 ----

    def copertine_mancanti(self, ancora=False):
        """Scarica quelle che mancano, se l'utente ha messo una chiave. Un avviso per volta e per motivo."""
        mancano = [g for g in self.archivio.sullo_scaffale() if not copertine.sul_computer(g)]
        if not mancano or not self.regole['scarica']:
            self._riga('copertine', _('già sul computer') if not mancano else 'spento', _('Fatto') if not mancano else '—')
            return
        if ancora:
            self.detto -= {'rete', 'chiave', 'errata'}
        self._riga('copertine', '', _('In corso'))

        def lavora():
            fatte, guasto, chiavi = 0, '', portachiavi.leggi()
            for g in mancano:
                try:
                    copertine.scarica(g, chiavi)
                    fatte += 1
                    GLib.idle_add(lambda n=fatte: self._riga('copertine', ngettext('{} scaricata', '{} scaricate', n).format(n), _('In corso')) or self.aggiorna())
                except copertine.NonTrovata:
                    continue
                except copertine.SenzaChiave:
                    guasto = 'chiave'
                    break
                except copertine.ChiaveErrata:
                    guasto = 'errata'
                    break
                except copertine.SenzaRete:
                    guasto = 'rete'
                    break
            return fatte, guasto

        def dopo(esito):
            fatte, guasto = esito
            self._riga('copertine', {'chiave': _('serve una chiave'), 'errata': _('chiave non valida'), 'rete': _('niente rete')}.get(
                guasto, ngettext('{} scaricata', '{} scaricate', fatte).format(fatte)), '—' if guasto else _('Fatto'))
            self.aggiorna()
            if not guasto or guasto in self.detto or self.posto_avviso.get_visible():
                return
            self.detto.add(guasto)
            n = len(mancano) - fatte
            if guasto == 'rete':
                self.avviso(_('Niente rete'), (_('1 copertina manca: per ora uso una copertina') if n == 1 else
                                            _('{} copertine mancano: per ora uso copertine').format(n)) + _(' col titolo e riprovo più tardi.'),
                            [(_('Riprova ora'), lambda: self.copertine_mancanti(ancora=True))])
            elif guasto == 'chiave':
                self.avviso(_('Manca la chiave'), _('Serve una chiave per scaricare le copertine.'), [(_('Apri impostazioni'), self.impostazioni), (_('Non ora'), None)])
            else:
                self.avviso(_('Chiave non valida'), _('Il sito delle copertine ha rifiutato la chiave.'), [(_('Apri impostazioni'), self.impostazioni), (_('Non ora'), None)])
        in_fondo(lavora, dopo)

    def chiavi_cambiate(self):
        self.di(_('Chiavi aggiornate.'))
        self.copertine_mancanti(ancora=True)

    def nuova_copertina(self, gioco, file):
        try:
            mia = copertine.importa(file, gioco, self.dati / 'copertine')
        except copertine.NonTrovata:
            self.di(_('Questo file non è un’immagine che so leggere.'))
            return
        vecchia = self.archivio.giochi[gioco.id].copertina_mia
        self.archivio.salva(replace(self.archivio.giochi[gioco.id], copertina_mia=mia))
        if vecchia and vecchia != mia:
            Path(vecchia).unlink(missing_ok=True)
        if self.dettaglio.aperto:
            self.dettaglio.file = mia
        self.aggiorna()

    # ---- 05-07 Dettaglio ----

    def apri(self, id_):
        if self.dettaglio.aperto:
            return
        pezzo = self.mostra_gioco(id_)
        if not pezzo:
            return
        self.togli_scheda()
        self.dettaglio.apri(pezzo, copertine.sul_computer(pezzo.gioco))
        self._racconta()
        gioco = pezzo.gioco
        if not gioco.descrizione and self.regole['scarica']:
            in_fondo(lambda: copertine.descrizione(gioco, portachiavi.leggi()), lambda d: d and self._sappi(gioco.id, descrizione=d))
        if gioco.spazio is None and gioco.cartella and gioco.sorgente != 'mano':  # a mano può essere /usr/bin
            in_fondo(lambda: _pesa(gioco.cartella), lambda n: n and self._sappi(gioco.id, spazio=n))

    def _sappi(self, id_, **cose):
        self.archivio.salva(replace(self.archivio.giochi[id_], **cose))
        self._racconta()

    def _racconta(self):
        """Mette nel dettaglio lo stato di adesso."""
        if not self.dettaglio.aperto:
            return
        gioco = self.archivio.giochi[self.dettaglio.gioco.id]
        vivo = self.vivi.get(avvio.chiave(gioco))
        stato = da_quanto(time.time() - vivo.da) if vivo else _('Avvio in corso…') if gioco.id in self.partenze else _('Installato')
        self.dettaglio.aggiorna(gioco, stato, bool(vivo), self.note.get(gioco.id, ''))

    def _rimesso(self, pezzo):
        vivo = self.scaffale.pezzi.get(pezzo.posto.id)
        if vivo:
            vivo.grab_focus()

    def _gioca_o_ferma(self):
        gioco = self.dettaglio.gioco
        if avvio.chiave(gioco) in self.vivi:
            dialoghi.conferma(self, _('Interrompere {}?').format(gioco.titolo), _('Il gioco si chiude subito: quello che non hai salvato si perde.'),
                              _('Interrompi'), lambda: self.interrompi(gioco))
        else:
            self.gioca(gioco)

    # ---- 06, 18, 19 Giocare ----

    def gioca(self, gioco):
        if gioco.id in self.partenze or avvio.chiave(gioco) in self.vivi:
            return
        self.note.pop(gioco.id, None)
        self.partenze[gioco.id] = None, time.monotonic()
        self._racconta()
        if self.dettaglio.aperto and self.dettaglio.gioco.id == gioco.id:
            self.dettaglio.lancia()   # intanto il gioco parte davvero: l'animazione non lo ritarda

        def lavora():
            try:
                return avvio.avvia(gioco, copertine.CACHE / 'registri')
            except avvio.SenzaLauncher:
                return None

        def dopo(partita):
            if partita:
                self.partenze[gioco.id] = partita, time.monotonic()
                self._guarda_giochi()
                return
            self.partenze.pop(gioco.id, None)
            self.dettaglio.ferma_lancio()
            self._racconta()
            if gioco.sorgente in ('mano', 'cartelle'):
                self.avviso(_('Programma non trovato'), _('Non riesco ad avviare «{}».').format(gioco.comando[0]), [(_('Ho capito'), None)])
            else:
                self.avviso(_('Launcher non trovato'), _('{} non è installato o non si avvia.').format(NOMI[gioco.sorgente]), [(_('Ho capito'), None)])
        in_fondo(lavora, dopo)

    def _guarda_giochi(self):
        # Nascosta (di solito dietro un gioco): si rilegge tutto solo se aspetta un avvio o un gioco è finito.
        if not self.partenze and self.is_suspended() and avvio.ancora_vivi(self.vivi):
            return
        in_fondo(avvio.in_corso, self._visti)

    def _visti(self, adesso):
        chiavi = {avvio.chiave(g): g for g in self.archivio.sullo_scaffale()}
        for nome, vivo in self.vivi.items():
            if nome not in adesso and nome in chiavi:
                # shortcut: i minuti dei giochi senza launcher contano solo se la Libreria era aperta alla fine.
                g, minuti = self.archivio.giochi[chiavi[nome].id], round((time.time() - vivo.da) / 60)
                mio = g.sorgente in ('mano', 'cartelle')
                self.archivio.salva(replace(g, ultima=int(time.time()), minuti=g.minuti + minuti if mio else g.minuti))
        self.vivi = {n: v for n, v in adesso.items() if n in chiavi}
        for id_, (partita, da) in list(self.partenze.items()):
            gioco = self.archivio.giochi.get(id_)
            if not partita or not gioco:
                continue
            uscita = partita.processo.poll()
            attesa = time.monotonic() - da
            if avvio.chiave(gioco) in self.vivi:
                del self.partenze[id_]
            elif uscita:
                del self.partenze[id_]
                chi = _('{} ha chiuso l’avvio').format(NOMI[gioco.sorgente]) if gioco.sorgente not in ('mano', 'cartelle') else _('Il programma si è chiuso')
                self.avviso(_('Il gioco non è partito'), _('{} con un errore.').format(chi),
                            [(_('Riprova'), lambda g=gioco: self.gioca(g)), (_('Apri registro'), lambda r=partita.registro: self.apri_file(r) or True),
                             (_('Chiudi'), None)])
            elif uscita == 0 and gioco.sorgente in ('mano', 'cartelle'):
                del self.partenze[id_]
                self.note[id_] = _('Il programma si è chiuso subito. Se il gioco continua per conto suo, la Libreria non può vedere ' \
                                 'quando finisce né fermarlo.')
            elif attesa > PAZIENZA:
                del self.partenze[id_]
                self.note[id_] = _('Ho passato il gioco a {}, ma ancora non lo vedo in funzione: guarda lì.').format(NOMI[gioco.sorgente])
        self._racconta()

    def interrompi(self, gioco, forza=False):
        nome = avvio.chiave(gioco)
        avvio.ferma(nome, forza)

        def controlla():
            def dopo(vivi):
                self._visti(vivi)
                if nome in vivi and not forza:
                    self.avviso(_('{} non si chiude').format(gioco.titolo), _('Non risponde alla richiesta di chiudersi.'),
                                [(_('Forza chiusura'), lambda: self.interrompi(gioco, forza=True)), (_('Aspetta'), None)])
            in_fondo(avvio.in_corso, dopo)
            return False
        GLib.timeout_add(800, lambda: self._guarda_giochi() and None)
        GLib.timeout_add_seconds(6, controlla)

    # ---- 10 Menu ----

    def menu_gioco(self, gioco, sopra, x=None, y=None):
        vivo = avvio.chiave(gioco) in self.vivi
        aperto = self.dettaglio.aperto

        def poi(azione):
            """Le azioni sullo scaffale rimettono prima a posto il gioco."""
            def fai():
                if self.dettaglio.aperto:
                    self.dettaglio.chiudi()
                azione()
            return fai

        def sposta():
            self.disponi(True)
            self.mostra_gioco(gioco.id)

        def posa():
            if not self.disposizione.cambia_posa(gioco.id):
                self.di(_('Non c’è posto per un’altra posa.'))
            self._salva_posti()
            self.mostra_gioco(gioco.id)

        def altrove():
            self.disposizione.altro_posto(gioco.id, caso=True, appoggia=self.regole['appoggia'])
            self._salva_posti()
            self.mostra_gioco(gioco.id)
        voci = [('media-playback-start-symbolic', _('Gioca'), '', lambda: self.apri(gioco.id) or self.gioca(gioco), not vivo)]
        if not aperto:
            voci.append(('dialog-information-symbolic', _('Dettagli'), '', lambda: self.apri(gioco.id)))
        voci += [SEPARA, ('view-grid-symbolic', _('Sposta'), '', poi(sposta)),
                 ('object-rotate-right-symbolic', _('Cambia posa'), '', poi(posa)),
                 ('media-playlist-shuffle-symbolic', _('Altro posto a caso'), '', poi(altrove)),
                 ('image-x-generic-symbolic', _('Cambia copertina…'), '', lambda: dialoghi.scegli_copertina(self, self.archivio.giochi[gioco.id])),
                 SEPARA, ('folder-symbolic', _('Apri cartella del gioco'), '', lambda: self.apri_file(gioco.cartella),
                          bool(gioco.cartella) and Path(gioco.cartella).is_dir()),
                 ('user-trash-symbolic', _('Rimuovi dalla libreria…'), '', lambda: self.chiedi_rimuovi(gioco))]
        self.menu = Menu(sopra, voci, x, y)

    def _menu_dettaglio(self, pulsante):
        self.menu_gioco(self.dettaglio.gioco, pulsante)

    def apri_file(self, percorso):
        """22: la cartella si apre in File, il registro nell'editor."""
        def fatto(l, esito):
            try:
                l.launch_finish(esito)
            except GLib.Error:
                self.di(_('Non riesco ad aprirlo.'))
        Gtk.FileLauncher(file=Gio.File.new_for_path(str(percorso))).launch(self, None, fatto)

    # ---- 13, 14, 16 ----

    def aggiungi(self, titolo=''):
        self.fine_ricerca()
        dialoghi.aggiungi(self, titolo)

    def aggiungi_gioco(self, gioco):
        self.archivio.salva(gioco)
        self.togli_scheda()
        self._metti([gioco.id])
        self.archivio.salva_posti(self.disposizione)
        self._nuovi([gioco.id], _('Aggiunto'), _('Fatto'))
        self.aggiorna()
        self.copertine_mancanti()

    def impostazioni(self):
        dialoghi.impostazioni(self)

    def chiedi_rimuovi(self, gioco):
        dialoghi.conferma(self, _('Togliere {} dalla libreria?').format(gioco.titolo),
                          _('Sparisce solo dallo scaffale. Il gioco e i salvataggi restano sul computer.'), _('Togli dallo scaffale'),
                          lambda: self.rimuovi(gioco))

    def rimuovi(self, gioco):
        if self.dettaglio.aperto:
            self.dettaglio.chiudi()
        self.archivio.nascondi(gioco.id)
        self.disposizione.togli(gioco.id)
        self._salva_posti()
        self.di(_('{} tolto. Per rimetterlo: Impostazioni.').format(gioco.titolo))
        if not self.archivio.sullo_scaffale():
            self._benvenuto()

    # ---- 08, 09 Cerca ----

    def _cercato(self):
        cosa = piatto(self.casella.get_text().strip())
        s = self.scaffale
        if not cosa:
            if s.trovati is not None:
                s.trovati = None
                self.togli_scheda()
                self.aggiorna()
                if not self.archivio.sullo_scaffale():
                    self._benvenuto()
            return
        if self.dettaglio.aperto:
            self.dettaglio.chiudi()
        if s.disponi:
            self.disponi(False)
        s.trovati = [g.id for g in self.archivio.sullo_scaffale() if cosa in piatto(g.titolo)]
        self.trovati_in_ordine = sorted(s.trovati, key=lambda i: (not piatto(self.archivio.giochi[i].titolo).startswith(cosa),
                                                                  self.archivio.giochi[i].titolo))
        posti = self.disposizione.posti
        if s.trovati and not any(posti[i].libreria == s.libreria for i in s.trovati):
            s.libreria = posti[self.trovati_in_ordine[0]].libreria
        self.aggiorna()
        if s.trovati:
            self.togli_scheda()
            self.annuncia(_('1 gioco trovato') if len(s.trovati) == 1 else _('{} giochi trovati').format(len(s.trovati)))
        else:
            scritto = self.casella.get_text().strip()
            self._scheda(_('Nessun «{}» sugli scaffali').format(scritto), _('Controlla il nome, oppure aggiungilo a mano.'),
                         [(_('Aggiungi «{}»').format(scritto), lambda: self.aggiungi(scritto)), (_('Cancella ricerca'), self.fine_ricerca)], 454)
            self.annuncia(_('Nessun «{}» sugli scaffali').format(scritto))

    def _apri_trovato(self):
        self._cercato()
        if self.scaffale.trovati:
            primo = self.trovati_in_ordine[0]
            self.fine_ricerca()
            self.apri(primo)

    def fine_ricerca(self):
        if self.casella.get_text():
            self.casella.set_text('')
            self._cercato()
        if self.get_focus() and self.get_focus().is_ancestor(self.casella):
            self._fuoco_sul_primo()

    def _fuoco_sul_primo(self):
        primo = next((p for p in self.scaffale.pezzi.values() if p.gioco), None)
        if primo:
            primo.grab_focus()

    def _chiudi(self, *_):
        self.archivio.salva_posti(self.disposizione)
        GLib.source_remove(self.filo_giochi)
        return False


def _pesa(cartella):
    """Byte su disco di una cartella, senza seguire i collegamenti."""
    tutto = 0
    for dove, _c, file in os.walk(cartella):
        for f in file:
            try:
                tutto += os.lstat(os.path.join(dove, f)).st_blocks * 512
            except OSError:
                continue
    return tutto
