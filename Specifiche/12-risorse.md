# Risorse

App `org.frentani.Risorse`: mostra e gestisce app, processi, processore, memoria, dischi, rete, scheda video. Schermate: [catalogo Risorse](catalogo/risorse.md).

## Finestra

`370,110 1180×780`, `finestra`, raggio 13.

- Barra laterale 233, sempre scura `#1D1D1B`. Titolo Allerta Stencil 21 a 21,21. Righe 217×47 raggio 8 a y 68 e 123, poi 199, 254, 309… passo 55; linea 191×1 a y 181. Ogni riga: segno 13×13 a 13,17, nome Inter Medium 13, valore IBM Plex Mono 10 `#A8A59C`. Scelta: `#EFEADC` 14%.
- In alto a destra, a y 13: Cerca 1052, Menu 1094, Chiudi 1136, 34×34. Aggiungi riduci e ingrandisci.
- Titolo pagina Allerta Stencil 34 a 254,21; sottotitolo Inter 13 a 254,63.

| Voce | Segno | Valore |
|---|---|---|
| Applicazioni | grigio | numero di app aperte |
| Processi | grigio | numero |
| Processore | `#24427A` | percentuale |
| Memoria | `#D29A3A` | in uso |
| ogni disco | `#4F7A5A` | lettura + scrittura |
| ogni rete | `#9DB7C9` | ricezione + invio |
| ogni scheda video | `#A4553A` | percentuale |

Il segno è tondo per app e processi, quadrato per l'hardware. Dischi e reti compaiono e spariscono quando si collegano. Aggiungi una riga Batteria e una NPU solo se presenti: non sono disegnate.

## Applicazioni e Processi

Schermate `51:7899`, `51:8413`. Righe 905×47, `riga`, raggio 8, passo 55 da y 118: icona 21, nome Medium 13, valori IBM Plex Mono 11, barra della memoria `#D29A3A` alta 3, massimo 240 px.

| Elenco | Colonne |
|---|---|
| Applicazioni | nome, memoria, processore, disco |
| Processi | nome, PID, utente, memoria, processore |

Su richiesta: disco, rete, scheda video, memoria video, swap, priorità. Menu sull'intestazione.

- Clic sull'intestazione ordina; secondo clic inverte. All'inizio per memoria.
- L'elenco mostra **tutti** i processi e scorre: "primi 8" è un limite del disegno.
- Mentre si aggiorna: la riga scelta resta scelta (per PID e ora di avvio, non per posizione) e l'elenco non salta sotto il puntatore. Se il puntatore è sull'elenco aggiorna i valori ma non l'ordine.
- Scelta una riga compaiono in basso Informazioni, Azioni, e Termina in rosso (`51:8153`); per i processi anche Priorità.
- Un'app raggruppa i suoi processi tramite i cgroup di systemd (`app-*.scope`, `app-*.service`). Il resto va in "Sistema".
- Memoria di un'app: PSS quando leggibile, altrimenti RSS meno la parte condivisa. Scrivilo nel suggerimento: la somma degli RSS conta più volte la stessa memoria.

## Azioni

| Azione | Effetto | Conferma |
|---|---|---|
| Termina, Canc | SIGTERM a tutti i processi dell'app | sì (`51:10165`) |
| Forza chiusura, Maiusc+Canc | SIGKILL | sì (`51:10355`) |
| Sospendi Ctrl+S, Continua Ctrl+C | SIGSTOP, SIGCONT | no |
| Priorità | nice: Molto alta −20, Alta −10, Normale 0, Bassa 10, Molto bassa 19 | no |
| Affinità | core consentiti; almeno uno | Applica |
| Informazioni Ctrl+I | dialogo | no |

- Prima di inviare un segnale controlla che PID **e** ora di avvio corrispondano ancora: il numero può essere stato riusato.
- Processi di altri utenti: polkit, con un piccolo programma ausiliario che accetta solo quelle operazioni. L'app non gira come root.
- Processi da cui dipende la sessione (`systemd`, `gnome-shell`, `pipewire`, `Xwayland`, il nostro): avviso più forte, "La sessione si chiuderà". `PID 1` non si termina.
- Se dopo 5 secondi un processo terminato è ancora vivo proponi Forza chiusura.
- App sospesa: scritta "Sospesa" accanto al nome.
- Affinità in Figma ha quattro gruppi da quattro core: usa un segno per core, con "Tutti" e "Nessuno".

## Pagine dell'hardware

Scheda grafico 905×377, `riga`, raggio 13. Valore attuale IBM Plex Mono 34 a destra. 60 barre larghe 11, passo 14,5, una al secondo; l'ultima è `#C0352B`, le altre `#24427A` (scuro: `#8FAAD9`). "ultimi 60 s" sotto. Griglia opzionale a 25, 50, 75%. Sotto, riquadri 220×55 `laterale`, raggio 8: nome e valore.

Le barre si aggiungono a destra e scorrono di un passo. Puntatore su una barra: valore e secondi. Per il lettore di schermo: valore attuale, minimo, massimo.

| Pagina | Figma | Da dove |
|---|---|---|
| Processore | `51:5326` | `/proc/stat`, `/proc/cpuinfo`, `cpufreq`, `hwmon`, `/proc/uptime` |
| Core | `51:5611` | un grafico piccolo per core logico; la griglia si adatta al numero |
| Memoria | `51:6176` | `/proc/meminfo`: in uso = totale − disponibile. Tipo e moduli richiedono `dmidecode` con autorizzazione, solo su clic |
| Disco | `51:6523` | `/proc/diskstats`, `/sys/block`, UDisks2 |
| Ethernet | `51:6870` | `/sys/class/net/*/statistics`, NetworkManager |
| Wi‑Fi | `51:7217` | come sopra, più nome della rete e segnale |
| Scheda video | `51:7552` | AMD: `/sys/class/drm/card*/device` (`gpu_busy_percent`, `mem_info_vram_*`, `hwmon`). NVIDIA: NVML. Intel: `i915`/`xe` |

- Velocità = differenza dei contatori divisa per il **tempo reale trascorso**, non per l'intervallo previsto. Contatore che torna indietro: salta quel punto.
- Grafici di rete e disco: due serie (ricezione e invio, lettura e scrittura) con scala automatica, mostrata.
- Dato non fornito dall'hardware: "Non disponibile", mai 0.
- L'indirizzo fisico e l'IP sono copiabili.
- "Tailscale" in Figma è un esempio di interfaccia virtuale: niente codice dedicato.
- Rete per singola app: Linux non la dà senza strumenti particolari. Non mostrarla.

## Cerca, menu, preferenze

- Cerca (`51:8947`): Ctrl+F o scrivendo. Per nome, PID, utente, riga di comando. Nessun risultato `51:9154`.
- Menu (`51:9350`): Cerca, Preferenze, Scorciatoie, Informazioni.

| Preferenza | Valori |
|---|---|
| Aggiornamento | Molto veloce 0,5 s; Veloce 1 s; Normale 2 s; Lento 5 s |
| Unità di dati | decimali (GB) o binarie (GiB) |
| Temperatura | Celsius, Fahrenheit, Kelvin |
| Rete in bit | no / sì |
| Dischi virtuali, interfacce virtuali | nascosti |
| Processore per core | 100% = tutto il processore; attivo: 100% = un core |
| Griglia nei grafici | sì |

Il testo "ultimi 60 s" cambia con l'intervallo: 60 punti × intervallo.

Risorse non deve pesare: sotto il 2% di un core con intervallo Normale. Finestra nascosta: raccogli solo i dati dei grafici ogni 5 secondi, non l'elenco dei processi.

## È finito quando

- I valori concordano con `top`, `free`, `iostat`, `ip -s link` entro il 5%.
- Le prove usano file `/proc` finti, compresi quelli incompleti e i processi che spariscono durante la lettura.
- Terminare, sospendere e cambiare priorità funziona su un processo di prova, e un PID riusato non viene colpito.
