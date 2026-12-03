# Løste henvendelser vises for melderen

Skrevet 2026-12-03, etter at prototypen var bygget. Endrer punktet «egne åpne henvendelser» i [0019](0019-role-scoped-overview.md).

- Oversiktssiden viser alle egne henvendelser med status, også de løste ([views.py](../../src/nexus/views.py)). Før viste den bare de åpne, og en løst henvendelse kunne bare nås med adressen. Da var gjenåpning i [0016](0016-ticket-statuses-and-transitions.md) umulig å finne.
- Åpne henvendelser står først i listen, nyeste øverst, og de løste kommer etter ([views.py](../../src/nexus/views.py)). Tilføyd 2026-12-03 under omleggingen av brukergrensesnittet.
- En løst henvendelse tar ikke imot kommentarer. Melderen ser knappen «Gjenåpne henvendelsen» og en forklaring i stedet for kommentarfeltet ([views.py](../../src/support/views.py)). En kommentar på en løst henvendelse ville blitt stående uten at IT fikk vite om den, fordi IT bare følger åpne henvendelser.

## Vurderte alternativer

- **En kommentar gjenåpner henvendelsen.** Da kan et «takk» gjenåpne en løst sak. Gjenåpning skal være et bevisst valg.
- **En egen liste over løste henvendelser.** Én liste med status er enklere for en ansatt med få henvendelser.
