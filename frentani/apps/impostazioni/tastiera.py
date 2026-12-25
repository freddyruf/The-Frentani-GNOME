"""Tastiera: sorgenti, tasti speciali, scorciatoie."""
import ctypes
import gettext
import xml.etree.ElementTree as ET
from pathlib import Path

from gi.repository import Gdk, Gio, GLib, GnomeDesktop, Gtk

from comune import Dialogo, campo, chiavi, scatola, svuota, tasto, testo

from .logica import metti_opzione, opzione, piano, scorciatoia_ammessa, sposta, stessa, tasti
from .pezzi import Chiave, campi, esegui, pagina
from testi import _

SORGENTI, WM = 'org.gnome.desktop.input-sources', 'org.gnome.desktop.wm.keybindings'
MEDIA = 'org.gnome.settings-daemon.plugins.media-keys'
XKB = GnomeDesktop.XkbInfo()


def nome_sorgente(tipo, ident):
    if tipo == 'xkb':
        c_e, nome, *_ = XKB.get_layout_info(ident)
        return nome if c_e and nome else ident
    return dict(motori()).get(ident, ident)


_motori = None


def motori():
    """[(id, nome)] dei metodi di scrittura IBus: giapponese, cinese, coreano…"""
    global _motori
    if _motori is None:
        _motori = []
        for r in esegui(['ibus', 'list-engine']).splitlines():
            ident, _, nome = r.strip().partition(' - ')
            if nome and not ident.startswith('xkb:'):
                _motori.append((ident, nome))
    return _motori


def righe_tastiera(ident):
    """Le quattro file di tasti di una disposizione, lette da libxkbcommon."""
    class Nomi(ctypes.Structure):
        _fields_ = [(n, ctypes.c_char_p) for n in ('rules', 'model', 'layout', 'variant', 'options')]
    x = ctypes.CDLL('libxkbcommon.so.0')
    for f in ('xkb_context_new', 'xkb_keymap_new_from_names', 'xkb_state_new'):
        getattr(x, f).restype = ctypes.c_void_p
    *_, dove, variante = XKB.get_layout_info(ident)
    contesto = ctypes.c_void_p(x.xkb_context_new(0))
    mappa = ctypes.c_void_p(x.xkb_keymap_new_from_names(
        contesto, ctypes.byref(Nomi(b'evdev', b'pc105', dove.encode(), variante.encode(), b'')), 0))
    if not mappa:
        return []
    stato = ctypes.c_void_p(x.xkb_state_new(mappa))

    def segno(codice):
        b = ctypes.create_string_buffer(16)
        x.xkb_state_key_get_utf8(stato, codice, b, 16)
        s = b.value.decode()
        return s if len(s.upper()) != 1 else s.upper()
    file = [[segno(c) for c in codici] for codici in (
        range(10, 22), range(24, 36), [*range(38, 49), 51], [94, *range(52, 62)])]
    x.xkb_state_unref(stato)
    x.xkb_keymap_unref(mappa)
    x.xkb_context_unref(contesto)
    return file


@pagina('keyboard', _('Tastiera'),
        cerca=_('Sorgenti di immissione|Aggiungi sorgente…|Passa tra sorgenti|Tasto caratteri speciali|Tasto Compose|'
              'Scorciatoie##layout lingua disposizione'))
def tastiera(p):
    sorgenti = Chiave(SORGENTI, 'sources')
    p.lega(sorgenti.casa, 'changed::sources', lambda *_: p.ridisegna())
    p.gruppo(_('Sorgenti di immissione'))
    for tipo, ident in sorgenti.valore or [('xkb', 'us')]:
        p.riga(nome_sorgente(tipo, ident), fine=tasto(
            None, 'view-more-symbolic', lambda: p.finestra.vai('sources'), 'tasto-frentani', 'quadrato',
            suggerimento=_('Ordina, rimuovi o guarda in anteprima'), valign=Gtk.Align.CENTER))
    p.riga(_('Aggiungi sorgente…'), va=lambda: aggiungi(p))
    _passa(p, _('Passa tra sorgenti'))
    opzioni = Chiave(SORGENTI, 'xkb-options')

    def speciale(nome, inizio, voci):
        p.scelta(nome, voci, Chiave(SORGENTI, 'xkb-options', lambda v: opzione(v, inizio),
                                    lambda n: metti_opzione(opzioni.valore, inizio, n)))
    speciale(_('Tasto caratteri speciali'), 'lv3:', [
        (_('Predefinito della disposizione'), ''), (_('Alt destro'), 'lv3:ralt_switch'), (_('Alt sinistro'), 'lv3:lalt_switch'),
        (_('Super sinistro'), 'lv3:lwin_switch'), (_('Super destro'), 'lv3:rwin_switch'), (_('Menu'), 'lv3:menu_switch'),
        (_('Ctrl destro'), 'lv3:switch'), (_('Nessuno'), 'lv3:ralt_alt')])
    speciale(_('Tasto Compose'), 'compose:', [
        (_('Disattivato'), ''), (_('Ctrl destro'), 'compose:rctrl'), (_('Menu'), 'compose:menu'), (_('Alt destro'), 'compose:ralt'),
        (_('Super sinistro'), 'compose:lwin'), (_('Super destro'), 'compose:rwin'), (_('Bloc Maiusc'), 'compose:caps'),
        (_('Bloc Scorr'), 'compose:sclk'), (_('Stamp'), 'compose:prsc'), (_('Ins'), 'compose:ins')])
    p.gruppo(_('Scorciatoie'))
    p.riga(_('Visualizza e personalizza'), _('Avviatori, finestre, sistema'), va=lambda: p.finestra.vai('shortcuts'))


def _passa(p, nome):
    voce = next(v for v in voci_scorciatoie() if v.chiave == 'switch-input-source')
    r = p.riga(nome, valore=tasti(voce.tasto), va=lambda: Cattura(p, voce))
    p.lega(voce.casa, f'changed::{voce.chiave}', lambda *_: r.dentro.valore.set_text(tasti(voce.tasto)))


@pagina('sources', _('Sorgenti di input'), 'keyboard',
        cerca=_('Stessa sorgente per tutte le finestre|Una sorgente per ogni finestra|Anteprima'))
def sorgenti(p):
    chiave = Chiave(SORGENTI, 'sources')
    p.lega(chiave.casa, 'changed::sources', lambda *_: p.ridisegna())
    elenco = chiave.valore or [('xkb', 'us')]

    def muovi(voce, di):
        chiave.metti(sposta(elenco, voce, di))
    for n, voce in enumerate(elenco):
        pulsanti = []
        if voce[0] == 'xkb':
            pulsanti.append(tasto(_('Anteprima'), None, lambda v=voce: anteprima(p, v[1]), 'tasto-frentani'))
        if len(elenco) > 1:
            pulsanti += [
                tasto('↑', None, lambda v=voce: muovi(v, -1), 'tasto-frentani', 'quadrato', suggerimento=_('Sposta su'),
                      sensitive=n > 0),
                tasto('↓', None, lambda v=voce: muovi(v, 1), 'tasto-frentani', 'quadrato', suggerimento=_('Sposta giù'),
                      sensitive=n < len(elenco) - 1),
                tasto(_('Rimuovi'), None, lambda v=voce: chiave.metti([x for x in elenco if x != v]), 'tasto-frentani')]
        for b in pulsanti:
            b.set_valign(Gtk.Align.CENTER)
        p.riga(nome_sorgente(*voce), voce[1].replace('+', ' · ') + (' · predefinita' if n == 0 else ''), pulsanti)
    p.riga(_('Aggiungi sorgente…'), va=lambda: aggiungi(p))
    p.gruppo(_('Passaggio tra sorgenti'))
    p.tondi([(_('Stessa sorgente per tutte le finestre'), '', False), (_('Una sorgente per ogni finestra'), '', True)],
            Chiave(SORGENTI, 'per-window'))
    _passa(p, _('Scorciatoia'))


def aggiungi(p):
    chiave = Chiave(SORGENTI, 'sources')
    presenti = chiave.valore or [('xkb', 'us')]
    tutte = sorted([(nome_sorgente('xkb', i), 'xkb', i) for i in XKB.get_all_layouts()] +
                   [(n, 'ibus', i) for i, n in motori()], key=lambda v: v[0].lower())
    tutte = [v for v in tutte if v[1:] not in presenti]

    def scelta(v):
        chiave.metti([*presenti, v[1:]])
    elenco_con_ricerca(p, _('Aggiungi sorgente di input'), _('Lingua o paese'), [(v[0], v[2], v) for v in tutte], scelta)


def elenco_con_ricerca(p, titolo, suggerimento, voci, scelta, prima=''):
    """voci = [(testo, sotto o parole da cercare, valore)]; mostra le prime 60 trovate."""
    c = Gtk.SearchEntry(placeholder_text=suggerimento, search_delay=80, text=prima)
    c.add_css_class('casella')
    lista = scatola(True, 4)
    piane = [(piano(f'{n} {s}'), n, s, v) for n, s, v in voci]

    def riempi(*__):
        svuota(lista)
        parole = piano(c.get_text()).split()
        trovate = [x for x in piane if all(q in x[0] for q in parole)]
        for _p, n, s, v in trovate[:60]:
            b = tasto(None, None, lambda v=v: (d.close(), scelta(v)), 'riga-scelta')
            b.set_child(scatola(False, 13, testo(n, hexpand=True), testo(s, 'valore-riga', _('dato'))))
            lista.append(b)
        if len(trovate) > 60:
            lista.append(testo(_('Altre {}: scrivi per restringere.').format(len(trovate) - 60), 'secondario'))
        if not trovate:
            lista.append(testo(_('Nessun risultato'), 'secondario'))
    c.connect('search-changed', riempi)
    d = Dialogo(titolo, '', [c, Gtk.ScrolledWindow(child=lista, height_request=290, hscrollbar_policy=Gtk.PolicyType.NEVER)],
                [(_('Annulla'), None, '')], 480, fuoco=c)
    riempi()
    d.present(p.finestra)
    return d


def anteprima(p, ident):
    file = []
    for n, tasti_ in enumerate(righe_tastiera(ident)):
        file.append(scatola(False, 5, *(testo(t, 'tasto-disegnato', xalign=.5) for t in tasti_), halign=Gtk.Align.CENTER,
                            margin_start=(0, 21, 34, 0)[n]))
    p.dialogo(nome_sorgente('xkb', ident), '', file, [(_('Chiudi'), None, 'primario')], 640)


# Scorciatoie --------------------------------------------------------------------

class Voce:
    def __init__(self, casa, chiave, nome, gruppo, comando=None, percorso=None):
        self.casa, self.chiave, self.nome, self.gruppo = casa, chiave, nome, gruppo
        self.comando, self.percorso = comando, percorso
        self.lista = casa.get_value(chiave).get_type_string() == 'as'

    @property
    def tutti(self):
        v = self.casa.get_value(self.chiave).unpack()
        return [t for t in (v if self.lista else [v]) if t]

    @property
    def tasto(self):
        """La prima combinazione vera: i tasti multimediali fissi vengono dopo."""
        return next((t for t in self.tutti if '<' in t), None) or next(iter(self.tutti), '')

    @property
    def cambiata(self):
        return self.percorso is None and self.casa.get_user_value(self.chiave) is not None

    def metti(self, scorciatoia):
        if self.lista:
            self.casa.set_strv(self.chiave, [scorciatoia] if scorciatoia else [])
        else:
            self.casa.set_string(self.chiave, scorciatoia)

    def togli(self, scorciatoia):
        restano = [t for t in self.tutti if not stessa(t, scorciatoia)]
        if self.lista:
            self.casa.set_strv(self.chiave, restano)
        else:
            self.casa.set_string(self.chiave, restano[0] if restano else '')


def voci_scorciatoie():
    """Nomi e gruppi sono quelli di gnome-control-center, tradotti dal pacchetto di ognuno."""
    esito, viste = [], set()
    mutter = chiavi('org.gnome.mutter')
    if mutter:
        esito.append(Voce(mutter, 'overlay-key', _('Attività'), _('Sistema')))
    for file in sorted(Path('/usr/share/gnome-control-center/keybindings').glob('*.xml')):
        radice = ET.parse(file).getroot()
        casa = chiavi(radice.get('schema'))
        dominio = radice.get('package') or 'gnome-control-center-2.0'

        def traduci(s, dominio=dominio):
            return next((t for d in (dominio, 'gnome-control-center-2.0') if (t := gettext.dgettext(d, s)) != s), s)
        if not casa:
            continue
        for v in radice.iter('KeyListEntry'):
            nome = v.get('name')
            if v.get('hidden') == 'true' or (radice.get('schema'), nome) in viste or \
                    not casa.props.settings_schema.has_key(nome):
                continue
            viste.add((radice.get('schema'), nome))
            esito.append(Voce(casa, nome, traduci(v.get('description')), traduci(radice.get('name'))))
    return esito


def personali():
    media, esito = chiavi(MEDIA), []
    for percorso in media.get_strv('custom-keybindings'):
        c = Gio.Settings.new_with_path(f'{MEDIA}.custom-keybinding', percorso)
        esito.append(Voce(c, 'binding', c.get_string('name') or _('Senza nome'), _('Personalizzate'),
                          c.get_string('command'), percorso))
    return esito


def chi_usa(scorciatoia, tranne):
    return next((v for v in voci_scorciatoie() + personali() if (v.percorso, v.chiave) != (tranne.percorso, tranne.chiave)
                 and any(stessa(t, scorciatoia) for t in v.tutti)), None)


@pagina('shortcuts', _('Scorciatoie da tastiera'), 'keyboard', cerca=_('Personalizzate|Ripristina tutto'))
def scorciatoie(p):
    voci = voci_scorciatoie() + personali()
    elenco = scatola(True, 4)

    def riempi(cerca=''):
        p.stato['cerca'] = cerca
        svuota(elenco)
        colonna, p.colonna = p.colonna, elenco
        gruppo, parole = None, piano(cerca).split()
        for v in voci:
            if not all(q in piano(f'{v.nome} {v.gruppo} {tasti(v.tasto)}') for q in parole):
                continue
            if v.gruppo != gruppo:
                gruppo = v.gruppo
                p.gruppo(gruppo)
            r = p.riga(v.nome, v.comando or '', valore=tasti(v.tasto), mono=True,
                       va=lambda v=v: modifica(p, v) if v.percorso else Cattura(p, v))
            if v.cambiata:
                r.dentro.append(testo(_('modificata'), 'sotto-riga'))
        if gruppo is None:
            p.nota(_('Nessuna scorciatoia trovata.'))
        p.colonna = colonna
    c = p.casella(_('Cerca scorciatoie, per nome o tasti'), riempi, p.stato.get('cerca', ''))
    p.aggiungi(elenco)
    riempi(c.get_text())
    for casa in {id(v.casa): v.casa for v in voci}.values():
        p.lega(casa, 'changed', lambda *_: p.aggiorna(80))
    media = chiavi(MEDIA)
    p.lega(media, 'changed::custom-keybindings', lambda *_: p.aggiorna(80))

    def tutte():
        for v in voci:
            if v.cambiata:
                v.casa.reset(v.chiave)
    p.pulsanti((_('Aggiungi…'), lambda: modifica(p, None)),
               (_('Ripristina tutto'), lambda: p.conferma(
                   _('Ripristinare tutte?'), _('Le scorciatoie modificate tornano ai valori iniziali. Quelle personalizzate '
                   'restano.'), _('Ripristina'), tutte)))


def modifica(p, voce):
    """Nuova scorciatoia o una personalizzata (54:77214)."""
    nome = campo(voce.nome if voce else '')
    comando = campo(voce.comando if voce else '', 'es. gnome-calculator')
    scelta = [voce.tasto if voce else '']
    mostra = tasto(tasti(scelta[0]) if scelta[0] else _('Imposta…'), None, None, 'riga-scelta')

    def presa(t):
        scelta[0] = t
        mostra.set_label(tasti(t) if t else _('Imposta…'))
    finta = voce or Voce(chiavi(WM), 'close', _('questa scorciatoia'), '', percorso='nuova')
    mostra.connect('clicked', lambda *__: Cattura(p, finta, presa, nome.get_text() or _('questa scorciatoia')))

    def salva():
        if not nome.get_text().strip() or not comando.get_text().strip():
            return d.errore(_('Servono un nome e un comando.'))
        media = chiavi(MEDIA)
        percorsi = media.get_strv('custom-keybindings')
        percorso = voce.percorso if voce else next(
            q for n in range(len(percorsi) + 1)
            if (q := f'/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom{n}/') not in percorsi)
        c = Gio.Settings.new_with_path(f'{MEDIA}.custom-keybinding', percorso)
        c.set_string('name', nome.get_text().strip())
        c.set_string('command', comando.get_text().strip())
        c.set_string('binding', scelta[0])
        if not voce:
            media.set_strv('custom-keybindings', [*percorsi, percorso])
        p.aggiorna(50)

    def rimuovi():
        media = chiavi(MEDIA)
        media.set_strv('custom-keybindings', [q for q in media.get_strv('custom-keybindings') if q != voce.percorso])
        for k in ('name', 'command', 'binding'):
            voce.casa.reset(k)
    d = p.dialogo(_('Modifica scorciatoia') if voce else _('Aggiungi scorciatoia'), '',
                  campi((_('Nome'), nome), (_('Comando'), comando), (_('Scorciatoia'), mostra)),
                  [*([(_('Rimuovi'), rimuovi, 'distruttivo')] if voce else []), (_('Annulla'), None, ''),
                   (_('Salva') if voce else _('Aggiungi'), salva, 'primario')], 480, fuoco=nome)


class Cattura(Dialogo):
    """Prende i tasti veri, anche quelli che di solito usa la Shell."""

    def __init__(self, p, voce, presa=None, nome=None):
        self.p, self.voce, self.presa, self.nome, self.scorciatoia = p, voce, presa, nome or voce.nome, ''
        self.area = testo(_('Premi i tasti…'), 'cattura', xalign=.5)
        pulsanti = [(_('Annulla'), None, '')]
        if voce.cambiata and not presa:
            pulsanti.append((_('Ripristina'), lambda: voce.casa.reset(voce.chiave), ''))
        pulsanti.append((_('Imposta'), self.imposta, 'primario'))
        super().__init__(_('Imposta scorciatoia'), _('Premi la nuova combinazione per «{}». Esc annulla, Backspace disattiva.').format(self.nome), [self.area], pulsanti, 480)
        self.imposta_ = self.get_default_widget()
        self.imposta_.set_sensitive(False)
        prende = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        prende.connect('key-pressed', self.premuto)
        prende.connect('key-released', self.lasciato)
        self.add_controller(prende)
        self.super_solo = False
        self.present(p.finestra)
        superficie = p.finestra.get_surface()
        superficie.inhibit_system_shortcuts(None)
        self.connect('closed', lambda *_: superficie.restore_system_shortcuts())

    def premuto(self, controllo, valore, codice, stato):
        modi = stato & Gtk.accelerator_get_default_mod_mask()
        self.super_solo = valore in (Gdk.KEY_Super_L, Gdk.KEY_Super_R) and not modi
        if self.super_solo or controllo.get_current_event().is_modifier():
            return True
        if not modi and valore == Gdk.KEY_Escape:
            self.close()
            return True
        if not modi and valore == Gdk.KEY_BackSpace:
            self.metti('')
            self.close()
            return True
        if not modi and valore in (Gdk.KEY_Return, Gdk.KEY_Tab, Gdk.KEY_KP_Enter):
            return False  # Con la tastiera si deve poter arrivare ai pulsanti.
        # Il tasto senza Maiusc: Super+Maiusc+1, non Super+Maiusc+!.
        c_e, base, *_ = self.get_display().translate_key(codice, 0, controllo.get_group())
        self.prendi(Gtk.accelerator_name(Gdk.keyval_to_lower(base if c_e else valore), modi))
        return True

    def lasciato(self, _, valore, *__):
        if self.super_solo and valore in (Gdk.KEY_Super_L, Gdk.KEY_Super_R):
            self.prendi(Gdk.keyval_name(valore))

    def prendi(self, scorciatoia):
        self.super_solo, self.scorciatoia = False, scorciatoia
        self.area.set_text(tasti(scorciatoia))
        if not (scorciatoia_ammessa(scorciatoia) or scorciatoia.startswith('Super_') and self.voce.chiave == 'overlay-key'):
            self.errore(_('Da solo questo tasto non si può usare: aggiungi Ctrl, Alt o Super.'))
            self.imposta_.set_sensitive(False)
            return
        altra = chi_usa(scorciatoia, self.voce)
        self.errore(_('«{}» è usata da «{}». Sostituendola, quella resterà senza scorciatoia.').format(tasti(scorciatoia), altra.nome) if altra else '')
        self.imposta_.set_label(_('Sostituisci') if altra else _('Imposta'))
        self.imposta_.set_sensitive(True)

    def imposta(self):
        if altra := chi_usa(self.scorciatoia, self.voce):
            altra.togli(self.scorciatoia)
        self.metti(self.scorciatoia)

    def metti(self, scorciatoia):
        (self.presa or self.voce.metti)(scorciatoia)
