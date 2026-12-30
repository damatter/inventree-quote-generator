# Changelog

## 0.4.1 - 2026-12-30

- Show the newest quotes first in the list again. The order was not fixed, so with more
  than 30 quotes one could show up on two pages and another on none.

## 0.4.0 - 2026-12-30

- Support InvenTree 1.8 as well as 1.3.
- Changing the customer on a saved quote now also changes the name on the PDF and in the
  Sage file. Both kept the previous customer before.
- Saving a note, status or Sage field no longer reprices the lines of a saved quote. A line
  is priced again when its part, quantity or customer changes.
- Accept unit prices with more than two decimals, such as 0.125, and show them in full.
  Line totals are rounded to cents, so the PDF always adds up.
- Count the lines of a quote correctly in the list while searching.
- Looking up a customer price now needs the same permission as editing a quote.

## 0.3.1 - 2026-10-01

- Package the historical index-renaming migration and merge it with the Sage
  migration branch so normal InvenTree upgrades no longer report conflicting leaves.
- Keep explicit index names aligned with the migration history to prevent repeated
  automatic rename migrations. Existing quotes and accounting links are preserved.
- Test fresh installation and all historical upgrade paths in official InvenTree
  1.3.5 containers, including database indexes, PDF output and Sage export.

## 0.3.0 - 2026-09-22

- Replace native InvenTree Sales Order creation with a direct accepted-quote Sage handoff.
- Export every quote line in one Sage Bridge CSV.
- Add editable Sage customer, transaction type, number, invoice/order date, ship date,
  revenue account, and HST/tax code fields.
- Track how many times a Sage file was prepared and when it was last downloaded.
- Preserve legacy native Sales Order links without using them for new quotes.
- Update duplicate-quote handling so legacy links and Sage export history are never copied.

## 0.2.1 - 2026-09-22

- Move new-quote defaults to the main quote workspace.
- Add status changes and accepted-quote Sales Order creation to the quote list.
- Open saved PDF previews in a new browser tab.
- Prevent a reused new-quote form from creating a duplicate quote.
- Remove the incompatible top navigation shortcut.

## 0.2.0 - 2026-09-22

- Add duplicate-safe conversion from an accepted quote to a pending native InvenTree
  Sales Order.
- Preserve quote quantities, price snapshots, currency, part references, and custom lines.
- Add a type-ahead part search to replace the full part dropdown.
- Fix reusable defaults not appearing on new quotes.
- Add a staged roadmap for packing slips and the Sage accounting handoff.

## 0.1.1 - 2026-09-01

- Add editable quote defaults and letterhead snapshots.
- Improve plugin startup and browser asset delivery.
