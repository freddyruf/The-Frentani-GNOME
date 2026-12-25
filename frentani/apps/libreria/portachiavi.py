"""Le chiavi delle API, nel portachiavi di GNOME. Le funzioni aspettano: vanno chiamate in un thread."""
import gi

gi.require_version('Secret', '1')
from gi.repository import GLib, Secret  # noqa: E402
from testi import _  # noqa: E402

NOMI = {'steamgriddb': _('Chiave di SteamGridDB'), 'igdb-id': _('Client ID di Twitch (IGDB)'), 'igdb-segreto': _('Client Secret di Twitch (IGDB)')}
SCHEMA = Secret.Schema.new('org.frentani.Libreria', Secret.SchemaFlags.NONE, {'servizio': Secret.SchemaAttributeType.STRING})


def leggi():
    """{} se il portachiavi manca o è chiuso."""
    esito = {}
    for nome in NOMI:
        try:
            if valore := Secret.password_lookup_sync(SCHEMA, {'servizio': nome}, None):
                esito[nome] = valore
        except GLib.Error:
            return {}
    return esito


def scrivi(chiavi):
    """Salva o, se vuote, toglie. Restituisce il motivo se non riesce."""
    try:
        for nome, valore in chiavi.items():
            if valore:
                Secret.password_store_sync(SCHEMA, {'servizio': nome}, Secret.COLLECTION_DEFAULT,
                                           _('La mia libreria: {}').format(NOMI[nome]), valore, None)
            else:
                Secret.password_clear_sync(SCHEMA, {'servizio': nome}, None)
    except GLib.Error as errore:
        return errore.message
    return ''
