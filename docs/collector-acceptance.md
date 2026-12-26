# Collector review guide

The [master blueprint v1.0](../Assets/customs-indus-master-requirements-and-system-blueprint.md) governs the requirements. This guide translates the original operational intent into proposed demonstration tests. All counts, times, staff assignments and scenarios below are fictional. Nothing here confers authority or sets a statutory procedure.

## Demonstrate one discrepancy from both desks

Open two sessions, one as the Collector and the other as the receiving custodian. Ask the audience **“If the station sends 24 cartons and the warehouse counts 23, what will headquarters see?”**

| Step | Action | Expected evidence |
|---|---|---|
| 1 | On the station account, open DEMO-0042. Show the original signed paper scan, inventory, seal references and dispatch record. | The operator, operational officer and verifier are separately attributed. The sender recorded 24 cartons. |
| 2 | As custodian, enter 23, attach a fictional receipt photo and record seal condition. | Show both accounts side by side. The custodian cannot revise dispatch. Track each party's acknowledgement independently. |
| 3 | Refresh the Collector view under the same station and shift filters. | One new discrepancy appears, linked to one transfer. The difference is one carton. Show who must follow up, outstanding evidence and last refresh time. |
| 4 | Try to edit the original quantity to 23. | The locked value remains 24. A discrepancy is investigated separately from a transcription error. A correction needs a reason, proposed change and separate authorized review. |
| 5 | Demonstrate an approved correction to a mistyped vehicle reference. | Display the old and new references, requester, approver, reason and timestamps. The approval applies only to that field and version. The shortage remains visible. |
| 6 | Open the timeline and export the filtered exception list. | The receiver's observation never silently closes the balance. Only an authorized resolution records the disposition of the difference. Both original observations remain available. |

For this scenario reconcile **24 dispatched = 23 observed + 1 unresolved**. Do not treat the difference as proven loss, assign blame automatically, or count the unresolved carton as available warehouse stock. Use a separate completed lot to demonstrate final delivery.

## Questions the system must answer

| Collector's question | Acceptance test | Blueprint sections |
|---|---|---|
| What did each station accomplish this shift? | Show one station and all permitted stations. Filter by period, shift, category, officer and stage. Export the same authorized results. Display pending work and discrepancies beside activity counts. | 5, 6, 25 |
| Did headquarters learn about the case promptly? | Capture occurrence, paper preparation, digital entry and verification separately. Flag late entry using a configurable demo threshold. A station without a submitted shift report shows “Awaiting report” separately from a confirmed zero. | 7, 8, 24, 25 |
| Who actually performed the operation? | Compare direct tablet registration with later MIS entry. Link claimant, owner, beneficiary when known, officer, witnesses, supporting team, driver and vehicle by role. Verify the operator cannot acknowledge as another officer. | 8, 10, 14, 17 |
| Can I trust the memo? | Preserve the original scan. Test manual entry, paper receipt, officer verification and a versioned PDF. Show OCR review, drawn acknowledgement and personal code confirmation as separate previews. | 8, 9, 13, 14, 23 |
| Why did the goods leave detention? | Link owner documents to the reviewed items, record decision and return acknowledgement. Test detention release, progression to seizure and direct seizure independently. | 8, 9, 12, 20 |
| Can we trace an individual package? | Scan QR, barcode or enter its ID. Show seal issuance and use, weight, quantity, condition, media, transfer parties, building, bay and rack. An unauthorized scan reveals no case details. | 7, 9, 11, 15, 16, 26 |
| What must the officer do next? | At each handoff display the responsible role, missing documents, approved procedure version, next action, due date where verified, escalation and completion evidence. Flag missing guidance for review. | 24 |
| What needs special handling? | Display approved category-based storage guidance and expiry alerts. Urgency opens a review task. It cannot itself authorize early disposal. | 16, 21 |
| Can different proceedings continue together? | Link multiple FIRs and investigation records to the same case. Track ASO referral, notice, response, hearings, orders and appeals by either side. External adjudication has no internal login. | 17–19 |
| Who authorized the final outcome? | Demonstrate different outcomes by item or vehicle. Show order, payment where relevant, holds, release, confiscation, valuation, lot, auction, destruction, dismantling or allotment records as applicable. | 20–22 |
| Can a copied delivery letter be used twice? | Print a synthetic delivery order. Check the current online record, recipient, remaining quantity and holds at handover. Reject a revoked, exhausted or repeated request. Record the actual transfer and receipt. | 21, 23, 31 |
| Can insiders misuse access? | Test restricted evidence, QR links, document downloads, reports and exports across assigned and unassigned accounts. Log sensitive reads and attempted changes. Technical administration alone grants no disposal approval. | 4, 13, 26, 31 |

## Proposed reporting conventions for the demonstration

- Count distinct case IDs separately from events. A detention followed by seizure on the same case contributes one case, one detention event and one seizure event. A warehouse transfer creates no additional case.
- Show the selected time basis. For a paper operation at 15:55 entered at 16:10 across a 16:00 shift change, credit the operation to the first shift and entry to the second. Show the 15-minute delay. Do not double-count the case. Confirm local shift rules before adoption.
- Keep separate measures for reports received, confirmed zero activity, pending reports, unresolved discrepancies and overdue tasks. A dashboard cannot detect an unreported paper event directly. Show last update and reporting coverage.
- Apply authorization before computing counts, search suggestions and exports. Preserve the filters and generation time on printed reports.

## Decisions reserved for validation

Use a fictional Deputy Collector as the designated reviewer in the demo. Keep delegation and witness rules configurable. Treat electronic acknowledgements separately from statutory digital signatures. Record seal identifiers and inspection results without promising that a physical seal cannot be copied. Require reviewed instructions for storage, early disposal, payment, appeal effects, authority and notice periods. Never present a simulated order as real.

These checks supplement the [delivery plan](development-plan.md) and [presentation sequence](collector-demo.md). They are acceptance targets for future development.
