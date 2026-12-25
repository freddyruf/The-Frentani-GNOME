"""Dove sta ogni gioco sullo scaffale: pose, sostegni, collisioni. Niente grafica.

Le misure sono quelle di Figma a 1920×1080. L'altezza si conta dal piano della
mensola in su, `x` è il bordo sinistro dell'ingombro dopo la rotazione."""
import math
import random
from dataclasses import dataclass, replace

X0, X1 = 80, 1840          # le mensole
ALTEZZA = 278              # spazio tra il piano di una mensola e il fronte di quella sopra
MARGINE = 8
PESI = {'fronte': 50, 'appoggiata': 20, 'costa': 20, 'piatto': 10}
SOSTEGNO_MINIMO = 90       # più basso di così non regge una copertina
CORSA = 60                 # quanto l'ingombro inclinato può entrare in quello del sostegno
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


def _girato(punti, gradi, perno):
    a = math.radians(gradi)
    return [(perno[0] + (x - perno[0]) * math.cos(a) - (y - perno[1]) * math.sin(a),
             perno[1] + (x - perno[0]) * math.sin(a) + (y - perno[1]) * math.cos(a)) for x, y in punti]


def _quadro(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


# nome: (larghezza, altezza, sagoma con lo zero in basso a sinistra, posto di partenza (mensola, x))
OGGETTI = {
    'creatura': (73, 100, _quadro(14, 0, 45, 50) + _cerchio(36.5, 67, 30.5), (0, 728)),
    'orso': (70, 67, _quadro(5, 0, 60, 18) + _cerchio(35, 44, 23), (0, 1178)),
    'robot': (208, 212, [(62, 0), (150, 0), (20, 44), (188, 44), (20, 100), (188, 100), (44, 192), (168, 192),
                         (100, 212), (112, 212)], (0, 1570)),
    'diario': (150, 156, _quadro(10, 0, 132, 8) + _girato(_quadro(24, 6, 106, 138), 6, (75, 6)), (1, 130)),
    'sfera': (135, 180, _quadro(22, 0, 91, 40) + _cerchio(67.5, 102, 65.5), (1, 468)),
    'clessidra': (101, 144, _quadro(4, 0, 93, 144), (1, 1180)),
    'scatola': (150, 67, _quadro(0, 0, 150, 62), (1, 1668)),
    'vinili': (215, 178, _quadro(0, 0, 215, 40) + _girato(_quadro(48, 52, 120, 120), 5, (108, 112)), (2, 118)),
    'targa': (240, 37, _quadro(0, 0, 240, 37), (2, 930)),
}
SAGOME = {nome: involucro(punti) for nome, (_w, _h, punti, _p) in OGGETTI.items()}
PICCOLI = {'creatura', 'orso', 'clessidra'}   # stanno anche in cima a una pila


@dataclass
class Posto:
    id: str
    genere: str            # 'gioco' | 'oggetto'
    posa: str              # 'fronte' | 'appoggiata' | 'costa' | 'piatto' | 'oggetto' | 'targa'
    larga: float
    alta: float
    angolo: float = 0      # gradi in senso orario: positivo pende verso destra
    libreria: int = 0
    mensola: int = 0
    x: float = 0
    su: float = 0
    sostegno: str | None = None
    assente: bool = False  # disinstallato o su un disco staccato: il posto resta suo

    @property
    def nome(self):
        return self.id.split('@')[0]

    @property
    def ingombro(self):
        a = math.radians(abs(self.angolo))
        return (self.larga * math.cos(a) + self.alta * math.sin(a), self.larga * math.sin(a) + self.alta * math.cos(a))

    @property
    def scatola(self):
        return self.x, self.x + self.ingombro[0]

    @property
    def centro(self):
        return self.x + self.ingombro[0] / 2

    def poligono(self):
        if self.genere == 'oggetto':
            return [(x + self.x, y + self.su) for x, y in SAGOME[self.nome]]
        angoli = _girato(_quadro(0, 0, self.larga, self.alta), -self.angolo, (0, 0))
        sx, sotto = min(x for x, _ in angoli), min(y for _, y in angoli)
        return [(x - sx + self.x, y - sotto + self.su) for x, y in angoli]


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
        base, visti = p, set()
        while base.su > 0 and base.sostegno in self.posti and base.id not in visti:
            visti.add(base.id)
            base = self.posti[base.sostegno]
        fila = [base.id]
        while sopra := next((q for q in self.posti.values() if q.su > 0 and q.sostegno == fila[-1]
                             and q.id not in fila), None):
            fila.append(sopra.id)
        return fila

    def gruppo(self, p):
        """Le coste in fila con p, lui compreso."""
        if p.posa != 'costa':
            return [p.id]
        fila, cambia = [p], True
        coste = [q for q in self.su_mensola(p.libreria, p.mensola) if q.posa == 'costa']
        while cambia:
            nuove = [q for q in coste if q not in fila and any(
                min(abs(q.scatola[0] - r.scatola[1]), abs(r.scatola[0] - q.scatola[1])) < 4 for r in fila)]
            fila += nuove
            cambia = bool(nuove)
        return [q.id for q in fila]

    def libero(self, p, margine=MARGINE, assenti=True):
        """p sta dentro la mensola e non tocca nessuno, tranne chi lo regge o chi regge lui."""
        largo, alto = p.ingombro
        if p.x < X0 or p.x + largo > X1 or p.su + alto > ALTEZZA:
            return False
        figura = p.poligono()
        for q in self.su_mensola(p.libreria, p.mensola, assenti):
            if q.id == p.id:
                continue
            legati = q.id == p.sostegno or q.sostegno == p.id or p.posa == q.posa == 'costa'
            if p.su > 0 and not legati:
                legati = q.id in self.pila(self.posti[p.sostegno]) if p.sostegno in self.posti else False
            elif not legati and q.su > 0:
                legati = p.id in self.pila(q)
            if legati:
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
            if q.posa != 'piatto' or q.id == p.id:
                continue
            fila = self.pila(q)
            if fila[-1] != q.id or p.genere == 'gioco' and len(fila) >= PILA:
                continue
            c = replace(p, libreria=libreria, mensola=mensola, su=q.su + q.alta, sostegno=q.id,
                        x=min(max(q.centro - p.ingombro[0] / 2, X0), X1 - p.ingombro[0]))
            if self.libero(c, assenti=assenti):
                yield c

    def _a_terra(self, p, libreria, mensola):
        """Un punto a caso in ogni tratto vuoto dove p ci sta, con il suo peso."""
        largo = p.ingombro[0]
        for a, b in self._tratti(libreria, mensola, p.id):
            if b - a >= largo:
                c = replace(p, libreria=libreria, mensola=mensola, x=self.caso.uniform(a, b - largo), su=0, sostegno=None)
                yield c, b - a

    def _forma(self, id_, posa, lato=0):
        caso = self.caso
        if posa in ('fronte', 'appoggiata'):
            larga = caso.randint(134, 160 if posa == 'appoggiata' else 172)
            return Posto(id_, 'gioco', posa, larga, larga * 1.5, lato * caso.uniform(7, 12) if lato else 0)
        if posa == 'costa':
            return Posto(id_, 'gioco', posa, 42, caso.randint(206, 232))
        return Posto(id_, 'gioco', posa, caso.randint(200, 226), 36)

    def _candidati(self, id_, posa, libreria):
        """[(posto, peso)] per una posa in una libreria."""
        esito = []
        forme = [self._forma(id_, posa, lato) for lato in (1, -1)] if posa == 'appoggiata' else [self._forma(id_, posa)]
        for p in forme:
            for mensola in range(3):
                if posa in ('appoggiata', 'costa'):
                    esito += [(c, 1) for c in self._accostati(p, libreria, mensola)]
                    continue
                # Una pila cominciata attira più di un tratto vuoto.
                if posa == 'piatto':
                    esito += [(c, 3000) for c in self._impilati(p, libreria, mensola)]
                esito += self._a_terra(p, libreria, mensola)
        return esito

    def _arreda(self, libreria):
        for nome, (larga, alta, _s, (mensola, x)) in OGGETTI.items():
            self.posti[f'{nome}@{libreria}'] = Posto(f'{nome}@{libreria}', 'oggetto', 'targa' if nome == 'targa' else 'oggetto',
                                                     larga, alta, libreria=libreria, mensola=mensola, x=x)

    # ---- cambiamenti ----

    def metti(self, id_, recente=False, caso=True, appoggia=True):
        """Un posto per un gioco nuovo. Senza caso va nel primo tratto libero, di fronte."""
        pesi = dict(PESI, fronte=150) if recente else dict(PESI)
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
                p = Posto(id_, 'gioco', 'fronte', 152, 228, libreria=libreria)
                for p.mensola in range(3):
                    for a, b in self._tratti(libreria, p.mensola):
                        if b - a >= p.larga:
                            p.x = a
                            self.posti[id_] = p
                            return p
            libreria += 1

    def _raddrizza(self, p):
        """Torna dritto dentro lo spazio che aveva: resta fermo l'angolo su cui poggia."""
        cos = math.cos(math.radians(p.angolo)) * p.larga
        x = p.x + cos - p.larga if p.angolo > 0 else p.scatola[1] - cos
        p.posa, p.angolo, p.sostegno = 'fronte', 0, None
        p.x = min(max(x, X0), X1 - p.larga)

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
                    for q in fila[fila.index(p.id):]:
                        self.posti[q].su -= tolto.alta
                        cambiati.add(q)
                    p.sostegno = tolto.sostegno if tolto.su else None
                elif p.angolo:
                    self._raddrizza(p)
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
                elif not p.su:
                    p.sostegno = None
            if (p.su and not p.sostegno) or not self.libero(p, margine=0, assenti=False):
                spostati.add(p.id)
                self._altrove(p)
        return spostati

    def _regge_ancora(self, p, tornano):
        q = self.posti.get(p.sostegno)
        if not q or (q.assente and q not in tornano) or (q.libreria, q.mensola) != (p.libreria, p.mensola):
            return False
        if p.su:
            return q.su + q.alta == p.su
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
                possibili += [c for c in self._accostati(p, libreria, mensola, assenti) if abs(c.centro - centro) < 42]
            if p.posa == 'piatto' or p.nome in PICCOLI and p.genere == 'oggetto':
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
        p = self.posti[id_]
        nuova = self._forma(id_, {'costa': 'piatto', 'piatto': 'fronte'}.get(p.posa, 'costa'))
        mensole = sorted(range(3), key=lambda m: abs(m - p.mensola))
        return any(self._rimetti(replace(nuova), p.libreria, m, p.centro) for m in mensole)

    def ruota(self, id_):
        """Dritto → verso destra → verso sinistra → dritto, saltando i lati senza appoggio."""
        p = self.posti[id_]
        if p.posa not in ('fronte', 'appoggiata'):
            return False
        giri = [1, -1, 0] if not p.angolo else [-1, 0] if p.angolo > 0 else [0]
        for lato in giri:
            if not lato:
                if p.angolo:
                    self._raddrizza(p)
                    return True
                return False
            larga = min(p.larga, 160)
            c = replace(p, posa='appoggiata', larga=larga, alta=larga * 1.5, angolo=lato * 9, sostegno=None)
            vicini = [v for v in self._accostati(c, p.libreria, p.mensola, assenti=False) if abs(v.centro - p.centro) < 144]
            if vicini:
                self._senza_sostegno({id_})
                self.posti[id_] = min(vicini, key=lambda v: abs(v.centro - p.centro))
                return True
        return False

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
