// Workshop: a searchable list and one detail card. Whatever is open lights up on the 3D car.
import * as THREE from 'three';
import * as S from './stage.js';
import { part, clamp } from './stage.js';
import { SYSTEMS, WHO, PARTS, SYMPTOMS, LIGHTS, HOWTO, SERVICE, SPECS, FUSES, KNOWN } from './data.js';
import { CODES, COMMON } from './codes.js';

let api; // layers, fade, shade, st, ready, MISSING, cover: handed over by show.js
const $ = (id) => document.getElementById(id);
const h = (tag, props, ...kids) => {
  const e = document.createElement(tag);
  for (const k in props) k.startsWith('on') || k in e ? (e[k] = props[k]) : e.setAttribute(k, props[k]);
  e.append(...kids.flat().filter((k) => k != null));
  return e;
};
const TABS = [
  ['parts', 'Find a part'],
  ['symptoms', 'Symptoms'],
  ['codes', 'Fault codes'],
  ['lights', 'Warning lights'],
  ['howto', 'How to'],
  ['service', 'Service'],
  ['specs', 'Specs and fuses'],
  ['known', 'Known issues'],
];
const URGE = {
  4: 'It will not drive until this is fixed',
  3: 'Stop now',
  2: 'Drive gently and fix it soon',
  1: 'Fix it when convenient',
  0: 'Nothing is broken',
};
const ICON = {
  brake:
    '<circle cx="12" cy="12" r="6"/><path d="M12 8.6v4.2M12 15.2v.2M4.8 6.2a9.6 9.6 0 0 0 0 11.6M19.2 6.2a9.6 9.6 0 0 1 0 11.6"/>',
  abs: '<circle cx="12" cy="12" r="6.6"/><path d="M3.8 6a10.6 10.6 0 0 0 0 12M20.2 6a10.6 10.6 0 0 1 0 12"/><text x="12" y="14.2">ABS</text>',
  park: '<circle cx="12" cy="12" r="6"/><path d="M10.4 15.4V8.8h2.2a1.9 1.9 0 0 1 0 3.8h-2.2M4.8 6.2a9.6 9.6 0 0 0 0 11.6M19.2 6.2a9.6 9.6 0 0 1 0 11.6"/>',
  battery: '<path d="M3 8h18v11H3zM6 8V5.6h3V8M15 8V5.6h3V8M6.4 13.5h4M14 13.5h4M16 11.5v4"/>',
  oil: '<path d="M2 10l4 1.4h9l6-3.4-4.6 8.4H8l-1.6-3.6M9.4 11.4V8.6M7.2 8.6h4.4M21.4 12.4c.9 1.3 1 2.3 0 2.7-1-.4-.9-1.4 0-2.7z"/>',
  temp: '<path d="M10.8 4.5v9a2.6 2.6 0 1 0 2.4 0v-9zM13.2 6.6h3.4M13.2 9.6h3.4M2.6 18c1.5 1.4 3 1.4 4.5 0M16.9 18c1.5 1.4 3 1.4 4.5 0"/>',
  steer:
    '<circle cx="10" cy="12" r="7"/><circle cx="10" cy="12" r="1.9"/><path d="M3.2 11h4.9M11.9 11h4.9M10 14v5M21 6v7.4M21 16.8v.2"/>',
  engine:
    '<path d="M3 10v6M3 13h2.8M5.8 9.6h3L10.4 8H15v2.6h2.4V13h2.4v-2.6h1.4v8h-1.4V16h-2.4v3h-7.6l-2-2H5.8zM10 8V5.6M7.8 5.6h4.6"/>',
  skid: '<path d="M6 10l1.6-4.4h8.8L18 10M5 10h14v4.2H5zM7 14.2v1.6M17 14.2v1.6M8 17.6c-2.2 1 2.2 2.2-.4 3.6M16 17.6c-2.2 1 2.2 2.2-.4 3.6"/>',
  istop: '<path d="M18.6 8a8 8 0 1 0 1.2 5.6M19.2 4.4v4h-4M12 11v5M12 8.2v.2"/>',
  gear: '<circle cx="12" cy="12" r="5.6"/><path d="M12 9.2v3.4M12 14.8v.2M12 3.6v2.8M12 17.6v2.8M3.6 12h2.8M17.6 12h2.8M6 6l2 2M16 16l2 2M18 6l-2 2M8 16l-2 2"/>',
  airbag:
    '<circle cx="16" cy="9.4" r="4"/><circle cx="7.4" cy="5.4" r="1.8"/><path d="M7.6 9.2L6 16h6.4l2.4 4.6M4.6 9.4v7.4"/>',
  tire: '<path d="M7 4C3.4 9 3.4 13 7 17.6h10C20.6 13 20.6 9 17 4M12 7.2v5.2M12 15v.2M8 17.6v2.6M10.7 17.6v2.6M13.3 17.6v2.6M16 17.6v2.6"/>',
  key: '<circle cx="7.4" cy="12" r="3.6"/><path d="M11 12h10v3.6M17.4 12v2.6"/>',
  fuel: '<path d="M5 20V5h9v15M3.6 20h11.8M7 8h5v4H7zM14 10.6h2.4v6a1.6 1.6 0 0 0 3.2 0V9.4l-3-3"/>',
  lamp: '<path d="M12.6 5C6.6 5 4 9 4 12s2.6 7 8.6 7zM15.6 7H21M15.6 10.3H21M15.6 13.7H21M15.6 17H21"/>',
  car: '<path d="M2.6 15l1.6-4.6h6L12 15v3.6H2.6zM15 9.6a5.4 5.4 0 0 1 0 6.6M18 7.4a9.6 9.6 0 0 1 0 11"/>',
};
const icon = (id, c) => {
  const s = h('span', { className: 'lamp ' + c, 'aria-hidden': 'true' });
  s.innerHTML = `<svg viewBox="0 0 24 24">${ICON[id]}</svg>`;
  return s;
};

// ---------- one index for lists, search and cross links ----------
const owner = {},
  nodesOf = {},
  codesOf = {},
  symptomsOf = {},
  jobsOf = {},
  ITEMS = [],
  byKey = {};
const add = (tab, id, title, sub, extra, parts, make, o = {}) => {
  const it = { tab, id, title, sub, find: norm([title, sub, extra].join(' ')), parts, make, ...o };
  ITEMS.push(it);
  byKey[tab + ':' + id] = it;
};
const norm = (s) =>
  s
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[’']/g, '');
// what people type: what this page calls it
const ALSO = {
  tyre: 'tire',
  bonnet: 'hood',
  boot: 'trunk',
  windscreen: 'windshield',
  petrol: 'gasoline',
  gearbox: 'transmission',
  silencer: 'muffler',
  damper: 'shock absorber',
  rotor: 'disc',
  handbrake: 'parking brake',
  indicator: 'turn signal',
  blinker: 'turn signal',
  aircon: 'air-con',
  squeak: 'squeal',
  'a/c': 'air-con',
  catalytic: 'catalyst',
  converter: 'catalyst',
  o2: 'oxygen',
  spanner: 'wrench',
  torch: 'flashlight',
  kerb: 'curb',
  wont: 'will not',
  doesnt: 'does not',
};
// tires, leaking and flooded find tire, leak and flood
const stem = (w) => w.replace(/(?<=.{4})(ing|ed|es|s)$/, '');
const has = (text, w) => text.includes(w) || Object.keys(ALSO).some((k) => w.startsWith(k) && text.includes(ALSO[k]));
for (const q of CODES) for (const c in q.c) for (const p of q.p) (codesOf[p] ||= []).push(c);
SYMPTOMS.forEach((s, i) => s[4].forEach(([p]) => (symptomsOf[p] ||= []).push(i)));
HOWTO.forEach(([, , , steps, , helps], i) =>
  new Set([...steps.map((s) => s[1]).filter(Boolean), ...helps]).forEach((k) => (jobsOf[k] ||= []).push(i)),
);
const chips = (label, list) =>
  list.length
    ? [
        h('h4', {}, label),
        h(
          'div',
          { className: 'links' },
          list.map(([t, key]) => h('button', { type: 'button', onclick: () => open(key) }, t)),
        ),
      ]
    : [];
const para = (label, text) => (text ? [h('h4', {}, label), h('p', {}, text)] : []);
const partChips = (label, l) =>
  chips(
    label,
    l.map((p) => [PARTS[p][0], 'parts:' + p]),
  );
const urge = (u) => h('p', { className: 'note u' + u }, URGE[u]);
const jobs = (...keys) =>
  chips(
    'How to',
    [...new Set(keys.flatMap((k) => jobsOf[k] || []))].map((i) => [HOWTO[i][0], 'howto:' + i]),
  );

for (const [id, [name, sys, , where, does, signs, check, who, fig]] of Object.entries(PARTS))
  add(
    'parts',
    id,
    name,
    where,
    [does, signs, SYSTEMS[sys]].join(' '),
    [id],
    () => [
      h('p', {}, where),
      ...para('What it does', does),
      ...para('Signs of trouble', signs),
      ...para('What to check', check),
      ...para('Figures', fig),
      h('p', { className: 'who' }, WHO[who] + '.'),
      ...jobs(id),
      ...chips(
        'Symptoms that can point here',
        (symptomsOf[id] || []).map((i) => [SYMPTOMS[i][0], 'symptoms:' + i]),
      ),
      ...chips(
        'Fault codes',
        (codesOf[id] || []).slice(0, 18).map((c) => [c, 'codes:' + c]),
      ),
    ],
    { sys },
  );
SYMPTOMS.forEach(([t, k, u, first, sus, note], i) =>
  add(
    'symptoms',
    i,
    t,
    first,
    k,
    sus.map((q) => q[0]),
    () => [
      urge(u),
      ...para('Do this first', first),
      ...jobs(t),
      h('h4', {}, 'Suspects, most likely first'),
      h(
        'ol',
        { className: 'sus' },
        sus.map(([p, why]) =>
          h(
            'li',
            {},
            h('button', { type: 'button', onclick: () => open('parts:' + p) }, PARTS[p][0]),
            h('span', {}, why),
          ),
        ),
      ),
      ...(note ? para('Good to know', note) : []),
    ],
  ),
);
for (const q of CODES)
  for (const c in q.c)
    add(
      'codes',
      c,
      c,
      q.c[c],
      '',
      q.p,
      () => [
        h('p', { className: 'lead' }, q.c[c]),
        urge(q.u),
        ...para('Check first', q.a),
        ...jobs(...Object.keys(q.c)),
        ...partChips('Parts involved', q.p),
        ...chips(
          'Codes in the same group',
          Object.keys(q.c)
            .filter((x) => x !== c)
            .slice(0, 14)
            .map((x) => [x, 'codes:' + x]),
        ),
        h(
          'p',
          { className: 'who' },
          'From the North American manual for this generation. The last two digits a dealer tool shows, such as :00 or -13, give the type of fault.',
        ),
      ],
      { cyl: q.c[c].match(/(?:cylinder|coil) (\d)/)?.[1] },
    );
LIGHTS.forEach(([t, c, ic, u, why, act, p], i) =>
  add(
    'lights',
    i,
    t,
    why,
    c + ' warning light ' + act,
    p,
    () => [
      h('div', { className: 'lampRow' }, icon(ic, c), h('p', {}, why)),
      urge(u),
      ...para('What to do', act),
      ...jobs(t),
      ...partChips('Parts involved', p),
    ],
    { ic, c, u },
  ),
);
HOWTO.forEach(([t, who, need, steps, care], i) =>
  add(
    'howto',
    i,
    t,
    WHO[who],
    need + ' ' + steps.map((s) => s[0]).join(' '),
    [...new Set(steps.map((s) => s[1]).filter(Boolean))],
    () => [
      h('p', { className: 'who' }, WHO[who] + '.'),
      ...para('You need', need),
      h('h4', {}, 'Steps'),
      h(
        'ol',
        { className: 'steps' },
        steps.map(([s, p]) =>
          h(
            'li',
            {},
            s,
            p
              ? h(
                  'button',
                  { type: 'button', 'aria-label': 'Show on the car: ' + PARTS[p][0], onclick: () => focus([p]) },
                  'Show',
                )
              : null,
          ),
        ),
      ),
      h('p', { className: 'note' }, care),
    ],
  ),
);
KNOWN.forEach(([t, src, text, p], i) =>
  add('known', i, t, src, text, p, () => [
    h('p', { className: 'who' }, src + '.'),
    h('p', {}, text),
    ...partChips('Parts involved', p),
    h('p', { className: 'who' }, 'Published for other countries. Ask a Philippine dealer to check by chassis number.'),
  ]),
);
SPECS.forEach(([g, rows]) =>
  rows.forEach(([a, b], i) =>
    add('specs', g + i, a, b, g, [], () => [h('p', { className: 'lead' }, b), h('p', { className: 'who' }, g + '.')]),
  ),
);
FUSES.forEach(([g, p, rows], k) =>
  rows.forEach(([n, a, w]) =>
    add('specs', 'fuse' + k + n, `Fuse ${n}: ${w}`, `${a} A, ${g.toLowerCase()}`, 'fuses', [p], () => [
      h('p', { className: 'lead' }, `${a} amperes`),
      h('p', {}, `${g}. Some circuits exist on certain versions only, so match the label inside the lid.`),
      ...partChips('Where', [p]),
    ]),
  ),
);

// ---------- 3D side ----------
const SIDE = {
  obd_port: [140, -8],
  fusebox_cabin: [140, 0],
  eps: [135, 18],
  srs_unit: [60, 38],
  cabin_filter: [-140, 12],
  blower: [-140, 12],
  evaporator: [-140, 14],
  hvac: [160, 24],
  fuel_pump: [120, 32],
  chain: [-62, 14],
  pcm: [62, 26],
  block: [20, 14],
  battery_24v: [-60, 26],
  transaxle: [60, 12],
  shift: [120, 34],
};
const box = new THREE.Box3(),
  bb = new THREE.Box3(),
  c3 = new THREE.Vector3(),
  s3 = new THREE.Vector3();
let shown = [],
  cyl,
  view = 'xray',
  only = ''; // parts of the open card, its cylinder if it names one, camera preset, system filter
const center = (l) => {
  box.makeEmpty();
  for (const n of l) {
    bb.setFromObject(part[n]);
    box.union(bb);
  }
  box.getCenter(c3);
  box.getSize(s3);
  return [c3.x, -c3.z, c3.y];
};
function aim(l, id) {
  const [x, y, z] = center(l),
    r = s3.length() / 2,
    bay = x > 0.95 && x < 2,
    dx = x - (bay ? 1.5 : 0),
    dy = y - (bay ? -0.05 : 0);
  let az = Math.hypot(dx, dy) < 0.12 ? 30 : (Math.atan2(dy, dx) * 180) / Math.PI,
    el = bay ? clamp((z - 0.52) * 120 + 16, -26, 44) : z < 0.37 && r < 1.2 ? -20 : 24;
  if (r > 1.2) {
    az = 42;
    el = z < 0.3 ? -24 : 22;
  }
  if (SIDE[id]) [az, el] = SIDE[id];
  return { az, el, t: [x, y, z], w: clamp(r * 4, 1.15, 4.9), h: clamp(r * 3, 0.8, 2.3), lim: [-70, 88] };
}
// where a label points: the middle of the part, or if nothing is there, its piece nearest to the camera
function anchor(l, v) {
  const mid = center(l);
  if (l.some((n) => bb.setFromObject(part[n]).containsPoint(c3))) return mid;
  const a = (v.az * Math.PI) / 180,
    near = ([x, y]) => x * Math.cos(a) + y * Math.sin(a);
  return l.map((n) => center([n])).reduce((p, q) => (near(q) > near(p) ? q : p));
}
const noneOn = (trim, ids) =>
  ids.length && ids.every((id) => PARTS[id][2].split(' ').every((n) => api.MISSING(n, trim)));
// parts of the other version show on a car of that version; what the visitor picked stays as it is
const trimFor = (l) => [api.st.trim, 'sport', 'hev'].find((t) => l.some((n) => !api.MISSING(n, t))) || api.st.trim;
const base = (o, trim) =>
  api.layers({
    ext: 0,
    cabin: false,
    top: false,
    mech: (n) => (!api.MISSING(n, trim) && !/^muffler/.test(n)) || n === 'muffler_' + api.st.body,
    ...o,
  });
export function focus(ids) {
  shown = ids;
  view = 'xray';
  views();
  if (!api.ready() || !on) return;
  base({}, trimFor(ids.flatMap((id) => nodesOf[id])));
  S.flashlight.intensity = 0.7;
  const list = ids
      .map((id) => [
        id,
        nodesOf[id].filter((n) => part[n].userData.on && !(cyl && /_\d$/.test(n) && !n.endsWith('_' + cyl))),
      ])
      .filter((q) => q[1].length),
    all = list.flatMap((q) => q[1]);
  if (!all.length) {
    S.label();
    S.view(OVER.xray.v);
    return;
  }
  const set = new Set(all);
  api.fade((n) => set.has(n));
  all.forEach((n) =>
    part[n].traverse((m) => {
      if (m.isMesh) m.material = S.hot;
    }),
  );
  api.shade(/^(cab|elec|susp|trans)$/.test(PARTS[list[0][0]][1]) && center(all)[0] < 1.05);
  // parts that sit at every wheel: show the driver's side corner up close, the others stay lit
  const corner = ['_fl', '_rl']
      .map((c) => list.map(([, l]) => l.filter((n) => n.endsWith(c))))
      .find((q) => q.every((l) => l.length)),
    v = aim(corner?.flat() || all, ids[0]);
  S.label(
    list.slice(0, 7).map(([id, l], i) => ({
      at: anchor(corner?.[i] || l, v),
      text: PARTS[id][0],
      go: ids.length > 1 ? () => open('parts:' + id) : null,
    })),
  );
  S.view(v);
}
const spot = (id, o) => ({
  at: anchor(nodesOf[id], OVER[view].v),
  text: PARTS[id][0],
  go: () => open('parts:' + id),
  ...o,
});
const OVER = {
  xray: { n: 'X-ray', flashlight: 0.7, v: { az: 40, el: 20, t: [0, 0, 0.55], w: 5, h: 2.2, lim: [-70, 88] }, l: [] },
  hood: {
    n: 'Hood',
    full: 'Hood open',
    flashlight: 0,
    v: { az: 10, el: 40, t: [1.6, 0, 0.8], w: 1.95, h: 1.25, lim: [2, 80] },
    o: { ext: 1, hood: 1, cabin: true, top: true },
    l: [
      'dipstick',
      'oil_cap',
      'coolant_tank',
      'brake_fluid',
      'battery_12v',
      'fusebox_engine',
      'washer',
      'air_cleaner',
      'rad_cap',
    ],
  },
  below: {
    n: 'Below',
    full: 'From below',
    flashlight: 1.8,
    v: { az: 28, el: -40, t: [0.1, 0, 0.3], w: 4.6, h: 2.6, lim: [-80, 30] },
    l: [
      ['drain_plug', -120, 30],
      ['oil_filter', -110, -10],
      ['atf', 150, -70],
      ['fuel_tank', 110, -60],
      ['exhaust_pipe', -140, 40],
      ['torsion_beam', 120, -40],
      ['arms', 160, -10],
      ['steering_rack', 20, -120],
    ],
  },
};
function overview() {
  if (!api.ready() || !on) return;
  const o = OVER[view],
    pick = view === 'xray' && only && Object.keys(part).filter((n) => PARTS[owner[n]]?.[1] === only),
    few = S.stageEl.clientWidth < 600;
  base(o.o, pick ? trimFor(pick) : api.st.trim);
  api.shade(false);
  S.flashlight.intensity = o.flashlight;
  if (pick) api.fade((n) => pick.includes(n));
  S.label(
    pick
      ? []
      : o.l
          .slice(0, few ? 5 : 9)
          .map((q) =>
            typeof q === 'string' ? spot(q) : spot(q[0], { dx: q[1] * (few ? 0.6 : 1), dy: q[2] * (few ? 0.6 : 1) }),
          ),
  );
  S.view(
    pick
      ? aim(
          pick.filter((n) => part[n].userData.on),
          '',
        )
      : o.v,
  );
}

// ---------- panel ----------
let tab = 'parts',
  query = '',
  trail = [],
  from, // where the reader left the list: page scroll, list scroll, key of the row
  on = false,
  body,
  tabsEl,
  sysEl,
  viewsEl,
  count,
  km = 10;
const row = (it) =>
  h(
    'li',
    {},
    h(
      'button',
      { type: 'button', 'data-key': it.tab + ':' + it.id, onclick: () => open(it.tab + ':' + it.id) },
      it.ic ? icon(it.ic, it.c) : null,
      h('b', {}, it.title),
      h('span', {}, it.sub),
      it.ic ? h('span', { className: 'urge' }, URGE[it.u]) : null,
    ),
  );
const list = (l, label) => h('ul', { className: 'list', 'aria-label': label, tabIndex: 0 }, l.map(row));
function search() {
  const code = query
      .replace(/[\s-]/g, '')
      .match(/^([pcbu][0-3][0-9a-f]{3})/i)?.[1]
      .toUpperCase(),
    words = norm(query).split(/\s+/).filter(Boolean).map(stem);
  if (code) {
    const it = byKey['codes:' + code],
      near = ITEMS.filter((i) => i.tab === 'codes' && i.id.startsWith(code.slice(0, 4)));
    count.textContent = it ? '1 code found' : 'Code not found';
    return it
      ? [list([it], 'Search results')]
      : [
          h(
            'p',
            {},
            `${code} is not in the list for this generation with the 2.0-liter engine. ${near.length ? 'These come closest:' : 'Check for a typo, then look at what the scanner itself says.'}`,
          ),
          ...(near.length ? [list(near, 'Closest codes')] : []),
        ];
  }
  const score = (it) =>
      words.every((w) => has(it.find, w))
        ? words.filter((w) => has(norm(it.title), w)).length * 2 + (it.tab === 'symptoms')
        : -1,
    hits = ITEMS.map((it) => [score(it), it])
      .filter((q) => q[0] >= 0)
      .sort((a, b) => b[0] - a[0])
      .map((q) => q[1]);
  count.textContent = hits.length ? `${hits.length} result${hits.length === 1 ? '' : 's'}` : 'Nothing found';
  if (!hits.length) return [h('p', {}, 'Try one plain word, such as rattle, battery or coolant.')];
  const g = h('ul', { className: 'list', 'aria-label': 'Search results', tabIndex: 0 });
  for (const [id, name] of TABS) {
    const l = hits.filter((x) => x.tab === id).slice(0, 14);
    if (l.length) g.append(h('li', { className: 'grp' }, name), ...l.map(row));
  }
  return [g];
}
const RENDER = {
  parts: () => [
    list(
      ITEMS.filter((i) => i.tab === 'parts' && (!only || i.sys === only)),
      'Parts',
    ),
  ],
  symptoms: () => [
    list(
      ITEMS.filter((i) => i.tab === 'symptoms'),
      'Symptoms',
    ),
  ],
  codes: () => [
    h(
      'p',
      {},
      `Type a code in the search box. ${ITEMS.filter((i) => i.tab === 'codes').length} codes are explained. These come up often:`,
    ),
    list(
      COMMON.map((c) => byKey['codes:' + c]),
      'Common fault codes',
    ),
  ],
  lights: () => [
    list(
      ITEMS.filter((i) => i.tab === 'lights'),
      'Warning lights',
    ),
  ],
  howto: () => [
    list(
      ITEMS.filter((i) => i.tab === 'howto'),
      'Jobs',
    ),
  ],
  known: () => [
    h('p', {}, 'Bulletins and recalls for this generation in other countries. Useful when you look at a used one.'),
    list(
      ITEMS.filter((i) => i.tab === 'known'),
      'Known issues',
    ),
  ],
  service: () => {
    const note = h(
        'p',
        { className: 'small' },
        'Philippine schedule from Mazda’s manual: every 10,000 km or 6 months, whichever comes first. Mazda suggests about half that distance if you mostly crawl in traffic, idle a lot, or drive in dust or extreme heat. Rotate the tires every 10,000 km. A dealer also runs a computer self-test at each visit.',
      ),
      out = h('div', { className: 'list', tabIndex: 0, role: 'region', 'aria-label': 'Work due at this service' }),
      draw = () => {
        const n = km / 10,
          due = SERVICE.filter((s) => n % s[0] === 0);
        lbl.textContent = (km * 1000).toLocaleString('en-PH');
        const L = (t, k) => {
          const l = due.filter((s) => s[1] === k);
          return l.length
            ? [
                h('h4', {}, t),
                h(
                  'ul',
                  { className: 'list flat' },
                  l.map((s) =>
                    h(
                      'li',
                      {},
                      s[3]
                        ? h(
                            'button',
                            { type: 'button', 'data-key': 'parts:' + s[3], onclick: () => open('parts:' + s[3]) },
                            s[2],
                          )
                        : h('p', {}, s[2]),
                    ),
                  ),
                ),
              ]
            : [];
        };
        out.replaceChildren(...L('Replace', 'r'), ...L('Inspect', 'i'), note);
        shown = [...new Set(due.filter((s) => s[1] === 'r' && s[3]).map((s) => s[3]))];
        focus(shown);
      },
      lbl = h('b', {}, '');
    const r = h('input', {
      type: 'range',
      id: 'km',
      min: 10,
      max: 200,
      step: 10,
      oninput: (e) => {
        km = +e.target.value;
        draw();
      },
    });
    r.value = km;
    draw();
    return [h('label', { className: 'range', htmlFor: 'km' }, h('span', {}, 'Service at ', lbl, ' km'), r), out];
  },
  specs: () => [
    h(
      'div',
      { className: 'list specs', tabIndex: 0, role: 'region', 'aria-label': 'Specs and fuses' },
      SPECS.map(([t, rows]) => [
        h('h3', {}, t),
        h(
          'table',
          {},
          h(
            'tbody',
            {},
            rows.map(([a, b]) => h('tr', {}, h('th', { scope: 'row' }, a), h('td', {}, b))),
          ),
        ),
      ]).flat(),
      FUSES.map(([t, p, rows]) => [
        h('h3', {}, 'Fuses: ' + t.toLowerCase()),
        h(
          'p',
          {},
          'Some circuits exist on certain versions only. Always match the label inside the lid. ',
          h('button', { type: 'button', className: 'mini', onclick: () => focus([p]) }, 'Show the box'),
        ),
        h(
          'table',
          {},
          h(
            'tbody',
            {},
            rows.map(([n, a, w]) => h('tr', {}, h('th', { scope: 'row' }, n), h('td', {}, a + ' A'), h('td', {}, w))),
          ),
        ),
      ]).flat(),
    ),
  ],
};
const mark = (t) =>
  [...tabsEl.children].forEach((b) => {
    b.setAttribute('aria-selected', b.dataset.t === t);
    b.tabIndex = b.dataset.t === (t || tab) ? 0 : -1;
  });
function render() {
  trail = [];
  shown = [];
  cyl = 0;
  count.textContent = '';
  body.replaceChildren(...(query ? search() : RENDER[tab]()));
  mark(query ? '' : tab);
  sysEl.hidden = !!query || tab !== 'parts';
  if (query || tab !== 'service') overview();
}
export function open(key, back) {
  const it = byKey[key];
  if (!it) return;
  if (!trail.length) from = [scrollY, body.querySelector('.list')?.scrollTop, key];
  if (!back && trail.at(-1) !== key) trail.push(key);
  const prev = byKey[trail.at(-2)],
    t = h('h3', { tabIndex: -1 }, it.tab === 'codes' ? 'Fault code ' + it.title : it.title),
    lone = noneOn('sport', it.parts) ? 'HEV' : noneOn('hev', it.parts) ? 'Sport' : '';
  body.replaceChildren(
    h(
      'div',
      { className: 'card' },
      h(
        'button',
        {
          type: 'button',
          className: 'back',
          onclick: () => {
            trail.pop();
            if (prev) return open(trail.at(-1), true);
            render();
            const [y, top, key] = from,
              l = body.querySelector('.list');
            if (l) l.scrollTop = top;
            (body.querySelector(`[data-key="${key}"]`) || body.querySelector('button'))?.focus({ preventScroll: true });
            scrollTo({ top: y, behavior: 'instant' });
          },
        },
        prev ? 'Back to ' + (prev.title.length > 26 ? 'the last page' : prev.title) : 'Back to the list',
      ),
      t,
      lone
        ? h('p', { className: 'who' }, `Only the ${lone} has ${it.parts.length > 1 ? 'these parts' : 'this part'}.`)
        : null,
      ...it.make(),
    ),
  );
  mark(it.tab);
  sysEl.hidden = true;
  cyl = it.cyl;
  focus(it.parts);
  t.focus({ preventScroll: true });
  const y = $('shop').getBoundingClientRect().top,
    top = api.cover() + 8;
  if (y < top || y > innerHeight * 0.8) scrollBy({ top: y - top, behavior: S.calm ? 'auto' : 'smooth' });
}
let views = () => {};
const now = () => (view === 'xray' && shown.length ? focus(shown) : overview());
const hover = h('span', { className: 'tag soft', hidden: true });
let hot = 0;

export const shop = {
  init(a) {
    api = a;
    tabsEl = $('tabs');
    tabsEl.append(
      ...TABS.map(([id, n]) =>
        h(
          'button',
          {
            type: 'button',
            role: 'tab',
            id: 't-' + id,
            'aria-controls': 'shopBody',
            onclick: () => {
              tab = id;
              query = q.value = '';
              render();
            },
          },
          n,
        ),
      ),
    );
    [...tabsEl.children].forEach((b, i) => (b.dataset.t = TABS[i][0]));
    tabsEl.onkeydown = (e) => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      const i = [...tabsEl.children].indexOf(e.target),
        b = tabsEl.children[(i + d + TABS.length) % TABS.length];
      b.click();
      b.focus();
      e.preventDefault();
    };
    const q = h('input', {
        type: 'search',
        id: 'q',
        placeholder: 'Part, noise or code',
        autocomplete: 'off',
        oninput: () => {
          query = q.value.trim();
          render();
        },
      }),
      sel = h(
        'select',
        {
          id: 'sys',
          onchange: (e) => {
            only = e.target.value;
            view = 'xray';
            views();
            render();
          },
        },
        h('option', { value: '' }, 'All systems'),
        Object.entries(SYSTEMS).map(([k, v]) => h('option', { value: k }, v)),
      );
    sysEl = h('label', { className: 'pick', htmlFor: 'sys' }, 'Show', sel);
    viewsEl = h(
      'div',
      { id: 'views', role: 'group', 'aria-label': 'View of the car', hidden: true },
      Object.entries(OVER).map(([k, o]) =>
        h(
          'button',
          {
            type: 'button',
            id: 'view-' + k,
            'aria-label': o.full || o.n,
            onclick: () => {
              view = k;
              views();
              now();
            },
          },
          o.n,
        ),
      ),
    );
    views = () => Object.keys(OVER).forEach((k, i) => viewsEl.children[i].setAttribute('aria-pressed', k === view));
    views();
    count = h('p', { className: 'small', role: 'status' });
    body = h('div', { id: 'shopBody', role: 'tabpanel', 'aria-label': 'Workshop content' });
    S.stageEl.append(viewsEl);
    $('shop').append(
      h('div', { className: 'bar' }, h('label', { className: 'pick', htmlFor: 'q' }, 'Search everything', q), sysEl),
      count,
      body,
    );
    render();
  },
  link() {
    const all = Object.keys(part);
    for (const [id, p] of Object.entries(PARTS)) {
      nodesOf[id] = p[2]
        .split(' ')
        .flatMap((t) => (t.endsWith('*') ? all.filter((n) => n.startsWith(t.slice(0, -1))) : [t]));
      nodesOf[id].forEach((n) => (owner[n] = id));
    }
    S.labelsEl.after(h('div', { id: 'hover', 'aria-hidden': 'true' }, hover));
  },
  on() {
    on = true;
    S.setPick((q) => {
      if (q) {
        hover.hidden = true;
        open('parts:' + owner[q.part]);
      }
    });
    S.canvas.onpointermove = (e) => {
      const n = performance.now();
      if (e.buttons || e.pointerType === 'touch' || n - hot < 80) return;
      hot = n;
      const r = S.canvas.getBoundingClientRect(),
        p = S.hitTest(e.clientX, e.clientY);
      hover.hidden = !p;
      if (p) {
        hover.textContent = PARTS[owner[p.part]][0];
        hover.style.transform = `translate(${clamp(e.clientX - r.left + 14, 0, r.width - hover.offsetWidth - 8)}px,${clamp(e.clientY - r.top + 16, 0, r.height - 34)}px)`;
      }
    };
    S.canvas.onpointerleave = () => {
      hover.hidden = true;
    };
    viewsEl.hidden = false;
    now();
  },
  off() {
    on = false;
    hover.hidden = true;
    S.canvas.onpointermove = S.canvas.onpointerleave = null;
    api.shade(false);
    S.flashlight.intensity = 0;
    viewsEl.hidden = true;
  },
  refresh() {
    if (on) now();
  },
  open,
};
