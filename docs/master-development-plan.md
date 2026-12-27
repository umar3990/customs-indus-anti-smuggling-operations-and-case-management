# Customs Indus master development plan

**Plan v2 · 26 December 2026 · Planning only**<br>
**Presentation target** Monday, 28 December 2026, Pakistan time<br>
**Audience** Collector and invited reviewers, Collectorate of Customs (Enforcement), Indus<br>
**Proposed by** Independent MIS initiative. No departmental sponsorship, operational authorization or production approval is assumed.

**Working breakdown** · [74 incremental steps](increments.md) · [Module and scenario index](traceability.md) · [Owner review log](increment-reviews.md). The increments subdivide this plan without changing scope or presentation levels.

## 1. Decision and scope

**Decision sought from the Collector.** Is the proposed improvement in visibility and accountability worth a supervised workflow review with nominated station, warehouse, investigation, ASO and headquarters representatives?

Lead with a question the system must answer. **When a station dispatches 24 cartons and the warehouse counts 23, who sees the difference, who follows up, and which record proves what happened?** Then follow the goods to an authorized outcome and the case to closure.

The [master requirements blueprint](../Assets/customs-indus-master-requirements-and-system-blueprint.md) remains the functional baseline. This plan governs presentation scope, sequencing and acceptance. It supersedes earlier schedule estimates and presentation classifications. All 39 modules in blueprint §27 remain traceable below. The [research inventory](development-plan.md) and [Collector acceptance guide](collector-acceptance.md) support this plan.

**No implementation is authorized by this document.** Separate owner instructions govern active increments. See [current status](status.md). Await explicit approval before changing application code, applying migrations, importing data, deploying or starting business development. The generic starter and design system exist. None of the following business capabilities is accepted as delivered.

### Presentation commitments

| Classification | What the audience may expect | Acceptance evidence |
|---|---|---|
| Working target | An authorized user performs the operation with fictional data. Changes persist and affect linked screens. | Repeatable positive and negative tests, recorded results and visible history |
| Illustrated preview | A labeled static screen, short diagram or predetermined example explains an advanced option. | The preview states what is simulated and cannot create a verification, signature, payment or official outcome |
| Future integration | A visible explanation identifies the external service, its prerequisites and intended use. | No live connection, real credential or implied completion |

**Schedule risk.** Monday is a presentation target, not a verified completion date. The complete working scope is unproven within the available interval. Maintain a readiness list with Planned, In progress, Tested, Blocked and Preview labels. If a working target is at risk, identify the gap and seek the project owner's decision. Never silently reclassify, omit or claim completion of a feature. The eight-minute presentation samples the scope. All other working paths must remain available for questions.

## 2. Presentation decisions that refine earlier drafts

- **People support operations.** Allow basic entry, import, correction, assignment, reassignment and deactivation. Record an internal ID, display name, designation, office or station, team duty, active dates and optional account link. Keep historical attribution. No payroll, attendance, leave, recruitment, appraisal of staff or HR suite.
- **Paper is the primary path.** Accept a synthetic signed detention or seizure memo as a photo or file, enter fields manually, retain the original and submit for officer verification. Direct tablet entry and printing also work. Keep the officer, memo preparer, operator, verifier and approver distinct.
- **Advanced methods remain visible.** OCR sample autofill, a drawn acknowledgement and a personal confirmation code are presentation previews. Preserve the full future workflows from §§8, 14 and 34. Working account-based verification and signed-paper storage remain mandatory. Do not collect a real signature or secret code in a preview.
- **Configurable organization.** A fictional SI or MIS officer can be designated station lead. Designation, duty, login and authorization are separate. Two fictional Sepoys or other officials may illustrate witnesses. Neither the count nor eligibility is a universal rule.
- **Independent demonstration.** Use fictional staff, identities, documents, seals, payments and cases. Never attribute fabricated performance to real stations. Mark every operational page and generated document “Independent demonstration — no official effect”. Keep sensitive source documents outside builds, Git, fixtures, screenshots, logs and uploads.

## 3. Official research and rule validation

Research each workflow before design and recheck before enabling it. Use the [source register](../reference/sources.csv), [workflow research](customs-workflows.md) and [document inventory](document-formats.md) as starting points. They are not a current consolidated legal opinion.

1. Find the applicable [Customs Act edition](https://www.fbr.gov.pk/Categ/Customs-Act/130), [Customs Rules reference edition](https://download1.fbr.gov.pk/Docs/202611111211658454CustomsRulesSRO450-2001.pdf), later amendments, [Customs SROs](https://www.fbr.gov.pk/ShowSROs?Department=Customs), CGOs, notifications and relevant official instructions. Compare them with available local orders and approved forms. Verify scope, legal authority, jurisdiction and operative dates. Never infer procedure from a form or recruitment notice alone.
2. Maintain a rule record with ID, workflow, source URL, issuing body, exact provision or annex, publication and effective dates, review date, applicability, exception, superseded version, reviewer, decision and linked tests. Retain the version applied to each action.
3. Distinguish **public reference**, **demo assumption**, **unresolved conflict** and **department-validated rule**. A public document alone does not establish a current local assignment. Conflicts require manual review. Record the gap and show a clearly fictional alternative when needed for the demonstration.
4. For every time rule capture the triggering event, time basis, calendar, duration, exclusions, pauses, extension authority, reminder, escalation, completion and evidence. Show “Deadline unverified” when no rule is confirmed. Label sample reminders as demonstration targets. Never infer seizure, confiscation, eligibility, release or disposal from a timer.
5. At each step show the next task, responsible role, prerequisites, documents, warnings, deadline status and source version. Retain previous decisions when a rule changes. Reassess open matters explicitly.

| Before building | Verify | Keep unresolved until confirmed |
|---|---|---|
| Directory and access | Organogram, station register, posting and delegation orders, sensitive access policy | Official hierarchy, station leads, delegated approvals and account scope |
| Detention and seizure | Current formats, register, notice, witnesses, acknowledgement and release instructions | Numbering, mandatory fields, service method, time limits and legal wording |
| Custody and storage | Handover forms, warehouse instructions, commodity-specific CGOs, evidence retention | Seal reuse, storage conditions, discrepancy authority and retention |
| INP, ASO and appeals | FIR links, forwarding formats, applicable SRO chain, proceedings and stay documents | Competent authority, routing date, appeal periods and effect of orders |
| Release and disposal | Orders, notice and payment evidence, valuation, auction, destruction and vehicle instructions | Eligibility, early disposal, signatories, committee composition and completion evidence |
| Management reports | Shift schedules, approved formats, authorized audiences | Definitions, cutoffs, escalation rules and publication rights |

Use blueprint §35 as the complete departmental validation checklist before any operational pilot. For example, the [November Indus notification](https://download1.fbr.gov.pk/SROs/2026111715113437575SRO2129.pdf) supplies candidate adjudication references. Do not turn those entries into active stations or regions. The [commodity-specific CGO](https://download1.fbr.gov.pk/Docs/202161811613225CGO6OF2021.pdf) supplies examples for covered goods only.

## 4. Module, screen and acceptance register

Numbers in the second column refer to blueprint §27. Each working target includes authorized create or update operations where applicable, retrieval, failure handling and audit evidence. Shared controls apply across rows.

| Area | §27 IDs | Screens and working targets | Acceptance example or preview boundary |
|---|---|---|---|
| M01 Access | 1, 2 | Sign-in, account and session management, profile, role grants, scoped navigation, restrictions | A cross-station URL, search, QR and export cannot reveal a restricted record |
| M02 Headquarters | 5, 6, 35, 36 | Collector overview, control room, station comparison, exception queues, value and quantity drill-down | Every count reconciles. Advanced intelligence and CCTV use illustrated previews. Live feeds remain future |
| M03 Directory | 3, 4 | HQ, regions, sub-offices, DES/MES, dry ports, branches, minimal team roster, assignments, shifts, categories, units and reference review | Reassign a lead without changing the historical case actor. Repeat imports create no duplicate rows |
| M04 Registration | 7, 8, 9, 10, 12, 31 | Case register, paper upload, direct tablet entry, detention, conversion, direct seizure, participants, claimant, vehicle and driver | Later MIS entry preserves original event time. OCR is an illustrated sample with suggested fields and a review step |
| M05 Goods and evidence | 11, 13, 14 | Multi-item inventory, packages, units, weight, quality, condition, photos, video, owner documents, original files, seal issue and use | Scan or type an ID to see authorized history. Original evidence survives a later version. Flag duplicate active seals |
| M06 Documents and acknowledgement | 15, 16, 37 | Draft PDF, inventory and labels, signed-paper receipt, account verification and approval decisions | Drawn and code-based acknowledgement are previews. Certified signing is a future integration |
| M07 Accountability | 17, 18 | Locked record, correction queue, comparison, reason, decision, case timeline, access and activity logs | Reject stale or self-approved changes. Approval applies only the proposed field and version |
| M08 Custody | 19, 20, 21 | Warehouse administration, dispatch, receiving, dual acknowledgement, discrepancy, reinspection, rack/bay, inventory, storage advice and expiry | Preserve both measurements and flag 24 versus 23. Repeated dispatch cannot consume the same stock |
| M09 Investigation | 22, 23 | INP worklist, assigned investigator, people, statements, several linked FIRs, criminal proceedings, files and outcomes | Investigation and case histories remain separate and linked |
| M10 Adjudication | 24, 25 | ASO file, referral, authority, notice, reply, hearing, order, owner and departmental appeals, stays and item-level holds | No external authority login. A hold blocks the affected item's disposal |
| M11 Release | 26, 27 | Early detention return, release after order, payment reference, partial outcomes, confiscation and signed handover | One item may be returned while another remains in custody |
| M12 Auction | 28, 29 | Eligibility review, early-disposal request, approvals, notice checks, lots, appraisal, schedule, bids, payment record, delivery order and verification | A sale does not close custody. Reject revoked, exhausted or duplicate authorizations |
| M13 Other disposal | 30 | Destruction authority and committee record, attachments, certificate, dismantling, allotment, reconciliation and closure | Close only after actual completion evidence and disposition of remaining inventory |
| M14 Reports | 34 | Shift, office, officer, case, category, warehouse, INP, ASO, auction, disposal and pending-work filters. PDF, spreadsheet and print | Same permission scope and totals on screen and in exported files |
| M15 Guidance | 32, 33 | In-app alerts, next steps, responsibility, checklist, document links, timeline, reminders and escalation | Missing approved guidance is visible. No invented legal deadline |
| Shared integration boundary | 38, 39 | Paper fallback and later digitization work. Show planned offline synchronization, departmental links, banking, live bids, external identity and messaging | No live external action. Clearly label any simulated input, exchange or result |

## 5. Operational roles and access

These are proposed demo grants. A title alone never confers permission. Evaluate action, current assignment, office or region, record sensitivity and any specific grant on every request.

| Persona | Permitted demonstration responsibility | Boundary |
|---|---|---|
| Collector | Network oversight, authorized configuration, exceptional decisions and reports | Sensitive access is explicit and logged |
| ADC, HQ DC and regional DC | Assigned supervision, corrections, delegated reviews and escalation | Regional DC sees assigned stations. No self-approval |
| Control room | Monitor reports, exceptions and follow-up | Cannot change seizures or authorize outcomes |
| Station lead | Coordinate team, shift and local review | Lead duty is configurable independently of MIS or SI title |
| MIS officer | Digitize signed paper, upload files, submit reports | Cannot impersonate the operational officer or verify on their behalf |
| SI, inspector and supporting officials | Field activity, assigned inspection, seizure, verification or investigation duties | Record witnesses and supporting participants separately. A witness need not have an account |
| Custodian | Receive, inspect, locate, reconcile and hand over assigned goods | Cannot overwrite dispatch or issue their own delivery order |
| INP and ASO | Assigned investigation or external proceeding records respectively | Separate sensitive files and responsibilities |
| Appraiser and auction officer | Valuation, authorized lots, bidding records and delivery instructions | Payment evidence, authority checks and physical handover remain separate |
| Technical administrator | Accounts, infrastructure and technical configuration | No operational authority by default |

## 6. Records and lifecycle

Use the agreed [Django and PostgreSQL architecture](decisions/0001-demo-architecture.md). Keep the design modular and centralized. This is a conceptual relationship map, not a database migration.

| Record family | Relationships and history |
|---|---|
| Organization | Unit hierarchy → station or facility → dated assignment. Person → optional account → scoped grants. Case participation preserves role at event time |
| Case | Case → many registration events, participants, vehicles, goods and documents. Keep case ID, paper serial and external proceeding references separate |
| Inventory | Goods line → packages → seal-use history, evidence, quantity movements, storage locations and handovers. Keep original units and measurements |
| Proceedings | Case → investigations and FIRs in parallel with referrals, notices, hearings, orders, appeals and holds. Orders link to affected items or quantities |
| Outcome | Item allocations → release, lots, destruction or other disposition → authorization → final receipt. Preserve lot source links |
| Assurance | Each important action → actor, time, location, scope, version, approval, audit entry and pending task. Original files and change history remain recoverable |

**State rules.** Track operational stage, legal or proceeding status, item outcome and physical custody independently. Never force every case down a single sequence.

- Detection → detention → authorized return or progression to seizure. Direct seizure starts separately. Preserve every earlier record.
- Seizure → package identification → transfer → receipt or discrepancy → storage. A disagreement creates an assigned follow-up. It cannot be resolved by rewriting dispatch.
- Investigation and adjudication may proceed in parallel, repeat or be inapplicable. A recorded decision can split outcomes across items and quantities.
- Check relevant authority, notice, payment, appeals and holds before each controlled action. Early disposal requires its own reviewed exception. Expiry alone never authorizes auction.
- Final handover or completion → reconcile balances → review outstanding obligations → close. A closed case remains searchable to authorized users.

## 7. Data, reporting and presentation design

**Seed plan.** Keep the [public candidate pack](development-plan.md) separate from synthetic fixtures. Start with two fictional regions, three reporting stations and two warehouses. Add a fourth station through the interface. Include a normal report, confirmed zero and missing report, a restricted case, paper and field entries, an open discrepancy, a hold, an expiring package, a completed lot and a mixed outcome. Make larger historical demo volumes repeatable and configurable. Never reset a shared or operational database as part of normal startup.

**Reference refresh.** Validate, preview differences, flag ambiguous aliases, approve, version and retain rollback history. A missing feed entry never deactivates a unit. Deny unreviewed sources, reject malformed rows and preserve the last accepted version. Retain the planned source monitoring and tariff import work in the [research inventory](development-plan.md).

| Dashboard measure | Definition and test |
|---|---|
| Shift coverage | Submitted expected station-shifts divided by expected station-shifts. Confirmed zero counts as submitted. Show missing, overdue and no expected reports distinctly |
| Activity | Count distinct case IDs separately from detention and seizure events. One conversion remains one case. Show occurrence and entry dates independently |
| Timeliness | Entry timestamp minus occurrence timestamp. Show missing or inconsistent times for review. Use the configured local time zone and overnight shift boundary |
| Custody | Group by item, unit, facility and location. Keep in-transit, observed, disputed and available quantities separate. Do not total unlike units |
| Financial figures | Separate estimated value, assessed value, winning bid and recorded payment. Label source, currency and period |
| Exceptions | Show assigned unresolved discrepancies, restricted actions, pending approvals, expiring items and overdue tasks. Each count opens the same permission-filtered list |

**Customs Indus identity across increments.** Follow the [Collectorate design conventions](design-system.md). Use the supplied FBR and Pakistan Customs emblems, concise officer-facing instructions and a compact mode switch. Keep palette editing in the design preview and technical diagnostics outside operational pages. Verify the independent-use notice, legibility and task flow on mobile and desktop in both modes.

Use [design system v1](design-system.md), shared light/dark controls, desktop and tablet layouts, readable status labels and keyboard navigation. Use one case workspace with tabs for summary, goods, people, evidence, custody, proceedings, outcomes and history. Provide search, typed ID fallback, drafts and printable outputs. Keep current role, station, filters, freshness and demonstration status visible.

## 8. Proposed build sequence after explicit approval

This order describes dependencies. It does not authorize a reduced release. Add authorization, audit, guidance, alerts, dashboards and automated tests as each action is introduced.

| Order | Work | Review evidence |
|---|---|---|
| 01–03 | Confirm domain relationships and configuration boundaries. Build protected navigation, accounts, directory, role scopes and reference staging | Demonstrate team reassignment, isolated station access, historical attribution and duplicate-free import |
| 04 | Build headquarters and station workspaces, shifts, reporting coverage and scoped filters | Submit the missing shift and reconcile 2/3 to 3/3 without treating a missing report as zero |
| 05–07 | Connect manual intake, signed scans, field entry, goods, people, vehicles, evidence, identifiers, PDFs, verification and corrections | Register both intake routes, reject unauthorized edits and trace an approved correction |
| 08 | Connect warehouse inventory, seals, receipt, discrepancy, storage, expiry review and handover | Demonstrate the 24/23 discrepancy across two accounts and test concurrent dispatch |
| 09–11 | Connect investigations, adjudication, appeals, release, confiscation, auction, destruction and vehicle outcomes | Open parallel records, block held items, reject duplicate delivery and reconcile closure |
| 12–13 | Complete dynamic reports, guidance, alert queues and labeled previews | Compare screen, PDF and spreadsheet totals. Verify previews have no operational side effects |
| 14–15 | Expand fictional fixtures, verify all paths, rehearse locally and on the connected demo host | Record test results, known gaps, fallback and presentation readiness |

## 9. Acceptance and Monday presentation

Run these scenarios as separate tests. Do not make the audience wait for one case to pass through every stage. Use clearly identified historical examples for later proceedings.

| Test | Scenario | Required proof |
|---|---|---|
| T01 | Signed paper entered later by MIS | Original file, distinct actors and both times |
| T02 | Officer enters from tablet | Saved inventory, printable memo, review and identifiers |
| T03 | Detention returned | Owner evidence, decision and signed receipt |
| T04 | Detention progresses to seizure | Linked records, one case count and both events |
| T05 | Direct seizure | No invented detention predecessor |
| T06 | DC correction | Denied direct edit, rejection, approval, old and new values, reason and actors |
| T07 | Dispatch 24, receive 23 | Both measurements, unresolved difference, assigned review and preserved resolution |
| T08 | Multiple FIRs | Separate investigations, linked files and scoped access |
| T09 | Adjudication and appeal | External authority reference, notice, response, hearing, order, appeal and effective hold |
| T10 | Expiring goods | Alert and exceptional review without automatic disposal |
| T11 | Auction and handover | Lot, valuation, payment reference, printout, online verification and single-use receipt |
| T12 | Destruction or vehicle disposition | Relevant approval, evidence and reconciled balance for each path |
| T13 | Restricted record | Denial across direct access, scan, file, list, export and aggregate views |
| T14 | Shift monitoring | Missing versus zero, late entry, authorized filters and matching reports |
| T15 | Complete case history | Item-level partial outcomes, attachments, audit and closure without lost history |

**Readiness review.** For every M01–M15 area and integration boundary, record the owner, evidence, actual status, failed test and next action. Run the [engineering checks](development.md), fresh setup, role-denial tests, concurrent updates, print and device checks. Verify local operation without internet. Confirm the [Render setup](render-setup.md) separately, including HTTPS, restricted demo access and attachment persistence. Keep a rehearsed local copy. Render account setup alone does not confirm a live deployment.

**Presentation.** Follow the [eight-minute walkthrough](collector-demo.md) and [acceptance guide](collector-acceptance.md). Show a station report, signed paper intake, a controlled correction, a receiving difference, a blocked release and a completed handover. Close on a reconciled headquarters report. State outstanding gaps before requesting feedback.

**After review.** Ask who owns each action, which document proves completion and how exceptions are resolved. Record corrections against source, workflow and acceptance test. A supervised pilot, production hosting, real identities and live government integration require separate decisions.

### Collector and control-room reporting

I75 adds a reviewable intake and shift view to the I62–I64 reporting plan. Keep a distinct access capability for Control Room and provide the Collector a view switch. Start with operational exceptions, station coverage, pending returns and drill-down. Use verified station coordinates before a geographic heat map. Until then show a schematic river corridor and label the metric as observed submissions. Never infer station effectiveness or checkpoint avoidance from a quiet period. Detailed requirements are in [Collector reporting](collector-reporting.md).
