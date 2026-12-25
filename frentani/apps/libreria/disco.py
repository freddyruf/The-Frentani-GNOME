"""Il disco di un gioco che parte: esce dalla custodia, vola al bordo destro e il lettore se lo prende.

I tempi vengono da un lettore a fessura vero, guardato fotogramma per fotogramma: la mano lo porta
dentro frenando, c'è un istante di aggancio, poi il motore lo tira a velocità costante, circa un
diametro al secondo, e senza rallentare."""
import math

ESCE, VOLO, PRESA, TIRO = 450, 800, 150, 750   # millisecondi
DURATA = ESCE + VOLO + PRESA + TIRO


def moto(ms, casa, bordo, d, custodia):
    """(x del centro, quanto si vede la fessura da 0 a 1) al millisecondo ms. casa è il centro
    della custodia, custodia la sua larghezza, bordo il lato destro dello schermo, d il diametro."""
    fuori = casa + custodia * .62
    arrivo = bordo - d * .15          # un terzo abbondante è già oltre il bordo
    dentro = bordo + d / 2 + 4
    if ms <= ESCE:
        p = max(0, ms) / ESCE
        return casa + (fuori - casa) * p * p * (3 - 2 * p), 0.0
    ms -= ESCE
    if ms <= VOLO:
        p = ms / VOLO
        # Parte da fermo, accelera e ha quasi tutta la seconda metà per frenare.
        return fuori + (arrivo - fuori) * p * p * (6 - 8 * p + 3 * p * p), min(1, p * 2)
    ms -= VOLO
    if ms <= PRESA:
        return arrivo - d * .01 * math.sin(math.pi * ms / PRESA), 1.0  # il piccolo strattone dell'aggancio
    p = min(1, (ms - PRESA) / TIRO)
    return arrivo + (dentro - arrivo) * p, min(1, (1 - p) * 4)
