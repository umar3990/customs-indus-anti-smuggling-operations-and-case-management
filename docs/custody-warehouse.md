# Custody and warehouse · I38–I44

Requirement: connect verified or seized case inventory to package labels, numbered seals, station dispatch, warehouse receipt, discrepancy follow-up, storage bay/rack tracking, and expiry inspection. See [increments.md](increments.md#6-custody-and-warehouse) and [document-formats.md](document-formats.md). General warehouse handover forms, seal numbering/reuse rules, storage conditions, discrepancy authority, and expiry thresholds remain provisional demonstration assumptions until local Indus Collectorate instructions are confirmed. An expiry inspection or alert never permits sale or disposal.

| Increment | Acceptance | Review case |
|---|---|---|
| I38 | Print QR, barcode and typed ID; resolve authorized lookup and deny unrelated stations | Look up a package by typed ID, download its PDF label, and confirm `403` for another station |
| I39 | Issue numbered seal, block conflicting active use, record inspection, removal and replacement | Issue `SL-1001`, reject duplicate `SL-1001`, inspect and replace with `SL-1002` |
| I40 | Dispatch 24 cartons with measurements, condition, seals and sender acknowledgement | Dispatch `24` cartons and verify a second dispatch cannot consume unavailable stock |
| I41 | Receive 23 cartons while preserving both accounts and holding the 1-carton difference | Receive `23` cartons with condition evidence; confirm `23` available and `1` disputed |
| I42 | Open HQ discrepancy alert, assign follow-up, review reinspection evidence and resolve | Reject custodian self-resolution (`403`), then assign and resolve as HQ while keeping `24` vs `23` intact |
| I43 | Record bay, rack, movement history, storage guidance and unit reconciliation | Record `Bay A / Rack 3` and verify reconciled `packaged`, `in_transit`, `available`, and `disputed` totals |
| I44 | Flag near-expiry packages, show storage guidance and assign inspection without permitting sale | Assign and complete an expiry inspection on a package due within 30 days |

### Verification record

Implemented the `custody` app (`Package`, `Seal`, `SealEvent`, `Dispatch`, `Receipt`, `Discrepancy`, `StorageMovement`, `ExpiryInspection`), QR/barcode PDF labels (`segno` + `python-barcode` + `branded_pdf`), and scoped views/templates. Backend tests in [test_custody.py](../tests/test_custody.py) and [test_page_help.py](../tests/test_page_help.py) cover I38–I44 end-to-end including the 24-vs-23 carton discrepancy and permission checks.

### Next review · Keep the selected case through each action

From a case, opening seizure, packaging or handover must retain the case reference and show its inventory lines, supporting documents and recorded events. Offer only records eligible for the action and visible to the user. Review with two cases at the same station. A user must be able to continue the first case without searching for it again, and the server must reject an item or document belonging to the second case. This follow-up awaits implementation and review.
