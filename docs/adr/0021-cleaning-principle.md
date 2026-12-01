# Prinsipp for rensing: importer bare det som kan utledes uten å gjette

En rad importeres når den beskriver en fysisk enhet, og kategori, lokasjon, status, tildelt person eller ansvarlig avdeling og gammel ID kan utledes uten å gjette. Ellers havner raden i `rejected-rows.csv`, med alle grunnene som gjelder, ikke bare den første. Mellomrom foran og bak verdiene fjernes før reglene brukes.

De avviste radene er arbeidslisten til IT. Hver rad følges opp med den som kjenner utstyret, og registreres for hånd.

Reglene er skrevet for alle eksporter med de samme kolonnene, ikke bare for disse ti radene. Oppgaven ber også om en plan for «tilsvarende informasjon fra eksisterende systemer».

## Vurderte alternativer

- **Gjette, for eksempel sette ukjent status til I bruk.** Feil data i et nytt system er verre enn manglende data, fordi ingen vet hvilke verdier som er gjettet.
- **Avvise hver rad med en feil.** Da forsvinner også rader som kan rettes trygt, som status skrevet med små bokstaver.
