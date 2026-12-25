"""Attacca e stacca il nostro tema alle altre app. Lo usano le prove (strumenti/profilo.py) e
Impostazioni › Aspetto. I fogli dell'utente restano: cambia solo la riga nostra."""
import json
from pathlib import Path

TEMA = Path(__file__).resolve().parents[1] / 'tema'
SEGNO = '/* Frentani */'
RIGA = f'@import url("{(TEMA / "gtk-4.0.css").as_uri()}"); {SEGNO}\n'
COLLEGATI = (('gtksourceview', 'gtksourceview-5/styles'), ('ptyxis', 'org.gnome.Ptyxis/palettes'),
             ('gtk-3.0', 'themes/Frentani/gtk-3.0'))
PTYXIS = 'org.gnome.Ptyxis'
# (schema, chiave, valore nostro)
CHIAVI = (('org.gnome.desktop.interface', 'gtk-theme', 'Frentani'), ('org.gnome.TextEditor', 'style-scheme', 'frentani'),
          (PTYXIS, 'default-profile-uuid', 'frentani'))
# Nella sessione Frentani i nostri sono anche i valori predefiniti: per spegnerli serve un altro nome.
SPENTI = {'gtk-theme': 'Yaru', 'style-scheme': 'Adwaita', 'default-profile-uuid': ''}


def _foglio(config):
    f = Path(config) / 'gtk-4.0/gtk.css'
    return f, f.read_text(errors='surrogateescape') if f.exists() else ''


def _nostra(riga):
    return riga.startswith('@import') and (SEGNO in riga or riga.strip() == RIGA.replace(SEGNO, '').strip())


def attaccato(config):
    return any(_nostra(r) for r in _foglio(config)[1].splitlines())


def _scrivi(config, prima):
    foglio, vecchio = _foglio(config)
    nuovo = prima + ''.join(r for r in vecchio.splitlines(True) if not _nostra(r))
    if nuovo:
        foglio.parent.mkdir(parents=True, exist_ok=True)
        foglio.write_text(nuovo, errors='surrogateescape')
    elif foglio.exists():
        foglio.unlink()


def attacca(config, dati):
    """Una riga @import in testa al foglio di GTK 4, e collegamenti per GTK 3, editor e terminale."""
    _scrivi(config, RIGA)
    for nostro, posto in COLLEGATI:
        cartella = Path(dati) / posto
        cartella.mkdir(parents=True, exist_ok=True)
        for file in (TEMA / nostro).iterdir():
            copia = cartella / file.name
            if copia.is_symlink() and not copia.exists():
                copia.unlink()  # porta a una copia di Frentani che non c'è più
            if not copia.exists():
                copia.symlink_to(file)


def stacca(config, dati):
    _scrivi(config, '')
    for nostro, posto in COLLEGATI:
        cartella = Path(dati) / posto
        for file in (TEMA / nostro).iterdir():
            copia = cartella / file.name
            if copia.is_symlink() and copia.resolve() == file:
                copia.unlink()
    for vuota in (Path(dati) / 'themes/Frentani/gtk-3.0', Path(dati) / 'themes/Frentani'):
        if vuota.is_dir() and not any(vuota.iterdir()):
            vuota.rmdir()


# Le chiavi che scelgono il tema. Quelle di prima stanno in un file, per poterle rimettere.

def _casa(schema, percorso=None):
    from gi.repository import Gio
    trovato = Gio.SettingsSchemaSource.get_default().lookup(schema, True)
    return trovato and Gio.Settings.new_full(trovato, None, percorso)


def _di_prima(config):
    try:
        return json.loads((Path(config) / 'frentani/tema-prima.json').read_text())
    except (OSError, ValueError):
        return {}


def metti_chiavi(config):
    prima = _di_prima(config)
    for schema, chiave, nostro in CHIAVI:
        casa = _casa(schema)
        if casa and casa.get_string(chiave) != nostro:
            scelto = casa.get_user_value(chiave)
            prima[f'{schema} {chiave}'] = scelto and scelto.get_string()
            casa.set_string(chiave, nostro)
    ptyxis = _casa(PTYXIS)
    if ptyxis:  # un profilo in più: quelli dell'utente non si toccano
        profilo = _casa(PTYXIS + '.Profile', '/org/gnome/Ptyxis/Profiles/frentani/')
        profilo.set_string('label', 'Frentani')
        profilo.set_string('palette', 'frentani')
        altri = ptyxis.get_strv('profile-uuids')
        if 'frentani' not in altri:
            ptyxis.set_strv('profile-uuids', [*altri, 'frentani'])
    if prima:
        file = Path(config) / 'frentani/tema-prima.json'
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(prima))


def rimetti_chiavi(config):
    prima = _di_prima(config)
    for schema, chiave, nostro in CHIAVI:
        casa = _casa(schema)
        if casa and casa.get_string(chiave) == nostro:  # se l'utente l'ha cambiata dopo, vale la sua
            suo = prima.get(f'{schema} {chiave}')
            casa.set_string(chiave, suo) if suo is not None else casa.reset(chiave)
            if casa.get_string(chiave) == nostro:
                casa.set_string(chiave, SPENTI[chiave])
    ptyxis = _casa(PTYXIS)
    if ptyxis:
        ptyxis.set_strv('profile-uuids', [u for u in ptyxis.get_strv('profile-uuids') if u != 'frentani'])
    (Path(config) / 'frentani/tema-prima.json').unlink(missing_ok=True)
