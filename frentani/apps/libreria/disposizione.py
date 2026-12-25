"""Dove sta ogni gioco sullo scaffale: pose, sostegni, collisioni. Niente grafica.

Le misure sono quelle di Figma a 1920×1080. L'altezza si conta dal piano della
mensola in su, `x` è il bordo sinistro dell'ingombro. Un gioco è una scatola vera:
l'ingombro è quello della scatola girata, vista un po' dall'alto."""
import math
import random
from dataclasses import dataclass, replace
from functools import lru_cache

X0, X1 = 80, 1840          # le mensole
PIANI = (300, 624, 948)    # bordo di dietro del piano di ognuna, sullo schermo
PIANO, FRONTE = 34, 55     # quanto se ne vede da sopra e quanto sono spesse
POGGIA = 29                # i pezzi stanno vicino al bordo davanti
ALTEZZA = 262              # spazio tra dove si poggia e il fronte della mensola sopra
MARGINE = 8
SPESSA = 36                # la scatola di un gioco
VISTA = .25                # quanto scende sullo schermo ciò che viene avanti di 1: lo scaffale si guarda un po' dall'alto
PESI = {'fronte': 14, 'appoggiata': 32, 'coricata': 20, 'costa': 14, 'piatto': 20}
CAPOVOLTI = .25            # quanti stanno a testa in giù
SOSTEGNO_MINIMO = 90       # più basso di così non regge una copertina
CORSA = 90                 # quanto l'ingombro inclinato può entrare in quello del sostegno
PILA, GRUPPO = 4, 5


def involucro(punti):
    """Il poligono convesso che racchiude i punti, in senso antiorario."""
    punti = sorted(set(punti))

    def meta(fila):
        esito = []
        for p in fila:
            while len(esito) > 1 and ((esito[-1][0] - esito[-2][0]) * (p[1] - esito[-2][1])
                                      - (esito[-1][1] - esito[-2][1]) * (p[0] - esito[-2][0])) <= 0:
                esito.pop()
            esito.append(p)
        return esito[:-1]
    return meta(punti) + meta(punti[::-1])


def _cerchio(cx, cy, r):
    # Appena fuori dal cerchio: il poligono lo contiene.
    return [(cx + r * 1.03 * math.cos(n * math.pi / 8), cy + r * 1.03 * math.sin(n * math.pi / 8)) for n in range(16)]


def _quadro(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


# nome: (larghezza, altezza, sagoma con lo zero in basso a sinistra, posto di partenza (mensola, x))
OGGETTI = {
    'creatura': (73, 100, [(13, 8), (18, 0), (55, 0), (60, 8), (67, 72), (61, 86), (50, 95), (35, 100), (18, 92), (7, 76), (6, 72)],
                 (0, 728)),
    'orso': (70, 67, [(25, 0), (56, 0), (67, 5), (70, 33), (55, 53), (19, 64), (4, 63), (0, 59)], (0, 1178)),
    'robot': (208, 212, [(21, 50), (62, 0), (150, 0), (192, 53), (192, 91), (166, 187), (161, 191), (108, 212), (104, 212), (49, 190), (44, 182), (20, 91)], (0, 1570)),
    'diario': (150, 156, [(9, 0), (148, 0), (149, 6), (131, 147), (116, 156), (5, 141), (4, 88)], (1, 130)),
    'sfera': (135, 180, [(3, 88), (24, 1), (112, 2), (133, 94), (131, 120), (120, 142), (101, 159), (79, 167), (51, 166), (28, 155), (12, 138), (2, 110)],
              (1, 468)),
    'clessidra': (101, 144, _quadro(0, 0, 101, 144), (1, 1180)),
    'scatola': (150, 67, [(3, 1), (147, 1), (149, 40), (147, 62), (110, 67), (53, 67), (3, 62), (1, 40)], (1, 1668)),
    'vinili': (215, 178, [(3, 0), (206, 0), (213, 14), (208, 164), (150, 176), (29, 168), (1, 10)], (2, 118)),
    'targa': (240, 37, _quadro(0, 0, 240, 37), (2, 930)),
}
SAGOME = {nome: involucro(punti) for nome, (_w, _h, punti, _p) in OGGETTI.items()}
PICCOLI = {'creatura', 'orso', 'clessidra'}   # stanno anche in cima a una pila
REGGONO = {'clessidra', 'scatola'}            # hanno un piano in cima: un gioco ci sta sopra


def assi(verso, ribalta, giro, angolo):
    """Dove finiscono i tre assi della scatola (destra, su e fuori dalla copertina), ognuno come (destra, su, avanti).

    In quest'ordine: gira la copertina su sé stessa, la ribalta all'indietro, la gira sul piano della mensola, la inclina."""
    (cv, sv), (cr, sr), (cg, sg), (ca, sa) = ((math.cos(math.radians(n)), math.sin(math.radians(n)))
                                              for n in (verso, ribalta, giro, angolo))

    def porta(x, y, z):
        x, y = x * cv - y * sv, x * sv + y * cv
        y, z = y * cr + z * sr, z * cr - y * sr
        x, z = x * cg + z * sg, z * cg - x * sg
        return x * ca + y * sa, y * ca - x * sa, z
    return porta(1, 0, 0), porta(0, 1, 0), porta(0, 0, 1)


LUCE = (-.3, .5, .81)      # da sinistra, dall'alto e da davanti


def facce(misure, assi, vista=VISTA):
    """Le facce che si vedono: (nome, (larga, alta), matrice (xx, yx, xy, yy, dx, dy), ombra da 0 a 1).

    La matrice porta il rettangolo della faccia sullo schermo, con lo zero al centro della scatola e y verso il basso."""
    esito = []
    # Per ogni faccia: dove guarda, dove corre il suo lato alto e dove scende, come (asse, segno).
    for nome, fuori, lungo, giu in (('dietro', (2, -1), (0, -1), (1, -1)), ('sotto', (1, -1), (0, 1), (2, -1)),
                                    ('sopra', (1, 1), (0, 1), (2, 1)), ('apre', (0, 1), (2, -1), (1, -1)),
                                    ('costa', (0, -1), (2, 1), (1, -1)), ('fronte', (2, 1), (0, 1), (1, -1))):
        n, a, b = ([segno * c for c in assi[quale]] for quale, segno in (fuori, lungo, giu))
        if n[1] * vista + n[2] <= .01:
            continue
        largo, alto, spesso = misure[lungo[0]], misure[giu[0]], misure[fuori[0]]
        (ax, ay), (bx, by), (nx, ny) = ((v[0], vista * v[2] - v[1]) for v in (a, b, n))
        esito.append((nome, (largo, alto), (ax, ay, bx, by, (nx * spesso - ax * largo - bx * alto) / 2,
                                            (ny * spesso - ay * largo - by * alto) / 2),
                      .4 * (1 - max(0, sum(c * d for c, d in zip(n, LUCE))))))
    return esito


@lru_cache(4096)
def _solido(misure, *angoli):
    """(sagoma con lo zero in basso a sinistra, (larghezza, altezza), quanto sporge in avanti dal centro)."""
    lati = [[m / 2 * c for c in asse] for m, asse in zip(misure, assi(*angoli))]
    largo, avanti = (2 * sum(abs(lato[n]) for lato in lati) for n in (0, 2))
    alto = 2 * sum(abs(lato[1] - VISTA * lato[2]) for lato in lati)
    punti = [(0, 0)]
    for destra, su, fuori in lati:
        punti = [(x + segno * destra, y + segno * (su - VISTA * fuori)) for x, y in punti for segno in (1, -1)]
    return involucro([(x + largo / 2, y + alto / 2) for x, y in punti]), (largo, alto), avanti / 2


@dataclass
class Posto:
    id: str
    genere: str            # 'gioco' | 'oggetto'
    posa: str              # 'fronte' | 'appoggiata' | 'coricata' | 'costa' | 'piatto' | 'oggetto' | 'targa'
    larga: float
    alta: float
    angolo: float = 0      # gradi in senso orario: positivo pende verso destra
    libreria: int = 0
    mensola: int = 0
    x: float = 0
    su: float = 0
    sostegno: str | None = None
    assente: bool = False  # disinstallato o su un disco staccato: il posto resta suo
    giro: float = 0        # gradi sul piano della mensola: positivo guarda verso destra e mostra la costa
    verso: int = 0         # come sta la copertina: 180 a testa in giù, 90 o -90 coricata

    @property
    def nome(self):
        return self.id.split('@')[0]

    @property
    def misure(self):
        """La scatola: larghezza e altezza della copertina, spessore."""
        lunga, spessa = max(self.larga, self.alta), min(self.larga, self.alta)
        if self.posa in ('costa', 'piatto'):
            return lunga / 1.5, lunga, spessa
        return spessa, lunga, SPESSA

    @property
    def angoli(self):
        """Quelli di `assi`: di costa e di piatto la stessa scatola è girata di un quarto."""
        if self.posa == 'piatto':
            return 90, 90, self.giro, 0
        return self.verso, 0, self.giro + (90 if self.posa == 'costa' else 0), self.angolo

    @property
    def assi(self):
        return assi(*self.angoli)

    @property
    def solido(self):
        return _solido(self.misure, *self.angoli)

    @property
    def ingombro(self):
        return self.solido[1] if self.genere == 'gioco' else (self.larga, self.alta)

    @property
    def quota(self):
        """L'altezza vera a cui poggia, a parte chi sta più avanti e quindi più in basso sullo schermo."""
        return self.su + (VISTA * self.solido[2] if self.genere == 'gioco' else 0)

    @property
    def scatola(self):
        return self.x, self.x + self.ingombro[0]

    @property
    def centro(self):
        return self.x + self.ingombro[0] / 2

    def poligono(self):
        sagoma = self.solido[0] if self.genere == 'gioco' else SAGOME[self.nome]
        return [(x + self.x, y + self.su) for x, y in sagoma]

    def sopra(self, q):
        """Il `su` di chi poggia su q."""
        return q.quota + q.alta - (self.quota - self.su)


def si_toccano(a, b, gioco=.2):
    """Due poligoni convessi si sovrappongono (assi separatori)."""
    if max(a)[0] <= min(b)[0] + gioco or max(b)[0] <= min(a)[0] + gioco:
        return False
    for poligono in (a, b):
        for (x1, y1), (x2, y2) in zip(poligono, poligono[1:] + poligono[:1]):
            nx, ny = y2 - y1, x1 - x2
            lungo = math.hypot(nx, ny)
            if not lungo:
                continue
            fuori = max((x * nx + y * ny) / lungo for x, y in poligono)
            if min((x * nx + y * ny) / lungo for x, y in (b if poligono is a else a)) >= fuori - gioco:
                return False
    return True


class Disposizione:
    def __init__(self, posti=None, seme=None):
        self.caso = random.Random(seme)
        self.posti = {}
        self.piene = set()     # librerie dove l'ultimo gioco non ha trovato posto: si svuota appena qualcosa si sposta
        if posti is None:
            self._arreda(0)
        else:
            self.posti = {p.id: p for p in posti}

    # ---- lettura ----

    @property
    def librerie(self):
        return 1 + max((p.libreria for p in self.posti.values() if p.genere == 'gioco' and not p.assente), default=0)

    def su_mensola(self, libreria, mensola, assenti=True):
        return [p for p in self.posti.values() if (p.libreria, p.mensola) == (libreria, mensola)
                and p.posa != 'targa' and (assenti or not p.assente)]

    def pila(self, p):
        """Gli id dal basso in alto di quelli impilati con p, lui compreso."""
        fila, base = [p.id], p
        while base.su > 0 and base.sostegno in self.posti and base.sostegno not in fila:
            base = self.posti[base.sostegno]
            fila.insert(0, base.id)
        # Sullo stesso sostegno può esserci anche il posto riservato di un assente: prima chi c'è.
        while sopra := min((q for q in self.posti.values() if q.su > 0 and q.sostegno == fila[-1] and q.id not in fila),
                           key=lambda q: q.assente, default=None):
            fila.append(sopra.id)
        return fila

    def gruppo(self, p):
        """Le coste in fila con p, lui compreso: ognuna sta contro il suo sostegno."""
        fila = {p.id: p} if p.posa == 'costa' else {}
        coste = [q for q in self.su_mensola(p.libreria, p.mensola) if q.posa == 'costa'] if fila else []
        while nuove := {q.id: q for q in coste if q.id not in fila and (
                q.sostegno in fila or any(r.sostegno == q.id for r in fila.values()))}:
            fila |= nuove
        return [*fila] or [p.id]

    def libero(self, p, margine=MARGINE, assenti=True, senza=()):
        """p sta dentro la mensola e non tocca nessuno, tranne chi lo regge, chi regge lui e chi sta per andarsene."""
        largo, alto = p.ingombro
        if p.x < X0 or p.x + largo > X1 or p.su + alto > ALTEZZA:
            return False
        figura = p.poligono()
        for q in self.su_mensola(p.libreria, p.mensola, assenti):
            if q.id == p.id or q.id in senza:
                continue
            if p.su > 0 and p.sostegno in self.posti and q.id in self.pila(self.posti[p.sostegno]) \
                    or q.su > 0 and p.id in self.pila(q):
                # In pila chi sta sopra copre chi sta sotto: conta solo l'altezza vera.
                giu, su = sorted((p, q), key=lambda r: r.su)
                if giu.quota + giu.alta > su.quota + .01:
                    return False
                continue
            if q.id == p.sostegno or q.sostegno == p.id or p.posa == q.posa == 'costa':
                if si_toccano(figura, q.poligono()):
                    return False
            elif p.x < q.scatola[1] + margine and q.x < p.scatola[1] + margine:
                return False
        return True

    # ---- candidati ----

    def _tratti(self, libreria, mensola, escluso=None, assenti=True):
        """Gli intervalli vuoti, già tolti gli 8 px da chi sta ai lati."""
        inizio, tratti = X0, []
        for a, b in sorted(q.scatola for q in self.su_mensola(libreria, mensola, assenti) if q.id != escluso):
            if a - MARGINE > inizio:
                tratti.append((inizio, a - MARGINE))
            inizio = max(inizio, b + MARGINE)
        return [*tratti, (inizio, X1)] if inizio < X1 else tratti

    def accosta(self, p, q, lato=None):
        """Porta p a toccare q, che gli sta a destra (lato 1) o a sinistra (-1). Dice se si toccano davvero."""
        lato = lato or (1 if p.angolo > 0 else -1)
        p.libreria, p.mensola, p.su = q.libreria, q.mensola, 0
        fianco = q.scatola[0] - p.ingombro[0] if lato > 0 else q.scatola[1]
        altro = q.poligono()

        def entra(quanto):
            p.x = fianco + lato * quanto
            return si_toccano(p.poligono(), altro, 0)
        if not entra(CORSA):
            return False
        fuori, dentro = 0, CORSA
        for _ in range(12):
            mezzo = (fuori + dentro) / 2
            fuori, dentro = (fuori, mezzo) if entra(mezzo) else (mezzo, dentro)
        p.x = fianco + lato * fuori
        return True

    def _accostati(self, p, libreria, mensola, assenti=True):
        """p appoggiato a ogni sostegno possibile della mensola, da ogni lato."""
        vicini = self.su_mensola(libreria, mensola, assenti)
        for q in vicini:
            if q.id == p.id or q.assente or q.su or q.angolo:
                continue
            if p.posa == 'costa':
                if q.posa not in ('costa', 'oggetto') or q.alta < SOSTEGNO_MINIMO and q.posa != 'costa' \
                        or len(self.gruppo(q)) >= GRUPPO:
                    continue
            elif q.posa == 'piatto' or q.alta < SOSTEGNO_MINIMO:
                continue
            for lato in ((1, -1) if p.posa == 'costa' else (1 if p.angolo > 0 else -1,)):
                # Il lato lontano, nel caso migliore: se già lì c'è un altro non serve provare.
                lontano = q.scatola[0] - p.ingombro[0] + CORSA if lato > 0 else q.scatola[1] + p.ingombro[0] - CORSA
                if not X0 <= lontano <= X1 or any(a < lontano < b for r in vicini if r.id not in (p.id, q.id)
                                                  for a, b in (r.scatola,)):
                    continue
                c = replace(p, sostegno=q.id)
                if self.accosta(c, q, lato) and self.libero(c, assenti=assenti) and len(self.gruppo(c)) <= GRUPPO:
                    yield c

    def _impilati(self, p, libreria, mensola, assenti=True):
        for q in self.su_mensola(libreria, mensola, assenti=False):
            if q.id == p.id or q.posa != 'piatto' and not (p.genere == 'gioco' and q.nome in REGGONO):
                continue
            fila = self.pila(q)
            if fila[-1] != q.id or p.genere == 'gioco' and len(fila) >= PILA:
                continue
            storto = self.caso.uniform(-21, 21)
            c = replace(p, libreria=libreria, mensola=mensola, su=p.sopra(q), sostegno=q.id,
                        x=min(max(q.centro + storto - p.ingombro[0] / 2, X0), X1 - p.ingombro[0]))
            if self.libero(c, assenti=assenti):
                yield c

    def _a_terra(self, p, libreria, mensola):
        """Un punto a caso in ogni tratto vuoto dove p ci sta, con il suo peso."""
        largo = p.ingombro[0]
        for a, b in self._tratti(libreria, mensola, p.id):
            if b - a >= largo:
                c = replace(p, libreria=libreria, mensola=mensola, x=self.caso.uniform(a, b - largo), su=0, sostegno=None)
                yield c, b - a

    def _forma(self, id_, posa, lato=0, larga=None):
        """Una scatola messa in quella posa, girata a caso. `larga` è la copertina di chi una misura ce l'ha già."""
        caso = self.caso
        w = larga or caso.randint(128, 150)
        h, verso = w * 1.5, 180 if caso.random() < CAPOVOLTI else 0
        # Due volte su tre si vede la costa, altrimenti il lato che si apre.
        segno = 1 if caso.random() < .67 else -1
        if posa == 'costa':
            return Posto(id_, 'gioco', posa, SPESSA, h, giro=-caso.uniform(8, 34), verso=verso)
        if posa == 'piatto':
            return Posto(id_, 'gioco', posa, h, SPESSA, giro=segno * caso.uniform(3, 30))
        if posa == 'coricata':
            return Posto(id_, 'gioco', posa, h, w, giro=segno * caso.uniform(6, 30), verso=caso.choice((90, -90)))
        if posa == 'appoggiata':
            return Posto(id_, 'gioco', posa, w, h, lato * caso.uniform(8, 38), giro=segno * caso.uniform(4, 21), verso=verso)
        return Posto(id_, 'gioco', posa, w, h, giro=segno * caso.uniform(8, 34), verso=verso)

    def _candidati(self, id_, posa, libreria):
        """[(posto, peso)] per una posa in una libreria."""
        esito = []
        # Più inclinazioni da provare: le più forti stanno solo dove c'è altezza.
        forme = [self._forma(id_, posa, lato) for lato in (1, -1) * 3] if posa == 'appoggiata' else [self._forma(id_, posa)]
        for p in forme:
            for mensola in range(3):
                if posa in ('appoggiata', 'costa'):
                    esito += [(c, 1) for c in self._accostati(p, libreria, mensola)]
                    continue
                # Una pila cominciata attira più di un tratto vuoto, e qualcuno ci sta sopra in piedi.
                esito += [(c, 3000 if posa == 'piatto' else 800) for c in self._impilati(p, libreria, mensola)]
                esito += self._a_terra(p, libreria, mensola)
        return esito

    def _arreda(self, libreria):
        for nome, (larga, alta, _s, (mensola, x)) in OGGETTI.items():
            self.posti[f'{nome}@{libreria}'] = Posto(f'{nome}@{libreria}', 'oggetto', 'targa' if nome == 'targa' else 'oggetto',
                                                     larga, alta, libreria=libreria, mensola=mensola, x=x)

    # ---- cambiamenti ----

    def metti(self, id_, recente=False, caso=True, appoggia=True):
        """Un posto per un gioco nuovo. Senza caso va nel primo tratto libero, di fronte."""
        pesi = dict(PESI, fronte=42) if recente else dict(PESI)
        if not appoggia:
            pesi['appoggiata'] = 0
        libreria = 0
        while True:
            if not any(p.libreria == libreria for p in self.posti.values()) and libreria:
                self._arreda(libreria)
            if caso:
                restano = {posa: peso for posa, peso in pesi.items() if peso and libreria not in self.piene}
                while restano:
                    posa = self.caso.choices(list(restano), list(restano.values()))[0]
                    del restano[posa]
                    if scelte := self._candidati(id_, posa, libreria):
                        posti, quanto = zip(*scelte)
                        self.posti[id_] = self.caso.choices(posti, quanto)[0]
                        return self.posti[id_]
                self.piene.add(libreria)
            else:
                p = Posto(id_, 'gioco', 'fronte', 144, 216, libreria=libreria, giro=21)
                for p.mensola in range(3):
                    for a, b in self._tratti(libreria, p.mensola):
                        if b - a >= p.ingombro[0]:
                            p.x = a
                            self.posti[id_] = p
                            return p
            libreria += 1

    def _raddrizza(self, p):
        """Torna dritto dentro lo spazio che aveva: resta fermo l'angolo su cui poggia."""
        (sx, dx), perno, lato = p.scatola, min(p.poligono(), key=lambda v: v[1])[0], p.angolo
        p.posa, p.angolo, p.sostegno = 'fronte', 0, None
        largo = p.ingombro[0]
        x = max(perno - largo, sx - MARGINE + 1) if lato > 0 else min(perno, dx - largo + MARGINE - 1)
        p.x = min(max(x, X0), X1 - largo)

    def _senza_sostegno(self, via):
        """Sistema solo chi stava addosso a quelli che non ci sono più."""
        cambiati = set()
        self.piene.clear()
        for id_ in via:
            tolto = self.posti[id_]
            for p in [q for q in self.posti.values() if q.sostegno == id_ and q.id not in via and not q.assente]:
                cambiati.add(p.id)
                if p.su > 0:
                    # Scende tutta la pila sopra; il nuovo sostegno è il primo sotto rimasto.
                    fila = self.pila(p)
                    p.sostegno = tolto.sostegno if tolto.su else None
                    for q in (self.posti[i] for i in fila[fila.index(p.id):]):
                        q.su = q.sopra(self.posti[q.sostegno]) if q.sostegno else 0
                        cambiati.add(q.id)
                elif p.angolo:
                    self._raddrizza(p)
                    # Due che pendevano sullo stesso sostegno sottile non ci stanno più, dritti, tutti e due.
                    if not self.libero(p, margine=0, assenti=False, senza=via):
                        self._altrove(p)
                else:
                    p.sostegno = None
        return cambiati

    def togli(self, id_):
        cambiati = self._senza_sostegno({id_})
        del self.posti[id_]
        return cambiati

    def assenti(self, ids):
        """Spariscono dallo scaffale ma il posto resta loro. Restituisce chi si è raddrizzato."""
        ids = {i for i in ids if i in self.posti and not self.posti[i].assente}
        # Dall'alto: in una pila ognuno scende di quanti ne ha persi sotto.
        for i in ids:
            self.posti[i].assente = True
        cambiati = set()
        for i in sorted(ids, key=lambda i: -self.posti[i].su):
            cambiati |= {c for c in self._senza_sostegno({i}) if c not in ids}
        return cambiati

    def presenti(self, ids):
        """Tornano: stesso posto e stessa posa, se nel frattempo non c'è finito qualcuno."""
        spostati = set()
        tornano = [self.posti[i] for i in ids if i in self.posti and self.posti[i].assente]
        # Prima chi regge, poi chi si appoggia.
        for p in sorted(tornano, key=lambda p: (p.sostegno is not None, p.su, p.id)):
            altri = [p for p in tornano if p.assente]
            p.assente = False
            regge = self.posti.get(p.sostegno)
            if regge and regge in altri:
                altri.remove(regge)
            if p.sostegno and not self._regge_ancora(p, tornano):
                if p.angolo:
                    self._raddrizza(p)
                else:
                    p.sostegno = None
            if p.su and not p.sostegno or not self.libero(p, margine=0, assenti=False) and not self._sotto(p):
                spostati.add(p.id)
                self._altrove(p)
        return spostati

    def _sotto(self, p):
        """Chi gli stava sopra è sceso al suo posto: p torna sotto e la pila risale."""
        if p.posa != 'piatto':
            return False
        for q in self.su_mensola(p.libreria, p.mensola, assenti=False):
            if q.id == p.id or q.sostegno != p.sostegno or bool(q.su) != bool(p.su) or abs(q.centro - p.centro) > 55:
                continue
            fila = self.pila(q)
            fila = [self.posti[i] for i in fila[fila.index(q.id):]]
            prima = [r.su for r in fila]
            q.sostegno = p.id
            for r in fila:
                r.su = r.sopra(self.posti[r.sostegno])
            if all(self.libero(r, margine=0, assenti=False) for r in (p, *fila)):
                return True
            q.sostegno = p.sostegno
            for r, su in zip(fila, prima):
                r.su = su
        return False

    def _regge_ancora(self, p, tornano):
        q = self.posti.get(p.sostegno)
        if not q or (q.assente and q not in tornano) or (q.libreria, q.mensola) != (p.libreria, p.mensola):
            return False
        if p.su:
            return abs(p.sopra(q) - p.su) < .01
        return min(abs(p.scatola[0] - q.scatola[1]), abs(q.scatola[0] - p.scatola[1])) < CORSA

    def _altrove(self, p):
        vicino = self.vicino(replace(p, su=0, sostegno=None), p.libreria, p.mensola, p.centro, assenti=True)
        if vicino:
            self.posti[p.id] = vicino
        else:
            del self.posti[p.id]
            self.metti(p.id)

    def vicino(self, p, libreria, mensola, centro, assenti=False):
        """La copia di p nel punto valido più vicino a `centro` su quella mensola, o None."""
        p = replace(p, libreria=libreria, mensola=mensola, su=0, sostegno=None)
        if p.posa == 'targa':
            return replace(p, x=min(max(centro - p.larga / 2, X0), X1 - p.larga))
        possibili = []
        if p.angolo:
            possibili = [c for c in self._accostati(p, libreria, mensola, assenti) if abs(c.centro - centro) < 89]
            if not possibili:
                p = replace(p, posa='fronte', angolo=0)
        if not possibili:
            largo = p.ingombro[0]
            for a, b in self._tratti(libreria, mensola, p.id, assenti):
                if b - a >= largo:
                    possibili.append(replace(p, x=min(max(centro - largo / 2, a), b - largo)))
            if p.posa == 'costa':
                possibili += [c for c in self._accostati(p, libreria, mensola, assenti) if abs(c.centro - centro) < 55]
            if p.genere == 'gioco' and p.posa != 'costa' or p.nome in PICCOLI and p.genere == 'oggetto':
                sopra = [c for c in self._impilati(p, libreria, mensola, assenti)
                         if abs(self.posti[c.sostegno].centro - centro) < self.posti[c.sostegno].larga / 2]
                possibili = sopra or possibili
        possibili = [c for c in possibili if self.libero(c, assenti=assenti)]
        return min(possibili, key=lambda c: abs(c.centro - centro), default=None)

    def _rimetti(self, p, *dove):
        """Prova a spostare p; se non c'è posto tutto resta com'era."""
        prima = {i: replace(q) for i, q in self.posti.items()}
        if p.id in self.posti:
            self._senza_sostegno({p.id})
            del self.posti[p.id]
        nuovo = self.vicino(p, *dove)
        if not nuovo:
            self.posti = prima
            return False
        self.posti[p.id] = nuovo
        return True

    def sposta(self, id_, libreria, mensola, x):
        """x: dove dovrebbe andare il bordo sinistro."""
        p = self.posti[id_]
        return self._rimetti(replace(p), libreria, mensola, x + p.ingombro[0] / 2)

    def cambia_posa(self, id_):
        """In piedi, coricato, di costa, di piatto: è sempre la stessa scatola, girata."""
        p = self.posti[id_]
        nuova = self._forma(id_, {'coricata': 'costa', 'costa': 'piatto', 'piatto': 'fronte'}.get(p.posa, 'coricata'),
                            larga=min(p.misure[0], 150))
        mensole = sorted(range(3), key=lambda m: abs(m - p.mensola))
        return any(self._rimetti(replace(nuova), p.libreria, m, p.centro) for m in mensole)

    def ruota(self, id_):
        """Dritto → verso destra → verso sinistra → dritto, saltando i lati senza appoggio."""
        p = self.posti[id_]
        if p.posa not in ('fronte', 'appoggiata'):
            return False
        for lato in [1, -1] if not p.angolo else [-1] if p.angolo > 0 else []:
            for quanto in (self.caso.uniform(13, 34), 9):
                c = replace(p, posa='appoggiata', angolo=lato * quanto, su=0, sostegno=None)
                vicini = [v for v in self._accostati(c, p.libreria, p.mensola, assenti=False) if abs(v.centro - p.centro) < 144]
                if vicini:
                    self._senza_sostegno({id_})
                    self.posti[id_] = min(vicini, key=lambda v: abs(v.centro - p.centro))
                    return True
        if p.angolo and not self._rimetti(replace(p, posa='fronte', angolo=0), p.libreria, p.mensola, p.centro):
            self._raddrizza(p)
        return bool(p.angolo) or self.posti[id_] is not p

    def rinnova(self, **opzioni):
        """I giochi messi prima del 3D (di faccia, senza giro) prendono una posa nuova. Gli oggetti restano dove sono."""
        giochi = {i: p.assente for i, p in self.posti.items() if p.genere == 'gioco'}
        if all(self.posti[i].giro for i in giochi):
            return False
        self._senza_sostegno(set(giochi))
        for id_ in giochi:
            del self.posti[id_]
        for id_, assente in giochi.items():
            self.metti(id_, **opzioni).assente = assente
        return True

    def altro_posto(self, id_, **opzioni):
        prima = self.posti[id_]
        self.togli(id_)
        for _ in range(8):
            nuovo = self.metti(id_, **opzioni)
            if (nuovo.mensola, round(nuovo.x)) != (prima.mensola, round(prima.x)):
                break
            del self.posti[id_]
        else:
            return self.metti(id_, **opzioni)
        return nuovo

    def aggiungi_oggetto(self, nome, libreria, mensola, centro):
        larga, alta, _s, _p = OGGETTI[nome]
        p = Posto(f'{nome}@{libreria}', 'oggetto', 'targa' if nome == 'targa' else 'oggetto', larga, alta)
        return p.id not in self.posti and self._rimetti(p, libreria, mensola, centro)
