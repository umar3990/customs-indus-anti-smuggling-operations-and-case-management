# Current status

[I74a presentation snapshot](presentation-snapshot.md) adds administrator download and restore for the rehearsal database. Hosted rollout and owner walkthrough remain pending.

[Shared portal standards](application-standards.md) S01–S03 are implemented locally for review. Consult the [component registry](component-registry.md) before extending a screen. S04–S06 started with intake. [I15–I20](increment-reviews.md#i15-i20-r01) implemented locally, awaiting owner review. [I21–I30](increment-reviews.md#i21-i30-r01) implemented for local review. I31–I37 are implemented locally for review with documented delegation and form gaps. See [verification and controlled outcomes](verification-outcomes.md).

I01 confirmed. [I02 confirmed](increment-reviews.md#i02-confirmation). [I03–I05](increment-reviews.md#i03-i05-r01) approved for demo deployment, pending functional confirmation. [I05a](I05a.md) ready for review locally. [I06–I11](increment-reviews.md#i06-i11-r01) ready for review locally. [I12–I14](increment-reviews.md#i12-i14-r01) ready for local review. I00 remains open. [On-commit deployment](increment-reviews.md#fast-deployment) is approved for the demo. [Local verification](increment-reviews.md#render-automation-verification) passed. See [one-time administrator setup](render-setup.md#first-demo-login). Hosted sign-in remains pending.

[Tracker](increments.md) · 2/66 working targets confirmed, 0/5 preview and future explanations confirmed, 0/3 readiness checks confirmed. [Scope index](traceability.md) · [Area summary](tasks.md).

The independent demonstration uses a clean local PostgreSQL database. The earlier operational prototype remains set aside. No official source data has been activated.

[Presentation refresh](tasks.md#presentation-refinement) implemented locally for review. See [named profiles](render-setup.md#named-training-profiles) for local and hosted differences. The branded layouts have no official effect.

[I75 Collector and Control Room reporting](increment-reviews.md#i75-r01) was pushed to `main` in `a6384e0`; GitHub main was verified at that commit. At the last hosted check, `/health/` returned 200 while `/cases/command/` returned 404, so Render deployment and route availability remain unverified. Owner acceptance is pending. I73 remains environment checks and I74 remains rehearsal.

[I12 Indus directory](I12-I14.md#indus-directory-review--27-december-2026) available locally in Organization for collectorate-wide review. No operational activation.

**Latest review release.** The owner authorized publishing the pending intake work and one-time demo reset. Local i01 replaced and verified. [December review](handoff.md#december-review) supersedes earlier login instructions. I67–I71 are illustrated for review only. Verify hosted rollout separately. I31–I37 remain next for owner approval.

I75 Control Room map enhancement and visual bug fixes (28 Dec 2026) are ready for local Docker/CI verification ([review](increment-reviews.md#28-december-2026--accounts-directory-case-progress--control-room-map-fixes)). [Map scope and acceptance](collector-reporting.md#i75-control-room-map). Additional Collector dashboard design is deferred; I38–I44 (custody and warehouse) are implemented locally for review ([custody-warehouse.md](custody-warehouse.md)); I45–I51 are next in the workflow.

The corridor snapshot is on GitHub at a471753. The subsequent larger markers, headquarters shift statement, accounts directory role/posting summary (`accounts/views.py`, `templates/directory.html`), case progress 4-stage stepper (`templates/case_progress.html`, `cases/services.py`), dynamic PKR ↔ Rs. million entry converter with `pkr_dual` display (`cases/forms.py`, `config/presentation.py`, `static/theme/workspace.js`), `INDUS26-1-A` Moachko `TTA-007` Iranian Petrol detention report data (`config/presentation_data.py`, `cases/demo.py`, `preview-server.js`), Ruff CI formatting fixes, and Control Room map layout/marker/attribution fixes (`templates/station_map.html`, `static/theme/station-map.css`, `static/theme/station-map.js`) await GitHub push and local `make check` / Playwright / Docker verification. Headquarters metrics default to the 25 Indus references. Other reporting units remain available through the explicit alternate view. See the [shift statement scope](collector-reporting.md#headquarters-shift-statement).
