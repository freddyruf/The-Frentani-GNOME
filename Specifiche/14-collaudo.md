# Collaudo e punti aperti

## Prima di dire "fatto"

Per ogni parte:

1. **Funziona davvero.** Ogni comando visibile fa qualcosa di verificabile dal sistema, non solo a schermo.
2. **Assomiglia.** Cattura a 1920×1080, scala 100%, stessi dati della schermata Figma. Sovrapponi le due immagini: posizioni e misure entro 2 px, colori uguali. Le differenze volute vanno elencate.
3. **Si adatta.** Scala 125%, 150%, 200%; testo al 125% e 150%; un altro carattere (Ubuntu Sans 13); 1280×720, 1366×768, 3440×1440, 1080×1920 e 3840×2160; finestra alla larghezza minima; una lingua diversa dall'italiano. `prove/test_adatta.py` (Shell) e `prove/test_app_adatta.py` (app) cercano da soli scritte tagliate, sovrapposte o fuori posto, e il cambio a sessione aperta.
4. **Si usa senza mouse.** Tutto il percorso con la sola tastiera, fuoco sempre visibile.
5. **Si ascolta.** Con Orca ogni comando dice nome, tipo e stato.
6. **Si muove poco.** Con animazioni spente niente si muove.
7. **Regge l'assenza.** Servizi fermi, hardware mancante, rete assente, permesso negato.
8. **Regge la quantità.** Zero elementi, uno, mille.
9. **Chiaro e scuro**, passando dall'uno all'altro ad app aperta.
10. **Registro pulito.** Nessun errore in `journalctl --user` durante la prova.

Nel resoconto scrivi che cosa hai provato, come, con che risultato, e che cosa **non** hai potuto provare.

## Prove automatiche minime

| Parte | Che cosa provare |
|---|---|
| calcoli (posizioni, conversioni, affiancamento, preset audio) | test senza schermo |
| File | operazioni in cartelle temporanee, mai nella cartella personale vera |
| Risorse | lettura di `/proc` finti |
| Giradischi | un finto lettore MPRIS con stati strani |
| Impostazioni | GSettings su archivio temporaneo; servizi finti con `python-dbusmock` |
| Shell | avvio senza schermo, apertura e chiusura di ogni pannello, nessun errore |

Le prove che accendono la Shell passano tutte da `prove/shell_di_prova.py` (`gira_gruppi`) e dalle funzioni di `prove/sonda.js` (`avviata`, `finche`, `giraProve`); quelle delle app da `prove/banco.py`. Aspettano una condizione, non un tempo fisso. Al massimo due Shell insieme.

Per bloccare lo schermo, spegnere, formattare e cambiare utenti usa una macchina virtuale.

## Sicurezza

- Nomi di file, reti, app e testi delle notifiche sono dati di estranei: mostrali sempre come testo semplice.
- Comandi esterni con elenco di argomenti, mai con una riga di shell.
- Password e chiavi solo nel portachiavi o nel servizio che le gestisce; mai nei registri, nelle prove, negli argomenti.
- Privilegi solo tramite polkit e solo per la singola operazione.
- Nessun dato esce dal computer senza che l'utente lo sappia: copertine, meteo e ricerche in rete sono spiegati in Impostazioni.

## Punti aperti

Scelte non ancora prese dall'utente. Fino a risposta usa la proposta e segnalala.

| # | Punto | Proposta usata nei documenti |
|---|---|---|
| 1 | Forza dei preset Rock e Ambient | 1,5 dB a segmento, da ascoltare insieme |
| 2 | Finestre dei permessi, Apri e Salva | all'inizio quelle di GNOME con il tema |
| 3 | Trattini delle app aperte nel dock, stati del puntatore e del fuoco | quelli di [04-shell.md](04-shell.md) e [02-componenti.md](02-componenti.md) |

## Non disegnato

Da costruire con i componenti comuni e mostrare all'utente:

- stati del puntatore, del fuoco da tastiera e disattivati, tranne le voci di menu;
- batteria nella barra e in Energia, portatili in genere;
- simboli del meteo oltre a sole, nuvole e notte;
- finestrella della luminosità nella nuova forma;
- schermi diversi da 1920×1080, finestre strette;
- ricerca nelle Impostazioni;
- sblocco della SIM con PUK, moduli per Exchange, IMAP, Kerberos;
- "Tieni entrambi" nel conflitto tra file.

## Da verificare tecnicamente

Previsto ma non provato su questo computer:

- compilazione della Shell con i pacchetti di Ubuntu e avvio in `--devkit`;
- sessione separata con l'unità systemd modificata;
- filtro PipeWire dei preset come filtro intelligente di WirePlumber 0.5;
- chiave GNOME per riaprire le finestre dopo l'accesso;
- posizione e formato dei dati sul tempo di utilizzo;
- chiavi di LocalSearch, audio mono e trasparenza;
- metodi D-Bus di ogni pannello delle Impostazioni.

## Prima di distribuire ad altri

- **Fotografie e texture** (levette, manopole, presa, legno, metallo, carta, arancione): accertare chi le ha scattate e con quale licenza. Senza un diritto chiaro vanno rifatte. Vale anche per le immagini che riproducono la forma di prodotti in vendita.
- **Caratteri**: includere i testi delle licenze.
- **Nomi e marchi**: niente nomi di prodotti che hanno ispirato il disegno. "GNOME" e "Ubuntu" sono marchi: leggere le loro regole prima di usarli nel nome del progetto.
- **Codice**: la Shell è GPL‑2.0‑or‑later; pubblicare i sorgenti delle modifiche.
- **Dati personali**: cercare nel pacchetto nome dell'utente, percorsi `/home/…`, indirizzi. La targa con il nome nella Libreria va resa modificabile.
- Primo avvio, traduzioni, aggiornamenti e disinstallazione provati su un computer pulito.
