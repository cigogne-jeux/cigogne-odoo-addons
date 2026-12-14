Opening hours are computed as follows for each day, from today:

- Today: union of the slots having a participant, limited to the standard hours (a
  slot from 17:30 to 20:00 gives 18:00 to 20:00 for a standard opening at 18:00). A
  day without any staffed slot is closed.
- Following days: standard hours of the reference calendar.
- Global time off (no resource) linked to the reference calendar are removed from the
  opening hours. Create them manually for holidays.

Odoo is the source of truth: the special hours edited directly on Google are
overwritten. Slots running past midnight are cut at midnight.
