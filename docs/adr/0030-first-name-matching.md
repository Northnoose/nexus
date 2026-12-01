# «Ansvarlig» kobles til brukere på fornavn

Eksporten har bare fornavn i «Ansvarlig». Verdien sammenlignes med fornavnet til aktive brukere, uten hensyn til store og små bokstaver:

- **Nøyaktig ett treff:** utstyret tildeles brukeren.
- **Null eller flere treff:** raden avvises, for eksempel med grunnen «ansvarlig 'Anna' gir 2 treff».

Med 120 ansatte er det sannsynlig at to har samme fornavn. Å velge én av dem ville gitt utstyret til feil person.

Regelen gjelder ikke rader som blir Kassert. Der lagres navnet bare i merknaden ([0029](0029-retired-equipment.md)).

Lokasjon slås opp på samme måte i tabellen over lokasjoner. En ukjent lokasjon avvises.

Demodataene har lokasjonene Oslo, Bergen og Trondheim, og én Erik, én Anna, én Thomas og én Maria, så eksportens rader kan importeres. Regelen for flere treff dekkes av en enhetstest.
