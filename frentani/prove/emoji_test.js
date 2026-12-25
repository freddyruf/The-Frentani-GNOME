import {cerca, conTono, recenti} from '../shell/js/ui/frentani/emoji-logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

const mano = ['👋', 'mano che saluta', 'ciao saluto', ['👋🏻', '👋🏼', '👋🏽', '👋🏾', '👋🏿']];
const occhi = ['😍', 'faccina con gli occhi a cuore', 'amore', []];
const bacio = ['😘', 'faccina che manda un bacio', 'cuore bacio', []];
const cuore = ['❤️', 'cuore rosso', 'amore', []];
const regalo = ['💝', 'cuore con fiocco', 'amore', []];
const citta = ['🏙️', 'città', 'panorama', []];
const dati = {Faccine: [bacio, occhi, regalo], Persone: [mano], Simboli: [cuore, citta]};

// A parità, i primi di ogni categoria (quelli di Figma). Prima chi comincia con la parola cercata, poi chi l'ha nel nome, poi nelle parole.
uguale(cerca(dati, 'cuore').map(v => v[0]), ['❤️', '💝', '😍', '😘']);
uguale(cerca(dati, 'Citta').map(v => v[0]), ['🏙️']);
uguale(cerca(dati, 'occhi amo').map(v => v[0]), ['😍']);
uguale(cerca(dati, 'xyzzy'), []);
uguale(cerca(dati, '  '), []);

uguale(conTono(mano, 0), '👋');
uguale(conTono(mano, 3), '👋🏽');
uguale(conTono(cuore, 3), '❤️');

uguale(recenti(['a', 'b', 'c'], 'b'), ['b', 'a', 'c']);
uguale(recenti(Array.from({length: 35}, (_, i) => `${i}`), 'x').length, 35);
