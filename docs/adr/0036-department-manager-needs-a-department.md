# Avdelingsleder må ha en avdeling

Skrevet 2026-12-03, etter at prototypen var bygget.

En bruker med rollen Avdelingsleder må ha en avdeling, med mindre brukeren også har rollen IT. Skjemaet for brukere i administrasjonsgrensesnittet avviser rollen uten avdeling, og avviser at avdelingen fjernes fra en Avdelingsleder ([admin.py](../../src/accounts/admin.py)).

Avdelingsleder ser bare egen avdeling ([0014](0014-department-manager-scope.md)). Uten avdeling ser Avdelingsleder ingen brukere og intet utstyr. Brukere som en slik Avdelingsleder oppretter, får heller ingen avdeling, og forsvinner fra listen med en gang de er lagret. Med IT er brukeren ikke avgrenset, så da oppstår ikke problemet.

## Vurderte alternativer

- **La Avdelingsleder uten avdeling se alt.** Gir skriverettigheter i hele organisasjonen, som [0033](0033-department-manager-and-management-not-combined.md) også avviser.
- **Nekte Avdelingsleder uten avdeling å opprette brukere.** Retter bare det ene symptomet. Rollen gir fortsatt ingen mening uten avdeling.
