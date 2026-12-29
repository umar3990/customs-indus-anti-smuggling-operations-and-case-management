(() => {
  const DYNAMIC_NAMES = new Set([
    'parent',
    'account',
    'unit',
    'officer',
    'driver',
    'category',
    'vehicle',
    'item',
    'previous',
    'document',
    'proof',
    'party',
    'proposal',
    'authority',
    'claimant',
    'region',
    'station',
    'shift',
    'destination',
    'facility',
    'assignee',
    'rule',
    'pack',
  ]);
  const SKIP_IDS = new Set(['map-measure', 'sort']);
  const SKIP_NAMES = new Set(['sort', 'value_scale', 'action']);

  function shouldEnhance(select) {
    if (select.dataset.ssReady === '1') return false;
    if (select.disabled || select.multiple) return false;
    if (select.hasAttribute('data-no-search')) return false;
    if (select.closest('.pager')) return false;
    if (SKIP_IDS.has(select.id) || SKIP_NAMES.has(select.name)) return false;
    if (select.dataset.searchable === 'true') return true;
    if (DYNAMIC_NAMES.has(select.name)) return true;
    return select.options.length >= 8;
  }

  function labelText(select) {
    if (select.id) {
      const label = document.querySelector(`label[for="${CSS.escape(select.id)}"]`);
      if (label) return label.textContent.replace(/\*$/, '').trim();
    }
    return select.getAttribute('aria-label') || 'option';
  }

  function enhanceSelect(select) {
    if (!shouldEnhance(select)) return;
    select.dataset.ssReady = '1';

    const wrap = document.createElement('div');
    wrap.className = 'ss-wrap';
    select.parentNode.insertBefore(wrap, select);
    wrap.append(select);
    select.classList.add('ss-native');
    select.tabIndex = -1;
    select.setAttribute('aria-hidden', 'true');

    const input = document.createElement('input');
    input.type = 'text';
    input.className = 'ss-input';
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false');
    input.setAttribute('aria-label', labelText(select));
    input.placeholder = 'Search or select…';

    const listId = `ss-list-${select.id || Math.random().toString(36).slice(2, 9)}`;
    input.setAttribute('aria-controls', listId);

    const isRequired = select.required;
    if (isRequired) {
      select.dataset.ssRequired = '1';
      select.required = false;
      input.required = true;
    }

    const clearBtn = document.createElement('button');
    clearBtn.type = 'button';
    clearBtn.className = 'ss-clear';
    clearBtn.setAttribute('aria-label', `Clear ${labelText(select)}`);
    clearBtn.textContent = '×';
    clearBtn.hidden = true;

    const list = document.createElement('ul');
    list.id = listId;
    list.className = 'ss-list';
    list.setAttribute('role', 'listbox');
    list.hidden = true;

    wrap.append(input, clearBtn, list);

    let activeIndex = -1;
    let open = false;
    let filtered = [];

    const hasEmptyOption = () => Array.from(select.options).some(opt => opt.value === '');

    function selectedLabel() {
      const opt = select.selectedOptions[0];
      if (!opt || opt.value === '') return '';
      return opt.textContent.trim();
    }

    function syncDisplay() {
      const text = selectedLabel();
      input.value = text;
      input.placeholder = (() => {
        const empty = Array.from(select.options).find(opt => opt.value === '');
        return empty ? `${empty.textContent.trim()} — type to search` : 'Search or select…';
      })();
      clearBtn.hidden = !text || !hasEmptyOption();
      if (isRequired) {
        input.setCustomValidity(select.value ? '' : 'Please select an item from the list.');
      }
      if (select.getAttribute('aria-invalid') === 'true') {
        input.setAttribute('aria-invalid', 'true');
      } else {
        input.removeAttribute('aria-invalid');
      }
    }

    function closeList(restore = true) {
      open = false;
      activeIndex = -1;
      list.hidden = true;
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
      if (restore) syncDisplay();
    }

    function renderOptions(query) {
      const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const options = Array.from(select.options).filter(opt => !opt.disabled);
      filtered = terms.length
        ? options.filter(opt => {
            const hay = `${opt.textContent} ${opt.value}`.toLowerCase();
            return terms.every(term => hay.includes(term));
          })
        : options;

      list.replaceChildren();
      if (!filtered.length) {
        const empty = document.createElement('li');
        empty.className = 'ss-empty';
        empty.textContent = 'No matching options';
        list.append(empty);
        activeIndex = -1;
        input.removeAttribute('aria-activedescendant');
        return;
      }

      filtered.forEach((opt, idx) => {
        const li = document.createElement('li');
        li.id = `${listId}-opt-${idx}`;
        li.className = 'ss-option';
        li.setAttribute('role', 'option');
        const isSelected = opt.value === select.value;
        li.setAttribute('aria-selected', isSelected ? 'true' : 'false');
        li.textContent = opt.textContent.trim();
        li.addEventListener('mousedown', event => {
          event.preventDefault();
          choose(opt.value);
        });
        list.append(li);
      });

      const currentIdx = filtered.findIndex(opt => opt.value === select.value);
      setActive(currentIdx >= 0 ? currentIdx : 0);
    }

    function setActive(index) {
      const items = list.querySelectorAll('.ss-option');
      items.forEach(el => el.classList.remove('is-active'));
      if (!items.length || index < 0 || index >= items.length) {
        activeIndex = -1;
        input.removeAttribute('aria-activedescendant');
        return;
      }
      activeIndex = index;
      const active = items[index];
      active.classList.add('is-active');
      input.setAttribute('aria-activedescendant', active.id);
      active.scrollIntoView({ block: 'nearest' });
    }

    function openList(query) {
      open = true;
      list.hidden = false;
      input.setAttribute('aria-expanded', 'true');
      renderOptions(query);
    }

    function choose(value) {
      const changed = select.value !== value;
      select.value = value;
      closeList(true);
      if (changed) select.dispatchEvent(new Event('change', { bubbles: true }));
    }

    if (select.id) {
      const label = document.querySelector(`label[for="${CSS.escape(select.id)}"]`);
      if (label) {
        label.addEventListener('click', event => {
          event.preventDefault();
          input.focus();
        });
      }
    }

    input.addEventListener('focus', () => {
      input.select();
      openList('');
    });

    input.addEventListener('input', () => {
      if (!open) openList(input.value);
      else renderOptions(input.value);
    });

    input.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        if (!open) openList('');
        else setActive(Math.min(activeIndex + 1, filtered.length - 1));
      } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        if (!open) openList('');
        else setActive(Math.max(activeIndex - 1, 0));
      } else if (event.key === 'Enter' && open) {
        event.preventDefault();
        if (activeIndex >= 0 && filtered[activeIndex]) {
          choose(filtered[activeIndex].value);
        }
      } else if (event.key === 'Escape' && open) {
        event.preventDefault();
        closeList(true);
      } else if (event.key === 'Tab') {
        closeList(true);
      }
    });

    input.addEventListener('blur', () => {
      closeList(true);
    });

    clearBtn.addEventListener('mousedown', event => {
      event.preventDefault();
      choose('');
      input.focus();
    });

    select.addEventListener('change', syncDisplay);
    syncDisplay();
  }

  function enhanceStationCheckboxes() {
    const group = document.getElementById('id_stations');
    if (!group || group.dataset.ssReady === '1') return;
    const boxes = Array.from(group.querySelectorAll('input[type="checkbox"]'));
    if (boxes.length < 5) return;
    group.dataset.ssReady = '1';

    const bar = document.createElement('div');
    bar.className = 'ss-check-bar';
    const filter = document.createElement('input');
    filter.type = 'search';
    filter.className = 'ss-check-filter';
    filter.placeholder = 'Filter stations by name or code…';
    filter.setAttribute('aria-label', 'Filter stations');

    const status = document.createElement('p');
    status.className = 'helptext ss-check-status';
    status.setAttribute('aria-live', 'polite');

    bar.append(filter, status);
    group.parentNode.insertBefore(bar, group);

    const rows = boxes.map(box => {
      const row = box.closest('div') || box.closest('label') || box.parentElement;
      return { box, row, text: (row.textContent || '').toLowerCase() };
    });

    function update() {
      const terms = filter.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      let visible = 0;
      let checked = 0;
      for (const item of rows) {
        const match = !terms.length || terms.every(term => item.text.includes(term));
        item.row.hidden = !match;
        if (match) visible += 1;
        if (item.box.checked) checked += 1;
      }
      status.textContent = `Showing ${visible} of ${rows.length} stations · ${checked} selected`;
    }

    filter.addEventListener('input', update);
    group.addEventListener('change', update);
    update();
  }

  function init(root = document) {
    root.querySelectorAll('.workspace select').forEach(enhanceSelect);
    enhanceStationCheckboxes();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => init());
  } else {
    init();
  }
  document.addEventListener('htmx:afterSwap', event => {
    if (event.detail?.target) init(event.detail.target);
  });
})();
