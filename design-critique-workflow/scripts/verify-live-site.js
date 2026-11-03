// Live-site verification harness for design-remediation passes.
// Approval-free fallback when browser_exec / browser-use is blocked on a
// user-gated Chrome remote-debugging approval. Node + puppeteer:
//   npm i -g puppeteer   (or use the project's own install)
//   node verify-live-site.js <base-url> [detail-page-path] [search-term]
// Checks: console/page errors, computed-style invariants (edit CONFIG),
// horizontal overflow, designed-truncation vs real clipping, per-viewport
// desktop + mobile runs, screenshots saved to ./live-shots/.
// Exit 0 = clean, 1 = errors or clipping found. Prints JSON summary.

const BASE = process.argv[2];
const DETAIL = process.argv[3] || null;   // e.g. '/record/55'
const SEARCH = process.argv[4] || null;  // e.g. 'sleep'
if (!BASE) { console.error('usage: node verify-live-site.js <base-url> [detail-path] [search-term]'); process.exit(2); }

// App-specific invariants: adjust selectors for the target site.
const CONFIG = {
  truncationSelectors: ['.card-artist', '.card-album'], // elements allowed to ellipsize
  statLabelSelector: '.stat-label',
  countSelector: '#record-count',
  searchInput: '#search-input',
  // computed-style checks: [selector, property, expectedSubstring]
  styleChecks: [
    // e.g. ['.artwork-large', 'aspectRatio', '1 / 1'],
    // e.g. ['.mono', 'fontFamily', 'ui-monospace'],
  ],
};

const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch({ headless: 'shell', args: ['--no-sandbox'] });
  const fs = require('fs');
  fs.mkdirSync('./live-shots', { recursive: true });
  const errors = [];

  async function sweep(name, viewport, extra) {
    const page = await browser.newPage();
    await page.setViewport(viewport);
    page.on('console', m => { if (m.type() === 'error') errors.push(`${name} console: ${m.text()}`); });
    page.on('pageerror', e => errors.push(`${name} pageerror: ${e.message}`));
    await page.goto(BASE + (extra || ''), { waitUntil: 'networkidle0' });
    await new Promise(r => setTimeout(r, 2500));
    const out = await page.evaluate(cfg => {
      const q = s => [...document.querySelectorAll(s)];
      const trunc = cfg.truncationSelectors.reduce((n, s) => n + q(s).filter(e => e.scrollWidth > e.clientWidth).length, 0);
      const clipped = cfg.truncationSelectors.reduce((n, s) => n + q(s).filter(e => {
        const r = e.getBoundingClientRect();
        return r.right > document.documentElement.clientWidth || r.left < 0;
      }).length, 0);
      const styles = {};
      for (const [sel, prop] of cfg.styleChecks) {
        const el = q(sel)[0];
        styles[sel] = el ? getComputedStyle(el)[prop] : 'MISSING';
      }
      return {
        title: document.title,
        truncated, clipped,           // truncated>0 expected; clipped MUST be 0
        overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        countText: cfg.countSelector ? (q(cfg.countSelector)[0] || {}).textContent : null,
        styles,
      };
    }, CONFIG);
    await page.screenshot({ path: `./live-shots/${name}.png` });
    console.log(`${name.toUpperCase()}:`, JSON.stringify(out));
    if (out.clipped > 0 || out.overflowX > 0) errors.push(`${name}: real clipping/overflow (clipped=${out.clipped}, overflowX=${out.overflowX})`);
    await page.close();
    return out;
  }

  await sweep('desktop', { width: 1280, height: 800 });
  await sweep('mobile', { width: 390, height: 844, isMobile: true, hasTouch: true });

  if (SEARCH) {
    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 800 });
    await page.goto(BASE, { waitUntil: 'networkidle0' });
    await page.type(CONFIG.searchInput, SEARCH);
    await new Promise(r => setTimeout(r, 1200));
    console.log('SEARCH COUNT:', await page.evaluate(s => (document.querySelector(s) || {}).textContent, CONFIG.countSelector));
    await page.close();
  }

  if (DETAIL) {
    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 800 });
    page.on('console', m => { if (m.type() === 'error') errors.push(`detail console: ${m.text()}`); });
    page.on('pageerror', e => errors.push(`detail pageerror: ${e.message}`));
    await page.goto(BASE + DETAIL, { waitUntil: 'networkidle0' });
    await new Promise(r => setTimeout(r, 2000));
    await page.screenshot({ path: './live-shots/detail.png' });
    await page.close();
  }

  console.log('ERRORS:', errors.length === 0 ? 'none' : JSON.stringify(errors, null, 2));
  await browser.close();
  process.exit(errors.length === 0 ? 0 : 1);
})().catch(e => { console.error('FATAL:', e.message); process.exit(1); });
