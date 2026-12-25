import {angoloManopola, corsa, valoreDaCorsa, curvaCavo, tipoDispositivo, volumiBilanciati, leggiBilanciamento,
    PRESET, guadagni, confFiltro} from '../shell/js/ui/frentani/audio-logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

uguale(Math.round(angoloManopola(0)), -135);
uguale(Math.round(angoloManopola(0.6)), 27);
uguale(Math.round(angoloManopola(1)), 135);

// Con "oltre il 100%" il 100% cade a 8 sulla scala.
uguale(corsa(1, false), 1);
uguale(corsa(1, true), 0.8);
uguale(corsa(1.5, true), 1);
uguale(valoreDaCorsa(0.8, true), 1);
uguale(valoreDaCorsa(1, true), 1.5);
uguale(valoreDaCorsa(1.4, false), 1);
uguale(valoreDaCorsa(-0.2, false), 0);

// I punti di controllo scendono di 0,35 per la distanza, tra 34 e 89.
// Il cavo pende sotto il più basso dei due capi, di quanto sono lontani.
let [, c1, c2] = curvaCavo([0, 0], [120, 160]);
uguale([c1, c2], [[0, 200], [120, 200]]);
[, c1] = curvaCavo([0, 0], [10, 0]);
uguale(c1, [-60, 24]);
// Capi uno sopra l'altro: la pancia va di lato, il cavo non scende dritto sulla presa.
[, c1, c2] = curvaCavo([257, 149], [257, 261]);
uguale([c1[0], c2[0]], [187, 257]);
[, c1] = curvaCavo([0, 0], [900, 0]);
uguale(c1, [0, 40]);

const t = (porta, icona, descrizione) =>
    tipoDispositivo({porta, icona, descrizione});
uguale(t('analog-output-speaker', 'audio-card', 'Speaker'), ['audio-speakers', 'Casse']);
uguale(t('analog-output-headphones', 'audio-card', 'Headphones'), ['audio-headphones', 'Cuffie']);
uguale(t('hdmi-output-0', 'audio-card', 'HDMI'), ['video-display', 'HDMI']);
uguale(t('headset-output', 'audio-headset-bluetooth', 'WH-1000'), ['bluetooth-active', 'WH-1000']);
uguale(t('analog-input-internal-mic', 'audio-card', 'Internal Mic'), ['audio-input-microphone', 'Microfono']);
uguale(t('analog-input-linein', 'audio-card', 'Line In'), ['audio-jack', 'Analogico']);
uguale(t(null, 'camera-web', 'HD Webcam'), ['camera-web', 'Webcam']);
uguale(t('analog-input-mic', 'audio-card-usb', 'USB Mic'), ['audio-input-microphone', 'Mic USB']);

// Una presa dal nome generico prende il modello dell'apparecchio.
const g = (porta, icona, descrizione, origine = 'X100 Wireless Gaming Headset') =>
    tipoDispositivo({porta, icona, descrizione, origine});
uguale(g('analog-input-mic', 'audio-input-microphone', 'Microfono'), ['audio-input-microphone', 'X100']);
uguale(g('analog-output', 'audio-headset-analog-usb', 'Uscita analogica'), ['audio-headset', 'X100']);
uguale(g('iec958-stereo-output', 'audio-headset-analog-usb', 'Uscita digitale'), ['audio-headset', 'X100 digitale']);
const scheda = 'Chipset HD Audio Controller';
uguale(g('analog-input-front-mic', 'audio-input-microphone', 'Microfono anteriore', scheda),
    ['audio-input-microphone', 'Mic anteriore']);
uguale(g('analog-input-rear-mic', 'audio-input-microphone', 'Microfono posteriore', scheda),
    ['audio-input-microphone', 'Mic posteriore']);
uguale(g('analog-input-internal-mic', 'audio-card', 'Internal Mic', scheda),
    ['audio-input-microphone', 'Microfono']);

uguale(volumiBilanciati(0.6, 0), [0.6, 0.6]);
uguale(volumiBilanciati(0.6, 0.5), [0.3, 0.6]);
uguale(volumiBilanciati(0.6, -1), [0.6, 0]);
uguale(leggiBilanciamento('Volume: front-left: 65536 / 100%\n        balance -0.50\n'), -0.5);
uguale(leggiBilanciamento('balance 0,25'), 0.25);
uguale(leggiBilanciamento(''), 0);

uguale(PRESET.rock.segmenti, [9, 8, 4, 4, 7, 9]);
uguale(guadagni('neutro'), [0, 0, 0, 0, 0, 0]);
uguale(guadagni('rock'), [6, 4.5, -1.5, -1.5, 3, 6]);
uguale(guadagni('ambient'), [1.5, 0, 0, 1.5, 4.5, 6]);
const conf = confFiltro('rock');
uguale(conf.includes('filter.smart = true'), true);
uguale(conf.includes('bq_lowshelf'), true);
// Il volume generale scende di quanto è alto il guadagno maggiore (6 dB).
uguale(conf.includes('"Mult" = 0.501'), true);
