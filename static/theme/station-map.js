// Illustrative positions for the synthetic directory only, in longitude/latitude order.
(() => {
  const locations = new Map([
    ['SIM-DES1', [68.85, 27.70]],
    ['SIM-MES1', [68.40, 26.24]],
    ['SIM-DES2', [68.34, 25.39]],
  ]);
  const directory = document.querySelector('#station-directory');
  if (!directory) return;
  const rows = [...directory.querySelectorAll('details')];
  const corridor = directory.dataset.layer === 'corridor';
  // Schematic bends from the visual reference; these are display positions only.
  if (corridor) {
    const bends = [[73.3,35.2],[72.8,34.9],[72.7,34.4],[72.2,34.1],[71.8,33.7],
      [71.6,33.1],[71.3,32.6],[71.4,32.2],[71.0,31.7],[70.9,31.2],
      [70.8,30.7],[70.6,30.2],[70.4,29.7],[70.2,29.2],[69.7,28.8],
      [69.3,28.5],[69.0,28.0],[68.8,27.7],[68.3,27.4],[68.1,27.0],
      [67.9,26.6],[68.1,26.2],[68.4,25.8],[68.3,25.3],[67.9,24.9]];
    rows.forEach((row,i) => {
      const t = i * (bends.length-1) / Math.max(1,rows.length-1);
      const a = bends[Math.floor(t)], b = bends[Math.min(Math.floor(t)+1,bends.length-1)];
      locations.set(row.dataset.station,a.map((v,k) => v+(b[k]-v)*(t%1)));
    });
  }
  const search = document.querySelector('#station-search');
  const status = document.querySelector('#map-status');
  const canvas = document.querySelector('#station-map-canvas');
  const tools = document.querySelector('.station-map-tools');
  const measure = document.querySelector('#map-measure');
  const tilt = document.querySelector('#map-tilt');
  const wide = matchMedia('(min-width: 900px)');
  const library = document.currentScript.dataset.library;
  const pins = [];
  let map;
  let popup;
  let loading = false;
  for (const row of rows) {
    if (row.querySelector('.station-location')) row.querySelector('.station-location').textContent = locations.has(row.dataset.station)
      ? 'Illustrative station position' : 'Awaiting verified coordinates';
    row.addEventListener('toggle', () => {
      if (row.open && map && wide.matches && locations.has(row.dataset.station)) {
        map.easeTo({center: locations.get(row.dataset.station), duration: 350});
      }
    });
  }
  search.addEventListener('input', () => {
    for (const row of rows) row.hidden = !row.dataset.name.toLowerCase().includes(search.value.trim().toLowerCase());
  });
  function fit() {
    const points = rows.map(row => locations.get(row.dataset.station)).filter(Boolean);
    if (!points.length) return;
    const bounds = new maplibregl.LngLatBounds();
    points.forEach(point => bounds.extend(point));
    map.fitBounds(bounds, {padding: 78, maxZoom: 9, duration: 0});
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
    if (river.length < 2) return style;
    const color = getComputedStyle(canvas).getPropertyValue('--info').trim();
    return {...style, sources:{...style.sources, 'station-river':{type:'geojson',
      data:{type:'LineString', coordinates:river}}}, layers:[...style.layers,
      {id:'station-river-bank', type:'line', source:'station-river',
        layout:{'line-cap':'round','line-join':'round'},
        paint:{'line-color':color,'line-width':10,'line-opacity':0.25}},
      {id:'station-river-flow', type:'line', source:'station-river',
        layout:{'line-cap':'round','line-join':'round'},
        paint:{'line-color':color,'line-width':3}}]};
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
    const max = Math.max(1, ...pins.map(({row}) => Number(row.dataset[key] || 0)));
    for (const {row, pin} of pins) {
      const value = Number(row.dataset[key] || 0);
      const intensity = Math.sqrt(value / max);
      const known = row.dataset[key] !== undefined;
      pin.dataset.level = !known ? 'unknown' : !value ? 'zero' : intensity > 0.7 ? 'high' : 'active';
      pin.style.setProperty('--spread', (3 + 11 * intensity) + 'px');
      pin.style.setProperty('--strength', known ? 0.32 + intensity * 0.62 : 0.25);
      pin.title = row.dataset.name + ' · ' + value.toLocaleString() + (key === 'cases' ? ' cases' : ' PKR');
      if (!known) pin.title = row.dataset.name + ' · No linked report';
      pin.setAttribute('aria-label', pin.title);
    }
  }
  const diagram = document.querySelector('#corridor-diagram');
  if (corridor) {
    const path = diagram.querySelector('path');
    const info = diagram.querySelector('.corridor-info');
    rows.forEach((row,i) => {
      const point = path.getPointAtLength(path.getTotalLength() * i / Math.max(1, rows.length-1));
      const pin = document.createElement('button');
      pin.type = 'button';
      pin.className = 'station-pin';
      pin.style.left = point.x / 4 + '%';
      pin.style.top = point.y / 7 + '%';
      const activate = () => showDetails(row, info);
      pin.addEventListener('pointerenter', activate);
      pin.addEventListener('focus', activate);
      pin.addEventListener('click', activate);
      diagram.querySelector('.corridor-track').append(pin);
      pins.push({row,pin});
    });
    paint();
    measure.addEventListener('change', paint);
  }
  async function show() {
    if (diagram) diagram.hidden = wide.matches;
    canvas.hidden = !wide.matches;
    tools.hidden = !wide.matches && !corridor;
    if (!wide.matches) return;
    if (map) { map.resize(); return; }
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
      const style = () => 'https://tiles.openfreemap.org/styles/' +
        (document.documentElement.dataset.theme === 'dark' ? 'dark' : 'liberty');
      map = new maplibregl.Map({container: canvas, style: withRiver({version:8, sources:{}, layers:[]}), center: [68.5,26.5], zoom: 6,
        transformRequest: url => ({url, referrerPolicy: 'no-referrer'})});
      map.addControl(new maplibregl.NavigationControl({visualizePitch:true}));
      map.addControl(new maplibregl.FullscreenControl());
      map.on('error', () => { status.textContent = 'Basemap unavailable or incomplete. Use the station directory below.'; });
      let styleRequest = 0;
      async function loadBasemap() {
        const request = ++styleRequest;
        try {
          const response = await fetch(style(), {referrerPolicy:'no-referrer'});
          if (!response.ok) throw new Error('Basemap unavailable');
          const data = await response.json();
          if (request === styleRequest) {
            map.setStyle(withRiver(data));
            status.textContent = '';
          }
        } catch {
          if (request === styleRequest) status.textContent = 'Basemap unavailable. Station markers and the directory remain available.';
        }
      }
      loadBasemap();
      new MutationObserver(loadBasemap).observe(document.documentElement,
        {attributes:true, attributeFilter:['data-theme']});
      for (const row of rows) {
        const point = locations.get(row.dataset.station);
        if (!point) continue;
        const pin = document.createElement('button');
        pin.className = 'station-pin';
        pin.type = 'button';
        const openCard = () => {
          popup?.remove();
          const card = document.createElement('div');
          showDetails(row, card);
          popup = new maplibregl.Popup({maxWidth:'320px', offset:12, closeOnClick:false, focusAfterOpen:false})
            .setLngLat(point).setDOMContent(card).addTo(map);
        };
        pin.addEventListener('pointerenter', e => {if (e.pointerType === 'mouse') openCard();});
        pin.addEventListener('focus', openCard);
        pin.addEventListener('click', e => {e.stopPropagation(); openCard();});
        new maplibregl.Marker({element:pin}).setLngLat(point).addTo(map);
        pins.push({row,pin});
      }
      if (river.length > 1) {
        const dot = document.createElement('span');
        dot.className = 'station-river-current';
        dot.setAttribute('aria-hidden', 'true');
        const current = new maplibregl.Marker({element:dot}).setLngLat(river[0]).addTo(map);
        const reduced = matchMedia('(prefers-reduced-motion: reduce)');
        let timer;
        let position = 0;
        function updateMotion() {
          clearInterval(timer);
          dot.hidden = reduced.matches || !wide.matches || document.hidden;
          if (dot.hidden) return;
          timer = setInterval(() => {
            position = (position + 0.2) % (river.length - 1);
            const i = Math.floor(position), t = position - i;
            current.setLngLat(river[i].map((value, axis) => value + t * (river[i+1][axis] - value)));
          }, 50);
        }
        reduced.addEventListener('change', updateMotion);
        wide.addEventListener('change', updateMotion);
        document.addEventListener('visibilitychange', updateMotion);
        updateMotion();
      }
      fit();
      const saved = history.state?.stationCamera;
      if (saved && saved.layer === directory.dataset.layer) {map.jumpTo(saved); measure.value = saved.measure;}
      map.on('moveend', remember);
      measure.addEventListener('change', () => {paint(); remember();});
      function remember() {
        history.replaceState({...history.state, stationCamera:{layer:directory.dataset.layer,center:map.getCenter().toArray(),
          zoom:map.getZoom(), bearing:map.getBearing(), pitch:map.getPitch(), measure:measure.value}}, '');
        tilt.textContent = map.getPitch() > 0 ? 'Overhead view' : 'Tilt view';
      }
      tilt.addEventListener('click', () => map.jumpTo({pitch: map.getPitch() > 0 ? 0 : 55}));
      document.querySelector('#map-fit').addEventListener('click', fit);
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
