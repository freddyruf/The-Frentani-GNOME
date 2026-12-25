"""Traduzioni: l'italiano è nel codice, le altre lingue nel catalogo «frentani»."""
import gettext
from pathlib import Path

# Il catalogo sta accanto alle app costruite (…/apps → …/share/locale). Dai sorgenti non c'è: resta l'italiano.
_CARTELLA = Path(__file__).resolve().parents[1] / 'share/locale'
_catalogo = gettext.translation('frentani', _CARTELLA, fallback=True)
_, ngettext = _catalogo.gettext, _catalogo.ngettext
