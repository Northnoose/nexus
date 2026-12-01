# Rettigheter per rolle

Alle roller har Ansatt sine rettigheter i tillegg til sine egne ([0005](0005-four-roles.md)).

| Rolle | Utstyr | Henvendelser | Brukere | Endringslogg |
|---|---|---|---|---|
| Ansatt | Ser eget | Melder, ser egne, kommenterer, gjenåpner | Ingen | Ingen |
| Avdelingsleder | Ser avdelingens, flytter det og tar det tilbake på lager | Ser avdelingens | Oppretter, endrer og deaktiverer i egen avdeling | Ingen |
| IT | Alt unntatt sletting | Alt unntatt sletting | Oppretter, endrer, deaktiverer, tildeler roller | Les |
| Ledelse | Les alt | Les alt | Les alt | Les |

Ingen rolle kan slette ([0003](0003-retire-never-delete.md)), og endringsloggen kan bare leses ([0012](0012-audit-via-signals.md)). Avdelingsleder sitt omfang er nærmere beskrevet i [0014](0014-department-manager-scope.md).
