# Oversiktssiden viser hendelser, ikke enkeltrader fra loggen

Skrevet 2026-12-03, under omleggingen av brukergrensesnittet. Endrer punktet «de ti siste endringene» i [0019](0019-role-scoped-overview.md).

- IT og Ledelse ser de seks siste hendelsene på oversiktssiden, med lenke til endringsloggen for resten ([views.py](../../src/nexus/views.py)).
- En hendelse er alle loggradene fra samme utfører, med samme handling på samme objekt innen to sekunder. Én lagring gir da én linje med alle feltene som ble endret, ikke én linje per felt. En ny bruker gir to linjer: «opprettet» og «ga rolle til», fordi rollen er en egen handling.
- Når systemet eller importen oppretter mange objekter eller gir roller til mange brukere innen ett minutt, blir det én linje med antallet, for eksempel «import opprettet 8 utstyr og 5 kategorier». Det gjelder ikke endringer, og ikke handlinger gjort av en person.
- Innlogginger, mislykkede innlogginger og passordbytter vises ikke på oversiktssiden. De står fortsatt i endringsloggen i administrasjonsgrensesnittet, som er uendret ([0011](0011-audit-log-is-the-history.md), [0012](0012-audit-via-signals.md)).

Grupperingen er en tilnærming. To lagringer av samme objekt innen to sekunder blir én hendelse. Oversikten leser høyst 300 loggrader; blir en stor import kuttet der, står antallet som «minst». Endringsloggen viser fortsatt hver rad.

Før fylte innloggingene listen. Hver gang noen logget inn, forsvant en reell endring fra oversikten, og IT så hvem som hadde logget inn i stedet for hva som var endret.

## Vurderte alternativer

- **Vise loggradene som før.** Enklest, men listen ble lite nyttig så snart noen logget inn.
- **Gruppere hendelser også i endringsloggen.** Krever en egen visning i stedet for Djangos standardliste ([0008](0008-django-admin-for-staff.md)). Endringsloggen er det fullstendige sporet og beholder én rad per felt.
- **Slå sammen alt én person gjør innen ett minutt.** Da blir en ny henvendelse og en kommentar til «opprettet 1 kommentar og 1 henvendelse», og IT mister beskrivelsen og lenken til henvendelsen.
