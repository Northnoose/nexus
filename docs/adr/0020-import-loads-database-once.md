# Importen lastes inn i databasen én gang

`import_legacy` bygger begge CSV-filene på nytt ved hver kjøring ([0004](0004-raw-data-read-only.md)). Deretter lastes `equipment.csv` inn i databasen, i én transaksjon. Finnes det allerede utstyr med gammel ID i databasen, hoppes innlastingen over. Innlastingen er alt eller ingenting: den kan ikke stoppe halvveis, og en ny kjøring legger ikke inn noe to ganger. Endringsloggen registrerer «import» som utfører.

Kommandoen gjelder bare det gamle utstyrsregisteret. Andre eksisterende systemer får hver sin importkommando, med de samme reglene for rensing ([0021](0021-cleaning-principle.md)) og sin egen sjekk på at de bare lastes inn én gang.

## Vurderte alternativer

Å hoppe over rad for rad når gammel ID allerede finnes. Det går i stykker, fordi samme gamle ID står på to ulike enheter ([0023](0023-duplicate-legacy-id.md)).

## Konsekvenser

En regel som endres etter innlasting, krever en ny, tom database for å slå gjennom. I drift kjøres importen én gang.
