"""Gira dentro Impostazioni con i servizi di sistema finti di servizi_finti.py: qui si può premere tutto."""
import json
import os
from pathlib import Path

from passi_impostazioni import _strumenti


def _chiamate():
    f = Path(os.environ['CHIAMATE_FINTE'])
    return [json.loads(r) for r in f.read_text().splitlines()] if f.exists() else []


def _fatta(nome):
    """Aspetta che il servizio finto riceva questa chiamata."""
    return lambda: any(c[0] == nome for c in _chiamate())


def _ultima(nome):
    return next((c[1:] for c in reversed(_chiamate()) if c[0] == nome), None)


def _titolo(f):
    d = f.get_visible_dialog()
    return d.get_title() if d else None


def mobile(app, b):
    from gi.repository import Gtk
    f, riga, scrivi, chiudi = _strumenti(b)
    e = b.esito
    f.vai('wwan')
    yield lambda: 'Operatore' in b.scritte(f.posto)
    b.foto('mobile')
    e['righe'] = b.scritte(f.posto)
    e['in elenco'] = 'wwan' in [v.nome for v in f._visibili()]

    riga('Modalità di rete').emit('clicked')
    yield .2
    b.foto('mobile-modi')
    b.premi('Solo 4G', f.get_visible_dialog())
    yield _fatta('Modem.SetCurrentModes')
    e['modi'] = _ultima('Modem.SetCurrentModes')
    yield lambda: riga('Modalità di rete').dentro.valore.get_text() == 'Solo 4G'

    riga('Scegli rete').emit('clicked')
    yield lambda: 'Rete Due' in b.scritte(f.get_visible_dialog())
    b.foto('mobile-reti')
    e['reti'] = b.scritte(f.get_visible_dialog())
    b.premi('Annulla', f.get_visible_dialog())

    riga('Nome punto di accesso (APN)').emit('clicked')
    yield .3
    b.foto('mobile-apn')
    scrivi('APN', 'due parole')
    b.premi('Salva', f.get_visible_dialog())
    e['apn sbagliato'] = f.get_visible_dialog() is not None and _ultima('Connection.Update2') is None
    scrivi('APN', 'nuovo.esempio')
    b.premi('Salva', f.get_visible_dialog())
    yield _fatta('Connection.Update2')
    e['apn'] = _ultima('Connection.Update2')[0]['gsm']['apn']
    yield .5

    riga('Roaming dati').levetta.premi()
    yield lambda: 'home-only' not in _ultima('Connection.Update2')[0]['gsm']
    e['roaming'] = True

    riga('Cambia PIN…').emit('clicked')
    yield .3
    b.foto('mobile-cambia-pin')
    scrivi('PIN attuale', '0000')
    scrivi('Nuovo PIN', '12')
    scrivi('Ripeti il nuovo PIN', '12')
    b.premi('Cambia', f.get_visible_dialog())
    e['pin corto'] = any('da 4 a 8 cifre' in s for s in b.scritte(f.get_visible_dialog()))
    scrivi('Nuovo PIN', '9999')
    scrivi('Ripeti il nuovo PIN', '9999')
    b.premi('Cambia', f.get_visible_dialog())
    yield lambda: any('PIN errato' in s for s in b.scritte(f.get_visible_dialog()))
    scrivi('PIN attuale', '1234')
    b.premi('Cambia', f.get_visible_dialog())
    yield lambda: f.get_visible_dialog() is None
    e['pin cambiato'] = _ultima('Sim.ChangePin')

    riga('Blocco SIM con PIN').levetta.premi()
    yield .3
    e['chiede il pin'] = _titolo(f)
    b.premi('Annulla', f.get_visible_dialog())
    yield .3
    e['levetta tornata'] = riga('Blocco SIM con PIN').levetta.accesa

    riga('Dettagli modem').emit('clicked')
    yield .3
    b.foto('mobile-dettagli')
    e['dettagli'] = b.scritte(f.get_visible_dialog())
    chiudi()


def sim_chiusa(app, b):
    f, riga, scrivi, _ = _strumenti(b)
    e = b.esito
    f.vai('wwan')
    yield lambda: 'SIM bloccata' in b.scritte(f.posto)
    b.premi('Sblocca…')
    yield .3
    b.foto('sim-bloccata')
    e['tentativi'] = [s for s in b.scritte(f.get_visible_dialog()) if 'Restano' in s]
    for n in range(3):
        scrivi('PIN', '0000')
        b.premi('Sblocca', f.get_visible_dialog())
        yield .6
        e[f'dopo {n + 1}'] = [s for s in b.scritte(f.get_visible_dialog()) if 'PIN errato' in s or 'PUK' in s]
        b.foto(f'sim-errata-{n + 1}')
    scrivi('PUK', '12345678')
    scrivi('Nuovo PIN', '4321')
    scrivi('Ripeti il nuovo PIN', '4321')
    b.premi('Sblocca', f.get_visible_dialog())
    yield lambda: 'Dati mobili' in b.scritte(f.posto)
    e['puk'] = _ultima('Sim.SendPuk')


def senza(app, b):
    f, riga, _, _ = _strumenti(b)
    f.vai('wwan')
    yield .6
    b.esito['modem'] = b.scritte(f.posto)
    b.foto('senza-modem')


def accessori(app, b):
    f, riga, scrivi, chiudi = _strumenti(b)
    e = b.esito

    # Thunderbolt
    f.vai('thunderbolt')
    yield lambda: 'Dispositivi' in b.scritte(f.posto)
    e['thunderbolt'] = b.scritte(f.posto)
    b.foto('thunderbolt')
    e['autorizza da solo'] = _ultima('Manager.EnrollDevice')
    riga('Disco esterno SSD').emit('clicked')
    yield .3
    b.foto('thunderbolt-autorizza')
    b.premi('Autorizza', f.get_visible_dialog())
    yield _fatta('Manager.EnrollDevice')
    e['autorizza'] = _ultima('Manager.EnrollDevice')
    yield lambda: 'Autorizzato' in b.scritte(f.posto)
    riga('Monitor 4K').emit('clicked')
    yield .3
    b.foto('thunderbolt-dispositivo')
    e['dispositivo'] = b.scritte(f.get_visible_dialog())
    b.premi('Dimentica dispositivo', f.get_visible_dialog())
    yield _fatta('Manager.ForgetDevice')
    riga('Accesso diretto').levetta.premi()
    yield _fatta('Manager.AuthMode =')
    e['accesso diretto'] = _ultima('Manager.AuthMode =')

    # Impronta: quattro letture, una sbagliata
    f.vai('users')
    yield lambda: 'Impronta digitale' in b.scritte(f.posto)
    riga('Impronta digitale').emit('clicked')
    yield .3
    b.foto('impronta')
    b.premi('Indice destro', f.get_visible_dialog())
    yield lambda: any('Passaggio 2 di 3' in s for s in b.scritte(f.get_visible_dialog()))
    b.foto('impronta-scansione')
    yield lambda: any('Troppo breve' in s for s in b.scritte(f.get_visible_dialog()))
    yield lambda: 'Impronta registrata' in b.scritte(f.get_visible_dialog())
    b.premi('Fine', f.get_visible_dialog())
    yield lambda: 'Registrata' in b.scritte(f.posto)
    e['impronta'] = [c for c in _chiamate() if c[0].startswith('Device.') and c[0] != 'Device.ListEnrolledFingers' and 'uth' not in c[0]]

    # Annullare a metà rilascia il lettore
    riga('Impronta digitale').emit('clicked')
    yield .3
    b.premi('Pollice destro', f.get_visible_dialog())
    yield .5
    b.premi('Annulla', f.get_visible_dialog())
    yield lambda: [c[0] for c in _chiamate()][-3:].count('Device.Release') == 1 or _chiamate()[-2][0] == 'Device.Release'
    e['annullata'] = f.get_visible_dialog() is None

    # Sicurezza del dispositivo
    f.vai('device-security')
    yield lambda: 'Blocco del kernel' in b.scritte(f.posto)
    e['sicurezza'] = b.scritte(f.posto)
    b.foto('sicurezza')

    # Accesso remoto: al primo avvio password e certificato si creano da soli
    f.vai('remote-desktop')
    yield .3
    riga('Accesso remoto').emit('clicked')
    yield lambda: 'Come collegarsi' in b.scritte(f.posto)
    e['non chiede la password da solo'] = _ultima('Server.GetCredentials') is None
    riga('Accesso remoto').levetta.premi()
    yield _fatta('Server.Enable')
    e['accesso remoto'] = [c[0] for c in _chiamate() if c[0].startswith('Server.') and c[0] != 'Server.GetCredentials']
    e['password generata'] = len(_ultima('Server.SetCredentials')[0]['password']) >= 12
    yield lambda: riga('Accesso remoto').levetta.accesa
    b.foto('accesso-remoto')
    b.premi('Verifica impronta')
    yield lambda: 'AA:BB:CC' in b.scritte(f.get_visible_dialog() or f)
    e['impronta di cifratura'] = True
    chiudi()


def stampa(app, b):
    """I driver si leggono dal CUPS vero (sola lettura); ricerca e aggiunta vanno al servizio finto."""
    from gi.repository import Gtk
    from impostazioni import stampante_nuova
    f, riga, _, chiudi = _strumenti(b)
    e = b.esito
    stampante_nuova.ppd_diretto = lambda uri, cartella: '/finto/stampante.ppd'

    def apri():
        riga('Aggiungi stampante…').emit('clicked')
    f.vai('printers')
    yield lambda: 'Aggiungi stampante…' in b.scritte(f.posto)
    apri()
    yield lambda: 'Laser Ufficio' in b.scritte(f.get_visible_dialog())
    b.foto('stampante-aggiungi')
    d = f.get_visible_dialog()
    e['trovate'] = b.scritte(d)
    e['senza scelta'] = d.get_default_widget().get_sensitive()
    b.premi('Laser Ufficio', d)
    b.premi('Aggiungi', d)
    yield _fatta('Mechanism.PrinterSetAcceptJobs')
    e['diretta'] = _ultima('Mechanism.PrinterAddWithPpdFile')

    apri()
    yield lambda: 'Getto Casa' in b.scritte(f.get_visible_dialog())
    b.premi('Getto Casa', f.get_visible_dialog())
    b.premi('Aggiungi', f.get_visible_dialog())
    yield 6
    e['con driver'] = _ultima('Mechanism.PrinterAdd')

    apri()
    yield lambda: 'Plotter Studio' in b.scritte(f.get_visible_dialog())
    b.premi('Plotter Studio', f.get_visible_dialog())
    b.premi('Aggiungi', f.get_visible_dialog())
    yield lambda: _titolo(f) == 'Scegli il driver'
    yield .4
    b.premi('Usa', f.get_visible_dialog())
    e['driver mancante'] = any('Scegli un driver' in s for s in b.scritte(f.get_visible_dialog()))
    yield .2
    b.foto('stampante-driver')
    lista = b.tutti(Gtk.ListBox, dentro=f.get_visible_dialog())[0]
    lista.select_row(lista.get_row_at_index(0))
    b.premi('Usa', f.get_visible_dialog())
    yield lambda: _ultima('Mechanism.PrinterAdd')[0] == 'plotter-studio'
    e['a mano'] = _ultima('Mechanism.PrinterAdd')[1]
    chiudi()
    stampante_nuova.non_riuscita(f.pagina, [], 'Il server di stampa non risponde. Controlla che la stampante sia accesa e sulla stessa rete.')
    yield .3
    b.foto('stampante-errore')


def conti(app, b):
    import subprocess
    import sys
    import servizi_finti
    from comune import Levetta
    from gi.repository import Gio, Gtk
    from impostazioni import account
    f, riga, scrivi, chiudi = _strumenti(b)
    e, base = b.esito, Path(os.environ['CHIAMATE_FINTE']).parent
    subprocess.Popen([*servizi_finti.CON_CHI_LO_AVVIA, sys.executable, servizi_finti.__file__, os.environ['DBUS_SESSION_BUS_ADDRESS'], os.environ['CHIAMATE_FINTE'],
                      str(base / 'conti'), 'conti'])
    yield lambda: (base / 'conti').exists()
    aperte = e['gnome'] = []
    account.apri_gnome = lambda p, *dove: aperte.append(list(dove))
    entra = lambda come: Gio.bus_get_sync(Gio.BusType.SESSION).call(  # noqa: E731
        'org.gnome.OnlineAccounts', '/prova', 'prova.Accesso', come, None, None, 0, -1, None, None)

    f.vai('online-accounts')
    yield lambda: 'Aggiungi un account' in b.scritte(f.posto)
    # La posta si collega da qui; la rete non serve: rispondono due funzioni finte.
    account.prova_imap = lambda *_: 'ssl'

    def rifiuta(*_):
        raise ValueError('smtp.esempio.it ha rifiutato il nome utente o la password.')
    account.prova_smtp = rifiuta
    riga('IMAP e SMTP').emit('clicked')
    yield .3
    d = f.get_visible_dialog()
    b.premi('Collega', d)
    e['vuoto rifiutato'] = 'Scrivi un indirizzo valido.' in b.scritte(d)
    campi = b.tutti((Gtk.Entry, Gtk.PasswordEntry), dentro=d)
    campi[1].set_text('ada@esempio.it')
    campi[2].set_text('finta')
    e['proposti'] = [c.get_text() for c in campi[3:]]
    b.premi('Collega', d)
    yield lambda: any('ha rifiutato' in s for s in b.scritte(d))
    b.foto('imap')
    account.prova_smtp = lambda *_: ('tls', ['PLAIN'])
    b.premi('Collega', d)
    yield lambda: 'I tuoi account' in b.scritte(f.posto)
    ultima = _ultima('Manager.AddAccount')
    e['imap'] = [ultima[:3], sorted(ultima[3]), ultima[4]['ImapHost'], ultima[4]['ImapUseSsl'], ultima[4]['SmtpUseTls']]

    # Google: la levetta spenta vale quando l'account arriva
    riga('Aggiungi un account…').emit('clicked')
    yield lambda: 'Google' in b.scritte(f.posto)
    riga('Google').emit('clicked')
    yield .3
    b.foto('google')
    e['google'] = b.scritte(f.get_visible_dialog())
    b.tutti(Levetta, dentro=f.get_visible_dialog())[1].premi()
    b.premi('Apri il browser', f.get_visible_dialog())
    yield lambda: _titolo(f) == 'In attesa dell’accesso'
    yield .3
    b.foto('attesa')
    entra('Entra')
    yield _fatta('Account.CalendarDisabled =')
    yield lambda: 'utente@esempio.it' in b.scritte(f.posto) and f.get_visible_dialog() is None
    entra('Scade')
    yield lambda: any('richiede un nuovo accesso' in s for s in b.scritte(f.posto))
    b.foto('collegati')
    riga('Google').emit('clicked')
    yield .3
    b.premi('Accedi di nuovo', f.get_visible_dialog())
    yield lambda: _titolo(f) == 'In attesa dell’accesso'
    entra('Rientra')
    yield lambda: f.get_visible_dialog() is None
    yield lambda: not any('richiede un nuovo accesso' in s for s in b.scritte(f.posto))
    e['rientrato'] = True


def tema(app, b):
    """La levetta scrive solo nel ~/.config finto del banco."""
    f, riga, scrivi, chiudi = _strumenti(b)
    config = Path(os.environ['XDG_CONFIG_HOME'])
    assert str(config).startswith(str(b.base))
    foglio = config / 'gtk-4.0/gtk.css'
    foglio.write_text(foglio.read_text() + '/* mio */\n')
    f.vai('background')
    yield lambda: 'Applica i colori alle altre app' in b.scritte(f.posto)
    leva = riga('Applica i colori alle altre app').levetta
    b.esito['accesa'] = leva.accesa
    leva.premi()
    yield lambda: 'import' not in foglio.read_text()
    b.esito['resta il mio'] = '/* mio */' in foglio.read_text()
    yield .3
    riga('Applica i colori alle altre app').levetta.premi()
    yield lambda: 'import' in foglio.read_text()
    b.esito['riaccesa'] = foglio.read_text().count('import') == 1 and '/* mio */' in foglio.read_text()


def aiuti(app, b):
    """Accessibilità, suono di avvio, dock: chiavi e file del solo profilo di prova; i comandi audio sono finti."""
    from gi.repository import Gio, GLib, Gtk
    from impostazioni import pagine, suono, voce
    f, riga, scrivi, chiudi = _strumenti(b)
    e, detti = b.esito, []

    def esegui(comando, *a, vero_errore=False, **k):
        detti.append(comando)
        return (True, '') if vero_errore else 'Value: false' if comando[0] == 'wpctl' else ''
    pagine.esegui = suono.esegui = voce.esegui = esegui
    voce.voci_di_sistema = lambda: [('Italian+female', 'it', 'female')]

    f.vai('hearing')
    yield lambda: 'Audio mono' in b.scritte(f.posto)
    riga('Audio mono').levetta.premi()
    yield lambda: 'true' in detti[-1]
    e['mono'] = detti[-1]

    f.vai('seeing')
    yield .3
    riga('Colore del puntatore').emit('clicked')
    yield .3
    b.premi('Bianco', f.get_visible_dialog())
    e['puntatore'] = Gio.Settings.new('org.gnome.desktop.interface').get_string('cursor-theme')
    chiudi()
    riga('Impostazioni del lettore…').emit('clicked')
    yield lambda: 'Prova voce' in b.scritte(f.get_visible_dialog())
    yield .4
    d = f.get_visible_dialog()
    b.tutti(Gtk.DropDown, dentro=d)[0].set_selected(1)
    b.tutti(Gtk.Scale, dentro=d)[0].set_value(80)
    yield .3
    b.foto('lettore')
    b.premi('Prova voce', d)
    yield .3
    orca = Gio.Settings.new_with_path('org.gnome.Orca.Voice', '/org/gnome/orca/default/voices/default/')
    e['orca'] = [orca.get_string('family-name'), orca.get_int('rate'), orca.get_boolean('established')]
    e['prova voce'] = detti[-1][:10]
    chiudi()

    file = Path('/usr/share/sounds/Yaru/stereo/desktop-login.oga')
    suono.metti_avvio(True, file)
    e['avvio'] = str(file) in suono.AVVIO.read_text() and str(suono.AVVIO).startswith(str(b.base))
    e['avvio si legge'] = bool(Gio.DesktopAppInfo.new_from_filename(str(suono.AVVIO)))
    suono.metti_avvio(False, file)
    e['avvio tolto'] = not suono.AVVIO.exists()

    f.vai('dock')
    yield .3
    riga('Mostra volumi e dispositivi').levetta.premi()
    riga('Includi volumi non montati').levetta.premi()
    yield .2
    e['dock'] = Gio.Settings.new('org.gnome.shell.extensions.dash-to-dock').get_boolean('show-mounts-only-mounted')

    k = Gio.Settings.new_with_path('org.gnome.settings-daemon.global-shortcuts.application', '/org/gnome/settings-daemon/global-shortcuts/prova/')
    k.set_value('shortcuts', GLib.Variant('a(sa{sv})', [('parla', {'description': GLib.Variant('s', 'Premi per parlare'),
                                                                   'shortcuts': GLib.Variant('as', ['<Control>m'])})]))
    from impostazioni.programmi import scorciatoie_di
    e['globali'] = scorciatoie_di('prova')

    from impostazioni import reti
    f.pagina.stato['prova'] = 'Casa', lambda: detti.append('riprova')
    reti._non_riuscita(f.pagina, None, reti.NM.DeviceState.FAILED, reti.NM.DeviceStateReason.NO_SECRETS)
    yield .3
    b.premi('Riprova', f.get_visible_dialog())
    e['riprova'] = detti[-1]


def disegno(app, b):
    """La tavoletta è inventata; le chiavi sono quelle vere di Mutter, nel profilo di prova."""
    from gi.repository import Gio, Gtk
    from impostazioni import tavoletta as t
    f, riga, scrivi, chiudi = _strumenti(b)
    e = b.esito
    f.vai('wacom')
    yield lambda: 'Nessuna tavoletta rilevata' in b.scritte(f.posto)
    b.foto('nessuna')
    e['libwacom'] = [t.scheda('056a:0357'), t.scheda('dead:beef')]
    t.tavolette = lambda: [{'nome': 'Tavoletta Disegno M', 'id': '056a:0357'}]
    t.scheda = lambda _: (4, True)
    f.pagina.ridisegna()
    yield lambda: 'Mappa pulsanti…' in b.scritte(f.posto)
    b.foto('tavoletta')
    k = Gio.Settings.new_with_path(t.BASE, t.CASA + 'tablets/056a:0357/')
    penna = Gio.Settings.new_with_path(t.BASE + '.stylus', t.CASA + 'stylus/default-056a:0357/')
    riga('Modalità di tracciamento').emit('clicked')
    yield .2
    b.premi('Relativa (mouse)', f.get_visible_dialog())
    yield .2
    e['modo'] = [k.get_string('mapping'), 'La penna sposta il puntatore come un mouse' in b.scritte(f.posto),
                 riga('Assegna allo schermo').get_sensitive()]
    riga('Pulsante inferiore').emit('clicked')
    yield .2
    b.premi('Indietro', f.get_visible_dialog())
    riga('Sensibilità della punta').cursore.set_value(6)
    yield .3
    e['penna'] = [penna.get_string('button-action'), penna.get_value('pressure-curve').unpack()]

    b.premi('Mappa pulsanti…', f.posto)
    yield .2
    b.foto('mappa')
    b.premi('Tasto 2', f.get_visible_dialog())
    yield .3
    b.premi('Cambia schermo', f.get_visible_dialog())
    yield .3
    e['tasto 2'] = Gio.Settings.new_with_path(t.BASE + '.pad-button', t.CASA + 'tablets/056a:0357/buttonB/').get_string('action')
    chiudi()

    b.premi('Calibra…', f.posto)
    yield .5
    c = next(w for w in Gtk.Window.get_toplevels() if isinstance(w, t.Calibra))
    b.foto_di(c, 'calibra')
    c.tocca(.5, .5)
    e['lontano'] = len(c.presi)
    for x, y in t.BERSAGLI:
        c.tocca(x + .02, y)
    yield .3
    e['area'] = [round(v, 3) for v in k.get_value('area').unpack()]
    b.premi('Calibra…', f.posto)
    yield .3
    next(w for w in Gtk.Window.get_toplevels() if isinstance(w, t.Calibra) and w.get_mapped()).close()
    e['annullata'] = [round(v, 3) for v in k.get_value('area').unpack()] == e['area']

    f.vai('wacom-test')
    yield .3
    e['prova'] = b.scritte(f.posto)
    b.foto('prova')
