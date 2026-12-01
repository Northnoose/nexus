# Én oversiktsside med innhold etter rolle

Oversiktssiden på `/` krever innlogging. Innholdet avhenger av rollen:

- **Alle:** knappen «Meld inn et problem», egne åpne henvendelser og eget utstyr.
- **Avdelingsleder**, i tillegg: antall åpne henvendelser og antall utstyr i avdelingen, med lenker til administrasjonsgrensesnittet.
- **IT**, i tillegg: åpne henvendelser per status, nye henvendelser uten behandler, utstyr per status og lokasjon, utstyr hos deaktiverte brukere ([0013](0013-deactivate-users.md)) og de ti siste endringene.
- **Ledelse**, i tillegg: de samme tallene som IT, uten lenker til handlinger.

Daglig leder vil se alt som skjer fra ett sted. Én side som tilpasser seg rollen gir det, uten et eget dashbord per rolle.
