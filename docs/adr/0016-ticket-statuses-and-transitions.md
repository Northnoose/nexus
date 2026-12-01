# Henvendelsens livsløp

En henvendelse har én av fire statuser: **Ny**, **Under behandling**, **Venter på melder** og **Løst**.

- IT kan sette alle statuser, unntatt tilbake til Ny.
- Når melderen kommenterer en henvendelse som venter på melder, går den automatisk til Under behandling.
- Melderen kan gjenåpne en løst henvendelse. Den går da til Under behandling.
- Melderen kan ikke endre status på annen måte.
- Løst krever at løsningen er fylt ut ([0018](0018-ticket-fields-set-by-it.md)).

Reglene ligger i modellen, så administrasjonsgrensesnittet og sidene for ansatte følger de samme reglene. Henvendelser slettes aldri.

## Vurderte alternativer

- **Status Lukket etter Løst.** IT-ansvarlig spør bare om hva som er meldt inn og hva som er løst. Løst er nok.
- **Status Avvist.** Duplikater og feilmeldte henvendelser settes til Løst, med forklaring i løsningen.
- **Et bibliotek for tilstandsmaskiner.** Fire statuser trenger ikke det.
