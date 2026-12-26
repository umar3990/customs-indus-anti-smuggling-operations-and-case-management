# Portal data standards

- Store aware event timestamps. Use the configured local timezone for display. Use portal_date for day labels and portal_time for timestamps with seconds and zone. Keep machine-readable timestamps unambiguous. A calendar date stays a date. Define cross-midnight reporting cutoffs in I15.
- Use exact decimals or integers. The quantity filter accepts a unit label and preserves significant precision. The pkr filter groups thousands and displays at least two decimal places. Apply any authorized rounding in domain services before formatting. Missing values display an em dash, distinct from zero.
- Preserve leading zeros in identifiers. Use stable keys for joins. Keep usernames, postings and historical labels distinct. Validate allowed transitions on the server.
- Filter and count within the same access scope. Retain the audit actor recorded at event time. Avoid credentials, personal document contents and raw requests in logs. Use synthetic records for demonstration and tests.
- Version editable policy and record its source, effective period and review status. Keep unverified rules visibly pending. Consult the [master plan](master-development-plan.md) and [configuration reference](configuration.md) before adding a rule.
