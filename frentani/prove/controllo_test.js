// Calcoli del centro di controllo e delle conferme.
import {comandoImporta, luceNotturna, ordinaReti, passwordValida, sottotitoloRete, testoConferma, dopoLaLuminosita}
    from '../shell/js/ui/frentani/controllo-logica.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

const rete = (nome, segnale, altro = {}) => ({nome, segnale, attiva: false, nota: false, protetta: true, ...altro});

// Connessa, conosciute, altre per segnale; una riga per nome col segnale migliore.
uguale(ordinaReti([rete('Bar', 80), rete('Casa', 30, {nota: true}), rete('Ufficio', 50, {attiva: true, nota: true}),
    rete('Bar', 90), rete('Casa', 60, {nota: true}), rete('Zeta', 95), rete('Bar', 10, {protetta: false})])
    .map(r => [r.nome, r.segnale]), [['Ufficio', 50], ['Casa', 60], ['Zeta', 95], ['Bar', 90]]);

uguale(sottotitoloRete(rete('a', 1, {attiva: true})), 'Connessa · protetta');
uguale(sottotitoloRete(rete('a', 1, {attiva: true, protetta: false})), 'Connessa · aperta');
uguale(sottotitoloRete(rete('a', 1, {attiva: true, collega: true})), 'Connessione…');
uguale(sottotitoloRete(rete('a', 1)), 'Protetta');
uguale(sottotitoloRete(rete('a', 1, {protetta: false})), 'Aperta');

// WPA: da 8 a 63 caratteri, o 64 cifre esadecimali. WEP: 5, 10, 13 o 26. SAE: qualunque.
uguale(['1234567', '12345678', 'x'.repeat(63), 'x'.repeat(64), 'a'.repeat(64)].map(p => passwordValida(p, 'wpa')),
    [false, true, true, false, true]);
uguale([passwordValida('12345', 'wep'), passwordValida('123456', 'wep')], [true, false]);
uguale([passwordValida('', 'sae'), passwordValida('abc', 'sae')], [false, true]);

uguale(luceNotturna({programmata: true, automatica: false, dalle: 20, alle: 6.5, ora: 23}), 'Attiva fino alle 6:30');
uguale(luceNotturna({programmata: true, automatica: false, dalle: 20, alle: 6, ora: 12}), 'Attiva dalle 20:00');
uguale(luceNotturna({programmata: true, automatica: false, dalle: 9, alle: 17, ora: 12}), 'Attiva fino alle 17:00');
uguale(luceNotturna({programmata: true, automatica: true, dalle: 20, alle: 6, ora: 12}), 'Dal tramonto all’alba');

uguale(testoConferma(1, 45), 'Il computer si spegnerà da solo tra 45 secondi.');
uguale(testoConferma(2, 1), 'Il computer si riavvierà da solo tra 1 secondo.');
uguale(testoConferma(0, 60), 'Verrai disconnesso tra 60 secondi. Salva il lavoro aperto.');
uguale(testoConferma(3, 9), 'Il computer si riavvierà e installerà gli aggiornamenti tra 9 secondi.');

uguale(comandoImporta('/x/ufficio.ovpn', 'client\nremote a'), ['nmcli', 'connection', 'import', 'type', 'openvpn', 'file', '/x/ufficio.ovpn']);
uguale(comandoImporta('/x/casa.conf', '[Interface]\nPrivateKey=')[4], 'wireguard');
uguale(comandoImporta('/x/altro.conf', 'remote b')[4], 'openvpn');
uguale(comandoImporta('/x/foto.png', 'zzz'), null);

// Senza il cursore della luminosità serve comunque posto per la scritta POWER sotto le schede.
uguale([dopoLaLuminosita(538, 600), dopoLaLuminosita(382, 382)], [600, 412]);
