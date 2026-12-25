# Diritti su immagini, caratteri e codice

Che cosa è del progetto, che cosa è di terzi e con quale licenza. Stato al 25/12/2026.

I file delle immagini non contengono autore, macchina fotografica o licenza: l'origine non si può ricavare da lì. La può dire solo chi le ha aggiunte al progetto.

## Fotografie e texture

Chi ha aggiunto le immagini al progetto dichiara che sono proprie o libere da usare. Per queste immagini non è ancora indicata una licenza di riuso: la GPL di questo progetto copre il codice, non le fotografie e le texture.

| Che cosa | File |
|---|---|
| Sfondo arancione, legni, metalli | `Texture/`, i ritagli `frentani/tema/legno.jpg` e `frentani/apps/giradischi/metallo.png` |
| Levette, accensione, rotella, presa, scale, tasto del muto | `Specifiche/risorse/` e le copie in `frentani/apps/comune/` |
| Barra, levetta, rotelle e pulsanti | `Barra/`, `Levetta/`, `Rotelle e pulsanti amplificatore/` |

I ritagli PNG di vecchi oggetti della Libreria non sono in questo archivio.

## Licenza del codice

GNU GPL, versione 2 o successive: testo in `LICENSE`. Le parti di terzi elencate sotto mantengono la loro licenza. Il file ritoccato di Desktop Icons NG resta GPL-3.

"GNOME" e "Ubuntu" sono marchi dei rispettivi titolari: qui servono solo a dire con che cosa funziona il progetto, che non è affiliato né approvato da loro.

## Di terzi, con licenza nota

| Che cosa | Di chi | Licenza | Nota |
|---|---|---|---|
| Inter Variable 4.0 | The Inter Project Authors | OFL 1.1 | `OFL-inter.txt`: testo standard della licenza con l'autore scritto nel file del carattere |
| IBM Plex Mono 2.3 | IBM Corp. | OFL 1.1, nome riservato "Plex" | `OFL-ibmplexmono.txt` |
| Allerta Stencil 1.02 | Matt McInerney | OFL 1.1, nome riservato "Allerta" | `OFL-allertastencil.txt` |
| Michroma 1.100 | The Michroma Project Authors | OFL 1.1 | `OFL-michroma.txt` |
| Righe di GNOME Shell citate nei ritocchi | autori di GNOME Shell | GPL-2+ | i file interi non sono nel pacchetto: si ricavano dalla Shell installata |
| Righe di Desktop Icons NG | i suoi autori | GPL-3 | come sopra |
| Righe di Tiling Assistant | i suoi autori | GPL-2 | come sopra |
| Tema della schermata di accesso | autori di Yaru e GNOME Shell | GPL-3+ e altre, vedi `/usr/share/doc/yaru-theme-gnome-shell/copyright` | è il tema Yaru intero con il nostro foglio in fondo |

Nomi e parole di ricerca delle emoji non sono nel pacchetto: si ricavano sul computer da `ibus-data`.

I caratteri non sono modificati. Ubuntu Sans non è nel pacchetto: viene da Ubuntu.

La licenza GPL chiede di dare anche i sorgenti a chi riceve il programma: qui coincidono con i file del pacchetto, più `frentani/strumenti/impacchetta.py`, `frentani/caratteri/` e `frentani/pacchetto/`, che servono a ricrearlo.

## Copertine dei giochi

Non sono nel pacchetto. La Libreria mostra quelle già sul computer e, solo se l'utente inserisce le proprie chiavi, le chiede a SteamGridDB o IGDB. Le copertine sono degli editori; il codice annota che IGDB è per uso non commerciale: leggere le condizioni dei due servizi prima di pubblicare.

## Del progetto

Icone (`Icone/`) e oggetti vettoriali della Libreria (`Libreria/oggetti/*.svg`, copiati in `frentani/apps/libreria/oggetti/`) sono generati dagli script `genera.py` del progetto. Le icone rappresentano il tipo di app, non i loghi delle app. Nel pacchetto ci sono solo quelle delle app di sistema: le altre app tengono la loro. I dispositivi in `frentani/shell/js/ui/frentani/immagini-fisse/` sono disegni SVG del progetto.
