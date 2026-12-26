// Decisioni del dock, senza grafica: si provano con `gjs -m`.

export function azioneClic({aperta, finestre, davanti}) {
    if (!aperta)
        return 'avvia';
    if (!davanti)
        return 'porta-davanti';
    return finestre > 1 ? 'mostra-finestre' : 'riduci';
}

export function appDelDock(preferite, aperte) {
    return {preferite, altre: aperte.filter(app => !preferite.includes(app))};
}

export function ruota(finestre, davanti, verso) {
    if (!finestre)
        return -1;
    return davanti < 0 ? 0 : (davanti + verso + finestre) % finestre;
}

// Posizioni dei segni sotto un'icona larga 56.
export function trattini(finestre) {
    const n = Math.min(finestre, 3);
    const [larghezza, altezza] = n === 1 ? [21, 5] : [13, 3];
    const inizio = (56 - (n * larghezza + (n - 1) * 3)) / 2;
    return Array.from({length: n}, (_, i) =>
        ({x: inizio + i * (larghezza + 3), larghezza, altezza}));
}

// Posto in cui va un'icona lasciata a x lungo il campo; da è il posto attuale,
// -1 se non è preferita.
export function posizioneRilascio(x, preferite, da, icona = 56) {
    let posto = 0;
    for (let i = 0; i < preferite; i++) {
        if (i !== da && 21 + i * (icona + 13) + icona / 2 < x)
            posto++;
    }
    return posto;
}

// La Libreria non sta nel campo: ha un riquadro suo, come Mostra applicazioni.
export const LIBRERIA = 'org.frentani.Libreria.desktop';

// Rettangoli del dock ([x, y, larghezza, altezza]). "lungo" è il verso in cui
// si allineano le icone, "spesso" quello dal bordo dello schermo.
// "pannello": il campo si allunga fino ai bordi dello schermo. "scarto": di quanto sono
// scorse le icone quando non ci stanno tutte ("scorre" dice fin dove si può).
// "libreria": fra il campo e Mostra applicazioni c'è il suo riquadro; il gruppo resta al centro.
export function disposizione(posizione, icona, preferite, voci, schermo, pannello = false, scarto = 0, libreria = false) {
    const lato = posizione !== 'BOTTOM';
    // Intorno alle icone lo spazio è uguale: 17 px dai due bordi del campo.
    const rientro = 17;
    const spesso = icona + 2 * rientro;
    const bordo = 13;
    const riservato = spesso + 2 * bordo;
    const passo = icona + 13;
    const stacco = 8;    // fra il campo, la Libreria e Mostra applicazioni
    const dove = (lungo, traverso, l, a) =>
        lato ? [traverso, lungo, a, l] : [lungo, traverso, l, a];

    const conLinea = preferite > 0 && voci > preferite;
    const inizio = i => 21 - scarto + i * passo + (conLinea && i >= preferite ? 14 : 0);
    const contenuto = voci ? inizio(voci - 1) + scarto + icona + 21 : 42;
    const libero = lato ? schermo.height - schermo.sotto : schermo.width;
    const accanto = libreria ? spesso + stacco : 0;
    const massimo = libero - 26 - stacco - spesso - accanto;
    const campo = pannello ? massimo : Math.min(contenuto, massimo);
    const tutto = campo + accanto + stacco + spesso;

    let contenitore;
    if (lato) {
        const x = posizione === 'LEFT' ? schermo.x : schermo.x + schermo.width - riservato;
        const y = schermo.y + schermo.sotto +
            Math.round((schermo.height - schermo.sotto - tutto) / 2);
        contenitore = [x, y, riservato, tutto];
    } else {
        contenitore = [schermo.x + Math.round((schermo.width - tutto) / 2),
            schermo.y + schermo.height - riservato, tutto, riservato];
    }

    const icone = Array.from({length: voci}, (_, i) => {
        const [x, y] = dove(inizio(i), rientro, icona, icona);
        return [x, y];
    });
    return {
        lato,
        scorre: Math.max(0, contenuto - campo),
        contenitore,
        libreria: libreria ? dove(campo + stacco, bordo, spesso, spesso) : null,
        campo: dove(0, bordo, campo, spesso),
        blocco: dove(campo + accanto + stacco, bordo, spesso, spesso),
        icone,
        linea: conLinea
            ? dove(inizio(preferite) - 14, (spesso - 34) / 2, 1, 34) : null,
        segno: ({x, larghezza, altezza}, i) => {
            // I segni stanno a metà dello spazio verso il bordo dello schermo.
            const traverso = (rientro - altezza) / 2 + (posizione === 'LEFT' ? 0 : rientro + icona);
            return dove(inizio(i) + x * icona / 56, traverso, larghezza, altezza);
        },
    };
}

// Quali indicatori delle app restano nella barra: chi chiede attenzione, chi è stato
// scelto dal menu «…», poi in ordine di arrivo.
export function indicatoriInVista(indicatori, quanti = 6) {
    if (indicatori.length <= quanti)
        return indicatori.map(() => true);
    const peso = i => indicatori[i].attenzione ? 0 : indicatori[i].scelto ? 1 : 2;
    const primi = new Set(indicatori.map((_, i) => i).sort((a, b) => peso(a) - peso(b) || a - b).slice(0, quanti));
    return indicatori.map((_, i) => primi.has(i));
}
