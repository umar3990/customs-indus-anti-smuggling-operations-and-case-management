// Load after tokens.css, before the body paints. No network or framework dependency.
window.Theme = (() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  const preview = document.documentElement.hasAttribute('data-design-preview');
  const storageKey = preview ? 'ui.theme.v1' : 'indus.mode.v1';
  const modes = ['system', 'light', 'dark'];
  const fields = Object.freeze({
    brand:'Header', gold:'Accent', action:'Primary action',
    canvas:'Canvas', surface:'Cards', ink:'Text', muted:'Secondary text'
  });
  const pairs = {
    brand:['on-brand','brand-muted','gold'], gold:['brand'],
    ink:['canvas','surface','info-bg'], muted:['canvas','surface'],
    action:['on-action'], danger:['surface'], info:['canvas','surface']
  };
  const hex = /^#[a-f0-9]{6}$/i;
  function luminance(color) {
    const channels = color.slice(1).match(/../g).map(c => parseInt(c,16)/255)
      .map(c => c <= 0.04045 ? c/12.92 : ((c+0.055)/1.055)**2.4);
    return channels[0]*0.2126 + channels[1]*0.7152 + channels[2]*0.0722;
  }
  function valid(values) {
    const contrast = (a,b) => {
      const x = luminance(values[a]), y = luminance(values[b]);
      return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);
    };
    return Object.entries(pairs).every(([a,others]) => others.every(b => contrast(a,b)>=4.5))
      && ['canvas','surface'].every(bg =>
        ['control','action','focus'].every(key => contrast(key,bg)>=3));
  }
  const settings = {mode:'system',light:{},dark:{}};
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey));
    if (modes.includes(stored?.mode)) settings.mode = stored.mode;
    if (preview) for (const mode of ['light','dark']) {
      for (const key of Object.keys(fields)) {
        const value = stored?.[mode]?.[key];
        if (typeof value === 'string' && hex.test(value)) settings[mode][key] = value;
      }
    }
  } catch { /* Storage may be blocked. Keep the in-memory defaults. */ }
  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(settings));
      return 'Saved on this device.';
    } catch { return 'Storage unavailable. Changes apply to this tab only.'; }
  }
  function color(key) {
    return getComputedStyle(root).getPropertyValue('--'+key).trim()
      .replace(/^#(.)(.)(.)$/, '#$1$1$2$2$3$3');
  }
  // Scope browser overrides to the screen so printed records use the light defaults.
  const overrides = document.createElement('style');
  overrides.media = 'screen';
  overrides.textContent = ':root[data-theme] {}';
  document.head.append(overrides);
  const style = overrides.sheet.cssRules[0].style;
  let active, base;
  function apply() {
    active = settings.mode === 'system' ? (system.matches ? 'dark':'light') : settings.mode;
    root.dataset.theme = active;
    for (const key of Object.keys(fields)) style.removeProperty('--'+key);
    const keys = new Set([...Object.keys(fields), ...Object.keys(pairs),
      ...Object.values(pairs).flat(), 'control','focus']);
    base = Object.fromEntries([...keys].map(key => [key,color(key)]));
    if (!valid({...base,...settings[active]})) settings[active] = {};
    for (const [key,value] of Object.entries(settings[active])) style.setProperty('--'+key,value);
    window.dispatchEvent(new Event('themechange'));
  }
  system.addEventListener('change', () => { if (settings.mode === 'system') apply(); });
  apply();
  return Object.freeze({
    fields, color, mode: () => settings.mode,
    select(mode) {
      if (!modes.includes(mode)) throw new Error('Invalid mode');
      settings.mode = mode;
      apply();
      return save();
    },
    update(key,value) {
      if (!preview) return 'Palette editing is available in the design preview.';
      if (!Object.hasOwn(fields,key) || !hex.test(value)) return 'Invalid color.';
      if (!valid({...base,...settings[active],[key]:value})) {
        return 'Insufficient contrast. Previous color retained.';
      }
      settings[active][key] = value;
      style.setProperty('--'+key,value);
      return save();
    },
    reset() {
      settings[active] = {};
      apply();
      return save();
    }
  });
})();
