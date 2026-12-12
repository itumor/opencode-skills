#!/usr/bin/env node
'use strict';
// Export a plan for Jira: a Markdown file, a PDF of the rendered page, and a Jira wiki comment.
// Usage: node export.js <plan.json> <artifact-url> [--no-pdf]
// Writes next to plan.json: KEY-plan.md, KEY-plan.pdf (unless --no-pdf), jira-comment.txt.
// Exports toMarkdown(data, url), toComment(data, url, files), cleanUrl(url) for tests.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');
const { pathToFileURL } = require('url');
const build = require('./build.js');

const HERE = __dirname;
const CLAUDE_PREFIX = 'https://claude.ai/';
const CHROME_DEFAULT = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const MIN_PDF_BYTES = 10 * 1024;

// The page script is CommonJS with a module guard; run it in a bare VM context to get
// counts() and acStatus() exactly as the page computes them.
let pageLibCache = null;
function pageLib() {
  if (pageLibCache) return pageLibCache;
  const html = fs.readFileSync(path.join(HERE, 'template.html'), 'utf8');
  const m = html.match(/<script id="plan-js">\n([\s\S]*?)\n<\/script>/);
  if (!m) throw new Error('template.html has no plan-js block');
  const sandbox = { module: { exports: {} } };
  vm.runInNewContext(m[1], sandbox, { filename: 'plan-js' });
  pageLibCache = sandbox.module.exports;
  return pageLibCache;
}

function noDash(s) { return s.replace(/—/g, '-'); }
function flat(s) { return (s === undefined || s === null ? '' : String(s)).replace(/\r?\n/g, ' '); }
function cell(s) { return flat(s).replace(/\|/g, '\\|'); }
function wiki(s) { return s.replace(/`([^`]*)`/g, '{{$1}}'); }

function allRows(d) {
  const rows = [];
  d.phases.forEach(function (ph) { ph.rows.forEach(function (r) { rows.push(r); }); });
  return rows;
}

function rowsById(d) {
  const m = {};
  allRows(d).forEach(function (r) { m[r.id] = r; });
  return m;
}

// Only the origin and path of an artifact link leave this machine: the ?sk= share key and any hash are dropped.
function cleanUrl(url) {
  const raw = typeof url === 'string' ? url.trim() : '';
  if (raw.indexOf(CLAUDE_PREFIX) !== 0 || raw.length <= CLAUDE_PREFIX.length) {
    throw new Error('artifact URL must start with ' + CLAUDE_PREFIX);
  }
  return raw.replace(/[?#].*$/, '');
}

function toMarkdown(data, url) {
  const d = build.normalize(data);
  const lib = pageLib();
  const u = cleanUrl(url);
  const c = lib.counts(d);
  const live = c.total - c.dropped;
  const byId = rowsById(d);
  const out = [];

  out.push('# ' + flat(d.title));
  out.push('');
  out.push(flat(d.sub) + ' Updated ' + flat(d.updated) + '.');
  out.push('');
  out.push('Tracker: ' + u);
  out.push('');
  if (d.jiraUrl) {
    out.push('Jira: ' + flat(d.jiraUrl));
    out.push('');
  }
  out.push('**Progress:** ' + c.done + ' of ' + live + ' points done. In progress ' + c.doing +
    ', to do ' + c.todo + ', waiting on decision ' + c.decide + ', blocked ' + c.blocked +
    ', dropped ' + c.dropped + '.');
  out.push('');

  out.push('## Acceptance criteria');
  out.push('');
  out.push('| AC | Criterion | Proven by | Status |');
  out.push('|---|---|---|---|');
  d.ac.forEach(function (a) {
    const st = lib.acStatus(a, byId) + (a.note ? ' (' + flat(a.note) + ')' : '');
    const proven = a.points.length ? a.points.join(', ') : 'none';
    out.push('| ' + [cell(a.id), cell(a.text), cell(proven), cell(st)].join(' | ') + ' |');
  });
  out.push('');

  d.phases.forEach(function (ph) {
    const phLive = ph.rows.filter(function (r) { return r.status !== 'DROPPED'; }).length;
    const phDone = ph.rows.filter(function (r) { return r.status === 'DONE'; }).length;
    out.push('## ' + flat(ph.name) + ' (' + phDone + '/' + phLive + ' done)');
    out.push('');
    out.push('| Done | # | Point | Output / evidence | Owner | Status |');
    out.push('|---|---|---|---|---|---|');
    ph.rows.forEach(function (r) {
      const box = r.status === 'DONE' ? '[x]' : (r.status === 'DROPPED' ? 'n/a' : '[ ]');
      const st = r.status + (r.doneOn ? ' ' + r.doneOn : '');
      out.push('| ' + [box, cell(r.id), cell(r.point), cell(r.out), cell(r.owner), cell(st)].join(' | ') + ' |');
    });
    out.push('');
  });

  if (d.decisions.length) {
    out.push('## Decisions needed');
    out.push('');
    out.push('| # | Decision | Recommendation | Blocks |');
    out.push('|---|---|---|---|');
    d.decisions.forEach(function (x) {
      out.push('| ' + [cell(x.id), cell(x.text), cell(x.rec), cell(x.blocks)].join(' | ') + ' |');
    });
    out.push('');
  }
  if (d.risks.length) {
    out.push('## Risks');
    out.push('');
    d.risks.forEach(function (r) { out.push('- ' + flat(r)); });
    out.push('');
  }
  if (d.gates.length) {
    out.push('## Gates');
    out.push('');
    d.gates.forEach(function (g) { out.push('- ' + flat(g)); });
    out.push('');
  }
  if (d.notInScope) {
    out.push('Not in scope: ' + flat(d.notInScope));
    out.push('');
  }
  return noDash(out.join('\n').replace(/\n+$/, '\n'));
}

function toComment(data, url, files) {
  const d = build.normalize(data);
  const lib = pageLib();
  const u = cleanUrl(url);
  const c = lib.counts(d);
  const live = c.total - c.dropped;
  const lines = [];

  lines.push('Plan for ' + flat(d.key) + ' ready: ' + live + ' points in ' + d.phases.length +
    ' phases, ' + c.done + ' done.');
  lines.push('');
  lines.push('* Tracker: [' + flat(d.key) + ' plan|' + u + ']');
  lines.push('* Attached: ' + files.map(flat).join(', '));

  const acIds = d.ac.filter(function (a) { return a.points.length > 0; }).map(function (a) { return a.id; });
  const droppedAc = d.ac.filter(function (a) { return a.status === 'DROPPED'; }).map(function (a) { return a.id; });
  let acLine = '* AC covered: ' + (acIds.length ? acIds.join(', ') : 'none');
  if (droppedAc.length) acLine += '; dropped: ' + droppedAc.join(', ');
  lines.push(acLine);

  if (d.decisions.length) {
    lines.push('* Waiting on decision: ' + d.decisions.map(function (x) {
      return flat(x.id) + ' ' + flat(x.text);
    }).join('; '));
  }

  const rows = allRows(d);
  const next = rows.filter(function (r) { return r.status === 'DOING'; })[0] ||
    rows.filter(function (r) { return r.status === 'TODO' || r.status === 'DECIDE'; })[0];
  lines.push('* Next: ' + (next ? flat(next.id) + ' ' + flat(next.point) : 'nothing open'));

  return noDash(wiki(lines.join('\n')) + '\n');
}

function findOnPath(bin) {
  const dirs = (process.env.PATH || '').split(path.delimiter);
  for (const dir of dirs) {
    if (!dir) continue;
    const p = path.join(dir, bin);
    if (fs.existsSync(p)) return p;
  }
  return null;
}

// Renders index.html to a PDF with headless Chrome and checks the result. Returns an error message or null.
function renderPdf(indexPath, pdfPath, key) {
  const chrome = process.env.CHROME_BIN || CHROME_DEFAULT;
  function fail(msg) {
    if (fs.existsSync(pdfPath)) fs.unlinkSync(pdfPath);
    return msg;
  }
  try {
    execFileSync(chrome, [
      '--headless=new',
      '--disable-gpu',
      '--no-pdf-header-footer',
      '--virtual-time-budget=5000',
      '--print-to-pdf=' + pdfPath,
      pathToFileURL(indexPath).href
    ], { timeout: 60000, stdio: 'ignore' });
  } catch (e) {
    return fail('Chrome failed to print the PDF (' + chrome + '): ' + String(e.message).split('\n')[0]);
  }
  if (!fs.existsSync(pdfPath)) return fail('Chrome wrote no PDF at ' + pdfPath);
  const buf = fs.readFileSync(pdfPath);
  if (buf.slice(0, 4).toString('latin1') !== '%PDF') return fail('output is not a PDF');
  if (buf.length <= MIN_PDF_BYTES) return fail('PDF is too small (' + buf.length + ' bytes)');
  const pdftotext = findOnPath('pdftotext');
  if (pdftotext) {
    let text = '';
    try {
      text = execFileSync(pdftotext, [pdfPath, '-'], { encoding: 'utf8', timeout: 30000 });
    } catch (e) {
      return fail('pdftotext failed: ' + String(e.message).split('\n')[0]);
    }
    if (text.indexOf(key) < 0 || text.indexOf('Phase 0') < 0) {
      return fail('PDF does not show the rendered plan (script did not run)');
    }
  }
  return null;
}

function err(msg) { process.stderr.write('ERROR: ' + msg + '\n'); }

function main(argv) {
  const args = argv.slice(2);
  const noPdf = args.indexOf('--no-pdf') >= 0;
  const pos = args.filter(function (a) { return a !== '--no-pdf'; });
  if (pos.length !== 2 || pos.some(function (a) { return a.indexOf('--') === 0; })) {
    process.stderr.write('usage: node export.js <plan.json> <artifact-url> [--no-pdf]\n');
    return 2;
  }
  const planArg = pos[0];
  const planPath = path.resolve(planArg);

  let data;
  try {
    data = JSON.parse(fs.readFileSync(planPath, 'utf8'));
  } catch (e) {
    err('cannot read or parse ' + planArg + ': ' + e.message);
    return 1;
  }
  const errs = build.validate(data);
  if (errs.length) {
    errs.forEach(function (m) { err(planArg + ': ' + m); });
    return 1;
  }
  if (!/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(data.key)) {
    err(planArg + ': key must be a plain file-name token, got "' + data.key + '"');
    return 1;
  }

  let url;
  try {
    url = cleanUrl(pos[1]);
  } catch (e) {
    err(e.message);
    return 1;
  }

  const dir = path.dirname(planPath);
  const key = data.key;
  const indexPath = path.join(dir, 'index.html');
  const mdPath = path.join(dir, key + '-plan.md');
  const pdfPath = path.join(dir, key + '-plan.pdf');
  const cmtPath = path.join(dir, 'jira-comment.txt');

  // Check the PDF prerequisites before writing anything, so a failure leaves no half-exported set.
  if (!noPdf) {
    if (!fs.existsSync(indexPath)) {
      err(indexPath + ' not found: run build.js first');
      return 1;
    }
    if (fs.statSync(indexPath).mtimeMs < fs.statSync(planPath).mtimeMs) {
      err('index.html is older than plan.json: run build.js again');
      return 1;
    }
  }

  const norm = build.normalize(data);
  const written = [];
  fs.writeFileSync(mdPath, toMarkdown(norm, url));
  written.push(mdPath);

  const files = [key + '-plan.md'];
  if (!noPdf) {
    const pdfErr = renderPdf(indexPath, pdfPath, key);
    if (pdfErr) {
      err(pdfErr);
      return 1;
    }
    written.push(pdfPath);
    files.push(key + '-plan.pdf');
  }

  fs.writeFileSync(cmtPath, toComment(norm, url, files));
  written.push(cmtPath);

  written.forEach(function (p) {
    process.stdout.write('WROTE ' + p + ' ' + fs.statSync(p).size + ' bytes\n');
  });
  return 0;
}

module.exports = { toMarkdown, toComment, cleanUrl };

if (require.main === module) {
  process.exitCode = main(process.argv);
}
