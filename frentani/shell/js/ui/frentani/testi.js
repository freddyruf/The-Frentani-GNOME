// Traduzioni: l'italiano è nel codice, le altre lingue nel catalogo «frentani».
import GLib from 'gi://GLib';
import Gettext from 'gettext';

// Il catalogo sta accanto all'overlay da cui la Shell ci carica (…/overlay → …/share/locale).
const overlay = /\/org\/gnome\/shell=([^:]+)/.exec(GLib.getenv('G_RESOURCE_OVERLAYS') ?? '')?.[1];
if (overlay)
    Gettext.bindtextdomain('frentani', `${GLib.path_get_dirname(overlay)}/share/locale`);

const dominio = Gettext.domain('frentani');
export const _ = testo => dominio.gettext(testo);
export const ngettext = (uno, molti, n) => dominio.ngettext(uno, molti, n);
// formato('{} di {}', 2, 5): i posti si riempiono in ordine, «{1}» li sposta.
export function formato(testo, ...valori) {
    let i = 0;
    return testo.replace(/\{(\d*)\}/g, (_tutto, n) => String(valori[n === '' ? i++ : Number(n)]));
}
