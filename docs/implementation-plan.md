# Implementation planning notes

**Superseded sequence.** The [master development plan v2](master-development-plan.md) controls scope, presentation classifications, delivery order and testing. Development is pending explicit approval. The notes below retain the detailed first review examples.

## Foundation review examples

1. **Access boundary.** Keep the public health endpoint minimal. Protect business pages, downloads and exports. Add a visible independent-demo label, no public signup, and individual test accounts with credentials supplied outside Git. Keep Django administration separate from operational powers.
2. **Directory model.** Separate organizational unit, station profile, warehouse, person, designation, dated posting and role grant. Reuse Django identity. Reject hierarchy cycles and invalid date ranges. Preserve historical references on deactivation.
3. **Permission tests.** Start with synthetic headquarters reviewer, station supervisor, field officer, MIS operator and custodian. Test allowed, denied, expired and cross-station access on the server. Log actor, time, action, object and reason without copying evidence into diagnostic logs.
4. **Reference review.** Stage the [public extracts](../reference/sources.csv) by document version and entry. Add a dry run, change preview, decision history and rollback. Include only reviewed public input files in the image. Keep unresolved aliases out of active totals. No designation automatically grants access.
5. **Shift reporting.** Generate two fictional regions, three reporting stations and two warehouses with stable demo IDs. Record expected shifts separately from submissions. A zero requires an explicit report. Missing and overdue are distinct. Label activity counts as station-reported until registration exists. Once linked, show reported and system-recorded counts separately and flag differences instead of adding them.
6. **First review.** In two browser sessions submit the outstanding report and show headquarters coverage change from 2/3 to 3/3. Confirm a different station cannot access it. Demonstrate a late correction without rewriting the previously submitted version.
