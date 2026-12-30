# Increment review log

**I01 and I02 confirmed. I03–I05 awaiting review.** The [tracker](increments.md) is the source of current status. Append a dated entry for each review attempt. Keep earlier attempts intact. Use only synthetic examples and sanitized evidence.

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

### I01 confirmation

26 December 2026 · Owner explicitly confirmed I01 following [I01-R02](#i01-r02) and authorized I02. Hosted verification remains separate.

### I02-R01

26 December 2026 · Local working tree based on c150f00 · Owner confirmation pending.

[Requirements and test matrix](I02.md) · [Backend](../tests/test_accounts.py) · [Browser](../tests/accounts.spec.js)

1. Sign in as a local superuser, open Account management and create an ordinary fictional account. Search by username and open the details.
2. Sign in as the officer in a separate browser. Replace the temporary password and edit My profile. Reload and check the saved fields. The officer has no directory access.
3. Deactivate the officer as administrator. Retry the officer workspace, reactivate and confirm fresh sign-in is required. Reset the password and check replacement is required again.

TC01–TC07 passed locally. 39 Python and 22 Chromium tests passed, including I01 regression, session invalidation and accessibility. Reviewed both themes at widths 360 and 1280. PostgreSQL migration succeeded on an existing local database and a fresh test database. Compose configuration validated. No hosted or physical-device verification. A local WeasyPrint deprecation warning remains unrelated to accounts.

### I02-R02

26 December 2026 · Local follow-up after an account-view server error. Gunicorn logged two timeouts before reading a URI. A single idle connection blocked the synchronous worker during reproduction. The exact failed request could not be identified. Switched local and container defaults to four threads. TC08 passed on the restarted local server, including directory and account details with an idle connection. Two focused Chromium and eight account/login backend tests passed. Container and hosted behavior remain unverified. Owner review pending.

### I02 release verification

Local release checks passed with 44 Python and 23 Chromium tests, including TC08. The [first administrator](render-setup.md#first-demo-login) can be provisioned once on a fresh or officer-only demo database. Tests verified mandatory password replacement, restart persistence, collision protection and preservation of disabled accounts. The existing two-password setup remains available on empty databases. No local accounts, passwords or database records are shipped. Hosted account access requires separate verification.

### I02 confirmation

26 December 2026 · Owner explicitly approved I02 and authorized the GitHub main push for Render deployment following [release verification](#i02-release-verification). I03 remains planned.

### I03-I05-R01

26 December 2026 · Local changes based on ba03516 · [Requirements and cases](I03-I05.md) · Owner confirmation pending for each ID.

1. I03 — As review.manager create a role granting directory viewing. Open Account management, select demo-reviewer, Assign access, enter a fictional office and select the role. In a second browser check the reader sees the directory without editing links. Revoke and refresh.
2. I04 — As the reader request /roles/. Expect 403. As administrator review Activity log for the denied action and successful access changes. Database triggers reject update and delete. Infrastructure administrators and database backups remain a separate trust boundary.
3. I05 — Check identity, office, role, navigation, independent-use notice and theme after reload.

[Backend coverage](../tests/test_access.py) includes immediate revocation, access restrictions, attribution, sensitive input exclusion and append-only protection. Migration 0002 adds role and activity tables and the PostgreSQL trigger. Preserve event history on rollback. No operational permissions or office data seeded.

TC1–TC4 passed locally. 25 focused backend and 12 Chromium checks passed, including tablet and desktop workspace tests, both themes and the idle connection regression. Lint and migration checks passed. Physical devices and hosted operation remain unverified.

### I03–I05 deployment

Owner approved moving I03, I04 and I05 to the live demo following the batch review. The application uses existing Render settings and database migrations. Create roles and assign access through the live workspace. Keep credentials out of Python files and Git. Hosted access and formal increment confirmation are tracked separately.

### I05a-R01

26 December 2026 · Local working tree based on 6633c22. [Criteria and cases](I05a.md). 20 focused PostgreSQL tests passed. Verified the generated key pair and three temporary passwords against the encrypted hashes locally. Private files excluded. Render deployment and owner confirmation pending.

### I06-I11-R01

27 December 2026 · Local working tree based on 228caa7 · [Requirements, sources and tests](I06-I11.md). Owner decision pending for I06, I07, I08, I09, I10 and I11.

1. As review.manager open Organization, follow HQ to the North region and River sub-office. Open River Gate to inspect personnel. Add a unit. Reject cyclic parentage.
2. Open Personnel. Use the CSV template, preview a missing office, correct it and import twice. Inspect the unchanged rows.
3. Link an ordinary fictional account to a team member. Open that account in a separate session. Transfer the member to Valley Road and retry the River Gate link. Verify historical periods as manager. End a posting before allocating a replacement station lead.
4. Deactivate an unused facility, verify posting options and preserve old history.

[Backend](../tests/test_organization.py) and [browser checks](../tests/accounts.spec.js) exercise isolated synthetic data. Render, real tablets and departmental validation remain open. No live official station records imported.

Local results — 16 distinct backend tests passed across the focused runs, including six organization cases. Two Chromium workflows passed at 360 and 1280 pixels with accessibility checks. Both migrations and fictional setup succeeded locally. Lint and formatting passed.

### I12-I14-R01

27 December 2026 · Local working tree based on 4693914 · [Scope and sources](I12-I14.md). Owner decisions pending for I12, I13 and I14.

1. As an organization manager open References. Inspect the 43 entries, including six clarification flags. The first local dry run wrote nothing. Staging queued 43 records and a repeat wrote zero. Neither mixed DES/MES reference may be accepted as resolved.
2. Propose a new name for a SIM- unit. A different organization manager must approve. Check the name and roll back the change. Public mentions cannot activate a unit.
3. Add and edit lookup values. Download the historical CSV under Tariff references, import twice and check 0101.2100 remains intact. Unknown editions are rejected.

13 focused Python checks and two Chromium flows passed at 360 and 1280 pixels in light and dark respectively. Checked [staging and revision tests](../tests/test_references.py), [browser coverage](../tests/accounts.spec.js), lint, migration drift and local startup. The latest official tariff edition, physical devices and Render deployment remain unverified.

## Shared portal standards

Owner authorized implementation of S01–S03 and definition of S04–S06. Review remains pending. This work does not change the incremental approvals. See [acceptance checks](tasks.md#shared-application-standards-s01s03) and [decision 0003](decisions/0003-portal-standards.md).

Review with fictional accounts. Search and sort the directory, clear an empty result, cancel a consequential change and inspect the activity history. Check a restricted sign-in separately. No new seed data, environment variables, database migrations or hosted accounts are required.

Local evidence — 68 pytest checks and 22 Chromium checks passed after correcting the activity actor lookup and search landmark label. Ruff, Django system checks and migration drift checks passed. Browser coverage includes keyboard confirmation, pending submissions, empty filters, responsive navigation, both themes and activity snapshot paging. Physical devices and hosted verification remain open.

## I15-I20-R01

Owner authorized the six increments and configurable demonstration assumptions. The owner authorized publication. Functional acceptance remains pending. [Requirements, tests and walkthrough](I15-I20.md). The batch uses existing stations and individual sign-ins. It introduces no external delivery or statutory deadline.

| Acceptance | Local evidence in tests/test_shifts.py |
| --- | --- |
| I15-AC01 | test_cutoff_and_calendar verifies overnight boundaries, overlap and invalid schedule rejection. |
| I16-AC01 | test_coverage_corrections_and_scope covers duplicate submission, confirmed zero, version retention, denied self-review and regional approval. |
| I17-AC01 | test_coverage_corrections_and_scope and test_role_boundaries verify scoped counts, separate sessions, full coverage and no expectations. |
| I18-AC01 | test_versions verifies a new source version, rejected invalid thresholds and preserved original timing. |
| I19-AC01 | test_versions checks fictional and missing guidance with no inferred deadline. |
| I20-AC01 | test_alerts, test_control_room_reassignment and test_cutoff_and_calendar cover deadlines, assigned work, reauthorization and resolution after filing. |

Local schema upgrade and fresh test setup succeeded. Repeating the seed retained 63 station shifts. The one-time fixture covers seven dates and does not renew. Review [deployment details](render-setup.md#i15i20-shift-reporting) before publication.

Verification — make check passed with 74 backend tests, one existing WeasyPrint dependency warning and no migration drift. All 24 Chromium tests passed. The new shift workflow ran at 320 pixels in light mode and 1280 pixels in dark mode, including automated accessibility checks. Render, physical device checks and departmental validation remain open.

## I21-I30-R01

The owner authorized intake and evidence with persistent file handling and documentation of field actions. [Criteria and walkthrough](I21-I30.md) · [Storage decision](decisions/0004-case-storage.md). Implementation ready for local review. Owner acceptance, GitHub publication, hosted verification and department validation remain open.

| Criteria | Local evidence |
| --- | --- |
| I21 | Two station drafts, unique identifiers, duplicate serial warning, numeric search and restricted visibility passed. |
| I22 | Invalid uploads, unrelated access denial, authenticated reads, tamper detection and persistence passed. Two uploaded images and two generated PDFs matched their original digests after stopping Gunicorn, rerunning migrations and starting a new process against the same database. |
| I23 | Paper submission blocked without a signed memo attachment. Original occurrence, later operator and operational officer retained. Signatures are operator-attested. |
| I24 | Distinct participant snapshots, optional officer linkage and conditional personal-search witness and signed-list checks passed. |
| I25 | Separate vehicle, driver and decision reference tested without changing inventory. |
| I26 | Valid measured inventory and rejection of zero quantity tested. |
| I27 | Item photo versions, claimant evidence, cross-case denial, review and download history tested. MP4 has structural checks only. |
| I28 | Direct saved drafts, marked PDFs, separate receipt, refusal, consent proof and late upload tested. |
| I29 | Direct seizure tested with people, vehicle and goods, no generated detention. |
| I30 | Midnight event, next-shift boundary, late recording, draft exclusion and comparison to an accepted report tested. |

Local verification passed with 80 backend tests and 26 portal Chromium tests including tests/cases.spec.js. Existing WeasyPrint dependency warning remains. The case walkthrough used 360 px light and 1280 px dark. No physical device, operational legal validation, hosted restart or independent backup restore was performed.

## I21-I30 presentation review

[Acceptance and test scope](tasks.md#presentation-refinement). Local implementation complete, owner review pending. All five A4 paper types rendered with two embedded emblems and the training footer on each page. Inspected a one-page detention memorandum and a four-page inventory. Original stored papers remain unchanged. Templates await departmental validation.

Verified named and legacy sign-in, preserved edited records and repeated hosted-style provisioning on disposable databases. Internal shift guidance remains distinct from statutory deadlines. Backend suite passed 81 tests plus the additional repeat-deploy test. All 26 distinct Chromium checks passed across two runs after an interrupted session. Both themes and mobile and desktop layouts inspected. Four downloads matched their recorded digests after restart. Render verification outstanding.

## I12 Indus directory

[Criteria](tasks.md#i12-indus-directory) verified locally. Four reference tests passed including 25 station entries, two combined references, two office references, scoped access and search. Two repeated local imports wrote zero rows. Chromium passed mobile light and desktop dark, including accessibility and overflow checks. No change to active units. Awaiting owner review and evidence for additional facilities.

## Review release

The owner authorized the one-time development reset without backup, private matched initial credentials, the pending I21–I30 push, and early illustrations of I67–I71. This does not confirm the increments or authorize later operational workflows. [Acceptance](tasks.md#i30-review-reset-and-i67i71-illustrations) and [handoff](handoff.md#december-review).

Local i01 replacement verified nine distinct accounts and initial passwords, two cases, four digest-checked PDFs, three reports and 43 reference entries. 85 backend checks passed including rollback, populated and fresh replacement, access and restart preservation. Browser checks at 360, 768 and 1280 covered the six static diagrams in both themes, without form controls or outbound links. The custody diagram illustrates future I40–I42, separate from the five presentation targets. No operational approval, signature, payment, service or warehouse receipt was fabricated.

All 27 Chromium checks passed in the local release run. Four authenticated downloads retained their recorded digests after server restart. Hosted verification follows deployment.

## I75-R01 · Collector and Control Room reporting

**27 December 2026 · Local review build · Owner decision pending.** I75 is separate from I73 environment checks and I74 Collector rehearsal. Requirements, acceptance and source limits are in the [reporting plan](collector-reporting.md).

| Acceptance area | Local evidence |
|---|---|
| Collectorate scope and view access | Collector can open the dashboard and switch to Control Room. Restricted field user receives 403 on direct Control Room URL. Exports and case navigation use the same filtered, access-scoped records. |
| Reporting and shift comparisons | Backend tests cover Pakistan-time periods, fiscal boundaries, shift start dates, unscheduled and late entries, report gaps and differences, drafts, restricted records, distinct case and inventory/vehicle values, and filters. |
| Exports and persistence | CSV safety, PDF output and branding passed. Four authenticated evidence downloads retained matching digests after a web process restart on the disposable local database. |
| Responsive presentation | The complete browser suite passed 30 checks. Collector dashboard, case screens and shared portal checks include 360px light and 1280px dark runs with accessibility and overflow checks. |

`make check`: 87 backend checks passed; migration drift absent. `bash .local/collector-browser-final`: 30 browser checks passed, followed by restart persistence verification. One existing WeasyPrint/HarfBuzz deprecation warning remains. Local evidence does not establish official workflow acceptance, Render deployment, physical device behavior or verified station geography. No live data or hosted schema was changed. Owner confirmation is pending.

## I31–I37 · station verification and outcomes

Owner authorized implementation following the intake batch. Owner acceptance is pending. [Requirements, acceptance criteria and review cases](verification-outcomes.md) cover Papers, Verification and decisions, Evidence and History. The database changes are additive. Existing cases receive no inferred verification or disposition. No additional accounts or secrets are required.

Exercise a submitted MIS entry with its assigned operational officer and a regional DC. The requesting station can propose a change to the paper serial, interception place or preparer. A direct entry by the assigned officer cannot currently complete independent verification. Confirm the authorized substitute before enabling that path. Corrections to other locked fields require separate field-specific validation. Review requires the approved Indus formats and delegation instructions before operational adoption.

## I75 · station map enhancement

Owner authorized the Control Room enhancement and deferred broader Collector dashboard changes. The station map and directory use the scoped I75 report, with separate counts, goods and conveyance estimates. Review the [map acceptance cases](collector-reporting.md#i75-control-room-map). Illustrative points are reserved for the three SIM stations. All other sites remain in the directory pending verified coordinates. Render uses the locked npm dependency and the existing asset build. No migration, operator account, map key or live seed is required.

### Workspace breadcrumbs

Owner requested app-wide return navigation. [Shared criteria](application-standards.md#workspace-breadcrumbs) implemented locally. All nine tests in tests/browser.spec.js passed, including the direct password URL, reload, profile and Home at 375 and 1366 pixels in light and dark modes. Inspected all four toolbar captures. Template smoke checks covered 40 navigation entries and the restricted temporary password screen. Full regression and owner review pending.

Owner requested a compact Home icon and section path without underlines or back arrows. Rechecked all nine browser tests and four toolbar captures after styling, including keyboard focus and Enter navigation.

## I38–I44 · custody and warehouse

Implemented locally for review. [Requirements, acceptance criteria and review cases](custody-warehouse.md) cover package QR/barcode labels, numbered seal register, station dispatch, warehouse receipt, HQ discrepancy review (24 vs 23 cartons), bay/rack storage reconciliation, and expiry inspection. Database migration `custody.0001_initial` is additive. Owner review, approved warehouse handover formats, and hosted verification remain pending.

## 28 December 2026 · accounts directory, case progress & Control Room map fixes

Completed in the AI Studio remote workspace ahead of GitHub push and local pull into the Ubuntu repository (shared across AI Studio, Codex, and Antigravity).

| Area | Implemented changes | Verification & open gap |
| --- | --- | --- |
| Accounts directory (`/accounts/`) | Updated `accounts/views.py`, `templates/directory.html`, and `tests/test_accounts.py` so technical administrators (`request.access.technical`) see each user's assigned role(s) (`role_summary`), employee ID/designation or email (`officer_meta`), active posting/office (`posting_summary`), temporary password status (`temp_password`), and last sign-in (`last_login`). Non-admin `directory_read` users keep the 2-column limited directory. | `py_compile` passed. Run `pytest tests/test_accounts.py` and `npx playwright test tests/accounts.spec.js` locally / in CI. |
| Case progress & stage stepper | Added `templates/case_progress.html` and updated `cases/services.py` (`intake_checks`, `stage_snapshot`, `case_progress`), `cases/views.py`, `templates/case_detail.html`, `templates/case_outcomes.html`, `templates/case_list.html`, `templates/case_filters.html`, `static/theme/workspace.css`, and `tests/test_cases.py` with a 4-stage connected stepper, `<progress>` readiness bar, clickable draft checklist, and register stage filters (`draft`, `submitted`, `clarification`, `verified`, `converted`). | `py_compile` and `npm run build` passed. Run `pytest tests/test_cases.py` locally / in CI. |
| CI formatting (`ruff`) | Fixed EOF blank lines, `>100`-char lines, and multi-line wraps in `cases/services.py`, `cases/views.py`, `tests/test_accounts.py`, and `tests/test_cases.py`. | Line-length and EOF check passed locally via Python; run `python -m ruff check .` and `python -m ruff format --check .` in CI or local venv. |
| Control Room map polish & bug fixes | Updated `templates/station_map.html`, `static/theme/station-map.css`, `static/theme/station-map.js`, and rebuilt `static/build/` with header legend, quick-selector strip (`#station-selector`), priority-paced radar markers, zoom-gated labels (`>= 6.8` on corridor), `scrollZoom: false`, dark/light MapLibre controls/popups, and screenshot-driven fixes (absolute `.station-pin.maplibregl-marker` positioning, `24×24` `summary.maplibregl-ctrl-attrib-button`, `minZoom: 4.2`/`maxBounds`/`renderWorldCopies: false`, offline-only `pakistan-boundary`, `1 case` grammar, mobile `minmax(0, 1fr)` grid). Details in [collector-reporting.md](collector-reporting.md#control-room-map-visual-polish-28-dec-2026). | `node --check static/theme/station-map.js` and `npm run build` passed. Run `npx playwright test tests/cases.spec.js` and rebuild local Docker (`docker-compose up -d --build web` or `docker compose up -d --build web`) to verify. |
| AI Studio static preview (`preview-server.js`) | Extended AI Studio's zero-dependency `preview-server.js` (used only by `npm run dev` in the Node.js sandbox) with `/control-room` (`?map_layer=reporting` supported) serving `static/build/` assets and synthetic data from `reference/station_mentions.csv`. Left `docs/design-preview.html` unchanged for `tests/design.spec.js`. | Verified `node --check preview-server.js` and HTTP `200` on `/control-room`, `/control-room?map_layer=reporting`, and `/docs/design-preview.html`. |
| PKR / Rs. million converter & Moachko `TTA-007` case | Added `pkr_million` and `pkr_dual` display filters (`config/presentation.py`, keeping `pkr()` unchanged), dynamic `value_scale` (`pkr` / `million`) entry conversion on `Transport` and `Goods` forms (`cases/forms.py`, replacing `DecimalValidator(18, 2)` with `DecimalValidator(18, 6)` for fractional millions; live preview & unit rate in `static/theme/workspace.js`), valuation totals in `case_progress()` (`cases/services.py`), dual display across case details/items/papers/Command (`templates/case_progress.html`, `case_item.html`, `case_detail.html`, `case_paper.html`, `command.html`), `PETROLEUM` lookup (`cases/demo.py`), `INDUS26-1-A` (`Hub Moachko`) `MCK/DT/0007` Oil Tanker `TTA-007` + Iranian Petrol detention report (`config/presentation_data.py`), and unit tests (`tests/test_standards.py`, `tests/test_cases.py`, `tests/test_presentation_population.py`). | `py_compile`, line-length/EOF check, `node --check`, and `npm run build` passed. Run `python -m ruff check . && python -m ruff format --check .` and `pytest tests/test_standards.py tests/test_cases.py tests/test_presentation_population.py` locally / in CI. |
| Structured case intake fields (`cases.0006_structured_case_details`) | Additive migration adding `Case.subject`, `reported_at`, `findings`, `statement`; `Party.father_name`, `cnic` (13-digit normalization/validation), and `Conductor`, `Seizing officer`, `Assisting staff`, `Sepoy` roles; `Item.unit_rate` (auto-calculating blank `value` from `quantity × unit_rate`, live JS button to apply calculated amount) and `provisional_measurement`. Updated `cases/forms.py`, `static/theme/workspace.js`, `templates/case_detail.html`, `case_item.html`, `case_paper.html`, `config/presentation_data.py`, and tests. | `py_compile`, `node --check`, line-length/EOF check, and `npm run build` passed. Run `python manage.py makemigrations --check`, `python manage.py migrate`, `ruff`, and `pytest` locally / in CI. |
| Indus 25-station focus & sandbox station cleanup | Scoped `Filters.station` dropdown to the 25 `INDUS26-*` stations on default Collector/Control Room views (`cases/command.py`), unified scope tabs across both dashboards (`Indus stations · 25` / conditional `Other stations · N`, hiding the second tab when no non-Indus stations are active), added tooltip on `Control Room · <count>`, added dry-run-by-default `python manage.py deactivate_sandbox_stations --apply` (`organization/management/commands/deactivate_sandbox_stations.py`) to retire `SIM-DES1`, `SIM-MES1`, `SIM-DES2` without deleting history, and updated `tests/cases.spec.js` and `tests/test_cases.py`. | `py_compile`, `node --check`, and line-length/EOF checks passed. Run `pytest tests/test_cases.py`, `npx playwright test tests/cases.spec.js`, and `python manage.py deactivate_sandbox_stations --apply` on local/Render DBs. |

### I32 · Officer acknowledgement

Owner authorized the [self-entry review rule](verification-outcomes.md#i32--officer-entered-intake) for the independent demonstration. Functional acceptance and Indus delegation confirmation remain pending. No account provisioning, data backfill or schema migration is required.

Local release checks passed with 100 backend tests. Both officer-entry routes also passed a focused submit, acknowledge, reject replay and convert-with-notice test. Hosted deployment and visual review remain pending.

### I75 · Control Room map interaction

Requirement: keep every corridor station selectable, including sites with no linked return. Show volume for the selected reporting period using the existing case and valuation measures.
Acceptance: selecting a station highlights its card and marker, search narrows cards and directory entries, and reset restores the displayed stations. Test all 25 cards, the mobile diagram, desktop camera reset and reduced-motion behavior. Patrol events and vehicle plates have no source in this view. Station positions remain illustrative.

Focused Chromium tests passed on mobile in light mode and desktop in dark mode, with external tiles blocked. Both selected the last of 25 corridor stations by code. Desktop opened the popup and reset the selection; mobile showed the station detail on the schematic. Owner and hosted review remain pending.

The owner requested less text on each selector card. Show the full wrapping station name and selected metric; retain reporting details on selection and station-code search. The corridor opens with the illustrative Pakistan outline in view on both loaded and fallback map styles.

### I01–I02 · Presentation session and station access

Owner requested a temporary 10-character password minimum and a one-day session. The sign-in expiry is absolute; the backend can still enforce a shorter configured idle timeout. Existing temporary-password accounts must complete the password change before opening station files. The MIS guide distinguishes paper entry from the assigned officer’s verification and seizure decision. Local verification after applying the existing cases.0006 migration returned HTTP 200 for the posted MIS register and case-entry form, with 55 station cases in the register. The local validator rejected nine characters and accepted ten.

### I31–I44 · Case corrections and warehouse receipt wording

Owner requested existing Customs and project terminology. The tracker uses the custody screen’s “Dispatch and warehouse receipt” heading. The regional correction process retains the original attachment and displays an approved note. See [scope, source and delegation gap](verification-outcomes.md#case-tracker-and-attachment-corrections). Local verification passed 115 backend tests and eight Chromium layout checks on the tracker and correction form at 360 and 1366 pixels in light and dark modes. The local portal passed readiness after `./start`. Owner acceptance remains open.

### I74a · Presentation snapshot

Owner requested a reusable starting point for the handover rehearsal. [Requirements and operator walkthrough](presentation-snapshot.md). The repository regression suite passed 118 backend tests, including two restores of the same saved file and rollback after a simulated late failure. Chromium completed download, file review, cancel, restore confirmation and sign-out at 360 and 1366 pixels in both themes. Verification used disposable PostgreSQL databases. Same-installation export and restore require the existing database schema and installation secret. Hosted verification and owner acceptance remain pending.

I74a follow-up — Presentation data now links to Presentation snapshot. The login page displays restore messages separately from the workspace confirmation dialog. Chromium checked sign-in, navigation from presentation setup, and restore feedback at 360 and 1366 pixels in both themes. The refreshed local login response contains no confirmation dialog.
