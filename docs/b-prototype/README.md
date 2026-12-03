# Oppgave B – Systemutvikling

Hvordan prototypen startes står i [rot-README](../../README.md#kjør-prototypen).

## Funksjonalitet og hvor den ligger i koden

| Krav | Løst slik | Kode |
|---|---|---|
| Registrering og administrasjon av IT-utstyr | IT registrerer og endrer utstyr i administrasjonsgrensesnittet, med kategori fra en liste IT kan utvide. Reglene for status og tildeling ligger i modellen, så de gjelder både skjemaene og importen. Kassert utstyr er skjult i listen som standard og kan vises med et filter. | [modeller](../../src/inventory/models.py) · [administrasjon](../../src/inventory/admin.py) |
| Opprettelse og behandling av supporthenvendelser | Ansatte melder inn et problem med ett felt og eventuelt eget utstyr, og følger, kommenterer og gjenåpner egne henvendelser. IT setter behandler, prioritet, utstyr, status og løsning og kommenterer i administrasjonsgrensesnittet, og kan registrere en henvendelse på vegne av en ansatt. Statusreglene ligger i modellen. | [modeller](../../src/support/models.py) · [sider for ansatte](../../src/support/views.py) · [administrasjon](../../src/support/admin.py) · [maler](../../src/templates/support) |
| Administrasjon av brukere | Egen brukermodell med avdeling, lokasjon, stillingstittel og sluttdato. IT oppretter brukere med startpassord, tildeler roller, deaktiverer og vedlikeholder avdelinger og lokasjoner. Avdelingsleder oppretter ansatte i egen avdeling med startpassord, endrer navn, lokasjon og stillingstittel og deaktiverer, men kan ikke endre roller, sluttdato eller passord, og kan ikke aktivere en deaktivert bruker igjen. Deaktivering setter sluttdato til dagens dato når den mangler. Deaktiverte brukere er skjult i brukerlisten som standard og kan vises med et filter. Alle brukere kan bytte sitt eget passord på siden «Bytt passord», og nye passord må følge Djangos fire standardregler for styrke. | [modeller](../../src/accounts/models.py) · [administrasjon](../../src/accounts/admin.py) |
| Differensiering mellom ulike tilgangsnivåer | Fire roller som grupper i Django, med rettighetene definert i kode og synkronisert etter hver migrering. Administrasjonsgrensesnittet har ingen side for å endre eller slette roller. Alle sider krever innlogging, rollen avgjør hvem som kommer inn i administrasjonsgrensesnittet, og avgrensningen til egen avdeling gjøres på serveren for hver forespørsel. Se [Roller og rettigheter](#roller-og-rettigheter). | [roller](../../src/accounts/roles.py) · [administrasjonsgrensesnittet](../../src/accounts/admin_site.py) · [innstillinger](../../src/nexus/settings.py) |
| Lagring og gjenfinning av informasjon | Alt lagres i SQLite gjennom Djangos ORM. Listene i administrasjonsgrensesnittet har søk og filtre for utstyr, henvendelser, brukere og endringsloggen. | [utstyr](../../src/inventory/admin.py) · [henvendelser](../../src/support/admin.py) · [brukere](../../src/accounts/admin.py) · [endringslogg](../../src/audit/admin.py) |
| Presentasjon av relevant informasjon til brukerne | Én oversiktsside med innhold etter rolle: alle ser «Meld inn et problem», egne henvendelser med status, også de løste, og eget utstyr. Avdelingsleder ser i tillegg tall for avdelingen, og IT og Ledelse ser tall for hele organisasjonen og de ti siste endringene. | [oversiktssiden](../../src/nexus/views.py) · [maler](../../src/templates) |
| Mulighet for å endre og oppdatere eksisterende registreringer | Endringsskjemaene i administrasjonsgrensesnittet, avgrenset etter rolle. Modellene sier nei til ugyldige endringer, som tildelt utstyr som er Tilgjengelig, ny status på kassert utstyr og Løst uten løsning. Ingen kan slette, så utstyr kasseres og brukere deaktiveres. | [utstyr](../../src/inventory/models.py) · [henvendelser](../../src/support/models.py) · [brukere](../../src/accounts/models.py) |
| Historikk over hvem som har endret hva | Signaler skriver én loggpost per endret felt med tidspunkt, utfører, gammel og ny verdi, og logger rolleendringer, innlogginger og mislykkede innlogginger. En mellomvare holder på innlogget bruker, og ellers er utfører «system» eller «import». Ingen kan endre eller slette loggen, og siden for et utstyr viser historikken. | [signaler](../../src/audit/signals.py) · [utfører](../../src/audit/actor.py) · [loggsiden](../../src/audit/admin.py) · [historikk på utstyr](../../src/templates/admin/inventory/equipment/change_form.html) |

## Roller og rettigheter

Alle roller har Ansatt sine rettigheter i tillegg til sine egne.

| Rolle | Utstyr | Henvendelser | Brukere | Endringslogg |
|---|---|---|---|---|
| Ansatt | Ser eget | Melder, ser egne, kommenterer, gjenåpner | Ingen | Ingen |
| Avdelingsleder | Ser avdelingens, flytter det og tar det tilbake på lager. Utstyr som tas tilbake på lager uten ansvarlig avdeling, er ikke lenger avdelingens og forsvinner fra listen | Ser avdelingens | Oppretter med startpassord, endrer navn, lokasjon og stillingstittel, og deaktiverer i egen avdeling | Ingen tilgang til loggen, men ser historikken på avdelingens utstyr |
| IT | Alt unntatt sletting | Alt unntatt sletting | Oppretter, endrer, deaktiverer, tildeler roller | Les |
| Ledelse | Les alt | Les alt | Les alt | Les |

Ingen rolle kan slette ([0003](../adr/0003-retire-never-delete.md)). Rollene og rettighetene er begrunnet i [0005](../adr/0005-four-roles.md), [0014](../adr/0014-department-manager-scope.md) og [0015](../adr/0015-role-permissions.md). Avdelingsleder må ha en avdeling ([0036](../adr/0036-department-manager-needs-a-department.md)).

## Designvalg

Beslutningene bak prototypen står i [docs/adr](../adr), med begrunnelse, og flere av dem med alternativene som ble vurdert:

- [0001](../adr/0001-django-and-sqlite.md) Django og SQLite
- [0002](../adr/0002-one-shared-audit-app.md) Én felles endringslogg for hele løsningen
- [0003](../adr/0003-retire-never-delete.md) Ingenting slettes
- [0005](../adr/0005-four-roles.md) Fire roller: Ansatt, Avdelingsleder, IT og Ledelse
- [0006](../adr/0006-reject-consultant-access-proposal.md) Konsulentens forslag om tilgangsstyring avvises delvis
- [0007](../adr/0007-department-and-location-separate.md) Avdeling og lokasjon er to ulike ting
- [0008](../adr/0008-django-admin-for-staff.md) Administrasjonsgrensesnittet for IT, Avdelingsleder og Ledelse
- [0009](../adr/0009-equipment-fields.md) Feltene på utstyr
- [0010](../adr/0010-equipment-statuses.md) Fire statuser for utstyr
- [0011](../adr/0011-audit-log-is-the-history.md) Endringsloggen er historikken
- [0012](../adr/0012-audit-via-signals.md) Endringsloggen skrives med signaler i Django
- [0013](../adr/0013-deactivate-users.md) Brukere som slutter, deaktiveres
- [0014](../adr/0014-department-manager-scope.md) Hva Avdelingsleder kan gjøre i egen avdeling
- [0015](../adr/0015-role-permissions.md) Rettigheter per rolle
- [0016](../adr/0016-ticket-statuses-and-transitions.md) Henvendelsens livsløp
- [0017](../adr/0017-minimal-report-form.md) Ansatte fyller ut ett felt
- [0018](../adr/0018-ticket-fields-set-by-it.md) Feltene IT fyller ut på en henvendelse
- [0019](../adr/0019-role-scoped-overview.md) Én oversiktsside med innhold etter rolle

Skrevet etter at prototypen var bygget, etter en gjennomgang mot oppgaven:

- [0031](../adr/0031-password-rules-and-own-change.md) Passordregler og bytte av eget passord
- [0032](../adr/0032-resolved-tickets-on-the-overview.md) Løste henvendelser vises for melderen
- [0033](../adr/0033-department-manager-and-management-not-combined.md) Avdelingsleder og Ledelse gis ikke sammen
- [0034](../adr/0034-import-writes-files-only-with-the-load.md) Importen skriver filene bare sammen med innlastingen
- [0035](../adr/0035-grouped-events-on-the-overview.md) Oversiktssiden viser hendelser, ikke enkeltrader fra loggen
- [0036](../adr/0036-department-manager-needs-a-department.md) Avdelingsleder må ha en avdeling
