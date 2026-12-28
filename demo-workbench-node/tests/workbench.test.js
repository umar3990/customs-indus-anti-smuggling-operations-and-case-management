const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const { createApp } = require('../server');
const db = require('../db');

function request(server, method, reqPath, { headers = {}, body = null } = {}) {
  const { port } = server.address();
  return new Promise((resolve, reject) => {
    const req = http.request({ hostname: '127.0.0.1', port, path: reqPath, method, headers }, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => resolve({ status: res.statusCode, headers: res.headers, body: data }));
    });
    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}

async function startServer(basePath = '/demo-workbench') {
  const { app } = createApp({ basePath, sessionSecret: 'test-only-ephemeral-secret' });
  return new Promise((resolve) => {
    const server = app.listen(0, '127.0.0.1', () => resolve(server));
  });
}

test('SQLite database file exists and exposes 15 real tables via PRAGMA discovery', () => {
  assert.ok(fs.existsSync(db.DB_PATH), 'Expected SQLite file at ' + db.DB_PATH);
  const raw = new DatabaseSync(db.DB_PATH, { readOnly: true });
  const names = raw.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").all().map((r) => r.name);
  raw.close();
  assert.equal(names.length, 15);
  assert.ok(names.includes('auth_user'));
  assert.ok(names.includes('accounts_accessstate'));
  assert.ok(names.includes('accounts_event'));
  assert.ok(names.includes('django_migrations'));
});

test('Direct no-login routes, static assets, and configurable BASE_PATH work', async (t) => {
  const server = await startServer('/sandbox/indus');
  t.after(() => server.close());

  const root = await request(server, 'GET', '/');
  assert.equal(root.status, 302);
  assert.equal(root.headers.location, '/sandbox/indus/');

  for (const p of ['/sandbox/indus/', '/sandbox/indus/database/', '/sandbox/indus/scenarios/', '/sandbox/indus/testing/', '/sandbox/indus/static/app.css', '/sandbox/indus/static/fbr.png', '/sandbox/indus/static/customs.png', '/sandbox/indus/health/']) {
    const res = await request(server, 'GET', p);
    assert.equal(res.status, 200, `${p} expected 200, got ${res.status}`);
  }
});

test('HTTPS proxy cookies, CSRF enforcement, CRUD lifecycle, constraints, scenarios, and reset', async (t) => {
  const server = await startServer('/demo-workbench');
  t.after(() => server.close());

  const getRes = await request(server, 'GET', '/demo-workbench/', {
    headers: { 'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'demo.example.test' },
  });
  assert.equal(getRes.status, 200);
  const sid = (getRes.headers['set-cookie'] || []).find((c) => c.startsWith('indus_wb.sid='));
  assert.ok(sid, 'Expected indus_wb.sid Set-Cookie');
  assert.match(sid, /HttpOnly/i);
  assert.match(sid, /Secure/i);
  assert.match(sid, /SameSite=None/i);
  assert.match(sid, /Partitioned/i);

  const cookie = sid.split(';')[0];
  const csrf = getRes.body.match(/<meta name="csrf-token" content="([^"]+)">/)[1];
  const headers = {
    Cookie: cookie,
    'X-CSRF-Token': csrf,
    Origin: 'https://demo.example.test',
    'X-Forwarded-Host': 'demo.example.test',
    'X-Forwarded-Proto': 'https',
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };

  // Reject missing CSRF token, invalid token, and untrusted Origin
  const noTok = await request(server, 'POST', '/demo-workbench/api/tables/auth_group/', {
    headers: { Cookie: cookie, 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ name: 'Blocked' }),
  });
  assert.equal(noTok.status, 403);

  const badTok = await request(server, 'POST', '/demo-workbench/api/tables/auth_group/', {
    headers: { ...headers, 'X-CSRF-Token': 'invalid-token-value-0000' },
    body: JSON.stringify({ name: 'Blocked' }),
  });
  assert.equal(badTok.status, 403);

  const badOrigin = await request(server, 'POST', '/demo-workbench/api/tables/auth_group/', {
    headers: { ...headers, Origin: 'https://untrusted.example.org' },
    body: JSON.stringify({ name: 'Blocked' }),
  });
  assert.equal(badOrigin.status, 403);

  // Full CREATE -> READ -> PATCH -> PUT -> DELETE
  const created = await request(server, 'POST', '/demo-workbench/api/tables/auth_group/', {
    headers,
    body: JSON.stringify({ name: 'Standalone QA Group' }),
  });
  assert.equal(created.status, 201);
  const groupId = JSON.parse(created.body).record.id;

  const dup = await request(server, 'POST', '/demo-workbench/api/tables/auth_group/', {
    headers,
    body: JSON.stringify({ name: 'Standalone QA Group' }),
  });
  assert.equal(dup.status, 400);

  const patched = await request(server, 'PATCH', `/demo-workbench/api/tables/auth_group/${groupId}/`, {
    headers,
    body: JSON.stringify({ name: 'Standalone QA Patched' }),
  });
  assert.equal(patched.status, 200);
  assert.equal(JSON.parse(patched.body).record.name, 'Standalone QA Patched');

  const put = await request(server, 'PUT', `/demo-workbench/api/tables/auth_group/${groupId}/`, {
    headers,
    body: JSON.stringify({ name: 'Standalone QA Put' }),
  });
  assert.equal(put.status, 200);
  assert.equal(JSON.parse(put.body).record.name, 'Standalone QA Put');

  // ON DELETE PROTECT / RESTRICT blocks deleting referenced auth_user #1
  const protect = await request(server, 'DELETE', '/demo-workbench/api/tables/auth_user/1/', { headers });
  assert.equal(protect.status, 409);

  const deleted = await request(server, 'DELETE', `/demo-workbench/api/tables/auth_group/${groupId}/`, { headers });
  assert.equal(deleted.status, 200);

  // Run scenario & reset sandbox
  const scenario = await request(server, 'POST', '/demo-workbench/scenarios/unauthorized_audit/', { headers });
  assert.equal(scenario.status, 200);

  const reset = await request(server, 'POST', '/demo-workbench/api/reset/', { headers });
  assert.equal(reset.status, 200);
  assert.equal(JSON.parse(reset.body).stats.totalRecords, 64);
});

test('Root BASE_PATH=/ works cleanly with zero prefix', async (t) => {
  const server = await startServer('/');
  t.after(() => server.close());
  for (const p of ['/', '/database/', '/scenarios/', '/testing/', '/static/app.css', '/api/tables/']) {
    const res = await request(server, 'GET', p);
    assert.equal(res.status, 200, `${p} expected 200, got ${res.status}`);
  }
});

test.after(() => {
  db.closeDatabase();
  const rel = path.relative(process.cwd(), db.DB_PATH);
  assert.ok(!rel.startsWith('..'));
});
