// Selettore emoji (Figma 54:66148): ricerca, categorie, recenti e toni della pelle.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import {cerca, conTono, recenti} from './emoji-logica.js';
import {metti, testo} from './pezzi.js';
import {disegno, qi} from './scala.js';
import {_} from './testi.js';

// La seconda voce è la chiave nei dati, la terza si legge a schermo.
const SCHEDE = [['🕘', _('Recenti'), _('Recenti')], ['😀', 'Faccine', _('Faccine')], ['👋', 'Persone', _('Persone')],
    ['🌿', 'Natura', _('Natura')], ['🍎', 'Cibo', _('Cibo')], ['⚽', 'Attività', _('Attività')],
    ['🚲', 'Viaggi', _('Viaggi')], ['💡', 'Oggetti', _('Oggetti')], ['🔣', 'Simboli', _('Simboli')],
    ['🚩', 'Bandiere', _('Bandiere')]];
const COLONNE = 7, CELLA = [53, 52];
const NOMI_TONI = [_('Giallo'), _('Chiaro'), _('Medio chiaro'), _('Medio'), _('Medio scuro'), _('Scuro')];

const ricordo = Gio.File.new_for_path(`${GLib.get_user_data_dir()}/frentani/emoji.json`);
let dati = null;
let scelte = null;
let aperto = null;

function carica() {
    if (dati)
        return;
    const leggi = file => JSON.parse(new TextDecoder().decode(file.load_contents(null)[1]));
    dati = leggi(Gio.File.new_for_uri(import.meta.url).get_parent().get_child('emoji.json'));
    scelte = {recenti: [], tono: 0};
    try {
        scelte = {...scelte, ...leggi(ricordo)};
    } catch {
        // Prima volta, o file rovinato: si riparte da capo.
    }
}

function salva() {
    GLib.mkdir_with_parents(ricordo.get_parent().get_path(), 0o700);
    ricordo.replace_contents(JSON.stringify(scelte), null, false,
        Gio.FileCreateFlags.PRIVATE | Gio.FileCreateFlags.REPLACE_DESTINATION, null);
}

// Il campo di prima riprende il fuoco un attimo dopo la chiusura del pannello.
function scrivi(segno, nostro) {
    let prove = 20;
    GLib.timeout_add(GLib.PRIORITY_DEFAULT, 25, () => {
        const {currentFocus} = Main.inputMethod;
        if (currentFocus && currentFocus !== nostro) {
            Main.inputMethod.commit(segno);
            return GLib.SOURCE_REMOVE;
        }
        if (--prove)
            return GLib.SOURCE_CONTINUE;
        // Programmi senza metodo di scrittura (X11): come fa la tastiera su schermo.
        const tasti = global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        for (const lettera of segno) {
            const tasto = Clutter.unicode_to_keysym(lettera.codePointAt(0));
            for (const stato of [Clutter.KeyState.PRESSED, Clutter.KeyState.RELEASED])
                tasti.notify_keyval(GLib.get_monotonic_time(), tasto, stato);
        }
        return GLib.SOURCE_REMOVE;
    });
}

class Selettore {
    constructor() {
        const schermo = Main.layoutManager.currentMonitor;
        this._telo = new St.Widget({reactive: true, name: 'frentani-emoji-telo'});
        this._telo.set_position(schermo.x, schermo.y);
        this._telo.set_size(schermo.width, schermo.height);
        const p = this.pannello = new St.Widget({
            name: 'frentani-emoji', style_class: 'frentani-emoji', reactive: true,
            accessible_name: _('Selettore emoji'),
        });
        // Con lo schermo basso o il testo grande sale fin sotto la barra, non oltre.
        metti(this._telo, p, Math.round((disegno(schermo.width) - 400) / 2),
            Math.max(42, disegno(schermo.height) - 610), 400, 430);

        this._cerca = metti(p, new St.Entry({
            style_class: 'frentani-emoji-cerca', hint_text: _('Cerca'), can_focus: true,
            secondary_icon: new St.Icon({icon_name: 'edit-clear-symbolic', icon_size: qi(13), opacity: 0}),
        }), 13, 13, 374, 34);
        this._cerca.connect('secondary-icon-clicked', () => this._cerca.set_text(''));
        const campo = this._cerca.clutter_text;
        campo.connect('text-changed', () => this._mostra());
        campo.connect('activate', () => this._voci[0] && this._usa(conTono(this._voci[0], scelte.tono)));

        this._schede = SCHEDE.map(([segno, nome, etichetta], i) => {
            const tasto = metti(p, new St.Button({
                style_class: 'frentani-emoji-scheda', label: segno, accessible_name: etichetta, can_focus: true,
            }), Math.round(13 + i * 37.7), 54, 34, 34);
            tasto.connect('clicked', () => this._vai(nome));
            return tasto;
        });
        this._titolo = metti(p, testo('frentani-emoji-titolo'), 13, 96, 374, 18);
        this._scorri = metti(p, new St.ScrollView({
            style_class: 'frentani-emoji-scorri', hscrollbar_policy: St.PolicyType.NEVER,
            overlay_scrollbars: true, child: new St.Viewport(),
        }), 13, 118, 374, 256);
        this._scorri.vadjustment.connect('notify::value', () => this._aggiungi());
        this._vuoto = metti(p, new St.BoxLayout({
            orientation: Clutter.Orientation.VERTICAL, style_class: 'frentani-emoji-vuoto',
        }), 13, 190, 374, 60);
        this._tono = metti(p, new St.Button({
            style_class: 'frentani-emoji-tono', label: _('Tono della pelle ▾'), can_focus: true,
        }), 13, 382, 160, 35);
        this._tono.connect('clicked', () => this._apriToni());
        metti(p, new St.Widget({style_class: 'frentani-punto'}), 13, -6, 12, 12);

        const fuori = new Clutter.ClickGesture();
        fuori.connect('recognize', () => {
            const {x, y} = fuori.get_coords_abs();
            const [, px, py] = p.transform_stage_point(x, y);
            if (px >= 0 && py >= 0 && px <= p.width && py <= p.height)
                this._toni?.destroy();
            else
                this.chiudi();
        });
        this._telo.add_action(fuori);
        this._telo.connect('key-press-event', (_a, evento) => this._tasto(evento));
        Main.layoutManager.addTopChrome(this._telo);
        this._presa = Main.pushModal(this._telo, {actionMode: Shell.ActionMode.POPUP});
        global.focus_manager.add_group(p);
        this._vai('Faccine');
        this._cerca.grab_key_focus();
    }

    _tasto(evento) {
        const tasto = evento.get_key_symbol();
        if (tasto === Clutter.KEY_Escape) {
            if (this._toni)
                this._toni.destroy();
            else
                this.chiudi();
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    }

    _vai(nome) {
        this._scheda = nome;
        if (this._cerca.get_text())
            this._cerca.set_text('');
        else
            this._mostra();
    }

    _mostra() {
        const cercato = this._cerca.get_text().trim();
        this._cerca.secondary_icon.opacity = cercato ? 255 : 0;
        if (cercato) {
            this._voci = cerca(dati, cercato);
        } else if (this._scheda === _('Recenti')) {
            this._voci = scelte.recenti.map(segno => [segno, segno, '', []]);
        } else {
            this._voci = dati[this._scheda];
        }
        this._schede.forEach((tasto, i) => {
            tasto.checked = !cercato && SCHEDE[i][1] === this._scheda;
        });
        this._vuoto.destroy_all_children();
        const righe = this._voci.length ? []
            : cercato ? [_('Nessuna emoji trovata'), _("Prova con un'altra parola.")]
                : [_('Nessuna emoji usata'), _('Quelle che scegli compaiono qui.')];
        righe.forEach((riga, i) => {
            const voce = testo(i ? 'frentani-emoji-spiega' : 'frentani-emoji-avviso', riga);
            voce.x_align = Clutter.ActorAlign.CENTER;
            this._vuoto.add_child(voce);
        });
        this._titolo.text = this._voci.length ? cercato ? _('Risultati') : SCHEDE.find(s => s[1] === this._scheda)[2] : '';
        this._tono.visible = this._voci.length > 0;
        this._riempi();
    }

    _riempi() {
        this._scorri.child.destroy_all_children();
        this._griglia = metti(this._scorri.child, new St.Widget(), 0, 0,
            COLONNE * CELLA[0], Math.ceil(this._voci.length / COLONNE) * CELLA[1]);
        this._scorri.vadjustment.value = 0;
        this._aggiungi();
    }

    // I pulsanti fino a una pagina sotto quella che si vede: crearli tutti farebbe aspettare l'apertura.
    _aggiungi() {
        const fino = Math.ceil((disegno(this._scorri.vadjustment.value) + 2 * 256) / CELLA[1]) * COLONNE;
        this._voci.slice(0, fino).forEach((voce, i) => {
            if (i < this._griglia.get_n_children())
                return;
            const segno = conTono(voce, scelte.tono);
            const tasto = metti(this._griglia, new St.Button({
                style_class: 'frentani-emoji-tasto', label: segno, accessible_name: voce[1], can_focus: true,
            }), (i % COLONNE) * CELLA[0], Math.floor(i / COLONNE) * CELLA[1], CELLA[0], CELLA[1]);
            tasto.connect('clicked', () => this._usa(segno));
            tasto.connect('key-focus-in', () => {
                const {vadjustment} = this._scorri;
                vadjustment.value = Math.min(Math.max(vadjustment.value,
                    tasto.y + tasto.height - vadjustment.page_size), tasto.y);
            });
        });
    }

    _apriToni() {
        if (this._toni) {
            this._toni.destroy();
            return;
        }
        this._toni = metti(this.pannello, new St.Widget({
            name: 'frentani-emoji-toni', style_class: 'frentani-emoji-toni', reactive: true,
        }), 13, 336, 330, 54);
        this._toni.connect('destroy', () => (this._toni = null));
        const mano = dati.Persone[0];
        NOMI_TONI.forEach((nome, i) => {
            const tasto = metti(this._toni, new St.Button({
                style_class: 'frentani-emoji-tasto', label: conTono(mano, i), accessible_name: nome,
                can_focus: true, checked: i === scelte.tono,
            }), 6 + i * 53, 4, 53, 46);
            tasto.connect('clicked', () => {
                scelte.tono = i;
                salva();
                this._toni?.destroy();
                this._riempi();
            });
        });
    }

    _usa(segno) {
        scelte.recenti = recenti(scelte.recenti, segno);
        salva();
        const nostro = Main.inputMethod.currentFocus;
        this.chiudi();
        scrivi(segno, nostro);
    }

    chiudi() {
        Main.popModal(this._presa);
        Main.layoutManager.removeChrome(this._telo);
        this._telo.destroy();
        aperto = null;
    }
}

export function apriEmoji() {
    if (aperto) {
        aperto.chiudi();
        return;
    }
    carica();
    aperto = new Selettore();
}

export function sistemaEmoji() {
    Main.inputMethod.frentaniTasto = evento => {
        if (evento.type() !== Clutter.EventType.KEY_PRESS || evento.get_key_symbol() !== Clutter.KEY_period)
            return false;
        const stato = evento.get_state() & Clutter.ModifierType.MODIFIER_MASK &
            ~(Clutter.ModifierType.LOCK_MASK | Clutter.ModifierType.MOD2_MASK);
        // Le app GTK hanno il loro selettore con lo stesso tasto.
        const gtk = !aperto && global.stage.key_focus === null &&
            global.display.focus_window?.gtk_application_id;
        if (stato !== Clutter.ModifierType.CONTROL_MASK || gtk || Main.sessionMode.isLocked)
            return false;
        apriEmoji();
        return true;
    };
}
