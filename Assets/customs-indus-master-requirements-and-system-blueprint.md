# CUSTOMS INDUS
# ANTI-SMUGGLING OPERATIONS & CASE MANAGEMENT SYSTEM
## MASTER REQUIREMENTS, SYSTEM BLUEPRINT & SOURCE OF TRUTH

| Document property | Value |
|---|---|
| System name | Customs Indus Anti-Smuggling Operations & Case Management System |
| Organization | Collectorate of Customs (Enforcement), Indus — Pakistan Customs, FBR |
| Document type | Master Requirements & System Blueprint |
| Document version | 1.0 |
| Status | Baseline — Master Source of Truth |
| System nature | Centralized operational enforcement and case management platform |
| Primary focus | Anti-smuggling operations, case management, evidence, custody, accountability and disposal |
| Initial implementation | Functional working system demonstrating operational workflows |
| Intended architecture | Expandable, production-oriented architecture |
| Audience | Customs Indus leadership, operational officers, MIS, investigation, ASO, warehouse, auction and technical stakeholders |

---

# 1. DOCUMENT PURPOSE

This document defines the complete baseline requirements, intended workflows, system modules, data responsibilities, security controls and technical direction for the Customs Indus Anti-Smuggling Operations & Case Management System.

It is the single source of truth for the system's intended functionality.

All future development decisions, modules, screens, database structures, APIs, workflows and enhancements should be aligned with this document.

No requirement should be removed, simplified or treated as unnecessary without explicitly reviewing its impact on the overall system.

## 1.1 System Vision

Build a centralized digital enforcement platform that connects Customs Indus Headquarters, regional offices, enforcement stations, investigation personnel, ASO, warehouses and auction operations.

The platform must maintain a continuous, traceable and accountable record of enforcement activities, beginning with detection and detention/seizure and continuing through investigation, custody, adjudication-related proceedings, appeal, release, confiscation, auction, destruction or other authorized disposal.

The system is intended to improve:

- Transparency across the entire enforcement network.
- Centralized information and data availability.
- Accountability of officers and personnel.
- Evidence protection and integrity.
- Chain-of-custody tracking.
- Prevention of unauthorized changes and manipulation.
- Monitoring of responsibilities and procedural actions.
- Timely information sharing between authorized stakeholders.
- Fast retrieval of cases, goods, evidence and documents.
- Headquarters-level visibility of station operations.
- Standardization of procedures and reduction of operational mistakes.
- Performance monitoring and reporting.

## 1.2 Core Principle

**Every case, every goods item, every document, every transfer, every approval and every important action must be traceable to an identifiable person, time, place and authorized process.**

The system must not simply store information. It must maintain the history and accountability of what happened to that information and the physical goods associated with it.

---

# 2. ORGANIZATIONAL AND OPERATIONAL CONTEXT

The system is specifically designed for the Collectorate of Customs (Enforcement), Indus.

The intended organizational structure includes:

- Headquarters and Collector.
- Additional Collectors.
- Deputy Collectors.
- Regional and sub-offices.
- Enforcement stations, including DES/MES locations.
- Field inspection and enforcement personnel.
- Investigation / INP functions.
- ASO functions.
- Warehouse facilities and custodians.
- Auction and disposal functions.
- MIS and Control Room.

The system must support centralized management of a geographically distributed enforcement network.

## 2.1 Configurable Organizational Structure

The organizational structure must be configurable rather than permanently hardcoded.

The system must support:

- Headquarters.
- Regional offices.
- Sub-offices.
- Enforcement stations.
- Warehouses.
- Investigation units.
- ASO and other functional branches.
- Auction facilities or units.
- Other authorized departmental offices.

Each organizational unit should have:

- Unique internal identifier.
- Name.
- Type.
- Parent organizational unit.
- Address/location.
- Responsible officer.
- Assigned employees/users.
- Operational status.
- Relevant access scope.

The official hierarchy, reporting relationships, station list and branch names must follow current departmental orders.

**Important:** The system must be architecturally ready for the Customs Indus organizational structure, but must not assume that every proposed functional module is already a formally notified departmental branch.

---

# 3. SYSTEM SCOPE AND DEVELOPMENT PRIORITIES

The complete system must be designed as an operational platform, even if the initial implementation is delivered incrementally.

A working proof of concept should demonstrate real workflows and connected records rather than unrelated static screens.

## 3.1 Primary Functional Focus

The main system focus is:

1. Enforcement station operations.
2. Detention and seizure registration.
3. Case management.
4. Goods and package inventory.
5. Officers, witnesses and involved persons.
6. Photographic and documentary evidence.
7. Seal identification and tracking.
8. Case history and audit trail.
9. Goods transfer and chain of custody.
10. Warehouse and custodian management.
11. Investigation and FIR tracking.
12. ASO and adjudication coordination.
13. Release, confiscation and disposal.
14. Auction and valuation.
15. Destruction and other authorized outcomes.
16. Headquarters Control Room.
17. Station and shift performance reporting.
18. Alerts, responsibilities and procedural guidance.
19. Role-based access and approval workflows.

## 3.2 Employee Management Scope

Employee management is required to support the operational system.

It is not intended to become a full Human Resource Management System.

Required functionality:

- Create and maintain employee records.
- Record name, designation, rank and official identifier.
- Assign an employee to Headquarters, an office, a station or a branch.
- Assign and deactivate system accounts.
- Assign system roles and permissions.
- Record current station/office assignment.
- Maintain historical posting and assignment records.
- Record employee participation in cases and operational activities.
- Prevent old case records from changing when an employee is transferred.

Not a primary development priority:

- Full payroll.
- Salary management.
- Pension.
- Recruitment.
- Leave management.
- Complete service-book management.
- Performance appraisal as an HR process.
- Full employee lifecycle administration.

These may be integrated later if officially required.

## 3.3 Implementation Classification

Every system capability should be classified into one of three implementation levels.

| Level | Meaning |
|---|---|
| Core operational | Functional in the initial working implementation |
| Configurable / optional | Multiple methods or workflows supported through configuration |
| Future-ready | Included in architecture and interface planning; may initially be a static or limited demonstration feature |

A future-ready feature must be visibly identified as such. It must not be represented as a fully functioning legal or operational process when it is only a prototype.

---

# 4. SYSTEM USERS, ROLES AND ACCESS CONTROL

## 4.1 User Authentication

Every person using the system must have an individually identifiable account.

Shared operational accounts should not be used.

The system must record:

- User ID.
- Employee association.
- Designation.
- Organizational assignment.
- Assigned role(s).
- Account status.
- Authentication history.
- Login and logout history where available.
- Last activity.
- Access restrictions.

## 4.2 Proposed Roles

| Role | Main responsibility |
|---|---|
| Collector / Super Administrator | Overall system oversight and authorized administration |
| Additional Collector | Supervisory access and assigned approvals |
| Deputy Collector | Regional oversight, review and designated approvals |
| Station In-charge | Station operations and supervision |
| Customs Inspection / Seizing Officer | Detention, seizure and evidence registration |
| Sub-Inspector | Field enforcement and operational participation |
| Sepoy | Assigned field participation and supporting operational records |
| MIS Officer | Digitization, data entry, reporting and system operations within assigned permissions |
| Investigation / INP Officer | Investigation, evidence and criminal proceeding records |
| ASO Officer | Adjudication-related case preparation and follow-up |
| Warehouse Custodian | Receipt, storage, custody and handover of goods |
| Auction Officer | Auction preparation and auction-related records |
| Appraiser / Valuation Officer | Goods valuation and lot appraisal |
| Control Room User | Centralized operational monitoring |
| System Administrator | Technical system configuration and maintenance |

The final designation names and authority levels must be configurable.

## 4.3 Role-Based Access Control

Permissions must be configurable independently of the role name.

Supported permission types:

- View.
- Create.
- Edit.
- Submit.
- Verify.
- Acknowledge.
- Approve.
- Reject.
- Transfer.
- Release.
- Download.
- Print.
- Export.
- Archive.
- Manage.

Access must be configurable at multiple levels:

- Module.
- Record.
- Action.
- Organizational scope.
- Station.
- Region.
- Branch.
- Case sensitivity.
- Specific approval authority.

For example, a station officer may access cases originating from their assigned station but must not automatically access restricted narcotics or high-value cases from every other station.

## 4.4 Administrative Control

Collector and other authorized senior users must have the ability to configure:

- Roles.
- Permissions.
- Organizational assignments.
- User access.
- Approval authorities.
- Restricted case categories.
- Data visibility.
- Workflow configuration.
- System-level settings.

Technical administration must remain distinct from operational/legal approval authority.

A technical administrator must not automatically receive permission to approve releases, alter seizure records or authorize disposal.

## 4.5 Sensitive Information Restrictions

Special restrictions must be available for:

- Narcotics.
- Contraband.
- Non-customs-paid goods.
- High-value cases.
- Currency.
- Gold and precious metals.
- Intelligence-sensitive cases.
- Cases involving departmental personnel.
- Cases involving restricted investigation information.

The system must maintain access history for sensitive records.

Where practical, it should alert authorized administrators to unusual access, bulk downloads, repeated denied access or privileged operations.

---

# 5. HEADQUARTERS AND CENTRAL CONTROL ROOM

## 5.1 Headquarters Dashboard

Headquarters must have a centralized view of the entire enforcement network.

The dashboard should provide:

- Total active stations.
- Regional offices.
- Station-wise activity.
- New cases.
- Detentions.
- Seizures.
- Direct seizures.
- Detention-to-seizure progress.
- Released goods.
- Warehouse deposits.
- Goods in custody.
- Investigation progress.
- FIR status.
- ASO/adjudication-related pending matters.
- Orders and appeals.
- Stay orders.
- Goods pending release.
- Goods pending auction.
- Goods pending destruction.
- Disposal history.
- Overdue actions.
- Missing documents.
- Custody discrepancies.
- Approval requests.
- Security alerts.

## 5.2 Control Room

The Control Room should provide a centralized operational monitoring interface.

It must allow authorized personnel to:

- Monitor station-wise case activity.
- See newly registered cases.
- Track pending operational actions.
- View case progress.
- Identify delayed registrations.
- Monitor warehouse transfers.
- View critical alerts.
- Track sensitive cases within their permitted scope.
- Generate reports.
- Escalate issues to authorized supervisors.

Live CCTV or video-feed integration may be included as a future-ready feature. Public reporting confirms selected station feeds to the Multan Control Room; the system must not assume that every station already has an integrated live feed.

## 5.3 Station Overview

Headquarters should be able to open a station profile and see:

- Station details.
- Assigned personnel.
- Station in-charge.
- Current shift.
- Cases registered.
- Cases by category.
- Cases by status.
- Goods detained/seized.
- Cases pending submission.
- Cases pending approval.
- Warehouse transfers.
- Investigation progress.
- Performance over selected periods.
- Outstanding actions.
- Historical performance.

---

# 6. STATION, OFFICE AND EMPLOYEE MANAGEMENT

## 6.1 Station Management

CRUD functionality:

- Create.
- View.
- Update.
- Deactivate.

Station information:

- Station ID.
- Name.
- Station type.
- Region.
- Parent office.
- Address/location.
- Station in-charge.
- Operational status.
- Contact information.
- Assigned personnel.

Deactivated stations must remain available in historical records.

## 6.2 Office and Branch Management

The system should support Headquarters, regional offices, sub-offices and functional branches.

Each office can have assigned users and defined access scopes.

## 6.3 Employee Assignment

Employees should be assignable to:

- Headquarters.
- Regional office.
- Sub-office.
- Enforcement station.
- Investigation.
- ASO.
- Warehouse.
- Auction.
- Other authorized units.

Posting changes must create new historical records instead of overwriting previous assignments.

---

# 7. CORE ENFORCEMENT CASE MANAGEMENT

## 7.1 Case as the Central System Record

The case is the central record connecting all operational and legal activities.

A case must remain traceable through every subsequent stage.

The case should have:

- Unique case reference.
- Originating station.
- Region.
- Detection date/time.
- Registration date/time.
- Detection location.
- Case category.
- Current operational status.
- Current legal/proceeding status.
- Goods records.
- Persons involved.
- Officer assignments.
- Documents.
- Evidence.
- Seals.
- Vehicle/transport information.
- Custody records.
- Investigation records.
- FIR references.
- ASO/adjudication references.
- Appeals.
- Release/disposal records.
- Complete activity history.

## 7.2 Unique Identification

The system should generate:

- Case number.
- Case QR code.
- Goods/item ID.
- Package ID.
- Barcode, where required.
- Human-readable identification numbers.

The identification structure must avoid collisions across stations and years.

A proposed human-readable reference format may include organizational and year information, but the final numbering convention must be approved by Customs Indus.

## 7.3 Case Categories

The system must support configurable categories, including:

- Detention.
- Seizure.
- Direct seizure.
- Narcotics.
- Contraband.
- Non-customs-paid goods.
- Vehicles.
- Currency.
- Precious metals.
- General goods.
- Other departmental categories.

The same case may involve multiple goods categories.

## 7.4 Case Status and History

The system must maintain a chronological case history.

Potential stages:

1. Detected.
2. Detention registered.
3. Record submitted.
4. Officer verification pending.
5. Verified.
6. Under examination.
7. Awaiting documents.
8. Released during detention.
9. Converted/progressed to seizure.
10. Direct seizure registered.
11. Investigation.
12. Warehouse transfer pending.
13. Deposited in warehouse.
14. ASO preparation.
15. Referred for adjudication.
16. Show-cause notice.
17. Owner response.
18. Hearing/proceedings.
19. Adjudication order.
20. Appeal or stay.
21. Release.
22. Confiscation.
23. Auction.
24. Destruction.
25. Other authorized disposal.
26. Closed.

These are system-level workflow states, not a statement that every case must pass through every stage.

The system must support alternative and parallel stages.

---

# 8. DETENTION AND SEIZURE REGISTRATION

## 8.1 Registration Methods

The system must support multiple ways to register the same operational event.

### Method A — Direct Field Registration

An authorized Customs officer logs in using a tablet or other device.

The officer can:

- Open a new case.
- Enter detention/seizure details.
- Add goods.
- Add involved persons.
- Record witnesses.
- Upload documents.
- Capture photographs and videos.
- Generate a PDF.
- Submit for verification or acknowledgement.

### Method B — Paper-Based Registration and Later MIS Entry

Where the officer cannot access the system:

1. Existing paper departmental forms are completed.
2. Required signatures are obtained physically.
3. Original papers are retained according to departmental procedure.
4. MIS Officer uploads scanned documents.
5. MIS Officer enters or digitizes the information.
6. The system identifies the MIS Officer as data-entry operator.
7. The actual operational officer remains identified separately.
8. The record is submitted for the required officer verification.

### Method C — OCR-Assisted Registration

1. Upload scanned detention/seizure memo.
2. Run OCR.
3. Extract available text and fields.
4. Populate the corresponding form.
5. Display extracted values for review.
6. Allow authorized correction.
7. Preserve the original scanned document.
8. Record who reviewed and confirmed the extracted information.

OCR must not automatically certify the correctness of a document.

## 8.2 Required Record Attribution

The system must distinguish:

- Officer who conducted the operation.
- Officer who prepared the paper memo.
- User who entered the data.
- Officer who verified/acknowledged the digital record.
- Officer who approved a subsequent action.

If an MIS Officer registers a case, the system must never show the MIS Officer as the seizing officer merely because they entered the data.

## 8.3 Detention and Seizure Distinction

The system must support:

- Temporary detention.
- Detention followed by release.
- Detention followed by seizure.
- Direct seizure without prior detention.
- Multiple related records where legally required.

A detention is not automatically a seizure.

A seizure is not automatically a final confiscation.

The legal status must be maintained separately from the operational status.

## 8.4 Paper and Digital Forms

The system should generate printable PDFs using approved departmental formats.

Examples:

- Detention memo.
- Seizure memo.
- Goods inventory.
- Witness details.
- Owner acknowledgement.
- Officer acknowledgement.
- Supporting evidence list.
- Release/return handover form.

Existing official paper formats should be used as the source for digital templates.

---

# 9. GOODS, INVENTORY AND EVIDENCE

## 9.1 Goods Records

One case may have multiple goods items and packages.

Goods fields should include:

- Goods category.
- Goods description.
- Brand/identifying details.
- Quantity.
- Unit.
- Weight.
- Dimensions.
- Quality.
- Physical condition.
- Number of packages.
- Packaging type.
- Value, where available.
- Expiry date, where relevant.
- Serial number.
- Registration number.
- Vehicle engine/chassis number.
- Identifying marks.
- Other category-specific attributes.

The form must adapt to the goods category.

## 9.2 Package-Level Identification

Where goods are packed or stored in separate packages, each package should have its own identifier.

Package information:

- Package ID.
- Case ID.
- Goods item ID.
- Description.
- Quantity.
- Weight.
- Packaging.
- Condition.
- Seal references.
- QR/barcode.
- Storage location.
- Current custody status.

## 9.3 Evidence Management

The system must support:

- Photographs.
- Videos.
- Scanned documents.
- Inspection records.
- Weight/measurement records.
- Packaging evidence.
- Seal photographs.
- Vehicle evidence.
- Statements.
- Supporting files.

Evidence should be linked to the case and, where appropriate, to a particular goods item or package.

Each evidence record should include:

- Evidence ID.
- Case reference.
- Goods/package reference.
- Evidence category.
- Description.
- Original file.
- Uploading user.
- Upload date/time.
- Source/creator information where available.
- Verification details.
- Access history.

## 9.4 Evidence Integrity

The system should preserve original evidence.

Technical controls should include:

- Original file preservation.
- File hashing.
- Secure storage.
- Restricted replacement/deletion.
- Version history.
- Upload timestamps.
- User attribution.
- Access/download history.
- Backup and integrity checks.

File hashes help detect modification of stored files but do not independently prove the authenticity of the original evidence.

## 9.5 Owner-Provided Documents

Documents submitted by the owner/claimant must be uploaded and linked to the relevant case.

Examples:

- Ownership documents.
- Import documentation.
- Duty/payment evidence.
- Transport documentation.
- Other legal supporting documents.

The system must retain:

- Upload date.
- Submitting person.
- Document type.
- Relevant goods/case.
- Verification result.
- Reviewing officer.
- Remarks.
- Subsequent decision/reference.

---

# 10. OFFICERS, WITNESSES AND INVOLVED PERSONS

A case must support multiple participants.

## 10.1 Primary Participants

- Seizing/Customs Inspection Officer.
- Participating Customs Officers.
- Two Sepoys or other designated witnesses where required.
- Owner/claimant.
- Driver.
- Transport staff.
- Transport owner.
- Other involved persons.

## 10.2 Participant Roles

Each person must have a defined relationship to the case.

The system must distinguish:

- Operational officer.
- Witness.
- Owner/claimant.
- Driver.
- Transport representative.
- Data-entry user.
- Verifying officer.
- Custodian.
- Approving officer.
- Investigation officer.
- Departmental representative.

The number and legal status of witnesses must follow the relevant procedure; the software must not impose an unverified legal rule.

---

# 11. PHYSICAL SEALS AND TAMPER-EVIDENT IDENTIFICATION

## 11.1 Seal Register

The system must maintain a centralized seal register.

Seal information:

- Unique seal ID.
- Physical serial number.
- Seal type.
- Seal category.
- Source/manufacturer, if recorded.
- Batch number.
- Issue date.
- Issuing officer.
- Assigned person.
- Current status.
- Case association.
- Goods/package association.
- Application date/time.
- Person who applied it.
- Witness/verification details.
- Removal date/time.
- Removal reason.
- Replacement seal reference.

## 11.2 Seal Usage History

The system must record:

- Which seal was used.
- Which goods/package it secured.
- Who issued it.
- Who applied it.
- When it was applied.
- Whether it was intact during transfer.
- Who inspected it.
- When it was removed or replaced.
- Why it was removed/replaced.

The same seal should not be assigned to multiple active uses unless the seal's approved reuse rules explicitly permit it.

## 11.3 Physical Security

The software register cannot make a physical seal impossible to replicate.

Physical tamper-evident seals must be sourced and controlled through approved departmental procurement and security procedures.

The software provides identification, issuance, association and traceability.

---

# 12. DETENTION RELEASE AND RETURN OF GOODS

A detention may result in release where the competent officer determines that the relevant requirements are met.

The system must support:

1. Detention registration.
2. Owner/claimant document submission.
3. Document upload.
4. Examination/verification.
5. Decision and authority record.
6. Release/return form.
7. Goods condition record.
8. Quantity and weight confirmation.
9. Recipient details.
10. Physical handover.
11. Owner/recipient acknowledgement.
12. Case status update.

The system must retain the complete detention history after release.

The original record must not be deleted.

The system must distinguish between goods released during detention and goods released later under an adjudication or other authorized order.

---

# 13. CASE CHANGE CONTROL AND AUDIT ACCOUNTABILITY

## 13.1 Record Locking

After submission and the relevant verification stage, sensitive fields should be locked.

Potential locked fields:

- Detection date/time.
- Detention date/time.
- Location.
- Seizing officer.
- Witnesses.
- Goods description.
- Quantity.
- Weight.
- Packages.
- Owner information.
- Vehicle details.
- Seal IDs.
- Evidence references.
- Original documents.

The locking stage and field list must be configurable.

## 13.2 Change Request Workflow

If a correction is required:

1. User opens a change request.
2. User identifies the field.
3. Original value is displayed.
4. Proposed value is entered.
5. Reason is mandatory.
6. Supporting document may be attached.
7. Request is routed to the authorized Deputy Collector or other designated authority.
8. Approver reviews the request.
9. Approver approves or rejects.
10. Approved changes are applied through the controlled process.
11. Full history remains available.

## 13.3 Mandatory Change History

Record:

- Case reference.
- Field changed.
- Old value.
- New value.
- Reason.
- Requested by.
- Requested date/time.
- Approved/rejected by.
- Decision date/time.
- Execution user.
- Supporting document.
- Approval reference.

No approval should erase the original information.

## 13.4 Audit Events

The system must record significant actions, including:

- Record creation.
- Submission.
- Verification.
- Approval.
- Rejection.
- Changes.
- Uploads.
- Downloads.
- Printing.
- Evidence access.
- Custody transfers.
- Goods receipt.
- Release.
- Auction.
- Destruction.
- User changes.
- Permission changes.
- Sensitive access.
- Failed access attempts.
- Administrative operations.

Audit events must be append-only for ordinary application users and protected against silent alteration.

---

# 14. DIGITAL ACKNOWLEDGEMENT AND SIGNATURE OPTIONS

The system should support multiple acknowledgement methods.

## Method A — Drawn Signature

The authorized person can draw a signature using:

- Tablet screen.
- Touch-enabled device.
- Mouse or suitable input device.

The signature should be associated with the relevant document and authenticated user/session.

## Method B — User-Generated Secret Code

An authenticated officer may configure a personal confirmation code within their profile.

The system should:

1. Allow the user to create the code.
2. Securely store a protected representation of the code, not plaintext.
3. Require re-authentication or appropriate verification when configuring/resetting it.
4. Request the code for designated confirmation actions.
5. Verify the code server-side.
6. Record the user, action, document and timestamp.
7. Record successful or failed verification attempts.
8. Never display the stored secret in the user profile.

A user must not be able to use another officer's code.

The secret code should be revocable/resettable through a controlled process.

## Method C — Future Digital Signature Integration

The architecture should allow later integration with an approved digital signature or departmental identity service.

**Legal qualification:** A drawn signature or application-generated code is an electronic acknowledgement mechanism. Its legal validity as a statutory digital signature must be confirmed separately.

---

# 15. GOODS TRANSFER AND CHAIN OF CUSTODY

## 15.1 Chain-of-Custody Requirement

The system must preserve the complete movement history of every detained or seized goods item.

It should identify:

- Who had custody.
- Who transferred custody.
- Who received custody.
- When the transfer happened.
- Where it happened.
- What was transferred.
- Quantity and weight.
- Physical condition.
- Packaging.
- Seal condition.
- Supporting documents.
- Acknowledgements.
- Discrepancies.

## 15.2 Transfer Workflow

1. Sending officer creates a transfer record.
2. Case and goods are identified.
3. Quantity and weight are entered.
4. Condition and seal details are recorded.
5. Transfer location is recorded.
6. Goods are physically handed over.
7. Receiving party inspects goods.
8. Receiving party records actual quantity and weight.
9. Receiving party records condition and seal status.
10. Both parties acknowledge the transfer.
11. Discrepancies are recorded.
12. System creates a permanent custody event.

The receiving party must not be able to silently overwrite the sending party's record.

## 15.3 Discrepancy Management

If quantity, weight, condition, packaging or seal status differs:

- Create a discrepancy record.
- Identify the reporting person.
- Record both sides' statements.
- Attach photographs/documents.
- Notify the relevant authority.
- Maintain the discrepancy until resolved or formally acknowledged.

---

# 16. WAREHOUSE MANAGEMENT

## 16.1 Warehouse CRUD

The system must support:

- Create warehouse.
- View warehouse.
- Update warehouse.
- Deactivate warehouse.
- Assign custodian.
- Record address.
- Define warehouse type.
- Record facilities.
- Record capacity.
- Define storage sections.
- Define permitted goods categories.
- View current inventory.
- View case associations.
- View historical custody records.

## 16.2 Warehouse Custodian Role

Custodian responsibilities:

- View assigned incoming goods.
- Verify case and goods IDs.
- Scan QR/barcodes.
- Inspect goods.
- Record quantity and weight.
- Record condition.
- Verify seals.
- Capture photographs.
- Record discrepancies.
- Accept custody.
- Assign storage location.
- Record internal movement.
- Record release/auction/destruction handover.

The custodian cannot rewrite the original seizure information.

## 16.3 Storage Location Management

The system should support:

- Warehouse.
- Building.
- Room.
- Section.
- Bay.
- Rack.
- Shelf.
- Parking area.
- Container.
- Other configurable storage locations.

Every goods record should identify its current storage location.

Historical location changes must remain available.

## 16.4 Category-Based Storage Recommendations

The system should provide configurable storage recommendations.

| Goods category | Storage consideration |
|---|---|
| Vehicles | Secure parking or covered shed |
| Narcotics / controlled goods | Restricted and legally approved secure storage |
| Currency | Restricted high-security storage |
| Gold / precious metals | High-security storage |
| Perishable food | Suitable temperature/condition-controlled storage |
| Medicines | Appropriate storage and expiry monitoring |
| General goods | Case-wise identified racks/bays |
| Hazardous goods | Approved specialized handling and storage |

Actual storage instructions must follow approved departmental and technical requirements.

## 16.5 Perishable and Expiring Goods

Store:

- Expiry date.
- Shelf life.
- Storage conditions.
- Physical condition.
- Inspection date.
- Deterioration risk.
- Responsible custodian.
- Recommended action.
- Approval status.
- Notice details.

Generate advance alerts.

Where legally authorized, support a separate early auction or other handling workflow before final adjudication.

This must be a controlled workflow requiring the applicable legal basis, competent authority approval and required notices.

---

# 17. TRANSPORT AND VEHICLE MANAGEMENT

The system must track vehicles and transport personnel independently from the goods.

Vehicle information:

- Registration number.
- Vehicle type.
- Make/model.
- Engine number.
- Chassis number.
- Owner.
- Driver.
- Transport staff.
- Transport company.
- Case association.
- Goods carried.
- Condition.
- Detention/seizure status.
- Storage location.
- Legal status.
- Release/disposal history.

A case may involve:

- Goods only.
- Goods and vehicle.
- Goods and transport personnel.
- Goods, vehicle and separate criminal proceedings.

The system must support linked proceedings involving vehicle owners, drivers or transport operators without confusing them with the goods record.

---

# 18. INVESTIGATION / INP MODULE

The investigation module must maintain the human investigation and criminal-proceeding side of relevant enforcement cases.

## 18.1 Investigation Management

Features:

- Assign investigation officer.
- Record investigation start.
- Record persons involved.
- Maintain statements.
- Upload evidence.
- Upload documents.
- Add investigation notes.
- Record notices and correspondence.
- Maintain investigation history.
- Generate investigation reports.
- Track criminal proceedings.
- Track prosecution status.
- Record court orders.
- Record closure or other outcomes.

## 18.2 FIR Management

FIR records must be linked to the Customs case.

FIR fields:

- FIR number.
- Registration date.
- Police station or relevant authority.
- Persons involved.
- Legal provisions recorded.
- Investigating officer.
- FIR document.
- Supporting evidence.
- Court reference.
- Proceedings history.
- Current status.
- Final outcome.

One Customs case may be linked to multiple FIRs or proceedings.

FIR is a separate legal record, not a substitute for the Customs seizure record.

## 18.3 Investigation Access

Investigation users should have access to relevant case evidence according to their assigned permissions.

Sensitive investigation information should be restricted from unrelated operational users.

---

# 19. ASO AND ADJUDICATION COORDINATION

## 19.1 Purpose

The ASO functional module will help Customs personnel prepare and track cases referred to adjudication.

The external adjudication authority is not assumed to be a user of the Indus internal system.

The system should support internal case preparation, communication, records and proceeding history.

## 19.2 Adjudication Preparation

ASO users should access authorized:

- Detention/seizure documents.
- Goods inventory.
- Evidence.
- Statements.
- Investigation records.
- Warehouse custody records.
- Owner documents.
- Supporting notices.
- Other relevant documents.

The system should allow preparation of a structured adjudication file.

## 19.3 Adjudication Tracking

Record:

- Adjudicating formation.
- Adjudication case reference.
- Referral date.
- Forwarding documents.
- Show-cause notice.
- Notice issue date.
- Service details.
- Owner reply.
- Reply date.
- Hearings.
- Adjournments.
- Departmental submissions.
- Proceedings history.
- Interim orders.
- Final order.
- Order date.
- Outcome.
- Appeal status.
- Stay status.
- Related files.

## 19.4 External Authority Mapping

The system must store the originating station and assigned adjudicating authority separately.

The November 2026 FBR SRO 2129(I)/2026 provides an example of station-based allocation to external adjudication formations.

The mapping must be configurable and updated against current official notifications.

It must not be permanently hardcoded.

## 19.5 Departmental Representation

ASO users should be able to record:

- Departmental case preparation.
- Documents submitted.
- Hearing attendance.
- Proceedings.
- Departmental comments.
- Final order.
- Appeal preparation.
- Appeal filing.
- Appeal proceedings.
- Stay orders.
- Final appellate decision.

The system must distinguish appeals filed by the owner from appeals filed by the department.

---

# 20. RELEASE, CONFISCATION AND CASE OUTCOMES

A case may have multiple outcomes, including partial outcomes for different goods items.

## 20.1 Release

Record:

- Relevant authority/order.
- Legal basis.
- Goods covered.
- Conditions.
- Payment evidence where applicable.
- Approval.
- Recipient.
- Quantity and weight.
- Condition.
- Release date/time.
- Custodian handover.
- Acknowledgement.
- Supporting documents.

## 20.2 Confiscation

Record:

- Adjudication/competent authority order.
- Order reference.
- Date.
- Goods affected.
- Scope.
- Conditions.
- Appeal.
- Stay status.
- Current legal status.
- Next authorized action.

An initial seizure must not automatically be treated as confiscation.

## 20.3 Partial Outcomes

The system must support a case where:

- Some goods are released.
- Some goods remain under custody.
- Some goods are confiscated.
- Different items proceed to auction or destruction.
- Different items have different appeal or stay statuses.

Case status must not be the only place where item-level legal status is stored.

---

# 21. AUCTION MANAGEMENT

## 21.1 Auction Branch Role

The Auction Officer should have controlled access to eligible goods and relevant final orders/authorizations.

The auction module must provide:

- Eligible goods list.
- Case reference.
- Confiscation/authorization record.
- Notice status.
- Required waiting period status.
- Appeal status.
- Stay status.
- Collector/competent authority approval.
- Lot preparation.
- Valuation.
- Auction records.
- Bidder records.
- Payment.
- Delivery authorization.
- Final handover.

## 21.2 Auction Eligibility

Before preparing an auction, the system should support verification of:

- Relevant legal authority.
- Applicable order.
- Notice to owner.
- Notice timeline.
- Appeal status.
- Stay status.
- Required approval.
- Goods availability.
- Warehouse custody status.

The software must not independently declare goods legally eligible for auction.

## 21.3 Lot Management

A lot should contain:

- Lot number.
- Case reference.
- Goods items.
- Package details.
- Description.
- Quantity.
- Weight.
- Condition.
- Images.
- Valuation.
- Reserve/estimated value where authorized.
- Appraiser.
- Valuation date.
- Supporting documents.

One case may have multiple auction lots.

One lot may contain goods from multiple cases only if departmental policy permits it and all source associations remain traceable.

## 21.4 Appraiser / Valuation

The appraiser should record:

- Inspection details.
- Goods identification.
- Quantity.
- Weight.
- Quality and condition.
- Market valuation.
- Valuation basis.
- Valuation date.
- Report.
- Supporting evidence.

## 21.5 Auction Result

Record:

- Auction date.
- Lot.
- Successful bidder.
- Bid amount.
- Sale amount.
- Payment status.
- Payment evidence.
- Result.
- Related order/documents.

## 21.6 Delivery Authorization

The relevant authorized branch creates an online delivery authorization.

It must contain:

- Case number.
- Auction reference.
- Lot number.
- Goods details.
- Bidder identity.
- Payment confirmation.
- Authorization/order number.
- Issuing authority.
- Date.
- Delivery conditions.
- Supporting documents.

A printable hard copy may be issued to the purchaser.

The custodian must verify the authorization in the system before handover.

## 21.7 Auction Handover

The custodian records:

- Authorization verification.
- Recipient identity.
- Goods released.
- Quantity/weight.
- Condition.
- Seal status where applicable.
- Date/time.
- Acknowledgement.
- Supporting photographs.

The goods custody history must end with the recorded authorized handover, not with the auction result alone.

---

# 22. DESTRUCTION, DISMANTLING AND OTHER DISPOSAL

The system must support separate disposal workflows.

## 22.1 Destruction

Record:

- Case.
- Goods.
- Relevant order.
- Competent authority.
- Approval.
- Destruction reason.
- Approved method.
- Scheduled date.
- Responsible officials.
- Witnesses.
- Destruction committee, where required.
- Photographs/videos.
- Completion report.
- Final acknowledgement.

## 22.2 Vehicles

Vehicles may have different outcomes:

- Release.
- Confiscation.
- Auction.
- Dismantling.
- Destruction.
- Authorized allotment to government institutions.

Each outcome must be recorded against the appropriate order and authority.

## 22.3 Other Disposal

The architecture must support additional authorized disposal methods without changing the core case record structure.

---

# 23. DOCUMENT MANAGEMENT AND PDF GENERATION

## 23.1 Document Repository

All documents must be linked to their relevant case, goods, participant, custody event, proceeding or disposal action.

Document categories:

- Detention memo.
- Seizure memo.
- Notices.
- Owner documents.
- Inspection report.
- Goods inventory.
- Statements.
- Evidence list.
- Warehouse receipt.
- Custody transfer.
- Release acknowledgement.
- Investigation report.
- FIR.
- Show-cause notice.
- Reply.
- Adjudication order.
- Appeal.
- Stay order.
- Auction notice.
- Valuation report.
- Auction result.
- Delivery authorization.
- Destruction report.
- Other departmental documents.

## 23.2 Document History

The system should preserve:

- Original upload.
- Uploader.
- Upload date/time.
- Document category.
- Related case.
- Version.
- Replacement/correction history where permitted.
- Access history.

Original documents must not be silently replaced.

## 23.3 PDF Generation

The system should generate approved forms dynamically using case and goods data.

The template engine should support:

- Official form layouts.
- Dynamic case information.
- Goods lists.
- Officer and witness details.
- QR codes.
- Barcodes.
- Signature areas.
- Document reference numbers.
- Dates and timestamps.

Official templates must be supplied or approved by the department.

---

# 24. NOTIFICATIONS, TIMELINES AND PROCEDURAL GUIDANCE

## 24.1 Notifications

The system should notify authorized users of:

- New cases.
- Pending verification.
- Pending approvals.
- Missing information.
- Warehouse transfer requests.
- Unacknowledged transfers.
- Custody discrepancies.
- Expiring goods.
- Upcoming deadlines.
- Overdue actions.
- Owner responses.
- Hearing dates.
- Adjudication updates.
- Appeal/stay updates.
- Pending auction.
- Pending release.
- Pending destruction.
- Security alerts.

## 24.2 Responsibility Assignment

Every pending action should identify:

- Responsible user/role.
- Responsible office.
- Related case.
- Required action.
- Due date.
- Current status.
- Escalation authority.

## 24.3 Timeline Engine

The system should support configurable timeline rules.

For each workflow stage:

- Start event.
- Applicable deadline.
- Required action.
- Responsible role.
- Warning threshold.
- Escalation threshold.
- Completion event.

Legal deadlines must be configured from approved law and departmental instructions.

The system must not invent or automatically apply unverified statutory timelines.

## 24.4 Guided Procedures

The interface should provide contextual guidance.

Examples:

**Detention registration**
- Required fields.
- Relevant document.
- Witness information.
- Goods inventory.
- Photograph/video evidence.
- Acknowledgement requirements.

**Warehouse transfer**
- Case identification.
- Package count.
- Weight.
- Physical condition.
- Seal verification.
- Sending/receiving acknowledgement.

**Auction preparation**
- Relevant order.
- Notice status.
- Appeal/stay status.
- Approval.
- Valuation.
- Lot details.

The system should act as an operational assistant and procedural checklist, reducing dependence on memorization.

All instructions must be based on approved SOPs and legal guidance.

---

# 25. REPORTING AND ANALYTICS

## 25.1 Headquarters Reports

- Overall station performance.
- Regional performance.
- Total detentions.
- Total seizures.
- Direct seizures.
- Released cases.
- Detention-to-seizure progress.
- Cases by goods category.
- Cases by status.
- Cases under investigation.
- FIR statistics.
- Warehouse inventory.
- Pending custody transfers.
- Adjudication-related matters.
- Appeals.
- Stay orders.
- Confiscated goods.
- Auction progress.
- Destruction records.
- Overdue actions.
- Pending approvals.
- Officer-wise operational participation.

## 25.2 Station Reports

Each station should have its own dashboard and reports.

- Total cases.
- Detentions.
- Seizures.
- Direct seizures.
- Goods categories.
- Cases registered by shift.
- Cases by officer.
- Pending submissions.
- Pending verification.
- Goods transfers.
- Warehouse deposits.
- Cases released.
- Cases under investigation.
- Outstanding actions.

## 25.3 Shift-Wise Reporting

The system must support configurable operational shifts.

Reports should include:

- Station.
- Shift.
- Date.
- Officers on duty.
- Cases registered.
- Detentions.
- Seizures.
- Goods.
- Pending actions.
- Handover details.

## 25.4 Dynamic Report Builder

Authorized users should be able to filter by:

- Date range.
- Region.
- Station.
- Branch.
- Officer.
- Shift.
- Case number.
- Case type.
- Goods category.
- Sensitivity category.
- Warehouse.
- Custodian.
- Investigation status.
- FIR status.
- Adjudication authority.
- Proceeding stage.
- Appeal status.
- Stay status.
- Auction status.
- Disposal status.

Reports should support permitted printing and exports.

All reports must respect user access restrictions.

---

# 26. SEARCH AND FAST DATA ACCESS

Fast retrieval is a core requirement.

The system should support centralized search using:

- Case number.
- Goods ID.
- Package ID.
- QR code.
- Barcode.
- Vehicle registration.
- Engine/chassis number.
- Seal number.
- FIR number.
- Adjudication reference.
- Auction lot number.
- Warehouse location.
- Owner/claimant.
- Officer.
- Station.
- Date range.

Search results must respect role and sensitivity permissions.

A user should not gain access to a restricted case simply by knowing its case number or scanning its QR code.

---

# 27. PROPOSED SYSTEM MODULES

| No. | Module | Priority |
|---|---|---|
| 1 | Authentication and User Management | Core |
| 2 | Roles and Permissions | Core |
| 3 | Organization and Station Management | Core |
| 4 | Employee Directory and Assignment | Supporting |
| 5 | Headquarters Dashboard | Core |
| 6 | Control Room | Core |
| 7 | Case Management | Core |
| 8 | Detention Registration | Core |
| 9 | Seizure Registration | Core |
| 10 | OCR and Document Extraction | Optional / staged |
| 11 | Goods and Package Inventory | Core |
| 12 | Officer and Participant Records | Core |
| 13 | Evidence Management | Core |
| 14 | Seal Register | Core |
| 15 | PDF and Document Generation | Core |
| 16 | Signature and Acknowledgement | Multiple methods |
| 17 | Case Change Approval | Core |
| 18 | Audit and Activity History | Core |
| 19 | Chain of Custody | Core |
| 20 | Warehouse Management | Core |
| 21 | Custodian Management | Core |
| 22 | Investigation / INP | Core workflow design |
| 23 | FIR Management | Core workflow design |
| 24 | ASO / Adjudication Coordination | Core workflow design |
| 25 | Appeal and Stay Tracking | Core workflow design |
| 26 | Release Management | Core |
| 27 | Confiscation Outcome | Core |
| 28 | Auction Management | Core workflow design |
| 29 | Appraisal and Valuation | Core workflow design |
| 30 | Destruction and Disposal | Core workflow design |
| 31 | Transport and Vehicle Management | Core |
| 32 | Alerts and Timeline Engine | Core |
| 33 | Procedural Guidance | Core |
| 34 | Dynamic Reports | Core |
| 35 | Advanced Analytics | Future enhancement |
| 36 | CCTV / Live Feed Integration | Future enhancement |
| 37 | External Digital Signature Integration | Future enhancement |
| 38 | Offline Field Application | Future enhancement |
| 39 | External Departmental Integrations | Future enhancement |

"Core workflow design" means the module and its data relationships must be included in the system blueprint, even if its complete operational functionality is implemented in a later phase.

---

# 28. PROPOSED CORE DATA MODEL

The following is the conceptual data structure. The final database design must preserve historical records and support multiple outcomes.

## 28.1 Organizational Data

- organizations
- regions
- offices
- stations
- warehouses
- warehouse_locations
- branches

## 28.2 User and Assignment Data

- employees
- users
- roles
- permissions
- user_roles
- role_permissions
- employee_postings
- user_access_scopes

## 28.3 Case Data

- cases
- case_categories
- case_statuses
- case_status_histories
- detentions
- seizures
- case_participants
- case_assignments
- case_relationships

## 28.4 Goods Data

- goods_items
- goods_packages
- goods_categories
- goods_identifiers
- vehicles
- transport_participants
- seals
- seal_usages

## 28.5 Evidence and Documents

- evidences
- evidence_files
- case_documents
- document_versions
- generated_documents
- document_acknowledgements

## 28.6 Approval and Audit

- change_requests
- change_request_items
- approvals
- approval_steps
- audit_events
- user_activity_logs
- security_events

## 28.7 Custody and Warehouse

- goods_transfers
- transfer_items
- custody_events
- warehouse_deposits
- warehouse_inventory
- warehouse_movements
- warehouse_discrepancies
- storage_locations

## 28.8 Investigation

- investigations
- investigation_assignments
- investigation_notes
- investigation_documents
- persons_of_interest
- statements
- firs
- criminal_proceedings

## 28.9 Adjudication and Appeals

- adjudication_authorities
- station_adjudication_mappings
- adjudication_references
- show_cause_notices
- owner_replies
- hearings
- adjudication_proceedings
- adjudication_orders
- appeals
- stay_orders

## 28.10 Release and Disposal

- releases
- release_items
- confiscation_records
- auctions
- auction_lots
- auction_lot_items
- valuations
- bidders
- auction_results
- auction_payments
- auction_deliveries
- destruction_records
- disposal_records

## 28.11 System Configuration

- shifts
- notifications
- notification_rules
- workflow_definitions
- workflow_stages
- workflow_transitions
- timeline_rules
- procedural_guidelines
- report_definitions
- system_settings

---

# 29. IMPORTANT DATA RELATIONSHIPS

1. One station can have many employees assigned over time.
2. One employee may have multiple historical postings.
3. One station can register many cases.
4. One case originates from one primary station.
5. One case can have multiple participants.
6. One case can have multiple goods items.
7. One goods item can contain multiple packages.
8. One case can have multiple detention/seizure records where the approved structure requires them.
9. One case can have multiple documents and evidence files.
10. One goods package can have multiple seal history entries.
11. One case can have multiple custody transfers.
12. One case can involve multiple warehouses over time.
13. One warehouse can hold goods from many cases.
14. One case can have multiple investigations.
15. One case can have multiple FIRs or criminal proceedings.
16. One case can have an external adjudication reference and multiple proceedings.
17. One case can have multiple appeals and stay-related records.
18. One case can have partial release and partial confiscation.
19. One case can have multiple auction lots.
20. One lot may contain multiple goods items.
21. One goods item may have multiple historical storage locations.
22. Every important action must reference its responsible user.
23. Every approval must reference its approving authority.
24. Every physical transfer must preserve sending and receiving records.

---

# 30. TECHNICAL ARCHITECTURE PRINCIPLES

## 30.1 Centralized Application

The platform should operate as a centralized web application for authorized departmental users.

It should support desktop and tablet interfaces.

The architecture must be modular and expandable.

## 30.2 Modular Application Design

Core domains should be separated logically:

- Identity and access.
- Organization.
- Enforcement cases.
- Goods and evidence.
- Custody and warehouse.
- Investigation.
- Adjudication coordination.
- Auction and disposal.
- Reporting.
- Notifications.
- Audit and security.

The initial implementation may use a modular monolith. Microservices are not mandatory merely because the system has many modules.

## 30.3 Data Consistency

Case, goods, custody and approval records must maintain referential integrity.

Important operations should be transactional.

For example, a goods transfer should not update custody status without creating the associated transfer and audit records.

## 30.4 File Storage

Evidence and documents should be stored using a secure file-storage architecture.

The database should store file metadata and references rather than placing all large files directly in ordinary record fields.

## 30.5 API and Integration Readiness

The system should provide structured internal APIs for:

- Web interface.
- Tablet access.
- OCR services.
- QR/barcode generation.
- PDF generation.
- Notification services.
- Reporting.
- Future integrations.

Potential future integrations should be configurable and subject to departmental approval.

## 30.6 Offline Support

The baseline supports paper-based registration followed by later digitization.

An offline field application may be added later.

If implemented, offline synchronization must preserve:

- Original event time.
- Device time.
- Server receipt time.
- User identity.
- Synchronization history.
- Conflict history.

---

# 31. SECURITY, ACCOUNTABILITY AND ANTI-TAMPERING

Security is a foundational requirement, not an optional enhancement.

The system is intended to manage sensitive government enforcement information and evidence.

## 31.1 Authentication and Authorization

- Individual user accounts.
- Strong authentication.
- Optional multi-factor authentication.
- Session management.
- Role-based access.
- Organizational data scope.
- Sensitive case restrictions.
- Restricted exports.
- Privileged operation monitoring.

## 31.2 Audit Security

- Append-only audit events.
- Protected original values.
- No silent record deletion.
- No silent evidence replacement.
- Logged approvals.
- Logged access to sensitive records.
- Logged administrative changes.
- Restricted audit access.

## 31.3 Evidence Security

- Secure file storage.
- File hashes.
- Original file preservation.
- Controlled access.
- Download history.
- Evidence version history.
- Backup.
- Integrity verification.

## 31.4 Operational Accountability

The system must answer:

- Who detected the goods?
- Who detained/seized them?
- Who prepared the memo?
- Who entered the record?
- Who verified it?
- Who approved a correction?
- Who handled the goods?
- Who transferred custody?
- Who received custody?
- Who inspected the seals?
- Who conducted the investigation?
- Who prepared the adjudication file?
- Who authorized release?
- Who authorized auction or destruction?
- Who handed the goods over?
- Who received the goods?

These answers must be recoverable from system history.

## 31.5 No Silent Changes

The system must never allow an ordinary user to:

- Silently change a locked case field.
- Replace original evidence.
- Delete a custody event.
- Remove an approval history.
- Change the original seizure quantity without a traceable correction.
- Alter a historical participant record.
- Rewrite the sending party's transfer record.
- Change the identity of the original data-entry user.

Authorized corrections must preserve the original value and the entire approval history.

---

# 32. OPERATIONAL WORKFLOW MAP

The system must support the following broad lifecycle:

**A. Field enforcement**

Detection → Detention or Direct Seizure → Case Registration → Officer/Witness Details → Goods Identification → Evidence → Documents → Verification.

**B. Detention outcome**

Detention → Owner Documents → Examination/Verification → Authorized Release OR Progression to Seizure.

**C. Seizure and custody**

Seizure → Goods/Package Identification → Seal Registration → Transfer → Warehouse Receipt → Custodian Acknowledgement → Storage.

**D. Parallel legal and investigative proceedings**

Investigation / INP → Evidence and Statements → FIR/Criminal Proceedings.

ASO → Case Preparation → Referral to External Adjudication Authority → Show-Cause Notice → Owner Response → Hearings → Order.

**E. Post-order outcome**

Release OR Confiscation → Appeal/Stay Tracking → Auction OR Destruction OR Other Authorized Disposal.

**F. Final handover and closure**

Payment/Authorization → Warehouse Verification → Goods Handover → Acknowledgement → Final Custody Record → Case Closure.

This is a configurable lifecycle, not a mandatory linear sequence. Some stages may run in parallel, be skipped when not applicable, or be repeated through additional proceedings.

---

# 33. DEVELOPMENT ROADMAP

The system should be developed incrementally while preserving the complete architecture.

## Phase 1 — Operational Foundation

- Authentication.
- User management.
- Roles and permissions.
- Organization and office management.
- Station management.
- Limited employee directory and assignment.
- Headquarters dashboard.
- Audit foundation.

## Phase 2 — Detention and Seizure

- Case registration.
- Detention.
- Seizure.
- Direct seizure.
- Participant records.
- Goods inventory.
- Vehicle/transport.
- Document upload.
- Evidence upload.
- PDF generation.
- QR/barcode.
- OCR-assisted entry.
- Officer verification.
- Case locking.
- Change requests.

## Phase 3 — Evidence and Custody

- Seal register.
- Package identification.
- Transfer management.
- Custody history.
- Warehouse CRUD.
- Custodian role.
- Warehouse deposit.
- Storage location.
- Discrepancy records.
- Warehouse inventory.

## Phase 4 — Investigation and Adjudication Coordination

- Investigation/INP.
- FIR.
- Criminal proceedings.
- ASO.
- Adjudication authority mapping.
- Show-cause notice.
- Owner response.
- Hearings.
- Orders.
- Appeals.
- Stay tracking.

## Phase 5 — Release and Disposal

- Release.
- Confiscation.
- Auction.
- Lot management.
- Valuation.
- Bidder and payment records.
- Delivery authorization.
- Custodian handover.
- Destruction.
- Vehicle dismantling.
- Other disposal.

## Phase 6 — Monitoring and Intelligence

- Full Control Room.
- Advanced dashboards.
- Dynamic reporting.
- Timeline alerts.
- Procedural guidance.
- Performance analytics.
- Security anomaly monitoring.
- Advanced integrations.

---

# 34. INITIAL WORKING IMPLEMENTATION VS FUTURE CAPABILITIES

The first working implementation should demonstrate the complete concept through connected, usable workflows.

It should not attempt to implement every advanced integration immediately.

| Capability | Initial implementation expectation | Future enhancement |
|---|---|---|
| User login | Functional | MFA and departmental identity integration |
| Roles and permissions | Functional | Advanced attribute-based access |
| Station management | Functional | Advanced organizational synchronization |
| Employee directory | Basic functional records and assignment | Full HR integration if required |
| Case registration | Functional | Advanced guided workflows |
| OCR | Working integration where feasible; otherwise demonstrable interface | Advanced document extraction and validation |
| Manual entry | Functional | Voice-assisted or other enhanced entry |
| PDF generation | Functional with approved sample templates | Advanced template management |
| Drawn signature | Functional acknowledgement | Approved digital signature integration |
| Personal secret code | Secure authenticated confirmation | Stronger cryptographic signing integration |
| QR/barcodes | Functional | Advanced scanning integrations |
| Evidence uploads | Functional | Advanced evidence vault and forensic integrations |
| Audit history | Functional | External immutable audit infrastructure |
| Change approvals | Functional | Multi-level configurable workflows |
| Warehouse | Functional core inventory and custody | Advanced warehouse automation |
| Investigation | Core linked records | Advanced case analysis |
| FIR | Linked record management | External system integration |
| ASO | Proceedings tracking | Advanced document and court coordination |
| Auction | Core lots and records | Online bidding integration |
| Valuation | Structured records | External valuation tools |
| Destruction | Authorization and completion records | Advanced monitoring |
| Notifications | In-app alerts | SMS/email/departmental channels |
| Reports | Core dynamic filtering | Advanced analytics and dashboards |
| Offline mode | Paper-based fallback | Offline-capable mobile application |
| CCTV | Planned integration | Live station feeds |
| External integrations | Architecture readiness | Approved FBR/Customs integrations |

Static or limited demonstrations must be clearly marked as planned/future capabilities.

No prototype screen should imply that an external authority, legal approval, payment or digital signature has actually been completed when it has not.

---

# 35. DEPARTMENTAL VALIDATION REQUIRED

The system design must be validated against actual departmental documents before operational deployment.

Required source documents:

1. Latest Customs Indus organogram.
2. Current official station register.
3. Office and duty allocation orders.
4. Approved detention and seizure formats.
5. Relevant detention and seizure SOPs.
6. Existing case registers.
7. Investigation/INP forms.
8. ASO case forwarding formats.
9. Warehouse receipt and custody formats.
10. Goods transfer/handover formats.
11. Release formats.
12. Auction forms and instructions.
13. Valuation formats.
14. Destruction/disposal instructions.
15. Approval and delegation-of-authority orders.
16. Current legal deadlines and applicable statutory provisions.
17. Evidence retention and records-management policy.
18. Sensitive case access policy.
19. Digital signature and authentication policy.
20. Approved report formats.

The system must follow verified departmental procedures and current law.

No unverified legal deadline, authority or process should be hardcoded.

---

# 36. REQUIREMENTS COVERAGE CHECKLIST

This checklist maps the original requested requirements to the master system design.

| Original requirement | Covered in this document |
|---|---|
| Headquarters Control Room | Sections 5 and 25 |
| Collector and senior access | Sections 4 and 5 |
| Station CRUD | Section 6 |
| Employee CRUD and assignment | Section 6 |
| Headquarters and sub-offices | Sections 2 and 6 |
| Warehouse/dry port | Sections 16 and 17 |
| Station overview and performance | Sections 5 and 25 |
| Full detention-to-disposal history | Sections 7 and 32 |
| Shift-wise station reports | Section 25 |
| Dynamic report filters | Section 25 |
| Paper detention/seizure memo upload | Section 8 |
| Sensitive fields locked after registration | Section 13 |
| DC approval for changes | Section 13 |
| Original/new value history | Section 13 |
| MIS Officer registration | Sections 8 and 9 |
| Direct officer tablet registration | Section 8 |
| OCR auto-fill | Section 8 |
| Manual registration alternative | Section 8 |
| PDF generation | Sections 8 and 23 |
| Officer acknowledgement | Sections 8 and 14 |
| Secret code generated by officer | Section 14 |
| Drawn signature alternative | Section 14 |
| RBAC and approval workflows | Sections 4 and 13 |
| Sensitive narcotics/high-value cases | Sections 4 and 31 |
| Centralized access for senior officers | Sections 4 and 5 |
| Case unique ID | Section 7 |
| Goods QR/barcode | Sections 7 and 9 |
| Temporary detention and release | Section 12 |
| Owner documents | Section 9 |
| Goods condition/quantity/weight | Section 9 |
| Photographic/video evidence | Section 9 |
| Tamper-evident seals | Section 11 |
| Seal-to-goods/person history | Section 11 |
| Seizing officer and witnesses | Section 10 |
| Supporting staff participation | Section 10 |
| Data entered by attribution | Sections 8 and 10 |
| No silent data tampering | Sections 13 and 31 |
| Warehouse CRUD | Section 16 |
| Warehouse custodian role | Section 16 |
| Goods transfer and dual acknowledgement | Section 15 |
| Discrepancy handling | Section 15 |
| Category-based storage | Section 16 |
| Racks/bays/location tracking | Section 16 |
| Perishable and expiry tracking | Section 16 |
| Early auction with approval | Sections 16 and 21 |
| Transport/vehicle seizure | Section 17 |
| Drivers and transport personnel | Section 17 |
| INP/investigation role | Section 18 |
| Criminal proceedings | Section 18 |
| FIR linked to Customs case | Section 18 |
| ASO role | Section 19 |
| External adjudication coordination | Section 19 |
| Show-cause notices and owner replies | Section 19 |
| Hearing and proceedings history | Section 19 |
| Departmental appeals | Section 19 |
| Owner appeals and stay orders | Section 19 |
| Release after authorized payment | Section 20 |
| Confiscation outcome | Section 20 |
| Auction branch role | Section 21 |
| Auction eligibility and notices | Section 21 |
| Auction lots and inventory | Section 21 |
| Appraiser and valuation | Section 21 |
| Auction payment and result | Section 21 |
| Delivery authorization | Section 21 |
| Online custodian verification | Section 21 |
| Hard-copy delivery authorization | Section 21 |
| Destruction and dismantling | Section 22 |
| Government institution allotment | Sections 17 and 22 |
| Dynamic document attachments | Section 23 |
| Alerts and timelines | Section 24 |
| Guided procedures and instructions | Section 24 |
| Centralized data availability | Sections 1, 5 and 26 |
| Fast case/goods/evidence search | Section 26 |
| Full audit and activity history | Sections 13 and 31 |
| Future features retained in design | Sections 3 and 34 |

**Coverage conclusion:** All substantive requirements from the supplied specification are represented in the master blueprint. Some are alternatives for the same operation; others are independent modules or connected stages. They have been retained as such rather than collapsed into one assumed workflow.

---

# 37. NON-NEGOTIABLE SYSTEM PRINCIPLES

1. The case is the central operational record.
2. Goods and packages must be individually traceable where required.
3. The system must preserve the full case history.
4. The system must preserve the full chain of custody.
5. Every important action must be attributed to an identifiable user.
6. Operational officer and data-entry user must remain separate identities.
7. Original documents and evidence must be preserved.
8. Sensitive records must be protected by role and scope.
9. Locked fields cannot be silently edited.
10. Approved corrections must retain old and new values.
11. Transfers must preserve both parties' acknowledgements.
12. Discrepancies must be visible and traceable.
13. Detention, seizure and confiscation must remain distinct.
14. Investigation and adjudication proceedings must be linked but separate records.
15. External adjudication authorities must not be treated as internal users.
16. Release, auction and destruction must require appropriate authorization.
17. Partial goods outcomes must be supported.
18. Legal deadlines and procedures must be configurable from approved sources.
19. Future features must remain visible in the architecture.
20. No demonstration feature should falsely represent a real legal or operational action as completed.
21. Centralized visibility must always respect access restrictions.
22. The platform must prioritize transparency, accountability, evidence integrity and fast information access.

---

# 38. FINAL SYSTEM DEFINITION

The Customs Indus Anti-Smuggling Operations & Case Management System is a centralized enforcement management platform designed to digitize and connect the complete operational lifecycle of anti-smuggling cases.

It connects:

- Headquarters and Control Room.
- Regional offices.
- Enforcement stations.
- Field officers.
- MIS personnel.
- Investigation/INP.
- ASO.
- Warehouse custodians.
- Auction and valuation personnel.
- Other authorized departmental stakeholders.

Its central responsibility is to maintain a complete, secure and traceable history of every enforcement case and the goods associated with it.

From initial detention or direct seizure to final release, confiscation, auction, destruction or another authorized outcome, every important record, document, evidence item, custody transfer, approval and action must remain available to the authorized stakeholders.

**The system's ultimate purpose is to make Customs Indus enforcement operations centrally visible, digitally documented, accountable, traceable and resistant to unauthorized manipulation—while helping officers perform their responsibilities accurately and follow approved departmental procedures.**

This document is the master baseline and source of truth for future system design and development.
