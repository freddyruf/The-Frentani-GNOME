// Il centro notifiche di Figma (53:16824) è il menu dell'orologio di GNOME,
// con lettori, gruppi, eventi, orologi e meteo: qui cambiano intestazioni,
// comandi in basso e aspetto (stile.css).
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as Main from '../main.js';

import {Agenda} from './calendario.js';
import {aggiornaTempi, sistemaMessaggi} from './messaggi.js';
import {immagine, Levetta, testo} from './pezzi.js';
import {abilitaRisposte} from './risposte.js';
import {disegno, q, qi} from './scala.js';
import {_, formato} from './testi.js';

const data = (giorno, formato) => GLib.DateTime
    .new_from_unix_local(Math.floor(giorno.getTime() / 1000)).format(formato);

// Arrivate dall'ultima apertura, anche se l'avviso a comparsa è già passato.
function arrivate(da) {
    return Main.messageTray.getSources()
        .flatMap(sorgente => sorgente.notifications)
        .filter(n => !da || n.datetime.difference(da) > 0).length;
}

function intestazione(colonna) {
    const riga = new St.BoxLayout({style_class: 'frentani-notifiche-testa'});
    riga.add_child(testo('frentani-notifiche-titolo', _('Notifiche')));
    riga.add_child(new St.Widget({x_expand: true}));
    const nuove = testo('frentani-mono', '');
    nuove.name = 'frentani-nuove';
    nuove.y_align = Clutter.ActorAlign.CENTER;
    riga.add_child(nuove);
    colonna.insert_child_at_index(riga, 0);
    return nuove;
}

// In basso: Non disturbare con la levetta e "Cancella tutto".
function comandi(lista) {
    const cancella = lista._clearButton;
    const riga = cancella.get_parent();
    cancella.label = _('Cancella tutto');
    cancella.x_align = Clutter.ActorAlign.END;
    cancella.y_align = Clutter.ActorAlign.CENTER;

    const impostazioni = new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'});
    const leva = new Levetta(36, 44);
    const contenuto = new St.BoxLayout({style_class: 'frentani-disturbo'});
    contenuto.add_child(leva.actor);
    const scritte = new St.BoxLayout({
        orientation: Clutter.Orientation.VERTICAL, y_align: Clutter.ActorAlign.CENTER});
    scritte.add_child(testo('frentani-nome-piccolo', _('Non disturbare')));
    const stato = testo('frentani-stato-testo', '');
    scritte.add_child(stato);
    contenuto.add_child(scritte);
    const tasto = new St.Button({
        name: 'frentani-disturbo', child: contenuto, can_focus: true,
        accessible_name: _('Non disturbare')});
    tasto.connect('clicked', () => impostazioni.set_boolean('show-banners',
        !impostazioni.get_boolean('show-banners')));
    riga.insert_child_at_index(tasto, 0);

    const vuoto = lista._placeholder;
    vuoto._icon.gicon = new Gio.FileIcon({file: immagine('../segni/campana.svg')});
    vuoto._icon.icon_size = qi(134);
    vuoto._label.text = _('Nessuna notifica');
    const spiega = testo('frentani-vuoto-spiega');
    spiega.clutter_text.line_wrap = true;
    vuoto.add_child(spiega);
    const aggiorna = () => {
        const spento = !impostazioni.get_boolean('show-banners');
        tasto.checked = spento;
        stato.text = spento ? _('Attivo') : _('Spento');
        leva.porta(spento ? 'su' : 'giu');
        spiega.text = spento
            ? _('Non disturbare è attivo: i nuovi avvisi restano qui in silenzio.')
            : _('Quando arriva qualcosa, lo trovi qui.');
    };
    impostazioni.connect('changed::show-banners', aggiorna);
    aggiorna();
}

// Mese con l'anno, giorni senza zero, iniziali di tre lettere e "Oggi".
function calendarioComeInFigma(calendario, agenda) {
    const oggi = new St.Button({
        style_class: 'pager-button frentani-oggi', label: _('Oggi'), can_focus: true});
    oggi.connect('clicked', () => {
        calendario.setDate(new Date());
        agenda.mostra(new Date());
    });
    const sistema = () => {
        const testa = calendario._topBox;
        if (!oggi.get_parent())
            testa.insert_child_below(oggi, calendario._forwardButton);
        else if (oggi.get_parent() !== testa)
            oggi.get_parent().remove_child(oggi);
        const mese = data(calendario._selectedDate, '%B %Y');
        calendario._monthLabel.text = mese.charAt(0).toLocaleUpperCase() + mese.slice(1);
        calendario._monthLabel.x_align = Clutter.ActorAlign.START;
        const [primo, secondo] = [calendario._backButton, calendario._monthLabel];
        testa.set_child_below_sibling(secondo, primo);
        for (const giorno of calendario._buttons) {
            const numero = String(giorno._date.getDate());
            const colore = agenda.colore(giorno._date);
            giorno.label = numero;
            giorno.accessible_name = data(giorno._date, '%-d %B') + (colore ? _(', con eventi') : '');
            if (!colore)
                continue;
            // Il segno 7×4 del colore del calendario, sotto il numero.
            const dentro = new St.Widget({layout_manager: new Clutter.BinLayout(), x_expand: true, y_expand: true});
            dentro.add_child(new St.Label({text: numero, x_expand: true, y_expand: true, x_align: Clutter.ActorAlign.CENTER,
                y_align: Clutter.ActorAlign.CENTER}));
            dentro.add_child(new St.Widget({name: 'frentani-segno-evento', width: q(7), height: q(4), y_expand: true,
                x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.END,
                translation_y: -q(4),
                style: `background-color: ${colore};`}));
            giorno.set_child(dentro);
            // Senza questo la riga si prende lo spazio libero del pannello.
            giorno.y_expand = false;
        }
        // Le iniziali stanno nella colonna del loro giorno.
        for (const figlio of calendario.get_children()) {
            if (!figlio.has_style_class_name('calendar-day-heading'))
                continue;
            const column = calendario.layout_manager.get_child_meta(calendario, figlio).left_attach;
            const settimana = calendario._useWeekdate ? 1 : 0;
            // Il 7 gennaio 2024 era una domenica.
            const giorno = 7 + (calendario._weekStart + column - settimana) % 7;
            figlio.text = data(new Date(2024, 0, giorno), '%a').toLocaleLowerCase();
        }
    };
    const originale = calendario._update.bind(calendario);
    calendario._update = () => {
        originale();
        sistema();
    };
    calendario._update();

    // Cambiato mese con le frecce o la rotella: si aspetta la scelta di un giorno.
    for (const [tasto, metodo] of [['_backButton', '_onPrevMonthButtonClicked'], ['_forwardButton', '_onNextMonthButtonClicked']]) {
        const cambia = calendario[metodo].bind(calendario);
        calendario[metodo] = () => {
            cambia();
            agenda.mostra(calendario._selectedDate, true);
        };
        calendario[tasto].connect('clicked', () => agenda.mostra(calendario._selectedDate, true));
    }
    calendario.connect('key-press-event', (_c, evento) => {
        const {_selectedDate: giorno} = calendario;
        const vai = scarto => new Date(giorno.getFullYear(), giorno.getMonth(), giorno.getDate() + scarto, 12);
        const chiave = evento.get_key_symbol();
        const sulGiorno = calendario._buttons.some(b => b.has_key_focus());
        const passo = sulGiorno && {[Clutter.KEY_Left]: -1, [Clutter.KEY_Right]: 1,
            [Clutter.KEY_Up]: -7, [Clutter.KEY_Down]: 7}[chiave];
        if (passo) {
            calendario.setDate(vai(passo));
        } else if (chiave === Clutter.KEY_Page_Up) {
            calendario._onPrevMonthButtonClicked();
        } else if (chiave === Clutter.KEY_Page_Down) {
            calendario._onNextMonthButtonClicked();
        } else if (chiave === Clutter.KEY_Home) {
            calendario.setDate(new Date());
        } else {
            return Clutter.EVENT_PROPAGATE;
        }
        // Il mese viene ridisegnato: il fuoco torna sul giorno scelto.
        if (sulGiorno)
            calendario._buttons.find(b => b.has_style_pseudo_class('selected'))?.grab_key_focus();
        return Clutter.EVENT_STOP;
    });
}

export function sistemaNotifiche() {
    const orologio = Main.panel.statusArea.dateMenu;
    if (!orologio)
        return;
    const {_messageList: lista, _date: oggi, _calendar: calendario, menu} = orologio;
    menu.actor.add_style_class_name('frentani-menu');
    menu.actor.add_style_class_name('frentani-centro-menu');
    menu.box.add_style_class_name('frentani-centro');

    sistemaMessaggi(lista._messageView);
    abilitaRisposte();
    const colonna = lista._scrollView.get_parent();
    const nuove = intestazione(colonna);
    comandi(lista);

    // Il giorno della settimana e la data seguono il giorno scelto.
    const scrivi = giorno => {
        oggi._dayLabel.text = data(giorno, '%A');
        oggi._dateLabel.text = data(giorno, '%-d %B');
    };
    const originale = oggi.setDate.bind(oggi);
    oggi.setDate = giorno => {
        originale(giorno);
        scrivi(giorno);
    };
    const agenda = orologio.frentani = new Agenda(orologio);
    calendario.connect('selected-date-changed', (_c, scelto) => {
        const giorno = new Date(scelto.to_unix() * 1000);
        scrivi(giorno);
        agenda.mostra(giorno);
    });
    menu.connect('open-state-changed', (_m, aperto) => aperto && agenda.mostra(new Date()));

    calendarioComeInFigma(calendario, agenda);

    // Si conta prima di aprire: aprendo, GNOME segna gli avvisi come letti.
    let ultima = null;
    const apri = menu.open.bind(menu);
    menu.open = animazione => {
        const quante = arrivate(ultima);
        ultima = GLib.DateTime.new_now_local();
        nuove.text = !quante ? '' : quante === 1 ? _('1 nuova') : formato(_('{} nuove'), quante);
        // Sugli schermi bassi il pannello finisce prima del bordo e le colonne scorrono.
        const {height: libera} = Main.layoutManager.getWorkAreaForMonitor(Main.layoutManager.primaryIndex);
        menu.box.style = `height: ${qi(Math.min(782, disegno(libera) - 26 - 21))}px;`;
        aggiornaTempi(lista._messageView);
        apri(animazione);
    };
    orologio._clock.connect('notify::clock', () => menu.isOpen && aggiornaTempi(lista._messageView));
}
