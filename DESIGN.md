---
name: Nexus
description: Internal register for IT equipment and support tickets, drawn like a Norwegian map sheet.
colors:
  fjord-night: "#12354D"
  fjord-night-raised: "#1B4763"
  fjord-night-line: "#2A4E66"
  fjord-mist: "#E8F0F5"
  fjord-haze: "#9DB6C7"
  fjord-ice: "#D6E8F3"
  fjord-water: "#1D5F8C"
  fjord-water-deep: "#174D72"
  focus-ring: "#2F80BF"
  map-paper: "#FBFBF9"
  sheet-white: "#FFFFFF"
  map-paper-shade: "#F2F3F0"
  hairline: "#DCDFDA"
  hairline-strong: "#C4C9C2"
  print-ink: "#1B1F1D"
  print-ink-soft: "#4A524D"
  print-ink-faint: "#646C67"
  water-tint: "#E1EEF7"
  water-strong: "#BFDBEE"
  forest-green: "#2F6B2C"
  forest-tint: "#E2F0DA"
  forest-strong: "#C3E0B3"
  forest-deep: "#20491E"
  contour-brown: "#8A4B12"
  contour-tint: "#F7EADB"
  contour-strong: "#EDCFAA"
  road-red: "#B3261E"
  road-tint: "#FBE7E4"
  road-strong: "#F2C4BE"
  scree-grey: "#5C6360"
  scree-tint: "#ECEEEB"
typography:
  headline:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1.4375rem"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  figure:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 500
    lineHeight: 1.1
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  title:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: 1.3
  title-small:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.3
  body:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.45
  body-reading:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  table:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "Fira Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.45
rounded:
  badge: "3px"
  control: "4px"
  panel: "6px"
spacing:
  s-1: "4px"
  s-2: "8px"
  s-3: "12px"
  s-4: "16px"
  s-5: "20px"
  s-6: "24px"
  s-8: "32px"
  s-12: "48px"
  table-row: "36px"
  rail: "232px"
components:
  button-primary:
    backgroundColor: "{colors.fjord-water}"
    textColor: "{colors.sheet-white}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "34px"
  button-primary-hover:
    backgroundColor: "{colors.fjord-water-deep}"
  button-primary-active:
    backgroundColor: "{colors.fjord-night}"
  button-primary-large:
    backgroundColor: "{colors.fjord-water}"
    textColor: "{colors.sheet-white}"
    rounded: "{rounded.control}"
    padding: "0 20px"
    height: "44px"
  button-secondary:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.print-ink}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "34px"
  button-secondary-hover:
    backgroundColor: "{colors.map-paper-shade}"
  input:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.print-ink}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
    height: "44px"
  panel:
    backgroundColor: "{colors.sheet-white}"
    rounded: "{rounded.panel}"
  rail:
    backgroundColor: "{colors.fjord-night}"
    textColor: "{colors.fjord-mist}"
    width: "232px"
  rail-item-current:
    backgroundColor: "{colors.fjord-ice}"
    textColor: "{colors.fjord-night}"
    rounded: "{rounded.control}"
    height: "34px"
  badge-water:
    backgroundColor: "{colors.water-tint}"
    textColor: "{colors.fjord-water}"
    rounded: "{rounded.badge}"
    padding: "0 8px"
    height: "22px"
  badge-forest:
    backgroundColor: "{colors.forest-tint}"
    textColor: "{colors.forest-green}"
    rounded: "{rounded.badge}"
    padding: "0 8px"
    height: "22px"
  badge-contour:
    backgroundColor: "{colors.contour-tint}"
    textColor: "{colors.contour-brown}"
    rounded: "{rounded.badge}"
    padding: "0 8px"
    height: "22px"
  badge-scree:
    backgroundColor: "{colors.scree-tint}"
    textColor: "{colors.scree-grey}"
    rounded: "{rounded.badge}"
    padding: "0 8px"
    height: "22px"
  table-header:
    backgroundColor: "{colors.map-paper-shade}"
    textColor: "{colors.print-ink-soft}"
    typography: "{typography.label}"
    height: "30px"
---

# Design System: Nexus

## Overview

**Creative North Star: "The Kartblad"**

Nexus is drawn like a Norwegian N50 topographic map sheet. A sheet has one legend, a grid of hairlines, and inks that each mean one thing. Nexus works the same way. Most of the page is quiet map paper and dark print. Colour appears only where it reports a state: a ticket that is new, equipment under repair, a high priority. A fjord-blue side rail frames every page and never moves. It holds where you are, what you may open, and who you are logged in as.

The mood is precise, calm and Nordic. The system is dense where IT works all day and plain where an employee reports a problem once a month. Restraint is the default, and every detail is exact: tabular figures, right-aligned counts, 1px rules, labels in the product's own Norwegian. Anything decorative is left out. A surface earns ink by carrying information.

The interface is light only. It is used on office desktops under daylight and fluorescent light, and on phones when someone reports a problem.

**Key Characteristics:**
- One legend, the tegnforklaring: a shape plus an ink for every ticket status, equipment status and priority, reused on every page and in the admin.
- Flat surfaces. Hairlines and tonal grounds carry structure.
- One typeface, Fira Sans, self-hosted. Italic for secondary notes, tabular figures for every count.
- A persistent fjord-blue rail on desktop. On phones it becomes a top bar with a "Meny" disclosure that needs no JavaScript.
- Dense tables for IT, a short single-column path for employees.

## Colors

A map palette: paper, print and fjord blue, plus four map inks used only for state.

### Primary
- **Fjord Night** (fjord-night): the rail, the phone top bar, the admin header, admin section bars, the pressed state of the primary button, and the admin's Save button. It is the frame of every page.
- **Fjord Water** (fjord-water): the one action colour. It marks links, the primary button, and the blue state ink for Ny, Under behandling and I bruk. Fjord Water Deep is its hover.
- **Rail tones** (fjord-night-raised, fjord-night-line, fjord-mist, fjord-haze, fjord-ice): rail hover, rail divider, rail text, rail secondary text, and the current rail item.

### Secondary
State inks, taken from the map legend. Each has a tint for badge grounds and a strong step for borders and selection.
- **Forest Green** (forest-green): Løst, Tilgjengelig, and success messages. Forest Deep is the text colour on a success message.
- **Contour Brown** (contour-brown): Venter på melder, Til reparasjon, and the warning block for equipment held by deactivated users.
- **Road Red** (road-red): Høy priority, the "Uten behandler" alert tile when its count is above zero, and form errors.
- **Scree Grey** (scree-grey): Kassert and Lav. Retired things recede.

### Neutral
- **Map Paper** (map-paper): the page ground.
- **Sheet White** (sheet-white): panels, inputs and table bodies.
- **Map Paper Shade** (map-paper-shade): table headers, secondary button hover, the reporter's own comments and the admin breadcrumb band. A hovered table row is the lighter #F7F8F5.
- **Hairline** and **Hairline Strong** (hairline, hairline-strong): every rule and border. The strong step is for control borders and table footers.
- **Print Ink**, **Print Ink Soft** and **Print Ink Faint** (print-ink, print-ink-soft, print-ink-faint): body text, secondary text and help text, then muted text and zero counts. The faint step still meets 4.5:1 on paper.
- **Focus Ring** (focus-ring): the 2px focus outline on paper. On the rail the ring is the lighter #8CC4EC.

### Named Rules
**The Ink Means Something Rule.** A state ink appears only where it reports a status, a priority or an alert. A neutral panel never gets a coloured edge, tint or icon for decoration.

**The One Action Colour Rule.** On the custom pages, Fjord Water is the only colour that says "you can act here". A green or red button does not exist there, and danger shows in the text of the message, not in button paint. The admin keeps two exceptions from Django: Save is Fjord Night, and the delete button is Road Red, though no role can delete.

**The Shape Plus Text Rule.** Every state carries its legend symbol and its Norwegian label, so colour is never the only cue.

## Typography

**Font:** Fira Sans 400, 400 italic, 500 and 600, self-hosted as woff2 under the SIL Open Font License, with a fallback of system-ui, -apple-system, Segoe UI and Roboto.

**Character:** a humanist sans with an even, technical hand that reads well at 13px in dense tables. Italic plays the role a map gives to water names: notes, details and empty states.

### Hierarchy
- **Headline** (600, 1.4375rem / 23px, line height 1.3, letter spacing -0.01em): one page title per page. It drops to 1.1875rem (19px) on phones.
- **Figure** (500, 1.75rem / 28px, line height 1.1, tabular): the counts in the status strip and the department strip. A zero count drops to weight 400 in Print Ink Faint.
- **Title** (600, 1rem): section titles such as "Kommentarer".
- **Title small** (600, 0.875rem): panel headings.
- **Body** (400, 0.875rem / 14px, line height 1.45): console body text.
- **Body reading** (400, 1rem / 16px, line height 1.55, at most 68ch): ticket descriptions and resolutions. Lead text and form inputs also use 1rem, at line height 1.45, and textareas at 1.5.
- **Table** (400, 0.8125rem / 13px): table cells, help text and meta lines. Numeric cells, ticket numbers and times are tabular; in the admin every table cell is.
- **Label** (0.75rem / 12px): weight 500 for table headers, weight 400 in Fjord Haze for rail section labels and the user's role line. Labels are never set in capitals.

### Named Rules
**The Tabular Figures Rule.** Every number that can be compared, whether a count, a time or a ticket number, uses tabular figures and sits right-aligned in its column.

**The No Capitals Rule.** Labels, buttons and table headers stay in sentence case, in the admin too. Emphasis comes from weight, never from capitals or letter spacing.

## Layout

On desktop, a 232px rail sits left and the work area takes the rest, padded 24px at the top and 32px at the sides. The rail stays in place while the page scrolls.

- **Overview.** A vertical stack with 16px gaps: status strip, queue (up to eight rows), then a two-column row (equipment per location beside the latest changes, about 1.15 to 1), then the user's own tickets and equipment in two halves.
- **Ticket page.** At most 1040px wide. The description and comments sit in a fluid column, with a 300px details panel to the right.
- **Report form.** A 600px form beside a 300px "Slik går det videre" aside.

Spacing steps by 4px: 4, 8, 12, 16, 20, 24, 32 and 48. Table rows are 36px, header rows 30px, rail items 34px, buttons 34px, and large buttons, inputs and selects 44px.

At 860px and below:
- The rail becomes a 52px Fjord Night top bar with a "Meny" disclosure.
- Two-column rows stack.
- The status strip becomes a two-by-two grid.
- The ticket queue becomes stacked rows: ticket number and description first, then a 12px line of reporter, location, priority and time, then a full-width 44px "Behandle" button.
- The equipment table drops its Kassert column so it fits without a sideways scroll.
- The menu items, the "Meny" button and the queue's "Behandle" button grow to 44px. Other buttons keep their desktop height: 34px, or 44px for the large size.

## Elevation & Depth

Flat. A panel is Sheet White on Map Paper, edged by a 1px Hairline. Hierarchy comes from tone and rule weight: a shaded table header, a stronger rule above a totals row, a tinted alert tile. The phone menu is the only thing that floats over content, so it is the only thing with a shadow.

### Shadow Vocabulary
- **Menu drop** (`box-shadow: 0 12px 24px -12px rgba(12, 38, 56, 0.45)`): under the open phone menu, which overlays the page.
- **Focus glow** (`box-shadow: 0 0 0 3px rgba(47, 128, 191, 0.22)`): a soft halo around a focused input, together with its Focus Ring border.

### Named Rules
**The Flat Sheet Rule.** Panels, tables and cards sit flat on the paper. A shadow is allowed only on an element that floats above content, such as an open menu.

## Shapes

Small, consistent corners: badges and focus outlines 3px, controls 4px, panels 6px. Pills and fully rounded shapes are not used. Structure is drawn with straight 1px rules. Legend symbols are the one place shapes carry meaning: circles for ticket states, squares for equipment states, a triangle for Høy.

## Components

Exact and unadorned. Each component has one job and shows it with as little paint as possible.

### Buttons
- **Shape:** 4px corners, 34px tall. The large size is 44px tall and is used for the submit button of the report, sign-in and password forms; the comment form uses 34px.
- **Primary:** Fjord Water fill with white text in weight 500, 16px side padding, 20px for the large size. There is one primary button per view.
- **Hover / Focus:** a 150ms ease-out shift to Fjord Water Deep, Fjord Night on press, and a 2px Focus Ring outline offset 2px.
- **Secondary:** Sheet White with a Hairline Strong border and Print Ink text; the hover shades to Map Paper Shade. Used for "Behandle" and "Gjenåpne henvendelsen".
- **Small:** 28px tall at 13px, for row actions in tables.

### Badges (the legend in use)
- **Style:** a 22px tall, 3px-cornered tint ground with 8px side padding, ink-coloured 13px text in weight 500, and the 10px legend symbol before the label. In the admin the badge is 20px tall with 7px side padding and the admin's own text size.
- **Ticket states:** Ny is a filled circle and Under behandling a half circle, both Fjord Water. Venter på melder is an open circle in Contour Brown. Løst is a checked circle in Forest Green.
- **Equipment states:** Tilgjengelig is an open square in Forest Green and I bruk a filled square in Fjord Water. Til reparasjon is a half square in Contour Brown and Kassert a crossed square in Scree Grey.
- **Priority:** plain text, not a badge. Høy is Road Red at weight 600 with a triangle, Lav is Scree Grey with a chevron, and Normal has no mark.

### Panels
- **Corner style:** 6px.
- **Background:** Sheet White with a 1px Hairline border and no shadow.
- **Head:** at least 48px tall, with a 14px title and a link with an arrow at the far right, separated by a Hairline.
- **Foot:** an optional 13px line in Print Ink Faint, used for notes such as "Innlogginger og passordbytter står bare i endringsloggen."

### Inputs / Fields
- **Style:** 44px tall, a 1px Hairline Strong border, 4px corners, 16px text, with the label above in weight 500. Help text sits between the label and the field at 13px in Print Ink Soft.
- **Focus:** the border turns Focus Ring and the Focus glow appears.
- **Error:** the border turns Road Red, and above the field a 13px Road Red message starts with "Feil:". A form with errors also starts its page title with "Feil:". Forms use novalidate, so the server's Norwegian messages appear instead of the browser's.

### Navigation
- **Rail:** Fjord Night, 232px wide. Items are 34px tall with a 16px stroke icon and Fjord Mist text. Hover is Fjord Night Raised. The current item is a Fjord Ice ground with Fjord Night text at weight 500, marked with `aria-current`. The "Administrasjon" label and the admin destinations appear only for roles that work there. The user block sits at the foot: name, then role · department, location, then "Bytt passord" and "Logg ut".
- **Phone:** a 52px top bar with the wordmark and a "Meny" disclosure. It opens a full-width Fjord Night panel with 44px items.

### Status strip (signature component)
The legend drawn as a strip across the top of the overview.
- **Layout:** a 160px or wider title cell ("Åpne henvendelser / Hele firmaet"), then one cell per open status, each with its symbol, label and 28px figure.
- **Alert cell:** "Uten behandler" closes the strip, on a Road Tint ground with Road Red text whenever its count is above zero.
- **Links:** for IT each status cell links into the filtered admin list. For Ledelse the status cells are plain text (ADR 0019). For both roles, "Uten behandler" links to the queue on the same page.
- **Department strip:** Avdelingsleder gets the same strip with two cells for the department.

### Data tables
- **Rows:** 36px with 1px Hairline rules and no zebra stripes. A hover row shades to #F7F8F5.
- **Header:** a 30px header row on Map Paper Shade, with 12px labels in weight 500.
- **Numbers:** right-aligned and tabular. A zero is shown in Print Ink Faint.
- **Totals:** a total column sits behind a left Hairline. A totals row sits behind a Hairline Strong rule, in weight 600.

## Do's and Don'ts

### Do:
- **Do** take every status colour and symbol from the one legend (`support/templatetags/nexus_ui.py`), on custom pages and in the admin alike.
- **Do** keep panels flat: Sheet White, a 1px Hairline and 6px corners.
- **Do** set every count in tabular figures, right-aligned, and show zero in Print Ink Faint rather than hiding it.
- **Do** give menu items and row actions a 44px target at 860px and below, and show the Focus Ring on every interactive element.
- **Do** write labels, empty states and errors in plain Norwegian bokmål, using glossary terms. Errors start with "Feil:".
- **Do** self-host every asset, fonts included, so a CSP can be added without exceptions.

### Don't:
- **Don't** use a state ink, tint or coloured edge for decoration. Ink is for state.
- **Don't** add shadows to panels, tables or cards. Only an element floating over content gets the Menu drop.
- **Don't** set labels, buttons or table headers in capitals, in the admin included.
- **Don't** add a second action colour on the custom pages, or paint a button red or green.
- **Don't** add a dark theme by toggling the admin's own one. The system is light only, and the admin's dark-mode files are left out on purpose.
