"""Quello che un disco cifrato o un server chiedono mentre si collegano (45:3524, 45:5806)."""
from gi.repository import Gio

from comune import Dialogo, campo, riga, tendina
from testi import _

RICORDA = [('no', Gio.PasswordSave.NEVER), (_('fino all’uscita'), Gio.PasswordSave.FOR_SESSION),
           (_('per sempre'), Gio.PasswordSave.PERMANENTLY)]


class Accesso(Gio.MountOperation):
    """Le password vanno a GVfs, che le tiene nel portachiavi: qui non si salva niente."""

    def __init__(self, finestra, disco=False):
        super().__init__()
        self.finestra, self.disco, self.dialogo = finestra, disco, None

    def _apri(self, titolo, spiega, corpo, pulsanti, fuoco=None):
        """Una risposta sola: chiudere con Esc vale Annulla."""
        esito = [Gio.MountOperationResult.ABORTED]

        def con(azione):
            def fai():
                azione()
                esito[0] = Gio.MountOperationResult.HANDLED
            return fai
        dialogo = self.dialogo = Dialogo(titolo, spiega, corpo, [
            (scritta, con(azione) if azione else None, tipo) for scritta, azione, tipo in pulsanti], fuoco=fuoco)
        dialogo.connect('closed', lambda *_: self.reply(esito[0]))
        dialogo.present(self.finestra)

    def do_ask_password(self, messaggio, utente, dominio, chiede):
        serve = Gio.AskPasswordFlags
        corpo, letti = [], {}

        def aggiungi(nome, chiave, widget):
            letti[chiave] = widget
            corpo.append(riga(nome, widget))
        if chiede & serve.ANONYMOUS_SUPPORTED:
            aggiungi(_('Entra come'), 'anonimo', tendina([_('Utente registrato'), _('Ospite')]))
        if chiede & serve.NEED_USERNAME:
            aggiungi(_('Nome utente'), 'utente', campo(utente or ''))
        if chiede & serve.NEED_DOMAIN:
            aggiungi(_('Dominio'), 'dominio', campo(dominio or ''))
        if chiede & serve.NEED_PASSWORD:
            aggiungi(_('Password'), 'parola', campo(password=True))
        if chiede & serve.SAVING_SUPPORTED:
            aggiungi(_('Ricorda'), 'ricorda', tendina([n for n, _ in RICORDA], 1))

        def ok():
            self.set_anonymous('anonimo' in letti and letti['anonimo'].get_selected() == 1)
            if 'utente' in letti:
                self.set_username(letti['utente'].get_text())
            if 'dominio' in letti:
                self.set_domain(letti['dominio'].get_text())
            if 'parola' in letti:
                self.set_password(letti['parola'].get_text())
            if 'ricorda' in letti:
                self.set_password_save(RICORDA[letti['ricorda'].get_selected()][1])
        vuoti = [letti[k] for k in ('utente', 'parola') if k in letti and not letti[k].get_text()]
        self._apri(_('Disco cifrato') if self.disco else _('Accesso richiesto'), messaggio.replace('\n', ' '), corpo,
                   [(_('Annulla'), None, ''), (_('Sblocca') if self.disco else _('Connetti'), ok, 'primario')],
                   vuoti[0] if vuoti else None)

    def do_ask_question(self, messaggio, scelte):
        titolo, _, spiega = messaggio.partition('\n')
        # GVfs mette per prima la risposta che va avanti: da noi sta a destra.
        self._apri(titolo, spiega, (), [
            (scritta, lambda n=n: self.set_choice(n), '' if n else 'primario')
            for n, scritta in reversed(list(enumerate(scelte)))])

    def do_aborted(self):
        if self.dialogo:
            self.dialogo.force_close()
