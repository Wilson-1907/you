# ADR-009: Structured data model for shop deals

## Context
Deals posted by shop owners (ADR-008) could be free-form text or
structured data. The end-user app is expected to let users browse/filter
deals ("show me food deals today"), and the platform positions this as an
advertising surface, not just a noticeboard.

## Decision
Model deals as structured records: `discount` (percentage or fixed
amount), `category`, `title`/`description`, `start_date`, `end_date`,
tied to a `store_id`. Free text is limited to the description field, not
the whole deal.

## Consequences
- Backend needs a `deals` table (new — not part of the current
  buildings/scans/rooms/maps schema) with a foreign key to the labelled
  store/room record.
- Enables filtering/sorting in the end-user app (by category, "active
  today," proximity to labelled store) and admin/reporting visibility
  (which stores are actively advertising) — the reason structured was
  chosen over free text.
- Shop-owner dashboard UI needs real form fields (date pickers, category
  select) rather than a single text box — more upfront UI work than a
  free-text version, accepted as worth it for the filtering payoff.
- Expiring deals (`end_date` passed) should stop surfacing in the
  end-user feed automatically — a scheduled/query-time filter, not a
  manual admin cleanup step.
