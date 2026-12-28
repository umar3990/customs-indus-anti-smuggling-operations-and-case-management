# Collector reporting · I75 · I62–I64 intake slice

The owner requested an early operational dashboard for current intake and shifts. Later lifecycle dependencies and acceptance remain open.

## Requirements

Use the current submitted intake register for default performance figures. Present detention and seizure goods separately from independently detained and seized conveyances. Distinguish incomplete values and unknown coverage. Show the source rows for station, shift and category comparisons. Limit access to collectorate-wide users with both case and shift oversight. Preserve restricted case filtering.

FBR [SRO 901(I)/2023](https://download1.fbr.gov.pk/SROs/2023711137141083SRO901-2023.pdf) illustrates a monthly seizure statement for the agencies it covers. [FBR enforcement reporting](https://fbr.gov.pk/pr/customs-enforcement-quetta-in-multiple-anti-s/174474) describes goods, vehicles and valuation. Neither establishes an Indus shift format. This is an internal proposal. Validate periods, recipients, approved valuation basis and signatures with the department. No forecast, checkpoint effectiveness or verified geography is inferred.

## Acceptance

1. Filter periods in Pakistan time including day, previous day, week, month, quarter, year, July–June financial year and custom dates. Group overnight cases by shift start. Retain unscheduled events.
2. Count distinct visible cases and total line estimates once. Filter by region, station, shift, operation, intake stage and category. Vehicle decisions are independent of cargo. Surface missing values.
3. Compare accepted reports and visible submissions by shift. Distinguish confirmed zero, absent reports, differences, late entry and unscheduled activity. Provide station and case navigation, activity diagram and contextual help.
4. Scope the screen, grouped PDF and spreadsheet-readable CSV identically. Record access without case details. Retain non-official markings.

## Tests

1. Check overnight boundaries, invalid dates and fiscal rollover.
2. Exercise multiple items and vehicles, missing amounts, restricted cases, drafts and category subsets.
3. Check zero and missing reports, discrepancy and navigation. Inspect mobile and desktop in both themes.
4. Check denied URLs, totals and PDF branding, spreadsheet safety, audit and revocation. Later custody, adjudication, disposal and actual assessed or paid values remain in their original increments.

## I75 Control Room map

Requirement: map the existing scoped station report on desktop and keep its station directory usable on phones and when basemap tiles are unavailable. Further Collector dashboard design is deferred by owner request.

Acceptance: preserve dashboard filters in both directions; show explicitly illustrative positions only for known rehearsal stations; list unlocated stations; select counts, goods estimates or vehicle estimates; distinguish reporting gaps from confirmed zero; open the station's filtered register and restore the camera on return. Support tilt, rotation and fullscreen. Use the existing report permissions and PKT dates.

Test cases: open the two views with region and stage filters, inspect each marker and directory entry against the register, switch metric, navigate back, then repeat on mobile and with the basemap unavailable. No live coordinates, new accounts or data migration are needed. OpenFreeMap provides the public basemap. Only public tile requests leave the browser; station overlays come from the authorized report.

Local verification: 89 backend tests passed. The four final dashboard browser scenarios passed at 360 and 1280 pixels in light and dark. With basemap requests blocked, the directory remained usable, desktop markers opened the scoped case register, and Back restored the vehicle measure. The two public style documents resolved separately. Review the live tile appearance and the synthetic positions with the owner before acceptance.

The Control Room connects mapped rehearsal stations north to south with a curved illustrative alignment. A moving point indicates flow direction on desktop. Reduced-motion preferences leave the line stationary. Station and region selections can be cleared together while keeping the reporting period and measure filters.

### Full Indus corridor

Show the 25 public register entries independently of report filters. Arrange the dots along a schematic river derived from the supplied visual reference; actual locations and downstream sequence remain unverified. Match a reporting unit only by the exact uppercase reference key (for example INDUS26-6-A). The existing SIM units remain in the Reporting units layer. Compare unknown, zero and positive values separately. Review pointer, keyboard and touch selection, reduced motion, and both map layers.

The corridor layer now opens first. Mobile and WebGL fallback use the same 25 references on a winding diagram. Hover, focus or tap a dot to inspect it. Marker hue, glow radius and pulse opacity reflect the selected measure. Unlinked references have hollow rings. Reduced motion disables pulses. The reference image was reviewed privately and is excluded from deployment.

### Headquarters shift statement

The owner supplied a private shift statement. Use its twelve column roles and station sections for a primary headquarters report covering every public Indus station reference. Accept when the screen, PDF and CSV share the same scoped rows; a case appears under its linked station and duty, confirmed nil requires a filed zero return, and absent coverage is explicit. Test against one linked case and the other 24 references. Keep identifying details and operational entries from the sample out of source, fixtures and exports. Fields without a dedicated recorded source remain unavailable.

### Control Room map visual polish (28 Dec 2026)

- Added card header legend (`.station-map-head`, `.station-map-legend`), `#station-selector` bottom quick-select cards, staggered radar pulse rings scaled by `--pin-speed` and `--pin-spread`, zoom-gated `.pin-tag` labels (`>= 6.8` on corridor, hover/focus/selected otherwise), disabled scroll-wheel hijacking (`scrollZoom: false`), dark/light MapLibre control/popup theming, and an offline `pakistan-boundary` outline with `#0b1220` / `#eaf0f6` fallback canvas.
- Resolved visual issues spotted in local screenshots:
  - Locked MapLibre `.station-pin.maplibregl-marker` to `position: absolute; left: 0; top: 0;` without `transform` transitions (fixing markers stacking vertically down off the river into the ocean/Antarctica).
  - Reset `<summary class="maplibregl-ctrl-attrib-button">` to `24×24px` (`background-repeat: no-repeat`, dark-mode icon invert, proper compact-show padding) and overrode global `:hover` / `[aria-pressed=true]` button rules from `components.css`.
  - Bounded zoom/pan (`minZoom: 4.2`, `maxBounds: [[52, 18], [86, 42]]`, `renderWorldCopies: false`) and restricted the hand-drawn `pakistan-boundary` overlay to offline fallback only (`!style.layers.length`) so OpenFreeMap borders stay unobstructed when tiles load.
  - Constrained `.station-map` grid width (`minmax(0, 1fr)`) and `.corridor-track` overflow for `360px` mobile layouts, and fixed `"1 case"` / `"N cases"` singular/plural copy.
- Remaining verification: `npm run build` and `node --check` passed in the AI Studio sandbox; live Django/Playwright regression (`tests/cases.spec.js`) and local Docker rebuild (`docker-compose up -d --build web` or `docker compose up -d --build web`) remain to be run locally after pulling from GitHub.
