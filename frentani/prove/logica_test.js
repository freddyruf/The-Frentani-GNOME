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
uguale(d.contenitore, [615, 964, 691, 116]);
uguale(d.campo, [0, 14, 581, 89]);
uguale(d.blocco, [602, 14, 89, 89]);
uguale(d.icone[1], [90, 13]);
uguale(d.linea, null);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 1), [107.5, 76, 21, 5]);

// Una app non preferita: la linea separa, il campo si allarga.
d = disposizione('BOTTOM', 56, 8, 9, schermo);
uguale(d.campo, [0, 14, 664, 89]);
uguale(d.linea, [573, 27.5, 1, 34]);
uguale(d.icone[8], [587, 13]);

// A sinistra e a destra: stessa cosa in verticale, i segni verso il bordo.
d = disposizione('LEFT', 56, 8, 8, schermo);
uguale(d.contenitore, [0, 212, 116, 691]);
uguale(d.campo, [13, 0, 89, 581]);
uguale(d.blocco, [13, 602, 89, 89]);
uguale(d.icone[1], [20, 90]);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 0), [8, 38.5, 5, 21]);
d = disposizione('RIGHT', 56, 8, 8, schermo);
uguale(d.contenitore, [1804, 212, 116, 691]);
uguale(d.campo, [14, 0, 89, 581]);
uguale(d.icone[0], [13, 21]);
uguale(d.segno({x: 17.5, larghezza: 21, altezza: 5}, 0), [76, 38.5, 5, 21]);

// Grandezza scelta in Impostazioni.
uguale(disposizione('BOTTOM', 48, 8, 8, schermo).campo, [0, 14, 517, 81]);

// Modalità pannello: il campo arriva ai bordi, le icone restano grandi uguali.
d = disposizione('BOTTOM', 56, 8, 8, schermo, true);
uguale(d.contenitore, [13, 964, 1894, 116]);
uguale(d.campo, [0, 14, 1784, 89]);
uguale(d.blocco, [1805, 14, 89, 89]);
uguale(d.icone[1], [90, 13]);
d = disposizione('LEFT', 56, 8, 8, schermo, true);
uguale(d.contenitore, [0, 47, 116, 1020]);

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
uguale(d.campo, [0, 14, 1784, 89]);
uguale(d.scorre, 21 + 39 * 69 + 14 + 56 + 21 - 1784);
uguale(d.icone[0], [21, 13]);
d = disposizione('BOTTOM', 56, 8, 40, schermo, false, 100);
uguale(d.icone[0], [-79, 13]);
uguale(disposizione('BOTTOM', 56, 8, 8, schermo).scorre, 0);
