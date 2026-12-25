import {disponi} from '../shell/js/ui/frentani/tastiera-logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}
const lettere = testo => [...testo].map(l => ({strings: [l]}));
const modello = (prima, terza) => ({levels: [{level: 'default', mode: 'default', rows: [
    [...lettere(prima), {action: 'delete', iconName: 'osk-delete-symbolic', width: 1.5}],
    [{leftOffset: 0.5, strings: ['a', 'à']}, ...lettere('sdfghjkl'), {keyval: '0xff0d', width: 2}],
    [{action: 'levelSwitch', iconName: 'osk-shift-symbolic', level: 'shift'}, ...lettere(terza),
        {action: 'levelSwitch', iconName: 'osk-shift-symbolic', level: 'shift', width: 1.5}],
    [{action: 'levelSwitch', label: '?123', level: 'opt'}, {action: 'emoji'}, {strings: [' '], width: 5},
        {action: 'languageMenu'}, {action: 'hide'}],
]}]});
const larga = riga => riga.reduce((tot, t) => tot + (t.leftOffset ?? 0) + (t.width ?? 1), 0);

const {rows} = disponi(modello('qwertyuiop', 'zxcvbnm,.'), 'it').levels[0];
uguale([rows[0].length, rows[0][0].leftOffset, larga(rows[0])], [10, 1, 11]);
uguale([rows[1].length, rows[1][0].leftOffset, rows[1][0].strings], [9, 1.5, ['a', 'à']]);
uguale([rows[2].length, rows[2][0].iconName, rows[2].at(-1).action, larga(rows[2])],
    [11, 'osk-shift-symbolic', 'delete', 12]);
uguale(rows[3].map(t => t.label ?? t.action ?? t.strings[0]), ['?123', 'it', '☺', ' ', '←', '→', 'Invio', 'Nascondi']);
uguale(larga(rows[3]), 12);

// I segni della riga in fondo non si perdono: riempiono la terza, poi stanno accanto allo spazio.
const segni = modello('1234567890', '*":;!?/');
segni.levels[0].rows[3].splice(2, 0, ...lettere('_&'));
segni.levels[0].rows[3].splice(5, 0, ...lettere(',.'));
const conSegni = disponi(segni, 'it').levels[0].rows;
uguale(conSegni[2].filter(t => t.strings).map(t => t.strings[0]).join(''), '*":;!?/_&');
uguale(conSegni[3].filter(t => t.strings).map(t => t.strings[0]).join(''), ' ,.');
uguale(larga(conSegni[3]), 12);

// Più lettere (cirillico, tedesco): la griglia si allarga e le righe restano piene.
const lungo = disponi(modello('123456789012', '12345678901'), 'ru').levels[0].rows;
uguale([larga(lungo[2]), larga(lungo[3])], [13.5, 13.5]);

// Numeri, telefono e terminale restano come sono.
const numeri = {levels: [{level: 'default', rows: [lettere('123')]}]};
uguale(disponi(JSON.parse(JSON.stringify(numeri)), 'it'), numeri);
