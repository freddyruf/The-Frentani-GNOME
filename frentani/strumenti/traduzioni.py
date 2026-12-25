"""Il catalogo «frentani»: estrae i testi (po/frentani.pot), aggiorna po/*.po e compila i .mo.

`python3 strumenti/traduzioni.py` dopo aver cambiato un testo. xgettext e msgfmt non sono
installati, e xgettext non leggerebbe i testi scritti dentro i ritocchi di costruisci.py.
"""
import ast
import re
import struct
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
PO = RADICE / 'po'
MARCHE = ('_', 'T_', 'N_')
# Che cosa sembra un testo da leggere: se è fuori da _() deve stare in po/non-tradurre.txt.
FRASE = re.compile(r'[A-ZÀ-Ú][a-zà-ù]|[a-zà-ù]{2,} +[a-zà-ùA-Z{(]|[àèéìòù]|[a-zà-ù] $|^ [a-zà-ù]'
                   r'|\{\}»? ?[a-zà-ù]{3}|[a-zà-ù]{3} ?«?\{\}')
JS = re.compile(r'''//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|\$\{(?:`[^`]*`|[^}`])*\}|[^`\\])*`'''
                r'''|(?<=[=(,:\[!&|?;{}])\s*/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[*])+/''', re.S)


def sorgenti():
    return [*sorted(RADICE.glob('apps/**/*.py')), RADICE / 'strumenti/costruisci.py',
            *sorted(RADICE.glob('shell/js/ui/frentani/*.js')), *sorted(RADICE.glob('estensioni/**/*.js'))]


def _python(sorgente):
    albero = ast.parse(sorgente)
    padri = {f: n for n in ast.walk(albero) for f in ast.iter_child_nodes(n)}
    for nodo in ast.walk(albero):
        padre = padri.get(nodo)
        if isinstance(nodo, ast.JoinedStr):
            testo = ''.join(v.value if isinstance(v, ast.Constant) else '{}' for v in nodo.values)
        elif isinstance(nodo, ast.Constant) and isinstance(nodo.value, str) and not isinstance(padre, ast.JoinedStr):
            testo = nodo.value
        else:
            continue
        if isinstance(padre, ast.Expr):  # docstring
            continue
        nome = getattr(padre.func, 'id', None) if isinstance(padre, ast.Call) else None
        if nome == 'ngettext':
            if nodo is padre.args[0]:
                yield testo, (testo, padre.args[1].value)
        elif nome in MARCHE:
            yield testo, testo
        elif re.search(r'\bT_\(\'', testo):  # pezzi di JavaScript nei ritocchi: «_» lì è quello di GNOME.
            yield from _javascript(testo, ('T_',))
        else:
            yield testo, None


def _javascript(sorgente, marche=MARCHE):
    plurale = None
    for pezzo in JS.finditer(sorgente):
        letterale = pezzo[0]
        if letterale[0] not in '\'"`':
            continue
        testo = (re.sub(r'\$\{.*?\}', '{}', letterale[1:-1], flags=re.S) if letterale[0] == '`'
                 else ast.literal_eval(letterale))
        prima = sorgente[max(0, pezzo.start() - 40):pezzo.start()]
        if plurale is not None:
            yield testo, (plurale, testo)
            plurale = None
        elif re.search(r'\bngettext\(\s*$', prima):
            plurale = testo
        elif re.search(r'(?<![\w.])(?:%s)\(\s*$|menuFrentani\.T_\(\s*$' % '|'.join(marche), prima):
            yield testo, testo
        else:
            yield testo, None


def testi():
    """(dentro, fuori): {messaggio: [file]} marcati e {testo che sembra da tradurre: file} non marcati."""
    dentro, fuori = {}, {}
    for file in sorgenti():
        nome = str(file.relative_to(RADICE))
        for testo, messaggio in (_python if file.suffix == '.py' else _javascript)(file.read_text()):
            if messaggio is not None:
                if nome not in dentro.setdefault(messaggio, []):
                    dentro[messaggio].append(nome)
            elif FRASE.search(testo):
                fuori.setdefault(testo, nome)
    return dentro, fuori


def esclusi():
    """I testi che restano come sono: nomi propri, chiavi, identificativi. Uno per riga, come in Python."""
    return {ast.literal_eval(r) for r in (PO / 'non-tradurre.txt').read_text().splitlines() if r[:1] in '\'"'}


def _citato(testo):
    return '"' + testo.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def leggi_po(file):
    """{msgid: msgstr}; per i plurali la chiave è (uno, molti) e il valore una tupla."""
    voci, parti, ultima = {}, {}, None
    for riga in [*file.read_text().splitlines(), '']:
        if riga.startswith('"'):
            parti[ultima] += ast.literal_eval(riga)
        elif riga.startswith('msg'):
            ultima, _, valore = riga.partition(' ')
            parti[ultima] = ast.literal_eval(valore)
        elif not riga and parti:
            if 'msgid_plural' in parti:
                voci[(parti['msgid'], parti['msgid_plural'])] = (parti['msgstr[0]'], parti['msgstr[1]'])
            else:
                voci[parti['msgid']] = parti['msgstr']
            parti = {}
    voci.pop('', None)  # L'intestazione.
    return voci


def scrivi_po(file, lingua, voci, origini):
    righe = ['msgid ""', 'msgstr ""', '"Content-Type: text/plain; charset=UTF-8\\n"',
             '"Plural-Forms: nplurals=2; plural=(n != 1);\\n"', *([f'"Language: {lingua}\\n"'] if lingua else [])]
    for messaggio, dove in origini.items():
        righe += ['', f'#: {" ".join(dove)}']
        if isinstance(messaggio, tuple):
            uno, molti = voci.get(messaggio, ('', ''))
            righe += [f'msgid {_citato(messaggio[0])}', f'msgid_plural {_citato(messaggio[1])}',
                      f'msgstr[0] {_citato(uno)}', f'msgstr[1] {_citato(molti)}']
        else:
            righe += [f'msgid {_citato(messaggio)}', f'msgstr {_citato(voci.get(messaggio, ""))}']
    file.write_text('\n'.join(righe) + '\n')


def aggiorna():
    origini = dict(sorted(testi()[0].items(), key=lambda v: str(v[0])))
    scrivi_po(PO / 'frentani.pot', '', {}, origini)
    for file in PO.glob('*.po'):
        scrivi_po(file, file.stem, leggi_po(file), origini)


def compila(cartella):
    """po/<lingua>.po → <cartella>/<lingua>/LC_MESSAGES/frentani.mo"""
    for file in PO.glob('*.po'):
        # L'intestazione dice a gettext la codifica e i plurali.
        voci = {b'': b'Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=(n != 1);\n'}
        for chiave, valore in leggi_po(file).items():
            if isinstance(chiave, tuple):
                chiave, valore = '\0'.join(chiave), '\0'.join(valore) if all(valore) else ''
            if valore:
                voci[chiave.encode()] = valore.encode()
        ordinate = sorted(voci.items())
        n = len(ordinate)
        inizio = 28 + 16 * n
        tabelle, dati = [], b''
        for colonna in (0, 1):
            for voce in ordinate:
                tabelle += [len(voce[colonna]), inizio + len(dati)]
                dati += voce[colonna] + b'\0'
        mo = Path(cartella) / file.stem / 'LC_MESSAGES/frentani.mo'
        mo.parent.mkdir(parents=True, exist_ok=True)
        mo.write_bytes(struct.pack(f'<7I{4 * n}I', 0x950412de, 0, n, 28, 28 + 8 * n, 0, 0, *tabelle) + dati)
    # Chi non usa l'italiano né una lingua del catalogo legge l'inglese.
    for lingua in Path('/usr/share/locale').iterdir():
        if lingua.name != 'it' and not (Path(cartella) / lingua.name).exists():
            (Path(cartella) / lingua.name).symlink_to('en')


if __name__ == '__main__':
    aggiorna()
