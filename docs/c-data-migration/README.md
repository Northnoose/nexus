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

## Avviste rader

Rader som ikke importeres, med årsak, skrives til `data/clean/rejected-rows.csv`.

## Overføring fra andre eksisterende systemer

## Kjøring

Se [data/README.md](../../data/README.md).
