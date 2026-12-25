#!/usr/bin/env python3
"""Disegna gli oggetti della libreria in SVG: niente fotografie dentro, solo forme.

Ogni disegno è quattro volte la misura che ha sullo scaffale. Dove le misure vengono da una foto
c'è un gruppo con la scala, così i punti restano quelli letti sulla foto."""
import math
import random
from pathlib import Path


def el(nome, dentro='', **a):
    a = ' '.join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in a.items())
    return f'<{nome} {a}>{dentro}</{nome}>' if dentro else f'<{nome} {a}/>'


def tappe(*colori):
    """'#colore' o ('#colore', opacità), a distanze uguali."""
    colori = [c if isinstance(c, tuple) else (c, 1) for c in colori]
    return ''.join(el('stop', offset=round(i / (len(colori) - 1), 3), stop_color=c, stop_opacity=o)
                   for i, (c, o) in enumerate(colori))


def lin(id_, *colori, da=(0, 0), a=(0, 1)):
    return el('linearGradient', tappe(*colori), id=id_, x1=da[0], y1=da[1], x2=a[0], y2=a[1])


def rag(id_, *colori, c=(.5, .5), r=.5):
    return el('radialGradient', tappe(*colori), id=id_, cx=c[0], cy=c[1], r=r)


def p(d, f='none', **a): return el('path', d=d, fill=f, **a)
def tratto(d, colore, largo, **a): return p(d, stroke=colore, stroke_width=largo, stroke_linecap='round', stroke_linejoin='round', **a)
def r(x, y, w, h, f, rx=0, **a): return el('rect', x=x, y=y, width=w, height=h, rx=rx, fill=f, **a)
def c(x, y, raggio, f='none', **a): return el('circle', cx=x, cy=y, r=raggio, fill=f, **a)
def e(x, y, rx, ry, f='none', **a): return el('ellipse', cx=x, cy=y, rx=rx, ry=ry, fill=f, **a)
def g(*parti, **a): return el('g', ''.join(parti), **a)
def defs(*parti): return el('defs', ''.join(parti))
def ritaglio(id_, d): return el('clipPath', p(d, '#000'), id=id_)


def poli(punti, f, tondo=0, **a):
    """Poligono; `tondo` smussa gli spigoli con un contorno dello stesso colore."""
    if tondo:
        a = dict(stroke=f, stroke_width=tondo, stroke_linejoin='round', **a)
    return p('M' + ' L'.join(f'{x} {y}' for x, y in punti) + ' Z', f, **a)


def macchie(caso, quante, x0, y0, x1, y1, grandi, colore, opacita):
    """Chiazze morbide a caso: ruggine, crateri, pelle consumata."""
    return ''.join(e(round(caso.uniform(x0, x1)), round(caso.uniform(y0, y1)), round(q := caso.uniform(.3, 1) * grandi), round(q * caso.uniform(.4, .8)),
                     colore, opacity=round(caso.uniform(.4, 1) * opacita, 2)) for _ in range(quante))


def grana(caso, quanti, x0, y0, x1, y1, lungo, colore, largo, opacita):
    """Tanti trattini a caso in un tracciato solo."""
    d = ''
    for _ in range(quanti):
        a, l = caso.uniform(0, math.pi), caso.uniform(.4, 1) * lungo
        d += f'M{caso.uniform(x0, x1):.0f} {caso.uniform(y0, y1):.0f}l{l * math.cos(a):.0f} {l * math.sin(a):.0f}'
    return p(d, stroke=colore, stroke_width=largo, stroke_opacity=opacita)


K, W, B, C, O, V, S = '#1D1D1B', '#EFEADC', '#24427A', '#9DB7C9', '#D29A3A', '#4F7A5A', '#A4553A'
FILO = dict(stroke=K, stroke_width=3)


def robot():
    """Il robot a molla: forme piatte, alla misura dello scaffale."""
    return (g(r(62, 180, 34, 32, K), r(116, 180, 34, 32, K), r(48, 104, 116, 80, V, 8), r(20, 112, 24, 56, K, 12), r(168, 112, 24, 56, K, 12),
              r(72, 122, 68, 44, W, 4), c(92, 144, 9, O), r(112, 136, 18, 16, K), r(96, 88, 20, 18, K), r(44, 20, 124, 70, B, 13),
              c(82, 54, 17, W), c(130, 54, 17, W), c(82, 54, 7, K), c(130, 54, 7, K), r(103, 2, 6, 18, K), c(106, 6, 6, O), transform='scale(4)'),)


def creatura():
    """La creatura spaziale con un occhio solo."""
    return (g(r(16, 88, 16, 12, K, 4), r(41, 88, 16, 12, K, 4), p('M14 90 C14 62 22 50 36.5 50 C51 50 59 62 59 90 Z', W, **FILO),
              r(24, 64, 25, 18, B, 6), c(36.5, 33, 29, W, **FILO), c(36.5, 33, 15, C), c(36.5, 33, 7, K), r(35, 0, 3, 6, K), c(36.5, 7, 4, O),
              transform='scale(4)'),)


def sfera():
    """La sfera di vetro con il pianeta dentro."""
    return (g(r(22, 140, 91, 40, K, 6), r(34, 154, 67, 6, O), c(67.5, 78, 64, C, fill_opacity=.55, **FILO), c(67.5, 108, 28, S),
              p('M40 104 Q67 118 95 104 L94 114 Q67 128 41 114 Z', O), r(65, 56, 5, 26, K), p('M70 56 L96 64 L70 73 Z', W),
              p('M38 34 L42 46 L54 50 L42 54 L38 66 L34 54 L22 50 L34 46 Z', O), tratto('M96 26 Q116 40 120 64', W, 6), transform='scale(4)'),)


def orso():
    """La statuina dell'orso che cammina, bronzo ossidato con la fascia scura."""
    caso = random.Random(3)
    dietro = ('M480 186 C560 134 680 140 742 210 C800 270 816 320 822 342 L856 386 L828 412 C836 500 822 620 812 690 C802 742 762 746 742 736 '
              'C700 766 640 770 602 742 C570 700 540 620 530 540 L510 400 Z')
    borchie = ''.join(c(round(450 + 66 * math.cos(a / 5 * math.pi)), round(462 + 82 * math.sin(a / 5 * math.pi)), 8, '#E3DAC6') for a in range(10))
    return defs(
        lin('collo', '#93A79A', '#5F736A', '#36443F', a=(.7, 1)), lin('teal', '#7FB4B6', '#4C8287', '#27494D', da=(.2, 0), a=(.8, 1)),
        lin('fascia', '#42342C', '#17110E'), ritaglio('groppa', dietro)), g(
        p('M330 560 L500 590 L512 756 C476 768 432 764 408 756 Z', '#3F7472'),
        p(dietro, 'url(#teal)'),
        g(macchie(caso, 36, 520, 150, 850, 760, 38, '#B5DDD8', .26), macchie(caso, 42, 520, 150, 850, 760, 40, '#16343A', .28),
          e(620, 330, 34, 130, '#C4E4E0', opacity=.28), e(700, 720, 120, 50, '#14282B', opacity=.45), clip_path='url(#groppa)'),
        tratto('M690 640 Q700 700 690 752', '#1B3336', 8, stroke_opacity=.7),
        p('M50 60 C90 45 150 42 200 28 C262 34 330 45 372 76 C402 122 442 150 482 186 C440 240 402 300 396 400 L392 560 L428 640 L414 762 '
          'L352 766 C330 760 322 720 316 690 L290 540 C250 460 202 360 180 300 C170 260 165 232 166 206 C130 206 106 186 100 160 C82 142 62 130 64 110 Z',
          'url(#collo)'),
        tratto('M196 96 C230 170 236 260 290 350 M250 80 C290 160 300 250 340 340 M310 90 C340 160 360 220 366 290 M210 250 C250 330 300 420 330 520',
               '#2B3834', 12, stroke_opacity=.6),
        tratto('M222 100 C250 170 262 250 312 340 M280 84 C314 160 326 240 354 300 M190 230 C230 320 290 420 312 500', '#C9D8CC', 9, stroke_opacity=.55),
        tratto('M52 62 L66 108 M104 160 Q140 170 166 160', '#222D2A', 9, stroke_opacity=.7), e(176, 78, 13, 8, '#1A211F'), c(172, 75, 4, '#DCE8DE'),
        p('M440 210 C470 184 540 148 602 178 C552 230 526 320 526 430 C530 540 560 650 596 740 L510 748 L484 620 L394 572 C384 430 400 290 440 210 Z',
          'url(#fascia)'),
        borchie, ''.join(c(450, 462, q, stroke='#9A8F7F', stroke_width=5) for q in (12, 26, 40)),
        ''.join(c(x, y, 8, '#E3DAC6') for x, y in ((458, 222), (492, 248), (536, 240), (566, 212), (604, 188))),
        ''.join(e(530, 188, q, q * .6, stroke='#9A8F7F', stroke_width=5) for q in (12, 26)),
        transform='translate(-16 2) scale(.347)')


def clessidra():
    """Cornice nera di legno, dentro vuota: dietro si vede il muro. Sabbia rossa."""
    vetro = 'M172 108 C96 128 96 252 192 282 L192 294 C96 324 96 448 172 468 H232 C308 448 308 324 212 294 L212 282 C308 252 308 128 232 108 Z'
    return defs(
        lin('legno', '#3E403F', '#232424', '#121313', a=(1, 1)), lin('sabbia', '#DA5A4A', '#A32C24'), lin('tappo', '#FFFFFF', '#BDB8B0'),
        lin('vetro', ('#FFFFFF', .5), ('#B9B2AC', .22), ('#FFFFFF', .42), a=(1, .3)), ritaglio('dentro', vetro)), \
        p('M10 0 H394 Q404 0 404 10 V566 Q404 576 394 576 H10 Q0 576 0 566 V10 Q0 0 10 0 Z M96 84 V492 H308 V84 Z', 'url(#legno)', fill_rule='evenodd'), \
        poli([(96, 84), (118, 100), (118, 480), (96, 492)], '#0B0C0C') + poli([(96, 84), (308, 84), (308, 100), (118, 100)], '#070808') + \
        poli([(118, 478), (308, 478), (308, 492), (96, 492)], '#4A4C4B'), \
        tratto('M8 6 H396 M6 8 V568', '#6E716F', 5, stroke_opacity=.75) + tratto('M2 4 L94 82 M402 4 L310 82 M2 572 L94 494 M402 572 L310 494', '#000', 3, stroke_opacity=.45), \
        p(vetro, 'url(#vetro)'), \
        g(r(90, 396, 230, 90, 'url(#sabbia)'), e(202, 397, 92, 13, '#E8776A'), p('M190 292 h24 l-6 100 h-12 Z', '#C8463A', opacity=.0), clip_path='url(#dentro)'), \
        p(vetro, stroke='#6F6A66', stroke_width=4, stroke_opacity=.75), \
        p('M138 158 q16 -22 40 -22 l-4 44 q-22 2 -34 16 Z M132 352 q10 -18 28 -24 l0 34 q-16 4 -26 14 Z', '#FFF', opacity=.75) + \
        tratto('M266 150 Q286 194 262 236 M268 340 Q284 366 276 388', '#FFF', 7, stroke_opacity=.55), \
        r(162, 98, 80, 18, 'url(#tappo)', 6) + r(162, 462, 80, 18, 'url(#tappo)', 6)


def targa():
    """Targa italiana. La scritta la mette l'app: qui non c'è nessun nome."""
    stelle = ''.join(c(round(43 + 19 * math.cos(i * math.pi / 6), 1), round(46 + 19 * math.sin(i * math.pi / 6), 1), 3, '#F2CF3A') for i in range(12))
    return defs(lin('piastra', '#FFFFFF', '#F1F1ED', '#D5D6D3'), lin('blu', '#2F62B8', '#173C82')), \
        r(0, 0, 960, 148, '#121314', 20), r(8, 8, 944, 132, 'url(#piastra)', 14), \
        p('M22 8 H78 V140 H22 Q8 140 8 126 V22 Q8 8 22 8 Z M882 8 H938 Q952 8 952 22 V126 Q952 140 938 140 H882 Z', 'url(#blu)'), stelle, \
        r(38, 86, 10, 38, '#FFF', 1), c(917, 44, 20, stroke='#D9C879', stroke_width=5), \
        r(896, 88, 14, 30, '#3B9A54'), r(910, 88, 14, 30, '#FFF'), r(924, 88, 14, 30, '#C83A34'), \
        tratto('M24 14 H936', '#FFF', 4, stroke_opacity=.6)


def vinili():
    """La pila dei dischi, e due buste in piedi sopra."""
    caso = random.Random(11)
    lettere = {'E': 'h13m-13 0v24h13m-13 -12h10', 'L': 'v24h13', 'C': 'm13 0h-13v24h13', 'T': 'h14m-7 0v24', 'R': 'v24m0 -24h12v11h-12m5 0l8 13',
               'O': 'h13v24h-13z', 'D': 'h9l5 6v12l-5 6h-9z'}
    scritta = ''.join(f'M{184 + i * 21} 488{lettere[x]}' for i, x in enumerate('RECORD'))
    pila, y = '', 712
    for f, alto, x, w in (('#2B2724', 18, 14, 806), ('#E9DFC4', 14, 34, 800), ('#A83A30', 20, 4, 800), ('#D8C9A2', 14, 46, 806), ('#3F6F73', 16, 22, 790),
                          ('#1C1B1A', 18, 40, 800), ('#EFE8D8', 12, 10, 812), ('#7D5A3A', 18, 30, 792), ('#C9B98F', 14, 52, 790), ('#2A3B55', 16, 20, 800),
                          ('#E6DDCB', 12, 36, 806)):
        y -= alto
        storta = caso.uniform(-.5, .5)
        pila += g(r(x, y, w, alto, f, 3), r(x, y, w, 3, '#FFF', 1, opacity=.3), r(x, y + alto - 4, w, 4, '#000', opacity=.3),
                  r(x + caso.randint(40, 500), y + alto // 2 - 2, caso.randint(90, 220), 4, '#000', opacity=.25), transform=f'rotate({storta:.2f} 430 {y})')
    ocra = g(r(150, 24, 508, 508, 'url(#ocra)', 5), p('M150 176 L658 118 V268 L150 330 Z', '#B9483F'), p('M150 176 L658 118 V126 L150 184 Z', '#D9B45A'),
             p('M658 268 V532 H330 Z', '#C99A3A', opacity=.75), tratto('M286 226 C300 292 372 292 398 244 L432 162', '#EDE3CF', 11),
             p(scritta, stroke='#2C2413', stroke_width=5),
             r(150, 24, 508, 508, 'url(#lucido)', 5), transform='rotate(-4 400 540)')
    bianca = g(r(302, 40, 500, 500, 'url(#bianca)', 5), r(302, 40, 500, 500, 'url(#lucido)', 5), transform='rotate(4 552 540)')
    return defs(lin('ocra', '#9C8640', '#75632A'), lin('bianca', '#F4F0EC', '#CFC8C4', a=(1, 1)), lin('lucido', ('#FFFFFF', .22), ('#FFFFFF', 0), ('#000000', .18), a=(1, 1)),
                lin('ombra', ('#000000', .4), ('#000000', 0), a=(1, 0))), bianca, p('M622 34 L652 34 L694 536 L656 536 Z', 'url(#ombra)'), ocra, pila


def scatola():
    """La cassetta blu di metallo, con maniglia, serratura e adesivi."""
    coniglio = g(e(0, 14, 15, 20, '#B9C0A4'), c(0, -14, 13, '#C6CCB2'), e(-12, -36, 6, 15, '#C6CCB2', transform='rotate(-24 -12 -36)'),
                 e(12, -36, 6, 15, '#C6CCB2', transform='rotate(24 12 -36)'), e(-11, 34, 9, 6, '#B9C0A4'), e(11, 34, 9, 6, '#B9C0A4'),
                 e(0, 16, 7, 10, '#C9A25E', opacity=.7), c(-5, -15, 2, '#3A4436'), c(5, -15, 2, '#3A4436'), opacity=.9)
    return defs(lin('sopra', '#3568BE', '#1B479A', '#16397F'), lin('davanti', '#1E4DA3', '#153C86', '#0D2759'), lin('cromo', '#FFFFFF', '#8E9296', '#E6E8E9', '#5D6164'),
                rag('serratura', '#6B6F72', '#F4F5F5', '#8A8E91', '#D9DCDD', '#55595C')), \
        p('M214 22 V8 Q214 2 220 2 H430 Q436 2 436 8 V24', stroke='#4F5356', stroke_width=11), p('M214 20 V8 Q214 2 220 2 H430 Q436 2 436 8 V22', stroke='#DDE0E2', stroke_width=5), \
        p('M34 18 H566 Q590 18 592 40 L595 112 H5 L8 40 Q10 18 34 18 Z', 'url(#sopra)'), \
        p('M5 110 H595 L590 244 Q588 265 566 265 H34 Q12 265 10 244 Z', 'url(#davanti)'), \
        tratto('M5 111 H595', '#071B42', 5) + tratto('M9 117 H591', '#5B8BDB', 3, stroke_opacity=.6), \
        tratto('M38 27 H560', '#A9C6F5', 6, stroke_opacity=.75) + tratto('M576 40 L580 98 M578 126 L572 238', '#BFD5F8', 8, stroke_opacity=.6), \
        tratto('M22 44 L20 98 M22 128 L26 236', '#5B8BDB', 5, stroke_opacity=.5), \
        g(coniglio, transform='translate(96 186) rotate(-6)') + g(coniglio, transform='translate(478 188) rotate(8)'), \
        c(292, 176, 41, '#0A2048', opacity=.6), c(290, 172, 38, 'url(#serratura)', stroke='#6B6F72', stroke_width=3), c(290, 172, 17, '#C9CCCE', stroke='#55595C', stroke_width=3), \
        r(286, 162, 8, 21, '#15181A', 2), c(258, 218, 33, stroke='#6B6F72', stroke_width=6), c(257, 217, 33, stroke='#E6E8E9', stroke_width=3), \
        tratto('M280 184 L268 206', '#D9DCDD', 9)


def diario():
    """Il diario di pelle con le foglie impresse, chiuso dal laccio col bottone di legno."""
    caso = random.Random(8)
    davanti = 'M16 74 Q18 64 28 62 L462 6 Q474 5 475 16 L530 600 Q530 612 520 613 L48 622 Q38 622 37 612 Z'
    foglia1 = ('M73 509 C100 460 128 400 154 313 C170 270 190 226 212 180 M120 424 C96 392 78 372 62 352 M120 424 C160 410 184 404 214 384 '
               'M154 313 C130 270 112 240 100 196 M154 313 C190 290 222 262 246 222 M176 262 C168 230 168 204 172 176')
    foglia2 = ('M338 547 C350 500 358 460 365 428 C376 380 392 322 412 250 M365 428 C338 396 318 380 300 350 M365 428 C404 414 436 408 470 380 '
               'M388 338 C366 306 356 284 350 250 M388 338 C418 316 440 296 456 262')
    lacci = 'M362 332 C420 336 462 378 446 440 C436 484 404 520 412 566 C420 612 470 612 520 610 L584 606', 'M362 344 C404 352 432 386 420 436 C408 484 380 520 390 572 C400 622 460 618 520 616 L584 609'
    return defs(
        rag('pelle', '#E9DDB8', '#DACC9F', '#BFAF80', '#93825A', c=(.5, .42), r=.8), rag('verde', ('#4F5A3E', .5), ('#4F5A3E', 0)),
        lin('carta', '#FFFFFF', '#E2DCCB'), lin('retro', '#B7A981', '#8C7F5C'), lin('laccio', '#7A4E31', '#472A19'),
        rag('bottone', '#6B4022', '#B07A49', '#8A5730', '#5C361D', '#3A2012', r=.5), lin('linguetta', '#A8623A', '#74391F'),
        ritaglio('copertina', davanti)), \
        p('M486 30 L514 32 Q522 34 523 42 L570 592 Q570 604 560 606 L530 612 Z', 'url(#retro)'), \
        p('M468 14 L494 22 l3 26 7 30 -3 34 8 40 0 46 8 40 -2 44 9 48 0 50 8 46 0 52 8 48 2 42 4 34 L520 612 Z', 'url(#carta)', stroke='#B3A98F', stroke_width=2), \
        p(davanti, 'url(#pelle)'), \
        g(e(120, 520, 130, 120, 'url(#verde)'), e(70, 590, 80, 60, 'url(#verde)'), e(330, 210, 170, 130, 'url(#verde)'), e(410, 480, 120, 150, 'url(#verde)'),
          e(170, 260, 110, 130, 'url(#verde)'), e(470, 590, 90, 60, 'url(#verde)'),
          grana(caso, 600, 14, 8, 530, 620, 9, '#5E5333', 2.4, .4),
          grana(caso, 340, 14, 8, 530, 620, 9, '#FFF8DE', 2.4, .5),
          tratto(foglia1, '#F0E6C4', 5, stroke_opacity=.45, transform='translate(3 3)'), tratto(foglia1, '#4B4429', 4.5, stroke_opacity=.75),
          tratto(foglia2, '#F0E6C4', 5, stroke_opacity=.45, transform='translate(3 3)'), tratto(foglia2, '#4B4429', 4.5, stroke_opacity=.75),
          clip_path='url(#copertina)'), \
        p(davanti, stroke='#6E5F3C', stroke_width=4, stroke_opacity=.7) + tratto('M30 66 L462 10', '#F7EFD2', 4, stroke_opacity=.7), \
        tratto('M18 262 L200 300', '#000', 17, stroke_opacity=.25, transform='translate(2 7)') + \
        p('M17 252 L204 288 V310 L19 270 Z M32 430 C90 408 150 392 196 352 L204 372 C160 412 96 432 34 452 Z', 'url(#laccio)'), \
        ''.join(tratto(d, '#000', 13, stroke_opacity=.22, transform='translate(5 6)') + tratto(d, '#4A2C1B', 13) + tratto(d, '#8E5F3F', 4, stroke_opacity=.8) for d in lacci), \
        p('M262 316 L368 328 Q376 330 374 338 L358 380 Q356 386 348 385 L256 368 Z', 'url(#linguetta)', stroke='#552A16', stroke_width=3), \
        tratto('M268 358 L346 372', '#E3BE86', 4, stroke_dasharray='11 6'), \
        c(220, 334, 46, '#000', opacity=.3) + c(217, 329, 45, 'url(#bottone)', stroke='#2F190D', stroke_width=4), \
        ''.join(c(217, 329, q, stroke='#5C361D', stroke_width=2.5, stroke_opacity=.7) for q in (14, 23, 32)) + tratto('M208 334 L226 324', '#1E0F07', 8), \
        r(560, 592, 22, 26, '#8A5A3B', 8, stroke='#4A2C1B', stroke_width=3) + p('M582 598 L599 606 L582 616 Z', '#6B4128')


OGGETTI = {'robot': (208, 212, robot), 'creatura': (73, 100, creatura), 'sfera': (135, 180, sfera), 'orso': (70, 67, orso),
           'clessidra': (101, 144, clessidra), 'targa': (240, 37, targa), 'vinili': (215, 178, vinili), 'scatola': (150, 67, scatola),
           'diario': (150, 156, diario)}

if __name__ == '__main__':
    QUI = Path(__file__).resolve().parent
    for nome, (w, h, disegna) in OGGETTI.items():
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w * 4} {h * 4}">{"".join(disegna())}</svg>\n'
        for cartella in (QUI, QUI.parents[1] / 'frentani/apps/libreria/oggetti'):
            (cartella / f'{nome}.svg').write_text(svg)
