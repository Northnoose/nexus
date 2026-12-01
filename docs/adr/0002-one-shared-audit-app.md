# Én felles endringslogg for hele løsningen

Alle endringer i utstyr, henvendelser, brukere og roller logges i én app (`audit`), ikke i én logg per del av løsningen. Sikkerhetsansvarlig vil vite hvem som har gjort endringer, og Økonomiansvarlig vil beholde historikk. Begge trenger ett sted å lete. Én av hendelsene i Oppgave D er at «flere registreringer har blitt endret uten at det er kjent hvem som har gjort endringene». Det er nettopp det loggen skal forhindre. Hvordan loggen skrives, står i [0012](0012-audit-via-signals.md).
