"""Traduzioni: l'italiano è nel codice, le altre lingue nel catalogo «frentani»."""
import gettext
from pathlib import Path

# Il catalogo sta accanto alle app costruite (…/apps → …/share/locale). Dai sorgenti non c'è: resta l'italiano.
_CARTELLA = Path(__file__).resolve().parents[1] / 'share/locale'


def _(testo):
    return gettext.translation('frentani', _CARTELLA, fallback=True).gettext(testo)


def ngettext(uno, molti, n):
    return gettext.translation('frentani', _CARTELLA, fallback=True).ngettext(uno, molti, n)
