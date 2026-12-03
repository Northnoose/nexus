# Avdelingsleder og Ledelse gis ikke sammen

Skrevet 2026-12-03, etter at prototypen var bygget.

En bruker kan ikke ha rollene Avdelingsleder og Ledelse samtidig, med mindre brukeren også har rollen IT. Skjemaet for brukere i administrasjonsgrensesnittet avviser kombinasjonen med en feilmelding ([admin.py](../../src/accounts/admin.py)).

Avdelingsleder er avgrenset til egen avdeling ([0014](0014-department-manager-scope.md)), mens Ledelse leser alt ([0015](0015-role-permissions.md)). Med begge rollene ville brukeren enten mistet lesetilgangen til resten av organisasjonen, eller fått Avdelingsleders rett til å endre brukere og utstyr i hele organisasjonen. Ingen av delene er ønsket. IT er ikke avgrenset og har allerede alle rettighetene, så med IT oppstår ikke problemet.

En leder i Ledelse som også leder en avdeling, for eksempel økonomisjefen, får rollen Ledelse. Endringer i egen avdeling går da via IT, eller via en annen Avdelingsleder.

## Vurderte alternativer

- **Ledelse vinner, og avgrensningen slås av.** Da får brukeren Avdelingsleders skriverettigheter i hele organisasjonen.
- **Egne regler for kombinasjonen.** Gir en femte rolle i praksis, med egne tester. For lite behov i en organisasjon på 120.
