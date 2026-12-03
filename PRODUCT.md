# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Design for Nexus's real staff first. The case assessor judges the prototype as a believable product for them.

- **IT** (demo user thomas) decides when role needs conflict. IT triages and handles every ticket, registers equipment and reads the Endringslogg. IT works in the tool all day, mostly in the Django admin.
- **Ansatt** (demo user erik) reports a problem now and then, follows their own tickets and sees their own equipment. Their path stays short and plain, and works on a phone.
- **Avdelingsleder** (demo user anna) sees and edits their department's equipment and tickets, scoped to one department (ADR 0014).
- **Ledelse** (demo user maria) reads organisation figures without action links (ADR 0019) and searches the admin.

## Product Purpose
Nexus is a company with 120 employees in Bergen, Oslo and Trondheim. It handles equipment, support requests and staff information today through Excel, e-mail and manual routines. This product is one register for IT equipment, support tickets (henvendelser) and users, and it replaces the legacy spreadsheet export.

Success looks like this:
- An employee reports a problem in under a minute.
- IT sees at a glance which tickets need a handler.
- Nothing is deleted, and every change is logged.

## Positioning
Small, Norwegian, role-scoped and audit-first:
- Records are retired, never deleted (ADR 0003).
- The audit log is the history (ADR 0011).
- Each role sees only what it may act on.

## Operating Context
- The prototype answers task B of the case assignment in README.md (tasks A to F).
- Everyone uses the custom Django pages: login, overview, report form, ticket page and password change.
- IT, Avdelingsleder and Ledelse work in the Django admin (ADR 0008). The admin stays and is themed, not replaced.
- Staff use office desktops. Employees also report and follow problems on phones.

## Capabilities and Constraints
- Ticket statuses: Ny, Under behandling, Venter på melder, Løst. Priorities: Lav, Normal, Høy.
- Equipment statuses: Tilgjengelig, I bruk, Til reparasjon, Kassert.
- UI copy is Norwegian bokmål, and terms follow GLOSSARY.md.
- The app runs on Django 5.2 with server-rendered templates.
- Assets are self-hosted.
- Open decision: a JS build step is not ruled out, but the app has none today.

## Brand Commitments
The name is Nexus. No logo, palette or typeface exists.

## Evidence on Hand
- The demo data in `src/fixtures/demo.json` holds one user per role and the imported equipment register.
- The legacy export is in `data/raw/`.
- No testimonials, metrics or claims exist, so none may be invented.

## Product Principles
- The role decides what a page shows, and a page shows only what the role can act on.
- Nothing is deleted. History is shown instead.
- The employee path stays short and plain, and IT's density lives behind it.
- Copy is Norwegian first and uses only glossary terms.

## Accessibility & Inclusion
WCAG 2.2 AA is the floor for every custom page and the admin theme.
