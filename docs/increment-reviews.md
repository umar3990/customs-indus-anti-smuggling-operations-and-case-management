# Increment review log

**I01 visual direction approved. Functional confirmation pending.** The [tracker](increments.md) is the source of current status. Append a dated entry for each review attempt. Keep earlier attempts intact. Use only synthetic examples and sanitized evidence.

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

### I01-R01

26 December 2026 · Local working tree based on 5f7a4c2 · PostgreSQL 16 and Chromium · Owner decision pending.

[Requirements, source and tests](I01.md) · Blueprint module 1 · T13 prerequisite only.

1. Open the workspace anonymously. Expect the demo sign-in form.
2. Sign in with a fictional non-staff account and reload. Check the account name and database readiness.
3. Sign out. Try Back and the saved workspace link. Both must require sign-in again.

TC01–TC05 passed locally. [Backend checks](../tests/test_login.py) covered inactive and invalid credentials, CSRF, redirects and old-session rejection. [Browser checks](../tests/browser.spec.js) covered sign-in, refresh, logout, Back and theme accessibility. Full runs passed 24 Python and 16 browser tests. A local WeasyPrint dependency warning was unrelated to authentication. No hosted or physical-device test. Account management, operational access scopes and audit history remain separate increments.

### I01-R02

26 December 2026 · Published in a8099b6 · Owner approved the visual direction. Functional sign-off remains pending. Supersedes R01.

Repeat the sign-in and sign-out sequence above. Verify both emblems, the independent-use notice and the account name. Readiness is now checked separately at /health/. Toggle light and dark mode, reload and check password reveal with the keyboard. Neither screen should offer palette editing.

[TC01–TC06](I01.md) passed locally with 24 Python and 18 Chromium tests. Visually reviewed sign-in at 360 and 1280 pixels in both modes. Hosted and physical-device checks remain open.

## Render automation verification

Separate infrastructure work for the [existing service](render-setup.md#release-checks). Local verification passed 24 backend tests and 18 browser checks against a Docker image with disposable PostgreSQL 16. Startup failed as expected without database access. A fresh schema migrated and the test login survived restart. Compose configuration and Git whitespace checks passed. The tested image included a redundant copy of the same logos removed from the final Dockerfile. A separate clean rebuild was stopped during slow dependency downloads. Hosted sync, live health and owner review remain pending. No feature acceptance inferred.

## Fast deployment

2026-12-26 — Owner approved [immediate demo deployment](decisions/0002-demo-deploys.md). Local YAML comparisons against 43bd18c verified the push, pull request and manual triggers, unchanged full verification steps and unchanged Render settings except the deployment trigger. Ruff 0.14.10 passed lint and formatting. See [release checks](render-setup.md#release-checks) for hosted verification. No feature confirmation implied.

## Initial demo accounts

2026-12-26 — Owner authorized the [first demo login](render-setup.md#first-demo-login) for the hosted demo. Local Ruff checks and 13 tests across [setup](../tests/test_demo_accounts.py) and [login](../tests/test_login.py) passed. Running the setup module twice against disposable PostgreSQL 16 created two users then skipped existing users. Live setup and owner sign-in remain unverified. No I02 work or feature acceptance inferred.
