"""Che cosa sta facendo il computer: letture da /proc e /sys. Niente finestre.
Un dato che l'hardware non dà vale None, mai 0."""
import os
import pwd
import re
import signal
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from testi import _

TIC = os.sysconf('SC_CLK_TCK')
PAGINA = os.sysconf('SC_PAGE_SIZE')


def leggi(percorso):
    try:
        with open(percorso, 'rb', 0) as f:
            return f.read().decode('utf-8', 'replace').strip()
    except (OSError, ValueError):
        return None


def numero(percorso, diviso=1):
    try:
        return int(leggi(percorso)) / diviso if diviso != 1 else int(leggi(percorso))
    except (TypeError, ValueError):
        return None


# ---- unità ----

class Unita:
    def __init__(self, binarie=False, temperatura='c', rete_bit=False):
        self.binarie, self.temperatura, self.rete_bit = binarie, temperatura, rete_bit

    def _scala(self, valore, sigla, base):
        if valore is None:
            return _('Non disponibile')
        prefissi = ['', 'Ki', 'Mi', 'Gi', 'Ti'] if base == 1024 else ['', 'k', 'M', 'G', 'T']
        while valore >= base * .9995 and len(prefissi) > 1:
            valore /= base
            prefissi.pop(0)
        testo = f'{valore:.1f}' if valore < 100 and prefissi[0] else f'{valore:.0f}'
        return f"{testo.removesuffix('.0').replace('.', ',')} {prefissi[0]}{sigla}"

    def byte(self, valore):
        return self._scala(valore, 'B', 1024 if self.binarie else 1000)

    def velocita(self, valore):
        return self.byte(valore) + ('/s' if valore is not None else '')

    def rete(self, valore):
        if not self.rete_bit or valore is None:
            return self.velocita(valore)
        return self._scala(valore * 8, 'b/s', 1000)

    def gradi(self, valore):
        if valore is None:
            return _('Non disponibile')
        if self.temperatura == 'f':
            return f'{valore * 9 / 5 + 32:.0f} °F'
        return f'{valore + 273.15:.0f} K' if self.temperatura == 'k' else f'{valore:.0f} °C'


def percento(valore):
    return _('Non disponibile') if valore is None else f'{valore:.0f}%'


def durata(secondi):
    if secondi is None:
        return _('Non disponibile')
    minuti = int(secondi) // 60
    if minuti >= 1440:
        return f'{minuti // 1440} g {minuti % 1440 // 60} h'
    if minuti >= 60:
        return _('{} h {} min').format(minuti // 60, minuti % 60)
    return f'{minuti} min' if minuti else f'{int(secondi)} s'


class Velocita:
    """Differenza dei contatori sul tempo davvero passato."""

    def __init__(self):
        self.prima = {}

    def __call__(self, nome, valore, ora):
        vecchio = self.prima.get(nome)
        self.prima[nome] = (valore, ora)
        if vecchio is None or valore is None or vecchio[0] is None or valore < vecchio[0] or ora <= vecchio[1]:
            return None
        return (valore - vecchio[0]) / (ora - vecchio[1])


def moduli_di(testo):
    """(tipo, moduli) da `dmidecode -t 17`: ('DDR4 3200 MT/s', '2 × 8 GB, 4 posti')."""
    posti = testo.split('Memory Device')[1:]
    pieni = []
    for posto in posti:
        campi = dict(re.findall(r'^\s+([\w ]+): (.+)$', posto, re.M))
        if campi.get('Size', 'No')[0].isdigit():
            pieni.append((campi['Size'], campi.get('Type', ''), campi.get('Configured Memory Speed') or campi.get('Speed', '')))
    if not pieni:
        return _('Non disponibile'), _('Non disponibile')
    conto = {}
    for grande, *__ in pieni:
        conto[grande] = conto.get(grande, 0) + 1
    return f'{pieni[0][1]} {pieni[0][2]}'.strip(), ' + '.join(f'{n} × {g}' for g, n in conto.items()) + _(', {} posti').format(len(posti))


# ---- processi ----

@dataclass
class Processo:
    pid: int
    avvio: int
    nome: str
    uid: int
    comando: str
    app: str | None
    memoria: int = 0
    cpu: float | None = None
    calcolo: float = 0
    nice: int = 0
    sospeso: bool = False
    letti: int | None = None
    scritti: int | None = None
    disco: float | None = None
    swap: int | None = None
    gpu: float | None = None
    vram: int | None = None
    nome_app: str = ''

    @property
    def chiave(self):
        return self.pid, self.avvio

    @property
    def utente(self):
        try:
            return pwd.getpwuid(self.uid).pw_name
        except KeyError:
            return str(self.uid)


@dataclass
class App:
    id: str
    nome: str
    processi: list = field(default_factory=list)

    def _somma(self, quale):
        valori = [v for p in self.processi if (v := getattr(p, quale)) is not None]
        return sum(valori) if valori else None

    chiave = property(lambda self: self.id)
    memoria = property(lambda self: self._somma('memoria') or 0)
    cpu = property(lambda self: self._somma('cpu'))
    disco = property(lambda self: self._somma('disco'))
    swap = property(lambda self: self._somma('swap'))
    gpu = property(lambda self: self._somma('gpu'))
    vram = property(lambda self: self._somma('vram'))
    calcolo = property(lambda self: self._somma('calcolo'))
    sospeso = property(lambda self: bool(self.processi) and all(p.sospeso for p in self.processi))


UUID = r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}'


def app_di(cgroup):
    """L'app a cui systemd attribuisce il processo (specifica XDG dei nomi delle unità)."""
    for pezzo in cgroup.split('/'):
        if trovato := re.fullmatch(rf'snap\.([^.]+)\.(.+?)-{UUID}\.scope', pezzo):
            return '_'.join(trovato.groups())
        trovato = (re.fullmatch(r'app-(?:(?:gnome|flatpak|KDE|dde|niri)-)?(.+?)-\d+\.scope', pezzo)
                   or re.fullmatch(r'app-(?:(?:gnome|flatpak|KDE|dde|niri)-)?(.+?)(?:@.*)?\.service', pezzo)
                   or re.fullmatch(r'dbus-:[\d.]+-(.+?)@\d+\.service', pezzo))
        if trovato:
            return re.sub(r'\\x([0-9a-f]{2})', lambda m: chr(int(m.group(1), 16)), trovato.group(1))
    return None


def raggruppa(processi, nomi):
    """nomi: id dell'app -> nome da mostrare. Chi non è un'app con un nome va in Sistema."""
    app = {'': App('', _('Sistema'))}
    for p in processi:
        chi = p.app if p.app in nomi else ''
        app.setdefault(chi, App(chi, nomi.get(chi, ''))).processi.append(p)
    return list(app.values())


def _stat(testo):
    """I campi dopo il nome, che può contenere parentesi e spazi."""
    fine = testo.rindex(')')
    return testo[testo.index('(') + 1:fine], testo[fine + 2:].split()


def avvio_di(pid, radice='/'):
    try:
        return int(_stat(leggi(f'{radice}/proc/{pid}/stat') or '')[1][19])
    except (ValueError, IndexError):
        return None


def vivo(pid, avvio):
    try:
        return _stat(leggi(f'/proc/{pid}/stat') or '')[1][0] != 'Z' and avvio_di(pid) == avvio
    except (ValueError, IndexError):
        return False


# ---- agire ----

def _agisci(chiavi, azione):
    """(fatti, senza permesso, spariti). Un PID riusato conta come sparito."""
    fatti, negati, spariti = [], [], []
    for pid, avvio in chiavi:
        if pid <= 1 or avvio is None:
            spariti.append(pid)
            continue
        try:
            # Il descrittore resta legato a questo processo, anche se il numero passa a un altro.
            legame = os.pidfd_open(pid)
        except OSError:
            spariti.append(pid)
            continue
        try:
            if avvio_di(pid) != avvio:
                spariti.append(pid)
                continue
            azione(pid, legame)
            fatti.append(pid)
        except PermissionError:
            negati.append(pid)
        except ProcessLookupError:
            spariti.append(pid)
        finally:
            os.close(legame)
    return fatti, negati, spariti


def segnala(chiavi, segnale):
    return _agisci(chiavi, lambda _pid, legame: signal.pidfd_send_signal(legame, segnale))


def priorita(chiavi, nice):
    return _agisci(chiavi, lambda pid, _l: os.setpriority(os.PRIO_PROCESS, pid, nice))


def affinita(chiavi, core):
    return _agisci(chiavi, lambda pid, _l: os.sched_setaffinity(pid, core))


# Passa per pkexec come testo, non come file: un file dell'utente eseguito da
# amministratore si potrebbe cambiare mentre si scrive la password.
AUSILIARIO = """
import os, signal, sys
def avvio(pid):
    try: return open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[19]
    except OSError: return None
azione, valore, *chi = sys.argv[1:]
valori = [int(v) for v in valore.split(',')]
if azione not in ('segnale', 'priorita', 'affinita') or (azione == 'segnale' and valori[0] not in (9, 15, 18, 19)) \\
        or (azione == 'priorita' and not -20 <= valori[0] <= 19):
    sys.exit(2)
esito = 0
for uno in chi:
    pid, nato = uno.split(':'); pid = int(pid)
    try:
        legame = os.pidfd_open(pid)
        if pid <= 1 or avvio(pid) != nato: esito = 3; continue
        if azione == 'segnale': signal.pidfd_send_signal(legame, valori[0])
        elif azione == 'priorita': os.setpriority(os.PRIO_PROCESS, pid, valori[0])
        else: os.sched_setaffinity(pid, valori)
    except OSError: esito = 3
sys.exit(esito)
"""


# ---- hardware ----

@dataclass
class Disco:
    nome: str
    titolo: str
    modello: str
    tipo: str
    capacita: int
    letti: int | None
    scritti: int | None
    occupato: int | None
    rimovibile: bool
    scrivibile: bool
    temperatura: float | None


@dataclass
class Rete:
    nome: str
    titolo: str
    senza_fili: bool
    stato: str
    velocita: int | None
    ricevuti: int | None
    inviati: int | None
    mac: str
    driver: str


class Sistema:
    def __init__(self, radice='/'):
        self.radice = Path(radice)
        self.proc, self.sys = f'{radice}/proc', self.radice / 'sys'
        self.cpu_prima = None
        self.noti, self.tempi = {}, {}
        self.motori = Velocita()
        self.core = max(1, len(re.findall(r'^cpu\d', leggi(f'{self.proc}/stat') or '', re.M)))
        self.info_cpu = self._info_cpu()

    # -- processore

    def processore(self):
        """(percento totale, [percento per core])"""
        ora = []
        for riga in (leggi(f'{self.proc}/stat') or '').splitlines():
            if not riga.startswith('cpu'):
                break
            v = [int(x) for x in riga.split()[1:9]]
            ora.append((sum(v), v[3] + v[4]))
        prima, self.cpu_prima = self.cpu_prima, ora
        if not prima or len(prima) != len(ora):
            return None, [None] * (len(ora) - 1)
        uso = []
        for (t1, f1), (t2, f2) in zip(prima, ora):
            tutto, fermo = t2 - t1, f2 - f1
            uso.append(min(100.0, max(0.0, 100 * (tutto - fermo) / tutto)) if tutto > 0 else None)
        return uso[0], uso[1:]

    def _info_cpu(self):
        testo = leggi(f'{self.proc}/cpuinfo') or ''
        campi = dict(re.findall(r'^([\w ]+?)\s*:\s*(.*)$', testo, re.M))
        fisici = len(set(re.findall(r'^physical id\s*:\s*(\d+).*?^core id\s*:\s*(\d+)', testo, re.M | re.S))) or None
        bandiere = campi.get('flags', '').split()
        nome = re.sub(r'\((R|TM|r|tm)\)|CPU|\d+-Core Processor|@.*', '', campi.get('model name', '')).strip()
        return {'nome': re.sub(r'\s+', ' ', nome) or _('Processore'), 'fisici': fisici,
                'virtuale': 'AMD-V' if 'svm' in bandiere else 'VT-x' if 'vmx' in bandiere else _('Non disponibile')}

    def frequenza(self):
        """(media di adesso, massima) in Hz."""
        cartella = self.sys / 'devices/system/cpu'
        ora = [v for f in cartella.glob('cpu[0-9]*/cpufreq/scaling_cur_freq') if (v := numero(f)) is not None]
        if not ora:  # Senza cpufreq il nucleo la dice comunque qui, in MHz.
            ora = [float(v) * 1000 for v in re.findall(r'^cpu MHz\s*:\s*([\d.]+)', leggi(f'{self.proc}/cpuinfo') or '', re.M)]
        return (sum(ora) / len(ora) * 1000 if ora else None,
                (numero(cartella / 'cpu0/cpufreq/cpuinfo_max_freq') or 0) * 1000 or None)

    def hwmon(self, *nomi, dentro=None):
        for h in sorted((dentro or self.sys / 'class').glob('hwmon/hwmon*')):
            if not nomi or leggi(h / 'name') in nomi:
                return h
        return None

    def temperatura_cpu(self):
        h = self.hwmon('k10temp', 'coretemp', 'zenpower', 'cpu_thermal')
        return numero(h / 'temp1_input', 1000) if h else None

    def acceso_da(self):
        testo = leggi(f'{self.proc}/uptime')
        return float(testo.split()[0]) if testo else None

    # -- memoria

    def memoria(self):
        m = {n: int(v) * 1024 for n, v in re.findall(r'^(\w+):\s+(\d+) kB', leggi(f'{self.proc}/meminfo') or '', re.M)}

        def meno(a, b):
            return m[a] - m[b] if a in m and b in m else None
        cache = sum(m.get(k, 0) for k in ('Cached', 'SReclaimable', 'Buffers')) if 'Cached' in m else None
        return {'totale': m.get('MemTotal'), 'uso': meno('MemTotal', 'MemAvailable'), 'disponibile': m.get('MemAvailable'),
                'cache': cache, 'libera': m.get('MemFree'), 'condivisa': m.get('Shmem'),
                'swap totale': m.get('SwapTotal'), 'swap uso': meno('SwapTotal', 'SwapFree')}

    # -- processi

    def processi(self, ora=None):
        ora = time.monotonic() if ora is None else ora
        trovati, tempi = [], {}
        for pid in os.listdir(self.proc):
            if pid.isdigit() and (p := self._processo(int(pid), ora, tempi)):
                trovati.append(p)
        self.tempi = tempi
        vivi = {p.chiave for p in trovati}
        self.noti = {k: v for k, v in self.noti.items() if k in vivi}
        return trovati

    def _processo(self, pid, ora, tempi):
        base = f'{self.proc}/{pid}'
        try:
            nome, c = _stat(leggi(f'{base}/stat') or '')
            avvio, usato = int(c[19]), (int(c[11]) + int(c[12])) / TIC
            _, residente, comune, *_ = map(int, (leggi(f'{base}/statm') or '').split())
            fisso = self.noti.get((pid, avvio))
            if fisso is None:
                comando = (leggi(f'{base}/cmdline') or '').replace('\0', ' ').strip()
                # Il nucleo taglia i nomi a 15 lettere: il comando li ha interi.
                intero = os.path.basename(comando.split(' ')[0])
                if len(nome) == 15 and intero.startswith(nome):
                    nome = intero
                gruppo = (leggi(f'{base}/cgroup') or '').rpartition('::')[2]
                fisso = self.noti[pid, avvio] = (nome, os.stat(base).st_uid, comando, app_di(gruppo))
        except (OSError, ValueError, IndexError):
            return None
        p = Processo(pid, avvio, *fisso, memoria=max(0, residente - comune) * PAGINA, calcolo=usato,
                     nice=int(c[16]), sospeso=c[0] in 'Tt')
        io = dict(re.findall(r'^(read_bytes|write_bytes): (\d+)', leggi(f'{base}/io') or '', re.M))
        if len(io) == 2:
            p.letti, p.scritti = int(io['read_bytes']), int(io['write_bytes'])
        somma = None if p.letti is None else p.letti + p.scritti
        tempi[pid, avvio] = (usato, somma, ora)
        if (prima := self.tempi.get((pid, avvio))) and ora > prima[2]:
            passati = ora - prima[2]
            p.cpu = max(0.0, 100 * (usato - prima[0]) / passati / self.core)
            if somma is not None and prima[1] is not None:
                p.disco = max(0.0, (somma - prima[1]) / passati)
        return p

    def extra(self, processi, ora=None):
        """Swap e scheda video per processo. Si legge solo quando si guarda: un file per
        ogni descrittore aperto. Restituisce {'enc': %, 'dec': %} di tutti insieme."""
        ora = time.monotonic() if ora is None else ora
        video, vivi, prima = {'enc': None, 'dec': None}, set(), bool(self.motori.prima)
        for p in processi:
            base = f'{self.proc}/{p.pid}'
            if trovato := re.search(r'^VmSwap:\s+(\d+)', leggi(f'{base}/status') or '', re.M):
                p.swap = int(trovato.group(1)) * 1024
            try:
                aperti = [n for n in os.listdir(f'{base}/fd') if os.readlink(f'{base}/fd/{n}').startswith('/dev/dri/')]
            except OSError:
                continue  # Di un altro utente, o già finito.
            clienti = {}
            for n in aperti:
                campi = dict(re.findall(r'^(drm-[\w-]+):\s*(\d+)', leggi(f'{base}/fdinfo/{n}') or '', re.M))
                clienti[campi.get('drm-client-id')] = campi
            for cliente, campi in clienti.items():
                if prima:  # Un motore mai usato non è scritto: vale 0, non «sconosciuto».
                    video = {m: v or 0 for m, v in video.items()}
                p.vram = (p.vram or 0) + int(campi.get('drm-memory-vram', 0)) * 1024
                for motore in ('gfx', 'render', 'compute', 'enc', 'dec'):
                    if f'drm-engine-{motore}' not in campi:
                        continue
                    chi = (p.chiave, cliente, motore)
                    vivi.add(chi)
                    uso = self.motori(chi, int(campi[f'drm-engine-{motore}']), ora)
                    if uso is not None and motore in video:
                        video[motore] = (video[motore] or 0) + uso / 1e7
                    elif uso is not None:
                        p.gpu = (p.gpu or 0) + uso / 1e7
        self.motori.prima = {k: v for k, v in self.motori.prima.items() if k in vivi}
        return video

    def dettagli(self, processi):
        """PSS e swap: precisi ma lenti, quindi solo per la finestra Informazioni."""
        pss = swap = None
        for p in processi:
            campi = dict(re.findall(r'^(Pss|SwapPss):\s+(\d+)', leggi(f'{self.proc}/{p.pid}/smaps_rollup') or '', re.M))
            if campi:
                pss = (pss or 0) + int(campi.get('Pss', 0)) * 1024
                swap = (swap or 0) + int(campi.get('SwapPss', 0)) * 1024
        return pss, swap

    def eta(self, processo):
        acceso = self.acceso_da()
        return None if acceso is None else max(0, acceso - processo.avvio / TIC)

    # -- dischi e reti

    def dischi(self, virtuali=False):
        trovati = []
        for d in sorted((self.sys / 'block').glob('*')):
            settori = numero(d / 'size')
            if not settori or (not virtuali and not (d / 'device').exists()):
                continue
            stat = [int(x) for x in (leggi(d / 'stat') or '').split()]
            nvme, gira = d.name.startswith('nvme'), leggi(d / 'queue/rotational') == '1'
            rimovibile = leggi(d / 'removable') == '1'
            tipo = _('SSD NVMe') if nvme else _('Scheda') if d.name.startswith('mmcblk') else _('Virtuale') \
                if not (d / 'device').exists() else _('Disco rigido') if gira else 'SSD'
            caldo = self.hwmon('nvme', 'drivetemp', dentro=d / 'device') if (d / 'device').exists() else None
            if nvme and not caldo:
                caldo = next(iter(sorted((d / 'device').glob('hwmon*'))), None)
            trovati.append(Disco(
                d.name, {_('SSD NVMe'): _('Disco NVMe'), _('Disco rigido'): _('Disco rigido'), 'SSD': _('Disco SSD')}.get(tipo, tipo)
                if not rimovibile else _('Disco esterno'),
                ' '.join((leggi(d / 'device/model') or d.name).split()), tipo, settori * 512,
                stat[2] * 512 if len(stat) > 9 else None, stat[6] * 512 if len(stat) > 9 else None,
                stat[9] if len(stat) > 9 else None, rimovibile, leggi(d / 'ro') != '1',
                numero(caldo / 'temp1_input', 1000) if caldo else None))
        return trovati

    def reti(self, virtuali=False):
        trovate = []
        for r in sorted((self.sys / 'class/net').glob('*')):
            vera = (r / 'device').exists()
            if r.name == 'lo' or not (vera or virtuali):
                continue
            fili = (r / 'wireless').exists() or (r / 'phy80211').exists()
            veloce = numero(r / 'speed')
            trovate.append(Rete(
                r.name, _('Wi-Fi') if fili else _('Rete cablata') if vera else r.name, fili,
                _('Connessa') if leggi(r / 'operstate') == 'up' or leggi(r / 'carrier') == '1' else _('Non connessa'),
                veloce * 1_000_000 if veloce and veloce > 0 else None,
                numero(r / 'statistics/rx_bytes'), numero(r / 'statistics/tx_bytes'), leggi(r / 'address') or '—',
                os.path.basename(os.path.realpath(r / 'device/driver')) if (r / 'device/driver').exists() else '—'))
        return trovate

    # -- schede video

    def schede(self):
        """Cartelle delle schede vere: [(cartella, driver)]"""
        return [(c / 'device', os.path.basename(os.path.realpath(c / 'device/driver')))
                for c in sorted((self.sys / 'class/drm').glob('card[0-9]*')) if re.fullmatch(r'card\d+', c.name)]

    def scheda(self, cartella):
        h = self.hwmon(dentro=cartella)

        def sonda(nome, diviso):
            return numero(h / nome, diviso) if h else None
        watt = sonda('power1_average', 1e6)
        return {'uso': numero(cartella / 'gpu_busy_percent'), 'memoria': numero(cartella / 'mem_info_vram_used'),
                'totale': numero(cartella / 'mem_info_vram_total'), 'gradi': sonda('temp1_input', 1000),
                'watt': watt if watt is not None else sonda('power1_input', 1e6), 'ventola': sonda('fan1_input', 1),
                'frequenza': sonda('freq1_input', 1), 'frequenza memoria': sonda('freq2_input', 1)}

    def batteria(self):
        for b in sorted((self.sys / 'class/power_supply').glob('BAT*')):
            pieno, nuovo = numero(b / 'energy_full'), numero(b / 'energy_full_design')
            return {'carica': numero(b / 'capacity'), 'stato': leggi(b / 'status'), 'watt': numero(b / 'power_now', 1e6),
                    'salute': 100 * pieno / nuovo if pieno and nuovo else None, 'cicli': numero(b / 'cycle_count')}
        return None
