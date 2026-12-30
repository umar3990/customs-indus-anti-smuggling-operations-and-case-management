# Incremental development tracker

**I74a** · [Presentation snapshot](presentation-snapshot.md) is a rehearsal aid under I74. Local review pending.

**I01 and I02 confirmed. I03–I05 ready for review.** See [master plan v2](master-development-plan.md). I06–I11 and I12–I14 ready for review. I15–I20 authorized together and awaiting review. I21–I30 authorized together for intake and evidence. I31–I37 are implemented locally for review. See [verification and controlled outcomes](verification-outcomes.md). The existing generic starter is the prerequisite. IDs are stable. Never renumber them when work changes.

**I05a** · [Demo data provisioning](I05a.md) is a child of I05, ready for review. No change to parent counts.

## I00 — Requirements validation and readiness

**Open.** The owner selected I01 first. The wider readiness review remains pending and is tracked separately from the 74 delivery increments. No application code, data import or deployment is part of I00.

Compare the detailed blueprint requirements with the [scope index](traceability.md). Record missing checks as child IDs under the existing parent, preserving the 74 IDs. Prioritize global search (§26), evidence integrity and restore (§§9, 31), permission administration and unusual access (§4), configurable locks (§13), station profiles (§5), repeated transfers (§29), document layouts (§23) and notification coverage (§24). Identify unresolved official rules and the owner decisions needed. Module counts alone do not demonstrate full coverage.

**Exit evidence** — A gap register linking each finding to a blueprint section, parent ID, proposed acceptance check and disposition. Record unresolved items explicitly. Prepare the I01 requirements, criteria and test cases for review. Record the I00 decision separately in the [review log](increment-reviews.md).

## Order for each authorized increment

1. Review relevant blueprint clauses, dependencies and existing findings.
2. Verify applicable official material, currency and scope. Separate assumptions from verified requirements.
3. Write numbered requirements, for example I01-RQ01.
4. Write observable acceptance criteria, for example I01-AC01, linked to the requirements. Show them to the owner before editing and highlight any revision.
5. Write test cases, for example I01-TC01, linked to the criteria. Include role, preconditions, fictional input, action and expected result. Cover relevant success, failure and permission paths.
6. Design the technical and interface changes, then implement only the authorized scope.
7. Execute the tests, resolve failures, rerun affected checks and record actual outcomes. Report each criterion and its result to the owner.
8. Obtain owner review, update the tracker and handoff, then commit, push or deploy only as authorized.

## How to use this register

1. Select one ID or a named batch after explicit development approval. Check its linked dependencies. The default order is top to bottom. A dependency identifies required capability, not a requirement to perform every earlier workflow on the same case.
2. Before building, check the applicable official sources and record the rule, version, applicability or unresolved assumption using [master plan §3](master-development-plan.md). Use fictional examples, preserve access controls and keep the presentation classification.
3. Change only that row's status. Use **Planned → In progress → Ready for review → Confirmed**. Use **Blocked** with reason and next action, or **Reopened** with the failed check. If a task needs splitting, add child IDs such as I23a and I23b. Retain the parent and all its acceptance conditions.
4. Record the result in the [review log](increment-reviews.md). Link it in the final column. Include test evidence, revision, demo instructions, known gaps and the decision. A test pass, commit or deployment alone does not mean confirmation.
5. Only an explicit owner decision confirms an ID. A batch decision must list the covered IDs and exceptions. A rejected item remains open. Recheck affected downstream work after changes. Confirmation of a preview confirms its explanation only.
6. Update [current status](status.md) and the [area summary](tasks.md) after each review. Count unique confirmed parent IDs, with preview and future rows reported separately. Never equate a percentage of rows with elapsed time or production readiness.

**Shared checks for every working change.** Verify the intended result, a denied or invalid path, persistence after reload, historical attribution and relevant audit records. Apply the [engineering checks](development.md), both themes and appropriate desktop/tablet checks. Retest related scenarios. Record any checks that could not run. Do not silently cut or downgrade a requirement.

## Review checkpoints

Each checkpoint is a convenient end-to-end review, not a separate release or time estimate. Use the ID links to return to the same row after a session.

| Checkpoint | Increments | Review question |
|---|---|---|
| 1. Access and accountability | [I01](#I01)–[I05](#I05) | Can an authorized user enter, leave and see only permitted actions? |
| 2. Directory and reference data | [I06](#I06)–[I14](#I14) | Can a station team change without losing historical attribution? |
| 3. Shift visibility and guidance | [I15](#I15)–[I20](#I20) | Can HQ distinguish zero activity from missing reports? |
| 4. Case intake and evidence | [I21](#I21)–[I30](#I30) | Can both entry paths produce traceable cases? |
| 5. Verification and controlled outcomes | [I31](#I31)–[I37](#I37) | Can an officer verify, correct and progress a case without overwriting history? |
| 6. Custody and warehouse | [I38](#I38)–[I44](#I44) | Can HQ account for a one-carton discrepancy? |
| 7. Proceedings and orders | [I45](#I45)–[I51](#I51) | Can parallel proceedings and different item outcomes coexist? |
| 8. Auction and disposal | [I52](#I52)–[I61](#I61) | Can each unit of stock be traced to its final outcome? |
| 9. Management reporting and review | [I62](#I62)–[I66](#I66) | Do drill-downs and exports reconcile under the same permissions? |
| 10. Illustrated options and integration boundaries | [I67](#I67)–[I71](#I71) | Can the audience distinguish working features, previews and future integrations? |
| 11. Presentation readiness | [I72](#I72)–[I74](#I74) | Can the Collector walkthrough be reproduced with evidence and visible limitations? |

**Reading the table.** Blueprint numbers refer to the [original module list](../Assets/customs-indus-master-requirements-and-system-blueprint.md) in §27. T numbers refer to [master plan §9](master-development-plan.md). I67–I71 cover the explicitly illustrated and future capabilities. I72–I74 are readiness checks. All other rows are working targets.

## 1. Access and accountability

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I01"></a>I01 | Sign in and sign out | Starter | 1 | T13 | Open a protected page anonymously, sign in as a fictional user, sign out and retry the saved link. Only the signed-in request succeeds. | Confirmed | [I01 decision](increment-reviews.md#i01-confirmation) |
| <a id="I02"></a>I02 | Account and session controls | [I01](#I01) | 1 | T13 | Edit a profile, deactivate the account and confirm an existing session loses access. No public signup. | Confirmed | [I02 decision](increment-reviews.md#i02-confirmation) |
| <a id="I03"></a>I03 | Permission checks | [I01](#I01) | 2 | T13 | Give two users different grants. The unauthorized user sees neither the action nor a usable direct endpoint. | Ready for review | [Batch review](increment-reviews.md#i03-i05-r01) |
| <a id="I04"></a>I04 | Activity log | [I03](#I03) | 18 | T06, T13 | Record a successful change and denied attempt with actor and time. Ordinary users cannot rewrite the log. Exclude file contents and secrets. | Ready for review | [Batch review](increment-reviews.md#i03-i05-r01) |
| <a id="I05"></a>I05 | Shared workspace | [I02](#I02) [I03](#I03) | 1, 2 | T13 | Verify role navigation, office context, demo banner and saved light or dark theme on tablet and desktop. A technical admin receives no automatic approval power. | Ready for review | [Batch review](increment-reviews.md#i03-i05-r01) |

## 2. Directory and reference data

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I06"></a>I06 | Office tree | [I04](#I04) | 3 | T14 | Add HQ, region, sub-office and branch. Reject a cycle and retain deactivated history. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I07"></a>I07 | Station profiles | [I06](#I06) | 3 | T14 | Create, edit and deactivate DES and MES examples. Adding a fourth station needs no code change. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I08"></a>I08 | Facilities | [I06](#I06) | 20 | T07 | Register a warehouse and dry port. Deactivation preserves earlier records and prevents new assignments. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I09"></a>I09 | Minimal roster | [I07](#I07) | 4 | T01 | Create, edit and deactivate a fictional officer with ID and designation. Keep account linkage optional. No HR functions. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I10"></a>I10 | Roster import | [I09](#I09) | 4 | T01 | Preview a small staff file, report a missing office, correct it and reimport without duplicates. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I11"></a>I11 | Assignments and scope | [I08](#I08) [I09](#I09) [I10](#I10) | 2, 4, 21 | T01, T07, T13 | Assign an SI or MIS lead, station team, regional DC and custodian. Transfer one person and verify prior office access ends while history remains. | Ready for review | [Batch review](increment-reviews.md#i06-i11-r01) |
| <a id="I12"></a>I12 | Reference staging | [I06](#I06) | 3 | T14 | Dry-run the public pack twice. Preserve source version and unresolved DES/MES aliases. Create no active posts automatically. | Ready for review | [Batch review](increment-reviews.md#i12-i14-r01) |
| <a id="I13"></a>I13 | Reference approval | [I12](#I12) | 3 | T14 | Compare a changed source, approve a synthetic unit and roll back its revision. A missing feed cannot deactivate a unit. | Ready for review | [Batch review](increment-reviews.md#i12-i14-r01) |
| <a id="I14"></a>I14 | Editable lookup lists | [I12](#I12) | 3, 11 | T02 | Add goods categories, units and document types. Import a sample versioned tariff code with leading zeros. Reject an unknown source. | Ready for review | [Batch review](increment-reviews.md#i12-i14-r01) |

## 3. Shift visibility and guidance

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I15"></a>I15 | Shift calendar | [I07](#I07) [I11](#I11) | 3, 34 | T14 | Configure expected reporting stations and a cross-midnight shift. Test both sides of the local cutoff. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |
| <a id="I16"></a>I16 | Submit shift report | [I15](#I15) | 34 | T14 | Enter one activity report and one confirmed zero. Prevent duplicate submission and preserve a corrected version. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |
| <a id="I17"></a>I17 | HQ coverage | [I05](#I05) [I16](#I16) | 5, 6 | T14 | Show 2/3 submitted and one outstanding. Submit the missing report from a second session and refresh to 3/3. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |
| <a id="I18"></a>I18 | Rule and deadline register | [I15](#I15) | 32 | T10, T14 | Record source, trigger, time basis, exceptions, escalation and version. A missing approved duration displays an unverified deadline. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |
| <a id="I19"></a>I19 | Guided checklist | [I18](#I18) | 33 | T01, T10 | Show responsible role, required documents and next action. Clearly label a fictional instruction and surface missing guidance. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |
| <a id="I20"></a>I20 | Notification queue | [I17](#I17) [I18](#I18) | 32, 6 | T14 | Use a demo threshold to move an outstanding shift to overdue. Assign, acknowledge and resolve it with timestamps. | Ready for review | [Batch review](increment-reviews.md#i15-i20-r01) |

## 4. Case intake and evidence

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I21"></a>I21 | Case register | [I04](#I04) [I11](#I11) | 7 | T01, T05 | Create drafts at two stations with distinct internal IDs. Keep paper serials separate. Flag a repeated reference at the same station. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I22"></a>I22 | Protected attachments | [I21](#I21) | 13 | T01, T13 | Upload a sample PDF and image, reject invalid files and block retrieval by an unrelated account. Record access. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I23"></a>I23 | Paper detention entry | [I21](#I21) [I22](#I22) | 8, 12 | T01 | Attach a signed synthetic scan. Record occurrence, later MIS entry, officer and memo preparer separately. Require the scan on this path. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I24"></a>I24 | Case team and claimants | [I23](#I23) | 12 | T01, T02 | Link owner, claimant, beneficiary, supporting team and example witnesses. Changing a posting leaves historical participation intact. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I25"></a>I25 | Vehicle and transport | [I21](#I21) | 31 | T05, T12 | Record carrier, driver, transport staff and independently tracked vehicle. A vehicle decision does not alter its cargo. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I26"></a>I26 | Item inventory | [I14](#I14) [I21](#I21) | 11 | T02, T15 | Save multiple lines, category-specific attributes, quantities, units, weights, condition, quality and expiry. Reject invalid quantities. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I27"></a>I27 | Evidence history | [I22](#I22) [I26](#I26) | 13 | T03, T07 | Link photos, video, owner submissions and review results to an item. New versions preserve the original and integrity metadata. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I28"></a>I28 | Direct field entry | [I24](#I24) [I26](#I26) | 8 | T02 | Save and reopen an officer's tablet draft. Submit directly without inventing an MIS operator. Preserve a later signed copy. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I29"></a>I29 | Direct seizure | [I25](#I25) [I26](#I26) | 9 | T05 | Record a direct seizure with goods, participants and a vehicle. No preceding detention is generated. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |
| <a id="I30"></a>I30 | Reconcile shift totals | [I16](#I16) [I23](#I23) [I29](#I29) | 7, 34 | T01, T04, T14 | Compare entered and reported counts. A late paper entry appears in the correct event shift and retains entry time. Do not add overlapping totals. | Ready for review | [Batch review](increment-reviews.md#i21-i30-r01) |

## 5. Verification and controlled outcomes

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I31"></a>I31 | Printable forms | [I23](#I23) [I26](#I26) | 15 | T01, T02 | Create a watermarked memo and inventory from a reviewed sample layout. Keep previous PDF versions when data changes. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I32"></a>I32 | Officer verification | [I28](#I28) [I29](#I29) [I31](#I31) | 16, 18 | T01, T02 | The named officer verifies MIS entry or acknowledges personal entry under the [I32 demonstration rule](increment-reviews.md#i32--officer-acknowledgement). Reject operator impersonation. Preserve signed paper and lock submitted sensitive fields. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I33"></a>I33 | Correction request | [I32](#I32) | 17 | T06 | Block direct editing. Show old value, proposed value, reason, supporting attachment and designated reviewer. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I34"></a>I34 | Correction decision | [I33](#I33) | 17, 18 | T06 | Test rejection, stale and self-approval denial, then approve one field only. Retain both values, requester, reviewer and times. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I35"></a>I35 | Detention return | [I27](#I27) [I32](#I32) | 26 | T03 | Review owner documents, record authorization, return one line and upload its receipt. The remaining goods stay open. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I36"></a>I36 | Convert detention | [I32](#I32) | 8, 9 | T04 | Record notice and grounds against the existing case. Show two events under one case ID. No timer triggers seizure. | Local review | [Review cases](verification-outcomes.md) |
| <a id="I37"></a>I37 | Case history | [I34](#I34) [I35](#I35) [I36](#I36) | 7, 18 | T06, T15 | Open one timeline showing participants, evidence versions, corrections and item outcomes in order. Extend it with every subsequent action. | Local review | [Review cases](verification-outcomes.md) |

## 6. Custody and warehouse

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I38"></a>I38 | Package labels | [I26](#I26) [I31](#I31) | 11, 15 | T02, T07 | Print QR, barcode and typed ID. Each resolves to the same authorized package. Reject an unrelated station's lookup. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I39"></a>I39 | Seal register | [I38](#I38) | 14 | T07 | Issue a numbered seal to a person and package. Reject conflicting active use. Record inspection, removal and replacement history. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I40"></a>I40 | Dispatch | [I08](#I08) [I29](#I29) [I36](#I36) [I39](#I39) | 19 | T07 | Send 24 cartons with measurements, condition, seals, sender acknowledgement and destination. Two concurrent attempts cannot consume the same stock. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I41"></a>I41 | Warehouse receipt | [I40](#I40) | 19, 21 | T07 | Receive 23 cartons. Retain both acknowledgements, both counts and condition evidence. Keep one unresolved difference outside available stock. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I42"></a>I42 | Discrepancy review | [I20](#I20) [I41](#I41) | 6, 19, 32 | T07 | HQ opens the alert, assigns follow-up and reviews reinspection evidence. Authorized resolution preserves both initial accounts. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I43"></a>I43 | Storage and inventory | [I41](#I41) | 20, 21 | T07, T15 | Record bay, rack and movement history. Show category and sensitivity guidance. Reconcile available, in-transit and disputed quantities by unit. | Local review | [Review cases](custody-warehouse.md) |
| <a id="I44"></a>I44 | Expiry review | [I19](#I19) [I43](#I43) | 20, 32, 33 | T10 | Flag a sample near expiry, show storage guidance and assign inspection. An alert alone never permits sale. | Local review | [Review cases](custody-warehouse.md) |

## 7. Proceedings and orders

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I45"></a>I45 | INP investigation | [I27](#I27) [I29](#I29) [I36](#I36) | 22 | T08 | Assign a fictional investigator and link people, statements and evidence. Deny unrelated staff access to restricted material. | Planned | — |
| <a id="I46"></a>I46 | FIR history | [I45](#I45) | 23 | T08 | Link two FIRs to one Customs case. Track proceedings, documents and outcomes independently without replacing the seizure. | Planned | — |
| <a id="I47"></a>I47 | ASO referral | [I13](#I13) [I29](#I29) [I36](#I36) | 24 | T09 | Assemble a file, record dispatch and acknowledgement. Flag an uncertain jurisdiction mapping. No external login is created. | Planned | — |
| <a id="I48"></a>I48 | Proceeding history | [I45](#I45) [I47](#I47) | 24 | T09 | Record notice, response, repeated hearings and an external order. Preserve an earlier attachment and show parallel INP activity. | Planned | — |
| <a id="I49"></a>I49 | Appeals and stays | [I48](#I48) | 25 | T09 | Record both owner and departmental appeals. Apply and lift a documented hold on one line. Preserve unaffected items. | Planned | — |
| <a id="I50"></a>I50 | Mixed outcomes | [I43](#I43) [I49](#I49) | 26, 27 | T09, T15 | Allocate separate quantities to release and confiscation under an order. Reject allocations exceeding the balance. Seizure alone never implies confiscation. | Planned | — |
| <a id="I51"></a>I51 | Post-order release | [I35](#I35) [I50](#I50) | 26 | T03, T15 | Verify authority and payment reference where applicable. Record recipient and signed handover. Block a held line or repeat release. | Planned | — |

## 8. Auction and disposal

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I52"></a>I52 | Exceptional early disposal | [I44](#I44) [I49](#I49) | 28 | T10 | Record a separate request, applicable authority, notice and decision for expiring goods. Test denial and a simulated approved exception before final adjudication. | Planned | — |
| <a id="I53"></a>I53 | Eligibility review | [I50](#I50) [I52](#I52) | 28 | T09, T11 | Check order or exceptional authorization, notice status, appeal, hold and remaining quantity. Block missing evidence and preserve the review. | Planned | — |
| <a id="I54"></a>I54 | Auction lots | [I53](#I53) | 28 | T11 | Build lots with source quantities, schedule and printable sheets. Reject duplicate allocation and disallowed cross-case grouping. | Planned | — |
| <a id="I55"></a>I55 | Valuation | [I54](#I54) | 29 | T11 | Appraiser records basis, date and assessed amount. Preserve revisions separately from winning bid. | Planned | — |
| <a id="I56"></a>I56 | Bid and payment register | [I55](#I55) | 28 | T11 | Record competing fictional bids, result, purchaser and payment evidence. Custody stays open after sale. | Planned | — |
| <a id="I57"></a>I57 | Delivery authorization | [I56](#I56) | 28, 15 | T11 | Issue a numbered online authorization and printable copy tied to purchaser, lot and conditions. Show revocation immediately. | Planned | — |
| <a id="I58"></a>I58 | Verify and deliver | [I57](#I57) | 19, 28 | T11 | Compare paper with the online record. Reject wrong recipient, hold, revoked order and replay. Record actual quantities, condition and acknowledgement. | Planned | — |
| <a id="I59"></a>I59 | Destruction | [I50](#I50) | 30 | T12 | Record authorization, committee, supporting media, certificate and completion. Pending approval cannot close inventory. | Planned | — |
| <a id="I60"></a>I60 | Vehicle and other disposal | [I25](#I25) [I50](#I50) | 30, 31 | T12 | Test dismantling, government allotment and another authorized outcome separately. Each retains its order and handover evidence. | Planned | — |
| <a id="I61"></a>I61 | Reconcile and close | [I37](#I37) [I46](#I46) [I51](#I51) [I58](#I58) [I59](#I59) [I60](#I60) | 7, 30 | T15 | Reject closure with outstanding stock or obligations. Reconcile each quantity, close and retrieve the complete history. | Planned | — |

## 9. Management reporting and review

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I62"></a>I62 | Dynamic reports | [I30](#I30) [I61](#I61) | 34 | T14, T15 | Combine date, region, station, shift, branch, officer, case, goods, sensitivity, custodian, warehouse, FIR, adjudication, appeal, auction and disposal filters. Reconcile with source rows. | Planned | — |
| <a id="I63"></a>I63 | Exports | [I62](#I62) | 34, 15 | T13, T14 | Print and export PDF and spreadsheet with generation time and selected filters. Verify permissions match on-screen data. | Planned | — |
| <a id="I64"></a>I64 | Collector command view | [I17](#I17) [I42](#I42) [I62](#I62) | 5, 6 | T07, T14 | Compare stations and drill into exceptions, cases, inventory, outstanding duties and distinct estimated, assessed, bid and payment totals. | Planned | — |
| <a id="I65"></a>I65 | Guidance across workflows | [I19](#I19) [I20](#I20) [I64](#I64) | 32, 33 | T09, T10, T15 | Walk each stage with missing inputs, escalation, changed rules and completed tasks. Show the source version used at the time. | Planned | — |
| <a id="I66"></a>I66 | Access regression | [I63](#I63) [I64](#I64) | 2, 18 | T13 | Check restricted counts, search, URL, scan, download, reports, exports and revoked grants. Verify audit history without sensitive log content. | Planned | — |

## 10. Illustrated options and integration boundaries

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I67"></a>I67 | Preview · OCR | [I23](#I23) | 10 | T01 | Illustrate scan, suggested values, review and correction. A fixed example cannot certify or silently populate an official record. | Illustration for review | [Boundaries](increment-reviews.md#review-release) |
| <a id="I68"></a>I68 | Preview · acknowledgements | [I32](#I32) | 16, 37 | T02 | Illustrate drawn and personal-code paths separately. Explain future certified signing. Capture no actual signature or code. | Illustration for review | [Boundaries](increment-reviews.md#review-release) |
| <a id="I69"></a>I69 | Preview · control room | [I17](#I17) | 35, 36 | T14 | Label illustrative intelligence indicators and CCTV placeholders. Do not imply connected cameras or verified predictions. | Illustration for review | [Boundaries](increment-reviews.md#review-release) |
| <a id="I70"></a>I70 | Future · offline client | [I23](#I23) | 38 | T01 | Show working paper fallback separately from planned synchronization, duplicate review and conflict handling. | Illustration for review | [Boundaries](increment-reviews.md#review-release) |
| <a id="I71"></a>I71 | Future · external services | [I56](#I56) | 39 | T11, T15 | Explain departmental identity, data exchange, messaging, banking and online bidding boundaries. No request leaves the demo. | Illustration for review | [Boundaries](increment-reviews.md#review-release) |

## 11. Presentation readiness

| ID | Deliverable | Needs | Blueprint §27 | Scenario | Confirm by observing | Status | Evidence / decision |
|---|---|---|---|---|---|---|---|
| <a id="I72"></a>I72 | Rehearsal data | [I61](#I61) [I64](#I64) | 5, 7 | T14, T15 | Rebuild fictional scenarios in an isolated database. Verify deterministic IDs, coverage and totals without resetting shared data. | Planned | — |
| <a id="I73"></a>I73 | Environment checks | [I66](#I66) [I72](#I72) | 1, 13 | T01, T13 | Verify authenticated local and connected demo setups, restart persistence, attachment availability and offline laptop fallback. Mark unavailable targets blocked. | Planned | — |
| <a id="I74"></a>I74 | Collector rehearsal | [I65](#I65) [I67](#I67) [I68](#I68) [I69](#I69) [I70](#I70) [I71](#I71) [I73](#I73) | 6, 34 | T07, T14, T15 | Run all 15 acceptance scenarios, then the eight-minute walkthrough in both themes. Record device checks, gaps and actual timing. Obtain an explicit presentation decision. | Planned | — |
| <a id="I75"></a>I75 | Collector and control room reporting | [I17](#I17) [I30](#I30) [I62](#I62) [I63](#I63) [I64](#I64) | 5, 6, 34, 35, 36 | T07, T13, T14, T15 | Functional collector dashboard, separate operations view, filtered station-and-shift register and branded exports reconcile to visible case lines and reports. Geography is schematic until verified station coordinates are available. | Ready for owner review | [I75-R01](increment-reviews.md#i75-r01) |
