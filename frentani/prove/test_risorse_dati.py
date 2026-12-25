"""Risorse legge /proc e /sys: qui sono finti, anche rotti."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / 'apps'))
from risorse import dati  # noqa: E402


def scrivi(radice, percorso, testo):
    f = Path(radice) / percorso
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo)


def processo(radice, pid, nome='prova', utime=0, stime=0, avvio=100, rss=1000, comuni=200, nice=0, stato='S', cgroup=''):
    campi = [stato, 1, pid, pid, 0, -1, 0, 0, 0, 0, 0, utime, stime, 0, 0, 20, nice, 1, 0, avvio, 0, rss] + [0] * 28
    scrivi(radice, f'proc/{pid}/stat', f"{pid} ({nome}) {' '.join(map(str, campi))}\n")
    scrivi(radice, f'proc/{pid}/statm', f'9000 {rss} {comuni} 1 0 1 0\n')
    scrivi(radice, f'proc/{pid}/cmdline', f'/usr/bin/{nome}\0--ciao\0')
    scrivi(radice, f'proc/{pid}/cgroup', f'0::{cgroup}\n')
    scrivi(radice, f'proc/{pid}/io', 'read_bytes: 1000\nwrite_bytes: 500\n')


@pytest.fixture
def macchina(tmp_path):
    scrivi(tmp_path, 'proc/stat', 'cpu 100 0 100 800 0 0 0 0 0 0\ncpu0 100 0 100 800 0 0 0 0 0 0\nctxt 1\n')
    scrivi(tmp_path, 'proc/meminfo', 'MemTotal: 1000 kB\nMemFree: 100 kB\nMemAvailable: 400 kB\nCached: 50 kB\n'
           'SReclaimable: 10 kB\nBuffers: 5 kB\nShmem: 7 kB\nSwapTotal: 200 kB\nSwapFree: 150 kB\n')
    return tmp_path


def test_processore_e_la_differenza_tra_due_letture(macchina):
    s = dati.Sistema(macchina)
    assert s.processore() == (None, [None])
    scrivi(macchina, 'proc/stat', 'cpu 150 0 150 900 0 0 0 0 0 0\ncpu0 150 0 150 900 0 0 0 0 0 0\n')
    assert s.processore() == (50.0, [50.0])
    scrivi(macchina, 'proc/stat', 'cpu 1 0 1 1 0 0 0 0 0 0\ncpu0 1 0 1 1 0 0 0 0 0 0\n')
    assert s.processore()[0] is None  # Contatore tornato indietro: punto saltato.


def test_attesa_del_disco_non_e_lavoro(macchina):
    s = dati.Sistema(macchina)
    s.processore()
    scrivi(macchina, 'proc/stat', 'cpu 100 0 100 800 100 0 0 0 0 0\ncpu0 100 0 100 800 100 0 0 0 0 0\n')
    assert s.processore()[0] == 0


def test_memoria(macchina):
    m = dati.Sistema(macchina).memoria()
    assert (m['uso'], m['totale'], m['cache'], m['swap uso']) == (600 * 1024, 1000 * 1024, 65 * 1024, 50 * 1024)
    scrivi(macchina, 'proc/meminfo', 'MemTotal: 1000 kB\n')
    assert dati.Sistema(macchina).memoria()['uso'] is None


def test_frequenza_anche_senza_cpufreq(macchina):
    assert dati.Sistema(macchina).frequenza() == (None, None)
    scrivi(macchina, 'proc/cpuinfo', 'processor : 0\ncpu MHz\t\t: 3000.000\n\nprocessor : 1\ncpu MHz\t\t: 4000.000\n')
    assert dati.Sistema(macchina).frequenza() == (3.5e9, None)
    scrivi(macchina, 'sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq', '2000000')
    scrivi(macchina, 'sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq', '4400000')
    assert dati.Sistema(macchina).frequenza() == (2e9, 4.4e9)


def test_velocita_sul_tempo_reale():
    v = dati.Velocita()
    assert v('rx', 1000, 10.0) is None
    assert v('rx', 5000, 12.0) == 2000
    assert v('rx', 10, 13.0) is None
    assert v('rx', 1010, 14.0) == 1000
    assert v('rx', None, 15.0) is None


def test_processi_normali_e_strani(macchina):
    processo(macchina, 10, 'nome (con) parentesi', utime=5)
    processo(macchina, 11, 'fermo', stato='T', nice=10)
    (macchina / 'proc/12').mkdir()  # Sparito a metà lettura.
    scrivi(macchina, 'proc/13/stat', '13 (rotto')
    s = dati.Sistema(macchina)
    s.processi(0)
    processo(macchina, 10, 'nome (con) parentesi', utime=5 + dati.TIC)
    trovati = {p.pid: p for p in s.processi(2.0)}
    assert set(trovati) == {10, 11}
    p = trovati[10]
    assert p.nome == 'nome (con) parentesi' and p.memoria == 800 * dati.PAGINA
    assert p.cpu == pytest.approx(50 / s.core)
    assert trovati[11].sospeso and trovati[11].nice == 10


def test_pid_riusato_e_un_altro_processo(macchina):
    processo(macchina, 10, utime=900, avvio=100)
    s = dati.Sistema(macchina)
    primo = s.processi(0)[0]
    processo(macchina, 10, 'altro', utime=1, avvio=999)
    secondo = s.processi(1)[0]
    assert secondo.chiave != primo.chiave and secondo.nome == 'altro' and secondo.cpu is None


@pytest.mark.parametrize('cgroup, app', [
    (r'/user.slice/app.slice/app-gnome-org.gnome.Evolution\x2dalarm\x2dnotify-2685.scope', 'org.gnome.Evolution-alarm-notify'),
    ('/user.slice/app.slice/app-flatpak-app.zen_browser.zen-3728934495.scope', 'app.zen_browser.zen'),
    ('/user.slice/app.slice/app-com.anthropic.Claude-5021.scope', 'com.anthropic.Claude'),
    ('/user.slice/app.slice/app-gnome-steam@3f1a.service', 'steam'),
    ('/user.slice/app.slice/snap.firefox.firefox-1e4f0b6c-1111-2222-3333-444455556666.scope', 'firefox_firefox'),
    ('/user.slice/app.slice/app-org.gnome.Ptyxis-88.scope/tab(1).scope', 'org.gnome.Ptyxis'),
    ('/user.slice/app.slice/dbus-:1.2-org.gnome.Nautilus@0.service', 'org.gnome.Nautilus'),
    ('/system.slice/cron.service', None), ('', None),
    ('/user.slice/session.slice/org.gnome.Shell@wayland.service', None)])
def test_app_dal_cgroup(cgroup, app):
    assert dati.app_di(cgroup) == app


def test_scheda_video_e_swap_per_processo(macchina):
    processo(macchina, 10)
    processo(macchina, 11)
    (macchina / 'proc/10/fd').mkdir()
    for n in (3, 4, 5):  # Due descrittori dello stesso cliente contano una volta sola.
        (macchina / f'proc/10/fd/{n}').symlink_to('/dev/dri/renderD128' if n < 5 else '/dev/null')

    def usa(ns):
        for n in (3, 4):
            scrivi(macchina, f'proc/10/fdinfo/{n}', f'drm-client-id:\t7\ndrm-engine-gfx:\t{ns} ns\ndrm-engine-dec:\t{ns // 2} ns\n'
                   'drm-memory-vram:\t1024 KiB\n')
    scrivi(macchina, 'proc/10/status', 'VmSwap:\t  12 kB\n')
    s = dati.Sistema(macchina)
    usa(10**9)
    s.extra(s.processi(0), 0)
    usa(2 * 10**9)
    processi = {p.pid: p for p in s.processi(2)}
    assert s.extra(processi.values(), 2) == {'enc': 0, 'dec': 25.0}
    assert (processi[10].gpu, processi[10].vram, processi[10].swap) == (50.0, 1024 * 1024, 12 * 1024)
    assert processi[11].gpu is None


def test_app_sommano_i_processi_e_il_resto_e_sistema(macchina):
    for pid, gruppo in ((1, ''), (20, '/app.slice/app-gnome-steam-1.scope'), (21, '/app.slice/app-gnome-steam-1.scope')):
        processo(macchina, pid, cgroup=gruppo)
    s = dati.Sistema(macchina)
    app = dati.raggruppa(s.processi(0), {'steam': 'Steam'})
    assert [(a.nome, len(a.processi), a.memoria) for a in app] == [
        ('Sistema', 1, 800 * dati.PAGINA), ('Steam', 2, 1600 * dati.PAGINA)]


def test_dischi_e_reti_virtuali(macchina):
    for nome in ('nvme0n1', 'loop3', 'zram0', 'sda'):
        scrivi(macchina, f'sys/block/{nome}/size', '2000\n')
        scrivi(macchina, f'sys/block/{nome}/stat', '1 0 8 0 1 0 16 0 0 250 0\n')
        if nome[0] in 'ns':
            (macchina / f'sys/block/{nome}/device').mkdir()
    scrivi(macchina, 'sys/block/sdb/size', '0\n')  # Lettore di schede vuoto.
    s = dati.Sistema(macchina)
    assert [d.nome for d in s.dischi()] == ['nvme0n1', 'sda']
    assert len(s.dischi(virtuali=True)) == 4
    d = s.dischi()[0]
    assert (d.letti, d.scritti, d.capacita, d.occupato) == (4096, 8192, 1024000, 250)
    for nome in ('enp3s0', 'wlan0', 'lo', 'tailscale0'):
        scrivi(macchina, f'sys/class/net/{nome}/statistics/rx_bytes', '10\n')
        if nome[0] in 'ew':
            (macchina / f'sys/class/net/{nome}/device').mkdir()
    (macchina / 'sys/class/net/wlan0/wireless').mkdir()
    assert [(r.nome, r.titolo) for r in s.reti()] == [('enp3s0', 'Rete cablata'), ('wlan0', 'Wi-Fi')]
    assert [r.nome for r in s.reti(virtuali=True)] == ['enp3s0', 'tailscale0', 'wlan0']
    assert s.reti()[0].inviati is None


def test_unita():
    u = dati.Unita()
    assert u.byte(1_500_000_000) == '1,5 GB' and u.byte(None) == 'Non disponibile' and u.byte(999) == '999 B'
    assert dati.Unita(binarie=True).byte(1536 * 1024) == '1,5 MiB'
    assert u.velocita(2_100_000) == '2,1 MB/s'
    assert dati.Unita(rete_bit=True).rete(1_000_000) == '8 Mb/s'
    assert u.gradi(47.2) == '47 °C' and dati.Unita(temperatura='f').gradi(100) == '212 °F'
    assert dati.Unita(temperatura='k').gradi(0) == '273 K' and u.gradi(None) == 'Non disponibile'
    assert dati.durata(15120) == '4 h 12 min' and dati.durata(42) == '42 s' and dati.durata(200000) == '2 g 7 h'


def test_segnali_su_un_processo_vero_ma_non_su_un_pid_riusato():
    figlio = subprocess.Popen(['sleep', '60'])
    try:
        s = dati.Sistema()
        p = next(p for p in s.processi(0) if p.pid == figlio.pid)
        assert dati.segnala([(p.pid, p.avvio + 1)], signal.SIGKILL) == ([], [], [p.pid])
        assert figlio.poll() is None
        assert dati.segnala([p.chiave], signal.SIGSTOP)[0] == [p.pid]
        time.sleep(.05)
        assert next(q for q in s.processi(1) if q.pid == p.pid).sospeso
        dati.segnala([p.chiave], signal.SIGCONT)
        assert dati.priorita([p.chiave], 10)[0] == [p.pid] and os.getpriority(os.PRIO_PROCESS, p.pid) == 10
        dati.segnala([p.chiave], signal.SIGTERM)
        assert figlio.wait(2) == -signal.SIGTERM
        assert not dati.vivo(*p.chiave)
    finally:
        figlio.kill()
        figlio.wait()


def test_mai_il_processo_uno():
    assert dati.segnala([(1, dati.avvio_di(1))], 0)[2] == [1]


def test_ausiliario_controlla_l_ora_di_avvio():
    """Lo stesso codice che gira con i permessi di amministratore."""
    figlio = subprocess.Popen(['sleep', '60'])
    try:
        avvio = dati.avvio_di(figlio.pid)
        def chiama(*a):
            return subprocess.run([sys.executable, '-I', '-c', dati.AUSILIARIO, *map(str, a)], check=False).returncode
        assert chiama('segnale', 15, f'{figlio.pid}:{avvio + 1}') == 3 and figlio.poll() is None
        assert chiama('segnale', 99, f'{figlio.pid}:{avvio}') == 2
        assert chiama('rm', 15, f'{figlio.pid}:{avvio}') == 2
        assert chiama('segnale', 15, f'{figlio.pid}:{avvio}') == 0 and figlio.wait(2) == -15
    finally:
        figlio.kill()
        figlio.wait()


def test_moduli_di_memoria():
    uno = 'Memory Device\n\tSize: 8 GB\n\tType: DDR4\n\tConfigured Memory Speed: 3200 MT/s\n'
    vuoto = 'Memory Device\n\tSize: No Module Installed\n\tType: Unknown\n'
    assert dati.moduli_di('# dmidecode\n' + uno + uno + vuoto) == ('DDR4 3200 MT/s', '2 × 8 GB, 3 posti')
    assert dati.moduli_di('') == ('Non disponibile', 'Non disponibile')
