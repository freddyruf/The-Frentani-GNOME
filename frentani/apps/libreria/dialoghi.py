"""Le finestre sopra lo scaffale: copertina, aggiungi, impostazioni, chiavi, targa, conferme."""
import time
from pathlib import Path

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

from comune import Dialogo, Levetta, campo, in_fondo, scatola, svuota, tasto, testo

from . import avvio, copertine, portachiavi
from .scaffale import disegna_copertina
from .sorgenti import Gioco
from testi import _

IMMAGINI = ['image/png', 'image/jpeg', 'image/webp']


class Copertina(Gtk.Widget):
    """Una copertina ferma, con il titolo se l'immagine manca."""
    __gtype_name__ = 'FrentaniCopertina'

    def __init__(self, gioco, file='', larga=120):
        super().__init__(css_name='copertina', accessible_role=Gtk.AccessibleRole.IMG, halign=Gtk.Align.START, valign=Gtk.Align.START)
        self.larga = larga
        self.metti(gioco, file)

    def metti(self, gioco, file=''):
        self.gioco, self.file = gioco, file
        self.update_property([Gtk.AccessibleProperty.LABEL], [_('Copertina di {}').format(gioco.titolo) if gioco.titolo else _('Copertina')])
        self.queue_draw()

    def do_measure(self, verso, _altro):
        lato = self.larga if verso == Gtk.Orientation.HORIZONTAL else self.larga * 3 // 2
        return lato, lato, -1, -1

    def do_snapshot(self, s):
        disegna_copertina(s, self, self.gioco, self.file, self.get_width(), self.get_height())


def scegli_file(sopra, titolo, immagini, dopo):
    """La finestra Apri del sistema."""
    d = Gtk.FileDialog(title=titolo, modal=True)
    if immagini:
        filtro = Gtk.FileFilter(name=_('Immagini'), mime_types=IMMAGINI)
        elenco = Gio.ListStore.new(Gtk.FileFilter)
        elenco.append(filtro)
        d.set_filters(elenco)

    def scelto(_d, esito):
        try:
            file = d.open_finish(esito)
        except GLib.Error:
            return  # Annullato.
        dopo(file.get_path() or '')
    d.open(sopra, None, scelto)


def gruppo(nome):
    return testo(nome, 'gruppo', accessible_role=Gtk.AccessibleRole.HEADING)


def riga(nome, sotto, comando, percorso=False):
    s = testo(sotto, 'secondario', 'percorso' if percorso else 'nota', ellipsize=Pango.EllipsizeMode.MIDDLE, tooltip_text=sotto or None)
    r = scatola(False, 13, scatola(True, 2, testo(nome, 'nome'), s, hexpand=True, valign=Gtk.Align.CENTER), comando)
    r.add_css_class('riga-libreria')
    if isinstance(comando, Levetta):
        # Su o giù da sola si legge poco sul chiaro: lo stato anche scritto, come nel pannello di controllo.
        stato = testo(_('Attivo') if comando.accesa else _('Disattivo'), 'secondario', xalign=1, width_chars=9)
        r.insert_child_after(stato, r.get_first_child())
        cambia = comando.cambia

        def scrivi(accesa):
            stato.set_text(_('Attivo') if accesa else _('Disattivo'))
            cambia(accesa)
        comando.cambia = scrivi
        clic = Gtk.GestureClick()
        clic.connect('released', lambda *_: comando.premi())
        r.get_first_child().add_controller(clic)
    r.sotto = s
    return r


def alto(dialogo, quanto):
    """Più spazio al contenuto prima che cominci a scorrere."""
    colonna = dialogo.get_child()
    figlio = colonna.get_first_child()
    while figlio:
        if isinstance(figlio, Gtk.ScrolledWindow):
            figlio.set_max_content_height(quanto)
        figlio = figlio.get_next_sibling()
    return dialogo


# ---- 11 Scegli copertina ----

def scegli_copertina(f, gioco):
    adesso = copertine.sul_computer(gioco)
    scelte, stato = [adesso], {'scelta': 0}
    fila = scatola(False, 24, margin_start=5, margin_end=5, margin_top=5, margin_bottom=5, halign=Gtk.Align.CENTER)
    avviso = testo('', 'secondario', wrap=True)

    def metti(n):
        stato['scelta'] = n
        for i, b in enumerate(bottoni):
            b.set_active(i == n)

    bottoni = []
    for n in range(4):
        b = Gtk.ToggleButton(child=Copertina(gioco, adesso, 200) if n == 0 else testo(_('Variante {}').format(n + 1), xalign=.5), active=n == 0,
                             sensitive=n == 0, width_request=200, height_request=300)
        b.update_property([Gtk.AccessibleProperty.LABEL], [_('Copertina di adesso') if n == 0 else _('Variante {}').format(n + 1)])
        b.add_css_class('variante')
        b.connect('clicked', lambda _b, n=n: metti(n))
        bottoni.append(b)
        fila.append(b)

    def usa():
        if stato['scelta']:
            f.nuova_copertina(gioco, scelte[stato['scelta']])

    def da_file():
        d.close()
        scegli_file(f, _('Scegli un’immagine verticale'), True, lambda file: file and f.nuova_copertina(gioco, file))
    d = Dialogo(_('Copertina di {}').format(gioco.titolo), _('Da SteamGridDB e IGDB. Puoi anche usare un’immagine tua.'), [fila, avviso],
                [(_('Annulla'), None, ''), (_('Scegli un file…'), lambda: da_file() or True, ''), (_('Usa questa'), usa, 'primario')], 926)
    alto(d, 560).present(f)
    if not f.regole['scarica']:
        avviso.set_text(_('Lo scaricamento è spento nelle Impostazioni.'))
        return d
    avviso.set_text(_('Cerco altre copertine…'))

    def cerca():
        trovate = []
        try:
            for n, url in enumerate(copertine.varianti(gioco, portachiavi.leggi())[:3]):
                try:
                    trovate.append(copertine.prendi(url, gioco, f'variante{n}'))
                except copertine.NonTrovata:
                    continue
        except copertine.SenzaChiave:
            return trovate, _('Per vedere altre copertine serve una chiave: la metti nelle Impostazioni.')
        except copertine.ChiaveErrata:
            return trovate, _('La chiave non è valida: controllala nelle Impostazioni.')
        except copertine.SenzaRete:
            return trovate, _('Niente rete: riprova più tardi.')
        except copertine.NonTrovata:
            pass
        return trovate, '' if trovate else _('Nessun’altra copertina per questo titolo.')

    def dopo(esito):
        trovate, perche = esito
        avviso.set_text(perche)
        for b, file in zip(bottoni[1:], trovate):
            scelte.append(file)
            b.set_child(Copertina(gioco, file, 200))
            b.set_sensitive(True)
    in_fondo(cerca, dopo)
    return d


# ---- 13 Aggiungi un gioco ----

def aggiungi(f, titolo=''):
    nome = campo(titolo, _('Il nome del gioco'))
    programma = campo('', '/percorso/del/gioco/avvia.sh')
    programma.add_css_class('percorso')
    prova = Gioco('mano:prova', 'mano', titolo, [])
    copertina = Copertina(prova, '', 120)
    spiega = testo('', 'secondario', wrap=True, valign=Gtk.Align.START, hexpand=True, ellipsize=Pango.EllipsizeMode.NONE)
    stato = {'filo': 0, 'file': ''}
    posto = _('Il posto sullo scaffale viene scelto a caso.') if f.regole['posto-a-caso'] else _('Poi scegli tu dove metterlo.')

    def racconta(scritta):
        spiega.set_text(f'{scritta} {posto}')

    def cambiato(*__):
        prova.titolo, stato['file'] = nome.get_text().strip(), ''
        copertina.metti(prova)
        racconta(_('Per ora uso una copertina con il titolo.'))
        if stato['filo']:
            GLib.source_remove(stato['filo'])
        stato['filo'] = GLib.timeout_add(700, cerca) if prova.titolo and f.regole['scarica'] else 0

    def cerca():
        stato['filo'] = 0
        gioco = Gioco('mano:' + prova.titolo, 'mano', prova.titolo, [])

        def lavora():
            try:
                return copertine.scarica(gioco, portachiavi.leggi())
            except (copertine.SenzaChiave, copertine.ChiaveErrata, copertine.SenzaRete, copertine.NonTrovata):
                return ''

        def dopo(file):
            if file and prova.titolo == gioco.titolo:
                stato['file'] = file
                copertina.metti(prova, file)
                racconta(_('Scaricata in base al nome.'))
        in_fondo(lavora, dopo)
        return False

    def metti():
        if not prova.titolo:
            return d.errore(_('Scrivi il nome del gioco.'))
        try:
            comando = avvio.comando(programma.get_text())
        except ValueError as errore:
            programma.grab_focus()
            return d.errore(str(errore))
        file = Path(comando[0])
        f.aggiungi_gioco(Gioco(f'mano:{time.time_ns()}', 'mano', prova.titolo, comando,
                               str(file.parent) if file.is_absolute() else '', copertina=stato['file']))
        return False

    def scelto(file):
        # Tra virgolette solo se serve: il campo resta leggibile.
        programma.set_text(GLib.shell_quote(file) if ' ' in file and not Path(file).is_file() else file)
        if not nome.get_text():
            nome.set_text(Path(file).parent.name)
    nome.connect('changed', cambiato)
    sfoglia = tasto(_('Scegli…'), None, lambda: scegli_file(f, _('Scegli il programma del gioco'), False, scelto), 'tasto-frentani')
    for c, etichetta in ((nome, _('Nome')), (programma, _('Programma o comando di avvio'))):
        c.update_property([Gtk.AccessibleProperty.LABEL], [etichetta])
    d = Dialogo(_('Aggiungi un gioco'), '', [
        gruppo(_('Nome')), nome, gruppo(_('Programma o comando di avvio')), scatola(False, 8, programma, sfoglia), gruppo(_('Copertina')),
        scatola(False, 21, copertina, spiega)], [(_('Annulla'), None, ''), (_('Mettilo sullo scaffale'), metti, 'primario')], 600, nome)
    cambiato()
    alto(d, 620).present(f)
    return d


# ---- 14 Impostazioni ----

def impostazioni(f):
    r = f.regole
    casa = str(Path.home())

    def levetta(chiave, nome, dopo=None):
        def cambia(vale):
            r[chiave] = vale
            if dopo:
                dopo()
        return Levetta(r[chiave], cambia, nome)

    def breve(percorso):
        percorso = str(percorso)
        return '~' + percorso[len(casa):] if percorso.startswith(casa + '/') else percorso
    righe = [gruppo(_('Dove cercare i giochi'))]
    for chiave, nome in (('steam', _('Steam')), ('lutris', _('Lutris')), ('heroic', _('Heroic (Epic, GOG)'))):
        esito = f.esiti.get(chiave)
        dove = [breve(o).removesuffix('/steamapps') for o in esito.osserva] if esito else []
        if esito and esito.stato == _('non installato'):
            sotto = _('non installato')
        elif esito and esito.stato == 'errore':
            sotto = _('non riesco a leggere i suoi dati')
        else:
            sotto = (dove[0] + ' · ' if dove else '') + _('controlla a ogni avvio')
        righe.append(riga(nome, sotto, levetta(chiave, nome, f.cerca), bool(dove)))

    def altra_cartella():
        d2 = Gtk.FileDialog(title=_('Scegli la cartella dei giochi'), modal=True)

        def scelta(_d, esito):
            try:
                r['elenco-cartelle'] = [breve(d2.select_folder_finish(esito).get_path())]
            except GLib.Error:
                return
            personali.sotto.set_text(r['elenco-cartelle'][0])
            f.cerca()
        d2.select_folder(f, None, scelta)
    personali = riga(_('Cartelle personali'), ', '.join(r['elenco-cartelle']), levetta('cartelle', _('Cartelle personali'), f.cerca), True)
    personali.insert_child_after(tasto(_('Cambia…'), None, altra_cartella, 'tasto-frentani', valign=Gtk.Align.CENTER),
                                 personali.get_first_child())
    scarica = riga(_('Scarica da SteamGridDB e IGDB'), _('serve una chiave API, salvata solo su questo computer; esce solo il titolo del gioco'),
                   levetta('scarica', _('Scarica da SteamGridDB e IGDB')))
    scarica.insert_child_after(tasto(_('Chiavi…'), None, lambda: chiavi(f), 'tasto-frentani', valign=Gtk.Align.CENTER),
                               scarica.get_first_child())
    righe += [personali, gruppo(_('Copertine')), scarica, gruppo(_('Scaffale')),
              riga(_('Posto a caso per i nuovi giochi'), _('se spento, li sistemi tu'), levetta('posto-a-caso', _('Posto a caso per i nuovi giochi'))),
              riga(_('Appoggiali agli oggetti'), _('i giochi possono inclinarsi contro le decorazioni'),
                   levetta('appoggia', _('Appoggiali agli oggetti'))),
              riga(_('Scritta sulla targa'), f.scaffale.targa, tasto(_('Cambia…'), None, lambda: targa(f), 'tasto-frentani',
                                                                valign=Gtk.Align.CENTER))]
    if nascosti := f.archivio.nascosti():
        def rimetti():
            tolti.set_visible(False)
            f.archivio.rimetti_nascosti()
            f.cerca()
        tolti = riga(_('Giochi tolti dallo scaffale'), ', '.join(f.archivio.giochi[i].titolo for i in nascosti),
                     tasto(_('Rimettili'), None, rimetti, 'tasto-frentani', valign=Gtk.Align.CENTER))
        righe.append(tolti)

    def ora():
        GLib.idle_add(lambda: f.scansione() and None)
    d = Dialogo(_('Impostazioni'), '', righe, [(_('Cerca giochi ora'), ora, ''), (_('Fatto'), None, 'primario')], 800)
    alto(d, 720).present(f)
    return d


def chiavi(f):
    """Le chiavi si scrivono qui e vanno dritte nel portachiavi: non si rileggono a schermo."""
    campi = {nome: campo('', password=True) for nome in portachiavi.NOMI}
    corpo = []
    for nome, c in campi.items():
        c.update_property([Gtk.AccessibleProperty.LABEL], [portachiavi.NOMI[nome]])
        corpo += [gruppo(portachiavi.NOMI[nome]), c]
    stato = testo('', 'secondario', wrap=True)

    def presenti(lette):
        ci_sono = [portachiavi.NOMI[n] for n in portachiavi.NOMI if n in lette]
        stato.set_text(_('Già salvate: {}.').format(", ".join(ci_sono)) if ci_sono else _('Nessuna chiave salvata.'))
    in_fondo(portachiavi.leggi, presenti)

    def scritto(motivo):
        if motivo:
            d.errore(_('Il portachiavi non le ha salvate: {}').format(motivo))
        else:
            d.close()
            f.chiavi_cambiate()

    def salva():
        nuove = {n: c.get_text().strip() for n, c in campi.items() if c.get_text().strip()}
        if not nuove:
            return d.errore(_('Scrivi almeno una chiave.'))
        in_fondo(lambda: portachiavi.scrivi(nuove), scritto)
        return True

    def dimentica():
        in_fondo(lambda: portachiavi.scrivi(dict.fromkeys(portachiavi.NOMI, '')), scritto)
        return True
    d = Dialogo(_('Chiavi per le copertine'), _('Le crei nel tuo profilo di SteamGridDB e nella console degli sviluppatori di Twitch. '
                'Restano nel portachiavi di questo computer.'), [*corpo, stato],
                [(_('Annulla'), None, ''), (_('Dimentica tutte'), dimentica, ''), (_('Salva'), salva, 'primario')], 480, campi['steamgriddb'])
    alto(d, 560).present(f)
    return d


def targa(f):
    c = campo(f.scaffale.targa)
    c.set_max_length(18)
    c.update_property([Gtk.AccessibleProperty.LABEL], [_('Scritta sulla targa')])
    d = Dialogo(_('Scritta sulla targa'), _('Al massimo 18 caratteri.'), [c],
                [(_('Annulla'), None, ''), (_('Salva'), lambda: f.nuova_targa(c.get_text()), 'primario')], 420, c)
    d.present(f)
    return d


def conferma(f, titolo, spiega, verbo, azione, larga=500):
    d = Dialogo(titolo, spiega, (), [(_('Annulla'), None, ''), (verbo, azione, 'distruttivo')], larga)
    d.present(f)
    return d


SCORCIATOIE = [(_('Cerca'), 'Ctrl+F'), (_('Spostarsi tra i giochi'), _('Frecce')), (_('Apri'), _('Invio')), (_('Menu del gioco'), _('Menu o Maiusc+F10')),
               (_('Cambia libreria'), _('Pag↑ e Pag↓')), (_('Disponi'), 'Ctrl+D'), (_('Aggiungi un gioco'), 'Ctrl+N'), (_('Impostazioni'), 'Ctrl+,'),
               (_('In Disponi: sposta'), _('Frecce')), (_('In Disponi: inclina'), 'R'), (_('In Disponi: cambia posa'), _('Spazio')),
               (_('In Disponi: togli un oggetto'), _('Canc'))]


def scorciatoie(f):
    from comune import riga as semplice
    alto(Dialogo(_('Scorciatoie'), '', [semplice(n, v) for n, v in SCORCIATOIE], larga=480), 600).present(f)


def cassetto(f):
    """12: gli oggetti da mettere sullo scaffale. Si trascinano, o si premono."""
    colonna = scatola(True, 8)

    def riempi():
        from .scaffale import NOMI_OGGETTI, oggetto
        svuota(colonna)
        for nome, scritta in NOMI_OGGETTI.items():
            c_e = f'{nome}@{f.scaffale.libreria}' in f.disposizione.posti
            quadro = Gtk.Picture(paintable=oggetto(nome, 160), content_fit=Gtk.ContentFit.CONTAIN, width_request=80, height_request=74,
                                 can_shrink=True)
            b = Gtk.Button(child=quadro, sensitive=not c_e, tooltip_text=_('{}: è già sullo scaffale').format(scritta) if c_e else scritta)
            b.update_property([Gtk.AccessibleProperty.LABEL], [_('Metti sullo scaffale: {}').format(scritta)])
            b.connect('clicked', lambda _b, n=nome: f.scaffale.aggiungi_oggetto(n))
            prendi = Gtk.DragSource(actions=Gdk.DragAction.COPY)
            prendi.set_content(Gdk.ContentProvider.new_for_value(nome))
            prendi.set_icon(oggetto(nome, 100), 50, 50)
            b.add_controller(prendi)
            colonna.append(b)
    scorre = Gtk.ScrolledWindow(child=colonna, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
    pannello = scatola(True, 8, testo(_('Oggetti'), 'gruppo', xalign=.5), scorre, halign=Gtk.Align.END, width_request=120,
                       margin_top=89, margin_bottom=55, margin_end=20, visible=False)
    pannello.add_css_class('scheda')
    pannello.add_css_class('cassetto')
    pannello.riempi = riempi
    return pannello
