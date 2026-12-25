// Emoji, senza grafica: si prova con `gjs -m`. Una voce è [segno, nome, parole, toni].

const semplice = testo => testo.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

export function cerca(dati, testo) {
    const chieste = semplice(testo).split(/\s+/).filter(Boolean);
    if (!chieste.length)
        return [];
    const trovate = [];
    for (const [i, voce] of Object.values(dati).flatMap(voci => [...voci.entries()])) {
        const nome = semplice(voce[1]);
        const parole = `${nome} ${semplice(voce[2])}`.split(/[\s:,-]+/);
        if (!chieste.every(c => parole.some(p => p.startsWith(c))))
            continue;
        const posto = nome.startsWith(chieste[0]) ? 0 : nome.includes(chieste[0]) ? 1 : 2;
        trovate.push([posto, i, voce]);
    }
    return trovate.sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(([, , voce]) => voce);
}

// tono: 0 è il giallo, da 1 a 5 dal più chiaro al più scuro.
export function conTono([segno, , , toni], tono) {
    return toni[tono - 1] ?? segno;
}

export function recenti(elenco, usata) {
    return [usata, ...elenco.filter(e => e !== usata)].slice(0, 35);
}
