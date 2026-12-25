import {tastiDi} from '../shell/js/ui/frentani/xkb.js';

function uguale(vero, atteso) {
    if (JSON.stringify(vero) !== JSON.stringify(atteso))
        throw new Error(`atteso ${JSON.stringify(atteso)}, ottenuto ${JSON.stringify(vero)}`);
}

const file = {
    latin: `// commento con { graffa
default partial alphanumeric_keys
xkb_symbols "basic" {
    key <AD01> {[ q, Q, at ]};
    key <AE01>	{ [         1,     exclam ] };
};
xkb_symbols "type4" { include "latin(basic)" key <AC01> {[ a, A ]}; };`,
    it: `default xkb_symbols "basic" {
    include "latin(type4)"
    name[Group1]="Italian";
    key <AC10> { type[Group1]="FOUR_LEVEL", symbols[Group1] = [ ograve, ccedilla ] };
};
xkb_symbols "gira" { include "it(gira)" };`,
};
const leggi = nome => {
    if (!file[nome])
        throw new Error('manca');
    return file[nome];
};
uguale(tastiDi(leggi, 'it'), {AD01: 'q', AE01: '1', AC01: 'a', AC10: 'ograve'});
uguale(tastiDi(leggi, 'latin', 'basic'), {AD01: 'q', AE01: '1'});
// Una disposizione che manca o che richiama se stessa non blocca niente.
uguale(tastiDi(leggi, 'xx'), {});
uguale(tastiDi(leggi, 'it', 'gira'), {});
