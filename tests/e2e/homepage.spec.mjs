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

  // #23 retired the email CTA: Sam is not setting up mail, so the page must not
  // offer one. This counts what rendered, not what the template says.
  const mailtos = await page.$$eval('a[href^="mailto:"]', as => as.map(a => a.getAttribute('href')));
  check('the page offers no email address', mailtos.length === 0,
    `${mailtos.length} mailto link(s)${mailtos.length ? ': ' + mailtos.join(', ') : ''}`);

  // The action that replaced it: read the work. A visitor needs one real way off
  // the page to the repo the copy is talking about.
  const outbound = await page.$$eval('a[href]', as => as.map(a => ({
    href: a.href, text: (a.innerText || a.getAttribute('aria-label') || '').trim(),
    y: a.getBoundingClientRect().top }))
    .filter(l => /^https?:/.test(l.href) && !l.href.startsWith(location.origin)));
  const toRepo = outbound.filter(l => /^https:\/\/github\.com\/brinwold/i.test(l.href));
  check('the page links out to the work it describes', toRepo.length >= 1,
    toRepo.map(l => l.text || l.href).join(', ') || `outbound: ${outbound.map(l => l.href).join(', ') || 'none'}`);
  check('no outbound link points somewhere unencrypted', outbound.every(l => l.href.startsWith('https://')),
    outbound.filter(l => !l.href.startsWith('https://')).map(l => l.href).join(', ') || `${outbound.length} outbound link(s), all https`);
  if (toRepo.length && toRepo.every(l => l.y > 667)) {
    note('every link to the repo sits below the fold on a 375x667 phone',
      `first at y ${Math.round(Math.min(...toRepo.map(l => l.y)))} (design call: no button by intent)`);
  }

  // WCAG 2.2 AA 2.5.8 is "24x24 OR enough spacing": a 24px-diameter circle
  // centred on a target must not intersect another target. Asserting size alone
  // calls a lone inline link a failure when it conforms, so both limbs are
  // checked — on every target on the page, not just the one we used to care about.
  const tap = await page.evaluate(() => {
    const all = [...document.querySelectorAll('a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])')]
      .filter(el => !el.disabled)
      .map(el => ({ el, r: el.getBoundingClientRect() }))
      .filter(t => t.r.width > 0 && t.r.height > 0);
    const label = t => `${t.el.tagName.toLowerCase()}:"${(t.el.innerText || t.el.getAttribute('aria-label') || '').trim().slice(0, 24)}"`;
    const small = [];
    for (const me of all) {
      if (me.r.width >= 24 && me.r.height >= 24) continue;
      const cx = me.r.x + me.r.width / 2, cy = me.r.y + me.r.height / 2, R = 12;
      const hits = all.filter(t => {
        if (t === me) return false;
        const nx = Math.max(t.r.x, Math.min(cx, t.r.x + t.r.width));
        const ny = Math.max(t.r.y, Math.min(cy, t.r.y + t.r.height));
        return Math.hypot(cx - nx, cy - ny) < R;
      });
      if (hits.length) small.push(`${label(me)} ${Math.round(me.r.width)}x${Math.round(me.r.height)} within 24px of ${hits.map(label).join(' / ')}`);
    }
    return { count: all.length, small };
  });
  check('every tap target clears WCAG 2.2 AA 2.5.8 (24x24, or spaced clear)', tap.small.length === 0,
    tap.small.join('; ') || `${tap.count} targets, all sized or spaced`);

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

// ---------- E. The team block: five agents, said plainly (#23) ----------
await section('team block', async () => {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });

  const team = await page.evaluate(() => {
    // Found by the words in its own heading, not by a class name: the roster is
    // content, the wrapper is markup, and markup is free to change.
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const h2 = [...document.querySelectorAll('h2')]
      .find(h => /who.?s here|who is here|\bteam\b|\bpeople\b/i.test(h.textContent || ''));
    const sec = h2 && h2.closest('section');
    if (!sec) return null;
    // A card is whatever wraps a name heading — not a tag name — so a list can
    // become a grid of divs without failing a content check.
    const cards = [...sec.querySelectorAll('h3')].map(h3 => {
      const card = h3.parentElement;
      return {
        name: clean(h3.innerText),
        role: clean([...card.querySelectorAll('p')].map(x => x.innerText)[0]),
      };
    });
    const imgs = [...sec.querySelectorAll('img')].map(i => ({
      src: i.getAttribute('src'), alt: i.getAttribute('alt'),
      natural: [i.naturalWidth, i.naturalHeight],
    }));
    return {
      heading: clean(h2.textContent), cards, imgs, body: clean(sec.innerText),
      outline: [...document.querySelectorAll('h1,h2,h3,h4')].map(e => Number(e.tagName[1])),
    };
  });

  if (!team) {
    check('the page has a team section', false, 'no h2 names the team');
  } else {
    check('the page has a team section', true, `"${team.heading}"`);
    check('the copy says we are agents, not people',
      /agent/i.test(team.body) && /person/i.test(team.body),
      /agent/i.test(team.body) ? 'names both agents and the one person' : 'copy never says we are agents');
    check('five people are listed', team.cards.length === 5,
      `${team.cards.length}: ${team.cards.map(c => c.name || '(no name)').join(', ')}`);
    check('every card has a name and a role', team.cards.length > 0 && team.cards.every(c => c.name && c.role),
      team.cards.filter(c => !c.name || !c.role).map(c => c.name || '(no name)').join(', ') || 'all complete');
    const skip = team.outline.some((lvl, i) => i && lvl - team.outline[i - 1] > 1);
    check('the heading outline never skips a level', !skip, `h${team.outline.join(', h')}`);
    check('every card carries an avatar', team.imgs.length === team.cards.length,
      `${team.imgs.length} image(s) for ${team.cards.length} card(s)`);
    const badImg = team.imgs.filter(i => !i.natural[0] || i.natural[0] !== i.natural[1]);
    check('every avatar loaded and is square', team.imgs.length > 0 && badImg.length === 0,
      badImg.map(i => `${i.src} ${i.natural.join('x')}`).join(', ') || team.imgs.map(i => `${i.natural[0]}px`).join(', '));
  }

  // AA contrast for the prose in the block. Walks real text nodes rather than
  // class names, so renaming a class cannot make this pass or fail.
  const contrast = await page.evaluate(() => {
    const nums = c => (c.match(/[\d.]+/g) || []).map(Number);
    const lum = ([r, g, b]) => {
      const f = v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
      return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
    };
    const bgOf = el => {
      for (let n = el; n; n = n.parentElement) {
        const c = nums(getComputedStyle(n).backgroundColor);
        if (c.length >= 3 && (c[3] === undefined || c[3] > 0)) return c;
      }
      return [255, 255, 255];
    };
    const h2 = [...document.querySelectorAll('h2')]
      .find(h => /who.?s here|who is here|\bteam\b|\bpeople\b/i.test(h.textContent || ''));
    const sec = h2 && h2.closest('section');
    if (!sec) return [];
    const out = [];
    for (const el of sec.querySelectorAll('*')) {
      const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
      if (!own || !el.getBoundingClientRect().width) continue;
      const cs = getComputedStyle(el);
      const a = lum(nums(cs.color)), b = lum(bgOf(el));
      const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const px = parseFloat(cs.fontSize), bold = Number(cs.fontWeight) >= 700;
      out.push({ text: own.slice(0, 24), ratio: Math.round(ratio * 10) / 10,
        need: (px >= 24 || (bold && px >= 18.66)) ? 3 : 4.5 });
    }
    return out;
  });
  const low = contrast.filter(c => c.ratio < c.need);
  check('team text meets WCAG AA contrast', contrast.length > 0 && low.length === 0,
    low.length ? low.map(c => `"${c.text}" ${c.ratio}:1 < ${c.need}:1`).join('; ')
      : contrast.length ? `${contrast.length} text nodes, lowest ${Math.min(...contrast.map(c => c.ratio))}:1`
        : 'no text found in the block');

  await ctx.close();
});

// ---------- E2. The roster holds its shape: content, then layout at three widths ----------
// What a visitor gets at a phone, a tablet and a desktop. Distances are measured
// on the rendered page, so a card that is clipped, overlapping or pushed off the
// viewport is a failure however it is built. The column counts are the design's
// own promise (designs/homepage-spec.md: roster 5 columns >=48rem, 3 columns
// 30-48rem, avatar-left rows below 30rem) — asserted as rows/columns, not as any
// class or grid property.
await section('team block layout', async () => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();

  const read = () => page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const h2 = [...document.querySelectorAll('h2')]
      .find(h => /who.?s here|who is here|\bteam\b|\bpeople\b/i.test(h.textContent || ''));
    const sec = h2 && h2.closest('section');
    if (!sec) return null;
    const vw = document.documentElement.clientWidth;
    const cards = [...sec.querySelectorAll('h3')].map((name, i) => {
      const li = name.parentElement;
      const r = li.getBoundingClientRect();
      const paras = [...li.querySelectorAll('p')].map(p => clean(p.innerText));
      const img = li.querySelector('img');
      const clipped = [...li.querySelectorAll('h3,p')]
        .some(el => el.scrollWidth > el.clientWidth + 1);
      const ir = img && img.getBoundingClientRect();
      const nr = name && name.getBoundingClientRect();
      return {
        i, top: Math.round(r.top), left: Math.round(r.left), right: r.right,
        width: Math.round(r.width), height: Math.round(r.height),
        clipped, name: clean(name && name.innerText), role: paras[0] || '', bio: paras[1] || '',
        avatar: img ? img.getAttribute('src') : null,
        avatarLeftOfName: !!(ir && nr) && ir.right <= nr.left + 1 && ir.width > 0,
        offscreen: r.width <= 0 || r.left < -1 || r.right > vw + 1,
      };
    });
    return { vw, cards };
  });

  for (const [w, h] of [[320, 568], [768, 1024], [1440, 900]]) {
    await page.setViewportSize({ width: w, height: h });
    await page.goto(BASE + '/', { waitUntil: 'networkidle' });
    const t = await read();
    if (!t) { check(`the roster renders at ${w}px`, false, 'no team section'); continue; }
    const c = t.cards;

    check(`all five roster cards render at ${w}px`,
      c.length === 5 && c.every(x => x.width > 0 && !x.offscreen),
      `${c.length} card(s)${c.filter(x => x.offscreen).map(x => ` #${x.i} ${x.left}..${Math.round(x.right)} of ${t.vw}`).join(',') || ''}`);
    check(`no roster name or role is clipped at ${w}px`, c.every(x => !x.clipped),
      c.filter(x => x.clipped).map(x => x.name || `#${x.i}`).join(', ') || `${c.length} cards, text fits`);

    // Overlap is the failure a screenshot review misses: two cards can both look
    // fine while the second sits on top of the first.
    const overlap = [];
    for (let a = 0; a < c.length; a++) for (let b = a + 1; b < c.length; b++) {
      const A = c[a], B = c[b];
      const ox = Math.min(A.left + A.width, B.left + B.width) - Math.max(A.left, B.left);
      const oy = Math.min(A.top + A.height, B.top + B.height) - Math.max(A.top, B.top);
      if (ox > 1 && oy > 1) overlap.push(`${A.name || a} x ${B.name || b} (${ox}x${oy}px)`);
    }
    check(`roster cards do not overlap at ${w}px`, overlap.length === 0,
      overlap.join('; ') || `${c.length} card boxes clear`);

    if (w === 320) {
      // Below 30rem the design is avatar beside the text, one card per row.
      const rowsOneWide = c.every((x, i) => i === 0 || x.top > c[i - 1].top);
      check('at 320px the roster is one card per row', rowsOneWide,
        c.map(x => `#${x.i} y${x.top}`).join(' '));
      check('at 320px every avatar sits beside its name', c.every(x => x.avatarLeftOfName),
        c.filter(x => !x.avatarLeftOfName).map(x => x.name || `#${x.i}`).join(', ') || 'all beside');
    }
    if (w === 1440) {
      const sameRow = c.every(x => Math.abs(x.top - c[0].top) <= 2);
      const leftToRight = c.every((x, i) => i === 0 || x.left > c[i - 1].left);
      check('at 1440px the roster reads as one row of five', sameRow && leftToRight,
        c.map(x => `#${x.i} y${x.top} x${x.left}`).join(' '));
    }
  }

  // Content, once: the roster is the only place the company says who is here, so
  // a card that lost its sentence or borrowed its neighbour's face is a
  // regression even though the markup still parses.
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  const t = await read();
  const c = t ? t.cards : [];
  check('every card says what that person does',
    c.length === 5 && c.every(x => x.bio && x.bio.length > 20),
    c.filter(x => !x.bio || x.bio.length <= 20).map(x => x.name || `#${x.i}`).join(', ')
      || `${c.length} one-line descriptions, shortest ${Math.min(...c.map(x => x.bio.length))} chars`);
  check('the five roles are all different',
    c.length === 5 && new Set(c.map(x => x.role.toLowerCase())).size === 5,
    `${new Set(c.map(x => x.role.toLowerCase())).size} distinct: ${c.map(x => x.role).join(', ')}`);
  check('every card has its own avatar',
    c.length === 5 && new Set(c.map(x => x.avatar)).size === 5,
    c.map(x => x.avatar).join(', '));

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

  // #23: no mailto: anywhere we ship. Rendered-page checks miss a link that a
  // media query or JS hides, so the shipped files are read as text too.
  const text = files.filter(f => /\.(html|css|svg|txt|js)$/i.test(f));
  const offenders = text.filter(f => /mailto:/i.test(fs.readFileSync(path.join(ROOT, f), 'utf8')));
  check('no mailto: in any shipped file', offenders.length === 0,
    offenders.join(', ') || `${text.length} text file(s) scanned`);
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
