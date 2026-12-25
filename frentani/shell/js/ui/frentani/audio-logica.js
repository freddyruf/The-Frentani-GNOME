// Calcoli del Centro audio, senza disegno: si provano da soli.
import {_} from './testi.js';


const tra = (v, min, max) => Math.min(max, Math.max(min, v));

// La scala delle manopole va da -135° (0) a +135° (10).
export const angoloManopola = posizione => -135 + 270 * tra(posizione, 0, 1);

// Con il volume oltre il 100% la corsa arriva a 150% e il 100% cade sull'8.
export function corsa(valore, amplificato) {
    if (!amplificato)
        return tra(valore, 0, 1);
    return valore <= 1 ? tra(valore, 0, 1) * 0.8 : 0.8 + (Math.min(valore, 1.5) - 1) * 0.4;
}

export function valoreDaCorsa(posizione, amplificato) {
    const p = tra(posizione, 0, 1);
    if (!amplificato)
        return p;
    return p <= 0.8 ? p / 0.8 : 1 + (p - 0.8) / 0.4;
}

// Il cavo che pende per il suo peso: i due capi escono verso il basso.
export function curvaCavo([x1, y1], [x2, y2]) {
    const basso = Math.max(y1, y2) + tra(Math.round(0.2 * Math.hypot(x2 - x1, y2 - y1)), 24, 40);
    const pancia = Math.max(0, 70 - Math.abs(x2 - x1));
    return [[x1, y1], [x1 - pancia, basso], [x2, basso], [x2, y2]];
}

// Simbolo e nome breve di un dispositivo, da porta, icona e descrizione.
export function tipoDispositivo({porta, icona, descrizione, origine}) {
    const tutto = `${porta ?? ''} ${icona ?? ''} ${descrizione ?? ''}`.toLowerCase();
    const ha = testo => tutto.includes(testo);
    if (ha('bluetooth') || ha('bluez'))
        return ['bluetooth-active', descrizione];
    if (ha('webcam') || ha('camera'))
        return ['camera-web', _('Webcam')];
    if (ha('hdmi') || ha('displayport'))
        return ['video-display', ha('hdmi') ? 'HDMI' : _('DisplayPort')];
    const ingresso = ha('input') || ha('mic');
    // Le prese della scheda madre si distinguono per dove stanno.
    if (ha('front-mic') || ha('rear-mic'))
        return ['audio-input-microphone', ha('front-mic') ? _('Mic anteriore') : _('Mic posteriore')];
    // Il modello senza le parole che hanno tutti: "X100 Wireless Gaming Headset" → "X100".
    const modello = origine && !ha('internal') && (origine
        .replace(/\b(wireless|gaming|headset|headphones?|audio|controller|microphone|device)\b/gi, '')
        .replace(/\s+/g, ' ').trim() || origine) + (ha('iec958') ? _(' digitale') : '');
    if (ha('headphone'))
        return ['audio-headphones', _('Cuffie')];
    if (ingresso && ha('linein'))
        return ['audio-jack', _('Analogico')];
    if (ha('headset'))
        return ['audio-headset', modello || _('Cuffie con microfono')];
    if (ha('mic'))
        return ['audio-input-microphone', modello || (ha('usb') ? _('Mic USB') : _('Microfono'))];
    if (ha('speaker'))
        return ['audio-speakers', _('Casse')];
    if (ha('usb'))
        return ['media-removable', 'USB'];
    if (ha('line'))
        return ['audio-jack', _('Linea')];
    return [ingresso ? 'audio-input-microphone' : 'audio-speakers', descrizione];
}

// Bilanciamento da -1 (tutto a sinistra) a 1 (tutto a destra).
export function volumiBilanciati(volume, bilanciamento) {
    const arrotonda = v => Math.round(v * 1000) / 1000;
    return [arrotonda(volume * Math.min(1, 1 - bilanciamento)),
        arrotonda(volume * Math.min(1, 1 + bilanciamento))];
}

// Da `pactl get-sink-volume`: la libreria audio della Shell non lo espone.
export function leggiBilanciamento(testo) {
    const trovato = /balance (-?\d+[.,]\d+)/.exec(testo);
    return trovato ? Number(trovato[1].replace(',', '.')) : 0;
}

export const PRESET = {
    neutro: {nome: 'NEUTRO', segmenti: [5, 5, 5, 5, 5, 5], testo: _('Suono senza correzioni')},
    rock: {nome: 'ROCK', segmenti: [9, 8, 4, 4, 7, 9], testo: _('Bassi e alti in evidenza')},
    ambient: {nome: 'AMBIENT', segmenti: [6, 5, 5, 6, 8, 9], testo: _('Bassi morbidi, alti ariosi')},
};

const FREQUENZE = [60, 150, 400, 1000, 4000, 12000];
export const NODO_MIXER = 'frentani.mixer';

// 5 segmenti = 0 dB, ogni segmento 1,5 dB.
export const guadagni = preset => PRESET[preset].segmenti.map(s => (s - 5) * 1.5);

// Il volume generale scende di quanto è alto il guadagno maggiore.
const attenuazione = preset =>
    Math.round(10 ** (-Math.max(0, ...guadagni(preset)) / 20) * 1000) / 1000;

// Il filtro muore con chi lo avvia: altrimenti resta acceso sull'audio dopo la chiusura.
export const LEGATO = ['setpriv', '--pdeathsig', 'TERM', '--'];

export function confFiltro(preset) {
    const bande = guadagni(preset).map((guadagno, i) => {
        const tipo = i === 0 ? 'bq_lowshelf' : i === 5 ? 'bq_highshelf' : 'bq_peaking';
        return `{ type = builtin name = b${i + 1} label = ${tipo} ` +
            `control = { "Freq" = ${FREQUENZE[i]} "Q" = 1.0 "Gain" = ${guadagno} } }`;
    });
    const catena = [1, 2, 3, 4, 5, 6].map(i => `{ output = "${i === 1 ? 'pre' : `b${i - 1}`}:Out" input = "b${i}:In" }`);
    return `context.properties = { log.level = 2 }
context.spa-libs = { audio.convert.* = audioconvert/libspa-audioconvert support.* = support/libspa-support }
context.modules = [
  { name = libpipewire-module-rt args = { } flags = [ ifexists nofail ] }
  { name = libpipewire-module-protocol-native }
  { name = libpipewire-module-client-node }
  { name = libpipewire-module-adapter }
  { name = libpipewire-module-filter-chain
    args = {
      node.description = "Mixer Frentani"
      filter.graph = {
        nodes = [
          { type = builtin name = pre label = linear control = { "Mult" = ${attenuazione(preset)} "Add" = 0.0 } }
          ${bande.join('\n          ')}
        ]
        links = [ ${catena.join(' ')} ]
        inputs = [ "pre:In" ]
        outputs = [ "b6:Out" ]
      }
      audio.channels = 2
      audio.position = [ FL FR ]
      capture.props = { node.name = "${NODO_MIXER}" media.class = Audio/Sink filter.smart = true filter.smart.name = "${NODO_MIXER}" }
      playback.props = { node.name = "${NODO_MIXER}.uscita" node.passive = true }
    }
  }
]
`;
}

// I nuovi valori, da mandare al nodo mentre suona (pw-cli set-param ... Props).
export function parametri(preset) {
    const valori = guadagni(preset).map((g, i) => `"b${i + 1}:Gain" ${g.toFixed(2)}`);
    return `{ params = [ "pre:Mult" ${attenuazione(preset).toFixed(3)} ${valori.join(' ')} ] }`;
}
