# Developer and AI handoff

Start with [current status](status.md), the [tracker](increments.md) and the latest [review](increment-reviews.md). Read [AGENTS.md](../AGENTS.md) and [engineering conventions](../CONTRIBUTING.md). Check `git status -sb` and `git log -3 --oneline` before editing. Treat tracker decisions as authoritative if a historical note below is superseded.

## Next session

Use the [component registry](component-registry.md) for new screens. [Shared standards](application-standards.md) S01–S03 cover forms, lists and presentation. See the [review log](increment-reviews.md#shared-portal-standards).

The owner authorized publishing the responsive workspace, shared pagination and S01–S03. Local checks passed with 68 backend and 22 browser tests. No new deployment data, keys or migrations are required. Hosted verification and owner review remain open.

Next planned work is [I15 — Shift calendar](increments.md#I15). Before editing, check the applicable official sources, distinguish verified requirements from assumptions, and present acceptance criteria and tests for expected reporting stations, overnight shifts and both sides of the local cutoff. Obtain owner authorization to implement. Keep I16 and later work separate unless explicitly batched.

## Resume after I12–I14

The owner is preparing an independent Collector presentation without departmental validation. Keep the supplied FBR and Pakistan Customs branding, a visible independent-use notice and fictional data. See the [design system](design-system.md). Never request government credentials or commit local accounts, secrets, private documents or raw inbox contents.

- The [requirements blueprint](../Assets/customs-indus-master-requirements-and-system-blueprint.md) defines scope. The [master plan](master-development-plan.md) defines presentation commitments. Use the [scope index](traceability.md) to find relevant sections. Staff records support assignments and historical case attribution. HR processes are outside scope.
- The tracker covers 74 delivery increments in 11 checkpoints. I01–I66 are working targets, I67–I71 cover previews and future options, and I72–I74 cover presentation readiness. I00 is a separate open requirements review. The owner chose I01 first.
- Commit `a8099b6` delivered [I01](I01.md). All four criteria and six cases passed locally, with 24 Python and 18 Chromium tests. [GitHub Actions passed](https://github.com/umar3990/customs-indus-anti-smuggling-operations-and-case-management/actions/runs/51959843699). The owner confirmed I01 and authorized I02.
- [I02 account and session controls](I02.md) was [confirmed by the owner](increment-reviews.md#i02-confirmation). Use the branded directory as a superuser. The display-only account label is superseded by a linked officer’s current posting.
- [I03–I05](I03-I05.md) await [owner review](increment-reviews.md#i03-i05-r01). Grant directory or activity viewing through Roles and permissions and Assign access. Office labels confer no authority. No new Render secrets or seed accounts. See I06–I11 for current posting scope.
- The [Render setup](render-setup.md) covers the existing Blueprint and the Docker startup repair. Check GitHub Actions, Blueprint sync and the deployed revision before confirming hosted readiness.

[I05a](I05a.md) adds optional demo provisioning. Only the public key and sealed hashes travel with source. Future developers can prepare new reviewed batches using the public key. Keep prior batch definitions available for fresh installs. Operator-held private files cannot be recovered from Git.

[I06–I11](I06-I11.md) await [review](increment-reviews.md#i06-i11-r01). Explicit organization read or management grants are Collectorate-wide. Other posted officers see their assigned unit, and regional DC duty extends to descendants. Use the shared scope functions in organization/services.py. Verify any future case permissions separately. [I12–I14](I12-I14.md) await [owner review](increment-reviews.md#i12-i14-r01). Public references remain separate from active records. Obtain authorization before I15–I20.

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
