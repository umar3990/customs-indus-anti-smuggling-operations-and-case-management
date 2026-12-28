// Illustrative positions for the synthetic directory only, in longitude/latitude order.
(() => {
  const locations = new Map([
    ['SIM-DES1', [68.85, 27.70]],
    ['SIM-MES1', [68.40, 26.24]],
    ['SIM-DES2', [68.34, 25.39]],
  ]);
  // Simplified illustrative boundary outline for offline fallback framing.
  const pakistanBoundary = [
    [61.62, 25.18], [61.82, 26.25], [62.78, 27.10], [63.28, 28.05], [62.65, 29.05],
    [60.88, 29.86], [62.45, 29.55], [64.75, 29.55], [66.28, 29.85], [66.35, 30.95],
    [67.75, 31.35], [69.25, 31.95], [70.35, 32.95], [69.92, 34.02], [71.50, 35.15],
    [71.30, 36.85], [73.45, 36.95], [75.05, 37.05], [76.25, 35.85], [77.55, 35.30],
    [76.10, 34.45], [74.40, 34.35], [73.85, 33.40], [74.70, 32.55], [75.35, 32.35],
    [74.60, 31.65], [74.45, 30.80], [73.70, 29.95], [72.30, 29.05], [70.50, 28.05],
    [69.55, 27.35], [70.25, 26.65], [71.08, 25.35], [70.95, 24.45], [68.45, 23.75],
    [67.45, 24.15], [66.98, 24.84], [65.45, 25.20], [63.50, 25.25], [61.62, 25.18],
  ];

  const directory = document.querySelector('#station-directory');
  if (!directory) return;
  const rows = [...directory.querySelectorAll('details')];
  const corridor = directory.dataset.layer === 'corridor';
  // Schematic bends from the visual reference; these are display positions only.
  if (corridor) {
    const bends = [
      [73.3, 35.2], [72.8, 34.9], [72.7, 34.4], [72.2, 34.1], [71.8, 33.7],
      [71.6, 33.1], [71.3, 32.6], [71.4, 32.2], [71.0, 31.7], [70.9, 31.2],
      [70.8, 30.7], [70.6, 30.2], [70.4, 29.7], [70.2, 29.2], [69.7, 28.8],
      [69.3, 28.5], [69.0, 28.0], [68.8, 27.7], [68.3, 27.4], [68.1, 27.0],
      [67.9, 26.6], [68.1, 26.2], [68.4, 25.8], [68.3, 25.3], [67.9, 24.9],
    ];
    rows.forEach((row, i) => {
      const t = (i * (bends.length - 1)) / Math.max(1, rows.length - 1);
      const a = bends[Math.floor(t)];
      const b = bends[Math.min(Math.floor(t) + 1, bends.length - 1)];
      locations.set(row.dataset.station, a.map((v, k) => v + (b[k] - v) * (t % 1)));
    });
  }

  const search = document.querySelector('#station-search');
  const status = document.querySelector('#map-status');
  const canvas = document.querySelector('#station-map-canvas');
  const tools = document.querySelector('.station-map-tools');
  const measure = document.querySelector('#map-measure');
  const tilt = document.querySelector('#map-tilt');
  const selector = document.querySelector('#station-selector');
  const diagram = document.querySelector('#corridor-diagram');
  const wide = matchMedia('(min-width: 900px)');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const library = document.currentScript.dataset.library;
  const diagramPins = [];
  const mapPins = [];
  const allPins = () => [...diagramPins, ...mapPins];
  const cards = new Map();
  let map;
  let popup;
  let loading = false;

  for (const row of rows) {
    const locEl = row.querySelector('.station-location');
    if (locEl) {
      locEl.textContent = locations.has(row.dataset.station)
        ? 'Illustrative station position'
        : 'Awaiting verified coordinates';
    }
    row.addEventListener('toggle', () => {
      if (row.open && map && wide.matches && locations.has(row.dataset.station)) {
        selectStation(row.dataset.station, {fly: true, openPopup: false});
      }
    });
  }

  search.addEventListener('input', () => {
    const term = search.value.trim().toLowerCase();
    for (const row of rows) {
      const haystack = `${row.dataset.name} ${row.dataset.station}`.toLowerCase();
      row.hidden = !haystack.includes(term);
    }
  });

  function buildPin(row, idx) {
    const pin = document.createElement('button');
    pin.type = 'button';
    pin.className = 'station-pin';
    const positions = ['right', 'left', 'bottom'];
    pin.dataset.labelPos = positions[idx % positions.length];

    for (const cls of ['pin-halo', 'pin-ring', 'pin-ring delay', 'pin-core']) {
      const span = document.createElement('span');
      span.className = cls;
      span.setAttribute('aria-hidden', 'true');
      pin.append(span);
    }
    const tag = document.createElement('span');
    tag.className = 'pin-tag';
    tag.setAttribute('aria-hidden', 'true');
    tag.textContent = corridor ? row.dataset.name : row.dataset.station;
    pin.append(tag);
    return pin;
  }

  function showDetails(row, container) {
    container.replaceChildren();
    const heading = document.createElement('strong');
    heading.textContent = row.dataset.name;
    container.append(heading);
    row.querySelectorAll('p,a').forEach(el => container.append(el.cloneNode(true)));
  }

  function paint() {
    const key = measure.value;
    const list = allPins();
    const max = Math.max(1, ...list.map(({row}) => Number(row.dataset[key] || 0)));
    for (const {row, pin} of list) {
      const value = Number(row.dataset[key] || 0);
      const intensity = Math.sqrt(value / max);
      const known = row.dataset[key] !== undefined;
      const level = !known ? 'unknown' : !value ? 'zero' : intensity > 0.7 ? 'high' : 'active';
      pin.dataset.level = level;
      pin.style.setProperty('--pin-spread', `${(4 + 11 * intensity).toFixed(1)}px`);
      pin.style.setProperty('--pin-strength', known ? (0.38 + intensity * 0.52).toFixed(2) : '0.28');
      pin.title = known
        ? `${row.dataset.name} · ${value.toLocaleString()}${key === 'cases' ? (value === 1 ? ' case' : ' cases') : ' PKR'}`
        : `${row.dataset.name} · No linked report`;
      pin.setAttribute('aria-label', pin.title);

      const card = cards.get(row.dataset.station);
      if (card) {
        card.dataset.level = level;
        const countEl = card.querySelector('.station-card-count');
        if (countEl) {
          countEl.textContent = known
            ? `${value.toLocaleString()}${key === 'cases' ? (value === 1 ? ' case' : ' cases') : ' PKR'}`
            : 'No report';
        }
      }
    }
  }

  function clearSelection() {
    for (const {pin} of allPins()) pin.classList.remove('is-selected');
    for (const card of cards.values()) {
      card.classList.remove('is-selected');
      card.setAttribute('aria-pressed', 'false');
    }
  }

  function selectStation(code, {fly = false, openPopup = true} = {}) {
    for (const {row, pin} of allPins()) {
      pin.classList.toggle('is-selected', row.dataset.station === code);
    }
    for (const [cardCode, card] of cards.entries()) {
      const active = cardCode === code;
      card.classList.toggle('is-selected', active);
      card.setAttribute('aria-pressed', active ? 'true' : 'false');
    }
    const targetRow = rows.find(row => row.dataset.station === code);
    const point = locations.get(code);
    if (!targetRow) return;
    if (wide.matches && map && point) {
      if (fly) {
        map.easeTo({
          center: point,
          zoom: Math.max(map.getZoom(), corridor ? 6.6 : 7.4),
          duration: reduced.matches ? 0 : 420,
        });
      }
      if (openPopup) {
        const previous = popup;
        popup = null;
        previous?.remove();
        const card = document.createElement('div');
        showDetails(targetRow, card);
        const nextPopup = new maplibregl.Popup({
          maxWidth: '320px',
          offset: 14,
          closeOnClick: false,
          focusAfterOpen: false,
        })
          .setLngLat(point)
          .setDOMContent(card)
          .addTo(map);
        nextPopup.on('close', () => {
          if (popup === nextPopup) {
            popup = null;
            clearSelection();
          }
        });
        popup = nextPopup;
      }
    } else if (diagram) {
      showDetails(targetRow, diagram.querySelector('.corridor-info'));
    }
  }

  function buildSelector() {
    if (!selector) return;
    const items = corridor
      ? rows.filter(row => row.dataset.cases !== undefined)
      : rows.filter(row => locations.has(row.dataset.station));
    const displayRows = items.length ? items.slice(0, 6) : rows.slice(0, 5);
    selector.replaceChildren();
    cards.clear();
    if (!displayRows.length) {
      selector.hidden = true;
      return;
    }
    selector.hidden = false;
    for (const row of displayRows) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'station-card';
      btn.setAttribute('aria-pressed', 'false');

      const top = document.createElement('span');
      top.className = 'station-card-top';
      const codeWrap = document.createElement('span');
      codeWrap.className = 'station-card-code';
      const dot = document.createElement('span');
      dot.className = 'station-card-dot';
      dot.setAttribute('aria-hidden', 'true');
      const codeText = document.createElement('span');
      codeText.textContent = row.dataset.station;
      codeWrap.append(dot, codeText);

      const count = document.createElement('span');
      count.className = 'station-card-count';
      const caseTotal = Number(row.dataset.cases || 0);
      count.textContent = row.dataset.cases !== undefined
        ? `${caseTotal.toLocaleString()}${caseTotal === 1 ? ' case' : ' cases'}`
        : 'No report';
      top.append(codeWrap, count);

      const name = document.createElement('span');
      name.className = 'station-card-name';
      name.textContent = row.dataset.name;

      const meta = document.createElement('span');
      meta.className = 'station-card-meta';
      const gaps = Number(row.dataset.gaps || 0);
      const diffs = Number(row.dataset.differences || 0);
      meta.textContent = row.dataset.cases !== undefined
        ? `${gaps} missing · ${diffs} discrepancies`
        : 'Public corridor reference';

      btn.append(top, name, meta);
      btn.addEventListener('click', () => selectStation(row.dataset.station, {fly: true, openPopup: true}));
      selector.append(btn);
      cards.set(row.dataset.station, btn);
    }
  }

  function fit() {
    const points = rows.map(row => locations.get(row.dataset.station)).filter(Boolean);
    if (!points.length) return;
    const bounds = new maplibregl.LngLatBounds();
    points.forEach(point => bounds.extend(point));
    map.fitBounds(bounds, {padding: 72, maxZoom: 9, duration: 0});
  }

  // A curved rehearsal alignment through the mapped stations, ordered downstream.
  function riverPath() {
    const points = rows.map(row => locations.get(row.dataset.station)).filter(Boolean)
      .sort((a, b) => b[1] - a[1]);
    const path = points.slice(0, 1);
    for (let i = 1; i < points.length; i++) {
      const [x, y] = points[i - 1];
      const [dx, dy] = [points[i][0] - x, points[i][1] - y];
      for (let step = 1; step <= 32; step++) {
        const t = step / 32;
        const bend = Math.sin(t * Math.PI * 2) * Math.sin(t * Math.PI) * 0.10;
        path.push(step === 32 ? points[i] : [x + dx * t - dy * bend, y + dy * t + dx * bend]);
      }
    }
    return path;
  }

  const river = riverPath();
  function withRiver(style) {
    const infoColor = getComputedStyle(canvas).getPropertyValue('--info').trim() || '#164e87';
    const actionColor = getComputedStyle(canvas).getPropertyValue('--action').trim() || '#006747';
    const dark = document.documentElement.dataset.theme === 'dark';
    const offlineFallback = !style.layers.length;
    const sources = {...style.sources};
    const layers = offlineFallback
      ? [{id: 'map-backdrop', type: 'background', paint: {'background-color': dark ? '#0b1220' : '#eaf0f6'}}]
      : [...style.layers];
    if (offlineFallback) {
      sources['pakistan-boundary'] = {
        type: 'geojson',
        data: {type: 'Feature', geometry: {type: 'Polygon', coordinates: [pakistanBoundary]}},
      };
      layers.push(
        {
          id: 'pakistan-boundary-fill',
          type: 'fill',
          source: 'pakistan-boundary',
          paint: {'fill-color': infoColor, 'fill-opacity': dark ? 0.12 : 0.06},
        },
        {
          id: 'pakistan-boundary-glow',
          type: 'line',
          source: 'pakistan-boundary',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': infoColor, 'line-width': 7, 'line-opacity': dark ? 0.28 : 0.16, 'line-blur': 3},
        },
        {
          id: 'pakistan-boundary-line',
          type: 'line',
          source: 'pakistan-boundary',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': infoColor, 'line-width': 2, 'line-opacity': 0.85},
        }
      );
    }
    if (river.length >= 2) {
      sources['station-river'] = {
        type: 'geojson',
        data: {type: 'LineString', coordinates: river},
      };
      layers.push(
        {
          id: 'station-river-bank',
          type: 'line',
          source: 'station-river',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': infoColor, 'line-width': 11, 'line-opacity': dark ? 0.28 : 0.2},
        },
        {
          id: 'station-river-flow',
          type: 'line',
          source: 'station-river',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {
            'line-color': actionColor,
            'line-width': 3,
            'line-opacity': 0.9,
            'line-dasharray': [2.2, 1.6],
          },
        }
      );
    }
    return {...style, sources, layers};
  }

  function syncTagVisibility() {
    if (!map) return;
    canvas.classList.toggle('show-pin-tags', !corridor || map.getZoom() >= 6.8);
  }

  if (corridor && diagram) {
    const path = diagram.querySelector('path');
    rows.forEach((row, i) => {
      const point = path.getPointAtLength((path.getTotalLength() * i) / Math.max(1, rows.length - 1));
      const pin = buildPin(row, i);
      pin.style.left = `${point.x / 4}%`;
      pin.style.top = `${point.y / 7}%`;
      const activate = () => selectStation(row.dataset.station, {fly: false, openPopup: false});
      pin.addEventListener('pointerenter', activate);
      pin.addEventListener('focus', activate);
      pin.addEventListener('click', activate);
      diagram.querySelector('.corridor-track').append(pin);
      diagramPins.push({row, pin});
    });
    buildSelector();
    paint();
    measure.addEventListener('change', paint);
  }

  async function show() {
    if (diagram) diagram.hidden = wide.matches;
    canvas.hidden = !wide.matches;
    tools.hidden = !wide.matches && !corridor;
    if (!wide.matches) return;
    if (map) {
      map.resize();
      return;
    }
    if (loading) return;
    loading = true;
    try {
      await new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = library;
        script.onload = resolve;
        script.onerror = reject;
        document.head.append(script);
      });
      const style = () =>
        'https://tiles.openfreemap.org/styles/' +
        (document.documentElement.dataset.theme === 'dark' ? 'dark' : 'liberty');
      map = new maplibregl.Map({
        container: canvas,
        style: withRiver({version: 8, sources: {}, layers: []}),
        center: [69.5, 30.2],
        zoom: 5.2,
        minZoom: 4.2,
        maxZoom: 14,
        maxBounds: [[52, 18], [86, 42]],
        renderWorldCopies: false,
        scrollZoom: false,
        transformRequest: url => ({url, referrerPolicy: 'no-referrer'}),
      });
      map.addControl(new maplibregl.NavigationControl({visualizePitch: true}), 'top-left');
      map.addControl(new maplibregl.FullscreenControl(), 'top-right');
      map.on('error', () => {
        status.textContent = 'Basemap unavailable or incomplete. Use the station directory below.';
      });
      map.on('zoom', syncTagVisibility);
      map.on('zoomend', syncTagVisibility);
      map.on('click', () => {
        const current = popup;
        popup = null;
        current?.remove();
        clearSelection();
      });
      let styleRequest = 0;
      async function loadBasemap() {
        const request = ++styleRequest;
        try {
          const response = await fetch(style(), {referrerPolicy: 'no-referrer'});
          if (!response.ok) throw new Error('Basemap unavailable');
          const data = await response.json();
          if (request === styleRequest) {
            map.setStyle(withRiver(data));
            status.textContent = '';
          }
        } catch {
          if (request === styleRequest) {
            map.setStyle(withRiver({version: 8, sources: {}, layers: []}));
            status.textContent = 'Basemap unavailable. Station markers and the directory remain available.';
          }
        }
      }
      loadBasemap();
      new MutationObserver(() => requestAnimationFrame(loadBasemap)).observe(document.documentElement, {
        attributes: true,
        attributeFilter: ['data-theme'],
      });

      mapPins.length = 0;
      rows.forEach((row, idx) => {
        const point = locations.get(row.dataset.station);
        if (!point) return;
        const pin = buildPin(row, idx);
        pin.addEventListener('pointerenter', e => {
          if (e.pointerType === 'mouse') selectStation(row.dataset.station, {fly: false, openPopup: true});
        });
        pin.addEventListener('focus', () => selectStation(row.dataset.station, {fly: false, openPopup: true}));
        pin.addEventListener('click', e => {
          e.stopPropagation();
          selectStation(row.dataset.station, {fly: false, openPopup: true});
        });
        new maplibregl.Marker({element: pin}).setLngLat(point).addTo(map);
        mapPins.push({row, pin});
      });

      if (river.length > 1) {
        const dot = document.createElement('span');
        dot.className = 'station-river-current';
        dot.setAttribute('aria-hidden', 'true');
        const current = new maplibregl.Marker({element: dot}).setLngLat(river[0]).addTo(map);
        let timer;
        let position = 0;
        function updateMotion() {
          clearInterval(timer);
          dot.hidden = reduced.matches || !wide.matches || document.hidden;
          if (dot.hidden) return;
          timer = setInterval(() => {
            position = (position + 0.2) % (river.length - 1);
            const i = Math.floor(position);
            const t = position - i;
            current.setLngLat(river[i].map((value, axis) => value + t * (river[i + 1][axis] - value)));
          }, 50);
        }
        reduced.addEventListener('change', updateMotion);
        wide.addEventListener('change', updateMotion);
        document.addEventListener('visibilitychange', updateMotion);
        updateMotion();
      }

      fit();
      syncTagVisibility();
      buildSelector();
      const saved = history.state?.stationCamera;
      if (saved && saved.layer === directory.dataset.layer) {
        map.jumpTo(saved);
        measure.value = saved.measure;
      }
      map.on('moveend', remember);
      measure.addEventListener('change', () => {
        paint();
        remember();
      });
      function remember() {
        history.replaceState(
          {
            ...history.state,
            stationCamera: {
              layer: directory.dataset.layer,
              center: map.getCenter().toArray(),
              zoom: map.getZoom(),
              bearing: map.getBearing(),
              pitch: map.getPitch(),
              measure: measure.value,
            },
          },
          ''
        );
        tilt.textContent = map.getPitch() > 0 ? 'Overhead view' : 'Tilt view';
      }
      tilt.addEventListener('click', () => map.jumpTo({pitch: map.getPitch() > 0 ? 0 : 55}));
      document.querySelector('#map-fit').addEventListener('click', () => {
        const current = popup;
        popup = null;
        current?.remove();
        fit();
        syncTagVisibility();
        clearSelection();
      });
      paint();
    } catch {
      canvas.hidden = true;
      tools.hidden = !corridor;
      if (diagram) diagram.hidden = false;
      status.textContent = 'Interactive map unavailable. Select a station below.';
    }
  }

  wide.addEventListener('change', show);
  show();
})();
