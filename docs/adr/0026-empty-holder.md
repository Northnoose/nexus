# Tom «Ansvarlig» er gyldig for ledig utstyr

Printeren med ID 1003 og tastaturet med ID 1006 har tom «Ansvarlig» og status `Available` og `available`. Ledig utstyr har ingen tildelt person, så tom verdi er riktig, ikke en feil.

Tom «Ansvarlig» godtas når statusen blir Tilgjengelig eller Kassert. Med status I bruk avvises raden, fordi utstyr i bruk må være tildelt en person eller ha en ansvarlig avdeling.

Det motsatte tilfellet finnes ikke i denne eksporten: status `Available` med en person i «Ansvarlig». Raden sier da imot seg selv, og avvises ([0021](0021-cleaning-principle.md)).
