import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria.archivio import Archivio  # noqa: E402
from libreria.disposizione import Disposizione  # noqa: E402
from libreria.sorgenti import Esito, Gioco  # noqa: E402


def gioco(n, sorgente='steam', **altro):
    return Gioco(f'{sorgente}:{n}', sorgente, f'Gioco {n}', ['steam', f'steam://rungameid/{n}'], **altro)


def test_posti_e_giochi_uguali_dopo_il_riavvio(tmp_path):
    file = tmp_path / 'dati' / 'libreria.db'
    a, d = Archivio(file), Disposizione(seme=1)
    for n in range(40):
        a.salva(gioco(n))
        d.metti(f'steam:{n}')
    d.assenti({'steam:3'})
    a.salva_posti(d)
    a['targa'] = 'PROVA'
    a.chiudi()
    b = Archivio(file)
    assert b.posti() == d.posti and b.giochi['steam:7'] == gioco(7) and b['targa'] == 'PROVA' and b['altro'] is None


def test_aggiorna_dice_chi_e_nuovo_chi_torna_e_chi_sparisce(tmp_path):
    a = Archivio(tmp_path / 'l.db')
    assert a.aggiorna({'steam': Esito([gioco(1), gioco(2)])}) == (['steam:1', 'steam:2'], [], [])
    assert a.aggiorna({'steam': Esito([gioco(2)])}) == ([], [], ['steam:1'])
    assert not a.giochi['steam:1'].presente
    assert a.aggiorna({'steam': Esito([gioco(1), gioco(2)])}) == ([], ['steam:1'], [])


def test_una_sorgente_in_errore_non_fa_sparire_i_suoi_giochi(tmp_path):
    a = Archivio(tmp_path / 'l.db')
    a.aggiorna({'steam': Esito([gioco(1)])})
    assert a.aggiorna({'steam': Esito(stato='errore')}) == ([], [], [])
    assert a.giochi['steam:1'].presente


def test_aggiornare_non_perde_quello_che_ha_scelto_l_utente(tmp_path):
    a = Archivio(tmp_path / 'l.db')
    a.aggiorna({'steam': Esito([gioco(1, minuti=10)])})
    a.salva(replace(a.giochi['steam:1'], copertina_mia='/mia.png', descrizione='Una frase'))
    a.aggiorna({'steam': Esito([gioco(1, minuti=25)])})
    g = Archivio(tmp_path / 'l.db').giochi['steam:1']
    assert (g.minuti, g.copertina_mia, g.descrizione) == (25, '/mia.png', 'Una frase')


def test_chi_e_stato_tolto_non_ricompare(tmp_path):
    a = Archivio(tmp_path / 'l.db')
    a.aggiorna({'steam': Esito([gioco(1)])})
    a.nascondi('steam:1')
    assert a.aggiorna({'steam': Esito([gioco(1)])}) == ([], [], [])
    assert a.nascosti() == ['steam:1'] and a.sullo_scaffale() == []
    a.rimetti_nascosti()
    assert a.aggiorna({'steam': Esito([gioco(1)])}) == ([], ['steam:1'], [])


def test_i_giochi_a_mano_restano_finche_c_e_il_programma(tmp_path):
    programma = tmp_path / 'avvia.sh'
    programma.write_text('#!/bin/sh\n')
    programma.chmod(0o755)
    a = Archivio(tmp_path / 'l.db')
    a.salva(Gioco('mano:1', 'mano', 'Mio', [str(programma), '--piena']))
    assert a.aggiorna({}) == ([], [], [])
    programma.unlink()
    assert a.aggiorna({}) == ([], [], ['mano:1'])


def test_anche_un_gioco_a_mano_tolto_si_puo_rimettere(tmp_path):
    a = Archivio(tmp_path / 'l.db')
    a.salva(Gioco('mano:1', 'mano', 'Mio', ['true']))
    a.nascondi('mano:1')
    assert a.nascosti() == ['mano:1'] and a.sullo_scaffale() == []


def test_archivio_rovinato_viene_messo_da_parte(tmp_path):
    file = tmp_path / 'l.db'
    file.write_text('non sono un database ' * 50)
    a = Archivio(file)
    assert a.giochi == {} and len(list(tmp_path.glob('l.db.rovinato*'))) == 1
