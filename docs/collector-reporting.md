# Collector reporting · I75 · I62–I64 intake slice

The owner requested an early operational dashboard for current intake and shifts. Later lifecycle dependencies and acceptance remain open.

## Requirements

Use the current submitted intake register for default performance figures. Present detention and seizure goods separately from independently detained and seized conveyances. Distinguish incomplete values and unknown coverage. Show the source rows for station, shift and category comparisons. Limit access to collectorate-wide users with both case and shift oversight. Preserve restricted case filtering.

FBR [SRO 901(I)/2023](https://download1.fbr.gov.pk/SROs/2023711137141083SRO901-2023.pdf) illustrates a monthly seizure statement for the agencies it covers. [FBR enforcement reporting](https://fbr.gov.pk/pr/customs-enforcement-quetta-in-multiple-anti-s/174474) describes goods, vehicles and valuation. Neither establishes an Indus shift format. This is an internal proposal. Validate periods, recipients, approved valuation basis and signatures with the department. No forecast, checkpoint effectiveness or verified geography is inferred.

## Acceptance

1. Filter periods in Pakistan time including day, previous day, week, month, quarter, year, July–June financial year and custom dates. Group overnight cases by shift start. Retain unscheduled events.
2. Count distinct visible cases and total line estimates once. Filter by region, station, shift, operation, intake stage and category. Vehicle decisions are independent of cargo. Surface missing values.
3. Compare accepted reports and visible submissions by shift. Distinguish confirmed zero, absent reports, differences, late entry and unscheduled activity. Provide station and case navigation, activity diagram and contextual help.
4. Scope the screen, grouped PDF and spreadsheet-readable CSV identically. Record access without case details. Retain non-official markings.

## Tests

1. Check overnight boundaries, invalid dates and fiscal rollover.
2. Exercise multiple items and vehicles, missing amounts, restricted cases, drafts and category subsets.
3. Check zero and missing reports, discrepancy and navigation. Inspect mobile and desktop in both themes.
4. Check denied URLs, totals and PDF branding, spreadsheet safety, audit and revocation. Later custody, adjudication, disposal and actual assessed or paid values remain in their original increments.
