"""Bluetooth, colore, stampanti, condivisione, account online, tavoletta."""
import re
import shutil
import socket
import time
from pathlib import Path

from gi.repository import Gdk, Gio, GLib, Gtk

from comune import Levetta, campo, in_fondo, scatola, svuota, tasto, testo

from .pezzi import Bus, apri, apri_gnome, campi, esegui, pagina, riga_dialogo
from .sistema import HOST, rinomina
from .tastiera import elenco_con_ricerca
from testi import _

# Bluetooth --------------------------------------------------------------------

BLUEZ = Bus('org.bluez', '/')
RADIO = Bus('org.gnome.SettingsDaemon.Rfkill', '/org/gnome/SettingsDaemon/Rfkill', sistema=False)
ADATTATORE, DISPOSITIVO = 'org.bluez.Adapter1', 'org.bluez.Device1'
TIPI = {'audio-headset': _('Cuffie con microfono'), 'audio-headphones': _('Cuffie'), 'audio-card': _('Altoparlante'),
        'input-keyboard': _('Tastiera'), 'input-mouse': _('Mouse'), 'input-gaming': _('Controller'), 'input-tablet': _('Tavoletta'),
        'phone': _('Telefono'), 'computer': _('Computer'), 'printer': _('Stampante'), 'camera-photo': _('Fotocamera'),
        'video-display': _('Schermo'), 'multimedia-player': _('Lettore')}
FEMMINILI = (_('Tastiera'), _('Tavoletta'), _('Stampante'), _('Fotocamera'))


def _bluetooth(__=None):
    try:
        oggetti = BLUEZ.chiama('GetManagedObjects', interfaccia='org.freedesktop.DBus.ObjectManager')[0]
    except GLib.Error:
        return {'adattatore': None, 'dispositivi': []}
    radio = sorted(v for v in oggetti if ADATTATORE in oggetti[v])
    if not radio:
        return {'adattatore': None, 'dispositivi': []}
    a = oggetti[radio[0]][ADATTATORE]
    esito = []
    for via, facce in oggetti.items():
        d = facce.get(DISPOSITIVO)
        if d and d.get('Adapter') == radio[0]:
            esito.append({'via': via, 'nome': d.get('Alias') or d['Address'], 'senza': 'Name' not in d, 'indirizzo': d['Address'],
                          'tipo': TIPI.get(d.get('Icon'), _('Dispositivo')), 'audio': d.get('Icon', '').startswith('audio'),
                          'abbinato': d.get('Paired', False), 'connesso': d.get('Connected', False),
                          'file': any(u.startswith('00001105') for u in d.get('UUIDs', [])),
                          'batteria': facce.get('org.bluez.Battery1', {}).get('Percentage')})
    return {'adattatore': radio[0], 'acceso': a['Powered'], 'nome': a['Alias'],
            'dispositivi': sorted(esito, key=lambda d: (not d['connesso'], d['senza'], d['nome'].lower()))}


def _accendi(p, d, si):
    """Prima la radio (il blocco di GNOME), poi l'adattatore."""
    def poi(*_):
        BLUEZ.a(d['adattatore'], ADATTATORE).metti('Powered', 'b', si, dopo=lambda *_: p.aggiorna(200), sbaglio=p.avvisa)
    if RADIO.leggi().get('BluetoothAirplaneMode') and si:
        RADIO.metti('BluetoothAirplaneMode', 'b', False, dopo=lambda *_: GLib.timeout_add(600, lambda: poi() and None),
                    sbaglio=p.avvisa)
    else:
        poi()


def _stato_bt(d):
    # In italiano la parola si accorda col tipo del dispositivo.
    if d['connesso']:
        forme = _('Connessa'), _('Connesse'), _('Connesso')
    else:
        forme = _('Associata'), _('Associate'), _('Associato')
    s = forme[0 if d['tipo'] in FEMMINILI else 1 if d['tipo'].startswith(_('Cuffie')) else 2]
    return s + (_(' · batteria {}%').format(d['batteria']) if d['batteria'] is not None else '')


ASCOLTA_BT = [(BLUEZ, None)]


@pagina('bluetooth', _('Bluetooth'), dati=_bluetooth, ascolta=ASCOLTA_BT,
        cerca=_('Abbina un dispositivo…|Invia file…##cuffie tastiera senza fili'))
def bluetooth(p, d):
    if not d['adattatore']:
        return p.vuoto(_('Nessun adattatore Bluetooth'),
                       _('Collega un adattatore USB oppure controlla l’interruttore hardware del computer.'))
    if not d['acceso']:
        return p.vuoto(_('Bluetooth disattivato'), _('Attivalo per collegare cuffie, tastiere e controller.'),
                       _('Attiva Bluetooth'), lambda: _accendi(p, d, True))
    p.levetta(_('Bluetooth'), accesa=True, sotto=_('Visibile come «{}» mentre abbini').format(d['nome']), cambia=lambda v: _accendi(p, d, v))
    p.gruppo(_('Dispositivi'))
    miei = [x for x in d['dispositivi'] if x['abbinato']]
    for x in miei:
        p.riga(x['nome'], valore=_stato_bt(x), va=lambda x=x: dispositivo(p, x))
    if not miei:
        p.nota(_('Nessun dispositivo abbinato.'))
    if shutil.which('bluetooth-sendto'):
        p.riga(_('Invia file…'), va=lambda: apri(['bluetooth-sendto']))
    p.pulsanti((_('Abbina un dispositivo…'), lambda: p.finestra.vai('bt-pair')))


def dispositivo(p, x):
    bus = BLUEZ.a(x['via'], DISPOSITIVO)

    def connetti(v):
        def male(perche):
            leva.metti(not v)
            di.errore(_('Il dispositivo non risponde. Controlla che sia acceso e vicino.') if perche else '')
        bus.manda('Connect' if v else 'Disconnect', dopo=lambda *_: di.errore(''), sbaglio=male)
    leva = Levetta(x['connesso'], connetti, _('Connessione'))
    nome = campo(x['nome'])
    nome.connect('activate', lambda *__: nome.get_text().strip() and bus.metti(_('Alias'), 's', nome.get_text().strip(),
                                                                               sbaglio=p.avvisa))

    def dato(n, v):
        return riga_dialogo(n, '', testo(v, 'valore-riga', _('dato')))
    corpo = [riga_dialogo(_('Connessione'), '', leva)]
    if x['batteria'] is not None:
        corpo.append(dato(_('Batteria'), f"{x['batteria']} %"))
    corpo += [dato(_('Tipo'), x['tipo']), dato(_('Indirizzo'), x['indirizzo']), *campi((_('Nome (Invio per salvare)'), nome))]

    def porta(scritta, dove):
        b = tasto(None, None, lambda: (di.close(), dove()), 'riga-scelta')
        b.set_child(scatola(False, 8, testo(scritta, hexpand=True), testo('›', 'valore-riga')))
        corpo.append(b)
    if x['audio']:
        porta(_('Impostazioni audio'), lambda: p.finestra.vai('sound'))
    if x['file'] and shutil.which('bluetooth-sendto'):
        porta(_('Invia file…'), lambda: apri(['bluetooth-sendto', f"--device={x['indirizzo']}", f"--name={x['nome']}"]))

    def rimuovi():
        p.conferma(_('Rimuovere il dispositivo?'), _('Per usare di nuovo «{}» dovrai rifare l’abbinamento.').format(x['nome']), _('Rimuovi'),
                   lambda: BLUEZ.a(x['via'].rsplit('/', 1)[0], ADATTATORE).manda('RemoveDevice', '(o)', x['via'], sbaglio=p.avvisa))
    di = p.dialogo(x['nome'], '', corpo, [(_('Rimuovi dispositivo'), rimuovi, 'distruttivo'), (_('Chiudi'), None, 'primario')], 480)


AGENTE = Gio.DBusNodeInfo.new_for_xml('''<node><interface name="org.bluez.Agent1">
<method name="Release"/><method name="Cancel"/>
<method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
<method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
<method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/><arg type="q" direction="in"/></method>
<method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
<method name="RequestAuthorization"><arg type="o" direction="in"/></method>
<method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
</interface></node>''').interfaces[0]


class Agente:
    """Risponde a bluez mentre si abbina: codice da confermare, da digitare o PIN."""
    VIA = '/org/frentani/Impostazioni/agente'

    def __init__(self, p):
        self.p, self.dialogo, self.filo = p, None, BLUEZ.filo
        self.numero = self.filo.register_object(self.VIA, AGENTE, self.chiamato, None, None)
        self.capo = BLUEZ.a('/org/bluez', 'org.bluez.AgentManager1')
        self.capo.manda('RegisterAgent', '(os)', self.VIA, 'KeyboardDisplay')

    def via(self):
        self.capo.manda('UnregisterAgent', '(o)', self.VIA)
        self.filo.unregister_object(self.numero)
        self.chiudi()

    def chiudi(self):
        if self.dialogo:
            self.dialogo.force_close()
        self.dialogo = None

    def chiamato(self, _filo, _chi, _via, _faccia, metodo, valori, invito):
        v = valori.unpack()

        def si(firma=None, *cosa):
            invito.return_value(GLib.Variant(firma, cosa) if firma else None)

        def no():
            invito.return_dbus_error('org.bluez.Error.Rejected', _('Rifiutato'))
        if metodo in ('Release', 'Cancel'):
            self.chiudi()
            si()
        elif metodo in ('DisplayPinCode', 'DisplayPasskey'):
            codice = v[1] if metodo == 'DisplayPinCode' else f'{v[1]:06}'
            if not self.dialogo:
                self.dialogo = self.p.dialogo(_('Abbina la tastiera'), _('Digita questo codice sulla tastiera da abbinare, poi premi Invio.'),
                                              [testo(codice, 'codice-grande', xalign=.5)], [(_('Chiudi'), None, '')], 360)
            si()
        elif metodo in ('RequestConfirmation', 'RequestAuthorization'):
            codice = f'{v[1]:06}' if metodo == 'RequestConfirmation' else ''
            self._chiedi(_('Conferma l’abbinamento'), _('Controlla che il dispositivo mostri lo stesso codice.') if codice else
                         _('Il dispositivo chiede di collegarsi a questo computer.'),
                         [testo(f'{codice[:3]} {codice[3:]}', 'codice-grande', xalign=.5)] if codice else [], si, no)
        elif metodo in ('RequestPinCode', 'RequestPasskey'):
            c = campo('0000' if metodo == 'RequestPinCode' else '')

            def manda():
                scritto = c.get_text().strip()
                if metodo == 'RequestPinCode':
                    si('(s)', scritto)
                else:
                    si('(u)', int(re.sub(r'\D', '', scritto) or 0))
            self._chiedi(_('Codice del dispositivo'), _('Scrivi il PIN che trovi sul dispositivo o nel suo manuale: spesso è 0000 o 1234.'),
                         campi(('PIN', c)), manda, no)
        else:
            si()

    def _chiedi(self, titolo, spiega, corpo, si, no):
        detto = []

        def rispondi(f):
            if not detto:
                detto.append(True)
                f()
        self.dialogo = self.p.dialogo(titolo, spiega, corpo, [(_('Annulla'), lambda: rispondi(no), ''),
                                                             (_('Abbina'), lambda: rispondi(si), 'primario')], 360)
        self.dialogo.connect('closed', lambda *_: rispondi(no))


@pagina('bt-pair', _('Abbina un dispositivo'), 'bluetooth', dati=_bluetooth, ascolta=ASCOLTA_BT)
def abbina(p, d):
    if not d['adattatore'] or not d['acceso']:
        return p.vuoto(_('Bluetooth disattivato'), _('Attivalo dalla pagina Bluetooth.'))
    radio = BLUEZ.a(d['adattatore'], ADATTATORE)
    if 'agente' not in p.stato:
        agente = p.stato['agente'] = Agente(p)
        radio.metti('Discoverable', 'b', True)
        radio.manda('StartDiscovery', sbaglio=p.finestra.avvisa)

        def fine():
            radio.manda('StopDiscovery')
            radio.metti('Discoverable', 'b', False)
            agente.via()
        p.alla_fine(fine)
    p.nota(_('Visibile come «{}» finché questa pagina è aperta. Metti il dispositivo in modalità abbinamento.').format(d['nome']))
    p.gruppo(_('Disponibili — ricerca in corso…'))
    nuovi = [x for x in d['dispositivi'] if not x['abbinato']]

    def fai(x):
        bus = BLUEZ.a(x['via'], DISPOSITIVO)
        p.stato['in corso'] = x['via']
        p.ridisegna()

        def fatto(*__):
            p.stato['agente'].chiudi()
            bus.metti('Trusted', 'b', True)
            bus.manda('Connect')
            p.finestra.avvisa(_('«{}»: abbinamento riuscito').format(x['nome']))
            p.finestra.vai('bluetooth')

        def male(perche):
            p.stato['agente'].chiudi()
            p.stato['in corso'] = None
            p.ridisegna()
            p.dialogo(_('Abbinamento non riuscito'), _('{} Avvicinalo al computer e controlla che sia in modalità abbinamento.').format(perche or _("Il dispositivo ha rifiutato.")), (), [(_('Chiudi'), None, ''), (_('Riprova'), lambda: fai(x), 'primario')], 360)
        bus.manda('Pair', dopo=fatto, sbaglio=lambda e: male(
            _('Il dispositivo non ha risposto in tempo.') if not e or re.search('(?i)time|page|fail', e) else e))
    for x in nuovi:
        attesa = p.stato.get('in corso') == x['via']
        p.riga(x['nome'], _('Dispositivo senza nome') if x['senza'] else x['tipo'], tasto(
            _('Abbinamento…') if attesa else _('Abbina'), None, lambda x=x: fai(x), 'tasto-frentani', valign=Gtk.Align.CENTER,
            sensitive=not p.stato.get('in corso')))
    if not nuovi:
        p.nota(_('Ancora nessun dispositivo nelle vicinanze.'))


# Colore -----------------------------------------------------------------------------

COLORI = Bus('org.freedesktop.ColorManager', '/org/freedesktop/ColorManager')


def _profilo(via):
    v = COLORI.a(via, 'org.freedesktop.ColorManager.Profile').leggi()
    return {'via': via, 'titolo': v.get('Title') or Path(v.get('Filename', '')).stem or _('Senza nome'), 'file': v.get('Filename', ''),
            'tipo': v.get('Kind', ''), 'spazio': v.get('Colorspace', ''),
            'origine': v.get('Metadata', {}).get('DATA_source', '')} if v else None


def _colori(_):
    esito = []
    for tipo in ('display', 'printer', 'scanner', 'webcam'):
        for via in COLORI.chiama('GetDevicesByKind', '(s)', tipo)[0]:
            d = COLORI.a(via, 'org.freedesktop.ColorManager.Device').leggi()
            if d:
                esito.append({'via': via, 'nome': d['Model'] or d['DeviceId'], 'tipo': tipo, 'acceso': d['Enabled'],
                              'profili': [x for v in d['Profiles'] if (x := _profilo(v))]})
    return {'dispositivi': esito, 'sensori': len(COLORI.chiama('GetSensors')[0])}


@pagina('color', _('Colore'), dati=_colori, ascolta=[(COLORI, None)],
        cerca=_('Importa profilo…|Calibra…|Informazioni profilo|Rimuovi profilo…##icc calibrazione'))
def colore(p, d):
    if not d['dispositivi']:
        return p.vuoto(_('Nessun dispositivo da gestire'), _('Qui compaiono schermi, stampanti e scanner con i loro profili colore.'))
    for n, x in enumerate(d['dispositivi']):
        bus = COLORI.a(x['via'], 'org.freedesktop.ColorManager.Device')
        ora = x['profili'][0] if x['profili'] else None
        if n:
            p.gruppo(' ')
        p.levetta(x['nome'], accesa=x['acceso'], sotto=_('Profilo {}').format(ora['titolo']) if ora else _('Nessun profilo'),
                  cambia=lambda v, bus=bus: bus.manda('SetEnabled', '(b)', v, sbaglio=p.avvisa))
        if len(x['profili']) > 1:
            p.scelta(_('Profilo in uso'), [(q['titolo'], q['via']) for q in x['profili']], attuale=ora['via'],
                     cambia=lambda v, bus=bus: bus.manda('MakeProfileDefault', '(o)', v, sbaglio=p.avvisa))
        p.riga(_('Scegli un altro profilo…'), va=lambda x=x, bus=bus: _scegli_profilo(p, x, bus))
        p.riga(_('Importa profilo…'), va=lambda bus=bus: _importa_profilo(p, bus))
        tasti = [(_('Calibra…'), lambda: _calibra(p, d['sensori']))]
        if ora:
            tasti += [(_('Informazioni profilo'), lambda ora=ora, x=x: p.finestra.vai('color-info', (ora['via'], x['nome']))),
                      (_('Rimuovi profilo…'), lambda ora=ora, bus=bus: p.conferma(
                          _('Rimuovere il profilo?'), _('«{}» non verrà più usato qui: lo schermo tornerà al profilo predefinito.').format(ora['titolo']), _('Rimuovi'),
                          lambda: bus.manda('RemoveProfile', '(o)', ora['via'], sbaglio=p.avvisa)))]
        p.pulsanti(*tasti)


def _aggiungi_profilo(p, bus, via):
    def usa(*_):
        bus.manda('MakeProfileDefault', '(o)', via, sbaglio=p.avvisa)
    # Se c'è già, AddProfile sbaglia: basta renderlo predefinito.
    bus.manda('AddProfile', '(so)', 'hard', via, dopo=usa, sbaglio=usa)


def _scegli_profilo(p, x, bus):
    tipo = {'display': 'display-device', 'printer': 'output-device'}.get(x['tipo'], 'input-device')

    def leggi():
        try:
            return [q for v in COLORI.chiama('GetProfiles')[0] if (q := _profilo(v))]
        except GLib.Error:
            return []

    def mostra(tutti):
        miei = {q['via'] for q in x['profili']}
        voci = [(q['titolo'], q['spazio'].upper(), q['via']) for q in tutti if q['via'] not in miei and q['tipo'] == tipo]
        elenco_con_ricerca(p, _('Scegli un profilo'), _('Cerca un profilo'), sorted(voci), lambda via: _aggiungi_profilo(p, bus, via))
    in_fondo(leggi, mostra)


def _importa_profilo(p, bus):
    def scelto(f, esito):
        try:
            file = Path(f.open_finish(esito).get_path())
        except (GLib.Error, TypeError):
            return
        copia = Path(GLib.get_user_data_dir()) / 'icc' / file.name

        def lavora():
            try:
                if copia.exists() and copia.read_bytes() != file.read_bytes():
                    return _('C’è già un altro profilo con questo nome.')
                copia.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, copia)
            except (OSError, shutil.SameFileError) as e:
                return str(e)
            for __ in range(30):  # il servizio di sessione lo registra appena vede il file
                try:
                    return COLORI.chiama('FindProfileByFilename', '(s)', str(copia))
                except GLib.Error:
                    time.sleep(.15)
            return _('Il file non è un profilo colore valido.')
        in_fondo(lavora, lambda e: p.finestra.avvisa(e) if isinstance(e, str) else _aggiungi_profilo(p, bus, e[0]))
    filtro = Gtk.FileFilter(name=_('Profili ICC'))
    for finale in ('icc', 'icm', 'ICC', 'ICM'):
        filtro.add_pattern(f'*.{finale}')
    Gtk.FileDialog(title=_('Importa profilo'), default_filter=filtro).open(p.finestra, None, scelto)


def _calibra(p, sensori):
    if sensori:
        return apri_gnome(p, 'color')
    p.dialogo(_('Serve un sensore'), _('Per calibrare lo schermo collega un colorimetro o uno spettrofotometro. Senza sensore puoi scegliere '
              'un profilo già pronto o importarne uno.'))


@pagina('color-info', _('Informazioni profilo'), 'color', di_chi=True, dati=lambda a: _profilo(a[0]) or {'manca': _('Il profilo non c’è più.')})
def info_profilo(p, d):
    for nome, valore in (
            (_('Nome'), d['titolo']), (_('Dispositivo'), p.argomento[1]),
            (_('Tipo'), {'display-device': _('Schermo'), 'output-device': _('Stampante'), 'input-device': _('Scanner')}.get(d['tipo'], d['tipo'])),
            (_('Spazio colore'), d['spazio'].upper()),
            (_('Origine'), {'edid': _('Dati dello schermo'), 'standard': _('Profilo standard'), 'calib': _('Calibrazione'),
                         'test': _('Prova')}.get(d['origine'], d['origine'])), (_('File'), Path(d['file']).name)):
        if valore:
            p.riga(nome, valore=valore)


# Stampanti -------------------------------------------------------------------------------

CUPS = Bus('org.opensuse.CupsPkHelper.Mechanism', '/', 'org.opensuse.CupsPkHelper.Mechanism')
GUAI = {'media-empty': _('Carta finita'), 'media-needed': _('Serve carta'), 'media-jam': _('Carta inceppata'), 'door-open': _('Sportello aperto'),
        'cover-open': _('Sportello aperto'), 'toner-empty': _('Toner finito'), 'toner-low': _('Toner in esaurimento'),
        'marker-supply-empty': _('Inchiostro finito'), 'marker-supply-low': _('Inchiostro in esaurimento'), 'offline': _('Non raggiungibile'),
        'connecting-to-device': _('Non raggiungibile')}


def _stampanti(__=None):
    import cups
    try:
        c = cups.Connection()
        predefinita, tutte = c.getDefault(), c.getPrinters()
        lavori = c.getJobs(which_jobs='not-completed', requested_attributes=[
            'job-id', 'job-name', 'job-state', 'job-printer-uri', 'job-media-sheets', 'job-media-sheets-completed'])
    except (RuntimeError, cups.IPPError):
        return {'manca': _('Il servizio di stampa (CUPS) non risponde.')}
    esito = []
    for nome, v in sorted(tutte.items()):
        guai = [t for r in v.get('printer-state-reasons', []) for k, t in GUAI.items() if r.startswith(k)]
        stato = guai[0] if guai else {4: _('Stampa in corso'), 5: _('In pausa')}.get(v['printer-state'], 'Pronta')
        esito.append({'nome': nome, 'titolo': v.get('printer-info') or nome, 'dove': v.get('printer-location', ''),
                      'indirizzo': v.get('device-uri', ''), 'stato': stato, 'predefinita': nome == predefinita,
                      'ferma': v['printer-state'] == 5,
                      'lavori': [{'n': n, 'nome': j.get('job-name', _('Documento')), 'stato': j.get('job-state'),
                                  'fatte': j.get('job-media-sheets-completed'), 'fogli': j.get('job-media-sheets')}
                                 for n, j in sorted(lavori.items()) if j.get('job-printer-uri', '').rsplit('/', 1)[-1] == nome]})
    return {'stampanti': esito}


@pagina('printers', _('Stampanti'), dati=_stampanti, cerca=_('Aggiungi stampante…|Coda di stampa##stampa cups'))
def stampanti(p, d):
    # shortcut: si rilegge ogni 5 secondi; con le notifiche IPP se le stampanti diventano molte.
    if 'giro' not in p.stato:
        p.stato['giro'] = GLib.timeout_add_seconds(5, lambda: (p.aggiorna(1), True)[1])
        p.alla_fine(lambda: GLib.source_remove(p.stato['giro']))
    for s in d['stampanti']:
        coda = tasto(_('Coda ({})').format(len(s['lavori'])), None, lambda s=s: p.finestra.vai('print-queue', s['nome']), 'tasto-frentani',
                     valign=Gtk.Align.CENTER)
        dettagli = tasto(_('Dettagli'), None, lambda s=s: dettagli_stampante(p, s), 'tasto-frentani', valign=Gtk.Align.CENTER)
        p.riga(s['titolo'], s['stato'] + (' · predefinita' if s['predefinita'] else ''), [coda, dettagli])
    if not d['stampanti']:
        p.riga(_('Nessuna stampante'))
    from .stampante_nuova import aggiungi
    p.riga(_('Aggiungi stampante…'), _('Cerca in rete o USB'), va=lambda: aggiungi(p, [s['nome'] for s in d['stampanti']]))
    p.pulsanti((_('Aggiorna'), p.aggiorna))


def _aiuto(p, metodo, firma, *valori):
    """CupsPkHelper risponde con il testo dell'errore, vuoto se è andata."""
    CUPS.manda(metodo, firma, *valori, sbaglio=p.avvisa, dopo=lambda errore='', *_: p.avvisa(errore))


def dettagli_stampante(p, s):
    def leggi():
        import cups
        try:
            return cups.Connection().getPrinterAttributes(s['nome'], requested_attributes=[
                'media-supported', 'media-default', 'sides-supported', 'sides-default', 'print-color-mode-supported',
                'print-color-mode-default'])
        except (RuntimeError, cups.IPPError):
            return {}

    def mostra(a):
        def testo_vivo(nome, valore, metodo):
            c = campo(valore)
            c.connect('activate', lambda *_: _aiuto(p, metodo, '(ss)', s['nome'], c.get_text().strip()))
            return campi((nome, c))

        def opzione(chiave, valore):
            _aiuto(p, 'PrinterAddOptionDefault', '(ssas)', s['nome'], chiave, [valore])
        corpo = [*testo_vivo(_('Nome (Invio per salvare)'), s['titolo'], 'PrinterSetInfo'),
                 *testo_vivo(_('Posizione (Invio per salvare)'), s['dove'], 'PrinterSetLocation'),
                 riga_dialogo(_('Indirizzo'), '', testo(s['indirizzo'], 'valore-riga', _('dato'), max_width_chars=44))]
        carte = [('A4', 'iso_a4_210x297mm'), ('A3', 'iso_a3_297x420mm'), ('A5', 'iso_a5_148x210mm'), (_('Lettera'), 'na_letter_8.5x11in'),
                 (_('Foto 10 × 15'), 'na_index-4x6_4x6in')]
        carte = [c for c in carte if c[1] in a.get('media-supported', [])]

        def menu(nome, voci, ora, chiave):
            t = Gtk.DropDown.new_from_strings([n for n, _ in voci])
            t.set_selected(next((i for i, v in enumerate(voci) if v[1] == ora), Gtk.INVALID_LIST_POSITION))
            t.connect('notify::selected', lambda *_: opzione(chiave, voci[t.get_selected()][1]))
            corpo.append(riga_dialogo(nome, '', t))
        if carte:
            menu(_('Formato carta'), carte, a.get('media-default'), 'media')
        if 'two-sided-long-edge' in a.get('sides-supported', []):
            corpo.append(riga_dialogo(_('Fronte e retro'), '', Levetta(a.get('sides-default', '').startswith('two'), lambda v: opzione(
                'sides', 'two-sided-long-edge' if v else 'one-sided'), _('Fronte e retro'))))
        toni = [(n, v) for n, v in ((_('Colore'), 'color'), (_('Bianco e nero'), 'monochrome')) if v in a.get('print-color-mode-supported', [])]
        if len(toni) == 2:
            menu(_('Colore'), toni, a.get('print-color-mode-default'), 'print-color-mode')
        if not s['predefinita']:
            corpo.append(riga_dialogo(_('Stampante predefinita'), '', Levetta(False, lambda v: v and _aiuto(
                p, 'PrinterSetDefault', '(s)', s['nome']), _('Stampante predefinita'))))
        prova = Path('/usr/share/cups/data/default-testpage.pdf')
        if prova.exists() and shutil.which('lp'):
            b = tasto(None, None, lambda: in_fondo(lambda: esegui(['lp', '-d', s['nome'], str(prova)], vero_errore=True), lambda e: (
                p.finestra.avvisa(_('Pagina di prova inviata') if e[0] else e[1]), p.aggiorna(300))), 'riga-scelta')
            b.set_child(scatola(False, 8, testo(_('Stampa pagina di prova'), hexpand=True), testo('›', 'valore-riga')))
            corpo.append(b)
        p.dialogo(s['titolo'], '', corpo, [(_('Rimuovi'), lambda: p.conferma(
            _('Rimuovere la stampante?'), _('«{}» e i documenti in coda verranno rimossi.').format(s['titolo']), _('Rimuovi'),
            lambda: _aiuto(p, 'PrinterDelete', '(s)', s['nome'])), 'distruttivo'), (_('Chiudi'), None, 'primario')], 640)
    in_fondo(leggi, mostra)


@pagina('print-queue', _('Coda di stampa'), 'printers', di_chi=True, dati=_stampanti)
def coda_stampa(p, d):
    if 'giro' not in p.stato:
        p.stato['giro'] = GLib.timeout_add_seconds(3, lambda: (p.aggiorna(1), True)[1])
        p.alla_fine(lambda: GLib.source_remove(p.stato['giro']))
    s = next((x for x in d['stampanti'] if x['nome'] == p.argomento), None)
    if not s:
        return p.vuoto(_('Stampante rimossa'), '')
    p.finestra.titolo.set_text(_('Coda · {}').format(s['titolo']))

    def fai(*comandi):
        def lavora():
            import cups
            try:
                c = cups.Connection()
                for nome, *valori in comandi:
                    getattr(c, nome)(*valori)
                return ''
            except (RuntimeError, cups.IPPError) as e:
                return str(e)
        in_fondo(lavora, p.avvisa)
    if not s['lavori']:
        p.vuoto(_('Nessun documento in coda'), '')
    for j in s['lavori']:
        fermo = j['stato'] == 4
        stato = {3: _('In attesa'), 4: _('In pausa'), 5: _('In stampa'), 6: _('Interrotto')}.get(j['stato'], 'In coda')
        if j['stato'] == 5 and j['fatte']:
            stato += _(' · pagina {}').format(j['fatte']) + (_(' di {}').format(j['fogli']) if j['fogli'] else '')
        p.riga(j['nome'], stato, [
            tasto(_('Riprendi') if fermo else _('Pausa'), None, lambda j=j, f=fermo: fai(
                ('setJobHoldUntil', j['n'], 'no-hold' if f else 'indefinite')), 'tasto-frentani', valign=Gtk.Align.CENTER),
            tasto(_('Annulla'), None, lambda j=j: fai(('cancelJob', j['n'])), 'tasto-frentani', valign=Gtk.Align.CENTER)])
    tasti = [(_('Riavvia la stampante') if s['ferma'] else _('Metti in pausa la stampante'),
              lambda: _aiuto(p, 'PrinterSetEnabled', '(sb)', s['nome'], s['ferma']))]
    if s['lavori']:
        tasti.append((_('Cancella tutto'), lambda: p.conferma(_('Cancellare la coda?'), _('I documenti in attesa non verranno stampati.'),
                                                           _('Cancella tutto'), lambda: fai(*(('cancelJob', j['n']) for j in s['lavori'])))))
    p.pulsanti(*tasti)


# Condivisione --------------------------------------------------------------------------

RETI = Bus('org.gnome.SettingsDaemon.Sharing', '/org/gnome/SettingsDaemon/Sharing', sistema=False)


def _condivisione(_):
    h = HOST.leggi()
    return {'nome': h.get('PrettyHostname') or h.get('Hostname', ''), 'ssh': Path('/usr/sbin/sshd').exists(),
            'ssh acceso': esegui(['systemctl', 'is-active', 'ssh.service', 'ssh.socket']).split()[:1] == ['active'] or
            'active' in esegui(['systemctl', 'is-active', 'ssh.socket']).split(),
            'file': Path('/usr/libexec/gnome-user-share-webdav').exists(), 'rygel': shutil.which('rygel') is not None,
            'reti': _reti_di('rygel'), 'qui': RETI.leggi().get('CurrentNetworkName', '')}


def _reti_di(servizio):
    try:
        return RETI.chiama('ListNetworks', '(s)', servizio)[0]
    except GLib.Error:
        return []


def _manca(p, pacchetto, perche):
    comando = f'sudo apt install {pacchetto}'

    def copia():
        p.get_clipboard().set(comando)
        p.finestra.avvisa(_('Comando copiato'))
    p.dialogo(_('Serve {}').format(pacchetto), perche, [testo(comando, _('dato'), selectable=True)],
              [(_('Chiudi'), None, ''), (_('Copia il comando'), copia, 'primario')], 480)


@pagina('sharing', _('Condivisione'), dati=_condivisione, ascolta=[(RETI, RETI.percorso), (HOST, HOST.percorso)],
        cerca=_('Nome del computer|Condivisione file|Condivisione multimediale|Accesso remoto (SSH)##dlna webdav rete'))
def condivisione(p, d):
    p.riga(_('Nome del computer'), valore=d['nome'], va=lambda: rinomina(p, d['nome']))
    if d['file']:
        p.riga(_('Condivisione file'), _('Si apre nelle Impostazioni di GNOME'), va=lambda: apri_gnome(p, 'sharing'))
    else:
        p.riga(_('Condivisione file'), _('La cartella Pubblici, in rete'), valore=_('Serve gnome-user-share'), va=lambda: _manca(
            p, 'gnome-user-share', _('Il programma che condivide la cartella Pubblici non è installato. Aggiungilo dal Terminale, poi riapri '
            'questa pagina.')))
    if d['rygel']:
        p.riga(_('Condivisione multimediale'), _('Foto, video e musica per TV e lettori di casa'),
               valore=_('Attiva') if d['reti'] else _('Disattivata'), va=lambda: multimediale(p, d))
    if d['ssh']:
        p.riga(_('Accesso remoto (SSH)'), _ssh(), valore=_('Attivo') if d['ssh acceso'] else _('Disattivato'), va=lambda: ssh(p, d['ssh acceso']))
    else:
        p.riga(_('Accesso remoto (SSH)'), _('Il Terminale di questo computer, da un altro'), valore=_('Serve openssh-server'), va=lambda: _manca(
            p, 'openssh-server', _('Il servizio SSH non è installato. Dopo averlo aggiunto, chi conosce la password potrà entrare dalla rete.')))


def ssh(p, acceso):
    def copia():
        p.get_clipboard().set(_ssh())
        b.set_label(_('Copiato'))
    b = tasto(_('Copia'), None, copia, 'tasto-frentani', valign=Gtk.Align.CENTER)
    d = p.dialogo(_('Accesso remoto (SSH)'), '', [
        riga_dialogo(_('Accesso remoto'), _('Permette di collegarsi con ssh'), Levetta(acceso, lambda v: (d.close(), _accendi_ssh(p, v)), _('Accesso remoto'))),
        riga_dialogo(_('Comando'), _ssh(), b)], [(_('Chiudi'), None, 'primario')], 480)


def _ssh():
    return f'ssh {GLib.get_user_name()}@{socket.gethostname().split(".")[0].lower()}.local'


def _accendi_ssh(p, si):
    def fai():
        in_fondo(lambda: esegui(['systemctl', 'enable' if si else 'disable', '--now', 'ssh.socket', 'ssh.service'], secondi=120,
                                vero_errore=True), lambda e: p.avvisa('' if e[0] else e[1]))
    if not si:
        return fai()
    detto = []
    di = p.conferma(_('Attivare l’accesso remoto?'), _('Il computer diventa raggiungibile dalla rete: chi conosce nome e password può entrare.'),
                    _('Attiva'), lambda: (detto.append(1), fai()), 'primario')
    di.connect('closed', lambda *_: detto or p.avvisa(''))


RYGEL = Path(GLib.get_user_config_dir()) / 'rygel.conf'
SEGNI = {'@MUSIC@': GLib.UserDirectory.DIRECTORY_MUSIC, '@PICTURES@': GLib.UserDirectory.DIRECTORY_PICTURES,
         '@VIDEOS@': GLib.UserDirectory.DIRECTORY_VIDEOS}


def cartelle_rygel():
    k = GLib.KeyFile()
    try:
        k.load_from_file(str(RYGEL), GLib.KeyFileFlags.NONE)
        return [v for v in k.get_string('MediaExport', 'uris').split(';') if v]
    except GLib.Error:
        return list(SEGNI)


NOMI_SEGNI = {'@MUSIC@': _('Musica'), '@PICTURES@': _('Immagini'), '@VIDEOS@': _('Video')}


def scrivi_rygel(cartelle):
    """Le stesse chiavi che scrive gnome-control-center; il resto del file resta com'è."""
    k = GLib.KeyFile()
    try:
        k.load_from_file(str(RYGEL), GLib.KeyFileFlags.KEEP_COMMENTS)
    except GLib.Error:
        pass
    k.set_boolean('general', 'upnp-enabled', True)
    k.set_boolean('Tracker3', 'enabled', False)
    k.set_boolean('MediaExport', 'enabled', True)
    k.set_string('MediaExport', 'uris', ';'.join(cartelle) + ';')
    RYGEL.parent.mkdir(parents=True, exist_ok=True)
    k.save_to_file(str(RYGEL))


def multimediale(p, d):
    accesa = bool(d['qui']) and any(n[1] == d['qui'] for n in d['reti'])
    lista = scatola(True, 4)

    def riavvia():
        if accesa:  # rygel legge le cartelle solo quando parte
            in_fondo(lambda: esegui(['systemctl', '--user', 'try-restart', 'rygel.service']))

    def riempi():
        svuota(lista)
        cartelle = cartelle_rygel()
        for c in cartelle:
            vera = GLib.get_user_special_dir(SEGNI[c]) if c in SEGNI else unquote_uri(c)
            lista.append(riga_dialogo(Path(vera).name if vera else NOMI_SEGNI.get(c, c), vera or '', tasto(_('Rimuovi'), None, lambda c=c: (
                scrivi_rygel([x for x in cartelle if x != c]), riempi(), riavvia()), 'tasto-frentani')))
        if not cartelle:
            lista.append(testo(_('Nessuna cartella: aggiungine una.'), 'secondario'))

    def cambia(v):
        if not v:
            for rete, *_ in _reti_di('rygel'):
                if rete == RETI.leggi().get('CurrentNetwork'):
                    RETI.manda('DisableService', '(ss)', 'rygel', rete, sbaglio=p.avvisa)
            return
        scrivi_rygel(cartelle_rygel())
        RETI.manda('EnableService', '(s)', 'rygel', sbaglio=lambda e: (leva.metti(False), di.errore(e)))

    def aggiungi():
        def scelta(f, esito):
            try:
                uri = f.select_folder_finish(esito).get_uri()
            except GLib.Error:
                return
            if uri not in cartelle_rygel():
                scrivi_rygel([*cartelle_rygel(), uri])
                riempi()
                riavvia()
        Gtk.FileDialog(title=_('Aggiungi cartella')).select_folder(p.finestra, None, scelta)
    leva = Levetta(accesa, cambia, _('Condividi foto, video e musica'))
    leva.set_sensitive(bool(d['qui']))
    corpo = [riga_dialogo(_('Condividi foto, video e musica'), _('Solo sulla rete «{}»').format(d['qui']) if d['qui'] else _('Serve una rete'), leva), lista]
    for rete, nome, _tipo in d['reti']:
        if nome != d['qui']:
            corpo.append(riga_dialogo(nome, _('Attiva anche su questa rete'), tasto(_('Rimuovi'), None, lambda r=rete: (
                RETI.manda('DisableService', '(ss)', 'rygel', r, sbaglio=p.avvisa), di.close()), 'tasto-frentani')))
    riempi()
    di = p.dialogo(_('Condivisione multimediale'), '', corpo, [(_('Aggiungi cartella…'), lambda: aggiungi() or True, ''),
                                                          (_('Chiudi'), None, 'primario')], 480)
    di.connect('closed', lambda *_: p.aggiorna(100))


def unquote_uri(uri):
    return Gio.File.new_for_uri(uri).get_path() if '://' in uri else uri
