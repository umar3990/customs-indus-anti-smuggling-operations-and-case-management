# Customs Indus reference data and research inventory

Planning baseline · 26 December 2026 · Collector demonstration

The [master blueprint v1.0](../Assets/customs-indus-master-requirements-and-system-blueprint.md) controls scope. Use the [architecture decision](decisions/0001-demo-architecture.md), [design system](design-system.md) and [presentation walkthrough](collector-demo.md) for implementation. Treat the public extracts as candidate reference data. All people, assignments, cases, evidence and amounts in the demonstration must be synthetic.

For scope, build order and acceptance, use the [master development plan v2](master-development-plan.md). See [status](status.md) for authorized increments.

## 1. Reference data available now

The [source register](../reference/sources.csv) links 15 public documents and discovery pages. The [station mentions](../reference/station_mentions.csv) and [catalog](../reference/catalog.csv) contain normalized display labels and internal source keys. The keys identify published entries, never official station codes. Dates of publication cannot establish current operating status.

| Evidence | Safe use in planning | Unresolved |
|---|---|---|
| [SRO 2129(I)/2026](https://download1.fbr.gov.pk/SROs/2026111715113437575SRO2129.pdf) | 25 Indus entries across four adjudication table rows | Open sites, distinct facility count, DES/MES identity, reporting lines |
| [SRO 797(I)/2021](https://download1.fbr.gov.pk/SROs/20216231564744975sro797.pdf) and [343(I)/2023](https://download1.fbr.gov.pk/SROs/20233141134721881SRO343-2023.pdf) | Compare original table headings and amendments | Check intervening amendments, exceptions and controlling dates before referral |
| [SRO 1637(I)/2024](https://download1.fbr.gov.pk/SROs/2024101819102112255SRO1637%28I%292024-18-10-2024.pdf) and [1156(I)/2025](https://download1.fbr.gov.pk/SROs/2025721375738551SRO1156-2025.pdf) | Track historical enforcement scope separately from adjudication | Reconcile earlier Directorate terminology with later Collectorate references. No automatic territorial decisions |
| [Multan notice](https://download1.fbr.gov.pk/Tenders/2025111110112320552TenderNoticeCustomHouseMultan03.12.2025.pdf) | Multan office, General Branch and HQ designation references | Full organogram, regional offices, current warehouse roster and delegated duties |
| [Procurement lots](https://download1.fbr.gov.pk/Tenders/20268251181851919SPNDGSets.pdf) | Flag candidate aliases | Chashma Bridge versus Barrage, Hub combined entry and Khurkera require reconciliation. Never merge or activate by name similarity |
| [Customs Act index](https://www.fbr.gov.pk/Categ/Customs-Act/130), recruitment notices and orders listed in the catalog | 11 possible designation labels across different contexts | The title extract includes a 2025 edition. The index lists a 2026 edition. Recheck before treating any title as current or sanctioned locally |

### Adjudication cross-check

| Table row | 2026 entry count | Original 2021 formation |
|---|---:|---|
| 1 | 3 | Karachi I |
| 3 | 9 | Quetta |
| 4 | 8 | Faisalabad |
| 6 | 5 | Islamabad |

These rows are external references. They must never generate internal regions, staff accounts or automatic assignments. Two entries combine DES and MES references. Keep both unresolved. The [SRO index](https://www.fbr.gov.pk/ShowSROs?Department=Customs) did not expose a complete machine-readable listing during review. The November notice was the most recent directly relevant one located in this review. Subsequent changes remain possible.

## 2. Data import and refresh

**Available today.** From the repository root run `python -m tools.reference_pack > reference-review.json` to validate and export a snapshot. The command reads only the three public CSV files. It never accesses private folders, fetches remote content or writes to Django. Run `python -m pytest tests/test_reference_pack.py` with the normal development environment.

**First implementation.** The [I12–I14 workflow](I12-I14.md) provides a Django command with dry-run as default. The following describes the full target, including remaining operational validation. Import into a review queue. Store document ID, provision, source URL, retrieval date, source fingerprint, extraction version, reviewer, decision, valid dates and superseding reference. Enforce uniqueness by source version and entry. Reimporting an identical file must produce zero writes. Present additions, changes, conflicts and missing entries separately. Approval creates a dated revision in one transaction. Preserve earlier revisions and never deactivate a location because it disappears from a feed.

**Subsequent automation.** Check published Customs SROs, CGOs, tariff editions and public office notices weekly through an approved source adapter or reviewed file upload. Do not rely on the free web process staying awake. Require an explicit feed format, allowed hosts, size limits, timeouts and schema checks. Mark a failed or empty feed stale and keep the previous snapshot. Send proposed changes for review. No recurring job or live FBR integration is configured.

| Data family | Automation boundary |
|---|---|
| Office, station, designation, external authority | Prefill candidates. Confirm identities and effective dates before activation |
| Goods classification | Import an edition-specific [PCT directory](https://www.fbr.gov.pk/customs/51149/131189) when obtained. Preserve leading zeros and historical versions. Do not infer duties from codes |
| Documents and procedures | Track versions of [formats](document-formats.md) and [orders](customs-workflows.md). Keep commodity restrictions visible |
| Role permissions, deadlines, case numbering, seals, warehouse locations and shifts | Use editable, explicitly fictional demonstration settings until local instructions are approved |
| People and live transactions | Never infer permissions from designation. No scraping of personnel, private records or signatures |
