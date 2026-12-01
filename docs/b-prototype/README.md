# Oppgave B – Systemutvikling

Hvordan prototypen startes står i [rot-README](../../README.md#kjør-prototypen).

## Funksjonalitet og hvor den ligger i koden

| Krav | Løst slik | Kode |
|---|---|---|
| Registrering og administrasjon av IT-utstyr | | [src/inventory](../../src/inventory) |
| Opprettelse og behandling av supporthenvendelser | | [src/support](../../src/support) |
| Administrasjon av brukere | | [src/accounts](../../src/accounts) |
| Differensiering mellom ulike tilgangsnivåer | | [src/accounts](../../src/accounts) |
| Lagring og gjenfinning av informasjon | | |
| Presentasjon av relevant informasjon til brukerne | | [src/templates](../../src/templates) |
| Mulighet for å endre og oppdatere eksisterende registreringer | | |
| Historikk over hvem som har endret hva | | [src/audit](../../src/audit) |

## Roller og rettigheter

Alle roller har Ansatt sine rettigheter i tillegg til sine egne.

| Rolle | Utstyr | Henvendelser | Brukere | Endringslogg |
|---|---|---|---|---|
| Ansatt | Ser eget | Melder, ser egne, kommenterer, gjenåpner | Ingen | Ingen |
| Avdelingsleder | Ser avdelingens, flytter det og tar det tilbake på lager | Ser avdelingens | Oppretter, endrer og deaktiverer i egen avdeling | Ingen |
| IT | Alt unntatt sletting | Alt unntatt sletting | Oppretter, endrer, deaktiverer, tildeler roller | Les |
| Ledelse | Les alt | Les alt | Les alt | Les |

Ingen rolle kan slette ([0003](../adr/0003-retire-never-delete.md)). Rollene og rettighetene er begrunnet i [0005](../adr/0005-four-roles.md), [0014](../adr/0014-department-manager-scope.md) og [0015](../adr/0015-role-permissions.md).

## Designvalg
