Go to *Settings > Google Opening Hours* and set:

- the **Reference Calendar** holding the standard opening hours (one week mode, with
  the correct time zone, the same as the Google location),
- the **Google Location** (`locations/{id}`) and the OAuth client ID, client secret and
  refresh token (scope `https://www.googleapis.com/auth/business.manage`). The Google
  Business Profile API access must be approved by Google beforehand,
- the **Synchronisation** mode. Start with *Dry run*: the payload is written to the
  server log. Switch to *Live* once it looks right.

The *Google Opening Hours: Synchronise* scheduled action runs every 15 minutes and
calls Google only when the computed hours changed.

The synchronisation is disabled and the secrets are removed when the database is
neutralized.
