// Sottomenu sul metallo: rispecchiano i menu di GNOME, e Spegni.
import Clutter from 'gi://Clutter';
import St from 'gi://St';

import * as Main from '../main.js';
import * as PopupMenu from '../popupMenu.js';
import * as SystemActions from '../../misc/systemActions.js';

import {fondoMetallo, Levetta, metti, pulsante, ruoloInterruttore, testo} from './pezzi.js';
import {disegno, grande, q, qi} from './scala.js';
import {_} from './testi.js';

const LARGA = 400;

function etichetta(actor) {
    if (actor instanceof St.Label && actor.text)
        return actor.text;
    for (const figlio of actor.get_children()) {
        const trovata = etichetta(figlio);
        if (trovata)
            return trovata;
    }
    return null;
}

// Le voci di un menu di GNOME, sezioni comprese.
function voci(menu) {
    return menu._getMenuItems().flatMap(voce => {
        if (voce instanceof PopupMenu.PopupMenuSection)
            return voci(voce);
        if (voce instanceof PopupMenu.PopupSeparatorMenuItem || !voce.visible)
            return [];
        return [voce];
    });
}

// Riga larga 376: alta 44, o 55 col sottotitolo. A destra una levetta (acceso), l'anello di
// quella scelta, una freccia, una scritta o un tasto suo.
export function riga({nome, sotto, icona, gicon, acceso, scelta, freccia, destra, tasto, fai, detto, chiave}) {
    const alta = sotto ? 55 : 44;
    const casa = grande(new St.Button({name: 'frentani-voce', style_class: 'frentani-riga', can_focus: !!fai, reactive: !!fai,
        accessible_name: detto ?? [nome, sotto].filter(x => x).join(', ')}), 376, alta);
    const dentro = grande(new St.Widget(), 376, alta);
    casa.set_child(dentro);
    const x = icona || gicon ? 44 : 13;
    if (x === 44)
        metti(dentro, new St.Icon({icon_size: qi(18), ...gicon ? {gicon} : {icon_name: icona}}), 13, alta / 2 - 9, 18, 18);
    const lunga = (tasto ? 222 : 312) - x;
    metti(dentro, testo('frentani-nome-riga', nome), x, sotto ? 10 : 13, lunga, 18);
    if (sotto)
        metti(dentro, testo('frentani-stato-testo', sotto), x, 30, lunga, 16);
    if (acceso !== undefined) {
        const leva = new Levetta(36, 44);
        leva.porta(acceso ? 'su' : 'giu');
        metti(dentro, leva.actor, 327, alta / 2 - 22, 36, 44);
        ruoloInterruttore(casa);
        casa.checked = acceso;
        casa.connect('notify::checked', () => leva.porta(casa.checked ? 'su' : 'giu'));
        casa.leva = leva;
    }
    if (scelta)
        metti(dentro, new St.Widget({style_class: 'frentani-anello'}), 342, alta / 2 - 10.5, 21, 21);
    if (freccia || destra) {
        const scritta = metti(dentro, testo('frentani-destra', freccia ? '›' : destra), 263, alta / 2 - 9, 100, 18);
        scritta.clutter_text.x_align = Clutter.ActorAlign.END;
    }
    if (fai) {
        casa.connect('clicked', () => {
            if (casa.leva?.inAttesa)
                return;
            casa.leva?.aspetta();
            fai();
        });
    }
    casa.chiave = chiave ?? nome;
    if (!tasto)
        return casa;
    // Due comandi nella stessa riga: stanno affiancati, così Tab li raggiunge entrambi.
    const doppia = grande(new St.Widget(), 376, alta);
    metti(doppia, casa, 0, 0, 376, alta);
    const azione = metti(doppia, pulsante('frentani-azione frentani-tasto-riga', tasto.nome, () => tasto.fai?.()),
        236, alta / 2 - 15, 127, 30);
    azione.accessible_name = `${tasto.nome} ${nome}`;
    azione.reactive = azione.can_focus = !!tasto.fai;
    azione.chiave = `${casa.chiave} tasto`;
    return doppia;
}

// Una voce di un menu di GNOME come riga: per gli interruttori che non hanno una pagina disegnata.
function rigaDaVoce(voce, azioni) {
    const interruttore = voce instanceof PopupMenu.PopupSwitchMenuItem;
    return riga({
        nome: etichetta(voce) ?? '', acceso: interruttore ? voce.state : undefined,
        scelta: voce._ornament === PopupMenu.Ornament.CHECK || !!voce._selectedIcon?.visible,
        fai: !voce.reactive ? null : () => {
            if (interruttore) {
                voce.toggle();
                azioni.ridisegna();
            } else {
                voce.activate(Clutter.get_current_event());
                azioni.chiudi();
            }
        },
    });
}

// Il menu Spegni ha le posizioni fisse di Figma, con la linea prima di Esci.
function paginaFissa(righe, separa, azioni) {
    const contenitore = new St.Widget({name: 'frentani-sottomenu', reactive: true});
    const fondo = metti(contenitore, fondoMetallo(), 0, 0);
    metti(contenitore, testo('frentani-titolo-piccolo', _('Spegni')), 21, 14, 298, 34);
    let y = 64;
    righe.forEach((r, i) => {
        if (i === separa && i > 0) {
            metti(contenitore, new St.Widget({style_class: 'frentani-linea'}), 21, y + 4, 298, 1);
            y += 13;
        }
        const alta = r.accessible_name === _('Blocca schermo') ? 55 : 44;
        metti(contenitore, r, 13, y, 314, alta);
        y += alta + 5;
    });
    const indietro = pulsante('frentani-azione', _('‹ Indietro'), azioni.precedente);
    indietro.name = 'frentani-indietro';
    metti(contenitore, indietro, 21, y + 5, 298, 40);
    grande(fondo, 340, y + 68);
    return grande(contenitore, 340, y + 68);
}

// Pagina con titolo, levetta generale, elenco e i due pulsanti in fondo.
export function pagina(titolo, azioni, {testa, righe, nota, collegamento}) {
    const contenitore = new St.Widget({name: 'frentani-sottomenu', reactive: true});
    const fondo = metti(contenitore, fondoMetallo(), 0, 0);
    metti(contenitore, testo('frentani-titolo-piccolo', titolo), 21, 14, LARGA - 42, 34);
    let y = 64;
    if (testa) {
        metti(contenitore, testa, 12, y, 376, 44);
        metti(contenitore, new St.Widget({style_class: 'frentani-linea'}), 20, y + 53, 360, 1);
        y += 62;
    }
    if (nota) {
        metti(contenitore, testo('frentani-spiega', nota), 20, y + 5, 360, 18);
        y += 34;
    }
    if (righe.length) {
        const elenco = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, style_class: 'frentani-elenco'});
        righe.forEach(r => elenco.add_child(r));
        const scorri = new St.ScrollView({name: 'frentani-scorri', hscrollbar_policy: St.PolicyType.NEVER,
            overlay_scrollbars: true, child: elenco});
        // Oltre otto righe l'elenco scorre.
        const alto = disegno(righe.slice(0, 8).reduce((somma, r) => somma + r.height + q(5), -q(5)));
        metti(contenitore, scorri, 12, y, 376, alto);
        for (const r of righe) {
            r.connect('key-focus-in', () => {
                const barra = scorri.vadjustment;
                barra.value = Math.clamp(barra.value, r.y + r.height - barra.page_size, r.y);
            });
        }
        y += alto;
    }
    const indietro = pulsante('frentani-azione frentani-basso', _('‹ Indietro'), azioni.precedente);
    indietro.name = 'frentani-indietro';
    metti(contenitore, indietro, 12, y + 10, 184, 40);
    if (collegamento && Main.sessionMode.allowSettings) {
        metti(contenitore, pulsante('frentani-azione frentani-basso', collegamento[0],
            () => azioni.impostazioni(collegamento[1])), 204, y + 10, 184, 40);
    }
    grande(fondo, LARGA, y + 73);
    return grande(contenitore, LARGA, y + 73);
}

export function paginaMenu(titolo, menu) {
    return azioni => {
        const [[desktop, voce] = []] = Object.entries(menu._settingsActions ?? {});
        return pagina(titolo, azioni, {
            righe: voci(menu).filter(v => v !== voce).map(v => rigaDaVoce(v, azioni)),
            collegamento: voce && [_('Impostazioni'), desktop],
        });
    };
}

export function paginaSpegni(azioni, iberna) {
    const sistema = SystemActions.getDefault();
    sistema.forceUpdate();
    const elenco = [
        [sistema.canSuspend, _('Sospendi'), 'weather-clear-night', () => sistema.activateSuspend()],
        [!!iberna, _('Iberna'), 'document-save', iberna],
        [sistema.canRestart, _('Riavvia…'), 'system-reboot', () => sistema.activateRestart()],
        [sistema.canPowerOff, _('Spegni…'), 'system-shutdown', () => sistema.activatePowerOff()],
        [sistema.canLogout, _('Esci…'), 'system-log-out', () => sistema.activateLogout(), true],
        [sistema.canSwitchUser, _('Cambia utente'), 'system-switch-user',
            () => sistema.activateSwitchUser(), true],
        [sistema.canLockScreen, _('Blocca schermo'), 'system-lock-screen',
            () => sistema.activateLockScreen(), true],
    ].filter(([permessa]) => permessa);
    const righe = elenco.map(([, nome, icona, fai]) => {
        const scatola = new St.BoxLayout({x_expand: true, style_class: 'frentani-con-icona'});
        scatola.add_child(new St.Icon({
            icon_name: `${icona}-symbolic`, icon_size: qi(18), y_align: Clutter.ActorAlign.CENTER}));
        const scritte = new St.BoxLayout({
            orientation: Clutter.Orientation.VERTICAL, y_align: Clutter.ActorAlign.CENTER});
        scritte.add_child(testo('frentani-nome', nome));
        if (nome === _('Blocca schermo'))
            scritte.add_child(testo('frentani-stato-testo', _('Super+L')));
        scatola.add_child(scritte);
        const tasto = new St.Button({
            name: 'frentani-voce', style_class: 'frentani-voce', can_focus: true,
            accessible_name: nome, child: scatola});
        tasto.connect('clicked', () => {
            azioni.chiudi();
            fai();
        });
        return tasto;
    });
    return paginaFissa(righe, elenco.findIndex(voce => voce[4]), azioni);
}
