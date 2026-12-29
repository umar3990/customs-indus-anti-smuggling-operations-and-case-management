window.addEventListener('pageshow', event => {
  if (event.persisted) window.location.reload();
});

const drawer = document.getElementById('menu-drawer');
if (drawer && typeof drawer.showModal === 'function') {
  const trigger = document.getElementById('open-menu');
  const rail = document.getElementById('rail');
  const navigation = document.getElementById('navigation-content');
  const narrow = matchMedia('(max-width: 999px)');
  function placeNavigation() {
    if (drawer.open) drawer.close();
    (narrow.matches ? drawer : rail).append(navigation);
    trigger.hidden = !narrow.matches;
    rail.hidden = narrow.matches;
  }
  trigger.addEventListener('click', () => {
    drawer.showModal();
    trigger.setAttribute('aria-expanded', 'true');
  });
  drawer.querySelector('button').addEventListener('click', () => drawer.close());
  drawer.addEventListener('click', event => {
    if (event.target === drawer && event.clientX >= drawer.getBoundingClientRect().right) {
      drawer.close();
    }
  });
  drawer.addEventListener('close', () => {
    trigger.setAttribute('aria-expanded', 'false');
    if (!trigger.hidden) trigger.focus();
  });
  narrow.addEventListener('change', placeNavigation);
  placeNavigation();
}

// Keep native validation and the clicked button's name/value on confirmation.
const confirmation = document.querySelector('#confirmation');
let approved = null;
document.querySelector('.validation')?.focus();
document.addEventListener('submit', event => {
  const form = event.target;
  const button = event.submitter;
  if (event.defaultPrevented || form.method !== 'post' || form.hasAttribute('data-download')) return;
  if (form.getAttribute('aria-busy') === 'true') {
    event.preventDefault();
    return;
  }
  if (button?.dataset.confirm && approved !== button) {
    event.preventDefault();
    if (!confirmation?.showModal) {
      if (window.confirm(button.dataset.confirm)) submitConfirmed(form, button);
      return;
    }
    confirmation.querySelector('h2').textContent = button.textContent.trim();
    confirmation.querySelector('p').textContent = button.dataset.confirm;
    confirmation.returnValue = '';
    confirmation.addEventListener('close', () => {
      if (confirmation.returnValue === 'confirm') submitConfirmed(form, button);
      else button.focus();
    }, {once:true});
    confirmation.showModal();
    return;
  }
  form.setAttribute('aria-busy', 'true');
  if (button) button.setAttribute('aria-disabled', 'true');
});

function submitConfirmed(form, button) {
  approved = button;
  try { form.requestSubmit(button); }
  finally { approved = null; }
}

const goodsCategory = document.querySelector('.intake #id_category');
if (goodsCategory) {
  const hint = document.getElementById('id_attributes_helptext');
  const updateHint = () => {
    const label = goodsCategory.selectedOptions[0]?.textContent || '';
    if (hint) hint.textContent = /medicine|food/i.test(label)
      ? 'Record batch, storage and expiry. Explain if expiry is unavailable.'
      : /electronics/i.test(label)
        ? 'Enter serials under identifying marks and record model and specifications.'
        : 'Record identifying details specific to this category.';
  };
  goodsCategory.addEventListener('change',updateHint);
  updateHint();
}

const pkrInput = document.querySelector('.intake [data-pkr-value]');
const pkrScale = document.querySelector('.intake [data-pkr-scale]');
if (pkrInput && pkrScale) {
  const preview = document.createElement('p');
  preview.className = 'helptext value-preview';
  preview.setAttribute('aria-live', 'polite');
  pkrInput.insertAdjacentElement('afterend', preview);
  const qtyInput = pkrInput.form?.querySelector('#id_quantity');
  const rateInput = pkrInput.form?.querySelector('#id_unit_rate');
  const applyRate = document.createElement('button');
  applyRate.type = 'button';
  applyRate.textContent = 'Use calculated value';
  applyRate.hidden = true;
  if (rateInput) preview.insertAdjacentElement('afterend', applyRate);
  let activeScale = pkrScale.value || 'pkr';

  const formatNum = (num, min, max) =>
    num.toLocaleString('en-US', {minimumFractionDigits: min, maximumFractionDigits: max});

  const computedTotal = () => {
    if (!qtyInput || !rateInput) return null;
    const qty = Number(qtyInput.value);
    const rate = Number(rateInput.value);
    if (!Number.isFinite(qty) || !Number.isFinite(rate) || qty <= 0 || rate < 0) return null;
    if (rateInput.value.trim() === '') return null;
    return Math.round(qty * rate * 100) / 100;
  };

  const updatePreview = () => {
    const raw = pkrInput.value.trim();
    const calc = computedTotal();
    if (rateInput) applyRate.hidden = calc === null;
    if (!raw) {
      preview.textContent = calc !== null
        ? `Blank value will auto-save PKR ${formatNum(calc, 2, 2)} · Rs. ${formatNum(calc / 1000000, 2, 4)} million (qty × rate).`
        : 'Leave blank if unknown (e.g. pending measurement).';
      return;
    }
    const parsed = Number(raw);
    if (!Number.isFinite(parsed) || parsed < 0) {
      preview.textContent = '';
      return;
    }
    const rupees = activeScale === 'million' ? parsed * 1000000 : parsed;
    const millions = rupees / 1000000;
    let text = `Saved amount: PKR ${formatNum(rupees, 2, 2)} · Rs. ${formatNum(millions, 2, 4)} million`;
    if (qtyInput) {
      const qty = Number(qtyInput.value);
      if (Number.isFinite(qty) && qty > 0 && rupees > 0) {
        text += ` (≈ PKR ${formatNum(rupees / qty, 2, 2)} per unit)`;
      }
    }
    if (calc !== null) {
      text += ` · Rate × qty: PKR ${formatNum(calc, 2, 2)}`;
    }
    preview.textContent = text;
  };

  applyRate.addEventListener('click', () => {
    const calc = computedTotal();
    if (calc === null) return;
    pkrInput.value = activeScale === 'million'
      ? String(Number((calc / 1000000).toFixed(6)))
      : calc.toFixed(2).replace(/\.00$/, '');
    updatePreview();
    pkrInput.focus();
  });

  pkrScale.addEventListener('change', () => {
    const nextScale = pkrScale.value || 'pkr';
    if (nextScale !== activeScale && pkrInput.value.trim() !== '') {
      const parsed = Number(pkrInput.value);
      if (Number.isFinite(parsed) && parsed >= 0) {
        if (nextScale === 'million') {
          pkrInput.value = String(Number((parsed / 1000000).toFixed(6)));
        } else {
          pkrInput.value = (Math.round(parsed * 100000000) / 100).toFixed(2).replace(/\.00$/, '');
        }
      }
    }
    activeScale = nextScale;
    updatePreview();
  });
  pkrInput.addEventListener('input', updatePreview);
  if (qtyInput) qtyInput.addEventListener('input', updatePreview);
  if (rateInput) rateInput.addEventListener('input', updatePreview);
  updatePreview();
}
