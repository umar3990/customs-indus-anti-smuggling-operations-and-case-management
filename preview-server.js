// Zero-dependency static preview server for AI Studio's Node.js container.
// Serves ONLY the repository's existing docs/design-preview.html, docs/design-system.css,
// static/, and Assets/ without modifying any Django/Python files or dependencies.

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = __dirname;
const PORT = Number(process.env.PORT || 3000);
const ALLOWED_PREFIXES = ['/docs/design-preview.html', '/docs/design-system.css', '/static/', '/Assets/'];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.json': 'application/json; charset=utf-8',
};

const server = http.createServer((req, res) => {
  const rawUrl = (req.url || '/').split('?')[0];
  let urlPath;
  try {
    urlPath = decodeURIComponent(rawUrl);
  } catch {
    res.writeHead(400);
    return res.end('Bad request');
  }

  if (urlPath === '/' || urlPath === '/index.html') {
    res.writeHead(302, { Location: '/docs/design-preview.html' });
    return res.end();
  }

  if (urlPath === '/health' || urlPath === '/health/') {
    res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
    return res.end('Ready (static design preview)');
  }

  const allowed = ALLOWED_PREFIXES.some((prefix) => urlPath === prefix || urlPath.startsWith(prefix));
  if (!allowed) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    return res.end('Not found');
  }

  const resolved = path.resolve(ROOT, '.' + urlPath);
  if (!resolved.startsWith(ROOT + path.sep)) {
    res.writeHead(403);
    return res.end('Forbidden');
  }

  fs.stat(resolved, (err, stat) => {
    if (err || !stat.isFile()) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Not found');
    }
    const ext = path.extname(resolved).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    fs.createReadStream(resolved).pipe(res);
  });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Customs Indus design preview listening on http://0.0.0.0:${PORT}/docs/design-preview.html`);
});
