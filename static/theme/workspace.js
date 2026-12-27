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
