// Still checks for brief v2: freezes the player clock at sentence start + 60 % of its duration and
// screenshots each requested sentence. Usage: node still-v2.cjs [scene:index ...]  (default: all
// architecture, TF views, kind config, pod + deny terminals, hardening bullets, title)
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const V = '/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video';
const RENDER = path.join(V, 'render');
const OUT = path.join(RENDER, 'stills');
fs.mkdirSync(OUT, { recursive: true });

const tl = JSON.parse(fs.readFileSync(path.join(V, 'audio/timeline.json'), 'utf8'));
const want = process.argv.length > 2 ? process.argv.slice(2) : [
  'intro:0', 'intro:1',
  'architecture:0', 'architecture:1', 'architecture:2', 'architecture:3', 'architecture:4',
  'architecture:5', 'architecture:6', 'architecture:7', 'architecture:8',
  'code:0', 'code:5', 'code:6', 'code:7', 'code:8', 'code:9',
  'demo:3', 'demo:4',
  'real:4', 'real:5', 'real:6', 'real:7',
];

function entry(key) {
  const [sid, idx] = key.split(':');
  const sc = tl.scenes.find((s) => s.id === sid);
  const s = sc.sentences[Number(idx)];
  return { key, start: s.start_s, end: s.end_s, t: s.start_s + 0.6 * (s.end_s - s.start_s) };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 } })).newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  await page.goto('file://' + path.join(RENDER, 'player.html'));
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 15000 });
  for (const key of want) {
    const en = entry(key);
    await page.evaluate((tt) => window.seekTo(tt), en.t);
    await page.waitForTimeout(1500);
    const cap = await page.evaluate(() => document.getElementById('caption').textContent);
    const name = 'still_' + key.replace(':', '-') + '.png';
    await page.screenshot({ path: path.join(OUT, name) });
    console.log(name, 't=' + en.t.toFixed(3), '[' + en.start.toFixed(2) + '-' + en.end.toFixed(2) + ']', 'caption: ' + cap.slice(0, 70));
  }
  console.log('errors', JSON.stringify(errors));
  await browser.close();
})().catch((e) => { console.error('FAILED ' + e.stack); process.exit(1); });
