"""Conti, controlli e formati di Impostazioni. Niente GTK: si prova da solo."""
import base64
import datetime
import ipaddress
import json
import re
import unicodedata
from testi import _, ngettext


def durata(secondi, zero=_('Mai')):
    if not secondi:
        return zero
    ore, resto = divmod(int(secondi), 3600)
    minuti, s = divmod(resto, 60)
    if ore and not minuti:
        return ngettext('{} ora', '{} ore', ore).format(ore)
    if ore:
        return _('{} h {:02} min').format(ore, minuti)
    if minuti and not s:
        return ngettext('{} minuto', '{} minuti', minuti).format(minuti)
    if minuti:
        return _('{} min {} s').format(minuti, s)
    return _('{} secondi').format(s)


def ora_testo(numero):
    minuti = round(numero * 60) % 1440
    return f'{minuti // 60:02}:{minuti % 60:02}'


def ora_numero(testo):
    trovato = re.fullmatch(r'\s*(\d{1,2})(?:[:.](\d{2}))?\s*', testo)
    if not trovato:
        return None
    ore, minuti = int(trovato[1]), int(trovato[2] or 0)
    return ore + minuti / 60 if ore < 24 and minuti < 60 else None


def tempi_schermo(file, ora=None):
    """Secondi di uso per giorno, dalla storia che scrive la Shell (timeLimitsManager)."""
    try:
        storia = json.loads(file.read_text())
        passi = [(v['wallTimeSecs'], v['newState']) for v in storia]
    except (OSError, ValueError, TypeError, KeyError):
        return {}
    ora = ora or datetime.datetime.now().timestamp()
    tempi = {}
    for (inizio, stato), (fine, _) in zip(passi, [*passi[1:], (ora, 0)]):
        while stato == 1 and inizio < fine:
            giorno = datetime.date.fromtimestamp(inizio)
            mezzanotte = datetime.datetime.combine(giorno + datetime.timedelta(1), datetime.time()).timestamp()
            taglio = min(fine, mezzanotte)
            tempi[giorno] = tempi.get(giorno, 0) + int(taglio - inizio)
            inizio = taglio
    return tempi


# Rete ---------------------------------------------------------------------

def _prefisso(maschera, versione=4):
    maschera = maschera.strip().lstrip('/')
    try:
        if maschera.isdigit():
            return int(maschera) if 0 < int(maschera) <= (32 if versione == 4 else 128) else None
        return ipaddress.IPv4Network(f'0.0.0.0/{maschera}').prefixlen if versione == 4 else None
    except ValueError:
        return None


def controlla_indirizzo(ip, maschera, gateway, versione=4):
    """(prefisso, {campo: perché è sbagliato})."""
    sbagli, prefisso = {}, _prefisso(maschera, versione)
    tipo = ipaddress.IPv4Address if versione == 4 else ipaddress.IPv6Address
    try:
        tipo(ip.strip())
    except ValueError:
        sbagli['indirizzo'] = _('Serve un indirizzo IPv{}, per esempio ').format(versione) + (
            '192.168.1.50' if versione == 4 else 'fd00::50')
    if prefisso is None:
        sbagli['maschera'] = _('Serve una maschera, per esempio ') + ('255.255.255.0' if versione == 4 else '64')
    if gateway.strip() and not sbagli:
        try:
            dentro = ipaddress.ip_network(f'{ip.strip()}/{prefisso}', strict=False)
            # In IPv6 il router di solito risponde da un indirizzo fe80::, fuori dalla rete.
            if tipo(gateway.strip()) not in dentro and not tipo(gateway.strip()).is_link_local:
                sbagli['gateway'] = _('Il gateway deve stare nella rete {}').format(dentro)
        except ValueError:
            sbagli['gateway'] = _('Indirizzo del gateway non valido')
    return prefisso, sbagli


def elenco_ip(testo, versione=4):
    """Indirizzi separati da virgole o spazi; None se uno è sbagliato."""
    trovati = re.split(r'[,\s]+', testo.strip()) if testo.strip() else []
    try:
        return trovati if all(ipaddress.ip_address(i).version == versione for i in trovati) else None
    except ValueError:
        return None


def percorsi(testo, versione=4):
    """'rete/maschera/gateway; …' in una lista; None se qualcosa non torna."""
    esito = []
    for voce in filter(None, (v.strip() for v in testo.split(';'))):
        pezzi = [p.strip() for p in voce.split('/')]
        if len(pezzi) != 3 or not elenco_ip(pezzi[0], versione) or not elenco_ip(pezzi[2], versione):
            return None
        prefisso = _prefisso(pezzi[1], versione)
        if prefisso is None:
            return None
        esito.append((pezzi[0], prefisso, pezzi[2]))
    return esito


def reti_ip(testo):
    """'10.8.0.2/32, fd00::2/128' → [(versione, ip, prefisso)]; None se una non torna."""
    esito = []
    for pezzo in filter(None, (x.strip() for x in testo.split(','))):
        try:
            i = ipaddress.ip_interface(pezzo)
        except ValueError:
            return None
        esito.append((i.version, str(i.ip), i.network.prefixlen))
    return esito


def chiave_wireguard(testo):
    try:
        return len(base64.b64decode(testo, validate=True)) == 32
    except ValueError:
        return False


# Tastiera -----------------------------------------------------------------

NOMI_TASTI = {
    'Page_Down': _('PagGiù'), 'Page_Up': _('PagSu'), 'space': _('Spazio'), 'Return': _('Invio'), 'Escape': _('Esc'),
    'Delete': _('Canc'), 'BackSpace': _('Backspace'), 'Print': _('Stamp'), 'Left': '←', 'Right': '→', 'Up': '↑', 'Down': '↓',
    'Above_Tab': _('Tasto sopra Tab'), 'Home': _('Inizio'), 'End': _('Fine'), 'Super_L': _('Super'), 'Super_R': _('Super destro'),
    'XF86AudioRaiseVolume': _('Alza volume'), 'XF86AudioLowerVolume': _('Abbassa volume'), 'XF86AudioMute': _('Muto'),
    'XF86AudioPlay': _('Riproduci'), 'XF86AudioNext': _('Brano successivo'), 'XF86AudioPrev': _('Brano precedente'),
}
MODIFICATORI = {'primary': _('Ctrl'), 'control': _('Ctrl'), 'ctrl': _('Ctrl'), 'super': _('Super'), 'mod4': _('Super'),
                'alt': _('Alt'), 'mod1': _('Alt'), 'shift': _('Maiusc')}


def _scomponi(scorciatoia):
    modi = [MODIFICATORI.get(m.lower(), m) for m in re.findall(r'<([^>]+)>', scorciatoia)]
    return modi, re.sub(r'<[^>]+>', '', scorciatoia)


def tasti(scorciatoia):
    if not scorciatoia or scorciatoia == 'disabled':
        return _('Disattivata')
    modi, tasto = _scomponi(scorciatoia)
    nome = NOMI_TASTI.get(tasto) or (tasto.upper() if len(tasto) == 1 else tasto.removeprefix('XF86'))
    return '+'.join([*modi, nome] if nome else modi)


def stessa(a, b):
    (ma, ta), (mb, tb) = _scomponi(a), _scomponi(b)
    return set(ma) == set(mb) and ta.lower() == tb.lower()


def scorciatoia_ammessa(scorciatoia):
    """Una lettera da sola renderebbe impossibile scriverla."""
    modi, tasto = _scomponi(scorciatoia)
    if set(modi) - {_('Maiusc')}:
        return True
    return bool(re.fullmatch(r'F\d+|XF86\w+|Print|Pause|Scroll_Lock|Menu', tasto))


def opzione(opzioni, inizio):
    return next((o for o in opzioni if o.startswith(inizio)), '')


def metti_opzione(opzioni, inizio, nuova):
    return [o for o in opzioni if not o.startswith(inizio)] + ([nuova] if nuova else [])


def sposta(elenco, voce, di):
    nuovo = list(elenco)
    da = nuovo.index(voce)
    a = max(0, min(len(nuovo) - 1, da + di))
    nuovo.insert(a, nuovo.pop(da))
    return nuovo


# Audio --------------------------------------------------------------------

def volume_audio(dispositivo):
    """(percento, bilanciamento da -1 a 1) di un dispositivo di `pactl -f json`."""
    canali = {n: v['value'] / 655.36 for n, v in dispositivo['volume'].items()}
    alto = max(canali.values(), default=0)
    sinistra = max((v for n, v in canali.items() if 'left' in n), default=alto)
    destra = max((v for n, v in canali.items() if 'right' in n), default=alto)
    return round(alto), round((destra - sinistra) / alto, 2) if alto else 0


def volumi_canali(canali, percento, bilancia):
    fattore = {'left': min(1, 1 - bilancia), 'right': min(1, 1 + bilancia)}
    return [f"{round(percento * next((f for lato, f in fattore.items() if lato in c), 1))}%" for c in canali]


# Utenti -------------------------------------------------------------------

RISERVATI = {'root', 'daemon', 'bin', 'sys', 'sync', 'games', 'man', 'mail', 'news', 'proxy', 'backup', 'nobody'}


def nome_da_persona(nome):
    primo = (nome.split() or [''])[0]
    piano = unicodedata.normalize('NFKD', primo).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9_-]', '', piano).lstrip('0123456789-')


def nome_utente_valido(nome):
    return bool(re.fullmatch(r'[a-z][a-z0-9_-]{0,31}', nome)) and nome not in RISERVATI


def forza(password):
    """(0–3, che cosa manca)."""
    tipi = sum(bool(re.search(t, password)) for t in (r'[a-z]', r'[A-Z]', r'\d', r'[^A-Za-z0-9]'))
    punti = (len(password) >= 8) + (len(password) >= 12 or len(password) >= 8 and tipi >= 3) + (
        len(password) >= 12 and tipi >= 3)
    return punti, (_('Troppo corta: servono almeno 8 caratteri'), _('Sicurezza bassa: allungala o aggiungi numeri'),
                   _('Sicurezza media: aggiungi numeri o simboli'), _('Sicurezza buona'))[punti]


# Schermi ------------------------------------------------------------------

class Monitor:
    def __init__(self, dati):
        (self.connettore, self.marca, self.prodotto, self.serie), self.modi, self.altro = dati
        self.chiave = (self.connettore, self.marca, self.prodotto, self.serie)
        self.nome = self.altro.get('display-name') or self.connettore
        self.modo = next((m for m in self.modi if m[6].get('is-current')), None) or next(
            (m for m in self.modi if m[6].get('is-preferred')), self.modi[0])
        self.x = self.y = self.giro = 0
        self.scala, self.acceso = self.modo[4], False


class Schermi:
    """Lo stato di Mutter (GetCurrentState), le modifiche e la richiesta da rimandare."""

    def __init__(self, stato):
        self.serie, monitor, logici, self.altro = stato
        self.monitor = [Monitor(m) for m in monitor]
        self.primo = None
        gruppi = []
        for x, y, scala, giro, primo, dentro, _ in logici:
            gruppo = [m for m in self.monitor if m.chiave in [tuple(d) for d in dentro]]
            gruppi.append(gruppo)
            for m in gruppo:
                m.x, m.y, m.scala, m.giro, m.acceso = x, y, scala, giro, True
            if primo and gruppo:
                self.primo = gruppo[0]
        self.accesi = [m for m in self.monitor if m.acceso]
        self.disposizione = ('duplica' if any(len(g) > 1 for g in gruppi)
                             else 'estendi' if len(self.accesi) == len(self.monitor) else 'solo')
        self._prima = self.manda()

    @property
    def cambiato(self):
        return self.manda() != self._prima

    def risoluzioni(self, m):
        return list(dict.fromkeys((v[1], v[2]) for v in m.modi))

    def frequenze(self, m):
        return [v for v in m.modi if (v[1], v[2]) == (m.modo[1], m.modo[2])]

    def risolvi(self, m, misura, modo=None):
        """Cambia risoluzione (o modo preciso) tenendo la frequenza più vicina."""
        stessi = [v for v in m.modi if (v[1], v[2]) == tuple(misura)]
        m.modo = modo or min(stessi, key=lambda v: (abs(v[3] - m.modo[3]), v[6].get('refresh-rate-mode') == 'variable'))
        if m.scala not in m.modo[5]:
            m.scala = min(m.modo[5], key=lambda s: abs(s - m.scala))

    def gira(self, m, giro):
        m.giro = giro

    def principale(self, m):
        self.primo = m

    def misura(self, m):
        """Quanto posto occupa sulla scrivania."""
        larga, alta = (m.modo[2], m.modo[1]) if m.giro % 2 else (m.modo[1], m.modo[2])
        if self.altro.get('layout-mode', 1) == 1:  # posizioni in pixel già scalati
            larga, alta = round(larga / m.scala), round(alta / m.scala)
        return larga, alta

    def disponi(self, come, solo=None):
        self.disposizione = come
        for m in self.monitor:
            m.acceso = come != 'solo' or m is solo
        self.accesi = [m for m in self.monitor if m.acceso]
        if self.primo not in self.accesi:
            self.primo = self.accesi[0]
        if come == 'duplica':
            comuni = [r for r in self.risoluzioni(self.accesi[0])
                      if all(r in self.risoluzioni(m) for m in self.accesi)]
            if not comuni:
                raise ValueError(_('Gli schermi non hanno una risoluzione in comune.'))
            for m in self.accesi:
                self.risolvi(m, comuni[0])
                m.x = m.y = m.giro = 0
                m.scala = 1.0
        elif come == 'estendi':
            self._in_fila()

    def _in_fila(self):
        x = 0
        for m in self.accesi:
            m.x, m.y = x, 0
            x += self.misura(m)[0]

    def sposta(self, m, x, y):
        m.x, m.y = round(x), round(y)
        self.accosta(m)

    def accosta(self, mosso=None):
        """Ogni schermo tocca un altro, nessuno si sovrappone, si parte da 0,0."""
        if self.disposizione == 'estendi' and len(self.accesi) > 1:
            fermi = [m for m in self.accesi if m is not mosso]
            messi = [min(fermi, key=lambda m: (m.x, m.y))]
            for m in sorted((m for m in fermi if m is not messi[0]), key=lambda m: (m.x, m.y)) + (
                    [mosso] if mosso else []):
                self._attacca(m, messi)
                messi.append(m)
        elif self.accesi:
            for m in self.accesi:
                m.x = m.y = 0
        sx, sopra = min(m.x for m in self.accesi), min(m.y for m in self.accesi)
        for m in self.accesi:
            m.x, m.y = m.x - sx, m.y - sopra

    def _attacca(self, m, messi):
        larga, alta = self.misura(m)
        posti = []
        for f in messi:
            fl, fa = self.misura(f)
            # Lungo il bordo toccato resta dov'è, con almeno 50 px in comune.
            y = max(f.y - alta + 50, min(f.y + fa - 50, m.y))
            x = max(f.x - larga + 50, min(f.x + fl - 50, m.x))
            posti += [(f.x + fl, y), (f.x - larga, y), (x, f.y + fa), (x, f.y - alta)]
        liberi = [(x, y) for x, y in posti if not any(
            x < f.x + self.misura(f)[0] and f.x < x + larga and y < f.y + self.misura(f)[1] and f.y < y + alta
            for f in messi)]
        m.x, m.y = min(liberi, key=lambda p: abs(p[0] - m.x) + abs(p[1] - m.y))

    def manda(self):
        def pezzo(m):
            extra = {}
            if 'color-mode' in m.altro:
                extra['color-mode'] = m.altro['color-mode']
            return (m.connettore, m.modo[0], extra)
        if self.disposizione == 'duplica':
            p = self.primo or self.accesi[0]
            return [(0, 0, p.scala, p.giro, True, [pezzo(m) for m in self.accesi])]
        return [(m.x, m.y, m.scala, m.giro, m is self.primo, [pezzo(m)]) for m in self.accesi]


# Ricerca ------------------------------------------------------------------

def piano(scritta):
    """Minuscole e senza accenti, per cercare."""
    return unicodedata.normalize('NFKD', scritta).encode('ascii', 'ignore').decode().lower()


def area_calibrata(tocchi):
    """[(x, y)] toccati sui bersagli a 1/8 e 7/8 → i margini [sinistra, destra, sopra, sotto] che li riportano a posto."""
    margini = []
    for asse, primi in ((0, (0, 2)), (1, (0, 1))):
        a = sum(tocchi[i][asse] for i in primi) / 2
        b = sum(tocchi[i][asse] for i in range(4) if i not in primi) / 2
        scala = (b - a) / .75
        inizio = a - scala / 8
        margini += [inizio, 1 - inizio - scala]
    return margini
