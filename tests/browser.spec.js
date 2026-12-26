const { test, expect } = require('@playwright/test');

test('starter serves local assets and connects to the database', async ({ page }) => {
  await page.goto('http://127.0.0.1:8000/');
  await expect(page.locator('#status')).toHaveText('Ready');
  expect(await page.evaluate(() => typeof window.Chart)).toBe('function');
  await expect(page.locator('body')).toHaveCSS('display', 'grid');
  await page.getByRole('link', { name: 'Open administration' }).click();
  await expect(page.locator('#id_username')).toBeVisible();
});

for (const mode of ['light', 'dark']) {
  test('shared Django theme in ' + mode, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 });
    await page.goto('http://127.0.0.1:8000/');
    await page.selectOption('#theme', mode);
    await page.locator('summary').click();
    const color = mode === 'dark' ? '#9bceff' : '#19497c';
    await page.locator('[name=action]').fill(color);
    await expect(page.locator('#feedback')).toContainText('Saved');
    await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
    const failures = await page.evaluate(async () => (await axe.run(document)).violations.map(v => v.id));
    expect(failures).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', mode);
    await expect(page.locator('a.primary')).toHaveCSS('background-color',
      mode === 'dark' ? 'rgb(155, 206, 255)' : 'rgb(25, 73, 124)');
  });
}
