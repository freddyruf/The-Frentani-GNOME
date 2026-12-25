import {adattaStile, ingrandimento, leggiCarattere} from '../shell/js/ui/frentani/misure.js';

const uguali = (avuto, voluto, cosa) => {
    if (JSON.stringify(avuto) !== JSON.stringify(voluto))
        throw new Error(`${cosa}: ${JSON.stringify(avuto)} invece di ${JSON.stringify(voluto)}`);
};
const grande = {larga: 3840, alta: 2160};

// Il carattere come lo scrivono le Impostazioni e Ritocchi.
uguali(leggiCarattere('Inter Variable 11'), {famiglia: 'Inter Variable', punti: 11}, 'carattere di serie');
uguali(leggiCarattere('Ubuntu Sans Bold 13.5'), {famiglia: 'Ubuntu Sans', punti: 13.5}, 'peso nel nome');
uguali(leggiCarattere('Cantarell'), {famiglia: 'Cantarell', punti: 11}, 'senza dimensione');

// Le misure crescono con la dimensione del carattere e con quella del testo.
uguali(ingrandimento({punti: 11, testo: 1, ...grande}), 1, 'di serie');
uguali(ingrandimento({punti: 11, testo: 1.5, ...grande}), 1.5, 'testo grande');
uguali(ingrandimento({punti: 22, testo: 1, ...grande}), 2, 'carattere grande');
uguali(ingrandimento({punti: 9, testo: 1, ...grande}).toFixed(3), '0.818', 'carattere piccolo');
// Il pannello più largo è 920 e il più alto 490, con 26 di margine: oltre non ci starebbero.
uguali(ingrandimento({punti: 11, testo: 2, larga: 1366, alta: 768}).toFixed(3), '1.457', 'schermo piccolo');
uguali(ingrandimento({punti: 11, testo: 3, larga: 3440, alta: 1006}), 2, 'schermo basso');
uguali(ingrandimento({punti: 11, testo: 1, larga: 1280, alta: 720}), 1, 'schermo piccolo, testo normale');
uguali(ingrandimento({punti: 11, testo: 1, larga: 640, alta: 360}), 0.75, 'mai sotto i tre quarti');

// Il foglio di stile: pixel e punti seguono, i fili sottili e i nomi dei file no.
const stile = ".a { width: 100px; border: 1px solid #000; margin: 0 -8px 2px 2.5px; font: 10pt 'Inter Variable'; }\n" +
    '.b { background-image: url("immagini/x-13px.png"); font-family: "Ubuntu Sans"; } .c { font-family: \'IBM Plex Mono\'; }';
const serie = {quanto: 1, testo: 1, famiglia: 'Inter Variable', fissa: 'IBM Plex Mono', cartella: 'file:///x'};
uguali(adattaStile(stile, serie).includes("width: 100px; border: 1px solid #000; margin: 0 -8px 2px 2.5px; font: 10pt 'Inter Variable'"),
    true, 'di serie non cambia');
uguali(adattaStile(stile, serie).includes('"Ubuntu Sans"'), true, 'di serie la barra resta la sua');
const nuovo = adattaStile(stile, {...serie, quanto: 1.5, testo: 1.25, famiglia: 'Noto "Sans"', fissa: 'Noto Mono'});
for (const pezzo of ['width: 150px', 'border: 1px', 'margin: 0 -12px 2px 4px', "font: 12pt 'Noto Sans'",
    'url("file:///x/immagini/x-13px.png")', ".b", "font-family: 'Noto Sans'", "font-family: 'Noto Mono'"])
    uguali(nuovo.includes(pezzo), true, `${pezzo} in ${nuovo}`);
