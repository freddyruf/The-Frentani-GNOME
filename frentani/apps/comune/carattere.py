"""Il carattere scelto dall'utente nei fogli delle app, che sono scritti per quello di serie."""
import re

FAMIGLIA, FISSA, PUNTI = 'Inter Variable', 'IBM Plex Mono', 11


def adatta(css, famiglia, fissa, punti):
    """La dimensione del testo di Accessibilità la aggiunge già GTK."""
    def cambia(m):
        if m[2]:
            return f'{round(float(m[2]) * punti / PUNTI, 3):g}pt'
        # Ubuntu Sans sta solo in File: cambia se l'utente ha cambiato carattere.
        nuova = fissa if m[1] == FISSA else m[1] if famiglia == FAMIGLIA else famiglia
        return re.sub(r'["\'\\]', '', nuova)
    return re.sub(rf'(?<=["\'])({FAMIGLIA}|Ubuntu Sans|{FISSA})(?=["\'])|(\d+(?:\.\d+)?)pt\b', cambia, css)
