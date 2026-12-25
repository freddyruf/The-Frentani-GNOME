// Una finestra con un campo di testo: il titolo ripete quello che c'è scritto.
// Con "app" si presenta come un'app GTK vera.
import GLib from 'gi://GLib';
import Gtk from 'gi://Gtk?version=4.0';

function apri(application = null) {
    const campo = new Gtk.Entry({margin_start: 21, margin_end: 21, valign: Gtk.Align.CENTER});
    const finestra = new Gtk.Window({child: campo, default_width: 600, default_height: 300, application});
    campo.connect('changed', () => (finestra.title = `campo:${campo.text}`));
    campo.text = 'ciao ';
    finestra.present();
    campo.grab_focus();
    campo.set_position(-1);
}

if (ARGV.includes('app')) {
    const app = new Gtk.Application({application_id: 'org.frentani.Campo'});
    app.connect('activate', () => apri(app));
    app.run([]);
} else {
    Gtk.init();
    apri();
    new GLib.MainLoop(null, false).run();
}
