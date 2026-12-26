// Standalone Express router for Customs Indus Demo Workbench.
// Operates exclusively on ./db.js (isolated SQLite database inside ./data/).
const express = require('express');
const db = require('./db');

function prettyJson(value) {
  if (value === null || value === undefined) return 'NULL';
  if (typeof value === 'object') return JSON.stringify(value, null, 2);
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value);
      if (parsed && typeof parsed === 'object') return JSON.stringify(parsed, null, 2);
    } catch {
      return value;
    }
  }
  return String(value);
}

function buildQueryUrl(base, current, overrides = {}) {
  const params = new URLSearchParams();
  const merged = { ...current, ...overrides };
  for (const [k, v] of Object.entries(merged)) {
    if (v !== undefined && v !== null && String(v) !== '') {
      params.set(k, String(v));
    }
  }
  const qs = params.toString();
  return qs ? `${base}?${qs}` : base;
}

function defaultFormValues(schema, existing = null) {
  const values = {};
  for (const col of schema.columns) {
    if (col.auto) continue;
    if (existing) {
      const raw = existing[col.name];
      if (col.type === 'jsonb') {
        values[col.name] = JSON.stringify(raw ?? {}, null, 2);
      } else if (col.type === 'boolean') {
        values[col.name] = Boolean(raw);
      } else if (raw === null || raw === undefined) {
        values[col.name] = '';
        values[`${col.name}__null`] = true;
      } else {
        values[col.name] = String(raw);
      }
    } else if (col.type === 'boolean') {
      values[col.name] = Boolean(col.default);
    } else if (col.type === 'jsonb') {
      values[col.name] = JSON.stringify(col.default ?? {}, null, 2);
    } else if (col.autoNowAdd) {
      values[col.name] = new Date().toISOString();
    } else if (col.nullable && col.default === null) {
      values[col.name] = '';
      values[`${col.name}__null`] = true;
    } else if (col.default !== undefined && col.default !== null) {
      values[col.name] = String(col.default);
    } else if (col.sensitiveKind === 'token') {
      values[col.name] = `syn_sess_${Math.random().toString(16).slice(2, 18)}`;
    } else if (col.sensitiveKind === 'session_payload') {
      values[col.name] = JSON.stringify({ synthetic: true, _auth_user_id: '1', generation: 0 }, null, 2);
    } else if (col.type === 'timestamptz') {
      values[col.name] = new Date(Date.now() + 86400000).toISOString();
    } else {
      values[col.name] = '';
    }
  }
  if (schema.syntheticCredentials) {
    values.demo_plaintext_password = existing ? db.getSyntheticPlaintext(existing.id) || '' : '';
  }
  return values;
}

function mergeExistingForPatch(schema, existing, body) {
  const merged = {};
  for (const col of schema.columns) {
    if (col.auto) continue;
    if (Object.prototype.hasOwnProperty.call(body, col.name)) {
      if (col.type === 'boolean') {
        merged[col.name] = body[col.name] === true || body[col.name] === 'true' || body[col.name] === 'on' || body[col.name] === 1 || body[col.name] === '1' ? 'on' : '';
      } else if (body[col.name] === null && col.nullable) {
        merged[`${col.name}__null`] = 'on';
        merged[col.name] = '';
      } else if (col.type === 'jsonb' && typeof body[col.name] === 'object' && body[col.name] !== null) {
        merged[col.name] = JSON.stringify(body[col.name]);
      } else {
        merged[col.name] = String(body[col.name] ?? '');
      }
    } else {
      const existingVal = existing[col.name];
      if (col.type === 'boolean') {
        merged[col.name] = existingVal ? 'on' : '';
      } else if (existingVal === null || existingVal === undefined) {
        merged[`${col.name}__null`] = 'on';
        merged[col.name] = '';
      } else if (col.type === 'jsonb') {
        merged[col.name] = JSON.stringify(existingVal);
      } else {
        merged[col.name] = String(existingVal);
      }
    }
  }
  if (schema.syntheticCredentials && Object.prototype.hasOwnProperty.call(body, 'demo_plaintext_password')) {
    merged.demo_plaintext_password = String(body.demo_plaintext_password || '');
  }
  return merged;
}

function createWorkbenchRouter(basePath = '/demo-workbench') {
  const bp = basePath === '/' ? '' : String(basePath || '').replace(/\/+$/, '');
  const router = express.Router();

  function addFlash(req, type, text) {
    if (!req.session.workbenchMessages) req.session.workbenchMessages = [];
    req.session.workbenchMessages.push({ type, text });
  }

  function safeReturnUrl(raw) {
    const fallback = `${bp}/`;
    const str = String(raw || '').trim();
    if (!str.startsWith('/') || str.startsWith('//') || str.includes('\\')) return fallback;
    if (bp && !str.startsWith(`${bp}/`) && str !== bp) return fallback;
    return str;
  }

  router.use((req, res, next) => {
    res.locals.explorerMessages = req.session.workbenchMessages
      ? req.session.workbenchMessages.splice(0)
      : [];
    res.locals.wbTab = '';
    res.locals.basePath = bp;
    res.locals.dbPath = db.DB_DISPLAY_PATH;
    next();
  });

  // 1. Dashboard
  router.get('/', (req, res) => {
    res.locals.wbTab = 'dashboard';
    const tables = db.listTables();
    const stats = db.getInventoryStats();
    const recentEvents = db.queryTable('accounts_event', { sort: 'id', dir: 'desc', page: 1, perPage: 10 }).rows;
    res.render('workbench/dashboard', {
      title: 'Demo Workbench',
      tables,
      stats,
      recentEvents,
      scenarios: db.SCENARIOS,
    });
  });

  // Reset & reseed isolated SQLite DB only
  router.post('/reset/', (req, res) => {
    db.resetSandbox();
    addFlash(req, 'ok', 'Isolated SQLite demonstration database reset and reseeded to its initial synthetic state.');
    res.redirect(safeReturnUrl(req.body.return_to));
  });

  // 2. Scenario Simulator
  router.get('/scenarios/', (req, res) => {
    res.locals.wbTab = 'scenarios';
    const stats = db.getInventoryStats();
    const lastResult = req.session.lastScenarioResult || null;
    delete req.session.lastScenarioResult;
    res.render('workbench/scenarios', {
      title: 'Scenario Simulator · Demo Workbench',
      scenarios: db.SCENARIOS,
      stats,
      lastResult,
    });
  });

  router.post('/scenarios/:id/', (req, res) => {
    const outcome = db.runScenario(req.params.id, bp || '/');
    const wantsJson = (req.get('accept') || '').includes('application/json');
    if (outcome.error) {
      if (wantsJson) return res.status(404).json(outcome);
      addFlash(req, 'stop', outcome.error);
      return res.redirect(`${bp}/scenarios/`);
    }
    if (wantsJson) {
      return res.status(outcome.ok ? 200 : 400).json({ ...outcome, stats: db.getInventoryStats() });
    }
    req.session.lastScenarioResult = outcome;
    addFlash(req, outcome.ok ? 'ok' : 'stop', outcome.message);
    return res.redirect(`${bp}/scenarios/`);
  });

  // 3. CRUD Testing Interface
  router.get('/testing/', (req, res) => {
    res.locals.wbTab = 'testing';
    res.render('workbench/testing', {
      title: 'CRUD Testing · Demo Workbench',
      tables: db.listTables(),
      stats: db.getInventoryStats(),
    });
  });

  // 4. CSRF-protected JSON API
  router.get('/api/tables/', (req, res) => {
    res.json({
      isolated: true,
      database: 'isolated_sqlite',
      dbFile: db.DB_DISPLAY_PATH,
      stats: db.getInventoryStats(),
      tables: db.listTables(),
    });
  });

  router.post('/api/reset/', (req, res) => {
    db.resetSandbox();
    res.json({
      ok: true,
      message: 'Isolated SQLite demonstration database reset and reseeded.',
      stats: db.getInventoryStats(),
    });
  });

  router.get('/api/tables/:table/', (req, res) => {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).json({ error: `Table "${req.params.table}" not found.` });
    const result = db.queryTable(schema.name, {
      q: req.query.q,
      filterCol: req.query.filter_col,
      filterVal: req.query.filter_val,
      sort: req.query.sort,
      dir: req.query.dir,
      page: req.query.page,
      perPage: req.query.per_page || 20,
    });
    return res.json({ table: schema.name, pk: schema.pk, ...result });
  });

  router.get('/api/tables/:table/:pk/', (req, res) => {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).json({ error: `Table "${req.params.table}" not found.` });
    const record = db.findRecord(schema.name, req.params.pk);
    if (!record) return res.status(404).json({ error: `Record ${schema.pk}=${req.params.pk} not found.` });
    const response = { table: schema.name, record, relations: db.getRelatedRecords(schema.name, record) };
    if (schema.syntheticCredentials) {
      response.syntheticPlaintextPassword = db.getSyntheticPlaintext(record.id);
    }
    return res.json(response);
  });

  router.post('/api/tables/:table/', (req, res) => {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).json({ error: `Table "${req.params.table}" not found.` });
    if (schema.editable === false) return res.status(400).json({ error: `Table "${schema.name}" is read-only.` });
    const cleanBody = req.body && typeof req.body === 'object' ? { ...req.body } : {};
    for (const col of schema.columns) {
      if (col.auto) continue;
      if (col.type === 'boolean' && Object.prototype.hasOwnProperty.call(cleanBody, col.name)) {
        cleanBody[col.name] = cleanBody[col.name] ? 'on' : '';
      } else if (col.type === 'jsonb' && typeof cleanBody[col.name] === 'object' && cleanBody[col.name] !== null) {
        cleanBody[col.name] = JSON.stringify(cleanBody[col.name]);
      } else if (cleanBody[col.name] === null && col.nullable) {
        cleanBody[`${col.name}__null`] = 'on';
        cleanBody[col.name] = '';
      }
    }
    const outcome = db.createRecord(schema.name, cleanBody);
    if (outcome.errors) return res.status(400).json({ ok: false, errors: outcome.errors });
    return res.status(201).json({ ok: true, table: schema.name, record: outcome.record });
  });

  function handleJsonUpdate(req, res) {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).json({ error: `Table "${req.params.table}" not found.` });
    if (schema.editable === false) return res.status(400).json({ error: `Table "${schema.name}" is read-only.` });
    const existing = db.findRecord(schema.name, req.params.pk);
    if (!existing) return res.status(404).json({ error: `Record ${schema.pk}=${req.params.pk} not found.` });
    const outcome = db.updateRecord(schema.name, req.params.pk, mergeExistingForPatch(schema, existing, req.body || {}));
    if (outcome.errors) return res.status(400).json({ ok: false, errors: outcome.errors });
    return res.json({ ok: true, table: schema.name, record: outcome.record });
  }

  router.put('/api/tables/:table/:pk/', handleJsonUpdate);
  router.patch('/api/tables/:table/:pk/', handleJsonUpdate);

  router.delete('/api/tables/:table/:pk/', (req, res) => {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).json({ error: `Table "${req.params.table}" not found.` });
    if (schema.editable === false) return res.status(400).json({ error: `Table "${schema.name}" is read-only.` });
    const outcome = db.deleteRecord(schema.name, req.params.pk);
    if (outcome.notFound) return res.status(404).json({ error: `Record ${schema.pk}=${req.params.pk} not found.` });
    if (outcome.constraintError) return res.status(409).json({ ok: false, error: outcome.constraintError });
    return res.json({ ok: true, deleted: true, cascaded: outcome.cascaded });
  });

  // 5. Database Explorer
  router.get('/database/', (req, res) => {
    res.locals.wbTab = 'database';
    const allTables = db.listTables();
    const q = String(req.query.q || '').trim().toLowerCase();
    const category = String(req.query.category || '');
    const fill = String(req.query.fill || '');

    let tables = allTables;
    if (q) {
      tables = tables.filter(
        (t) =>
          t.name.toLowerCase().includes(q) ||
          t.model.toLowerCase().includes(q) ||
          t.description.toLowerCase().includes(q) ||
          t.columns.some((c) => c.name.toLowerCase().includes(q)),
      );
    }
    if (category) tables = tables.filter((t) => t.category === category);
    if (fill === 'populated') tables = tables.filter((t) => t.count > 0);
    else if (fill === 'empty') tables = tables.filter((t) => t.count === 0);

    res.render('workbench/index', {
      title: 'Database Explorer · Demo Workbench',
      tables,
      allTablesCount: allTables.length,
      categories: [...new Set(allTables.map((t) => t.category))].sort(),
      q: String(req.query.q || ''),
      category,
      fill,
      relationships: db.getAllRelationships(),
      stats: db.getInventoryStats(),
    });
  });

  router.get('/database/:table/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) {
      return res.status(404).render('error', { title: 'Table not found', status: 404, message: `Table "${req.params.table}" does not exist.` });
    }
    const q = String(req.query.q || '').trim().slice(0, 150);
    const filterCol = String(req.query.filter_col || '');
    const filterVal = String(req.query.filter_val || '').trim().slice(0, 150);
    const sort = String(req.query.sort || schema.defaultSort);
    const dir = req.query.dir === 'asc' || req.query.dir === 'desc' ? req.query.dir : schema.defaultDir;
    const result = db.queryTable(schema.name, { q, filterCol, filterVal, sort, dir, page: req.query.page || '1', perPage: req.query.per_page || '20' });
    const baseState = { q, filter_col: filterCol, filter_val: filterVal, sort: result.sort, dir: result.dir, per_page: result.perPage };
    const makeSortUrl = (colName) => {
      const nextDir = result.sort === colName && result.dir === 'asc' ? 'desc' : 'asc';
      return buildQueryUrl(`${bp}/database/${schema.name}/`, baseState, { sort: colName, dir: nextDir, page: 1 });
    };
    const makePageUrl = (pageNum) => buildQueryUrl(`${bp}/database/${schema.name}/`, baseState, { page: pageNum });

    res.render('workbench/table', {
      title: `${schema.name} · Database Explorer`,
      schema,
      result,
      q,
      filterCol,
      filterVal,
      makeSortUrl,
      makePageUrl,
      getSyntheticPlaintext: db.getSyntheticPlaintext,
      prettyJson,
      tableList: db.listTables(),
    });
  });

  router.get('/database/:table/new/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    if (schema.editable === false) {
      addFlash(req, 'stop', `Table "${schema.name}" is read-only migration history.`);
      return res.redirect(`${bp}/database/${schema.name}/`);
    }
    res.render('workbench/form', {
      title: `Create ${schema.name} record`,
      schema,
      record: null,
      values: defaultFormValues(schema, null),
      errors: {},
      fkOptions: db.getFkOptions(schema.name),
      isNew: true,
      submitLabel: 'Create record',
    });
  });

  router.post('/database/:table/new/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    if (schema.editable === false) return res.status(400).render('error', { title: 'Read-only table', status: 400, message: `${schema.name} is read-only.` });
    const outcome = db.createRecord(schema.name, req.body);
    if (outcome.errors) {
      return res.status(400).render('workbench/form', {
        title: `Create ${schema.name} record`,
        schema,
        record: null,
        values: { ...req.body },
        errors: outcome.errors,
        fkOptions: db.getFkOptions(schema.name),
        isNew: true,
        submitLabel: 'Create record',
      });
    }
    const pkVal = outcome.record[schema.pk];
    addFlash(req, 'ok', `Created ${schema.name} record (${schema.pk}=${pkVal}) in the isolated SQLite database.`);
    res.redirect(`${bp}/database/${schema.name}/${encodeURIComponent(pkVal)}/`);
  });

  router.get('/database/:table/:pk/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    const record = db.findRecord(schema.name, req.params.pk);
    if (!record) return res.status(404).render('error', { title: 'Record not found', status: 404, message: `No record found in ${schema.name} with ${schema.pk}=${req.params.pk}.` });
    res.render('workbench/detail', {
      title: `${schema.name} #${record[schema.pk]}`,
      schema,
      record,
      relations: db.getRelatedRecords(schema.name, record),
      plaintext: schema.syntheticCredentials ? db.getSyntheticPlaintext(record.id) : null,
      prettyJson,
      confirmDelete: req.query.confirm === 'delete',
      tableList: db.listTables(),
    });
  });

  router.get('/database/:table/:pk/edit/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    if (schema.editable === false) {
      addFlash(req, 'stop', `Table "${schema.name}" is read-only migration history.`);
      return res.redirect(`${bp}/database/${schema.name}/${encodeURIComponent(req.params.pk)}/`);
    }
    const record = db.findRecord(schema.name, req.params.pk);
    if (!record) return res.status(404).render('error', { title: 'Record not found', status: 404, message: 'Record not found.' });
    res.render('workbench/form', {
      title: `Edit ${schema.name} (${schema.pk}=${record[schema.pk]})`,
      schema,
      record,
      values: defaultFormValues(schema, record),
      errors: {},
      fkOptions: db.getFkOptions(schema.name),
      isNew: false,
      submitLabel: 'Save changes',
    });
  });

  router.post('/database/:table/:pk/edit/', (req, res) => {
    res.locals.wbTab = 'database';
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    if (schema.editable === false) return res.status(400).render('error', { title: 'Read-only table', status: 400, message: `${schema.name} is read-only.` });
    const existing = db.findRecord(schema.name, req.params.pk);
    if (!existing) return res.status(404).render('error', { title: 'Record not found', status: 404, message: 'Record not found.' });
    const outcome = db.updateRecord(schema.name, req.params.pk, req.body);
    if (outcome.errors) {
      return res.status(400).render('workbench/form', {
        title: `Edit ${schema.name} (${schema.pk}=${existing[schema.pk]})`,
        schema,
        record: existing,
        values: { ...req.body },
        errors: outcome.errors,
        fkOptions: db.getFkOptions(schema.name),
        isNew: false,
        submitLabel: 'Save changes',
      });
    }
    const pkVal = outcome.record[schema.pk];
    addFlash(req, 'ok', `Saved changes to ${schema.name} (${schema.pk}=${pkVal}) in the isolated SQLite database.`);
    res.redirect(`${bp}/database/${schema.name}/${encodeURIComponent(pkVal)}/`);
  });

  function handleDelete(req, res) {
    const schema = db.getSchema(req.params.table);
    if (!schema) return res.status(404).render('error', { title: 'Table not found', status: 404, message: 'Unknown table.' });
    if (schema.editable === false) {
      addFlash(req, 'stop', `Table "${schema.name}" is read-only migration history.`);
      return res.redirect(`${bp}/database/${schema.name}/`);
    }
    const outcome = db.deleteRecord(schema.name, req.params.pk);
    if (outcome.notFound) return res.status(404).render('error', { title: 'Record not found', status: 404, message: 'Record not found.' });
    if (outcome.constraintError) {
      addFlash(req, 'stop', outcome.constraintError);
      return res.redirect(`${bp}/database/${schema.name}/${encodeURIComponent(req.params.pk)}/`);
    }
    const cascadeNote = outcome.cascaded && outcome.cascaded.length
      ? ` Cascaded: ${outcome.cascaded.join('; ')}.`
      : '';
    addFlash(req, 'ok', `Deleted ${schema.name} (${schema.pk}=${req.params.pk}) from the isolated SQLite database.${cascadeNote}`);
    return res.redirect(`${bp}/database/${schema.name}/`);
  }

  router.post('/database/:table/:pk/delete/', handleDelete);
  router.delete('/database/:table/:pk/delete/', handleDelete);

  return router;
}

module.exports = createWorkbenchRouter;
