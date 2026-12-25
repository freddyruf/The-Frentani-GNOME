#!/usr/bin/env python3
"""Set di icone "Frentani": Purismo (Le Corbusier) + scatola nera e punto rosso (Sapper).

Regole: solo primitive (quadrato, cerchio, barra, triangolo), viste frontali,
colori piatti a campiture, misure di Fibonacci (8 13 21 34 55 89),
un solo accento rosso per icona. I simboli sono monocromi su griglia 16.
"""
import math
from pathlib import Path

QUI = Path(__file__).parent
# Palette ispirata alla Polychromie architecturale (valori approssimati)
N = "#1D1D1B"  # nero avorio
B = "#EFEADC"  # bianco
R = "#C0352B"  # vermiglione
U = "#24427A"  # oltremare
C = "#9DB7C9"  # ceruleo
O = "#D29A3A"  # ocra
V = "#4F7A5A"  # verde
T = "#A4553A"  # terra di Siena
G = "#8D8A83"  # grigio


def q(x, y, w, h, c, r=0, t=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"{t}/>'


def o(x, y, r, c):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'


def p(d, c):
    return f'<path d="{d}" fill="{c}"/>'


def s(d, c, w):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"/>'


def ring(x, y, r, c, w):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{c}" stroke-width="{w}"/>'


def tile(c, *parts):
    bordo = f' stroke="{N}" stroke-width="3"' if c == B else ""
    return q(8, 8, 112, 112, c, 13, bordo) + "".join(parts)


def righe(x, y, larghezze, c, passo=13, h=5):
    return "".join(q(x, y + i * passo, w, h, c) for i, w in enumerate(larghezze))


def griglia(x, y, col, rig, lato, passo, c):
    return "".join(q(x + i * passo, y + j * passo, lato, lato, c) for j in range(rig) for i in range(col))


def raggi(cx, cy, r1, r2, n, c, w):
    tratti = ""
    for i in range(n):
        a = 2 * math.pi * i / n
        tratti += (f"M{cx + r1 * math.cos(a):.2f} {cy + r1 * math.sin(a):.2f}"
                   f"L{cx + r2 * math.cos(a):.2f} {cy + r2 * math.sin(a):.2f}")
    return s(tratti, c, w)


# Griglia Modulor: ogni misura viene da 5 8 13 21 34 55 89; contenuto in un quadrato 89 (20..109); max 5 forme.
def d(x, y, diametro, c):
    return o(x, y, diametro / 2, c)


def contorno(c=N):
    return f' stroke="{c}" stroke-width="3"'


# le custodie su una mensola: l'ultima si appoggia alle altre, come nella Libreria
CUSTODIE = (q(26, 34, 21, 55, U) + q(47, 42, 13, 47, N) + q(60, 34, 13, 55, O)
            + q(86, 34, 21, 55, C, t=' transform="rotate(-13 86 89)"') + q(16, 89, 97, 13, R))

APP = {
    # nove caselle della facciata (21 su passo 34, contenuto 89); quella centrale è il punto rosso, inclinato come in barra
    "mostra-applicazioni": tile(N, *[q(20 + i * 34, 20 + j * 34, 21, 21, B) for j in range(3) for i in range(3) if (i, j) != (1, 1)],
                                q(54, 54, 21, 21, R, t=' transform="rotate(5.6 64.5 64.5)"')),
    "file": tile(O, q(20, 34, 34, 13, B), q(20, 47, 89, 55, B), q(20, 81, 89, 21, N), d(92, 64, 13, R)),
    "impostazioni": tile(N, q(20, 43, 89, 5, B), q(20, 81, 89, 5, B), d(47, 45.5, 21, B), d(81, 83.5, 21, R)),
    "terminale": tile(N, s("M24 43L45 64L24 85", B, 8), q(55, 81, 34, 8, B), d(96, 32, 13, R)),
    "editor-testo": tile(C, q(37, 20, 55, 89, B), q(47, 34, 34, 5, N), q(47, 47, 21, 5, N), q(84, 60, 8, 55, R, 0, ' transform="rotate(34 88 87.5)"')),
    "calcolatrice": tile(N, q(20, 20, 89, 21, B), q(20, 54, 34, 21, B), q(75, 54, 34, 21, B), q(20, 88, 34, 21, B), q(75, 88, 34, 21, R)),
    "calendario": tile(B, q(8, 34, 112, 21, N), q(34, 21, 8, 21, N), q(86, 21, 8, 21, N), q(47, 68, 34, 34, R)),
    "orologi": tile(N, d(64, 64, 89, B), s("M64 30V64H85", N, 5), d(64, 64, 13, R)),
    "meteo": tile(U, d(81, 47, 34, O), d(47, 78, 34, B), d(70, 68, 55, B), q(47, 78, 23, 17, B), d(102, 26, 13, R)),
    "mappe": tile(V, p("M20 37L49.5 24V92L20 105Z", B), p("M49.5 24L79.5 37V105L49.5 92Z", C), p("M79.5 37L109 24V92L79.5 105Z", B), p("M79.5 81L70 55.6A10.5 10.5 0 1 1 89 55.6Z", R)),
    "musica": tile(T, d(40, 89, 21, N), d(84, 81, 21, N), p("M42 89V34L95 21V81H87V37L50 46V89Z", N)),
    # il piatto visto dall'alto; il rosso è la testina, dove la musica si legge
    "giradischi": tile(T, d(64.5, 64.5, 89, N), d(64.5, 64.5, 34, B), d(64.5, 64.5, 8, N), d(103, 26, 21, B), s("M103 26V62L89 79", B, 8),
                       q(78, 74, 13, 21, R, t=' transform="rotate(39.5 84.5 84.5)"')),
    "immagini": tile(B, q(20, 20, 89, 89, U), d(84, 44, 21, R), p("M20 109L54 54L88 109Z", N), p("M54 109L82 75L109 109Z", V)),
    "documenti": tile(R, q(20, 20, 34, 89, B), q(75, 20, 34, 89, B), q(62, 20, 5, 89, N), q(27, 34, 21, 5, N), q(82, 34, 21, 5, N)),
    "fotocamera": tile(G, q(33, 26, 34, 13, N), q(20, 39, 89, 55, N, 8), d(64, 66, 34, B), d(64, 66, 13, U), d(96, 52, 8, R)),
    "video": tile(N, q(20, 37, 89, 55, B), p("M54 47L75 64.5L54 81Z", R)),
    "software": tile(U, s("M51 47V34a13 13 0 0 1 26 0v13", B, 8), q(37, 47, 55, 55, B), q(47, 61, 13, 13, R), d(75, 81, 13, O)),
    "aggiornamenti": tile(V, s("M92 64A28 28 0 1 1 64 36", B, 8), p("M64 23L85 36L64 49Z", B), d(64, 64, 13, R)),
    "firmware": tile(N, q(37, 37, 55, 55, B), p("M47 24h8v13h-8ZM73 24h8v13h-8ZM47 92h8v13h-8ZM73 92h8v13h-8ZM24 47h13v8H24ZM24 73h13v8H24ZM92 47h13v8H92ZM92 73h13v8H92Z", B), d(64.5, 64.5, 21, R)),
    "monitor-sistema": tile(B, q(20, 37, 89, 55, N), s("M20 72H43L51 51L72 85L80 64H109", B, 5), d(80, 64, 13, R)),
    "dischi": tile(G, q(20, 37, 89, 55, N, 27), d(47, 64, 34, B), d(47, 64, 8, N), d(88, 64, 13, R)),
    "analisi-disco": tile(B, d(64, 64, 89, N), p("M64 64V19.5A44.5 44.5 0 0 1 108.5 64Z", R), p("M64 64H108.5A44.5 44.5 0 0 1 64 108.5Z", O), d(64, 64, 34, B)),
    "registri": tile(C, q(37, 20, 55, 89, B), q(47, 34, 34, 5, N), q(47, 55, 34, 5, N), q(47, 76, 21, 5, N), d(84, 96, 13, R)),
    "caratteri-tipografici": tile(B, p("M20 98L42 34H55L77 98H64L59 81H38L33 98ZM41 70H56L48.5 47Z", N), d(89, 81, 34, R), q(101, 64, 8, 34, R)),
    "mappa-caratteri": tile(C, q(26, 26, 34, 34, B), q(68, 26, 34, 34, N), q(26, 68, 34, 34, N), q(68, 68, 34, 34, B), d(43, 43, 13, R)),
    "password-chiavi": tile(O, ring(40, 64, 17, N, 8), q(55, 60, 55, 8, N), q(89, 68, 8, 13, N), d(40, 64, 8, R)),
    "analizzatore-disco": tile(O, d(64, 64, 89, B), p("M64 64V19.5A44.5 44.5 0 0 1 108.5 64Z", N), d(64, 64, 34, O), d(64, 64, 13, R)),
    "centro-sicurezza": tile(V, p("M26 26H102V64L64 106L26 64Z", B), q(47, 55, 34, 29, N), s("M53 55V50a11 11 0 0 1 22 0v5", N, 5), d(64, 68, 13, R)),
    "caratteri": tile(B, p("M20 101L52 27H64L96 101H81L58 45L35 101Z", N), q(39, 71, 38, 8, N), d(101, 91, 21, R)),
    "mappa-caratteri": tile(N, q(20, 20, 34, 34, B), q(75, 20, 34, 34, B), q(20, 75, 34, 34, B), q(75, 75, 34, 34, R), d(37, 37, 13, N), q(86, 31, 13, 13, N), p("M37 83L46 100H28Z", N)),
    "password-chiavi": tile(T, d(44, 64, 55, B), d(44, 64, 13, R), q(68, 57, 41, 13, B), q(88, 70, 8, 13, B), q(101, 70, 8, 21, B)),
    "firmware": tile(G, q(34, 34, 60, 60, N, 8), "".join(q(x, y, w, h, N) for x, y, w, h in ((47,20,8,14),(73,20,8,14),(47,94,8,14),(73,94,8,14),(20,47,14,8),(20,73,14,8),(94,47,14,8),(94,73,14,8))), d(64, 64, 21, R)),
    "aiuto": tile(U, d(64, 64, 89, B), s("M51 51a13 13 0 1 1 18 12c-4 2-5 5-5 11", N, 8), d(64, 90, 13, R)),
    "contatti": tile(V, d(64, 43, 34, B), p("M20 102a44.5 34 0 0 1 89 0Z", B), d(72, 41, 8, R)),
    "browser-web": tile(B, d(64, 64, 89, U), s("M20 64H109M64.5 20V109", B, 5), f'<ellipse cx="64" cy="64" rx="21" ry="44.5" fill="none" stroke="{B}" stroke-width="5"/>', d(89, 39, 21, R)),
    "posta": tile(C, q(20, 37, 89, 55, B), s("M20 39L64.5 71L109 39", N, 5), d(101, 37, 21, R)),
    "chat": tile(U, p("M37 24H75a21 21 0 0 1 0 42H47L30 80L34 63A21 21 0 0 1 37 24Z", B), p("M63 55H92a21 21 0 0 1 4 41L99 110L82 97H63a21 21 0 0 1 0-42Z", N), d(93, 76, 13, R)),
    "giochi": tile(N, q(20, 37, 89, 55, B, 27), p("M38 47h13v10h11v13H51v11H38V70H28V57h10Z", N), d(77, 73, 13, N), d(93, 57, 13, R)),
    "libreria-giochi": tile(B, CUSTODIE),
    # nel riquadro chiaro del dock: le stesse custodie senza il fondo bordato, centrate
    "libreria-riquadro": f'<g transform="translate(0 -2)">{CUSTODIE}</g>',
    "scarica-file": tile(V, p("M54 20h21v34h17L64.5 81L37 54h17Z", B), q(20, 96, 89, 8, N), d(97, 32, 13, R)),
    "torrent": tile(U, p("M34 26h21v34h-21ZM23 60h43L44.5 89Z", B), p("M73 102h21V68h-21ZM62 68h43L83.5 39Z", C), d(97, 28, 13, R)),
    "desktop-remoto": tile(G, q(20, 26, 55, 34, B, 0, contorno()), q(54, 68, 55, 34, C, 0, contorno()), d(94, 39, 21, R)),
    "sintetizzatore": tile(R, q(20, 37, 89, 55, B), q(35, 37, 13, 34, N), q(58, 37, 13, 34, N), q(81, 37, 13, 34, N)),
    "sfondi-animati": tile(N, q(20, 20, 89, 89, O), d(47, 47, 21, B), p("M20 109V81C47 60 68 102 109 68V109Z", R)),
    "lingue": tile(O, d(47, 53, 55, N), d(81, 77, 55, B), p("M31 46h32v8H31ZM43 35h8v36h-8Z", B), p("M68 92L77 63h8l9 29h-8l-1-6h-8l-1 6Z", N), d(98, 30, 13, R)),
    "sicurezza": tile(N, p("M64.5 20L109 34V66C109 88 88 101 64.5 110C41 101 20 88 20 66V34Z", B), d(64.5, 58, 21, R), q(60.5, 64, 8, 21, R)),
    "connessioni-rete": tile(U, s("M64.5 41V68M30 90V68H99V90", B, 5), q(54, 20, 21, 21, B), q(20, 88, 21, 21, B), q(88, 88, 21, 21, B), d(64.5, 68, 13, R)),
    "tastiera-immissione": tile(G, q(20, 37, 89, 55, N, 8), p("".join(f"M{x} 47h8v8h-8Z" for x in (28, 41, 54, 68, 81, 94)), B), p("".join(f"M{x} 60h8v8h-8Z" for x in (34, 47, 61, 74, 87)), B), q(37, 76, 55, 8, B), d(101, 28, 13, R)),
}


# Famiglia cartelle: linguetta 34x13, corpo 89x55, punto rosso 8, segno in un quadrato 34
def cartella(segno=""):
    return q(20, 32, 34, 13, T) + q(20, 40, 89, 55, O, 5) + segno + d(96, 53, 8, R)


# Famiglia file: foglio 55x89, piega 21
def foglio(c, segno=""):
    return p("M37 20H71L92 41V109H37Z", B).replace("/>", contorno() + "/>") + p("M71 20V41H92Z", c) + segno


NOTA = d(54, 81, 21, N) + p("M60 81V47L81 53V63L65 59V81Z", N)

LUOGHI = {
    "cartella": cartella(),
    "cartella-documenti": cartella(p("M51 51H68L78 61V85H51Z", B) + p("M68 51V61H78Z", N)),
    "cartella-scaricati": cartella(p("M58 51h13v13h10L64.5 85L48 64h10Z", N)),
    "cartella-musica": cartella(NOTA),
    "cartella-immagini": cartella(p("M37 85L55 51L73 85Z", N) + p("M61 85L76 64L92 85Z", B)),
    "cartella-video": cartella(p("M54 51L81 68L54 85Z", N)),
    "cartella-scrivania": cartella(q(47, 51, 34, 21, N) + p("M60 72h8v8h13v5H47v-5h13Z", N)),
    "cartella-modelli": cartella(q(47, 51, 21, 21, N) + d(75, 74, 21, B)),
    "cartella-pubblica": cartella(d(64.5, 57, 13, N) + p("M47 85a17.5 17 0 0 1 35 0Z", N)),
    "home": p("M20 64L64.5 20L109 64Z", N) + q(37, 64, 55, 34, B, 0, contorno()) + q(58, 77, 13, 21, R),
    "cestino": q(47, 20, 34, 13, R) + q(20, 33, 89, 8, N) + p("M30 47H99L92 109H37Z", G) + q(47, 60, 8, 34, B) + q(73, 60, 8, 34, B),
    "cestino-pieno": q(56, 13, 34, 34, R, 0, ' transform="rotate(21 73 30)"') + q(20, 33, 89, 8, N) + p("M30 47H99L92 109H37Z", G) + q(47, 60, 8, 34, B) + q(73, 60, 8, 34, B),
    "disco": q(20, 37, 89, 55, G, 8) + q(20, 71, 89, 21, N) + d(96, 81.5, 8, R),
    "chiavetta-usb": q(47, 20, 34, 34, G) + p("M54 28h8v8h-8ZM67 28h8v8h-8Z", N) + q(37, 47, 55, 62, N, 8) + d(64.5, 89, 13, R),
    "server-rete": q(37, 20, 55, 21, N) + q(37, 47, 55, 21, N) + p("M60 68h8v26h41v8H20v-8h40Z", N) + d(81, 30.5, 8, R) + d(81, 57.5, 8, B),
    "file-testo": foglio(G, q(47, 55, 34, 5, N) + q(47, 68, 21, 5, N) + q(47, 81, 34, 5, N)),
    "file-immagine": foglio(U, p("M43 96L60 63L77 96Z", U) + p("M62 96L74 77L86 96Z", N) + d(75, 60, 13, R)),
    "file-audio": foglio(T, NOTA),
    "file-video": foglio(N, q(47, 55, 34, 34, N) + p("M58 63L75 72L58 81Z", R)),
    "file-pdf": foglio(R, q(37, 68, 55, 21, R) + q(47, 50, 34, 5, N) + q(47, 96, 34, 5, N)),
    "file-archivio": foglio(O, p("M57 20h8v8h-8ZM65 28h8v8h-8ZM57 36h8v8h-8ZM65 44h8v8h-8ZM57 52h8v8h-8ZM65 60h8v8h-8Z", N) + q(58, 73, 13, 21, R)),
    "file-foglio-calcolo": foglio(V, q(47, 55, 34, 34, V) + s("M47 72H81M64 55V89", B, 3)),
    "file-presentazione": foglio(O, q(47, 55, 34, 34, N) + q(54, 68, 8, 13, O) + q(67, 63, 8, 18, R)),
    "file-codice": foglio(U, s("M55 55L47 68L55 81M74 55L82 68L74 81", N, 5) + d(64.5, 68, 8, R)),
    "file-eseguibile": foglio(N, p("M64.5 51L86 72L64.5 93L43 72Z", N) + d(64.5, 72, 13, R)),
}

# Simboli monocromi 16x16 (bianchi per la barra scura)
W = "#FFFFFF"


def l(d, w=2):
    return s(d, W, w)


def dot(x, y, r):
    return o(x, y, r, W)


def box(x, y, w, h, r=0, t=""):
    return q(x, y, w, h, W, r, t)


def tri(d):
    return p(d, W)


SPK = tri("M1 5H4L8 1V15L4 11H1Z")
MIC = box(5, 1, 6, 9, 3) + l("M3 7V8a5 5 0 0 0 10 0V7M8 13V15", 1.5)
BAT = l("M2 4.5H12.5V11.5H2Z", 1.5) + box(13.5, 6, 1.5, 4)
SLASH = l("M2 2L14 14")

SIM = {
    "rete-cablata": box(5, 1, 6, 4) + box(1, 11, 5, 4) + box(10, 11, 5, 4) + l("M8 5V8M3.5 11V8H12.5V11", 1.5),
    "wifi": l("M1 6a10 10 0 0 1 14 0M4 9.5a6 6 0 0 1 8 0") + dot(8, 13, 2),
    "wifi-spento": l("M1 6a10 10 0 0 1 14 0M4 9.5a6 6 0 0 1 8 0") + dot(8, 13, 2) + SLASH,
    "bluetooth": l("M4 4.5L12 11.5L8 15V1L12 4.5L4 11.5", 1.5),
    "modalita-aereo": tri("M7 1h2v5l6 4v2L9 10v3l2 1.5V16L8 15L5 16V14.5L7 13V10L1 12V10L7 6Z"),
    "vpn": box(3, 7, 10, 8, 1) + l("M5 7V5a3 3 0 0 1 6 0V7") ,
    "volume-alto": SPK + l("M10 5.5a3.5 3.5 0 0 1 0 5M12 3a7 7 0 0 1 0 10", 1.5),
    "volume-medio": SPK + l("M10 5.5a3.5 3.5 0 0 1 0 5", 1.5),
    "volume-basso": SPK,
    "volume-muto": SPK + l("M10 5.5L15 10.5M15 5.5L10 10.5", 1.5),
    "microfono": MIC,
    "microfono-muto": MIC + SLASH,
    "luminosita": dot(8, 8, 3.5) + raggi(8, 8, 5.5, 8, 8, W, 1.5),
    "luce-notturna": tri("M9 1a7 7 0 1 0 6 10A6 6 0 0 1 9 1Z"),
    "stile-scuro": ring(8, 8, 6.25, W, 1.5) + tri("M8 1.75a6.25 6.25 0 0 1 0 12.5Z"),
    "spegni": l("M5 3.5a6 6 0 1 0 6 0M8 0V7"),
    "riavvia": l("M13.5 8a5.5 5.5 0 1 1-2-4.2") + tri("M9 1H15V7Z"),
    "sospendi": box(3, 2, 3.5, 12) + box(9.5, 2, 3.5, 12),
    "blocca": box(2, 7, 12, 8, 1) + l("M5 7V5a3 3 0 0 1 6 0V7"),
    "esci": l("M7 2H2V14H7M6 8H12") + tri("M10 4L15 8L10 12Z"),
    "batteria-piena": BAT + box(3.5, 6, 7.5, 4),
    "batteria-scarica": BAT + box(3.5, 6, 2, 4),
    "batteria-in-carica": BAT + tri("M8 2L4 9H7L6 14L11 7H8Z"),
    "notifiche": tri("M8 1a5 5 0 0 1 5 5v4l2 3H1l2-3V6a5 5 0 0 1 5-5Z") + tri("M6 14h4a2 2 0 0 1-4 0Z"),
    "non-disturbare": ring(8, 8, 6, W, 2) + box(4, 7, 8, 2),
    "cerca": ring(6.5, 6.5, 4.5, W, 2) + l("M10 10L15 15", 2.5),
    "menu": box(2, 3, 12, 2) + box(2, 7, 12, 2) + box(2, 11, 12, 2),
    "altro": dot(8, 3, 1.75) + dot(8, 8, 1.75) + dot(8, 13, 1.75),
    "ingranaggio": ring(8, 8, 3.75, W, 2.5) + raggi(8, 8, 4.5, 7.5, 6, W, 2.5),
    "aggiungi": box(7, 2, 2, 12) + box(2, 7, 12, 2),
    "rimuovi": box(2, 7, 12, 2),
    "chiudi": l("M3.5 3.5L12.5 12.5M12.5 3.5L3.5 12.5"),
    "riduci": box(3, 11, 10, 2),
    "ingrandisci": l("M3.5 3.5H12.5V12.5H3.5Z", 1.5),
    "indietro": l("M10.5 2L4.5 8L10.5 14"),
    "avanti": l("M5.5 2L11.5 8L5.5 14"),
    "su": l("M2 10.5L8 4.5L14 10.5"),
    "giu": l("M2 5.5L8 11.5L14 5.5"),
    "aggiorna": l("M13.5 7a5.5 5.5 0 0 0-10-2M2.5 9a5.5 5.5 0 0 0 10 2") + tri("M1 2V7H6ZM15 14V9H10Z"),
    "conferma": l("M2 8.5L6 12.5L14 4"),
    "modifica": tri("M2 11L11 2L14 5L5 14H2Z"),
    "elimina": box(2, 3, 12, 2) + box(6, 1, 4, 2) + tri("M3 6H13L12 15H4Z"),
    "copia": l("M6 6H13.5V14.5H6Z", 1.5) + l("M3 11H2V2H10V3", 1.5),
    "incolla": l("M3 3H13V14H3Z", 1.5) + box(5, 1, 6, 4) + box(5, 8, 6, 1.5) + box(5, 11, 4, 1.5),
    "salva": tri("M1 1H12L15 4V15H1Z M4 2V6H11V2Z M8 8a2.7 2.7 0 1 0 0.01 0Z").replace('fill=', 'fill-rule="evenodd" fill='),
    "scarica": box(7, 1, 2, 7) + tri("M3 7H13L8 12Z") + box(2, 13, 12, 2),
    "carica": box(7, 5, 2, 7) + tri("M3 6H13L8 1Z") + box(2, 13, 12, 2),
    "riproduci": tri("M4 2L14 8L4 14Z"),
    "pausa": box(4, 2, 3, 12) + box(9, 2, 3, 12),
    "ferma": box(3, 3, 10, 10),
    "successivo": tri("M2 3L11 8L2 13Z") + box(12, 3, 2, 10),
    "precedente": tri("M14 3L5 8L14 13Z") + box(2, 3, 2, 10),
    "utente": dot(8, 4.5, 3.5) + tri("M1.5 15a6.5 6 0 0 1 13 0Z"),
    "schermata": l("M1.5 5V1.5H5M11 1.5H14.5V5M14.5 11V14.5H11M5 14.5H1.5V11", 1.5) + dot(8, 8, 2.5),
    "registra": ring(8, 8, 6.25, W, 1.5) + dot(8, 8, 3.5),
    "tastiera": l("M1.5 4H14.5V12H1.5Z", 1.5) + tri("M3.5 6h1.5v1.5h-1.5ZM6 6h1.5v1.5H6ZM8.5 6H10v1.5H8.5ZM11 6h1.5v1.5H11Z") + box(5, 9, 6, 1.5),
    "mouse": l("M4 6a4 4 0 0 1 8 0v4a4 4 0 0 1-8 0Z", 1.5) + box(7.25, 4, 1.5, 4),
    "stampante": box(4, 1, 8, 3) + box(1, 5, 14, 6, 1) + l("M4.5 10H11.5V14.5H4.5Z", 1.5),
    "posizione": tri("M8 1a5 5 0 0 1 5 5c0 4-5 9-5 9S3 10 3 6a5 5 0 0 1 5-5Z M8 4a2 2 0 1 0 0.01 0Z").replace('fill=', 'fill-rule="evenodd" fill='),
    "preferito": tri("M8 1L10 6H15L11 9.5L12.5 15L8 11.8L3.5 15L5 9.5L1 6H6Z"),
    "mostra": l("M1 8Q8 0 15 8Q8 16 1 8Z", 1.5) + dot(8, 8, 2.5),
    "informazioni": ring(8, 8, 6.25, W, 1.5) + box(7, 7, 2, 5) + dot(8, 4.75, 1.25),
    "avviso": l("M8 2L15 14H1Z", 1.5) + box(7.25, 6, 1.5, 4) + dot(8, 12, 1),
    "griglia": box(1, 1, 6, 6) + box(9, 1, 6, 6) + box(1, 9, 6, 6) + box(9, 9, 6, 6),
    "colonne": box(1, 2, 4, 12) + box(6, 2, 4, 12) + box(11, 2, 4, 12),
    "galleria": box(1, 2, 14, 8) + box(1, 12, 4, 3) + box(6, 12, 4, 3) + box(11, 12, 4, 3),
    "disco": tri("M1 4H15V9H1Z").replace("fill=", 'fill-opacity="0.5" fill=') + box(1, 9, 14, 4),
    "rete": box(5, 1, 6, 4) + box(1, 11, 5, 4) + box(10, 11, 5, 4) + l("M8 5V8M3.5 11V8H12.5V11", 1.5),
    "espelli": tri("M8 2L14 9H2Z") + box(2, 11, 12, 2.5),
    "cartella": tri("M1 3H6.5L8 5H15V13.5H1Z"),
    "cartella-nuova": tri("M1 3H6.5L8 5H15V7H9V13.5H1Z") + box(11.75, 9, 1.75, 6) + box(9.75, 11.1, 5.75, 1.75),
    "documento": l("M3 1.75H10L13 4.75V14.25H3Z", 1.5) + box(5.5, 7, 5, 1.5) + box(5.5, 10, 5, 1.5),
    "archivio": l("M2.75 5H13.25V14.25H2.75Z", 1.5) + box(1, 1.5, 14, 4) + box(6, 8, 4, 1.75),
    "taglia": l("M5 5L13 13M11 5L3 13", 1.5) + ring(3.5, 3.5, 1.75, W, 1.5) + ring(12.5, 3.5, 1.75, W, 1.5),
    "annulla": l("M5 5H10a4 4 0 0 1 0 8H4", 1.75) + tri("M6 1V9L1 5Z"),
    "ripeti": l("M11 5H6a4 4 0 0 0 0 8H12", 1.75) + tri("M10 1V9L15 5Z"),
    "processore": l("M4 4H12V12H4Z", 1.75) + box(6.5, 6.5, 3, 3) + l("M6 1V3M10 1V3M6 13V15M10 13V15M1 6H3M1 10H3M13 6H15M13 10H15", 1.5),
    "memoria": l("M1.5 4H14.5V11H1.5Z", 1.5) + box(4, 6, 1.75, 3) + box(7.1, 6, 1.75, 3) + box(10.25, 6, 1.75, 3) + box(3, 12, 10, 1.75),
    "grafica": l("M1.5 3.5H14.5V11.5H1.5Z", 1.5) + ring(8, 7.5, 2.25, W, 1.5) + box(3, 12.5, 6, 1.75),
    "schermo": l("M1.5 2.5H14.5V11H1.5Z", 1.5) + box(5, 13, 6, 1.75) + box(7.1, 11, 1.75, 2),
    "colore": ring(8, 8, 6.25, W, 1.5) + dot(5.5, 6.5, 1.25) + dot(10.5, 6.5, 1.25) + dot(8, 11, 1.25),
    "accessibilita": dot(8, 2.5, 1.75) + l("M2.5 6H13.5M8 6V10M8 10L5 15M8 10L11 15", 1.75),
    "condividi": dot(3.5, 8, 2.25) + dot(12.5, 3.5, 2.25) + dot(12.5, 12.5, 2.25) + l("M3.5 8L12.5 3.5M3.5 8L12.5 12.5", 1.5),
    "errore": ring(8, 8, 6.25, W, 1.5) + l("M5.5 5.5L10.5 10.5M10.5 5.5L5.5 10.5", 1.5),
}

GRUPPI = {"app": (APP, 128, 8), "luoghi-file": (LUOGHI, 128, 9), "simboli": (SIM, 16, 11)}


def svg(w, h, corpo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{corpo}</svg>'


for nome, (icone, lato, colonne) in GRUPPI.items():
    cartella_uscita = QUI / nome
    cartella_uscita.mkdir(exist_ok=True)
    for k, corpo in icone.items():
        (cartella_uscita / f"{k}.svg").write_text(svg(lato, lato, corpo))
    # foglio unico: ogni gruppo ha l'id = nome icona, riquadro trasparente per la dimensione
    passo = lato * 1.5
    righe_n = math.ceil(len(icone) / colonne)
    fondo = "#1D1D1B" if nome == "simboli" else "none"
    corpo = "".join(
        f'<g id="{k}" transform="translate({i % colonne * passo} {i // colonne * passo})">'
        f'<rect width="{lato}" height="{lato}" fill="{fondo}" fill-opacity="0"/>{c}</g>'
        for i, (k, c) in enumerate(icone.items()))
    (QUI / f"foglio-{nome}.svg").write_text(svg(int(colonne * passo), int(righe_n * passo), corpo))
    print(nome, len(icone))
