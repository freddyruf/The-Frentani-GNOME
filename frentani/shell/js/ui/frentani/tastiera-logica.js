// Le righe della tastiera su schermo come in Figma (54:67208), dalle disposizioni di GNOME.
import {_} from './testi.js';

const LARGA = 12;       // passi di 143 px
const LATO = 1.25;

export function disponi(modello, lingua) {
    for (const livello of modello.levels) {
        const tutti = livello.rows.flat();
        const azione = nome => tutti.find(t => t.action === nome);
        const invio = tutti.find(t => t.keyval === '0xff0d');
        const spazio = tutti.find(t => t.strings?.[0] === ' ');
        // Numeri, telefono e terminale hanno altre righe: restano quelle di GNOME.
        if (livello.rows.length !== 4 || !invio || !spazio || !azione('delete') || !azione('languageMenu') ||
            tutti.some(t => t.action === 'modifier'))
            continue;
        const righe = livello.rows.slice(0, 3).map(riga => riga.filter(t => t.strings));
        const segni = livello.rows[3].filter(t => t.strings && t !== spazio);
        while (segni.length && righe[2].length < 9)
            righe[2].push(segni.shift());
        const maiuscole = livello.rows[2].find(t => t.action === 'levelSwitch');
        const larga = Math.max(LARGA, righe[0].length, righe[1].length, righe[2].length + 2 * LATO);
        const centra = (riga, spazioLibero) => {
            // La griglia ha quarti di passo.
            const scarto = Math.floor((spazioLibero - riga.length) * 2) / 4;
            riga.forEach((t, i) => (t.leftOffset = i ? 0 : scarto));
            return scarto;
        };
        centra(righe[0], larga);
        centra(righe[1], larga);
        const libero = larga - 2 * LATO;
        const scarto = centra(righe[2], libero);
        const simboli = livello.rows[3].find(t => t.action === 'levelSwitch');
        livello.rows = [
            righe[0],
            righe[1],
            [
                ...maiuscole ? [{...maiuscole, width: LATO}] : [],
                ...righe[2],
                {...azione('delete'), width: LATO, leftOffset: libero - righe[2].length - scarto},
            ],
            [
                {...simboli, width: LATO},
                {...azione('languageMenu'), iconName: undefined, label: lingua, width: 0.75},
                {...azione('emoji') ?? {action: 'emoji'}, iconName: undefined, label: '☺', width: 0.75},
                {...spazio, width: larga - 6.75 - segni.length * 0.75, leftOffset: 0},
                ...segni.map(t => ({...t, width: 0.75, leftOffset: 0})),
                {keyval: '0xff51', label: '←', width: 0.75},
                {keyval: '0xff53', label: '→', width: 0.75},
                {...invio, iconName: undefined, label: _('Invio'), width: LATO, leftOffset: 0},
                {...azione('hide'), iconName: undefined, label: _('Nascondi'), width: LATO},
            ],
        ];
    }
    return modello;
}
