const { test, expect } = require('@playwright/test');

test('starter serves local assets and connects to the database', async ({ page }) => {
  await page.goto('http://127.0.0.1:8000/');
  await expect(page.locator('#status')).toHaveText('Ready');
  expect(await page.evaluate(() => typeof window.Chart)).toBe('function');
  await expect(page.locator('body')).toHaveCSS('display', 'grid');
  await page.getByRole('link', { name: 'Open administration' }).click();
  await expect(page.locator('#id_username')).toBeVisible();
});
