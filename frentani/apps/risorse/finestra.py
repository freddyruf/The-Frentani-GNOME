"""La finestra di Risorse: barra nera, elenchi, pagine dell'hardware."""
import fcntl
import os
import re
import signal
import socket
import struct
import subprocess
import time
from collections import deque

import gi
from gi.repository import Adw, Gio, GLib, Gtk

from comune import Dialogo, Levetta, Menu, in_fondo, riga, scatola, svuota, tasto, tendina, testo

from . import dati as d
from .elenco import COLONNE, SOLO_PROCESSI, Elenco
from .grafici import PUNTI, Barre, Riquadri, Scheda
from testi import _, ngettext

NICE = [(_('Molto alta'), -20), (_('Alta'), -10), (_('Normale'), 0), (_('Bassa'), 10), (_('Molto bassa'), 19)]
INTERVALLI = [(_('Molto veloce'), .5), (_('Veloce'), 1.0), (_('Normale'), 2.0), (_('Lento'), 5.0)]
SESSIONE = {'systemd', 'gnome-shell', 'gnome-session-service', 'pipewire', 'wireplumber', 'Xwayland', 'dbus-daemon',
            'dbus-broker', 'gdm-wayland-session'}
SCORCIATOIE = [(_('Cerca'), 'Ctrl+F'), (_('Informazioni'), 'Ctrl+I'), (_('Termina'), _('Canc')), (_('Forza chiusura'), _('Maiusc+Canc')),
               (_('Sospendi / continua'), _('Ctrl+S / Ctrl+C')), (_('Preferenze'), 'Ctrl+,'), (_('Menu'), 'F10'),
               (_('Scorciatoie'), 'F1'), (_('Esci'), 'Ctrl+Q')]
STATI_BATTERIA = {'Charging': _('In carica'), 'Discharging': _('In uso'), 'Full': _('Carica'), 'Not charging': _('Collegata')}


def nome_nice(nice):
    return min(NICE, key=lambda n: abs(n[1] - nice))[0]


def ip_di(interfaccia):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            return socket.inet_ntoa(fcntl.ioctl(s, 0x8915, struct.pack('256s', interfaccia.encode()[:15]))[20:24])
        except OSError:
            return '—'


def nome_scheda(cartella):
    """'AMD Radeon RX 6600 (Navi 23)' da lspci; lo slot è il nome della cartella."""
    try:
        riga_ = subprocess.run(['lspci', '-mm', '-s', os.path.basename(os.path.realpath(cartella))],
                               capture_output=True, text=True, timeout=5, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        riga_ = ''
    pezzi = re.findall(r'"([^"]*)"', riga_)
    if len(pezzi) < 3:
        return _('Scheda video')
    marca = re.search(r'\[([^\]/]+)', pezzi[1])
    modello = re.search(r'(.*?)\s*\[(.+)\]', pezzi[2])
    return f"{marca.group(1) if marca else pezzi[1].split()[0]} " + (
        f'{modello.group(2)} ({modello.group(1)})' if modello else pezzi[2])


class Finestra(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('Risorse'))
        self.add_css_class('frentani')
        self.add_css_class('risorse')
        self.regole = app.regole
        larga, alta, piena = self.regole['finestra']
        self.set_default_size(larga, alta)
        self.set_size_request(480, 400)
        if piena:
            self.maximize()
        self.sistema = d.Sistema()
        self.veloce = d.Velocita()
        self.storie, self.valori, self.voci, self.pagine = {}, {}, {}, {}
        self.processi, self.app_aperte, self.video = [], [], {}
        self.pagina, self.scelta, self.giro, self.filo = None, None, 0, 0
        self.moduli = None
        self._leggi_app()
        self.controllo_app = Gio.AppInfoMonitor.get()
        self.controllo_app.connect('changed', lambda *_: self._leggi_app())

        self.lista = scatola(True)
        barra = scatola(True, 0, testo(_('Risorse'), 'nome-app'),
                        Gtk.ScrolledWindow(child=self.lista, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True))
        barra.add_css_class('barra')
        self.titolo = testo('', 'titolo-pagina', accessible_role=Gtk.AccessibleRole.HEADING)
        self.sotto = testo('', 'sotto')
        self.adesso = testo('', 'adesso', xalign=1, valign=Gtk.Align.END)
        self.casella = Gtk.SearchEntry(placeholder_text=_('Cerca'), visible=False, valign=Gtk.Align.START, width_request=220)
        self.casella.connect('search-changed', lambda *_: self._cercato())
        self.casella.connect('stop-search', lambda *_: self.fine_ricerca())
        self.casella.set_key_capture_widget(self)
        self.b_barra = tasto(None, 'sidebar-show-symbolic', lambda: self.divisa.set_show_sidebar(True), 'tondo-no',
                             suggerimento=_('Barra laterale'), valign=Gtk.Align.START, visible=False)
        self.b_menu = tasto(None, 'view-more-symbolic', self._menu, 'tondo-no', suggerimento=_('Menu'))
        tasti = scatola(False, 8, self.casella, tasto(None, 'system-search-symbolic', self.cerca, 'tondo-no', suggerimento=_('Cerca')),
                        self.b_menu, Gtk.WindowControls(side=Gtk.PackType.END), valign=Gtk.Align.START, halign=Gtk.Align.END)
        testata = scatola(False, 13, self.b_barra, scatola(True, 0, self.titolo, self.sotto, hexpand=True),
                          scatola(True, 0, tasti, self.adesso))
        testata.add_css_class('testata')
        self.contenuto = Gtk.Stack(vexpand=True, margin_start=21, margin_end=21, margin_top=8, margin_bottom=21,
                                   hhomogeneous=False, vhomogeneous=False)
        self.avvisi = Adw.ToastOverlay(child=scatola(True, 0, Gtk.WindowHandle(child=testata), self.contenuto))
        self.divisa = Adw.OverlaySplitView(sidebar=barra, content=self.avvisi, min_sidebar_width=233, max_sidebar_width=233)
        self.set_content(self.divisa)
        stretta = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 859px'))
        stretta.add_setter(self.divisa, 'collapsed', True)
        stretta.add_setter(self.b_barra, 'visible', True)
        self.add_breakpoint(stretta)

        self._elenchi()
        self._azioni()
        self.regole.connect('changed', self._regole_cambiate)
        self.connect('close-request', self._chiudi)
        self.battito(ripeti=False)
        self.vai('app')
        self._riprogramma(.5)

    @property
    def unita(self):
        r = self.regole
        return d.Unita(r['dati-binari'], r['temperatura'], r['rete-in-bit'])

    def _leggi_app(self):
        self.info = {}
        for info in Gio.AppInfo.get_all():
            if info.should_show():
                nome = info.get_id().removesuffix('.desktop')
                self.info[nome] = info
                self.info.setdefault(nome.lower(), info)

    # ---- raccolta ----

    def _riprogramma(self, tra=None):
        if self.filo:
            GLib.source_remove(self.filo)
        # Nascosta tiene vivi solo i grafici, ogni 5 secondi.
        tra = tra or (5 if self.is_suspended() else self.regole['intervallo'])
        self.filo = GLib.timeout_add(int(tra * 1000), self._scade)

    def _scade(self):
        self.filo = 0
        self.battito()
        return False

    def battito(self, ripeti=True):
        ora, s = time.monotonic(), self.sistema
        nascosta = self.is_suspended()
        cpu, core = s.processore()
        self._nota('cpu', cpu)
        for n, uso in enumerate(core):
            self._nota(f'core{n}', uso)
        self.valori['memoria'] = m = s.memoria()
        self._nota('memoria', m['uso'])
        self._nota('swap', m['swap uso'])
        self.dischi = {x.nome: x for x in s.dischi(self.regole['dischi-virtuali'])}
        for n, x in self.dischi.items():
            letti, scritti = (self.veloce(f'{n}{c}', v, ora) for c, v in (('L', x.letti), ('S', x.scritti)))
            fermo = self.veloce(f'{n}A', x.occupato, ora)
            self._nota(f'{n}L', letti)
            self._nota(f'{n}S', scritti)
            self._nota(f'{n}T', None if letti is None or scritti is None else letti + scritti)
            self._nota(f'{n}A', None if fermo is None else min(100, fermo / 10))
        self.reti = {x.nome: x for x in s.reti(self.regole['interfacce-virtuali'])}
        for n, x in self.reti.items():
            self._nota(f'{n}R', self.veloce(f'{n}R', x.ricevuti, ora))
            self._nota(f'{n}I', self.veloce(f'{n}I', x.inviati, ora))
        self.schede = {f'gpu{n}': (c, driver, s.scheda(c)) for n, (c, driver) in enumerate(s.schede())}
        for n, (_c, _driver, v) in self.schede.items():
            self._nota(n, v['uso'])
            self._nota(f'{n}M', v['memoria'])
        self.batteria = s.batteria()
        if self.batteria:
            self._nota('batteria', self.batteria['carica'])
        in_vista = self.pagina in ('app', 'processi')
        # Fuori dagli elenchi i processi servono solo per i conti della barra: uno ogni tre.
        if not nascosta and (in_vista or self.giro % 3 == 0):
            self._processi(ora)
        self.giro += 1
        if not nascosta:
            self._barra()
            if self.pagina:
                self._pagina_aggiorna()
        if ripeti:
            self._riprogramma()

    def _nota(self, nome, valore):
        self.storie.setdefault(nome, deque([None] * PUNTI, PUNTI)).append(valore)

    def ultimo(self, nome):
        return self.storie[nome][-1] if nome in self.storie else None

    def _processi(self, ora):
        self.processi = self.sistema.processi(ora)
        colonne = {*self.regole['colonne-app'], *self.regole['colonne-processi']}
        if colonne & {'swap', 'gpu', 'vram'} or str(self.pagina).startswith('gpu'):
            self.video = self.sistema.extra(self.processi, ora)
        nomi = {}
        for p in self.processi:
            if p.app and (info := self.info.get(p.app) or self.info.get(p.app.lower())):
                nomi[p.app] = p.nome_app = info.get_display_name()
        if self.regole['processore-per-core']:
            for p in self.processi:
                p.cpu = None if p.cpu is None else p.cpu * self.sistema.core
        self.app_aperte = d.raggruppa(self.processi, nomi)
        self.elenco_app.metti(self.app_aperte, self._icona)
        self.elenco_processi.metti(self.processi)

    def _icona(self, app):
        info = self.info.get(app.id) or self.info.get(app.id.lower())
        return (info and info.get_icon()) or Gio.ThemedIcon.new('application-x-executable' if app.id else 'computer')

    # ---- barra laterale ----

    def _barra(self):
        u = self.unita
        n_app = sum(1 for a in self.app_aperte if a.id)
        voci = [('app', _('Applicazioni'), 'tondo', _('{} aperte').format(n_app) if n_app != 1 else '1 aperta'),
                ('processi', _('Processi'), 'tondo', str(len(self.processi))), None,
                ('cpu', _('Processore'), 'cpu', d.percento(self.ultimo('cpu'))),
                ('memoria', _('Memoria'), 'memoria', u.byte(self.ultimo('memoria')))]
        voci += [(f'disco:{n}', x.titolo, 'disco', u.velocita(self.ultimo(f'{n}T') or 0)) for n, x in self.dischi.items()]
        voci += [(f'rete:{n}', x.titolo, 'rete', u.rete((self.ultimo(f'{n}R') or 0) + (self.ultimo(f'{n}I') or 0)))
                 for n, x in self.reti.items()]
        voci += [(n, _('Scheda video'), 'gpu', d.percento(self.ultimo(n))) for n in self.schede]
        if self.batteria:
            voci.append(('batteria', _('Batteria'), 'batteria', d.percento(self.ultimo('batteria'))))
        chiavi = [v and v[:3] for v in voci]
        if chiavi != getattr(self, 'chiavi_barra', None):
            self.chiavi_barra = chiavi
            svuota(self.lista)
            self.voci = {}
            for voce in voci:
                if voce is None:
                    self.lista.append(Gtk.Separator())
                    continue
                chiave, nome, segno, _v = voce
                valore = testo('', 'valore')
                quadro = Gtk.Box(valign=Gtk.Align.CENTER)
                quadro.add_css_class('segno')
                quadro.add_css_class(segno)
                b = Gtk.Button(child=scatola(False, 8, quadro, scatola(True, 0, testo(nome, 'nome'), valore,
                                                                      valign=Gtk.Align.CENTER)))
                b.connect('clicked', lambda *_, c=chiave: self.vai(c))
                self.lista.append(b)
                self.voci[chiave] = (b, valore)
            if self.pagina and self._voce_di(self.pagina) not in self.voci:
                self.vai('app')  # Il disco o la rete che si guardava è stato tolto.
            self._segna()
        for voce in voci:
            if voce:
                self.voci[voce[0]][1].set_text(voce[3])

    @staticmethod
    def _voce_di(pagina):
        return 'cpu' if pagina == 'core' else pagina

    def _segna(self):
        for chiave, (b, _v) in self.voci.items():
            (b.add_css_class if chiave == self._voce_di(self.pagina) else b.remove_css_class)('scelta')

    # ---- pagine ----

    def vai(self, pagina):
        if pagina not in self.pagine:
            tipo, _, nome = pagina.partition(':')
            costruisci = getattr(self, f'_pagina_{"gpu" if tipo.startswith("gpu") else tipo}')
            self.pagine[pagina] = costruisci(nome or pagina)
            self.contenuto.add_named(self.pagine[pagina][0], pagina)
        self.pagina = pagina
        self.contenuto.set_visible_child_name(pagina)
        elenco = pagina in ('app', 'processi')
        self.adesso.set_visible(not elenco)
        if self.divisa.get_collapsed():
            self.divisa.set_show_sidebar(False)
        self._segna()
        if elenco:
            if self.giro > 1:  # All'avvio li ha appena letti il primo battito.
                self._processi(time.monotonic())
            self._cercato()
        self._scelto(self._elenco().scelto() if elenco else None)
        self._pagina_aggiorna()

    def _pagina_aggiorna(self):
        if self.pagina in self.pagine:
            self.pagine[self.pagina][1]()

    def _testa(self, titolo, sotto, adesso=''):
        self.titolo.set_text(titolo)
        self.sotto.set_text(sotto)
        self.adesso.set_text(adesso)

    def _barre(self, tipo, storia, massimo=None, dici=d.percento, **altro):
        self.storie.setdefault(storia, deque([None] * PUNTI, PUNTI))
        return Barre(tipo, self.storie[storia], massimo, griglia=self.regole['griglia'], dici=dici, **altro)

    @staticmethod
    def _colonna(*pezzi):
        dentro = scatola(True, 8, *pezzi)
        return Gtk.ScrolledWindow(child=dentro, hscrollbar_policy=Gtk.PolicyType.NEVER)

    def _hardware(self, *pezzi):
        """I riquadri stanno 13 px più in basso dei grafici, come in Figma."""
        for p in pezzi:
            if isinstance(p, Riquadri):
                p.set_margin_top(13)
        return self._colonna(*pezzi)

    def _pagina_cpu(self, _nome):
        s, info = self.sistema, self.sistema.info_cpu
        grafico = Scheda(_('Utilizzo totale'), self._barre('cpu', 'cpu', 100), 377)
        quadri = Riquadri([_('Core logici'), _('Core fisici'), _('Frequenza'), _('Temperatura'), _('Architettura'), _('Virtualizzazione'),
                           _('Frequenza massima'), _('Acceso da')])
        apri = tasto(_('Mostra i {} core').format(s.core), None, lambda: self.vai('core'), 'tasto-frentani', 'primario',
                     halign=Gtk.Align.START, margin_top=21, width_request=170)
        fisici = info['fisici']
        nome = info['nome'] + (_(' · {} core').format(fisici) if fisici else '')

        def hz(v):
            return _('Non disponibile') if v is None else f'{v / 1e9:.2f}'.rstrip('0').rstrip('.').replace('.', ',') + _(' GHz')

        def aggiorna():
            uso = d.percento(self.ultimo('cpu')) if self.ultimo('cpu') is not None else '…'
            self._testa(_('Processore'), nome, uso)
            grafico.aggiorna(uso, self.regole['intervallo'])
            adesso, massima = s.frequenza()
            quadri.metti({_('Core logici'): str(s.core), _('Core fisici'): str(fisici or _('Non disponibile')),
                          _('Frequenza'): hz(adesso), _('Temperatura'): self.unita.gradi(s.temperatura_cpu()),
                          _('Architettura'): os.uname().machine, _('Virtualizzazione'): info['virtuale'],
                          _('Frequenza massima'): hz(massima), _('Acceso da'): d.durata(s.acceso_da())})
        return self._hardware(grafico, quadri, apri), aggiorna

    def _pagina_core(self, _nome):
        quanti = self.sistema.core
        griglia = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        colonne = 4 if quanti <= 16 else 6 if quanti <= 36 else 8
        quadri = []
        for n in range(quanti):
            q = Scheda(f'CPU {n + 1}', self._barre('cpu', f'core{n}', 100, quante=18), 134, piccola=True)
            griglia.attach(q, n % colonne, n // colonne, 1, 1)
            quadri.append(q)
        torna = tasto(_('‹ Totale'), None, lambda: self.vai('cpu'), 'tasto-frentani', halign=Gtk.Align.START,
                      margin_top=5, width_request=110)

        def aggiorna():
            self._testa(_('Core logici'), _('Un riquadro per ognuno dei {}').format(quanti), d.percento(self.ultimo('cpu')))
            for n, q in enumerate(quadri):
                q.aggiorna(d.percento(self.ultimo(f'core{n}')), self.regole['intervallo'])
        # Scorre solo la griglia: coi molti core o sugli schermi bassi il ritorno ai totali resta in vista.
        scorre = Gtk.ScrolledWindow(child=griglia, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True)
        return scatola(True, 8, scorre, torna), aggiorna

    def _pagina_memoria(self, _nome):
        def byte(v):
            return self.unita.byte(v)
        m = self.valori['memoria']
        ram = Scheda(_('Memoria in uso'), self._barre('memoria', 'memoria', m['totale'] or None, byte), 233)
        swap = Scheda(_('Swap'), self._barre('memoria', 'swap', m['swap totale'] or None, byte), 136)
        quadri = Riquadri([_('Disponibile'), _('In cache'), _('Libera'), _('Condivisa'), _('Swap totale'), _('Swap in uso'), _('Tipo'), _('Moduli')],
                          {_('Tipo'): self._leggi_moduli, _('Moduli'): self._leggi_moduli})

        def aggiorna():
            m = self.valori['memoria']
            uso = byte(m['uso'])
            self._testa(_('Memoria'), f"{byte(m['totale'])} utilizzabili", uso)
            passo = self.regole['intervallo']
            ram.aggiorna(_('{} di {}').format(uso, byte(m['totale'])), passo)
            swap.aggiorna(_('{} di {}').format(byte(m['swap uso']), byte(m['swap totale'])) if m['swap totale'] else _('Nessuna'), passo)
            tipo, moduli = self.moduli or (_('Richiede accesso'), _('Richiede accesso'))
            quadri.metti({_('Disponibile'): byte(m['disponibile']), _('In cache'): byte(m['cache']), _('Libera'): byte(m['libera']),
                          _('Condivisa'): byte(m['condivisa']), _('Swap totale'): byte(m['swap totale']),
                          _('Swap in uso'): byte(m['swap uso']), _('Tipo'): tipo, _('Moduli'): moduli})
        return self._hardware(ram, swap, quadri), aggiorna

    def _leggi_moduli(self):
        def chiedi():
            try:
                return subprocess.run(['pkexec', '/usr/sbin/dmidecode', '-t', '17'], capture_output=True, text=True,
                                      timeout=120, check=False)
            except (OSError, subprocess.TimeoutExpired):
                return None

        def dopo(fatto):
            if fatto is None or fatto.returncode:
                self.avvisa(_('Senza permesso il tipo di memoria non si può leggere'))
                return
            self.moduli = d.moduli_di(fatto.stdout)
            self._pagina_aggiorna()
        in_fondo(chiedi, dopo)

    def _pagina_disco(self, nome):
        attivita = Scheda(_('Attività'), self._barre('disco', f'{nome}A', 100), 233)
        flusso = Scheda(_('Lettura e scrittura'), self._barre('disco', f'{nome}T', None, lambda v: self.unita.velocita(v),
                                                          sopra=self.storie.setdefault(f'{nome}S', deque([None] * PUNTI, PUNTI))), 136)
        quadri = Riquadri([_('Capacità'), _('Tipo'), _('Dispositivo'), _('Rimovibile'), _('Letti in totale'), _('Scritti in totale'),
                           _('Scrivibile'), _('Temperatura')])

        def aggiorna():
            x, u = self.dischi.get(nome), self.unita
            if not x:
                return
            self._testa(x.titolo, f'{x.modello} · {u.byte(x.capacita)}', u.velocita(self.ultimo(f'{nome}T') or 0))
            passo = self.regole['intervallo']
            attivita.aggiorna(d.percento(self.ultimo(f'{nome}A')), passo)
            flusso.aggiorna(f"L {u.velocita(self.ultimo(f'{nome}L') or 0)} · S {u.velocita(self.ultimo(f'{nome}S') or 0)}", passo)
            quadri.metti({_('Capacità'): u.byte(x.capacita), _('Tipo'): x.tipo, _('Dispositivo'): nome,
                          _('Rimovibile'): _('Sì') if x.rimovibile else _('No'), _('Letti in totale'): u.byte(x.letti),
                          _('Scritti in totale'): u.byte(x.scritti), _('Scrivibile'): _('Sì') if x.scrivibile else _('No'),
                          _('Temperatura'): u.gradi(x.temperatura)})
        return self._hardware(attivita, flusso, quadri), aggiorna

    def _pagina_rete(self, nome):
        def rete(v):
            return self.unita.rete(v)
        dentro = Scheda(_('Ricezione'), self._barre('rete', f'{nome}R', None, rete), 233)
        fuori = Scheda(_('Invio'), self._barre('rete', f'{nome}I', None, rete), 136)
        fili = self.reti[nome].senza_fili
        nomi = [_('Stato'), _('Velocità'), _('Ricevuti'), _('Inviati'), _('Indirizzo IPv4'), _('Indirizzo MAC'), _('Driver'), _('Interfaccia')]
        quadri = Riquadri(nomi + ([_('Nome della rete'), _('Segnale')] if fili else []))

        def aggiorna():
            x, u = self.reti.get(nome), self.unita
            if not x:
                return
            ricevo, invio = self.ultimo(f'{nome}R') or 0, self.ultimo(f'{nome}I') or 0
            self._testa(x.titolo, nome, rete(ricevo + invio))
            dentro.aggiorna(rete(ricevo), self.regole['intervallo'])
            fuori.aggiorna(rete(invio), self.regole['intervallo'])
            veloce, ssid, segnale = (x.velocita, None, None) if not fili else self._senza_fili(nome)
            testo_velocita = '—' if not veloce else d.Unita(rete_bit=True).rete(veloce / 8)
            valori = {_('Stato'): x.stato, _('Velocità'): testo_velocita, _('Ricevuti'): u.byte(x.ricevuti),
                      _('Inviati'): u.byte(x.inviati), _('Indirizzo IPv4'): ip_di(nome), _('Indirizzo MAC'): x.mac.upper(),
                      _('Driver'): x.driver, _('Interfaccia'): nome}
            if fili:
                valori |= {_('Nome della rete'): ssid or '—', _('Segnale'): d.percento(segnale) if segnale is not None else '—'}
            quadri.metti(valori)
        return self._hardware(dentro, fuori, quadri), aggiorna

    def _senza_fili(self, nome):
        """(bit al secondo, nome della rete, segnale) da NetworkManager."""
        try:
            if not hasattr(self, 'nm'):
                gi.require_version('NM', '1.0')
                from gi.repository import NM
                self.nm = NM.Client.new(None)
            scheda = self.nm.get_device_by_iface(nome)
            punto = scheda.get_active_access_point()
            if punto:
                ssid = punto.get_ssid()
                return scheda.get_bitrate() * 1000, ssid and ssid.get_data().decode('utf-8', 'replace'), punto.get_strength()
        except (ValueError, ImportError, GLib.Error, AttributeError):
            self.nm = None
        return None, None, None

    def _pagina_gpu(self, nome):
        # shortcut: percentuale e sensori vengono da amdgpu; per Intel e NVIDIA si vede
        # «Non disponibile» finché non serve leggere i915/xe o NVML su una macchina che li ha.
        cartella, driver, prima = self.schede[nome]
        uso = Scheda(_('Utilizzo'), self._barre('gpu', nome, 100), 233)
        memoria = Scheda(_('Memoria video'), self._barre('gpu', f'{nome}M', prima['totale'], lambda v: self.unita.byte(v)), 136)
        quadri = Riquadri([_('Driver'), _('Temperatura'), _('Consumo'), _('Ventola'), _('Frequenza GPU'), _('Frequenza memoria'),
                           _('Encoder'), _('Decoder')])
        modello = nome_scheda(cartella)

        def con(valore, sigla, diviso=1):
            return _('Non disponibile') if valore is None else f'{valore / diviso:.0f} {sigla}'

        def aggiorna():
            if nome not in self.schede:
                return
            v, u = self.schede[nome][2], self.unita
            self._testa(_('Scheda video'), modello, d.percento(v['uso']))
            uso.aggiorna(d.percento(v['uso']), self.regole['intervallo'])
            memoria.aggiorna(_('{} di {}').format(u.byte(v['memoria']), u.byte(v['totale'])) if v['totale'] else _('Non disponibile'),
                             self.regole['intervallo'])
            quadri.metti({_('Driver'): driver, _('Temperatura'): u.gradi(v['gradi']), _('Consumo'): con(v['watt'], 'W'),
                          _('Ventola'): con(v['ventola'], 'giri/min'), _('Frequenza GPU'): con(v['frequenza'], _('MHz'), 1e6),
                          _('Frequenza memoria'): con(v['frequenza memoria'], _('MHz'), 1e6),
                          _('Encoder'): d.percento(self.video.get('enc')), _('Decoder'): d.percento(self.video.get('dec'))})
        return self._hardware(uso, memoria, quadri), aggiorna

    def _pagina_batteria(self, _nome):
        carica = Scheda(_('Carica'), self._barre('batteria', 'batteria', 100), 377)
        quadri = Riquadri([_('Stato'), _('Potenza'), _('Salute'), _('Cicli')])

        def aggiorna():
            b = self.batteria
            if not b:
                return
            self._testa(_('Batteria'), STATI_BATTERIA.get(b['stato'], _('Stato sconosciuto')), d.percento(b['carica']))
            carica.aggiorna(d.percento(b['carica']), self.regole['intervallo'])
            quadri.metti({_('Stato'): STATI_BATTERIA.get(b['stato'], _('Non disponibile')),
                          _('Potenza'): _('Non disponibile') if b['watt'] is None else f"{b['watt']:.1f} W".replace('.', ','),
                          _('Salute'): d.percento(b['salute']), _('Cicli'): str(b['cicli'] or _('Non disponibile'))})
        return self._hardware(carica, quadri), aggiorna

    # ---- elenchi ----

    def _elenchi(self):
        for nome, titolo in (('app', _('Applicazione')), ('processi', _('Processo'))):
            elenco = Elenco(titolo, [c for c in self.regole[f'colonne-{nome}'] if c in COLONNE], self._scrivi_dato,
                            self._scelto, self.informazioni, self._menu_riga, self._menu_colonne)
            setattr(self, f'elenco_{nome}', elenco)

    def _pagina_elenco(self, nome, titolo, elenco):
        info = tasto(_('Informazioni'), None, self.informazioni, 'tasto-frentani', width_request=140)
        priorita = tasto(_('Priorità'), None, self.priorita, 'tasto-frentani', width_request=110, visible=nome == 'processi')
        azioni = tasto(_('Azioni ⌃'), None, lambda: Menu(azioni, self._voci_azioni()), 'tasto-frentani', width_request=120)
        termina = tasto(_('Termina'), None, self.termina, 'tasto-frentani', 'distruttivo', width_request=140)
        fila = scatola(False, 8, info, priorita, azioni, scatola(hexpand=True), termina, visible=False, margin_top=13)
        vuoto = scatola(True, 13, testo('', 'vuoto', xalign=.5), tasto(_('Cancella la ricerca'), None, self.fine_ricerca,
                        'tasto-frentani', halign=Gtk.Align.CENTER), valign=Gtk.Align.CENTER, vexpand=True, visible=False)
        setattr(self, f'fila_{nome}', (fila, termina, azioni, priorita, vuoto))

        def aggiorna():
            cerca = self.casella.get_text().strip()
            quanti = elenco.ordinate.get_n_items()
            ordine = 'nome' if elenco.ordine() == 'nome' else COLONNE[elenco.ordine()][0].lower()
            if cerca:
                sotto = ngettext('{} risultato per «{}»', '{} risultati per «{}»', quanti).format(quanti, cerca)
            elif nome == 'app':
                sotto = _('{} in elenco · ordinate per {}').format(quanti, ordine)
            else:
                sotto = _('{} attivi · ordinati per {}').format(quanti, ordine)
            self._testa(titolo, sotto)
            nulla = bool(cerca) and not quanti
            vuoto.get_first_child().set_text(_('Nessun risultato per «{}»').format(cerca))
            vuoto.set_visible(nulla)
            elenco.set_visible(not nulla)
        return scatola(True, 0, elenco, vuoto, fila), aggiorna

    def _pagina_app(self, _nome):
        return self._pagina_elenco('app', _('Applicazioni'), self.elenco_app)

    def _pagina_processi(self, _nome):
        return self._pagina_elenco('processi', _('Processi'), self.elenco_processi)

    def _elenco(self):
        return self.elenco_processi if self.pagina == 'processi' else self.elenco_app

    def _scrivi_dato(self, colonna, dato):
        u = self.unita
        valore = getattr(dato, colonna, None)
        if colonna == 'nome':
            return dato.nome + (_(' · Sospesa') if dato.sospeso else '')
        if colonna in ('cpu', 'gpu'):
            return '—' if valore is None else d.percento(valore)
        if colonna == 'disco':
            return '—' if valore is None else u.velocita(valore) if valore >= 1 else '0'
        if colonna in ('memoria', 'swap', 'vram'):
            return '—' if valore is None else u.byte(valore)
        return nome_nice(valore) if colonna == 'nice' else str(valore)

    def _scelto(self, dato):
        # I processi di una app cambiano a ogni lettura: si tiene l'ultimo dato noto.
        self.scelta = dato
        for nome in ('app', 'processi'):
            if pezzi := getattr(self, f'fila_{nome}', None):
                fila, termina, azioni, priorita, _v = pezzi
                fila.set_visible(bool(dato) and nome == self.pagina)
                if dato:
                    libero = self._toccabile(dato)
                    for b in (termina, azioni, priorita):
                        b.set_sensitive(libero)

    @staticmethod
    def _toccabile(dato):
        """«Sistema» non è un'app e il processo 1 non si tocca."""
        return bool(dato.id) if isinstance(dato, d.App) else dato.pid > 1

    def cerca(self):
        if self.pagina not in ('app', 'processi'):
            self.vai('app')
        self.casella.set_visible(True)
        self.casella.grab_focus()

    def _cercato(self):
        scritta = self.casella.get_text()
        if scritta and self.pagina and self.pagina not in ('app', 'processi'):
            self.vai('app')
        self.casella.set_visible(bool(scritta) or self.casella.has_focus())
        self.elenco_app.filtra(scritta)
        self.elenco_processi.filtra(scritta)
        self._pagina_aggiorna()

    def fine_ricerca(self):
        self.casella.set_text('')
        self.casella.set_visible(False)
        self._elenco().vista.grab_focus()
        self._cercato()

    def _menu_colonne(self, sopra, x, y):
        nome = 'processi' if self.pagina == 'processi' else 'app'
        chiave = f'colonne-{nome}'

        def cambia(c):
            ora = [x for x in self.regole[chiave] if x != c] if c in self.regole[chiave] else [*self.regole[chiave], c]
            self.regole[chiave] = [x for x in COLONNE if x in ora]
        Menu(sopra, [('object-select-symbolic' if c in self.regole[chiave] else None, COLONNE[c][0], '', lambda c=c: cambia(c))
                     for c in COLONNE if c != 'nome' and c != 'memoria' and (nome == 'processi' or c not in SOLO_PROCESSI)], x, y)

    # ---- azioni ----

    def _azioni(self):
        for nome, fai, tasti in (
                ('cerca', self.cerca, '<Control>f'), ('informazioni', self.informazioni, '<Control>i'),
                ('termina', self.termina, 'Delete'), ('forza', self.forza, '<Shift>Delete'),
                ('sospendi', lambda: self._segnale(signal.SIGSTOP), '<Control>s'),
                ('continua', lambda: self._segnale(signal.SIGCONT), '<Control>c'),
                ('preferenze', self.preferenze, '<Control>comma'), ('scorciatoie', self.scorciatoie, '<Control>question|F1'),
                ('menu', self._menu, 'F10'),
                ('chiudi', self.close, '<Control>w|<Control>q')):
            azione = Gio.SimpleAction.new(nome, None)
            azione.connect('activate', lambda *_, fai=fai: fai())
            self.add_action(azione)
            self.get_application().set_accels_for_action(f'win.{nome}', tasti.split('|'))

    def _voci_azioni(self):
        processo = isinstance(self.scelta, d.Processo)
        fermo = self.scelta.sospeso
        return [('dialog-information-symbolic', _('Informazioni'), 'Ctrl+I', self.informazioni),
                *([('frentani-processore-symbolic', _('Priorità…'), '', self.priorita),
                   ('view-grid-symbolic', _('Affinità ai core…'), '', self.affinita)] if processo else []), None,
                ('window-close-symbolic', _('Termina'), _('Canc'), self.termina),
                ('process-stop-symbolic', _('Forza chiusura'), _('Maiusc+Canc'), self.forza), None,
                ('media-playback-pause-symbolic', _('Sospendi'), 'Ctrl+S', lambda: self._segnale(signal.SIGSTOP), not fermo),
                ('media-playback-start-symbolic', _('Continua'), 'Ctrl+C', lambda: self._segnale(signal.SIGCONT), fermo)]

    def _menu_riga(self, sopra, x, y):
        if self.scelta and self._toccabile(self.scelta):
            Menu(sopra, self._voci_azioni(), x, y)

    def _menu(self):
        Menu(self.b_menu, [('system-search-symbolic', _('Cerca'), 'Ctrl+F', self.cerca),
                           ('preferences-system-symbolic', _('Preferenze'), 'Ctrl+,', self.preferenze),
                           ('input-keyboard-symbolic', _('Scorciatoie'), 'Ctrl+?', self.scorciatoie), None,
                           ('dialog-information-symbolic', _('Informazioni su Risorse'), '', self.su_risorse)])

    def _chi(self):
        return self.scelta.processi if isinstance(self.scelta, d.App) else [self.scelta]

    def _pronta(self):
        return self.scelta and self.pagina in ('app', 'processi') and self._toccabile(self.scelta)

    def termina(self):
        self._conferma(_('Terminare {}?'), _('Il lavoro non salvato può andare perso.'), _('Il processo {} verrà chiuso.'),
                       _('Termina'), signal.SIGTERM)

    def forza(self):
        self._conferma(_('Forzare la chiusura?'), _('{} si chiude subito, senza salvare.'), _('Il processo {} si chiude subito.'),
                       _('Forza chiusura'), signal.SIGKILL)

    def _conferma(self, titolo, per_app, per_processo, fai, segnale):
        if not self._pronta():
            return
        chi, nome = self._chi(), self.scelta.nome
        spiega = per_app.format(nome) if isinstance(self.scelta, d.App) else per_processo.format(self.scelta.pid)
        if any(p.nome in SESSIONE or p.pid == os.getpid() for p in chi):
            spiega = _('La sessione si chiuderà: il desktop dipende da questo processo. ') + spiega \
                if any(p.nome in SESSIONE for p in chi) else _('È Risorse: questa finestra si chiuderà.')
        Dialogo(titolo.format(nome), spiega, pulsanti=[
            (_('Annulla'), None, ''), (fai, lambda: self._invia(chi, nome, segnale), 'distruttivo')]).present(self)

    def _segnale(self, segnale):
        if self._pronta():
            self._invia(self._chi(), self.scelta.nome, segnale)

    def _invia(self, chi, nome, segnale):
        chiavi = [p.chiave for p in chi]
        self._agisci('segnale', chiavi, segnale, lambda c: d.segnala(c, segnale), nome)
        if segnale == signal.SIGTERM:
            GLib.timeout_add_seconds(5, lambda: self._ancora_vivo(chiavi, nome))
        GLib.timeout_add(300, lambda: self.battito(ripeti=False))

    def _ancora_vivo(self, chiavi, nome):
        vivi = [c for c in chiavi if d.vivo(*c)]
        if vivi:
            self.avvisa(_('{} è ancora in esecuzione').format(nome), _('Forza chiusura'), lambda: self._agisci(
                'segnale', vivi, signal.SIGKILL, lambda c: d.segnala(c, signal.SIGKILL), nome))
        return False

    def _agisci(self, azione, chiavi, valore, fai, nome):
        """Prova da utente; quello che è di altri passa per polkit."""
        _fatti, negati, spariti = fai(chiavi)
        if len(spariti) == len(chiavi):
            self.avvisa(_('{} non è più in esecuzione').format(nome))
        if not negati:
            return
        chi = [f'{pid}:{avvio}' for pid, avvio in chiavi if pid in negati]
        valore = ','.join(map(str, valore)) if isinstance(valore, (list, set)) else str(int(valore))

        def chiedi():
            try:
                return subprocess.run(['pkexec', '/usr/bin/python3', '-I', '-c', d.AUSILIARIO, azione, valore, *chi],
                                      capture_output=True, timeout=120, check=False).returncode
            except (OSError, subprocess.TimeoutExpired):
                return 1
        in_fondo(chiedi, lambda esito: esito and self.avvisa(
            _('Non ho il permesso di agire su {}').format(nome) if esito in (126, 127) else _('{}: operazione non riuscita').format(nome)))

    def avvisa(self, scritta, pulsante=None, azione=None):
        avviso = Adw.Toast(title=GLib.markup_escape_text(scritta), timeout=8 if pulsante else 4)
        if pulsante:
            avviso.set_button_label(pulsante)
            avviso.connect('button-clicked', lambda *_: azione())
        self.avvisi.add_toast(avviso)

    # ---- dialoghi ----

    def _apri(self, scritta, azione):
        return tasto(f'{scritta} ›', None, azione, 'flat', halign=Gtk.Align.START)

    def informazioni(self):
        x, u = self.scelta, self.unita
        if not x or self.pagina not in ('app', 'processi'):
            return
        pss, swap = self.sistema.dettagli(self._chi())
        memoria = riga(_('Memoria'), u.byte(pss if pss is not None else x.memoria))
        memoria.set_tooltip_text(_('Parte proporzionale (PSS) della memoria condivisa') if pss is not None else
                                 _('Memoria residente meno quella condivisa: la somma di quella residente conterebbe '
                                 'più volte le stesse pagine'))
        finestra = []

        def altrove(azione):
            return lambda: (finestra[0].close(), GLib.idle_add(lambda: azione() and None))
        if isinstance(x, d.App):
            primo = min(x.processi, key=lambda p: p.avvio)

            def processi():
                self.casella.set_text(x.nome if x.id else '')
                self.vai('processi')
            corpo = [riga(_('Processo principale'), primo.nome), memoria, riga(_('Swap'), u.byte(swap)),
                     riga(_('Processore'), d.percento(x.cpu)), riga(_('Tempo di calcolo'), d.durata(x.calcolo)),
                     riga(_('Avviata da'), d.durata(self.sistema.eta(primo))),
                     riga(_('Processi'), self._apri(str(len(x.processi)), altrove(processi)))]
        else:
            try:
                core = os.sched_getaffinity(x.pid)
                core = _('Tutti') if len(core) == self.sistema.core else _('{} di {}').format(len(core), self.sistema.core)
            except OSError:
                core = _('Non disponibile')
            corpo = [riga(_('PID'), str(x.pid)), riga(_('Utente'), x.utente), riga(_('Riga di comando'), x.comando or f'[{x.nome}]'),
                     memoria, riga(_('Priorità'), self._apri(nome_nice(x.nice), altrove(self.priorita))),
                     riga(_('Core consentiti'), self._apri(core, altrove(self.affinita)))]
        finestra.append(Dialogo(_('Informazioni'), x.nome, corpo))
        finestra[0].present(self)

    def priorita(self):
        x = self.scelta
        if not self._pronta() or not isinstance(x, d.Processo):
            return
        corpo = []

        def scegli(nice):
            dialogo.close()
            self._agisci('priorita', [x.chiave], nice, lambda c: d.priorita(c, nice), x.nome)
            GLib.timeout_add(300, lambda: self.battito(ripeti=False))
        for nome, nice in NICE:
            scelto = nome == nome_nice(x.nice)
            b = Gtk.Button(child=scatola(False, 8, testo(nome, hexpand=True), testo('●' if scelto else '○')))
            b.add_css_class('riga-scelta')
            b.update_property([Gtk.AccessibleProperty.LABEL], [f'{nome}{", scelta" if scelto else ""}'])
            b.connect('clicked', lambda *_, nice=nice: scegli(nice))
            corpo.append(b)
        dialogo = Dialogo(_('Priorità'), x.nome, corpo, [(_('Annulla'), None, '')])
        dialogo.present(self)

    def affinita(self):
        x, quanti = self.scelta, self.sistema.core
        if not self._pronta() or not isinstance(x, d.Processo):
            return
        try:
            ora = os.sched_getaffinity(x.pid)
        except OSError:
            self.avvisa(_('{} non è più in esecuzione').format(x.nome))
            return
        griglia = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, min_children_per_line=4,
                              column_spacing=5, row_spacing=5, homogeneous=True)
        segni = []
        for n in range(quanti):
            b = Gtk.ToggleButton(label=str(n + 1), active=n in ora, tooltip_text=_('CPU {}').format(n + 1))
            b.add_css_class('core')
            griglia.append(Gtk.FlowBoxChild(child=b, focusable=False))
            segni.append(b)

        def metti(accesi):
            for b in segni:
                b.set_active(accesi)

        def applica():
            core = {n for n, b in enumerate(segni) if b.get_active()}
            if not core:
                return dialogo.errore(_('Serve almeno un core.'))
            self._agisci('affinita', [x.chiave], core, lambda c: d.affinita(c, core), x.nome)
        dialogo = Dialogo(_('Core consentiti'), _('{} può usare i core accesi.').format(x.nome), [
            griglia, scatola(False, 8, tasto(_('Tutti'), None, lambda: metti(True)), tasto(_('Nessuno'), None, lambda: metti(False)),
                             homogeneous=True)], [(_('Annulla'), None, ''), (_('Applica'), applica, 'primario')])
        dialogo.present(self)

    def preferenze(self):
        r = self.regole

        def interruttore(nome, chiave):
            return riga(nome, Levetta(r[chiave], lambda si: r.set_boolean(chiave, si), nome))
        intervalli = [v for _n, v in INTERVALLI]
        vicino = min(range(4), key=lambda n: abs(intervalli[n] - r['intervallo']))
        gradi = ['c', 'f', 'k']
        corpo = [riga(_('Aggiornamento'), tendina([f'{n} · {v:g} s'.replace('.', ',') for n, v in INTERVALLI], vicino,
                                               lambda n: r.set_double('intervallo', intervalli[n]))),
                 riga(_('Unità di dati'), tendina([_('Decimali (GB)'), _('Binarie (GiB)')], int(r['dati-binari']),
                                              lambda n: r.set_boolean('dati-binari', bool(n)))),
                 riga(_('Temperatura'), tendina([_('Celsius'), _('Fahrenheit'), _('Kelvin')], gradi.index(r['temperatura']),
                                             lambda n: r.set_string('temperatura', gradi[n]))),
                 interruttore(_('Rete in bit'), 'rete-in-bit'), interruttore(_('Mostra dischi virtuali'), 'dischi-virtuali'),
                 interruttore(_('Mostra interfacce virtuali'), 'interfacce-virtuali'),
                 interruttore(_('Processore per core'), 'processore-per-core'), interruttore(_('Griglia nei grafici'), 'griglia')]
        Dialogo(_('Preferenze'), '', corpo).present(self)

    def scorciatoie(self):
        Dialogo(_('Scorciatoie'), '', [riga(*s) for s in SCORCIATOIE]).present(self)

    def su_risorse(self):
        Dialogo(_('Risorse'), _('Processore, memoria, dischi, rete e app.'), [riga(_('Stile'), 'Desktop Frentani')]).present(self)

    # ---- impostazioni e uscita ----

    def _regole_cambiate(self, _r, chiave):
        if chiave == 'finestra':
            return
        if chiave == 'intervallo':  # Le letture vecchie erano a un altro passo.
            for storia in self.storie.values():
                storia.extend([None] * PUNTI)
        ora = self.pagina
        for nome in list(self.pagine):
            self.contenuto.remove(self.pagine.pop(nome)[0])
        self.elenco_app.set_child(None)
        self._elenchi()
        self.battito(ripeti=False)
        self.vai(ora if self._voce_di(ora) in self.voci else 'app')
        self._riprogramma()

    def _chiudi(self, *_):
        larga, alta = self.get_default_size()
        self.regole['finestra'] = GLib.Variant('(iib)', (larga, alta, self.is_maximized()))
        if self.filo:
            GLib.source_remove(self.filo)
            self.filo = 0
        return False
