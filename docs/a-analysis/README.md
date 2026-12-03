# Oppgave A – Analyse og planlegging

Dette dokumentet beskriver situasjonen i Nexus, behovene bak innspillene fra organisasjonen og løsningen jeg foreslår. Vurderingene ble skrevet ned før utviklingen startet, som egne beslutninger i [docs/adr](../adr) (commit `Record pre-development decisions: ADRs, glossary, clarifications`). Teksten i dette dokumentet er skrevet etterpå. Den samler vurderingene og viser hvordan de er løst i prototypen.

## Situasjonen i dag

Nexus har 120 ansatte fordelt på tre lokasjoner. Utstyr, henvendelser og informasjon til ansatte håndteres i dag med Excel, e-post og manuelle rutiner. Det gir manglende oversikt, dobbeltarbeid, tap av informasjon og frustrasjon blant ansatte.

Eksporten fra det gamle utstyrsregisteret viser hvordan dette ser ut i praksis. Status er skrevet på engelsk og med ulik skrivemåte. Samme ID står på to ulike enheter. Én rad har negativ ID, og én rad mangler kategori. Kolonnen «Ansvarlig» blander personer og avdelinger, og personene står bare med fornavn. Hvordan hver rad er håndtert, står i [Oppgave C](../c-data-migration/README.md).

Organisasjonen venter betydelig vekst de neste fem årene, men har ingen langsiktig IT-strategi.

## Behov og utfordringer

Behovene, slik jeg leser bakgrunnen og innspillene:

- **Ett register for utstyr.** Det skal vise hvem som har hvilket utstyr, hvor det er og hvilken status det har. Verdiene skal være faste, ikke fritekst.
- **Henvendelser samlet i løsningen.** Et problem meldes inn, behandles og løses på én henvendelse, ikke i e-post.
- **Historikk som ikke forsvinner.** Utstyr og brukere skal kunne spores også etter kassering og avgang.
- **Styrt tilgang.** Hver bruker skal se og endre bare det rollen gir lov til. Det skal være kjent hvem som har endret hva.
- **Lav terskel.** Ansatte skal kunne melde inn et problem uten opplæring. Løsningen skal være rimelig og kunne tas i bruk raskt.
- **Overføring av eksisterende data.** Det gamle registeret skal inn i løsningen uten at feilene følger med.

Utfordringene:

- Innspillene trekker i ulike retninger. Avdelingsleder vil endre mer selv, mens Sikkerhetsansvarlig vil kontrollere tilgangen.
- Konsulentens forslag om én felles administratorkonto svekker sporbarheten Sikkerhetsansvarlig ber om.
- Dataene som skal overføres, er ufullstendige og delvis motstridende.
- Veksten er ikke tallfestet, og det finnes ingen IT-strategi å bygge på. Prototypen er laget for 120 ansatte og tre lokasjoner, med valg som kan tas videre i drift ([0001](../adr/0001-django-and-sqlite.md)).
- Bakgrunnen nevner intern informasjonsflyt, men ingen innspill sier hva som mangler. Prototypen dekker det bare for henvendelser, gjennom kommentarene på hver henvendelse ([0018](../adr/0018-ticket-fields-set-by-it.md)).

## Mangler i informasjonen

Spørsmål stilt til oppdragsgiver står i [clarifications.md](clarifications.md).

## Vurdering av innspillene fra organisasjonen

Innspillene er behandlet som behov, ikke som endelige krav, slik oppgaven sier.

**Daglig leder** vil se alt som skjer i organisasjonen samlet, og vil ha en løsning som er enkel, rimelig og rask å ta i bruk. Oversiktssiden på `/` viser innhold etter rolle ([0019](../adr/0019-role-scoped-overview.md)). Daglig leder får rollen Ledelse ([0005](../adr/0005-four-roles.md)) og ser åpne henvendelser per status, nye henvendelser uten behandler, utstyr per status og lokasjon, utstyr hos deaktiverte brukere og de ti siste endringene. Løsningen bygger på Django og SQLite, som er gratis og ikke krever en databaseserver ([0001](../adr/0001-django-and-sqlite.md)). IT, Avdelingsleder og Ledelse bruker Djangos ferdige administrasjonsgrensesnitt, så lite må utvikles før løsningen kan tas i bruk ([0008](../adr/0008-django-admin-for-staff.md)).

**IT-ansvarlig** mangler oversikt over hvem som har hvilket utstyr, hva som er meldt inn og hva som er løst. Utstyr har ett felt for tildelt person og ett for ansvarlig avdeling ([0009](../adr/0009-equipment-fields.md)). Hver henvendelse har én av statusene Ny, Under behandling, Venter på melder og Løst ([0016](../adr/0016-ticket-statuses-and-transitions.md)). Listene over utstyr, henvendelser og brukere i administrasjonsgrensesnittet har søk og filtre. Oversiktssiden til IT viser tallene samlet, med lenker til henvendelsene og utstyret i administrasjonsgrensesnittet ([0019](../adr/0019-role-scoped-overview.md)).

**Ansatt** vil melde inn et problem uten å fylle ut mye. Skjemaet har ett påkrevd felt, «Hva er problemet?», og et valgfritt valg blant eget utstyr ([0017](../adr/0017-minimal-report-form.md)). Melder, tidspunkt, avdeling og lokasjon fylles inn automatisk. Ansatte kommer aldri inn i administrasjonsgrensesnittet, men bruker egne, enkle sider ([0008](../adr/0008-django-admin-for-staff.md)). Innlogging kreves likevel, ellers vet ikke IT hvem som meldte inn problemet.

**Økonomiansvarlig** vil beholde all historikk, også etter at utstyr er kassert og ansatte har sluttet. Ingen rolle kan slette ([0003](../adr/0003-retire-never-delete.md)). Utstyr som tas ut av bruk, får status Kassert ([0010](../adr/0010-equipment-statuses.md)). Brukere som slutter, blir deaktivert og beholder historikken ([0013](../adr/0013-deactivate-users.md)). Hvem som har hatt hvilket utstyr, leses ut av endringsloggen og vises på siden for utstyret ([0011](../adr/0011-audit-log-is-the-history.md)). Løsningen har ingen rapporter for økonomi. En egen tabell for tildelinger er foreslått som videreutvikling i [0011](../adr/0011-audit-log-is-the-history.md). Personopplysninger om tidligere ansatte blir liggende, og en rutine for anonymisering mangler ([0003](../adr/0003-retire-never-delete.md)).

**Avdelingsleder** vil administrere egen avdeling uten å kontakte IT hver gang. Avdelingsleder kan opprette, endre og deaktivere ansatte i egen avdeling ([0014](../adr/0014-department-manager-scope.md)). Avdelingsleder kan også flytte avdelingens utstyr mellom avdelingens ansatte, ta det tilbake på lager og lese avdelingens henvendelser. Det som gir tilgang eller koster penger, blir hos IT: roller, nytt utstyr og kassering. Avgrensningen til egen avdeling håndheves på serveren ([0014](../adr/0014-department-manager-scope.md)).

**Sikkerhetsansvarlig** vil kontrollere hvem som har tilgang til informasjon, og hvem som har gjort endringer. Tilgangen styres av fire roller med faste rettigheter ([0005](../adr/0005-four-roles.md), [0015](../adr/0015-role-permissions.md)). Alle tilgangssjekker skjer på serveren ([0006](../adr/0006-reject-consultant-access-proposal.md)). Alle endringer i utstyr, henvendelser, brukere og roller havner i én felles endringslogg, med utfører, tidspunkt, gammel og ny verdi ([0002](../adr/0002-one-shared-audit-app.md), [0012](../adr/0012-audit-via-signals.md)). Innlogginger og mislykkede innlogginger logges også. Ingen kan endre eller slette loggen i løsningen. Sikkerhetsansvarlig får rollen Ledelse og kan lese loggen. To svakheter er kjent. IT kan gi andre brukere mer tilgang, for eksempel rollen IT, og det oppdages bare i ettertid ([0005](../adr/0005-four-roles.md)). Den som har tilgang til databasefilen, kan endre loggen ([0012](../adr/0012-audit-via-signals.md)).

**Ekstern konsulent** foreslo to ting, og begge er besvart i [0006](../adr/0006-reject-consultant-access-proposal.md). Det første forslaget er å håndtere tilgangsstyringen «direkte i brukergrensesnittet». Det kan leses på to måter, og oppdragsgiver bekreftet at roller skal administreres i et skjermbilde ([avklaringer](clarifications.md)). Det er godtatt: IT tildeler roller i administrasjonsgrensesnittet. Å styre tilgang ved å skjule knapper og menyer er avvist, fordi en skjult knapp aldri skal være den eneste sperren. Det andre forslaget er én felles administratorkonto for avdelingslederne. Det er avvist. Med en delt konto viser endringsloggen ikke hvem som gjorde hva, kontoen kan ikke stenges for én leder som slutter, og passordet spres. Alle får personlig konto.

## Løsningsforslag

Løsningen er en nettbasert prototype i Django 5.2 med SQLite ([0001](../adr/0001-django-and-sqlite.md)). Django gir innlogging, roller, tilgangskontroll og et administrasjonsgrensesnitt ferdig. Tiden går derfor til Nexus' behov og ikke til infrastruktur. SQLite krever ingen databaseserver og er nok for 120 ansatte. Modellene kan flyttes til PostgreSQL når løsningen skal i drift. Et ferdig verktøy for IT-drift er et reelt alternativ for Nexus, men oppgaven ber om en prototype jeg utvikler selv. Valget av Django var tatt før arbeidet startet. Derfor ligger Django-skjelettet allerede i den første commiten, og [0001](../adr/0001-django-and-sqlite.md) skriver ned begrunnelsen senere samme dag.

Løsningen dekker tre områder:

- **Utstyr**: et register med kategori, lokasjon, status, tildelt person og ansvarlig avdeling ([0009](../adr/0009-equipment-fields.md), [0010](../adr/0010-equipment-statuses.md)).
- **Henvendelser**: ansatte melder inn problemer, og IT behandler dem ([0016](../adr/0016-ticket-statuses-and-transitions.md), [0017](../adr/0017-minimal-report-form.md), [0018](../adr/0018-ticket-fields-set-by-it.md)).
- **Brukere**: en egen brukermodell med avdeling, lokasjon og sluttdato. Brukere som slutter, blir deaktivert ([0007](../adr/0007-department-and-location-separate.md), [0013](../adr/0013-deactivate-users.md)).

IT, Avdelingsleder og Ledelse arbeider i Djangos administrasjonsgrensesnitt, som gir søk, filtre og skjemaer uten egen kode ([0008](../adr/0008-django-admin-for-staff.md)). Ansatte bruker egne, enkle sider: oversiktssiden med egne henvendelser og eget utstyr, skjemaet for å melde inn et problem, siden for hver henvendelse og siden for å bytte passord. Oversiktssiden viser i tillegg tall etter rolle ([0019](../adr/0019-role-scoped-overview.md)).

Løsningen har fire roller: Ansatt, Avdelingsleder, IT og Ledelse ([0005](../adr/0005-four-roles.md)). Alle roller har Ansatt sine rettigheter. Alle sider krever innlogging, og tilgangen sjekkes på serveren for hver forespørsel ([0006](../adr/0006-reject-consultant-access-proposal.md), [0015](../adr/0015-role-permissions.md)). Ingen rolle kan slette ([0003](../adr/0003-retire-never-delete.md)).

Én felles endringslogg viser hvem som endret hva, og når ([0002](../adr/0002-one-shared-audit-app.md)). Den skrives av signaler i Django, så en ny side blir logget uten egen kode ([0012](../adr/0012-audit-via-signals.md)). Den er også historikken for utstyret ([0011](../adr/0011-audit-log-is-the-history.md)).

Det gamle utstyrsregisteret overføres med kommandoen `import_legacy`. Rådata endres aldri ([0004](../adr/0004-raw-data-read-only.md)). Bare rader som kan utledes uten å gjette, importeres ([0021](../adr/0021-cleaning-principle.md)). Avviste rader havner i en egen fil som IT følger opp. Innlastingen i databasen skjer én gang, i én transaksjon ([0020](../adr/0020-import-loads-database-once.md)).

Hvordan hvert krav er løst, og hvor koden ligger, står i [Oppgave B](../b-prototype/README.md). Reglene for rensing og resultatet av importen står i [Oppgave C](../c-data-migration/README.md).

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
