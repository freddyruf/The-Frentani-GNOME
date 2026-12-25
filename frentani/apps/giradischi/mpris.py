"""Le sorgenti MPRIS del bus di sessione."""
import os
from gi.repository import Gio, GLib

from . import logica

PREFISSO = 'org.mpris.MediaPlayer2.'
PERCORSO = '/org/mpris/MediaPlayer2'
RADICE = 'org.mpris.MediaPlayer2'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PROPRIETA = 'org.freedesktop.DBus.Properties'
ATTESA_MS = 2000


def ora():
    return GLib.get_monotonic_time() / 1e6


class Mpris:
    def __init__(self, cambiato):
        # Finché un'app non risponde non è una sorgente.
        self.sorgenti, self.attese = {}, {}
        self.cambiato = cambiato
        self.puo_alzare = {}
        # Aperto da avvia.py, ascolta la musica del desktop vero, fuori dalla finestra di prova.
        altro = os.environ.get('FRENTANI_BUS_MUSICA')
        self.bus = Gio.DBusConnection.new_for_address_sync(
            altro, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
            | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None,
        ) if altro else Gio.bus_get_sync(Gio.BusType.SESSION)
        self.bus.signal_subscribe('org.freedesktop.DBus', 'org.freedesktop.DBus', 'NameOwnerChanged',
                                  None, None, Gio.DBusSignalFlags.NONE, self._proprietario)
        self.bus.signal_subscribe(None, PROPRIETA, 'PropertiesChanged', PERCORSO,
                                  None, Gio.DBusSignalFlags.NONE, self._proprieta)
        self.bus.signal_subscribe(None, PLAYER, 'Seeked', PERCORSO,
                                  None, Gio.DBusSignalFlags.NONE, self._spostato)
        self.padroni = {}
        nomi = self.bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
                                  'org.freedesktop.DBus', 'ListNames', None, None,
                                  Gio.DBusCallFlags.NONE, ATTESA_MS, None).unpack()[0]
        for nome in nomi:
            self._nasce(nome)

    def _nasce(self, nome):
        # playerctld ripete le altre sorgenti.
        if not nome.startswith(PREFISSO) or nome == PREFISSO + 'playerctld':
            return

        def padrone(bus, risultato):
            try:
                self.padroni[bus.call_finish(risultato).unpack()[0]] = nome
            except GLib.Error:
                return
            self.attese[nome] = logica.Sorgente(nome=nome, app=nome[len(PREFISSO):])
            self._leggi(nome, RADICE)
            self._leggi(nome, PLAYER)

        self.bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                      'GetNameOwner', GLib.Variant('(s)', (nome,)), None,
                      Gio.DBusCallFlags.NONE, ATTESA_MS, None, padrone)

    def _leggi(self, nome, interfaccia):
        def fatto(bus, risultato):
            try:
                dati = bus.call_finish(risultato).unpack()[0]
            except GLib.Error:
                return  # non risponde: si riprova al prossimo segnale
            self._applica(nome, interfaccia, dati)

        self.bus.call(nome, PERCORSO, PROPRIETA, 'GetAll', GLib.Variant('(s)', (interfaccia,)),
                      None, Gio.DBusCallFlags.NONE, ATTESA_MS, None, fatto)

    def _applica(self, nome, interfaccia, dati):
        sorgente = self.sorgenti.get(nome) or self.attese.get(nome)
        if not sorgente:
            return
        if interfaccia == RADICE:
            sorgente.app = dati.get('Identity', sorgente.app)
            sorgente.puo_alzare = dati.get('CanRaise', sorgente.puo_alzare)
        else:
            sorgente.aggiorna(dati, ora())
            if self.attese.pop(nome, None):
                self.sorgenti[nome] = sorgente
        if nome in self.sorgenti:
            self.cambiato()

    def _proprietario(self, _bus, _mittente, _percorso, _interfaccia, _segnale, argomenti):
        nome, vecchio, nuovo = argomenti.unpack()
        if vecchio:
            self.attese.pop(nome, None)
            self.padroni.pop(vecchio, None)
            if self.sorgenti.pop(nome, None):
                self.cambiato()
        if nuovo:
            self._nasce(nome)

    def _proprieta(self, _bus, mittente, _percorso, _interfaccia, _segnale, argomenti):
        nome = self.padroni.get(mittente)
        if not nome:
            return
        interfaccia, cambiate, _tolte = argomenti.unpack()
        self._applica(nome, interfaccia, cambiate)
        # A pausa, ripresa e cambio brano la posizione va riletta.
        if interfaccia == PLAYER and ('PlaybackStatus' in cambiate or 'Metadata' in cambiate):
            self.rileggi_posizione(nome)

    def _spostato(self, _bus, mittente, _percorso, _interfaccia, _segnale, argomenti):
        nome = self.padroni.get(mittente)
        if nome:
            self._applica(nome, PLAYER, {'Position': argomenti.unpack()[0]})

    def rileggi_posizione(self, nome):
        self.leggi(nome, 'Position', lambda p: self._applica(nome, PLAYER, {'Position': p}))

    def processo(self, nome, pronto):
        self.bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
                      GLib.Variant('(s)', (nome,)), None, Gio.DBusCallFlags.NONE, ATTESA_MS, None,
                      lambda bus, risultato: self._arriva(bus, risultato, pronto))

    @staticmethod
    def _arriva(bus, risultato, pronto):
        try:
            valore = bus.call_finish(risultato).unpack()[0]
        except GLib.Error:
            return
        pronto(valore)

    def leggi(self, nome, proprieta, pronto):

        self.bus.call(nome, PERCORSO, PROPRIETA, 'Get', GLib.Variant('(ss)', (PLAYER, proprieta)), None,
                      Gio.DBusCallFlags.NONE, ATTESA_MS, None, lambda bus, risultato: self._arriva(bus, risultato, pronto))

    def comando(self, nome, metodo, parametri=None, interfaccia=PLAYER):
        self.bus.call(nome, PERCORSO, interfaccia, metodo, parametri, None,
                      Gio.DBusCallFlags.NONE, ATTESA_MS, None, lambda b, r: self._ignora(b, r))

    def imposta(self, nome, proprieta, valore):
        self.comando(nome, 'Set', GLib.Variant('(ssv)', (PLAYER, proprieta, valore)), PROPRIETA)

    def vai(self, sorgente, secondi):
        """SetPosition solo con durata e brano noti: altrimenti si sposterebbe un altro brano."""
        if not (sorgente.puo_cercare and not sorgente.diretta and sorgente.brano.startswith('/')):
            return
        secondi = min(max(secondi, 0), sorgente.durata)
        self.comando(sorgente.nome, 'SetPosition',
                     GLib.Variant('(ox)', (sorgente.brano, int(secondi * 1e6))))

    @staticmethod
    def _ignora(bus, risultato):
        try:
            bus.call_finish(risultato)
        except GLib.Error as errore:
            print(f'giradischi: {errore.message}')
