"""Posti e pose della Libreria: nessuna grafica, casuale con seme."""
import math
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria.disposizione import ALTEZZA, MARGINE, X0, X1, Disposizione, Posto  # noqa: E402


def rettangolo(p):
    """Angoli di un gioco, rifatti qui da capo: la prova non si fida del calcolo dell'app."""
    a, w, h = math.radians(p.angolo), p.larga, p.alta
    punti = [(x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)) for x, y in
             ((0, 0), (w, 0), (w, h), (0, h))]
    mx, my = min(x for x, _ in punti), min(y for _, y in punti)
    return [(x - mx + p.x, y - my + p.su) for x, y in punti]


def separati(a, b, tolleranza=.6):
    for poligono in (a, b):
        for (x1, y1), (x2, y2) in zip(poligono, poligono[1:] + poligono[:1]):
            nx, ny = y1 - y2, x2 - x1
            lungo = math.hypot(nx, ny) or 1
            pa, pb = ([(x * nx + y * ny) / lungo for x, y in q] for q in (a, b))
            if max(pa) <= min(pb) + tolleranza or max(pb) <= min(pa) + tolleranza:
                return True
    return False


def sbagli(d):
    """Ogni regola che la disposizione rompe."""
    trovati, vivi = [], [p for p in d.posti.values() if not p.assente and p.posa != 'targa']
    for p in vivi:
        angoli = rettangolo(p) if p.genere == 'gioco' else p.poligono()
        if min(x for x, _ in angoli) < X0 - .01 or max(x for x, _ in angoli) > X1 + .01:
            trovati.append(('fuori mensola', p))
        if max(y for _, y in angoli) > ALTEZZA or min(y for _, y in angoli) < -.01:
            trovati.append(('fuori in altezza', p))
        for q in vivi:
            if p.id < q.id and (p.libreria, p.mensola) == (q.libreria, q.mensola):
                altri = rettangolo(q) if q.genere == 'gioco' else q.poligono()
                if not separati(angoli, altri):
                    trovati.append(('sovrapposti', p, q))
    return trovati


def piena(seme, quanti, **altro):
    d = Disposizione(seme=seme)
    for n in range(quanti):
        d.metti(f'g{n}', **altro)
    return d


@pytest.mark.parametrize('seme', range(25))
def test_nessuna_sovrapposizione_e_niente_fuori_mensola(seme):
    d = piena(seme, 90)
    assert sbagli(d) == []
    assert sum(p.genere == 'gioco' for p in d.posti.values()) == 90


def test_stesso_seme_stessi_posti_e_seme_diverso_altri_posti():
    assert piena(3, 20).posti == piena(3, 20).posti
    assert piena(3, 20).posti != piena(4, 20).posti


def test_chi_c_e_gia_non_si_muove_quando_arriva_un_gioco():
    d = piena(1, 12)
    prima = {i: replace(p) for i, p in d.posti.items()}
    d.metti('nuovo')
    assert {i: d.posti[i] for i in prima} == prima


def test_pesi_delle_pose():
    pose = [Disposizione(seme=n).metti('g').posa for n in range(600)]
    parte = {posa: pose.count(posa) / 600 for posa in ('fronte', 'appoggiata', 'costa', 'piatto')}
    for posa, atteso in (('fronte', .5), ('appoggiata', .2), ('costa', .2), ('piatto', .1)):
        assert abs(parte[posa] - atteso) < .06, parte


def test_chi_e_stato_giocato_da_poco_sta_piu_spesso_di_fronte():
    di_fronte = [sum(Disposizione(seme=n).metti('g', recente=r).posa == 'fronte' for n in range(300)) for r in (False, True)]
    assert di_fronte[1] > di_fronte[0] * 1.3


@pytest.mark.parametrize('seme', range(10))
def test_misure_delle_pose_e_sostegni(seme):
    d = piena(seme, 40)
    for p in (p for p in d.posti.values() if p.genere == 'gioco'):
        if p.posa in ('fronte', 'appoggiata'):
            assert 134 <= p.larga <= 172 and p.alta == pytest.approx(p.larga * 1.5)
            assert p.angolo == 0 if p.posa == 'fronte' else 7 <= abs(p.angolo) <= 12
        elif p.posa == 'costa':
            assert p.larga == 42 and 206 <= p.alta <= 232 and p.sostegno in d.posti
        else:
            assert 200 <= p.larga <= 226 and p.alta == 36
        if p.posa == 'appoggiata':
            # Toccare vuol dire toccare: spostandolo di 2 verso il sostegno ci entra dentro.
            q = d.posti[p.sostegno]
            spinto = replace(p, x=p.x + math.copysign(2, p.angolo))
            assert not separati(rettangolo(spinto), q.poligono(), 0)


@pytest.mark.parametrize('seme', range(10))
def test_gruppi_di_coste_e_pile(seme):
    d = piena(seme, 80)
    for p in d.posti.values():
        assert len(d.pila(p)) <= 4 + 1 and len(d.gruppo(p)) <= 5
        assert p.su == 0 or d.posti[p.sostegno].posa == 'piatto'


def test_margine_tra_chi_non_si_tocca():
    d = piena(5, 30)
    vivi = [p for p in d.posti.values() if p.posa != 'targa']
    for p in vivi:
        for q in vivi:
            legati = q.id in (p.sostegno, *d.pila(p)) or q.sostegno == p.id or p.id in d.pila(q) or p.posa == q.posa == 'costa'
            if p.id < q.id and (p.libreria, p.mensola) == (q.libreria, q.mensola) and not legati:
                a, b = sorted((p.scatola, q.scatola))
                assert b[0] - a[1] >= MARGINE - .01, (p, q)


def test_quando_non_c_e_posto_nasce_una_libreria():
    d = Disposizione(seme=1)
    assert d.librerie == 1
    n = 0
    while d.librerie == 1:
        d.metti(f'g{n}')
        n += 1
    assert n > 15
    assert d.posti[f'g{n - 1}'].libreria == 1
    assert any(p.genere == 'oggetto' and p.libreria == 1 for p in d.posti.values())
    assert sbagli(d) == []


def test_opzioni_senza_appoggi_e_senza_caso():
    assert not [p for p in piena(2, 40, appoggia=False).posti.values() if p.posa == 'appoggiata']
    a, b = (Disposizione(seme=s).metti('g', caso=False) for s in (1, 2))
    assert a == b and a.posa == 'fronte'


def appoggiato(lato):
    """Un gioco che pende da quel lato contro un altro, che poi va via."""
    d = Disposizione(seme=0, posti=[Posto('muro', 'gioco', 'fronte', 160, 240, x=800)])
    p = Posto('g', 'gioco', 'appoggiata', 150, 225, angolo=10 * lato, sostegno='muro')
    d.accosta(p, d.posti['muro'])
    d.posti['g'] = p
    return d


@pytest.mark.parametrize('lato', (-1, 1))
def test_senza_sostegno_si_raddrizza_e_chi_torna_riprende_il_posto(lato):
    d = appoggiato(lato)
    prima = replace(d.posti['muro'])
    cambiati = d.assenti({'muro'})
    assert cambiati == {'g'} and d.posti['g'].posa == 'fronte' and d.posti['g'].angolo == 0
    assert d.posti['g'].sostegno is None and sbagli(d) == []
    d.presenti({'muro'})
    assert d.posti['muro'] == prima and sbagli(d) == []


def test_il_disco_staccato_e_riattaccato_rimette_tutto_com_era():
    d = piena(7, 40)
    prima = {i: replace(p) for i, p in d.posti.items()}
    tutti = {i for i, p in d.posti.items() if p.genere == 'gioco'}
    d.assenti(tutti)
    assert all(d.posti[i].assente for i in tutti)
    d.presenti(tutti)
    assert d.posti == prima


@pytest.mark.parametrize('seme', range(8))
def test_andate_e_ritorni_non_creano_sovrapposizioni(seme):
    d = piena(seme, 45)
    for giro in range(6):
        via = {f'g{n}' for n in range(giro, 45, 6)}
        prima = {i: d.posti[i].x for i in via if d.posti[i].posa in ('fronte', 'costa')}
        d.assenti(via)
        assert sbagli(d) == []
        d.metti(f'nuovo{giro}')
        d.presenti(via)
        assert sbagli(d) == []
        assert {i: d.posti[i].x for i in prima} == prima


def test_il_posto_di_chi_manca_resta_riservato():
    d = Disposizione(seme=1)
    p = replace(d.metti('via'))
    d.assenti({'via'})
    for n in range(12):
        d.metti(f'g{n}')
    d.presenti({'via'})
    assert d.posti['via'] == p


def test_togliere_dalla_pila_fa_scendere_chi_sta_sopra():
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'piatto', 220, 36, x=500),
                                    Posto('b', 'gioco', 'piatto', 210, 36, x=505, su=36, sostegno='a'),
                                    Posto('c', 'gioco', 'piatto', 200, 36, x=505, su=72, sostegno='b')])
    d.togli('a')
    assert 'a' not in d.posti
    assert [(d.posti[i].su, d.posti[i].sostegno) for i in 'bc'] == [(0, None), (36, 'b')]


def test_spostare_sceglie_il_punto_libero_piu_vicino():
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'fronte', 150, 225, x=300),
                                    Posto('b', 'gioco', 'fronte', 150, 225, x=900)])
    assert d.sposta('b', 0, 1, 1000) and (d.posti['b'].mensola, d.posti['b'].x) == (1, 1000)
    assert d.sposta('b', 0, 0, 310)  # sopra ad a: finisce accanto, a 8 px
    assert d.posti['b'].x == pytest.approx(300 + 150 + MARGINE) and sbagli(d) == []
    assert d.sposta('b', 0, 0, 5000) and d.posti['b'].x == pytest.approx(X1 - 150)


def test_spostare_su_una_mensola_piena_non_cambia_nulla():
    d = Disposizione(seme=0, posti=[*(Posto(f'p{n}', 'gioco', 'fronte', 172, 258, x=80 + n * 180) for n in range(9)),
                                    Posto('resto', 'gioco', 'fronte', 134, 201, x=1705),
                                    Posto('b', 'gioco', 'fronte', 150, 225, mensola=1, x=900)])
    prima = replace(d.posti['b'])
    assert not d.sposta('b', 0, 0, 400)
    assert d.posti['b'] == prima


def test_cambia_posa_gira_tra_le_tre_e_torna():
    d = Disposizione(seme=0)
    d.metti('g', caso=False)
    pose = []
    for _ in range(4):
        assert d.cambia_posa('g')
        pose.append(d.posti['g'].posa)
        assert sbagli(d) == []
    assert pose == ['costa', 'piatto', 'fronte', 'costa']


def test_ruota_inclina_solo_se_c_e_un_appoggio():
    d = Disposizione(seme=0, posti=[Posto('g', 'gioco', 'fronte', 150, 225, x=1000)])
    assert not d.ruota('g') and d.posti['g'].angolo == 0
    d.posti['muro'] = Posto('muro', 'gioco', 'fronte', 160, 240, x=1000 + 150 + 30)
    assert d.ruota('g') and d.posti['g'].angolo > 0 and d.posti['g'].sostegno == 'muro' and sbagli(d) == []
    assert d.ruota('g') and d.posti['g'].angolo == 0 and sbagli(d) == []


def test_altro_posto_cambia_solo_quel_gioco():
    d = piena(9, 10)
    legati = {'g3', *(i for i, p in d.posti.items() if p.sostegno == 'g3')}
    prima = {i: replace(p) for i, p in d.posti.items()}
    d.altro_posto('g3')
    assert d.posti['g3'] != prima['g3'] and sbagli(d) == []
    assert all(d.posti[i] == p for i, p in prima.items() if i not in legati)


def test_oggetti_nel_cassetto_e_di_nuovo_sulla_mensola():
    d = piena(4, 3)
    d.togli('robot@0')
    assert sbagli(d) == []
    assert d.aggiungi_oggetto('robot', 0, 1, 900) and d.posti['robot@0'].mensola == 1
    assert sbagli(d) == []


def test_mille_giochi():
    d = piena(1, 1000)
    assert d.librerie > 10 and sbagli(d) == []
