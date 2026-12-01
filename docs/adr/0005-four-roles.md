# Fire roller: Ansatt, Avdelingsleder, IT og Ledelse

Løsningen har fire roller, hver lagret som en gruppe i Django:

- **Ansatt** melder inn problemer og ser egne henvendelser og eget utstyr.
- **Avdelingsleder** administrerer egen avdeling ([0014](0014-department-manager-scope.md)).
- **IT** forvalter utstyr og henvendelser, oppretter og deaktiverer brukere og tildeler roller.
- **Ledelse** kan lese alt, også endringsloggen.

Alle roller har i tillegg Ansatt sine rettigheter. Også en leder eller en IT-medarbeider må kunne melde inn et problem.

Daglig leder vil se alt som skjer. Økonomiansvarlig vil beholde historikk, og Sikkerhetsansvarlig vil kontrollere tilganger. Jeg tolker alle tre som behov for å se, ikke for å endre, og de får derfor rollen Ledelse. Sikkerhetsansvarlig kontrollerer tilganger gjennom endringsloggen. Superbrukeren i Django er en nødkonto, ikke en rolle, og brukes ikke i daglig drift. Rettighetene per rolle står i [0015](0015-role-permissions.md).

## Vurderte alternativer

En egen rolle for Sikkerhetsansvarlig, som alene kan tildele roller. Det gir bedre ansvarsdeling, fordi den som gir tilgang ikke er den som bruker den. For 120 ansatte veier ikke det opp for en femte rolle.

## Konsekvenser

IT kan gi seg selv eller andre mer tilgang. Det oppdages bare i ettertid, gjennom endringsloggen. Dette er en kjent svakhet.
