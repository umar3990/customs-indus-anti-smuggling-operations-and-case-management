# 0001 — Collector presentation and multi-location proof of concept

**Status** Technology stack accepted for starter setup on 26 December 2026. Workflow proposals remain pending.

[Blueprint](../../Assets/customs-indus-master-requirements-and-system-blueprint.md) sections 27, 30 and 32–35 define scope. This proposal selects an implementation approach. Operational assumptions remain editable pending departmental review.

## Decision

Build one responsive web application with a common database per environment. Every configured location uses the same working modules, with permissions determined by scope and assignment. A station is a data record, never a separate installation. This allows a Collector to follow the same transaction from a station to a warehouse and see its effect on headquarters totals.

| Layer | Proposed choice | Reason |
|---|---|---|
| Application | Python 3.12, Django 5.2 LTS on the latest supported patch, Gunicorn | Sessions, forms, migrations and transaction management in one deployable service |
| Interface | Django templates, HTMX, Tailwind CSS, Chart.js, small JavaScript modules | Fast forms, searchable tables, dashboard drill-down and tablet interaction with one authorization path |
| Records | PostgreSQL 16 | Constraints, row locks, transactional changes and reporting across locations |
| Documents | WeasyPrint, Segno QR, python-barcode, local fonts | Printable forms and inventory labels that work without internet |
| Files | Django storage with a private local volume or private S3-compatible bucket | Independent storage for originals with controlled downloads |
| Delivery and checks | Docker Compose, pytest-django, Playwright | Repeatable setup, workflow tests and browser rehearsal |

[Django support schedule](https://www.djangoproject.com/download/). Bundle all scripts, styles, fonts and icons locally. A separate single-page client would make sense if disconnected editing became essential. Paper fallback is the current baseline. Separate services would complicate atomic custody changes and local setup. Revisit those choices if operational requirements change.

## Boundaries and safeguards

- Separate Django apps for accounts and postings, cases, inventory and evidence, custody, investigations, proceedings, disposal, documents, reporting, notifications and audit. Route writes through explicit workflow operations shared by views and any future API.
- Check role, active posting, assigned scope and sensitivity on every request, including files, exports, counts and QR lookups. Distinguish technical administration from operational approval. Use opaque labels without personal information.
- Keep operational stage, item outcome, custody and proceedings independent. Use an item movement ledger. Lock affected rows, validate available quantities, write movement and audit together, and reject duplicate submissions. Retain both accounts of discrepancies.
- Version approved corrections and documents. Store original file metadata and checksums. Record receipt separately from dispatch. Preserve pending custody when goods are in transit. Support split quantities and separate vehicle outcomes.
- Store timestamps in UTC, display Pakistan local time, and retain occurrence and entry times. Use configurable shifts. Refresh headquarters data on demand and every 30 seconds with a visible last-update time.
- Track assumptions with source, scope, version, reviewer and approval status. Use [workflow research](../customs-workflows.md) and [draft formats](../document-formats.md). Treat missing authority mappings as needing review. Do not automate legal eligibility or invent official deadlines.

## Running the demonstration

1. Primary presentation on localhost with Compose, a PostgreSQL volume and private media volume. Build and seed beforehand. Test with network disconnected. Separate browser profiles simulate concurrent officers. Localhost alone serves the presenting machine.
2. For multiple physical sites use one shared HTTPS deployment with individual demo logins, a Render Docker web service, managed Postgres and private object storage. Use an always-on service for scheduled reviews. [Render free limits](https://render.com/docs/free) include idle shutdown, ephemeral local files and database expiry after 30 days. [Persistent disks](https://render.com/docs/disks) are a paid alternative for one instance.
3. Seed both environments independently from the same synthetic fixtures. They do not automatically synchronize. A hosted outage leaves a rehearsed local copy available. Paper entry followed by digitization is the disconnected field workflow.
4. Before deployment, create an allowlisted build context excluding all project references, private documents, inbox, secrets, Git history and local uploads. Supply demo-only assets separately. Disable public signup, require authentication, keep secrets outside Git and watermark outputs. Provide a demo-only reset command with an explicit environment check.

No production connection, operational authorization, real personal data or government identity integration is assumed.
