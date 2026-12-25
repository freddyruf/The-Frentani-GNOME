// App di prova: ogni attivazione apre una finestra in più.
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk?version=4.0';

const app = new Gtk.Application({application_id: 'org.frentani.Prova'});
let numero = 0;
app.connect('activate', () => new Gtk.ApplicationWindow({
    application: app, title: `Prova ${++numero}`,
}).present());
// Come le app vere: l'azione "nuova finestra" che il dock usa.
const nuova = new Gio.SimpleAction({name: 'new-window'});
nuova.connect('activate', () => app.activate());
app.add_action(nuova);
app.run([]);
