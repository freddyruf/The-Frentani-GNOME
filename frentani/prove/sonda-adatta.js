// Solo per le prove: cerca quello che non sta al suo posto quando cambiano schermo, scala o caratteri.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import St from 'gi://St';

import * as Main from '../main.js';

const incrocio = (a, b) => [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
const vuoto = r => r[2] - r[0] < 1 || r[3] - r[1] < 1;
const riquadro = a => {
    const [x, y] = a.get_transformed_position(), [l, h] = a.get_transformed_size();
    return [x, y, x + l, y + h];
};
const nome = a => a.name || a.style_class || a.accessible_name || a.constructor.name;

// Il testo vero dentro la sua casella: può essere più piccolo.
function scritto(testo, scala) {
    const [x, y] = testo.get_transformed_position();
    // Il layout è già alla risoluzione dello schermo: qui servono le misure della scrivania.
    const fitto = testo.get_resource_scale();
    const [inchiostro, segno] = testo.get_layout().get_pixel_extents().map(r => (
        {y: r.y / fitto, width: r.width / fitto, height: r.height / fitto}));
    const [, primaX, primaY] = testo.position_to_coords(0);
    const inizio = testo.line_alignment === Pango.Alignment.LEFT && !testo.get_layout().get_line_count() > 1
        ? primaX : Math.min(primaX, Math.max(0, (testo.width - segno.width) / 2) || primaX);
    // In altezza conta l'inchiostro: le caselle di due righe vicine si toccano senza danno.
    return [x + inizio * scala, y + (primaY + inchiostro.y) * scala,
        x + (inizio + segno.width) * scala, y + (primaY + inchiostro.y + inchiostro.height) * scala];
}

function cerca(attore, vista, sopra, trovati) {
    if (!attore.visible || !attore.mapped || attore.get_paint_opacity() < 20)
        return;
    // Gli avvisi dietro al primo di un gruppo chiuso: se ne vede solo una striscia.
    if (['second-in-stack', 'lower-in-stack'].some(s => attore.has_style_pseudo_class?.(s)))
        return;
    const qui = riquadro(attore);
    if (qui.some(Number.isNaN))
        return;
    if (attore.clip_to_allocation || attore instanceof St.ScrollView)
        vista = incrocio(vista, qui);
    if (attore instanceof St.Label && attore.text?.trim())
        trovati.push({attore, testo: attore.clutter_text, qui, vista, sopra});
    const fondo = attore instanceof St.Widget && attore.get_theme_node?.();
    const pieno = fondo && (fondo.get_background_color().alpha > 30 || fondo.get_background_image() || fondo.get_border_image());
    // Un sottomenu si apre di fianco al suo menu: sta fuori di proposito.
    if (pieno)
        sopra = [...sopra.filter(([, dove]) => !vuoto(incrocio(dove, qui))), [nome(attore), qui]];
    for (const figlio of attore.get_children())
        cerca(figlio, vista, sopra, trovati);
}

export function difetti() {
    const esito = new Set(), schermo = Main.layoutManager.monitors.map(m => [m.x, m.y, m.x + m.width, m.y + m.height]);
    const tutto = [0, 0, global.stage.width, global.stage.height];
    for (const radice of global.stage.get_children().concat(Main.uiGroup.get_children())) {
        if (radice === Main.uiGroup)
            continue;
        const trovati = [];
        cerca(radice, tutto, [], trovati);
        const visti = [];
        for (const {testo, qui, vista, sopra, attore} of trovati) {
            const parte = `${nome(radice)} «${attore.text.slice(0, 40).replaceAll('\n', ' ')}»`;
            if (vuoto(incrocio(qui, vista)))
                continue;
            const scala = attore.width ? (qui[2] - qui[0]) / attore.width : 1;
            if (testo.get_layout().is_ellipsized())
                esito.add(`troncato: ${parte}`);
            const [, alta] = testo.get_preferred_height(testo.width), [, larga] = testo.get_preferred_width(-1);
            if (testo.height + 1.5 < alta || (!testo.ellipsize && !testo.line_wrap && testo.width + 1.5 < larga))
                esito.add(`tagliato: ${parte} ${Math.round(testo.width)}×${Math.round(testo.height)} vuole ${Math.round(larga)}×${Math.round(alta)}`);
            const segno = scritto(testo, scala);
            for (const [chi, dove] of sopra) {
                const fuori = Math.max(dove[0] - segno[0], dove[1] - segno[1], segno[2] - dove[2], segno[3] - dove[3]);
                if (fuori > 3 && !vuoto(incrocio(segno, vista)) && vista[3] >= segno[3] - 3)
                    esito.add(`esce di ${Math.round(fuori)} da ${chi}: ${parte}`);
            }
            if (!schermo.some(s => segno[0] >= s[0] - 2 && segno[1] >= s[1] - 2 && segno[2] <= s[2] + 2 && segno[3] <= s[3] + 2) &&
                vista[2] - vista[0] >= tutto[2] && vista[3] - vista[1] >= tutto[3])
                esito.add(`fuori schermo: ${parte}`);
            for (const [altro, suo] of visti) {
                const comune = incrocio(incrocio(segno, suo), vista);
                if (comune[2] - comune[0] > 4 && comune[3] - comune[1] > 4)
                    esito.add(`sovrapposti: ${parte} e «${altro.slice(0, 40)}»`);
            }
            visti.push([attore.text, segno]);
        }
    }
    return [...esito];
}

export function annota(percorso) {
    const file = `${GLib.getenv('FRENTANI_SONDA')}/difetti.json`;
    let prima = {};
    if (GLib.file_test(file, GLib.FileTest.EXISTS))
        prima = JSON.parse(new TextDecoder().decode(GLib.file_get_contents(file)[1]));
    prima[GLib.path_get_basename(percorso).replace('.png', '')] = difetti();
    GLib.file_set_contents(file, JSON.stringify(prima));
}

// Carattere e dimensione del testo cambiano a scrivania accesa e pannello aperto.
export const prove = ({pausa, primo, rettangolo, scatta}) => ({
    async misure(cartella) {
        const interfaccia = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        const {menu} = Main.panel.statusArea.quickSettings;
        const misura = async nome => {
            menu.open();
            await pausa(700);
            await scatta(`${cartella}/misure-${nome}.png`);
            return {
                barra: Main.panel.height, sotto: Main.layoutManager.getWorkAreaForMonitor(0).y,
                giunzione: rettangolo(primo(global.stage, 'frentani-giunzione')),
                dock: rettangolo(primo(global.stage, 'frentani-dock-campo')),
                pannello: rettangolo(menu.box), famiglia: menu.box.get_theme_node().get_font().get_family(),
            };
        };
        const esito = {prima: await misura('prima')};
        interfaccia.set_double('text-scaling-factor', 1.5);
        await pausa(900);
        esito.chiuso = !menu.isOpen;
        esito.testo = await misura('testo');
        menu.close();
        interfaccia.reset('text-scaling-factor');
        interfaccia.set_string('font-name', 'Ubuntu Sans 13');
        await pausa(900);
        esito.carattere = await misura('carattere');
        menu.close();
        interfaccia.set_string('font-name', 'Inter Variable 11');
        await pausa(900);
        esito.dopo = await misura('dopo');
        menu.close();
        return esito;
    },
});
