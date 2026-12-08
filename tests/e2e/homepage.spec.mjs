// E2E verification for the Brinwold homepage.
// Plain node + playwright, no test runner. Serves public/ itself.
//
//   HOMEPAGE_ROOT=~/work/qa/scratch/pr14/public PORT=8424 npm test
//   BASE_URL=https://brinwold.com npm test        # against a deploy instead
//
// Rules this file follows:
//  - Assert what a visitor sees or does, never the markup that produces it.
//    A layout that moves the address out of <footer> is a valid design, so the
//    checks talk about "the one address on the page", not about a selector path.
//  - No sleeps. Wait on observable state (load, networkidle, fonts.ready).
//  - One broken section must not abort the run: each block is wrapped, and a
//    throw is recorded as a failure with its message.
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(process.env.HOMEPAGE_ROOT || path.join(HERE, '..', '..', 'public'));
const PORT = Number(process.env.PORT || 8412);
// BASE_URL points the whole suite at a live deploy (preview or production).
// Everything that inspects the deploy directory is skipped in that mode.
const LOCAL = !process.env.BASE_URL;
const BASE = process.env.BASE_URL || `http://127.0.0.1:${PORT}`;
const ADDRESS = 'mailto:hello@brinwold.com';

const results = [];
const advisories = [];
const check = (name, ok, detail) => {
  results.push({ name, ok: !!ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`);
};
// Advisory = product judgement, reported but not a gate on merge.
const note = (name, detail) => {
  advisories.push({ name, detail });
  console.log(`NOTE  ${name}${detail ? ' — ' + detail : ''}`);
};
const section = async (label, fn) => {
  try { await fn(); }
  catch (e) { check(`${label} completed`, false, `threw: ${String(e.message).split('\n')[0]}`); }
};

const MIME = { '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.txt': 'text/plain' };

const server = LOCAL && http.createServer((req, res) => {
  const urlPath = decodeURIComponent(req.url.split('?')[0]);
  let p = path.join(ROOT, urlPath === '/' ? 'index.html' : urlPath);
  if (path.relative(ROOT, p).startsWith('..')) { res.writeHead(403); return res.end(); }
  fs.readFile(p, (err, buf) => {
    if (err) { res.writeHead(404, { 'content-type': 'text/plain' }); return res.end('not found'); }
    res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' });
    res.end(buf);
  });
});
if (LOCAL) await new Promise(r => server.listen(PORT, '127.0.0.1', r));

const browser = await chromium.launch({
  executablePath: process.env.CHROME_BIN, args: ['--no-sandbox'],
});
const shots = {};

// ---------- A. Phone, cold load: "a link arrived on my phone" ----------
await section('phone journey', async () => {
  const ctx = await browser.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true });
  const page = await ctx.newPage();
  const consoleErrors = [], failed = [], requests = [];
  page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', e => consoleErrors.push(String(e)));
  page.on('requestfailed', r => failed.push(`${r.url()} ${r.failure()?.errorText}`));
  page.on('response', r => requests.push({ url: r.url(), status: r.status() }));

  const resp = await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  check('cold load returns 200', resp.status() === 200, `status ${resp.status()}`);

  const title = await page.title();
  check('title names the company', /brinwold/i.test(title), JSON.stringify(title));

  const body = await page.evaluate(() => document.body.innerText.trim());
  check('page has visible copy', body.length > 200, `${body.length} chars`);

  const h1Text = (await page.locator('h1').innerText()).replace(/\s+/g, ' ').trim();
  check('H1 renders as one readable sentence', h1Text.length > 10 && !/\n/.test(h1Text),
    JSON.stringify(h1Text));
  const h1Box = await page.locator('h1').boundingBox();
  check('H1 starts above the fold at 375x667', !!h1Box && h1Box.y >= 0 && h1Box.y < 667,
    h1Box ? `y ${Math.round(h1Box.y)}` : 'no box');

  // The one action. Layout is free to move it; the address is not.
  const mailtos = await page.$$eval('a[href^="mailto:"]', as => as.map(a => a.getAttribute('href')));
  check('there is exactly one address to write to', new Set(mailtos).size === 1, JSON.stringify([...new Set(mailtos)]));
  check('the address is hello@brinwold.com', mailtos[0] === ADDRESS, String(mailtos[0]));
  check('no other mailto anywhere on the page', mailtos.every(h => h === ADDRESS), `${mailtos.length} mailto link(s)`);

  const cta = page.locator('a[href^="mailto:"]').first();
  const ctaBox = await cta.boundingBox();
  // WCAG 2.2 AA 2.5.8 is "24x24 OR enough spacing": a 24px-diameter circle
  // centred on the target must not intersect another target. Asserting the size
  // alone calls a lone link in a paragraph a failure when it conforms, so both
  // limbs of the criterion are checked and the reason is reported.
  const target = await page.evaluate(() => {
    const all = [...document.querySelectorAll('a[href], button, input, select, textarea')]
      .map(el => ({ el, r: el.getBoundingClientRect(), tag: el.tagName.toLowerCase(), href: el.getAttribute('href') }))
      .filter(t => t.r.width > 0 && t.r.height > 0);
    const me = all.find(t => (t.href || '').startsWith('mailto:'));
    if (!me) return null;
    const cx = me.r.x + me.r.width / 2, cy = me.r.y + me.r.height / 2, R = 12;
    const hits = [];
    for (const t of all) {
      if (t === me) continue;
      const nx = Math.max(t.r.x, Math.min(cx, t.r.x + t.r.width));
      const ny = Math.max(t.r.y, Math.min(cy, t.r.y + t.r.height));
      if (Math.hypot(cx - nx, cy - ny) < R) hits.push(`${t.tag}:"${(t.el.innerText || '').trim().slice(0, 20)}"`);
    }
    const parentText = (me.el.parentElement?.innerText || '').trim();
    return { w: me.r.width, h: me.r.height, hits,
      inline: parentText.length > (me.el.innerText || '').trim().length };
  });
  const bigEnough = !!target && target.w >= 24 && target.h >= 24;
  check('address meets WCAG 2.2 AA 2.5.8 (size, or spacing around it)',
    bigEnough || (!!target && target.hits.length === 0),
    !target ? 'no address found'
      : `${Math.round(target.w)}x${Math.round(target.h)}` +
        (bigEnough ? '' : target.hits.length
          ? `; 24px circle intersects ${target.hits.join(', ')}`
          : `; undersized, but spaced 24px clear of every other target${target.inline ? ' and inline in text' : ''}`));
  if (ctaBox && (ctaBox.height < 44 || ctaBox.width < 44)) {
    note('address is under the 44x44 AAA thumb target', `${Math.round(ctaBox.width)}x${Math.round(ctaBox.height)}`);
  }
  if (ctaBox && ctaBox.y + ctaBox.height > 667) {
    note('address is off-screen on a 375x667 phone on first paint',
      `y ${Math.round(ctaBox.y)} (design call: no button by intent)`);
  }

  check('no console errors', consoleErrors.length === 0, consoleErrors.join(' | ') || 'none');
  check('no failed requests', failed.length === 0, failed.join(' | ') || 'none');
  const bad = requests.filter(r => r.url.startsWith(BASE) && r.status >= 400);
  check('every asset the page asks for returns <400', bad.length === 0,
    bad.map(r => `${r.status} ${r.url}`).join(', ') || `${requests.length} local requests`);
  const external = [...new Set(requests.filter(r => !r.url.startsWith(BASE) && !r.url.startsWith('data:')).map(r => r.url))];
  check('zero third-party requests', external.length === 0, external.join(', ') || 'none');

  const font = await page.evaluate(async () => {
    await document.fonts.ready;
    return { ok: document.fonts.check('700 16px "Space Grotesk"'),
      loaded: [...document.fonts].map(f => `${f.family}/${f.weight}/${f.status}`) };
  });
  check('the wordmark face is actually loaded', font.ok === true, font.loaded.join(', ') || 'no faces');

  // Keyboard: skip link must reach the content, by behaviour not by markup.
  await page.keyboard.press('Tab');
  const first = await page.evaluate(() => {
    const el = document.activeElement, r = el.getBoundingClientRect();
    return { text: (el.innerText || '').trim(), onscreen: r.width > 0 && r.left >= 0 && r.right <= innerWidth };
  });
  check('first Tab reaches an on-screen skip link', /skip/i.test(first.text || '') && first.onscreen,
    JSON.stringify(first));
  await page.keyboard.press('Enter');
  const inMainNow = await page.evaluate(() => {
    const a = document.activeElement;
    return !!(a.closest && a.closest('main')) || a.tagName === 'MAIN';
  });
  if (!inMainNow) await page.keyboard.press('Tab');
  const landed = await page.evaluate(() => {
    const a = document.activeElement;
    return { tag: a.tagName, text: (a.innerText || '').trim().slice(0, 30),
      inMain: !!(a.closest && a.closest('main')) || a.tagName === 'MAIN' };
  });
  check('skip link puts the next Tab inside main', landed.inMain,
    `${landed.tag} "${landed.text}"`);

  await page.screenshot({ path: 'shots/mobile-375.png', fullPage: true });
  shots.mobile = 'shots/mobile-375.png';
  await ctx.close();
});

// ---------- B. No horizontal scroll at any width ----------
await section('viewport sweep', async () => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  for (const [w, h] of [[320, 568], [375, 667], [768, 1024], [1440, 900], [2560, 1440]]) {
    await page.setViewportSize({ width: w, height: h });
    await page.goto(BASE + '/', { waitUntil: 'networkidle' });
    const m = await page.evaluate(() => {
      const seen = [...document.querySelectorAll('body *')].find(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.right > document.documentElement.clientWidth + 1;
      });
      return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
        offender: seen ? `${seen.tagName}.${seen.className}` : null };
    });
    check(`no horizontal overflow at ${w}px`, m.sw <= m.cw,
      `scrollWidth ${m.sw} / clientWidth ${m.cw}${m.offender ? ' offender ' + m.offender : ''}`);
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: 'shots/desktop-1440.png', fullPage: true });
  shots.desktop = 'shots/desktop-1440.png';
  await ctx.close();
});

// ---------- C. No JavaScript ----------
await section('no-js', async () => {
  const ctx = await browser.newContext({ javaScriptEnabled: false });
  const page = await ctx.newPage();
  await page.goto(BASE + '/', { waitUntil: 'load' });
  const text = (await page.locator('body').innerText()).trim();
  check('page renders with JavaScript disabled', text.length > 200, `${text.length} chars`);
  await ctx.close();
});

// ---------- D. What a link preview sees ----------
await section('share card', async () => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  const head = await page.evaluate(() => {
    const metas = [...document.querySelectorAll('meta')].map(m => ({
      k: m.getAttribute('property') || m.getAttribute('name'), v: m.getAttribute('content'),
      media: m.getAttribute('media') }));
    // A key may legitimately repeat when each copy is scoped by media
    // (theme-color per colour scheme). Only an unscoped duplicate is a bug.
    const dupes = [];
    for (const k of new Set(metas.map(m => m.k))) {
      const same = metas.filter(m => m.k === k);
      if (same.length > 1 && new Set(same.map(m => m.media)).size !== same.length) dupes.push(k);
    }
    return {
      metas,
      dupes,
      h1: document.querySelector('h1').innerText.replace(/\s+/g, ' ').trim(),
      title: document.title,
      desc: document.querySelector('meta[name=description]')?.content,
      icons: [...document.querySelectorAll('link[rel*=icon]')].map(l => ({
        rel: l.rel, href: l.getAttribute('href'), type: l.type, sizes: l.getAttribute('sizes') })),
      canonical: document.querySelector('link[rel=canonical]')?.href,
    };
  });
  const g = k => head.metas.find(m => m.k === k)?.v;
  check('no duplicate meta tags', head.dupes.length === 0, JSON.stringify(head.dupes));
  // The card may legitimately carry either the document title or the H1 —
  // both are the page's own words. What it must not do is invent its own.
  check('og:title is the page title or the H1',
    [head.title, head.h1].includes(g('og:title')), JSON.stringify(g('og:title')));
  check('og:description is present', !!g('og:description'), JSON.stringify(g('og:description')));
  if (g('og:description') !== head.desc) {
    note('og:description differs from the meta description',
      `search snippet and share card say different things: ${JSON.stringify(head.desc)} vs ${JSON.stringify(g('og:description'))}`);
  }
  const tw = ['title', 'description', 'image'].filter(f => g(`twitter:${f}`));
  check('twitter:card is declared', !!g('twitter:card'), JSON.stringify(g('twitter:card')));
  check('any twitter: field present mirrors its og: twin',
    tw.every(f => g(`twitter:${f}`) === g(`og:${f}`)),
    tw.length ? tw.map(f => `${f}: ${g(`twitter:${f}`) === g(`og:${f}`)}`).join(', ') : 'none present, og: is the fallback');
  check('og:image is an absolute https URL', /^https:\/\//.test(g('og:image') || ''), g('og:image'));
  check('og:image declares 1200x630', g('og:image:width') === '1200' && g('og:image:height') === '630',
    `${g('og:image:width')}x${g('og:image:height')}`);
  check('canonical is absolute', /^https:\/\//.test(head.canonical || ''), head.canonical);
  check('an icon is declared for the tab', head.icons.length >= 1, JSON.stringify(head.icons));

  // Every icon the head points at must actually serve, and any declared sizes
  // must be true of the file. This is the bug where the <link> said 32x32 and
  // the .ico carried a single 16x16 frame.
  for (const icon of head.icons) {
    const r = await page.request.get(new URL(icon.href, BASE).toString());
    const code = typeof r.status === 'function' ? r.status() : r.status;
    check(`icon ${icon.href} serves`, code === 200, `${code}, ${(await r.body()).length} bytes`);
    if (icon.href.endsWith('.ico') && icon.sizes && icon.sizes !== 'any') {
      const buf = await r.body();
      const frames = [];
      if (buf.length >= 6) for (let i = 0; i < buf.readUInt16LE(4); i++) {
        const w = buf[6 + i * 16] || 256, h = buf[7 + i * 16] || 256;
        frames.push(`${w}x${h}`);
      }
      const declared = icon.sizes.trim().split(/\s+/);
      check('ICO really contains every size its <link> declares',
        declared.every(d => frames.includes(d)), `declared ${declared.join(' ')} / file has ${frames.join(' ')}`);
    }
  }
  await ctx.close();
});

// ---------- E. Nothing in the deploy directory that isn't the site ----------
await section('deploy hygiene', async () => {
  if (!LOCAL) { note('deploy hygiene skipped', 'BASE_URL set — this check reads the local public/ directory'); return; }
  const walk = (dir, out = []) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) walk(p, out); else out.push(path.relative(ROOT, p));
    }
    return out;
  };
  const files = walk(ROOT);
  const stray = files.filter(f => /(^|\/)(_|\.)|(probe|\.md$|\.py$|\.sh$|\.mjs$|test|spec|tmp|backup)/i.test(f));
  check('no debug or build artefacts in the deploy directory', stray.length === 0,
    stray.join(', ') || `${files.length} files, all presentational`);
  console.log('      deployed files: ' + files.join(', '));
});

await browser.close();
if (LOCAL) server.close();

const failedChecks = results.filter(r => !r.ok);
fs.writeFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)),
  `results${process.env.RESULT_TAG ? '-' + process.env.RESULT_TAG : ''}.json`),
  JSON.stringify({ when: new Date().toISOString(), root: ROOT, total: results.length,
    failed: failedChecks.length, results, advisories, shots }, null, 2));
console.log(`\n${results.length - failedChecks.length}/${results.length} checks passed, ${failedChecks.length} failed, ${advisories.length} advisory`);
process.exit(failedChecks.length ? 1 : 0);
