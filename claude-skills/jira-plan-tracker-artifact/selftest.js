'use strict';
// Selftest for the Jira plan tracker page. Run: node selftest.js
// Reads template.html next to this file, loads the page script, and checks the contract.
const fs = require('fs');
const os = require('os');
const path = require('path');
const assert = require('assert');
const { execFileSync, spawnSync } = require('child_process');

const HERE = __dirname;
const html = fs.readFileSync(path.join(HERE, 'template.html'), 'utf8');

function extract(src, re, name) {
  const m = src.match(re);
  if (!m) throw new Error('block not found: ' + name);
  return m[1];
}

const RE_CSS = /<style id="plan-css">\n([\s\S]*?)\n<\/style>/;
const RE_DATA = /<script type="application\/json" id="plan-data">\n([\s\S]*?)\n<\/script>/;
const RE_JS = /<script id="plan-js">\n([\s\S]*?)\n<\/script>/;

const css = extract(html, RE_CSS, 'plan-css');
const dataText = extract(html, RE_DATA, 'plan-data');
const js = extract(html, RE_JS, 'plan-js');

// Load the page script as a module from a temp .cjs file.
const tmp = path.join(os.tmpdir(), 'jira-plan-selftest-' + process.pid + '.cjs');
let lib;
fs.writeFileSync(tmp, js);
try {
  lib = require(tmp);
} finally {
  fs.unlinkSync(tmp);
}
const { esc, rich, serialize, acStatus, counts, renderApp, buildDocument } = lib;

const data = JSON.parse(dataText);

function allRows(d) {
  const rows = [];
  d.phases.forEach(function (ph) { ph.rows.forEach(function (r) { rows.push(r); }); });
  return rows;
}
function byIdMap(d) {
  const m = {};
  allRows(d).forEach(function (r) { m[r.id] = r; });
  return m;
}
function clone(d) { return JSON.parse(JSON.stringify(d)); }

const HOSTILE = '</script><img src=x onerror=1> & "q" \'a\' `code`';

const checks = [];
function check(name, fn) { checks.push({ name: name, fn: fn }); }

check('sample JSON parses, 12+ rows, unique row ids, AC points exist', function () {
  assert.ok(Array.isArray(data.phases) && data.phases.length > 0, 'phases present');
  const rows = allRows(data);
  assert.ok(rows.length >= 12, 'at least 12 rows, got ' + rows.length);
  const ids = rows.map(function (r) { return r.id; });
  assert.strictEqual(new Set(ids).size, ids.length, 'row ids unique');
  const byId = byIdMap(data);
  data.ac.forEach(function (ac) {
    ac.points.forEach(function (p) {
      assert.ok(byId[p], 'AC ' + ac.id + ' point ' + p + ' is a row id');
    });
  });
});

check('serialize(data) equals the JSON block text in the file', function () {
  assert.strictEqual(serialize(data), dataText.trim());
});

check('round trip: parse(serialize(d)) deep-equals d, and serialize is stable', function () {
  const s = serialize(data);
  assert.deepStrictEqual(JSON.parse(s), data);
  assert.strictEqual(serialize(JSON.parse(s)), s);
});

check('hostile text: serialize has no "<", render escapes it, backticks become code', function () {
  const h = clone(data);
  h.phases[0].rows[0].point = HOSTILE;
  const s = serialize(h);
  assert.ok(s.indexOf('<') === -1, 'serialize output contains no "<"');
  assert.deepStrictEqual(JSON.parse(s), h, 'hostile data survives the round trip');
  const app = renderApp(h);
  assert.ok(app.indexOf('<img') === -1, 'render has no <img');
  assert.ok(app.indexOf('<code>code</code>') !== -1, 'render has <code>code</code>');
  assert.ok(app.indexOf('</script') === -1, 'render has no </script');
  assert.strictEqual(esc('<a & "b" \'c\'>'), '&lt;a &amp; &quot;b&quot; &#39;c&#39;&gt;');
  assert.strictEqual(rich('x `y` <z>'), 'x <code>y</code> &lt;z&gt;');
});

check('buildDocument(sample, css, js) equals the file content', function () {
  const built = buildDocument(data, css, js);
  assert.strictEqual(built.trimEnd(), html.trimEnd());
});

check('self-rebuild is stable: extract blocks from hostile build, rebuild, same string', function () {
  const h = clone(data);
  h.phases[0].rows[0].point = HOSTILE;
  h.title = 'DEMO-101: ' + HOSTILE;
  const doc = buildDocument(h, css, js);
  const cssX = extract(doc, RE_CSS, 'plan-css (rebuilt)');
  const dataX = extract(doc, RE_DATA, 'plan-data (rebuilt)');
  const jsX = extract(doc, RE_JS, 'plan-js (rebuilt)');
  assert.strictEqual(cssX, css);
  assert.strictEqual(jsX, js);
  assert.deepStrictEqual(JSON.parse(dataX), h);
  assert.strictEqual(buildDocument(JSON.parse(dataX), cssX, jsX), doc);
});

check('acStatus: all DONE, DOING, none, DROPPED override, dropped points ignored', function () {
  const rows = {
    a: { id: 'a', status: 'DONE' },
    b: { id: 'b', status: 'DONE' },
    c: { id: 'c', status: 'TODO' },
    d: { id: 'd', status: 'DOING' },
    e: { id: 'e', status: 'DROPPED' }
  };
  assert.strictEqual(acStatus({ points: ['a', 'b'], status: '' }, rows), 'DONE');
  assert.strictEqual(acStatus({ points: ['a', 'd'], status: '' }, rows), 'DOING');
  assert.strictEqual(acStatus({ points: ['c'], status: '' }, rows), 'TODO');
  assert.strictEqual(acStatus({ points: [], status: '' }, rows), 'TODO');
  assert.strictEqual(acStatus({ points: ['a'], status: 'DROPPED' }, rows), 'DROPPED');
  assert.strictEqual(acStatus({ points: ['a', 'e'], status: '' }, rows), 'DONE');
  assert.strictEqual(acStatus({ points: ['e'], status: '' }, rows), 'TODO');
});

check('counts: totals match a hand-counted fixture', function () {
  const fx = {
    phases: [
      { name: 'X', rows: [
        { id: '1', status: 'DONE' }, { id: '2', status: 'DOING' }, { id: '3', status: 'TODO' },
        { id: '4', status: 'DECIDE' }, { id: '5', status: 'DROPPED' }, { id: '6', status: 'BLOCKED' },
        { id: '7', status: 'DONE' }
      ] },
      { name: 'Y', rows: [ { id: '8', status: 'TODO' } ] }
    ]
  };
  assert.deepStrictEqual(counts(fx), { total: 8, done: 2, doing: 1, todo: 2, decide: 1, dropped: 1, blocked: 1 });
});

check('renderApp: DONE row checked, DROPPED row disabled, one checkbox per row', function () {
  const r = clone(data);
  const dropped = r.phases[1].rows[3];
  dropped.status = 'DROPPED';
  const done = allRows(r).filter(function (x) { return x.status === 'DONE'; })[0];
  const app = renderApp(r);
  const inputs = {};
  const re = /<input type="checkbox" data-id="([^"]*)"([^>]*)>/g;
  let m;
  let count = 0;
  while ((m = re.exec(app)) !== null) {
    inputs[m[1]] = m[2];
    count++;
  }
  assert.strictEqual(count, allRows(r).length, 'one checkbox per row');
  assert.strictEqual(Object.keys(inputs).length, allRows(r).length, 'checkbox ids unique');
  assert.ok(/ checked/.test(inputs[done.id]), 'DONE row checkbox is checked');
  assert.ok(/ disabled/.test(inputs[dropped.id]), 'DROPPED row checkbox is disabled');
  assert.ok(!/ checked/.test(inputs[dropped.id]), 'DROPPED row checkbox not checked');
  const decide = allRows(r).filter(function (x) { return x.status === 'DECIDE'; })[0];
  assert.ok(!/ checked/.test(inputs[decide.id]), 'DECIDE row checkbox not checked');
});

check('js text has no "</script"; the file has no localStorage', function () {
  assert.ok(js.indexOf('</script') === -1, 'js has no "</script"');
  assert.ok(html.indexOf('localStorage') === -1, 'file has no localStorage');
});

// ---- build.js checks ----
const build = require(path.join(HERE, 'build.js'));
const BUILD_JS = path.join(HERE, 'build.js');

check('build: sample plan-data from template builds to a file equal to template.html', function () {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'jira-plan-build-test-'));
  try {
    const jsonPath = path.join(dir, 'plan.json');
    const outPath = path.join(dir, 'out', 'plan.html');
    fs.writeFileSync(jsonPath, dataText);
    execFileSync(process.execPath, [BUILD_JS, jsonPath, outPath], { encoding: 'utf8' });
    const built = fs.readFileSync(outPath, 'utf8');
    assert.strictEqual(built.trimEnd(), html.trimEnd());
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

check('build: validation catches duplicate id, bad status, AC point missing, AC without points or status, unknown key', function () {
  assert.deepStrictEqual(build.validate(data), [], 'sample plan validates clean');
  function expectErr(mutate, re, label) {
    const d = clone(data);
    mutate(d);
    const errs = build.validate(d);
    assert.ok(errs.some(function (e) { return re.test(e); }), label + ' -> expected error matching ' + re + ', got ' + JSON.stringify(errs));
  }
  expectErr(function (d) { d.phases[1].rows[0].id = d.phases[0].rows[0].id; }, /duplicate row id/, 'duplicate id');
  expectErr(function (d) { d.phases[0].rows[0].status = 'WIP'; }, /status "WIP"/, 'bad status');
  expectErr(function (d) { d.ac[0].points.push('9.9'); }, /AC1 point 9\.9 is not a row id/, 'AC point missing');
  expectErr(function (d) { d.ac[0].points = []; d.ac[0].status = ''; }, /AC1 has no points and no status/, 'AC without points or status');
  expectErr(function (d) { d.phases[0].rows[0].ownr = 'typo'; }, /unknown key "ownr"/, 'unknown row key');
  expectErr(function (d) { d.titel = 'typo'; }, /unknown key "titel"/, 'unknown top-level key');
});

check('diagram: survives serialize, renders, svg file is inlined by the CLI, unsafe svg refused', function () {
  const build = require(path.join(HERE, 'build.js'));
  const svg = '<svg viewBox="0 0 10 10" role="img" aria-label="x"><defs><marker id="m"></marker></defs><a href="#m"><text>A</text></a></svg>';
  const d = clone(data);
  d.diagrams = [{ title: 'Flow', svg: svg, caption: 'What `x` does' }];
  assert.deepStrictEqual(build.validate(d), []);
  assert.deepStrictEqual(JSON.parse(serialize(build.normalize(d))).diagrams, d.diagrams);
  assert.ok(renderApp(d).indexOf(svg) > 0);
  ['<svg viewBox="0 0 1 1"><script>1</script></svg>', '<svg viewBox="0 0 1 1" onload="x()"></svg>',
    '<svg viewBox="0 0 1 1"><use href="https://x.y/a"/></svg>', '<svg></svg>', '<b>no</b>'].forEach(function (bad) {
    d.diagrams[0].svg = bad;
    assert.strictEqual(build.validate(d).length, 1, 'accepted: ' + bad);
  });
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'plan-diagram-'));
  d.diagrams[0].svg = 'flow.svg';
  fs.writeFileSync(path.join(dir, 'flow.svg'), svg + '\n');
  fs.writeFileSync(path.join(dir, 'plan.json'), JSON.stringify(d));
  execFileSync('node', [path.join(HERE, 'build.js'), path.join(dir, 'plan.json'), path.join(dir, 'index.html')]);
  const built = JSON.parse(extract(fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), RE_DATA, 'plan-data'));
  assert.strictEqual(built.diagrams[0].svg, svg);
});

check('build: CLI exits 1 and writes no file on a bad plan', function () {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'jira-plan-build-bad-'));
  try {
    const bad = clone(data);
    bad.phases[1].rows[0].id = bad.phases[0].rows[0].id;
    const badPath = path.join(dir, 'bad.json');
    const outPath = path.join(dir, 'out.html');
    fs.writeFileSync(badPath, JSON.stringify(bad));
    const r = spawnSync(process.execPath, [BUILD_JS, badPath, outPath], { encoding: 'utf8' });
    assert.strictEqual(r.status, 1, 'exit code 1, got ' + r.status);
    assert.ok(/ERROR: .*duplicate row id/.test(r.stderr), 'stderr has ERROR line: ' + r.stderr);
    assert.ok(!fs.existsSync(outPath), 'no output file written');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

check('build: minimal plan (no decisions/risks/gates/out/doneOn keys) builds and renders', function () {
  const minimal = {
    key: 'MIN-1',
    short: 'Minimal',
    title: 'MIN-1: minimal plan',
    updated: '2026-12-10',
    search: 'Minimal plan for a selftest.',
    ac: [],
    phases: [{ name: 'Only phase', rows: [
      { id: '1.1', point: 'First thing', owner: 'Claude', status: 'TODO' },
      { id: '1.2', point: 'Second thing', owner: 'You', status: 'DONE' }
    ] }]
  };
  assert.deepStrictEqual(build.validate(minimal), [], 'minimal plan validates clean');
  const n = build.normalize(minimal);
  assert.strictEqual(n.phases[0].rows[0].out, '');
  assert.strictEqual(n.phases[0].rows[0].doneOn, '');
  assert.deepStrictEqual(n.decisions, []);
  assert.strictEqual(n.notInScope, '');
  const app = renderApp(n);
  const boxes = app.match(/<input type="checkbox" data-id="/g) || [];
  assert.strictEqual(boxes.length, 2, 'one checkbox per row');
});

// ---- export.js checks ----
const EXPORT_JS = path.join(HERE, 'export.js');
const PUSH_SH = path.join(HERE, 'jira-push.sh');
const exp = require(EXPORT_JS);
const CLAUDE_URL = 'https://claude.ai/artifact/H67wg3GJxGtAp1Cpg5GvEb?sk=SHOULD-BE-STRIPPED#frag';
const CLEAN_URL = 'https://claude.ai/artifact/H67wg3GJxGtAp1Cpg5GvEb';

check('export: markdown has one task row per point, [x] only on DONE rows, pipes escaped, no em dash', function () {
  const x = clone(data);
  x.phases[0].rows[0].point = 'a | b';
  x.phases[1].rows[0].status = 'DROPPED';
  const md = exp.toMarkdown(x, CLEAN_URL);
  const rows = allRows(x);
  const taskRows = md.split('\n').filter(function (l) { return /^\| (\[x\]|\[ \]|n\/a) \|/.test(l); });
  assert.strictEqual(taskRows.length, rows.length, 'one task row per point, got ' + taskRows.length);
  const doneCount = rows.filter(function (r) { return r.status === 'DONE'; }).length;
  const checked = taskRows.filter(function (l) { return l.indexOf('| [x] |') === 0; }).length;
  assert.strictEqual(checked, doneCount, '[x] count equals DONE count');
  assert.strictEqual(taskRows.filter(function (l) { return l.indexOf('| n/a |') === 0; }).length, 1, 'dropped row is n/a');
  assert.ok(md.indexOf('a \\| b') !== -1, 'pipe in cell text is escaped');
  assert.ok(md.indexOf('Tracker: ' + CLEAN_URL) !== -1, 'tracker line has cleaned url');
  assert.strictEqual(md.indexOf('—'), -1, 'no em dash');
});

check('export: url cleaned (query and hash stripped), non-claude.ai url rejected', function () {
  assert.strictEqual(exp.cleanUrl(CLAUDE_URL), CLEAN_URL);
  assert.throws(function () { exp.cleanUrl('https://example.com/artifact/x?sk=1'); }, /claude\.ai/);
  assert.throws(function () { exp.cleanUrl('http://claude.ai/artifact/x'); }, /claude\.ai/);
  assert.throws(function () { exp.cleanUrl('https://claude.ai.evil.example/x'); }, /claude\.ai/);
  assert.throws(function () { exp.cleanUrl('https://claude.ai/'); }, /claude\.ai/);
});

check('export: comment is wiki markup: backticks become {{ }}, has Tracker/Attached/Next lines, no "sk="', function () {
  const cm = exp.toComment(data, CLAUDE_URL, ['DEMO-101-plan.md', 'DEMO-101-plan.pdf']);
  assert.ok(cm.indexOf('`') === -1, 'no backticks left');
  assert.ok(cm.indexOf('{{acme-reports-prod}}') !== -1, 'code became {{ }}');
  assert.ok(/^\* Tracker: \[DEMO-101 plan\|https:\/\/claude\.ai\/artifact\/H67wg3GJxGtAp1Cpg5GvEb\]$/m.test(cm), 'tracker line');
  assert.ok(/^\* Attached: DEMO-101-plan\.md, DEMO-101-plan\.pdf$/m.test(cm), 'attached line');
  assert.ok(/^\* AC covered: AC1, AC2, AC3$/m.test(cm), 'AC covered line');
  assert.ok(/^\* Waiting on decision: D1 /m.test(cm), 'decision line');
  assert.ok(/^\* Next: 1\.2 /m.test(cm), 'next line is the first DOING row');
  assert.ok(cm.indexOf('sk=') === -1, 'no share key');
  assert.strictEqual(cm.indexOf('—'), -1, 'no em dash');
});

check('export: CLI with --no-pdf writes md + comment next to plan.json, no pdf written', function () {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'jira-export-nopdf-'));
  try {
    const planPath = path.join(dir, 'plan.json');
    fs.writeFileSync(planPath, dataText);
    const r = spawnSync(process.execPath, [EXPORT_JS, planPath, CLAUDE_URL, '--no-pdf'], { encoding: 'utf8' });
    assert.strictEqual(r.status, 0, 'exit 0, stderr: ' + r.stderr);
    assert.ok(fs.existsSync(path.join(dir, 'DEMO-101-plan.md')), 'md written');
    assert.ok(fs.existsSync(path.join(dir, 'jira-comment.txt')), 'comment written');
    assert.deepStrictEqual(fs.readdirSync(dir).filter(function (f) { return /\.pdf$/.test(f); }), [], 'no pdf');
    assert.ok(r.stdout.indexOf('WROTE ') !== -1, 'WROTE lines printed');
    assert.ok(fs.readFileSync(path.join(dir, 'DEMO-101-plan.md'), 'utf8').indexOf('sk=') === -1, 'md has no share key');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

// ---- jira-push.sh checks (stub curl, no network) ----
const TOKEN = 'test-token-value';
const STUB = [
  '#!/usr/bin/env bash',
  '# Stub curl for the selftest: logs argv, answers by method and URL, never touches the network.',
  'method=GET',
  'url=""',
  'out=""',
  'upload=""',
  'prev=""',
  'for a in "$@"; do',
  '  case "$prev" in',
  '    -o) out="$a" ;;',
  '    -X) method="$a" ;;',
  '    -F) upload="$a" ;;',
  '  esac',
  '  case "$a" in',
  '    https://*) url="$a" ;;',
  '  esac',
  '  prev="$a"',
  'done',
  '{ printf "CALL"; for a in "$@"; do printf " [%s]" "$a"; done; echo; } >> "$STUB_LOG"',
  'case "$method $url" in',
  '  "GET "*"/issue/DEMO-101"*)',
  '    names=$(cat "$STUB_STATE")',
  '    jq -c -n --arg s "$names" \'{fields: {summary: "Demo", attachment: ($s | split(" ") | map(select(length > 0)) | map({filename: .}))}}\' > "$out"',
  '    printf 200 ;;',
  '  "POST "*"/attachments")',
  '    fname=$(basename "$(echo "$upload" | sed \'s/^file=@//\')")',
  '    printf "%s " "$fname" >> "$STUB_STATE"',
  '    printf "[]" > "$out"',
  '    printf 200 ;;',
  '  "POST "*"/comment")',
  '    printf \'{"id":"555"}\' > "$out"',
  '    printf 201 ;;',
  '  *)',
  '    echo "stub: unexpected $method $url" >&2',
  '    printf 599 ;;',
  'esac',
  ''
].join('\n');

function pushSandbox(commentText) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'jira-push-test-'));
  const work = path.join(dir, 'DEMO-101');
  fs.mkdirSync(work);
  const stub = path.join(dir, 'curl-stub.sh');
  fs.writeFileSync(stub, STUB);
  fs.chmodSync(stub, 0o755);
  const state = path.join(dir, 'stub-state.txt');
  fs.writeFileSync(state, 'DEMO-101-plan.md ');
  fs.writeFileSync(path.join(work, 'DEMO-101-plan.md'), '# DEMO-101 plan\n');
  fs.writeFileSync(path.join(work, 'DEMO-101-plan.pdf'), '%PDF-1.4 dummy pdf body\n');
  fs.writeFileSync(path.join(work, 'jira-comment.txt'), commentText || 'Plan for DEMO-101 ready: 12 points.\n');
  return { dir: dir, work: work, stub: stub, state: state, log: path.join(dir, 'calls.log'), marker: path.join(work, '.jira-comment-posted') };
}

function runPush(sb, args) {
  return spawnSync('bash', [PUSH_SH].concat(args), {
    encoding: 'utf8',
    env: Object.assign({}, process.env, {
      CURL_BIN: sb.stub,
      JIRA_TOKEN: TOKEN,
      JIRA_BASE: 'https://stub.invalid/rest/api/2',
      STUB_LOG: sb.log,
      STUB_STATE: sb.state
    })
  });
}

function callsIn(sb) {
  if (!fs.existsSync(sb.log)) return [];
  return fs.readFileSync(sb.log, 'utf8').split('\n').filter(function (l) { return l.indexOf('CALL') === 0; });
}
function postsIn(calls) {
  return calls.filter(function (l) { return l.indexOf('[POST]') !== -1; });
}

check('push: dry-run makes one GET and no marker; real run attaches pdf and comments once; second run posts nothing', function () {
  const sb = pushSandbox();
  try {
    const dry = runPush(sb, ['DEMO-101', sb.work, '--dry-run']);
    assert.strictEqual(dry.status, 0, 'dry-run exit 0: ' + dry.stderr);
    const dryCalls = callsIn(sb);
    assert.strictEqual(dryCalls.length, 1, 'dry-run makes exactly one stub call, got ' + dryCalls.length);
    assert.strictEqual(postsIn(dryCalls).length, 0, 'dry-run call is a GET');
    assert.ok(!fs.existsSync(sb.marker), 'dry-run writes no marker');
    assert.ok(dry.stdout.indexOf('SKIP attach DEMO-101-plan.md (already attached)') !== -1, 'dry-run skips md');
    assert.ok(dry.stdout.indexOf('WOULD attach DEMO-101-plan.pdf') !== -1, 'dry-run would attach pdf');
    assert.ok(dry.stdout.indexOf('WOULD comment:') !== -1, 'dry-run prints comment');

    const before1 = callsIn(sb).length;
    const r1 = runPush(sb, ['DEMO-101', sb.work]);
    assert.strictEqual(r1.status, 0, 'real run exit 0: ' + r1.stdout + r1.stderr);
    assert.ok(r1.stdout.indexOf('SKIP attach DEMO-101-plan.md (already attached)') !== -1, 'md skipped');
    assert.ok(r1.stdout.indexOf('ATTACHED DEMO-101-plan.pdf') !== -1, 'pdf attached');
    assert.ok(r1.stdout.indexOf('COMMENTED id 555') !== -1, 'comment posted');
    assert.strictEqual(r1.stdout.trim().split('\n').pop(), 'DONE https://jira.eisgroup.com/browse/DEMO-101', 'last line is DONE');
    const posts1 = postsIn(callsIn(sb).slice(before1));
    assert.strictEqual(posts1.length, 2, 'two POSTs in first real run (pdf + comment), got ' + posts1.length);
    assert.strictEqual(fs.readFileSync(sb.marker, 'utf8'), '555', 'marker holds comment id');

    const before2 = callsIn(sb).length;
    const r2 = runPush(sb, ['DEMO-101', sb.work]);
    assert.strictEqual(r2.status, 0, 'second run exit 0: ' + r2.stdout + r2.stderr);
    assert.ok(r2.stdout.indexOf('SKIP attach DEMO-101-plan.pdf (already attached)') !== -1, 'pdf skipped second time');
    assert.ok(r2.stdout.indexOf('SKIP comment (already posted, id 555)') !== -1, 'comment skipped second time');
    assert.strictEqual(postsIn(callsIn(sb).slice(before2)).length, 0, 'second run posts nothing');

    [dry, r1, r2].forEach(function (r) {
      assert.strictEqual((r.stdout + r.stderr).indexOf(TOKEN), -1, 'token not in stdout/stderr');
    });
    assert.strictEqual(fs.readFileSync(sb.log, 'utf8').indexOf(TOKEN), -1, 'token not in stub argv log');
  } finally {
    fs.rmSync(sb.dir, { recursive: true, force: true });
  }
});

check('push: comment with a share key is refused before any POST', function () {
  const sb = pushSandbox('Plan ready. Tracker ?sk=abc\n');
  try {
    const r = runPush(sb, ['DEMO-101', sb.work]);
    assert.strictEqual(r.status, 1, 'exit 1, got ' + r.status);
    assert.strictEqual(postsIn(callsIn(sb)).length, 0, 'no POST made');
    assert.ok(r.stderr.indexOf('share key') !== -1, 'stderr explains the refusal');
  } finally {
    fs.rmSync(sb.dir, { recursive: true, force: true });
  }
});

check('push: bad issue key exits 1 with zero stub calls', function () {
  const sb = pushSandbox();
  try {
    const r = runPush(sb, ['demo101', sb.work]);
    assert.strictEqual(r.status, 1, 'exit 1, got ' + r.status);
    assert.strictEqual(callsIn(sb).length, 0, 'zero stub calls');
  } finally {
    fs.rmSync(sb.dir, { recursive: true, force: true });
  }
});

let passed = 0;
const failures = [];
checks.forEach(function (c) {
  try {
    c.fn();
    passed++;
    console.log('ok - ' + c.name);
  } catch (err) {
    failures.push(c.name);
    console.log('not ok - ' + c.name + ': ' + (err && err.message ? err.message.split('\n')[0] : err));
  }
});
console.log(passed + '/' + checks.length + ' passed');
if (failures.length) process.exitCode = 1;
