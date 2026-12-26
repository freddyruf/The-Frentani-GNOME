import {azioneClic, appDelDock, ruota, trattini, posizioneRilascio, disposizione, indicatoriInVista} from '../shell/js/ui/frentani/logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

uguale(azioneClic({aperta: false, finestre: 0, davanti: false}), 'avvia');
uguale(azioneClic({aperta: true, finestre: 1, davanti: false}), 'porta-davanti');
uguale(azioneClic({aperta: true, finestre: 3, davanti: false}), 'porta-davanti');
uguale(azioneClic({aperta: true, finestre: 1, davanti: true}), 'riduci');
uguale(azioneClic({aperta: true, finestre: 2, davanti: true}), 'mostra-finestre');

// Preferite nell'ordine scelto, poi le aperte non preferite, senza doppioni.
uguale(appDelDock(['a', 'b'], ['c', 'a', 'd']), {preferite: ['a', 'b'], altre: ['c', 'd']});

// Rotella: la finestra successiva o precedente; se l'app non è davanti, la prima.
uguale(ruota(3, -1, 1), 0);
uguale(ruota(3, 0, 1), 1);
uguale(ruota(3, 2, 1), 0);
uguale(ruota(3, 0, -1), 2);
uguale(ruota(0, -1, 1), -1);

// Una finestra: il trattino di Figma. Due o tre: uno piccolo per finestra.
uguale(trattini(0), []);
uguale(trattini(1), [{x: 17.5, larghezza: 21, altezza: 5}]);
uguale(trattini(2), [{x: 13.5, larghezza: 13, altezza: 3}, {x: 29.5, larghezza: 13, altezza: 3}]);
uguale(trattini(5).length, 3);

// Trascinamento: l'indice nuovo conta le altre preferite con il centro a sinistra.
uguale(posizioneRilascio(0, 4, 2), 0);
uguale(posizioneRilascio(200, 4, 0), 2);
uguale(posizioneRilascio(200, 4, -1), 3);
uguale(posizioneRilascio(2000, 4, 1), 3);
uguale(posizioneRilascio(2000, 4, -1), 4);

// Disposizione: in basso, a 56 px, coincide con Figma.
const schermo = {x: 0, y: 0, width: 1920, height: 1080, sotto: 34};
let d = disposizione('BOTTOM', 56, 8, 8, schermo);
uguale(d.contenitore, [621, 964, 679, 116]);
uguale(d.campo, [0, 13, 581, 90]);
uguale(d.blocco, [589, 13, 90, 90]);
uguale(d.icone[1], [90, 17]);
uguale(d.linea, null);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 1), [107.5, 79, 21, 5]);

// Una app non preferita: la linea separa, il campo si allarga.
d = disposizione('BOTTOM', 56, 8, 9, schermo);
uguale(d.campo, [0, 13, 664, 90]);
uguale(d.linea, [573, 28, 1, 34]);
uguale(d.icone[8], [587, 17]);

// A sinistra e a destra: stessa cosa in verticale, i segni verso il bordo.
d = disposizione('LEFT', 56, 8, 8, schermo);
uguale(d.contenitore, [0, 218, 116, 679]);
uguale(d.campo, [13, 0, 90, 581]);
uguale(d.blocco, [13, 589, 90, 90]);
uguale(d.icone[1], [17, 90]);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 0), [6, 38.5, 5, 21]);
d = disposizione('RIGHT', 56, 8, 8, schermo);
uguale(d.contenitore, [1804, 218, 116, 679]);
uguale(d.campo, [13, 0, 90, 581]);
uguale(d.icone[0], [17, 21]);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 0), [79, 38.5, 5, 21]);

// Grandezza scelta in Impostazioni.
uguale(disposizione('BOTTOM', 48, 8, 8, schermo).campo, [0, 13, 517, 82]);

// Modalità pannello: il campo arriva ai bordi, le icone restano grandi uguali.
d = disposizione('BOTTOM', 56, 8, 8, schermo, true);
uguale(d.contenitore, [13, 964, 1894, 116]);
uguale(d.campo, [0, 13, 1796, 90]);
uguale(d.blocco, [1804, 13, 90, 90]);
uguale(d.icone[1], [90, 17]);
d = disposizione('LEFT', 56, 8, 8, schermo, true);
uguale(d.contenitore, [0, 47, 116, 1020]);

// La Libreria ha un riquadro suo fra il campo e Mostra applicazioni, e il gruppo resta al centro.
d = disposizione('BOTTOM', 56, 8, 8, schermo, false, 0, true);
uguale(d.campo, [0, 13, 581, 90]);
uguale(d.libreria, [589, 13, 90, 90]);
uguale(d.blocco, [687, 13, 90, 90]);
uguale(Math.abs(d.contenitore[0] + d.contenitore[2] / 2 - schermo.width / 2) <= 1, true);
uguale(d.icone[0], [21, 17]);
d = disposizione('LEFT', 56, 8, 8, schermo, false, 0, true);
uguale([d.campo, d.libreria, d.blocco], [[13, 0, 90, 581], [13, 589, 90, 90], [13, 687, 90, 90]]);
d = disposizione('BOTTOM', 56, 8, 8, schermo, true, 0, true);
uguale([d.campo[2], d.libreria[0], d.blocco[0]], [1698, 1706, 1804]);
uguale(disposizione('BOTTOM', 56, 8, 8, schermo).libreria, null);

// Le icone stanno al centro del campo, a ogni grandezza e su ogni lato.
for (const lato of ['BOTTOM', 'LEFT', 'RIGHT']) {
    for (const icona of [34, 48, 56, 64, 89]) {
        d = disposizione(lato, icona, 8, 8, schermo);
        const verso = lato === 'BOTTOM' ? 1 : 0;
        uguale(d.icone[0][verso] * 2 + icona, d.campo[2 + verso]);
    }
}

// Indicatori delle app: sei in vista, chi chiede attenzione resta sempre.
const otto = Array.from({length: 8}, () => ({}));
uguale(indicatoriInVista(otto.slice(0, 6)), Array(6).fill(true));
uguale(indicatoriInVista(otto), [true, true, true, true, true, true, false, false]);
otto[7] = {attenzione: true};
uguale(indicatoriInVista(otto), [true, true, true, true, true, false, false, true]);
otto[6] = {scelto: true};
uguale(indicatoriInVista(otto), [true, true, true, true, false, false, true, true]);

// Troppe app: il campo si ferma ai bordi e le icone scorrono, senza uscire dallo schermo.
d = disposizione('BOTTOM', 56, 8, 40, schermo);
uguale(d.contenitore, [13, 964, 1894, 116]);
uguale(d.campo, [0, 13, 1796, 90]);
uguale(d.scorre, 21 + 39 * 69 + 14 + 56 + 21 - 1796);
uguale(d.icone[0], [21, 17]);
d = disposizione('BOTTOM', 56, 8, 40, schermo, false, 100);
uguale(d.icone[0], [-79, 17]);
uguale(disposizione('BOTTOM', 56, 8, 8, schermo).scorre, 0);
