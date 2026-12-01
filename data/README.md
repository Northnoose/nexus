# Data

| Mappe | Innhold |
|---|---|
| `raw/` | Eksporten fra oppgave C, nøyaktig slik den ble mottatt. Filene her endres aldri. |
| `clean/` | Resultatet av importen: `equipment.csv` og `rejected-rows.csv`. Lages på nytt hver gang. |

Bygg `clean/` på nytt fra `raw/`:

```bash
cd src
DJANGO_DEBUG=1 python manage.py import_legacy
```

Reglene for rensingen er beskrevet i [docs/c-data-migration](../docs/c-data-migration/README.md).
