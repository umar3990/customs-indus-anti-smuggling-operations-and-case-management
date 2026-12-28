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

for (const width of [360,1280]) for (const mode of ['light','dark']) {
  test('accounts ' + mode + ' at ' + width, async ({page},info) => {
    test.setTimeout(90000);
    await page.setViewportSize({width,height:850});
    await page.emulateMedia({colorScheme:mode});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await navigate(page,'Account management');
    await inspect(page,info,'directory');
    await page.getByRole('link',{name:'Create account'}).click();
    await inspect(page,info,'create');
    let username = 'review.' + randomBytes(5).toString('hex');
    const temporary = randomBytes(18).toString('hex');
    await page.locator('#id_username').fill(username);
    await page.locator('#id_first_name').fill('River');
    await page.locator('#id_last_name').fill('Station');
    await page.locator('#id_password1').fill(temporary);
    await page.locator('#id_password2').fill(temporary);
    await page.getByRole('button',{name:'Create account'}).click();
    await expect(page.getByText('Account details')).toBeVisible();
    await inspect(page,info,'details');
    username += '.renamed';
    await page.locator('#id_username').fill(username);
    await page.getByRole('button',{name:'Save changes'}).click();
    await expect(page.locator('.account-editor strong').filter({hasText:username})).toBeVisible();
    await page.getByRole('button',{name:'Deactivate account'}).click();
    const confirmation = page.getByRole("dialog",{name:"Deactivate account"});
    await expect(confirmation.getByRole("button",{name:"Cancel"})).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button",{name:"Deactivate account"})).toBeFocused();
    await page.getByRole("button",{name:"Deactivate account"}).click();
    await confirmation.getByRole("button",{name:"Confirm"}).click();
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

for (const width of [360,768,1280]) {
  test('workspace and permissions at ' + width, async ({page},info) => {
    await page.setViewportSize({width,height:900});
    await page.emulateMedia({colorScheme:'light'});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await expect(page.getByText('Technical administrator',{exact:true})).toBeVisible();
    await expect(page.getByText('Unassigned',{exact:true})).toBeVisible();
    await page.getByText('Future workflows · Visual preview').click();
    await expect(page.locator('.planned section')).toHaveCount(6);
    await expect(page.locator('.planned :is(input,button,form,a)')).toHaveCount(0);
    await inspect(page,info,'workspace-light');
    await page.getByRole('button',{name:'Use dark mode'}).press('Enter');
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme','dark');
    await page.locator('.planned:not([open]) summary').click();
    await inspect(page,info,'workspace-dark');
    await navigate(page,'Roles and permissions');
    await inspect(page,info,'roles');
    await navigate(page,'Activity log');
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
    await navigate(page,'Organization');
    await inspect(page,info,'organization');
    await page.getByRole('link',{name:'Add unit'}).click();
    const id = randomBytes(4).toString('hex').toUpperCase();
    await page.locator('#id_code').fill('HQ-'+id);
    await page.locator('#id_name').fill('Review office '+id);
    await page.locator('#id_kind').selectOption('HQ');
    await page.getByRole('button',{name:'Save record'}).click();
    await expect(page.getByRole('heading',{name:'Review office '+id})).toBeVisible();
    await navigate(page,'Personnel');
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
    await navigate(page,'References');
    const stage = page.getByRole('button',{name:'Stage for review'});
    if (await stage.count()) await stage.click();
    await page.locator('#filter').selectOption('conflicts');
    await page.getByRole('button',{name:'Apply filters'}).click();
    await expect(page.getByText(/Hub Mygarhi/).first()).toBeVisible();
    await inspect(page,info,'references');
    await navigate(page,'Organization');
    await page.getByRole('link',{name:'FBR station list'}).click();
    await inspect(page,info,'station-list');
    await page.getByRole('link',{name:'FBR office list'}).click();
    await inspect(page,info,'office-list');
    await navigate(page,'References');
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
    await navigate(page,'References');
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

test('responsive workspace keyboard navigation', async ({page},info) => {
  await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
  await expect(page.locator('#content')).toBeVisible();
  const trigger = page.locator('#open-menu');
  const drawer = page.locator('#menu-drawer');
  for (const width of [320,390,412,768,999,1000,1024,1440]) {
    await page.setViewportSize({width,height:640});
    await expect(trigger).toBeVisible({visible:width<1000});
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    if (width<1000) {
      if (width===320) await inspect(page,info,'compact');
      await trigger.press('Enter');
      await expect(drawer).toBeVisible();
      await page.keyboard.press('Escape');
      await expect(trigger).toBeFocused();
    }
  }
  await page.setViewportSize({width:375,height:700});
  await trigger.click();
  await page.setViewportSize({width:1200,height:700});
  await expect(drawer).toBeHidden();
  await expect(page.locator('#rail [aria-current=page]')).toBeVisible();
});

test('activity pagination preserves the snapshot across sizes and themes', async ({page},info) => {
  await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
  for (let i=0;i<11;i++) await page.request.get(home+'activity/');
  await page.goto(home+'activity/?size=10');
  const pager = page.getByRole('navigation',{name:'Activity pages'});
  await expect(pager.locator('[aria-current]')).toHaveText('1');
  await inspect(page,info,'pagination');
  await pager.getByRole('link',{name:/Older/}).press('Enter');
  const snapshot = new URL(page.url()).searchParams.get('through');
  expect(snapshot).toBeTruthy();
  await page.setViewportSize({width:320,height:680});
  await page.getByRole('button',{name:'Use dark mode'}).click();
  await expect(pager.getByText(/^Page 2 of/)).toBeVisible();
  await inspect(page,info,'pagination-mobile');
  await pager.getByLabel('Per page').selectOption('50');
  await pager.getByRole('button',{name:'Apply'}).click();
  const params = new URL(page.url()).searchParams;
  expect(params.get('through')).toBe(snapshot);
  expect(params.get('size')).toBe('50');
  expect(params.has('page')).toBeFalsy();
});

test('filters, sorting and compact empty state', async ({page},info) => {
  await page.setViewportSize({width:320,height:720});
  await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
  await navigate(page,'Organization');
  await page.getByLabel('Name or ID').fill('no-such-office');
  await page.getByLabel('Sort by').selectOption('reverse');
  await page.getByRole('button',{name:'Search'}).click();
  await expect(page.getByText('No matching records.')).toBeVisible();
  await expect(page.getByLabel('Sort by')).toHaveValue('reverse');
  await inspect(page,info,'empty-list');
  await page.getByRole('link',{name:'Clear',exact:true}).click();
  await expect(page.getByLabel('Name or ID')).toHaveValue('');
  await expect(page.locator('table tbody a').first()).toBeVisible();
});

test('confirmation retains the submit action and blocks a second submission', async ({page}) => {
  await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
  await navigate(page,'Account management');
  const result = await page.evaluate(async () => {
    const form = document.createElement('form');
    form.method = 'post';
    form.innerHTML = '<button data-confirm="Review this change" name="action" value="approve">Approve</button>';
    document.querySelector('main').append(form);
    const button = form.querySelector('button');
    const actions = [];
    document.addEventListener('submit', event => {
      if (event.target !== form || event.defaultPrevented) return;
      event.preventDefault();
      actions.push(new FormData(form,event.submitter).get('action'));
    });
    button.click();
    const modal = document.querySelector('#confirmation');
    const closed = new Promise(resolve => modal.addEventListener('close',resolve,{once:true}));
    modal.querySelector('[value=confirm]').click();
    await closed;
    button.click();
    return {actions,busy:form.getAttribute('aria-busy'),open:modal.open};
  });
  expect(result).toEqual({actions:['approve'],busy:'true',open:false});
});

for (const [width,mode] of [[320,'light'],[1280,'dark']]) {
  test('shift workflow '+mode, async ({page},info) => {
    test.setTimeout(90000);
    await page.setViewportSize({width,height:850});
    await page.emulateMedia({colorScheme:mode});
    await login(page,process.env.I02_USER || 'review.manager',process.env.I02_PASSWORD);
    await navigate(page,'Shift reporting');
    await inspect(page,info,'coverage');
    const tools = page.getByRole('navigation',{name:'Shift tools'});
    await tools.getByRole('link',{name:'Rules and guidance'}).click();
    await inspect(page,info,'rules');
    const name = 'Trial '+randomBytes(4).toString('hex');
    const day = width===320 ? '2025-02-10':'2025-02-11';
    for (const [key,value] of Object.entries({title:name,source:'Fictional source',effective:'2025-01-01',grace:'30',escalate:'60',responsible:'Team lead',recipient:'Regional DC',exceptions:'None',instructions:'Check roster'})) {
      await page.locator('#id_'+key).fill(value);
    }
    await page.getByRole('button',{name:'Publish version'}).click();
    await page.getByRole('button',{name:'Confirm',exact:true}).click();
    await expect(page.getByText(name,{exact:true})).toBeVisible();
    await tools.getByRole('link',{name:'Calendar'}).click();
    await inspect(page,info,'calendar');
    await page.locator('#id_first').fill(day);
    await page.locator('#id_last').fill(day);
    await page.locator('#id_name').fill(name);
    await page.getByLabel(/SIM-DES1/).check();
    const option = page.locator('#id_rule option').filter({hasText:name});
    await page.locator('#id_rule').selectOption(await option.getAttribute('value'));
    await page.getByRole('button',{name:'Publish shifts'}).click();
    await page.getByRole('button',{name:'Confirm',exact:true}).click();
    await expect(page.locator('table').getByText('Overdue',{exact:true})).toBeVisible();
    await tools.getByRole('link',{name:'Alert queue'}).click();
    await inspect(page,info,'alerts');
    await page.getByLabel('Station or shift').fill(name);
    await page.getByRole('button',{name:'Search',exact:true}).click();
    await page.locator('table a').first().click();
    await inspect(page,info,'handover');
    await page.locator('#id_officers').fill('Team A');
    await page.locator('#id_zero').check();
    await page.locator('#id_pending').fill('None');
    await page.locator('#id_handover').fill('Team B');
    await page.getByRole('button',{name:'Submit report'}).click();
    await page.getByRole('button',{name:'Confirm',exact:true}).click();
    await expect(page.getByText('Confirmed zero',{exact:true})).toBeVisible();
    await inspect(page,info,'history');
  });
}
