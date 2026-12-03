# Prosjekt Nexus

Løsningsforslag og prototype for administrasjon av IT-utstyr, supporthenvendelser og brukere i Nexus.

## Leveranser

| Oppgave | Innhold | Dokument |
|---|---|---|
| A | Analyse og planlegging | [docs/a-analysis](docs/a-analysis/README.md) |
| B | Systemutvikling (prototype) | [docs/b-prototype](docs/b-prototype/README.md) · kode i [src](src) |
| C | Databehandling | [docs/c-data-migration](docs/c-data-migration/README.md) · data i [data](data/README.md) |
| D | Teknisk hendelse | [docs/d-incident](docs/d-incident/README.md) |
| E | Videreutvikling og produksjonssetting | [docs/e-production](docs/e-production/README.md) |
| F | Kritisk vurdering av egen løsning | [docs/f-critical-review](docs/f-critical-review/README.md) |

## Kjør prototypen

Krever Python 3.12 eller nyere.

```bash
cd src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py loaddata demo
python manage.py import_legacy
python manage.py runserver
```

Åpne deretter <http://127.0.0.1:8000/>.

Testene kjøres fra `src` med det samme miljøet:

```bash
DJANGO_DEBUG=1 python manage.py test
```

Uten `DJANGO_DEBUG=1` eller en ekte `DJANGO_SECRET_KEY` stopper Django med `ImproperlyConfigured`. Det er meningen: innstillingene feiler lukket.

Demodataene har én bruker per rolle. Alle har passordet `nexus-demo`, som bare er et utviklingspassord.

| Brukernavn | Navn | Rolle | Avdeling |
|---|---|---|---|
| `erik` | Erik Hansen | Ansatt | Salg |
| `anna` | Anna Berg | Avdelingsleder | Salg |
| `thomas` | Thomas Nilsen | IT | IT |
| `maria` | Maria Johansen | Ledelse | Økonomi |

`import_legacy` leser [data/raw/equipment-export.csv](data/raw/equipment-export.csv) og skriver resultatet til `data/clean/`. Se [data/README.md](data/README.md).

## Arbeidsprosess

- Filnavn: små bokstaver med bindestrek, som `work-log.md`. Unntak er navn som Python eller Django krever, som `import_legacy.py` og malen `admin/inventory/equipment/change_form.html`.
- Commit-historikk: `git log`, eller fanen «Commits» på GitHub.
- Arbeidslogg: [docs/work-log.md](docs/work-log.md)

## Kilder og bekreftelse

- Kilder: [docs/sources.md](docs/sources.md)
- Bekreftelse på bruk av hjelpemidler: [docs/compliance.md](docs/compliance.md)
