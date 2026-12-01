# Avklaringer med oppdragsgiver

| Dato | Spørsmål | Svar | Konsekvens for løsningen |
|---|---|---|---|
| 2026-12-01 | Konsulenten foreslår at tilgangsstyringen håndteres «direkte i brukergrensesnittet». Mener dere at roller skal administreres i et skjermbilde, eller at tilgang skal styres ved å skjule funksjoner? | Roller skal administreres i et skjermbilde. | Roller administreres i administrasjonsgrensesnittet, og tilgang sjekkes alltid på serveren. Se [0006](../adr/0006-reject-consultant-access-proposal.md). |
| 2026-12-01 | Kan en avdeling ha ansatte på flere lokasjoner? | Ja, avdelinger går på tvers av lokasjoner. | Avdeling og lokasjon er to ulike begreper. Avdelingene i demodataene er oppdiktet. Se [0007](../adr/0007-department-and-location-separate.md). |
| 2026-12-01 | Skal utstyr som er utgått i det gamle registeret, overføres til den nye løsningen? | Ja, historikken skal beholdes. | Utgått utstyr importeres som Kassert. Se [0029](../adr/0029-retired-equipment.md). |
