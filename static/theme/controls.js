(() => {
  const colors = document.querySelector('#colors');
  const feedback = document.querySelector('#feedback');
  const picker = document.querySelector('#theme');
  if (!colors || !feedback || !picker) return;
  function renderColors() {
    picker.value = Theme.mode();
    colors.replaceChildren();
    for (const [key, title] of Object.entries(Theme.fields)) {
      const label = document.createElement('label');
      label.textContent = title;
      const input = document.createElement('input');
      input.type = 'color';
      input.name = key;
      input.value = Theme.color(key);
      input.oninput = () => {
        feedback.textContent = Theme.update(key, input.value);
      };
      input.onchange = () => { input.value = Theme.color(key); };
      label.append(input);
      colors.append(label);
    }
    const reset = document.createElement('button');
    reset.type = 'button';
    reset.textContent = 'Reset colors';
    reset.onclick = () => {
      feedback.textContent = Theme.reset();
      colors.querySelector("button").focus();
    };
    colors.append(reset);
  }
  picker.value = Theme.mode();
  picker.onchange = () => { feedback.textContent = Theme.select(picker.value); };
  window.addEventListener('themechange', renderColors);
  renderColors();
})();
