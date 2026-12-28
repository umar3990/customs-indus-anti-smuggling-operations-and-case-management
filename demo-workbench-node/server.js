const crypto = require('crypto');
const path = require('path');
const express = require('express');
const session = require('express-session');

const db = require('./db');
const createWorkbenchRouter = require('./routes');

function normalizeBasePath(raw) {
  const trimmed = String(raw ?? '/demo-workbench').trim();
  if (!trimmed || trimmed === '/') return '';
  const withLeading = trimmed.startsWith('/') ? trimmed : `/${trimmed}`;
  return withLeading.replace(/\/+$/, '');
}

function isHttpsRequest(req) {
  if (process.env.FORCE_SECURE_COOKIE === '1') return true;
  if (req.secure) return true;
  const proto = String(req.get('x-forwarded-proto') || '').split(',')[0].trim().toLowerCase();
  return proto === 'https';
}

function getRequestHost(req) {
  const fwd = String(req.get('x-forwarded-host') || '').split(',')[0].trim().toLowerCase();
  return fwd || String(req.get('host') || '').trim().toLowerCase();
}

function parseTrustedOrigins() {
  return new Set(
    String(process.env.CSRF_TRUSTED_ORIGINS || '')
      .split(',')
      .map((s) => s.trim().replace(/\/+$/, '').toLowerCase())
      .filter(Boolean),
  );
}

function createApp(options = {}) {
  const basePath = normalizeBasePath(options.basePath ?? process.env.BASE_PATH ?? '/demo-workbench');
  const sessionSecret = options.sessionSecret || process.env.SESSION_SECRET || crypto.randomBytes(32).toString('hex');
  const trustedOrigins = parseTrustedOrigins();

  const app = express();
  app.disable('x-powered-by');
  app.set('trust proxy', 1);
  app.set('view engine', 'ejs');
  app.set('views', path.join(__dirname, 'views'));

  app.use(express.urlencoded({ extended: false }));
  app.use(express.json({ limit: '1mb' }));

  // Upgrade session cookie attributes behind HTTPS reverse proxies (CHIPS Partitioned)
  app.use((req, res, next) => {
    if (isHttpsRequest(req)) {
      const origWriteHead = res.writeHead;
      res.writeHead = function patchedWriteHead(...args) {
        const existing = res.getHeader('Set-Cookie');
        if (existing) {
          const list = Array.isArray(existing) ? existing : [String(existing)];
          const updated = list.map((cookie) => {
            if (!cookie.startsWith('indus_wb.sid=')) return cookie;
            let nextCookie = cookie.replace(/;\s*SameSite=Lax/gi, '');
            if (!/;\s*SameSite=None/i.test(nextCookie)) nextCookie += '; SameSite=None';
            if (!/;\s*Secure/i.test(nextCookie)) nextCookie += '; Secure';
            if (!/;\s*Partitioned/i.test(nextCookie)) nextCookie += '; Partitioned';
            return nextCookie;
          });
          res.setHeader('Set-Cookie', updated);
        }
        return origWriteHead.apply(this, args);
      };
    }
    next();
  });

  app.use(
    session({
      name: 'indus_wb.sid',
      secret: sessionSecret,
      proxy: true,
      resave: false,
      saveUninitialized: false,
      cookie: {
        httpOnly: true,
        sameSite: 'lax',
        secure: false, // Upgraded dynamically on HTTPS requests above
      },
    }),
  );

  // Expose basePath and ensure per-session CSRF token
  app.use((req, res, next) => {
    if (!req.session.csrfToken) {
      req.session.csrfToken = crypto.randomBytes(24).toString('hex');
    }
    res.locals.basePath = basePath;
    res.locals.csrfToken = req.session.csrfToken;
    res.locals.formatEventTime = (date) => {
      try {
        return new Date(date).toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
      } catch {
        return String(date);
      }
    };
    next();
  });

  function isTrustedOrigin(req) {
    const origin = req.get('origin');
    if (!origin) return true;
    const normalized = origin.trim().replace(/\/+$/, '').toLowerCase();
    if (trustedOrigins.has(normalized)) return true;
    let parsed;
    try {
      parsed = new URL(origin);
    } catch {
      return false;
    }
    const reqHost = getRequestHost(req);
    return Boolean(reqHost && parsed.host.toLowerCase() === reqHost);
  }

  function verifyCsrf(req, res, next) {
    if (req.method === 'GET' || req.method === 'HEAD' || req.method === 'OPTIONS') {
      return next();
    }
    const wantsJson = req.path.includes('/api/') || (req.get('accept') || '').includes('application/json');
    const fail = (reason) => {
      console.warn(`[CSRF] 403 ${req.method} ${req.originalUrl} reason=${reason} hasCookie=${Boolean(req.get('cookie'))}`);
      if (wantsJson) {
        return res.status(403).json({
          error: 'CSRF verification failed. Reload the page and try again.',
          reason,
        });
      }
      return res.status(403).render('error', {
        title: 'Forbidden',
        status: 403,
        message: 'CSRF verification failed. Reload the page and try again.',
      });
    };

    if (!isTrustedOrigin(req)) return fail('origin_mismatch');
    const expected = req.session && req.session.csrfToken;
    const headerToken = req.get('x-csrf-token') || req.get('x-csrftoken') || '';
    const bodyToken = req.body && typeof req.body.csrfmiddlewaretoken === 'string'
      ? req.body.csrfmiddlewaretoken
      : (req.body && typeof req.body._csrf === 'string' ? req.body._csrf : '');
    const provided = String(headerToken || bodyToken || '').trim();

    if (!expected) return fail('missing_session_token');
    if (!provided) return fail('missing_request_token');

    const a = Buffer.from(expected, 'utf8');
    const b = Buffer.from(provided, 'utf8');
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) return fail('token_mismatch');
    return next();
  }

  app.use(verifyCsrf);

  // Serve self-contained static assets under configurable basePath
  const staticDir = path.join(__dirname, 'public');
  app.use(`${basePath}/static`, express.static(staticDir));

  // Health endpoint (both root and under basePath)
  const healthHandler = (req, res) => {
    const stats = db.getInventoryStats();
    res.json({ status: 'ok', engine: stats.engine, tables: stats.totalTables, isolated: true });
  };
  app.get('/health/', healthHandler);
  app.get('/health', healthHandler);
  if (basePath) {
    app.get(`${basePath}/health/`, healthHandler);
    app.get(`${basePath}/health`, healthHandler);
  }

  // Mount workbench router at configurable basePath
  app.use(basePath || '/', createWorkbenchRouter(basePath));

  // Convenience redirect from / when basePath is non-root
  if (basePath) {
    app.get('/', (req, res) => res.redirect(302, `${basePath}/`));
  }

  // 404 fallback
  app.use((req, res) => {
    if ((req.get('accept') || '').includes('application/json')) {
      return res.status(404).json({ error: 'Not found.' });
    }
    return res.status(404).render('error', {
      title: 'Not found',
      status: 404,
      message: 'The requested workbench page could not be found.',
    });
  });

  return { app, basePath };
}

if (require.main === module) {
  const HOST = process.env.HOST || '0.0.0.0';
  const PORT = parseInt(process.env.PORT || '3001', 10) || 3001;
  const { app, basePath } = createApp();
  app.listen(PORT, HOST, () => {
    console.log(`Customs Indus Demo Workbench listening on http://${HOST}:${PORT}${basePath || '/'}/`);
  });
}

module.exports = { createApp, normalizeBasePath };
