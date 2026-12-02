# Data

| Mappe | Innhold |
|---|---|
| `raw/` | Eksporten fra oppgave C, nøyaktig slik den ble mottatt. Filene her endres aldri. |
| `clean/` | Resultatet av importen: `equipment.csv` og `rejected-rows.csv`. Lages på nytt hver gang. |

Bygg `clean/` på nytt fra `raw/` mot demodataene, slik filene i repoet er laget. Kommandoen laster også utstyret inn i databasen, men bare første gang:

```bash
cd src
DJANGO_DEBUG=1 python manage.py migrate
DJANGO_DEBUG=1 python manage.py loaddata demo
DJANGO_DEBUG=1 python manage.py import_legacy
```

Reglene for rensingen er beskrevet i [docs/c-data-migration](../docs/c-data-migration/README.md).
