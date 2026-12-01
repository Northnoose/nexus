# Oppgave A – Analyse og planlegging

## Situasjonen i dag

## Behov og utfordringer

## Mangler i informasjonen

Spørsmål stilt til oppdragsgiver står i [clarifications.md](clarifications.md).

## Vurdering av innspillene fra organisasjonen

## Løsningsforslag

## Vurderinger før utviklingen startet

Hver vurdering er skrevet ned som en egen beslutning i [docs/adr](../adr). Begrepene står i [GLOSSARY.md](../../GLOSSARY.md).

### Funksjonaliteten i Oppgave B

| Krav | Beslutninger |
|---|---|
| Registrering og administrasjon av IT-utstyr | [0008 Administrasjonsgrensesnittet](../adr/0008-django-admin-for-staff.md) · [0009 Feltene på utstyr](../adr/0009-equipment-fields.md) · [0010 Fire statuser](../adr/0010-equipment-statuses.md) |
| Opprettelse og behandling av supporthenvendelser | [0016 Livsløp](../adr/0016-ticket-statuses-and-transitions.md) · [0017 Ett felt for ansatte](../adr/0017-minimal-report-form.md) · [0018 Felt for IT](../adr/0018-ticket-fields-set-by-it.md) |
| Administrasjon av brukere | [0005 Fire roller](../adr/0005-four-roles.md) · [0007 Avdeling og lokasjon](../adr/0007-department-and-location-separate.md) · [0013 Deaktivering](../adr/0013-deactivate-users.md) · [0014 Avdelingsleder](../adr/0014-department-manager-scope.md) · [0015 Rettigheter per rolle](../adr/0015-role-permissions.md) |
| Differensiering mellom ulike tilgangsnivåer | [0005 Fire roller](../adr/0005-four-roles.md) · [0006 Konsulentens forslag](../adr/0006-reject-consultant-access-proposal.md) · [0014 Avdelingsleder](../adr/0014-department-manager-scope.md) · [0015 Rettigheter per rolle](../adr/0015-role-permissions.md) |
| Lagring og gjenfinning av informasjon | [0001 Django og SQLite](../adr/0001-django-and-sqlite.md) · [0003 Ingenting slettes](../adr/0003-retire-never-delete.md) · [0008 Administrasjonsgrensesnittet](../adr/0008-django-admin-for-staff.md) · [0011 Endringsloggen er historikken](../adr/0011-audit-log-is-the-history.md) |
| Presentasjon av relevant informasjon til brukerne | [0019 Oversiktsside etter rolle](../adr/0019-role-scoped-overview.md) · [0008 Administrasjonsgrensesnittet](../adr/0008-django-admin-for-staff.md) |
| Mulighet for å endre og oppdatere eksisterende registreringer | [0002 Felles endringslogg](../adr/0002-one-shared-audit-app.md) · [0003 Ingenting slettes](../adr/0003-retire-never-delete.md) · [0008 Administrasjonsgrensesnittet](../adr/0008-django-admin-for-staff.md) · [0012 Signaler](../adr/0012-audit-via-signals.md) · [0015 Rettigheter per rolle](../adr/0015-role-permissions.md) |

### Datasettet i Oppgave C

| Problem i dataene | Rader | Beslutning |
|---|---|---|
| Hele datasettet | Alle | [0004 Rådata endres aldri](../adr/0004-raw-data-read-only.md) · [0020 Innlasting én gang](../adr/0020-import-loads-database-once.md) · [0021 Prinsipp for rensing](../adr/0021-cleaning-principle.md) |
| Status med ulik skrivemåte og på engelsk | Alle | [0022 Status oversettes](../adr/0022-normalise-status.md) |
| Samme ID på to rader | 1003 (Printer), 1003 (Laptop) | [0023 Samme gamle ID](../adr/0023-duplicate-legacy-id.md) |
| Negativ ID | -1009 | [0024 Negativ ID](../adr/0024-negative-id.md) |
| Mangler utstyr | 1005 | [0025 Manglende kategori](../adr/0025-missing-category.md) |
| Tom «Ansvarlig» | 1003 (Printer), 1006 | [0026 Tom «Ansvarlig»](../adr/0026-empty-holder.md) |
| Avdeling i «Ansvarlig» | 1010, 1007 (avvises likevel, se 0028) | [0027 Ansvarlig avdeling](../adr/0027-department-as-holder.md) |
| Ukjent status | 1007 | [0028 Ukjent status](../adr/0028-unknown-status.md) |
| Utgått utstyr | 1008 | [0029 Kassert](../adr/0029-retired-equipment.md) |
| Bare fornavn i «Ansvarlig» | 1001, 1002, 1003 (Laptop), 1005 (avvises likevel, se 0025), -1009 | [0030 Fornavn](../adr/0030-first-name-matching.md) |

ID 1004 mangler i eksporten. Det er ikke en feil i dataene, og har ingen egen regel.
