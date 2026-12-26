// Isolated, disposable SQLite demonstration database for the Customs Indus Demo Workbench.
// Uses Node.js 22 built-in node:sqlite (DatabaseSync) stored at data/demo-workbench.sqlite.
// NEVER connects to store.js (main app auth), process.env secrets, or any live database.
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { DatabaseSync } = require('node:sqlite');
const bcrypt = require('bcryptjs');

const DATA_DIR = path.resolve(__dirname, 'data');
const DEFAULT_DB_FILE = path.join(DATA_DIR, 'demo-workbench.sqlite');

function resolveDbPath() {
  const configured = (process.env.DEMO_WORKBENCH_DB_PATH || '').trim();
  if (!configured) return DEFAULT_DB_FILE;
  const resolved = path.resolve(DATA_DIR, configured);
  if (!resolved.startsWith(DATA_DIR + path.sep)) {
    throw new Error('DEMO_WORKBENCH_DB_PATH must stay inside the data/ directory.');
  }
  return resolved;
}

const DB_PATH = resolveDbPath();
const DB_DISPLAY_PATH = path.relative(__dirname, DB_PATH).replace(/\\/g, '/');

// Metadata describing the actual Django application/framework tables from config/settings.py & accounts/models.py
const TABLE_METADATA = {
  auth_user: {
    model: 'django.contrib.auth.models.User',
    source: 'django.contrib.auth (referenced by accounts.AccessState & accounts.views)',
    category: 'Authentication',
    description: 'User accounts for authentication, staff status, and superuser flags.',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'username',
    syntheticCredentials: true,
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      id: { description: 'Auto-incrementing primary key.' },
      username: { maxLength: 150, unique: true, pattern: /^[\w.@+-]+$/, patternMsg: 'Letters, digits and @/./+/-/_ only.' },
      password: { maxLength: 128, sensitiveKind: 'hash', description: 'Hashed password value (never stored in plaintext in Django).' },
      first_name: { maxLength: 150, allowBlank: true },
      last_name: { maxLength: 150, allowBlank: true },
      email: { maxLength: 254, allowBlank: true, inputType: 'email' },
      is_superuser: { description: 'Grants technical administrator privileges across the app.' },
      is_staff: { description: 'Allows access to the Django admin site.' },
      is_active: { description: 'Designates whether this user can sign in.' },
      date_joined: { autoNowAdd: true },
    },
  },
  accounts_accessstate: {
    model: 'accounts.models.AccessState',
    source: 'accounts/models.py & migrations 0001–0002',
    category: 'Access Control',
    description: 'Per-user session generation, temporary password flag, and assigned office label.',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'office',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      user_id: { unique: true, description: 'One-to-one reference to auth_user (ON DELETE PROTECT / RESTRICT).' },
      generation: { min: 0, description: 'Incremented on deactivation or password reset to revoke active sessions.' },
      temporary: { description: 'Forces password change before accessing workspace routes.' },
      office: { maxLength: 100, allowBlank: true, description: 'Display-only Collectorate or field station office label.' },
    },
  },
  accounts_role: {
    model: 'accounts.models.Role',
    source: 'accounts/models.py & migration 0002',
    category: 'Access Control',
    description: 'Delegated read-permission roles assigned to ordinary officer accounts.',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'name',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      name: { maxLength: 80, unique: true },
      directory_read: { description: 'View officer directory permission.' },
      audit_read: { description: 'View activity log permission.' },
    },
  },
  accounts_accessstate_roles: {
    model: 'AccessState.roles (M2M through table)',
    source: 'accounts/migrations/0002_event_role_accessstate_office_accessstate_roles.py',
    category: 'Access Control',
    description: 'Many-to-many join table linking officer access states to assigned roles.',
    pk: 'id',
    autoPk: true,
    editable: true,
    uniqueTogether: [['accessstate_id', 'role_id']],
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {},
  },
  accounts_event: {
    model: 'accounts.models.Event',
    source: 'accounts/models.py & migration 0002',
    category: 'Audit & Telemetry',
    description: 'Append-style activity and access-denial log with JSONB change payloads.',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'action',
    defaultSort: 'id',
    defaultDir: 'desc',
    columnMeta: {
      happened: { autoNowAdd: true },
      actor_id: { softFk: { table: 'auth_user', column: 'id', onDelete: 'SET NULL', soft: true }, description: 'Soft reference to auth_user.id (NULL for unauthenticated events).' },
      actor: { maxLength: 150 },
      action: { maxLength: 80 },
      target: { maxLength: 100, allowBlank: true },
      changes: { isJson: true, description: 'Structured before/after or field change metadata.' },
    },
  },
  accounts_seedreceipt: {
    model: 'accounts.models.SeedReceipt',
    source: 'accounts/models.py & migration 0003_seedreceipt.py',
    category: 'Operations',
    description: 'Tracks applied synthetic or reviewed seed batches to keep provisioning idempotent.',
    pk: 'batch',
    autoPk: false,
    editable: true,
    labelField: 'batch',
    defaultSort: 'batch',
    defaultDir: 'asc',
    columnMeta: {
      batch: { maxLength: 80, unique: true },
      applied_at: { autoNowAdd: true },
    },
  },
  django_session: {
    model: 'django.contrib.sessions.models.Session',
    source: 'django.contrib.sessions (SessionMiddleware)',
    category: 'Authentication',
    description: 'Server-side session rows storing synthetic session keys, serialized payloads, and expiry.',
    pk: 'session_key',
    autoPk: false,
    editable: true,
    labelField: 'session_key',
    defaultSort: 'expire_date',
    defaultDir: 'desc',
    columnMeta: {
      session_key: { maxLength: 40, unique: true, sensitiveKind: 'token', description: 'Synthetic session identifier (prefixed syn_sess_).' },
      session_data: { sensitiveKind: 'session_payload', isJsonPreview: true, description: 'Synthetic serialized session payload (generation, last_activity, _auth_user_id).' },
    },
  },
  auth_group: {
    model: 'django.contrib.auth.models.Group',
    source: 'django.contrib.auth',
    category: 'Authentication',
    description: 'Django built-in permission groups (unused by custom Role model; included for schema completeness).',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'name',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      name: { maxLength: 150, unique: true },
    },
  },
  auth_permission: {
    model: 'django.contrib.auth.models.Permission',
    source: 'django.contrib.auth',
    category: 'Authentication',
    description: 'Django built-in model-level permissions generated during migrations.',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'codename',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      name: { maxLength: 255 },
      content_type_id: { min: 1 },
      codename: { maxLength: 100 },
    },
  },
  django_content_type: {
    model: 'django.contrib.contenttypes.models.ContentType',
    source: 'django.contrib.contenttypes',
    category: 'Framework',
    description: 'Registry of installed Django models referenced by auth_permission and django_admin_log.',
    pk: 'id',
    autoPk: true,
    editable: true,
    uniqueTogether: [['app_label', 'model']],
    labelField: 'model',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      app_label: { maxLength: 100 },
      model: { maxLength: 100 },
    },
  },
  auth_group_permissions: {
    model: 'Group.permissions (M2M through table)',
    source: 'django.contrib.auth',
    category: 'Authentication',
    description: 'Many-to-many join table linking auth_group to auth_permission (empty; custom Role model is used instead).',
    pk: 'id',
    autoPk: true,
    editable: true,
    uniqueTogether: [['group_id', 'permission_id']],
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {},
  },
  auth_user_groups: {
    model: 'User.groups (M2M through table)',
    source: 'django.contrib.auth',
    category: 'Authentication',
    description: 'Many-to-many join table linking auth_user to auth_group (empty; delegated roles live in accounts_accessstate_roles).',
    pk: 'id',
    autoPk: true,
    editable: true,
    uniqueTogether: [['user_id', 'group_id']],
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {},
  },
  auth_user_user_permissions: {
    model: 'User.user_permissions (M2M through table)',
    source: 'django.contrib.auth',
    category: 'Authentication',
    description: 'Many-to-many join table for direct per-user Django permissions (empty by design).',
    pk: 'id',
    autoPk: true,
    editable: true,
    uniqueTogether: [['user_id', 'permission_id']],
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {},
  },
  django_admin_log: {
    model: 'django.contrib.admin.models.LogEntry',
    source: 'django.contrib.admin',
    category: 'Audit & Telemetry',
    description: 'Django admin site action log (empty until an action is taken in /admin/).',
    pk: 'id',
    autoPk: true,
    editable: true,
    labelField: 'object_repr',
    defaultSort: 'id',
    defaultDir: 'desc',
    columnMeta: {
      action_time: { autoNowAdd: true },
      object_repr: { maxLength: 200 },
      action_flag: { min: 1, description: '1 = Addition, 2 = Change, 3 = Deletion.' },
      change_message: { allowBlank: true },
    },
  },
  django_migrations: {
    model: 'django.db.migrations.recorder.MigrationRecorder',
    source: 'django.db.migrations',
    category: 'Framework',
    description: 'Tracks applied schema migrations for accounts and built-in Django apps.',
    pk: 'id',
    autoPk: true,
    editable: false,
    labelField: 'name',
    defaultSort: 'id',
    defaultDir: 'asc',
    columnMeta: {
      app: { maxLength: 255 },
      name: { maxLength: 255 },
      applied: { autoNowAdd: true },
    },
  },
};

const ORDERED_TABLE_NAMES = Object.keys(TABLE_METADATA);

const DDL_STATEMENTS = [
  `CREATE TABLE auth_user (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,
    first_name VARCHAR(150) NOT NULL DEFAULT '',
    last_name VARCHAR(150) NOT NULL DEFAULT '',
    email VARCHAR(254) NOT NULL DEFAULT '',
    is_superuser BOOLEAN NOT NULL DEFAULT 0,
    is_staff BOOLEAN NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    last_login TIMESTAMPTZ NULL,
    date_joined TIMESTAMPTZ NOT NULL
  )`,
  `CREATE TABLE accounts_role (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(80) NOT NULL UNIQUE,
    directory_read BOOLEAN NOT NULL DEFAULT 0,
    audit_read BOOLEAN NOT NULL DEFAULT 0
  )`,
  `CREATE TABLE accounts_accessstate (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES auth_user(id) ON DELETE RESTRICT,
    generation BIGINT NOT NULL DEFAULT 0 CHECK (generation >= 0),
    temporary BOOLEAN NOT NULL DEFAULT 0,
    office VARCHAR(100) NOT NULL DEFAULT ''
  )`,
  `CREATE TABLE accounts_accessstate_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accessstate_id INTEGER NOT NULL REFERENCES accounts_accessstate(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES accounts_role(id) ON DELETE CASCADE,
    UNIQUE (accessstate_id, role_id)
  )`,
  `CREATE TABLE accounts_event (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    happened TIMESTAMPTZ NOT NULL,
    actor_id INTEGER NULL,
    actor VARCHAR(150) NOT NULL,
    action VARCHAR(80) NOT NULL,
    target VARCHAR(100) NOT NULL DEFAULT '',
    denied BOOLEAN NOT NULL DEFAULT 0,
    changes JSONB NOT NULL DEFAULT '{}'
  )`,
  `CREATE TABLE accounts_seedreceipt (
    batch VARCHAR(80) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL
  )`,
  `CREATE TABLE django_session (
    session_key VARCHAR(40) PRIMARY KEY,
    session_data TEXT NOT NULL,
    expire_date TIMESTAMPTZ NOT NULL
  )`,
  `CREATE TABLE auth_group (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(150) NOT NULL UNIQUE
  )`,
  `CREATE TABLE django_content_type (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_label VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    UNIQUE (app_label, model)
  )`,
  `CREATE TABLE auth_permission (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    content_type_id INTEGER NOT NULL REFERENCES django_content_type(id) ON DELETE CASCADE,
    codename VARCHAR(100) NOT NULL
  )`,
  `CREATE TABLE auth_group_permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES auth_group(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES auth_permission(id) ON DELETE CASCADE,
    UNIQUE (group_id, permission_id)
  )`,
  `CREATE TABLE auth_user_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    group_id INTEGER NOT NULL REFERENCES auth_group(id) ON DELETE CASCADE,
    UNIQUE (user_id, group_id)
  )`,
  `CREATE TABLE auth_user_user_permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES auth_permission(id) ON DELETE CASCADE,
    UNIQUE (user_id, permission_id)
  )`,
  `CREATE TABLE django_admin_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_time TIMESTAMPTZ NOT NULL,
    object_id TEXT NULL,
    object_repr VARCHAR(200) NOT NULL,
    action_flag SMALLINT NOT NULL CHECK (action_flag >= 1),
    change_message TEXT NOT NULL DEFAULT '',
    content_type_id INTEGER NULL REFERENCES django_content_type(id) ON DELETE SET NULL,
    user_id INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE
  )`,
  `CREATE TABLE django_migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    applied TIMESTAMPTZ NOT NULL
  )`,
];

const SEED_USER_PLAINTEXTS = {
  'syn.admin': 'SynDemo!RootKey#01',
  'syn.collector': 'SynDemo!Collector#02',
  'syn.deputy': 'SynDemo!Deputy#03',
  'syn.subinspector': 'SynDemo!FieldOps#04',
  'syn.temp_officer': 'SynDemo!TempPass#05',
  'syn.archived': 'SynDemo!Inactive#06',
};

/** @type {DatabaseSync | null} */
let db = null;
/** @type {Array<object>} */
let SCHEMA = [];
/** @type {Map<string, object>} */
let SCHEMA_MAP = new Map();
/** Isolated sandbox-only plaintext reference ledger (auth_user.id -> plaintext) */
let syntheticPlaintextPasswords = new Map();

function qIdent(name) {
  return `"${String(name).replace(/"/g, '""')}"`;
}

function hashSynthetic(plaintext) {
  return `syn_bcrypt$${bcrypt.hashSync(String(plaintext), 8)}`;
}

function isoHoursAgo(hours) {
  return new Date(Date.now() - hours * 3600 * 1000).toISOString();
}

function isoHoursFromNow(hours) {
  return new Date(Date.now() + hours * 3600 * 1000).toISOString();
}

function normalizeSqlType(rawType) {
  return String(rawType || 'TEXT').trim().toLowerCase();
}

function parseDefaultValue(rawDefault, sqlType) {
  if (rawDefault === null || rawDefault === undefined) return null;
  const trimmed = String(rawDefault).trim();
  if (trimmed === "''") return '';
  if (sqlType === 'boolean') return trimmed === '1' || trimmed.toLowerCase() === 'true';
  if (sqlType === 'jsonb') return {};
  if (/^-?\d+$/.test(trimmed)) return parseInt(trimmed, 10);
  if (trimmed.startsWith("'") && trimmed.endsWith("'")) return trimmed.slice(1, -1);
  return trimmed;
}

function discoverSchemaFromSqlite() {
  const tableRows = db
    .prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    .all();
  const discoveredNames = tableRows.map((r) => r.name);

  // Order known tables first for consistent UI presentation, then any additional discovered tables
  const ordered = [
    ...ORDERED_TABLE_NAMES.filter((n) => discoveredNames.includes(n)),
    ...discoveredNames.filter((n) => !ORDERED_TABLE_NAMES.includes(n)).sort(),
  ];

  const schemas = ordered.map((tableName) => {
    const meta = TABLE_METADATA[tableName] || {
      model: 'Discovered SQLite table',
      source: 'sqlite_master',
      category: 'Other',
      description: 'Automatically discovered table from the SQLite database.',
      pk: 'id',
      autoPk: false,
      editable: true,
      defaultSort: 'rowid',
      defaultDir: 'asc',
      columnMeta: {},
    };

    const pragmaCols = db.prepare(`PRAGMA table_info(${qIdent(tableName)})`).all();
    const fkRows = db.prepare(`PRAGMA foreign_key_list(${qIdent(tableName)})`).all();
    const fkMap = new Map();
    for (const fk of fkRows) {
      const rule = String(fk.on_delete || 'NO ACTION').toUpperCase();
      fkMap.set(fk.from, {
        table: fk.table,
        column: fk.to,
        onDelete: rule === 'RESTRICT' ? 'PROTECT' : rule,
        soft: false,
      });
    }

    const indexList = db.prepare(`PRAGMA index_list(${qIdent(tableName)})`).all();
    const uniqueSingle = new Set();
    for (const idx of indexList) {
      if (!idx.unique) continue;
      const idxCols = db.prepare(`PRAGMA index_info(${qIdent(idx.name)})`).all();
      if (idxCols.length === 1) uniqueSingle.add(idxCols[0].name);
    }

    const columns = pragmaCols.map((c) => {
      const cMeta = (meta.columnMeta && meta.columnMeta[c.name]) || {};
      const sqlType = normalizeSqlType(c.type);
      const isPk = Number(c.pk) > 0;
      const isAuto = isPk && Boolean(meta.autoPk) && sqlType === 'integer';
      const fk = fkMap.get(c.name) || cMeta.softFk || null;
      const isNullable = !isPk && Number(c.notnull) === 0;
      const hasDefault = c.dflt_value !== null && c.dflt_value !== undefined;
      return {
        name: c.name,
        type: sqlType,
        nullable: isNullable,
        pk: isPk,
        auto: isAuto,
        unique: Boolean(isPk || uniqueSingle.has(c.name) || cMeta.unique),
        required: !isNullable && !hasDefault && !isAuto && !cMeta.allowBlank,
        allowBlank: Boolean(cMeta.allowBlank),
        default: hasDefault ? parseDefaultValue(c.dflt_value, sqlType) : (isNullable ? null : undefined),
        maxLength: cMeta.maxLength,
        min: cMeta.min,
        pattern: cMeta.pattern,
        patternMsg: cMeta.patternMsg,
        inputType: cMeta.inputType,
        autoNowAdd: Boolean(cMeta.autoNowAdd),
        sensitiveKind: cMeta.sensitiveKind,
        isJsonPreview: Boolean(cMeta.isJsonPreview),
        fk,
        description: cMeta.description || '',
      };
    });

    const pkCol = columns.find((c) => c.pk);
    return {
      name: tableName,
      model: meta.model,
      source: meta.source,
      category: meta.category,
      description: meta.description,
      pk: pkCol ? pkCol.name : meta.pk,
      autoPk: Boolean(meta.autoPk),
      editable: meta.editable !== false,
      labelField: meta.labelField,
      syntheticCredentials: Boolean(meta.syntheticCredentials),
      uniqueTogether: meta.uniqueTogether || [],
      defaultSort: meta.defaultSort || (pkCol ? pkCol.name : columns[0]?.name),
      defaultDir: meta.defaultDir || 'asc',
      columns,
    };
  });

  SCHEMA = schemas;
  SCHEMA_MAP = new Map(schemas.map((s) => [s.name, s]));
}

function hydratePlaintextLedger() {
  syntheticPlaintextPasswords = new Map();
  const rows = db.prepare('SELECT id, username FROM auth_user').all();
  for (const r of rows) {
    if (SEED_USER_PLAINTEXTS[r.username]) {
      syntheticPlaintextPasswords.set(Number(r.id), SEED_USER_PLAINTEXTS[r.username]);
    }
  }
}

function openDatabase() {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  db = new DatabaseSync(DB_PATH);
  db.exec('PRAGMA journal_mode = DELETE;');
  db.exec('PRAGMA foreign_keys = ON;');
}

function seedAllTables() {
  syntheticPlaintextPasswords = new Map();

  const insertUser = db.prepare(`
    INSERT INTO auth_user (username, password, first_name, last_name, email, is_superuser, is_staff, is_active, last_login, date_joined)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  const seedUsers = [
    ['syn.admin', 'Tariq', 'Mahmood', 'syn.admin@demo.invalid', 1, 1, 1, isoHoursAgo(2), isoHoursAgo(720)],
    ['syn.collector', 'Amina', 'Siddiqui', 'syn.collector@demo.invalid', 0, 0, 1, isoHoursAgo(5), isoHoursAgo(600)],
    ['syn.deputy', 'Kamran', 'Raza', 'syn.deputy@demo.invalid', 0, 0, 1, isoHoursAgo(28), isoHoursAgo(480)],
    ['syn.subinspector', 'Bilal', 'Qureshi', 'syn.subinspector@demo.invalid', 0, 0, 1, isoHoursAgo(49), isoHoursAgo(350)],
    ['syn.temp_officer', 'Nadia', 'Farooq', 'syn.temp@demo.invalid', 0, 0, 1, null, isoHoursAgo(18)],
    ['syn.archived', 'Zeeshan', 'Abbasi', '', 0, 0, 0, isoHoursAgo(420), isoHoursAgo(900)],
  ];
  const userIds = seedUsers.map((u) => {
    const plain = SEED_USER_PLAINTEXTS[u[0]];
    const res = insertUser.run(u[0], hashSynthetic(plain), u[1], u[2], u[3], u[4], u[5], u[6], u[7], u[8]);
    const id = Number(res.lastInsertRowid);
    syntheticPlaintextPasswords.set(id, plain);
    return id;
  });

  const insertRole = db.prepare('INSERT INTO accounts_role (name, directory_read, audit_read) VALUES (?, ?, ?)');
  const roleCollector = Number(insertRole.run('Collector (synthetic)', 1, 1).lastInsertRowid);
  const roleAuditor = Number(insertRole.run('Internal Audit Viewer (synthetic)', 0, 1).lastInsertRowid);
  const roleDirectory = Number(insertRole.run('Establishment Clerk (synthetic)', 1, 0).lastInsertRowid);
  const roleSubInspector = Number(insertRole.run('Sub-Inspector (synthetic)', 0, 0).lastInsertRowid);

  const insertState = db.prepare('INSERT INTO accounts_accessstate (user_id, generation, temporary, office) VALUES (?, ?, ?, ?)');
  const accessIds = [
    Number(insertState.run(userIds[0], 1, 0, 'HQ Enforcement Indus (Synthetic)').lastInsertRowid),
    Number(insertState.run(userIds[1], 2, 0, 'Collectorate Indus (Synthetic)').lastInsertRowid),
    Number(insertState.run(userIds[2], 1, 0, 'Regional Station Multan (Synthetic)').lastInsertRowid),
    Number(insertState.run(userIds[3], 0, 0, 'Checkpost Sukkur (Synthetic)').lastInsertRowid),
    Number(insertState.run(userIds[4], 0, 1, 'Mobile Squad Rahim Yar Khan (Synthetic)').lastInsertRowid),
    Number(insertState.run(userIds[5], 4, 0, '').lastInsertRowid),
  ];

  const insertJoin = db.prepare('INSERT INTO accounts_accessstate_roles (accessstate_id, role_id) VALUES (?, ?)');
  insertJoin.run(accessIds[1], roleCollector);
  insertJoin.run(accessIds[2], roleAuditor);
  insertJoin.run(accessIds[2], roleDirectory);
  insertJoin.run(accessIds[3], roleSubInspector);
  insertJoin.run(accessIds[4], roleSubInspector);

  const insertEvent = db.prepare('INSERT INTO accounts_event (happened, actor_id, actor, action, target, denied, changes) VALUES (?, ?, ?, ?, ?, ?, ?)');
  const seedEvents = [
    [isoHoursAgo(96), null, 'Provisioner', 'Seed batch applied', 'syn-batch-01', 0, { accounts: ['syn.admin', 'syn.collector', 'syn.subinspector'] }],
    [isoHoursAgo(72), userIds[0], 'syn.admin', 'Role created', `Role ${roleCollector}`, 0, { before: {}, after: { name: 'Collector (synthetic)', directory_read: true, audit_read: true } }],
    [isoHoursAgo(64), userIds[0], 'syn.admin', 'Access assigned', `Account ${userIds[1]}`, 0, { before: { office: '', roles: [] }, after: { office: 'Collectorate Indus (Synthetic)', roles: [roleCollector] } }],
    [isoHoursAgo(50), userIds[3], 'syn.subinspector', 'GET activity', '', 1, {}],
    [isoHoursAgo(48), null, 'Unauthenticated', 'Sign in', '', 1, { reason: 'synthetic_invalid_credentials' }],
    [isoHoursAgo(36), userIds[0], 'syn.admin', 'Account deactivated', `Account ${userIds[5]}`, 0, { before: { is_active: true, generation: 3 }, after: { is_active: false, generation: 4 } }],
    [isoHoursAgo(24), userIds[1], 'syn.collector', 'Directory viewed', '', 0, {}],
    [isoHoursAgo(18), userIds[0], 'syn.admin', 'Account created', `Account ${userIds[4]}`, 0, { temporary_password: true, office: 'Mobile Squad Rahim Yar Khan (Synthetic)' }],
    [isoHoursAgo(12), userIds[2], 'syn.deputy', 'Profile edited', `Account ${userIds[2]}`, 0, { fields: ['email', 'last_name'] }],
    [isoHoursAgo(5), userIds[1], 'syn.collector', 'Sign in', '', 0, {}],
    [isoHoursAgo(4), userIds[1], 'syn.collector', 'Activity log viewed', '', 0, {}],
    [isoHoursAgo(2), userIds[0], 'syn.admin', 'Sign in', '', 0, {}],
    [isoHoursAgo(1), userIds[0], 'syn.admin', 'Role updated', `Role ${roleAuditor}`, 0, { before: { name: 'Internal Audit Viewer (synthetic)', directory_read: false, audit_read: false }, after: { name: 'Internal Audit Viewer (synthetic)', directory_read: false, audit_read: true } }],
  ];
  for (const ev of seedEvents) {
    insertEvent.run(ev[0], ev[1], ev[2], ev[3], ev[4], ev[5], JSON.stringify(ev[6]));
  }

  const insertReceipt = db.prepare('INSERT INTO accounts_seedreceipt (batch, applied_at) VALUES (?, ?)');
  insertReceipt.run('syn-i05a-01', isoHoursAgo(96));
  insertReceipt.run('syn-explorer-sandbox-02', isoHoursAgo(1));

  const insertSession = db.prepare('INSERT INTO django_session (session_key, session_data, expire_date) VALUES (?, ?, ?)');
  insertSession.run(
    'syn_sess_' + crypto.randomBytes(12).toString('hex'),
    JSON.stringify({ synthetic: true, _auth_user_id: String(userIds[0]), _auth_user_backend: 'django.contrib.auth.backends.ModelBackend', generation: 1, last_activity: Math.floor(Date.now() / 1000) - 300 }),
    isoHoursFromNow(24),
  );
  insertSession.run(
    'syn_sess_' + crypto.randomBytes(12).toString('hex'),
    JSON.stringify({ synthetic: true, _auth_user_id: String(userIds[1]), _auth_user_backend: 'django.contrib.auth.backends.ModelBackend', generation: 2, last_activity: Math.floor(Date.now() / 1000) - 1200 }),
    isoHoursFromNow(12),
  );
  insertSession.run(
    'syn_sess_' + crypto.randomBytes(12).toString('hex'),
    JSON.stringify({ synthetic: true, _auth_user_id: String(userIds[5]), _auth_user_backend: 'django.contrib.auth.backends.ModelBackend', generation: 3, expired_reason: 'generation_mismatch' }),
    isoHoursAgo(2),
  );

  const insertCt = db.prepare('INSERT INTO django_content_type (app_label, model) VALUES (?, ?)');
  const cts = [
    ['admin', 'logentry'],
    ['auth', 'permission'],
    ['auth', 'group'],
    ['auth', 'user'],
    ['contenttypes', 'contenttype'],
    ['sessions', 'session'],
    ['accounts', 'accessstate'],
    ['accounts', 'role'],
    ['accounts', 'event'],
    ['accounts', 'seedreceipt'],
  ];
  for (const [appLabel, model] of cts) insertCt.run(appLabel, model);

  const insertPerm = db.prepare('INSERT INTO auth_permission (name, content_type_id, codename) VALUES (?, ?, ?)');
  const perms = [
    ['Can add access state', 7, 'add_accessstate'],
    ['Can change access state', 7, 'change_accessstate'],
    ['Can view access state', 7, 'view_accessstate'],
    ['Can add role', 8, 'add_role'],
    ['Can change role', 8, 'change_role'],
    ['Can delete role', 8, 'delete_role'],
    ['Can view event', 9, 'view_event'],
    ['Can view seed receipt', 10, 'view_seedreceipt'],
  ];
  for (const p of perms) insertPerm.run(p[0], p[1], p[2]);

  const insertMig = db.prepare('INSERT INTO django_migrations (app, name, applied) VALUES (?, ?, ?)');
  const migs = [
    ['contenttypes', '0001_initial', isoHoursAgo(96)],
    ['auth', '0001_initial', isoHoursAgo(96)],
    ['admin', '0001_initial', isoHoursAgo(96)],
    ['sessions', '0001_initial', isoHoursAgo(96)],
    ['accounts', '0001_initial', isoHoursAgo(96)],
    ['accounts', '0002_event_role_accessstate_office_accessstate_roles', isoHoursAgo(72)],
    ['accounts', '0003_seedreceipt', isoHoursAgo(48)],
  ];
  for (const m of migs) insertMig.run(m[0], m[1], m[2]);
}

function resetSandbox() {
  if (db) {
    try { db.close(); } catch { /* ignore */ }
    db = null;
  }
  if (fs.existsSync(DB_PATH)) {
    fs.unlinkSync(DB_PATH);
  }
  openDatabase();
  db.exec('BEGIN;');
  try {
    for (const ddl of DDL_STATEMENTS) db.exec(ddl);
    seedAllTables();
    db.exec('COMMIT;');
  } catch (err) {
    db.exec('ROLLBACK;');
    throw err;
  }
  discoverSchemaFromSqlite();
}

function initDatabase() {
  if (!fs.existsSync(DB_PATH)) {
    resetSandbox();
    return;
  }
  openDatabase();
  const tableCountRow = db
    .prepare("SELECT COUNT(*) AS cnt FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    .get();
  if (!tableCountRow || tableCountRow.cnt < ORDERED_TABLE_NAMES.length) {
    resetSandbox();
    return;
  }
  discoverSchemaFromSqlite();
  hydratePlaintextLedger();
}

initDatabase();

function convertRow(schema, row) {
  if (!row) return null;
  const out = {};
  for (const col of schema.columns) {
    const val = row[col.name];
    if (val === null || val === undefined) {
      out[col.name] = null;
    } else if (col.type === 'boolean') {
      out[col.name] = Boolean(val);
    } else if (col.type === 'jsonb') {
      try {
        out[col.name] = typeof val === 'string' ? JSON.parse(val) : val;
      } catch {
        out[col.name] = {};
      }
    } else {
      out[col.name] = val;
    }
  }
  return out;
}

function listTables() {
  return SCHEMA.map((schema) => {
    const countRow = db.prepare(`SELECT COUNT(*) AS cnt FROM ${qIdent(schema.name)}`).get();
    return {
      ...schema,
      count: Number(countRow ? countRow.cnt : 0),
      fkCount: schema.columns.filter((c) => c.fk).length,
      nullableCount: schema.columns.filter((c) => c.nullable).length,
      hasJson: schema.columns.some((c) => c.type === 'jsonb' || c.isJsonPreview),
    };
  });
}

function getSchema(tableName) {
  return SCHEMA_MAP.get(tableName) || null;
}

function getRows(tableName) {
  const schema = getSchema(tableName);
  if (!schema) return [];
  const rows = db.prepare(`SELECT * FROM ${qIdent(schema.name)}`).all();
  return rows.map((r) => convertRow(schema, r));
}

function findRecord(tableName, pkValue) {
  const schema = getSchema(tableName);
  if (!schema) return null;
  const row = db
    .prepare(`SELECT * FROM ${qIdent(schema.name)} WHERE ${qIdent(schema.pk)} = ?`)
    .get(pkValue);
  return convertRow(schema, row);
}

function getRecordLabel(tableName, row) {
  if (!row) return '';
  const schema = getSchema(tableName);
  if (!schema) return String(row);
  if (schema.labelField && row[schema.labelField]) {
    return `${row[schema.pk]} · ${row[schema.labelField]}`;
  }
  return `#${row[schema.pk]}`;
}

function getFkOptions(tableName) {
  const schema = getSchema(tableName);
  if (!schema) return {};
  const options = {};
  for (const col of schema.columns) {
    if (!col.fk) continue;
    const targetSchema = getSchema(col.fk.table);
    if (!targetSchema) continue;
    const targetRows = getRows(col.fk.table).sort((a, b) =>
      String(a[targetSchema.pk]).localeCompare(String(b[targetSchema.pk]), undefined, { numeric: true }),
    );
    options[col.name] = targetRows.map((r) => ({
      value: String(r[targetSchema.pk]),
      label: getRecordLabel(col.fk.table, r),
    }));
  }
  return options;
}

function getRelatedRecords(tableName, row) {
  const schema = getSchema(tableName);
  if (!schema || !row) return { outgoing: [], incoming: [] };
  const pkVal = row[schema.pk];

  const outgoing = [];
  for (const col of schema.columns) {
    if (!col.fk) continue;
    const val = row[col.name];
    const targetRow = val !== null && val !== undefined ? findRecord(col.fk.table, val) : null;
    outgoing.push({
      column: col.name,
      targetTable: col.fk.table,
      targetColumn: col.fk.column,
      onDelete: col.fk.onDelete,
      soft: Boolean(col.fk.soft),
      value: val,
      targetRow,
      label: targetRow ? getRecordLabel(col.fk.table, targetRow) : null,
    });
  }

  const incoming = [];
  for (const otherSchema of SCHEMA) {
    for (const col of otherSchema.columns) {
      if (col.fk && col.fk.table === tableName && col.fk.column === schema.pk) {
        const matches = db
          .prepare(`SELECT * FROM ${qIdent(otherSchema.name)} WHERE ${qIdent(col.name)} = ?`)
          .all(pkVal)
          .map((m) => convertRow(otherSchema, m));
        incoming.push({
          sourceTable: otherSchema.name,
          sourceColumn: col.name,
          sourcePk: otherSchema.pk,
          onDelete: col.fk.onDelete,
          soft: Boolean(col.fk.soft),
          matches: matches.map((m) => ({
            pk: m[otherSchema.pk],
            label: getRecordLabel(otherSchema.name, m),
          })),
        });
      }
    }
  }

  return { outgoing, incoming };
}

function getAllRelationships() {
  const links = [];
  for (const schema of SCHEMA) {
    for (const col of schema.columns) {
      if (col.fk) {
        links.push({
          fromTable: schema.name,
          fromColumn: col.name,
          toTable: col.fk.table,
          toColumn: col.fk.column,
          onDelete: col.fk.onDelete,
          soft: Boolean(col.fk.soft),
          unique: Boolean(col.unique),
        });
      }
    }
  }
  return links;
}

function queryTable(tableName, { q = '', filterCol = '', filterVal = '', sort = '', dir = '', page = 1, perPage = 20 } = {}) {
  const schema = getSchema(tableName);
  if (!schema) return null;

  const whereParts = [];
  const params = [];

  const trimmedQ = String(q || '').trim();
  if (trimmedQ) {
    const likeVal = `%${trimmedQ}%`;
    const orClauses = schema.columns.map((c) => `CAST(${qIdent(c.name)} AS TEXT) LIKE ?`);
    params.push(...schema.columns.map(() => likeVal));
    if (schema.syntheticCredentials) {
      const matchingUserIds = [];
      for (const [uid, plain] of syntheticPlaintextPasswords.entries()) {
        if (plain.toLowerCase().includes(trimmedQ.toLowerCase())) matchingUserIds.push(uid);
      }
      if (matchingUserIds.length) {
        orClauses.push(`${qIdent('id')} IN (${matchingUserIds.map(() => '?').join(',')})`);
        params.push(...matchingUserIds);
      }
    }
    whereParts.push(`(${orClauses.join(' OR ')})`);
  }

  const validFilterCol = schema.columns.find((c) => c.name === filterCol);
  if (validFilterCol && filterVal !== '' && filterVal !== undefined && filterVal !== null) {
    const fv = String(filterVal).trim();
    const colSql = qIdent(validFilterCol.name);
    if (fv.toLowerCase() === '__null__') {
      whereParts.push(`${colSql} IS NULL`);
    } else if (fv.toLowerCase() === '__not_null__') {
      whereParts.push(`${colSql} IS NOT NULL`);
    } else if (validFilterCol.type === 'boolean') {
      const boolTarget = fv.toLowerCase() === 'true' || fv === '1' ? 1 : 0;
      whereParts.push(`${colSql} = ?`);
      params.push(boolTarget);
    } else {
      whereParts.push(`CAST(${colSql} AS TEXT) LIKE ?`);
      params.push(`%${fv}%`);
    }
  }

  const whereSql = whereParts.length ? `WHERE ${whereParts.join(' AND ')}` : '';
  const sortCol = schema.columns.some((c) => c.name === sort) ? sort : schema.defaultSort;
  const sortDir = dir === 'asc' || dir === 'desc' ? dir : schema.defaultDir;
  const orderSql = `ORDER BY ${qIdent(sortCol)} ${sortDir.toUpperCase()}`;

  const totalUnfiltered = Number(db.prepare(`SELECT COUNT(*) AS cnt FROM ${qIdent(schema.name)}`).get().cnt);
  const total = Number(db.prepare(`SELECT COUNT(*) AS cnt FROM ${qIdent(schema.name)} ${whereSql}`).get(...params).cnt);

  const safePerPage = [10, 20, 50].includes(Number(perPage)) ? Number(perPage) : 20;
  const numPages = Math.max(1, Math.ceil(total / safePerPage));
  let pageNum = parseInt(String(page || '1'), 10);
  if (!Number.isFinite(pageNum) || pageNum < 1) pageNum = 1;
  if (pageNum > numPages) pageNum = numPages;
  const offset = (pageNum - 1) * safePerPage;

  const rawRows = db
    .prepare(`SELECT * FROM ${qIdent(schema.name)} ${whereSql} ${orderSql} LIMIT ? OFFSET ?`)
    .all(...params, safePerPage, offset);

  return {
    rows: rawRows.map((r) => convertRow(schema, r)),
    total,
    totalUnfiltered,
    page: pageNum,
    perPage: safePerPage,
    numPages,
    hasPrevious: pageNum > 1,
    hasNext: pageNum < numPages,
    previousPage: pageNum - 1,
    nextPage: pageNum + 1,
    sort: sortCol,
    dir: sortDir,
  };
}

function isIntType(t) {
  return t === 'bigint' || t === 'integer' || t === 'smallint';
}

function validateAndParseRecord(schema, body, existing = null) {
  const values = {};
  const errors = {};
  let plaintextForUser = null;

  for (const col of schema.columns) {
    if (col.auto) continue;

    if (schema.syntheticCredentials && col.name === 'password') {
      const plainInput = String(body.demo_plaintext_password || '').trim();
      const rawHash = String(body.password || '').trim();

      if (plainInput) {
        if (plainInput.length < 4) {
          errors.demo_plaintext_password = ['Synthetic demo password must be at least 4 characters.'];
        } else {
          plaintextForUser = plainInput;
          values.password = hashSynthetic(plainInput);
        }
      } else if (rawHash) {
        if (col.maxLength && rawHash.length > col.maxLength) {
          errors.password = [`Maximum length is ${col.maxLength} characters.`];
        } else {
          values.password = rawHash;
        }
      } else if (existing) {
        values.password = existing.password;
      } else {
        errors.password = ['Provide either a synthetic plaintext demo password or a synthetic hash string.'];
      }
      continue;
    }

    if (col.type === 'boolean') {
      values[col.name] = body[col.name] === 'on' || body[col.name] === 'true' || body[col.name] === '1' || body[col.name] === true ? 1 : 0;
      continue;
    }

    const isNullChecked = col.nullable && (body[`${col.name}__null`] === 'on' || body[`${col.name}__null`] === true);
    const raw = body[col.name] === undefined || body[col.name] === null ? '' : String(body[col.name]).trim();

    if (isNullChecked || (col.nullable && raw === '')) {
      values[col.name] = null;
      continue;
    }

    if (col.autoNowAdd && !raw) {
      values[col.name] = existing ? existing[col.name] : new Date().toISOString();
      continue;
    }

    if (!raw) {
      if (col.required && !col.allowBlank) {
        errors[col.name] = ['This field is required (NOT NULL).'];
      } else {
        values[col.name] = col.type === 'jsonb' ? '{}' : '';
      }
      continue;
    }

    if (isIntType(col.type)) {
      if (!/^-?\d+$/.test(raw)) {
        errors[col.name] = ['Enter a valid whole number.'];
        continue;
      }
      const num = parseInt(raw, 10);
      if (col.min !== undefined && num < col.min) {
        errors[col.name] = [`Value must be at least ${col.min}.`];
        continue;
      }
      values[col.name] = num;
    } else if (col.type === 'timestamptz') {
      const parsed = new Date(raw);
      if (Number.isNaN(parsed.getTime())) {
        errors[col.name] = ['Enter a valid ISO-8601 date/time (e.g. 2026-12-26T10:00:00Z).'];
        continue;
      }
      values[col.name] = parsed.toISOString();
    } else if (col.type === 'jsonb') {
      try {
        const obj = typeof body[col.name] === 'object' ? body[col.name] : JSON.parse(raw);
        if (obj === null || typeof obj !== 'object') {
          errors[col.name] = ['Enter a valid JSON object or array.'];
        } else {
          values[col.name] = JSON.stringify(obj);
        }
      } catch (err) {
        errors[col.name] = [`Invalid JSON: ${err.message}`];
      }
      continue;
    } else {
      if (col.maxLength && raw.length > col.maxLength) {
        errors[col.name] = [`Ensure this value has at most ${col.maxLength} characters (it has ${raw.length}).`];
        continue;
      }
      if (col.inputType === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(raw)) {
        errors[col.name] = ['Enter a valid email address.'];
        continue;
      }
      if (col.pattern && !col.pattern.test(raw)) {
        errors[col.name] = [col.patternMsg || 'Invalid format.'];
        continue;
      }
      values[col.name] = raw;
    }
  }

  return { values, errors, plaintextForUser };
}

function mapSqliteError(err, schema) {
  const msg = String(err && err.message ? err.message : err);
  if (/UNIQUE constraint failed/i.test(msg)) {
    const colPart = msg.split(':').slice(1).join(':').trim();
    const fieldName = colPart.split('.')[1];
    if (fieldName && !colPart.includes(',')) {
      return { [fieldName]: [`Unique constraint violation: ${colPart} already exists.`] };
    }
    return { _form: [`Unique constraint violation: ${colPart} already exists.`] };
  }
  if (/FOREIGN KEY constraint failed/i.test(msg)) {
    return { _form: ['Foreign key violation: referenced record does not exist or is protected.'] };
  }
  if (/NOT NULL constraint failed/i.test(msg)) {
    const fieldName = msg.split('.').pop();
    return fieldName ? { [fieldName]: ['This field is required (NOT NULL).'] } : { _form: [msg] };
  }
  if (/CHECK constraint failed/i.test(msg)) {
    return { _form: [`Check constraint failed in ${schema.name}: ${msg}`] };
  }
  return { _form: [msg] };
}

function createRecord(tableName, body) {
  const schema = getSchema(tableName);
  if (!schema) return { error: 'Table not found.' };
  const { values, errors, plaintextForUser } = validateAndParseRecord(schema, body || {}, null);
  if (Object.keys(errors).length > 0) return { errors };

  const cols = Object.keys(values);
  const placeholders = cols.map(() => '?').join(', ');
  const sql = `INSERT INTO ${qIdent(schema.name)} (${cols.map(qIdent).join(', ')}) VALUES (${placeholders})`;
  try {
    const res = db.prepare(sql).run(...cols.map((c) => values[c]));
    const pkVal = schema.autoPk ? Number(res.lastInsertRowid) : values[schema.pk];
    if (schema.syntheticCredentials && plaintextForUser !== null) {
      syntheticPlaintextPasswords.set(Number(pkVal), plaintextForUser);
    }
    return { record: findRecord(schema.name, pkVal) };
  } catch (err) {
    return { errors: mapSqliteError(err, schema) };
  }
}

function updateRecord(tableName, pkValue, body) {
  const schema = getSchema(tableName);
  const existing = findRecord(tableName, pkValue);
  if (!schema || !existing) return { notFound: true };
  const prevPassword = existing.password;
  const { values, errors, plaintextForUser } = validateAndParseRecord(schema, body || {}, existing);
  if (Object.keys(errors).length > 0) return { errors };

  const cols = Object.keys(values);
  const setClause = cols.map((c) => `${qIdent(c)} = ?`).join(', ');
  const sql = `UPDATE ${qIdent(schema.name)} SET ${setClause} WHERE ${qIdent(schema.pk)} = ?`;
  try {
    db.prepare(sql).run(...cols.map((c) => values[c]), existing[schema.pk]);
    const newPk = schema.autoPk ? existing[schema.pk] : values[schema.pk];
    if (schema.syntheticCredentials && plaintextForUser !== null) {
      syntheticPlaintextPasswords.set(Number(newPk), plaintextForUser);
    } else if (schema.syntheticCredentials && values.password !== prevPassword) {
      syntheticPlaintextPasswords.delete(Number(newPk));
    }
    return { record: findRecord(schema.name, newPk) };
  } catch (err) {
    return { errors: mapSqliteError(err, schema) };
  }
}

function deleteRecord(tableName, pkValue) {
  const schema = getSchema(tableName);
  const existing = findRecord(tableName, pkValue);
  if (!schema || !existing) return { notFound: true };

  const { incoming } = getRelatedRecords(tableName, existing);
  const blocking = incoming.filter((rel) => rel.onDelete === 'PROTECT' && rel.matches.length > 0);
  if (blocking.length > 0) {
    const details = blocking
      .map((rel) => `${rel.matches.length} row(s) in ${rel.sourceTable} (${rel.sourceColumn})`)
      .join(', ');
    return {
      constraintError: `Cannot delete ${tableName} ${schema.pk}=${pkValue} due to ON DELETE PROTECT constraint from ${details}. Delete or reassign dependent records first.`,
    };
  }

  const cascaded = [];
  for (const rel of incoming) {
    if (rel.matches.length === 0) continue;
    if (rel.onDelete === 'CASCADE') {
      cascaded.push(`${rel.matches.length} row(s) from ${rel.sourceTable}`);
    } else if (rel.onDelete === 'SET NULL') {
      if (rel.soft) {
        db.prepare(`UPDATE ${qIdent(rel.sourceTable)} SET ${qIdent(rel.sourceColumn)} = NULL WHERE ${qIdent(rel.sourceColumn)} = ?`).run(existing[schema.pk]);
      }
      cascaded.push(`nulled ${rel.sourceColumn} on ${rel.matches.length} row(s) in ${rel.sourceTable}`);
    }
  }

  try {
    db.prepare(`DELETE FROM ${qIdent(schema.name)} WHERE ${qIdent(schema.pk)} = ?`).run(existing[schema.pk]);
  } catch (err) {
    return { constraintError: String(err && err.message ? err.message : err) };
  }
  if (schema.syntheticCredentials) {
    syntheticPlaintextPasswords.delete(Number(existing.id));
  }
  return { deleted: true, cascaded };
}

function getSyntheticPlaintext(userId) {
  return syntheticPlaintextPasswords.get(Number(userId)) ?? null;
}

const SCENARIOS = [
  {
    id: 'onboard_officer',
    title: 'Onboard New Officer Account',
    category: 'Account Lifecycle',
    summary: 'Creates a synthetic officer in auth_user with a hashed temporary password, attaches an accounts_accessstate row (temporary=true, generation=0), and records an audit event.',
    tablesAffected: ['auth_user', 'accounts_accessstate', 'accounts_event'],
  },
  {
    id: 'delegate_collector',
    title: 'Delegate Collector Read Access',
    category: 'Role-Based Access',
    summary: 'Links an officer without delegated permissions to the Collector (synthetic) role via accounts_accessstate_roles and writes a JSONB before/after audit diff.',
    tablesAffected: ['accounts_accessstate_roles', 'accounts_event'],
  },
  {
    id: 'revoke_session',
    title: 'Revoke Compromised Session Generation',
    category: 'Session Security',
    summary: 'Increments accounts_accessstate.generation for syn.collector, marks matching django_session rows expired, and logs the revocation event.',
    tablesAffected: ['accounts_accessstate', 'django_session', 'accounts_event'],
  },
  {
    id: 'unauthorized_audit',
    title: 'Simulate Denied Activity-Log Access',
    category: 'Audit & Telemetry',
    summary: 'Appends a denied=true event to accounts_event representing a Sub-Inspector attempting GET /activity/ without audit_read permission.',
    tablesAffected: ['accounts_event'],
  },
  {
    id: 'test_protect_guard',
    title: 'Verify ON DELETE PROTECT Guard',
    category: 'Referential Integrity',
    summary: 'Attempts to delete auth_user #1 (referenced by accounts_accessstate) and confirms the constraint blocks deletion without modifying data.',
    tablesAffected: ['auth_user', 'accounts_accessstate'],
  },
  {
    id: 'purge_expired_sessions',
    title: 'Purge Expired Synthetic Sessions',
    category: 'Housekeeping',
    summary: 'Deletes expired rows from django_session whose expire_date is in the past and records a maintenance event with the removed count.',
    tablesAffected: ['django_session', 'accounts_event'],
  },
];

function runScenario(scenarioId, basePath = '/demo-workbench') {
  const bp = basePath === '/' ? '' : String(basePath || '').replace(/\/+$/, '');
  const scenario = SCENARIOS.find((s) => s.id === scenarioId);
  if (!scenario) return { error: 'Unknown scenario ID.' };

  if (scenarioId === 'onboard_officer') {
    const suffix = crypto.randomBytes(2).toString('hex');
    const plain = `SynTemp!${suffix}#26`;
    const username = `syn.officer_${suffix}`;
    const userRes = createRecord('auth_user', {
      username,
      demo_plaintext_password: plain,
      first_name: 'Fictional',
      last_name: `Officer ${suffix.toUpperCase()}`,
      email: `${username}@demo.invalid`,
      is_active: 'on',
      date_joined: new Date().toISOString(),
    });
    if (userRes.errors) return { scenario, ok: false, message: 'Failed to create synthetic officer.', details: userRes.errors };
    const stateRes = createRecord('accounts_accessstate', {
      user_id: String(userRes.record.id),
      generation: '0',
      temporary: 'on',
      office: 'Field Station Hyderabad (Synthetic)',
    });
    const evRes = createRecord('accounts_event', {
      happened: new Date().toISOString(),
      actor_id: '1',
      actor: 'syn.admin',
      action: 'Account created (scenario)',
      target: `Account ${userRes.record.id}`,
      denied: '',
      changes: JSON.stringify({ username, temporary: true, office: stateRes.record.office }),
    });
    return {
      scenario,
      ok: true,
      message: `Created ${username} (id=${userRes.record.id}) with temporary=true and synthetic plaintext "${plain}" hashed into auth_user.password.`,
      links: [
        { label: `auth_user #${userRes.record.id}`, url: `${bp}/database/auth_user/${userRes.record.id}/` },
        { label: `accounts_accessstate #${stateRes.record.id}`, url: `${bp}/database/accounts_accessstate/${stateRes.record.id}/` },
        { label: `accounts_event #${evRes.record.id}`, url: `${bp}/database/accounts_event/${evRes.record.id}/` },
      ],
    };
  }

  if (scenarioId === 'delegate_collector') {
    const collectorRole = getRows('accounts_role').find((r) => r.name.includes('Collector'));
    const joinRows = getRows('accounts_accessstate_roles');
    const targetState = getRows('accounts_accessstate').find((s) => {
      if (!collectorRole) return false;
      return !joinRows.some((m) => m.accessstate_id === s.id && m.role_id === collectorRole.id);
    });
    if (!collectorRole || !targetState) {
      return {
        scenario,
        ok: true,
        message: 'All synthetic access states already hold the Collector role (or Collector role was deleted). Reset sandbox or add a new officer.',
        links: [{ label: 'accounts_accessstate_roles', url: `${bp}/database/accounts_accessstate_roles/` }],
      };
    }
    const beforeRoles = joinRows.filter((m) => m.accessstate_id === targetState.id).map((m) => m.role_id);
    const joinRes = createRecord('accounts_accessstate_roles', {
      accessstate_id: String(targetState.id),
      role_id: String(collectorRole.id),
    });
    const evRes = createRecord('accounts_event', {
      happened: new Date().toISOString(),
      actor_id: '1',
      actor: 'syn.admin',
      action: 'Access assigned (scenario)',
      target: `Account ${targetState.user_id}`,
      denied: '',
      changes: JSON.stringify({
        before: { office: targetState.office, roles: beforeRoles },
        after: { office: targetState.office, roles: [...beforeRoles, collectorRole.id] },
      }),
    });
    return {
      scenario,
      ok: true,
      message: `Assigned "${collectorRole.name}" to accessstate #${targetState.id} (user_id=${targetState.user_id}).`,
      links: [
        { label: `accounts_accessstate_roles #${joinRes.record.id}`, url: `${bp}/database/accounts_accessstate_roles/${joinRes.record.id}/` },
        { label: `accounts_event #${evRes.record.id}`, url: `${bp}/database/accounts_event/${evRes.record.id}/` },
      ],
    };
  }

  if (scenarioId === 'revoke_session') {
    const collector = getRows('auth_user').find((u) => u.username === 'syn.collector') || getRows('auth_user')[0];
    const state = collector ? getRows('accounts_accessstate').find((s) => s.user_id === collector.id) : null;
    if (!collector || !state) {
      return { scenario, ok: false, message: 'No matching synthetic user/accessstate found. Reset the sandbox first.', links: [] };
    }
    const prevGen = state.generation;
    const nextGen = prevGen + 1;
    db.prepare('UPDATE accounts_accessstate SET generation = ? WHERE id = ?').run(nextGen, state.id);
    let expiredCount = 0;
    const expireIso = isoHoursAgo(1);
    for (const s of getRows('django_session')) {
      try {
        const parsed = JSON.parse(s.session_data);
        if (String(parsed._auth_user_id) === String(collector.id)) {
          parsed.expired_reason = 'generation_revoked_by_scenario';
          db.prepare('UPDATE django_session SET session_data = ?, expire_date = ? WHERE session_key = ?')
            .run(JSON.stringify(parsed), expireIso, s.session_key);
          expiredCount += 1;
        }
      } catch { /* ignore non-JSON rows */ }
    }
    const evRes = createRecord('accounts_event', {
      happened: new Date().toISOString(),
      actor_id: '1',
      actor: 'syn.admin',
      action: 'Session generation revoked',
      target: `Account ${collector.id}`,
      denied: '',
      changes: JSON.stringify({ before: { generation: prevGen }, after: { generation: nextGen }, expired_sessions: expiredCount }),
    });
    return {
      scenario,
      ok: true,
      message: `Bumped ${collector.username} generation ${prevGen} → ${nextGen} and expired ${expiredCount} matching session row(s).`,
      links: [
        { label: `accounts_accessstate #${state.id}`, url: `${bp}/database/accounts_accessstate/${state.id}/` },
        { label: 'django_session', url: `${bp}/database/django_session/` },
        { label: `accounts_event #${evRes.record.id}`, url: `${bp}/database/accounts_event/${evRes.record.id}/` },
      ],
    };
  }

  if (scenarioId === 'unauthorized_audit') {
    const actor = getRows('auth_user').find((u) => u.username === 'syn.subinspector') || null;
    const evRes = createRecord('accounts_event', {
      happened: new Date().toISOString(),
      actor_id: actor ? String(actor.id) : '',
      actor: actor ? actor.username : 'syn.unknown',
      action: 'GET activity (scenario)',
      target: 'audit_log',
      denied: 'on',
      changes: JSON.stringify({ reason: 'missing_audit_read_permission', http_status: 403 }),
    });
    return {
      scenario,
      ok: true,
      message: `Recorded denied=true audit event #${evRes.record.id} for ${evRes.record.actor} attempting GET activity.`,
      links: [{ label: `accounts_event #${evRes.record.id}`, url: `${bp}/database/accounts_event/${evRes.record.id}/` }],
    };
  }

  if (scenarioId === 'test_protect_guard') {
    const target = getRows('auth_user')[0];
    if (!target) {
      return { scenario, ok: false, message: 'No auth_user rows exist. Reset sandbox first.', links: [] };
    }
    const result = deleteRecord('auth_user', target.id);
    if (result.constraintError) {
      return {
        scenario,
        ok: true,
        message: `Integrity check verified! Deletion refused as expected: ${result.constraintError}`,
        links: [{ label: `auth_user #${target.id}`, url: `${bp}/database/auth_user/${target.id}/` }],
      };
    }
    return {
      scenario,
      ok: true,
      message: `auth_user #${target.id} had no protecting accounts_accessstate rows and was deleted.`,
      links: [{ label: 'auth_user', url: `${bp}/database/auth_user/` }],
    };
  }

  if (scenarioId === 'purge_expired_sessions') {
    const nowIso = new Date().toISOString();
    const expiredRows = getRows('django_session').filter((s) => new Date(s.expire_date).getTime() <= Date.parse(nowIso));
    for (const s of expiredRows) {
      db.prepare('DELETE FROM django_session WHERE session_key = ?').run(s.session_key);
    }
    const remaining = Number(db.prepare('SELECT COUNT(*) AS cnt FROM django_session').get().cnt);
    const evRes = createRecord('accounts_event', {
      happened: nowIso,
      actor_id: '1',
      actor: 'Maintenance (scenario)',
      action: 'Expired sessions purged',
      target: 'django_session',
      denied: '',
      changes: JSON.stringify({ removed_count: expiredRows.length, remaining_count: remaining }),
    });
    return {
      scenario,
      ok: true,
      message: `Removed ${expiredRows.length} expired session row(s); ${remaining} active session(s) remain.`,
      links: [
        { label: 'django_session', url: `${bp}/database/django_session/` },
        { label: `accounts_event #${evRes.record.id}`, url: `${bp}/database/accounts_event/${evRes.record.id}/` },
      ],
    };
  }

  return { error: 'Scenario handler missing.' };
}

function getInventoryStats() {
  const summaries = listTables();
  const populated = summaries.filter((t) => t.count > 0);
  const empty = summaries.filter((t) => t.count === 0);
  return {
    engine: 'SQLite (node:sqlite)',
    databasePath: DB_DISPLAY_PATH,
    totalTables: summaries.length,
    populatedTables: populated.length,
    emptyTables: empty.length,
    totalRecords: summaries.reduce((s, t) => s + t.count, 0),
    totalColumns: summaries.reduce((s, t) => s + t.columns.length, 0),
    totalRelationships: getAllRelationships().length,
    applicationTables: summaries.filter((t) => t.name.startsWith('accounts_')).length,
    frameworkTables: summaries.filter((t) => !t.name.startsWith('accounts_')).length,
  };
}

function closeDatabase() {
  if (db) {
    try { db.close(); } catch { /* ignore */ }
    db = null;
  }
}

module.exports = {
  closeDatabase,
  get SCHEMA() { return SCHEMA; },
  SCENARIOS,
  DB_PATH,
  DB_DISPLAY_PATH,
  listTables,
  getSchema,
  getRows,
  findRecord,
  getRecordLabel,
  getFkOptions,
  getRelatedRecords,
  getAllRelationships,
  getInventoryStats,
  queryTable,
  createRecord,
  updateRecord,
  deleteRecord,
  getSyntheticPlaintext,
  runScenario,
  resetSandbox,
};
