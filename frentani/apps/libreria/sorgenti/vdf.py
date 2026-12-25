"""I file di Steam: testo (vdf, acf) e le schede delle app (appcache/appinfo)."""
import re
import struct
from testi import _

PEZZO = re.compile(r'"((?:\\.|[^"\\])*)"|([{}])|//[^\n]*')


def testo(scritto):
    """Dizionario con le chiavi in minuscolo. Un file troncato dà quello che c'era."""
    radice, pila, chiave = {}, [], None
    qui = radice
    for trovato in PEZZO.finditer(scritto):
        parola, graffa = trovato.groups()
        if graffa == '{':
            pila.append(qui)
            qui = qui.setdefault(chiave, {}) if chiave is not None else qui
            chiave = None
        elif graffa == '}':
            if pila:
                qui = pila.pop()
        elif parola is not None:
            parola = re.sub(r'\\(.)', r'\1', parola)
            if chiave is None:
                chiave = parola.lower()
                qui.setdefault(chiave, {})
            else:
                qui[chiave], chiave = parola, None
    return radice


def leggi(file):
    try:
        return testo(file.read_text(errors='replace'))
    except OSError:
        return {}


def _mappa(dati, i, parole):
    esito = {}
    while dati[i] != 8:
        tipo, chiave = dati[i], parole[struct.unpack_from('<I', dati, i + 1)[0]]
        i += 5
        if tipo == 0:
            esito[chiave], i = _mappa(dati, i, parole)
        elif tipo == 1:
            fine = dati.index(b'\0', i)
            esito[chiave], i = dati[i:fine].decode(errors='replace'), fine + 1
        elif tipo == 2:
            esito[chiave], i = struct.unpack_from('<i', dati, i)[0], i + 4
        elif tipo == 7:
            esito[chiave], i = struct.unpack_from('<Q', dati, i)[0], i + 8
        else:
            raise ValueError(_('tipo {}').format(tipo))
    return esito, i + 1


def schede(cartella, voluti):
    """{appid: scheda} dai file appinfo_XX.vdf: testata di 44 byte, indice da 80 byte per app,
    nomi delle chiavi, poi le schede in forma binaria.
    shortcut: solo il formato 0x2a a 256 file (Steam di fine 2026); con il vecchio appinfo.vdf unico decide il nome."""
    esito = {}
    for file in sorted(cartella.glob('appinfo_*.vdf')):
        dati = file.read_bytes()
        try:
            segno, _u, _n, _q, quante, indice, _c, lunghe = struct.unpack_from('<8I', dati)
            if segno != 0x0756442a:
                continue
            inizio = 44 + indice
            parole = None
            for n in range(quante):
                appid, da, quanto = struct.unpack_from('<3I', dati, 44 + 80 * n)
                if appid not in voluti:
                    continue
                parole = parole or [p.decode(errors='replace') for p in dati[inizio:inizio + lunghe].split(b'\0')]
                corpo = inizio + lunghe + da
                scheda = _mappa(dati[corpo + 20:corpo + quanto], 0, parole)[0]
                esito[appid] = scheda.get('appinfo', scheda)
        except (struct.error, IndexError, ValueError):
            continue
    return esito
