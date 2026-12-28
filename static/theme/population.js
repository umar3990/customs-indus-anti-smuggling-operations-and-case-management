const population = document.querySelector('#population');
population.addEventListener('submit', async event => {
  event.preventDefault();
  const button = population.querySelector('button');
  const progress = population.querySelector('progress');
  const status = document.querySelector('#population-status');
  button.disabled = true;
  status.textContent = 'Preparing presentation data…';
  try {
    while (progress.value < progress.max) {
      const response = await fetch(population.action, {method:'POST', body:new FormData(population)});
      if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Reopen the page to continue from the last completed station.');
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Reopen the page and continue.');
      progress.value = result.completed;
      progress.max = result.total;
      status.textContent = result.completed + ' of ' + result.total + ' steps completed.';
    }
    status.textContent = 'Presentation data is ready across all 25 stations.';
  } catch (error) {
    status.textContent = error.message;
    button.disabled = false;
  }
});
