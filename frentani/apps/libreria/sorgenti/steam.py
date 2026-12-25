"""Steam: librerie, manifesti e tempi di gioco."""
import re

from . import Esito, Gioco
from . import vdf
from testi import _

FLATPAK = 'com.valvesoftware.Steam'
RADICI = ('.steam/debian-installation', '.local/share/Steam', '.steam/steam', f'.var/app/{FLATPAK}/.local/share/Steam',
          'snap/steam/common/.local/share/Steam')
GIOCABILI = {'game', 'demo', 'beta', 'mod'}
STRUMENTI = re.compile(r'^(Proton\b|Steam Linux Runtime|Steamworks |SteamVR\b)|Redistributable', re.I)
COMPLETO = 4               # bit di StateFlags: installazione finita


def copertina(radice, appid):
    cartella = radice / 'appcache/librarycache'
    for nome in (f'{appid}/library_600x900.jpg', f'{appid}/library_capsule.jpg', f'{appid}/*/library_600x900.jpg',
                 f'{appid}/*/library_capsule.jpg', f'{appid}_library_600x900.jpg'):
        if trovata := next(iter(sorted(cartella.glob(nome))), None):
            return str(trovata)
    return ''


def _tempi(radice):
    """{appid: (minuti, ultima partita)} di chi ha usato questo Steam."""
    esito = {}
    for file in radice.glob('userdata/*/config/localconfig.vdf'):
        dove = vdf.leggi(file)
        for passo in ('userlocalconfigstore', 'software', 'valve', 'steam', 'apps'):
            dove = dove.get(passo) if isinstance(dove, dict) else None
        for appid, voce in (dove or {}).items():
            if isinstance(voce, dict):
                minuti, ultima = esito.get(appid, (0, 0))
                esito[appid] = (max(minuti, intero(voce.get('playtime'))), max(ultima, intero(voce.get('lastplayed'))))
    return esito


def intero(valore):
    return int(valore) if str(valore).isdigit() else 0


def cerca(casa):
    radici = []
    for nome in RADICI:
        vera = (casa / nome).resolve()
        if (vera / 'steamapps').is_dir() and vera not in radici:
            radici.append(vera)
    if not radici:
        return Esito(stato=_('non installato'))
    esito, trovati, assenti = Esito(), {}, set()
    for radice in radici:
        comando = ['flatpak', 'run', FLATPAK] if FLATPAK in radice.parts else ['steam']
        dischi = [radice]
        for voce in vdf.leggi(radice / 'steamapps/libraryfolders.vdf').get('libraryfolders', {}).values():
            if isinstance(voce, dict) and isinstance(voce.get('path'), str):
                disco = type(radice)(voce['path'])
                if (disco / 'steamapps').is_dir():
                    if disco.resolve() not in dischi:
                        dischi.append(disco.resolve())
                else:
                    apps = voce.get('apps')
                    assenti |= {f'steam:{a}' for a in apps} if isinstance(apps, dict) else set()
        tempi = _tempi(radice)
        manifesti = []
        for disco in dischi:
            esito.osserva.append(disco / 'steamapps')
            manifesti += [(disco, vdf.leggi(f).get('appstate', {})) for f in sorted((disco / 'steamapps').glob('appmanifest_*.acf'))]
        schede = vdf.schede(radice / 'appcache/appinfo', {intero(m.get('appid')) for _d, m in manifesti})
        for disco, m in manifesti:
            appid, titolo = m.get('appid', ''), m.get('name', '')
            scheda = schede.get(intero(appid), {})
            tipo = str(scheda.get('common', {}).get('type', '')).lower()
            if not appid.isdigit() or not titolo or f'steam:{appid}' in trovati or (
                    tipo not in GIOCABILI if tipo else STRUMENTI.search(titolo)):
                continue
            if not intero(m.get('stateflags')) & COMPLETO:
                tutto = intero(m.get('bytestodownload'))
                esito.in_arrivo.append((titolo, intero(m.get('bytesdownloaded')) / tutto if tutto else 0))
                continue
            minuti, ultima = tempi.get(appid, (0, 0))
            trovati[f'steam:{appid}'] = Gioco(
                f'steam:{appid}', 'steam', titolo, [*comando, f'steam://rungameid/{appid}'],
                str(disco / 'steamapps/common' / m.get('installdir', '')), max(ultima, intero(m.get('lastplayed'))), minuti,
                intero(m.get('sizeondisk')) or None, str(scheda.get('extended', {}).get('developer', '')), copertina(radice, appid))
    esito.giochi = sorted(trovati.values(), key=lambda g: g.titolo.casefold())
    esito.scollegati = assenti - set(trovati)
    return esito
