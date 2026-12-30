// Page logic: configurator and the scrolling chapters. The workshop lives in shop.js.
import * as THREE from 'three';
import * as S from './stage.js';
import { P, clamp, mix, node, part, invalidate } from './stage.js';
import { SOURCES } from './data.js';
import { shop } from './shop.js';
const $ = (id) => document.getElementById(id),
  peso = (n) => '₱' + n.toLocaleString('en-PH'),
  root = document.documentElement;

// ---------- facts ----------
export const PAINTS = [
  {
    id: 'soul',
    name: 'Soul Red Crystal',
    add: 22400,
    css: '#a90f1f',
    c: [0.4, 0.003, 0.012],
    metal: 0.6,
    rough: 0.36,
    flake: 0.5,
    ghost: '#ffd5cd',
    env: ['#5a1a22', '#c0626a', 0.6],
    shadow: '#1b0407',
  },
  {
    id: 'machine',
    name: 'Machine Gray',
    add: 16800,
    css: '#5b5e63',
    c: [0.155, 0.16, 0.172],
    metal: 0.85,
    rough: 0.33,
    flake: 0.5,
    ghost: '#eceef2',
    env: ['#33363b', '#9a9ea5'],
    shadow: '#0c0d0f',
  },
  {
    id: 'white',
    name: 'Snowflake White Pearl',
    add: 0,
    css: '#f1f1ee',
    c: [0.8, 0.8, 0.785],
    metal: 0,
    rough: 0.42,
    flake: 0.12,
    ghost: '#33363b',
    env: ['#a5a5a2', '#ececea', 0.8],
    shadow: '#2b2b2a',
    shadowA: 0.7,
  },
  {
    id: 'polymetal',
    name: 'Polymetal Gray',
    add: 0,
    css: '#73828a',
    c: [0.165, 0.2, 0.218],
    metal: 0.3,
    rough: 0.38,
    flake: 0.25,
    ghost: '#eef5f7',
    env: ['#3a484e', '#a3b5bb'],
    shadow: '#0f1416',
  },
  {
    id: 'blue',
    name: 'Deep Crystal Blue',
    add: 0,
    css: '#1d3a72',
    c: [0.009, 0.03, 0.105],
    metal: 0.58,
    rough: 0.35,
    flake: 0.5,
    ghost: '#d8e5ff',
    env: ['#1a2c56', '#6f8fcb', 0.65],
    shadow: '#060c1a',
  },
  {
    id: 'black',
    name: 'Jet Black',
    add: 0,
    css: '#121314',
    c: [0.006, 0.006, 0.0065],
    metal: 0,
    rough: 0.32,
    flake: 0,
    ghost: '#2a2b2d',
    seam: '#fff',
    env: ['#777570', '#e9e7e2', 0.95],
    shadow: '#1d1c1a',
    shadowA: 0.8,
  },
  {
    id: 'quartz',
    name: 'Platinum Quartz',
    add: 0,
    css: '#b9ad9d',
    c: [0.43, 0.385, 0.325],
    metal: 0.62,
    rough: 0.36,
    flake: 0.45,
    ghost: '#fff1dc',
    env: ['#574c3e', '#c8b8a0'],
    shadow: '#16120d',
  },
];
export const CARS = {
  sd: {
    name: 'Sedan',
    len: 4660,
    h: 1445,
    trunk: 454,
    max: 1142,
    wheel: { sport: ['#cdd0d5', 0.92, 0.24, 'bright silver'], hev: ['#aeb2b8', 0.92, 0.27, 'silver metallic'] },
    kg: { sport: 1356, hev: 1373 },
  },
  fb: {
    name: 'Fastback',
    len: 4460,
    h: 1440,
    trunk: 370,
    max: 991,
    wheel: { sport: ['#33353a', 0.85, 0.3, 'black metallic'], hev: ['#6a6e74', 0.9, 0.3, 'gray metallic'] },
    kg: { sport: 1348, hev: 1368 },
  },
};
export const TRIM = {
  sport: { price: 1510000, ps: 155, nm: 200, s: 9.5, name: 'Sport' },
  hev: { price: 1890000, ps: 164, nm: 213, s: 9.7, name: 'HEV' },
};
export const st = { body: 'sd', trim: 'sport', paint: 0 };

// ---------- strip lights ----------
const X = P(1, 0, 0),
  Up = P(0, 0, 1),
  Y = P(0, 1, 0);
function lamp(t) {
  // 0..1 moves the pair of tubes from the far side over the roof to the near side
  const y = mix(-3.4, 4.6, t);
  S.strips(0, P(0, y, 3.1), X, Y, 3.4, 0.15, 0.04, 10);
  S.strips(1, P(0, y - 2.3, 3.1), X, Y, 3.4, 0.15, 0.04, 10);
  S.strips(2, P(0, 5.2, 1.7), X, Up, 4.4, 0.34, 0.22, 2.2);
  invalidate();
}

// ---------- number plate ----------
const pc = document.createElement('canvas');
pc.width = 512;
pc.height = 206;
const ptx = new THREE.CanvasTexture(pc);
ptx.colorSpace = THREE.SRGBColorSpace;
ptx.anisotropy = 8;
function plate() {
  const g = pc.getContext('2d'),
    d = $('digit').value;
  g.fillStyle = '#f3f3ee';
  g.fillRect(0, 0, 512, 206);
  g.strokeStyle = '#1c1d1f';
  g.lineWidth = 6;
  g.strokeRect(10, 10, 492, 186);
  g.fillStyle = '#16181a';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.font = '700 118px "Hanken Grotesk",Arial,sans-serif';
  g.fillText(d ? `··· ···${d}` : 'MAZDA3', 256, 112, 460);
  ptx.needsUpdate = true;
  invalidate();
}
const plates = [];
function addPlates() {
  const m = new THREE.MeshBasicMaterial({ map: ptx, toneMapped: false, color: '#cfcfca' });
  for (const [x, z, r, b] of [
    [2.2835, 0.465, 1, 0],
    [-2.1705, 0.515, -1, 'fb'],
    [-2.3705, 0.515, -1, 'sd'],
  ]) {
    const q = new THREE.Mesh(new THREE.PlaneGeometry(0.318, 0.128), m);
    q.position.copy(P(x, 0, z));
    q.rotation.y = (r * Math.PI) / 2;
    q.userData.b = b;
    plates.push(q);
    S.bodyG.add(q);
  }
}
// with the split view on, a rear plate shows only when its own body reaches that far back
S.look.onExt = (seam) =>
  plates.forEach((q) => {
    const b = q.userData.b;
    q.visible =
      S.look.scan > 0.9 && (!b || (seam == null ? b === S.look.body : b === 'fb' ? seam > -2.17 : seam < -2.37));
  });

// some of these are read out by screen readers on every write, so an unchanged text is left alone
const say = (id, text) => $(id).textContent === text || ($(id).textContent = text);

// ---------- configurator ----------
const quick = document.querySelectorAll('[data-paint]'); // the two paints offered next to the lamp
quick.forEach((b) => (b.onclick = () => $('p-' + b.dataset.paint).click()));
function config() {
  const c = CARS[st.body],
    t = TRIM[st.trim],
    p = PAINTS[st.paint];
  root.dataset.p = p.id;
  quick.forEach((b) => b.setAttribute('aria-pressed', b.dataset.paint === p.id));
  $('paintName').textContent = p.name;
  say('price', peso(t.price + p.add));
  $('priceNote').textContent =
    `${t.name} ${c.name.toLowerCase()} ${peso(t.price)}${p.add ? ` plus ${peso(p.add)} for this paint` : ', no extra charge for this paint'}. Suggested retail price, December 2026. AutoDeal lists Visayas and Mindanao units at ₱50,000 more.`;
  $('facts').innerHTML = [
    ['Engine', '2.0 L gasoline'],
    ['Output', `${t.ps} PS, ${t.nm} Nm`],
    ['0 to 100 km/h', t.s + ' s'],
    ['Weight', c.kg[st.trim].toLocaleString('en-PH') + ' kg'],
    ['Transmission', '6-speed automatic'],
    ['Wheels', `18-inch, ${c.wheel[st.trim][3]}`],
  ]
    .map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`)
    .join('');
  coding();
  chapters.philippines.show();
  if (!ready) return;
  S.setPaint(p);
  S.setTrim(st.body, c.wheel[st.trim]);
  S.setBody(st.body);
  if (current === 'bodies') S.setSplit(+$('seam').value / 100);
  shop.refresh?.();
  chapters[current]?.config?.();
}
$('paints').innerHTML = PAINTS.map(
  (p, i) =>
    `<label title="${p.name}"><input type="radio" name="paint" id="p-${p.id}" value="${i}" aria-label="${p.name}"${i ? '' : ' checked'}><span style="--c:${p.css}"></span></label>`,
).join('');
document.querySelectorAll('[name=body],[name=trim],[name=paint]').forEach((e) =>
  e.addEventListener('change', () => {
    st[e.name] = e.name === 'paint' ? +e.value : e.value;
    config();
  }),
);

// ---------- scene helpers ----------
const RUN = /^(disc|caliper|hub)_/;
let scanA;
export function layers({
  ext = 1,
  cabin = true,
  top = true,
  mech = RUN,
  rig = false,
  hood = 0,
  ghosts = true,
  wheels = true,
}) {
  S.cabinG.visible = cabin;
  if (node.cabin_top) node.cabin_top.visible = top;
  S.rigG.visible = rig;
  S.ghostG.visible = ghosts;
  S.look.wheels = wheels;
  for (const n in part) {
    const p = part[n];
    p.userData.on = typeof mech === 'function' ? !!mech(n) : mech.test(n);
    p.visible = p.userData.on;
    p.traverse((m) => {
      if (m.isMesh) S.faded(m, false);
    });
  }
  for (const n in node) if (n.startsWith('airbag')) node[n].visible = false;
  if (node.speakers) node.speakers.visible = true;
  const from = S.look.scan,
    h0 = S.look.hood;
  S.stop(scanA);
  if (from !== ext || h0 !== hood)
    scanA = S.tween(from === ext ? 700 : 1100, (t) => {
      S.look.scan = mix(from, ext, S.ease(t));
      S.look.hood = mix(h0, hood, S.ease(t));
      S.applyExt();
    });
  else S.applyExt();
}
export function fade(keep) {
  for (const n in part) {
    const p = part[n],
      f = p.userData.on && !keep(n);
    p.traverse((m) => {
      if (m.isMesh) S.faded(m, f);
    });
  }
  invalidate();
}
const HEVONLY = /^(isg|belt_isg|ring_tensioner|battery_24v|dcdc|cable_24v|radar_corner_|sonar_front|camera_360)/,
  SPORTONLY = /^(alternator|belt_gen|tensioner)$/,
  MISSING = (n, trim) => (trim === 'hev' ? SPORTONLY : HEVONLY).test(n); // parts the given version does not have
export function shade(on) {
  if (on) {
    S.cabinG.visible = true;
    if (node.cabin_top) node.cabin_top.visible = false;
  }
  for (const n in node)
    if (/^(cabin|steering_wheel|speakers)/.test(n))
      node[n].traverse((m) => {
        if (m.isMesh) {
          m.userData.mat ||= m.material;
          S.faded(m, on);
        }
      });
  invalidate();
}
const fx = {};
const FX = (k, make) => {
    if (!fx[k]) {
      fx[k] = make();
      S.fxG.add(fx[k]);
    }
    return fx[k];
  },
  fxOff = () => {
    for (const k in fx) fx[k].visible = false;
  };
const flat = (c, o = 1) =>
  new THREE.MeshBasicMaterial({ color: c, transparent: o < 1, opacity: o, depthWrite: o >= 1, side: THREE.DoubleSide });
const HINT = $('hint').textContent,
  hero = { az: 36, el: 7, t: [0, 0, 0.6], w: 4.3, h: 1.95 };
let current = 'top',
  ready = false,
  tick = null;
const setTick = (f) => {
  if (tick) S.ticks.delete(tick);
  tick = f;
  if (f) S.ticks.add(f);
};
const REST = 5000; // what moves without being asked to stops after this many ms (WCAG 2.2.2), with reduced motion at once
const drift = (f) => {
  const end = S.calm ? 0 : performance.now() + REST;
  setTick((dt, now) => now < end && f(dt));
};

// ---------- chapters ----------
const chapters = {
  top: {
    on() {
      layers({});
      S.view(hero);
      lamp(0.42);
    },
  },
  light: {
    on() {
      layers({});
      S.view({ az: 72, el: 6, t: [-0.05, 0, 0.6], w: 4.9, h: 1.8, fov: 20 });
      lamp(+$('lamp').value / 100);
    },
    off() {
      lamp(0.42);
    },
  },
  bodies: {
    on() {
      layers({});
      S.view({ az: 118, el: 9, t: [-0.1, 0, 0.58], w: 5.0, h: 1.9, fov: 22 });
      this.config();
    },
    config() {
      S.setSplit(+$('seam').value / 100);
    },
    off() {
      S.setBody(st.body);
    },
  },
  engine: {
    on() {
      layers({
        ext: 0,
        ghosts: false,
        cabin: false,
        wheels: false,
        rig: true,
        mech: /^(block_rear|oil_pan|engine_oil|chamber|oil_pump|head|crank_pulley|timing_chain|chain_guide|svt_in|svt_ex|plug_\d|coil_\d|injector_\d|fuel_rail|exhaust_manifold|cat_front|hp_pump)$/,
      });
      fade((n) => n !== 'head');
      S.view({ az: 14, el: 12, t: [1.585, -0.215, 0.565], w: 0.66, h: 0.84, lim: [-20, 80] });
      const l = S.E.CY.map((y, i) => ({
        at: [S.E.X, y, 0.84],
        text: '',
        dy: -26,
        dx: narrow.matches ? (i - 1.5) * 58 : 0,
      }));
      S.label(l);
      this.tags = [...document.querySelectorAll('#labels .tag')];
      this.run();
    },
    off() {
      setTick(null);
    },
    deg: 60,
    play: !S.calm,
    s: -1,
    run() {
      this.show();
      setTick(
        this.play
          ? (dt) => {
              this.deg = (this.deg + dt * 6 * +$('engRpm').value) % 720;
              this.show();
            }
          : null,
      );
      $('engPlay').textContent = this.play ? 'Pause engine' : 'Run engine';
    },
    show() {
      const d = this.deg;
      if (ready) S.setCrank(d);
      $('engDeg').value = d;
      $('engDegV').textContent = Math.round(d);
      const N = ['Power', 'Exhaust', 'Intake', 'Compression'];
      S.E.fire.forEach((f, i) => {
        const s = N[Math.floor(S.wrap(d - f) / 180)],
          t = this.tags?.[i];
        if (t && t.textContent !== s) t.textContent = s;
      });
      const s = [2, 3, 0, 1][Math.floor(S.wrap(d) / 180)];
      if (s !== this.s) {
        this.s = s;
        [...$('strokes').children].forEach((e, i) => e.classList.toggle('on', i === s));
      }
    },
  },
  hybrid: {
    on() {
      layers({
        ext: 0,
        cabin: false,
        mech: (n) =>
          /^(isg|belt_isg|ring_tensioner|crank_pulley|ac_compressor|battery_|dcdc|cable_24v|block_|oil_pan|head|cam_cover|transaxle|engine_cover|disc_|hub_|driveshaft|radiator|chain_cover)/.test(
            n,
          ),
      });
      fade((n) => /^(isg|belt_isg|ring_tensioner|battery_|dcdc|cable_24v|crank_pulley)/.test(n));
      S.view({ az: -38, el: 24, t: [0.75, 0, 0.42], w: 3.1, h: 1.7 });
      S.label([
        { at: [1.727, -0.4, 0.62], text: 'Starter-generator' },
        { at: [0.28, -0.33, 0.3], text: '24 V battery' },
        { at: [1.9, 0.62, 0.5], text: '24 to 12 V converter' },
        { at: [1.437, 0.365, 0.88], text: '12 V battery' },
      ]);
      flows().visible = true;
      this.v = 0;
      this.last = '';
      this.end = performance.now() + REST;
      setTick((dt, now) => this.step(dt, now));
    },
    off() {
      setTick(null);
      fxOff();
      this.held = false;
    },
    v: 0,
    soc: 0.5,
    held: false,
    last: '',
    step(dt, now) {
      if (this.held || this.v > 0) this.end = now + REST;
      else if (this.last === 'stop' && (S.calm || now > this.end)) return false;
      let m;
      if (this.held) {
        m = this.v < 28 && this.soc > 0.06 ? 'assist' : 'engine';
        this.v = Math.min(100, this.v + dt * (m === 'assist' ? 13 : 10));
        if (m === 'assist') this.soc = Math.max(0.05, this.soc - dt * 0.03);
      } else if (this.v > 0) {
        m = this.v > 9 ? 'regen' : 'brake';
        this.v = Math.max(0, this.v - dt * 15);
        if (m === 'regen') this.soc = Math.min(1, this.soc + dt * 0.055);
      } else {
        m = 'stop';
        this.soc = Math.max(0.05, this.soc - dt * 0.002);
      }
      const T = {
        assist: 'Pulling away. The battery feeds the belt motor, which helps the engine.',
        engine: 'Engine only. The motor waits for the next slowdown.',
        regen: 'Slowing down. The motor generates and charges the battery.',
        brake: 'Last meters. The normal brakes finish the stop.',
        stop: 'Stopped. Engine off, the battery runs the lights and audio.',
      };
      if (m !== this.last) {
        this.last = m;
        $('hState').textContent = T[m];
      }
      $('hSpeed').textContent = Math.round(this.v);
      $('hSoc').style.width = this.soc * 100 + '%';
      $('hSocV').textContent = Math.round(this.soc * 100) + '%';
      const f = fx.flow.children;
      f[0].visible = m === 'assist' || m === 'regen';
      f[0].material.uniforms.t.value += dt * (m === 'regen' ? 1.1 : -1.1);
      f[1].material.uniforms.t.value = f[2].material.uniforms.t.value += dt * 0.35;
      const w = (this.v / 3.6 / 0.3255) * dt;
      S.wheelAt.forEach((q) => (q.w.rotation.z -= w * q.side));
    },
  },
  cornering: {
    on() {
      layers({});
      S.view({ az: 156, el: 27, t: [0, 0, 0.3], w: 6.6, h: 4.3, fov: 26 });
      road().visible = true;
      this.show();
    },
    off() {
      fxOff();
      S.bodyG.rotation.set(0, 0, 0);
      S.wheelAt.forEach((q) => {
        q.s.rotation.y = q.side < 0 ? Math.PI : 0;
      });
    },
    show() {
      const u = +$('bend').value / 100,
        s = u * PATH.L,
        q = PATH.at(s),
        dk = (PATH.at(s + 0.8).k - PATH.at(s - 0.8).k) / 1.6,
        turn = clamp(dk * 45, -1, 1),
        lat = q.k * PATH.R,
        out = turn < -0.2;
      const [a, b] =
        turn > 0.2
          ? ['Turning in', 'Torque eases off for a moment and load moves to the front tires.']
          : out
            ? [
                'Straightening up',
                'The outer brakes, lit on the car, rub lightly and help it back into a straight line.',
              ]
            : lat > 0.5
              ? ['Holding the bend', 'Torque comes back and load moves rearward, so the car settles.']
              : ['Driving straight', 'Nothing to correct. The system waits for steering input.'];
      say('bendT', a);
      say('bendD', b);
      if (!ready) return;
      road();
      fx.road.children[0].matrix.copy(q.inv);
      fx.road.children[0].matrixWorldNeedsUpdate = true;
      S.bodyG.rotation.set(lat * 0.062, 0, -turn * 0.026);
      const steer = Math.atan(2.725 * q.k) * 1.15;
      S.wheelAt.forEach((w) => {
        w.s.rotation.y = (w.side < 0 ? Math.PI : 0) + (w.front ? steer : 0);
        w.w.rotation.z = (-w.side * s) / 0.3255;
      });
      fx.load.children.forEach((c, i) => {
        const w = S.wheelAt[i],
          v = 1 + (w.front ? 1 : -1) * turn * 0.32 - w.side * lat * 0.42;
        c.scale.setScalar(0.55 + 0.45 * v);
        c.material.opacity = clamp(0.16 + 0.5 * (v - 0.5), 0.1, 0.85);
      });
      ['disc_fr', 'disc_rr'].forEach((n) =>
        part[n].traverse((m) => {
          if (m.isMesh) m.material = out ? S.hot : m.userData.mat;
        }),
      );
      invalidate();
    },
  },
  safety: {
    on() {
      this.pick(this.i ?? 0);
    },
    off() {
      S.flashlight.intensity = 0;
      fxOff();
      clearActors();
    },
    pick(i) {
      this.i = i;
      const f = ADAS[i];
      say('adasT', f.n);
      say('adasD', `${f.on} ${f.d}`);
      [...$('adas').children].forEach((b, j) => b.setAttribute('aria-pressed', j === i));
      if (!ready) return;
      S.flashlight.intensity = f.layers ? 0.9 : 0;
      fxOff();
      layers({ mech: (n) => RUN.test(n) || (f.parts && f.parts.test(n)), ...(f.layers || {}) });
      S.view(f.view);
      clearActors();
      cones(f.cones);
      for (const [k, x, y, a] of f.actors || []) actor(k, x, y, a);
      if (f.lane) lanes().visible = true;
      drift((dt) => {
        for (const c of fx.cones.children) c.material.uniforms.t.value += dt;
      });
    },
  },
  cabin: {
    on() {
      S.flashlight.intensity = 0.9;
      this.pick(this.i ?? 0);
    },
    off() {
      S.flashlight.intensity = 0;
      S.label();
      $('hint').textContent = HINT;
    },
    pick(i) {
      this.i = i;
      const c = CAB[i];
      say('cabT', c.n);
      say('cabD', c.d);
      [...$('cab').children].forEach((b, j) => b.setAttribute('aria-pressed', j === i));
      if (!ready) return;
      layers(c.layers);
      for (const n of c.show || []) node[n].visible = true;
      S.view(c.view);
      // a small screen gets the bare names: "Woofers" instead of "Woofers in the front corners"
      S.label(S.small() ? c.labels.map((q) => ({ ...q, text: q.text.replace(/(,| in) .*/, '') })) : c.labels);
      $('hint').textContent = c.view.eye ? 'Drag to look around' : HINT;
    },
  },
  philippines: {
    on() {
      layers({ mech: (n) => RUN.test(n) || (st.trim === 'hev' && n === 'battery_24v') });
      S.view({ az: 62, el: 5, t: [0.55, 0, 0.55], w: 5.7, h: 1.9, fov: 22 });
      water().visible = gauge().visible = true;
      this.show(true);
      drift((dt) => {
        fx.water.material.uniforms.t.value += dt;
      });
    },
    off() {
      S.stop(this.a);
      fxOff();
      S.label();
    },
    level: 0,
    show(first) {
      const inch = +$('flood').value,
        m = inch * 0.0254,
        from = this.level,
        here = ready && current === 'philippines';
      $('floodV').textContent = inch + (inch === 1 ? ' inch' : ' inches');
      S.stop(this.a);
      if (here)
        this.a = S.tween(first ? 900 : 260, (t) => {
          this.level = mix(from, m, S.ease(t));
          water().position.y = this.level + 0.002;
          fx.water.visible = this.level > 0.004;
          invalidate();
        });
      const G =
        inch < 1
          ? ['Dry road', 'The Mazda3 clears 5.3 inches (13.5 cm) at its lowest point.']
          : inch < 6
            ? [
                'Go slowly',
                'The water is below the lowest point of the car, but a passing jeepney can push a wave well above it.',
              ]
            : inch < 13
              ? [
                  'Better wait',
                  `The MMDA counts water this deep as passable to all vehicles. But it already stands ${(inch - 5.3).toFixed(1)} inches above the lowest point of this car, and a bow wave adds more.`,
                ]
              : inch < 26
                ? [
                    'Do not drive in',
                    'From half-tire depth (13 inches) the MMDA tells light vehicles to stay out. That includes this car.',
                  ]
                : [
                    'Do not drive in',
                    'From tire depth (26 inches) nothing should drive through. If the car stands in water like this, do not start it. Have it towed.',
                  ];
      say('floodT', G[0]);
      $('floodD').textContent =
        G[1] +
        (st.trim === 'hev' && inch >= 6
          ? ' On the HEV, the 24-volt battery under the front passenger’s floor sits only about 6 to 12 inches above the road, and Mazda warns against getting it wet.'
          : '');
      const now = GAUGE.findLastIndex((q) => q[0] <= inch);
      if (here)
        S.label(
          (S.small() ? GAUGE.slice(Math.max(0, now), now + 2) : GAUGE).map(([i, n]) => ({
            at: [3.3, 0.2, i * 0.0254],
            text: `${i}″ ${n}`,
            dy: 0,
            dx: 66,
            cls: inch >= i ? '' : 'soft',
          })),
        );
    },
  },
  choose: {
    on() {
      const names = /^(isg|belt_isg|battery_24v|dcdc|cable_24v|radar_corner_|sonar_front|camera_360|camera_rear)/;
      layers({
        ext: 0,
        cabin: false,
        mech: (n) => names.test(n) || RUN.test(n) || /^(radar|camera_front|sonar_rear)/.test(n),
      });
      for (const n in part)
        if (part[n].userData.on && names.test(n))
          part[n].traverse((m) => {
            if (m.isMesh) m.material = S.warm;
          });
      S.view({ az: -48, el: 20, t: [0.15, 0, 0.5], w: 5.0, h: 2.2 });
      S.label([
        { at: [1.727, -0.4, 0.6], text: 'Starter-generator' },
        { at: [0.28, -0.33, 0.3], text: '24 V battery', dy: 44 },
        { at: [2.0, -0.69, 0.54], text: 'Front corner radar', dy: 46 },
        { at: [2.25, 0, 0.52], text: 'Front camera and sensors', dy: 96 },
        { at: [0.47, 0.93, 0.98], text: 'Mirror cameras' },
        { at: [1.9, 0.62, 0.5], text: '24 to 12 V converter' },
      ]);
    },
    off() {
      S.label();
    },
  },
  workshop: {
    on() {
      S.label();
      shop.on();
    },
    off() {
      shop.off();
    },
  },
};

// ---------- hybrid energy flow ----------
function flows() {
  return FX('flow', () => {
    const g = new THREE.Group(),
      T = (pts, c) => {
        const m = new THREE.ShaderMaterial({
            transparent: true,
            depthTest: false,
            uniforms: { t: { value: 0 }, c: { value: new THREE.Color(c) } },
            vertexShader:
              'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
            fragmentShader:
              'varying vec2 u; uniform float t; uniform vec3 c; void main(){ float f=fract(u.x*9.+t); float a=smoothstep(.0,.55,f)*(1.-smoothstep(.72,.8,f)); gl_FragColor=vec4(c,.25+.75*a); }',
          }),
          q = new THREE.Mesh(
            new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => P(...p))), 120, 0.013, 8),
            m,
          );
        q.renderOrder = 8;
        g.add(q);
      };
    T(
      [
        [1.747, -0.262, 0.622],
        [1.757, -0.2, 0.66],
        [1.7, -0.1, 0.64],
        [1.665, 0.055, 0.6],
        [1.4, 0.075, 0.5],
        [1.16, 0.045, 0.44],
        [1.08, -0.03, 0.33],
        [0.95, -0.17, 0.225],
        [0.8, -0.25, 0.2],
        [0.69, -0.3, 0.205],
      ],
      '#ffd27a',
    );
    T(
      [
        [0.69, -0.3, 0.205],
        [0.95, -0.15, 0.24],
        [1.14, 0.06, 0.43],
        [1.38, 0.1, 0.51],
        [1.69, 0.1, 0.6],
        [1.69, 0.33, 0.59],
        [1.76, 0.5, 0.54],
        [1.84, 0.56, 0.57],
        [1.875, 0.59, 0.53],
      ],
      '#ffd27a',
    );
    T(
      [
        [1.875, 0.59, 0.53],
        [1.8, 0.56, 0.7],
        [1.62, 0.47, 0.86],
        [1.52, 0.41, 0.9],
      ],
      '#9fe0ff',
    );
    return g;
  });
}
const hold = $('hold'),
  press = (v) => {
    if (v) go('hybrid');
    chapters.hybrid.held = v;
    hold.setAttribute('aria-pressed', v);
    hold.textContent = v ? 'Release to slow down' : 'Hold to accelerate';
  };
hold.addEventListener('pointerdown', (e) => {
  hold.setPointerCapture(e.pointerId);
  press(true);
});
for (const n of ['pointerup', 'pointercancel', 'blur']) hold.addEventListener(n, () => press(false));
hold.addEventListener('keydown', (e) => {
  if (e.key === ' ' || e.key === 'Enter') {
    e.preventDefault();
    if (!e.repeat) press(true);
  }
});
hold.addEventListener('keyup', () => press(false));
hold.addEventListener('contextmenu', (e) => e.preventDefault());

// ---------- the bend: straight, eased entry, constant radius, eased exit ----------
const PATH = (() => {
  const R = 13,
    seg = [
      [9, 0, 0],
      [7, 0, 1],
      [11, 1, 1],
      [7, 1, 0],
      [9, 0, 0],
    ],
    pts = [];
  let s = -14,
    x = -14,
    y = 0,
    h = 0,
    L = seg.reduce((a, q) => a + q[0], 0),
    ds = 0.1;
  const k = (u) => {
    if (u < 0) return 0;
    for (const [l, a, b] of seg) {
      if (u <= l) return mix(a, b, u / l) / R;
      u -= l;
    }
    return 0;
  };
  for (; s < L + 16; s += ds) {
    pts.push([x, y, h, k(s), s]);
    h += k(s + ds / 2) * ds;
    x += Math.cos(h) * ds;
    y += Math.sin(h) * ds;
  }
  return {
    L,
    R,
    pts,
    at(u) {
      const i = clamp(Math.round((u + 14) / ds), 0, pts.length - 1),
        [a, b, c, q] = pts[i];
      const inv = new THREE.Matrix4().makeRotationY(-c).multiply(new THREE.Matrix4().makeTranslation(-a, 0, b));
      return { k: q, inv };
    },
  };
})();
function ribbon(o0, o1, y, mat, dash) {
  const v = [],
    f = [];
  PATH.pts.forEach(([x, z, h, , s], i) => {
    const c = Math.cos(h),
      n = Math.sin(h);
    for (const o of [o0, o1]) v.push(x - n * o, y, -(z + c * o));
    if (i && (!dash || ((s % 3) + 3) % 3 < 1.5)) {
      const a = i * 2;
      f.push(a - 2, a - 1, a, a - 1, a + 1, a);
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  g.setIndex(f);
  return new THREE.Mesh(g, mat);
}
function road() {
  if (!fx.load) {
    FX('road', () => {
      const g = new THREE.Group(),
        w = new THREE.Group();
      w.matrixAutoUpdate = false;
      w.add(
        ribbon(-1.9, 5.3, -0.006, flat('#000', 0.2)),
        ribbon(-1.82, -1.7, 0, flat('#fff', 0.85)),
        ribbon(5.1, 5.22, 0, flat('#fff', 0.85)),
        ribbon(1.64, 1.76, 0, flat('#fff', 0.7), true),
      );
      w.children.forEach((c, i) => (c.renderOrder = -3 + i * 0.1));
      g.add(w);
      return g;
    });
    FX('load', () => {
      const g = new THREE.Group();
      for (const q of S.wheelAt) {
        const c = new THREE.Mesh(
          new THREE.CircleGeometry(0.62, 40),
          new THREE.MeshBasicMaterial({ color: '#fff', transparent: true, depthWrite: false }),
        );
        c.rotation.x = -Math.PI / 2;
        c.position.copy(q.s.position).setY(0.006);
        c.renderOrder = -0.5;
        g.add(c);
      }
      return g;
    });
  }
  fx.load.visible = fx.road.visible = true;
  return fx.road;
}

// ---------- safety ----------
function cones(list) {
  const g = FX('cones', () => new THREE.Group());
  for (const c of g.children) {
    c.geometry.dispose();
    c.material.dispose();
  }
  g.clear();
  g.visible = true;
  for (const [x, y, z, yaw, half, R, drop = 0] of list) {
    const n = 28,
      v = [],
      u = [],
      f = [];
    for (let i = 0; i <= n; i++) {
      const a = ((yaw + mix(-half, half, i / n)) * Math.PI) / 180;
      v.push(x, z, -y, x + Math.cos(a) * R, Math.max(0.03, z - drop), -(y + Math.sin(a) * R));
      u.push(0, i / n, 1, i / n);
      if (i) {
        const b = i * 2;
        f.push(b - 2, b - 1, b, b - 1, b + 1, b);
      }
    }
    const q = new THREE.BufferGeometry();
    q.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    q.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2));
    q.setIndex(f);
    const m = new THREE.Mesh(
      q,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        uniforms: { t: { value: 0.3 }, c: { value: getInk() }, r: { value: R } },
        vertexShader:
          'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader:
          'varying vec2 u; uniform float t,r; uniform vec3 c; void main(){ float w=fract(u.x*r*.33-t*.9); float a=(.30+.34*smoothstep(.72,1.,w))*(1.-u.x*.72)*smoothstep(0.,.05,u.y)*(1.-smoothstep(.95,1.,u.y)); gl_FragColor=vec4(c,a); }',
      }),
    );
    m.renderOrder = 6;
    g.add(m);
  }
}
const getInk = () => new THREE.Color(getComputedStyle(root).getPropertyValue('--ink').trim());
const actors = [];
const clearActors = () => {
  actors.splice(0).forEach((a) => S.scene.remove(a));
};
function actor(k, x, y, a) {
  const o = k === 'car' ? new THREE.Group() : node[k].clone();
  if (k === 'car')
    for (const n of ['shared', 'hood', 'fb'])
      S.ghosts[n === 'fb' ? 'fb' : 'shared']
        .filter((q) => {
          let r = q.userData.src;
          while (r && r !== node[n]) r = r.parent;
          return r;
        })
        .forEach((q) => {
          const m = new THREE.Mesh(q.geometry, S.traffic);
          m.matrixAutoUpdate = false;
          m.matrix.copy(q.matrix);
          o.add(m);
        });
  if (k === 'car') {
    const w = S.wheelsG.clone();
    w.traverse((m) => {
      if (m.isMesh) m.material = S.traffic;
    });
    o.add(w);
  }
  o.position.copy(P(x, y, 0));
  o.rotation.y = (a * Math.PI) / 180;
  S.scene.add(o);
  actors.push(o);
}
function lanes() {
  return FX('lanes', () => {
    const g = new THREE.Group();
    for (const y of [-1.75, 1.75]) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(30, 0.14), flat('#fff', 0.9));
      m.rotation.x = -Math.PI / 2;
      m.position.copy(P(5, y, 0.004));
      g.add(m);
    }
    return g;
  });
}
const back = { az: 205, el: 30, t: [-2.2, -0.2, 0.3], w: 9.4, h: 7.4, fov: 28 },
  ahead = { az: 148, el: 22, t: [4.4, 0.2, 0.5], w: 11.6, h: 7.4, fov: 30 };
const ADAS = [
  {
    n: 'Smart Brake Support',
    on: 'HEV. Sources disagree about the Sport, see below.',
    d: 'Warns, then brakes if you are about to hit what is ahead. On the HEV it also reads motorcycles, oncoming cars and traffic crossing your turn.',
    cones: [
      [2.24, 0, 0.55, 0, 9, 11, 0.2],
      [0.42, 0, 1.24, 0, 24, 10, 0.9],
    ],
    actors: [
      ['rider', 8.2, 0.3, 0],
      ['jeepney', 13.6, 0.2, 0],
    ],
    parts: /^(radar_front|camera_front)$/,
    view: ahead,
  },
  {
    n: 'Radar Cruise Control',
    on: 'HEV. Sources disagree about the Sport, see below.',
    d: 'Holds your set speed and the gap to the vehicle ahead.',
    cones: [[2.24, 0, 0.55, 0, 8, 15, 0.1]],
    actors: [['jeepney', 13.5, 0, 0]],
    lane: 1,
    parts: /^radar_front$/,
    view: { ...ahead, t: [5.4, 0.2, 0.5], w: 12.6, h: 8 },
  },
  {
    n: 'Lane Departure Warning and Lane Keep Assist',
    on: 'HEV. Sources disagree about the Sport, see below.',
    d: 'Reads the painted lines and nudges the steering if you drift out without signaling. No paint, no help.',
    cones: [[0.42, 0, 1.24, 0, 26, 12, 1.2]],
    lane: 1,
    parts: /^camera_front$/,
    view: { ...ahead, t: [3.3, 0.1, 0.4], w: 10, h: 6.8 },
  },
  {
    n: 'Blind Spot Monitoring',
    on: 'Sport and HEV.',
    d: 'Lights a warning in the door mirror when something sits beside or behind you, such as a rider filtering past.',
    cones: [
      [-2.05, 0.68, 0.6, 152, 34, 6, 0.2],
      [-2.05, -0.68, 0.6, 208, 34, 6, 0.2],
    ],
    actors: [
      ['rider', -2.7, 1.75, 0],
      ['car', -6.6, -2.9, 0],
    ],
    parts: /^radar_rear/,
    view: { ...back, az: 196 },
  },
  {
    n: 'Rear Cross Traffic',
    on: 'Sport and HEV.',
    d: 'Backing out of a parking slot, it warns about vehicles coming from the side. The HEV can also brake for you.',
    cones: [
      [-2.05, 0.68, 0.6, 112, 40, 8, 0.2],
      [-2.05, -0.68, 0.6, 248, 40, 8, 0.2],
    ],
    actors: [['jeepney', -5.2, 6.2, -90]],
    parts: /^radar_rear/,
    view: { ...back, t: [-3, 2.3, 0.4], w: 13, h: 7.6 },
  },
  {
    n: 'Front Cross Traffic',
    on: 'HEV only.',
    d: 'Two extra radars behind the front corners watch crossing traffic at blind intersections.',
    cones: [
      [2.05, 0.68, 0.55, 48, 40, 7.5, 0.1],
      [2.05, -0.68, 0.55, -48, 40, 7.5, 0.1],
    ],
    actors: [
      ['rider', 5.6, 5.0, -90],
      ['car', 6.4, -6.0, 90],
    ],
    parts: /^radar_corner/,
    view: { ...ahead, t: [4, 0, 0.4], w: 12, h: 8 },
  },
  {
    n: '360° View and front sensors',
    on: 'HEV only.',
    d: 'Four cameras build a top view for tight parking, with front sensors added. The Sport has the rear camera and rear sensors.',
    cones: [
      [2.25, 0, 0.52, 0, 80, 1.9, 0.5],
      [-2.2, 0, 0.7, 180, 80, 1.9, 0.65],
      [0.47, 0.93, 0.98, 90, 80, 1.7, 0.95],
      [0.47, -0.93, 0.98, -90, 80, 1.7, 0.95],
    ],
    actors: [['walker', 3.5, 1.0, 180]],
    parts: /^(camera_360|camera_rear|sonar)/,
    view: { az: 40, el: 50, t: [0, 0, 0.2], w: 7.4, h: 5.4, fov: 26 },
  },
  {
    n: 'Driver Monitoring',
    on: 'HEV only.',
    d: 'A small camera by the center screen checks that your eyes are open and on the road. The HEV also has Driver Attention Alert, which suggests a break from how you steer.',
    cones: [[0.78, 0.06, 1.02, 157, 13, 1.15, -0.02]],
    layers: { ext: 0, top: false },
    view: { az: 28, el: 26, t: [0.1, 0.1, 0.8], w: 1.9, h: 1.2, fov: 26 },
  },
];
$('adas').innerHTML = ADAS.map(
  (f, i) =>
    `<button type="button" id="a-${i}" aria-pressed="${!i}">${f.n.replace('Lane Departure Warning and ', '')}</button>`,
).join('');
// On a phone the buttons fill the space below the car, so the text about the tapped one starts out of sight. Not for a
// key press: the button that has the focus could scroll away.
const reveal = (e, id) =>
  e.detail && $(id).parentNode.scrollIntoView({ block: 'nearest', behavior: S.calm ? 'auto' : 'smooth' });
$('adas').onclick = (e) => {
  const i = [...$('adas').children].indexOf(e.target.closest('button'));
  if (i < 0) return;
  chapters.safety.pick(i);
  reveal(e, 'adasT');
};

// ---------- cabin ----------
const SPK = [
  [0.9, 0, 0.95, 'Center, 8 cm'],
  [0.56, 0.74, 0.96, 'Tweeters, 2.5 cm'],
  [0.56, -0.74, 0.96, ''],
  [0.92, 0.66, 0.47, 'Woofers in the front corners'],
  [0.92, -0.66, 0.47, ''],
  [0.655, 0.74, 0.8, 'Front doors, 8 cm'],
  [0.655, -0.74, 0.8, ''],
  [-0.54, 0.74, 0.8, 'Rear doors, 8 cm'],
  [-0.54, -0.74, 0.8, ''],
  [-1.39, 0.56, 0.94, 'Rear satellites'],
  [-1.39, -0.56, 0.94, ''],
  [-1.8, 0, 0.6, 'Subwoofer in the spare tire'],
];
const CAB = [
  {
    n: 'Driver’s seat',
    d: 'Drag to look around. The screen sits far forward and is worked from the round controller by the lever; touch works while CarPlay or Android Auto is showing.',
    layers: { ext: 1 },
    view: { eye: [-0.16, 0.37, 1.13], az: 176, el: 9, t: [0, 0, 0], w: 1, h: 1, fov: 62, lim: [-50, 60] },
    labels: [
      { at: [0.79, 0.005, 1.0], text: '10.25-inch display' },
      { at: [0.6, 0.37, 1.0], text: '7-inch gauge cluster', dy: -40 },
      { at: [0.118, 0.018, 0.6], text: 'Commander control' },
      { at: [0.545, 0, 0.74], text: 'Climate' },
      { at: [0.262, 0.012, 0.72], text: '6-speed lever' },
    ],
  },
  {
    n: 'Twelve Bose speakers',
    d: 'The bass speakers sit in the front corners of the body, above the footwells, instead of in the doors. That keeps the door panels from buzzing.',
    layers: { ext: 0, top: false, mech: (n) => /^(spare|subwoofer)$/.test(n) },
    view: { az: 145, el: 48, t: [-0.35, 0, 0.55], w: 3.6, h: 2.6 },
    labels: SPK.filter((q) => q[3]).map((q) => ({ at: q.slice(0, 3), text: q[3] })),
  },
  {
    n: 'Seven airbags',
    d: 'Two in front, one for the driver’s knees, two beside the front seats and a curtain over the windows on each side. Belts tighten first. Their gas charges make this a no-go zone for DIY work.',
    layers: { ext: 0, top: false },
    show: [
      'airbag_driver',
      'airbag_passenger',
      'airbag_knee',
      'airbag_side_l',
      'airbag_side_r',
      'airbag_curtain_l',
      'airbag_curtain_r',
    ],
    view: { az: 42, el: 28, t: [-0.2, 0, 0.75], w: 3.1, h: 1.9 },
    labels: [
      { at: [0.2, 0.37, 1.15], text: 'Driver' },
      { at: [0.35, -0.39, 1.2], text: 'Passenger' },
      { at: [0.5, 0.39, 0.52], text: 'Knee', dy: 40 },
      { at: [-0.08, 0.62, 0.7], text: 'Side', dy: 50 },
      { at: [-0.7, 0.6, 1.2], text: 'Curtain' },
    ],
  },
];
$('cab').innerHTML = CAB.map((f, i) => `<button type="button" id="c-${i}" aria-pressed="${!i}">${f.n}</button>`).join(
  '',
);
$('cab').onclick = (e) => {
  const i = [...$('cab').children].indexOf(e.target.closest('button'));
  if (i < 0) return;
  chapters.cabin.pick(i);
  reveal(e, 'cabT');
};
function screens() {
  // simple gauge and map-free display faces, drawn here so they stay sharp
  const face = (w, h, W, H, draw, at, ry, rx) => {
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    draw(c.getContext('2d'), W, H);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ map: t, toneMapped: false, alphaTest: 0.5 }),
    );
    m.rotation.order = 'YXZ';
    m.rotation.set(rx, ry, 0);
    m.position.copy(P(...at));
    S.cabinG.add(m);
  };
  const F = '"Hanken Grotesk",Arial,sans-serif';
  face(
    0.246,
    0.092,
    1230,
    460,
    (g, W, H) => {
      g.fillStyle = '#0a0c10';
      g.fillRect(0, 0, W, H);
      g.fillStyle = '#e9ecef';
      g.font = '500 34px ' + F;
      g.fillText('10:24', 40, 56);
      g.textAlign = 'right';
      g.fillText('31°C', W - 40, 56);
      ['Entertainment', 'Communication', 'Navigation', 'Information', 'Settings'].forEach((s, i) => {
        const x = 150 + i * 232;
        g.beginPath();
        g.arc(x, 220, i === 0 ? 78 : 58, 0, 7);
        g.fillStyle = i === 0 ? '#a90f1f' : '#262b33';
        g.fill();
        g.fillStyle = '#fff';
        g.textAlign = 'center';
        g.font = `600 ${i === 0 ? 60 : 46}px ` + F;
        g.fillText(s[0], x, i === 0 ? 241 : 236);
        g.font = '500 28px ' + F;
        g.fillStyle = i === 0 ? '#fff' : '#aab1ba';
        g.fillText(s, x, 356);
      });
    },
    [0.7795, 0.0038, 0.9695],
    -Math.PI / 2 - 0.122,
    -0.174,
  );
  face(
    0.3,
    0.098,
    1500,
    490,
    (g, W, H) => {
      g.ellipse(750, 332, 815, 345, 0, Math.PI, 0);
      g.lineTo(W, H);
      g.lineTo(0, H);
      g.clip();
      g.fillStyle = '#050607';
      g.fillRect(0, 0, W, H);
      const dial = (x, r, v, n, u, big) => {
        g.strokeStyle = '#5b6067';
        g.lineWidth = 5;
        g.beginPath();
        g.arc(x, 245, r, 2.36, 7.07);
        g.stroke();
        for (let i = 0; i <= n; i++) {
          const a = 2.36 + (4.71 * i) / n,
            c = Math.cos(a),
            s = Math.sin(a);
          g.strokeStyle = '#e8eaec';
          g.lineWidth = 6;
          g.beginPath();
          g.moveTo(x + c * (r - 6), 245 + s * (r - 6));
          g.lineTo(x + c * (r - 26), 245 + s * (r - 26));
          g.stroke();
          if (big) {
            g.fillStyle = '#e8eaec';
            g.font = '500 27px ' + F;
            g.textAlign = 'center';
            g.fillText(i * 20, x + c * (r - 52), 254 + s * (r - 52));
          }
        }
        const a = 2.36 + 4.71 * v;
        g.strokeStyle = '#ff3b30';
        g.lineWidth = 7;
        g.beginPath();
        g.moveTo(x, 245);
        g.lineTo(x + Math.cos(a) * (r - 34), 245 + Math.sin(a) * (r - 34));
        g.stroke();
        g.fillStyle = '#aab1ba';
        g.font = '500 28px ' + F;
        g.textAlign = 'center';
        g.fillText(u, x, big ? 350 : 340);
      };
      dial(750, 222, 0, 11, 'km/h', true);
      dial(245, 160, 0.09, 8, 'x1000 rpm');
      dial(1255, 160, 0.5, 4, 'fuel, temp');
    },
    [0.6465, 0.37, 0.9335],
    -Math.PI / 2,
    -0.244,
  );
}

// ---------- water ----------
const GAUGE = [
  [8, 'gutter'],
  [10, 'half-knee'],
  [13, 'half-tire'],
  [19, 'knee'],
  [26, 'tire'],
  [37, 'waist'],
  [45, 'chest'],
];
function gauge() {
  return FX('gauge', () => {
    const g = new THREE.Group(),
      box = (h, w, z, c) => {
        const m = new THREE.Mesh(new THREE.BoxGeometry(0.03, h, w), flat(c));
        m.position.copy(P(3.3, 0.2, z));
        g.add(m);
      };
    box(1.24, 0.07, 0.62, '#e9e7df');
    GAUGE.forEach(([i]) => box(0.014, 0.074, i * 0.0254, '#b01020'));
    return g;
  });
}
function water() {
  return FX('water', () => {
    const m = new THREE.Mesh(
      new THREE.CircleGeometry(4.6, 72),
      new THREE.ShaderMaterial({
        transparent: true,
        side: THREE.DoubleSide,
        uniforms: { t: { value: 0 } },
        vertexShader:
          'varying vec3 w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }',
        fragmentShader: `varying vec3 w; uniform float t; float n(vec2 p){ return sin(p.x*2.1+t*.9+sin(p.y*1.7-t*.6)*1.3)*.5+sin(p.y*3.3-t*1.1+sin(p.x*2.6+t*.5))*.5; }
void main(){ vec3 V=normalize(cameraPosition-w); vec2 p=w.xz; float h=n(p*1.6)+.5*n(p*4.1+3.); vec3 N=normalize(vec3(n(p*1.6+vec2(.05,0.))-n(p*1.6),7.,n(p*1.6+vec2(0.,.05))-n(p*1.6))); float f=pow(1.-max(dot(N,V),0.),3.); vec3 c=mix(vec3(.23,.17,.10),vec3(.50,.42,.32),clamp(f*.8+.06*h,0.,1.)); c+=.07*smoothstep(1.05,1.4,h); float e=1.-smoothstep(3.6,4.6,length(p)); gl_FragColor=vec4(c,(.80+.15*f)*e); }`,
      }),
    );
    m.rotation.x = -Math.PI / 2;
    m.renderOrder = 9;
    return m;
  });
}
function coding() {
  const d = $('digit').value,
    day = [
      'Friday',
      'Monday',
      'Monday',
      'Tuesday',
      'Tuesday',
      'Wednesday',
      'Wednesday',
      'Thursday',
      'Thursday',
      'Friday',
    ][+d];
  say(
    'coding',
    !d
      ? 'Pick the last digit to see the Metro Manila coding day. The plate on the car follows.'
      : st.trim === 'hev'
        ? `A plate ending in ${d} would be coded on ${day}, but hybrids are exempt, so the HEV can go out.`
        : `Ends in ${d}: the Sport is coded on ${day}, 7 to 10 AM and 5 to 8 PM, except holidays. The HEV is exempt.`,
  );
}
$('digit').onchange = () => {
  coding();
  plate();
};

// ---------- static lists ----------
$('sizes').innerHTML =
  `<tr><td></td><th scope="col">Sedan</th><th scope="col">Fastback</th></tr>` +
  [
    ['Length', 'len', 'mm'],
    ['Height', 'h', 'mm'],
    ['Trunk', 'trunk', 'L'],
    ['Most cargo', 'max', 'L'],
  ]
    .map(
      ([n, k, u]) =>
        `<tr><th scope="row">${n}</th>` +
        ['sd', 'fb'].map((b) => `<td>${CARS[b][k].toLocaleString('en-PH')} ${u}</td>`).join('') +
        '</tr>',
    )
    .join('');
$('plus').innerHTML = [
  ['Belt motor and 24-volt battery', '9 PS and 13 Nm more, smoother stop-start, 17 to 20 kg heavier'],
  ['No number coding', 'Recognized as a hybrid under the electric vehicle law'],
  ['360° cameras and front parking sensors', 'The Sport has a rear camera and rear sensors'],
  [
    'More traffic help',
    'Front cross-traffic alert, braking for rear cross traffic, traffic jam steering support, driver monitoring camera',
  ],
  ['Power passenger seat', '6-way, new for 2027'],
]
  .map(([a, b]) => `<li><b>${a}</b><span>${b}</span></li>`)
  .join('');
$('srcList').innerHTML = SOURCES.map(([t, u]) => `<li><a href="${u}" rel="noopener">${t}</a></li>`).join('');

// ---------- inputs ----------
$('lamp').oninput = (e) => current === 'light' && lamp(+e.target.value / 100);
$('seam').oninput = (e) => ready && current === 'bodies' && S.setSplit(+e.target.value / 100);
$('bend').oninput = () => current === 'cornering' && chapters.cornering.show();
$('flood').oninput = () => chapters.philippines.show();
$('engRpm').oninput = (e) => {
  $('engRpmV').textContent = e.target.value;
};
$('engDeg').oninput = (e) => {
  const c = chapters.engine;
  c.play = false;
  c.deg = +e.target.value;
  if (current === 'engine') c.run();
};
$('engPlay').onclick = () => {
  const c = chapters.engine;
  c.play = !c.play;
  c.run();
};
$('zin').onclick = () => S.zoom(0.8);
$('zout').onclick = () => S.zoom(1.25);

// ---------- scrolling ----------
// a control of a section that is in view but not active yet brings its own scene; paint and body apply to any scene
for (const n of ['input', 'click'])
  document.querySelector('.flow').addEventListener(
    n,
    (e) => {
      const id = e.isTrusted && e.target.closest('button,select,input') && e.target.closest('section').id;
      if (id && id !== 'top') {
        go(id);
        frameArea();
      }
    },
    true,
  );
const secs = [...document.querySelectorAll('.flow section')],
  links = [...document.querySelectorAll('nav a')],
  narrow = matchMedia('(max-width: 1000px) and (min-height: 481px), (max-width: 600px)'); // car above the text, as in style.css
let next = 'top',
  goT;
const mark = (id) =>
  links.forEach((a) => {
    const on = a.hash === '#' + id;
    if (on) {
      a.setAttribute('aria-current', 'true');
      const n = a.parentNode;
      n.scrollTo({ left: a.offsetLeft - n.clientWidth / 2 + a.offsetWidth / 2 });
    } else a.removeAttribute('aria-current');
  });
function go(id) {
  clearTimeout(goT);
  next = id;
  mark(id);
  if (id === current && ready === 2) return;
  const old = current;
  current = id;
  if (ready) {
    chapters[old]?.off?.();
    fxOff();
    clearActors();
    setTick(null);
    S.setPick(null);
    if (id !== 'workshop' && id !== 'cabin') S.label();
    chapters[id].on();
    ready = 2;
  }
}
// height hidden by the menu and, in narrow windows, by the car above the text, from style.css
const cover = () =>
  parseFloat(getComputedStyle(root).scrollPaddingTop) + parseFloat(getComputedStyle($('shop')).scrollMarginTop);
function at() {
  const c = cover(),
    line = narrow.matches ? c + (innerHeight - c) * 0.4 : innerHeight * 0.5;
  let best = secs[0];
  for (const s of secs) if (s.getBoundingClientRect().top <= line) best = s;
  return best.id;
}
// a chapter starts once it has been in place for a moment, so a jump along the menu does not wake every chapter it passes
function where() {
  const id = at();
  if (id === next) return;
  next = id;
  mark(id);
  clearTimeout(goT);
  goT = setTimeout(() => {
    go(id);
    frameArea();
  }, 130);
}
function frameArea() {
  const n = narrow.matches,
    W = S.stageEl.clientWidth;
  const p = secs.find((s) => s.id === current).firstElementChild.getBoundingClientRect();
  S.setFree(n ? { l: 8, r: 8, t: 10, b: 58 } : { l: Math.min(W * 0.5, p.right + 24), r: 20, t: 70, b: 56 });
  S.stageEl.style.setProperty('--gx', n ? '50%' : ((p.right + W) / 2 / W) * 100 + '%');
  S.stageEl.style.setProperty('--pr', p.right + 'px');
}
addEventListener(
  'scroll',
  () => {
    where();
    frameArea();
  },
  { passive: true },
);
addEventListener('resize', () => {
  where();
  frameArea();
});
// Chrome forgets a link to a chapter that someone follows while the page still glides to another place
addEventListener('click', (e) => {
  const link = e.target.closest('a[href^="#"]');
  if (link && !e.ctrlKey && !e.metaKey && !e.shiftKey)
    requestAnimationFrame(() => document.querySelector(link.hash).scrollIntoView());
});
// the browser puts what gets the focus in the middle of the window, which on a narrow screen is half under the car
document.querySelector('.flow').addEventListener('keyup', (e) => {
  if (e.key === 'Tab' && narrow.matches) e.target.scrollIntoView({ block: 'nearest' });
});

// ---------- keyboard way from a chapter to the car and back ----------
// The car comes before all chapters, so a plain Tab out of it would scroll back to the first one.
function skips() {
  for (const s of secs) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'skip';
    b.textContent = 'Go to the 3D view';
    b.onclick = () => S.canvas.focus();
    s.firstElementChild.prepend(b);
  }
  S.stageEl.addEventListener('keydown', (e) => {
    const last = [...S.stageEl.querySelectorAll('canvas,button')].filter((q) => q.offsetParent).at(-1);
    if (e.key !== 'Escape' && (e.key !== 'Tab' || e.shiftKey || e.target !== last)) return;
    e.preventDefault();
    $(current).querySelector('.skip').focus();
  });
}

// ---------- workshop ----------
shop.init({ layers, fade, shade, st, ready: () => !!ready, MISSING, cover });

// ---------- start ----------
export { chapters, config, go, screens };
config();
chapters.safety.pick(0);
chapters.cabin.pick(0);
// screen readers read out what the controls change; set after the first fill, which would be read out too
for (const id of ['coding', 'floodT', 'bendT']) $(id).setAttribute('role', 'status');
for (const id of ['adasT', 'cabT']) $(id).parentNode.setAttribute('role', 'status');
frameArea();
const MB = 1048576,
  total = 3.13; // shortcut: rough size for the bar, the server sends no length; update when the model grows a lot
S.load((n) => {
  $('loadText').textContent = `Loading the 3D car: ${(n / MB).toFixed(1)} MB`;
  $('loadBar').style.width = clamp(n / MB / total) * 100 + '%';
})
  .then(async () => {
    try {
      await Promise.race([document.fonts.load('700 20px "Hanken Grotesk"'), new Promise((r) => setTimeout(r, 1500))]);
    } catch {}
    ready = 1;
    shop.link();
    addPlates();
    plate();
    screens();
    lamp(0.42);
    S.look.scan = S.calm ? 1 : 0;
    config();
    current = '';
    go(at());
    frameArea();
    S.start();
    S.canvas.addEventListener('webglcontextrestored', () => S.setPaint(PAINTS[st.paint])); // draws the studio light anew
    skips();
    $('load').remove();
    window.ready = 1;
  })
  .catch((e) => {
    console.error(e);
    ready = false;
    $('loadText').textContent = 'The 3D car could not load here. The text, prices and workshop lists still work.';
    root.classList.add('nocar');
    for (const e of [$('loadBar').parentNode, S.canvas]) e.remove(); // nothing to wait for or turn
  });
