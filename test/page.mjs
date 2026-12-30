// Drives the real page in Chromium the way people use it. Usage: node test/page.mjs [name of one check below]
import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { chromium } from 'playwright';
import { FUSES } from '../js/data.js';

const root = path.resolve(import.meta.dirname, '..');
const TYPE = {
  '.js': 'text/javascript',
  '.html': 'text/html',
  '.css': 'text/css',
  '.webp': 'image/webp',
  '.txt': 'text/plain',
};

// The page as a visitor gets it.
async function visit(browser, { missing, before, ...options } = {}) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...options });
  const p = await context.newPage();
  // the car in a quarter of the pixels, because a machine without a graphics card draws it slowly
  await p.addInitScript("Object.defineProperty(window, 'devicePixelRatio', { value: 0.5 })");
  if (before) await p.addInitScript(before);
  if (missing === 'webgl')
    await p.addInitScript(() => {
      const get = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
        return type.startsWith('webgl') ? null : get.call(this, type, ...rest);
      };
    });
  // what the browser and the page say about the thing that this visit leaves out
  const expected = {
    model: /^Failed to load resource.*\/car\.txt$|^Error: model 404/,
    webgl: /^THREE.*Error creating WebGL context|^Error: no WebGL/,
    library: /^Failed to load resource.*\/three\.module\.js$/,
  }[missing];
  p.errors = [];
  const note = (text) => expected?.test(text) || p.errors.push(text);
  p.on('pageerror', (e) => note(e.stack));
  // the fonts come from the network, and the page does without them when it is offline
  p.on('console', (m) => {
    const { url } = m.location();
    if (m.type() === 'error' && !url.includes('//fonts.')) note(`${m.text()} ${url}`);
  });
  await p.route('**/*', (route) => {
    const { host, pathname } = new URL(route.request().url());
    if (host !== 'page.test') return route.continue();
    const file = path.join(root, pathname);
    const gone = { model: '/car.txt', library: '/three/' }[missing];
    if (!fs.existsSync(file) || (gone && pathname.startsWith(gone))) return route.fulfill({ status: 404, body: '' });
    route.fulfill({
      body: fs.readFileSync(file),
      contentType: TYPE[path.extname(file)] || 'application/octet-stream',
    });
  });
  await p.goto('http://page.test/index.html');
  if (!missing)
    await p.waitForFunction('window.ready === 1', null, { timeout: 60000 }).catch((e) => {
      throw Error([...p.errors, e.message].join('\n')); // the page's own error says more than "timeout"
    });
  return p;
}
// waits until the page has stopped scrolling: at the same place for 5 screen refreshes and a quarter of a second
const still = (p) =>
  p.evaluate(async () => {
    for (let n = 0, y, since; n < 5 || performance.now() < since + 250; y = scrollY) {
      await new Promise(requestAnimationFrame);
      n = scrollY === y ? n + 1 : 0;
      if (!n) since = performance.now();
    }
  });
const arrived = async (p, chapter) => {
  await p.waitForSelector(`nav a[href="#${chapter}"][aria-current]`);
  await still(p);
  assert.equal(await p.getAttribute('nav a[aria-current]', 'href'), '#' + chapter, 'the page only passed by');
};
// goes to a chapter by the menu; p.click() would scroll the page before it clicks
const go = async (p, chapter) => {
  await p.dispatchEvent(`nav a[href="#${chapter}"]`, 'click');
  await arrived(p, chapter);
};
const opened = (p, title) => p.waitForSelector(`.card h3:text-is("${title}")`);
const closed = (p) => p.waitForSelector('.card', { state: 'detached' });
// true once 30 screen refreshes bring no new picture, false if there still are some after 20 seconds or after `most`
const atRest = (p, most = Infinity) =>
  p.evaluate(async (most) => {
    const stage = await import('/js/stage.js');
    const [first, end] = [stage.frames, performance.now() + 20000];
    for (let still = 0, last = -1; performance.now() < end && stage.frames - first <= most; last = stage.frames) {
      await new Promise(requestAnimationFrame);
      still = stage.frames === last ? still + 1 : 0;
      if (still === 30) return true;
    }
    return false;
  }, most);
// the chapters, except one, in which the picture does not come to rest
const restless = async (p, { except, most } = {}) => {
  const moving = [];
  for (const chapter of await p.locator('.flow section').evaluateAll((all) => all.map((e) => e.id))) {
    if (chapter === except) continue;
    await go(p, chapter);
    if (!(await atRest(p, most))) moving.push(chapter);
  }
  return moving;
};
// the picture of the car, as bytes
const picture = async (p) => {
  assert(await atRest(p), 'the picture never comes to rest');
  return p.locator('#stage').screenshot();
};
const effectsOn = (p) =>
  p.evaluate(async () => (await import('/js/stage.js')).fxG.children.filter((c) => c.visible).length);

// the 3D car is not there: prices, flood advice, number coding, the chapters and the workshop still work
async function withoutCar(browser, missing) {
  const p = await visit(browser, { missing });
  await p.waitForFunction(() => document.getElementById('loadText').textContent.includes('could not'));
  await go(p, 'workshop');
  // how urgent it is, in words
  for (const [title, urgency] of Object.entries({
    'Will not start: clicks or silence': 'It will not drive until this is fixed',
    'Engine oil pressure': 'Stop now',
    'Check engine, steady': 'Drive gently and fix it soon',
    'i-stop, amber': 'Fix it when convenient',
    'Engine cold': 'Nothing is broken',
  })) {
    await p.fill('#q', title);
    await p.click('#shopBody .list button');
    await opened(p, title);
    assert.equal(await p.textContent('.card .urgent'), urgency, title);
  }
  // what people type, and the entry that has to come first
  for (const [words, title] of Object.entries({
    'code:PO3O1': 'P0301', // the letter O for a zero
    P0420: 'P0421', // an unknown code: its closest neighbor
    'cab fan': 'Blower fan', // no code, although every letter could be part of one
    flooded: 'Drove through a flood', // by water, not by fuel: whoever starts a wet engine wrecks it
    "engine won't start": 'Will not start: clicks or silence',
    'belt slipping': 'Squeal or rattle at the belts',
    'the engine light is on': 'Check engine, steady', // words that name no fault do not count
    'what is i-stop?': 'i-stop does not work', // nor does the question mark
    'horn not working': 'Horns', // a rare word counts more than a common one
    lean: 'Misfire or lean codes', // not "clean": words are compared from their start
    '0301': 'P0301', // unless no word starts that way
    'battery light': 'Charging system',
    'flat tyres': 'Change a flat tire',
    stalling: 'Engine stops while driving',
    'brakes squeaking': 'Brakes squeal',
    'handbrake motors': 'Electric parking brake motors',
  })) {
    await p.fill('#q', words);
    assert.equal(await p.textContent('#shopBody .list b'), title, `the first answer to "${words}"`);
  }
  await p.fill('#q', 'P9999');
  assert((await p.textContent('#shopBody')).includes('P9999 is not in the list'));

  // what only moves the car is not offered, because it would do nothing
  const dead = () =>
    p
      .locator('#engPlay, #engRpm, #hold, #tools, .tap, .steps button, .mini')
      .evaluateAll((all) => all.filter((e) => e.checkVisibility()).map((e) => e.id || e.textContent));
  await p.click('#t-howto');
  await p.click('#shopBody .list button');
  assert.deepEqual(await dead(), []);
  await p.click('#t-specs');
  assert.deepEqual(await dead(), []);

  for (const [chapter, slider] of Object.entries({ bodies: 'seam', engine: 'engDeg', cornering: 'bend' })) {
    await p.click(`nav a[href="#${chapter}"]`);
    await p.fill('#' + slider, '80');
  }
  await p.click('#a-3');
  assert.equal(await p.textContent('#adasT'), 'Blind Spot Monitoring');
  await p.click('#c-2');
  assert.equal(await p.textContent('#cabT'), 'Seven airbags');

  assert.equal(await p.textContent('#floodT'), 'Better wait', 'advice before anyone moves the slider');
  for (const [inch, advice] of Object.entries({
    0: 'Dry road',
    1: 'Go slowly',
    5: 'Go slowly',
    6: 'Better wait',
    12: 'Better wait',
    13: 'Do not drive in',
    40: 'Do not drive in',
  })) {
    await p.fill('#flood', inch);
    assert.equal(await p.textContent('#floodT'), advice, `at ${inch} inches`);
  }
  for (const [digits, day] of ['12 Monday', '34 Tuesday', '56 Wednesday', '78 Thursday', '90 Friday'].map((s) =>
    s.split(' '),
  ))
    for (const digit of digits) {
      await p.selectOption('#digit', digit);
      assert((await p.textContent('#coding')).includes(day), `a plate ending in ${digit} is coded on ${day}`);
    }

  const base = { sport: 1510000, hev: 1890000 };
  const extra = { soul: 22400, machine: 16800, white: 0, polymetal: 0, blue: 0, black: 0, quartz: 0 };
  const peso = (n) => '₱' + n.toLocaleString('en-PH');
  for (const version in base)
    for (const paint in extra) {
      await p.evaluate(
        (ids) => ids.forEach((id) => document.getElementById(id).click()),
        ['v-' + version, 'p-' + paint],
      );
      assert.equal(await p.textContent('#price'), peso(base[version] + extra[paint]));
    }
  assert((await p.textContent('#coding')).includes('can go out'), 'the coding day follows a change to the HEV');
  assert((await p.textContent('#choose h2')).includes(peso(base.hev - base.sport)), 'the heading names the difference');
  return p;
}

const checks = {
  // a phone: nothing sticks out, buttons and text are big enough, and a fault code leads to its parts and back
  async phone(browser) {
    const p = await visit(browser, { viewport: { width: 360, height: 740 }, hasTouch: true, isMobile: true });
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

    // the answer starts below the window, so it has to come up when someone asks for it
    const inView = (what) =>
      p.evaluate((what) => {
        const { top } = document.querySelector(what).getBoundingClientRect();
        return top >= document.getElementById('stage').getBoundingClientRect().bottom && top < innerHeight - 40;
      }, what);
    // the last link counts, also when the page still glides to another chapter
    await p.dispatchEvent('nav a[href="#workshop"]', 'click');
    await p.waitForFunction(() => scrollY > 500);
    await go(p, 'safety');
    await p.tap('#a-0');
    await still(p);
    assert(await inView('#adasT'), 'the text about the safety feature is out of sight');
    await go(p, 'workshop');
    await p.tap('#t-lights');
    await still(p);
    assert(await inView('#shopBody .list b'), 'the warning lights are out of sight');
    await go(p, 'workshop');
    await p.fill('#q', 'p 0301');
    await still(p);
    assert(await inView('#shopBody .list b'), 'the code found is out of sight');
    assert.equal(await p.textContent('#shop [role=status]'), '1 code found');
    assert.equal(await effectsOn(p), 0, 'effects of another chapter are still on');
    await p.tap('#shopBody .list button');
    await opened(p, 'Fault code P0301');
    await still(p);
    assert(await inView('.card h3'), 'the card is out of sight');
    // names would cover the car on a screen this small: it carries the numbers of the lines on the card
    assert.deepEqual(await p.locator('.card .nr:visible').allTextContents(), ['1', '2', '3']);
    assert.deepEqual(
      await p.locator('#labels .tag').evaluateAll((l) => l.map((e) => [e.textContent, e.getAttribute('aria-label')])),
      [
        ['1', '1 Ignition coils'],
        ['2', '2 Spark plugs'],
        ['3', '3 Fuel injectors'],
      ],
    );

    // back from another chapter, or from another card, means back to the line that led there
    const place = () => p.evaluate(() => Math.round(scrollY));
    const link = p.locator('.card .links button:text("Ignition coils")');
    await link.scrollIntoViewIfNeeded();
    await still(p);
    const line = await place();
    for (const look of [() => arrived(p, 'engine'), () => p.waitForTimeout(300)]) {
      await p.dispatchEvent('nav a[href="#engine"]', 'click');
      await look(); // the second time only until the page is on its way
      await p.goBack();
      await arrived(p, 'workshop');
      assert.equal(await place(), line);
    }
    await link.tap();
    await opened(p, 'Ignition coils');
    assert.equal(await p.textContent('.card .back'), 'Back to P0301');
    await p.tap('.card .back');
    await opened(p, 'Fault code P0301');
    await still(p);
    assert.equal(await place(), line);
    await p.tap('.card .back');
    await closed(p);
    assert(await p.isVisible('#shopBody .list'));

    // the way back from a card far down the list ends where it began, by its own button and by the one of the browser
    await p.tap('#t-parts');
    const row = p.locator('#shopBody .list button >> nth=60');
    for (const back of [() => p.goBack(), () => p.tap('.card .back')]) {
      await row.scrollIntoViewIfNeeded();
      await still(p);
      const before = await place();
      await row.tap();
      await p.waitForSelector('.card');
      await still(p);
      assert((await place()) < before, 'the opened card is in view');
      await back();
      await closed(p);
      await still(p);
      assert.equal(await place(), before);
    }

    for (const id of ['view-below', 'view-hood', 'view-xray']) {
      const y = await place();
      const box = await p.locator('#' + id).boundingBox();
      await p.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2); // p.tap() can scroll by itself
      await p.waitForSelector(`#${id}[aria-pressed=true]`);
      await still(p);
      assert.equal(await place(), y, `#${id} makes the page jump`);
    }
    const [views, zoom] = [await p.locator('#views').boundingBox(), await p.locator('#zin').boundingBox()];
    assert(views.x + views.width <= zoom.x, 'the view buttons cover the zoom button');
    await p.tap('#t-service');
    assert.equal(
      await p.locator('#shopBody .nr:visible').count(),
      0,
      'one name has room on the car, so nothing is numbered',
    );

    // what moves by itself stops within seconds (WCAG 2.2.2), except for the engine, which has a button for it
    const scrolling = (how) => p.evaluate((how) => (document.documentElement.style.scrollBehavior = how), how);
    await scrolling('auto'); // saves half a minute
    assert.deepEqual(await restless(p, { except: 'engine' }), []);
    await scrolling('');

    // the smallest phone, on the cards with the most suspects: no label covers another one or a button
    await p.setViewportSize({ width: 320, height: 568 });
    const full = await p.evaluate(async () => {
      const { SYMPTOMS } = await import('/js/data.js');
      return SYMPTOMS.flatMap(([title, , , , parts], i) => (parts.length > 5 ? [[title, 'symptoms:' + i]] : []));
    });
    assert(full.length > 1);
    for (const [title, key] of full) {
      await p.evaluate(async (key) => (await import('/js/shop.js')).open(key), key);
      assert(await atRest(p), 'the picture never comes to rest');
      const covered = await p.evaluate(() => {
        const all = [...document.querySelectorAll('#labels .tag:not([hidden]), #views, #tools')];
        const over = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
        const box = (e) => e.getBoundingClientRect();
        return all.flatMap((a, i) =>
          all.slice(i + 1).flatMap((b) => (over(box(a), box(b)) ? [a.textContent + ' / ' + b.textContent] : [])),
        );
      });
      assert.deepEqual(covered, [], title);
    }
    // the car does not cover the field that a keyboard leads to
    await go(p, 'workshop');
    await p.focus('#tabs [tabindex="0"]');
    await p.keyboard.press('Tab');
    await still(p);
    assert(await inView('#q:focus'), 'the search field has the focus and is out of sight');
    // the wider text spacing some people need to read (WCAG 1.4.12)
    await p.addStyleTag({
      content:
        'body * { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important }',
    });
    assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), 320, 'wide text sticks out');
    return p;
  },

  // a computer: mouse, keyboard, and every single card
  async desk(browser) {
    const p = await visit(browser);
    const [menu, room] = await p.evaluate(() =>
      ['scrollWidth', 'clientWidth'].map((k) => document.querySelector('nav')[k]),
    );
    assert(menu <= room, `the menu is ${menu} px wide and has ${room} px`);
    await go(p, 'workshop');
    assert(await atRest(p), 'the picture never comes to rest');
    assert.equal(await effectsOn(p), 0, 'effects of another chapter are still on');
    const at = await p.evaluate(async () => {
      const { hitTest } = await import('/js/stage.js');
      for (let y = 250; y < 620; y += 14)
        for (let x = 640; x < 1240; x += 14) if (hitTest(x, y)?.part === 'battery_12v') return [x, y];
    });
    assert(at, 'the battery is nowhere to be seen');
    await p.mouse.move(...at);
    await p.waitForSelector('#hover :text-is("12-volt battery")');
    await p.mouse.click(...at);
    await opened(p, '12-volt battery');

    // a control that is in view but not in the active chapter brings up its own scene, and it is cleaned up after
    await p.evaluate(() => {
      document.documentElement.style.scrollBehavior = 'auto';
      document.getElementById('choose').scrollIntoView();
    });
    await arrived(p, 'choose');
    await p.evaluate(() => document.getElementById('flood').focus({ preventScroll: true }));
    await p.keyboard.press('End');
    await arrived(p, 'philippines');
    assert.equal(await effectsOn(p), 2, 'water and its marker');
    await p.evaluate(() => document.getElementById('workshop').scrollIntoView());
    await arrived(p, 'workshop');
    assert.equal(await effectsOn(p), 0, 'the water is still there');

    await p.focus('#t-parts');
    await p.keyboard.press('ArrowRight');
    assert.equal(await p.evaluate(() => document.activeElement.id), 't-symptoms');
    assert.equal(await p.getAttribute('#t-symptoms', 'aria-selected'), 'true');
    await p.focus('#shopBody .list button');
    await p.keyboard.press('Enter');
    await p.waitForSelector('.card h3:focus'); // the focus moves to the opened card

    // the keyboard way from a chapter to the car, its view buttons and back, without a jump of the page,
    // which can only happen in a window so narrow that the car stands above the text
    await p.setViewportSize({ width: 1000, height: 760 });
    const focused = () => p.evaluate(() => [document.activeElement.id || document.activeElement.className, scrollY]);
    const turn = () => p.evaluate(async () => (await import('/js/stage.js')).cam.drag.az);
    await p.focus('#workshop .skip');
    const [, y] = await focused();
    await p.keyboard.press('Enter');
    assert.deepEqual(await focused(), ['gl', y]);
    const before = await turn();
    await p.keyboard.press('ArrowRight');
    assert.notEqual(await turn(), before, 'arrow keys turn the car');
    const stops = [];
    for (let i = 0; i < 12 && !stops.includes('skip'); i++) {
      await p.keyboard.press('Tab');
      stops.push((await focused())[0]);
    }
    assert(stops.includes('view-below'), 'the view buttons are out of reach: ' + stops);
    assert.deepEqual(await focused(), ['skip', y], 'the last Tab leads back to the chapter');
    await p.setViewportSize({ width: 1280, height: 800 });

    // back to the list means back to the same row, by the button on the card and by the one of the browser
    await p.click('#t-parts');
    const row = p.locator('#shopBody .list button >> nth=70');
    await row.scrollIntoViewIfNeeded();
    const top = await p.evaluate(() => document.querySelector('#shopBody .list').scrollTop);
    const name = await row.locator('b').textContent();
    const inList = async () => {
      await p.waitForSelector(`#shopBody .list button:focus :text-is("${name}")`);
      assert.equal(await p.evaluate(() => document.querySelector('#shopBody .list').scrollTop), top);
    };
    for (const back of [() => p.goBack(), () => p.click('.card .back')]) {
      await row.click();
      await opened(p, name);
      await back();
      await inList();
    }
    // also when the card stayed open while someone looked at another chapter
    await row.click();
    await go(p, 'engine');
    await go(p, 'workshop');
    await p.click('.card .back');
    await inList();

    // a part of the other version can be looked at without changing what the visitor chose
    await p.selectOption('#sys', 'hev');
    const isg = () => p.evaluate(async () => (await import('/js/stage.js')).part.isg.visible);
    assert(await isg(), 'the hybrid parts are missing');
    await p.fill('#q', '24-volt battery');
    assert(!(await isg()), 'the car still follows a filter that is no longer on the page');
    await p.click('#shopBody .list button');
    assert((await p.textContent('.card')).includes('Only the HEV has this part.'));
    assert(await p.isChecked('#v-sport'));
    assert.equal(await p.textContent('#price'), '₱1,532,400');

    // everything else that can be pressed: a control that throws fails the check through p.errors
    await p.evaluate(() => document.getElementById('workshop').scrollIntoView());
    const height = await p.evaluate(() => scrollY);
    for (const id of ['t-codes', 't-lights', 't-howto', 't-specs', 't-known', 'view-below', 'view-hood', 't-service'])
      await p.click('#' + id);
    assert.equal(await p.evaluate(() => scrollY), height, 'the list is in view, so the page has no reason to move');
    const due = () => p.textContent('#shopBody .flat >> nth=0');
    assert(!(await due()).includes('Spark plugs'), 'not due at 10,000 km');
    await p.fill('#km', '120');
    assert((await due()).includes('Spark plugs'), 'replaced at 120,000 km');
    assert.equal(await p.locator('#shopBody .nr:visible').count(), 0, 'the car carries names, so nothing is numbered');
    await p.click('#t-specs');
    const fuses = FUSES.reduce((n, [, , list]) => n + list.length, 0);
    assert.equal(await p.locator('#shopBody .specs tr:has(td + td)').count(), fuses, 'every fuse has its row');
    for (const button of await p.locator('#adas button, #cab button').all()) await button.click();
    await p.click('label:has(#b-fb)');
    assert((await p.textContent('#priceNote')).includes('fastback'));

    const [stated, drawn] = await p.evaluate(async () => {
      const [THREE, { node }] = await Promise.all([import('three'), import('/js/stage.js')]);
      return [
        [...document.querySelectorAll('#sizes tr:nth-child(2) td')].map((td) => +td.textContent.replace(/\D/g, '')),
        ['sd', 'fb'].map((n) => new THREE.Box3().setFromObject(node[n]).getSize(new THREE.Vector3()).x * 1000),
      ];
    });
    stated.forEach((mm, i) =>
      assert(Math.abs(mm - drawn[i]) < 20, `the page says ${mm} mm, the model has ${drawn[i]}`),
    );

    await p.evaluate(() => document.getElementById('workshop').scrollIntoView());
    await arrived(p, 'workshop');
    const wrong = await p.evaluate(async () => {
      const [THREE, shop, stage, D, { CODES }] = await Promise.all(
        ['three', '/js/shop.js', '/js/stage.js', '/js/data.js', '/js/codes.js'].map((file) => import(file)),
      );
      const cards = [
        ...Object.keys(D.PARTS).map((id) => ['parts:' + id, [id]]),
        ...D.SYMPTOMS.map((s, i) => ['symptoms:' + i, s[4].map(([part]) => part)]),
        ...CODES.flatMap((group) => Object.keys(group.c).map((code) => ['codes:' + code, group.p])),
        ...D.LIGHTS.map((l, i) => ['lights:' + i, l[6]]),
        ...D.HOWTO.map((h, i) => ['howto:' + i, h[3].map(([, part]) => part).filter(Boolean)]),
        ...D.KNOWN.map((k, i) => ['known:' + i, k[3]]),
      ];
      // of several like parts only the one that the text of the code names
      const single = {
        'codes:P0301': 'coil_1 injector_1 plug_1',
        'codes:P0302': 'coil_2 injector_2 plug_2',
        'codes:P0303': 'coil_3 injector_3 plug_3',
        'codes:P0304': 'coil_4 injector_4 plug_4',
        'codes:P2302': 'coil_1 loom',
        'codes:P2305': 'coil_2 loom',
        'codes:P2308': 'coil_3 loom',
        'codes:P2311': 'coil_4 loom',
        'codes:P0340': 'loom sens_cmp_in',
        'codes:P0365': 'loom sens_cmp_ex',
        'codes:P0715': 'sens_input transaxle',
        'codes:P0720': 'sens_output transaxle',
        'codes:C0030': 'wss_fl',
        'codes:C0033': 'wss_fr',
        'codes:C0036': 'wss_rl',
        'codes:C0039': 'wss_rr',
      };
      const ray = new THREE.Raycaster();
      ray.layers.enableAll();
      // does the end of a pointer, give or take 3 pixels, meet one of these pieces?
      const meets = (line, pieces) => {
        const [x, y, angle] = line.style.transform.match(/-?[\d.]+(e-\d+)?/g).map(Number);
        const end = [
          x + Math.cos(angle) * parseFloat(line.style.width),
          y + Math.sin(angle) * parseFloat(line.style.width),
        ];
        const { clientWidth, clientHeight } = stage.stageEl;
        return [-3, 0, 3].some((dx) =>
          [-3, 0, 3].some((dy) => {
            const spot = [((end[0] + dx) / clientWidth) * 2 - 1, 1 - ((end[1] + dy) / clientHeight) * 2];
            ray.setFromCamera(new THREE.Vector2(...spot), stage.camera);
            return ray.intersectObjects(pieces.map((n) => stage.part[n])).length;
          }),
        );
      };
      const lit = () =>
        Object.keys(stage.part).filter((n) => {
          let on = false;
          if (stage.part[n].visible) stage.part[n].traverse((o) => (on ||= o.isMesh && o.material === stage.hot));
          return on;
        });
      const has = (id, node) =>
        D.PARTS[id][2].split(' ').some((n) => (n.endsWith('*') ? node.startsWith(n.slice(0, -1)) : node === n));
      const only = (id) => /\((Sport|HEV)\)$/.exec(D.PARTS[id][0])?.[1]; // the version that a part's name gives
      const wrong = [];
      for (const version of ['Sport', 'HEV']) {
        document.getElementById('v-' + version.toLowerCase()).click();
        for (const [key, parts] of cards) {
          const before = document.querySelector('.card');
          shop.open(key);
          const card = document.querySelector('.card');
          if (card === before) wrong.push(key + ': does not open');
          if (/undefined|NaN|\[object/.test(card.textContent)) wrong.push(key + ': gap in text');
          const nodes = lit();
          const shown = [...new Set(parts)].filter((id) => nodes.some((n) => has(id, n)));
          const say = (text) => wrong.push(`${key}: ${text} (${version})`);
          if (single[key] && nodes.sort().join(' ') !== single[key]) say('lights up ' + nodes);
          if (document.querySelectorAll('#labels .tag').length !== shown.length)
            say('the labels do not match the parts');
          // The part named first is on show, also when the chosen version lacks it, and the card then says so. Only a
          // card that names parts of both versions, such as alternator and ISG, stays with the chosen one.
          const mixed = new Set(parts.map(only).filter(Boolean)).size === 2;
          if (
            parts.length &&
            (mixed ? !shown.length || shown.some((id) => (only(id) || version) !== version) : shown[0] !== parts[0])
          )
            say('names parts that do not light up');
          const note = /Only the (\w+) has (all these|this) part/.exec(card.textContent)?.[1];
          if (note !== (mixed || !parts.length ? undefined : only(parts[0]))) say('says only the ' + note);
          if (!key.startsWith('symptoms:')) continue;
          stage.cam.cur = null; // no flight to the new view
          for (const { frames } = stage; stage.frames === frames;) await new Promise(requestAnimationFrame);
          const lines = [...document.querySelectorAll('#labels i')];
          shown.forEach((id, i) => {
            const { hidden } = lines[i];
            if (
              hidden ||
              !meets(
                lines[i],
                nodes.filter((n) => has(id, n)),
              )
            )
              say('no pointer ends on ' + id);
          });
        }
      }
      return wrong;
    });
    assert.deepEqual(wrong, []);
    return p;
  },

  // reduced motion: nothing moves by itself, a new chapter takes a few pictures at most
  async calm(browser) {
    const p = await visit(browser, { reducedMotion: 'reduce' });
    assert.deepEqual(await restless(p, { most: 5 }), []);

    // the ends of the split view show one whole car
    for (const [body, end] of Object.entries({ sd: '0', fb: '100' })) {
      await p.click(`label:has(#b-${body})`);
      await p.click('nav a[href="#bodies"]');
      await p.fill('#seam', end);
      const split = await picture(p);
      await p.evaluate(async (b) => (await import('/js/stage.js')).setBody(b), body);
      assert(split.equals(await picture(p)), `the slider at ${end} does not show a whole car`);
    }

    // a browser can take the graphics card away for a while: the car looks the same when it is back
    const whole = await picture(p);
    await p.evaluate(async () => {
      const canvas = document.getElementById('gl');
      const card = canvas.getContext('webgl2').getExtension('WEBGL_lose_context');
      const happens = (type) => new Promise((done) => canvas.addEventListener(type, done, { once: true }));
      const [lost, back] = [happens('webglcontextlost'), happens('webglcontextrestored')];
      card.loseContext();
      await lost;
      await new Promise((done) => setTimeout(done, 100)); // not allowed before the event is over
      card.restoreContext();
      await back;
    });
    assert(whole.equals(await picture(p)), 'the car looks different after the graphics card was away');

    // the keyboard focus can be seen on every kind of control, also on one that is already chosen
    await p.click('nav a[href="#workshop"]');
    await p.keyboard.press('Tab'); // so that the browser marks the focus for the keyboard
    const unseen = [];
    for (const control of [
      'nav a',
      '.skip',
      '#v-sport',
      '#p-soul',
      '#seam',
      '#engPlay',
      '#a-0',
      '#c-0',
      '#digit',
      '#t-parts',
      '#q',
      '#sys',
      '#shopBody .list',
      '#shopBody .list button',
      '#view-xray',
      '#zin',
      '#gl',
      'footer a',
    ]) {
      const box = await p.evaluate((control) => {
        const e = document.querySelector(control);
        document.activeElement.blur();
        e.scrollIntoView({ block: 'center', behavior: 'instant' });
        const { x, y, width, height } = (e.closest('label') || e).getBoundingClientRect();
        return { x: Math.max(0, x - 6), y: Math.max(0, y - 6), width: width + 12, height: height + 12 };
      }, control);
      assert(await atRest(p), 'the picture never comes to rest');
      const before = await p.screenshot({ clip: box });
      await p.evaluate((control) => document.querySelector(control).focus({ preventScroll: true }), control);
      if (before.equals(await p.screenshot({ clip: box }))) unseen.push(control);
    }
    assert.deepEqual(unseen, []);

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

  nomodel: (browser) => withoutCar(browser, 'model'), // the file does not arrive
  nowebgl: (browser) => withoutCar(browser, 'webgl'), // the browser can't draw 3D

  // three.js does not arrive: the page says so instead of loading forever
  async nolibrary(browser) {
    const p = await visit(browser, { missing: 'library' });
    await p.waitForFunction(() => document.getElementById('loadText').textContent.includes('library could not load'));
    return p;
  },

  // claude.ai reloads the page for a new version and hands the typed values back
  async restore(browser) {
    const typed = [
      ['flood', '8', '26'],
      ['engDeg', '60', '300'],
      ['p-white', false, true],
      ['v-hev', false, true],
      ['digit', '', '7'],
      ['q', '', 'P0421'],
    ];
    const p = await visit(browser, {
      before: `window.claude = { hot: { snapshot(f) { window.saved = f; }, ready(cb) { cb({ n: 0, _: ${JSON.stringify(typed)} }); } } };`,
    });
    await p.waitForSelector('#price:text-is("₱1,890,000")');
    assert.equal(await p.textContent('#floodT'), 'Do not drive in');
    assert.match(await p.textContent('#coding'), /Thursday.*can go out/);
    assert.equal(await p.inputValue('#engDeg'), '300');
    assert.equal(await p.textContent('#shop [role=status]'), '1 code found');
    assert.equal(await p.evaluate(() => document.querySelector('nav [aria-current]').hash), '#top', 'the scene stays');
    assert.equal(await effectsOn(p), 0);
    assert.deepEqual(await p.evaluate(() => window.saved()._), typed, 'the next version gets the same values');
    return p;
  },

  // text, the edges of fields and the ring around what has the focus stand out in all seven paint colors (WCAG AA)
  async contrast(browser) {
    const p = await visit(browser);
    await p.keyboard.press('Tab'); // so that the browser marks the focus for the keyboard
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
      const layers = (e) => (e ? [...layers(e.parentElement), getComputedStyle(e)] : []);
      const behind = (e) => layers(e).reduce((bg, s) => over(rgba(s.backgroundColor), bg), [255, 255, 255]);
      const measure = (e, pseudo) => {
        const style = getComputedStyle(e, pseudo);
        const under = behind(e);
        const text = rgba(style.color);
        text[3] *= layers(e).reduce((o, s) => o * s.opacity, pseudo ? +style.opacity : 1);
        return ratio(over(text, under), under) / (parseFloat(style.fontSize) >= 24 ? 3 : 4.5);
      };
      const line = (e, color) => ratio(over(rgba(color), behind(e)), behind(e.parentElement)) / 3;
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
        for (const field of document.querySelectorAll('#q, #sys, #digit'))
          if (line(field, getComputedStyle(field).borderTopColor) < 1) weak.push(`${paint.id}: edge of #${field.id}`);
        for (const what of ['.skip', 'footer a']) {
          const e = document.querySelector(what);
          e.focus({ preventScroll: true });
          const { outlineStyle, outlineColor } = getComputedStyle(e);
          if (outlineStyle === 'none' || line(e, outlineColor) < 1) weak.push(`${paint.id}: focus on ${what}`);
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
  const browser = await chromium.launch();
  for (let name; (name = queue.shift());)
    try {
      assert(checks[name], `there is no check "${name}"`);
      const p = await checks[name](browser);
      assert.deepEqual(p.errors, [], 'errors in the browser console');
      console.log('ok     ', name);
    } catch (e) {
      failed = 1;
      console.log('FAILED ', name, '\n' + e.stack);
    } finally {
      for (const context of browser.contexts()) await context.close(); // a page left open keeps drawing
    }
  await browser.close();
}
await Promise.all([work(), work()]); // two at a time: more of them slow each other down
process.exit(failed);
