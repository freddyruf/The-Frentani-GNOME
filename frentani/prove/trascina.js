// Una finestra da cui trascinare un file: gjs -m trascina.js <file>
import Gdk from 'gi://Gdk?version=4.0';
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk?version=4.0';
import System from 'system';

const file = Gio.File.new_for_path(System.programArgs[0]);
const app = new Gtk.Application({application_id: 'org.frentani.Trascina'});
app.connect('activate', () => {
    const presa = new Gtk.Label({label: 'trascinami', hexpand: true, vexpand: true});
    const sorgente = new Gtk.DragSource({actions: Gdk.DragAction.COPY});
    sorgente.set_content(Gdk.ContentProvider.new_for_bytes('text/uri-list',
        new TextEncoder().encode(`${file.get_uri()}\r\n`)));
    presa.add_controller(sorgente);
    new Gtk.ApplicationWindow({application: app, title: 'trascina', default_width: 500, default_height: 300,
        child: presa}).present();
});
app.run([]);
