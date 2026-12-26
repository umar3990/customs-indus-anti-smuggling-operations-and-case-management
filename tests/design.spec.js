const { test, expect } = require('@playwright/test');
const { pathToFileURL } = require('node:url');
const url = pathToFileURL('docs/design-preview.html').href;

async function audit(page) {
  const failures = await page.evaluate(async () => {
    const {violations} = await axe.run(document, {
      runOnly: { type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'] }
    });
    return violations.map(v => [v.id, v.nodes.map(n => n.target)]);
  });
  expect(failures).toEqual([]);
}

async function checkLayout(page) {
  const clipped = await page.evaluate(() => [...document.querySelectorAll('html, .scroll, button, select, td, article, dialog')]
    .filter(e => e.clientWidth && e.scrollWidth > e.clientWidth + 1).map(e => e.tagName));
  expect(clipped).toEqual([]);
  for (const el of await page.locator('button:visible,select:visible').all()) {
    expect((await el.boundingBox()).height).toBeGreaterThanOrEqual(48);
  }
}

for (const theme of ['light','dark']) {
  for (const width of [320,390,768,1024,1440]) {
    test(theme + ' at ' + width, async ({page}, info) => {
      await page.setViewportSize({width,height:900});
      await page.goto(url);
      await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
      await page.selectOption('#theme',theme);
      await expect(page.locator('html')).toHaveAttribute('data-theme',theme);
      expect(await page.evaluate(() => [...document.images].every(i=>i.naturalWidth))).toBeTruthy();
      await checkLayout(page);
      await audit(page);
      await page.screenshot({path:info.outputPath('overview.png'),fullPage:true});
      await page.getByRole('button',{name:'Warehouse tablet'}).click();
      await checkLayout(page);
      await audit(page);
      await page.screenshot({path:info.outputPath('receipt.png'),fullPage:true});
      const review = page.getByText('Review discrepancy');
      await review.focus();
      await page.keyboard.press('Enter');
      await expect(page.getByRole('dialog')).toBeVisible();
      await checkLayout(page);
      await audit(page);
      await page.keyboard.press('Escape');
      await expect(review).toBeFocused();
      await page.reload();
      await expect(page.locator('#theme')).toHaveValue(theme);
      await expect(page.locator('html')).toHaveAttribute('data-theme',theme);
    });
  }
}
test('system changes, keyboard focus and print',async ({page})=>{
  await page.emulateMedia({colorScheme:'dark'});
  await page.goto(url);
  const root = page.locator('html');
  await expect(root).toHaveAttribute('data-theme','dark');
  await page.emulateMedia({colorScheme:'light'});
  await expect(root).toHaveAttribute('data-theme','light');
  for (const control of ['nav button:first-child','nav button:last-child','#theme']) {
    await page.keyboard.press('Tab');
    await expect(page.locator(control)).toBeFocused();
    await expect(page.locator(control)).toHaveCSS('outline-style','solid');
  }
  await page.keyboard.press('End');
  await expect(root).toHaveAttribute('data-theme','dark');
  await page.emulateMedia({media:'print'});
  await expect(root).toHaveCSS('color-scheme','light');
  await expect(page.locator('.toolbar')).toBeHidden();
});

for (const mode of ['light', 'dark']) {
  test(mode + ' custom colors, persistence and contrast guard', async ({page}) => {
    await page.setViewportSize({width:390,height:844});
    await page.goto(url);
    await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
    await page.selectOption('#theme',mode);
    await page.locator('summary').click();
    const action = page.locator('[name=action]');
    const original = await action.inputValue();
    const replacement = mode === 'light' ? '#19497c' : '#9bceff';
    await action.fill(replacement);
    await expect(page.locator('#feedback')).toContainText('Saved');
    await checkLayout(page);
    await audit(page);
    await page.emulateMedia({media:'print'});
    expect(await page.evaluate(() => Theme.color('action'))).toBe('#006747');
    await page.emulateMedia({media:'screen'});
    expect(await page.evaluate(() => Theme.color('action'))).toBe(replacement);
    await page.locator('[name=ink]').fill(await page.locator('[name=surface]').inputValue());
    await expect(page.locator('#feedback')).toContainText('Insufficient');
    await page.reload();
    await expect(action).toHaveValue(replacement);
    await page.selectOption('#theme',mode==='light'?'dark':'light');
    await expect(action).not.toHaveValue(replacement);
    await page.selectOption('#theme',mode);
    await expect(action).toHaveValue(replacement);
    await page.locator('summary').click();
    await page.getByText('Reset colors').click();
    await expect(action).toHaveValue(original);
  });
}
