# Design system v1

## Customs Indus identity

Use Government of Pakistan, Federal Board of Revenue, Pakistan Customs and the Indus Collectorate name consistently. Use the supplied emblems without distortion. Reserve the large identity panel for account entry. Use a compact masthead on future operational screens so records and actions take priority. Write for the officer’s task. Keep the independent demonstration notice visible and warn against government credentials before sign-in. Avoid developer labels and service diagnostics. Inspect light and dark layouts on mobile and desktop.

Accepted as the development baseline on 26 December 2026. Use the operating system preference by default.

Open the [interactive preview](design-preview.html) from this checkout. Choose System, Light or Dark. Expand Customize colors to edit the active palette. Reset affects that palette only. Printing uses the original light colors.

## Reuse

- Extend [base.html](../templates/base.html) for application pages. Override the title, content and scripts blocks as needed. Django administration retains its own theme.
- The base loads [tokens](../static/theme/tokens.css), [shared component styles](../static/theme/components.css), [theme logic](../static/theme/theme.js) and [mode switch](../static/theme/portal.js). Reuse the panel, primary and badge classes. Pair badges with descriptive text and the appropriate ok, warn or stop class.
- Run `npm run build` after changing source assets. Recollect static files for hosted builds. Preview color changes take effect immediately without rebuilding.
- Use semantic variables such as var(--surface), var(--ink), var(--action) and var(--on-action) in components. Keep the same markup across modes. The [preview stylesheet](design-system.css) illustrates the usage. Its layout selectors are specific to the preview.
- Use Theme.select('system'), Theme.update('action', '#19497c') or Theme.reset() only in the design preview. Update returns feedback and checks configured text and control pairs before accepting a color. Native CSS updates components without a reload. Use Theme.color('action') to read the resolved value.
- The application reads only the mode from indus.mode.v1. Preview storage key ui.theme.v1 contains mode and independent light and dark overrides. Only approved color keys with six-digit hex values are accepted from storage. If storage is blocked, settings apply in memory. These are personal preferences. Shared departmental defaults would require a separate server-side settings store and permissions.

## Verification

Run npm ci, npx playwright install chromium and npm run test:design. The suite exercises five widths from 320 to 1440 pixels, both modes, system changes, keyboard navigation, the receipt dialog, custom colors, persistence, reset and print behavior. Screenshots are generated in test-results/. Run the [browser checks](development.md) against the starter as well. Automated axe scans cover the tested preview and starter states. Before wider rollout review on real tablets, other browser engines and with assistive technology.

## Page help

Every Customs Indus screen offers optional plain-language guidance for a first-time operator. Register the route in [page help](../config/page_help.py) and reuse the shared [disclosure](../templates/page_help.html). Explain the task, a first step using the actual control names and the effect of the action. Use role-specific wording where access differs. Keep critical warnings, validation and legal restrictions outside the disclosure.

Acceptance checks for new screens include one initially collapsed guide, keyboard and touch operation without leaving the form, readable layouts in both themes, and no instruction to use unavailable actions. Test by entering a value, opening and closing Help, and checking the value and essential warnings remain.

## Authenticated workspace

Extend `templates/workspace.html` and register sections and child routes once in `config/navigation.py`. Keep permissions enforced in views and scope any totals to the same query as their destination. Keep primary navigation in the sidebar at 1000 CSS pixels and above. Below that breakpoint the same links move into a native menu dialog with Escape and focus return. Without scripting the navigation stays in the page. Use local tabs for related subpages, keep help beside the current section and preserve the shared theme tokens.

Review active sections against [USWDS side navigation](https://designsystem.digital.gov/components/side-navigation/), focus against the [WAI dialog pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) and narrow screens against [WCAG reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html). Run the responsive workspace test in tests/accounts.spec.js when changing the shell.

## List pagination

Use `config.pagination.paginate(request, records)` on an authorized, filtered queryset with stable ordering. Render `{% include "pagination.html" with page=rows label="Records" %}` outside any form. Give every list on the same page a unique `key` and accessible label. Pass validated snapshot boundaries as keyword arguments. Filter submissions start at the first page. Paging preserves query filters and other lists. Changing page size resets only the selected list.

Lists of up to ten records hide the controls. Larger lists show a range and page-size selector. Narrow containers use previous and next links with the current page count. Wide containers add numbered links.

## Operational wording and print

Use natural synthetic names, officer designations and task-specific instructions. Reserve “Draft” for an unfinished record. Keep internal reporting targets separate from legal deadlines. Preserve original identifiers and historical attribution. Use the shared A4 letterhead in `templates/case_paper.html` with both supplied emblems, page count, case reference, version and a non-official training notice on every page. Test short and multi-page records. These layouts await departmental validation.

Keep fixed future examples in the collapsible Future workflows panel. Use text and diagrams with no form, upload, link or signature capture. Retain the limits of each preview when adding working features alongside it.
