"""Le Shell di prova: ogni gruppo di parti gira in una sua, dalla stessa costruzione."""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import costruisci
import profilo


def prepara_build(cartella, sonda):
    costruisci.costruisci(cartella)
    prove = cartella / 'overlay/ui/frentani_prove'
    prove.mkdir()
    for file in (costruisci.RADICE / 'prove').glob('sonda*.js'):
        shutil.copy(file, prove)
    with open(cartella / 'overlay/ui/main.js', 'a') as main:
        main.write(f"import * as Sonda from './frentani_prove/{sonda}.js';\nSonda.avvia();\n")


def gira(base, build, parti, schermo='1920x1080', altre_shell=(), prepara=None, secondi=120, **env_piu):
    # Ognuna ha la sua copia: all'avvio "ding" chiude i processi con lo stesso percorso.
    shutil.copytree(build, base / 'build', symlinks=True)
    env, comando = profilo.prepara(base, base / 'build', app_di_prova=True, altre_shell=altre_shell,
                                   finestra=costruisci.RADICE / 'prove/finestra.js')
    if prepara:
        prepara(base)
    env.update(FRENTANI_SONDA=str(base), FRENTANI_RADICE=str(costruisci.RADICE), FRENTANI_PARTI=parti, LANGUAGE='it',
               **env_piu)
    registro = profilo.esegui_senza_schermo(env, comando, base / 'registro.txt', secondi=secondi, schermo=schermo)
    assert (base / 'stato.json').is_file(), f'{parti}: {registro[-4000:]}'
    return json.loads((base / 'stato.json').read_text()), registro


def gira_gruppi(base, sonda, gruppi, foto, **altro):
    """gruppi: [(nome, parti, schermo)]; dentro un gruppo l'ordine conta. foto: come si chiamano le copie degli scatti.
    Torna {nome: esiti, 'registro': tutti i registri}.
    Due alla volta: ognuna usa 27 dei 128 osservatori inotify dell'utente, e finirli guasterebbe i programmi aperti."""
    prepara_build(base / 'build', sonda)
    with ThreadPoolExecutor(2) as insieme:
        fatti = list(insieme.map(lambda g: gira(base / g[0], base / 'build', *g[1:], **altro), gruppi))
    for nome, *_ in gruppi:
        for scatto in (base / nome).glob('*.png'):
            shutil.copy(scatto, costruisci.RADICE / 'prove' / foto.format(nome, scatto.name))
    return {**{g[0]: stato for g, (stato, _) in zip(gruppi, fatti, strict=True)},
            'registro': '\n\n'.join(registro for _, registro in fatti)}


def circa(vero, atteso, tolleranza=2):
    return all(abs(v - a) <= tolleranza for v, a in zip(vero, atteso, strict=True))
