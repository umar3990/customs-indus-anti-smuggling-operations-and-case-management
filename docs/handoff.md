# Developer and AI handoff

Start with [current status](status.md), the [tracker](increments.md) and the latest [review](increment-reviews.md). Read [AGENTS.md](../AGENTS.md) and [engineering conventions](../CONTRIBUTING.md). Check `git status -sb` and `git log -3 --oneline` before editing. Treat tracker decisions as authoritative if a historical note below is superseded.

## Resume after I01

The owner is preparing an independent Collector presentation without departmental validation. Keep the supplied FBR and Pakistan Customs branding, a visible independent-use notice and fictional data. See the [design system](design-system.md). Never request government credentials or commit local accounts, secrets, private documents or raw inbox contents.

- The [requirements blueprint](../Assets/customs-indus-master-requirements-and-system-blueprint.md) defines scope. The [master plan](master-development-plan.md) defines presentation commitments. Use the [scope index](traceability.md) to find relevant sections. Staff records support assignments and historical case attribution. HR processes are outside scope.
- The tracker covers 74 delivery increments in 11 checkpoints. I01–I66 are working targets, I67–I71 cover previews and future options, and I72–I74 cover presentation readiness. I00 is a separate open requirements review. The owner chose I01 first.
- Commit `a8099b6` delivered [I01](I01.md). All four criteria and six cases passed locally, with 24 Python and 18 Chromium tests. [GitHub Actions passed](https://github.com/umar3990/customs-indus-anti-smuggling-operations-and-case-management/actions/runs/51959843699). The owner approved the appearance. Functional confirmation, physical-device checks and hosted verification remain open. Record the owner's explicit decision before counting I01 as confirmed.
- Next proposed feature is [I02 account and session controls](increments.md#I02). Obtain authorization before implementation. Review deactivation of existing sessions, profile editing and absence of public registration. Keep permission enforcement and activity history tracked under I03 and I04.
- Separate local work at the I01 handoff changed Render automation, Docker startup, Compose, release CI and related documentation. Those changes were excluded from `a8099b6`. A fresh clone cannot recover them. Coordinate with the owner of that checkout before resuming deployment work. The Render account was reported set up. Service connection, database state and live deployment are unverified. See the [published setup](render-setup.md).

## Reproduce the review

Use [Docker setup](../README.md#local-start) for a walkthrough or [native setup](development.md) for tests. Use a disposable local database. No prior session files are required. For Docker, create an ordinary active user through Django administration with staff and superuser disabled. For native browser tests, in a second activated terminal using the same local database and environment, run the following once on a fresh database.

```sh
export I01_USER=demo-reviewer
export I01_PASSWORD="$(openssl rand -hex 24)"
python manage.py shell -c 'import os; from django.contrib.auth import get_user_model; get_user_model().objects.create_user(os.environ["I01_USER"], password=os.environ["I01_PASSWORD"])'
make check
npx playwright test tests/browser.spec.js tests/design.spec.js
unset I01_PASSWORD
```

For an existing disposable account supply its current password privately and skip creation. For manual review choose your own temporary password through local administration. Visit [/](http://127.0.0.1:8000/), verify the sign-in redirect, sign in, reload, check identity and absence of an administration shortcut, then sign out and try Back. Check [readiness](http://127.0.0.1:8000/health/) separately. Follow [TC01–TC06](I01.md) for the full checks.

## Delivery agreement

For each authorized increment review the [public research inventory](development-plan.md) and verify relevant current FBR and Customs instructions, amendments and applicability. Record source, date, unresolved conflicts and assumptions. Keep unverified rules provisional. Preserve every planned feature and its agreed presentation classification.

Write requirements, show the owner measurable acceptance criteria, then write linked test cases before implementation. Show revised criteria whenever they change. For fixes and documentation also state the checks up front. Report each result and gap at delivery. Update the tracker, review log, status and area summary when decisions change. Keep durable decisions in the repository and avoid duplicating unchanged research.

## Publishing

Push only when authorized. Use your own GitHub account with repository write access and a registered SSH key. The verified method uses SSH directly. The previous HTTPS OAuth credential lacked workflow permission. Each new clone needs its own push configuration. Verify the repository identity first.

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
