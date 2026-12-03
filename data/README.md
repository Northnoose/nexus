# Data

| Mappe | Innhold |
|---|---|
| `raw/` | Eksporten fra oppgave C, nøyaktig slik den ble mottatt. Filene her endres aldri. |
| `clean/` | Resultatet av importen: `equipment.csv` og `rejected-rows.csv`. Skrives sammen med innlastingen i databasen, og bare da. |

Bygg `clean/` på nytt fra `raw/` mot demodataene, slik filene i repoet er laget. Kommandoen laster utstyret inn i databasen og skriver filene, men bare første gang. Kjøres den på nytt, endres verken databasen eller filene. For å bygge filene på nytt, slett `src/db.sqlite3` og eventuelle `src/db.sqlite3-wal` og `src/db.sqlite3-shm` først (`rm -f src/db.sqlite3*`), så kommandoene under starter med en tom database:

```bash
cd src
DJANGO_DEBUG=1 python manage.py migrate
DJANGO_DEBUG=1 python manage.py loaddata demo
DJANGO_DEBUG=1 python manage.py import_legacy
```

Reglene for rensingen er beskrevet i [docs/c-data-migration](../docs/c-data-migration/README.md).
