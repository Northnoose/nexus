# «IT» i «Ansvarlig» blir ansvarlig avdeling

Serveren med ID 1007 og ruteren med ID 1010 har «IT» i «Ansvarlig». IT er en avdeling, ikke en person. Når verdien er lik navnet på en avdeling, uten hensyn til store og små bokstaver, settes ansvarlig avdeling, og tildelt person blir tom ([0009](0009-equipment-fields.md)). Rad 1007 avvises likevel, på grunn av status ([0028](0028-unknown-status.md)).

Avdelingsnavn sjekkes før personnavn. Da blir ikke en ansatt med samme fornavn som en avdeling tildelt utstyret ved en feil.
