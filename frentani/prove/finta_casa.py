"""Una casa finta con Steam, Lutris, Heroic e cartelle personali: mai i dati veri."""
import json
import sqlite3
import struct
from pathlib import Path


def appinfo(cartella, app):
    """I file appcache/appinfo di Steam: {appid: (nome, tipo, sviluppatore)}, uno per file."""
    cartella.mkdir(parents=True, exist_ok=True)
    chiavi = ['appinfo', 'appid', 'common', 'name', 'type', 'extended', 'developer']

    def testo(chiave, valore):
        return b'\x01' + struct.pack('<I', chiavi.index(chiave)) + valore.encode() + b'\0'

    def mappa(chiave, dentro):
        return b'\x00' + struct.pack('<I', chiavi.index(chiave)) + dentro + b'\x08'
    for n, (appid, (nome, tipo, chi)) in enumerate(app.items()):
        corpo = b'#' * 20 + mappa('appinfo', b'\x02' + struct.pack('<Ii', 1, appid)
                                  + mappa('common', testo('name', nome) + testo('type', tipo))
                                  + mappa('extended', testo('developer', chi))) + b'\x08'
        parole = b''.join(c.encode() + b'\0' for c in chiavi)
        testa = struct.pack('<11I', 0x0756442a, 1, n, 256, 1, 80, len(chiavi), len(parole), len(corpo), 0, 0)
        indice = struct.pack('<3I', appid, 0, len(corpo)).ljust(80, b'\0')
        (cartella / f'appinfo_{n:02x}.vdf').write_bytes(testa + indice + parole + corpo)


def manifesto(steamapps, appid, nome, stato=4, **altro):
    steamapps.mkdir(parents=True, exist_ok=True)
    campi = {'appid': appid, 'name': nome, 'StateFlags': stato, 'installdir': nome, 'LastPlayed': 1797771521,
             'SizeOnDisk': 12762096851, **altro}
    (steamapps / f'appmanifest_{appid}.acf').write_text(
        '"AppState"\n{\n' + ''.join(f'\t"{k}"\t\t"{v}"\n' for k, v in campi.items())
        + '\t"UserConfig"\n\t{\n\t\t"language"\t\t"italian"\n\t}\n}\n')
    (steamapps / 'common' / nome).mkdir(parents=True, exist_ok=True)


def immagine(file, colore=(36, 66, 122), larga=300, alta=450):
    from PIL import Image
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.new('RGB', (larga, alta), colore).save(file)


def steam(casa, altro_disco=None):
    radice = casa / '.steam/debian-installation'
    dischi = [radice, *([altro_disco] if altro_disco else [])]
    (radice / 'steamapps').mkdir(parents=True)
    (radice / 'steamapps/libraryfolders.vdf').write_text('"libraryfolders"\n{\n' + ''.join(
        f'\t"{n}"\n\t{{\n\t\t"path"\t\t"{d}"\n\t\t"apps"\n\t\t{{\n\t\t\t"{30 if n else 10}"\t\t"1"\n\t\t}}\n\t}}\n'
        for n, d in enumerate(dischi)) + '}\n')
    app = {10: ('Cima', 'Game', 'Studio Uno'), 20: ('Passeggiata', 'game', 'Studio Due'), 30: ('Lontano', 'Game', 'Studio Tre'),
           40: ('Proton 11.0', 'Tool', ''), 50: ('Sfondi vivi', 'Application', 'Altri'), 60: ('In arrivo', 'Game', 'Valve')}
    appinfo(radice / 'appcache/appinfo', app)
    for appid in (10, 20, 40, 50):
        manifesto(radice / 'steamapps', appid, app[appid][0])
    manifesto(radice / 'steamapps', 60, 'In arrivo', 1026, BytesToDownload=200, BytesDownloaded=126)
    manifesto(radice / 'steamapps', 70, 'Steam Linux Runtime 9')  # senza scheda: lo ferma il nome
    if altro_disco:
        manifesto(altro_disco / 'steamapps', 30, 'Lontano')
    immagine(radice / 'appcache/librarycache/10/library_600x900.jpg', (192, 53, 43))
    immagine(radice / 'appcache/librarycache/20/0a1b/library_capsule.jpg', (79, 122, 90))
    conti = radice / 'userdata/123/config/localconfig.vdf'
    conti.parent.mkdir(parents=True)
    conti.write_text('"UserLocalConfigStore"\n{\n"Software"\n{\n"Valve"\n{\n"Steam"\n{\n"apps"\n{\n"10"\n{\n'
                     '"LastPlayed" "1797771521"\n"Playtime" "863"\n}\n}\n}\n}\n}\n}\n')
    return radice


def lutris(casa):
    radice = casa / '.local/share/lutris'
    (radice / 'games').mkdir(parents=True)
    with sqlite3.connect(radice / 'pga.db') as db:
        db.execute('CREATE TABLE games (id INTEGER PRIMARY KEY, name TEXT, slug TEXT, runner TEXT, directory TEXT, '
                   'installed INTEGER, lastplayed INTEGER, playtime REAL, configpath TEXT, service TEXT, service_id TEXT)')
        db.executemany('INSERT INTO games VALUES (?,?,?,?,?,?,?,?,?,?,?)', [
            (1, 'Installatore', 'inst', 'wine', '', 1, 0, 0, 'inst-1', None, None),
            (2, 'Vecchia Gloria', 'vecchia', 'wine', '/giochi/vecchia', 1, 1797000000, 2.5, 'vecchia-2', None, None),
            (3, 'Solo comprato', 'solo', 'wine', '', 0, 0, 0, '', None, None),
            (4, 'Cima', 'cima', 'steam', '', 1, 0, 0, 'cima-4', 'steam', '10')])
    db.close()
    (radice / 'games/inst-1.yml').write_text(
        'game:\n  exe: /casa/Un Nome Molto Lungo Che Va A Capo/Un Altro Nome Molto\n    Lungo/setup.exe\n')
    (radice / 'games/vecchia-2.yml').write_text('game:\n  exe: /giochi/vecchia/gloria.exe\n')
    return radice


def heroic(casa):
    radice = casa / '.config/heroic'
    (radice / 'legendaryConfig/legendary').mkdir(parents=True)
    (radice / 'gog_store').mkdir()
    (radice / 'store_cache').mkdir()
    (radice / 'legendaryConfig/legendary/installed.json').write_text(json.dumps({
        'Quaglia': {'title': 'Quaglia', 'install_path': str(casa / 'q'), 'install_size': 5, 'is_dlc': False},
        'Extra': {'title': 'Extra', 'install_path': str(casa / 'q'), 'is_dlc': True}}))
    (radice / 'gog_store/installed.json').write_text(json.dumps({'installed': [
        {'appName': '777', 'install_path': str(casa / 'g/Castello'), 'install_size': '3 GiB', 'is_dlc': False}]}))
    (radice / 'store_cache/gog_library.json').write_text(json.dumps({'games': [{'app_name': '777', 'title': 'Il Castello'}]}))
    return radice


def programma(file, testo='#!/bin/sh\nexit 0\n'):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(testo)
    file.chmod(0o755)
    return file


def cartelle(casa):
    programma(casa / 'Games/Isola/avvia.sh')
    programma(casa / 'Games/Torre/torre.x86_64')
    programma(casa / 'Games/Torre/setup.sh')
    programma(casa / 'Games/Volpe.AppImage')
    (casa / 'Games/vuota').mkdir()
    (casa / 'Games/umu/umu-default').mkdir(parents=True)
    return Path(casa / 'Games')
