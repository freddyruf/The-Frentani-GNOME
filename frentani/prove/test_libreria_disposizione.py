"""Posti e pose della Libreria: nessuna grafica, casuale con seme."""
import math
import sys
from dataclasses import replace
from pathlib import Path

import gi
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps'))
from libreria.disposizione import (ALTEZZA, FRONTE, MARGINE, OGGETTI, PIANI, PIANO, POGGIA, SAGOME, X0, X1, Disposizione, Posto,  # noqa: E402
                                   facce, involucro)

gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf  # noqa: E402


def scatola(p):
    """Gli otto angoli di un gioco visti dalla stanza, rifatti qui da capo: la prova non si fida del calcolo dell'app.
    Prima si mette la scatola come dice la posa, poi si gira sul piano della mensola, poi si inclina."""
    w, h, s = {'costa': (p.alta / 1.5, p.alta, p.larga), 'piatto': (p.larga / 1.5, p.larga, p.alta),
               'coricata': (p.alta, p.larga, 36)}.get(p.posa, (p.larga, p.alta, 36))
    giro, pende = math.radians(p.giro), math.radians(p.angolo)
    punti = []
    for x in (-w / 2, w / 2):
        for y in (-h / 2, h / 2):
            for z in (-s / 2, s / 2):
                a = {0: (x, y), 180: (-x, -y), 90: (-y, x), -90: (y, -x)}[p.verso]
                destra, su, avanti = {'costa': (z, a[1], -a[0]), 'piatto': (-y, z, -x)}.get(p.posa, (*a, z))
                destra, avanti = destra * math.cos(giro) + avanti * math.sin(giro), avanti * math.cos(giro) - destra * math.sin(giro)
                destra, su = destra * math.cos(pende) + su * math.sin(pende), su * math.cos(pende) - destra * math.sin(pende)
                punti.append((destra, su - avanti * .25))
    mx, my = min(x for x, _ in punti), min(y for _, y in punti)
    return involucro([(x - mx + p.x, y - my + p.su) for x, y in punti])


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
    figure = {p.id: scatola(p) if p.genere == 'gioco' else p.poligono() for p in vivi}
    mensole = {}
    for p in vivi:
        angoli = figure[p.id]
        if min(x for x, _ in angoli) < X0 - .01 or max(x for x, _ in angoli) > X1 + .01:
            trovati.append(('fuori mensola', p))
        if max(y for _, y in angoli) > ALTEZZA or min(y for _, y in angoli) < -.01:
            trovati.append(('fuori in altezza', p))
        pila = d.pila(p)
        for q in mensole.setdefault((p.libreria, p.mensola), []):
            if q.id not in pila:
                if not separati(angoli, figure[q.id]):
                    trovati.append(('sovrapposti', p, q))
                continue
            # In una pila chi sta sopra copre alla vista la faccia di chi sta sotto: lì conta l'altezza.
            giu, su = sorted((p, q), key=lambda r: r.su)
            if giu.quota + giu.alta > su.quota + 1:
                trovati.append(('uno dentro l’altro', p, q))
        mensole[p.libreria, p.mensola].append(p)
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


def test_le_pose_sono_tante_e_strane():
    primi = [Disposizione(seme=n).metti('g') for n in range(400)]
    parte = {posa: sum(p.posa == posa for p in primi) / 400 for posa in ('fronte', 'appoggiata', 'coricata', 'costa', 'piatto')}
    assert min(parte.values()) > .08 and max(parte.values()) < .36, parte
    assert not any(p.verso == 180 for p in primi), 'nessuno sta a testa in giù'
    assert all(p.giro for p in primi), 'nessuno sta perfettamente dritto davanti'
    pendenze = [p.angolo for p in primi if p.angolo]
    assert min(pendenze) < -24 and max(pendenze) > 24 and min(map(abs, pendenze)) < 12


def test_qualcuno_sta_in_piedi_su_una_pila():
    d = [piena(seme, 40) for seme in range(6)]
    assert any(p.su and p.posa in ('fronte', 'coricata') for x in d for p in x.posti.values() if p.genere == 'gioco')


def test_qualcuno_sta_in_cima_agli_oggetti_con_il_piano():
    sotto = [x.posti[p.sostegno] for x in (piena(seme, 40) for seme in range(6)) for p in x.posti.values() if p.su]
    assert {q.nome for q in sotto if q.genere == 'oggetto'} == {'clessidra', 'scatola'}


def test_i_posti_salvati_prima_del_3d_si_leggono_ancora():
    vecchio = Posto(id='g', genere='gioco', posa='fronte', larga=139, alta=208.5, angolo=0, libreria=0, mensola=0, x=116, su=0,
                    sostegno=None, assente=False)
    assert (vecchio.giro, vecchio.verso) == (0, 0) and Disposizione([vecchio]).libero(vecchio)


def test_chi_era_salvato_a_testa_in_giu_torna_dritto():
    assert Posto('g', 'gioco', 'fronte', 139, 208.5, giro=20, verso=180).verso == 0
    assert Posto('g', 'gioco', 'coricata', 208.5, 139, giro=20, verso=-90).verso == -90


def test_chi_c_era_prima_del_3d_prende_una_posa_nuova_una_volta_sola():
    d = Disposizione(seme=1, posti=[*Disposizione(seme=0).posti.values(),
                                    *(Posto(f'g{n}', 'gioco', 'fronte', 140, 210, x=x, mensola=m, assente=n == 2)
                                      for n, (m, x) in enumerate(((0, 100), (0, 480), (1, 900))))])
    oggetti = {i: replace(p) for i, p in d.posti.items() if p.genere == 'oggetto'}
    assert d.rinnova()
    assert {i: d.posti[i] for i in oggetti} == oggetti and sbagli(d) == []
    assert all(d.posti[f'g{n}'].giro for n in range(3)) and [d.posti[f'g{n}'].assente for n in range(3)] == [False, False, True]
    prima = {i: replace(p) for i, p in d.posti.items()}
    assert not d.rinnova() and d.posti == prima


def test_le_mensole_sono_spesse_e_i_giochi_ci_stanno_in_mezzo():
    assert FRONTE >= 2 * 21, 'prima il fronte era 21'
    for sopra, sotto in zip(PIANI, PIANI[1:]):
        assert sotto + POGGIA - ALTEZZA >= sopra + PIANO + FRONTE, 'il gioco più alto tocca la mensola di sopra'
    assert PIANI[0] + POGGIA - ALTEZZA >= 55 and PIANI[-1] + PIANO + FRONTE <= 1080 - 34, 'barra in alto, legno in basso'


@pytest.mark.parametrize('seme', range(6))
def test_le_facce_disegnate_riempiono_la_sagoma(seme):
    for p in (p for p in piena(seme, 40).posti.values() if p.genere == 'gioco'):
        viste = facce(p.misure, p.assi)
        assert 2 <= len(viste) <= 3, 'una scatola mostra due o tre facce'
        # Ogni faccia è un rettangolo portato sullo schermo da una matrice, con lo zero al centro della scatola.
        punti = [(xx * a + xy * b + dx, -(yx * a + yy * b + dy)) for _n, (w, h), (xx, yx, xy, yy, dx, dy), _o in viste
                 for a in (0, w) for b in (0, h)]
        largo, alto = p.ingombro
        vera = [(x - p.x - largo / 2, y - p.su - alto / 2) for x, y in p.poligono()]
        for n in range(24):
            c, s = math.cos(n * math.pi / 12), math.sin(n * math.pi / 12)
            assert max(x * c + y * s for x, y in punti) == pytest.approx(max(x * c + y * s for x, y in vera), abs=.01)


@pytest.mark.parametrize('posa, giro', [('costa', -20), ('piatto', 12)])
def test_il_titolo_sulla_costa_si_legge(posa, giro):
    p = Posto('g', 'gioco', posa, *((36, 225) if posa == 'costa' else (225, 36)), giro=giro)
    viste = {nome: m for nome, _misure, m, _ombra in facce(p.misure, p.assi)}
    xx, yx, xy, yy, *_ = viste['costa']
    # Il titolo corre lungo il lato lungo della costa: verso il basso se è in piedi, verso destra se è di piatto.
    assert yy > .9 if posa == 'costa' else xy > .9
    # La copertina non è mai allo specchio: base e altezza girano sempre nello stesso senso.
    assert all(xx * yy - yx * xy > 0 for xx, yx, xy, yy, *_ in viste.values())


def test_chi_e_stato_giocato_da_poco_sta_piu_spesso_di_fronte():
    di_fronte = [sum(Disposizione(seme=n).metti('g', recente=r).posa == 'fronte' for n in range(300)) for r in (False, True)]
    assert di_fronte[1] > di_fronte[0] * 1.3


@pytest.mark.parametrize('seme', range(10))
def test_misure_delle_pose_e_sostegni(seme):
    d = piena(seme, 40)
    for p in (p for p in d.posti.values() if p.genere == 'gioco'):
        if p.posa in ('fronte', 'appoggiata'):
            assert 128 <= p.larga <= 150 and p.alta == pytest.approx(p.larga * 1.5) and p.verso == 0
            assert p.angolo == 0 if p.posa == 'fronte' else 8 <= abs(p.angolo) <= 38
        elif p.posa == 'coricata':
            assert 128 <= p.alta <= 150 and p.larga == pytest.approx(p.alta * 1.5) and abs(p.verso) == 90
        elif p.posa == 'costa':
            assert p.larga == 36 and 192 <= p.alta <= 225 and p.sostegno in d.posti and -34 <= p.giro <= -8
        else:
            assert 192 <= p.larga <= 225 and p.alta == 36 and abs(p.giro) <= 30
        if p.posa == 'appoggiata':
            # Toccare vuol dire toccare: spostandolo di 2 verso il sostegno ci entra dentro.
            q = d.posti[p.sostegno]
            spinto = replace(p, x=p.x + math.copysign(2, p.angolo))
            assert not separati(scatola(spinto), q.poligono(), 0)


@pytest.mark.parametrize('seme', range(10))
def test_gruppi_di_coste_e_pile(seme):
    d = piena(seme, 80)
    for p in d.posti.values():
        assert len(d.pila(p)) <= 4 + 1 and len(d.gruppo(p)) <= 5
        assert p.su == 0 or d.posti[p.sostegno].posa == 'piatto' or d.posti[p.sostegno].nome in ('clessidra', 'scatola')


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
    assert a == b and a.posa == 'fronte' and a.giro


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
        prima = {i: d.posti[i].x for i in via if d.posti[i].posa in ('fronte', 'costa', 'coricata') and not d.posti[i].su}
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


def test_disinstallare_due_giochi_della_stessa_pila():
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'piatto', 220, 36, x=500),
                                    Posto('b', 'gioco', 'piatto', 210, 36, x=505, su=36, sostegno='a'),
                                    Posto('c', 'gioco', 'piatto', 200, 36, x=505, su=72, sostegno='b')])
    d.assenti({'b'})
    d.assenti({'a'})
    assert (d.posti['c'].su, d.posti['c'].sostegno) == (0, None)


@pytest.mark.parametrize('via', ('a', 'b', 'c', 'ab', 'ac', 'bc'))
def test_chi_stava_sotto_nella_pila_torna_sotto(via):
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'piatto', 220, 36, x=500),
                                    Posto('b', 'gioco', 'piatto', 210, 36, x=505, sostegno='a'),
                                    Posto('c', 'gioco', 'piatto', 200, 36, x=505, sostegno='b')])
    for sopra, sotto in ('ba', 'cb'):
        d.posti[sopra].su = d.posti[sopra].sopra(d.posti[sotto])
    prima = {i: replace(p) for i, p in d.posti.items()}
    d.assenti(set(via))
    d.presenti(set(via))
    assert d.posti == prima


@pytest.mark.parametrize('seme', range(6))
def test_ognuno_ritrova_la_sua_mensola(seme):
    d = piena(seme, 30)
    for id_ in [f'g{n}' for n in range(30)]:
        prima = d.posti[id_].x, d.posti[id_].su, d.posti[id_].mensola
        d.assenti({id_})
        d.presenti({id_})
        assert (d.posti[id_].x, d.posti[id_].su, d.posti[id_].mensola) == prima and sbagli(d) == []


def test_togliere_dalla_pila_fa_scendere_chi_sta_sopra():
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'piatto', 220, 36, x=500),
                                    Posto('b', 'gioco', 'piatto', 210, 36, x=505, su=36, sostegno='a'),
                                    Posto('c', 'gioco', 'piatto', 200, 36, x=505, su=72, sostegno='b')])
    d.togli('a')
    assert 'a' not in d.posti
    assert [(d.posti[i].su, d.posti[i].sostegno) for i in 'bc'] == [(0, None), (pytest.approx(36, abs=1), 'b')]


def test_spostare_sceglie_il_punto_libero_piu_vicino():
    d = Disposizione(seme=0, posti=[Posto('a', 'gioco', 'fronte', 150, 225, x=300),
                                    Posto('b', 'gioco', 'fronte', 150, 225, x=900)])
    assert d.sposta('b', 0, 1, 1000) and (d.posti['b'].mensola, d.posti['b'].x) == (1, 1000)
    assert d.sposta('b', 0, 0, 310)  # sopra ad a: finisce accanto, a 8 px
    assert d.posti['b'].x == pytest.approx(300 + 150 + MARGINE) and sbagli(d) == []
    assert d.sposta('b', 0, 0, 5000) and d.posti['b'].x == pytest.approx(X1 - 150)


def test_spostare_su_una_mensola_piena_non_cambia_nulla():
    d = Disposizione(seme=0, posti=[*(Posto(f'p{n}', 'gioco', 'fronte', 172, 240, x=80 + n * 180) for n in range(9)),
                                    Posto('resto', 'gioco', 'fronte', 134, 201, x=1705),
                                    Posto('b', 'gioco', 'fronte', 150, 225, mensola=1, x=900)])
    prima = replace(d.posti['b'])
    assert not d.sposta('b', 0, 0, 400)
    assert d.posti['b'] == prima


def test_cambia_posa_gira_tra_le_quattro_e_torna():
    d = Disposizione(seme=0)
    d.metti('g', caso=False)
    pose = []
    for _ in range(5):
        assert d.cambia_posa('g')
        pose.append(d.posti['g'].posa)
        assert sbagli(d) == []
    assert pose == ['coricata', 'costa', 'piatto', 'fronte', 'coricata']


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


@pytest.mark.parametrize('nome', OGGETTI)
def test_la_sagoma_segue_il_disegno(nome):
    """I giochi si appoggiano alla sagoma: se si scosta dal disegno, restano per aria o gli entrano dentro."""
    larga, alta, *_ = OGGETTI[nome]
    disegno = GdkPixbuf.Pixbuf.new_from_file(str(Path(__file__).parents[1] / f'apps/libreria/oggetti/{nome}.svg'))
    assert (disegno.get_width(), disegno.get_height()) == (larga, alta)
    pixel, riga = disegno.get_pixels(), disegno.get_rowstride()
    pieni = [(x + .5, alta - y - .5) for y in range(alta) for x in range(larga) if pixel[y * riga + x * 4 + 3] > 128]
    for n in range(16):
        c, s = math.cos(n * math.pi / 8), math.sin(n * math.pi / 8)
        lontano = [max(x * c + y * s for x, y in punti) for punti in (SAGOME[nome], pieni)]
        assert abs(lontano[0] - lontano[1]) <= 3, f'verso {n * 22.5}°: sagoma {lontano[0]:.0f}, disegno {lontano[1]:.0f}'
