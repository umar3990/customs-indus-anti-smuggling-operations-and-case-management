# Case verification and controlled outcomes · I31–I37

Requirement: retain the original intake, its papers and the people responsible for each decision. Use blueprint sections on verification, corrections and line outcomes and the [format inventory](document-formats.md). The [FBR Act index](https://www.fbr.gov.pk/categ/customs-act-1969/130) lists the June 2026 consolidation. The current Indus delegation order, authorized form revisions and service instructions still require departmental confirmation. Role assignments below are demonstration assumptions. The [intake research record](I21-I30.md) distinguishes detention, seizure, communication of written grounds and later show-cause proceedings. Conversion here requires an explicit decision on the existing file. The system applies no automatic deadline or legal outcome.

| Increment | Acceptance | Review case |
|---|---|---|
| I31 | Reopen each PDF version | Generate a memo twice, download both copies and compare their version labels |
| I32 | Assigned officer independently verifies or returns a locked submission | Try the operator account, then the assigned officer; retain the returned record and signed paper |
| I33 | Request one named change with evidence and a reason | Compare current and proposed particulars |
| I34 | Regional DC decides once | Reject self-approval, replay and stale proposals; retain both values after approval |
| I35 | Return one detained line with documentary authority and signed receipt | Check another line stays open and duplicate return fails |
| I36 | Convert remaining detained goods with recorded notice and grounds | Keep the original detention reference, time and returned lines |
| I37 | Retrieve dated actions and actors on one file | Follow linked papers and decisions in chronological order |

### Verification record

The full project check passed lint, formatting, asset build, Django checks, migration drift and 89 backend tests before the final history detail link. PostgreSQL stopped during test database cleanup and was restored. Both additive migrations were applied to the populated local database. All ten case tests passed again on a fresh database after the history change, including the assertion that the timeline shows the approved value and returned inventory line.

The desktop correction screen passed browser checks. The mobile run exposed a field selector extending beyond 360 pixels. The form now uses the shared responsive form styling and passed the 360-pixel browser check on retry. Two account checks interrupted by the database outage passed on retry. Owner review, approved Indus formats and hosted verification remain open.

Final browser regression on a fresh database passed all 30 cases in one run. After repeat migration and a server restart, all four evidence downloads matched the saved hashes.

### Case progress review · I35–I36

Requirement — show the detention decision separately from verification and packaging.
Acceptance — verified detention identifies the outstanding seizure or return decision. Conversion identifies the seized balance and preserves returned-line counts. Direct seizure skips conversion. Packaging describes the intake handoff only.
Review cases — open a verified detention, return one of two lines and convert the remainder, then compare a verified direct seizure and a fully returned detention. Indus-specific authority remains subject to departmental confirmation.

### I32 · Officer-entered intake

Requirement — distinguish personal acknowledgement from independent verification.
Acceptance — the officer identity is session-bound for operational entry. MIS selects a station officer. Existing locked self-entered cases accept one explicit acknowledgement by their responsible officer. Both routes unlock a separate decision on detention.
Tests — submit another officer ID on intake, try the wrong reviewer, acknowledge a locked entry, replay it, and check register, tracker and conversion access. Retain the existing MIS verification tests. This is a demonstration workflow pending Indus delegation confirmation.

### Case tracker and attachment corrections

The custody screen already uses “Dispatch and warehouse receipt”. Use the same heading on the tracker. Section 169(1)–(3) addresses delivery into the care of an authorized customs officer and alternative places of deposit. The warehouse receipt records the handover on the project’s warehouse route. Local designations, forms and correction authority still require Collectorate confirmation. See the [FBR Customs Act, June 2026 consolidation](https://download1.fbr.gov.pk/Docs/20268241784853463Customs-Act-1969.pdf).

The opening step follows the registration type. The four-step meter covers registration through warehouse deposit. Count deposit as complete only when all remaining seized goods have matching warehouse receipts by inventory line and no outstanding discrepancy. Goods returned in full require no deposit.

After submission the tracker links eligible station staff, including the entering MIS officer, to the existing regional DC correction workflow. Restricted-case clearance still applies. For an incorrect attachment select the file in the request and describe the correction. Approval records an annotation on the evidence tab and retains the original bytes, request, decision and actors. Review cases cover an MIS request with DC approval, in-transit stock, partial and full receipts, and a disputed count.
