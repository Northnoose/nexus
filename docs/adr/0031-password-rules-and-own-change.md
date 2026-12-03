# Passordregler og bytte av eget passord

Skrevet 2026-12-03, etter at prototypen var bygget. Ingen av beslutningene før utviklingen handlet om passord, og en gjennomgang mot oppgaven fant hullet.

- Nye passord må følge Djangos fire standardregler: ikke for likt brukernavn eller navn, minst åtte tegn, ikke et vanlig passord og ikke bare tall ([settings.py](../../src/nexus/settings.py)).
- Alle brukere kan bytte sitt eget passord på siden «Bytt passord», som er lenket fra oversiktssiden ([urls.py](../../src/nexus/urls.py)). Ansatt kommer ikke inn i administrasjonsgrensesnittet og trengte en egen side.

En ansatt som har gitt passordet sitt til en falsk nettside, kan da bytte det selv uten å vente på IT ([Oppgave D](../d-incident/README.md)). Startpassordet fra IT eller Avdelingsleder ([0014](0014-department-manager-scope.md)) kan byttes, men ingenting krever det ennå.

## Vurderte alternativer

- **Krav om nytt passord ved første innlogging.** Riktig på sikt, men krever et eget felt og en sperre på alle sider. Det står på listen for neste uke ([Oppgave F](../f-critical-review/README.md)).
- **Sperre etter mange mislykkede innlogginger.** Krever et ekstra bibliotek eller egen kode for telling og opplåsing. Utsatt av samme grunn.
- **Felles innlogging med tofaktor.** Det beste svaret, men krever en identitetsløsning Nexus ikke har ([Oppgave E](../e-production/README.md)).
