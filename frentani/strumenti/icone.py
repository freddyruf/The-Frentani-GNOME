"""Tema di icone Frentani, ricavato dai disegni di Icone/."""
import math
import re
import xml.etree.ElementTree as ET

SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)


def _numeri(testo):
    return [float(n) for n in re.findall(r'-?(?:\d*\.\d+|\d+)(?:e-?\d+)?', testo)]


def _arco(inizio, raggio, grande, verso, fine, passi=48):
    """Punti di un arco circolare SVG (i disegni non usano ellissi)."""
    (x1, y1), (x2, y2) = inizio, fine
    mx, my = (x1 - x2) / 2, (y1 - y2) / 2
    mezzo2 = mx * mx + my * my
    if not mezzo2:
        return []
    raggio = max(raggio, math.sqrt(mezzo2))
    k = math.sqrt(max(0.0, raggio * raggio - mezzo2) / mezzo2)
    if grande == verso:
        k = -k
    cx, cy = k * my + (x1 + x2) / 2, -k * mx + (y1 + y2) / 2
    a1 = math.atan2(y1 - cy, x1 - cx)
    delta = (math.atan2(y2 - cy, x2 - cx) - a1) % (2 * math.pi)
    if not verso:
        delta -= 2 * math.pi
    return [(cx + raggio * math.cos(a1 + delta * i / passi),
             cy + raggio * math.sin(a1 + delta * i / passi)) for i in range(1, passi + 1)]


def _spezzate(d):
    """Il percorso come elenco di (punti, chiuso)."""
    spezzate, punti = [], []
    x = y = 0.0

    def chiudi(chiusa):
        nonlocal punti
        if len(punti) > 1:
            spezzate.append((punti, chiusa))
        punti = []

    for comando, argomenti in re.findall(r'([A-Za-z])([^A-Za-z]*)', d):
        n = _numeri(argomenti)
        tipo, relativo = comando.upper(), comando.islower()
        if tipo == 'Z':
            if punti:
                x, y = punti[0]
                chiudi(True)
                punti = [(x, y)]
            continue
        passo = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'A': 7, 'Q': 4}[tipo]
        for i in range(0, len(n), passo):
            v = n[i:i + passo]
            ox, oy = (x, y) if relativo else (0.0, 0.0)
            if tipo == 'M' and i == 0:
                chiudi(False)
                x, y = ox + v[0], oy + v[1]
                punti = [(x, y)]
                continue
            if tipo in 'ML':
                x, y = ox + v[0], oy + v[1]
                punti.append((x, y))
            elif tipo == 'H':
                x = ox + v[0]
                punti.append((x, y))
            elif tipo == 'V':
                y = oy + v[0]
                punti.append((x, y))
            elif tipo == 'A':
                fine = (ox + v[5], oy + v[6])
                punti += _arco((x, y), v[0], bool(v[3]), bool(v[4]), fine)
                x, y = fine
            else:
                (ax, ay), (bx, by), (cx, cy) = (x, y), (ox + v[0], oy + v[1]), (ox + v[2], oy + v[3])
                for j in range(1, 25):
                    t = j / 24
                    punti.append(((1 - t) ** 2 * ax + 2 * (1 - t) * t * bx + t * t * cx,
                                  (1 - t) ** 2 * ay + 2 * (1 - t) * t * by + t * t * cy))
                x, y = cx, cy
    chiudi(False)
    return spezzate


def _f(v):
    return f'{v:.3f}'.rstrip('0').rstrip('.')


def _contorno(punti, chiuso, mezza, colore):
    """Un rettangolo per segmento, più le giunture: la loro unione è il tratto."""
    if chiuso:
        punti = punti + [punti[0]]

    def poligono(*angoli):
        d = 'M' + 'L'.join(f'{_f(x)} {_f(y)}' for x, y in angoli) + 'Z'
        return ET.Element(f'{{{SVG}}}path', d=d, fill=colore)

    forme, normali = [], []
    for (x1, y1), (x2, y2) in zip(punti, punti[1:]):
        lunghezza = math.hypot(x2 - x1, y2 - y1)
        if not lunghezza:
            continue
        nx, ny = -(y2 - y1) / lunghezza * mezza, (x2 - x1) / lunghezza * mezza
        normali.append(((x1, y1), (x2, y2), (nx, ny)))
        forme.append(poligono((x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                              (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)))
    seguenti = normali[1:] + (normali[:1] if chiuso else [])
    for (_, (x, y), (ax, ay)), (_, _, (bx, by)) in zip(normali, seguenti):
        # Spigolo vero: tondo. Passo di una curva: basta un triangolino, che alle
        # estremità non sporge.
        if (ax * bx + ay * by) / (mezza * mezza) < math.cos(math.radians(20)):
            forme.append(ET.Element(f'{{{SVG}}}circle', cx=_f(x), cy=_f(y),
                                    r=_f(mezza), fill=colore))
        else:
            for v in (1, -1):
                forme.append(poligono((x, y), (x + v * ax, y + v * ay), (x + v * bx, y + v * by)))
    return forme


def _anello(cx, cy, r, mezza, colore):
    def giro(raggio, verso):
        return (f'M{_f(cx - raggio)} {_f(cy)}'
                f'a{_f(raggio)} {_f(raggio)} 0 1 {verso} {_f(2 * raggio)} 0'
                f'a{_f(raggio)} {_f(raggio)} 0 1 {verso} {_f(-2 * raggio)} 0Z')
    d = giro(r + mezza, 1) + (giro(r - mezza, 0) if r > mezza else '')
    return ET.Element(f'{{{SVG}}}path', d=d, fill=colore)


def in_forme_piene(svg):
    radice = ET.fromstring(svg)
    nuova = ET.Element(radice.tag, radice.attrib)
    for elemento in radice:
        colore = elemento.attrib.pop('stroke', None)
        mezza = float(elemento.attrib.pop('stroke-width', 1)) / 2
        elemento.attrib.pop('stroke-linejoin', None)
        if colore is None or elemento.get('fill') != 'none':
            nuova.append(elemento)
        if colore is None:
            continue
        nome = elemento.tag.split('}')[1]
        if nome == 'circle':
            nuova.append(_anello(float(elemento.get('cx')), float(elemento.get('cy')),
                                 float(elemento.get('r')), mezza, colore))
        elif nome == 'path':
            for punti, chiuso in _spezzate(elemento.get('d')):
                nuova.extend(_contorno(punti, chiuso, mezza, colore))
        else:
            raise ValueError(f'tratto non previsto su <{nome}>')
    return ET.tostring(nuova, encoding='unicode')


# disegno Frentani -> nomi con cui il sistema lo chiede
TABELLE = {
    # Solo app di sistema: quelle installate da terzi tengono la loro icona (scelta dell'utente).
    'app': {
        'file': ['org.gnome.Nautilus', 'org.frentani.File'],
        'terminale': ['org.gnome.Ptyxis'],
        'impostazioni': ['org.gnome.Settings', 'org.frentani.Impostazioni'],
        'editor-testo': ['org.gnome.TextEditor'],
        'calcolatrice': ['org.gnome.Calculator'],
        'orologi': ['org.gnome.clocks'],
        'analizzatore-disco': ['org.gnome.baobab'],
        'caratteri': ['org.gnome.Characters'],
        'caratteri-tipografici': ['org.gnome.font-viewer'],
        'dischi': ['org.gnome.DiskUtility'],
        'registri': ['org.gnome.Logs'],
        'immagini': ['org.gnome.Loupe'],
        'documenti': ['org.gnome.Papers'],
        'password-chiavi': ['org.gnome.seahorse.Application'],
        'monitor-sistema': ['org.gnome.Sysprof', 'net.nokyan.Resources', 'org.frentani.Risorse'],
        'aiuto': ['org.gnome.Yelp'],
        'lingue': ['preferences-desktop-locale'],
        'tastiera-immissione': ['input-keyboard', 'ibus-setup'],
        'connessioni-rete': ['preferences-system-network'],
        'aggiornamenti': ['system-software-update'],
        'software': ['frentani-software'],
        'libreria-giochi': ['org.frentani.Libreria'],
        'libreria-riquadro': ['org.frentani.Libreria-riquadro'],
        'firmware': ['frentani-firmware'],
        'centro-sicurezza': ['frentani-centro-sicurezza'],
    },
    'luoghi-file': {
        'cartella': ['folder', 'inode-directory'],
        'cartella-documenti': ['folder-documents'],
        'cartella-scaricati': ['folder-download'],
        'cartella-musica': ['folder-music'],
        'cartella-immagini': ['folder-pictures'],
        'cartella-pubblica': ['folder-publicshare'],
        'cartella-modelli': ['folder-templates'],
        'cartella-video': ['folder-videos'],
        'cartella-scrivania': ['user-desktop'],
        'home': ['user-home'],
        'cestino': ['user-trash'],
        'cestino-pieno': ['user-trash-full'],
        'server-rete': ['network-server'],
        'disco': ['drive-harddisk'],
        'chiavetta-usb': ['drive-removable-media', 'media-removable'],
        'file-archivio': ['package-x-generic'],
        'file-audio': ['audio-x-generic'],
        'file-codice': ['text-x-script'],
        'file-eseguibile': ['application-x-executable'],
        'file-foglio-calcolo': ['x-office-spreadsheet'],
        'file-immagine': ['image-x-generic'],
        'file-pdf': ['application-pdf'],
        'file-presentazione': ['x-office-presentation'],
        'file-testo': ['text-x-generic'],
        'file-video': ['video-x-generic'],
    },
    'simboli': {disegno: nomi.split() for disegno, nomi in {
        'volume-alto': 'audio-volume-high', 'volume-medio': 'audio-volume-medium',
        'volume-basso': 'audio-volume-low', 'volume-muto': 'audio-volume-muted',
        'microfono': 'audio-input-microphone microphone-sensitivity-high',
        'microfono-muto': 'microphone-sensitivity-muted',
        'wifi': 'network-wireless network-wireless-signal-excellent',
        'wifi-spento': 'network-wireless-offline', 'rete-cablata': 'network-wired',
        'bluetooth': 'bluetooth-active', 'vpn': 'network-vpn',
        'modalita-aereo': 'airplane-mode', 'spegni': 'system-shutdown',
        'riavvia': 'system-reboot', 'esci': 'system-log-out', 'blocca': 'system-lock-screen',
        'luce-notturna': 'night-light', 'stile-scuro': 'dark-mode',
        'non-disturbare': 'notifications-disabled',
        'notifiche': 'preferences-system-notifications',
        'batteria-piena': 'battery-level-100', 'batteria-scarica': 'battery-level-10',
        'batteria-in-carica': 'battery-good-charging',
        'posizione': 'find-location location-services-active',
        'luminosita': 'display-brightness', 'ingranaggio': 'emblem-system preferences-system',
        'cerca': 'edit-find system-search', 'chiudi': 'window-close',
        'riduci': 'window-minimize', 'ingrandisci': 'window-maximize', 'menu': 'open-menu view-list',
        'altro': 'view-more', 'aggiungi': 'list-add', 'rimuovi': 'list-remove',
        'indietro': 'go-previous', 'avanti': 'go-next', 'su': 'go-up', 'giu': 'go-down',
        'riproduci': 'media-playback-start', 'pausa': 'media-playback-pause',
        'ferma': 'media-playback-stop', 'precedente': 'media-skip-backward',
        'successivo': 'media-skip-forward', 'registra': 'media-record',
        'aggiorna': 'view-refresh document-open-recent', 'copia': 'edit-copy', 'incolla': 'edit-paste',
        'elimina': 'edit-delete user-trash', 'modifica': 'document-edit', 'salva': 'document-save',
        'scarica': 'folder-download', 'conferma': 'object-select', 'avviso': 'dialog-warning',
        'errore': 'dialog-error', 'informazioni': 'dialog-information', 'preferito': 'starred',
        'utente': 'avatar-default', 'tastiera': 'input-keyboard', 'mouse': 'input-mouse',
        'stampante': 'printer', 'griglia': 'view-grid view-app-grid', 
        'colonne': 'frentani-colonne', 'galleria': 'frentani-galleria', 
        'disco': 'drive-harddisk', 'rete': 'network-workgroup', 'espelli': 'media-eject',
        'cartella': 'folder', 'cartella-nuova': 'folder-new',
        'documento': 'text-x-generic document-new', 'archivio': 'package-x-generic', 'taglia': 'edit-cut',
        'annulla': 'edit-undo', 'ripeti': 'edit-redo', 'processore': 'frentani-processore',
        'memoria': 'frentani-memoria', 'grafica': 'frentani-grafica', 'schermo': 'video-display',
        'colore': 'preferences-color', 'accessibilita': 'preferences-desktop-accessibility',
        'condividi': 'emblem-shared', 'schermata': 'camera-photo',
    }.items()},
}

CONTESTI = {'app': 'apps', 'luoghi-file': 'places', 'simboli': 'symbolic'}

# App la cui icona è un percorso fisso: il tema non basta.
PERCORSI_FISSI = {
    'snap-store_snap-store': 'frentani-software',
    'firmware-updater_firmware-updater': 'frentani-firmware',
    'desktop-security-center_desktop-security-center': 'frentani-centro-sicurezza',
}


def genera_tema(icone, uscita):
    tema = uscita / 'Frentani'
    sezioni = []
    for cartella, tabella in TABELLE.items():
        destinazione = tema / 'scalable' / CONTESTI[cartella]
        destinazione.mkdir(parents=True)
        for disegno, nomi in tabella.items():
            svg = (icone / cartella / f'{disegno}.svg').read_text()
            if cartella == 'simboli':
                svg = in_forme_piene(svg)
                nomi = [f'{nome}-symbolic' for nome in nomi]
            for nome in nomi:
                (destinazione / f'{nome}.svg').write_text(svg)
        sezioni.append(f'[scalable/{CONTESTI[cartella]}]\nSize=128\nMinSize=8\nMaxSize=512\n'
                       'Type=Scalable\n')
    cartelle = ','.join(f'scalable/{c}' for c in CONTESTI.values())
    (tema / 'index.theme').write_text(
        '[Icon Theme]\nName=Frentani\nComment=Desktop Frentani\n'
        f'Inherits=Yaru-dark,Yaru,Adwaita,hicolor\nDirectories={cartelle}\n\n'
        + '\n'.join(sezioni))


def sostituisci_percorsi(cartelle, uscita):
    """Copie dei .desktop con la nostra icona, da mettere davanti agli originali."""
    uscita.mkdir(parents=True, exist_ok=True)
    for app, nome in PERCORSI_FISSI.items():
        for cartella in cartelle:
            originale = cartella / f'{app}.desktop'
            if originale.is_file():
                testo = re.sub(r'(?m)^Icon=.*$', f'Icon={nome}', originale.read_text(), count=1)
                (uscita / originale.name).write_text(testo)
                break
