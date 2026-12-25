"""Confronta i testi delle schermate di Impostazioni nel catalogo con quelli che l'app mostra davvero.
Uso: python3 confronta_catalogo.py CARTELLA   (stampa schermata per schermata ciò che non si trova)"""
import json
import re
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
CATALOGO = QUI.parents[1] / 'Specifiche/catalogo'
FUORI = {'Steam', 'Cloud', 'Schermata catturata', 'Aggiornamenti pronti', 'Aggiungi orologi mondiali…', 'Seleziona una località meteo',
         'Didascalia', 'Biblioteca', 'Tastiera', 'Controller', 'Cuffie'}  # in scelta.md: altre aree, o dispositivi d'esempio


def semplice(t):
    return re.sub(r'[\s ]+', ' ', re.sub(r'[‹›▾•]', '', t.replace('‑', '-').replace("'", '’'))).strip().lower().rstrip('.:…')


def schermate():
    """[(titolo, id, [testi])]: solo i testi, senza i collegamenti della barra laterale."""
    for file in ('impostazioni.md', 'scelta.md'):
        for pezzo in re.split(r'^## ', (CATALOGO / file).read_text(), flags=re.M)[2:]:
            titolo, _, corpo = pezzo.partition('\n')
            if file == 'scelta.md' and titolo.strip() in FUORI:
                continue
            ident = re.search(r'\[`([\d:]+)`\]', corpo)
            testi, sezione = [], ''
            for r in corpo.splitlines():
                if r.startswith('**'):
                    sezione = r.strip('*')
                elif r.startswith('- ') and sezione != 'Riquadri':
                    r = re.sub(r' \[levetta/scelta\]|`[^`]*`', '', r[2:].split(' → ')[0])
                    testi += [t.strip() for t in re.split(r' \| | / ', r) if t.strip() and '‹Velo›' not in t]
            yield titolo.strip(), ident and ident[1], testi


def confronta(visto, codice):
    mostrati = {semplice(t) for testi in visto.values() for t in testi}
    codice = semplice(codice)
    for titolo, ident, testi in schermate():
        mancano = [t for t in dict.fromkeys(testi) if semplice(t) and semplice(t) not in mostrati
                   and not (len(semplice(t)) > 12 and any(semplice(t) in m for m in mostrati))]
        yield titolo, ident, [t for t in mancano if semplice(t) not in codice], [t for t in mancano if semplice(t) in codice]


def raccogli(cartella):
    import banco
    from servizi_finti import servizi
    with servizi(Path(cartella) / 'bus') as (env, _):
        return banco.esegui('impostazioni', QUI / 'passi_catalogo.py', cartella, 'raccogli', env_piu=env, secondi=170)


if __name__ == '__main__':
    sys.path[:0] = [str(QUI), str(QUI.parent / 'strumenti')]
    cartella = Path(sys.argv[1])
    visto = raccogli(cartella)
    (cartella / 'visto.json').write_text(json.dumps(visto, ensure_ascii=False, indent=1))
    codice = ' '.join(f.read_text() for f in (QUI.parent / 'apps/impostazioni').glob('*.py'))
    for titolo, ident, assenti, nel_codice in confronta(visto, codice):
        if assenti or nel_codice:
            print(f'{titolo} {ident}: ' + ' ; '.join(assenti) + (f'   [solo nel codice: {" ; ".join(nel_codice)}]' if nel_codice else ''))
