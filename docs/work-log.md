# Arbeidslogg

| Dato | Hva | Hvorfor | Commit |
|---|---|---|---|
| 2026-12-01 | Skrev ned vurderingene før utviklingen: 30 beslutninger i `docs/adr/`, begrepene i `GLOSSARY.md` og tre avklaringer med oppdragsgiver | Oppgave A ber om vurderingene før utviklingen starter, og Oppgave C ber om begrunnelse for hver rensingsregel | `Record pre-development decisions: ADRs, glossary, clarifications` |
| 2026-12-01 | Endret beslutningene etter en gjennomgang: deaktivering er alltid tillatt, Avdelingsleder kan ta utstyr tilbake på lager, og importen har regler for to motstridende tilfeller | Å nekte deaktivering så lenge brukeren hadde utstyr, ville latt en som hadde sluttet beholde tilgangen, som i Oppgave D | `Record pre-development decisions: ADRs, glossary, clarifications` |
| 2026-12-01 | La inn egen brukermodell med avdeling, lokasjon, stillingstittel og sluttdato, modellene Avdeling og Lokasjon, de fire rollene som synkroniseres etter hver migrering, innlogging for alle sider, tilgang til administrasjonsgrensesnittet etter rolle og demodata med én bruker per rolle | Brukermodellen må være på plass før den første migreringen, og tilgangen skal styres av rollen på serveren, ikke av et flagg eller en skjult knapp (0005, 0006, 0008) | `01: Login, roles and organisation` |
