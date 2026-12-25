"""Gira dentro Accesso alla rete, con una pagina servita da qui e mai da fuori."""
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from gi.repository import Gio

PAGINA = b"""<!doctype html><meta charset=utf-8><title>Rete</title><body style="margin:0;font-family:Inter Variable">
<h1 style="background:#24427a;color:#efeadc;padding:30px 34px;margin:0;font:24px Allerta Stencil">Wi-Fi della biblioteca</h1>
<form action=/entra style="padding:21px 34px">Per navigare inserisci il numero della tua tessera.<p>
<input name=n autofocus placeholder="Numero tessera"><button>Entra in rete</button></form>"""


class Risponde(BaseHTTPRequestHandler):
    def do_GET(self):
        vecchio = self.path == '/scarica'
        self.send_response(200)
        self.send_header('Content-Type', 'application/zip' if vecchio else 'text/html')
        self.end_headers()
        self.wfile.write(b'PK' if vecchio else PAGINA if self.path != '/entra?n=7' else b'<title>Dentro</title>Fatto')

    def log_message(self, *_):
        pass


def prova(app, b):
    e = b.esito
    app.hold()
    servizio = HTTPServer(('127.0.0.1', 0), Risponde)
    threading.Thread(target=servizio.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{servizio.server_port}'
    app.open([Gio.File.new_for_uri('file:///etc/hostname')], '')
    e['solo web'] = app.get_active_window() is None
    app.open([Gio.File.new_for_uri(base + '/')], '')
    f = app.get_windows()[0]
    yield lambda: f.pagina.get_title() == 'Rete'
    e['indirizzo'] = f.indirizzo.get_text().startswith('127.0.0.1:') and f.segno.get_visible()
    fine = time.monotonic() + 1
    yield lambda: time.monotonic() > fine
    b.foto('rete')
    f.pagina.load_uri(base + '/scarica')
    fine = time.monotonic() + 1
    yield lambda: time.monotonic() > fine
    e['non scarica'] = [f.vista.get_visible_child_name(), f.pagina.get_title()]
    f.pagina.load_uri(base + '/entra?n=7')
    yield lambda: f.pagina.get_title() == 'Dentro'
    servizio.shutdown()
    servizio.server_close()
    f.pagina.load_uri(base + '/')
    yield lambda: f.vista.get_visible_child_name() == 'errore'
    b.foto('errore-rete')
    e['errore'] = b.scritte()

    class Rete:
        def get_connectivity(self):
            return Gio.NetworkConnectivity.FULL

        def disconnect(self, _n):
            pass
    f.rete = Rete()
    f._rete()
    yield lambda: not app.get_windows()
    e['chiusa'] = True
