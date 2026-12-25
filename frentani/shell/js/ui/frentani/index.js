import {sistemaGiradischi} from './giradischi.js';
import {sistemaAttivita} from './attivita.js';
import {sistemaNotifiche} from './notifiche.js';
import {riprendiMixer} from './mixer.js';
import {sistemaDispositivi} from './dispositivi.js';
import {sistemaConferme} from './conferme.js';
import {ascoltaMessaggi} from './messaggio.js';
import {sistemaDialoghi} from './dialoghi.js';
import {sostituisciFinestrella} from './finestrella.js';
// Punto di ingresso: chiamato una volta da main.js dopo la Shell di base.
import {creaBarra} from './barra.js';
import {avviaDock} from './docks.js';
import {sistemaFileTrascinati} from './file-trascinati.js';
import {sistemaAnteprime} from './anteprime.js';
import {sistemaCambio} from './cambio.js';
import {sistemaRicerca} from './ricerca.js';
import {sistemaEmoji} from './emoji.js';
import {sistemaCattura} from './cattura.js';
import {sistemaIndicatori} from './indicatori.js';
import {sistemaLingua} from './lingua.js';
import {sistemaLibreria} from './libreria.js';
import {sistemaAccessibilita, sistemaSegnoAvvisi, sistemaSottomenu, sistemaVolumeInBarra} from './menu-barra.js';
import {sistemaMenuApp} from './menu-app.js';
import {sistemaTastiera} from './tastiera.js';
import {ordinaStato} from './stato.js';
import {seguiMisure} from './scala.js';

export function enable({panel, layoutManager, sessionMode, overview}) {
    seguiMisure();

    sistemaDispositivi();
    sistemaConferme();
    ascoltaMessaggi();
    sistemaDialoghi();
    sostituisciFinestrella();
    riprendiMixer();
    sistemaNotifiche();
    sistemaAttivita();
    sistemaAnteprime();
    sistemaRicerca();
    sistemaCambio();
    sistemaGiradischi();
    creaBarra({panel, layoutManager});
    sistemaLibreria(layoutManager);
    const spazioInBasso = avviaDock(layoutManager);
    sistemaFileTrascinati();
    ordinaStato(panel.statusArea.quickSettings);
    sistemaEmoji();
    sistemaSottomenu();
    sistemaMenuApp();
    sistemaIndicatori(panel);
    sistemaLingua();
    sistemaCattura();
    sistemaTastiera();
    sistemaAccessibilita();
    sistemaSegnoAvvisi();
    sistemaVolumeInBarra(panel.statusArea.quickSettings);

    // In Attività resta il nostro dock: quello di GNOME va tenuto nascosto.
    // La disposizione di Attività legge l'altezza del dash anche quando è
    // nascosto: gli facciamo chiedere lo spazio del nostro dock.
    const {dash} = overview;
    // Nascosto le sue icone non hanno mai uno stile e il ridimensionamento fallirebbe.
    dash._adjustIconSize = () => {};
    dash.get_preferred_height = () => [spazioInBasso(), spazioInBasso()];
    dash.hide();
    dash.connect('notify::visible', () => dash.visible && dash.hide());

    // All'accesso si parte dalla scrivania, non da Attività.
    const panoramica = sessionMode.hasOverview;
    sessionMode.hasOverview = false;
    layoutManager.connect('startup-complete', () => {
        sessionMode.hasOverview = panoramica;
    });
}
