"""Il lettore schermo Orca: voce, eco dei tasti e braille, nelle chiavi che Orca rilegge da solo (54:79043)."""
from gi.repository import GLib, Gtk

from comune import Levetta, in_fondo

from .pezzi import Chiave, Cursore, Modulo, esegui, riga_dialogo
from testi import _

PROFILO = '/org/gnome/orca/default/'
GENERI = {'female': 'femminile', 'male': 'maschile'}


def _chiave(schema, nome, dove):
    return Chiave(f'org.gnome.Orca.{schema}', nome, percorso=f'{PROFILO}{dove}/')


def voci_di_sistema():
    """[(nome, lingua, variante)] nella lingua di chi usa il computer."""
    import speechd
    lingua = (GLib.get_language_names()[0] or 'it')[:2]
    try:
        c = speechd.SSIPClient('frentani-impostazioni')
    except Exception:  # speechd ha errori suoi, senza una classe comune
        return []
    try:
        return [v for v in c.list_synthesis_voices() if (v[1] or '').lower().startswith(lingua)]
    except Exception:
        return []
    finally:
        c.close()


def prova(chiavi, dopo):
    """Legge una frase con la voce scelta; dopo() alla fine."""
    comando = ['spd-say', '--wait', '-l', GLib.get_language_names()[0][:2] or 'it', '-r', str(round(chiavi['rate'].valore * 2 - 100)),
               '-p', str(round(chiavi['pitch'].valore * 20 - 100)), '-i', str(round(chiavi['volume'].valore * 20 - 100))]
    if chiavi['family-name'].valore:
        comando += ['-y', chiavi['family-name'].valore]
    in_fondo(lambda: esegui([*comando, '--', _('Questa è la voce che leggerà lo schermo.')], secondi=30), lambda _: dopo())


def lettore(p):
    chiavi = {n: _chiave('Voice', n, 'voices/default') for n in ('rate', 'pitch', 'volume', 'family-name', 'family-lang', 'established')}
    if not chiavi['rate'].c_e:
        return p.avvisa(_('Le impostazioni di Orca non sono installate.'))
    m, voci = Modulo(), [(_('Predefinita'), ('', ''))]
    posto = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    m.append(posto)

    def metti(nome, valore):
        chiavi[nome].metti(valore)
        chiavi['established'].metti(True)

    def elenco(trovate=()):
        voci.extend((n.replace('+', ' · ').replace('_', ' ').replace('-', ' '), (n, l)) for n, l, _ in trovate)
        ora = (chiavi['family-name'].valore, chiavi['family-lang'].valore)
        if ora not in [v for _, v in voci]:
            voci.append((ora[0], ora))
        prima = posto.get_first_child()
        if prima:
            posto.remove(prima)
        dentro = Modulo()
        dentro.scelta(_('Voce'), voci, ora, lambda v: (metti('family-name', v[0]), metti('family-lang', v[1])))
        posto.append(dentro)
    elenco()
    for nome, chiave, massimo in ((_('Velocità'), 'rate', 100), (_('Tono'), 'pitch', 10), (_('Volume'), 'volume', 10)):
        c = Cursore(0, massimo, chiavi[chiave].valore, lambda v, k=chiave: metti(k, round(v) if k == 'rate' else v), massimo / 20, nome)
        c.set_size_request(233, -1)
        m.append(riga_dialogo(nome, '', c))
    for nome, schema, chiave, dove in ((_('Leggi ciò che digito'), 'TypingEcho', 'key-echo', 'typing-echo'),
                                       (_('Supporto braille'), _('Braille'), 'enabled', 'braille')):
        k = _chiave(schema, chiave, dove)
        m.append(riga_dialogo(nome, '', Levetta(k.valore, k.metti, nome)))

    def ascolta():
        leggi = di.get_default_widget().get_prev_sibling()
        leggi.set_sensitive(False)
        leggi.set_label(_('Sto leggendo…'))
        prova(chiavi, lambda: (leggi.set_label(_('Prova voce')), leggi.set_sensitive(True)))
        return True
    di = p.dialogo(_('Lettore schermo'), '', [m], [(_('Prova voce'), ascolta, ''), (_('Chiudi'), None, 'primario')], 480)
    in_fondo(voci_di_sistema, elenco)
