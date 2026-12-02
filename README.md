# Dashboard della giornata (schermo / TV)

Mostra orologio, impegni di oggi e dei 3 giorni successivi (da Google Calendar), meteo di Colli a Volturno
(oggi, domani e ora per ora) e la scrittura del giorno. Tutto si aggiorna da solo tramite GitHub Actions.

## Installazione (una volta sola, circa 5 minuti)

1. Crea un repository GitHub (es. `dashboard`) e carica tutti questi file nella cartella principale (*Add file → Upload files*).
   **Una sola eccezione:** GitHub vuole il file `update.yml` dentro `.github/workflows/`. Aprilo su GitHub, tocca la matita (*Edit*),
   nel campo del nome scrivi `.github/workflows/update.yml` (le cartelle si creano da sole) e salva con *Commit changes*.
   Poi puoi cancellare la copia `update.yml` rimasta nella cartella principale.
2. **Calendario:** su Google Calendar, Impostazioni → il tuo calendario → *Integra il calendario* →
   copia l'**Indirizzo segreto in formato iCal**.
3. Nel repository: *Settings → Secrets and variables → Actions → New repository secret*
   Nome `ICAL_URL`, valore l'indirizzo copiato.
4. *Settings → Pages → Build and deployment → Source: **GitHub Actions***.
5. Scheda *Actions* → "Aggiorna e pubblica la dashboard" → *Run workflow*.
6. Dopo 1-2 minuti l'indirizzo della pagina compare in *Settings → Pages*. Aprilo sulla TV e premi "Schermo intero".

## Come si aggiorna
- Ogni 10 minuti: calendario, meteo e scrittura del giorno (la scrittura cambia da sola a ogni nuovo giorno).
- La pagina rilegge i dati ogni minuto e si ricarica da sola ogni 6 ore.
- Se i dati si fermano o una fonte fallisce, in basso a sinistra compare un avviso rosso.

## Privacy
Le GitHub Pages gratuite sono **pubbliche**: chiunque abbia l'indirizzo vede gli impegni. Usa un nome di
repository non indovinabile, non condividere il link e tieni `HIDE_LOCATION: "1"` (nasconde i luoghi).
Il segreto `ICAL_URL` resta privato e non compare mai nella pagina.

## Note
- GitHub può disattivare i workflow programmati dopo 60 giorni senza attività nel repository:
  se i dati si fermano, basta rilanciare il workflow a mano.
- La scrittura del giorno viene presa dal file `verses_2026.json` e `verses_2027.json` (estratti dai tuoi PDF);
  per gli anni senza file lo script la scarica da wol.jw.org. Per aggiungere un anno basta un nuovo file `verses_AAAA.json`. Sulla pagina pubblica compare solo il passo di oggi.
  Il file con tutti i passi è nel repository: se il repository è pubblico lo vedono tutti, quindi preferisci un repository privato
  per il codice e usa un servizio di hosting che pubblichi solo la cartella `_site`.
