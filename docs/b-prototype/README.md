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

## Tilgangsnivåer

| Rolle | Utstyr | Henvendelser | Brukere | Endringslogg |
|---|---|---|---|---|

## Designvalg
