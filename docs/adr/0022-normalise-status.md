# Status oversettes til de nye statusene

Eksporten bruker engelske statuser med ulik skrivemåte, for eksempel `Active` og `active`, og `Available` og `available`. Status slås opp uten hensyn til store og små bokstaver:

| Eksport | Ny status |
|---|---|
| Active | I bruk |
| Available | Tilgjengelig |
| Retired | Kassert ([0029](0029-retired-equipment.md)) |

Andre verdier avvises ([0028](0028-unknown-status.md)). Store og små bokstaver endrer ikke meningen, så rettingen er trygg.
