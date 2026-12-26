# Desktop Frentani: guida

Frentani è un secondo desktop che sta **accanto** a quello di Ubuntu. Quando accedi scegli quale usare. Quello di Ubuntu non viene modificato e resta quello predefinito.

Prima di installare salva il lavoro aperto. Il pacchetto è in uso con un accesso vero su un solo computer: la prima volta entra quando hai qualche minuto a disposizione.

## Installare

Il pacchetto si crea dalla cartella del progetto, senza password:

```bash
python3 frentani/strumenti/impacchetta.py
```

Poi si installa. Qui il computer chiede la password:

```bash
sudo apt install ./frentani/pacchetto/uscita/desktop-frentani_0.1.0_all.deb
```

## Entrare in Frentani

1. Esci dalla sessione (menu in alto a destra, Spegni, Termina sessione).
2. Nella schermata di accesso scegli il tuo nome.
3. Premi l'ingranaggio in basso a destra e scegli **Frentani**.
4. Scrivi la password.

Ubuntu ricorda la scelta: la volta dopo entri ancora in Frentani, finché non cambi.

La prima volta Frentani copia le tue preferenze (tastiera, mouse, app nel dock, stile scuro) e aggiunge il proprio aspetto. Da lì in poi le due sessioni hanno preferenze separate: se cambi lo sfondo in una, l'altra resta com'è. Documenti, app e password sono gli stessi.

## Tornare a Ubuntu

Esci, premi l'ingranaggio e scegli **Ubuntu**.

## Se qualcosa non va

**Frentani si chiude e torna alla schermata di accesso.** Scegli Ubuntu dall'ingranaggio. Se riprovi con Frentani, dopo due avvii falliti parte da solo con l'aspetto di Ubuntu e un avviso.

**Un avviso dice "Desktop Frentani non attivo".** Ubuntu ha aggiornato il desktop e Frentani deve essere adattato. Puoi continuare a lavorare. Dopo due avvii falliti, per farlo riprovare:

```bash
rm ~/.local/state/frentani/avvii
```

**Lo schermo resta nero.** Premi Ctrl+Alt+F3, scrivi nome utente e password, poi questo comando. Chiude la sessione grafica e riporta alla schermata di accesso, quindi il lavoro non salvato si perde:

```bash
sudo systemctl restart gdm
```

Per leggere gli errori:

```bash
journalctl --user -b -u org.gnome.Shell@frentani.service
```

## Aggiornamenti

Quando Ubuntu aggiorna il desktop, Frentani si prepara di nuovo da solo. Se cambia solo un testo o una misura resta quella di GNOME; se cambia un pezzo necessario accedi con l'aspetto di Ubuntu e un avviso dice che cosa non ha trovato. Per controllare quello installato: `python3 -B /usr/share/frentani/frentani/strumenti/costruisci.py --verifica`. Per aggiornare Frentani crea il pacchetto nuovo e installalo con gli stessi due comandi.

## Disinstallare

Esci da Frentani, entra in **Ubuntu**, poi:

```bash
sudo apt remove desktop-frentani
```

Restano solo le tue preferenze di Frentani. Se vuoi togliere anche quelle:

```bash
rm -f ~/.config/dconf/frentani
```

```bash
rm -rf ~/.local/state/frentani ~/.cache/frentani
```

## Schermata di accesso (facoltativa)

Il pacchetto contiene anche l'aspetto Frentani per la schermata di accesso, **spento**. Vale per tutti gli utenti del computer. Un errore qui può impedire di entrare: accendilo solo quando la sessione funziona da qualche giorno, e tieni a portata di mano, su un altro schermo o su carta, i comandi per tornare indietro.

### Accendere

```bash
sudo update-alternatives --install /usr/share/gnome-shell/gdm-theme.gresource gdm-theme.gresource /usr/share/frentani/accesso/gdm-theme.gresource 5
```

```bash
sudo update-alternatives --set gdm-theme.gresource /usr/share/frentani/accesso/gdm-theme.gresource
```

Si vede dopo il riavvio del computer.

### Tornare indietro

Se la schermata di accesso non si vede o non funziona:

1. Premi **Ctrl+Alt+F3**: compare una schermata nera con del testo.
2. Scrivi il nome utente e premi Invio. Scrivi la password (non si vede mentre la scrivi) e premi Invio.
3. Rimetti l'aspetto di Ubuntu:

```bash
sudo update-alternatives --auto gdm-theme.gresource
```

4. Riavvia:

```bash
sudo reboot
```

Anche disinstallare il pacchetto rimette l'aspetto di Ubuntu.

Se Ubuntu passa a una versione nuova del desktop, spegnilo prima con il comando del punto 3: il foglio è fatto a partire dal tema installato quando si crea il pacchetto.
