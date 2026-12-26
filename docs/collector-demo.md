# Collector demonstration plan

Presentation companion to the [master development plan](master-development-plan.md). These are future tests. Use fictional records throughout.

## Presentation design

Use a light desktop workspace with navy navigation, restrained green actions, high-contrast text and labeled warning states. Keep a persistent demo banner and visible office, role and reporting period. Provide an English interface initially. Verify Urdu requirements before finalizing official print layouts.

- **Collector** opens an exceptions dashboard showing pending verifications, unresolved custody differences, held goods and outstanding actions. Every count opens the underlying authorized records with the same filters. Include station comparison and shift summaries. Keep counts of cases separate from quantities of goods.
- **Field officer and MIS** see assigned work, quick registration and saved drafts. Use touch-friendly steps for participants, goods, vehicle, photos and review. Keep the operating officer visible when MIS enters a paper memo.
- **Case view** keeps reference, origin, current custodian by item, pending action and responsible role visible. Provide tabs for timeline, inventory, evidence, custody, proceedings, approvals and documents.
- **Warehouse** compares dispatch and receipt side by side. Highlight quantity, condition and seal differences with text and color. Provide a typed ID fallback for every scan.

## Eight-minute walkthrough

Open with the [24-carton question](collector-acceptance.md) and return to it at the warehouse step. Use two signed-in sessions so the audience can see what changes at headquarters. Keep the approved correction unrelated to the quantity discrepancy.

| Minutes | Action | Proof visible to the Collector |
|---|---|---|
| 0–1 | Filter headquarters by region, station and shift | Open a count and reconcile the case list |
| 1–3 | Enter a fictional detention at Station A, attach synthetic evidence, verify and print a marked draft | Separate attribution, QR lookup and locked fields |
| 3–4 | Request and approve a correction through another account | Old value, reason, approver and time remain visible |
| 4–6 | Return one item and transfer a seized item to a warehouse with a receiving discrepancy | Separate outcomes, both measurements, assigned follow-up and updated dashboard |
| 6–7 | Open a clearly identified pre-seeded older case with an appeal hold and a separate eligible lot | A held item cannot be delivered. The authorized lot leaves custody only upon recorded handover |
| 7–8 | Return to headquarters, export the filtered report and test Station B access | Totals reconcile and a restricted reference cannot be opened by another station |

## Build and acceptance order

1. Identity, assignments, audit and repeatable synthetic data. Start with two regions, three stations and two warehouses. Add another location through configuration and run the same tests there.
2. Field and MIS registration, direct seizure, detention release, inventory, seals, evidence, QR/barcodes, PDF, signed-paper upload and officer verification. Show OCR, drawn acknowledgement and personal code confirmation as labeled previews. Verify locking, approval, rejection and preserved history.
3. Transfers, storage, discrepancy resolution and partial quantities. Race two transfers against one balance. Exactly one can consume the last available quantity.
4. Linked investigation, FIR, ASO referrals, orders, appeals, holds, valuation, auction, payment recording, release, destruction and final handover. Test each path with seeded cases. Keep external decisions explicitly recorded as simulated inputs.
5. Complete dashboards, in-app alerts, guidance, search, reports and exports. Test permission boundaries, duplicate submission, restart persistence, local reset, hosted access from two devices and a disconnected laptop rehearsal.

The short presentation samples the working system. Check all core paths separately. Use a labeled sample for OCR and keep manual entry available. Live CCTV, external signatures, government integrations, real payments and offline synchronization remain future capabilities.
