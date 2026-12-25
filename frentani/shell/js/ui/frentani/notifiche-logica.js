// Conti del centro notifiche: tempi, eventi, meteo. Senza Shell, si prova con gjs.
import {_, formato} from './testi.js';

const MESI = [_('gennaio'), _('febbraio'), _('marzo'), _('aprile'), _('maggio'), _('giugno'),
    _('luglio'), _('agosto'), _('settembre'), _('ottobre'), _('novembre'), _('dicembre')];
const MINUTO = 60000;

const stessoGiorno = (a, b) => a.toDateString() === b.toDateString();

// "adesso", "8 min fa", "1 ora fa", poi ora, "ieri", data. ora(Date) segue il formato scelto.
export function quando(allora, adesso, ora) {
    const minuti = Math.floor((adesso - allora) / MINUTO);
    if (minuti < 1)
        return _('adesso');
    if (minuti < 60)
        return formato(_('{} min fa'), minuti);
    if (minuti < 120)
        return _('1 ora fa');
    if (stessoGiorno(allora, adesso))
        return ora(allora);
    const ieri = new Date(adesso.getFullYear(), adesso.getMonth(), adesso.getDate() - 1);
    if (stessoGiorno(allora, ieri))
        return 'ieri';
    const giorno = `${allora.getDate()} ${MESI[allora.getMonth()].slice(0, 3)}`;
    return allora.getFullYear() === adesso.getFullYear() ? giorno : `${giorno} ${allora.getFullYear()}`;
}

export function differenzaOre(minuti) {
    if (minuti === 0)
        return _('stessa ora');
    const [ore, resto] = [Math.floor(Math.abs(minuti) / 60), Math.abs(minuti) % 60];
    return `${minuti > 0 ? '+' : '−'}${ore}${resto ? `:${String(resto).padStart(2, '0')}` : ''} h`;
}

// Nome dell'icona di libgweather → segno piatto nostro (segni/*.svg).
export function segnoMeteo(icona) {
    const notte = icona?.includes('-night');
    const nome = (icona ?? '').replace(/^weather-/, '').replace(/-night.*$/, '');
    switch (nome) {
    case 'clear':
        return notte ? 'luna' : 'sole';
    case 'few-clouds':
        return notte ? 'poco-nuvoloso-notte' : 'poco-nuvoloso';
    case 'showers':
    case 'showers-scattered':
    case 'freezing-rain':
        return 'pioggia';
    case 'storm':
    case 'severe-alert':
        return 'temporale';
    case 'snow':
        return 'neve';
    case 'fog':
        return 'nebbia';
    case 'windy':
    case 'tornado':
        return 'vento';
    default:
        return 'nuvole';
    }
}

export const descrizioneMeteo = segno => ({
    sole: _('Sereno'), luna: _('Sereno'), nuvole: _('Coperto'), pioggia: _('Pioggia'), temporale: _('Temporale'),
    neve: _('Neve'), nebbia: _('Nebbia'), vento: _('Vento'),
}[segno] ?? _('Parzialmente nuvoloso'));

// || 0 toglie lo zero negativo.
const intero = gradi => Math.round(gradi) || 0;

// Adesso, massima e minima di oggi, cinque previsioni ogni due ore.
export function riassunto(attuale, previsioni, adesso) {
    const gradi = [attuale.gradi, ...previsioni
        .filter(p => stessoGiorno(new Date(p.istante * 1000), adesso)).map(p => p.gradi)];
    const prossime = [];
    for (const p of previsioni) {
        const ultima = prossime.at(-1);
        if (prossime.length < 5 && p.istante * 1000 > adesso && (!ultima || p.istante - ultima.istante >= 7200))
            prossime.push(p);
    }
    return {
        gradi: intero(attuale.gradi), massima: intero(Math.max(...gradi)), minima: intero(Math.min(...gradi)),
        segno: segnoMeteo(attuale.icona),
        prossime: prossime.map(p => ({istante: p.istante, gradi: intero(p.gradi), segno: segnoMeteo(p.icona)})),
    };
}

export function orarioEvento({date, end}, inizio, fine, ora) {
    if (date <= inizio && end >= fine)
        return _('Tutto il giorno');
    if (date < inizio)
        return formato(_('fino alle {}'), ora(end));
    return date.getTime() === end.getTime() ? ora(date) : `${ora(date)} – ${ora(end)}`;
}

export function titoloGiorno(giorno, adesso) {
    if (stessoGiorno(giorno, adesso))
        return 'OGGI';
    const testo = `${giorno.getDate()} ${MESI[giorno.getMonth()].toUpperCase()}`;
    return giorno.getFullYear() === adesso.getFullYear() ? testo : `${testo} ${giorno.getFullYear()}`;
}

// Dal file .source di Evolution. Il colore finisce nello stile: solo #rrggbb.
export function datiFonte(testo) {
    const valore = chiave => testo.match(new RegExp(`^${chiave}=(.*)$`, 'm'))?.[1].trim();
    const colore = valore('Color');
    return {
        nome: valore('DisplayName\\[it\\]') ?? valore('DisplayName') ?? null,
        colore: /^#[0-9a-f]{6}$/i.test(colore) ? colore : null,
    };
}

function anticipo(trigger) {
    const [, segno, settimane, giorni, ore, minuti] =
        trigger.match(/^([-+]?)P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:\d+S)?)?$/) ?? [];
    if (segno === undefined)
        return null;
    const parti = [[settimane, 'settimana', 'settimane'], [giorni, 'giorno', 'giorni'],
        [ore, 'ora', 'ore'], [minuti, 'minuto', 'minuti']]
        .filter(([n]) => Number(n)).map(([n, uno, tanti]) => `${Number(n)} ${Number(n) === 1 ? uno : tanti}`);
    return parti.length ? `${parti.join(' e ')} ${segno === '-' ? 'prima' : 'dopo'}` : _("All'inizio");
}

// Luogo e primo promemoria da un evento iCalendar.
export function datiEvento(ical) {
    const righe = ical.replace(/\r?\n[ \t]/g, '').split(/\r?\n/);
    const valore = nome => righe.find(r => r.startsWith(`${nome}:`) || r.startsWith(`${nome};`))
        ?.replace(/^[^:]*:/, '');
    const luogo = valore('LOCATION')?.replace(/\\n/gi, ' ').replace(/\\(.)/g, '$1').trim();
    return {luogo: luogo || null, promemoria: anticipo(valore('TRIGGER') ?? '')};
}
