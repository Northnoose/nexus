# Oppgave F – Kritisk vurdering av egen løsning

Dokumentet vurderer prototypen slik den er bygget, med henvisninger til koden, testene og beslutningene i [docs/adr](../adr).

## 1. Hva er den største svakheten ved løsningen din?

Den største svakheten er at tilgangskontrollen hviler på at IT og den som drifter serveren, er til å stole på. IT kan gi seg selv eller andre rollene Avdelingsleder, IT og Ledelse i administrasjonsgrensesnittet. Det oppdages bare i ettertid, når noen leser rolleendringene i endringsloggen ([0005](../adr/0005-four-roles.md)). Ingen kan endre eller slette endringsloggen i løsningen, heller ikke superbrukeren. Den som har tilgang til databasefilen `src/db.sqlite3`, kan likevel endre både data og logg uten spor ([0012](../adr/0012-audit-via-signals.md)). Sikkerhetsansvarlig får kontroll med tilgang og endringer bare så lenge disse personene ikke misbruker tilgangen sin.

Passordene er den nest største svakheten:

- Avdelingsleder setter startpassordet for nye ansatte og kjenner det derfor ([0014](../adr/0014-department-manager-scope.md)). Den ansatte kan bytte det på siden «Bytt passord», men ingenting krever at det skjer.
- Mislykkede innlogginger logges, men ingenting stopper gjentatte forsøk.

Regler for passordstyrke og siden «Bytt passord» kom først inn etter en gjennomgang av løsningen mot oppgaven, dagen for levering ([arbeidslogg](../work-log.md)).

## 2. Hvilke tekniske valg er du mest fornøyd med, og hvorfor?

**Reglene ligger i modellene.** Utstyr og henvendelser sjekker selv at de er gyldige. Utstyr som er Tilgjengelig eller Kassert, kan ikke være tildelt noen, og Kassert er endelig ([modellen for utstyr](../../src/inventory/models.py)). En henvendelse kan ikke settes tilbake til Ny, og Løst krever en løsning ([modellen for henvendelser](../../src/support/models.py)). Skjemaene og importen kjører den samme valideringen. Sier modellen nei til ett utstyr i importen, havner raden blant de avviste med modellens grunn ([import_legacy.py](../../src/inventory/management/commands/import_legacy.py)). En ny vei inn trenger bare å kalle modellens validering, slik importen gjør, for å følge de samme reglene.

**Endringsloggen skrives med signaler.** Sju modeller logges felt for felt, uten at noen side har egen kode for det ([0012](../adr/0012-audit-via-signals.md), [signals.py](../../src/audit/signals.py)). En ny side blir logget uten ekstra arbeid, og en ny modell må bare føres opp i `AUDITED_MODELS` i [apps.py](../../src/audit/apps.py). Importen står i loggen med utfører «import». Det finnes ingen loggkall på hver side som kan glemmes.

**Tilgangen avgjøres av rollen, på serveren.** Rollen avgjør hvem som kommer inn i administrasjonsgrensesnittet, ikke flagget `is_staff` ([admin_site.py](../../src/accounts/admin_site.py)). En test viser at en Ansatt med `is_staff` likevel blir avvist ([tests.py](../../src/accounts/tests.py)). Avdelingsleder avgrenses i `get_queryset`, så brukere, utstyr og henvendelser utenfor avdelingen kan heller ikke nås med direkte URL. Det har en test for hver av de tre ([test_department_manager.py](../../src/accounts/test_department_manager.py)). Rollene og rettighetene står ett sted i koden ([roles.py](../../src/accounts/roles.py)) og synkroniseres etter hver migrering. Administrasjonsgrensesnittet har ingen side for å endre dem.

**Importen kan etterprøves.** Eksporten endres aldri ([0004](../adr/0004-raw-data-read-only.md)), og begge CSV-filene skrives sammen med innlastingen, så de viser det som faktisk er lastet inn ([0034](../adr/0034-import-writes-files-only-with-the-load.md)). Hver avvist rad har linjenummeret, de originale verdiene og alle grunnene. En test sjekker at filene i `data/clean/` er nøyaktig det kommandoen skriver ([test_import.py](../../src/inventory/test_import.py)). Filene som [Oppgave C](../c-data-migration/README.md) viser til, kan derfor ikke bli utdatert uten at en test feiler.

## 3. Hvilke alternative løsninger vurderte du?

Sytten av beslutningene i [docs/adr](../adr) har en egen del om alternativene som ble vurdert, og noen nevner dem i selve teksten. De viktigste:

| Alternativ | Hvorfor det ble valgt bort | Beslutning |
|---|---|---|
| Et ferdig verktøy for IT-drift, som GLPI eller Jira Service Management | Et reelt alternativ for Nexus, men oppgaven ber om en prototype jeg utvikler selv | [0001](../adr/0001-django-and-sqlite.md) |
| Et lettere rammeverk, som Flask eller FastAPI, med eget brukergrensesnitt | Mer egen kode for innlogging og tilgangsstyring, som er kjernen i oppgaven | [0001](../adr/0001-django-and-sqlite.md) |
| Egne skjermbilder for alt, i stedet for administrasjonsgrensesnittet | Koster dager og gir mer kode å sikre | [0008](../adr/0008-django-admin-for-staff.md) |
| En egen rolle for Sikkerhetsansvarlig, som alene tildeler roller | Gir bedre ansvarsdeling, men veier ikke opp for en femte rolle ved 120 ansatte | [0005](../adr/0005-four-roles.md) |
| Avdeling og lokasjon som samme ting | Feil så snart en avdeling har ansatte i flere byer, og vanskelig å rette senere | [0007](../adr/0007-department-and-location-separate.md) |
| Kategori som fritekst | Gir «Laptop», «laptop» og «Bærbar» om hverandre | [0009](../adr/0009-equipment-fields.md) |
| En egen tabell for tildelinger | Gir enklere rapporter, men to kilder til historikk kan komme i utakt. Foreslått som videreutvikling | [0011](../adr/0011-audit-log-is-the-history.md) |
| Logging med egne kall fra et tjenestelag | Hver ny side må huske å logge, og ett glemt kall er et hull i loggen | [0012](../adr/0012-audit-via-signals.md) |
| Nekte deaktivering til alt utstyr er levert tilbake | Lar en som har sluttet, beholde innloggingen | [0013](../adr/0013-deactivate-users.md) |
| Statusene Lukket og Avvist, og et bibliotek for tilstandsmaskiner | Løst dekker begge, med forklaring i løsningen, og fire statuser trenger ikke et bibliotek | [0016](../adr/0016-ticket-statuses-and-transitions.md) |
| Gjette ved import, for eksempel I bruk for ukjent status | Ingen vet etterpå hvilke verdier som er gjettet | [0021](../adr/0021-cleaning-principle.md) |
| Avvise hver rad som har en feil | Da forsvinner også rader som kan rettes trygt, som status skrevet med små bokstaver | [0021](../adr/0021-cleaning-principle.md) |
| Hoppe over rad for rad når gammel ID allerede finnes | Går i stykker, fordi samme gamle ID står på to ulike enheter | [0020](../adr/0020-import-loads-database-once.md) |

## 4. Hva ville du gjort annerledes dersom du startet på nytt?

To hull i tilgangen ble funnet etter at funksjonene var bygget. IT kunne sette nytt passord på superbrukeren og logge inn som den (commit `Fix: only a superuser changes a superuser`). En kodegjennomgang fant senere at Avdelingsleder kunne sette passord for en ansatt, endre sluttdato og aktivere en deaktivert bruker igjen, og at roller kunne endres og slettes i administrasjonsgrensesnittet (commit `Fix code review findings`). Ingen test dekket disse tilfellene før de ble rettet ([arbeidslogg](../work-log.md)). Startet jeg på nytt, ville jeg skrevet testene for hva hver rolle ikke skal kunne, rett fra rettighetstabellen i [0015](../adr/0015-role-permissions.md), før funksjonene.

Jeg ville også tatt med passord i vurderingene før utviklingen. Ingen av beslutningene som ble skrevet før utviklingen, handler om regler for passord eller om hvordan en ansatt bytter passord. Det kom først med [0031](../adr/0031-password-rules-and-own-change.md), etter gjennomgangen. Bare [0014](../adr/0014-department-manager-scope.md) nevner at den ansatte bør bytte startpassordet. Passordsvakhetene i spørsmål 1 kommer derfra.

## 5. Hva kan gå galt dersom løsningen tas i bruk i morgen?

- **Oppsettet er laget for utvikling.** Stegene i [README.md](../../README.md#kjør-prototypen) setter `DJANGO_DEBUG=1` og starter Djangos utviklingsserver. Uten `DJANGO_DEBUG=1` starter løsningen ikke før `DJANGO_SECRET_KEY` er satt, og det er meningen. Uten `DJANGO_ALLOWED_HOSTS` avvises da alle forespørsler. `STATIC_ROOT` er ikke satt, så `collectstatic` stopper med en feil, og uten debug leverer utviklingsserveren ingen stilark til administrasjonsgrensesnittet. Det finnes ingen innstillinger for HTTPS eller sikre informasjonskapsler ([settings.py](../../src/nexus/settings.py)).
- **Demobrukerne følger med.** Kjøres `loaddata demo` også i drift, finnes fire kontoer med passordet `nexus-demo`, og én av dem har rollen IT.
- **Startpassord blir stående.** Ansatte kan bytte passordet de fikk av IT eller Avdelingsleder, men må ikke, og ingenting stopper gjentatte innloggingsforsøk (se spørsmål 1).
- **Importen i feil rekkefølge.** Kjøres `import_legacy` før de ansatte er lagt inn som aktive brukere, avvises radene med et fornavn i «Ansvarlig», og de må registreres for hånd fra `rejected-rows.csv`. En ny kjøring etter at brukerne er lagt inn, endrer ingenting ([0034](../adr/0034-import-writes-files-only-with-the-load.md)). Ingen rad går tapt, men IT får mer håndarbeid. Brukerne må derfor inn før importen ([Oppgave C](../c-data-migration/README.md)).
- **Sluttdato stenger ikke tilgangen.** En sluttdato fram i tid deaktiverer ikke brukeren når datoen kommer. Noen må deaktivere brukeren for hånd ([0013](../adr/0013-deactivate-users.md), [modellen](../../src/accounts/models.py)).
- **Ingen varsler.** Løsningen sender ingen e-post. Melderen må åpne løsningen for å se ny status, og IT ser nye henvendelser på oversiktssiden og i listen.
- **Én fil uten sikkerhetskopi.** Alt, også endringsloggen, ligger i `src/db.sqlite3`, og det finnes ingen sikkerhetskopi. Mister vi filen, mister vi historikken ([Oppgave D](../d-incident/README.md)).
- **Personopplysninger blir liggende.** Ingenting slettes, og det finnes ingen rutine for anonymisering av tidligere ansatte ([0003](../adr/0003-retire-never-delete.md)).

## 6. Hva ville du prioritert dersom du fikk én ekstra uke?

I denne rekkefølgen. De første punktene lukker svakhetene i spørsmål 1 og 5 og er små:

1. **Passord.** Krav om nytt passord etter startpassordet og en sperre etter mange mislykkede innlogginger. Felles innlogging med tofaktor (SSO med MFA) er bedre på sikt, men krever en identitetsløsning i Nexus ([Oppgave E](../e-production/README.md)).
2. **Innstillinger for drift.** `STATIC_ROOT`, HTTPS, sikre informasjonskapsler, `LOGGING` og en applikasjonsserver i stedet for utviklingsserveren, til `python manage.py check --deploy` ikke gir advarsler. I tillegg sikkerhetskopi av databasen hver natt, med en prøve på gjenoppretting.
3. **Automatisk testkjøring** ved hver endring. De 185 testene kjøres i dag bare for hånd.
4. **En daglig jobb som deaktiverer brukere med passert sluttdato** ([0013](../adr/0013-deactivate-users.md)).

Uken ville jeg ikke brukt på en egen tabell for tildelinger ([0011](../adr/0011-audit-log-is-the-history.md)) eller et API. De trengs først når økonomi ber om rapporter, eller når andre systemer skal kobles på ([Oppgave E](../e-production/README.md)).

## 7. Hvordan ville en annen utvikler overtatt prosjektet ditt?

En ny utvikler kan starte uten meg, i denne rekkefølgen:

1. **Kjøre løsningen.** [README.md](../../README.md#kjør-prototypen) har kommandoene og én demobruker per rolle. En test sjekker at hver demobruker i README.md logger inn med demopassordet og har navnet, rollen og avdelingen som står der ([tests.py](../../src/nexus/tests.py)).
2. **Forstå hvorfor.** De 36 beslutningene i [docs/adr](../adr) har begrunnelsen, og sytten av dem har også alternativene som ble vurdert. Begrepene står i [GLOSSARY.md](../../GLOSSARY.md), og svarene fra oppdragsgiver i [avklaringene](../a-analysis/clarifications.md). [Oppgave B](../b-prototype/README.md) viser hvordan hvert krav er løst, og hvor koden ligger.
3. **Finne fram i koden.** Løsningen har fire apper: `accounts` for brukere, avdelinger, lokasjoner og roller, `audit` for endringsloggen, `inventory` for utstyr, kategorier og importen, og `support` for henvendelser og kommentarer. `nexus` har innstillingene, adressene og oversiktssiden. Rettighetene per rolle står ett sted, i `ROLE_PERMISSIONS` i [roles.py](../../src/accounts/roles.py). Utenom migreringene starter hver kodefil i appene med en kort beskrivelse, og mange funksjoner viser til beslutningen de følger.
4. **Følge historikken.** Funksjonene er lagt inn i commits merket 01 til 10 etter nummeret saken hadde i planen. De ble bygget i en annen rekkefølge enn numrene: 01, 02, 06, 03, 04, 09, 10, 05, 08 og 07. Dokumentasjonen for Oppgave B og C ligger i 11, og rettinger og senere endringer i egne commits. [Arbeidsloggen](../work-log.md) sier hva som ble gjort, hvorfor og i hvilken commit.
5. **Endre trygt.** `DJANGO_DEBUG=1 python manage.py test` i `src` kjører 185 tester. En test sjekker også at de rensede filene i `data/clean/` stemmer med det importen skriver.

Det som gjør overtakelsen vanskeligere: Koden og kommentarene er på engelsk, mens grensesnittet og dokumentasjonen er på norsk. Testene kjøres ikke automatisk. Alle commits har samme forfatter, så ingen andre kjenner koden ennå.
