"""Aggiungere una stampante: ricerca, driver, errore (54:94143, 54:94307, 54:94497)."""
import re
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from gi.repository import Gtk

from comune import in_fondo, scatola, svuota, tasto, testo

from .dispositivi import CUPS
from .logica import piano
from .pezzi import Modulo, esegui, riga_dialogo
from testi import _


def dispositivi(risposta):
    """DevicesGet torna 'device-uri:0', 'device-info:0'…: un dizionario per dispositivo, le IPP senza driver per prime."""
    gruppi = {}
    for chiave, valore in risposta.items():
        nome, _, n = chiave.rpartition(':')
        gruppi.setdefault(n, {})[nome.removeprefix('device-')] = valore
    unici = {}
    for d in gruppi.values():
        uri = d.get('uri', '')
        if ':/' not in uri:  # 'socket', 'ipp': sono i tipi di collegamento, non stampanti
            continue
        d['diretta'] = uri.startswith(('ipp:', 'ipps:')) or '_ipp' in uri
        d['nome'] = d.get('info') or d.get('make-and-model') or unquote(urlsplit(uri).netloc)
        d['rete'] = d.get('class') == 'network' or not uri.startswith(('usb:', 'hp:/usb', 'parallel:', 'serial:'))
        chi = (piano(d['nome']), d['rete'])
        if chi not in unici or d['diretta'] and not unici[chi]['diretta']:
            unici[chi] = d
    return sorted(unici.values(), key=lambda d: (not d['diretta'], piano(d['nome'])))


def da_indirizzo(scritto):
    """'192.168.1.60' → ipp://192.168.1.60/ipp/print; un indirizzo già completo resta com'è."""
    if re.fullmatch(r'(ipps?|https?|socket|lpd|smb)://[^\s/]+\S*', scritto):
        return scritto
    if re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d+)?', scritto) and ('.' in scritto or ':' in scritto):
        return f'ipp://{scritto}/ipp/print'
    return None


def nome_coda(titolo, presi):
    base = re.sub(r'[^A-Za-z0-9]+', '-', piano(titolo)).strip('-') or 'stampante'
    return next(n for i in range(1, 999) if (n := base if i == 1 else f'{base}-{i}') not in presi)


def scegli_driver(ppd, modello, ident=''):
    """Il nome del driver giusto per questo modello, se c'è; tra più, quello consigliato."""
    voluto = {k: v for k, _, v in (p.partition(':') for p in ident.split(';'))}
    marca, sigla = voluto.get('MFG') or voluto.get('MANUFACTURER', ''), voluto.get('MDL') or voluto.get('MODEL', '')
    cercati = {piano(modello), piano(f'{marca} {sigla}')} - {'', ' '}
    adatti = [n for n, v in ppd.items() if any(piano(m).startswith(c) and not piano(m)[len(c):len(c) + 1].isalnum() for m in v['ppd-make-and-model'] for c in cercati)]
    return next((n for n in adatti if 'recommended' in ppd[n]['ppd-make-and-model'][0]), adatti[0] if adatti else None)


def tutti_i_driver():
    import cups
    try:
        return cups.Connection().getPPDs2()
    except (RuntimeError, cups.IPPError):
        return {}


def ppd_diretto(uri, cartella):
    """Il file che descrive una stampante IPP, chiesto alla stampante stessa. '' se non risponde."""
    scritto = esegui(['driverless', uri], secondi=40)
    if not scritto.startswith('*PPD-Adobe'):
        return ''
    file = Path(cartella) / 'stampante.ppd'
    file.write_text(scritto)
    return str(file)


def aggiungi(p, presi):
    lista, scelta = scatola(True, 8), [None]
    trovati = []

    def mostra(*__):
        svuota(lista)
        parole = piano(c.get_text()).split()
        uri = da_indirizzo(c.get_text().strip())
        voci = [d for d in trovati if all(q in piano(d['nome']) for q in parole)]
        if uri and not voci:
            voci = [{'nome': c.get_text().strip(), 'uri': uri, 'diretta': uri.startswith('ipp'), 'rete': True}]
        for d in voci:
            sotto = (_('In rete') if d['rete'] else 'USB') + (_(' · IPP, senza driver') if d['diretta'] else _(' · richiede driver') if d['rete'] else '')
            b = tasto(None, None, lambda d=d: segna(d), 'riga-scelta')
            b.set_child(scatola(True, 0, testo(d['nome'], 'nome-riga'), testo(sotto, 'sotto-riga'), valign=Gtk.Align.CENTER))
            b.add_css_class('alta')
            b.d = d
            lista.append(b)
        if not voci:
            lista.append(testo(_('Ricerca in corso…') if attesa.get_visible() else _('Nessuna stampante trovata: scrivi il suo indirizzo.'), 'secondario'))
        segna(voci[0] if uri and len(voci) == 1 else None)

    def segna(d):
        scelta[0] = d
        figlio = lista.get_first_child()
        while figlio:
            if hasattr(figlio, 'd'):
                (figlio.add_css_class if figlio.d is d else figlio.remove_css_class)('scelto')
            figlio = figlio.get_next_sibling()
        di.get_default_widget().set_sensitive(d is not None)

    def cerca():
        attesa.set_visible(True)
        sblocca.set_visible(False)

        def arrivate(errore, risposta):
            attesa.set_visible(False)
            trovati[:] = dispositivi(risposta)
            mostra()

        def male(perche):
            attesa.set_visible(False)
            if perche is None:  # niente password: si può sempre scrivere l'indirizzo
                sblocca.set_visible(True)
                mostra()
            else:
                di.close()
                non_riuscita(p, presi, _('Il server di stampa non risponde. Controlla che la stampante sia accesa e sulla stessa rete.'))
        CUPS.manda('DevicesGet', '(iiasas)', 15, 0, [], [], dopo=arrivate, sbaglio=male)
        mostra()
    c = Gtk.SearchEntry(placeholder_text=_('Cerca o inserisci un indirizzo'), search_delay=80)
    c.add_css_class('casella')
    c.connect('search-changed', mostra)
    rotella = Gtk.Spinner(spinning=True)
    attesa = riga_dialogo(_('Ricerca in corso…'), '', rotella)
    sblocca = tasto(_('Sblocca il server di stampa…'), None, cerca, 'riga-scelta')
    di = p.dialogo(_('Aggiungi stampante'), '', [c, lista, attesa, sblocca], [(_('Annulla'), None, ''), (_('Aggiungi'), lambda: prepara(
        p, presi, scelta[0]), 'primario')], 480, fuoco=c)
    cerca()


def non_riuscita(p, presi, perche):
    p.dialogo(_('Impossibile aggiungere'), perche, (), [(_('Chiudi'), None, ''), (_('Riprova'), lambda: aggiungi(p, presi), 'primario')], 420)


def prepara(p, presi, d):
    """Senza driver se la stampante si descrive da sola; altrimenti quello del modello; altrimenti si chiede."""
    p.finestra.avvisa(_('Preparo «{}»…').format(d['nome']))
    posto = tempfile.TemporaryDirectory(prefix='frentani-stampante-')

    def lavora():
        if d['diretta'] and (file := ppd_diretto(d['uri'], posto.name)):
            return 'file', file, None
        ppd = tutti_i_driver()
        nome = scegli_driver(ppd, d.get('make-and-model', ''), d.get('id', ''))
        return ('ppd', nome, None) if nome else ('chiedi', None, ppd)

    def pronto(esito):
        come, valore, ppd = esito
        if come == 'chiedi':
            posto.cleanup()
            driver(p, ppd, lambda come, v: installa(p, presi, d, come, v))
        else:
            installa(p, presi, d, come, valore, posto.cleanup)
    in_fondo(lavora, pronto)


def driver(p, ppd, usa):
    marche = sorted({m for v in ppd.values() for m in v['ppd-make']}, key=lambda m: (m != 'Generic', m.lower()))
    lista, scelto = Gtk.ListBox(), [None]
    lista.add_css_class('voci-dialogo')

    def riempi(marca):
        svuota(lista)
        for modello, nome in sorted((v['ppd-make-and-model'][0], n) for n, v in ppd.items() if marca in v['ppd-make']):
            r = Gtk.ListBoxRow(child=testo(modello))
            r.nome = nome
            lista.append(r)
    m = Modulo()
    if marche:
        m.scelta(_('Produttore'), [(_('Generico') if x == 'Generic' else x, x) for x in marche], marche[0], riempi)
        riempi(marche[0])
    else:
        m.nota(_('L’elenco dei driver non è disponibile: scegli un file PPD.'))
    file = m.file(_('File PPD…'), '')
    lista.connect('row-selected', lambda _, r: scelto.__setitem__(0, r and r.nome))

    def fatto():
        if file.valore:
            usa('file', file.valore)
        elif scelto[0]:
            usa('ppd', scelto[0])
        else:
            return d.errore(_('Scegli un driver dall’elenco, o un file PPD.'))
    d = p.dialogo(_('Scegli il driver'), '', [m, Gtk.ScrolledWindow(child=lista, height_request=233, hscrollbar_policy=Gtk.PolicyType.NEVER)],
                  [(_('Annulla'), None, ''), (_('Usa'), fatto, 'primario')], 480)


def installa(p, presi, d, come, driver_, fine=lambda: None):
    nome = nome_coda(d['nome'], presi)

    def male(perche):
        fine()
        if perche:
            non_riuscita(p, presi, perche)

    def messa(errore='', *__):
        if errore:
            return male(errore)
        fine()
        # Nasce ferma: la si accende e le si fanno accettare i documenti.
        CUPS.manda('PrinterSetEnabled', '(sb)', nome, True, sbaglio=p.avvisa, dopo=lambda *__: CUPS.manda(
            'PrinterSetAcceptJobs', '(sbs)', nome, True, '', sbaglio=p.avvisa, dopo=lambda *__: (
                p.finestra.avvisa(_('«{}» è pronta').format(d['nome'])), p.aggiorna(100))))
    CUPS.manda('PrinterAddWithPpdFile' if come == 'file' else 'PrinterAdd', '(sssss)', nome, d['uri'], driver_, d['nome'],
               d.get('location', ''), dopo=messa, sbaglio=male)
