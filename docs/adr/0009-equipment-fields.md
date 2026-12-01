# Feltene på utstyr

Utstyr har kategori, lokasjon, status, tildelt person, ansvarlig avdeling, serienummer, merknad og gammel ID. Kategori, lokasjon og status er påkrevd. Kategori velges fra en tabell IT kan utvide.

Identiteten er databasens egen nøkkel. Gammel ID tas vare på for sporbarhet til det gamle registeret, men er ikke unik ([0023](0023-duplicate-legacy-id.md)).

Tildelt person og ansvarlig avdeling er to felt, fordi det gamle registeret blandet dem i én kolonne, «Ansvarlig». En server kan driftes av IT-avdelingen uten at én person har den ([0027](0027-department-as-holder.md)).

## Vurderte alternativer

Kategori som fritekst. Det gir «Laptop», «laptop» og «Bærbar» om hverandre, det samme problemet eksporten har med status.
