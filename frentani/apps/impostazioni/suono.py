"""Audio. Si parla con PipeWire tramite pactl: né Gvc né Wp sono installati qui."""
import json
from pathlib import Path

from gi.repository import Gio, GLib, Gtk

from comune import Dialogo, in_fondo, scatola, tasto, testo

from .logica import volume_audio, volumi_canali
from .pezzi import Chiave, esegui, pagina
from testi import _

SUONO = 'org.gnome.desktop.sound'
POSTI = {  # canale: (nome, colonna, riga, suono di prova)
    'front-left': (_('Anteriore sx'), 0, 0), 'front-center': (_('Centrale'), 1, 0), 'front-right': (_('Anteriore dx'), 2, 0),
    'side-left': (_('Laterale sx'), 0, 1), 'side-right': (_('Laterale dx'), 2, 1),
    'rear-left': (_('Posteriore sx'), 0, 2), 'rear-right': (_('Posteriore dx'), 2, 2), 'lfe': (_('Subwoofer'), 1, 2),
    'mono': (_('Mono'), 1, 0)}


def _pactl(*cosa):
    try:
        return json.loads(esegui(['pactl', '-f', 'json', *cosa]) or '[]')
    except ValueError:
        return []


def _audio(__):
    tutto = {n: _pactl('list', n) for n in ('sinks', 'sources', 'cards', 'sink-inputs')}
    base = _pactl('info')
    if not base:
        return {'manca': _('Il servizio audio non risponde. Prova a uscire e rientrare nella sessione.')}
    return {'uscite': [_dispositivo(s) for s in tutto['sinks']],
            'ingressi': [_dispositivo(s) for s in tutto['sources'] if not s['name'].endswith('.monitor')],
            'uscita': base.get('default_sink_name'), 'ingresso': base.get('default_source_name'),
            'schede': [{'nome': c['name'], 'attivo': c['active_profile'],
                        'profili': [(n, v['description'], v['available']) for n, v in c['profiles'].items()]}
                       for c in tutto['cards']],
            'app': [{'n': a['index'], 'nome': a['properties'].get('application.name', _('Sconosciuta')), 'muto': a['mute'],
                     'volume': volume_audio(a)[0], 'canali': list(a['volume'])} for a in tutto['sink-inputs']]}


def _dispositivo(s):
    percento, bilancia = volume_audio(s)
    return {'nome': s['name'], 'titolo': s['description'], 'muto': s['mute'], 'volume': percento, 'bilancia': bilancia,
            'canali': s['channel_map'].split(',') if s.get('channel_map') else list(s['volume']),
            'scheda': s['properties'].get('device.name')}


def manda(*comando, dopo=None):
    in_fondo(lambda: esegui(['pactl', *comando], vero_errore=True), dopo)


def attuale(d, quale):
    elenco = d['uscite' if quale == 'uscita' else 'ingressi']
    return next((x for x in elenco if x['nome'] == d[quale]), None)


def _ascolta(p):
    """`pactl subscribe` finché la pagina è aperta: i cambi da fuori si vedono subito."""
    if 'ascolto' in p.stato:
        return
    try:
        voce = Gio.Subprocess.new(['pactl', 'subscribe'], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
    except GLib.Error:
        return
    p.stato['ascolto'] = voce
    flusso = Gio.DataInputStream.new(voce.get_stdout_pipe())

    def riga(f, esito):
        testo_, _ = f.read_line_finish_utf8(esito)
        if testo_ is None or not p.viva:
            return
        # I "client" sono anche le nostre stesse letture: ascoltarli girerebbe in tondo.
        if ' client ' not in testo_ and ' source-output ' not in testo_:
            p.aggiorna(150)
        f.read_line_async(0, None, riga)
    flusso.read_line_async(0, None, riga)
    p.alla_fine(voce.force_exit)


def _livello(p, nome):
    """Indicatore del microfono: legge i campioni solo a pagina aperta."""
    barra = Gtk.ProgressBar()
    barra.add_css_class('livello')
    barra.update_property([Gtk.AccessibleProperty.LABEL], [_('Livello del microfono')])
    vecchio = p.stato.get('livello')
    if vecchio and vecchio[0] == nome and vecchio[1].get_if_exited() is False:
        p.stato['barra'] = barra
        return barra
    try:
        voce = Gio.Subprocess.new(['parec', '-d', nome, '--format=s16le', '--rate=8000', '--channels=1', '--latency-msec=80'],
                                  Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
    except GLib.Error:
        return None
    p.stato['livello'], p.stato['barra'] = (nome, voce), barra
    flusso = voce.get_stdout_pipe()

    def letto(f, esito):
        try:
            dati = f.read_bytes_finish(esito).get_data()
        except GLib.Error:
            return
        if not dati or not p.viva:
            return
        campioni = memoryview(dati[:len(dati) // 2 * 2]).cast('h')
        picco = max((abs(c) for c in campioni), default=0) / 32768
        ora = p.stato['barra']
        ora.set_fraction(max(picco ** .5, ora.get_fraction() - .08))
        f.read_bytes_async(1600, 0, None, letto)
    flusso.read_bytes_async(1600, 0, None, letto)
    p.alla_fine(voce.force_exit)
    return barra


@pagina('sound', _('Audio'), dati=_audio,
        cerca=_('Dispositivo di uscita|Volume di uscita|Oltre il 100%|Bilanciamento|Dispositivo di ingresso|'
              'Volume di ingresso|Volume per applicazione|Suono di avviso|Prova altoparlanti##suono microfono cuffie casse'))
def audio(p, d):
    _ascolta(p)
    oltre = Chiave(SUONO, 'allow-volume-above-100-percent')

    def gruppo(quale, verbo, massimo):
        elenco = d['uscite' if quale == 'uscita' else 'ingressi']
        x = attuale(d, quale)
        p.gruppo(_('Uscita') if quale == 'uscita' else _('Ingresso'))
        if not elenco:
            p.nota(_('Nessun dispositivo di uscita collegato.') if quale == 'uscita' else _('Nessun microfono collegato.'))
            return None
        p.scelta(_('Dispositivo di {}').format(quale), [(e['titolo'], e['nome']) for e in elenco], attuale=d[quale],
                 altro=lambda __: _('Nessuno'), cambia=lambda n: manda(f'set-default-{verbo}', n, dopo=lambda *_: p.aggiorna(80)))
        if not x:
            return None

        def volume(v):
            manda(f'set-{verbo}-volume', x['nome'], *volumi_canali(x['canali'], round(v), x['bilancia']))
            if x['muto'] and v:
                manda(f'set-{verbo}-mute', x['nome'], '0')
        p.cursore(_('Volume di {}').format(quale), 0, massimo, valore=0 if x['muto'] else x['volume'], cambia=volume,
                  scritta=lambda v: f'{v:.0f} %', passo=5)
        return x
    x = gruppo('uscita', 'sink', 150 if oltre.valore else 100)
    p.levetta(_('Oltre il 100%'), oltre)
    p.lega(oltre.casa, f'changed::{oltre.nome}', lambda *_: p.ridisegna())
    if x and any('left' in c for c in x['canali']):
        p.cursore(_('Bilanciamento'), -1, 1, valore=x['bilancia'], passo=.1,
                  scritta=lambda v: _('Centro') if abs(v) < .03 else f"{_('Dx') if v > 0 else _('Sx')} {abs(v) * 100:.0f} %",
                  cambia=lambda v: manda('set-sink-volume', x['nome'], *volumi_canali(
                      x['canali'], x['volume'], 0 if abs(v) < .03 else v)))
    if m := gruppo('ingresso', 'source', 100):
        if barra := _livello(p, m['nome']):
            p.aggiungi(barra)
    p.gruppo(_('Suoni'))
    if avvio := suono_avvio():
        p.levetta(_('Suono di avvio'), accesa=AVVIO.exists(), sotto=_('Quando entri nel tuo account'), cambia=lambda v: metti_avvio(v, avvio))
    p.riga(_('Volume per applicazione'), va=lambda: p.finestra.vai('app-volume'))
    tema = Chiave(SUONO, 'theme-name')
    suoni = Chiave(SUONO, 'event-sounds')
    voci = [(_('Nessuno'), None)] + temi()
    riga = p.riga(_('Suono di avviso'), valore=' ', va=lambda: p.scegli(
        _('Suono di avviso'), voci, tema.valore if suoni.valore else None, metti, prova=lambda t: t and ascolta_tema(t)))

    def metti(t):
        suoni.metti(t is not None)
        if t:
            tema.metti(t)
    for k in (tema, suoni):
        p.segui(k, lambda: riga.dentro.valore.set_text(
            next((n for n, v in voci if v == tema.valore), tema.valore) if suoni.valore else _('Nessuno')))
    p.pulsanti((_('Prova altoparlanti'), lambda: Prova(p, d, x))) if x else None


AVVIO = Path(GLib.get_user_config_dir()) / 'autostart/org.frentani.SuonoDiAvvio.desktop'


def suono_avvio():
    """Il suono di accesso del tema scelto, o di uno installato."""
    for tema in dict.fromkeys((Chiave(SUONO, 'theme-name').valore, 'Yaru', 'freedesktop')):
        for casa in GLib.get_system_data_dirs():
            for nome in ('desktop-login', 'service-login'):
                if file := next(Path(casa, 'sounds', tema).glob(f'**/{nome}.*'), None):
                    return file
    return None


def metti_avvio(acceso, file):
    if not acceso:
        return AVVIO.unlink(missing_ok=True)
    AVVIO.parent.mkdir(parents=True, exist_ok=True)
    AVVIO.write_text('[Desktop Entry]\nType=Application\nName=Suono di avvio\nNoDisplay=true\n'
                     f'Exec=pw-play {GLib.shell_quote(str(file))}\n')


def temi():
    """[(nome, id)] dei temi che hanno davvero un suono di avviso."""
    trovati = {}
    for casa in (GLib.get_user_data_dir(), *GLib.get_system_data_dirs()):
        for file in sorted(Path(casa, 'sounds').glob('*/index.theme')):
            chiavi_ = GLib.KeyFile()
            try:
                chiavi_.load_from_file(str(file), GLib.KeyFileFlags.NONE)
                nome = chiavi_.get_locale_string('Sound Theme', 'Name', None)
            except GLib.Error:
                continue
            if any(file.parent.glob('**/bell.*')) or any(file.parent.glob('**/dialog-warning.*')):
                trovati.setdefault(file.parent.name, _('Predefinito') if file.parent.name == 'freedesktop' else nome)
    return [(n, i) for i, n in trovati.items()]


def ascolta_tema(tema):
    for casa in (GLib.get_user_data_dir(), *GLib.get_system_data_dirs()):
        for nome in ('bell', 'dialog-warning'):
            for file in Path(casa, 'sounds', tema).glob(f'**/{nome}.*'):
                in_fondo(lambda: esegui(['paplay', str(file)]))
                return


class Prova(Dialogo):
    """Un pulsante per altoparlante, al suo posto intorno a chi ascolta (54:53073)."""

    def __init__(self, p, d, uscita):
        self.p, self.uscita, self.voce = p, uscita, None
        scheda = next((s for s in d['schede'] if s['nome'] == uscita['scheda']), None)
        corpo = []
        if scheda:
            profili = [(t if t != '(null)' else n, n) for n, t, c in scheda['profili'] if c and 'output' in n]
            r = tasto(None, None, lambda: p.scegli(_('Configurazione'), profili, scheda['attivo'], lambda n: (
                self.close(), manda('set-card-profile', scheda['nome'], n, dopo=lambda e: p.avvisa('' if e[0] else e[1])))),
                'riga-scelta')
            nome = next((t for t, n in profili if n == scheda['attivo']), scheda['attivo'])
            r.set_child(scatola(False, 8, testo(_('Configurazione'), hexpand=True), testo(nome + ' ▾', 'valore-riga')))
            corpo.append(r)
        griglia = Gtk.Grid(column_homogeneous=True, row_spacing=21, margin_top=21, margin_bottom=13)
        self.tasti = {}
        for canale in uscita['canali']:
            nome, x, y = POSTI.get(canale, (canale, 1, 1))
            if uscita['canali'] == ['front-left', 'front-right']:
                nome = {'front-left': _('Sinistro'), 'front-right': _('Destro')}[canale]
            b = tasto(None, 'audio-volume-high-symbolic', lambda c=canale: self.suona(c), 'altoparlante',
                      suggerimento=nome, halign=Gtk.Align.CENTER)
            griglia.attach(scatola(True, 5, b, testo(nome, 'secondario', xalign=.5)), x, y, 1, 1)
            self.tasti[canale] = b
        griglia.attach(testo(_('tu'), 'secondario', xalign=.5), 1, 1, 1, 1)
        self.detto = testo(_('Fai clic su un altoparlante per riprodurre un suono di prova.'), 'secondario', xalign=.5)
        super().__init__(_('Prova altoparlanti'), '', [*corpo, griglia, self.detto], [(_('Chiudi'), None, 'primario')], 640)
        self.connect('closed', lambda *_: self.ferma())
        self.present(p.finestra)

    def ferma(self):
        if self.voce:
            self.voce.force_exit()
        self.voce = None
        for b in self.tasti.values():
            b.remove_css_class('suona')

    def suona(self, canale):
        self.ferma()
        nome = 'audio-test-signal' if canale == 'lfe' else f'audio-channel-{canale}'
        file = Path(f'/usr/share/sounds/freedesktop/stereo/{nome}.oga')
        try:
            # Un canale solo: PipeWire manda il suono mono a quell'altoparlante.
            voce = self.voce = Gio.Subprocess.new(
                ['paplay', f"--device={self.uscita['nome']}", '--channel-map=' + canale, '--channels=1', str(file)],
                Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error as e:
            return self.errore(e.message)
        self.tasti[canale].add_css_class('suona')
        self.detto.set_text(_('Riproduzione: {}…').format(POSTI.get(canale, (canale,))[0].lower()))

        def finito(v, esito):
            v.wait_finish(esito)
            if self.voce is voce:
                self.ferma()
                self.detto.set_text(_('Fai clic su un altoparlante per riprodurre un suono di prova.'))
        voce.wait_async(None, finito)


@pagina('app-volume', _('Volume per applicazione'), 'sound', dati=_audio)
def volumi(p, d):
    _ascolta(p)
    for a in d['app']:
        def cambia(v, a=a):
            manda('set-sink-input-volume', str(a['n']), f'{round(v)}%')
            if a['muto'] and v:
                manda('set-sink-input-mute', str(a['n']), '0')
        p.cursore(a['nome'], 0, 100, valore=0 if a['muto'] else a['volume'], cambia=cambia,
                  scritta=lambda v: f'{v:.0f} %', passo=5)
    if not d['app']:
        p.vuoto(_('Nessuna app sta suonando'), _('Quando un’app riproduce un suono, qui trovi il suo volume.'))
