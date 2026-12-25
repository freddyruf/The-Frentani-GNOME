"""Gira dentro Impostazioni. I servizi di sistema (reti, utenti, stampanti) sono quelli veri
anche nel banco: qui si leggono e basta. Quello che si scrive sta nel profilo isolato."""
import os
import subprocess
import sys
import traceback
from pathlib import Path

CHIAVE = 'xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8Dg='


def _strumenti(b):
    from gi.repository import Gtk
    f = b.finestra

    def riga(nome):
        return next(w for w in b.tutti(classe='riga', dentro=f.posto) if w.nome == nome)

    def scrivi(nome, valore):
        """Nel campo del dialogo con questa etichetta."""
        d = f.get_visible_dialog()
        for w in b.tutti(Gtk.Editable, dentro=d):
            sopra = w.get_parent().get_prev_sibling()
            if isinstance(sopra, Gtk.Label) and sopra.get_text() == nome and w.get_mapped():
                w.set_text(valore)
                return
        raise AssertionError(f'nessun campo {nome!r}: {b.scritte(d)}')

    def chiudi():
        while f.get_visible_dialog():
            f.get_visible_dialog().force_close()
    return f, riga, scrivi, chiudi


def pagine(app, b):
    """Ogni pagina si apre. `bt-pair` no: accenderebbe la ricerca sull'adattatore vero."""
    from impostazioni.pezzi import ELENCO
    f, e = b.finestra, b.esito
    e['rotte'], e['vuote'] = {}, []
    argomenti = {'app': 'org.gnome.Nautilus.desktop', 'notifiche-app': 'org.gnome.Nautilus.desktop',
                 'user': __import__('getpass').getuser(), 'print-queue': 'nessuna', 'color-info': ('/non/esiste', 'x')}
    for nome, voce in list(ELENCO.items()):
        if nome == 'bt-pair' or voce.disegna is None or voce.c_e and not voce.c_e():
            continue
        try:
            f.vai(nome, argomenti.get(nome))
        except Exception:
            e['rotte'][nome] = traceback.format_exc()[-600:]
            continue
        yield lambda nome=nome: len(b.scritte(f.posto)) > 0
    from impostazioni.finestra import ALTRI_NOMI
    pannelli = [r.split()[-1] for v in Path('/usr/share/applications').glob('gnome-*-panel.desktop')
                for r in v.read_text().splitlines() if r.startswith('Exec=gnome-control-center ')]
    e['pannelli di GNOME senza pagina'] = [n for n in pannelli if ALTRI_NOMI.get(n, n) not in ELENCO]
    f.vai('app')
    e['senza soggetto'] = f.pagina.voce.nome


def comandi(app, b):
    from gi.repository import Gio, Gtk
    from impostazioni import reti
    from impostazioni.finestra import cerca
    from impostazioni.sistema import passwd
    f, riga, scrivi, chiudi = _strumenti(b)
    e = b.esito

    # Levetta e chiave, nei due sensi
    ifaccia = Gio.Settings.new('org.gnome.desktop.interface')
    f.vai('datetime')
    yield .6
    prima = ifaccia.get_boolean('clock-show-seconds')
    riga('Secondi').levetta.premi()
    yield .2
    e['levetta scrive'] = ifaccia.get_boolean('clock-show-seconds') is not prima
    ifaccia.set_boolean('clock-show-seconds', prima)
    yield .3
    e['levetta segue'] = riga('Secondi').levetta.accesa is prima

    # Ricerca e passaggio tra le pagine
    e['cerca'] = [(v.nome, r) for v, r in cerca('risoluz')]
    e['cerca un nome vecchio'] = 'wifi' in [v.nome for v, _ in cerca('wireless')]
    f.vai('sources')
    f.sali()
    e['sale'] = f.pagina.voce.nome

    # Proxy
    f.vai('network')
    yield .6
    b.premi('Proxy di rete')
    yield .3
    d = f.get_visible_dialog()
    b.premi('Manuale', d)
    b.premi('Applica', d)
    e['proxy vuoto'] = 'Scrivi almeno un proxy.' in b.scritte(d)
    next(w for w in b.tutti(Gtk.Entry, dentro=d) if w.get_mapped()).set_text('proxy.esempio.it')
    b.premi('Applica', d)
    yield .4
    http = Gio.Settings.new('org.gnome.system.proxy.http')
    e['proxy'] = [Gio.Settings.new('org.gnome.system.proxy').get_string('mode'), http.get_string('host'), http.get_int('port')]
    e['proxy riga'] = riga('Proxy di rete').dentro.valore.get_text()

    # WireGuard e profilo cablato: si costruiscono e NetworkManager li approva, ma non si salvano.
    pronte = []
    reti.aggiungi = lambda p, c, con: pronte.append(con)
    b.premi('Aggiungi VPN…')
    yield .3
    b.premi('WireGuard', f.get_visible_dialog())
    yield .3
    scrivi('Chiave privata', 'corta')
    b.premi('Aggiungi', f.get_visible_dialog())
    e['chiave sbagliata'] = any('chiave WireGuard' in s for s in b.scritte(f.get_visible_dialog())) and not pronte
    for nome, valore in (('Chiave privata', CHIAVE), ('Indirizzi', '10.8.0.2/24, fd00::2'), ('DNS', '10.8.0.1'),
                         ('Chiave pubblica', CHIAVE), ('Endpoint', 'casa.esempio.it:51820')):
        scrivi(nome, valore)
    b.premi('Aggiungi', f.get_visible_dialog())
    yield .4
    e['dialogo chiuso'] = f.get_visible_dialog() is None
    w, ip = pronte[0].get_setting_by_name('wireguard'), pronte[0].get_setting_ip4_config()
    e['wireguard'] = [w.get_private_key(), w.get_peer(0).get_endpoint(), w.get_peer(0).get_allowed_ips_len(), ip.get_method(),
                      ip.get_address(0).get_address(), ip.get_address(0).get_prefix(), ip.get_dns(0),
                      pronte[0].get_setting_ip6_config().get_address(0).get_address()]

    if any(r.nome == 'Aggiungi un profilo…' for r in b.tutti(classe='riga', dentro=f.posto)):
        b.premi('Aggiungi un profilo…')
        yield .3
        d = f.get_visible_dialog()
        b.premi('IPv4', d)
        yield .2
        next(t for t in b.tutti(Gtk.CheckButton, dentro=d) if t.get_mapped() and 'Manuale' in b.scritte(t.get_parent())).set_active(True)
        yield .2
        scrivi('Indirizzo', '192.168.1.50')
        scrivi('Maschera di rete', '255.255.255.0')
        scrivi('Gateway', '10.0.0.1')
        b.premi('Aggiungi', d)
        e['gateway fuori rete'] = [any('nella rete 192.168.1.0/24' in s for s in b.scritte(d)), d.get_default_widget().get_sensitive()]
        scrivi('Gateway', '192.168.1.1')
        scrivi('Server DNS (separati da virgole)', '9.9.9.9, 1.1.1.1')
        scrivi('Percorsi (destinazione / maschera / gateway; …)', '10.0.0.0/255.0.0.0/192.168.1.2')
        b.premi('Aggiungi', d)
        yield .3
        ip = pronte[1].get_setting_ip4_config()
        e['ip a mano'] = [ip.get_method(), ip.get_address(0).get_prefix(), ip.get_gateway(), ip.get_num_dns(),
                          ip.get_route(0).get_dest(), ip.get_route(0).get_prefix()]
    chiudi()

    # Password: un finto `passwd`, che spegne l'eco come quello vero
    finto = Path(b.base, 'finto.py')
    finto.write_text("import getpass,sys\n"
                     "if getpass.getpass('Current password: ') != 'vecchia': print('Authentication token manipulation error'); sys.exit(10)\n"
                     "a = getpass.getpass('New password: ')\n"
                     "b = getpass.getpass('Retype new password: ')\n"
                     "if len(a) < 8: print('BAD PASSWORD: too short'); sys.exit(10)\n"
                     "sys.exit(0 if a == b else 10)\n")
    comando = (sys.executable, str(finto))
    e['password'] = [passwd('vecchia', 'nuova-lunga', comando), passwd('altra', 'nuova-lunga', comando),
                     passwd('vecchia', 'corta', comando)]


def audio(app, b):
    """Un PipeWire tutto nostro, nella cartella isolata: il volume vero non si tocca."""
    from gi.repository import Gtk
    f, _, _, _ = _strumenti(b)
    e = b.esito
    f.vai('sound')
    yield .8
    e['senza servizio'] = any('non risponde' in s for s in b.scritte(f.posto))
    conf = Path(os.environ['XDG_CONFIG_HOME'], 'pipewire/pipewire.conf.d')
    conf.mkdir(parents=True)
    (conf / 'x.conf').write_text('context.objects = [ { factory = metadata args = { metadata.name = default } } ]')
    muti = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    servizi = [subprocess.Popen(['pipewire'], **muti)]
    yield 1
    servizi.append(subprocess.Popen(['pipewire-pulse'], **muti))
    yield 1
    try:
        for n in ('Casse', 'Cuffie'):
            subprocess.run(['pactl', 'load-module', 'module-null-sink', f'sink_name={n}',
                            f'sink_properties=device.description={n}'], check=True, **muti)
        subprocess.run(['pw-metadata', '0', 'default.audio.sink', '{"name":"Casse"}'], check=True, **muti)
        f.vai('sound')
        yield 1.2

        def cursore():
            return next(c for c in b.tutti(Gtk.Scale, dentro=f.posto) if c.get_mapped())
        e['uscita'] = b.scritte(f.posto)[2]
        cursore().set_value(40)
        yield .8
        letto = subprocess.run(['pactl', 'get-sink-volume', 'Casse'], capture_output=True, text=True).stdout
        e['volume'] = ' 40%' in letto
        subprocess.run(['pactl', 'set-sink-volume', 'Casse', '75%'], check=True)
        yield 1
        e['volume da fuori'] = round(cursore().get_value())
    finally:
        for s in servizi:
            s.terminate()


def schermi(app, b):
    """Due schermi virtuali."""
    from gi.repository import GLib
    from impostazioni.schermi import MUTTER
    f, riga, _, chiudi = _strumenti(b)
    e = b.esito
    f.vai('display')
    yield .8
    b.foto('due')
    e['linguette'] = [s for s in b.scritte(f.posto) if s in ('Estendi', 'Duplica', 'Uno solo', 'Identifica', 'Schermo principale')]
    s = f.pagina.stato['s']
    e['fermo'] = s.cambiato
    riga('Orientamento').emit('clicked')
    yield .3
    e['orientamenti'] = len(b.tutti(classe='riga-scelta', dentro=f.get_visible_dialog()))
    b.premi('Verticale a sinistra', f.get_visible_dialog()) if 'Verticale a sinistra' in b.scritte(
        f.get_visible_dialog()) else b.tutti(classe='riga-scelta', dentro=f.get_visible_dialog())[1].emit('clicked')
    yield .4
    chiudi()
    e['cambiato'] = f.pagina.stato['s'].cambiato
    # Mutter controlla la disposizione (metodo 0 = solo verifica, non applica).
    pezzi = [(x, y, k, g, primo, [(c, m, {n: GLib.Variant('u', v) for n, v in x_.items()}) for c, m, x_ in dentro])
             for x, y, k, g, primo, dentro in f.pagina.stato['s'].manda()]
    MUTTER.chiama('ApplyMonitorsConfig', '(uua(iiduba(ssa{sv}))a{sv})', f.pagina.stato['s'].serie, 0, pezzi, {})
    e['mutter approva'] = True
    b.premi('Annulla')
    yield .3
    e['annullato'] = f.pagina.stato['s'].cambiato
