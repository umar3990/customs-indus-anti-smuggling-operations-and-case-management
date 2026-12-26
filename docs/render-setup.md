# Put the demo online with Render

The [Blueprint](../render.yaml) creates the web service and PostgreSQL database together. It generates the secret, connects the database and runs migrations. **Skip manual service creation.** No API key or password needs to be copied.

1. Sign in to the [Render Dashboard](https://dashboard.render.com/) with the GitHub account that has access to this repository. Choose a workspace with an unused free PostgreSQL slot.
2. Click **New → Blueprint**. Connect GitHub if asked. Grant access only to **umar3990/customs-indus-anti-smuggling-operations-and-case-management** and select that repository.
3. Name the Blueprint **customs-indus-demo**, select **main** and keep **render.yaml** at the repository root. Leave automatic sync enabled.
4. Review the proposed changes. Expect **one Free Docker web service and one Free PostgreSQL database**, both in Singapore. If Render proposes a charge or changes to an existing resource, stop and review. Otherwise click **Deploy Blueprint**.
5. When **customs-indus-demo** shows **Live**, open its HTTPS URL. Expect the sign-in page. The Blueprint creates no user accounts. The local review account does not transfer to Render. Append **/health/** to the URL and confirm **Ready**. Bookmark the service URL.

**Future updates** — Pushes to main deploy automatically. Local edits stay local until pushed. Check the service’s **Events** and **Logs** if a deploy fails. Share only redacted errors.

**Demo only** — The URL is public. Use fictional data. Free web services sleep after 15 idle minutes and local uploads can disappear. Free PostgreSQL expires after **30 days**. Set a reminder for day 25 to export needed data or review an upgrade.

[Render Blueprint instructions](https://render.com/docs/infrastructure-as-code) · [Free plan limits](https://render.com/docs/free)
