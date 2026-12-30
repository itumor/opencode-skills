#!/usr/bin/env node
'use strict';
// Build a Jira plan tracker page from a plan JSON file.
// Usage: node build.js <plan.json> <out.html>
// Reads template.html next to this file, validates + normalizes the plan, writes one HTML file.
// Exports validate(data) -> string[] and normalize(data) -> object for tests.
const fs = require('fs');
const os = require('os');
const path = require('path');

const HERE = __dirname;
const STATUSES = ['TODO', 'DOING', 'DONE', 'BLOCKED', 'DECIDE', 'DROPPED'];
const TOP_KEYS = ['key', 'short', 'title', 'jiraUrl', 'sub', 'search', 'updated', 'ac', 'phases', 'decisions', 'risks', 'gates', 'notInScope', 'diagrams'];
const PHASE_KEYS = ['name', 'rows'];
const ROW_KEYS = ['id', 'point', 'out', 'owner', 'status', 'doneOn'];
const AC_KEYS = ['id', 'text', 'points', 'status', 'note'];
const DIAGRAM_KEYS = ['title', 'svg', 'caption'];
const DECISION_KEYS = ['id', 'text', 'rec', 'blocks'];

const RE_CSS = /<style id="plan-css">\n([\s\S]*?)\n<\/style>/;
const RE_JS = /<script id="plan-js">\n([\s\S]*?)\n<\/script>/;

function isObj(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
function nonEmpty(v) { return typeof v === 'string' && v.trim() !== ''; }
function unknownKeys(obj, allowed, where, errs) {
  Object.keys(obj).forEach(function (k) {
    if (allowed.indexOf(k) < 0) errs.push('unknown key "' + k + '" in ' + where);
  });
}

// The page inserts the SVG as markup, so refuse anything that can run or load from outside.
function svgProblem(s) {
  if (!/^\s*<svg[\s>][\s\S]*<\/svg>\s*$/.test(s)) return 'must be one <svg>...</svg> element';
  if (/<\s*(script|style|foreignObject|iframe|image|animate|set)\b/i.test(s)) return 'has a forbidden element (script, style, foreignObject, iframe, image, animate, set)';
  if (/[\s"'\/]on[a-z]+\s*=/i.test(s) || /javascript:/i.test(s)) return 'has an event handler or javascript: link';
  if (/href\s*=\s*(?!["']#)/i.test(s)) return 'may only use href="#id"';
  if (!/\sviewBox=/.test(s)) return 'needs a viewBox';
  return '';
}

function validate(data) {
  const errs = [];
  if (!isObj(data)) { errs.push('plan must be a JSON object'); return errs; }
  unknownKeys(data, TOP_KEYS, 'top level', errs);

  ['key', 'short', 'title', 'updated'].forEach(function (k) {
    if (!nonEmpty(data[k])) errs.push(k + ' must be a non-empty string');
  });
  if (!nonEmpty(data.search)) errs.push('search must be a non-empty string');
  else if (data.search.length >= 600) errs.push('search must be under 600 characters, got ' + data.search.length);
  ['sub', 'jiraUrl', 'notInScope'].forEach(function (k) {
    if (data[k] !== undefined && typeof data[k] !== 'string') errs.push(k + ' must be a string');
  });
  if (nonEmpty(data.jiraUrl) && data.jiraUrl.indexOf('https://') !== 0) {
    errs.push('jiraUrl must start with https:// when set');
  }

  // Phases and rows: collect row ids first, AC points are checked against them below.
  const rowIds = new Set();
  if (!Array.isArray(data.phases) || data.phases.length === 0) {
    errs.push('phases must be a non-empty array');
  } else {
    data.phases.forEach(function (ph, i) {
      const pw = 'phase ' + (i + 1);
      if (!isObj(ph)) { errs.push(pw + ' must be an object'); return; }
      unknownKeys(ph, PHASE_KEYS, pw, errs);
      if (!nonEmpty(ph.name)) errs.push(pw + ': name must be a non-empty string');
      if (!Array.isArray(ph.rows) || ph.rows.length === 0) {
        errs.push(pw + ' (' + (ph.name || '') + '): rows must be a non-empty array');
        return;
      }
      ph.rows.forEach(function (r, j) {
        const rw = 'row #' + (j + 1) + ' in ' + pw;
        if (!isObj(r)) { errs.push(rw + ' must be an object'); return; }
        unknownKeys(r, ROW_KEYS, rw, errs);
        const label = nonEmpty(r.id) ? 'row ' + r.id : rw;
        if (!nonEmpty(r.id)) {
          errs.push(rw + ': id must be a non-empty string');
        } else {
          if (!/^\d+\.\d+$/.test(r.id)) errs.push('row id "' + r.id + '" must match N.N');
          if (rowIds.has(r.id)) errs.push('duplicate row id "' + r.id + '"');
          rowIds.add(r.id);
        }
        if (!nonEmpty(r.point)) errs.push(label + ': point must be a non-empty string');
        if (!nonEmpty(r.owner)) errs.push(label + ': owner must be a non-empty string');
        if (STATUSES.indexOf(r.status) < 0) {
          errs.push(label + ': status "' + r.status + '" must be one of ' + STATUSES.join(' '));
        }
      });
    });
  }

  if (!Array.isArray(data.ac)) {
    errs.push('ac must be an array (may be empty)');
  } else {
    data.ac.forEach(function (a, i) {
      const aw = 'AC #' + (i + 1);
      if (!isObj(a)) { errs.push(aw + ' must be an object'); return; }
      unknownKeys(a, AC_KEYS, aw, errs);
      if (!nonEmpty(a.id)) errs.push(aw + ': id must be a non-empty string');
      if (!nonEmpty(a.text)) errs.push(aw + ': text must be a non-empty string');
      const label = nonEmpty(a.id) ? 'AC ' + a.id : aw;
      if (a.points !== undefined && !Array.isArray(a.points)) errs.push(label + ': points must be an array');
      const pts = Array.isArray(a.points) ? a.points : [];
      pts.forEach(function (p) {
        if (!rowIds.has(p)) errs.push(label + ' point ' + p + ' is not a row id');
      });
      const hasStatus = nonEmpty(a.status);
      if (a.status !== undefined && a.status !== '' && STATUSES.indexOf(a.status) < 0) {
        errs.push(label + ': status "' + a.status + '" must be one of ' + STATUSES.join(' '));
      }
      if (pts.length === 0 && !hasStatus) {
        errs.push(label + ' has no points and no status; give it points or a status');
      }
    });
  }

  if (data.decisions !== undefined) {
    if (!Array.isArray(data.decisions)) errs.push('decisions must be an array');
    else data.decisions.forEach(function (d, i) {
      const dw = 'decision #' + (i + 1);
      if (!isObj(d)) { errs.push(dw + ' must be an object'); return; }
      unknownKeys(d, DECISION_KEYS, dw, errs);
      if (!nonEmpty(d.id)) errs.push(dw + ': id must be a non-empty string');
      if (!nonEmpty(d.text)) errs.push(dw + ': text must be a non-empty string');
    });
  }
  if (data.diagrams !== undefined) {
    if (!Array.isArray(data.diagrams)) errs.push('diagrams must be an array');
    else data.diagrams.forEach(function (d, i) {
      const dw = 'diagram #' + (i + 1);
      if (!isObj(d)) { errs.push(dw + ' must be an object'); return; }
      unknownKeys(d, DIAGRAM_KEYS, dw, errs);
      DIAGRAM_KEYS.forEach(function (k) {
        if (!nonEmpty(d[k])) errs.push(dw + ': ' + k + ' must be a non-empty string');
      });
      // a file name is read by main() and checked there
      if (nonEmpty(d.svg) && !/^[\w.\/-]+\.svg$/.test(d.svg)) {
        const p = svgProblem(d.svg);
        if (p) errs.push(dw + ': svg ' + p);
      }
    });
  }
  ['risks', 'gates'].forEach(function (k) {
    if (data[k] === undefined) return;
    if (!Array.isArray(data[k])) { errs.push(k + ' must be an array'); return; }
    data[k].forEach(function (s, i) {
      if (!nonEmpty(s)) errs.push(k + ' item #' + (i + 1) + ' must be a non-empty string');
    });
  });
  return errs;
}

function normalize(d) {
  const str = function (v) { return v === undefined || v === null ? '' : v; };
  const arr = function (v) { return Array.isArray(v) ? v : []; };
  const out = {
    key: d.key,
    short: d.short,
    title: d.title,
    jiraUrl: str(d.jiraUrl),
    sub: str(d.sub),
    search: d.search,
    updated: d.updated,
    ac: arr(d.ac).map(function (a) {
      return {
        id: a.id,
        text: a.text,
        points: arr(a.points).slice(),
        status: str(a.status),
        note: str(a.note)
      };
    }),
    phases: arr(d.phases).map(function (ph) {
      return {
        name: ph.name,
        rows: arr(ph.rows).map(function (r) {
          return {
            id: r.id,
            point: r.point,
            out: str(r.out),
            owner: r.owner,
            status: r.status,
            doneOn: str(r.doneOn)
          };
        })
      };
    }),
    decisions: arr(d.decisions).map(function (x) {
      return { id: x.id, text: x.text, rec: str(x.rec), blocks: str(x.blocks) };
    }),
    risks: arr(d.risks).slice(),
    gates: arr(d.gates).slice(),
    notInScope: str(d.notInScope)
  };
  // only when present: older pages keep the exact same data block
  if (arr(d.diagrams).length) {
    out.diagrams = d.diagrams.map(function (x) { return { title: x.title, svg: x.svg, caption: x.caption }; });
  }
  return out;
}

// The page script is CommonJS; load it from a temp .cjs file, same as selftest.js.
function loadLib(js) {
  const tmp = path.join(os.tmpdir(), 'jira-plan-build-' + process.pid + '.cjs');
  fs.writeFileSync(tmp, js);
  try {
    return require(tmp);
  } finally {
    fs.unlinkSync(tmp);
  }
}

function main(argv) {
  const args = argv.slice(2);
  if (args.length !== 2) {
    process.stderr.write('usage: node build.js <plan.json> <out.html>\n');
    return 2;
  }
  const planPath = args[0];
  const outPath = args[1];

  let text;
  try {
    text = fs.readFileSync(planPath, 'utf8');
  } catch (e) {
    process.stderr.write('ERROR: cannot read ' + planPath + ': ' + e.message + '\n');
    return 1;
  }
  let data;
  try {
    data = JSON.parse(text);
  } catch (e) {
    process.stderr.write('ERROR: ' + planPath + ' is not valid JSON: ' + e.message + '\n');
    return 1;
  }

  let errs = validate(data);
  if (!errs.length && data.diagrams) {
    data.diagrams.forEach(function (d) {
      if (!/^[\w.\/-]+\.svg$/.test(d.svg)) return;
      const f = path.resolve(path.dirname(planPath), d.svg);
      try { d.svg = fs.readFileSync(f, 'utf8').trim(); } catch (e) { errs.push('cannot read ' + f + ': ' + e.message); }
    });
    if (!errs.length) errs = validate(data);
  }
  if (errs.length) {
    errs.forEach(function (m) { process.stderr.write('ERROR: ' + planPath + ': ' + m + '\n'); });
    return 1;
  }

  const html = fs.readFileSync(path.join(HERE, 'template.html'), 'utf8');
  const cssMatch = html.match(RE_CSS);
  const jsMatch = html.match(RE_JS);
  if (!cssMatch || !jsMatch) {
    process.stderr.write('ERROR: template.html is missing the plan-css or plan-js block\n');
    return 1;
  }
  const css = cssMatch[1];
  const js = jsMatch[1];
  const lib = loadLib(js);

  const norm = normalize(data);
  const doc = lib.buildDocument(norm, css, js);
  fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
  fs.writeFileSync(outPath, doc);

  const c = lib.counts(norm);
  process.stdout.write('OK ' + outPath + ': ' + c.total + ' points, ' + c.done + ' done, ' +
    c.decide + ' waiting on decision, ' + norm.ac.length + ' AC\n');
  return 0;
}

module.exports = { validate, normalize };

if (require.main === module) {
  process.exitCode = main(process.argv);
}
