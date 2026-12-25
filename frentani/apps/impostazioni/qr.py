"""Codice QR (ISO 18004), solo testo in byte e correzione M: basta per una rete Wi-Fi."""
from testi import _
# Per versione: (byte di correzione per blocco, [(blocchi, byte di dati)]), tabella 9 della norma.
BLOCCHI = {1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]), 5: (24, [(2, 43)]),
           6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]), 9: (22, [(3, 36), (2, 37)]),
           10: (26, [(4, 43), (1, 44)])}
ALLINEA = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42],
           9: [6, 26, 46], 10: [6, 28, 50]}
MASCHERE = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
            lambda x, y: (x + y) % 3 == 0, lambda x, y: (y // 2 + x // 3) % 2 == 0,
            lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
            lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0]


def _per(a, b):
    esito = 0
    while b:
        esito ^= a if b & 1 else 0
        a = a << 1 ^ (0x11d if a & 128 else 0)
        b >>= 1
    return esito


def resto(dati, quanti):
    """Byte di correzione Reed-Solomon."""
    divisore, radice = [1], 1
    for _ in range(quanti):
        divisore = [a ^ _per(b, radice) for a, b in zip([*divisore, 0], [0, *divisore])]
        radice = _per(radice, 2)
    r = [0] * quanti
    for byte in dati:
        testa, r = byte ^ r[0], [*r[1:], 0]
        r = [a ^ _per(d, testa) for a, d in zip(r, divisore[1:])]
    return r


def _bch(valore, generatore, bit):
    r = valore << bit
    for i in range(r.bit_length() - 1, bit - 1, -1):
        if r >> i & 1:
            r ^= generatore << i - bit
    return valore << bit | r


def _griglia(versione, maschera):
    """(moduli fissi, quali sono fissi)."""
    n = 17 + 4 * versione
    m, fisso = [[False] * n for _ in range(n)], [[False] * n for _ in range(n)]

    def metti(x, y, v):
        if 0 <= x < n and 0 <= y < n:
            m[y][x], fisso[y][x] = bool(v), True
    for i in range(n):
        metti(6, i, i % 2 == 0)
        metti(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                metti(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    posti = ALLINEA[versione]
    for cy in posti:
        for cx in posti:
            if (cx, cy) not in ((6, 6), (6, n - 7), (n - 7, 6)):
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        metti(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
    formato = _bch(maschera, 0x537, 10) ^ 0x5412  # livello M = 00
    f = [formato >> i & 1 for i in range(15)]
    for i in range(6):
        metti(8, i, f[i])
    metti(8, 7, f[6]), metti(8, 8, f[7]), metti(7, 8, f[8])
    for i in range(9, 15):
        metti(14 - i, 8, f[i])
    for i in range(8):
        metti(n - 1 - i, 8, f[i])
    for i in range(8, 15):
        metti(8, n - 15 + i, f[i])
    metti(8, n - 8, 1)
    if versione >= 7:
        v = _bch(versione, 0x1f25, 12)
        for i in range(18):
            metti(n - 11 + i % 3, i // 3, v >> i & 1)
            metti(i // 3, n - 11 + i % 3, v >> i & 1)
    return m, fisso


def _percorso(n, fisso):
    destra = n - 1
    su = True
    while destra >= 1:
        if destra == 6:
            destra = 5
        for y in range(n - 1, -1, -1) if su else range(n):
            for x in (destra, destra - 1):
                if not fisso[y][x]:
                    yield x, y
        destra -= 2
        su = not su


def _pena(m):
    n, pena = len(m), 0
    for righe in (m, list(zip(*m))):
        for r in righe:
            serie = 1
            for i in range(1, n + 1):
                if i < n and r[i] == r[i - 1]:
                    serie += 1
                    continue
                pena += serie - 2 if serie >= 5 else 0
                serie = 1
            s = ''.join('01'[v] for v in r)
            pena += 40 * sum(s.startswith(t, i) for i in range(n - 10) for t in ('10111010000', '00001011101'))
    pena += 3 * sum(m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]
                    for y in range(n - 1) for x in range(n - 1))
    return pena + 10 * int(abs(sum(map(sum, m)) * 20 / n / n - 10))


def codice(testo):
    """Matrice di bool (True = nero), senza il bordo bianco di 4 moduli."""
    dati = testo.encode()
    for versione, (correzione, blocchi) in BLOCCHI.items():
        posto = sum(q * d for q, d in blocchi)
        conta = 16 if versione >= 10 else 8
        if 4 + conta + 8 * len(dati) <= posto * 8:
            break
    else:
        raise ValueError(_('testo troppo lungo per il codice QR'))
    bit = f'0100{len(dati):0{conta}b}' + ''.join(f'{b:08b}' for b in dati)
    bit += '0' * min(4, posto * 8 - len(bit))
    bit += '0' * (-len(bit) % 8)
    byte = [int(bit[i:i + 8], 2) for i in range(0, len(bit), 8)]
    byte += ([236, 17] * posto)[:posto - len(byte)]
    parti, i = [], 0
    for quanti, lungo in blocchi:
        for __ in range(quanti):
            parti.append(byte[i:i + lungo])
            i += lungo
    code = [resto(p, correzione) for p in parti]
    fila = [p[i] for i in range(max(map(len, parti))) for p in parti if i < len(p)] + [
        c[i] for i in range(correzione) for c in code]
    bit = ''.join(f'{b:08b}' for b in fila)
    migliori = []
    for n, maschera in enumerate(MASCHERE):
        m, fisso = _griglia(versione, n)
        for k, (x, y) in enumerate(_percorso(len(m), fisso)):
            m[y][x] = (k < len(bit) and bit[k] == '1') != maschera(x, y)
        migliori.append((_pena(m), n, m))
    return min(migliori)[2]


def decodifica(m):
    """Il contrario di codice, senza correggere errori: serve alle prove."""
    n = len(m)
    versione = (n - 17) // 4
    formato = sum(m[i][8] << i for i in range(6)) | m[7][8] << 6 | m[8][8] << 7 | m[8][7] << 8
    formato |= sum(m[8][14 - i] << i for i in range(9, 15))
    maschera = (formato ^ 0x5412) >> 10 & 7
    _, fisso = _griglia(versione, maschera)
    bit = ''.join('01'[m[y][x] != MASCHERE[maschera](x, y)] for x, y in _percorso(n, fisso))
    byte = [int(bit[i:i + 8], 2) for i in range(0, len(bit) - 7, 8)]
    lunghi = [d for q, d in BLOCCHI[versione][1] for _ in range(q)]
    parti, i = [[] for _ in lunghi], 0
    for k in range(max(lunghi)):
        for p, lungo in zip(parti, lunghi):
            if k < lungo:
                p.append(byte[i])
                i += 1
    bit = ''.join(f'{b:08b}' for p in parti for b in p)
    conta = 16 if versione >= 10 else 8
    lungo = int(bit[4:4 + conta], 2)
    return bytes(int(bit[4 + conta + 8 * i:12 + conta + 8 * i], 2) for i in range(lungo)).decode()


def wifi(nome, password, sicurezza='WPA'):
    def puliti(t):
        return ''.join('\\' + c if c in '\\;,:"' else c for c in t)
    return f'WIFI:T:{sicurezza};S:{puliti(nome)};P:{puliti(password)};;' if password else f'WIFI:T:nopass;S:{puliti(nome)};;'
