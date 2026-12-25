"""Quello che le icone della scrivania chiedono a File: operazioni, dialoghi, Annulla.
Arriva con l'azione «scrivania» (cosa, indirizzi, altro) sul bus; File può essere solo un servizio."""
from gi.repository import Gio, GLib, Gtk

from comune import scatola, testo

from . import dialoghi, dischi
from . import modello as m
from . import operazioni as op
from .finestra import Finestra
from testi import _, ngettext


def posto(cartella):
    if cartella is None:
        return '—'
    scrivania = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP)
    if scrivania and cartella.equal(Gio.File.new_for_path(scrivania)):
        return _('Scrivania')
    return _('Cartella personale') if cartella.equal(Gio.File.new_for_path(GLib.get_home_dir())) else op.nome(cartella)


class Ospite(Gtk.Box):
    """Prende il posto della finestra di File: i dialoghi si aprono da soli e gli avvisi
    li mostra la Shell, in alto. Le operazioni sono quelle di Finestra."""

    lavora, _dettagli, _elimina = Finestra.lavora, Finestra._dettagli, Finestra._elimina
    _storia, _cestina, svuota_cestino = Finestra._storia, Finestra._cestina, Finestra.svuota_cestino
    nome_luogo = Finestra.nome_luogo
    lancia, estrai, proprieta_disco = Finestra.lancia, Finestra.estrai, Finestra.proprieta_disco

    def __init__(self, app, messaggio):
        super().__init__()
        self.app, self.messaggio = app, messaggio
        self.regole, self.etichette, self.storia = app.regole, app.etichette, app.storia
        self.lavori, self.infos = [], []
        self.avviso = Gtk.Revealer(child=scatola(False, 0, testo()))

    # Per i dialoghi: qui non c'è una finestra da coprire né una scheda da aggiornare.
    def get_mapped(self):
        return True

    def scheda(self):
        return self

    def scelti(self):
        return self.infos

    def scegli(self, _indirizzi):
        pass

    def di(self, scritta, pulsante='', azione=None, resta=False):
        if pulsante == _('Dettagli'):  # un lavoro lungo: qui l'avanzamento è un dialogo.
            azione()
            return self.avviso.get_child()
        if scritta in (_('Cestino: annullato'), _('Spostamento: annullato')):
            self.messaggio(_('Ripristinato'), _('È di nuovo nella posizione originale'), '')
            return None
        sotto = _('Puoi ripristinarlo dal cestino') if scritta.endswith(ngettext('{} spostato nel cestino', '{} spostati nel cestino', 1).format('')) else \
            _('Puoi ripristinarli dal cestino') if scritta.endswith(ngettext('{} spostato nel cestino', '{} spostati nel cestino', 2).format('')) else ''
        self.messaggio(scritta, sotto, pulsante, self._ultima() if pulsante == _('Annulla') else azione)
        return None

    def _ultima(self):
        """Annulla proprio questa operazione, non un'altra fatta intanto."""
        questa = self.storia.indietro[-1]

        def premuto():
            if self.storia.indietro and self.storia.indietro[-1] is questa:
                self._storia(False)
            else:
                self.messaggio(_('Non si annulla più da qui'), _('Hai già fatto altro: usa Ctrl+Z'), '')
        return premuto

    def finita(self, nome, esito, _racconta=False):
        Finestra.finita(self, nome, esito)
        if nome == _('Compressione') and esito.passi:
            archivio = esito.passi[0][1]
            dove = posto(archivio.get_parent())
            self.messaggio(_('«{}» creato').format(op.nome(archivio)), _('Si trova sulla scrivania') if dove == _('Scrivania')
                           else _('Si trova in {}').format(dove), _('Mostra'), lambda: self.mostra([archivio]))
        return esito

    def trasferisci(self, cosa, file, dest):
        verbo, frase = (_('Copia'), ngettext('{} copiato in {}', '{} copiati in {}', len(file))) if cosa == 'copia' \
            else (_('Spostamento'), ngettext('{} spostato in {}', '{} spostati in {}', len(file)))
        if not file or (cosa == 'sposta' and all(f.get_parent() and f.get_parent().equal(dest) for f in file)):
            return
        titolo = frase.format(dialoghi._quanti_nomi(file), posto(dest))
        da = posto(file[0].get_parent())

        def poi(esito):
            self.finita(verbo, esito)
            if esito.passi and not esito.errori and not esito.annullata:
                self.messaggio(titolo, f'{da} → {posto(dest)}', _('Annulla'), self._ultima())
            return True
        self.lavora(_('{} di {} file').format(verbo, len(file)), lambda ann, avanza, conflitto, pausa, sbaglio: op.esegui(
            cosa, file, dest, conflitto, avanza, ann, pausa, sbaglio), verbo, poi, coda=True)

    def elimina(self, file):
        if file:
            quanti = _('«{}» non passerà dal cestino e non potrà essere recuperato.').format(op.nome(file[0])) if len(file) == 1 \
                else _('{} elementi non passeranno dal cestino e non potranno essere recuperati.').format(len(file))
            dialoghi.conferma(self, _('Eliminare definitivamente?'), quanti, _('Elimina'), lambda: self._elimina(file))

    def rinomina(self, file, nuovo):
        errore = op.errore_nome(nuovo)
        self.finita(_('Rinomina'), op.Esito(errori=[(file[0], errore)]) if errore else op.rinomina(file[:1], [nuovo]))

    def cartella(self, dove, punto):
        """Figma 48:4898. punto = «x,y» della scrivania: ding mette lì la nuova icona."""
        def fatto(nome):
            esito = op.crea(dove, nome)
            if esito.errori:
                return esito.errori[0][1]
            try:
                esito.passi[0][1].set_attribute_string('metadata::nautilus-drop-position', punto, op.LINK, None)
            except GLib.Error:
                pass  # Senza gvfs-metadata va nel primo posto libero.
            self.finita(_('Nuova cartella'), esito)
            return None
        dialoghi.nome(self, _('Nuova cartella'), op.libero(dove.get_child(_('Senza titolo'))).get_basename(), _('Crea'), fatto)

    def raccogli(self, file):
        dove = file[0].get_parent()

        def fatto(nome):
            nata = op.crea(dove, nome)
            if nata.errori:
                return nata.errori[0][1]

            def lavoro(ann, avanza, conflitto, pausa, sbaglio):
                esito = op.esegui('sposta', file, nata.passi[0][1], conflitto, avanza, ann, pausa, sbaglio)
                esito.passi[:0] = nata.passi
                return esito
            self.lavora(_('Spostamento'), lavoro, _('Nuova cartella'), coda=True)
            return None
        dialoghi.nome(self, _('Nuova cartella con la selezione'), op.libero(dove.get_child(_('Nuova cartella'))).get_basename(),
                      _('Crea'), fatto)

    def mostra(self, file):
        for cartella in {f.get_parent().get_uri(): f.get_parent() for f in file if f.get_parent()}.values():
            finestra = Finestra(self.app, cartella)
            finestra.present()
            finestra.scheda().scegli({f.get_uri() for f in file if f.get_parent() and f.get_parent().equal(cartella)})

    def apri_con(self, file):
        self.infos = [m.info_di(f) for f in file]
        dialoghi.apri_con(self, self.infos[0])

    def proprieta(self, file):
        mount = dischi.montato(file[0])
        if mount and len(file) == 1:
            self.proprieta_disco(mount, mount.get_volume())
        else:
            dialoghi.proprieta(self, file)

    def smonta(self, file, espelli):
        mount = dischi.montato(file[0])
        if not mount:
            return
        nome = mount.get_name()

        def fatto(errore):
            if errore:
                dialoghi.errori(self, _('Non è riuscito'), [(file[0], op.spiega(errore))])
            elif espelli:
                self.messaggio(_('«{}» può essere rimosso').format(nome), _('Il dispositivo è stato espulso in sicurezza'), _('Chiudi'))
            else:
                self.messaggio(_('«{}» smontato').format(nome), _('Lo ritrovi in File, tra le posizioni'), _('Chiudi'))
        dischi.smonta(self, mount, espelli, fatto)

    def formatta(self, file):
        mount = dischi.montato(file[0])
        volume = mount and mount.get_volume()
        if volume:
            self.dischi_di_sistema(volume.get_identifier('unix-device'))

    def dischi_di_sistema(self, dispositivo):
        """Il pulsante Formatta… di Proprietà."""
        def fatto(nome, luogo):
            self.messaggio(_('Formattazione completata'), _('«{}» è pronto all’uso').format(nome), _('Apri') if luogo else _('Chiudi'),
                           lambda: luogo and self.app._apri(Gio.File.new_for_path(luogo)))
        dischi.formatta(self, dispositivo, fatto)


class Scrivania:
    def __init__(self, app):
        self.app = app
        self.ospite = o = Ospite(app, lambda *cose: self.messaggio(*cose))
        self.cose = {
            'sposta': lambda f, dove: o.trasferisci('sposta', f, Gio.File.new_for_uri(dove)),
            'copia': lambda f, dove: o.trasferisci('copia', f, Gio.File.new_for_uri(dove)),
            'cestina': lambda f, _: o._cestina(f), 'elimina': lambda f, _: o.elimina(f),
            'rinomina': o.rinomina, 'comprimi': lambda f, _: dialoghi.comprimi(o, f),
            'estrai': lambda f, _: o.estrai(f, f[0].get_parent()), 'raccogli': lambda f, _: o.raccogli(f),
            'cartella': lambda f, punto: o.cartella(f[0], punto),
            'collega': lambda f, dove: o.finita(_('Collegamento'), op.collega(f, Gio.File.new_for_uri(dove))),
            'mostra': lambda f, _: o.mostra(f), 'apri-con': lambda f, _: o.apri_con(f),
            'proprieta': lambda f, _: o.proprieta(f), 'smonta': lambda f, _: o.smonta(f, False),
            'espelli': lambda f, _: o.smonta(f, True), 'formatta': lambda f, _: o.formatta(f),
        }
        self.senza_file = {'annulla': lambda: o._storia(False), 'ripeti': lambda: o._storia(True),
                           'svuota': o.svuota_cestino}
        chiedi = Gio.SimpleAction.new('scrivania', GLib.VariantType('(sass)'))
        chiedi.connect('activate', self._chiede)
        self.stato = Gio.SimpleAction.new_stateful('scrivania-storia', None, GLib.Variant('(ss)', ('', '')))
        app.add_action(chiedi)
        app.add_action(self.stato)
        # Cambia anche da un altro filo e dalle finestre di File: la storia è una sola.
        app.storia.cambiata = lambda: GLib.idle_add(lambda: self._aggiorna() and None)
        self.acceso = False

    def _aggiorna(self):
        s = self.app.storia
        self.stato.set_state(GLib.Variant('(ss)', tuple(p[-1][0] if p else '' for p in (s.indietro, s.avanti))))

    def _chiede(self, _azione, dati):
        cosa, indirizzi, altro = dati.unpack()
        if not self.acceso:
            # shortcut: da qui File resta in memoria, sennò perderebbe Annulla; se pesa, chiuderlo dopo un'ora fermo.
            self.acceso = True
            self.app.hold()
        file = [Gio.File.new_for_uri(i) for i in indirizzi]
        if cosa in self.senza_file:
            self.senza_file[cosa]()
        elif cosa in self.cose and file:
            try:
                self.cose[cosa](file, altro)
            except GLib.Error as errore:
                dialoghi.errori(self.ospite, _('Non è riuscito'), [(file[0], op.spiega(errore))])

    def messaggio(self, titolo, sotto, pulsante='', premuto=None):
        """Lo mostra la Shell per 8 secondi e risponde se il pulsante è stato premuto."""
        def risposta(bus, esito):
            try:
                if bus.call_finish(esito).unpack()[0] and premuto:
                    premuto()
            except GLib.Error as errore:
                print(_('Messaggio non mostrato: {}').format(errore.message))
        self.app.get_dbus_connection().call(
            'org.gnome.Shell', '/org/frentani/Messaggio', 'org.frentani.Messaggio', 'Mostra',
            GLib.Variant('(sss)', (titolo, sotto, pulsante or '')), GLib.VariantType('(b)'),
            Gio.DBusCallFlags.NO_AUTO_START, 60000, None, risposta)
