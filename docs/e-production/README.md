# Oppgave E – Videreutvikling og produksjonssetting

Dokumentet beskriver hvordan prototypen kan bli en løsning Nexus bruker i praksis, når organisasjonen vokser fra 120 til 2 500 ansatte. Det tar utgangspunkt i det prototypen gjør i dag. Alt som er merket **Anbefaling**, er ikke bygget.

## Fra prototype til produksjon

Prototypen er laget for 120 ansatte på tre lokasjoner i Norge. Slik er den i dag:

- Dataene ligger i én SQLite-fil, `src/db.sqlite3` ([innstillinger](../../src/nexus/settings.py), [0001](../adr/0001-django-and-sqlite.md)).
- Innstillingene stopper oppstarten når `DJANGO_SECRET_KEY` mangler og debug er av. Debug er av som standard. Tillatte vertsnavn leses fra `DJANGO_ALLOWED_HOSTS`.
- Brukerne logger inn med brukernavn og et lokalt passord. Det finnes ingen felles innlogging (SSO) og ingen tofaktor (MFA).
- Grensesnittet er bare på norsk. `LANGUAGE_CODE` er `nb`, og tekstene står rett i koden og malene, uten merking for oversettelse.
- IT, Avdelingsleder og Ledelse jobber i administrasjonsgrensesnittet i Django ([0008](../adr/0008-django-admin-for-staff.md)). Ansatte har egne, enkle sider.
- De fire rollene og rettighetene deres er definert i kode og synkroniseres etter hver migrering ([roles.py](../../src/accounts/roles.py), [0015](../adr/0015-role-permissions.md)).
- Endringsloggen får én post per endret felt, per rolleendring og per innlogging eller mislykket innlogging ([modellen](../../src/audit/models.py), [0012](../adr/0012-audit-via-signals.md)).
- Importen gjelder bare det gamle utstyrsregisteret, og den lastes inn én gang ([0020](../adr/0020-import-loads-database-once.md)).
- Løsningen har ingen API. Adressene er oversiktssiden, innmelding og visning av henvendelser, innlogging, utlogging, bytte av eget passord og administrasjonsgrensesnittet ([urls.py](../../src/nexus/urls.py)).
- Det finnes ingen sikkerhetskopi, ingen overvåking og ikke noe loggoppsett i innstillingene. Repoet har ikke noe oppsett for drift eller automatisk testkjøring.

Tabellen viser hva hver forventet utvikling krever.

| Utvikling | Det som ikke holder i prototypen | Anbefaling |
|---|---|---|
| Fra 120 til 2 500 ansatte | Én SQLite-fil. Endringsloggen vokser med hver innlogging. IT og Avdelingsleder oppretter brukere for hånd. Importen kobler «Ansvarlig» på fornavn, som gir flere treff jo flere som er ansatt ([0030](../adr/0030-first-name-matching.md)). | PostgreSQL. Brukere hentes fra HR-systemet, og innlogging går via Nexus' identitetsløsning. Kobling på ansattnummer eller e-post. |
| Lokasjoner i flere land | Bare norsk. Én tidssone, `Europe/Oslo`. En lokasjon har bare et navn, ikke land eller tidssone ([modellen](../../src/accounts/models.py)). | Oversettelse, land og tidssone per lokasjon, og dataplassering etter personvernregelverket. |
| Eksterne samarbeidspartnere | Alle nye brukere får rollen Ansatt automatisk. Det finnes ingen rolle for brukere utenfor Nexus. | En egen rolle for partnere, avgrenset på serveren, med påkrevd sluttdato og MFA. |
| Integrasjon med eksisterende systemer | Ingen API. Importen er én kommando som laster det gamle utstyrsregisteret inn i databasen én gang. | Et API med egen konto per system. HR-systemet styrer deaktivering. |
| Vedlikehold av andre utviklere | Beslutningene, begrepene, arbeidsloggen og testene finnes. Det finnes ingen automatisk testkjøring og ikke noe testmiljø. | Automatisk testkjøring, et testmiljø og fast kodegjennomgang. |

**Anbefaling:** Gå fram i fire trinn.

1. Avgjør om Nexus skal bygge videre eller kjøpe et ferdig verktøy (se [Økonomiske forhold](#økonomiske-forhold)).
2. Gjør løsningen klar for drift i Norge: PostgreSQL, SSO med MFA, HTTPS, sikkerhetskopi og overvåking. Ta den i bruk på én lokasjon først.
3. Ta den i bruk på de andre lokasjonene, én om gangen. Koble på HR-systemet.
4. Legg til flere språk, tidssoner, partnertilgang og flere integrasjoner før de første lokasjonene utenfor Norge starter.

## Tekniske forhold

**Database.** Prototypen bruker SQLite, som er én fil på én maskin. Koden bruker bare Djangos ORM og har ingen SQL skrevet for SQLite. Modellene kan derfor flyttes til PostgreSQL uten omskriving ([0001](../adr/0001-django-and-sqlite.md)).
**Anbefaling:** PostgreSQL som administrert tjeneste, med egen databasebruker for løsningen.

**Endringsloggen vokser.** Hver endring av et felt og hver innlogging gir én post. Med 2 500 ansatte blir tabellen stor. Listen sorteres på tidspunkt, men tabellen har ingen egne indekser på tidspunkt eller objekt ([modellen](../../src/audit/models.py)). I dag kan den som har tilgang til databasefilen, endre loggen ([0012](../adr/0012-audit-via-signals.md)).
**Anbefaling:** Indekser på tidspunkt og på objekttype med objekt-ID. En regel for hvor lenge innlogginger og endringer lagres, avtalt med Sikkerhetsansvarlig og Økonomiansvarlig. Databasebrukeren til løsningen får bare lese og legge til i loggtabellen, ikke endre eller slette.

**Innstillinger.** Innstillingene feiler lukket: uten en ekte `DJANGO_SECRET_KEY` starter ikke løsningen når debug er av, og debug er av som standard ([settings.py](../../src/nexus/settings.py)). Det er et godt utgangspunkt. Innstillingene mangler likevel det en produksjon trenger. `STATIC_ROOT` er ikke satt. Det finnes ingen innstillinger for HTTPS og sikre informasjonskapsler. `LOGGING` er ikke satt.
**Anbefaling:** Legg til disse innstillingene, hent hemmeligheter fra et hemmelighetslager og kjør `python manage.py check --deploy` ved hver endring.

**Innlogging, SSO og MFA.** I dag logger alle inn med et lokalt passord. IT og Avdelingsleder setter startpassordet, og bare IT kan sette nytt passord for en annen bruker. Mislykkede innlogginger står i endringsloggen.
**Anbefaling:** Innlogging via Nexus' identitetsløsning med OIDC eller SAML, og MFA påkrevd der. Lokale passord slås av for alle unntatt superbrukeren, som er nødkontoen ([0005](../adr/0005-four-roles.md)). Da stopper en ansatt som slutter, å kunne logge inn når kontoen stenges i identitetsløsningen. Et stjålet passord alene gir heller ikke tilgang ([Oppgave D](../d-incident/README.md)).

**Roller.** Rollene og rettighetene står i kode, og administrasjonsgrensesnittet har ingen side for å endre dem ([roles.py](../../src/accounts/roles.py)). En ny rolle krever en ny versjon av løsningen. Det er en fordel, fordi hver endring i tilgang da går gjennom kodegjennomgang. Avdelingsleder er avgrenset til egen avdeling på serveren ([0014](../adr/0014-department-manager-scope.md)). IT ser alt i hele organisasjonen.
**Anbefaling:** Med mange land bør IT kunne avgrenses til egne lokasjoner, på samme måte som Avdelingsleder er avgrenset til egen avdeling. Den femte rollen som ble vurdert i [0005](../adr/0005-four-roles.md), en egen rolle som alene tildeler roller, er verdt det ved 2 500 ansatte.

**Partnertilgang.** Prototypen har ingen rolle for brukere utenfor Nexus. Hver ny bruker får rollen Ansatt automatisk (`add_new_user_to_employees` i [roles.py](../../src/accounts/roles.py)), og en Ansatt kan melde inn henvendelser og se eget utstyr.
**Anbefaling:** En egen rolle for partnere, uten rollen Ansatt. Den slipper aldri inn i administrasjonsgrensesnittet, og den ser bare det ledelsen bestemmer. Et eksempel er en leverandør som ser henvendelsene om utstyret den reparerer. Avgrensningen gjøres på serveren, som for Avdelingsleder. Hver partner får personlig konto, aldri en delt ([0006](../adr/0006-reject-consultant-access-proposal.md)). Partnerkontoer får påkrevd sluttdato og MFA.

**Sluttdato stenger ikke tilgangen.** I dag setter deaktivering sluttdatoen når den mangler. En sluttdato fram i tid deaktiverer ikke brukeren når datoen kommer ([modellen](../../src/accounts/models.py)).
**Anbefaling:** En daglig jobb som deaktiverer brukere med passert sluttdato. Den blir viktigst for partnere og når HR-systemet setter sluttdatoen.

**Administrasjonsgrensesnittet.** Det passer for IT, som jobber i løsningen hver dag. Utseendet kan bare tilpasses litt ([0008](../adr/0008-django-admin-for-staff.md)).
**Anbefaling:** Behold det for IT. Lag egne sider for Avdelingsleder og partnere når de blir mange.

**API og integrasjoner.** Løsningen har ingen API i dag. Importen er en kommando for det gamle utstyrsregisteret, og den lastes inn én gang ([0020](../adr/0020-import-loads-database-once.md), [import_legacy.py](../../src/inventory/management/commands/import_legacy.py)). Andre systemer får hver sin importkommando etter samme regler for rensing ([0021](../adr/0021-cleaning-principle.md)). En engangsimport holder ikke for systemer som endrer seg hver dag.
**Anbefaling:**

- Et API, for eksempel med Django REST framework. Hvert system får sin egen konto og sin egen rolle, så endringsloggen viser hvilket system som gjorde endringen.
- Alle endringer fra API-et går gjennom modellene. Da gjelder valideringen og endringsloggen også for integrasjonene. `QuerySet.update()` og `bulk_create()` går utenom endringsloggen og brukes ikke ([0012](../adr/0012-audit-via-signals.md)).
- HR-systemet er kilden til ansatte. Det oppretter brukere, setter avdeling og lokasjon, og sender sluttdato. Nexus deaktiverer brukeren på sluttdatoen. Utstyret blir stående og vises som «Utstyr hos deaktiverte brukere» på oversiktssiden til IT ([0013](../adr/0013-deactivate-users.md), [0019](../adr/0019-role-scoped-overview.md)).
- Brukere og utstyr kobles på en fast nøkkel, som ansattnummer og serienummer, ikke på fornavn ([0030](../adr/0030-first-name-matching.md)).
- Regelen fra rensingen gjelder fortsatt. Det som ikke kan utledes uten å gjette, legges i en arbeidsliste for IT og importeres ikke ([0021](../adr/0021-cleaning-principle.md)).

**Språk.** `LANGUAGE_CODE` er `nb`. Feltnavn, menyer og maler har norsk tekst skrevet rett inn, uten merking for oversettelse.
**Anbefaling:** Merk all tekst for oversettelse med Djangos støtte for flere språk, og la hver bruker velge språk. Begrepene i [GLOSSARY.md](../../GLOSSARY.md) får en avtalt oversettelse, så Kassert og Deaktivert betyr det samme på alle språk.

**Tidssoner.** `USE_TZ` er på, så tidspunkter lagres i UTC. Alle ser dem likevel i `Europe/Oslo`. Sluttdatoen ved deaktivering er dagens dato i Oslo.
**Anbefaling:** Gi hver lokasjon et land og en tidssone. Vis tidspunkter i tidssonen til brukerens lokasjon.

**Sikkerhetskopi og overvåking.** Prototypen har ingen av delene.
**Anbefaling:** Automatisk sikkerhetskopi av databasen med gjenoppretting til et valgfritt tidspunkt, og en kopi i et annet datasenter i samme region. Varsel når en sikkerhetskopi feiler, og fast prøve på gjenoppretting. Oversikt over oppetid, feil og svartider, med varsel til IT. Varsel når endringsloggen viser mange mislykkede innlogginger. Hendelsene i [Oppgave D](../d-incident/README.md) viser hvorfor: nattens sikkerhetskopiering har feilet, og et internt system er utilgjengelig.

**Drift og dataplassering.** Løsningen lagrer personopplysninger: navn, e-post, avdeling, lokasjon, stillingstittel, sluttdato, innlogginger og teksten i henvendelser. Ingenting slettes ([0003](../adr/0003-retire-never-delete.md)), så opplysninger om tidligere ansatte blir liggende. Prototypen har ingen rutine for anonymisering.
**Anbefaling:** Drift i EU/EØS hos en leverandør med databehandleravtale. En vurdering av personvernkonsekvenser før løsningen tas i bruk. Egen vurdering av overføring for land utenfor EU/EØS. En rutine for anonymisering av tidligere ansatte etter en fast tid, avtalt med Økonomiansvarlig.

**Vedlikehold av andre utviklere.** Repoet har beslutningene i [docs/adr](../adr), begrepene i [GLOSSARY.md](../../GLOSSARY.md), arbeidsloggen i [work-log.md](../work-log.md) og tester i hver app. [README.md](../../README.md#kjør-prototypen) viser hvordan prototypen startes. Bare Django er låst til én versjon i [requirements.txt](../../src/requirements.txt).
**Anbefaling:** Automatisk testkjøring og `check --deploy` ved hver endring. Et testmiljø med anonymiserte data. Låste versjoner av alle avhengigheter. Kodegjennomgang før hver endring går i drift.

## Økonomiske forhold

**Bygge videre eller kjøpe.** Et ferdig verktøy for IT-drift, som GLPI eller Jira Service Management, ble vurdert før prototypen ([0001](../adr/0001-django-and-sqlite.md)). Ved 120 ansatte i ett land var egen kode et rimelig valg. Ved 2 500 ansatte i flere land må valget tas på nytt. Et ferdig verktøy har ofte SSO, flere språk, API og brukerstøtte fra leverandøren. Egen kode passer nøyaktig til Nexus, som avgrensningen per avdeling og reglene for rensing. Til gjengjeld betaler Nexus for utviklere og drift så lenge løsningen lever.
**Anbefaling:** Sammenlign før trinn 2. Prototypen er nyttig uansett valg. Rollene, statusene, reglene for rensing og beslutningene i [docs/adr](../adr) er en kravspesifikasjon også for et kjøpt verktøy.

**Kostnader ved å bygge videre.**

- Folk: minst to utviklere som kjenner koden, drift og brukerstøtte.
- Drift: databaseserver, applikasjonsserver, sikkerhetskopi, overvåking og et testmiljø.
- Lisenser: identitetsløsningen for SSO og MFA. Nexus har trolig en fra før, men det må sjekkes.
- Engangskostnader: overføring av data per lokasjon, oversettelse, opplæring og en sikkerhetstest før oppstart.

**Kostnader ved å kjøpe.** Lisens per bruker eller per IT-medarbeider, oppsett, integrasjoner og overføring av data. I tillegg kommer kostnaden ved å bytte leverandør senere.

Dokumentet gir ingen beløp. De krever priser fra leverandører og Nexus' egne lønnskostnader.

Daglig leder vil ha en løsning som er rimelig og kan tas i bruk raskt. Innføring i trinn sprer kostnaden. Det første trinnet bruker det som allerede er bygget.

## Organisatoriske forhold

**Eierskap.** Prototypen har ingen eier i organisasjonen.
**Anbefaling:** Én systemeier i Nexus, for eksempel IT-ansvarlig, prioriterer endringene. Hvert dataområde har et klart ansvar: IT for utstyr og henvendelser, HR for brukerdata når HR-systemet styrer dem, og Sikkerhetsansvarlig for roller og gjennomgang av endringsloggen.

**Kontroll med tilgang.** IT kan i dag gi andre brukere mer tilgang, for eksempel rollen IT. Det oppdages bare i ettertid, gjennom endringsloggen ([0005](../adr/0005-four-roles.md)).
**Anbefaling:** Sikkerhetsansvarlig går gjennom rollene og rolleendringene i endringsloggen med faste mellomrom. Partnerkontoer godkjennes av en kontaktperson i Nexus.

**Opplæring.**
**Anbefaling:**

- Ansatte fyller ut ett felt for å melde inn et problem ([0017](../adr/0017-minimal-report-form.md)). En kort veiledning er nok.
- Avdelingsledere lærer hva de kan og ikke kan gjøre i egen avdeling ([0014](../adr/0014-department-manager-scope.md)).
- IT lærer administrasjonsgrensesnittet, importen og oppfølgingen av avviste rader.
- Partnere får en egen veiledning for sin del av løsningen.
- Veiledningene finnes på språket til hver lokasjon.

**Innføring per lokasjon.**
**Anbefaling:**

- Start med én lokasjon. Importer lokasjonens register med en egen importkommando per kilde, med de samme reglene for rensing ([0021](../adr/0021-cleaning-principle.md)) og sin egen sjekk på at den bare lastes inn én gang. `import_legacy` kan ikke brukes på nytt for neste lokasjon: den hopper over innlastingen så snart det finnes utstyr med gammel ID ([0020](../adr/0020-import-loads-database-once.md)).
- Lokal IT følger opp hver avvist rad med den som kjenner utstyret, og registrerer den for hånd.
- Det gamle regnearket blir skrivebeskyttet når lokasjonen starter, så ingen fører utstyr i to registre.
- Neste lokasjon starter når den første fungerer.
- Før et nytt land starter, er språket, tidssonen, personvernvurderingen og en lokal IT-kontakt på plass.

**Brukerstøtte.**
**Anbefaling:**

- Problemer med selve løsningen meldes som henvendelser i løsningen.
- Lokal IT tar første linje på hver lokasjon. Utviklerne tar det lokal IT ikke løser.
- Åpningstidene dekker tidssonene til alle lokasjonene.
- Når løsningen er nede, kan ingen melde inn henvendelser der. Det trengs derfor en reserve, som telefon eller e-post til IT.
- En rutine for hendelser, med prioriteringene fra [Oppgave D](../d-incident/README.md).

**Vedlikehold av andre utviklere.**
**Anbefaling:** Minst to utviklere kjenner koden, så løsningen ikke står og faller på én person. En ny utvikler starter med [README.md](../../README.md), [GLOSSARY.md](../../GLOSSARY.md) og beslutningene i [docs/adr](../adr). Nexus avgjør om dokumentasjonen skal over på engelsk når det finnes utviklere i flere land.
