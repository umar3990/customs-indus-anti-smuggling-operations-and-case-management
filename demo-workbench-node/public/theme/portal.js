const modeButton = document.getElementById('mode');
function nextMode() {
  return document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
}
function labelMode() {
  modeButton.title = 'Use ' + nextMode() + ' mode';
  modeButton.setAttribute('aria-label', modeButton.title);
}
window.addEventListener('themechange', labelMode);
labelMode();
modeButton.addEventListener('click', () => Theme.select(nextMode()));
modeButton.hidden = false;

const reveal = document.getElementById('reveal');
if (reveal) {
  const password = document.getElementById('id_password');
  reveal.addEventListener('click', () => {
    const show = password.type === 'password';
    password.type = show ? 'text' : 'password';
    reveal.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
  });
  reveal.hidden = false;
}
