# Increment review log

**No decisions recorded yet.** The [tracker](increments.md) is the source of current status. Append a dated entry for each review attempt. Keep earlier attempts intact. Use only synthetic examples and sanitized evidence.

## Review procedure

- The implementer demonstrates the observable result, gives the reviewer a short way to repeat it, and records actual test results, limitations and a revision reference.
- The owner can confirm, request changes or defer. Record the exact ID, date, decision and reason. Approval to begin work and confirmation of delivered work are separate.
- Update the tracker evidence cell with a link to the entry. A review of several IDs may share an entry only if each result and exception is identifiable.
- A failed retest reopens the affected ID. Link the prior review, identify downstream IDs affected and record the next action.

## Copy for each review

Use a stable heading such as `### I01-R01`. Its tracker link is `[I01-R01](increment-reviews.md#i01-r01)`.

| Field | Record |
|---|---|
| Scope | Increment ID, parent or children, blueprint module and scenario |
| Revision | Commit or build reference, environment, date and implementer |
| Prerequisites | Required IDs, role, synthetic record and starting state |
| Procedure | Up to three short actions the reviewer can repeat |
| Expected and observed | Specific visible result, persisted state and denied or invalid path |
| Evidence | Automated results, manual checks, audit record and sanitized links |
| Source check | Publication, provision, effective date and applicability, or explicit demo assumption |
| Limitations | Untested paths, blockers, affected IDs and proposed remedy |
| Owner decision | Pending, confirmed, changes requested or deferred. Include reviewer and date when known |
| Next action | Named ID and the precise follow-up |

## Review history
