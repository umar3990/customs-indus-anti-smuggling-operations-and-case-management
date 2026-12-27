const { test, expect } = require('@playwright/test');

const home = process.env.TEST_BASE_URL || 'http://127.0.0.1:8000/';

test('public readiness and authenticated session lifecycle', async ({ page, request }) => {
  expect(await (await request.get(home + 'health/')).text()).toBe('Ready');
  await page.goto(home);
  await expect(page).toHaveURL(/login\/\?next=/);
  await page.getByLabel('Username').fill(process.env.I01_USER || 'demo-reviewer');
  await page.getByLabel('Password', {exact:true}).fill(process.env.I01_PASSWORD);
  await page.getByLabel('Password', {exact:true}).press('Enter');
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible();
  await checkIdentity(page);
  expect(await page.evaluate(() => typeof window.Chart)).toBe('function');
  await page.reload();
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page.getByRole('button', {name: 'Sign in'})).toBeVisible();
  await page.goBack();
  await expect(page.getByRole('button', {name: 'Sign in'})).toBeVisible();
  await page.goto(home);
  await expect(page).toHaveURL(/login\/\?next=/);
});

async function checkIdentity(page) {
  await expect(page.getByText('Customs Indus', {exact:true})).toBeVisible();
  await expect(page.locator('body')).toContainText('Independent training environment');
  await expect(page.locator('#colors, #status, input[type=color]')).toHaveCount(0);
  for (const name of ['FBR', 'Pakistan Customs']) {
    const logo = page.getByRole('img', {name, exact:true});
    await expect(logo).toBeVisible();
    expect(await logo.evaluate(el => el.naturalWidth)).toBeGreaterThan(0);
  }
}

for (const width of [360, 1280]) for (const mode of ['light', 'dark']) {
  test('sign-in ' + mode + ' at ' + width, async ({ page }, info) => {
    await page.setViewportSize({width, height:800});
    await page.emulateMedia({colorScheme: mode === 'light' ? 'dark' : 'light'});
    await page.goto(home);
    await page.getByRole('button', {name:'Use ' + mode + ' mode'}).click();
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', mode);
    await checkIdentity(page);
    await page.screenshot({path:info.outputPath('entry.png'), fullPage:true});
    const password = page.getByLabel('Password', {exact:true});
    await expect(password).toHaveAttribute('type','password');
    await page.getByRole('button',{name:'Show password'}).press('Enter');
    await expect(password).toHaveAttribute('type','text');
    await page.getByRole('button',{name:'Hide password'}).press('Space');
    await expect(password).toHaveAttribute('type','password');
    await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
    expect(await page.evaluate(async () => (await axe.run(document)).violations.map(v => v.id))).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  });
}
