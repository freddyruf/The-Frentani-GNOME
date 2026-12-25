import {quando, differenzaOre, segnoMeteo, descrizioneMeteo, riassunto, orarioEvento, titoloGiorno, datiFonte, datiEvento} from '../shell/js/ui/frentani/notifiche-logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

// Tempi degli avvisi (Specifiche 07): adesso, minuti, un'ora, poi ora, ieri, data.
const adesso = new Date(2026, 11, 23, 12, 40);
const ora = d => `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
const fa = minuti => quando(new Date(adesso - minuti * 60000), adesso, ora);
uguale([0, 0.9, 8, 59.5, 60, 119, 120].map(fa),
    ['adesso', 'adesso', '8 min fa', '59 min fa', '1 ora fa', '1 ora fa', '10:40']);
uguale(quando(new Date(2026, 11, 22, 23, 59), adesso, ora), 'ieri');
uguale(quando(new Date(2026, 11, 3, 9, 0), adesso, ora), '3 dic');
uguale(quando(new Date(2025, 11, 3, 9, 0), adesso, ora), '3 dic 2025');
// Passata la mezzanotte "1 ora fa" resta vero: conta il tempo, non il giorno.
uguale(quando(new Date(2026, 11, 22, 23, 30), new Date(2026, 11, 23, 0, 40), ora), '1 ora fa');
// Orologio spostato indietro: mai tempi negativi.
uguale(fa(-30), 'adesso');

uguale([-60, 480, 0, 330, -210].map(differenzaOre), ['−1 h', '+8 h', 'stessa ora', '+5:30 h', '−3:30 h']);

uguale(['weather-clear', 'weather-clear-night', 'weather-few-clouds', 'weather-few-clouds-night', 'weather-overcast',
    'weather-showers', 'weather-showers-scattered', 'weather-storm', 'weather-snow', 'weather-fog', 'weather-windy',
    'weather-severe-alert', 'mai-visto', null].map(segnoMeteo),
['sole', 'luna', 'poco-nuvoloso', 'poco-nuvoloso-notte', 'nuvole', 'pioggia', 'pioggia', 'temporale', 'neve',
    'nebbia', 'vento', 'temporale', 'nuvole', 'nuvole']);
uguale(descrizioneMeteo('poco-nuvoloso-notte'), 'Parzialmente nuvoloso');

// Massima e minima dalle previsioni di oggi, cinque ore distanti almeno due ore.
const t = h => new Date(2026, 11, 23, h).getTime() / 1000;
const previsioni = [12, 13, 14, 15, 16, 17, 18, 19, 21, 23].map(h => ({istante: t(h), gradi: h === 14 ? 9.4 : 20 - h, icona: 'weather-clear'}));
const r = riassunto({gradi: 6.6, icona: 'weather-few-clouds'}, previsioni, adesso);
uguale([r.gradi, r.massima, r.minima, r.segno], [7, 9, -3, 'poco-nuvoloso']);
uguale(r.prossime.map(p => new Date(p.istante * 1000).getHours()), [13, 15, 17, 19, 21]);
uguale(riassunto({gradi: -0.4, icona: null}, [], adesso).gradi, 0);

// Eventi: orari del giorno mostrato.
const inizio = new Date(2026, 11, 23), fine = new Date(2026, 11, 24);
const ev = (a, b) => orarioEvento({date: a, end: b}, inizio, fine, ora);
uguale(ev(new Date(2026, 11, 23, 15), new Date(2026, 11, 23, 16)), '15:00 – 16:00');
uguale(ev(inizio, fine), 'Tutto il giorno');
uguale(ev(new Date(2026, 11, 20), new Date(2026, 11, 28)), 'Tutto il giorno');
uguale(ev(new Date(2026, 11, 23, 15), new Date(2026, 11, 23, 15)), '15:00');
uguale(ev(new Date(2026, 11, 22, 22), new Date(2026, 11, 23, 1)), 'fino alle 1:00');
uguale(ev(new Date(2026, 11, 23, 21), new Date(2026, 11, 24, 1)), '21:00 – 1:00');

uguale(titoloGiorno(adesso, adesso), 'OGGI');
uguale(titoloGiorno(new Date(2026, 11, 24), adesso), '24 DICEMBRE');
uguale(titoloGiorno(new Date(2027, 0, 6), adesso), '6 GENNAIO 2027');

// Calendario e colore dalla fonte di Evolution; testo sbagliato: niente errori.
uguale(datiFonte('[Data Source]\nDisplayName=Work\nDisplayName[it]=Lavoro\n\n[Calendar]\nColor=#62a0ea\n'),
    {nome: 'Lavoro', colore: '#62a0ea'});
uguale(datiFonte('[Data Source]\nDisplayName=X\n[Calendar]\nColor=red; background: url(x)\n'), {nome: 'X', colore: null});
uguale(datiFonte('niente'), {nome: null, colore: null});
uguale(datiEvento('BEGIN:VEVENT\r\nSUMMARY:a\r\nLOCATION:Studio\\, sala\r\n  grande\r\nBEGIN:VALARM\r\nTRIGGER:-PT10M\r\nEND:VALARM\r\nEND:VEVENT\r\n'),
    {luogo: 'Studio, sala grande', promemoria: '10 minuti prima'});
uguale(datiEvento('BEGIN:VEVENT\nBEGIN:VALARM\nTRIGGER;RELATED=START:-P1D\nEND:VALARM\nEND:VEVENT'), {luogo: null, promemoria: '1 giorno prima'});
uguale(datiEvento('TRIGGER:PT0S'), {luogo: null, promemoria: "All'inizio"});
uguale(datiEvento(''), {luogo: null, promemoria: null});
