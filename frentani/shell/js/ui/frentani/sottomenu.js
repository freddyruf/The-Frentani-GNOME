// Sottomenu del centro di controllo: Wi-Fi 41:1618, password 41:1666, Bluetooth 41:1682,
// Rete 41:1716, VPN 41:1751, app in background 41:1828. Gli elenchi e le azioni sono quelli
// degli interruttori di GNOME; ogni pagina è una funzione che si ridisegna quando cambiano.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import NM from 'gi://NM';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from '../main.js';
import {Slider} from '../slider.js';
import * as Util from '../../misc/util.js';

import {comandoImporta, ordinaReti, passwordValida, sottotitoloRete} from './controllo-logica.js';
import {pagina, riga} from './pagine.js';
import {fondoMetallo, metti, pulsante, testo} from './pezzi.js';
import {_, formato} from './testi.js';

const LARGA = 420;
const PUNTO = '•'.codePointAt(0);

const errore = (nome, messaggio) => Main.notifyError(nome, messaggio);

// ---- Wi-Fi

const TIPI = NM.UtilsSecurityType;
const AZIENDALI = [TIPI.WPA_ENTERPRISE, TIPI.WPA2_ENTERPRISE, TIPI.WPA3_SUITE_B_192, TIPI.LEAP, TIPI.DYNAMIC_WEP];

function leggiReti(toggle) {
    return [...toggle._items].flatMap(([device, voce]) => [...voce._networkItems.keys()].map(rete => ({
        nome: rete.name, segnale: rete.signal_strength, attiva: rete.is_active, protetta: rete.secure,
        collega: rete.is_active && device.state > NM.DeviceState.DISCONNECTED && device.state < NM.DeviceState.ACTIVATED,
        nota: rete.hasConnections(), icona: rete.icon_name, rete, device,
    })));
}

function tipoPassword({rete}) {
    if (rete._securityType === TIPI.STATIC_WEP)
        return 'wep';
    // Rete mista WPA2/WPA3: con wpa-psk NetworkManager sceglie da sé la migliore.
    const mista = rete._bestAp?.rsn_flags & NM['80211ApSecurityFlags'].KEY_MGMT_PSK;
    return rete._securityType === TIPI.SAE && !mista ? 'sae' : 'wpa';
}

// Se NetworkManager richiede la password appena data, era sbagliata: lo dice il campo,
// senza aprire la finestra di GNOME sopra il pannello.
let inCorso = null;
function ascoltaRichieste() {
    const agente = Main.componentManager._allComponents.networkAgent;
    if (!agente || agente.frentani)
        return;
    agente.frentani = true;
    for (const metodo of ['_handleRequest', '_showNotification']) {
        const originale = agente[metodo].bind(agente);
        agente[metodo] = (richiesta, connessione, ...altro) => {
            if (inCorso?.uuid !== connessione.get_uuid()) {
                originale(richiesta, connessione, ...altro);
                return;
            }
            inCorso.sbagliata = true;
            agente._native.respond(richiesta, Shell.NetworkAgentResponse.USER_CANCELED);
        };
    }
}

function collega(client, {device, ap, ssid, nome, tipo, password, nascosta}) {
    ascoltaRichieste();
    const uuid = NM.utils_uuid_generate();
    const connessione = NM.SimpleConnection.new();
    const generale = new NM.SettingConnection({id: nome, uuid, type: '802-11-wireless'});
    if (client.get_permission_result(NM.ClientPermission.SETTINGS_MODIFY_SYSTEM) !== NM.ClientPermissionResult.YES)
        generale.add_permission('user', GLib.get_user_name(), null);
    connessione.add_setting(generale);
    connessione.add_setting(new NM.SettingWireless({ssid, hidden: !!nascosta}));
    if (password) {
        const chiave = new NM.SettingWirelessSecurity({
            key_mgmt: {wep: 'none', sae: 'sae', wpa: 'wpa-psk'}[tipo]});
        if (tipo === 'wep')
            chiave.set_wep_key(0, password);
        else
            chiave.psk = password;
        connessione.add_setting(chiave);
    }
    const prova = inCorso = {uuid, sbagliata: false};
    return new Promise((bene, male) => client.add_and_activate_connection_async(connessione, device,
        ap?.get_path() ?? null, null, (_c, esito) => {
            let attiva;
            try {
                attiva = client.add_and_activate_connection_finish(esito);
            } catch (e) {
                male(e);
                return;
            }
            const id = attiva.connect('state-changed', (_a, stato, motivo) => {
                if (stato !== NM.ActiveConnectionState.ACTIVATED && stato !== NM.ActiveConnectionState.DEACTIVATED)
                    return;
                attiva.disconnect(id);
                if (stato === NM.ActiveConnectionState.ACTIVATED) {
                    bene();
                    return;
                }
                // Una connessione mai riuscita non deve restare fra quelle conosciute.
                attiva.connection?.delete_async(null, null);
                const motivi = NM.ActiveConnectionStateReason;
                male(new Error(prova.sbagliata || motivo === motivi.NO_SECRETS || motivo === motivi.LOGIN_FAILED
                    ? _('Password non corretta') : _('Non riesco a collegarmi a questa rete')));
            });
        }));
}

function paginaPassword(client, dati, collegaRete) {
    return azioni => {
        const {nascosta} = dati;
        const contenitore = new St.Widget({name: 'frentani-sottomenu', reactive: true});
        const fondo = metti(contenitore, fondoMetallo(), 0, 0);
        metti(contenitore, testo('frentani-titolo-piccolo', nascosta ? _('Rete nascosta') : _('Password')), 21, 14, 378, 34);
        const spiega = metti(contenitore, testo('frentani-spiega', nascosta
            ? _('Scrivi il nome della rete e, se serve, la password.')
            : formato(_('La rete «{}» richiede una password.'), dati.nome)), 21, 64, 378, 18);
        let y = 90;
        const nuovoCampo = (nome, params = {}) => {
            const campo = metti(contenitore, new St.Entry({style_class: 'frentani-campo', can_focus: true,
                hint_text: nome, accessible_name: nome, ...params}), 21, y, 378, 40);
            y += 51;
            return campo;
        };
        const nomeRete = nascosta ? nuovoCampo(_('Nome della rete')) : null;
        const campo = nuovoCampo(_('Password'), {input_purpose: Clutter.InputContentPurpose.PASSWORD});
        campo.clutter_text.password_char = PUNTO;
        let visibile = false;
        const mostra = riga({nome: _('Mostra password'), acceso: false, fai: () => {
            visibile = !visibile;
            campo.clutter_text.password_char = visibile ? 0 : PUNTO;
            mostra.checked = visibile;
        }});
        metti(contenitore, mostra, 13, y, 394, 44);
        y += 54;
        metti(contenitore, pulsante('frentani-azione frentani-basso', _('Annulla'), azioni.precedente), 21, y, 185, 40);
        const vai = metti(contenitore, pulsante('frentani-azione frentani-basso frentani-principale', _('Connetti'),
            () => prova()), 214, y, 185, 40);
        fondo.set_size(LARGA, y + 63);
        contenitore.set_size(LARGA, y + 63);

        let occupato = false;
        const pronto = () => !occupato && (nascosta
            ? nomeRete.text.length > 0 && (!campo.text || passwordValida(campo.text, 'wpa'))
            : passwordValida(campo.text, dati.tipo));
        const aggiorna = () => {
            vai.reactive = vai.can_focus = pronto();
            vai.opacity = pronto() ? 255 : 128;
        };
        const prova = async () => {
            if (!pronto())
                return;
            occupato = true;
            aggiorna();
            spiega.remove_style_class_name('frentani-errore');
            spiega.text = _('Connessione…');
            let vivo = true;
            contenitore.connect('destroy', () => (vivo = false));
            try {
                await collegaRete(client, {...dati, password: campo.text, tipo: dati.tipo ?? 'wpa',
                    ...nascosta ? {nome: nomeRete.text, ssid: new GLib.Bytes(new TextEncoder().encode(nomeRete.text))} : {}});
                if (vivo)
                    azioni.precedente();
            } catch (e) {
                if (!vivo)
                    return;
                occupato = false;
                spiega.text = e.message;
                spiega.add_style_class_name('frentani-errore');
                campo.grab_key_focus();
                aggiorna();
            }
        };
        for (const c of [nomeRete, campo].filter(x => x)) {
            c.clutter_text.connect('text-changed', aggiorna);
            c.clutter_text.connect('activate', () => prova());
        }
        aggiorna();
        contenitore.primo = nomeRete ?? campo;
        return contenitore;
    };
}

// Domanda breve sullo stesso metallo: titolo, frase, Annulla e l'azione.
function paginaDomanda(titolo, frase, azione, fai) {
    return azioni => {
        const contenitore = new St.Widget({name: 'frentani-sottomenu', reactive: true});
        metti(contenitore, fondoMetallo(), 0, 0, LARGA, 159);
        metti(contenitore, testo('frentani-titolo-piccolo', titolo), 21, 14, 378, 34);
        metti(contenitore, testo('frentani-spiega', frase), 21, 64, 378, 18);
        metti(contenitore, pulsante('frentani-azione frentani-basso', _('Annulla'), azioni.precedente), 21, 96, 185, 40);
        contenitore.primo = metti(contenitore, pulsante('frentani-azione frentani-basso frentani-principale', azione, () => {
            fai();
            azioni.precedente();
        }), 214, 96, 185, 40);
        contenitore.set_size(LARGA, 159);
        return contenitore;
    };
}

export function paginaWifi(toggle, cambia, collegaRete = collega) {
    return azioni => {
        const client = toggle._client;
        const premi = r => {
            if (r.attiva) {
                azioni.vai(paginaDomanda(r.nome, _('Sei collegato a questa rete.'), _('Disconnetti'),
                    () => client.deactivate_connection_async(r.device.active_connection, null, null)));
            } else if (r.nota || !r.protetta) {
                r.rete.activate();
            } else if (AZIENDALI.includes(r.rete._securityType)) {
                azioni.chiudi();
                r.rete.activate();
            } else {
                azioni.vai(paginaPassword(client, {nome: r.nome, device: r.device, ap: r.rete._bestAp,
                    ssid: r.rete._ssid, tipo: tipoPassword(r)}, collegaRete));
            }
        };
        azioni.segui(client, 'notify::wireless-enabled', azioni.ridisegna);
        for (const [device, voce] of toggle._items) {
            for (const segnale of ['access-point-added', 'access-point-removed', 'state-changed',
                'notify::active-access-point', 'notify::available-connections'])
                azioni.segui(device, segnale, azioni.ridisegna);
            for (const rete of voce._networkItems.keys())
                azioni.segui(rete, 'notify::icon-name', azioni.ridisegna);
        }
        const acceso = !!client?.wireless_enabled;
        const reti = acceso ? ordinaReti(leggiReti(toggle)) : [];
        const righe = reti.map(r => riga({nome: r.nome, sotto: sottotitoloRete(r), icona: r.icona,
            scelta: r.attiva && !r.collega, fai: () => premi(r)}));
        const [device] = toggle._items.keys();
        if (acceso && device) {
            righe.push(riga({nome: _('Rete nascosta…'), icona: 'list-add-symbolic', freccia: true,
                fai: () => azioni.vai(paginaPassword(client, {nascosta: true, device}, collegaRete))}));
        }
        return pagina(_('Wi-Fi'), azioni, {
            testa: riga({nome: _('Wi-Fi'), icona: 'network-wireless-symbolic', acceso, fai: () => cambia(toggle)}),
            righe,
            nota: !acceso ? _('Accendi il Wi-Fi per vedere le reti.') : reti.length ? null : _('Cerco le reti…'),
            collegamento: [_('Impostazioni Wi-Fi'), 'gnome-wifi-panel.desktop'],
        });
    };
}

// ---- Bluetooth

export function paginaBluetooth(toggle, cambia) {
    const stati = new Map();
    return azioni => {
        const client = toggle._client;
        azioni.segui(client, 'devices-changed', azioni.ridisegna);
        azioni.segui(client, 'notify::active', azioni.ridisegna);
        const dispositivi = [...client.getDevices()].sort((a, b) =>
            b.connected - a.connected || a.alias.localeCompare(b.alias));
        const righe = dispositivi.map(d => {
            const chiave = d.get_object_path();
            azioni.segui(d, 'notify::battery-percentage', azioni.ridisegna);
            const batteria = d.connected && d.battery_percentage > 0 ? formato(_(' · batteria {}%'), Math.round(d.battery_percentage)) : '';
            const vuole = d.connected ? _('Disconnetti') : _('Connetti');
            const stato = stati.get(chiave);
            const prova = async () => {
                if (stati.get(chiave) === 'lavora')
                    return;
                const prima = d.connected;
                stati.set(chiave, 'lavora');
                azioni.ridisegna();
                await client.toggleDevice(d);
                stati.set(chiave, d.connected === prima ? 'errore' : null);
                azioni.ridisegna();
            };
            return riga({
                nome: d.alias, icona: 'bluetooth-active-symbolic', scelta: d.connected && !stato, chiave,
                sotto: stato === 'lavora' ? d.connected ? _('Disconnessione…') : _('Connessione…')
                    : stato === 'errore' ? _('Non risponde: è acceso e vicino?')
                        : d.connected ? formato(_('Connesso{}'), batteria) : _('Associato'),
                destra: d.connected || stato === 'lavora' ? null : _('Connetti'),
                detto: `${vuole} ${d.alias}`, fai: () => prova().catch(logError),
            });
        });
        return pagina(_('Bluetooth'), azioni, {
            testa: riga({nome: _('Bluetooth'), icona: 'bluetooth-active-symbolic', acceso: !!client.active,
                fai: () => cambia(toggle)}),
            righe,
            nota: righe.length ? null : client.active ? _('Nessun dispositivo associato.')
                : _('Accendi il Bluetooth per vedere i dispositivi.'),
            collegamento: [_('Impostazioni Bluetooth'), 'gnome-bluetooth-panel.desktop'],
        });
    };
}

// ---- Rete e VPN

const PROXY = {none: _('Disattivato'), auto: _('Automatico'), manual: _('Manuale')};
const impostazioniRete = [_('Impostazioni di rete'), 'gnome-network-panel.desktop'];

export function paginaRete(indicatore, cambia) {
    const proxy = new Gio.Settings({schema_id: 'org.gnome.system.proxy'});
    return azioni => {
        const cavi = [...indicatore?._wiredToggle?._items ?? []];
        const vpn = indicatore?._vpnToggle;
        const righe = cavi.map(([device, voce]) => {
            azioni.segui(device, 'state-changed', azioni.ridisegna);
            azioni.segui(device, 'notify::carrier', azioni.ridisegna);
            const attiva = device.state === NM.DeviceState.ACTIVATED;
            const lavora = device.state > NM.DeviceState.DISCONNECTED && !attiva;
            return riga({
                nome: cavi.length > 1 ? voce.name : _('Ethernet'), icona: 'network-wired-symbolic',
                acceso: attiva || lavora,
                sotto: attiva ? formato(_('Connessa{}'), device.speed ? formato(_(' · {} Mb/s'), device.speed) : '')
                    : lavora ? _('Connessione…') : device.carrier ? _('Disconnessa') : _('Cavo scollegato'),
                fai: device.carrier || attiva ? () => voce.activate() : null,
            });
        });
        azioni.segui(proxy, 'changed::mode', azioni.ridisegna);
        azioni.segui(vpn?._client, 'notify::active-connections', azioni.ridisegna);
        const attive = [...vpn?._items?.values() ?? []].filter(v => v.is_active).map(v => v.name);
        if (vpn?._client) {
            righe.push(riga({nome: 'VPN', icona: 'network-vpn-symbolic', sotto: attive.join(', ') || _('Nessuna attiva'),
                freccia: true, fai: () => azioni.vai(paginaVpn(vpn, cambia))}));
        }
        righe.push(riga({nome: _('Proxy'), icona: 'preferences-system-network-proxy-symbolic', freccia: true,
            sotto: PROXY[proxy.get_string('mode')], fai: () => azioni.impostazioni(impostazioniRete[1])}));
        return pagina(_('Rete'), azioni, {righe, collegamento: impostazioniRete});
    };
}

// La scelta del file passa dal portale: la Shell non può aprire finestre GTK sue.
function scegliFile() {
    const gettone = `frentani${GLib.random_int()}`;
    const posto = `/org/freedesktop/portal/desktop/request/${
        Gio.DBus.session.unique_name.slice(1).replaceAll('.', '_')}/${gettone}`;
    return new Promise((bene, male) => {
        const id = Gio.DBus.session.signal_subscribe('org.freedesktop.portal.Desktop',
            'org.freedesktop.portal.Request', 'Response', posto, null, Gio.DBusSignalFlags.NONE,
            (_b, _m, _p, _i, _s, dati) => {
                Gio.DBus.session.signal_unsubscribe(id);
                const [esito, risultati] = dati.recursiveUnpack();
                bene(esito === 0 ? risultati.uris[0] : null);
            });
        Gio.DBus.session.call('org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop',
            'org.freedesktop.portal.FileChooser', 'OpenFile', new GLib.Variant('(ssa{sv})', ['', _('Importa una VPN'), {
                handle_token: new GLib.Variant('s', gettone),
                filters: new GLib.Variant('a(sa(us))', [[_('OpenVPN e WireGuard'), [[0, '*.ovpn'], [0, '*.conf']]]]),
            }]), null, Gio.DBusCallFlags.NONE, -1, null, (bus, esito) => {
                try {
                    bus.call_finish(esito);
                } catch (e) {
                    Gio.DBus.session.signal_unsubscribe(id);
                    male(e);
                }
            });
    });
}

async function importaVpn() {
    const indirizzo = await scegliFile();
    if (!indirizzo)
        return;
    const file = Gio.File.new_for_uri(indirizzo);
    const [, contenuto] = file.load_contents(null);
    const comando = comandoImporta(file.get_path(), new TextDecoder().decode(contenuto));
    if (!comando)
        throw new Error(_('Il file non è di OpenVPN né di WireGuard.'));
    const processo = Gio.Subprocess.new(comando, Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_PIPE);
    await new Promise((bene, male) => processo.communicate_utf8_async(null, null, (_p, esito) => {
        const [, , errori] = processo.communicate_utf8_finish(esito);
        if (processo.get_successful())
            bene();
        else
            male(new Error(errori.trim()));
    }));
    Main.notify('VPN importata', formato(_('La trovi nel centro di controllo, in Rete: {}'), file.get_basename()));
}

export function paginaVpn(toggle, _cambia, importa = importaVpn) {
    return azioni => {
        azioni.segui(toggle._client, 'notify::active-connections', azioni.ridisegna);
        azioni.segui(toggle._client, 'connection-added', azioni.ridisegna);
        azioni.segui(toggle._client, 'connection-removed', azioni.ridisegna);
        const righe = [...toggle._items.values()].map(v => {
            azioni.segui(v, 'notify::icon-name', azioni.ridisegna);
            return riga({nome: v.name, icona: 'network-vpn-symbolic', acceso: v.is_active,
                sotto: v.state === NM.ActiveConnectionState.ACTIVATING ? _('Connessione…')
                    : v.is_active ? _('Attiva') : _('Disattivata'),
                fai: () => v.activate()});
        });
        righe.push(riga({nome: _('Importa da file…'), icona: 'list-add-symbolic', fai: () => {
            azioni.chiudi();
            importa().catch(e => errore(_('VPN non importata'), e.message));
        }}));
        return pagina('VPN', azioni, {righe, collegamento: [_('Impostazioni VPN'), impostazioniRete[1]]});
    };
}

// ---- App in background

const ATTESA_CHIUSURA = 5000;

export function paginaSfondo(toggle, forza = id => Util.trySpawn(['flatpak', 'kill', id])) {
    const stati = new Map();
    return azioni => {
        azioni.segui(toggle._proxy, 'g-properties-changed', azioni.ridisegna);
        const righe = toggle._appsSection._getMenuItems().map(voce => {
            const {app} = voce;
            const id = app.get_id();
            const stato = stati.get(id);
            const chiudi = () => {
                if (stato === 'forza') {
                    try {
                        forza(id.replace(/\.desktop$/, ''));
                    } catch (e) {
                        errore(app.get_name(), e.message);
                    }
                    return;
                }
                stati.set(id, 'chiude');
                // Prima si chiede all'app; se dopo cinque secondi c'è ancora, si può forzare.
                app.activate_action('quit', null, 0, -1, null).catch(() => {});
                GLib.timeout_add_once(GLib.PRIORITY_DEFAULT, ATTESA_CHIUSURA, () => {
                    stati.set(id, 'forza');
                    azioni.ridisegna();
                });
                azioni.ridisegna();
            };
            return riga({nome: app.get_name(), gicon: app.get_icon(), sotto: voce.message || _('In esecuzione in background'),
                chiave: id, fai: () => {
                    azioni.chiudi();
                    Main.overview.hide();
                    app.activate();
                },
                tasto: stato === 'chiude' ? {nome: _('Chiusura…')}
                    : {nome: stato === 'forza' ? _('Forza la chiusura') : _('Chiudi'), fai: chiudi}});
        });
        return pagina(_('In background'), azioni, {righe, nota: righe.length ? null : _('Nessuna app in background.'),
            collegamento: [_('Impostazioni app'), 'gnome-applications-panel.desktop']});
    };
}

// ---- Cursori: più schermi, tastiera

function rigaCursore(nome, valore, scrivi) {
    const scatola = new St.Widget({name: 'frentani-voce', style_class: 'frentani-riga', width: 394, height: 55});
    metti(scatola, testo('frentani-nome', nome), 13, 19, 130, 17);
    const cursore = new Slider(valore);
    cursore.add_style_class_name('frentani-cursore');
    cursore.accessible_name = nome;
    metti(scatola, cursore, 143, 10, 190, 34);
    const numero = metti(scatola, testo('frentani-data'), 343, 19, 45, 17);
    const aggiorna = () => (numero.text = `${Math.round(cursore.value * 100)}%`);
    cursore.connect('notify::value', () => {
        aggiorna();
        scrivi(cursore.value);
    });
    aggiorna();
    return scatola;
}

export function paginaLuminosita() {
    return azioni => pagina(_('Luminosità'), azioni, {
        righe: Main.brightnessManager.scales.map(s => rigaCursore(s.name, s.value, v => (s.value = v))),
        collegamento: [_('Impostazioni schermi'), 'gnome-display-panel.desktop'],
    });
}

export function paginaTastiera(toggle) {
    const {_proxy: proxy} = toggle;
    return azioni => {
        const passi = proxy.Steps;
        const livelli = passi === 2 ? [_('Spenta'), _('Accesa')] : [_('Spenta'), _('Bassa'), _('Alta')];
        // Fino a tre livelli si sceglie, oltre si regola: come in GNOME.
        const righe = passi >= 4 ? [rigaCursore(_('Tastiera'), proxy.Brightness / 100,
            v => (proxy.Brightness = Math.round(v * 100)))]
            : livelli.map((nome, i) => riga({nome, scelta: Math.round(proxy.Brightness * (passi - 1) / 100) === i, fai: () => {
                proxy.Brightness = Math.round(100 * i / (passi - 1));
                azioni.ridisegna();
            }}));
        return pagina(_('Tastiera'), azioni, {righe});
    };
}
