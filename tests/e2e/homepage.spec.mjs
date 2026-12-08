// E2E verification for the Brinwold homepage.
// Plain node + playwright, no test runner. Serves public/ itself.
//
//   HOMEPAGE_ROOT=~/work/qa/scratch/pr14/public PORT=8424 npm test
//   BASE_URL=https://brinwold.com npm test        # against a deploy instead
//
// Rules this file follows:
//  - Assert what a visitor sees or does, never the markup that produces it.
//    A layout that moves the team block above the fold is a valid design, so the
//    checks talk about "the people named on the page", not about selector paths.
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
  // #23 retired the email CTA — Sam isn't standing up mail, so the page may not
  // offer an address. The old "exactly one address" check is now its inverse:
  // a stale mailto coming back is the failure mode, and it is checked on the
  // rendered page and in the deploy directory so neither can drift.
  const mailtos = await page.$$eval('a[href^="mailto:"]', as => as.map(a => a.getAttribute('href')));
  check('the page offers nobody an address to write to (#23)', mailtos.length === 0,
    mailtos.length ? mailtos.join(', ') : 'no mailto links in the rendered page');
  const promise = await page.evaluate(() => {
    const t = document.body.innerText.replace(/\s+/g, ' ');
    return (t.match(/\b(e-?mail|we'?ll reply|reply by|write to us|contact us)\b/i) || [null])[0];
  });
  check('no copy promises a human will answer by email (#23)', !promise,
    promise ? `found ${JSON.stringify(promise)}` : 'no email promise in the copy');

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

// ---------- B. The team block: who is behind the page (#23) ----------
// Found by what it says, not by class names: the people a reader can scroll
// through are the entries that each carry an image and a name, grouped under a
// heading. A redesign may move, re-grid or rename everything around them.
await section('team block', async () => {
  for (const scheme of ['light', 'dark']) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: scheme });
    const page = await ctx.newPage();
    const badImg = [];
    page.on('response', r => {
      if (r.request().resourceType() === 'image' && r.status() >= 400) badImg.push(`${r.status()} ${r.url()}`);
    });
    await page.goto(BASE + '/', { waitUntil: 'networkidle' });

    const people = await page.evaluate(() => {
      const lists = [...document.querySelectorAll('main *')].filter(el =>
        [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
      const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
      if (!list) return null;
      return [...list.children].filter(k => k.querySelector('img') && k.querySelector('h3')).map(k => ({
        name: (k.querySelector('h3').innerText || '').trim(),
        role: (k.querySelectorAll('p')[0]?.innerText || '').trim(),
        line: (k.querySelectorAll('p')[1]?.innerText || '').trim(),
        alt: k.querySelector('img').getAttribute('alt'),
      }));
    });

    if (scheme === 'light') {
      check('the page names five people', !!people && people.length === 5,
        people ? `${people.length}: ${people.map(p => p.name).join(', ')}` : 'no team block found');
      const named = people || [];
      check('every person has a name, a role and a line about them',
        named.length > 0 && named.every(p => p.name && p.role && p.line),
        named.map(p => `${p.name || '?'}/${p.role || '?'}/${p.line ? 'line' : '—'}`).join(' ') || 'nobody');
      check('no two people share a name', new Set(named.map(p => p.name.toLowerCase())).size === named.length,
        named.map(p => p.name).join(', ') || 'nobody');

      // Outline: a screen reader user must be able to jump by heading, so the
      // levels may not skip and the names must sit under a section heading.
      const outline = await page.evaluate(() => {
        const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => ({
          level: Number(h.tagName[1]), text: h.innerText.trim().slice(0, 40) }));
        return hs;
      });
      const jumps = outline.filter((h, i) => i > 0 && h.level - outline[i - 1].level > 1);
      check('headings never skip a level', jumps.length === 0,
        jumps.map(h => `h${h.level} "${h.text}" after h${outline[outline.findIndex(o => o === h) - 1].level}`).join(', ') || `${outline.length} headings, all sequential`);
      check('the page has exactly one H1', outline.filter(h => h.level === 1).length === 1,
        outline.filter(h => h.level === 1).map(h => h.text).join(' | ') || 'none');
      const names = new Set((named || []).map(p => p.name.toLowerCase()));
      const nameHeads = outline.filter(h => names.has(h.text.toLowerCase()));
      check('every name is a heading a screen reader can jump to', nameHeads.length === (named || []).length,
        `${nameHeads.length}/${(named || []).length} names are headings`);

      // The copy has to say what we are — five software agents and one person.
      const text = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
      check('the copy says the team is agents plus one person',
        /agents?/i.test(text) && /one person|a person|one human/i.test(text),
        /five agents/i.test(text) ? 'says "five agents"' : 'mentions agents but not the split');
      if (!/\bsix\b/i.test(text)) {
        note('the roster shows the five agents and not the person',
          'copy says "five agents and one person"; six people exist, five are pictured — design call');
      }
    }

    if (people?.length) {
      // Each avatar must load as a picture and be a different picture. Lazy
      // loading means scroll to it, then read the decoded image, not the markup.
      const sigs = [];
      for (let i = 0; i < people.length; i++) {
        const s = await page.evaluate(async (i) => {
          const lists = [...document.querySelectorAll('main *')].filter(el =>
            [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
          const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
          const card = [...list.children].filter(k => k.querySelector('img') && k.querySelector('h3'))[i];
          card.scrollIntoView({ block: 'center' });
          const img = card.querySelector('img');
          if (!img.complete) await new Promise(r => { img.onload = img.onerror = r; });
          if (!img.naturalWidth) return { ok: false, why: 'did not decode' };
          const c = document.createElement('canvas'); c.width = 8; c.height = 8;
          const g = c.getContext('2d'); g.drawImage(img, 0, 0, 8, 8);
          const px = g.getImageData(0, 0, 8, 8).data;
          let sig = '';
          for (let k = 0; k < px.length; k += 4) sig += `${px[k] >> 4}.${px[k + 1] >> 4}.${px[k + 2] >> 4}|`;
          return { ok: true, w: img.naturalWidth, h: img.naturalHeight, sig };
        }, i);
        sigs.push(s);
      }
      if (scheme === 'light') {
        check('every avatar loads and decodes', sigs.every(s => s.ok),
          sigs.map((s, i) => `${people[i].name}: ${s.ok ? `${s.w}x${s.h}` : s.why}`).join(', '));
        check('no two avatars are the same picture', new Set(sigs.map(s => s.sig)).size === sigs.length,
          `${new Set(sigs.map(s => s.sig)).size}/${sigs.length} distinct`);
        check('no avatar request failed', badImg.length === 0, badImg.join(', ') || 'all images 200');
      }

      // Rendered pixels, not CSS: a pale tile on a dark page is the "five glowing
      // rectangles" failure, and it is only visible in the paint.
      const glow = [];
      for (let i = 0; i < people.length; i++) {
        const box = await page.evaluate((i) => {
          const lists = [...document.querySelectorAll('main *')].filter(el =>
            [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
          const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
          const card = [...list.children].filter(k => k.querySelector('img') && k.querySelector('h3'))[i];
          card.scrollIntoView({ block: 'center' });
          const r = card.getBoundingClientRect();
          return { x: r.x, y: r.y, width: r.width, height: r.height };
        }, i);
        const buf = await page.screenshot({ clip: box });
        const pct = await page.evaluate(async (d) => {
          const img = new Image(); img.src = 'data:image/png;base64,' + d; await img.decode();
          const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
          const g = c.getContext('2d'); g.drawImage(img, 0, 0);
          const px = g.getImageData(0, 0, c.width, c.height).data;
          let bright = 0, n = 0;
          for (let k = 0; k < px.length; k += 4) {
            const l = 0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2];
            if (l > 200) bright++; n++;
          }
          return +(100 * bright / n).toFixed(1);
        }, buf.toString('base64'));
        glow.push({ name: people[i].name, pct });
      }
      const worst = Math.max(...glow.map(g => g.pct));
      if (scheme === 'dark') {
        check('avatars are not glowing tiles in dark mode', worst < 25,
          `${glow.map(g => `${g.name} ${g.pct}%`).join(', ')} of pixels near-white`);
      } else if (worst > 60) {
        note('avatars read as pale tiles in light mode', `worst ${worst}% near-white pixels`);
      }

      // Contrast for every label in the block, at the AA threshold the criteria cite.
      const contrast = await page.evaluate(() => {
        const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        const lum = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
        const parse = s => { const m = (s || '').match(/[\d.]+/g) || []; return m.slice(0, 3).map(Number).concat(m[3] ? [Number(m[3])] : [1]); };
        const bgOf = el => {
          for (let e = el; e; e = e.parentElement) {
            const c = parse(getComputedStyle(e).backgroundColor);
            if (c.length === 4 && c[3] > 0.95) return c.slice(0, 3);
          }
          const b = parse(getComputedStyle(document.body).backgroundColor);
          return b.slice(0, 3);
        };
        const lists = [...document.querySelectorAll('main *')].filter(el =>
          [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
        const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
        if (!list) return [];
        const scope = list.closest('section') || list;
        return [...scope.querySelectorAll('h2,h3,p,a,li')]
          .filter(el => el.innerText.trim() && el.children.length === 0)
          .map(el => {
            const cs = getComputedStyle(el), fg = parse(cs.color), bg = bgOf(el);
            const L1 = lum(...fg.slice(0, 3)), L2 = lum(...bg);
            const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
            const size = parseFloat(cs.fontSize), bold = Number(cs.fontWeight) >= 700;
            const large = size >= 24 || (size >= 18.66 && bold);
            return { text: el.innerText.trim().slice(0, 26), ratio: +ratio.toFixed(2), need: large ? 3 : 4.5 };
          });
      });
      const below = contrast.filter(c => c.ratio < c.need);
      check(`team labels meet AA contrast in ${scheme}`,
        contrast.length > 0 && below.length === 0,
        below.length ? below.map(c => `"${c.text}" ${c.ratio}:1 (needs ${c.need})`).join(', ')
          : `${contrast.length} labels, lowest ${Math.min(...contrast.map(c => c.ratio))}:1`);
    }

    if (scheme === 'dark') {
      await page.screenshot({ path: 'shots/team-1440-dark.png', fullPage: true });
      shots.teamDark = 'shots/team-1440-dark.png';
    } else {
      await page.evaluate(() => {
        const lists = [...document.querySelectorAll('main *')].filter(el =>
          [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
        const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
        list?.closest('section')?.scrollIntoView({ block: 'start' });
      });
      await page.screenshot({ path: 'shots/team-1440.png', fullPage: true });
      shots.team = 'shots/team-1440.png';
    }
    await ctx.close();
  }

  // #23's first criterion is about the whole repo, not just the render: a
  // mailto in a template or a stylesheet is the same broken promise.
  if (LOCAL) {
    const hits = [];
    const walk = (dir) => {
      for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
        const p = path.join(dir, e.name);
        if (e.isDirectory()) { walk(p); continue; }
        if (!/\.(html?|css|js|svg|txt|json)$/i.test(e.name)) continue;
        const body = fs.readFileSync(p, 'utf8');
        if (/mailto:|hello@brinwold/i.test(body)) hits.push(path.relative(ROOT, p));
      }
    };
    walk(ROOT);
    check('nothing in the deploy directory offers an email address (#23)', hits.length === 0,
      hits.join(', ') || 'no mailto or address in any shipped file');
  }

  // Roster at the narrowest width: the cards may restack but must not overlap
  // or clip the names — the 320px screenshot in the PR is a design shot, not proof.
  const ctx = await browser.newContext({ viewport: { width: 320, height: 568 }, hasTouch: true });
  const page = await ctx.newPage();
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  const overlap = await page.evaluate(() => {
    const lists = [...document.querySelectorAll('main *')].filter(el =>
      [...el.children].filter(k => k.querySelector('img') && k.querySelector('h3')).length >= 3);
    const list = lists.find(el => !lists.some(o => o !== el && o.contains(el)));
    if (!list) return null;
    const cards = [...list.children].filter(k => k.querySelector('img') && k.querySelector('h3'));
    const boxes = cards.map(c => c.getBoundingClientRect());
    const overlaps = [];
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) overlaps.push(`${i}/${j}`);
    }
    const clipped = boxes.filter(b => b.width < 100 || b.right > document.documentElement.clientWidth + 1).length;
    return { cards: boxes.length, overlaps, clipped };
  });
  check('the team block still works on a 320px phone',
    !!overlap && overlap.cards === 5 && overlap.overlaps.length === 0 && overlap.clipped === 0,
    overlap ? `${overlap.cards} cards, ${overlap.overlaps.length} overlaps, ${overlap.clipped} clipped`
      : 'no team block found');
  await ctx.close();
});

// ---------- C. No horizontal scroll at any width ----------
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

// ---------- D. No JavaScript ----------
await section('no-js', async () => {
  const ctx = await browser.newContext({ javaScriptEnabled: false });
  const page = await ctx.newPage();
  await page.goto(BASE + '/', { waitUntil: 'load' });
  const text = (await page.locator('body').innerText()).trim();
  check('page renders with JavaScript disabled', text.length > 200, `${text.length} chars`);
  await ctx.close();
});

// ---------- E. What a link preview sees ----------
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

// ---------- F. Nothing in the deploy directory that isn't the site ----------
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
