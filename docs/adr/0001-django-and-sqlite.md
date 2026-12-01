# Django og SQLite

Prototypen bygges i Django 5.2 med SQLite. Django gir innlogging, roller, tilgangskontroll, skjemaer og et administrasjonsgrensesnitt ferdig, så tiden går til Nexus' behov i stedet for til infrastruktur. SQLite krever ingen databaseserver og er nok for 120 ansatte og én prototype. Modellene kan flyttes til PostgreSQL uten omskriving når løsningen skal i drift.

## Vurderte alternativer

- Et lettere rammeverk (Flask eller FastAPI) med eget brukergrensesnitt: mer egen kode for innlogging og tilgangsstyring, som er kjernen i oppgaven.
- Et ferdig verktøy for IT-drift (for eksempel GLPI eller Jira Service Management): et reelt alternativ for Nexus, men oppgaven ber om en prototype jeg utvikler selv.
