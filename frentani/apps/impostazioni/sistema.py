"""Sistema: regione, data e ora, utenti, desktop remoto, informazioni."""
import datetime
import math
import os
import pty
import re
import select
import shutil
import socket
import time
from pathlib import Path

import gi
gi.require_version('GnomeDesktop', '4.0')
gi.require_version('GWeather', '4.0')
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, GnomeDesktop, Gtk, GWeather

from comune import Levetta, campo, in_fondo, scatola, tasto, testo

from .logica import forza, nome_da_persona, nome_utente_valido
from .accessori import REMOTO, crea_certificato, lettore, riga_impronta
from .pezzi import Bus, Chiave, apri, apri_gnome, campi, esegui, pagina, riga_dialogo, segmenti
from .tastiera import elenco_con_ricerca
from testi import _

HOST = Bus('org.freedesktop.hostname1', '/org/freedesktop/hostname1')
ORA = Bus('org.freedesktop.timedate1', '/org/freedesktop/timedate1')
ACCOUNT = Bus('org.freedesktop.Accounts', '/org/freedesktop/Accounts')
LOCALE = Bus('org.freedesktop.locale1', '/org/freedesktop/locale1')
UTENTE = 'org.freedesktop.Accounts.User'
FACCIA = 'org.gnome.desktop.interface'


def io():
    return ACCOUNT.a(ACCOUNT.chiama('FindUserById', '(x)', os.getuid())[0], UTENTE)


@pagina('system', _('Sistema'), cerca='##computer')
def sistema(p):
    p.riga(_('Regione e lingua'), valore=nome_lingua(_lingua_ora(None)), va=lambda: p.finestra.vai('region'))
    p.riga(_('Data e ora'), va=lambda: p.finestra.vai('datetime'))
    p.riga(_('Utenti'), va=lambda: p.finestra.vai('users'))
    p.riga(_('Desktop remoto'), va=lambda: p.finestra.vai('remote-desktop'))
    p.riga(_('Informazioni'), va=lambda: p.finestra.vai('about'))


# Regione e lingua -------------------------------------------------------------

def nome_lingua(locale):
    nome = GnomeDesktop.get_language_from_locale(locale, None) or locale
    return nome[:1].upper() + nome[1:]


def _lingua_ora(scelta):
    """Accounts può dire solo «it»: si cerca la lingua installata che corrisponde."""
    voluta = scelta or os.environ.get('LANG') or 'en_US.UTF-8'
    installate = GnomeDesktop.get_all_locales()
    corto = voluta.split('.')[0]
    return next((l for l in installate if l.split('.')[0] == corto), None) or \
        next((l for l in installate if l.split('.')[0] == f'{corto}_{corto.upper()}'), None) or \
        next((l for l in installate if l.startswith(corto[:2] + '_')), voluta)


def _regione(_):
    d = io().leggi()
    return {'lingua': _lingua_ora(d.get('Language')), 'formati': d.get('FormatsLocale'),
            'accesso': [v for v in LOCALE.leggi().get('Locale', []) if v.startswith('LANG=')]}


@pagina('region', _('Regione e lingua'), 'system', dati=_regione, ascolta=[(ACCOUNT, None)],
        cerca=_('Lingua|Formati|Gestisci lingue##paese traduzioni'))
def regione(p, d):
    chiave = Chiave('org.gnome.system.locale', 'region')
    formati = chiave.valore or d['formati'] or d['lingua']

    def cambiata(*_):
        p.stato['esci'] = True
        p.da_rifare = True
        p.aggiorna(50)

    def lingua(l):
        io().manda('SetLanguage', '(s)', l, dopo=cambiata, sbaglio=p.avvisa)

    def forma(l):
        chiave.metti(l)
        io().manda('SetFormatsLocale', '(s)', l, dopo=cambiata, sbaglio=p.avvisa)
    installate = GnomeDesktop.get_all_locales()
    p.scelta(_('Lingua'), sorted((nome_lingua(l), l) for l in installate), attuale=d['lingua'], cambia=lingua)
    paese = lambda l: GnomeDesktop.get_country_from_locale(l, None) or l
    p.scelta(_('Formati'), sorted((f'{paese(l)} · {nome_lingua(l)}', l) for l in installate),
             attuale=_lingua_ora(formati), cambia=forma, altro=paese, sotto=_('Date, numeri e valute'))
    if p.stato.get('esci'):
        p.nota(_('La nuova lingua vale dal prossimo accesso.'))
    tasti = [(_('Gestisci lingue'), lambda: apri(['gnome-language-selector']))]
    if d['accesso'] != [f"LANG={d['lingua']}"]:
        def ovunque():
            valori = [f"LANG={d['lingua']}"] + [f'LC_{c}={formati}' for c in (
                'TIME', 'NUMERIC', 'MONETARY', 'MEASUREMENT', 'PAPER') if formati != d['lingua']]
            LOCALE.manda('SetLocale', '(asb)', valori, True, dopo=lambda *_: p.aggiorna(50), sbaglio=p.avvisa)
        tasti.append((_('Usa anche nella schermata di accesso'), ovunque))
    if p.stato.get('esci'):
        tasti.append((_('Esci…'), lambda: apri(['gnome-session-quit', '--logout']), 'primario'))
    p.pulsanti(*tasti)


# Data e ora -------------------------------------------------------------------

_citta = None


def citta():
    """[(città, «paese · CET · UTC+1», fuso)] dal catalogo del meteo, che ha i nomi tradotti."""
    global _citta
    if _citta is None:
        trovate, ora = {}, datetime.datetime.now(datetime.timezone.utc)
        from zoneinfo import ZoneInfo

        def scorta(luogo):
            figlio = luogo.next_child(None)
            while figlio:
                if figlio.get_level() == GWeather.LocationLevel.CITY:
                    fuso = figlio.get_timezone_str()
                    if fuso:
                        trovate.setdefault((figlio.get_name(), figlio.get_country_name() or '', fuso))
                else:
                    scorta(figlio)
                figlio = luogo.next_child(figlio)
        scorta(GWeather.Location.get_world())
        sigle = {}
        for *_, fuso in trovate:
            if fuso not in sigle:
                try:
                    sigle[fuso] = sigla(ora.astimezone(ZoneInfo(fuso)))
                except (KeyError, ValueError, OSError):
                    sigle[fuso] = fuso
        _citta = sorted((f'{n}, {p}' if p else n, sigle[f], f) for n, p, f in trovate)
    return _citta


def sigla(quando):
    minuti = int(quando.utcoffset().total_seconds() // 60)
    utc = 'UTC' + (f'{"+" if minuti > 0 else "−"}{abs(minuti) // 60}' + (f':{abs(minuti) % 60:02}' if minuti % 60 else '')
                   if minuti else '')
    nome = quando.tzname()
    return f'{nome} · {utc}' if nome and nome.isalpha() and nome != utc else utc


@pagina('datetime', _('Data e ora'), 'system', dati=lambda _: {k: v for k, v in ORA.leggi().items() if 'USec' not in k},
        ascolta=[(ORA, ORA.percorso)],
        cerca=_('Data e ora automatiche|Fuso orario automatico|Fuso orario|Formato 24 ore|Giorno della settimana|'
              'Data nella barra|Secondi|Numeri delle settimane|Primo giorno della settimana##orologio'))
def data_ora(p, d):
    p.levetta(_('Data e ora automatiche'), accesa=d.get('NTP'), attiva=d.get('CanNTP', False), sotto=_('Dalla rete'),
              cambia=lambda v: ORA.manda('SetNTP', '(bb)', v, True, dopo=lambda *_: p.aggiorna(400), sbaglio=p.avvisa))
    if not d.get('NTP'):
        adesso = p.riga(_('Data e ora'), valore=' ', va=lambda: imposta_ora(p))

        def batti():
            if p.viva and adesso.get_root():
                adesso.dentro.valore.set_text(GLib.DateTime.new_now_local().format('%-d %b %Y, %H:%M'))
                return True
            return False
        GLib.idle_add(batti)
        GLib.timeout_add_seconds(1, batti)
    auto = Chiave('org.gnome.desktop.datetime', 'automatic-timezone')
    posizione = Chiave('org.gnome.system.location', 'enabled')
    p.levetta(_('Fuso orario automatico'), auto, attiva=posizione.valore,
              sotto='' if posizione.valore else _('Richiede i servizi di posizione, in Privacy'))
    fuso = d.get('Timezone', '')

    def metti(v):
        ORA.manda('SetTimezone', '(sb)', v[2], True, dopo=lambda *_: p.aggiorna(100), sbaglio=p.avvisa)
    riga = p.riga(_('Fuso orario'), valore=f"{fuso.split('/')[-1].replace('_', ' ')} ({time.tzname[time.daylight and time.localtime().tm_isdst]})"
                  if fuso == _fuso_nostro() else fuso.split('/')[-1].replace('_', ' '),
                  va=lambda: elenco_con_ricerca(p, _('Fuso orario'), _('Cerca una città'), [(n, s, (n, s, f)) for n, s, f in citta()],
                                                metti))
    p.segui(auto, lambda: riga.set_sensitive(not (auto.valore and posizione.valore)))
    p.levetta(_('Formato 24 ore'), Chiave(FACCIA, 'clock-format', lambda v: v == '24h', lambda v: '24h' if v else '12h'))
    p.levetta(_('Giorno della settimana'), Chiave(FACCIA, 'clock-show-weekday'))
    p.levetta(_('Data nella barra'), Chiave(FACCIA, 'clock-show-date'))
    p.levetta(_('Secondi'), Chiave(FACCIA, 'clock-show-seconds'))
    p.gruppo(_('Calendario'))
    p.levetta(_('Numeri delle settimane'), Chiave('org.gnome.desktop.calendar', 'show-weekdate'),
              _('Nel calendario che si apre dall’ora'))
    p.scelta(_('Primo giorno della settimana'), [(_('Come la regione'), 'default'), (_('Lunedì'), 'monday'), (_('Sabato'), 'saturday'),
                                              (_('Domenica'), 'sunday')],
             Chiave('org.gnome.desktop.calendar', 'week-start-day'), altro=lambda v: v)


def _fuso_nostro():
    try:
        return str(Path('/etc/localtime').resolve().relative_to('/usr/share/zoneinfo'))
    except ValueError:
        return ''


def imposta_ora(p):
    ora = datetime.datetime.now()
    numeri, fila = {}, scatola(False, 13, halign=Gtk.Align.CENTER)
    for nome, valore, minimo, massimo in (('ore', ora.hour, 0, 23), ('minuti', ora.minute, 0, 59), ('giorno', ora.day, 1, 31),
                                          ('mese', ora.month, 1, 12), ('anno', ora.year, 2020, 2099)):
        s = Gtk.SpinButton.new_with_range(minimo, massimo, 1)
        s.set_orientation(Gtk.Orientation.VERTICAL)
        s.set_value(valore)
        s.set_wrap(nome != 'anno')
        s.set_width_chars(4 if nome == 'anno' else 2)
        s.update_property([Gtk.AccessibleProperty.LABEL], [nome])
        numeri[nome] = s
        fila.append(scatola(True, 5, s, testo(nome, 'secondario', xalign=.5)))

    def imposta():
        n = {k: s.get_value_as_int() for k, s in numeri.items()}
        try:
            quando = datetime.datetime(n['anno'], n['mese'], n['giorno'], n['ore'], n['minuti'])
        except ValueError:
            return d.errore(_('Questa data non esiste.'))
        ORA.manda('SetTime', '(xbb)', int(quando.timestamp() * 1e6), False, True, dopo=lambda *_: p.aggiorna(50),
                  sbaglio=p.avvisa)
    d = p.dialogo(_('Data e ora'), '', [fila], [(_('Annulla'), None, ''), (_('Imposta'), imposta, 'primario')], 480)


# Utenti -----------------------------------------------------------------------

def _utenti(_):
    persone = []
    for percorso in ACCOUNT.chiama('ListCachedUsers')[0]:
        u = ACCOUNT.a(percorso, UTENTE).leggi()
        if u and not u.get('SystemAccount'):
            persone.append({k: u.get(k) for k in ('Uid', 'UserName', 'RealName', 'AccountType', 'AutomaticLogin', 'IconFile',
                                                  'Language', 'PasswordMode')} | {'percorso': percorso})
    return {'persone': sorted(persone, key=lambda u: (u['Uid'] != os.getuid(), u['UserName'])),
            'dito': lettore()}


def _persona(u):
    return u['RealName'] or u['UserName']


def _ruolo(u):
    return _('Amministratore') if u['AccountType'] == 1 else _('Standard')


def _ritratto(u):
    a = Adw.Avatar(size=34, text=_persona(u), show_initials=True)
    try:
        a.set_custom_image(Gdk.Texture.new_from_filename(u['IconFile']) if u['IconFile'] else None)
    except GLib.Error:
        pass
    return a


@pagina('users', _('Utenti'), 'system', dati=_utenti, ascolta=[(ACCOUNT, None)],
        cerca=_('Password|Accesso automatico|Immagine dell’account|Aggiungi utente…|Rimuovi utente…|Accesso aziendale…'
              '##account persone'))
def utenti(p, d):
    u = d['persone'][0]
    p.riga(_persona(u), _ruolo(u), icona=_ritratto(u), va=lambda: p.finestra.vai('users-list'))
    _righe_utente(p, d, u)
    p.pulsanti((_('Aggiungi utente…'), lambda: nuovo_utente(p, d)), (_('Rimuovi utente…'), lambda: p.finestra.vai('users-list')),
               (_('Accesso aziendale…'), lambda: apri_gnome(p, 'system', 'users')))


def _righe_utente(p, d, u):
    mio, bus = u['Uid'] == os.getuid(), ACCOUNT.a(u['percorso'], UTENTE)
    p.riga(_('Password'), valore='••••' if u['PasswordMode'] != 2 else _('Nessuna'), va=lambda: cambia_password(p, u, mio))
    p.levetta(_('Accesso automatico'), accesa=u['AutomaticLogin'],
              cambia=lambda v: bus.manda('SetAutomaticLogin', '(b)', v, dopo=lambda *_: p.aggiorna(50), sbaglio=p.avvisa))
    p.riga(_('Immagine dell’account'), va=lambda: immagine(p, u))
    if d['dito'] and mio:
        riga_impronta(p, d)


@pagina('users-list', _('Utenti'), 'users', dati=_utenti, ascolta=[(ACCOUNT, None)])
def elenco_utenti(p, d):
    p.gruppo(_('Questo computer'))
    for u in d['persone']:
        p.riga(_persona(u), _ruolo(u) + (' · tu' if u['Uid'] == os.getuid() else ''), icona=_ritratto(u),
               va=lambda u=u: p.finestra.vai('user', u['UserName']))
    p.pulsanti((_('Aggiungi utente…'), lambda: nuovo_utente(p, d)))


@pagina('user', _('Utente'), 'users-list', di_chi=True, dati=_utenti, ascolta=[(ACCOUNT, None)])
def un_utente(p, d):
    u = next((x for x in d['persone'] if x['UserName'] == p.argomento), None)
    if not u:
        return p.vuoto(_('Utente rimosso'), _('Questo account non è più sul computer.'))
    bus, mio = ACCOUNT.a(u['percorso'], UTENTE), u['Uid'] == os.getuid()
    p.finestra.titolo.set_text(_persona(u))
    p.riga(_('Nome'), valore=_persona(u), va=lambda: p.chiedi(
        _('Nome'), _('Nome completo'), u['RealName'], lambda n: bus.manda('SetRealName', '(s)', n, sbaglio=p.avvisa),
        lambda n: _('Scrivi un nome, senza due punti o virgole.') if not n or re.search(r'[:,\n]', n) else None))
    _righe_utente(p, d, u)
    ultimo = u['AccountType'] == 1 and sum(x['AccountType'] == 1 for x in d['persone']) == 1
    p.levetta(_('Amministratore'), accesa=u['AccountType'] == 1, attiva=not ultimo,
              sotto=_('È l’unico amministratore: ne serve almeno uno') if ultimo else _('Può installare programmi e cambiare il sistema'),
              cambia=lambda v: bus.manda('SetAccountType', '(i)', int(v), dopo=lambda *_: p.aggiorna(50), sbaglio=p.avvisa))
    p.scelta(_('Lingua'), sorted((nome_lingua(l), l) for l in GnomeDesktop.get_all_locales()), attuale=_lingua_ora(u['Language']),
             cambia=lambda l: bus.manda('SetLanguage', '(s)', l, dopo=lambda *_: p.aggiorna(50), sbaglio=p.avvisa))
    p.pulsanti(*([] if mio or ultimo else [(_('Rimuovi utente…'), lambda: rimuovi_utente(p, u), 'distruttivo')]))


def rimuovi_utente(p, u):
    conserva = Levetta(True, lambda v: spiega.set_visible(not v), _('Conserva i file dell’utente'))
    spiega = testo(_('Disattivando l’opzione, la cartella personale verrà eliminata per sempre.'), 'errore', wrap=True, visible=False)

    def rimuovi():
        ACCOUNT.manda('DeleteUser', '(xb)', u['Uid'], not conserva.accesa, sbaglio=p.avvisa,
                      dopo=lambda *_: p.finestra.vai('users-list'))
    p.dialogo(_('Rimuovere «{}»?').format(_persona(u)), '', [riga_dialogo(_('Conserva i file dell’utente'), '', conserva), spiega],
              [(_('Annulla'), None, ''), (_('Rimuovi'), rimuovi, 'distruttivo')], 480)


def _metti_password(bus, parola, dopo, sbaglio):
    """La password va a openssl dallo standard input: mai sulla riga di comando."""
    def fatto(cifrata):
        if cifrata.startswith('$6$'):
            bus.manda('SetPassword', '(ss)', cifrata, '', dopo=dopo, sbaglio=sbaglio)
        else:
            sbaglio(_('Non riesco a preparare la password.'))
    in_fondo(lambda: esegui(['openssl', 'passwd', '-6', '-stdin'], parola + '\n').strip(), fatto)


def _misuratore(nuova):
    livello = testo('', 'secondario', wrap=True)
    nuova.connect('changed', lambda *_: livello.set_text(forza(nuova.get_text())[1] if nuova.get_text() else ''))
    return livello


def nuovo_utente(p, d):
    completo, nome = campo('', _('Ada Esempio')), campo('')
    parola, ancora = campo('', password=True), campo('', password=True)
    segreti = [*campi((_('Password'), parola)), _misuratore(parola), *campi((_('Conferma password'), ancora))]
    tipo, quando, toccato = [0], ['ora'], [False]

    def scritto(*_):
        if not toccato[0]:
            nome.set_text(nome_da_persona(completo.get_text()))
            toccato[0] = False
    completo.connect('changed', scritto)
    nome.connect('changed', lambda *_: toccato.__setitem__(0, nome.has_focus() or nome.get_focus_child() is not None))

    def momento(v):
        quando[0] = v
        for s in segreti:
            s.set_visible(v == 'ora')

    def aggiungi():
        n = nome.get_text().strip()
        if not completo.get_text().strip():
            return di.errore(_('Scrivi il nome completo.'))
        if not nome_utente_valido(n):
            return di.errore(_('Il nome utente può avere solo lettere minuscole, numeri, - e _, e deve iniziare con una lettera.'))
        if n in [u['UserName'] for u in d['persone']]:
            return di.errore(_('Questo nome utente esiste già.'))
        if quando[0] == 'ora':
            if forza(parola.get_text())[0] == 0:
                return di.errore(forza(parola.get_text())[1])
            if parola.get_text() != ancora.get_text():
                return di.errore(_('Le due password non sono uguali.'))

        def creato(percorso):
            bus = ACCOUNT.a(percorso, UTENTE)
            if quando[0] == 'ora':
                _metti_password(bus, parola.get_text(), lambda *_: di.close(), male)
            else:
                bus.manda('SetPasswordMode', '(i)', 1, dopo=lambda *_: di.close(), sbaglio=male)
            p.aggiorna(100)

        def male(perche):
            di.errore(perche or _('Non autorizzato.'))
        ACCOUNT.manda('CreateUser', '(ssi)', n, completo.get_text().strip(), tipo[0], dopo=creato, sbaglio=male)
        return True
    corpo = [segmenti([(_('Standard'), 0), (_('Amministratore'), 1)], 0, lambda v: tipo.__setitem__(0, v)), *campi((_('Nome completo'), completo), (_('Nome utente'), nome)),
             segmenti([(_('Imposta la password ora'), 'ora'), (_('Al prossimo accesso'), 'dopo')], 'ora', momento), *segreti]
    di = p.dialogo(_('Aggiungi utente'), '', corpo, [(_('Annulla'), None, ''), (_('Aggiungi'), aggiungi, 'primario')], 480, fuoco=completo)


def cambia_password(p, u, mio):
    vecchia, nuova, ancora = (campo('', password=True) for _ in range(3))
    corpo = [*(campi((_('Password attuale'), vecchia)) if mio and u['PasswordMode'] != 2 else []),
             *campi((_('Nuova password'), nuova)), _misuratore(nuova), *campi((_('Conferma nuova password'), ancora))]

    def cambia():
        if forza(nuova.get_text())[0] == 0:
            return d.errore(forza(nuova.get_text())[1])
        if nuova.get_text() != ancora.get_text():
            return d.errore(_('Le due password non sono uguali.'))

        def male(perche):
            d.errore(perche or _('Non autorizzato.'))
        if mio and u['PasswordMode'] != 2:
            tasti(False)
            in_fondo(lambda: passwd(vecchia.get_text(), nuova.get_text()),
                     lambda perche: (tasti(True), male(perche)) if perche else d.close())
        else:
            _metti_password(ACCOUNT.a(u['percorso'], UTENTE), nuova.get_text(), lambda *_: d.close(), male)
        return True

    def tasti(si):
        d.get_default_widget().set_sensitive(si)
    d = p.dialogo(_('Cambia password'), '' if mio else _persona(u), corpo,
                  [(_('Annulla'), None, ''), (_('Cambia'), cambia, 'primario')], 480, fuoco=vecchia if mio else nuova)


def passwd(vecchia, nuova, comando=('passwd',)):
    """Cambia la propria password parlando con `passwd`. Torna '' o il perché del rifiuto.
    Si risponde quando il programma spegne l'eco: così le frasi di PAM non contano."""
    import termios
    pid, filo = pty.fork()
    if pid == 0:
        os.environ['LC_ALL'] = 'C.UTF-8'
        os.execvp(comando[0], list(comando))
    risposte, uscita, fine = [vecchia, nuova, nuova], '', time.monotonic() + 30
    try:
        while time.monotonic() < fine:
            if not select.select([filo], [], [], .2)[0]:
                continue
            try:
                pezzo = os.read(filo, 1024).decode(errors='replace')
            except OSError:
                break
            if not pezzo:
                break
            uscita += pezzo
            if risposte and re.search(r'(?i)password[^\n]*:\s*$', uscita):
                fino = time.monotonic() + 2
                while termios.tcgetattr(filo)[3] & termios.ECHO and time.monotonic() < fino:
                    time.sleep(.02)
                os.write(filo, risposte.pop(0).encode() + b'\n')
                uscita = ''
        else:
            os.kill(pid, 15)
    finally:
        os.close(filo)
    __, stato = os.waitpid(pid, 0)
    if os.waitstatus_to_exitcode(stato) == 0:
        return ''
    if len(risposte) == 2 or 'uthentication' in uscita:
        return _('La password attuale non è giusta.')
    righe = [r.strip() for r in uscita.splitlines() if r.strip() and 'password unchanged' not in r]
    return _('Password rifiutata: ') + (righe[0] if righe else _('scegline una più lunga o diversa.'))


def immagine(p, u):
    bus = ACCOUNT.a(u['percorso'], UTENTE)

    def metti(file):
        """Quadrata e piccola: AccountsService rifiuta le immagini grandi."""
        try:
            foto = GdkPixbuf.Pixbuf.new_from_file(file).apply_embedded_orientation()
        except GLib.Error:
            return d.errore(_('Questa immagine non si può leggere.'))
        lato = min(foto.get_width(), foto.get_height())
        foto = foto.new_subpixbuf((foto.get_width() - lato) // 2, (foto.get_height() - lato) // 2, lato, lato)
        foto = foto.scale_simple(min(lato, 256), min(lato, 256), GdkPixbuf.InterpType.BILINEAR)
        copia = Path(GLib.get_user_cache_dir()) / 'frentani-ritratto.png'
        copia.parent.mkdir(parents=True, exist_ok=True)
        foto.savev(str(copia), 'png', [], [])
        bus.manda('SetIconFile', '(s)', str(copia), dopo=lambda *_: p.aggiorna(100), sbaglio=p.avvisa)
        d.close()

    def scegli():
        def scelto(f, esito):
            try:
                metti(f.open_finish(esito).get_path())
            except GLib.Error:
                pass
        filtro = Gtk.FileFilter(name=_('Immagini'))
        filtro.add_pixbuf_formats()
        Gtk.FileDialog(title=_('Immagine dell’account'), default_filter=filtro).open(p.finestra, None, scelto)
    griglia = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=6, min_children_per_line=6,
                          row_spacing=8, column_spacing=8)
    for file in sorted(Path('/usr/share/pixmaps/faces').glob('*.jpg')):
        b = Gtk.Button(child=Gtk.Image(file=str(file), pixel_size=55), tooltip_text=file.stem)
        b.add_css_class('ritratto')
        b.update_property([Gtk.AccessibleProperty.LABEL], [file.stem])
        b.connect('clicked', lambda *_, f=file: metti(str(f)))
        griglia.append(b)
    b = tasto(None, None, scegli, 'riga-scelta')
    b.set_child(scatola(False, 8, testo(_('Scegli un file…'), hexpand=True), testo('›', 'valore-riga')))
    togli = [(_('Togli'), lambda: bus.manda('SetIconFile', '(s)', '', dopo=lambda *_: p.aggiorna(100), sbaglio=p.avvisa), '')] \
        if u['IconFile'] else []
    d = p.dialogo(_('Immagine dell’account'), '', [griglia, b], [(_('Annulla'), None, ''), *togli], 480)


# Desktop remoto -----------------------------------------------------------------

RDP = 'org.gnome.desktop.remote-desktop.rdp'
CERTIFICATI = Path(GLib.get_user_data_dir()) / 'gnome-remote-desktop/certificates'


def _schema_segreto():
    gi.require_version('Secret', '1')
    from gi.repository import Secret
    return Secret, Secret.Schema.new('org.gnome.RemoteDesktop.RdpCredentials', Secret.SchemaFlags.NONE, {})


def leggi_credenziali():
    Secret, schema = _schema_segreto()
    try:
        trovate = Secret.password_lookup_sync(schema, {}, None)
        return GLib.Variant.parse(GLib.VariantType('a{sv}'), trovate, None, None).unpack() if trovate else {}
    except GLib.Error:
        return {}


def scrivi_credenziali(nome, parola):
    """Come gnome-control-center: nel portachiavi, dove le cerca gnome-remote-desktop."""
    Secret, schema = _schema_segreto()
    valore = GLib.Variant('a{sv}', {'username': GLib.Variant('s', nome), 'password': GLib.Variant('s', parola)}).print_(True)
    try:
        Secret.password_store_sync(schema, {}, Secret.COLLECTION_DEFAULT, 'GNOME Remote Desktop RDP credentials', valore, None)
        return ''
    except GLib.Error as e:
        return e.message


def genera_parola():
    import secrets
    return '-'.join(''.join(secrets.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(5)) for _ in range(3))


def prepara_certificato():
    """Serve un certificato perché il collegamento sia cifrato: lo si crea una volta."""
    k = Chiave(RDP, 'tls-cert')
    if k.valore and Path(k.valore).exists():
        return ''
    CERTIFICATI.mkdir(parents=True, exist_ok=True, mode=0o700)
    cert, chiave, perche = crea_certificato(CERTIFICATI)
    if cert:
        GLib.idle_add(lambda: (k.metti(str(cert)), Chiave(RDP, 'tls-key').metti(str(chiave))) and None)
    return perche


@pagina('remote-desktop', _('Desktop remoto'), 'system',
        cerca=_('Condivisione del desktop|Accesso remoto|Controllo remoto##rdp vnc'))
def desktop_remoto(p):
    accesa = Chiave(RDP, 'enable')
    if not accesa.c_e:
        return p.vuoto(_('Desktop remoto non installato'), _('Serve gnome-remote-desktop.'))
    r = p.riga(_('Condivisione del desktop'), _('Mostra la scrivania in uso ad altri dispositivi'), valore=' ',
               va=lambda: p.finestra.vai('remote-share'))
    p.segui(accesa, lambda: r.dentro.valore.set_text(_('Attiva') if accesa.valore else _('Disattivata')))
    remoto = REMOTO.leggi()
    if remoto:
        p.riga(_('Accesso remoto'), _('Entra nel tuo account quando il computer è libero'),
               valore=_('Attivo') if remoto['Enabled'] else _('Disattivato'), va=lambda: p.finestra.vai('remote-login'))


@pagina('remote-share', _('Condivisione del desktop'), 'remote-desktop', dati=lambda _: {'chi': leggi_credenziali()},
        cerca=_('Controllo remoto'))
def condivisione(p, d):
    p.nota(_('Mostra ad altri dispositivi la scrivania che stai usando.'))
    accesa, chi = Chiave(RDP, 'enable'), d['chi']

    def cambia(v):
        def pronto(perche):
            if perche:
                return p.avvisa(perche)
            accesa.metti(v)
            in_fondo(lambda: esegui(['systemctl', '--user', 'enable' if v else 'disable', '--now',
                                     'gnome-remote-desktop.service'], vero_errore=True),
                     lambda e: None if e[0] else p.avvisa(e[1]))

        def prepara():
            if not chi.get('password'):
                perche = scrivi_credenziali(chi.get('username') or GLib.get_user_name(), genera_parola())
                if perche:
                    return perche
            return prepara_certificato()
        in_fondo(prepara if v else lambda: '', lambda perche: (pronto(perche), p.aggiorna(300)))
    leva = p.levetta(_('Condivisione del desktop'), accesa=accesa.valore, cambia=cambia)
    p.lega(accesa.casa, 'changed::enable', lambda *_: leva.levetta.metti(accesa.valore))
    p.levetta(_('Controllo remoto'), Chiave(RDP, 'view-only', lambda v: not v, lambda v: not v),
              _('Chi si collega può usare mouse e tastiera'))
    def salva(nome, parola):
        in_fondo(lambda: scrivi_credenziali(nome, parola), lambda perche: p.avvisa(perche) if perche else p.aggiorna(50))

    def impronta():
        file = Chiave(RDP, 'tls-cert').valore
        return esegui(['openssl', 'x509', '-in', file, '-noout', '-fingerprint', '-sha256']).strip().split('=')[-1] if file else ''
    dati_rdp(p, chi, salva, str(Chiave(RDP, 'port').valore), impronta)


def dati_rdp(p, chi, salva, porta, impronta, mostra=None):
    """Come collegarsi e con quali dati. chi=None: li custodisce il sistema, mostra() li chiede."""
    p.gruppo(_('Come collegarsi'))
    p.nota(_('Usa un’app per desktop remoto con il protocollo RDP.'))
    p.riga(_('Nome host'), valore=socket.gethostname().split('.')[0].lower() + '.local', mono=True)
    p.riga(_('Porta'), valore=porta, mono=True)
    p.gruppo(_('Dati di accesso'))
    utente = (chi or {}).get('username') or GLib.get_user_name()
    if chi is None:
        p.riga(_('Mostra i dati di accesso'), _('Serve la password di un amministratore'), va=mostra)
    else:
        p.riga(_('Nome utente'), valore=utente, va=lambda: p.chiedi(
            _('Nome utente'), _('Nome utente'), utente, lambda n: salva(n, chi.get('password') or genera_parola()),
            lambda n: None if n else _('Scrivi un nome utente.')))
        vista = p.riga(_('Password'), valore='••••' if chi.get('password') else _('Non impostata'), va=lambda: p.scegli(
            _('Password'), [(_('Mostra password'), 'mostra'), (_('Cambia password'), 'cambia'), (_('Genera password'), 'genera')], None,
            lambda v: {'mostra': lambda: vista.dentro.valore.set_text(chi.get('password') or _('Non impostata')), 'cambia': scrivi,
                       'genera': nuova}[v]()))

    def scrivi():
        parola = campo('', password=True)

        def fatto():
            if len(parola.get_text()) < 8:
                return di.errore(_('Servono almeno 8 caratteri.'))
            salva(utente, parola.get_text())
        di = p.dialogo(_('Cambia password'), _('È diversa da quella del computer: la usa solo chi si collega.'),
                       campi((_('Nuova password'), parola)), [(_('Annulla'), None, ''), (_('Cambia'), fatto, 'primario')], 420, fuoco=parola)

    def nuova():
        parola = genera_parola()
        mostra = campo(parola)
        mostra.set_editable(False)
        p.dialogo(_('Generare una nuova password?'), _('Chi si collega ora dovrà usare quella nuova.'),
                  campi((_('Password'), mostra)), [(_('Annulla'), None, ''), (_('Genera password'), lambda: salva(utente, parola), 'primario')], 420)

    def verifica(scritta):
        a_capo = '\n'.join(scritta[i:i + 48].strip(':') for i in range(0, len(scritta), 48))
        p.dialogo(_('Impronta di cifratura'), _('L’impronta mostrata sul computer che si collega deve essere identica.') if scritta
                  else _('Il certificato si crea quando accendi l’accesso.'),
                  [testo(a_capo, _('dato'), selectable=True, wrap=True)] if scritta else [])
    p.pulsanti((_('Genera nuova password…'), nuova), (_('Verifica impronta'), lambda: in_fondo(impronta, verifica)))


# Informazioni ---------------------------------------------------------------------

def _riga_di(file, chiave):
    try:
        for r in open(file, encoding='utf-8'):
            if r.startswith(chiave):
                return r.split(':', 1)[1].strip()
    except OSError:
        pass
    return ''


def _fatti(_):
    h = HOST.leggi()
    dischi = 0
    for d in Path('/sys/block').iterdir():
        if not re.match(r'loop|zram|ram|sr|dm-|md', d.name) and (d / 'removable').read_text().strip() == '0':
            dischi += int((d / 'size').read_text()) * 512
    schede = [re.sub(r'.*\[([^\[\]]+)\]$', r'\1', re.sub(r' \(rev .*', '', r.split(': ', 1)[1])) for r in
              esegui(['lspci']).splitlines() if re.search(r'VGA|3D controller|Display controller', r)]
    processore = re.sub(r'\((R|TM)\)|\s+\d+-Core Processor|\s+CPU.*', '', _riga_di('/proc/cpuinfo', 'model name'))
    nuclei = _riga_di('/proc/cpuinfo', 'cpu cores')
    modello = ' '.join(dict.fromkeys(filter(None, (h.get('HardwareVendor'), h.get('HardwareModel')))))
    return {'nome': h.get('PrettyHostname') or h.get('Hostname', socket.gethostname()), 'modello': modello,
            'processore': processore, 'nuclei': nuclei, 'schede': schede,
            'memoria': f"{math.ceil(int(_riga_di('/proc/meminfo', 'MemTotal').split()[0]) / 2 ** 21) * 2} GB",
            'dischi': GLib.format_size(dischi), 'sistema': h.get('OperatingSystemPrettyName', ''),
            'firmware': h.get('FirmwareVersion', ''), 'kernel': f"{h.get('KernelName', 'Linux')} {h.get('KernelRelease', '')}",
            'gnome': (re.search(r'[\d.]+', esegui(['gnome-shell', '--version'])) or ['?'])[0]}


@pagina('about', _('Informazioni'), 'system', dati=_fatti, ascolta=[(HOST, HOST.percorso)],
        cerca=_('Nome del dispositivo|Sistema operativo|Processore|Memoria|Capacità disco|Dettagli del sistema|Aggiornamenti'
              '##versione hardware'))
def informazioni(p, d):
    p.riga(_('Nome del dispositivo'), valore=d['nome'], va=lambda: rinomina(p, d['nome']))
    p.gruppo(_('Sistema'))
    p.riga(_('Sistema operativo'), valore=d['sistema'])
    p.riga(_('Desktop'), _('Basato su GNOME {}').format(d['gnome']), valore='Desktop Frentani')
    p.riga(_('Modello hardware'), valore=d['modello'])
    p.riga(_('Processore'), valore=d['processore'])
    p.riga(_('Memoria'), valore=d['memoria'])
    p.riga(_('Capacità disco'), valore=d['dischi'])
    p.riga(_('Dettagli del sistema'), va=lambda: p.finestra.vai('about-details'))
    if shutil.which('update-manager'):
        p.pulsanti((_('Aggiornamenti'), lambda: apri(['update-manager'])))


def rinomina(p, nome):
    """Il nome bello come è scritto, quello di rete come lo accetta la rete."""
    def fai(n):
        rete = re.sub(r'-+', '-', re.sub(r'[^A-Za-z0-9-]', '-', nome_piano(n))).strip('-')[:63]
        HOST.manda('SetPrettyHostname', '(sb)', n if n != rete else '', True, sbaglio=p.avvisa,
                   dopo=lambda *_: HOST.manda('SetStaticHostname', '(sb)', rete, True, dopo=lambda *_: p.aggiorna(50),
                                              sbaglio=p.avvisa))
    p.chiedi(_('Nome del dispositivo'), _('Nome'), nome, fai,
             lambda n: None if re.search(r'[A-Za-z0-9]', nome_piano(n)) else _('Scrivi almeno una lettera o un numero.'),
             _('Con questo nome ti vedono gli altri dispositivi, in rete e via Bluetooth.'), _('Rinomina'))


def nome_piano(n):
    import unicodedata
    return unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode()


@pagina('about-details', _('Dettagli del sistema'), 'about', dati=_fatti, cerca=_('Scheda grafica|Versione firmware|Versione del kernel'))
def dettagli(p, d):
    gruppi = [(_('Informazioni hardware'), [
        (_('Modello'), d['modello']), (_('Memoria'), d['memoria']),
        (_('Processore'), d['processore'] + (f", {d['nuclei']} core" if d['nuclei'] else '')),
        *((_('Scheda grafica'), s) for s in d['schede']), (_('Capacità disco'), d['dischi'])]),
        (_('Informazioni software'), [
            (_('Versione firmware'), d['firmware']), (_('Nome del sistema operativo'), d['sistema']),
            (_('Tipo di sistema operativo'), '64 bit' if os.uname().machine.endswith('64') else '32 bit'),
            (_('Versione di GNOME'), d['gnome']),
            (_('Sistema grafico'), _('Wayland') if 'Wayland' in type(p.get_display()).__name__ else 'X11'),
            (_('Versione del kernel'), d['kernel'])])]
    for titolo, righe in gruppi:
        p.gruppo(titolo)
        for nome, valore in righe:
            if valore:
                p.riga(nome, valore=valore)

    def copia():
        p.get_clipboard().set('\n\n'.join(f'{t}\n' + '\n'.join(f'- {n}: {v}' for n, v in r if v) for t, r in gruppi))
        p.finestra.avvisa(_('Dettagli copiati'))
    p.pulsanti((_('Copia'), copia))
