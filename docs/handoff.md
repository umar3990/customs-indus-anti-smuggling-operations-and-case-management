# Developer and AI handoff

Start with [current status](status.md), the [tracker](increments.md) and the latest [review](increment-reviews.md). Read [AGENTS.md](../AGENTS.md) and [engineering conventions](../CONTRIBUTING.md). Check `git status -sb` and `git log -3 --oneline` before editing. Treat tracker decisions as authoritative if a historical note below is superseded.

## Next session

Use the [component registry](component-registry.md) for new screens. [Shared standards](application-standards.md) S01–S03 cover forms, lists and presentation. See the [review log](increment-reviews.md#shared-portal-standards).

The owner authorized publishing the responsive workspace, shared pagination and S01–S03. Local checks passed with 68 backend and 22 browser tests. No new deployment data, keys or migrations are required. Hosted verification and owner review remain open.

The owner authorized [I15–I20](I15-I20.md) with demonstration defaults. See the [review](increment-reviews.md#i15-i20-r01) and [local walkthrough](I15-I20.md#review-walkthrough). Publication authorized. Functional review remains open. [I21–I30](I21-I30.md) was authorized and implemented locally. See [review](increment-reviews.md#i21-i30-r01), [storage decision](decisions/0004-case-storage.md) and [deployment checks](render-setup.md#i21i30-case-files). Await review. I31–I37 are next for approval. Preserve marked draft papers as separate versions. Never treat generated paperwork as actual service, official approval or a completed signature.

## Resume after I12–I14

The owner is preparing an independent Collector presentation without departmental validation. Keep the supplied FBR and Pakistan Customs branding, a visible independent-use notice and fictional data. See the [design system](design-system.md). Never request government credentials or commit local accounts, secrets, private documents or raw inbox contents.

- The [requirements blueprint](../Assets/customs-indus-master-requirements-and-system-blueprint.md) defines scope. The [master plan](master-development-plan.md) defines presentation commitments. Use the [scope index](traceability.md) to find relevant sections. Staff records support assignments and historical case attribution. HR processes are outside scope.
- The tracker covers 74 delivery increments in 11 checkpoints. I01–I66 are working targets, I67–I71 cover previews and future options, and I72–I74 cover presentation readiness. I00 is a separate open requirements review. The owner chose I01 first.
- Commit `a8099b6` delivered [I01](I01.md). All four criteria and six cases passed locally, with 24 Python and 18 Chromium tests. [GitHub Actions passed](https://github.com/umar3990/customs-indus-anti-smuggling-operations-and-case-management/actions/runs/51959843699). The owner confirmed I01 and authorized I02.
- [I02 account and session controls](I02.md) was [confirmed by the owner](increment-reviews.md#i02-confirmation). Use the branded directory as a superuser. The display-only account label is superseded by a linked officer’s current posting.
- [I03–I05](I03-I05.md) await [owner review](increment-reviews.md#i03-i05-r01). Grant directory or activity viewing through Roles and permissions and Assign access. Office labels confer no authority. No new Render secrets or seed accounts. See I06–I11 for current posting scope.
- The [Render setup](render-setup.md) covers the existing Blueprint and the Docker startup repair. Check GitHub Actions, Blueprint sync and the deployed revision before confirming hosted readiness.

[I05a](I05a.md) adds optional demo provisioning. Only the public key and sealed hashes travel with source. Future developers can prepare new reviewed batches using the public key. Keep prior batch definitions available for fresh installs. Operator-held private files cannot be recovered from Git.

[I06–I11](I06-I11.md) await [review](increment-reviews.md#i06-i11-r01). Explicit organization read or management grants are Collectorate-wide. Other posted officers see their assigned unit, and regional DC duty extends to descendants. Use the shared scope functions in organization/services.py. Verify any future case permissions separately. [I12–I14](I12-I14.md) await [owner review](increment-reviews.md#i12-i14-r01). Public references remain separate from active records. I15–I20 build on these scoped grants and postings.

## Reproduce the review

Use [Docker setup](../README.md#local-start) for a walkthrough or [native setup](development.md) for tests. Use a disposable local database. No prior session files are required. For Docker, create an ordinary active user through Account management as a superuser, then replace the temporary password at first sign-in. For native browser tests, in a second activated terminal using the same local database and environment, run the following once on a fresh database.

```sh
export I01_USER=demo-reviewer
export I01_PASSWORD="$(openssl rand -hex 24)"
python manage.py shell -c 'import os; from django.contrib.auth import get_user_model; get_user_model().objects.create_user(os.environ["I01_USER"], password=os.environ["I01_PASSWORD"])'
export I02_USER=review.manager
export I02_PASSWORD="$(openssl rand -hex 24)"
python manage.py shell -c 'import os; from django.contrib.auth import get_user_model; get_user_model().objects.create_superuser(os.environ["I02_USER"], password=os.environ["I02_PASSWORD"])'
make check
npx playwright test tests/browser.spec.js tests/design.spec.js tests/accounts.spec.js
unset I01_PASSWORD I02_PASSWORD
```

For an existing disposable account supply its current password privately and skip creation. For manual review choose your own temporary password through Account management. Visit [/](http://127.0.0.1:8000/), verify the sign-in redirect, sign in, reload, check identity and absence of an administration shortcut, then sign out and try Back. Check [readiness](http://127.0.0.1:8000/health/) separately. Follow [I01](I01.md) and [I02](I02.md) for the full checks.

## Delivery agreement

For each authorized increment review the [public research inventory](development-plan.md) and verify relevant current FBR and Customs instructions, amendments and applicability. Record source, date, unresolved conflicts and assumptions. Keep unverified rules provisional. Preserve every planned feature and its agreed presentation classification.

Write requirements, show the owner measurable acceptance criteria, then write linked test cases before implementation. Show revised criteria whenever they change. For fixes and documentation also state the checks up front. Report each result and gap at delivery. Update the tracker, review log, status and area summary when decisions change. Keep durable decisions in the repository and avoid duplicating unchanged research.

## Publishing

Check [release data](render-setup.md#release-data) before each push. Push only when authorized. Use your own GitHub account with repository write access and a registered SSH key. The verified method uses SSH directly. The previous HTTPS OAuth credential lacked workflow permission. Each new clone needs its own push configuration. Verify the repository identity first.

```sh
git remote -v
git remote set-url --push origin git@github.com:umar3990/customs-indus-anti-smuggling-operations-and-case-management.git
git diff --cached --check
git diff --cached --stat
```

Review the full staged diff, exclude unrelated edits and commit the intended files. For an authorized main push run the following and compare the two commit IDs. Use the authorized branch for other work. Resolve SSH access or branch protection failures before retrying. Never force-push over another session.

```sh
git push origin HEAD:main
git rev-parse HEAD
git ls-remote "$(git remote get-url --push origin)" refs/heads/main
```

A GitHub push can trigger deployment. Check CI and Render separately when verifying release status. Hosted access requires a separate invitation and environment configuration. Exchange access through the service owner, never through tracked files.

For the latest intake review, use the [named training profiles](render-setup.md#named-training-profiles). Inspect the newly generated copy in Papers. Stored versions keep their original layout. See [operational wording and print](design-system.md#operational-wording-and-print).

### Test account maintenance

When provisioning, renaming, changing roles or resetting fictional test accounts, update the corresponding owner-only register in ignored `private-testing/` on the owner's workstation. Run `bash private-testing/refresh.sh` from the repository root to refresh local roles and verify saved passwords. Update changed passwords privately and reconcile removed users manually. The live register starts from initial provisioning only. Confirm live changes separately and update that file directly. Never commit, deploy or print either register.

## December review

Start with [reset boundaries](render-setup.md#december-development-reset). The former admin, review and demo logins do not survive this reset. Use the owner-only ignored private-testing registers. The first sign-in requires a new password on each environment. The master key unlocks one initial batch, not ongoing password synchronization. No login is a government identity.

| Username | Scope |
|---|---|
| saad.mahmood | Technical administration, organization, access and calendar management. No blanket case clearance. |
| ahsan.siddiqui | Collector, network, audit, shifts and ordinary case oversight |
| mariam.saeed | Deputy Collector, Northern Division |
| hamza.farooq | River Gate station lead, Sub-Inspector |
| areeba.khalid | River Gate MIS Officer |
| usman.tariq | River Gate Inspector |
| nadia.akhtar | Warehouse custodian posting, no receipt workflow yet |
| naveed.iqbal | Canal Crossing MIS Officer and station lead |
| salman.asif | Valley Road station lead, Sub-Inspector |

Check Render's commit and health, sign-in redirect, two files RG/DT/0047 and RG/SZ/0018, four stored documents and three reports. Confirm that another deploy retains intervening edits. The synthetic sites are separate from the 25 public references. Verify an Indus reporting and custody order before adding real offices, warehouse or dry port assignments.

### Open workflows

- I31–I37 must validate printed formats and signed returns, implement independent officer verification and locking, scope DC approval to a single proposed change with evidence, before/after, reason and actor history, and cover release, conversion and one timeline. Preserve unaltered versions. No signature or legal service is inferred from a PDF.
- I38–I44 must link labels and seals, both handover accounts, count, weight, condition, evidence, receipt holds, discrepancy resolution, location and expiry. Demonstrate dispatch of 24 cartons and receipt of 23 without closing the gap.
- I45–I51 cover parallel INP/FIR and ASO proceedings, evidence, external adjudication, appeals and line-level outcomes. I52–I61 cover lawful disposal exceptions, valuation, auction, payment, release, destruction, allocation and closeout.
- I62–I66 cover filterable reporting, export controls, Collector overview, sourced guidance, deadlines, alerts and access regression. Verify applicable FBR rules and local instructions before each workflow. I67–I71 are illustrations only. Recheck dependencies before acceptance. No digital signing, code collection, OCR, camera, offline sync or external integration is enabled.

## Collector reporting continuation

[Collector and Control Room plan](collector-reporting.md). I75 is committed as a review candidate. Access, filters, exports and geographic cautions are recorded in the plan and review log. Local backend and browser checks pass. GitHub main is verified; Render still needs deployment verification. The [GitHub deploy workflow](render-setup.md#github-triggered-deployment) requires a regenerated `RENDER_DEPLOY_HOOK_URL` repository secret. Owner acceptance remains open. I75 adds migrations only, with no seed rows or accounts required.

## I31–I37 continuation

Use the [station batch review](increment-reviews.md#i31i37--station-verification-and-outcomes) and [acceptance cases](verification-outcomes.md). Review a station case under **Papers**, **Verification and decisions**, and **History**. Migrate the existing database before opening these pages. Preserve the initial operation classification in intake reporting. A conversion decision records the later seizure stage on the same file. Owner acceptance remains open.

## AI Studio / Codex / Antigravity handoff (28 December 2026)

This repository is worked across **Google AI Studio** (remote container synced via GitHub) and **Codex / Antigravity** (local Ubuntu clone). The 28 December 2026 AI Studio session delivered changes recorded in [increment-reviews.md](increment-reviews.md#28-december-2026--accounts-directory-case-progress--control-room-map-fixes) and [collector-reporting.md](collector-reporting.md#control-room-map-visual-polish-28-dec-2026):

- **Accounts directory**: role summary, employee ID/designation or email, active posting, temporary-password flag, and last sign-in for technical admins (`accounts/views.py`, `templates/directory.html`, `tests/test_accounts.py`).
- **Case progress & stage filters**: 4-stage stepper, readiness bar, draft intake checklist, and pipeline register filters (`templates/case_progress.html`, `cases/services.py`, `cases/views.py`, `templates/case_detail.html`, `templates/case_outcomes.html`, `templates/case_list.html`, `templates/case_filters.html`, `static/theme/workspace.css`, `tests/test_cases.py`).
- **CI formatting**: `ruff format` fixes in `cases/services.py`, `cases/views.py`, `tests/test_accounts.py`, and `tests/test_cases.py`.
- **Control Room map**: UI/UX enhancements and screenshot bug fixes (`templates/station_map.html`, `static/theme/station-map.css`, `static/theme/station-map.js`, `static/build/`).
- **Sandbox preview shim**: `preview-server.js` now serves `/control-room` for AI Studio's Node.js preview pane without affecting Django views or `docs/design-preview.html`.
- **PKR / Rs. million converter & structured Moachko `TTA-007` case (`cases.0006_structured_case_details`)**: dynamic `pkr`/`million` entry (with `DecimalValidator(18, 6)` for fractional millions) and live `unit_rate × quantity` helper (`cases/forms.py`, `static/theme/workspace.js`); `pkr_million`/`pkr_dual` filters (`config/presentation.py`); additive fields `Case.subject`, `reported_at`, `findings`, `statement`, `Party.father_name`, `cnic`, explicit staff roles (`Conductor`, `Seizing officer`, `Assisting staff`, `Sepoy`), `Item.unit_rate`, and `provisional_measurement` (`cases/models.py`, `cases/migrations/0006_structured_case_details.py`, `templates/case_detail.html`, `case_item.html`, `case_paper.html`); `case_progress()` totals (`cases/services.py`, `templates/case_progress.html`, `command.html`); `PETROLEUM` lookup (`cases/demo.py`); `INDUS26-1-A` `MCK/DT/0007` data (`config/presentation_data.py`); and tests (`tests/test_standards.py`, `tests/test_cases.py`, `tests/test_presentation_population.py`). Run `python manage.py makemigrations --check && python manage.py migrate` in the local Ubuntu repo/CI.
- **Indus 25-station focus**: default Collector/Control Room station filter dropdown now lists only `INDUS26-*` (`cases/command.py`); unified tabs (`Indus stations · 25` / conditional `Other stations · N`, hidden when `extra_station_count == 0`); tooltip on `Control Room · <count>`; dry-run-by-default `python manage.py deactivate_sandbox_stations --apply` (`organization/management/commands/deactivate_sandbox_stations.py`) to deactivate `SIM-DES1`, `SIM-MES1`, `SIM-DES2` on local/Render DBs without deleting history.

**Sandbox verification limits**: AI Studio runs Node.js without Django, `pytest`, `ruff`, PostgreSQL, or matching Playwright Chromium binaries. Only `node --check`, `py_compile`, `npm run build`, and preview HTTP checks ran remotely. After pulling from GitHub in the local Ubuntu repository (or before merging in Codex/Antigravity), run:

```sh
python -m ruff check . && python -m ruff format --check .
make check
npx playwright test tests/accounts.spec.js tests/cases.spec.js tests/design.spec.js
```

For local Docker walkthroughs, note that older `docker-compose` v1 binaries on Ubuntu use `docker-compose up -d --build web` (whereas Compose v2 uses `docker compose up -d --build web`).
