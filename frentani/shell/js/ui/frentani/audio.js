// Il Centro audio di Figma: schede Cavi (87:86544), Uscita (41:1780) e App
// (63:83020). Lo stato è quello del sistema, letto da Gvc.
import Atk from 'gi://Atk';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';
import Cairo from 'cairo';

import {PRESET, angoloManopola, corsa, leggiBilanciamento, tipoDispositivo, valoreDaCorsa,
    volumiBilanciati} from './audio-logica.js';
import {salva, stato} from './audio-stato.js';
import {zonaCavi} from './cavi.js';
import {manopola, passiDaEvento, posizioneSuScala, trascina, valoreAccessibile} from './manopola.js';
import {ascoltaMixer, mixerDisponibile, scegliPreset} from './mixer.js';
import {fondoMetallo, immagine, metti, pulsante, testo} from './pezzi.js';
import {_, formato} from './testi.js';

const SCHEDE = [['cavi', _('Cavi')], ['uscita', _('Uscita')], ['app', _('App')]];
// Direzione dell'indice: in Specifiche +21°, -10° e -40° di rotazione.
const ROTAZIONI = {neutro: -69, rock: -100, ambient: -130};

const esegui = argomenti => {
    try {
        Gio.Subprocess.new(argomenti, Gio.SubprocessFlags.NONE);
    } catch (errore) {
        logError(errore);
    }
};

// La voce di GNOME, che nel nostro desktop apre le nostre Impostazioni.
const apriImpostazioniAudio = () =>
    Shell.AppSystem.get_default().lookup_app('gnome-sound-panel.desktop')?.activate();

const chiedi = (argomenti, fai) => {
    try {
        const processo = Gio.Subprocess.new(argomenti, Gio.SubprocessFlags.STDOUT_PIPE);
        processo.communicate_utf8_async(null, null, (_p, esito) => {
            try {
                fai(processo.communicate_utf8_finish(esito)[1]);
            } catch (errore) {
                logError(errore);
            }
        });
    } catch (errore) {
        logError(errore);
    }
};

const foto = (nome, larga, alta) => new St.Widget({
    width: larga, height: alta,
    style: `background-image: url("${immagine(nome).get_uri()}");` +
        'background-size: contain;',
});

const centrato = (classe, contenuto) => {
    const etichetta = testo(classe, contenuto);
    etichetta.add_style_class_name('frentani-centrato');
    return etichetta;
};

// Clic su una tacca della scala: la manopola va a quel valore.
function suScala(scala, [cx, cy], fai) {
    scala.reactive = true;
    scala.connect('button-press-event', (_a, evento) => {
        const [x0, y0] = scala.get_transformed_position();
        fai(posizioneSuScala(evento, x0 + cx, y0 + cy));
        return Clutter.EVENT_STOP;
    });
}

function sotto(scheda) {
    if (!scheda?.mapped)
        return false;
    const [x, y] = global.get_pointer();
    const [x0, y0] = scheda.get_transformed_position();
    return x >= x0 && x < x0 + scheda.width && y >= y0 && y < y0 + scheda.height;
}

class CentroAudio {
    // origine: l'interruttore del volume di GNOME (ha Gvc e i dispositivi).
    constructor(origine, ingresso, azioni) {
        this._control = origine._control;
        this._elenchi = {uscita: origine, ingresso};
        this._azioni = azioni;
        this._suono = new Gio.Settings({schema_id: 'org.gnome.desktop.sound'});
        this._segnali = [];
        this._dellaScheda = [];
        this._attesa = 0;
        this._inMano = false;
        this._viste = new Map();

        this.actor = new St.Widget({
            name: 'frentani-sottomenu', reactive: true, width: 557, height: 875});
        metti(this.actor, fondoMetallo(), 0, 0, 557, 875);
        const indietro = pulsante('frentani-indietro-audio', '‹', azioni.indietro);
        indietro.name = 'frentani-indietro';
        indietro.accessible_name = _('Indietro');
        metti(this.actor, indietro, 21, 19, 34, 34);
        metti(this.actor, testo('frentani-titolo', _('Audio')), 68, 14, 200, 46);
        this._linguette = SCHEDE.map(([id, nome], i) => {
            const linguetta = pulsante('frentani-linguetta', nome, () => this._scegli(id));
            linguetta.name = `frentani-linguetta-${id}`;
            metti(this.actor, linguetta, 21 + i * 175, 72, 165, 34);
            return [id, linguetta];
        });
        this._corpo = new St.Widget({width: 557, height: 875});
        this.actor.add_child(this._corpo);
        metti(this.actor, pulsante('frentani-largo', _('Impostazioni audio'), () => {
            azioni.chiudi();
            apriImpostazioniAudio();
        }), 21, 820, 515, 38);

        for (const segnale of ['state-changed', 'default-sink-changed', 'default-source-changed',
            'stream-added', 'stream-removed', 'output-added', 'output-removed',
            'input-added', 'input-removed', 'active-output-update', 'active-input-update'])
            this._segnali.push(this._control.connect(segnale, () => this._rifai()));
        this._smettiMixer = ascoltaMixer(() => this._rifai());
        this._impostazioni = this._suono.connect('changed', () => this._rifai());
        this.actor.connect('destroy', () => this._chiudi());
        this._mostra();
    }

    _chiudi() {
        this._segnali.forEach(id => this._control.disconnect(id));
        this._suono.disconnect(this._impostazioni);
        this._smettiMixer();
        this._lascia();
        this._viste.forEach(v => v.attesa && GLib.source_remove(v.attesa));
        if (this._attesa)
            GLib.source_remove(this._attesa);
        this._attesa = 0;
    }

    _lascia() {
        this._dellaScheda.forEach(([oggetto, id]) => oggetto.disconnect(id));
        this._dellaScheda = [];
    }

    // Gli eventi arrivano a raffiche: si ridisegna una volta sola, e mai
    // mentre si ha un cavo in mano.
    _rifai() {
        if (this._attesa)
            return;
        this._attesa = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 60, () => {
            if (this._inMano)
                return GLib.SOURCE_CONTINUE;
            this._attesa = 0;
            this._mostra();
            return GLib.SOURCE_REMOVE;
        });
    }

    _scegli(id) {
        stato.scheda = id;
        salva();
        this._mostra();
    }

    _mostra() {
        this._lascia();
        // Ridisegnando, il fuoco della tastiera resta sullo stesso comando.
        const aFuoco = global.stage.get_key_focus();
        const nomi = aFuoco && this._corpo.contains(aFuoco)
            ? [aFuoco.name, aFuoco.accessible_name] : null;
        this._corpo.destroy_all_children();
        for (const [id, linguetta] of this._linguette)
            linguetta.checked = id === stato.scheda;
        this[`_${stato.scheda}`]();
        if (nomi) {
            const uguali = [];
            const cerca = a => {
                if (a.can_focus && a.name === nomi[0])
                    uguali.push(a);
                a.get_children().forEach(cerca);
            };
            cerca(this._corpo);
            (uguali.find(a => a.accessible_name === nomi[1]) ?? uguali[0])?.grab_key_focus();
        }
    }

    _segui(flusso, fai) {
        for (const proprieta of ['volume', 'is-muted'])
            this._dellaScheda.push([flusso, flusso.connect(`notify::${proprieta}`, fai)]);
    }

    get _massimo() {
        return this._control.get_vol_max_norm();
    }

    get _amplificato() {
        return this._suono.get_boolean('allow-volume-above-100-percent');
    }

    _muta(flusso, muto) {
        flusso.change_is_muted(muto);
    }

    _volume(flusso, valore) {
        flusso.volume = Math.round(valore * this._massimo);
        flusso.push_volume();
        if (flusso.is_muted && valore > 0)
            this._muta(flusso, false);
    }

    // --- Cavi

    _dispositivi(lato) {
        const uscita = lato === 'uscita';
        const flusso = uscita ? this._control.get_default_sink()
            : this._control.get_default_source();
        const attivo = flusso && this._control.lookup_device_from_stream(flusso)?.get_id();
        const elenco = [...this._elenchi[lato]?._deviceItems.keys() ?? []].map(id => {
            const d = uscita ? this._control.lookup_output_id(id)
                : this._control.lookup_input_id(id);
            const descrizione = [d.get_description(), d.get_origin()].filter(x => x).join(' – ');
            const [icona, nome] = tipoDispositivo({
                porta: d.port_name, icona: d.get_icon_name(), descrizione: d.get_description(),
                origine: d.get_origin()});
            return {id, nome, icona, descrizione, dispositivo: d, attivo: id === attivo};
        }).filter(d => !d.descrizione.includes('Mixer Frentani'));
        // Due nomi uguali: si aggiunge il modello.
        for (const d of elenco) {
            d.breve = elenco.filter(e => e.nome === d.nome).length > 1
                ? `${d.nome} ${d.dispositivo.get_origin()}` : d.nome;
        }
        return elenco.map(d => ({...d, nome: d.breve}));
    }

    _cavi() {
        [['uscita', 118], ['ingresso', 464]].forEach(([lato, y]) => {
            metti(this._corpo, testo('frentani-stampato', lato.toLocaleUpperCase()),
                21, y, 200, 17);
            const flusso = lato === 'uscita' ? this._control.get_default_sink()
                : this._control.get_default_source();
            if (flusso)
                this._segui(flusso, () => this._rifai());
            // Riattivato da fuori: il cavo si riattacca da solo.
            if (stato.staccato[lato] && flusso && !flusso.is_muted) {
                stato.staccato[lato] = false;
                salva();
            }
            const elenco = this._dispositivi(lato);
            metti(this._corpo, zonaCavi({
                lato,
                dispositivi: elenco,
                staccato: !!stato.staccato[lato],
                inMano: si => (this._inMano = si),
                collega: id => {
                    const scelto = elenco.find(d => d.id === id);
                    if (lato === 'uscita')
                        this._control.change_output(scelto.dispositivo);
                    else
                        this._control.change_input(scelto.dispositivo);
                    if (stato.staccato[lato] && flusso)
                        this._muta(flusso, false);
                    stato.staccato[lato] = false;
                    salva();
                    this._scatto();
                    this._rifai();
                },
                stacca: () => {
                    if (!flusso)
                        return;
                    stato.staccato[lato] = true;
                    salva();
                    this._muta(flusso, true);
                    this._rifai();
                },
            }), 21, y + 20);
        });
    }

    _scatto() {
        if (this._suono.get_boolean('event-sounds')) {
            global.display.get_sound_player().play_from_theme(
                'device-added', _('Dispositivo collegato'), null);
        }
    }

    // --- Uscita

    _uscita() {
        const flusso = this._control.get_default_sink();
        this._manopolaUscita(flusso);
        metti(this._corpo, new St.Widget({style_class: 'frentani-riga-divide'}), 21, 480, 515, 1);
        this._mixer();
        this._bilanciamento(flusso);
    }

    _manopolaUscita(flusso) {
        const amplificato = this._amplificato;
        const attuale = () => flusso ? flusso.volume / this._massimo : 0;
        const scala = metti(this._corpo, foto('scala-volume.png', 290, 311), 133, 122);
        if (amplificato) {
            // L'arco oltre il 100% si colora di rosso.
            const arco = new St.DrawingArea({width: 290, height: 290});
            arco.connect('repaint', () => {
                const cr = arco.get_context();
                const rad = gradi => (gradi - 90) * Math.PI / 180;
                cr.arc(145, 145, 130, rad(angoloManopola(0.8)), rad(135));
                cr.setSourceRGBA(192 / 255, 53 / 255, 43 / 255, 1);
                cr.setLineWidth(4);
                cr.setLineCap(Cairo.LineCap.BUTT);
                cr.stroke();
                cr.$dispose();
            });
            metti(this._corpo, arco, 135, 163);
        }
        const percento = centrato('frentani-percento');
        const giro = manopola({
            nome: _('Volume'), classe: 'frentani-volume', lato: 240,
            angolo: () => angoloManopola(corsa(attuale(), amplificato)),
            valore: () => corsa(attuale(), amplificato),
            cambia: p => this._volume(flusso, valoreDaCorsa(p, amplificato)),
        });
        giro.reactive = giro.can_focus = !!flusso;
        metti(this._corpo, giro, 159, 188, 240, 240);
        if (flusso) {
            suScala(scala, [146, 186], p => {
                this._volume(flusso, valoreDaCorsa(p, amplificato));
                giro.aggiorna();
            });
        }
        metti(this._corpo, percento, 219, 442, 120, 27);

        const tasto = new St.Widget({width: 76, height: 126});
        metti(tasto, foto('tasto-muto.png', 56, 77), 10, 0);
        const spia = metti(tasto, new St.Widget({style_class: 'frentani-spia'}), 17, 90, 42, 6);
        metti(tasto, centrato('frentani-stampato-chiaro', 'MUTO'), 0, 106, 76, 14);
        const muto = new St.Button({
            name: 'frentani-muto', child: tasto, can_focus: true, accessible_name: _('Muto'),
            style_class: 'frentani-muto', reactive: !!flusso});
        muto.accessible_role = Atk.Role.TOGGLE_BUTTON;
        muto.connect('clicked', () => this._muta(flusso, !flusso.is_muted));
        metti(this._corpo, muto, 455, 318, 76, 126);

        const aggiorna = () => {
            const spento = !!flusso?.is_muted;
            percento.text = flusso ? `${Math.round(attuale() * 100)}%` : '–';
            percento.opacity = spento ? 115 : 255;
            muto.checked = spento;
            spia[spento ? 'add_style_class_name' : 'remove_style_class_name']('accesa');
            giro.aggiorna();
        };
        if (flusso)
            this._segui(flusso, aggiorna);
        aggiorna();
    }

    _mixer() {
        const disponibile = mixerDisponibile();
        const preset = disponibile ? stato.preset : 'neutro';
        const nomi = Object.keys(PRESET);
        metti(this._corpo, testo('frentani-stampato', _('MIXER')), 21, 494, 100, 17);
        metti(this._corpo, foto('scala-mixer.png', 255, 251), 111, 528);
        const passo = v => {
            const scelto = nomi[Math.round(v * 2)];
            if (scelto !== stato.preset)
                scegliPreset(scelto);
        };
        const giro = manopola({
            nome: formato(_('Mixer: {}'), PRESET[preset].nome.toLowerCase()), classe: 'frentani-mixer', lato: 240, passo: 0.5, scala: false,
            angolo: () => ROTAZIONI[preset],
            valore: () => nomi.indexOf(preset) / 2,
            cambia: passo,
        });
        giro.reactive = giro.can_focus = disponibile;
        metti(this._corpo, giro, 121, 530, 240, 240);
        nomi.forEach((id, i) => {
            const y = [580, 662, 745][i];
            const scegli = new St.Button({
                name: `frentani-preset-${id}`, style_class: 'frentani-scegli',
                can_focus: true, reactive: disponibile, accessible_name: PRESET[id].nome});
            scegli.connect('clicked', () => scegliPreset(id));
            metti(this._corpo, scegli, 21, y - 8, 90, 42);
            metti(this._corpo, centrato('frentani-stampato-chiaro', PRESET[id].nome),
                21, y, 76, 14);
            metti(this._corpo, new St.Widget({
                style_class: `frentani-spia ${id === preset ? 'accesa' : ''}`}),
            30, y + 17, 58, 6);
        });
        // Le colonne mostrano il preset: non si trascinano.
        ['60', '150', '400', '1K', '4K', '12K'].forEach((banda, colonna) => {
            const x = 405 + colonna * 22;
            for (let i = 0; i < 10; i++) {
                const acceso = i < PRESET[preset].segmenti[colonna];
                metti(this._corpo, new St.Widget({
                    style_class: `frentani-segmento ${acceso ? 'acceso' : ''}`}),
                x, 654 - i * 14, 14, 8);
            }
            metti(this._corpo, centrato('frentani-banda', banda), x - 4, 672, 22, 10);
        });
        const descrizione = centrato('frentani-collegamento frentani-tenue',
            disponibile ? PRESET[preset].testo : _('Mixer non disponibile'));
        descrizione.name = 'frentani-mixer-testo';
        metti(this._corpo, descrizione, 375, 692, 182, 17);
    }

    _bilanciamento(flusso) {
        const mappa = flusso?.get_channel_map();
        const stereo = !!mappa?.can_balance();
        let valore = 0, toccato = false, manda = 0, daMandare = null;
        metti(this._corpo, testo('frentani-chiaro', _('Bilanciamento')), 21, 781, 110, 17);
        metti(this._corpo, testo('frentani-tenue', _('SX')), 144, 781, 24, 17);
        metti(this._corpo, testo('frentani-tenue', _('DX')), 521, 781, 24, 17);
        const pista = new St.Widget({
            name: 'frentani-bilanciamento', width: 361, height: 21, reactive: stereo,
            can_focus: stereo, accessible_name: _('Bilanciamento'),
            accessible_role: Atk.Role.SLIDER, opacity: stereo ? 255 : 100});
        metti(pista, new St.Widget({style_class: 'frentani-pista'}), 10, 8, 340, 4);
        metti(pista, new St.Widget({style_class: 'frentani-centro'}), 179, 2, 2, 16);
        const pallino = metti(pista, new St.Widget({style_class: 'frentani-pallino'}),
            0, 0, 21, 21);
        const sposta = () => pallino.set_position(Math.round(170 + valore * 170), 0);
        const porta = nuovo => {
            toccato = true;
            valore = Math.min(1, Math.max(-1, nuovo));
            // Vicino al centro si aggancia.
            if (Math.abs(valore) <= 0.03)
                valore = 0;
            sposta();
            const [sinistra, destra] = volumiBilanciati(flusso.volume / this._massimo, valore)
                .map(v => `${Math.round(v * 100)}%`);
            daMandare = ['pactl', 'set-sink-volume', '@DEFAULT_SINK@', sinistra, destra];
            avvisa();
            // Trascinando si manda al sistema al massimo ogni 50 ms, più l'ultimo.
            if (manda)
                return;
            esegui(daMandare);
            daMandare = null;
            manda = GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, 50, () => {
                manda = 0;
                if (daMandare)
                    esegui(daMandare);
                daMandare = null;
            });
        };
        const avvisa = valoreAccessibile(pista, () => valore, porta, -100);
        let premuto = 0;
        pista.connect('button-press-event', (_a, evento) => {
            const [x] = evento.get_coords();
            const [sinistra] = pista.get_transformed_position();
            const ora = evento.get_time();
            if (ora - premuto < 400) {
                porta(0);
            } else {
                const da = (x - sinistra - 180) / 170;
                porta(da);
                trascina(pista, evento, dx => porta(da + dx / 170));
            }
            premuto = ora;
            return Clutter.EVENT_STOP;
        });
        for (const segnale of ['scroll-event', 'key-press-event']) {
            pista.connect(segnale, (_a, evento) => {
                const passi = passiDaEvento(evento);
                if (!passi)
                    return Clutter.EVENT_PROPAGATE;
                porta(valore + passi * 0.05);
                return Clutter.EVENT_STOP;
            });
        }
        sposta();
        metti(this._corpo, pista, 160, 779);
        if (!stereo)
            return;
        pista.connect('destroy', () => (toccato = true));
        chiedi(['env', 'LC_ALL=C', 'pactl', 'get-sink-volume', '@DEFAULT_SINK@'], risposta => {
            if (toccato)
                return;
            valore = leggiBilanciamento(risposta);
            sposta();
        });
    }

    // --- App

    _gruppi() {
        const gruppi = new Map();
        for (const flusso of this._control.get_sink_inputs()) {
            if (flusso.is_event_stream)
                continue;
            const nome = flusso.get_name() ?? flusso.get_description() ?? _('Applicazione');
            if (nome.includes('Mixer Frentani'))
                continue;
            if (!gruppi.has(nome))
                gruppi.set(nome, {nome, flussi: []});
            gruppi.get(nome).flussi.push(flusso);
        }
        // Chi ha smesso di suonare resta 5 secondi, o finché il puntatore è sulla sua scheda.
        for (const [nome, vista] of this._viste) {
            if (gruppi.has(nome))
                continue;
            gruppi.set(nome, {...vista.gruppo, finita: true});
            vista.attesa ||= GLib.timeout_add(GLib.PRIORITY_DEFAULT, 5000, () => {
                if (sotto(vista.scheda))
                    return GLib.SOURCE_CONTINUE;
                vista.attesa = 0;
                this._viste.delete(nome);
                this._rifai();
                return GLib.SOURCE_REMOVE;
            });
        }
        const app = [...gruppi.values()].sort((a, b) => a.nome.localeCompare(b.nome));
        const eventi = this._control.get_event_sink_input();
        if (eventi)
            app.push({nome: _('Suoni di sistema'), flussi: [eventi], sistema: true});
        return app;
    }

    _schedaApp({nome, flussi, sistema, finita}) {
        const scheda = new St.Widget({
            name: 'frentani-app', style_class: 'frentani-app', width: 230, height: 238,
            accessible_name: nome});
        if (!sistema) {
            const vista = this._viste.get(nome) ?? {};
            if (vista.attesa && !finita) {
                GLib.source_remove(vista.attesa);
                vista.attesa = 0;
            }
            this._viste.set(nome, Object.assign(vista, {gruppo: {nome, flussi}, scheda}));
        }
        const scala = metti(scheda, foto('scala-volume.png', 159, 171), 35, 10);
        const attuale = () => flussi[0].volume / this._massimo;
        const percento = centrato('frentani-percento-piccolo');
        const giro = manopola({
            nome: formato(_('Volume di {}'), nome), classe: 'frentani-volume-app', lato: 132,
            angolo: () => angoloManopola(attuale()),
            valore: attuale,
            cambia: v => flussi.forEach(f => this._volume(f, v)),
        });
        metti(scheda, giro, 50, 47, 132, 132);
        giro.reactive = giro.can_focus = !finita;
        if (finita)
            scheda.opacity = 115;
        else
            suScala(scala, [81, 103], v => flussi.forEach(f => this._volume(f, v)));
        metti(scheda, percento, 82, 186, 66, 14);

        const etichetta = testo('frentani-app-nome', nome);
        if (sistema) {
            etichetta.add_style_class_name('frentani-centrato');
            metti(scheda, etichetta, 0, 206, 230, 16);
        } else {
            const icona = new St.Icon({icon_size: 26, gicon: this._icona(nome, flussi[0])});
            const muto = new St.Button({
                child: icona, can_focus: !finita, reactive: !finita,
                accessible_name: formato(_('Muto {}'), nome)});
            muto.connect('clicked', () => {
                const spegni = !flussi[0].is_muted;
                flussi.forEach(f => this._muta(f, spegni));
            });
            metti(scheda, muto, 55, 200, 26, 26);
            metti(scheda, etichetta, 89, 206, 130, 16);
        }
        const aggiorna = () => {
            const spento = flussi[0].is_muted;
            percento.text = spento ? _('Muto') : `${Math.round(attuale() * 100)}%`;
            scheda.get_children().filter(c => c instanceof St.Button)
                .forEach(c => (c.opacity = spento ? 115 : 255));
            giro.aggiorna();
        };
        this._segui(flussi[0], aggiorna);
        aggiorna();
        return scheda;
    }

    _icona(nome, flusso) {
        const sistema = Shell.AppSystem.get_default();
        const id = flusso.get_application_id();
        const app = (id && sistema.lookup_app(`${id}.desktop`)) ??
            sistema.get_running().find(a => a.get_name() === nome);
        return app?.get_icon() ?? flusso.get_gicon() ??
            Gio.ThemedIcon.new('application-x-executable-symbolic');
    }

    _app() {
        const gruppi = this._gruppi();
        const righe = Math.max(1, Math.ceil(gruppi.length / 2));
        const griglia = new St.Widget({width: 515, height: righe * 248 - 10});
        gruppi.forEach((g, i) => metti(griglia, this._schedaApp(g),
            9 + (i % 2) * 267, Math.floor(i / 2) * 248));
        const contenuto = new St.BoxLayout();
        contenuto.add_child(griglia);
        metti(this._corpo, new St.ScrollView({
            child: contenuto, hscrollbar_policy: St.PolicyType.NEVER}), 21, 124, 515, 486);
        if (!gruppi.some(g => !g.sistema)) {
            metti(this._corpo, centrato('frentani-collegamento', _('Nessuna app sta suonando')),
                21, 420, 515, 17);
        }

        this._riga(626, _('Permetti il volume oltre il 100%'), 'allow-volume-above-100-percent');
        const dentro = new St.Widget({width: 515, height: 48});
        metti(dentro, testo('frentani-chiaro', _('Suono di avviso')), 13, 16, 300, 17);
        metti(dentro, testo('frentani-tenue', _('Scegli  ›')), 442, 16, 60, 17);
        const avviso = new St.Button({
            name: 'frentani-avviso', style_class: 'frentani-riga-audio', child: dentro,
            can_focus: true, accessible_name: _('Suono di avviso')});
        avviso.connect('clicked', () => {
            this._azioni.chiudi();
            apriImpostazioniAudio();
        });
        metti(this._corpo, avviso, 21, 682, 515, 48);
        this._riga(738, _('Suoni degli eventi'), 'event-sounds');
    }

    _riga(y, nome, chiave) {
        const acceso = this._suono.get_boolean(chiave);
        const dentro = new St.Widget({width: 515, height: 48});
        metti(dentro, testo('frentani-chiaro', nome), 13, 16, 400, 17);
        const levetta = metti(dentro, new St.Widget({
            style_class: `frentani-scorri ${acceso ? 'acceso' : ''}`}), 458, 12, 44, 24);
        metti(levetta, new St.Widget({style_class: 'frentani-scorri-pallino'}),
            acceso ? 23 : 3, 3, 18, 18);
        const riga = new St.Button({
            name: `frentani-riga-${chiave}`, style_class: 'frentani-riga-audio',
            child: dentro, can_focus: true, accessible_name: nome});
        riga.accessible_role = Atk.Role.TOGGLE_BUTTON;
        riga.checked = acceso;
        riga.connect('clicked', () => this._suono.set_boolean(chiave, !acceso));
        metti(this._corpo, riga, 21, y, 515, 48);
    }
}

export function paginaAudio(qs, azioni) {
    return new CentroAudio(qs._volumeOutput.quickSettingsItems[0],
        qs._volumeInput?.quickSettingsItems[0], azioni).actor;
}
