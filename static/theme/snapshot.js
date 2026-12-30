(() => {
  const form = document.getElementById('snapshot-form');
  const review = document.getElementById('snapshot-review');
  const error = document.getElementById('snapshot-error');
  const file = form.elements.snapshot;
  file.addEventListener('change', () => {
    review.hidden = true;
    form.elements.token.value = '';
    error.textContent = '';
  });
  form.addEventListener('submit', async event => {
    if (event.submitter?.value !== 'review') return;
    event.preventDefault();
    const selected = file.files[0];
    const body = new FormData(form);
    body.set('action', 'review');
    review.hidden = true;
    error.textContent = '';
    try {
      const response = await fetch(window.location.href, {method: 'POST', body, headers: {Accept: 'application/json'}});
      const result = await response.json();
      if (file.files[0] !== selected) return;
      if (!response.ok) throw new Error(result.error);
      document.getElementById('snapshot-date').textContent = result.saved;
      document.getElementById('snapshot-count').textContent = result.cases;
      form.elements.token.value = result.token;
      review.hidden = false;
      review.querySelector('button').focus();
    } catch (err) {
      error.textContent = err.message || 'The snapshot could not be reviewed. Try again.';
    }
  });
})();
