# Planning and delivery register

**I74a · Presentation rehearsal.** [Snapshot requirements, acceptance criteria and checks](presentation-snapshot.md). Owner walkthrough pending.

I01 and I02 confirmed. I03–I05, I06–I11, I12–I14, I15–I20 I21–I30 and I31–I37 authorized. The [I31–I37 local review](verification-outcomes.md) records evidence and open decisions. Render automation is separate infrastructure work. See the [master development plan](master-development-plan.md) for scope.

Use the [increment tracker](increments.md) for individual steps, the [traceability index](traceability.md) for dependencies by area and the [review log](increment-reviews.md) for decisions. This table summarizes areas only. Keep partial results visible until every required working step is confirmed. Report preview acceptance separately.

**I00 · Open.** I01 was selected first. The wider [readiness checklist](increments.md) remains outstanding.

| Area | Status | Acceptance scenarios | Evidence / gap |
|---|---|---|---|
| M01 Access | Partial | T13 | [I01 confirmed](increment-reviews.md#i01-confirmation). [I02 confirmed](increment-reviews.md#i02-confirmation). [I03–I05 review](increment-reviews.md#i03-i05-r01) pending. |
| M02 Headquarters | Partial | T07, T14 | [I15–I20](increment-reviews.md#i15-i20-r01) review pending |
| M03 Directory | Partial | T01, T14 and reassignment | [I06–I11](increment-reviews.md#i06-i11-r01) and [I12–I14](increment-reviews.md#i12-i14-r01) reviews pending |
| M04 Registration | Partial | T01–T05 | [I21–I30](increment-reviews.md#i21-i30-r01) review pending |
| M05 Goods and evidence | Partial | T02, T07, T13 | [I21–I30](increment-reviews.md#i21-i30-r01) review pending |
| M06 Documents and acknowledgement | Partial | T01, T02, preview checks | [I21–I30](increment-reviews.md#i21-i30-r01) review pending |
| M07 Accountability | Partial | T06, T13 | [I21–I30](increment-reviews.md#i21-i30-r01) review pending |
| M08 Custody | Partial | T07, T10 | [I38–I44](custody-warehouse.md) review pending |
| M09 Investigation | Planned | T08 | Pending |
| M10 Adjudication | Planned | T09 | Pending |
| M11 Release | Planned | T03, T15 | Pending |
| M12 Auction | Planned | T10, T11 | Pending |
| M13 Disposal | Planned | T12 | Pending |
| M14 Reporting | Partial | T14, T15 | [I15–I20](increment-reviews.md#i15-i20-r01) and [I30](I21-I30.md) review pending |
| M15 Guidance | Partial | T06, T07, T10 | [I15–I20](increment-reviews.md#i15-i20-r01) review pending |
| Integration boundary | Planned | No external side effects | Pending |

At review, record owner, evidence, failed checks and next action. Keep untested or blocked working targets visible. Record any proposed change in presentation level for explicit approval.

## Completed planning and foundation work


- Reviewed the [blueprint and detention memo](discovery.md) and recorded open questions.

- Adopted [design system v1](design-system.md) for new Django pages. Run the design and browser suites to check both themes.

- Prepared and tested the public reference pack. No data was activated.

## Existing Render service

- Requirement — Deploy main revisions immediately on push against the existing PostgreSQL database using one web instance.
- Acceptance — Run lightweight checks independently of deploys and retain full pull request and manual review coverage. Apply pending migrations before serving, preserve records on restart and block startup on migration failure.
- Tests — Verify the [trigger split](increment-reviews.md#fast-deployment) and run [release checks](render-setup.md#release-checks) at review. Compare Render Events with the pushed revision.

## Initial Render demo accounts

- Requirement — Initialize the independent demo from private startup settings without adding a public registration route.
- Acceptance — In demo only, one private setup password creates a missing first administrator with mandatory replacement. Preserve the two-password setup for empty databases. Never overwrite users, revive disabled administrators or promote a conflicting username.
- Tests — [Provisioning cases](../tests/test_demo_accounts.py) cover both setup paths, officer-only databases, collisions, disabled administrators, invalid configuration, non-demo environments, first-use replacement and restart safety. Check both logins on Render after private setup.

## I05a

[Encrypted demo provisioning](I05a.md) ready for local review. [Operator instructions](render-setup.md#one-time-encrypted-setup-i05a).

## Shared guidance

[Page help](design-system.md#page-help) applies to sign-in and every portal increment. Check route coverage, role-specific wording, keyboard operation and form preservation before review.

## Portal layout review

- Requirement — Replace wrapping primary links with one permission-aware navigation system and improve everyday use on small screens.
- Acceptance — Show the active section, keyboard-accessible mobile menu, current account, scope, help, sign-out and theme controls. No inaccessible links, invented totals or horizontal page scrolling.
- Tests — Compare admin and officer access, exercise keyboard dismissal, resizing, theme persistence and representative screens from 320 to 1440 CSS pixels. Run the account and browser suites.

## Shared pagination

- Requirement — Provide consistent navigation for growing portal lists.
- Acceptance — Display record ranges, bounded page sizes and numbered links. Preserve filters, other lists and the activity snapshot. Hide unnecessary controls and support narrow layouts, both themes and keyboard use.
- Tests — Exercise empty, single, middle, last and invalid requests, independent lists and snapshot continuity. Check the rendered controls with Chromium and axe.

## Shared application standards S01–S03

Requirement — Reuse portal interactions, list controls and display formats before I15. Document S04–S06 for later milestones.

| ID | Acceptance | Test |
| --- | --- | --- |
| S01 | Shared form feedback, field links, confirmations and pending state preserve user input and named actions. | Submit invalid fields, cancel and confirm changes, check keyboard focus and repeated clicks. |
| S02 | Search and allowlisted ordering respect access scope. Filters survive paging and reset cleanly. Lists remain readable on small screens. | Check search, invalid sort, empty state, page links, activity snapshot and responsive tables. |
| S03 | Local dates, exact amounts, status labels and safe error pages use common presentation. | Check decimal precision, date rollover, 403/404/500 and existing expired sessions. |

Run backend and browser regression checks in both themes. Owner review pending.

## Presentation refinement

Requirement — Use both institutional emblems on PDF papers, professional portal language and natural synthetic profiles without disrupting recorded evidence.

Acceptance — Five paper types use a shared A4 masthead, clear document and case references, page numbering and a visible non-official footer. Seed updates preserve custom edits and historical files. Named and previous logins reach the same user. Guidance distinguishes local reporting targets from statutory deadlines.

Tests — Render and inspect short and multi-page PDFs, check embedded emblems and footers, verify repeatable fresh and existing-directory refresh, exercise login compatibility and run portal regressions.

## I12 Indus directory

Requirement — Expose official Indus station and office references in Organization, separate from training activity.

Acceptance — Collectorate-wide users can search 25 published entries, identify two combined entries and find Custom House Multan and General Branch with source links. No unverified custody site or duplicate is introduced.

Tests — Stage twice, verify counts, scope, source links, search and unchanged operational units. Inspect mobile and desktop in both themes.

## I30 review reset and I67–I71 illustrations

Requirement — Owner approved replacing local i01 and the named Render development data once without backup. Use one private set of initial credentials, realistic synthetic records and non-interactive previews.

Acceptance — Seed named accounts with distinct access, linked officers, references, shifts, intake, evidence and reports. A failed reset preserves the previous state. A repeat startup preserves edits. Never target production. Each preview explains its limits without sending input or changing a case.

Tests — Exercise empty, populated, wrong target, failed and repeated runs. Check account passwords locally and inspect responsive previews. Verify GitHub and report Render status separately.

## I62–I64 · Collector and Control Room reporting

Requirement — Give Collector headquarters a day-to-day station comparison with one accessible station-and-shift report, value separation, useful time filters, navigation and low-activity cautions. Let users with an explicit Control Room view role switch to operational exceptions.

Acceptance — Collector dashboard reads submitted intake and reports only. Show pending drafts separately. Group duty dates by shift start, include late and unscheduled submissions, separate goods and conveyed vehicles and label missing estimates. Compare all submitted case counts to station returns. Filters in PKT cover yesterday, seven days, week, month, calendar quarter/year, July–June financial year and custom range. Station/category drill-down, linked case list, CSV and branded PDF share access scope. A schematic river flow heat view is labelled as non-geographic. Low counts are not labelled as success or avoidance.

Tests — Exercise permissions and redaction, boundary and fiscal dates, missing reports, confirmed zero, conflicts, drafts, repeated item and vehicle values, filtered comparison, restricted cases, exports, unsafe CSV values, interactive marker, pagination, desktop/mobile and both themes. Distinguish draft values and unscheduled cases. Keep later lifecycle reports under their existing increments.

I75 implements this Collector and Control Room reporting slice. [Owner review and local evidence](increment-reviews.md#i75-r01) and [28 December 2026 polish & fixes](increment-reviews.md#28-december-2026--accounts-directory-case-progress--control-room-map-fixes). Owner confirmation, local `make check` / Playwright verification after GitHub pull, and hosted verification remain open.
