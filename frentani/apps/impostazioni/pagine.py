"""Le pagine che sono soprattutto chiavi di GNOME."""
import datetime
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

import aggancio_tema
from comune import campo, carattere, in_fondo, quanto, scatola, tasto, tendina, testo

from . import logica, voce
from .logica import durata
from .pezzi import ELENCO, Bus, Chiave, apri, campi, contraria, esegui, pagina
from testi import _, ngettext

IFACCIA = 'org.gnome.desktop.interface'
ENERGIA = 'org.gnome.settings-daemon.plugins.power'
ALIMENTA = Bus('org.freedesktop.UPower.PowerProfiles', '/org/freedesktop/UPower/PowerProfiles')
BATTERIA = Bus('org.freedesktop.UPower', '/org/freedesktop/UPower/devices/DisplayDevice', 'org.freedesktop.UPower.Device')
LOGIN = Bus('org.freedesktop.login1', '/org/freedesktop/login1', 'org.freedesktop.login1.Manager')
SENSORE = Bus('net.hadess.SensorProxy', '/net/hadess/SensorProxy')


def dopo(secondi):
    return _('Dopo {}').format(durata(secondi)) if secondi else _('Mai')


# Energia ------------------------------------------------------------------

def _energia(_):
    try:
        iberna = LOGIN.chiama('CanHibernate')[0] in ('yes', 'challenge')
    except GLib.Error:
        iberna = False
    p, b = ALIMENTA.leggi(), BATTERIA.leggi()
    return {'profilo': p.get('ActiveProfile'), 'profili': [v['Profile'] for v in p.get('Profiles', [])],
            'rallentato': p.get('PerformanceDegraded'), 'iberna': iberna, 'batteria': b if b.get('IsPresent') else None,
            'luce': SENSORE.leggi().get('HasAmbientLight', False)}


@pagina('power', _('Energia'), dati=_energia, ascolta=[(ALIMENTA, ALIMENTA.percorso), (BATTERIA, BATTERIA.percorso)],
        cerca=_('Prestazioni|Bilanciata|Risparmio energetico|Attenua lo schermo|Spegni lo schermo|Sospensione automatica|'
              'Il tasto di accensione|Percentuale batteria##corrente standby ibernazione'))
def energia(p, d):
    if b := d['batteria']:
        p.gruppo(_('Batteria'))
        carica, manca = b['State'] in (1, 4), b['TimeToFull'] or b['TimeToEmpty']
        stato = _('Carica completa') if b['State'] == 4 else (_('In carica') if carica else _('In uso')) + (
            f" · {durata(manca // 60 * 60)} {_('alla carica completa') if carica else 'rimasti'}" if manca else '')
        p.riga(f"{b['Percentage']:.0f} %", stato, valore=_('Salute {:.0f} %').format(b['Capacity']) if b.get('Capacity') else '')
    if d['profili']:
        p.gruppo(_('Modalità di alimentazione'))
        nomi = {'performance': _('Prestazioni'), 'balanced': _('Bilanciata'), 'power-saver': _('Risparmio energetico')}
        perche = {'lap-detected': _('Rallentate: il computer è sulle ginocchia'),
                  'high-operating-temperature': _('Rallentate: il computer è caldo')}.get(d['rallentato'], '')
        p.tondi([(n, perche if v == 'performance' else '', v) for v, n in nomi.items() if v in d['profili']],
                attuale=d['profilo'],
                cambia=lambda v: ALIMENTA.metti('ActiveProfile', 's', v, sbaglio=p.avvisa))
    p.gruppo(_('Risparmio'))
    p.levetta(_('Attenua lo schermo'), Chiave(ENERGIA, 'idle-dim'))
    if d['luce']:
        p.levetta(_('Luminosità automatica'), Chiave(ENERGIA, 'ambient-enabled'))
    p.scelta(_('Spegni lo schermo'), [(dopo(s), s) for s in (60, 120, 180, 300, 480, 600, 900, 0)],
             Chiave('org.gnome.desktop.session', 'idle-delay'), altro=dopo)
    for tipo, nome in [('ac', _('Sospensione automatica'))] + ([('battery', _('Sospensione con la batteria'))] if b else []):
        quando = Chiave(ENERGIA, f'sleep-inactive-{tipo}-type', lambda v: v != 'nothing',
                        lambda v: 'suspend' if v else 'nothing')
        p.levetta(nome, quando)
        riga = p.scelta(_('Sospendi') if tipo == 'ac' else _('Sospendi con la batteria'),
                        [(dopo(s), s) for s in (900, 1200, 1500, 1800, 2700, 3600, 4800, 5400, 6000, 7200)],
                        Chiave(ENERGIA, f'sleep-inactive-{tipo}-timeout'), altro=dopo)
        p.segui(quando, lambda r=riga, q=quando: r.set_visible(q.valore))
    p.scelta(_('Il tasto di accensione'),
             [(_('Sospende'), 'suspend'), *([(_('Iberna'), 'hibernate')] if d['iberna'] else []),
              (_('Chiede che cosa fare'), 'interactive'), (_('Non fa nulla'), 'nothing')],
             Chiave(ENERGIA, 'power-button-action'), altro=lambda v: _('Iberna') if v == 'hibernate' else v)
    if b:
        p.levetta(_('Risparmio con batteria bassa'), Chiave(ENERGIA, 'power-saver-profile-on-low-battery'))
    p.levetta(_('Percentuale batteria'), Chiave(IFACCIA, 'show-battery-percentage'), _('Solo sui portatili'), attiva=bool(b))


# Multitasking ---------------------------------------------------------------

@pagina('multitasking', _('Multitasking'),
        cerca=_('Angolo attivo|Bordi attivi|Riapri le finestre dopo l’accesso|Aree dinamiche|Numero fisso di aree|'
              'Numero di aree|Solo sullo schermo principale|Su tutti gli schermi|Includi app di tutte le aree|'
              'Solo area corrente##workspace alt tab desktop virtuali'))
def multitasking(p):
    p.levetta(_('Angolo attivo'), Chiave(IFACCIA, 'enable-hot-corners'), _('Apre Attività'))
    p.levetta(_('Bordi attivi'), Chiave('org.gnome.mutter', 'edge-tiling'), _('Affianca le finestre'))
    p.gruppo(_('Sistema'))
    p.levetta(_('Riapri le finestre dopo l’accesso'), Chiave('org.gnome.desktop.session', 'save-restore'),
              _('Ripristina le finestre aperte l’ultima volta'))
    p.gruppo(_('Aree di lavoro'))
    dinamiche = Chiave('org.gnome.mutter', 'dynamic-workspaces')
    p.tondi([(_('Aree dinamiche'), '', True), (_('Numero fisso di aree'), '', False)], dinamiche)
    quante = p.scelta(_('Numero di aree'), [(str(n), n) for n in (2, 3, 4, 6, 8, 10, 12)],
                      Chiave('org.gnome.desktop.wm.preferences', 'num-workspaces'))
    p.segui(dinamiche, lambda: quante.set_sensitive(not dinamiche.valore))
    p.tondi([(_('Solo sullo schermo principale'), '', True), (_('Su tutti gli schermi'), '', False)],
            Chiave('org.gnome.mutter', 'workspaces-only-on-primary'))
    p.gruppo(_('Cambio applicazione'))
    p.tondi([(_('Includi app di tutte le aree'), '', False), (_('Solo area corrente'), '', True)],
            Chiave('org.gnome.shell.app-switcher', 'current-workspace-only'))


# Ubuntu Desktop e dock ------------------------------------------------------

DING, DOCK = 'org.gnome.shell.extensions.ding', 'org.gnome.shell.extensions.dash-to-dock'
AFFIANCA = 'org.gnome.shell.extensions.tiling-assistant'
# Quello che il nostro dock usa finché non si sceglie altro (shell/…/docks.js).
DISEGNO = {'dash-max-icon-size': 48, 'dock-fixed': True, 'dock-position': 'BOTTOM', 'multi-monitor': False,
           'extend-height': False, 'show-trash': False, 'show-mounts': False, 'show-mounts-network': False,
           'show-mounts-only-mounted': True}


class ChiaveDock(Chiave):
    def __init__(self, nome, da=None, a=None):
        super().__init__(DOCK, nome, da, a)

    @property
    def valore(self):
        scelto = self.casa.get_user_value(self.nome)
        v = scelto.unpack() if scelto else DISEGNO[self.nome]
        return self.da(v) if self.da else v


def icone_del_dock(p, nome):
    p.scelta(nome, [(str(n), n) for n in (34, 48, 56, 64, 89)], ChiaveDock('dash-max-icon-size'))


@pagina('ubuntu', _('Ubuntu Desktop'),
        cerca=_('Dimensione delle icone sulla scrivania|Posizione delle nuove icone|Mostra la cartella personale|'
              'Nascondi automaticamente il dock|Modalità pannello|Dimensione icone del dock|Posizione del dock|'
              'Affiancamento avanzato|Popup di affiancamento|Gruppi di finestre##barra cestino dock'))
def ubuntu(p):
    if Chiave(DING, 'icon-size').c_e:
        p.gruppo(_('Icone sulla scrivania'))
        p.scelta(_('Dimensione'), [(_('Minuscole'), 'tiny'), (_('Piccole'), 'small'), (_('Normali'), 'standard'), (_('Grandi'), 'large')],
                 Chiave(DING, 'icon-size'))
        p.scelta(_('Posizione delle nuove icone'),
                 [(_('In alto a sinistra'), 'top-left'), (_('In alto a destra'), 'top-right'),
                  (_('In basso a sinistra'), 'bottom-left'), (_('In basso a destra'), 'bottom-right')],
                 Chiave(DING, 'start-corner'))
        p.levetta(_('Mostra la cartella personale'), Chiave(DING, 'show-home'))
        p.levetta(_('Mostra il cestino'), Chiave(DING, 'show-trash'))
        p.levetta(_('Mostra i dischi'), Chiave(DING, 'show-volumes'))
    if ChiaveDock('dock-fixed').c_e:
        p.gruppo(_('Dock'))
        p.levetta(_('Nascondi automaticamente il dock'), ChiaveDock('dock-fixed', lambda v: not v, lambda v: not v),
                  _('Si nasconde quando una finestra lo copre'))
        p.levetta(_('Modalità pannello'), ChiaveDock('extend-height'), _('Il dock si estende fino al bordo dello schermo'))
        icone_del_dock(p, _('Dimensione icone'))
        p.scelta(_('Mostra su'), [(_('Schermo principale'), False), (_('Tutti gli schermi'), True)], ChiaveDock('multi-monitor'))
        p.scelta(_('Posizione sullo schermo'), [('A sinistra', 'LEFT'), (_('In basso'), 'BOTTOM'), ('A destra', 'RIGHT')],
                 ChiaveDock('dock-position'), altro=lambda v: _('In basso'))
        p.riga(_('Configura il comportamento del dock'), va=lambda: p.finestra.vai('dock'))
    if Chiave(AFFIANCA, 'enable-tiling-popup').c_e:
        p.gruppo(_('Affiancamento avanzato'))
        shell = 'org.gnome.shell'
        nome = 'tiling-assistant@ubuntu.com'
        estensioni, spente = Chiave(shell, 'enabled-extensions'), Chiave(shell, 'disabled-extensions')

        def accendi(si):
            estensioni.metti([e for e in estensioni.valore if e != nome] + ([nome] if si else []))
            spente.metti([e for e in spente.valore if e != nome] + ([] if si else [nome]))
        riga = p.levetta(_('Affiancamento avanzato'), accesa=nome not in spente.valore, cambia=accendi)
        p.segui(spente, lambda: riga.levetta.metti(nome not in spente.valore))
        altre = [p.levetta(_('Popup di affiancamento'), Chiave(AFFIANCA, 'enable-tiling-popup'),
                           _('Propone le app aperte per riempire lo spazio rimasto')),
                 p.levetta(_('Gruppi di finestre'), contraria(AFFIANCA, 'disable-tile-groups'),
                           _('Le finestre affiancate tornano in primo piano insieme'))]
        p.segui(spente, lambda: [r.set_sensitive(nome not in spente.valore) for r in altre])


@pagina('dock', _('Comportamento del dock'), 'ubuntu',
        cerca=_('Mostra volumi e dispositivi|Includi volumi non montati|Includi volumi di rete|Mostra cestino nel dock'))
def dock(p):
    dischi = ChiaveDock('show-mounts')
    p.levetta(_('Mostra volumi e dispositivi'), dischi, _('Dischi, chiavette e unità collegate'))
    rete = p.levetta(_('Includi volumi di rete'), ChiaveDock('show-mounts-network'))
    staccati = p.levetta(_('Includi volumi non montati'), ChiaveDock('show-mounts-only-mounted', lambda v: not v, lambda v: not v))
    p.segui(dischi, lambda: [r.set_sensitive(dischi.valore) for r in (rete, staccati)])
    p.levetta(_('Mostra cestino'), ChiaveDock('show-trash'))


# Aspetto --------------------------------------------------------------------

SFONDO = 'org.gnome.desktop.background'
QUI = Path(__file__).resolve()
TEXTURE = next((f for f in (QUI.parents[2] / 'overlay/ui/frentani/immagini/sfondo.jpg',
                            QUI.parents[3] / 'Texture/Texture scrivania arancione.jpg') if f.exists()), None)
AGGIUNTI = Path(GLib.get_user_data_dir()) / 'backgrounds'
COLORI = [(_('Vermiglione'), 'red'), (_('Oltremare'), 'blue'), (_('Ocra'), 'yellow'), (_('Verde'), 'green'),
          (_('Terra di Siena'), 'brown'), (_('Ceruleo'), 'teal'), (_('Grigio'), 'slate')]


def sfondi():
    """[(chiaro, scuro, aggiunto dall'utente)]: prima i suoi, poi quelli di sistema."""
    trovati = [(f, f, True) for f in sorted(AGGIUNTI.glob('*'))
               if f.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp', '.jxl', '.avif')]
    for cartella in GLib.get_system_data_dirs():
        for elenco in sorted(Path(cartella, 'gnome-background-properties').glob('*.xml')):
            try:
                voci = ET.parse(elenco).getroot().iter('wallpaper')
            except (ET.ParseError, OSError):
                continue
            for v in voci:
                chiaro = Path((v.findtext('filename') or '').strip())
                scuro = Path((v.findtext('filename-dark') or '').strip() or chiaro)
                if v.get('deleted') != 'true' and chiaro.suffix not in ('', '.xml') and chiaro.exists():
                    trovati.append((chiaro, scuro if scuro.exists() else chiaro, False))
    unici = {}  # lo stesso file può comparire in più elenchi: vince la voce che ha anche la versione scura
    for voce in trovati:
        if voce[0] not in unici or unici[voce[0]][1] == voce[0]:
            unici[voce[0]] = voce
    return list(unici.values())


@pagina('background', _('Aspetto'), cerca=_('Chiaro|Scuro|Colore di accento|Applica i colori alle altre app|Sfondo|Aggiungi immagine…|Dock sempre visibile|'
                                       'Dimensione icone del dock##tema tonalità carta da parati wallpaper notte'))
def aspetto(p):
    p.gruppo(_('Stile'))
    p.tondi([(_('Chiaro'), '', False), (_('Scuro'), '', True)],
            Chiave(IFACCIA, 'color-scheme', lambda v: v == 'prefer-dark', lambda v: 'prefer-dark' if v else 'default'))
    p.scelta(_('Colore di accento'), COLORI, Chiave(IFACCIA, 'accent-color'),
             _('Lo usano le app che seguono il colore del sistema'),
             altro=lambda v: {'orange': _('Arancione'), 'pink': _('Rosa'), 'purple': _('Viola')}.get(v, v))
    config, dati = GLib.get_user_config_dir(), GLib.get_user_data_dir()

    def applica(v):
        try:
            if v:
                aggancio_tema.attacca(config, dati)
                aggancio_tema.metti_chiavi(config)
            else:
                aggancio_tema.stacca(config, dati)
                aggancio_tema.rimetti_chiavi(config)
        except OSError as e:
            p.avvisa(_('Non riesco a scrivere il tema: {}').format(e.strerror))
    p.levetta(_('Applica i colori alle altre app'), accesa=aggancio_tema.attaccato(config), cambia=applica,
              sotto=_('Vale per le app che apri da adesso. Con il contrasto elevato non agisce'))
    p.gruppo(_('Sfondo'))
    uri = Chiave(SFONDO, 'picture-uri')

    def metti(chiaro, scuro=None):
        uri.metti(chiaro.as_uri())
        Chiave(SFONDO, 'picture-uri-dark').metti((scuro or chiaro).as_uri())
        Chiave(SFONDO, 'picture-options').metti('zoom')
    if TEXTURE:
        p.tondi([(_('Texture arancione'), '', True)],
                Chiave(SFONDO, 'picture-uri', lambda v: v == TEXTURE.as_uri(), lambda _: TEXTURE.as_uri()))[0].tondo.clic = (
                    lambda: metti(TEXTURE))
    griglia = p.aggiungi(Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=13, row_spacing=13,
                                     max_children_per_line=9, margin_top=9, margin_bottom=9, halign=Gtk.Align.START))
    miniature = []

    def segna():
        for m in miniature:
            (m.add_css_class if m.file.as_uri() == uri.valore else m.remove_css_class)('scelta')

    def togli(f):
        def via():
            f.unlink(missing_ok=True)
            if uri.valore == f.as_uri() and TEXTURE:
                metti(TEXTURE)
            p.aggiorna(20)
        p.conferma(_('Rimuovere lo sfondo?'), _('«{}» verrà tolto dalle immagini aggiunte. L’originale resta dov’era.').format(f.name), _('Rimuovi'), via)

    def riempi(voci):
        if not p.viva:
            return
        for chiaro, scuro, mio in voci:
            foto = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True, width_request=120, height_request=68)
            m = tasto(None, None, lambda c=chiaro, s=scuro: metti(c, s), 'miniatura', suggerimento=chiaro.stem)
            m.set_child(foto)
            m.set_overflow(Gtk.Overflow.HIDDEN)
            m.file = chiaro
            miniature.append(m)
            sopra = Gtk.Overlay(child=m)
            if mio:
                sopra.add_overlay(tasto(None, 'user-trash-symbolic', lambda f=chiaro: togli(f), 'tasto-frentani',
                                        'quadrato', suggerimento=_('Rimuovi'), halign=Gtk.Align.END, valign=Gtk.Align.START,
                                        margin_top=4, margin_end=4))
            griglia.append(sopra)
            sopra.get_parent().set_focusable(False)
        segna()
        in_fondo(lambda: [(m, _piccola(m.file)) for m in miniature],
                 lambda pronte: [m.get_child().set_paintable(Gdk.Texture.new_for_pixbuf(t)) for m, t in pronte if t])
    p.segui(uri, segna)
    in_fondo(sfondi, riempi)

    def aggiungi():
        filtro = Gtk.FileFilter(name=_('Immagini'))
        filtro.add_pixbuf_formats()

        def scelta(d, esito):
            try:
                file = Path(d.open_finish(esito).get_path())
            except GLib.Error:
                return
            AGGIUNTI.mkdir(parents=True, exist_ok=True)
            copia = AGGIUNTI / f'{datetime.datetime.now():%Y-%m-%d-%H-%M-%S}-{file.name}'
            shutil.copyfile(file, copia)
            metti(copia)
            p.aggiorna(20)
        Gtk.FileDialog(title=_('Aggiungi immagine'), default_filter=filtro).open(p.finestra, None, scelta)
    p.riga(_('Aggiungi immagine…'), va=aggiungi)
    if ChiaveDock('dock-fixed').c_e:
        p.gruppo(_('Scrivania'))
        p.levetta(_('Dock sempre visibile'), ChiaveDock('dock-fixed'))
        icone_del_dock(p, _('Dimensione icone del dock'))


def _piccola(file):
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file), 120, 120, True)
    except GLib.Error:
        return None


# Mouse ----------------------------------------------------------------------

MOUSE, PAD = 'org.gnome.desktop.peripherals.mouse', 'org.gnome.desktop.peripherals.touchpad'


def ha_touchpad():
    posto = Gdk.Display.get_default().get_default_seat()
    return any(d.get_source() == Gdk.InputSource.TOUCHPAD for d in posto.get_devices(Gdk.SeatCapabilities.POINTER))


@pagina('mouse', _('Mouse e touchpad'),
        cerca=_('Pulsante principale|Velocità puntatore|Accelerazione del mouse|Scorrimento naturale|Touchpad|'
              'Tocca per fare clic|Disattiva mentre scrivi|Clic secondario|Metodo di scorrimento|Prova le impostazioni'
              '##mancino cursore rotella'))
def mouse(p):
    p.scelta(_('Pulsante principale'), [(_('Sinistro'), False), (_('Destro'), True)], Chiave(MOUSE, 'left-handed'))
    p.cursore(_('Velocità puntatore'), -1, 1, Chiave(MOUSE, 'speed'), passo=.1)
    p.levetta(_('Accelerazione del mouse'), Chiave(MOUSE, 'accel-profile', lambda v: v != 'flat',
                                                lambda v: 'default' if v else 'flat'))
    p.levetta(_('Scorrimento naturale'), Chiave(MOUSE, 'natural-scroll'), _('Il contenuto segue il verso delle dita'))
    p.gruppo(_('Touchpad'))
    if ha_touchpad() or p.stato.get('touchpad'):
        acceso = Chiave(PAD, 'send-events', lambda v: v != 'disabled', lambda v: 'enabled' if v else 'disabled')
        p.levetta(_('Touchpad'), acceso)
        due, bordo = Chiave(PAD, 'two-finger-scrolling-enabled'), Chiave(PAD, 'edge-scrolling-enabled')

        def scorri(come):
            due.metti(come == 'dita')
            bordo.metti(come == 'bordo')
        righe = [
            p.cursore(_('Velocità del touchpad'), -1, 1, Chiave(PAD, 'speed'), passo=.1),
            p.levetta(_('Tocca per fare clic'), Chiave(PAD, 'tap-to-click')),
            p.levetta(_('Scorrimento naturale del touchpad'), Chiave(PAD, 'natural-scroll')),
            p.levetta(_('Disattiva mentre scrivi'), Chiave(PAD, 'disable-while-typing')),
            p.scelta(_('Clic secondario'), [(_('Due dita'), 'fingers'), (_('Angolo in basso a destra'), 'areas')],
                     Chiave(PAD, 'click-method'), altro=lambda v: _('Predefinito')),
            p.scelta(_('Metodo di scorrimento'), [(_('Due dita'), 'dita'), (_('Bordo del touchpad'), 'bordo')],
                     attuale='bordo' if bordo.valore else 'dita', cambia=lambda v: (scorri(v), p.aggiorna(20)))]
        p.segui(acceso, lambda: [r.set_sensitive(acceso.valore) for r in righe if r])
    else:
        p.nota(_('Nessun touchpad collegato.'))
    p.pulsanti((_('Prova le impostazioni'), lambda: p.finestra.vai('mouse-test')))


@pagina('mouse-test', _('Prova mouse e touchpad'), 'mouse')
def prova_mouse(p):
    p.gruppo(_('Clic'))
    detto = testo(_('Fai clic qui'), 'secondario', xalign=.5)
    punto = scatola(halign=Gtk.Align.CENTER, valign=Gtk.Align.END, vexpand=True)
    punto.add_css_class('punto')
    bersaglio = p.aggiungi(scatola(True, 21, punto, detto))
    detto.set_vexpand(True)
    detto.set_valign(Gtk.Align.START)
    bersaglio.add_css_class('bersaglio')
    clic = Gtk.GestureClick(button=0)
    nomi = {1: _('Clic primario'), 2: _('Clic centrale'), 3: _('Clic secondario')}

    def premuto(g, volte, *__):
        n = g.get_current_button()
        detto.set_text(_('Doppio clic') if n == 1 and volte == 2 else _('Triplo clic') if n == 1 and volte > 2
                       else nomi.get(n, _('Pulsante {}').format(n)))
    clic.connect('pressed', premuto)
    bersaglio.add_controller(clic)
    p.gruppo(_('Scorrimento'))
    righe = scatola(True, 4, *(testo(f'{n}', 'dato', margin_start=13) for n in range(1, 41)))
    zona = p.aggiungi(Gtk.ScrolledWindow(child=righe, height_request=200, hscrollbar_policy=Gtk.PolicyType.NEVER))
    zona.add_css_class('bersaglio')


# Accessibilità ----------------------------------------------------------------

A11Y, APP11Y = 'org.gnome.desktop.a11y.interface', 'org.gnome.desktop.a11y.applications'
TASTI11Y, MOUSE11Y = 'org.gnome.desktop.a11y.keyboard', 'org.gnome.desktop.a11y.mouse'
LENTE = 'org.gnome.desktop.a11y.magnifier'
FINESTRE = 'org.gnome.desktop.wm.preferences'
PARTI = [(_('Vista'), 'seeing'), (_('Udito'), 'hearing'), (_('Digitazione'), 'typing'), (_('Puntamento'), 'pointing'), (_('Zoom'), 'zoom')]
PUNTATORI = [(_('Predefinita'), 24), (_('Media'), 32), (_('Grande'), 48), (_('Più grande'), 64), (_('Massima'), 96)]


def colori_puntatore():
    """Solo i temi installati; quello di adesso c'è sempre."""
    ora = Chiave(IFACCIA, 'cursor-theme').valore
    voci = [(n, t) for n, t in ((_('Nero'), 'Yaru'), (_('Nero semplice'), 'DMZ-Black'), (_('Bianco'), 'DMZ-White'), (_('Bianco sottile'), 'Adwaita'))
            if any(Path(d, 'icons', t, 'cursors').is_dir() for d in GLib.get_system_data_dirs())]
    return voci if ora in [t for _, t in voci] else [*voci, (ora, ora)]


def grande():
    return Chiave(IFACCIA, 'text-scaling-factor', lambda v: v > 1, lambda v: 1.25 if v else 1.0)


def fermo():
    return Chiave(A11Y, 'reduced-motion', lambda v: v == 'reduce', lambda v: 'reduce' if v else 'no-preference')


@pagina('universal-access', _('Accessibilità'),
        cerca=_('Testo grande|Contrasto elevato|Animazioni ridotte|Dimensione del puntatore|Lettore schermo|Ingrandimento|'
              'Avvisi visivi|Tastiera su schermo|Tasti permanenti, lenti, antirimbalzo|Tasti del mouse|'
              'Menu accessibilità nella barra##disabilità lente orca'))
def accessibilita(p):
    p.levetta(_('Testo grande'), grande())
    p.levetta(_('Contrasto elevato'), Chiave(A11Y, 'high-contrast'))
    p.levetta(_('Animazioni ridotte'), fermo())
    p.scelta(_('Dimensione del puntatore'), PUNTATORI, Chiave(IFACCIA, 'cursor-size'))
    p.levetta(_('Lettore schermo'), Chiave(APP11Y, 'screen-reader-enabled'))
    p.levetta(_('Ingrandimento'), Chiave(APP11Y, 'screen-magnifier-enabled'))
    p.levetta(_('Avvisi visivi'), Chiave(FINESTRE, 'visual-bell'))
    p.levetta(_('Tastiera su schermo'), Chiave(APP11Y, 'screen-keyboard-enabled'))
    p.levetta(_('Menu accessibilità nella barra'), Chiave('org.gnome.desktop.a11y', 'always-show-universal-access-status'))
    p.gruppo(_('Tutte le opzioni'))
    for (nome, dove), sotto in zip(PARTI, (
            _('Contrasto, testo, puntatore, lettore schermo'), _('Avvisi visivi, volume oltre il 100%'),
            _('Tasti permanenti, lenti, antirimbalzo'), _('Tasti del mouse, clic simulato'), _('Lente, mirino, colori'))):
        p.riga(nome, sotto, va=lambda dove=dove: p.finestra.vai(dove))


def _parti(p):
    p.linguette(PARTI, p.voce.nome, lambda dove: p.finestra.vai(dove, storia=False))


@pagina('seeing', _('Vista'), 'universal-access',
        cerca=_('Colore del puntatore|Mostra sempre le barre di scorrimento|Segni acceso/spento sulle levette|Tasti sonori|'
              'Impostazioni del lettore…'))
def vista(p):
    _parti(p)
    p.levetta(_('Contrasto elevato'), Chiave(A11Y, 'high-contrast'))
    p.levetta(_('Riduci le animazioni'), fermo())
    p.levetta(_('Mostra sempre le barre di scorrimento'), contraria(IFACCIA, 'overlay-scrolling'))
    p.levetta(_('Testo grande'), grande())
    p.levetta(_('Segni acceso/spento sulle levette'), Chiave(A11Y, 'show-status-shapes'))
    p.scelta(_('Dimensione del puntatore'), PUNTATORI, Chiave(IFACCIA, 'cursor-size'))
    p.scelta(_('Colore del puntatore'), colori_puntatore(), Chiave(IFACCIA, 'cursor-theme'))
    p.gruppo(_('Lettore schermo'))
    p.levetta(_('Lettore schermo (Orca)'), Chiave(APP11Y, 'screen-reader-enabled'), _('Attivazione rapida: Alt+Super+S'))
    p.levetta(_('Tasti sonori'), Chiave(TASTI11Y, 'togglekeys-enable'),
              _('Un suono quando attivi o disattivi Bloc Num e Bloc Maiusc'))
    if GLib.find_program_in_path('orca'):
        p.riga(_('Impostazioni del lettore…'), _('Voce, velocità, braille'), va=lambda: voce.lettore(p))


MONO = 'node.features.audio.mono'


def _mono(_=None):
    """None se WirePlumber non c'è o è troppo vecchio."""
    trovato = re.search(r'Value: (true|false)', esegui(['wpctl', 'settings', MONO]))
    return {'mono': trovato and trovato[1] == 'true'}


@pagina('hearing', _('Udito'), 'universal-access', dati=_mono, cerca=_('Sovramplificazione|Audio mono|Lampeggia la finestra|Lampeggia lo schermo'))
def udito(p, d):
    _parti(p)
    p.levetta(_('Sovramplificazione'), Chiave('org.gnome.desktop.sound', 'allow-volume-above-100-percent'),
              _('Volume oltre il 100 %, con possibile distorsione'))
    if d['mono'] is not None:
        p.levetta(_('Audio mono'), accesa=d['mono'], sotto=_('Destra e sinistra insieme, in tutte le uscite'), cambia=lambda v: in_fondo(
            lambda: esegui(['wpctl', 'settings', '--save', MONO, str(v).lower()], vero_errore=True), lambda e: None if e[0] else p.avvisa(e[1])))
    campana = Chiave(FINESTRE, 'visual-bell')
    p.levetta(_('Avvisi visivi'), campana, _('Lampeggia invece di suonare'))
    come = p.tondi([(_('Lampeggia la finestra'), '', 'frame-flash'), (_('Lampeggia lo schermo'), '', 'fullscreen-flash')],
                   Chiave(FINESTRE, 'visual-bell-type'))
    p.segui(campana, lambda: [r.set_sensitive(campana.valore) for r in come])

    def lampeggia():
        prima = campana.valore
        campana.metti(True)
        GLib.timeout_add(200, lambda: p.get_display().beep())
        GLib.timeout_add(1200, lambda: campana.metti(prima))
        p.dialogo(_('Avviso visivo'), _('È così che apparirà un avviso: ') + (
            _('lo schermo') if Chiave(FINESTRE, 'visual-bell-type').valore == 'fullscreen-flash' else _('la finestra')) + _(' lampeggia una volta.'))
    p.pulsanti((_('Prova il lampeggio'), lampeggia))


@pagina('typing', _('Digitazione'), 'universal-access',
        cerca=_('Ripetizione dei tasti|Lampeggio del cursore|Tasti permanenti|Tasti lenti|Antirimbalzo|Attiva da tastiera'))
def digitazione(p):
    _parti(p)
    base = 'org.gnome.desktop.peripherals.keyboard'
    p.levetta(_('Tastiera su schermo'), Chiave(APP11Y, 'screen-keyboard-enabled'))
    ripeti = Chiave(base, 'repeat')
    p.levetta(_('Ripetizione dei tasti'), ripeti)
    righe = [p.cursore(_('Ritardo'), 100, 1000, Chiave(base, 'delay', a=round), scritta=lambda v: f'{v:.0f} ms', passo=50),
             # Più veloce = intervallo più corto.
             p.cursore(_('Velocità'), 10, 110, Chiave(base, 'repeat-interval', lambda v: 120 - v, lambda v: round(120 - v)),
                       scritta=lambda v: _('{:.0f} al s').format(1000 / (120 - v)), passo=5)]
    p.segui(ripeti, lambda: [r.set_sensitive(ripeti.valore) for r in righe])
    p.levetta(_('Lampeggio del cursore'), Chiave(IFACCIA, 'cursor-blink'))
    p.riga(_('Prova qui'), fine=campo('', _('Scrivi per provare')))
    p.gruppo(_('Aiuti alla digitazione'))
    p.levetta(_('Tasti permanenti'), Chiave(TASTI11Y, 'stickykeys-enable'), _('Usa le combinazioni un tasto alla volta'))
    for nome, chiave, sotto in ((_('Tasti lenti'), 'slowkeys', _('Ritardo tra pressione e accettazione')),
                                (_('Antirimbalzo'), 'bouncekeys', _('Ignora le pressioni ripetute'))):
        acceso = Chiave(TASTI11Y, f'{chiave}-enable')
        p.levetta(nome, acceso, sotto)
        riga = p.cursore(_('Ritardo · {}').format(nome.lower()), 0, 900, Chiave(TASTI11Y, f'{chiave}-delay', a=round),
                         scritta=lambda v: f'{v:.0f} ms', passo=50)
        p.segui(acceso, lambda r=riga, a=acceso: r.set_visible(a.valore))
    p.levetta(_('Attiva da tastiera'), Chiave(TASTI11Y, 'enable'), _('Cinque volte Maiusc accende i tasti permanenti'))


@pagina('pointing', _('Puntamento e clic'), 'universal-access',
        cerca=_('Trova il puntatore|Focus al passaggio del mouse|Ritardo del doppio clic|Clic secondario simulato|'
              'Clic al passaggio|Soglia di movimento'))
def puntamento(p):
    _parti(p)
    p.levetta(_('Tasti del mouse'), Chiave(TASTI11Y, 'mousekeys-enable'), _('Muovi il puntatore col tastierino numerico'))
    p.levetta(_('Trova il puntatore'), Chiave(IFACCIA, 'locate-pointer'), _('Premi Ctrl per evidenziarlo'))
    p.levetta(_('Focus al passaggio del mouse'), Chiave(FINESTRE, 'focus-mode', lambda v: v != 'click',
                                                     lambda v: 'sloppy' if v else 'click'))

    def millis(v):
        return f'{v:.0f} ms'

    def sec(v):
        return f'{v:.1f} s'.replace('.', ',')
    p.cursore(_('Ritardo del doppio clic'), 100, 1000, Chiave(MOUSE, 'double-click', a=round), scritta=millis, passo=50)
    p.gruppo(_('Aiuto al clic'))
    simula, passa = Chiave(MOUSE11Y, 'secondary-click-enabled'), Chiave(MOUSE11Y, 'dwell-click-enabled')
    p.levetta(_('Clic secondario simulato'), simula, _('Tieni premuto il pulsante principale'))
    a = p.cursore(_('Attesa per il clic secondario'), .5, 3, Chiave(MOUSE11Y, 'secondary-click-time'), scritta=sec, passo=.1)
    p.segui(simula, lambda: a.set_sensitive(simula.valore))
    p.levetta(_('Clic al passaggio'), passa, _('Il clic parte quando il puntatore si ferma'))
    b = [p.cursore(_('Attesa per il passaggio'), .2, 3, Chiave(MOUSE11Y, 'dwell-time'), scritta=sec, passo=.1),
         p.cursore(_('Soglia di movimento'), 0, 30, Chiave(MOUSE11Y, 'dwell-threshold', a=round),
                   scritta=lambda v: f'{v:.0f} px', passo=1)]
    p.segui(passa, lambda: [r.set_sensitive(passa.valore) for r in b])
    p.pulsanti((_('Prova le impostazioni'), lambda: p.finestra.vai('mouse-test')))


@pagina('zoom', _('Zoom'), 'universal-access',
        cerca=_('Fattore di ingrandimento|La lente segue il puntatore|Mostra mirino|Colore del mirino|Inverti i colori|'
              'Saturazione|Luminosità dello zoom|Contrasto dello zoom'))
def zoom(p):
    _parti(p)
    p.levetta(_('Ingrandimento del desktop'), Chiave(APP11Y, 'screen-magnifier-enabled'))
    p.cursore(_('Fattore di ingrandimento'), 1, 10, Chiave(LENTE, 'mag-factor'), passo=.25,
              scritta=lambda v: f'{v:.1f} ×'.replace('.', ','))
    p.scelta(_('Posizione'), [(_('Schermo intero'), 'full-screen'), (_('Metà superiore'), 'top-half'),
                           (_('Metà inferiore'), 'bottom-half'), (_('Metà sinistra'), 'left-half'),
                           (_('Metà destra'), 'right-half')], Chiave(LENTE, 'screen-position'))
    p.levetta(_('La lente segue il puntatore'), Chiave(LENTE, 'lens-mode'))
    p.levetta(_('Estendi oltre i bordi dello schermo'), Chiave(LENTE, 'scroll-at-edges'))
    p.gruppo(_('Mirino'))
    mirino = Chiave(LENTE, 'show-cross-hairs')
    p.levetta(_('Mostra mirino'), mirino)
    righe = [p.cursore(_('Spessore'), 1, 50, Chiave(LENTE, 'cross-hairs-thickness', a=round),
                       scritta=lambda v: f'{v:.0f} px', passo=1),
             p.cursore(_('Lunghezza'), 20, 1000, Chiave(LENTE, 'cross-hairs-length', a=round),
                       scritta=lambda v: f'{v:.0f} px', passo=10),
             p.scelta(_('Colore del mirino'), [(_('Rosso'), '#ff0000'), (_('Giallo'), '#ffff00'), (_('Verde'), '#00ff00'),
                                            (_('Azzurro'), '#00ffff'), (_('Bianco'), '#ffffff'), (_('Nero'), '#000000')],
                      Chiave(LENTE, 'cross-hairs-color'))]
    p.segui(mirino, lambda: [r.set_sensitive(mirino.valore) for r in righe])
    p.gruppo(_('Effetti di colore'))
    p.levetta(_('Inverti i colori'), Chiave(LENTE, 'invert-lightness'))

    def tre(nome):
        """Rosso, verde e blu insieme, come il cursore di GNOME."""
        canali = [Chiave(LENTE, f'{nome}-{c}') for c in ('red', 'green', 'blue')]
        return lambda v: [c.metti(v) for c in canali], canali[0]
    for nome, chiave in ((_('Luminosità'), 'brightness'), (_('Contrasto'), 'contrast')):
        metti, primo = tre(chiave)
        p.cursore(nome, -.75, .75, valore=primo.valore, cambia=metti, scritta=lambda v: f'{v * 100:+.0f} %', passo=.05)
    p.cursore(_('Saturazione'), 0, 1, Chiave(LENTE, 'color-saturation'), scritta=lambda v: f'{v * 100:.0f} %', passo=.05)


# Benessere digitale -------------------------------------------------------------

LIMITI, PAUSE = 'org.gnome.desktop.screen-time-limits', 'org.gnome.desktop.break-reminders'
STORIA = Path(GLib.get_user_data_dir()) / 'gnome-shell/session-active-history.json'


class Barre(Gtk.DrawingArea):
    """Un giorno per barra: passati neri, oggi rosso, futuri chiari, linea del limite."""

    def __init__(self, giorni, limite):
        super().__init__(content_height=150, hexpand=True, accessible_role=Gtk.AccessibleRole.IMG)
        self.giorni, self.limite = giorni, limite
        self.update_property([Gtk.AccessibleProperty.LABEL], [', '.join(
            f'{nome} {durata(s // 60 * 60, "0 minuti")}' for nome, s, _ in giorni if s is not None)])
        self.set_draw_func(self._disegna)

    def _disegna(self, __, c, larga, alta):
        testo_ = self.get_color()
        massimo = max([s or 0 for __, s, __ in self.giorni] + [self.limite or 0, 3600])
        passo, base = larga / len(self.giorni), alta - 26 * quanto()
        spessa = min(34, passo * .6)
        famiglia, fissa, *_punti = carattere()
        c.select_font_face(famiglia)
        for i, (nome, s, oggi) in enumerate(self.giorni):
            h = (s or 0) / massimo * (base - 13)
            if oggi:
                c.set_source_rgb(.753, .208, .169)
            else:
                c.set_source_rgba(testo_.red, testo_.green, testo_.blue, 1)
            x = passo * (i + .5) - spessa / 2
            if h:
                r = min(3, h)
                c.move_to(x, base)
                c.line_to(x, base - h + r)
                c.arc(x + r, base - h + r, r, 3.1416, 4.7124)
                c.arc(x + spessa - r, base - h + r, r, 4.7124, 6.2832)
                c.line_to(x + spessa, base)
                c.fill()
            if nome:
                c.set_source_rgba(testo_.red, testo_.green, testo_.blue, 1 if oggi else .65)
                c.set_font_size(12 * quanto())
                m = c.text_extents(nome)
                c.move_to(passo * (i + .5) - m.width / 2, alta - 5)
                c.show_text(nome)
        if self.limite:
            y = round(base - self.limite / massimo * (base - 13)) + .5
            c.set_source_rgba(testo_.red, testo_.green, testo_.blue, .55)
            c.set_line_width(1)
            c.move_to(0, y)
            c.line_to(larga, y)
            c.stroke()
            c.select_font_face(fissa)
            c.set_font_size(11 * quanto())
            scritta = _('limite {}').format(durata(self.limite))
            c.move_to(larga - c.text_extents(scritta).width - 4, y - 5)
            c.show_text(scritta)


GIORNI = (_('lun'), _('mar'), _('mer'), _('gio'), _('ven'), _('sab'), _('dom'))
MESI = (_('Gennaio'), _('Febbraio'), _('Marzo'), _('Aprile'), _('Maggio'), _('Giugno'), _('Luglio'), _('Agosto'), _('Settembre'), _('Ottobre'),
        _('Novembre'), _('Dicembre'))


@pagina('wellbeing', _('Benessere digitale'), dati=lambda _: {'tempi': logica.tempi_schermo(STORIA)},
        cerca=_('Tempo davanti allo schermo|Limite giornaliero|Scala di grigi al limite|Pause per gli occhi|'
              'Pause per muoversi|Suono alla fine della pausa##screen time'))
def benessere(p, d):
    acceso = Chiave(LIMITI, 'history-enabled')
    if not acceso.valore:
        p.vuoto(_('Nessun dato raccolto'), _('Attivando la misurazione vedrai quanto usi il computer e potrai darti un limite. '
                'I dati restano su questo dispositivo.'), _('Attiva'), lambda: acceso.metti(True))
        p.lega(acceso.casa, 'changed::history-enabled', lambda *_: p.aggiorna(20))
        return
    p.levetta(_('Tempo davanti allo schermo'), acceso)
    p.lega(acceso.casa, 'changed::history-enabled', lambda *_: p.aggiorna(20))
    tempi, oggi = d['tempi'], datetime.date.today()
    limitato, limite = Chiave(LIMITI, 'daily-limit-enabled'), Chiave(LIMITI, 'daily-limit-seconds')
    mese = p.stato.get('mese', False)
    if mese:
        primo = oggi.replace(day=1)
        giorni = [primo + datetime.timedelta(n) for n in range(31) if (primo + datetime.timedelta(n)).month == oggi.month]
        media = sum(tempi.get(g, 0) for g in giorni) // max(1, sum(g in tempi for g in giorni))
        sopra, grande_ = _('{} · media al giorno').format(MESI[oggi.month - 1]), durata(media // 60 * 60, '0 minuti')
        voci = [(str(g.day) if g.day in (1, 8, 15, 22, 29) else '', tempi.get(g), g == oggi) for g in giorni]
    else:
        lunedi = oggi - datetime.timedelta(oggi.weekday())
        sopra, grande_ = _('Tempo di utilizzo oggi'), durata(tempi.get(oggi, 0) // 60 * 60, '0 minuti')
        voci = [(GIORNI[n], tempi.get(lunedi + datetime.timedelta(n)), n == oggi.weekday()) for n in range(7)]
    scheda = p.aggiungi(scatola(True, 5, testo(sopra, 'sotto-riga'), testo(grande_, 'oggi'),
                                Barre(voci, limite.valore if limitato.valore else 0)))
    scheda.add_css_class('scheda-tempo')

    def cambia(m):
        p.stato['mese'] = m
        p.ridisegna()
    p.linguette([(_('Settimana'), False), (_('Mese'), True)], mese, cambia)
    if mese:
        lungo = max((g for g in giorni if g in tempi), key=tempi.get, default=None)
        if lungo:
            p.riga(_('Giorno più lungo'), valore=f'{GIORNI[lungo.weekday()]} {lungo.day} · {durata(tempi[lungo] // 60 * 60)}')

        def cancella():
            # La Shell butta la storia quando la misurazione si spegne; poi si riaccende.
            acceso.metti(False)
            GLib.timeout_add(1500, lambda: acceso.metti(True))
        p.riga(_('Cancella la cronologia di utilizzo…'), va=lambda: p.conferma(
            _('Cancellare la cronologia?'), _('I tempi di utilizzo registrati verranno eliminati. '
            'L’operazione non si può annullare.'), _('Cancella'), cancella))
    p.gruppo(_('Limiti'))
    riga = p.riga(_('Limite giornaliero'), valore=' ', va=lambda: _limite(p, limitato, limite))
    for k in (limitato, limite):
        p.segui(k, lambda: riga.dentro.valore.set_text(durata(limite.valore) if limitato.valore else _('Nessuno')))
    grigi = p.levetta(_('Scala di grigi al limite'), Chiave(LIMITI, 'grayscale'),
                      _('Lo schermo perde colore quando il tempo è finito'))
    p.segui(limitato, lambda: grigi.set_sensitive(limitato.valore))
    p.gruppo('Pause')
    scelte = Chiave(PAUSE, 'selected-breaks')
    for nome, tipo in ((_('Pause per gli occhi'), 'eyesight'), (_('Pause per muoversi'), 'movement')):
        ogni, lunga = (Chiave(f'{PAUSE}.{tipo}', k).valore for k in ('interval-seconds', 'duration-seconds'))

        def metti(si, tipo=tipo):
            scelte.metti([t for t in scelte.valore if t != tipo] + ([tipo] if si else []))
        r = p.levetta(nome, sotto=(_('Ogni {} guarda lontano per {}').format(durata(ogni), durata(lunga)) if tipo == 'eyesight'
                                   else _('{} ogni {}').format(durata(lunga), durata(ogni))).replace('ogni 1 ora', 'ogni ora'),
                      accesa=tipo in scelte.valore, cambia=metti)
        p.segui(scelte, lambda r=r, tipo=tipo: r.levetta.metti(tipo in scelte.valore))
    suoni = [Chiave(f'{PAUSE}.{t}', 'play-sound') for t in ('eyesight', 'movement')]
    r = p.levetta(_('Suono alla fine della pausa'), accesa=all(s.valore for s in suoni),
                  cambia=lambda v: [s.metti(v) for s in suoni])
    p.segui(scelte, lambda: r.set_sensitive(bool(scelte.valore)))


def _limite(p, limitato, limite):
    ore = [n / 2 for n in range(1, 33)]
    scelta = tendina([durata(o * 3600) for o in ore],
                     min(range(len(ore)), key=lambda i: abs(ore[i] * 3600 - limite.valore)))
    si = tendina([_('Nessun limite'), _('Attiva limite')], int(limitato.valore))

    def salva():
        limite.metti(int(ore[scelta.get_selected()] * 3600))
        limitato.metti(bool(si.get_selected()))
        p.aggiorna(20)
        p.stato.pop('ritorno', None)
        p.ridisegna()
    p.dialogo(_('Limite giornaliero'), _('Riceverai un avviso 15 minuti prima.'),
              campi((_('Limite'), si), (_('Ore al giorno'), scelta)), [(_('Annulla'), None, ''), (_('Salva'), salva, 'primario')])


# Privacy ------------------------------------------------------------------------

PRIVACY = 'org.gnome.desktop.privacy'
WHOOPSIE = Bus('com.ubuntu.WhoopsiePreferences', '/com/ubuntu/WhoopsiePreferences')
RETE = Bus('org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager')
PERMESSI = Bus('org.freedesktop.impl.portal.PermissionStore', '/org/freedesktop/impl/portal/PermissionStore', sistema=False)


@pagina('privacy', _('Privacy e sicurezza'))
def privacy(p):
    f = p.finestra
    p.gruppo(_('Sistema'))
    p.riga(_('Blocco schermo'), _('Blocco schermo automatico'), va=lambda: f.vai('screen'))
    p.riga(_('Posizione'), _('Controlla l’accesso alla tua posizione'), va=lambda: f.vai('location'))
    p.riga(_('Cronologia file e cestino'), _('Rimuovi dati e file salvati'), va=lambda: f.vai('history'))
    p.riga(_('Telemetria'), _('Errori e rapporti di sistema'), va=lambda: f.vai('telemetria'))
    p.riga(_('Connettività'), _('Rileva i problemi di connessione'), va=lambda: f.vai('connectivity'))
    centro = Gio.DesktopAppInfo.new('desktop-security-center_desktop-security-center.desktop')
    if centro:
        p.riga(_('Centro di sicurezza'), _('Altre impostazioni di sicurezza'), va=lambda: centro.launch([], None))
    p.gruppo(_('Dispositivi'))
    p.riga(_('Fotocamere'), _('Controlla l’accesso alle fotocamere'), va=lambda: f.vai('cameras'))
    p.riga(_('Microfono'), _('Controlla l’accesso al microfono'), va=lambda: f.vai('microphone'))
    if ELENCO['thunderbolt'].c_e():
        p.riga(_('Thunderbolt'), _('Gestisci l’accesso dei dispositivi'), va=lambda: f.vai('thunderbolt'))
    p.riga(_('Sicurezza del dispositivo'), _('Stato e informazioni di sicurezza'), va=lambda: f.vai('device-security'))


@pagina('screen', _('Blocco schermo'), 'privacy',
        cerca=_('Ritardo schermo nero|Blocco schermo automatico|Ritardo blocco automatico|Notifiche su schermo bloccato|'
              'Blocca alla sospensione|Vieta nuovi dispositivi USB|Schermo riservato##password salvaschermo'))
def blocco(p):
    salva = 'org.gnome.desktop.screensaver'
    p.nota(_('Il blocco automatico impedisce ad altre persone di usare il computer mentre non ci sei.'))
    p.scelta(_('Ritardo schermo nero'), [(durata(s), s) for s in (60, 120, 180, 300, 480, 600, 900, 0)],
             Chiave('org.gnome.desktop.session', 'idle-delay'), _('Tempo di inattività dopo il quale lo schermo diventa nero'),
             altro=durata)
    auto = Chiave(salva, 'lock-enabled')
    p.levetta(_('Blocco schermo automatico'), auto, _('Blocca lo schermo dopo che diventa nero'))
    r = p.scelta(_('Ritardo blocco automatico'), [(_('Subito'), 0)] + [(durata(s), s) for s in (30, 60, 120, 180, 300, 1800, 3600)],
                 Chiave(salva, 'lock-delay'), _('Tempo tra lo spegnimento dello schermo e il blocco'), altro=durata)
    p.segui(auto, lambda: r.set_sensitive(auto.valore))
    p.levetta(_('Notifiche su schermo bloccato'), Chiave('org.gnome.desktop.notifications', 'show-in-lock-screen'))
    p.levetta(_('Blocca alla sospensione'), Chiave(salva, 'ubuntu-lock-on-suspend'))
    p.levetta(_('Vieta nuovi dispositivi USB'), Chiave(PRIVACY, 'usb-protection'),
              _('A schermo bloccato, i dispositivi appena collegati non funzionano'))


def _permesso(tabella, oggetto):
    """{app: accesa} dal registro dei permessi dei portali."""
    try:
        permessi, _ = PERMESSI.chiama('Lookup', '(ss)', tabella, oggetto)
    except GLib.Error:
        return {}
    return {a: v[0] not in ('no', 'NONE') for a, v in permessi.items() if a and v}


def _nome_app(ident):
    info = Gio.DesktopAppInfo.new(ident + '.desktop')
    return (info.get_display_name(), info.get_icon()) if info else (ident, None)


def app_autorizzate(p, accese, tabella, oggetto, si='yes', no='no'):
    p.gruppo(_('App autorizzate'))
    cosa = {'location': _('leggere la posizione'), 'camera': _('usare una fotocamera'), 'microphone': _('usare il microfono')}[oggetto]
    ancora = {'location': 'leggerla', 'camera': 'usarla', 'microphone': 'usarlo'}[oggetto]
    p.nota(_('Le app isolate chiedono il permesso prima di {}. Le altre app possono {} senza chiederlo.').format(cosa, ancora))
    for app, accesa in accese.items():
        nome, icona = _nome_app(app)
        p.levetta(nome, accesa=accesa, icona=icona, cambia=lambda v, app=app: PERMESSI.manda(
            'SetPermission', '(sbssas)', tabella, True, oggetto, app,
            ([si, str(int(GLib.get_real_time() / 1e6))] if oggetto == 'location' else [si]) if v else
            ([no, '0'] if oggetto == 'location' else [no]), sbaglio=p.avvisa))
    if not accese:
        p.nota(_('Nessuna app ha ancora chiesto il permesso.'))


@pagina('location', _('Posizione'), 'privacy', dati=lambda _: {'app': _permesso('location', 'location')},
        cerca=_('Posizione automatica del dispositivo##gps'))
def posizione(p, d):
    p.levetta(_('Posizione automatica del dispositivo'), Chiave('org.gnome.system.location', 'enabled'),
              _('Usa GPS e rete mobile per capire dove si trova il computer'))
    app_autorizzate(p, d['app'], 'location', 'location', 'EXACT', 'NONE')


@pagina('cameras', _('Fotocamere'), 'privacy', dati=lambda _: {'app': _permesso('devices', 'camera')},
        cerca=_('Accesso alle fotocamere##webcam'))
def fotocamere(p, d):
    p.levetta(_('Accesso alle fotocamere'), contraria(PRIVACY, 'disable-camera'),
              _('Le app autorizzate possono usare le fotocamere'))
    app_autorizzate(p, d['app'], 'devices', 'camera')


@pagina('microphone', _('Microfono'), 'privacy', dati=lambda _: {'app': _permesso('devices', 'microphone')},
        cerca=_('Accesso al microfono'))
def microfono(p, d):
    p.levetta(_('Accesso al microfono'), contraria(PRIVACY, 'disable-microphone'),
              _('Le app autorizzate possono usare il microfono'))
    app_autorizzate(p, d['app'], 'devices', 'microphone')


@pagina('history', _('Cronologia e cestino'), 'privacy',
        cerca=_('Cronologia file|Durata cronologia file|Azzera cronologia…|Svuota automaticamente il cestino|'
              'Elimina automaticamente i file temporanei|Periodo di eliminazione automatica|Svuota cestino…|'
              'Elimina file temporanei…##recenti'))
def cronologia(p):
    p.gruppo(_('Cronologia file'))
    p.nota(_('Ricorda i file che hai usato, così le app li ritrovano più facilmente.'))
    ricorda = Chiave(PRIVACY, 'remember-recent-files')
    p.levetta(_('Cronologia file'), ricorda)
    r = p.scelta(_('Durata cronologia file'), [('1 giorno', 1), ('7 giorni', 7), ('30 giorni', 30), (_('Per sempre'), -1)],
                 Chiave(PRIVACY, 'recent-files-max-age'), altro=lambda v: ngettext('{} giorno', '{} giorni', v).format(v))
    p.segui(ricorda, lambda: r.set_sensitive(ricorda.valore))
    p.pulsanti((_('Azzera cronologia…'), lambda: p.conferma(
        _('Azzerare la cronologia?'), _('Dopo la pulizia, la lista dei file recenti apparirà vuota.'), _('Azzera cronologia'),
        lambda: Gtk.RecentManager.get_default().purge_items() and None)), in_mezzo=True)
    p.gruppo(_('Cestino e file temporanei'))
    p.nota(_('Cestino e file temporanei possono contenere dati personali. Eliminarli in automatico aiuta a proteggerli.'))
    p.levetta(_('Svuota automaticamente il cestino'), Chiave(PRIVACY, 'remove-old-trash-files'))
    p.levetta(_('Elimina automaticamente i file temporanei'), Chiave(PRIVACY, 'remove-old-temp-files'))
    p.scelta(_('Periodo di eliminazione automatica'), [('1 ora', 0), ('1 giorno', 1), ('7 giorni', 7), ('30 giorni', 30)],
             Chiave(PRIVACY, 'old-files-age'), altro=lambda v: ngettext('{} giorno', '{} giorni', v).format(v))
    casa = Bus('org.gnome.SettingsDaemon.Housekeeping', '/org/gnome/SettingsDaemon/Housekeeping', sistema=False)
    p.pulsanti(
        (_('Svuota cestino…'), lambda: p.conferma(
            _('Svuotare il cestino?'), _('Tutti gli elementi nel cestino verranno eliminati definitivamente.'), _('Svuota cestino'),
            lambda: casa.manda('EmptyTrash', sbaglio=p.avvisa))),
        (_('Elimina file temporanei…'), lambda: p.conferma(
            _('Eliminare i file temporanei?'), _('Tutti i file temporanei verranno eliminati definitivamente.'),
            _('Elimina file temporanei'), lambda: casa.manda('RemoveTempFiles', sbaglio=p.avvisa))))


def _telemetria(_):
    d = {'errori': WHOOPSIE.leggi().get('AutomaticallyReportCrashes')}
    if GLib.find_program_in_path('ubuntu-insights'):
        d['rapporti'] = 'true' in esegui(['ubuntu-insights', 'consent', 'linux']).lower()
        d['aggiornando'] = 'true' in esegui(['ubuntu-insights', 'consent', 'ubuntu_release_upgrader']).lower()
        d['c’è'] = True
    return d


@pagina('telemetria', _('Telemetria'), 'privacy', dati=_telemetria,
        cerca=_('Segnalazione automatica degli errori|Invia un rapporto ogni mese|Invia un rapporto quando aggiorni Ubuntu|Mostra rapporto'))
def telemetria(p, d):
    p.gruppo(_('Segnalazione errori'))
    if d['errori'] is None:
        p.nota(_('Il servizio che invia gli errori a Canonical non è installato.'))
    else:
        p.levetta(_('Segnalazione automatica degli errori'), accesa=d['errori'],
                  sotto=_('Invia a Canonical un rapporto quando qualcosa si blocca'),
                  cambia=lambda v: WHOOPSIE.manda('SetAutomaticallyReportCrashes', '(b)', v, sbaglio=p.avvisa))
    p.gruppo(_('Rapporti di sistema'))
    if d.get('c’è'):
        def cambia(v, fonte='linux'):
            in_fondo(lambda: esegui(['ubuntu-insights', 'consent', fonte, '--state', str(v).lower()], vero_errore=True),
                     lambda e: None if e[0] else p.avvisa(e[1]))
        p.levetta(_('Invia un rapporto ogni mese'), accesa=d['rapporti'], cambia=cambia,
                  sotto=_('Caratteristiche del computer, senza dati personali'))
        p.levetta(_('Invia un rapporto quando aggiorni Ubuntu'), accesa=d['aggiornando'], cambia=lambda v: cambia(v, 'ubuntu_release_upgrader'))
        p.riga(_('Mostra rapporto'), va=lambda: p.finestra.vai('rapporto'))
    else:
        p.nota(_('Ubuntu Insights non è installato: non viene inviato nessun rapporto.'))


@pagina('rapporto', _('Rapporto di sistema'), 'telemetria',
        dati=lambda _: {'testo': esegui(['ubuntu-insights', 'collect', '--dry-run', '--force'])})
def rapporto(p, d):
    p.nota(_('Questi sono i dati che verrebbero inviati.'))
    p.aggiungi(testo(d['testo'].strip() or _('Il rapporto non si può preparare adesso.'), 'dato', selectable=True, wrap=True,
                     ellipsize=0))


@pagina('connectivity', _('Connettività'), 'privacy', ascolta=[(RETE, RETE.percorso)],
        dati=lambda _: {k: v for k, v in RETE.leggi().items() if k.startswith('ConnectivityCheck')},
        cerca=_('Controllo della connettività'))
def connettivita(p, d):
    p.nota(_('Il controllo serve a capire se la rete ha problemi. Se qualcuno sorveglia la rete, può ricavarne '
           'informazioni tecniche su questo computer.'))
    if d.get('ConnectivityCheckAvailable'):
        p.levetta(_('Controllo della connettività'), accesa=d['ConnectivityCheckEnabled'],
                  cambia=lambda v: RETE.metti('ConnectivityCheckEnabled', 'b', v, sbaglio=p.avvisa))
    else:
        p.nota(_('Su questo computer il controllo non è disponibile.'))
