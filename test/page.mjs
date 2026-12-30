// Drives the real page in Chromium the way people use it. Usage: node test/page.mjs [name of one check below]
import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const cdn = '/npm/three@' + JSON.parse(fs.readFileSync(path.join(root, 'package.json'))).devDependencies.three;
assert(
  fs.readFileSync(path.join(root, 'index.html'), 'utf8').includes(cdn + '/'),
  'index.html and package.json must name the same three.js version',
);
const TYPE = {
  '.js': 'text/javascript',
  '.html': 'text/html',
  '.css': 'text/css',
  '.webp': 'image/webp',
  '.txt': 'text/plain',
};

// software rendering, so this also runs on a machine without a graphics card
const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});

// The page as a visitor gets it. three.js comes from node_modules instead of the CDN.
async function visit({ missing, before, ...options } = {}) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...options });
  const p = await context.newPage();
  if (before) await p.addInitScript(before);
  p.errors = [];
  p.on('pageerror', (e) => p.errors.push(e.stack));
  p.on('console', (m) => m.type() === 'error' && p.errors.push(m.text()));
  await p.route('**/*', (route) => {
    const url = new URL(route.request().url());
    if (missing === 'library' && url.host !== 'page.test') return route.abort();
    const file =
      url.host === 'page.test'
        ? path.join(root, url.pathname)
        : url.host === 'cdn.jsdelivr.net'
          ? path.join(root, 'node_modules/three', url.pathname.replace(cdn, ''))
          : null;
    if (!file) return route.continue();
    if (!fs.existsSync(file) || (missing === 'model' && file.endsWith('car.txt')))
      return route.fulfill({ status: 404, body: '' });
    route.fulfill({
      body: fs.readFileSync(file),
      contentType: TYPE[path.extname(file)] || 'application/octet-stream',
    });
  });
  await p.goto('http://page.test/index.html');
  if (!missing) await p.waitForFunction('window.ready === 1', null, { timeout: 60000 });
  return p;
}
const frames = (p) => p.evaluate(async () => (await import('/js/stage.js')).frames);
// true once the picture has stayed the same for a moment, false if it still changes after 20 seconds
const atRest = async (p) => {
  for (let i = 0, last = -1, now; i < 25; i++, last = now) {
    if ((now = await frames(p)) === last) return true;
    await p.waitForTimeout(800);
  }
  return false;
};
const effectsOn = (p) =>
  p.evaluate(async () => (await import('/js/stage.js')).fxG.children.filter((c) => c.visible).length);

const checks = {
  // a phone: nothing sticks out, buttons and text are big enough, and a fault code leads to its parts and back
  async phone() {
    const p = await visit({ viewport: { width: 360, height: 740 }, hasTouch: true, isMobile: true });
    assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), 360, 'the page scrolls sideways');
    const small = await p.evaluate(() =>
      [...document.querySelectorAll('button,select,input:not([type=radio]),.seg span,.paints span,nav a')]
        .filter((e) => e.getBoundingClientRect().width && e.getBoundingClientRect().height < 31)
        .map((e) => e.id || e.textContent),
    );
    assert.deepEqual(small, [], 'too small to tap');
    const tiny = await p.evaluate(() =>
      [...document.querySelectorAll('body *')]
        .filter(
          (e) =>
            [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) &&
            parseFloat(getComputedStyle(e).fontSize) < 13 &&
            !e.closest('svg,noscript'),
        )
        .map((e) => e.tagName + e.className),
    );
    assert.deepEqual(tiny, [], 'text under 13 px');

    await p.tap('nav a[href="#workshop"]');
    await p.waitForTimeout(1500);
    await p.fill('#q', 'p 0301');
    await p.waitForTimeout(1200);
    assert.equal(await p.textContent('#shop [role=status]'), '1 code found');
    assert.equal(await effectsOn(p), 0, 'effects of another chapter are still on');
    await p.tap('#shopBody .list button');
    await p.waitForTimeout(1800);
    assert.equal(await p.textContent('.card h3'), 'Fault code P0301');
    const heading = await p.evaluate(() => document.querySelector('.card h3').getBoundingClientRect().top);
    const stage = await p.evaluate(() => document.querySelector('#stage').getBoundingClientRect().bottom);
    assert(heading > stage && heading < 700, `the card heading is out of sight at ${heading}`);
    assert.deepEqual(await p.locator('#labels .tag').allTextContents(), [
      'Ignition coils',
      'Spark plugs',
      'Fuel injectors',
    ]);

    await p.tap('.card .links button >> nth=0');
    await p.waitForTimeout(1500);
    assert.equal(await p.textContent('.card h3'), 'Ignition coils');
    assert.equal(await p.textContent('.card .back'), 'Back to P0301');
    await p.tap('.card .back');
    await p.waitForTimeout(300);
    assert.equal(await p.textContent('.card h3'), 'Fault code P0301');
    await p.tap('.card .back');
    await p.waitForTimeout(300);
    assert(await p.isVisible('#shopBody .list'));

    for (const id of ['view-below', 'view-hood', 'view-xray']) {
      const y = await p.evaluate(() => scrollY);
      const box = await p.locator('#' + id).boundingBox();
      await p.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2); // p.tap() can scroll by itself
      await p.waitForTimeout(900);
      assert.equal(await p.getAttribute('#' + id, 'aria-pressed'), 'true');
      assert.equal(await p.evaluate(() => scrollY), y, `#${id} makes the page jump`);
    }
    const [views, zoom] = [await p.locator('#views').boundingBox(), await p.locator('#zin').boundingBox()];
    assert(views.x + views.width <= zoom.x, 'the view buttons cover the zoom button');
    return p;
  },

  // a computer: mouse, keyboard, and every single card
  async desk() {
    const p = await visit();
    await p.click('nav a[href="#workshop"]');
    assert(await atRest(p), 'the picture never comes to rest');
    assert.equal(await effectsOn(p), 0, 'effects of another chapter are still on');
    const at = await p.evaluate(async () => {
      const { hitTest } = await import('/js/stage.js');
      for (let y = 250; y < 620; y += 14)
        for (let x = 640; x < 1240; x += 14) if (hitTest(x, y)?.part === 'battery_12v') return [x, y];
    });
    assert(at, 'the battery is nowhere to be seen');
    await p.mouse.move(...at);
    await p.waitForTimeout(250);
    assert.equal(await p.textContent('#hover'), '12-volt battery');
    await p.mouse.click(...at);
    await p.waitForTimeout(1200);
    assert.equal(await p.textContent('.card h3'), '12-volt battery');

    // a control that is in view but not in the active chapter brings up its own scene, and it is cleaned up after
    await p.evaluate(() => {
      document.documentElement.style.scrollBehavior = 'auto';
      document.getElementById('choose').scrollIntoView();
    });
    await p.waitForTimeout(400);
    await p.evaluate(() => document.getElementById('flood').focus({ preventScroll: true }));
    await p.keyboard.press('End');
    await p.waitForTimeout(300);
    assert.equal(await p.getAttribute('nav a[href="#philippines"]', 'aria-current'), 'true');
    assert.equal(await effectsOn(p), 2, 'water and its marker');
    await p.evaluate(() => document.getElementById('workshop').scrollIntoView());
    await p.waitForTimeout(1200);
    assert.equal(await effectsOn(p), 0, 'the water is still there');

    await p.focus('#t-parts');
    await p.keyboard.press('ArrowRight');
    assert.equal(await p.evaluate(() => document.activeElement.id), 't-symptoms');
    assert.equal(await p.getAttribute('#t-symptoms', 'aria-selected'), 'true');
    await p.focus('#shopBody .list button');
    await p.keyboard.press('Enter');
    await p.waitForTimeout(500);
    assert.equal(await p.evaluate(() => document.activeElement.tagName), 'H3', 'focus moves to the opened card');
    const turn = () => p.evaluate(async () => (await import('/js/stage.js')).cam.drag.az);
    await p.focus('#gl');
    const before = await turn();
    await p.keyboard.press('ArrowRight');
    assert.notEqual(await turn(), before, 'arrow keys turn the car');

    const wrong = await p.evaluate(async () => {
      const [shop, stage, D, { CODES }] = await Promise.all(
        ['shop', 'stage', 'data', 'codes'].map((f) => import(`/js/${f}.js`)),
      );
      const cards = [
        ...Object.keys(D.PARTS).map((id) => ['parts:' + id, [id]]),
        ...D.SYMPTOMS.map((s, i) => ['symptoms:' + i, s[4]]),
        ...CODES.flatMap((group) => Object.keys(group.c).map((code) => ['codes:' + code, group.p])),
        ...D.LIGHTS.map((l, i) => ['lights:' + i, l[6]]),
        ...D.HOWTO.map((h, i) => ['howto:' + i, h[3].filter(([, part]) => part)]),
        ...D.KNOWN.map((k, i) => ['known:' + i, k[3]]),
      ];
      const lit = () => {
        let found = false;
        for (const n of Object.values(stage.part))
          if (n.visible) n.traverse((o) => (found ||= o.isMesh && o.material === stage.hot));
        return found;
      };
      const wrong = [];
      for (const [key, parts] of cards) {
        shop.open(key);
        if (/undefined|NaN|\[object/.test(document.querySelector('.card').textContent))
          wrong.push(key + ': gap in text');
        if (parts.length && !lit()) wrong.push(key + ': names parts but nothing lights up');
      }
      return wrong;
    });
    assert.deepEqual(wrong, []);
    return p;
  },

  // reduced motion: nothing moves by itself, and a still picture costs no frames
  async calm() {
    const p = await visit({ reducedMotion: 'reduce' });
    const moving = [];
    for (const chapter of await p.locator('nav a').evaluateAll((links) => links.map((a) => a.hash))) {
      await p.click(`nav a[href="${chapter}"]`);
      await p.waitForTimeout(1500);
      if (!(await atRest(p))) moving.push(chapter);
    }
    assert.deepEqual(moving, []);
    // what someone starts on purpose still runs, and comes to rest again
    await p.click('nav a[href="#hybrid"]');
    await p.focus('#hold');
    await p.keyboard.down('Space');
    await p.waitForFunction(() => +document.getElementById('hSpeed').textContent > 5);
    await p.keyboard.up('Space');
    await p.waitForFunction(() => +document.getElementById('hSpeed').textContent === 0);
    assert(await atRest(p), 'the picture never comes to rest');
    return p;
  },

  // the model does not load: the workshop, prices and number coding still work
  async nomodel() {
    const p = await visit({ missing: 'model' });
    await p.waitForFunction(() => document.getElementById('loadText').textContent.includes('could not'));
    await p.click('nav a[href="#workshop"]');
    await p.waitForTimeout(900);
    await p.fill('#q', 'P0301');
    await p.click('#shopBody .list button');
    assert.equal(await p.textContent('.card h3'), 'Fault code P0301');
    await p.fill('#q', 'P0420');
    assert.equal(await p.textContent('#shopBody .list b'), 'P0421', 'an unknown code shows its closest neighbours');
    await p.click('nav a[href="#philippines"]');
    await p.waitForTimeout(700);
    for (const [digits, day] of ['12 Monday', '34 Tuesday', '56 Wednesday', '78 Thursday', '90 Friday'].map((s) =>
      s.split(' '),
    ))
      for (const digit of digits) {
        await p.selectOption('#digit', digit);
        assert((await p.textContent('#coding')).includes(day), `a plate ending in ${digit} is coded on ${day}`);
      }
    const extra = { soul: 22400, machine: 16800, white: 0, polymetal: 0, blue: 0, black: 0, quartz: 0 };
    for (const [version, base] of Object.entries({ sport: 1510000, hev: 1890000 }))
      for (const paint in extra) {
        await p.evaluate(
          (ids) => ids.forEach((id) => document.getElementById(id).click()),
          ['v-' + version, 'p-' + paint],
        );
        assert.equal(await p.textContent('#price'), '₱' + (base + extra[paint]).toLocaleString('en-PH'));
      }
    p.errors = p.errors.filter((e) => !e.includes('404'));
    return p;
  },

  // the CDN is unreachable: the page says so instead of loading forever
  async nolibrary() {
    const p = await visit({ missing: 'library' });
    await p.waitForFunction(() => document.getElementById('loadText').textContent.includes('library could not load'));
    p.errors = [];
    return p;
  },

  // claude.ai reloads the page for a new version and hands the typed values back
  async restore() {
    const typed = [
      ['flood', '8', '26'],
      ['engDeg', '0', '300'],
      ['p-white', false, true],
      ['v-hev', false, true],
      ['digit', '', '7'],
      ['q', '', 'P0421'],
    ];
    const p = await visit({
      before: `window.claude = { hot: { snapshot() {}, ready(cb) { cb({ n: 0, _: ${JSON.stringify(typed)} }); } } };`,
    });
    await p.waitForTimeout(1200);
    assert.equal(await p.textContent('#price'), '₱1,890,000');
    assert.equal(await p.textContent('#floodT'), 'Not passable to any vehicle');
    assert((await p.textContent('#coding')).includes('Thursday'));
    assert.equal(await p.textContent('#shop [role=status]'), '1 code found');
    assert.equal(await p.evaluate(() => document.querySelector('nav [aria-current]').hash), '#top', 'the scene stays');
    assert.equal(await effectsOn(p), 0);
    return p;
  },

  // text stands out enough from its background in all seven paint colours (WCAG AA)
  async contrast() {
    const p = await visit();
    const weak = await p.evaluate(async () => {
      const { open } = await import('/js/shop.js');
      const pen = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
      const rgba = (css) => {
        pen.clearRect(0, 0, 1, 1);
        pen.fillStyle = css;
        pen.fillRect(0, 0, 1, 1);
        const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data;
        return [r, g, b, a / 255];
      };
      const over = (top, under) => under.map((v, i) => top[i] * top[3] + v * (1 - top[3]));
      const light = (rgb) => {
        const [r, g, b] = rgb.map((v) => (v / 255 <= 0.03928 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
      };
      const ratio = (a, b) => (Math.max(light(a), light(b)) + 0.05) / (Math.min(light(a), light(b)) + 0.05);
      const measure = (e, pseudo) => {
        const style = getComputedStyle(e, pseudo);
        const above = [];
        for (let a = e; a; a = a.parentElement) above.unshift(getComputedStyle(a));
        const under = above.reduce((bg, s) => over(rgba(s.backgroundColor), bg), [255, 255, 255]);
        const text = rgba(style.color);
        text[3] *= above.reduce((o, s) => o * s.opacity, pseudo ? +style.opacity : 1);
        return ratio(over(text, under), under) / (parseFloat(style.fontSize) >= 24 ? 3 : 4.5);
      };
      const still = document.createElement('style');
      still.textContent = '*{transition:none!important}';
      document.head.append(still);
      const weak = [];
      for (const paint of document.querySelectorAll('#paints input')) {
        paint.click();
        for (const card of [null, 'codes:P0301', 'howto:0', 'symptoms:0']) {
          if (card) open(card);
          await new Promise((r) => setTimeout(r, 60));
          for (const e of document.querySelectorAll('body *'))
            if (
              [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) &&
              e.getClientRects().length &&
              !e.closest('#gl,script,style') &&
              measure(e) < 1
            )
              weak.push(`${paint.id}: "${e.textContent.trim().slice(0, 30)}"`);
          if (measure(document.getElementById('q'), '::placeholder') < 1) weak.push(paint.id + ': search placeholder');
        }
      }
      return [...new Set(weak)];
    });
    assert.deepEqual(weak, []);
    return p;
  },
};

const queue = process.argv[2] ? [process.argv[2]] : Object.keys(checks);
let failed = 0;
async function work() {
  for (let name; (name = queue.shift());)
    try {
      assert(checks[name], `there is no check "${name}"`);
      const p = await checks[name]();
      assert.deepEqual(p.errors, [], 'errors in the browser console');
      await p.context().close();
      console.log('ok     ', name);
    } catch (e) {
      failed = 1;
      console.log('FAILED ', name, '\n' + e.stack);
    }
}
await Promise.all([work(), work()]); // two at a time: more of them slow each other down
await browser.close();
process.exit(failed);
