# Catalogo: Centro sicurezza

25 schermate. Regole e comportamento: [13-tema-altre-app.md](../13-tema-altre-app.md). Come leggere: [indice](00-indice.md).

## In tutte le schermate

- Finestra · Sicurezza `370,110,1180,780`
- Sicurezza
- Autorizzazioni app → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco → Centro sicurezza · Cifratura `54:73023`
- ‹✕› → Controllo · 01 Chiuso `30:406`
- ‹⋯› → Centro sicurezza · Menu `54:73303`
- Panoramica → Centro sicurezza · Panoramica `54:72480`

## Panoramica

[`54:72480`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Secure Boot | Attivo | › → Centro sicurezza · Secure Boot `54:72522`
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | › → Centro sicurezza · Aggiornamenti `54:72570`

## Secure Boot

[`54:72522`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati
- Secure Boot | Attivo | ›
- Secure Boot
- Il firmware avvia solo sistemi firmati. Si disattiva dalle impostazioni UEFI, non da qui.

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | › → Centro sicurezza · Aggiornamenti `54:72570`
- ‹Velo› → Centro sicurezza · Panoramica `54:72480`
- Chiudi → Centro sicurezza · Panoramica `54:72480`

## Aggiornamenti

[`54:72570`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | ›
- Aggiornamenti di sicurezza
- Installa in automatico | Ogni giorno, senza chiedere [levetta/scelta]
- Avvisa se serve un riavvio [levetta/scelta]

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Secure Boot | Attivo | › → Centro sicurezza · Secure Boot `54:72522`
- ‹Velo› → Centro sicurezza · Panoramica `54:72480`
- Fatto → Centro sicurezza · Panoramica `54:72480`

## Autorizzazioni

[`54:72628`] · 1920×1080

**Testi**

- Autorizzazioni app
- Scegli a che cosa possono accedere le app
- Chiedi prima di accedere ai file | Le app confinate chiedono il permesso al primo uso · sperimentale [levetta/scelta]

**Uscite**

- Cartella home | 4 app | › → Centro sicurezza · Cartella home `54:72677`
- Fotocamera | 2 app | › → Centro sicurezza · Fotocamera `54:72721`
- Microfono | 3 app | › → Centro sicurezza · Microfono `54:72753`
- Unità rimovibili | 1 app | › → Centro sicurezza · Unità rimovibili `54:72791`
- Posizione | Nessuna app | › → Centro sicurezza · Posizione `54:72817`

## Cartella home

[`54:72677`] · 1920×1080

**Testi**

- Cartella home
- 4 app possono chiedere l’accesso

**Uscite**

- ‹‹› → Centro sicurezza · Autorizzazioni `54:72628`
- Tavolozza | Accesso a 2 cartelle · apri per le regole → Centro sicurezza · Regole `54:72843`
- Officina Audio | Accesso a 1 cartella → Centro sicurezza · Regole `54:72843`
- Telaio | Sempre consentito → Centro sicurezza · Regole `54:72843`
- Browser | Negato → Centro sicurezza · Regole `54:72843`

## Fotocamera

[`54:72721`] · 1920×1080

**Testi**

- Fotocamera
- 2 app possono chiedere l’accesso
- Browser | Usata ieri [levetta/scelta]
- Videochiamate | Mai usata [levetta/scelta]

**Uscite**

- ‹‹› → Centro sicurezza · Autorizzazioni `54:72628`

## Microfono

[`54:72753`] · 1920×1080

**Testi**

- Microfono
- 3 app possono chiedere l’accesso
- Browser | Usato oggi [levetta/scelta]
- Videochiamate | Mai usato [levetta/scelta]
- Officina Audio | Usato il 20 dic [levetta/scelta]

**Uscite**

- ‹‹› → Centro sicurezza · Autorizzazioni `54:72628`

## Unità rimovibili

[`54:72791`] · 1920×1080

**Testi**

- Unità rimovibili
- 1 app possono chiedere l’accesso
- Telaio | Consentito [levetta/scelta]

**Uscite**

- ‹‹› → Centro sicurezza · Autorizzazioni `54:72628`

## Posizione

[`54:72817`] · 1920×1080

**Testi**

- Posizione
- Nessuna app
- Nessuna app ha chiesto di conoscere la tua posizione.

**Uscite**

- ‹‹› → Centro sicurezza · Autorizzazioni `54:72628`

## Regole

[`54:72843`] · 1920×1080

**Testi**

- Tavolozza
- Regole di accesso ai file
- ~/Immagini/\*\*
- Lettura e scrittura · sempre
- ~/Documenti/bozze
- Sola lettura · fino al riavvio

**Uscite**

- ‹‹› → Centro sicurezza · Cartella home `54:72677`
- Revoca → Centro sicurezza · Revoca `54:72875`
- Revoca tutto → Centro sicurezza · Revoca tutto `54:72915`

## Revoca

[`54:72875`] · 1920×1080

**Testi**

- Tavolozza
- Regole di accesso ai file
- ~/Immagini/\*\* | Lettura e scrittura · sempre | Revoca
- ~/Documenti/bozze | Sola lettura · fino al riavvio | Revoca
- Revocare la regola?
- Tavolozza chiederà di nuovo il permesso per ~/Immagini.

**Uscite**

- ‹‹› → Centro sicurezza · Cartella home `54:72677`
- Revoca tutto → Centro sicurezza · Revoca tutto `54:72915`
- ‹Velo› → Centro sicurezza · Regole `54:72843`
- Annulla → Centro sicurezza · Regole `54:72843`
- Revoca → Centro sicurezza · Regole `54:72843`

## Revoca tutto

[`54:72915`] · 1920×1080

**Testi**

- Tavolozza
- Regole di accesso ai file
- ~/Immagini/\*\*
- Lettura e scrittura · sempre
- ~/Documenti/bozze
- Sola lettura · fino al riavvio
- Revoca tutto
- Revocare tutte le regole?
- Tavolozza perderà l’accesso a tutte le cartelle concesse.

**Uscite**

- ‹‹› → Centro sicurezza · Cartella home `54:72677`
- Revoca → Centro sicurezza · Revoca `54:72875`
- ‹Velo› → Centro sicurezza · Regole `54:72843`
- Annulla → Centro sicurezza · Regole `54:72843`
- Revoca → Centro sicurezza · Regole `54:72843`

## Richiesta

[`54:72955`] · 1920×1080

**Testi**

- Autorizzazioni app
- Scegli a che cosa possono accedere le app
- Chiedi prima di accedere ai file | Le app confinate chiedono il permesso al primo uso · sperimentale [levetta/scelta]
- Tavolozza vuole leggere una cartella
- ~/Documenti/bozze
- [comando] Gestione/Casella
- Solo questa volta
- Fino al riavvio
- Sempre
- Potrai cambiare idea nel Centro sicurezza.

**Uscite**

- Cartella home | 4 app | › → Centro sicurezza · Cartella home `54:72677`
- Fotocamera | 2 app | › → Centro sicurezza · Fotocamera `54:72721`
- Microfono | 3 app | › → Centro sicurezza · Microfono `54:72753`
- Unità rimovibili | 1 app | › → Centro sicurezza · Unità rimovibili `54:72791`
- Posizione | Nessuna app | › → Centro sicurezza · Posizione `54:72817`
- ‹Velo› → Centro sicurezza · Autorizzazioni `54:72628`
- Nega → Centro sicurezza · Autorizzazioni `54:72628`
- Consenti → Centro sicurezza · Regole `54:72843`

## Cifratura

[`54:73023`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.

**Uscite**

- Mostra chiave di recupero → Centro sicurezza · Autenticazione `54:73050`
- Controlla una chiave → Centro sicurezza · Controlla chiave `54:73146`
- Cambia passphrase → Centro sicurezza · Cambia passphrase `54:73238`

## Autenticazione

[`54:73050`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Mostra chiave di recupero
- Autenticazione richiesta
- Per vedere la chiave di recupero serve la password di amministratore.
- Password
- ••••••••

**Uscite**

- Controlla una chiave → Centro sicurezza · Controlla chiave `54:73146`
- Cambia passphrase → Centro sicurezza · Cambia passphrase `54:73238`
- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Annulla → Centro sicurezza · Cifratura `54:73023`
- Autentica → Centro sicurezza · Chiave di recupero `54:73088`

## Chiave di recupero

[`54:73088`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Chiave di recupero
- 00000-11111-22222-33333 / 44444-55555-66666-77777
- Scrivila su carta. Non conservarla su questo computer.

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Salva su file → Centro sicurezza · Chiave salvata `54:73119`
- Fatto → Centro sicurezza · Cifratura `54:73023`

## Chiave salvata

[`54:73119`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Chiave salvata
- Salvata in chiave-recupero.txt. Spostala su un’unità esterna.

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Chiudi → Centro sicurezza · Cifratura `54:73023`

## Controlla chiave

[`54:73146`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Controlla una chiave di recupero
- Chiave
- 00000-11111-22222-…

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Annulla → Centro sicurezza · Cifratura `54:73023`
- Controlla → Centro sicurezza · Chiave valida `54:73177`

## Chiave valida

[`54:73177`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- La chiave è valida
- Questa chiave apre il disco di sistema.

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Prova un’altra → Centro sicurezza · Chiave errata `54:73206`
- Chiudi → Centro sicurezza · Cifratura `54:73023`

## Chiave errata

[`54:73206`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Chiave non valida
- Chiave
- 99999-00000-…
- Non apre il disco. Controlla di averla copiata per intero.

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Annulla → Centro sicurezza · Cifratura `54:73023`
- Riprova → Centro sicurezza · Controlla chiave `54:73146`

## Cambia passphrase

[`54:73238`] · 1920×1080

**Testi**

- Cifratura del disco
- Il disco è cifrato e si sblocca con il chip TPM
- Cifratura attiva
- LUKS2 · tieni al sicuro la chiave di recupero: è l’unico modo di aprire il disco se il TPM cambia.
- Cambia passphrase
- Attuale
- ••••••••
- Nuova
- ••••••••••••
- Conferma

**Uscite**

- ‹Velo› → Centro sicurezza · Cifratura `54:73023`
- Annulla → Centro sicurezza · Cifratura `54:73023`
- Cambia → Centro sicurezza · Cifratura `54:73023`

## Errore

[`54:73277`] · 1920×1080

**Testi**

- Panoramica
- Servizio non disponibile
- Impossibile parlare con snapd. Le autorizzazioni non possono essere lette.

**Uscite**

- Riprova → Centro sicurezza · Panoramica `54:72480`

## Menu

[`54:73303`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Secure Boot | Attivo | › → Centro sicurezza · Secure Boot `54:72522`
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | › → Centro sicurezza · Aggiornamenti `54:72570`
- ‹Fuori› → Centro sicurezza · Panoramica `54:72480`
- Guida | F1 → Aiuto · Inizio `54:122504`
- Segnala un problema |  → Centro sicurezza · Segnalazione `54:73360`
- Informazioni |  → Centro sicurezza · Informazioni `54:73410`

## Segnalazione

[`54:73360`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati
- Segnala un problema
- Si apre la pagina delle segnalazioni nel browser. Non vengono inviati dati automaticamente.

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Secure Boot | Attivo | › → Centro sicurezza · Secure Boot `54:72522`
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | › → Centro sicurezza · Aggiornamenti `54:72570`
- ‹Velo› → Centro sicurezza · Panoramica `54:72480`
- Annulla → Centro sicurezza · Panoramica `54:72480`
- Apri → Controllo · 01 Chiuso `30:406`

## Informazioni

[`54:73410`] · 1920×1080

**Testi**

- Panoramica
- Il computer è protetto
- Tutto a posto
- Disco cifrato · Secure Boot attivo · aggiornamenti di sicurezza installati
- Centro sicurezza
- Versione 1.0 · Ubuntu

**Uscite**

- Autorizzazioni app | 4 app hanno accesso alla cartella home | › → Centro sicurezza · Autorizzazioni `54:72628`
- Cifratura del disco | Attiva · protetta dal chip TPM | › → Centro sicurezza · Cifratura `54:73023`
- Secure Boot | Attivo | › → Centro sicurezza · Secure Boot `54:72522`
- Aggiornamenti di sicurezza | Automatici · ultimo controllo oggi | › → Centro sicurezza · Aggiornamenti `54:72570`
- ‹Velo› → Centro sicurezza · Panoramica `54:72480`
- Chiudi → Centro sicurezza · Panoramica `54:72480`
