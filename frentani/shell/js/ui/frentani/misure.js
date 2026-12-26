// Misure della schermata Figma 30:406 e di Specifiche/04-shell.md.

// Strati sotto la barra: y e altezza in pixel, colori [posizione, r, g, b, a].
// La fessura sotto il legno, tutta sulla scrivania: il buio, il filo di luce e l'ombra che sfuma.
export const GIUNZIONE = {
    y: 34,
    altezza: 11.5,
    strati: [
        {y: 34, altezza: 4, colori: [[0, 23, 6, 3, 1], [1, 23, 6, 3, 1]]},
        {y: 38, altezza: 1.5, colori: [[0, 255, 209, 178, 0.95], [0.5, 255, 173, 122, 0.7], [1, 255, 140, 77, 0.35]]},
        {y: 39.5, altezza: 6, colori: [[0, 15, 5, 3, 0.18], [1, 15, 5, 3, 0]]},
    ],
};

export const BARRA_LIBERA = 34;

// Il carattere di serie: su questo sono state prese le misure del disegno.
export const CARATTERE = {famiglia: 'Inter Variable', fissa: 'IBM Plex Mono', punti: 11};
// Il pannello più largo, il più alto e il margine che gli resta attorno.
const LARGO = 920, ALTO = 490, MARGINE = 26;

const PESI = /(,| (Thin|Extra-?Light|Ultra-?Light|Light|Book|Regular|Normal|Medium|Semi-?Bold|Demi-?Bold|Bold|Extra-?Bold|Ultra-?Bold|Black|Heavy|Italic|Oblique|Roman|Condensed))+$/i;

// "Ubuntu Sans Bold 13" → famiglia e punti.
export function leggiCarattere(nome) {
    const [, resto, punti] = nome.trim().match(/^(.*?)(?:\s+(\d+(?:\.\d+)?))?$/);
    return {famiglia: resto.replace(PESI, ''), punti: Number(punti) || CARATTERE.punti};
}

// Di quanto cresce il disegno con il carattere e la dimensione del testo scelti
// dall'utente, finché i pannelli stanno nello schermo.
export function ingrandimento({punti, testo, larga, alta}) {
    const voluto = punti / CARATTERE.punti * testo;
    return Math.max(0.75, Math.min(voluto, (larga - MARGINE) / LARGO, (alta - MARGINE) / ALTO));
}

// Il foglio di stile a quelle misure. I pt crescono già con la dimensione del testo.
export function adattaStile(css, {quanto, testo, famiglia, fissa, cartella}) {
    const pulita = nome => `'${nome.replace(/['"\\]/g, '')}'`;
    return css.replace(/url\("([^"]+)"\)|(['"])(Inter Variable|Ubuntu Sans|IBM Plex Mono)\2|(\d+(?:\.\d+)?)(px|pt)\b/g,
        (tutto, file, _v, nome, numero, unita) => {
            if (file)
                return `url("${cartella}/${file}")`;
            if (nome === CARATTERE.fissa)
                return pulita(fissa);
            if (nome)
                return famiglia === CARATTERE.famiglia ? tutto : pulita(famiglia);
            if (unita === 'pt')
                return `${+(numero * quanto / testo).toFixed(3)}pt`;
            // I fili sottili restano tali.
            return numero <= 2 || quanto === 1 ? tutto : `${Math.max(1, Math.round(numero * quanto))}px`;
        });
}
