const { test, expect } = require('@playwright/test');
const { randomBytes } = require('node:crypto');
const home = process.env.TEST_BASE_URL || 'http://127.0.0.1:8000/';

async function inspect(page, info, name) {
  await expect(page.getByRole('heading', {level:1})).toBeVisible();
  await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
  const violations = await page.evaluate(async () =>
    (await axe.run(document)).violations.map(v => [v.id, v.nodes.map(n => n.target)]));
  expect(violations, name).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({path:info.outputPath(name + '.png'),fullPage:true});
}

async function login(page, username, password) {
  await page.goto(home);
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', {exact:true}).fill(password);
  await page.getByRole('button',{name:'Sign in'}).click();
}

for (const width of [360,1280]) for (const mode of ['light','dark']) {
  test('accounts ' + mode + ' at ' + width, async ({page},info) => {
    test.setTimeout(90000);
    await page.setViewportSize({width,height:850});
    await page.emulateMedia({colorScheme:mode});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await page.getByRole('link',{name:'Account management'}).click();
    await inspect(page,info,'directory');
    await page.getByRole('link',{name:'Create account'}).click();
    await inspect(page,info,'create');
    const username = 'review.' + randomBytes(5).toString('hex');
    const temporary = randomBytes(18).toString('hex');
    await page.locator('#id_username').fill(username);
    await page.locator('#id_first_name').fill('River');
    await page.locator('#id_last_name').fill('Station');
    await page.locator('#id_password1').fill(temporary);
    await page.locator('#id_password2').fill(temporary);
    await page.getByRole('button',{name:'Create account'}).click();
    await expect(page.getByText('Account details')).toBeVisible();
    await inspect(page,info,'details');
    await page.getByRole('button',{name:'Deactivate account'}).click();
    await page.getByRole('button',{name:'Activate account',exact:true}).click();
    await page.getByRole('link',{name:'Reset password'}).click();
    await inspect(page,info,'reset');
    await page.getByRole('button',{name:'Sign out'}).click();
    await login(page,username,temporary);
    await inspect(page,info,'change');
    const replacement = randomBytes(18).toString('hex');
    await page.locator('#id_old_password').fill(temporary);
    await page.locator('#id_new_password1').fill(replacement);
    await page.locator('#id_new_password2').fill(replacement);
    await page.getByRole('button',{name:'Change password'}).click();
    await expect(page.getByRole('heading',{name:'My profile'})).toBeVisible();
    await inspect(page,info,'profile');
    await expect(page.getByRole('link',{name:'Account management'})).toHaveCount(0);
  });
}

test('an idle browser connection leaves account navigation available', async ({page}) => {
  const { createConnection } = require('node:net');
  const { once } = require('node:events');
  const url = new URL(home);
  test.skip(!['127.0.0.1', 'localhost'].includes(url.hostname), 'Local server check');
  await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
  const idle = createConnection({host:url.hostname,port:Number(url.port || 80)});
  try {
    await once(idle, 'connect');
    const response = await page.goto(home + 'accounts/', {timeout:5000});
    expect(response.status()).toBe(200);
    await expect(page.getByRole('heading',{name:'Account management'})).toBeVisible();
    await page.getByRole('link',{name:process.env.I01_USER || 'demo-reviewer',exact:true}).click();
    await expect(page.getByRole('heading',{name:'Account details'})).toBeVisible();
  } finally {
    idle.destroy();
  }
});

for (const width of [768,1280]) {
  test('workspace and permissions at ' + width, async ({page},info) => {
    await page.setViewportSize({width,height:900});
    await page.emulateMedia({colorScheme:'light'});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await expect(page.getByText('Technical administrator',{exact:true})).toBeVisible();
    await expect(page.getByText('Unassigned',{exact:true})).toBeVisible();
    await inspect(page,info,'workspace-light');
    await page.getByRole('button',{name:'Use dark mode'}).press('Enter');
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme','dark');
    await inspect(page,info,'workspace-dark');
    await page.getByRole('link',{name:'Roles and permissions'}).click();
    await inspect(page,info,'roles');
    await page.getByRole('link',{name:'Activity log'}).click();
    await inspect(page,info,'activity');
    await page.getByRole('button',{name:'Sign out'}).click();
  });
}

for (const [width, mode] of [[360,'light'],[1280,'dark']]) {
  test('organization and roster ' + mode, async ({page},info) => {
    test.setTimeout(60000);
    await page.setViewportSize({width,height:880});
    await page.emulateMedia({colorScheme:mode});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await page.getByRole('link',{name:'Organization',exact:true}).click();
    await inspect(page,info,'organization');
    await page.getByRole('link',{name:'Add unit'}).click();
    const id = randomBytes(4).toString('hex').toUpperCase();
    await page.locator('#id_code').fill('HQ-'+id);
    await page.locator('#id_name').fill('Review office '+id);
    await page.locator('#id_kind').selectOption('HQ');
    await page.getByRole('button',{name:'Save record'}).click();
    await expect(page.getByRole('heading',{name:'Review office '+id})).toBeVisible();
    await page.getByRole('link',{name:'Personnel',exact:true}).click();
    await page.getByRole('link',{name:'Import CSV'}).click();
    await page.locator('#id_roster').setInputFiles({
      name:'sample.csv',mimeType:'text/csv',
      buffer:Buffer.from('employee_id,name,designation,office_code\nO-'+id+',Officer '+id+',Inspector,HQ-'+id+'\n')
    });
    await page.getByRole('button',{name:'Preview import'}).click();
    await inspect(page,info,'preview');
    await page.getByRole('button',{name:'Confirm import'}).click();
    await page.getByLabel('Name or ID').fill('O-'+id);
    await page.getByRole('button',{name:'Search'}).click();
    await page.getByRole('link',{name:'Officer '+id}).click();
    await expect(page.getByText('Team member',{exact:true}).first()).toBeVisible();
    await inspect(page,info,'officer');
    await page.getByRole('button',{name:'Sign out'}).click();
  });
}

for (const [width, mode] of [[360,'light'],[1280,'dark']]) {
  test('reference review ' + mode, async ({page},info) => {
    test.setTimeout(60000);
    await page.setViewportSize({width,height:880});
    await page.emulateMedia({colorScheme:mode});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await page.getByRole('link',{name:'References',exact:true}).click();
    const stage = page.getByRole('button',{name:'Stage for review'});
    if (await stage.count()) await stage.click();
    await page.locator('#filter').selectOption('conflicts');
    await page.getByRole('button',{name:'Apply filters'}).click();
    await expect(page.getByText(/Hub Mygarhi/).first()).toBeVisible();
    await inspect(page,info,'references');
    for (const [name,file] of [['Unit revisions','revisions'],['Lookup lists','lookups'],['Tariff references','tariff']]) {
      await page.getByRole('link',{name,exact:true}).click();
      await inspect(page,info,file);
    }
    await page.getByRole('button',{name:'Sign out'}).click();
  });
}

for (const [width, mode] of [[360,'light'],[1280,'dark']]) {
  test('page help ' + mode, async ({page},info) => {
    await page.setViewportSize({width,height:850});
    await page.emulateMedia({colorScheme:mode});
    await page.goto(home);
    const guide = page.locator('.page-help');
    const toggle = guide.locator('summary');
    await expect(guide.locator('div')).toBeHidden();
    await expect(page.getByText(/Never enter government credentials/)).toBeVisible();
    await toggle.press('Enter');
    await expect(guide.locator('div')).toBeVisible();
    await inspect(page,info,'login-help');
    await toggle.press('Space');
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await page.getByRole('link',{name:'References',exact:true}).click();
    await page.getByRole('link',{name:'Lookup lists'}).click();
    await page.locator('#id_label').fill('Kilogram');
    await toggle.click();
    await expect(guide).toContainText('Measurement unit');
    await inspect(page,info,'lookup-help');
    await toggle.click();
    await expect(guide.locator('div')).toBeHidden();
    await expect(page.locator('#id_label')).toHaveValue('Kilogram');
  });
}
