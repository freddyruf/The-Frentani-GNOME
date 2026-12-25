// Legge le disposizioni di tastiera da xkb: si prova con `gjs -m`.
// leggi(nome) restituisce il testo di /usr/share/X11/xkb/symbols/<nome>.

function sezioni(testo) {
    const trovate = [];
    const pulito = testo.replace(/\/\/.*|^\s*#.*/gm, '');
    const capo = /((?:\w+\s+)*)xkb_symbols\s+"([^"]+)"\s*\{/g;
    let m;
    while ((m = capo.exec(pulito))) {
        let fine = capo.lastIndex, aperte = 1;
        for (; aperte && fine < pulito.length; fine++)
            aperte += pulito[fine] === '{' ? 1 : pulito[fine] === '}' ? -1 : 0;
        trovate.push({base: /\bdefault\b/.test(m[1]), nome: m[2], corpo: pulito.slice(capo.lastIndex, fine - 1)});
        capo.lastIndex = fine;
    }
    return trovate;
}

// {AD01: 'q', AC10: 'ograve', …}: il primo livello di ogni tasto.
export function tastiDi(leggi, disposizione, variante = '', giro = 0) {
    const tasti = {};
    if (giro > 8)
        return tasti;
    let tutte;
    try {
        tutte = sezioni(leggi(disposizione));
    } catch {
        return tasti;
    }
    const mia = variante ? tutte.find(s => s.nome === variante) : tutte.find(s => s.base) ?? tutte[0];
    const passi = /include\s+"([^"]+)"|key\s*<(\w+)>\s*\{([^}]*(?:\}(?!\s*;)[^}]*)*)\}\s*;/g;
    let m;
    while ((m = passi.exec(mia?.corpo ?? ''))) {
        if (m[1]) {
            for (const pezzo of m[1].split(/[+|]/)) {
                const [, file, sezione] = pezzo.match(/^([^(:]+)(?:\(([^)]*)\))?/) ?? [];
                if (file)
                    Object.assign(tasti, tastiDi(leggi, file, sezione, giro + 1));
            }
            continue;
        }
        const livelli = m[3].match(/(?:symbols\s*\[\s*\w+\s*\]\s*=\s*)?\[\s*([\w+]+)\s*[,\]]/g)
            ?.map(l => l.match(/\[\s*([\w+]+)\s*[,\]]$/)?.[1]).filter(l => l && !/^[Gg]roup\d$/.test(l));
        if (livelli?.length && livelli[0] !== 'NoSymbol')
            tasti[m[2]] = livelli[0];
    }
    return tasti;
}
