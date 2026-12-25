// Il servizio di GNOME che sta fra le app e la Shell, più il segnale NotificationReplied.
import Gio from 'gi://Gio';

Gio.Resource.load('/usr/share/gnome-shell/org.gnome.Shell.Notifications.src.gresource')._register();
const {DBusService} = await import('resource:///org/gnome/Shell/Notifications/js/dbusService.js');
const {NotificationDaemon} = await import('resource:///org/gnome/Shell/Notifications/js/notificationDaemon.js');

class ConRisposta extends NotificationDaemon {
    constructor() {
        super();
        Gio.DBus.session.signal_subscribe('org.gnome.Shell', 'org.freedesktop.Notifications',
            'NotificationReplied', '/org/freedesktop/Notifications', null, Gio.DBusSignalFlags.NONE,
            (_bus, _da, _posto, _interfaccia, _nome, valori) => {
                const [id] = valori.deepUnpack();
                this._emitSignal(this._activeNotifications.get(id), 'NotificationReplied', valori);
            });
    }
}

await new DBusService('org.gnome.Shell.Notifications', new ConRisposta()).runAsync();
