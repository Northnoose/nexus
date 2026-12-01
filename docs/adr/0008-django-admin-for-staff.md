# Administrasjonsgrensesnittet for IT, Avdelingsleder og Ledelse

IT og Avdelingsleder registrerer og endrer informasjon i Djangos administrasjonsgrensesnitt. Ledelse søker og leser der. Grensesnittet gir søk, filtre, skjemaer og rettigheter per rolle (se, legge til, endre) uten egen kode. Avgrensning til egen avdeling legges i `get_queryset`. Slettetilgangen er fjernet overalt ([0003](0003-retire-never-delete.md)).

Ansatte kommer aldri inn i administrasjonsgrensesnittet. De får egne, enkle sider: meld inn et problem, mine henvendelser og mitt utstyr. Alle roller får oversiktssiden ([0019](0019-role-scoped-overview.md)).

## Vurderte alternativer

Egne skjermbilder for alt. Det ser mer ferdig ut, men koster dager og gir mer kode å sikre. Administrasjonsgrensesnittet er laget for interne brukere som jobber i systemet hver dag, slik IT gjør. En ansatt som melder et problem i blant, er ikke det, og får derfor egne sider.

## Konsekvenser

Utseendet i administrasjonsgrensesnittet kan bare tilpasses litt. Det er godt nok for interne brukere.
