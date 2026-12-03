# Importen skriver filene bare sammen med innlastingen

Skrevet 2026-12-03, etter at prototypen var bygget. Endrer rekkefølgen i [0020](0020-import-loads-database-once.md) og «ved hver kjøring» i [0004](0004-raw-data-read-only.md).

`import_legacy` gjør nå dette, i denne rekkefølgen:

1. Finnes det allerede utstyr med gammel ID, stopper kommandoen uten å laste inn eller skrive noe. Filene i `data/clean/` viser da fortsatt importen som ble lastet inn.
2. Hver rad vurderes etter reglene i [0021](0021-cleaning-principle.md)–[0030](0030-first-name-matching.md). I tillegg avvises ID 0, rader med flere verdier enn kolonner, og rader som modellene ville sagt nei til, som en ID utenfor tallområdet til databasen eller en kategori over 100 tegn.
3. De godkjente radene lastes inn i én transaksjon ([0020](0020-import-loads-database-once.md)).
4. Først når innlastingen har gått gjennom, skrives `equipment.csv` og `rejected-rows.csv`.

Linjenummeret i `rejected-rows.csv` er linjen i eksporten der raden starter, også når eksporten har tomme linjer eller verdier som går over flere linjer.

Før skrev kommandoen filene på nytt ved hver kjøring, også når innlastingen ble hoppet over, og før innlastingen. Ble importen kjørt før brukerne fantes, og så på nytt, viste filene rader som aldri kom inn i databasen og som heller ikke sto på listen over avviste rader. Sa modellen nei til én rad, ble ingenting lastet inn, mens `equipment.csv` likevel viste radene som importert. Nå beskriver filene alltid det som faktisk er lastet inn, og de avviste radene er arbeidslisten til IT ([Oppgave C](../c-data-migration/README.md)).

## Vurderte alternativer

- **Stoppe med en feil ved ny kjøring.** Gjør en ny kjøring til en feil, selv om den bare bekrefter at importen er gjort.
- **Skrive filene på nytt og sammenligne med databasen.** Utstyr kan være endret i Nexus etter importen, så sammenligningen gir falske avvik.

## Konsekvenser

En endret regel slår fortsatt bare gjennom i en ny, tom database ([0020](0020-import-loads-database-once.md)).
