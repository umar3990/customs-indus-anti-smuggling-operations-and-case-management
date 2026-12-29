// Zero-dependency static preview server for AI Studio's Node.js container.
// Serves the Control Room map preview alongside the repository's docs/design-preview.html,
// static/, and Assets/ without modifying any Django/Python files or dependencies.

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = __dirname;
const PORT = Number(process.env.PORT || 3000);
const ALLOWED_PREFIXES = ['/docs/design-preview.html', '/docs/design-system.css', '/static/', '/Assets/'];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.json': 'application/json; charset=utf-8',
};

const STATION_ACTIVITY = new Map([
  ['INDUS26-6-A', { pk: 11, cases: 1, goods: 279000, transport: 650000, gaps: 0, zero: 18, diffs: 0 }],
  ['INDUS26-6-B', { pk: 12, cases: 2, goods: 845000, transport: 1200000, gaps: 0, zero: 14, diffs: 0 }],
  ['INDUS26-6-C', { pk: 13, cases: 3, goods: 1920000, transport: 2450000, gaps: 0, zero: 9, diffs: 0 }],
  ['INDUS26-6-D', { pk: 14, cases: 2, goods: 510000, transport: 0, gaps: 0, zero: 15, diffs: 0 }],
  ['INDUS26-6-E', { pk: 15, cases: 3, goods: 1430000, transport: 980000, gaps: 0, zero: 11, diffs: 0 }],
  ['INDUS26-4-A', { pk: 16, cases: 3, goods: 2650000, transport: 3100000, gaps: 0, zero: 8, diffs: 1 }],
  ['INDUS26-4-B', { pk: 17, cases: 2, goods: 691440, transport: 0, gaps: 0, zero: 17, diffs: 0 }],
  ['INDUS26-4-F', { pk: 18, cases: 5, goods: 4820000, transport: 3900000, gaps: 1, zero: 6, diffs: 2 }],
  ['INDUS26-3-C', { pk: 19, cases: 4, goods: 3150000, transport: 1750000, gaps: 1, zero: 7, diffs: 1 }],
  ['INDUS26-1-A', { pk: 20, cases: 1, goods: 4120000, transport: 8000000, gaps: 0, zero: 12, diffs: 0, note: 'Oil Tanker TTA-007 · 13,500 L Iranian Petrol (pending dip)' }],
  ['INDUS26-1-B', { pk: 21, cases: 6, goods: 5400000, transport: 4200000, gaps: 2, zero: 4, diffs: 2 }],
]);

const REPORTING_UNITS = [
  { pk: 1, code: 'SIM-DES1', name: 'River Gate', cases: 4, goods: 3150000, transport: 1750000, gaps: 1, zero: 7, diffs: 1, cat: 'Textiles & yarn', cells: [['Morning', 2], ['Afternoon', 1], ['Night', 1]] },
  { pk: 2, code: 'SIM-MES1', name: 'Indus Junction', cases: 2, goods: 845000, transport: 1200000, gaps: 0, zero: 12, diffs: 0, cat: 'Electronics', cells: [['Morning', 1], ['Afternoon', 1], ['Night', 0]] },
  { pk: 3, code: 'SIM-DES2', name: 'South Depot', cases: 0, goods: 0, transport: 0, gaps: 2, zero: 8, diffs: 0, cat: '', cells: [['Morning', 0], ['Afternoon', 0], ['Night', 0]] },
];

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function pkr(amount) {
  const num = Number(amount || 0);
  const base = `PKR ${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  return num >= 1000000 ? `${base} (Rs. ${(num / 1000000).toFixed(2)} million)` : base;
}

function loadCorridorStations() {
  const csvPath = path.join(ROOT, 'reference', 'station_mentions.csv');
  const lines = fs.readFileSync(csvPath, 'utf8').trim().split(/\r?\n/).slice(1);
  const groups = { '6': 0, '4': 1, '3': 2, '1': 3 };
  return lines
    .map((line) => {
      const [source_id, table_row, entry, kind, display_name] = line.split(',');
      return { source_id, table_row, entry, kind, display_name, code: `${source_id.toUpperCase()}-${table_row}-${entry.toUpperCase()}` };
    })
    .filter((row) => row.source_id === 'indus26')
    .sort((a, b) => (groups[a.table_row] ?? 4) - (groups[b.table_row] ?? 4) || a.entry.localeCompare(b.entry));
}

const CORRIDOR_STATIONS = loadCorridorStations();

function renderControlRoomPreview(reportingLayer) {
  const directoryRows = reportingLayer
    ? REPORTING_UNITS.map(
        (site) => `<details data-station="${escapeHtml(site.code)}" data-name="${escapeHtml(site.name)}" data-cases="${site.cases}" data-goods="${site.goods}" data-vehicles="${site.transport}" data-gaps="${site.gaps}" data-differences="${site.diffs}">
          <summary>${escapeHtml(site.name)} · ${site.cases} cases</summary>
          <p class="station-location"></p>
          <p>Goods ${pkr(site.goods)} · Vehicles ${pkr(site.transport)} · 0 valuation gaps</p>
          <p>${site.gaps} missing returns · ${site.zero} confirmed zero returns · ${site.diffs} discrepancies</p>
          <p>Leading goods category · ${escapeHtml(site.cat || 'No matching inventory')}</p>
          <p>${site.cells.map(([shift, count]) => `${shift} · ${count}`).join(' &nbsp; ')}</p>
          <a href="#station-map-title">View station cases</a>
        </details>`
      ).join('')
    : CORRIDOR_STATIONS.map((ref, idx) => {
        const st = STATION_ACTIVITY.get(ref.code);
        const attrs = st
          ? ` data-cases="${st.cases}" data-goods="${st.goods}" data-vehicles="${st.transport}" data-gaps="${st.gaps}" data-differences="${st.diffs}"`
          : '';
        const body = st
          ? `<p>${st.cases} visible case${st.cases === 1 ? '' : 's'} · Goods ${pkr(st.goods)} · Vehicles ${pkr(st.transport)}</p>
             ${st.note ? `<p>${escapeHtml(st.note)}</p>` : ''}
             <p>${st.gaps} missing returns · ${st.zero} confirmed zero returns · ${st.diffs} discrepancies</p>
             <a href="#station-map-title">View station cases</a>`
          : '<p>No linked report in this selection.</p>';
        return `<details data-corridor-index="${idx}" data-station="${escapeHtml(ref.code)}" data-name="${escapeHtml(ref.display_name)}"${attrs}>
          <summary>${escapeHtml(ref.display_name)}</summary>
          <p>${escapeHtml(ref.kind)} · Public reference · ${escapeHtml(ref.code)}</p>
          ${body}
        </details>`;
      }).join('');

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Control Room Map · Customs Indus</title>
  <link rel="stylesheet" href="/static/build/theme/tokens.css">
  <link rel="stylesheet" href="/static/build/theme/components.css">
  <link rel="stylesheet" href="/static/build/theme/portal.css">
  <link rel="stylesheet" href="/static/build/theme/workspace.css">
  <link rel="stylesheet" href="/static/build/maplibre-gl.css">
  <link rel="stylesheet" href="/static/build/theme/station-map.css">
  <script src="/static/build/theme/theme.js"></script>
  <script defer src="/static/build/theme/portal.js"></script>
</head>
<body class="app-shell limited">
  <a class="skip-link" href="#content">Skip to main content</a>
  <header class="app-header">
    <div class="institution">
      <img src="/static/build/customs.png" width="64" height="43" alt="Pakistan Customs">
      <div><strong>Customs Indus</strong><span>Pakistan Customs</span></div>
    </div>
    <div class="app-tools">
      <img class="fbr-mark" src="/static/build/fbr.png" width="80" height="43" alt="FBR">
      <div class="government"><small>Government of Pakistan</small><strong>Federal Board of Revenue</strong></div>
      <div class="tool-actions">
        <button id="mode" class="icon ml-auto" type="button" hidden>
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <path class="moon" d="M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z"/>
            <g class="sun"><circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/></g>
          </svg>
        </button>
        <button type="button" class="exit" onclick="location.href='/docs/design-preview.html'">Design preview</button>
      </div>
    </div>
  </header>
  <main class="workspace" id="content" tabindex="-1">
    <div class="workspace-tools">
      <div class="location">Interactive preview · Synthetic sample activity</div>
    </div>
    <div class="command">
      <div class="links justify-between">
        <div>
          <h1>Control Room</h1>
          <p class="meta">Indus Collectorate · Operations and shift returns · PKT (Preview with synthetic data)</p>
        </div>
      </div>
      <section class="panel station-map" aria-labelledby="station-map-title">
        <div class="station-map-head">
          <div>
            <h2 id="station-map-title">Reported station activity</h2>
            <p class="meta">Reporting period · Last 7 days. Positions follow an illustrative Indus corridor.</p>
          </div>
          <div class="station-map-legend" aria-label="Activity key">
            <span class="map-key no-report">No linked report</span>
            <span class="map-key zero">Zero visible activity</span>
            <span class="map-key active">Activity</span>
            <span class="map-key high">Higher activity</span>
          </div>
        </div>
        <nav class="reference-tabs" aria-label="Station map layers">
          <a href="/control-room#station-map-title"${!reportingLayer ? ' aria-current="page"' : ''}>Indus corridor · ${CORRIDOR_STATIONS.length}</a>
          <a href="/control-room?map_layer=reporting#station-map-title"${reportingLayer ? ' aria-current="page"' : ''}>Reporting units</a>
        </nav>
        <div class="station-map-tools" hidden>
          <label>Marker measure <select id="map-measure"><option value="cases">Reported cases</option><option value="goods">Goods estimate · PKR</option><option value="vehicles">Vehicle estimate · PKR</option></select></label>
          <div class="station-map-actions">
            <button type="button" id="map-tilt">Tilt view</button>
            <button type="button" id="map-fit">Fit stations</button>
          </div>
          <p class="station-map-hint">Larger radar rings indicate higher values in this selection. Select a pin or station card to inspect returns.</p>
        </div>
        <div id="station-map-canvas" hidden aria-label="Station activity map"></div>
        ${!reportingLayer ? `<div id="corridor-diagram">
          <div class="corridor-track"><svg viewBox="0 0 400 700" preserveAspectRatio="none" aria-hidden="true"><path d="M345 24 C355 52 275 48 280 85 S302 132 258 162 S228 205 242 240 S192 281 205 325 S167 365 178 405 S147 445 135 478 S85 505 99 540 S139 578 103 610 S89 642 51 676"/></svg></div>
          <div class="corridor-info" aria-live="polite">Select a station dot to inspect its reporting status.</div>
        </div>` : ''}
        <div id="station-selector" class="station-selector" hidden aria-label="Station quick selector"></div>
        <p class="meta" id="map-status" role="status"></p>
        <label class="station-search-label">Find a station <input type="search" id="station-search" placeholder="Station name or code"></label>
        <div id="station-directory" data-layer="${reportingLayer ? 'reporting' : 'corridor'}">${directoryRows}</div>
      </section>
    </div>
  </main>
  <script defer src="/static/build/theme/station-map.js" data-library="/static/build/maplibre-gl.js"></script>
</body>
</html>`;
}

const server = http.createServer((req, res) => {
  let parsed;
  try {
    parsed = new URL(req.url || '/', 'http://localhost');
  } catch {
    res.writeHead(400);
    return res.end('Bad request');
  }
  const urlPath = decodeURIComponent(parsed.pathname);

  if (urlPath === '/' || urlPath === '/index.html') {
    res.writeHead(302, { Location: '/control-room' });
    return res.end();
  }

  if (urlPath === '/control-room' || urlPath === '/control-room/') {
    const reporting = parsed.searchParams.get('map_layer') === 'reporting';
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    return res.end(renderControlRoomPreview(reporting));
  }

  if (urlPath === '/health' || urlPath === '/health/') {
    res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
    return res.end('Ready (Control Room & design preview)');
  }

  const allowed = ALLOWED_PREFIXES.some((prefix) => urlPath === prefix || urlPath.startsWith(prefix));
  if (!allowed) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    return res.end('Not found');
  }

  const resolved = path.resolve(ROOT, '.' + urlPath);
  if (!resolved.startsWith(ROOT + path.sep)) {
    res.writeHead(403);
    return res.end('Forbidden');
  }

  fs.stat(resolved, (err, stat) => {
    if (err || !stat.isFile()) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Not found');
    }
    const ext = path.extname(resolved).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    fs.createReadStream(resolved).pipe(res);
  });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Customs Indus preview listening on http://0.0.0.0:${PORT}/control-room`);
});
