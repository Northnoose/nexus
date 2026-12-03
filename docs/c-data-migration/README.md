# Oppgave C – Databehandling

Rensing og import av eksporten fra det gamle utstyrsregisteret, med kommandoen `import_legacy`.

## Datasettet

Eksporten ligger uendret i [data/raw/equipment-export.csv](../../data/raw/equipment-export.csv).

## Regler for rensing

| Problem i dataene | Rader | Avgjørelse | Begrunnelse |
|---|---|---|---|
| Gjelder alle rader | Alle | Importeres bare når alle felt kan utledes uten å gjette | [0021](../adr/0021-cleaning-principle.md) |
| Status med ulik skrivemåte og på engelsk | Alle | Oversettes uten hensyn til store og små bokstaver | [0022](../adr/0022-normalise-status.md) |
| Samme ID på to rader | 1003 (Printer), 1003 (Laptop) | Begge importeres, med merknad | [0023](../adr/0023-duplicate-legacy-id.md) |
| Negativ ID | -1009 | Tolkes som 1009, med merknad | [0024](../adr/0024-negative-id.md) |
| Mangler utstyr | 1005 | Avvises | [0025](../adr/0025-missing-category.md) |
| Tom «Ansvarlig» | 1003 (Printer), 1006 | Gyldig for ledig utstyr | [0026](../adr/0026-empty-holder.md) |
| Avdeling i «Ansvarlig» | 1010, 1007 (avvises likevel, se 0028) | Blir ansvarlig avdeling | [0027](../adr/0027-department-as-holder.md) |
| Ukjent status | 1007 | Avvises | [0028](../adr/0028-unknown-status.md) |
| Utgått utstyr | 1008 | Importeres som Kassert, navnet i merknad | [0029](../adr/0029-retired-equipment.md) |
| Bare fornavn i «Ansvarlig» | 1001, 1002, 1003 (Laptop), 1005 (avvises likevel, se 0025), -1009 | Tildeles ved nøyaktig ett treff, ellers avvises | [0030](../adr/0030-first-name-matching.md) |

ID 1004 mangler i eksporten. Det er ikke en feil i dataene, og har ingen egen regel.

## Resultat

Med demodataene gir eksporten **8 importerte og 2 avviste rader**. `manage.py import_legacy` skrev filene, og de er sjekket inn slik at resultatet kan leses uten å kjøre noe:

- Renset utstyr: [data/clean/equipment.csv](../../data/clean/equipment.csv)
- Avviste rader: [data/clean/rejected-rows.csv](../../data/clean/rejected-rows.csv)

| Linje | ID | Resultat |
|---|---|---|
| 2 | 1001 | I bruk, tildelt Erik |
| 3 | 1002 | I bruk, tildelt Anna |
| 4 | 1003 | Printer, Tilgjengelig, merknad om samme gamle ID |
| 5 | 1003 | Laptop, I bruk, tildelt Thomas, merknad om samme gamle ID |
| 6 | 1005 | Avvist: `mangler kategori` |
| 7 | 1006 | Keyboard, Tilgjengelig |
| 8 | 1007 | Avvist: `ukjent status 'Unknown'` |
| 9 | 1008 | Laptop, Kassert, ikke tildelt, merknad `Ansvarlig i gammelt register: Anna` |
| 10 | -1009 | Gammel ID 1009, I bruk, tildelt Erik, merknad `Opprinnelig ID -1009` |
| 11 | 1010 | Router, I bruk, ansvarlig avdeling IT |

De importerte radene lastes inn i databasen én gang, i én transaksjon, og står i endringsloggen med utfører «import» ([0020](../adr/0020-import-loads-database-once.md)). Kategorier sammenlignes uten hensyn til store og små bokstaver, så `laptop` og `LAPTOP` blir én kategori. Hver rad går gjennom modellens validering mens den vurderes, så en rad modellen ville sagt nei til, som en ID utenfor tallområdet eller en kategori over 100 tegn, blir avvist i stedet for å stoppe innlastingen. ID 0 og rader med flere verdier enn kolonner avvises også. Filene i `data/clean/` skrives først når innlastingen har gått gjennom, og en ny kjøring endrer verken databasen eller filene, så filene viser alltid det som er lastet inn ([0034](../adr/0034-import-writes-files-only-with-the-load.md)). Koden ligger i [import_legacy.py](../../src/inventory/management/commands/import_legacy.py), og testene i [test_import.py](../../src/inventory/test_import.py).

## Avviste rader

Hver rad som ikke importeres, står i [data/clean/rejected-rows.csv](../../data/clean/rejected-rows.csv) med linjenummeret der raden starter i eksporten, også når eksporten har tomme linjer, de originale verdiene og alle grunnene den ble avvist for.

`rejected-rows.csv` er arbeidslisten for det som gjenstår av overføringen:

1. IT går gjennom hver avvist rad sammen med den som kjenner utstyret. For 1005 spørres Maria i Bergen hva utstyret er. For 1007 sjekker IT serveren i Trondheim og setter riktig status ([0028](../adr/0028-unknown-status.md)).
2. Raden registreres for hånd i administrasjonsgrensesnittet, med gammel ID og en merknad om hvor opplysningene kom fra. Registreringen står da i endringsloggen med navnet på den som gjorde den.
3. En rad som ikke lar seg rette, for eksempel fordi utstyret ikke finnes lenger, får en kort begrunnelse i listen i stedet.
4. Når hver rad er registrert eller begrunnet, godkjenner IT-ansvarlig at overføringen er ferdig, og det gamle regnearket blir skrivebeskyttet. Da føres utstyret bare ett sted.

En rettet eksport kan ikke kjøres inn på nytt med `import_legacy`, fordi importen lastes inn én gang ([0020](../adr/0020-import-loads-database-once.md)). Det er valgt slik med vilje: utstyr kan allerede være endret i Nexus etter importen, og en ny kjøring kunne laget dubletter eller overskrevet endringene. Med bare to avviste rader er registrering for hånd raskere enn en ny import.

## Overføring fra andre eksisterende systemer

`import_legacy` gjelder bare det gamle utstyrsregisteret, og prototypen har ingen importkommando for andre systemer. Andre eksisterende systemer får hver sin importkommando, med de samme reglene for rensing og sin egen sjekk på at de bare lastes inn én gang ([0020](../adr/0020-import-loads-database-once.md)). Reglene i tabellen over er skrevet for alle eksporter med de samme kolonnene, ikke bare for disse ti radene ([0021](../adr/0021-cleaning-principle.md)). Tilfeller som ikke finnes i denne eksporten, som to brukere med samme fornavn og to like rader, har egne tester i [test_import.py](../../src/inventory/test_import.py).

De andre kildene Nexus har i dag, får hver sin vurdering:

- **Brukere fra HR eller katalogtjenesten.** Brukerne må inn før utstyret, fordi utstyr tildeles en bruker. Rekkefølgen blir derfor avdelinger og lokasjoner, så brukere, så utstyr. Brukere kobles på ansattnummer eller e-post, ikke på fornavn. Fornavn brukes i dag bare fordi det gamle registeret ikke har noe annet ([0030](../adr/0030-first-name-matching.md)). Ansatte som har sluttet, importeres som deaktiverte brukere med sluttdato, slik at historikken på utstyret deres beholdes ([0013](../adr/0013-deactivate-users.md)). En bruker uten avdeling eller lokasjon avvises etter samme prinsipp som utstyret ([0021](../adr/0021-cleaning-principle.md)).
- **Henvendelser i e-post.** E-post flyttes ikke inn. Den er fritekst uten status, melder eller utstyr i faste felt, så hver henvendelse måtte tolkes, og det strider mot prinsippet om å ikke gjette ([0021](../adr/0021-cleaning-principle.md)). Henvendelser som fortsatt er åpne, registrerer IT som nye henvendelser på vegne av den ansatte. Den gamle postkassen blir skrivebeskyttet og arkiveres så lenge Nexus' regler for oppbevaring krever, og slettes deretter.
- **Andre regneark med utstyr.** De går gjennom en egen kommando etter de samme reglene, som beskrevet over. Regneark fra Excel er ofte semikolonseparerte eller lagret i en annen tegnkoding enn UTF-8. `import_legacy` stopper derfor før den skriver noe når en kolonne mangler eller filen ikke er UTF-8, så en feil eksport aldri overskriver arbeidslisten i `rejected-rows.csv`.

Prototypen har ingen importkommando for brukere eller henvendelser. Vurderingene over er planen for når de trengs ([Oppgave E](../e-production/README.md)).

## Kjøring

Se [data/README.md](../../data/README.md).
