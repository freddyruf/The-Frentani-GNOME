"""Il filtro del mixer, dentro un PipeWire a parte: l'audio vero non si tocca."""
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

LOGICA = Path(__file__).parents[1] / 'shell/js/ui/frentani/audio-logica.js'

# Gira dentro dbus-run-session: PipeWire, il gestore senza schede audio
# (profilo "policy"), un'uscita finta, il filtro e un flusso di silenzio.
PROVA = r'''
pipewire >pw.log 2>&1 & A=$!; sleep 1
wireplumber -p policy >wp.log 2>&1 & C=$!; sleep 1.5
pw-cli create-node adapter '{ factory.name=support.null-audio-sink node.name=finta media.class=Audio/Sink object.linger=true audio.position=[FL FR] }' >/dev/null
sleep 0.5
pipewire -c "$PWD/mixer.conf" >filtro.log 2>&1 & B=$!; sleep 1
pw-cat -p --raw --format s16 --rate 48000 --channels 2 - </dev/zero >cat.log 2>&1 & D=$!; sleep 2
pw-link -l
echo ---PRIMA; pw-cli enum-params frentani.mixer Props
pw-cli set-param frentani.mixer Props "$(cat parametri)" >/dev/null; sleep 0.5
echo ---DOPO; pw-cli enum-params frentani.mixer Props
kill $D $B $C $A
'''


def gjs(codice, cartella):
    script = cartella / 'stampa.js'
    script.write_text(f"import * as L from '{LOGICA.as_uri()}';\n{codice}")
    return subprocess.run(['gjs', '-m', str(script)], capture_output=True, text=True,
                          timeout=30, check=True).stdout


def valore(uscita, nome):
    righe = [r.strip() for r in uscita.splitlines()]
    return float(righe[righe.index(f'String "{nome}"') + 1].split()[1].replace(',', '.'))


def test_il_filtro_si_inserisce_da_solo_e_cambia_mentre_suona(tmp_path):
    if not all(map(shutil.which, ('pipewire', 'wireplumber', 'pw-cat'))):
        pytest.skip('PipeWire non installato')
    corsa = tmp_path / 'run'
    corsa.mkdir(mode=0o700)
    ambiente = {**os.environ, 'XDG_RUNTIME_DIR': str(corsa), 'PIPEWIRE_RUNTIME_DIR': str(corsa),
                'XDG_CONFIG_HOME': str(tmp_path / 'config'),
                'XDG_STATE_HOME': str(tmp_path / 'stato'), 'HOME': str(tmp_path)}
    ambiente.pop('PIPEWIRE_REMOTE', None)
    (tmp_path / 'mixer.conf').write_text(gjs("print(L.confFiltro('rock'));", tmp_path))
    (tmp_path / 'parametri').write_text(gjs("print(L.parametri('ambient'));", tmp_path))
    uscita = subprocess.run(['dbus-run-session', 'bash', '-c', PROVA], env=ambiente,
                            cwd=tmp_path, capture_output=True, text=True, timeout=60).stdout
    collegamenti, resto = uscita.split('---PRIMA')
    prima, dopo = resto.split('---DOPO')
    assert 'pw-cat:output_FL\n  |-> frentani.mixer:playback_FL' in collegamenti, collegamenti
    assert 'frentani.mixer.uscita:output_FL\n  |-> finta:playback_FL' in collegamenti
    assert [valore(prima, n) for n in ('b1:Gain', 'b6:Gain', 'pre:Mult')] == [6, 6, 0.501]
    assert [valore(dopo, n) for n in ('b1:Gain', 'b6:Gain')] == [1.5, 6]


def test_il_filtro_si_spegne_con_chi_lo_ha_avviato(tmp_path):
    # Chiusa la finestra di prova, il mixer restava acceso sull'audio vero.
    pid = gjs("""import Gio from 'gi://Gio';
const p = Gio.Subprocess.new([...L.LEGATO, 'sleep', '30'], 0);
const GLib = (await import('gi://GLib')).default;
GLib.usleep(300000);
print(p.get_identifier());""", tmp_path).strip()
    time.sleep(.5)
    stato = Path(f'/proc/{pid}/stat')
    vivo = stato.exists() and stato.read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    if vivo:
        os.kill(int(pid), 9)
    assert not vivo
