# Rådata endres aldri, renset data bygges på nytt

Eksporten fra det gamle registeret ligger uendret og skrivebeskyttet i `data/raw/`. `manage.py import_legacy` bygger `data/clean/equipment.csv` og `data/clean/rejected-rows.csv` fra bunnen ved hver kjøring. Slik kan hver rensingsregel etterprøves mot originalen, og en endret regel gir nytt resultat ved neste kjøring uten håndarbeid.
