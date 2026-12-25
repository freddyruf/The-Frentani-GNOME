"""Quello che la Libreria ricorda: giochi, posti, targa. SQLite in $XDG_DATA_HOME/la-mia-libreria."""
import json
import shutil
import sqlite3
import time
from dataclasses import asdict, fields, replace
from pathlib import Path

from .disposizione import Posto
from .sorgenti import Gioco

# Campi che l'archivio non deve prendere dalla sorgente quando rilegge un gioco.
MIEI = ('copertina_mia', 'descrizione', 'nascosto')


class Archivio:
    def __init__(self, file):
        self.file = Path(file)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._apri()
        except sqlite3.DatabaseError:
            # Rovinato: si mette da parte, non si cancella.
            self.file.rename(self.file.with_name(f'{self.file.name}.rovinato-{int(time.time())}'))
            self._apri()

    def _apri(self):
        self.db = sqlite3.connect(self.file)
        try:
            with self.db:
                self.db.execute('CREATE TABLE IF NOT EXISTS giochi (id TEXT PRIMARY KEY, dati TEXT NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS posti (id TEXT PRIMARY KEY, dati TEXT NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS valori (nome TEXT PRIMARY KEY, valore TEXT)')
            self.giochi = {id_: self._gioco(dati) for id_, dati in self.db.execute('SELECT id, dati FROM giochi')}
        except sqlite3.DatabaseError:
            self.db.close()
            raise

    @staticmethod
    def _gioco(dati):
        noti = {f.name for f in fields(Gioco)}
        return Gioco(**{k: v for k, v in json.loads(dati).items() if k in noti})

    def chiudi(self):
        self.db.close()

    def __getitem__(self, nome):
        riga = self.db.execute('SELECT valore FROM valori WHERE nome = ?', (nome,)).fetchone()
        return riga and riga[0]

    def __setitem__(self, nome, valore):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO valori VALUES (?, ?)', (nome, valore))

    # ---- giochi ----

    def salva(self, *giochi):
        with self.db:
            for g in giochi:
                self.giochi[g.id] = g
                self.db.execute('INSERT OR REPLACE INTO giochi VALUES (?, ?)', (g.id, json.dumps(asdict(g))))

    def sullo_scaffale(self):
        return [g for g in self.giochi.values() if g.presente and not g.nascosto]

    def nascosti(self):
        return [g.id for g in self.giochi.values() if g.nascosto]

    def nascondi(self, id_):
        self.salva(replace(self.giochi[id_], nascosto=True, presente=False))

    def rimetti_nascosti(self):
        self.salva(*(replace(self.giochi[i], nascosto=False) for i in self.nascosti()))

    def aggiorna(self, esiti):
        """Confronta con quello che c'è sul disco. Restituisce gli id (nuovi, tornati, spariti)."""
        trovati = {g.id: g for e in esiti.values() for g in e.giochi}
        for g in self.giochi.values():
            if g.sorgente == 'mano' and shutil.which(g.comando[0]):
                trovati[g.id] = g
        in_errore = {nome for nome, e in esiti.items() if e.stato == 'errore'}
        nuovi, tornati, spariti, cambiati = [], [], [], []
        for id_, g in trovati.items():
            vecchio = self.giochi.get(id_)
            if vecchio and vecchio.nascosto:
                continue
            if not vecchio:
                nuovi.append(id_)
            else:
                g = replace(g, presente=True, **{c: getattr(vecchio, c) for c in MIEI})
                # Le sorgenti senza contatore tengono quello della Libreria.
                g.minuti, g.ultima = max(g.minuti, vecchio.minuti), max(g.ultima, vecchio.ultima)
                g.sviluppatore, g.spazio = g.sviluppatore or vecchio.sviluppatore, g.spazio or vecchio.spazio
                if not vecchio.presente:
                    tornati.append(id_)
            if g != vecchio:
                cambiati.append(g)
        for id_, g in self.giochi.items():
            if g.presente and id_ not in trovati and g.sorgente not in in_errore:
                spariti.append(id_)
                cambiati.append(replace(g, presente=False))
        self.salva(*cambiati)
        return nuovi, tornati, spariti

    # ---- posti ----

    def posti(self):
        """{} se non è mai stato salvato niente."""
        return {id_: Posto(**json.loads(dati)) for id_, dati in self.db.execute('SELECT id, dati FROM posti')}

    def salva_posti(self, disposizione):
        with self.db:
            self.db.execute('DELETE FROM posti')
            self.db.executemany('INSERT INTO posti VALUES (?, ?)',
                                [(p.id, json.dumps(asdict(p))) for p in disposizione.posti.values()])
