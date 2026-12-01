# Endringsloggen skrives med signaler i Django

Loggen skrives av signaler, ikke av hver enkelt side:

- `pre_save` og `post_save` lagrer endringen per felt, med gammel og ny verdi.
- `m2m_changed` lagrer endringer i roller.
- `user_logged_in` og `user_login_failed` lagrer innlogginger og mislykkede forsøk.

En mellomvare holder på innlogget bruker for hver forespørsel, så loggen vet hvem som gjorde endringen. Kommandoer som kjøres fra terminalen logges med utfører «system», og importen med «import». Endringer gjort i administrasjonsgrensesnittet logges uten egen kode.

Ingen kan endre eller slette loggen, heller ikke superbrukeren. Siden for loggen i administrasjonsgrensesnittet sier nei til å legge til, endre og slette for alle (`has_add_permission`, `has_change_permission` og `has_delete_permission` gir alltid nei). Det er ikke nok å fjerne rettigheten fra rollene, fordi superbrukeren har alle rettigheter.

## Vurderte alternativer

Eksplisitte kall fra et eget tjenestelag. Det gir mer kontroll, men hver ny side må huske å logge. Ett glemt kall er et hull i loggen Sikkerhetsansvarlig stoler på.

## Konsekvenser

- `QuerySet.update()` og `bulk_create()` går utenom signalene. Koden bruker dem ikke på modeller som logges.
- Innloggingene viser om en tidligere ansatt har logget inn etter at vedkommende sluttet.
- Den som har tilgang til databasefilen, kan fortsatt endre loggen. Det løses først i drift, med tilgangsstyring på serveren.
