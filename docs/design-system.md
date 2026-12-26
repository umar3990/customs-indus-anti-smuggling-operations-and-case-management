# Design system v1

Accepted as the development baseline on 26 December 2026. Use the operating system preference by default.

Open the [interactive preview](design-preview.html) from this checkout. Choose System, Light or Dark. Expand Customize colors to edit the active palette. Reset affects that palette only. Printing uses the original light colors.

## Reuse

- Extend [base.html](../templates/base.html) for application pages. Override the title, heading, content and scripts blocks as needed. Django administration retains its own theme.
- The base loads [tokens](../static/theme/tokens.css), [shared component styles](../static/theme/components.css), [theme logic](../static/theme/theme.js) and [color controls](../static/theme/controls.js). Reuse the panel, primary and badge classes. Pair badges with descriptive text and the appropriate ok, warn or stop class.
- Run `npm run build` after changing source assets. Recollect static files for hosted builds. Personal color changes take effect immediately without rebuilding.
- Use semantic variables such as var(--surface), var(--ink), var(--action) and var(--on-action) in components. Keep the same markup across modes. The [preview stylesheet](design-system.css) illustrates the usage. Its layout selectors are specific to the preview.
- Use Theme.select('system'), Theme.update('action', '#19497c') or Theme.reset() from a settings interface. Update returns feedback and checks configured text and control pairs before accepting a color. Native CSS updates components without a reload. Use Theme.color('action') to read the resolved value.
- Browser storage key ui.theme.v1 contains mode and independent light and dark overrides. Only approved color keys with six-digit hex values are accepted from storage. If storage is blocked, settings apply in memory. These are personal preferences. Shared departmental defaults would require a separate server-side settings store and permissions.

## Verification

Run npm ci, npx playwright install chromium and npm run test:design. The suite exercises five widths from 320 to 1440 pixels, both modes, system changes, keyboard navigation, the receipt dialog, custom colors, persistence, reset and print behavior. Screenshots are generated in test-results/. Run the [browser checks](development.md) against the starter as well. Automated axe scans cover the tested preview and starter states. Before wider rollout review on real tablets, other browser engines and with assistive technology.
