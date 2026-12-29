const { test, expect } = require('@playwright/test');
const { randomBytes } = require('node:crypto');
const home = process.env.TEST_BASE_URL || 'http://127.0.0.1:8000/';

async function inspect(page, info, name) {
  await expect(page.getByRole('heading', {level:1})).toBeVisible();
  await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
  const violations = await page.evaluate(async () =>
    (await axe.run(document)).violations.map(v => [v.id, v.nodes.map(n => n.target)]));
  expect(violations, name).toEqual([]);
  const overflow = await page.evaluate(() => ({width:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,items:[...document.querySelectorAll('body *')].map(e=>({tag:e.tagName,cls:typeof e.className==='string'?e.className:'',text:(e.innerText||'').slice(0,60),left:Math.round(e.getBoundingClientRect().left),right:Math.round(e.getBoundingClientRect().right),scroll:e.scrollWidth,client:e.clientWidth})).filter(e=>e.right>innerWidth+1&&e.client>0).sort((a,b)=>b.right-a.right).slice(0,10)}));
  if (overflow.document>overflow.width) console.log(name,JSON.stringify(overflow));
  expect(overflow.document <= overflow.width).toBeTruthy();
  await page.screenshot({path:info.outputPath(name + '.png'),fullPage:true});
}

async function navigate(page, name) {
  await page.locator('#navigation-content').waitFor({state:'attached'});
  const open = page.getByRole('button',{name:'Open menu'});
  if (await open.isVisible()) await open.click();
  await page.getByRole('navigation',{name:'Workspace'}).getByRole('link',{name,exact:true}).click();
}

async function login(page, username, password) {
  await page.goto(home);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', {exact:true}).fill(password);
  await page.getByRole('button',{name:'Sign in'}).click();
}

for (const [width,mode] of [[360,'light'],[1280,'dark']]) {
  test('case intake '+mode, async ({page},info) => {
    test.setTimeout(90000);
    await page.setViewportSize({width,height:880});
    await page.emulateMedia({colorScheme:mode});
    await login(page,'trial.field',process.env.CASE_TEST_PASSWORD);
    await navigate(page,'Case register');
    await inspect(page,info,'register');
    await page.getByRole('link',{name:'Start a case'}).click();
    await inspect(page,info,'intake');
    const value = 'Field '+randomBytes(4).toString('hex');
    await page.locator('#id_kind').selectOption('seizure');
    await page.locator('#id_route').selectOption('field');
    for(const key of ['preparer','place','authority','grounds']) await page.locator('#id_'+key).fill(value);
    const button = name => page.getByRole('button',{name,exact:true});
    await button('Save draft').click();
    const tab = name => page.getByRole('navigation',{name:'Case sections'}).getByRole('link',{name,exact:true}).click();
    await tab('People');
    await page.locator('#id_role').selectOption('Possessor');
    await page.locator('#id_name').fill(value);
    await button('Save entry').click();
    await tab('Inventory');
    await page.locator('#id_category').selectOption({label:'General merchandise'});
    await page.locator('#id_unit').selectOption({label:'kg'});
    await page.locator('#id_quantity').fill('2');
    for(const key of ['description','quality','condition']) await page.locator('#id_'+key).fill(value);
    await inspect(page,info,'inventory');
    await button('Save entry').click();
    await tab('Evidence');
    await page.locator('#id_kind').selectOption('photo');
    await page.locator('#id_source').fill(value);
    await page.locator('#id_description').fill(value);
    await page.locator('#id_attachment').setInputFiles({name:'sample.png',mimeType:'image/png',buffer:await page.screenshot()});
    await button('Save entry').click();
    await expect(page.getByRole('link',{name:/Download E/})).toBeVisible();
    await inspect(page,info,'evidence');
    await tab('Service and consent');
    await inspect(page,info,'service');
    await tab('Papers');
    const download=page.waitForEvent('download');
    await button('Written grounds of seizure').click();
    expect((await download).suggestedFilename()).toMatch(/\.pdf$/);
    await tab('Overview');
    await inspect(page,info,'case');
    await button('Submit for verification').click();
    await button('Confirm').click();
    await expect(page.getByText('Awaiting officer verification',{exact:true})).toBeVisible();
    await tab('Verification and decisions');
    await page.getByRole('link',{name:'Request a correction'}).click();
    await inspect(page,info,'correction-request');
  });
}

for (const [width,mode] of [[360,'light'],[360,'dark'],[1280,'light'],[1280,'dark']]) {
  test('Collector dashboard '+width+' '+mode, async ({page},info) => {
    test.setTimeout(60000);
    await page.setViewportSize({width,height:880});
    await page.emulateMedia({colorScheme:mode});
    await login(page,'trial.collector',process.env.CASE_TEST_PASSWORD);
    await navigate(page,'Collector dashboard');
    await inspect(page,info,'command');
    await expect(page.getByRole('heading',{name:'Collector dashboard'})).toBeVisible();
    await expect(page.getByText('Schematic · ranked by visible cases, not geographic position')).toBeVisible();
    await page.getByLabel('Stage').selectOption('all');
    await page.getByRole('button',{name:'Apply filters'}).click();
    await page.route('https://tiles.openfreemap.org/**', route => route.abort());
    await page.getByRole('navigation',{name:'Headquarters dashboards'}).getByRole('link',{name:/Control Room/}).click();
    await expect(page.getByRole('heading',{name:'Control Room'})).toBeVisible();
    await expect(page.getByLabel('Stage')).toHaveValue('all');
    await expect(page.locator('script[data-library]')).toHaveCount(1);
    await expect(page.locator('#station-directory details')).toHaveCount(25);
    const corridorDots = page.locator(width >= 900 ? '#station-map-canvas .station-pin' : '.corridor-track .station-pin');
    await expect(corridorDots).toHaveCount(25);
    await corridorDots.first().focus();
    const detail = page.locator(width >= 900 ? '.maplibregl-popup' : '.corridor-info');
    await expect(detail).toContainText('Thakot Battagram');
    await expect(detail).toContainText('No linked report');
    await page.getByRole('link',{name:'Reporting units',exact:true}).click();
    await page.getByLabel('Find a station').fill('River Gate');
    await page.locator('#station-directory summary:visible').first().click();
    await expect(page.locator('#station-directory details[open]')).toContainText('Illustrative station position');
    if (width >= 900) {
      await expect(page.locator('#station-map-canvas .station-pin')).toHaveCount(3);
      await expect(page.locator('.station-river-current')).toBeVisible();
      await page.emulateMedia({reducedMotion:'reduce'});
      await expect(page.locator('.station-river-current')).toBeHidden();
      await page.getByLabel('Marker measure').selectOption('vehicles');
      await page.getByRole('button',{name:'Tilt view'}).click();
      await expect(page.getByRole('button',{name:'Overhead view'})).toBeVisible();
      await page.locator('.station-pin').first().click();
      const popup = page.locator('.maplibregl-popup');
      await expect(popup).toContainText('discrepancies');
      await popup.getByRole('link',{name:'View station cases'}).click();
      await expect(page).toHaveURL(/station=\d+/);
      await page.goBack();
      await expect(page.getByLabel('Marker measure')).toHaveValue('vehicles');
    } else {
      await expect(page.locator('#station-map-canvas')).toBeHidden();
    }
    await page.getByRole('link',{name:'Collector',exact:true}).click();
    await expect(page.getByLabel('Stage')).toHaveValue('all');
    await expect(page.getByRole('heading',{name:'Collector dashboard'})).toBeVisible();
    await page.getByLabel('Stage').selectOption('all');
    await page.getByRole('button',{name:'Apply filters'}).click();
    await expect(page.getByText('Navy blue cotton twill')).toBeVisible();
    await page.locator('.river-stop').filter({hasText:'River Gate'}).click();
    await expect(page).toHaveURL(/station=\d+/);
    const downloaded=page.waitForEvent('download');
    await page.getByRole('link',{name:'Download PDF'}).click();
    expect((await downloaded).suggestedFilename()).toBe('indus-station-report.pdf');
  });
}

test('Control Room role access is separate', async ({page}) => {
  await login(page,'trial.field',process.env.CASE_TEST_PASSWORD);
  await page.goto(home+'cases/command/?view=control');
  await expect(page.getByText('Error 403',{exact:true})).toBeVisible();
});

for (const [width, mode] of [[360, 'light'], [1280, 'dark']]) {
  test('Control Room station selector ' + mode, async ({page}) => {
    await page.setViewportSize({width, height:900});
    await page.emulateMedia({colorScheme:mode, reducedMotion:'reduce'});
    await page.route('https://tiles.openfreemap.org/**', route => route.fulfill({
      json: {version:8, sources:{}, layers:[{id:'test-background', type:'background'}]},
    }));
    await login(page, 'trial.collector', process.env.CASE_TEST_PASSWORD);
    await page.goto(new URL('/cases/command/?view=control', home).href);
    const cards = page.locator('#station-selector .station-card');
    await expect(cards).toHaveCount(25);
    for (const part of ['.station-card-name', '.station-card-count']) {
      expect(await cards.first().locator(part).evaluate(el => getComputedStyle(el).whiteSpace)).toBe('normal');
    }
    const last = cards.last();
    const code = await page.locator('#station-directory details').last().getAttribute('data-station');
    await page.getByLabel('Find a station').fill(code.trim());
    await expect(page.locator('#station-selector .station-card:visible')).toHaveCount(1);
    await last.click();
    await expect(last).toHaveAttribute('aria-pressed', 'true');
    if (width >= 900) {
      await expect(page.locator('.maplibregl-popup')).toBeVisible();
      await page.getByRole('button', {name:'Reset map'}).click();
      await expect(last).toHaveAttribute('aria-pressed', 'false');
    } else {
      await expect(page.locator('.corridor-info strong')).toBeVisible();
      await page.getByLabel('Find a station').fill('');
    }
    await expect(page.locator('#station-selector .station-card:visible')).toHaveCount(25);
  });
}
