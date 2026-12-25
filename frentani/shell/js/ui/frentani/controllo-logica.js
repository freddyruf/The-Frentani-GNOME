// Conti del centro di controllo e delle conferme, senza attori: si provano da soli.
import {_, formato} from './testi.js';


// Una riga per nome, col segnale migliore: connessa, conosciute, poi le altre per segnale.
export function ordinaReti(reti) {
    const migliore = (a, b) => b.attiva - a.attiva || b.nota - a.nota || b.segnale - a.segnale;
    const perNome = new Map();
    for (const rete of [...reti].sort(migliore)) {
        if (!perNome.has(rete.nome))
            perNome.set(rete.nome, rete);
    }
    return [...perNome.values()];
}

export function sottotitoloRete({attiva, collega, protetta}) {
    if (collega)
        return _('Connessione…');
    const tipo = protetta ? 'protetta' : 'aperta';
    return attiva ? formato(_('Connessa · {}'), tipo) : tipo[0].toUpperCase() + tipo.slice(1);
}

export function passwordValida(password, tipo) {
    if (tipo === 'wep')
        return [5, 10, 13, 26].includes(password.length);
    if (tipo === 'sae')
        return password.length > 0;
    return password.length >= 8 && password.length <= 63 || /^[0-9a-f]{64}$/i.test(password);
}

const orario = ore => {
    const minuti = Math.round(ore * 60) % 1440;
    return `${Math.floor(minuti / 60)}:${String(minuti % 60).padStart(2, '0')}`;
};

export function luceNotturna({programmata, automatica, dalle, alle, ora}) {
    if (!programmata)
        return null;
    if (automatica)
        return _('Dal tramonto all’alba');
    const dentro = dalle <= alle ? ora >= dalle && ora < alle : ora >= dalle || ora < alle;
    return dentro ? formato(_('Attiva fino alle {}'), orario(alle)) : formato(_('Attiva dalle {}'), orario(dalle));
}

// I tipi sono quelli di org.gnome.SessionManager.EndSessionDialog.
export function testoConferma(tipo, secondi) {
    const tra = formato(_('tra {} {}'), secondi, secondi === 1 ? 'secondo' : 'secondi');
    return [
        formato(_('Verrai disconnesso {}. Salva il lavoro aperto.'), tra),
        formato(_('Il computer si spegnerà da solo {}.'), tra),
        formato(_('Il computer si riavvierà da solo {}.'), tra),
        formato(_('Il computer si riavvierà e installerà gli aggiornamenti {}.'), tra),
    ][tipo];
}

// nmcli riconosce i file delle VPN con gli stessi moduli di NetworkManager.
export function comandoImporta(percorso, contenuto) {
    const tipo = /^\s*\[Interface\]/m.test(contenuto) ? 'wireguard'
        : /^\s*(client|remote|dev)\b/m.test(contenuto) ? 'openvpn' : null;
    return tipo && ['nmcli', 'connection', 'import', 'type', tipo, 'file', percorso];
}

// La scritta POWER sta 25 px sopra: senza la riga della luminosità finirebbe sulle schede.
export function dopoLaLuminosita(prima, dopo) {
    return dopo > prima ? dopo : prima + 30;
}
