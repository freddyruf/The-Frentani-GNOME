# Desktop Frentani: cosa è disegnato e cosa no

Stato al 23/12/2026. File Figma "Desktop Frentani".
Come costruirlo: [Specifiche/00-LEGGIMI-PRIMA.md](Specifiche/00-LEGGIMI-PRIMA.md).
Le finestre di Impostazioni e Shell sono state confrontate per nome con i file di GNOME 50.1 installati su questo computer; il contenuto è stato confrontato solo per alcuni pannelli. L'elenco delle funzioni delle altre app è stato compilato a memoria.

## Disegnato

| Pagina | Contenuto |
|---|---|
| 09 · Shell, centro di controllo e Impostazioni | tutto il prototipo, compresi File e Libreria giochi |

Nella pagina 09:

- **Shell:** centro di controllo, centro audio (cavi da collegare ai dispositivi, uscita con mixer Neutro, Rock e Ambient, volume delle app), finestrella del volume da tastiera, spegnimento, centro notifiche (si apre dall'ora), attività, griglia app (due pagine), ricerca, blocco e accesso.
- **Scrivania e finestre:** icone sulla scrivania, affiancamento, app in background, aree di lavoro, lingua tastiera, emoji, tastiera su schermo, menu del tasto destro.
- **Finestre di sistema:** cambio schermo (Super+P, tasto 7), dispositivo audio collegato (8), blocco delle scorciatoie (9), tasti permanenti (0), tasti lenti, benvenuto, menu accessibilità e installazione di un'estensione (dall'indice; il benvenuto anche alla fine del primo avvio), accesso alle reti pubbliche (anche dalla rete Biblioteca nel Wi-Fi).
- **File:** viste, menu e finestre, comprese colonne visibili, didascalie, selezione per modello, filtri per data e tipo, menu dell'archivio e del programma (clic su Archivio.zip e genera.py), password dell'archivio, permessi dei file contenuti.
- **Sistema:** avvisi, stampa, apri e salva, condivisione schermo, permessi, accensione e spegnimento, primo avvio, aggiornamento al riavvio.
- **Impostazioni:** 24 pannelli con le sottopagine, compreso Ubuntu Desktop. Privacy, Notifiche, Cerca, Mouse, Colore, Informazioni, Desktop remoto, Applicazioni (supporti rimovibili) e Utenti (accesso aziendale) hanno le pagine interne.
- **Sistema Ubuntu:** Aggiornamenti software, Supporto lingue, Configurazione di rete avanzata.
- **Giradischi:** controllo della riproduzione in corso, in finestra normale e piccola, con menu, preferenze, scorciatoie, informazioni e scelta della sorgente.
- **App:** Risorse, Terminale, Editor di testo, Immagini, Documenti, Calcolatrice, Orologi, Musica, Software, Firmware, Dischi, Analizzatore del disco, Centro sicurezza, Registri, Caratteri, Mappa caratteri, Password e chiavi, Aiuto.

## Non disegnato

- Browser e posta (Firefox, Zen, Thunderbird hanno un'interfaccia propria).
- App Meteo, Calendario, Mappe, Contatti, Fotocamera, Video: non risultano installate su questo computer, quindi le icone sono state tolte dalla griglia.
- Documenti: firme digitali, moduli compilabili, allegati.
- Giradischi: stati di caricamento e titolo lungo raggiungibili solo dal pannello; braccio, manopole e preferenze sono disegnati ma non si muovono. L’icona musica del dock apre ancora la vecchia app Musica.
- Centro audio, scheda Cavi: in Figma il cavo in mano compare a metà strada e non segue il puntatore; nel software dovrà seguirlo. I preset del mixer non esistono in GNOME e vanno realizzati (per esempio con un equalizzatore di PipeWire).
- Preferenze di Tiling Assistant; sblocco del disco cifrato all'avvio.
- Impostazioni: Exchange, IMAP e Kerberos negli account online sono ancora semplici scelte.

## Limiti del prototipo

- Calcolatrice: quasi tutti i tasti sono solo disegnati. File: Indietro torna alla schermata precedente, tranne nella vista principale; Avanti non risponde. Le scelte nei menu delle Impostazioni chiudono il menu ma non cambiano il valore scritto.
- Prova del mouse: il clic secondario non si può simulare in Figma.
- Guardate in miniatura le schermate di Shell, File e Libreria (le `Scelta ·` solo in parte); controllati in automatico i collegamenti (nessuno rotto).
- Provati cliccando solo i percorsi principali: pannello di controllo, centro audio, finestrella del volume, giradischi, notifiche, Attività e griglia app, Impostazioni, Terminale, Dischi, Software, conferma di spegnimento.
- Tasto destro, trascinamento e passaggio del mouse sono simulati con un clic; la scrittura non si simula.
- Diversi interruttori e scelte nei dialoghi sono solo disegnati.
- Le schermate di errore o di hardware assente non si raggiungono cliccando: hanno un punto di avvio `Stato · …` nell'elenco dei flussi del prototipo.
- Non collegate: `Impostazioni · Scorciatoie` e alcune vecchie `Scelta ·` (per esempio Più schermi, Orario, Aggiungi sorgente).
- Si parte dalla scrivania. Il tasto I apre l’indice del prototipo, con un pulsante per le finestre che non hanno un comando proprio; H torna alla scrivania.

## Superate, da poter archiviare

`Shell · Calendario`, `Shell · Calendario vuoto`, `Shell · Software`, `Shell · Selezione file`.
