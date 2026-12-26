import subprocess
import sys
from pathlib import Path


def test_logica_del_dock():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('logica_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_dell_audio():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('audio_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_delle_emoji():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('emoji_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_delle_notifiche_e_del_meteo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('notifiche_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_disposizioni_di_tastiera_da_xkb():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('xkb_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_disposizione_della_tastiera_su_schermo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('tastiera_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_logica_del_centro_di_controllo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('controllo_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr

def test_misure_che_seguono_carattere_e_schermo():
    esito = subprocess.run(['gjs', '-m', str(Path(__file__).with_name('misure_test.js'))],
                           capture_output=True, text=True, timeout=30)
    assert esito.returncode == 0, esito.stderr


def test_il_disco_vola_frena_viene_agganciato_e_tirato_dentro_a_velocita_costante():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps/libreria'))
    import disco
    casa, bordo, d = 600, 1920, 340
    x = lambda ms: disco.moto(ms, casa, bordo, d, 400)[0]
    passi = lambda da, a: [x(t + 10) - x(t) for t in range(da, a - 9, 10)]
    fine_uscita = disco.ESCE
    fine_volo = fine_uscita + disco.VOLO
    fine_presa = fine_volo + disco.PRESA
    assert x(0) == casa and x(fine_uscita) > casa + 200  # esce di lato dalla custodia
    volo = passi(fine_uscita, fine_volo)
    assert min(volo) >= 0 and volo[-1] < max(volo) / 8   # arriva rallentando
    assert x(fine_volo) + d / 2 > bordo                  # è già nella fessura, con un pezzo fuori
    assert x(fine_volo) - d / 2 < bordo - d / 2
    assert max(abs(p) for p in passi(fine_volo, fine_presa)) < 2   # l'aggancio: quasi fermo
    tiro = passi(fine_presa, fine_presa + disco.TIRO)
    assert max(tiro) - min(tiro) < .01 and .8 < tiro[0] * 100 / d < 1.2  # costante, circa un diametro al secondo
    assert x(disco.DURATA) - d / 2 >= bordo               # alla fine non si vede più


def test_un_gioco_gia_visto_e_ancora_vivo_non_richiede_di_rileggere_i_processi():
    for cartella in ('apps', 'apps/libreria'):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / cartella))
    from libreria import avvio
    assert avvio.ancora_vivi({})                                            # niente acceso: niente da cercare
    assert avvio.ancora_vivi({'a': avvio.Vivo({1, 999_999_999}, 0)})        # gli resta un processo
    assert not avvio.ancora_vivi({'a': avvio.Vivo({1}, 0), 'b': avvio.Vivo({999_999_999}, 0)})  # uno è finito
