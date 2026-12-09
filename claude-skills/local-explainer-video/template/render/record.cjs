// Records the player with Playwright. Usage:
//   node record.cjs smoke    text-only check of caption/visual at sample times (no video)
//   node record.cjs record   full recording -> V/render/raw/ (webm) + record-meta.json
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const RENDER = '/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video/render';
const mode = process.argv[2] || 'smoke';
const total = JSON.parse(fs.readFileSync(path.join('/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video/audio/timeline.json'), 'utf8')).total_s;
const url = 'file://' + path.join(RENDER, 'player.html');

async function sample(page, times) {
  const out = [];
  for (const t of times) {
    await page.waitForTimeout(0);
    const info = await page.evaluate((tt) => {
      return {
        clock: window.getClock(),
        chapter: document.getElementById('chapter').textContent,
        caption: document.getElementById('caption').textContent,
        visual: document.getElementById('visual').innerText.replace(/\s+/g, ' ').slice(0, 110),
      };
    }, t);
    out.push({ want: t, ...info });
  }
  return out;
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  if (mode === 'smoke') {
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
    page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.type() + ': ' + m.text()); });
    await page.goto(url);
    await page.waitForFunction(() => window.__ready === true, null, { timeout: 15000 });
    // every sentence rendered once (throws on any broken visual)
    const n = await page.evaluate(() => window.__renderAll());
    const rows = [];
    for (const t of [0.5]) {
      await page.evaluate(() => window.startAt(0));
      rows.push((await sample(page, [t]))[0]);
    }
    console.log(JSON.stringify({ total_s: total, entries_rendered: n, rows, errors }, null, 2));
    await browser.close();
    return;
  }

  // record mode
  const rawDir = path.join(RENDER, 'raw');
  fs.rmSync(rawDir, { recursive: true, force: true });
  fs.mkdirSync(rawDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: rawDir, size: { width: 1920, height: 1080 } },
  });
  const tVideo = Date.now();
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  await page.goto(url);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 15000 });
  const tStart = Date.now();
  await page.evaluate(() => window.startAt(0));
  await page.waitForTimeout((total + 1.5) * 1000);
  const video = page.video();
  await ctx.close();
  const videoPath = await video.path();
  await browser.close();
  const meta = { raw: videoPath, offset_s: (tStart - tVideo) / 1000, total_s: total, errors };
  fs.writeFileSync(path.join(RENDER, 'record-meta.json'), JSON.stringify(meta, null, 2));
  console.log(JSON.stringify(meta, null, 2));
})().catch((e) => { console.error('FAILED: ' + e.stack); process.exit(1); });
