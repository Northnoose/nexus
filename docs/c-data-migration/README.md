# Oppgave C – Databehandling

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

De importerte radene lastes inn i databasen én gang, i én transaksjon, og står i endringsloggen med utfører «import» ([0020](../adr/0020-import-loads-database-once.md)). Kategorier sammenlignes uten hensyn til store og små bokstaver, så `laptop` og `LAPTOP` blir én kategori. Hver rad går gjennom modellens validering før den lagres, og sier modellen nei til én rad, lastes ingenting inn. Koden ligger i [import_legacy.py](../../src/inventory/management/commands/import_legacy.py), og testene i [test_import.py](../../src/inventory/test_import.py).

## Avviste rader

Hver rad som ikke importeres, står i [data/clean/rejected-rows.csv](../../data/clean/rejected-rows.csv) med linjenummeret i eksporten, de originale verdiene og alle grunnene den ble avvist for.

## Overføring fra andre eksisterende systemer

## Kjøring

Se [data/README.md](../../data/README.md).
