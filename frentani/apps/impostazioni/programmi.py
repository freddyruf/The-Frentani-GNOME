"""Applicazioni, notifiche e ricerca."""
import re
import shutil
from pathlib import Path
from urllib.parse import unquote, urlparse

from gi.repository import Gdk, Gio, GLib, Gtk

from comune import Levetta, chiavi, in_fondo, scatola, svuota, tasto, testo

from .logica import piano, sposta
from .pagine import PERMESSI, _permesso
from .tastiera import tasti
from .pezzi import Chiave, apri_gnome, esegui, pagina, riga_dialogo
from testi import _

CASA = Path.home()
PREDEFINITE = [(_('Web'), ('x-scheme-handler/http', 'x-scheme-handler/https', 'text/html', 'application/xhtml+xml'), ()),
               (_('Posta'), ('x-scheme-handler/mailto',), ()), (_('Calendario'), ('text/calendar',), ()),
               (_('Musica'), ('audio/mpeg', 'audio/x-vorbis+ogg'), ('audio/',)),
               (_('Video'), ('video/mp4', 'video/x-ogm+ogg'), ('video/',)), (_('Foto'), ('image/jpeg', 'image/png'), ('image/',))]


def misura(byte):
    return GLib.format_size(byte)


def app_visibili():
    return sorted((a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()),
                  key=lambda a: a.get_display_name().lower())


def tipo_app(a):
    """('flatpak'|'snap'|'', nome)."""
    if a.get_string('X-Flatpak'):
        return 'flatpak', a.get_string('X-Flatpak')
    if a.get_string('X-SnapInstanceName'):
        return 'snap', a.get_string('X-SnapInstanceName')
    return '', a.get_id().removesuffix('.desktop')


@pagina('applications', _('Applicazioni'), cerca=_('App predefinite|Web|Posta|Calendario|Musica|Video|Foto|'
                                              'CD, DVD, foto e altri supporti##programmi permessi browser'))
def applicazioni(p):
    elenco = scatola(True, 4)
    tutte = app_visibili()
    cartelle = Gio.AppInfo.get_default_for_type('inode/directory', False)

    def riga(a):
        p.riga(a.get_display_name(), _('Predefinita per le cartelle') if cartelle and a.equal(cartelle) else '',
               icona=a.get_icon(), va=lambda: p.finestra.vai('app', a.get_id()))

    def riempi(cerca=''):
        p.stato['cerca'] = cerca
        svuota(elenco)
        colonna, p.colonna = p.colonna, elenco
        for a in tutte:
            if piano(cerca) in piano(a.get_display_name()):
                riga(a)
        if not elenco.get_first_child():
            p.nota(_('Nessuna app con questo nome.'))
        p.colonna = colonna
    # In cima le prime del dock, come nel disegno; tutte le altre in fondo, con la ricerca.
    for ident in chiavi('org.gnome.shell').get_strv('favorite-apps')[:3]:
        for a in tutte:
            if a.get_id() == ident:
                riga(a)
    p.gruppo(_('Predefinite'))
    for nome, tipi, inizi in PREDEFINITE:
        adatte = {a.get_id(): a for a in Gio.AppInfo.get_all_for_type(tipi[0])}
        ora = Gio.AppInfo.get_default_for_type(tipi[0], False)

        def metti(ident, adatte=adatte, tipi=tipi, inizi=inizi):
            a = adatte[ident]
            sa_fare = a.get_supported_types() or []
            for t in dict.fromkeys([*tipi, *(t for t in sa_fare if t.startswith(inizi or ('\0',)))]):
                if t in tipi[:1] or t in sa_fare:
                    a.set_as_default_for_type(t)
            p.ridisegna()
        p.scelta(nome, [(a.get_display_name(), i) for i, a in adatte.items()], attuale=ora and ora.get_id(), cambia=metti,
                 altro=lambda v: _('Nessuna'), attiva=bool(adatte))
    p.gruppo(_('Supporti rimovibili'))
    p.riga(_('CD, DVD, foto e altri supporti'), va=lambda: p.finestra.vai('supporti'))
    p.gruppo(_('Installate'))
    c = p.casella(_('Cerca un’app'), riempi, p.stato.get('cerca', ''))
    p.aggiungi(elenco)
    riempi(c.get_text())


SUPPORTI = [('CD audio', 'x-content/audio-cdda'), ('DVD video', 'x-content/video-dvd'),
            (_('Lettore musicale'), 'x-content/audio-player'), (_('Foto'), 'x-content/image-dcf'),
            (_('Software'), 'x-content/unix-software'), (_('Video Blu-ray'), 'x-content/video-bluray'),
            (_('Libri'), 'x-content/ebook-reader'), (_('CD di foto'), 'x-content/image-picturecd'),
            ('CD vuoto', 'x-content/blank-cd'), ('DVD vuoto', 'x-content/blank-dvd'),
            (_('Software per Windows'), 'x-content/win32-software')]


@pagina('supporti', _('Supporti rimovibili'), 'applications',
        cerca=_('Avvio dei supporti|CD audio|DVD video|Lettore musicale##chiavetta usb'))
def supporti(p):
    casa = chiavi('org.gnome.desktop.media-handling')
    p.levetta(_('Avvio dei supporti'), Chiave('org.gnome.desktop.media-handling', 'autorun-never', lambda v: not v,
                                           lambda v: not v),
              _('Avvia un’app o chiede cosa fare quando colleghi un supporto'))
    liste = {'avvia': 'autorun-x-content-start-app', 'niente': 'autorun-x-content-ignore',
             'cartella': 'autorun-x-content-open-folder'}
    righe = []
    for nome, tipo in SUPPORTI:
        app = Gio.AppInfo.get_default_for_type(tipo, False)
        voci = [(_('Chiedi cosa fare'), 'chiedi'), (_('Non fare nulla'), 'niente'), (_('Apri la cartella'), 'cartella')]
        if app:
            voci.append((_('Apri con {}').format(app.get_display_name()), 'avvia'))
        elif tipo.endswith('software'):
            voci.append((_('Avvia il programma'), 'avvia'))

        def metti(come, tipo=tipo):
            for c, chiave in liste.items():
                altri = [t for t in casa.get_strv(chiave) if t != tipo]
                casa.set_strv(chiave, altri + [tipo] if c == come else altri)
            p.aggiorna(20)
        ora = next((c for c, chiave in liste.items() if tipo in casa.get_strv(chiave)), 'chiedi')
        righe.append(p.scelta(nome, voci, attuale=ora, cambia=metti, altro=lambda v: _('Apri con l’app predefinita')))

    def attive(*_):
        for r in righe:
            r.set_sensitive(not casa.get_boolean('autorun-never'))
    p.lega(casa, 'changed::autorun-never', attive)
    attive()


# Una app --------------------------------------------------------------------------

STATICI = [(_('Rete'), 'shared', 'network', 'share'), (_('Audio e microfono'), 'sockets', 'pulseaudio', 'socket'),
           (_('Tutti i dispositivi'), 'devices', 'all', 'device'), (_('Stampa'), 'sockets', 'cups', 'socket')]
SPINE = [(_('Fotocamera'), 'camera'), (_('Microfono'), 'audio-record'), (_('Posizione'), 'location-observe'),
         (_('Cartella personale'), 'home'), (_('Dischi rimovibili'), 'removable-media'), (_('Rete'), 'network'), (_('Stampa'), 'cups')]


def _contesto(scritta):
    k = GLib.KeyFile()
    try:
        k.load_from_data(scritta, -1, GLib.KeyFileFlags.NONE)
        return {n: [v for v in k.get_string('Context', n).split(';') if v] for n in k.get_keys('Context')[0]}
    except GLib.Error:
        return {}


def permessi_flatpak(ident):
    """{(gruppo, nome): concesso} dal pacchetto, corretto da quello che ha deciso l'utente."""
    base = _contesto(esegui(['flatpak', 'info', '--show-permissions', ident]))
    mio = _contesto(esegui(['flatpak', 'override', '--user', '--show', ident]))
    esito = {}
    for _, gruppo, nome, _ in STATICI:
        if nome in base.get(gruppo, []) or any(v.lstrip('!') == nome for v in mio.get(gruppo, [])):
            esito[gruppo, nome] = '!' + nome not in mio.get(gruppo, []) and (
                nome in base.get(gruppo, []) or nome in mio.get(gruppo, []))
    file = [f for f in base.get('filesystems', []) + mio.get('filesystems', []) if not f.startswith('!')]
    return esito, file


def cartella_cache(tipo, nome, a):
    if tipo == 'flatpak':
        return CASA / '.var/app' / nome / 'cache'
    if tipo == 'snap':
        return CASA / 'snap' / nome / 'common/.cache'
    programma = Path(a.get_executable() or '').name
    for n in (nome, programma):
        c = Path(GLib.get_user_cache_dir()) / n
        if n and n not in ('.', '..') and c.is_dir() and not c.is_symlink():
            return c
    return None


def _peso(cartella):
    return sum(f.lstat().st_size for f in cartella.rglob('*') if f.is_file() or f.is_symlink()) if cartella else 0


def _app(ident):
    a = Gio.DesktopAppInfo.new(ident)
    if not a:
        return {'manca': _('Questa app non è più installata.')}
    tipo, nome = tipo_app(a)
    d = {'peso': None}
    try:
        d['cache'] = _peso(cartella_cache(tipo, nome, a))
    except OSError:
        d['cache'] = 0
    if tipo == 'flatpak':
        d['statici'], d['file'] = permessi_flatpak(nome)
        d['portali'] = {o: _permesso(t, o).get(nome) for t, o in (
            ('devices', 'camera'), ('devices', 'microphone'), ('location', 'location'), ('background', 'background'))}
        d['peso'] = int(re.sub(r'\D', '', esegui(['flatpak', 'info', '--show-size', nome])) or 0)
    elif tipo == 'snap':
        d['spine'] = {}
        for r in esegui(['snap', 'connections', nome]).splitlines()[1:]:
            pezzi = r.split()
            if len(pezzi) > 2 and pezzi[1].startswith(nome + ':'):
                d['spine'][pezzi[0]] = (pezzi[1], pezzi[2] != '-')
        d['peso'] = max((f.stat().st_size for f in Path('/var/lib/snapd/snaps').glob(f'{nome}_[0-9x]*.snap')), default=None)
    else:
        pacchetto = esegui(['dpkg', '-S', a.get_filename() or '']).split(':')[0]
        kb = esegui(['dpkg-query', '-W', '-f=${Installed-Size}', pacchetto]) if pacchetto else ''
        d['peso'] = int(kb) * 1024 if kb.isdigit() else None
    return d


AVVIO = Path(GLib.get_user_config_dir()) / 'autostart'


def all_avvio(a):
    file = AVVIO / a.get_id()
    if not file.exists():
        file = next((f for d in GLib.get_system_config_dirs() if (f := Path(d, 'autostart', a.get_id())).exists()), None)
    if not file:
        return False
    k = GLib.KeyFile()
    try:
        k.load_from_file(str(file), GLib.KeyFileFlags.NONE)
    except GLib.Error:
        return False

    def vero(nome, se_manca):
        try:
            return k.get_boolean('Desktop Entry', nome)
        except GLib.Error:
            return se_manca
    return not vero('Hidden', False) and vero('X-GNOME-Autostart-enabled', True)


def metti_avvio(a, si):
    AVVIO.mkdir(parents=True, exist_ok=True)
    mio = AVVIO / a.get_id()
    if si:
        k = GLib.KeyFile()
        k.load_from_file(a.get_filename(), GLib.KeyFileFlags.KEEP_COMMENTS | GLib.KeyFileFlags.KEEP_TRANSLATIONS)
        k.set_boolean('Desktop Entry', 'X-GNOME-Autostart-enabled', True)
        k.save_to_file(str(mio))
    elif mio.exists() and not any(Path(d, 'autostart', a.get_id()).exists() for d in GLib.get_system_config_dirs()):
        mio.unlink()
    else:
        mio.write_text(f'[Desktop Entry]\nType=Application\nName={a.get_name()}\nHidden=true\n')


@pagina('app', _('Applicazione'), 'applications', di_chi=True, dati=_app)
def una_app(p, d):
    a = Gio.DesktopAppInfo.new(p.argomento)
    tipo, nome = tipo_app(a)
    p.finestra.titolo.set_text(a.get_display_name())
    schemi = {'flatpak': f'appstream://{nome}', 'snap': f'snap://{nome}'}
    uri = schemi.get(tipo)
    fila = [(_('Apri'), lambda: a.launch([], p.get_display().get_app_launch_context()), 'primario')]
    if uri and Gio.AppInfo.get_default_for_uri_scheme(uri.split(':')[0]):
        fila.append((_('Dettagli in Software'), lambda: Gtk.UriLauncher(uri=uri).launch(p.finestra)))
    p.pulsanti(*fila)
    p.gruppo(_('Permessi'))
    if notifiche_c_e():
        n = chiavi_notifiche(a)
        p.levetta(_('Notifiche'), accesa=n.get_boolean('enable'), cambia=lambda v: (registra_notifiche(a), n.set_boolean('enable', v)))
    fornitore = next((f for f in fornitori() if f['app'] == a.get_id()), None)
    if fornitore:
        p.levetta(_('Ricerca nelle Attività'), accesa=fornitore_acceso(fornitore), cambia=lambda v: accendi_fornitore(fornitore, v))

    def esito(e):
        p.avvisa('' if e[0] else e[1])
    if tipo == 'flatpak':
        for scritta, tabella, oggetto, si, no in (
                (_('Fotocamera'), 'devices', 'camera', ['yes'], ['no']), (_('Microfono'), 'devices', 'microphone', ['yes'], ['no']),
                (_('Posizione'), 'location', 'location', ['EXACT', '0'], ['NONE', '0']),
                (_('Esecuzione in background'), 'background', 'background', ['yes'], ['no'])):
            stato = d['portali'][oggetto]
            if stato is not None:
                p.levetta(scritta, accesa=stato, cambia=lambda v, t=tabella, o=oggetto, si=si, no=no: PERMESSI.manda(
                    'SetPermission', '(sbssas)', t, True, o, nome, si if v else no, sbaglio=p.avvisa))
        for scritta, gruppo, cosa, parola in STATICI:
            if (gruppo, cosa) in d['statici']:
                def cambia(v, cosa=cosa, parola=parola):
                    verbo = parola if v else {'share': 'unshare', 'socket': 'nosocket', 'device': 'nodevice'}[parola]
                    in_fondo(lambda: esegui(['flatpak', 'override', '--user', f'--{verbo}={cosa}', nome], vero_errore=True), esito)
                p.levetta(scritta, accesa=d['statici'][gruppo, cosa], cambia=cambia, sotto=_('Vale dal prossimo avvio dell’app'))
        file = {'host': _('Tutto il computer'), 'home': _('Cartella personale')}
        p.riga(_('Accesso ai file'), valore=', '.join(dict.fromkeys(
            file.get(f.split(':')[0], f) for f in d['file'])) or _('Solo quelli che scegli'))
    elif tipo == 'snap':
        for scritta, interfaccia in SPINE:
            if interfaccia in d['spine']:
                spina, accesa = d['spine'][interfaccia]
                p.levetta(scritta, accesa=accesa, cambia=lambda v, spina=spina: in_fondo(
                    lambda: esegui(['snap', 'connect' if v else 'disconnect', spina], secondi=120, vero_errore=True), esito))
    else:
        p.riga(_('Accesso al sistema'), _('Questa app non è isolata: può accedere a tutto'), valore=_('Completo'))
    globali = Chiave('org.gnome.settings-daemon.global-shortcuts', 'applications')
    if globali.c_e and nome in globali.valore:
        elenco = scorciatoie_di(nome)
        p.riga(_('Scorciatoie globali'), valore=str(len(elenco)), va=lambda: p.dialogo(
            _('Scorciatoie globali'), _('Funzionano anche quando l’app non è in primo piano.'),
            [riga_dialogo(n, '', testo(t, 'valore-riga')) for n, t in elenco],
            [(_('Modifica in GNOME…'), lambda: apri_gnome(p, 'applications', nome), ''), (_('Chiudi'), None, 'primario')], 480))
    tipi = a.get_supported_types() or []
    if tipi:
        p.gruppo(_('Predefinita per'))
        p.riga(_('Tipi di file e collegamenti'), valore=str(len(tipi)), va=lambda: tipi_di_file(p, a, tipi))
    p.gruppo(_('Spazio'))
    if d['peso']:
        p.riga(_('Applicazione'), valore=misura(d['peso']), mono=True)
    cache = cartella_cache(tipo, nome, a)

    def cancella():
        def via():
            for f in cache.iterdir():
                if f.is_dir() and not f.is_symlink():
                    shutil.rmtree(f, ignore_errors=True)
                else:
                    f.unlink(missing_ok=True)
        in_fondo(via, lambda _: p.aggiorna(20))
    p.riga(_('Dati e cache'), fine=[testo(misura(d['cache']), 'valore-riga', _('dato')), tasto(
        _('Cancella cache'), None, lambda: p.conferma(
            _('Cancellare la cache?'), _('I file temporanei verranno eliminati. Impostazioni e account restano. Meglio chiudere prima {}.').format(a.get_display_name()), _('Cancella {}').format(misura(d['cache'])), cancella),
        'tasto-frentani', valign=Gtk.Align.CENTER, sensitive=bool(d['cache']))])
    p.levetta(_('Avvio automatico'), accesa=all_avvio(a), sotto=_('Si apre quando accedi'), cambia=lambda v: metti_avvio(a, v))


def scorciatoie_di(nome):
    """[(descrizione, tasti)]. Si leggono e basta: per cambiarle serve il portale di GNOME, che le ridà all'app."""
    k = Chiave('org.gnome.settings-daemon.global-shortcuts.application', 'shortcuts',
               percorso=f'/org/gnome/settings-daemon/global-shortcuts/{nome}/')
    return [(v.get('description') or ident, ', '.join(tasti(t) for t in v.get('shortcuts', ())) or _('Nessuna'))
            for ident, v in (k.valore if k.c_e else ())]


def tipi_di_file(p, a, tipi):
    corpo = []
    for t in tipi:
        ora = Gio.AppInfo.get_default_for_type(t, False)
        nome = _('Collegamenti ') + t.split('/')[1] if t.startswith('x-scheme-handler/') else Gio.content_type_get_description(t)

        def cambia(v, t=t):
            if v:
                a.set_as_default_for_type(t)
            else:
                Gio.AppInfo.reset_type_associations(t)
                dopo = Gio.AppInfo.get_default_for_type(t, False)
                if dopo and dopo.equal(a):
                    altra = next((x for x in Gio.AppInfo.get_all_for_type(t) if not x.equal(a)), None)
                    altra.set_as_default_for_type(t) if altra else a.remove_supports_type(t)
        corpo.append(riga_dialogo(nome[:1].upper() + nome[1:], t, Levetta(bool(ora and ora.equal(a)), cambia, nome)))
    p.dialogo(_('Tipi di file e collegamenti'), '', corpo, [(_('Chiudi'), None, 'primario')], 480)


# Notifiche --------------------------------------------------------------------------

NOTIFICHE = 'org.gnome.desktop.notifications'


def notifiche_c_e():
    return chiavi(NOTIFICHE) is not None


def nome_notifiche(ident):
    return re.sub(r'[^a-z0-9]', '-', ident.removesuffix('.desktop').lower())


def chiavi_notifiche(a):
    return Gio.Settings.new_with_path(NOTIFICHE + '.application',
                                      f'/org/gnome/desktop/notifications/application/{nome_notifiche(a.get_id())}/')


def registra_notifiche(a):
    """Come gnome-control-center: senza questi due la Shell non leggerebbe le chiavi dell'app."""
    casa, nome = chiavi(NOTIFICHE), nome_notifiche(a.get_id())
    if nome not in casa.get_strv('application-children'):
        casa.set_strv('application-children', [*casa.get_strv('application-children'), nome])
    chiavi_notifiche(a).set_string('application-id', a.get_id())


@pagina('notifications', _('Notifiche'), cerca=_('Non disturbare|Notifiche sul blocco schermo##avvisi banner'))
def notifiche(p):
    casa = chiavi(NOTIFICHE)
    p.levetta(_('Non disturbare'), Chiave(NOTIFICHE, 'show-banners', lambda v: not v, lambda v: not v))
    p.levetta(_('Notifiche sul blocco schermo'), Chiave(NOTIFICHE, 'show-in-lock-screen'))
    p.gruppo(_('Applicazioni'))
    note = set(casa.get_strv('application-children'))
    p.lega(casa, 'changed::application-children', lambda *_: p.aggiorna())
    for a in app_visibili():
        if nome_notifiche(a.get_id()) in note or a.get_boolean('X-GNOME-UsesNotifications'):
            r = p.riga(a.get_display_name(), valore=' ', icona=a.get_icon(),
                       va=lambda a=a: p.finestra.vai('notifiche-app', a.get_id()))
            k = chiavi_notifiche(a)

            def scrivi(*__, r=r, k=k):
                r.dentro.valore.set_text(_('Attive') if k.get_boolean('enable') else _('Disattivate'))
            p.lega(k, 'changed::enable', scrivi)
            scrivi()


@pagina('notifiche-app', _('Notifiche'), 'notifications', di_chi=True)
def notifiche_app(p):
    a = Gio.DesktopAppInfo.new(p.argomento)
    k = chiavi_notifiche(a)
    p.finestra.titolo.set_text(a.get_display_name())
    righe = []

    def leva(nome, sotto, chiave):
        r = p.levetta(nome, accesa=k.get_boolean(chiave), sotto=sotto,
                      cambia=lambda v: (registra_notifiche(a), k.set_boolean(chiave, v)))
        p.lega(k, f'changed::{chiave}', lambda *_: r.levetta.metti(k.get_boolean(chiave)))
        righe.append(r)
    leva(_('Notifiche'), _('Mostra nell’elenco delle notifiche'), 'enable')
    leva(_('Suono'), _('Permetti all’app di emettere un suono'), 'enable-sound-alerts')
    p.gruppo(_('Banner'))
    leva(_('Mostra banner'), _('Le notifiche compaiono sopra le app'), 'show-banners')
    leva(_('Mostra contenuto'), _('Il banner include i dettagli del messaggio'), 'force-expanded')
    p.gruppo(_('Schermata di blocco'))
    leva(_('Mostra banner nel blocco'), _('Le notifiche compaiono a schermo bloccato'), 'show-in-lock-screen')
    leva(_('Mostra contenuto nel blocco'), _('I dettagli si leggono anche a schermo bloccato'), 'details-in-lock-screen')

    def attive(*_):
        for r in righe[1:]:
            r.set_sensitive(k.get_boolean('enable'))
    p.lega(k, 'changed::enable', attive)
    attive()


# Cerca ---------------------------------------------------------------------------------

RICERCA = 'org.gnome.desktop.search-providers'
INDICE = 'org.freedesktop.Tracker3.Miner.Files'


def fornitori():
    """Le app che rispondono ad Attività, nell'ordine scelto."""
    trovati = {}
    for casa in (GLib.get_user_data_dir(), *GLib.get_system_data_dirs()):
        for file in sorted(Path(casa, 'gnome-shell/search-providers').glob('*.ini')):
            k = GLib.KeyFile()
            try:
                k.load_from_file(str(file), GLib.KeyFileFlags.NONE)
                app = k.get_string('Shell Search Provider', 'DesktopId')
            except GLib.Error:
                continue
            try:
                spento = k.get_boolean('Shell Search Provider', 'DefaultDisabled')
            except GLib.Error:
                spento = False
            info = Gio.DesktopAppInfo.new(app)
            if info and app not in trovati:
                trovati[app] = {'app': app, 'nome': info.get_display_name(), 'icona': info.get_icon(), 'spento': spento}
    ordine = chiavi(RICERCA).get_strv('sort-order')
    return sorted(trovati.values(), key=lambda f: (
        ordine.index(f['app']) if f['app'] in ordine else len(ordine), f['nome'].lower()))


def fornitore_acceso(f):
    casa = chiavi(RICERCA)
    return f['app'] in casa.get_strv('enabled') if f['spento'] else f['app'] not in casa.get_strv('disabled')


def accendi_fornitore(f, si):
    casa = chiavi(RICERCA)
    for chiave, dentro in (('enabled', si and f['spento']), ('disabled', not si and not f['spento'])):
        altri = [a for a in casa.get_strv(chiave) if a != f['app']]
        casa.set_strv(chiave, altri + [f['app']] if dentro else altri)


@pagina('search', _('Cerca'), cerca=_('Ricerca nelle app|Risultati da|Posizioni da cercare…|Riordina##indicizzazione'))
def cerca_(p):
    tutte = contraria_ricerca()
    p.levetta(_('Ricerca nelle app'), tutte)
    p.gruppo(_('Risultati da'))
    righe = []
    for f in fornitori():
        r = p.levetta(f['nome'], accesa=fornitore_acceso(f), icona=f['icona'], cambia=lambda v, f=f: accendi_fornitore(f, v))
        for chiave in ('enabled', 'disabled'):
            p.lega(tutte.casa, f'changed::{chiave}', lambda *_, r=r, f=f: r.levetta.metti(fornitore_acceso(f)))
        righe.append(r)
    p.segui(tutte, lambda: [r.set_sensitive(tutte.valore) for r in righe])
    p.pulsanti(*([(_('Posizioni da cercare…'), lambda: p.finestra.vai('search-locations'))] if chiavi(INDICE) else []),
               (_('Riordina'), lambda: p.finestra.vai('search-order')))


def contraria_ricerca():
    return Chiave(RICERCA, 'disable-external', lambda v: not v, lambda v: not v)


@pagina('search-order', _('Ordine dei risultati'), 'search')
def ordine(p):
    p.nota(_('I risultati compaiono in quest’ordine quando cerchi da Attività.'))
    elenco, casa = fornitori(), chiavi(RICERCA)
    ids = [f['app'] for f in elenco]
    p.lega(casa, 'changed::sort-order', lambda *_: p.ridisegna())
    for n, f in enumerate(elenco):
        def muovi(di, app=f['app']):
            casa.set_strv('sort-order', sposta(ids, app, di))
        r = p.riga(f['nome'], icona=f['icona'], fine=[
            tasto('↑', None, lambda m=muovi: m(-1), 'tasto-frentani', 'quadrato', sensitive=n > 0,
                  suggerimento=_('Sposta su {}').format(f['nome']), valign=Gtk.Align.CENTER),
            tasto('↓', None, lambda m=muovi: m(1), 'tasto-frentani', 'quadrato', sensitive=n < len(ids) - 1,
                  suggerimento=_('Sposta giù {}').format(f['nome']), valign=Gtk.Align.CENTER)])
        # Anche trascinando una riga sull'altra.
        presa = Gtk.DragSource()
        presa.connect('prepare', lambda s, x, y, app=f['app']: Gdk.ContentProvider.new_for_value(app))
        r.add_controller(presa)
        lascia = Gtk.DropTarget.new(str, Gdk.DragAction.COPY)
        lascia.connect('drop', lambda t, app, x, y, n=n: app in ids and (
            casa.set_strv('sort-order', sposta(ids, app, n - ids.index(app))), True)[1])
        r.add_controller(lascia)


CARTELLE = [(_('Documenti'), '&DOCUMENTS'), (_('Immagini'), '&PICTURES'), (_('Musica'), '&MUSIC'), (_('Scaricati'), '&DOWNLOAD'),
            (_('Video'), '&VIDEOS')]


@pagina('search-locations', _('Posizioni di ricerca'), 'search', cerca=_('Cartella personale|Aggiungi posizione…'),
        c_e=lambda: chiavi(INDICE) is not None)
def posizioni(p):
    p.nota(_('Cartelle in cui cercano le app di sistema, come File.'))
    chiave = Chiave(INDICE, 'index-recursive-directories')
    p.lega(chiave.casa, f'changed::{chiave.nome}', lambda *__: p.ridisegna())
    dentro = chiave.valore

    def leva(nome, valore, sotto='', coperta=False):
        p.levetta(nome, accesa=coperta or valore in dentro, sotto=_('Compresa nella cartella personale') if coperta else sotto,
                  attiva=not coperta, cambia=lambda v: chiave.metti([d for d in dentro if d != valore] + ([valore] if v else [])))
    tutto = '$HOME' in dentro
    p.gruppo(_('Posizioni predefinite'))
    leva(_('Cartella personale'), '$HOME')
    for nome, valore in CARTELLE:
        leva(nome, valore, coperta=tutto)
    segnalibri = []
    try:
        for r in (Path(GLib.get_user_config_dir()) / 'gtk-3.0/bookmarks').read_text().splitlines():
            uri, __, nome = r.partition(' ')
            if uri.startswith('file://'):
                via = unquote(urlparse(uri).path)
                segnalibri.append((nome or Path(via).name, via))
    except OSError:
        pass
    if segnalibri:
        p.gruppo(_('Segnalibri'))
        for nome, via in segnalibri:
            leva(nome, via, via, tutto and Path(via).is_relative_to(CASA))
    mie = [d for d in dentro if d.startswith('/') and d not in [v for __, v in segnalibri]]
    p.gruppo(_('Posizioni personalizzate'))
    for via in mie:
        p.riga(Path(via).name or via, via, tasto(_('Rimuovi'), None, lambda via=via: chiave.metti(
            [d for d in dentro if d != via]), 'tasto-frentani', valign=Gtk.Align.CENTER))

    def aggiungi():
        def scelta(d, esito):
            try:
                via = d.select_folder_finish(esito).get_path()
            except GLib.Error:
                return
            if via and via not in dentro:
                chiave.metti([*dentro, via])
        Gtk.FileDialog(title=_('Aggiungi posizione')).select_folder(p.finestra, None, scelta)
    p.riga(_('Aggiungi posizione…'), va=aggiungi)
