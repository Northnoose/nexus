# Hva Avdelingsleder kan gjøre i egen avdeling

Avdelingsleder har Ansatt sine rettigheter. I tillegg kan Avdelingsleder dette, bare innenfor egen avdeling:

- **Brukere:** opprette ansatte, endre navn, lokasjon og stillingstittel, og deaktivere dem ([0013](0013-deactivate-users.md)). En ny bruker får rollen Ansatt automatisk. Avdelingsleder kan ikke tildele roller, flytte noen til en annen avdeling eller se brukere i andre avdelinger.
- **Utstyr:** se avdelingens utstyr, flytte det mellom avdelingens ansatte og ta det tilbake på lager (status Tilgjengelig, ingen tildelt). Flyttes utstyret til en ansatt på en annen lokasjon, endrer Avdelingsleder også lokasjonen. Avdelingsleder kan ikke registrere nytt utstyr, kassere utstyr eller endre kategori.
- **Henvendelser:** se avdelingens henvendelser, uten å behandle dem.
- **Endringslogg:** ingen tilgang til selve loggen. Siden for et utstyr viser likevel utstyrets historikk til alle som kan se utstyret ([0011](0011-audit-log-is-the-history.md)).

Avdelingens utstyr er utstyr som er tildelt avdelingens ansatte, og utstyr der avdelingen er ansvarlig avdeling.

Avgrensningen håndheves på serveren, i administrasjonsgrensesnittet (`get_queryset`, `get_readonly_fields` og `formfield_for_foreignkey`).

Avdelingslederen ville slippe å kontakte IT hver gang noe endres. Det som gir tilgang (roller) eller koster penger (nytt utstyr, kassering), blir likevel hos IT. Avdelingslederen vet først når noen slutter, og kan derfor stenge tilgangen selv.

## Konsekvenser

Avdelingsleder setter startpassordet for nye ansatte, og kjenner det derfor. Den ansatte bør bytte passord ved første innlogging.
