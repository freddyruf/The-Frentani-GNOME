# Catalogo: Terminale

29 schermate. Regole e comportamento: [13-tema-altre-app.md](../13-tema-altre-app.md). Come leggere: [indice](00-indice.md).

## In più della metà delle schermate

- Finestra · Terminale `410,150,1100,700`
- ‹chiudi› → Controllo · 01 Chiuso `30:406`
- journalctl -f → Terminale · Scheda registro `53:20932`
- bozza@officina → Terminale · Scheda remota `53:20979`
- ~/progetti → Terminale · Principale `53:20494`

Mancano in: Schermo intero `53:21234`.

- + → Terminale · Nuova scheda `53:20800`
- ‹giu› → Terminale · Profili `53:20849`
- ‹ingrandisci› → Terminale · Panoramica schede `53:21326`
- ‹cerca› → Terminale · Ricerca `53:21246`
- ‹menu› → Terminale · Menu principale `53:20550`

Mancano in: Schermo intero `53:21234`, Panoramica schede `53:21326`.

- Terminale

Mancano in: Scheda registro `53:20932`, Scheda remota `53:20979`, Schermo intero `53:21234`, Panoramica schede `53:21326`.

- $ cd ~/progetti/officina
- $ python3 prova.py
- Carico 34 moduli…
- Fatto in 0,8 s

Mancano in: Nuova scheda `53:20800`, Scheda registro `53:20932`, Scheda remota `53:20979`, Scheda contenitore `53:21027`, Zoom avanti `53:21187`, Panoramica schede `53:21326`, Scheda vuota `53:22535`.

- $ ls

Mancano in: Nuova scheda `53:20800`, Scheda registro `53:20932`, Scheda remota `53:20979`, Scheda contenitore `53:21027`, Schermo intero `53:21234`, Panoramica schede `53:21326`, Scheda vuota `53:22535`.

- bozze  disegni  note.md  prova.py  README.md
-   modulor: serie rossa 27 43 70 113 183
-   modulor: serie blu   53 86 140 226
- $ git status --short
-  M prova.py
- ?? note.md

Mancano in: Nuova scheda `53:20800`, Scheda registro `53:20932`, Scheda remota `53:20979`, Scheda contenitore `53:21027`, Zoom avanti `53:21187`, Schermo intero `53:21234`, Panoramica schede `53:21326`, Scheda vuota `53:22535`.

- $ 

Mancano in: Panoramica schede `53:21326`.

## Principale

[`53:20494`] · 1920×1080

**Testi**

- ~/progetti

**Uscite**

- ‹Chiudi scheda› → Terminale · Processo in esecuzione `53:22220`
- ‹Tasto destro› → Terminale · Menu contestuale `53:20672`

## Menu principale

[`53:20550`] · 1920×1080

**Uscite**

- ‹Chiudi menu› → Terminale · Principale `53:20494`
- Nuova finestra | Ctrl+Maiusc+N → Terminale · Principale `53:20494`
- Nuova scheda | Ctrl+Maiusc+T → Terminale · Nuova scheda `53:20800`
- Schermo intero | F11 → Terminale · Schermo intero `53:21234`
- Zoom avanti | Ctrl++ → Terminale · Zoom avanti `53:21187`
- Zoom indietro | Ctrl+- → Terminale · Principale `53:20494`
- Dimensione normale | Ctrl+0 → Terminale · Principale `53:20494`
- Preferenze | Ctrl+, → Terminale · Preferenze · Aspetto `53:21358`
- Scorciatoie | Ctrl+? → Terminale · Scorciatoie `53:22032`
- Informazioni su Terminale |  → Terminale · Informazioni `53:22141`

## Menu contestuale

[`53:20672`] · 1920×1080

**Uscite**

- ‹Chiudi menu› → Terminale · Principale `53:20494`
- Copia → Terminale · Principale `53:20494`
- Incolla → Terminale · Incolla multiriga `53:22285`
- Scheda → Terminale · Nuova scheda `53:20800`
- Finestra → Terminale · Principale `53:20494`
- Seleziona tutto | Ctrl+Maiusc+A → Terminale · Selezione completa `53:22418`
- Apri collegamento |  → Controllo · 01 Chiuso `30:406`
- Imposta titolo… |  → Terminale · Imposta titolo `53:22352`
- Cerca… | Ctrl+Maiusc+F → Terminale · Ricerca `53:21246`
- Sola lettura |  → Terminale · Sola lettura `53:22474`
- Azzera e pulisci |  → Terminale · Scheda vuota `53:22535`
- Preferenze |  → Terminale · Preferenze · Aspetto `53:21358`

## Nuova scheda

[`53:20800`] · 1920×1080

**Testi**

- +
- Benvenuto. Profilo: Frentani

**Uscite**

- ‹Chiudi scheda› → Terminale · Processo in esecuzione `53:22220`

## Profili

[`53:20849`] · 1920×1080

**Uscite**

- ‹Chiudi menu› → Terminale · Principale `53:20494`
- Frentani (predefinito) |  → Terminale · Nuova scheda `53:20800`
- Carta |  → Terminale · Profilo Carta `53:21079`
- Oltremare |  → Terminale · Profilo Oltremare `53:21133`
- Contenitore di prova |  → Terminale · Scheda contenitore `53:21027`
- Gestisci profili… |  → Terminale · Preferenze · Profili `53:21592`

## Scheda registro

[`53:20932`] · 1920×1080

**Testi**

- Registro
- journalctl -f
- $ journalctl -f
- dic 23 12:38:02 officina systemd[1]: Avviato servizio di stampa.
- dic 23 12:39:14 officina NetworkManager: collegamento attivo
- dic 23 12:40:00 officina cron: lavoro giornaliero completato

**Uscite**

- ‹Chiudi scheda› → Terminale · Processo in esecuzione `53:22220`

## Scheda remota

[`53:20979`] · 1920×1080

**Testi**

- ssh · officina
- bozza@officina
- $ ssh bozza@officina
- Ultimo accesso: ieri alle 18:02
- bozza@officina:~$ uptime
-  12:40 up 8 days, 1 user, load average: 0,13

**Uscite**

- ‹Chiudi scheda› → Terminale · Processo in esecuzione `53:22220`

## Scheda contenitore

[`53:21027`] · 1920×1080

**Testi**

- prova (contenitore)
- Contenitore «prova» avviato
- [prova] $ cat /etc/os-release
- NAME="Sistema di prova"

**Uscite**

- ‹Chiudi scheda› → Terminale · Processo in esecuzione `53:22220`

## Profilo Carta

[`53:21079`] · 1920×1080

## Profilo Oltremare

[`53:21133`] · 1920×1080

## Zoom avanti

[`53:21187`] · 1920×1080

**Testi**

- bozze  disegni  note.md

**Uscite**

- 150%  ·  ripristina → Terminale · Principale `53:20494`

## Schermo intero

[`53:21234`] · 1920×1080

**Uscite**

- $ cd ~/progetti/officina | $ python3 prova.py | Carico 34 moduli… | Fatto in 0,8 s | $  | Esci da schermo intero (F11) → Terminale · Principale `53:20494`

## Ricerca

[`53:21246`] · 1920×1080

**Testi**

- modulor
- 2 di 2
- Maiuscole
- Parole intere
- Regex

**Uscite**

- ‹chiudi› → Terminale · Principale `53:20494`

## Panoramica schede

[`53:21326`] · 1920×1080

**Testi**

- Cerca tra le schede

**Uscite**

- ‹indietro› → Terminale · Principale `53:20494`
- $ python3 prova.py / Carico 34 moduli… / Fatto in 0,8 s | ~/progetti → Terminale · Principale `53:20494`
- $ journalctl -f / cron: lavoro completato | journalctl -f → Terminale · Scheda registro `53:20932`
- $ uptime / up 8 days | bozza@officina → Terminale · Scheda remota `53:20979`
- +  Nuova scheda → Terminale · Nuova scheda `53:20800`

## Preferenze · Aspetto

[`53:21358`] · 1920×1080

**Testi**

- Preferenze
- Aspetto
- Carattere
- Usa il carattere di sistema | Monospazio del desktop [levetta/scelta]
- Carattere personalizzato
- IBM Plex Mono 13
- Palette
- $ ls -l | Frentani
- $ ls -l | Siena
- $ ls -l | Verde
- Stile
- Segui il sistema
- Chiaro
- Scuro
- Forma del cursore | Blocco, barra o sottolineatura | Blocco | Barra | Linea
- Cursore lampeggiante [levetta/scelta]
- Spaziatura tra le righe | 1,0

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Comportamento → Terminale · Preferenze · Comportamento `53:21487`
- Profili → Terminale · Preferenze · Profili `53:21592`
- Scorciatoie → Terminale · Preferenze · Scorciatoie `53:21678`
- Scegli… → Terminale · Scegli carattere `53:21839`
- $ ls -l | Carta → Terminale · Profilo Carta `53:21079`
- $ ls -l | Oltremare → Terminale · Profilo Oltremare `53:21133`

## Preferenze · Comportamento

[`53:21487`] · 1920×1080

**Testi**

- Preferenze
- Comportamento
- Barra delle schede | Sempre visibile [levetta/scelta]
- Ripristina le schede all’avvio | Riapre la sessione precedente [levetta/scelta]
- Scorri all’uscita di nuovo testo [levetta/scelta]
- Scorri alla pressione di un tasto [levetta/scelta]
- Cronologia di scorrimento | 10.000 righe [levetta/scelta]
- Segnale acustico | Suono quando richiesto dal programma [levetta/scelta]
- Segnale visivo [levetta/scelta]
- Notifica comandi completati | Solo se la finestra non è attiva [levetta/scelta]

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Aspetto → Terminale · Preferenze · Aspetto `53:21358`
- Profili → Terminale · Preferenze · Profili `53:21592`
- Scorciatoie → Terminale · Preferenze · Scorciatoie `53:21678`

## Preferenze · Profili

[`53:21592`] · 1920×1080

**Testi**

- Preferenze
- Profili

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Aspetto → Terminale · Preferenze · Aspetto `53:21358`
- Comportamento → Terminale · Preferenze · Comportamento `53:21487`
- Scorciatoie → Terminale · Preferenze · Scorciatoie `53:21678`
- Frentani | Predefinito · palette Frentani → Terminale · Modifica profilo `53:21925`
- Carta | Chiaro · per la lettura → Terminale · Modifica profilo `53:21925`
- Oltremare | Server remoti → Terminale · Modifica profilo `53:21925`
- Contenitore di prova | Comando personalizzato → Terminale · Modifica profilo `53:21925`
- +  Aggiungi profilo → Terminale · Modifica profilo `53:21925`

## Preferenze · Scorciatoie

[`53:21678`] · 1920×1080

**Testi**

- Preferenze
- Scorciatoie
- Ripristina tutte

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Aspetto → Terminale · Preferenze · Aspetto `53:21358`
- Comportamento → Terminale · Preferenze · Comportamento `53:21487`
- Profili → Terminale · Preferenze · Profili `53:21592`
- Nuova scheda | Ctrl+Maiusc+T → Terminale · Nuova scorciatoia `53:21772`
- Nuova finestra | Ctrl+Maiusc+N → Terminale · Nuova scorciatoia `53:21772`
- Chiudi scheda | Ctrl+Maiusc+W → Terminale · Nuova scorciatoia `53:21772`
- Copia | Ctrl+Maiusc+C → Terminale · Nuova scorciatoia `53:21772`
- Incolla | Ctrl+Maiusc+V → Terminale · Nuova scorciatoia `53:21772`
- Cerca | Ctrl+Maiusc+F → Terminale · Nuova scorciatoia `53:21772`
- Panoramica schede | Ctrl+Maiusc+O → Terminale · Nuova scorciatoia `53:21772`
- Schermo intero | F11 → Terminale · Nuova scorciatoia `53:21772`

## Nuova scorciatoia

[`53:21772`] · 1920×1080

**Testi**

- Nuova scorciatoia
- Premi la nuova combinazione per «Nuova scheda». / Backspace per disattivarla, Esc per annullare.
- Ctrl+Maiusc+T

**Uscite**

- ‹Velo› → Terminale · Preferenze · Scorciatoie `53:21678`
- ‹chiudi› → Terminale · Preferenze · Scorciatoie `53:21678`
- Annulla → Terminale · Preferenze · Scorciatoie `53:21678`
- Imposta → Terminale · Preferenze · Scorciatoie `53:21678`

## Scegli carattere

[`53:21839`] · 1920×1080

**Testi**

- Scegli carattere
- Cerca caratteri monospazio
- IBM Plex Mono
- Ubuntu Sans Mono
- Source Code Pro
- DejaVu Sans Mono
- Fira Code
- Dimensione   13

**Uscite**

- ‹Velo› → Terminale · Preferenze · Aspetto `53:21358`
- ‹chiudi› → Terminale · Preferenze · Aspetto `53:21358`
- Annulla → Terminale · Preferenze · Aspetto `53:21358`
- Seleziona → Terminale · Preferenze · Aspetto `53:21358`

## Modifica profilo

[`53:21925`] · 1920×1080

**Testi**

- Modifica profilo
- Nome
- Frentani
- Imposta come predefinito [levetta/scelta]
- Usa comando personalizzato | /usr/bin/bash --login [levetta/scelta]
- Shell di accesso [levetta/scelta]
- Mantieni la directory della scheda | Le nuove schede partono da qui [levetta/scelta]
- Quando il comando termina | Chiudi la scheda
- Palette | Frentani
- Opacità | 100%
- Carattere jolly ambiguo | Stretto

**Uscite**

- ‹Velo› → Terminale · Preferenze · Profili `53:21592`
- ‹chiudi› → Terminale · Preferenze · Profili `53:21592`
- Duplica → Terminale · Preferenze · Profili `53:21592`
- Elimina profilo → Terminale · Preferenze · Profili `53:21592`
- Fatto → Terminale · Preferenze · Profili `53:21592`

## Scorciatoie

[`53:22032`] · 1920×1080

**Testi**

- Scorciatoie da tastiera
- Schede e finestre
- Nuova scheda
- Ctrl+Maiusc+T
- Nuova finestra
- Ctrl+Maiusc+N
- Chiudi scheda
- Ctrl+Maiusc+W
- Scheda successiva
- Ctrl+PagGiù
- Panoramica
- Ctrl+Maiusc+O
- Schermo intero
- F11
- Appunti e ricerca
- Copia
- Ctrl+Maiusc+C
- Incolla
- Ctrl+Maiusc+V
- Seleziona tutto
- Ctrl+Maiusc+A
- Cerca
- Ctrl+Maiusc+F
- Vista
- Zoom avanti
- Ctrl++
- Zoom indietro
- Ctrl+-
- Dimensione normale
- Ctrl+0
- Generale
- Preferenze
- Ctrl+,
- Scorciatoie
- Ctrl+?

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`

## Informazioni

[`53:22141`] · 1920×1080

**Testi**

- Ptyxis 50.0
- Un terminale pensato per i contenitori, con profili e schede.
- Sviluppatori | Christian Hergert
- Licenza | GPL-3.0 o successiva
- Sito web | apps.gnome.org
- Problemi | gitlab.gnome.org

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`

## Processo in esecuzione

[`53:22220`] · 1920×1080

**Testi**

- Chiudere la scheda?
- È ancora in esecuzione «python3 prova.py». / Chiudendo la scheda il processo verrà interrotto.

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Annulla → Terminale · Principale `53:20494`
- Chiudi comunque → Terminale · Scheda registro `53:20932`

## Incolla multiriga

[`53:22285`] · 1920×1080

**Testi**

- Incollare più righe?
- Il testo contiene comandi che partirebbero subito.
- cd ~/progetti / sudo make install / rm -r build

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Annulla → Terminale · Principale `53:20494`
- Incolla → Terminale · Principale `53:20494`

## Imposta titolo

[`53:22352`] · 1920×1080

**Testi**

- Titolo della scheda
- Officina

**Uscite**

- ‹Velo› → Terminale · Principale `53:20494`
- ‹chiudi› → Terminale · Principale `53:20494`
- Ripristina → Terminale · Principale `53:20494`
- Imposta → Terminale · Principale `53:20494`

## Selezione completa

[`53:22418`] · 1920×1080

**Uscite**

- ‹Deseleziona› → Terminale · Principale `53:20494`

## Sola lettura

[`53:22474`] · 1920×1080

**Testi**

- Sola lettura: la tastiera non invia nulla al programma.

**Uscite**

- Riattiva → Terminale · Principale `53:20494`

## Scheda vuota

[`53:22535`] · 1920×1080
