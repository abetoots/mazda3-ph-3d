// The 3D stage: loads the model, owns materials, camera, layers, labels and picking.
// Model axes: x forward, y left, z up. three.js: (x, z, -y). P(x,y,z) converts.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

export const P = (x, y, z) => new THREE.Vector3(x, z, -y);
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const V2 = THREE.Vector2,
  V3 = THREE.Vector3,
  C = THREE.Color;
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)),
  mix = (a, b, t) => a + (b - a) * t;
export const ease = (t) => t * t * (3 - 2 * t);

// ---------- renderer ----------
export const canvas = document.getElementById('gl'),
  stageEl = document.getElementById('stage'),
  labelsEl = document.getElementById('labels');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.setClearColor(0, 0);
} catch {} // a browser without WebGL: load() reports it, and the text of the page still works
export const scene = new THREE.Scene(),
  camera = new THREE.PerspectiveCamera(28, 1, 0.05, 120);
let ratio = Math.min(devicePixelRatio || 1, 2);

// a lamp on the camera, used where the car's own shell keeps the studio light out
export const flashlight = new THREE.DirectionalLight('#fff', 0);
scene.add(flashlight, flashlight.target);

// ---------- shared shader pieces ----------
// Three studio strip lights, intersected per pixel so their reflections slide over the surface as real ones do.
const L3 = (n) => ({ value: [0, 1, 2].map(n) });
const U = {
  uLc: L3(() => new V3()),
  uLa: L3(() => new V3(1, 0, 0)),
  uLb: L3(() => new V3(0, 0, 1)),
  uLp: L3(() => new THREE.Vector4(1, 0.1, 0.05, 0)),
  uGlow: { value: new C('#fff') },
  uFlake: { value: 0 },
};
export const strips = (i, c, a, b, len, wid, soft, pow) => {
  U.uLc.value[i].copy(c);
  U.uLa.value[i].copy(a);
  U.uLb.value[i].copy(b);
  U.uLp.value[i].set(len, wid, soft, pow);
};
const GLSL = `
varying vec3 vW; varying vec2 vRM; uniform vec2 uCut; uniform vec3 uLc[3], uLa[3], uLb[3], uGlow; uniform vec4 uLp[3]; uniform float uFlake;
vec3 boxes(vec3 p, vec3 r, float soft){ float s=0.; for(int i=0;i<3;i++){ vec3 n=cross(uLa[i],uLb[i]); float d=dot(r,n); if(abs(d)<1e-4) continue; float t=dot(uLc[i]-p,n)/d; if(t<=0.) continue;
 vec3 q=p+t*r-uLc[i]; float e=uLp[i].z+soft*t; s+=uLp[i].w*(1.-smoothstep(uLp[i].x-e,uLp[i].x+e,abs(dot(q,uLa[i]))))*(1.-smoothstep(uLp[i].y-e,uLp[i].y+e,abs(dot(q,uLb[i]))))*min(1.,uLp[i].y/e*1.4); } return vec3(s); }
float hash3(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }`;
export const cutAll = { value: new V2(-99, 99) };
function patch(m, { cut = cutAll, rm = false, coat = 0, spec = 1 } = {}) {
  m.vertexColors = true;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, { uCut: cut });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec2 vRM;')
      .replace(
        '#include <project_vertex>',
        '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz; vRM=uv;',
      );
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>' + GLSL)
      .replace('#include <clipping_planes_fragment>', 'if(vW.x<uCut.x||vW.x>uCut.y) discard;')
      // colors are stored as square roots so 8 bits hold dark plastics; alpha is baked ambient occlusion
      .replace('#include <color_fragment>', 'diffuseColor.rgb*=vColor.rgb*vColor.rgb; float bAO=vColor.a;')
      .replace(
        '#include <roughnessmap_fragment>',
        rm ? 'float roughnessFactor=vRM.x;' : 'float roughnessFactor=roughness;',
      )
      .replace(
        '#include <metalnessmap_fragment>',
        rm ? 'float metalnessFactor=vRM.y;' : 'float metalnessFactor=metalness;',
      )
      .replace(
        '#include <aomap_fragment>',
        `reflectedLight.indirectDiffuse*=bAO; float nv=saturate(dot(normal,geometryViewDir)); float sAO=saturate(pow(nv+bAO,exp2(-16.*roughnessFactor-1.))-1.+bAO); reflectedLight.indirectSpecular*=sAO;
#ifdef USE_CLEARCOAT
clearcoatSpecularIndirect*=sAO;
#endif`,
      )
      .replace(
        '#include <opaque_fragment>',
        `vec3 Nw=inverseTransformDirection(normal,viewMatrix), Vw=normalize(cameraPosition-vW), Rw=reflect(-Vw,Nw); float fr=pow(1.-saturate(dot(Nw,Vw)),5.);
${
  coat
    ? `outgoingLight+=boxes(vW,Rw,0.)*(.045+.9*fr)*smoothstep(.25,.7,bAO); outgoingLight+=diffuseColor.rgb*boxes(vW,Rw,.16)*.16*bAO;
if(uFlake>0.){ vec3 cell=floor(vW*1400.); float h=hash3(cell), fw=length(fwidth(vW))*1400.; outgoingLight+=diffuseColor.rgb*boxes(vW,normalize(Rw+(vec3(h,hash3(cell+7.),hash3(cell+13.))-.5)*.5),.05)*step(.86,h)*uFlake*(1.-smoothstep(.6,2.2,fw)); }`
    : `outgoingLight+=boxes(vW,Rw,roughnessFactor*.35)*mix(vec3(.04+.9*fr*pow(1.-roughnessFactor,3.)),diffuseColor.rgb,metalnessFactor)*${spec.toFixed(2)}*(1.-roughnessFactor*.7)*smoothstep(.2,.7,bAO);`
}
float edge=smoothstep(.028,0.,min(abs(vW.x-uCut.x),abs(vW.x-uCut.y))); outgoingLight=mix(outgoingLight,uGlow*1.6,edge);
#include <opaque_fragment>`,
      );
  };
  m.customProgramCacheKey = () => [rm, coat, spec].join();
  return m;
}
const Std = (o) => new THREE.MeshStandardMaterial(o),
  Phy = (o) => new THREE.MeshPhysicalMaterial(o);
export const paintMat = [];
function matSet(cut) {
  const paint = patch(Phy({ clearcoat: 1, clearcoatRoughness: 0.02, metalness: 0.6, roughness: 0.38 }), {
    cut,
    coat: 1,
  });
  paintMat.push(paint);
  return {
    paint,
    packed: patch(Std({}), { cut, rm: true }),
    wing: patch(Std({ metalness: 1, roughness: 0.14, color: '#cfd2d6' }), { cut }),
    grille: patch(Std({ metalness: 0.7, roughness: 0.38, color: '#3b3d41' }), { cut }),
    dlotrim: patch(Std({ metalness: 1, roughness: 0.2, color: '#c9ccd0' }), { cut }),
    alloy: patch(Std({ metalness: 0.9, roughness: 0.27, color: '#c4c7cc' }), { cut }),
    glass: patch(Std({ color: '#0b0f10', roughness: 0.03, transparent: true, opacity: 0.34 }), { cut, spec: 1.6 }),
    glassdark: patch(Std({ color: '#040506', roughness: 0.03, transparent: true, opacity: 0.8 }), { cut, spec: 1.6 }),
    lens: patch(Std({ color: '#dfe6ea', roughness: 0.03, transparent: true, opacity: 0.13 }), { cut, spec: 1.6 }),
    lensred: patch(Std({ color: '#74060c', roughness: 0.05, transparent: true, opacity: 0.5, emissive: '#2a0003' }), {
      cut,
      spec: 1.6,
    }),
    drl: patch(Std({ color: '#e9eef2', emissive: '#f4f8ff', emissiveIntensity: 1.5 }), { cut }),
    tail: patch(Std({ color: '#3a0206', emissive: '#ff1c20', emissiveIntensity: 2.2 }), { cut }),
    amberlens: patch(Std({ color: '#5a3208', emissive: '#ff8a10', emissiveIntensity: 0.0 }), { cut }),
    trans: patch(Std({ transparent: true, opacity: 0.62, depthWrite: false }), { cut, rm: true }),
  };
}
const cuts = { shared: { value: new V2(-99, 99) }, fb: { value: new V2(-99, 99) }, sd: { value: new V2(-99, 99) } };
const M = { shared: matSet(cuts.shared), fb: matSet(cuts.fb), sd: matSet(cuts.sd) };
export const mats = M;
export const mech = patch(Std({ side: THREE.DoubleSide }), { rm: true }),
  mechT = patch(Std({ transparent: true, opacity: 0.6, depthWrite: false }), { rm: true });
// Selected part: keeps its shading, lifted by an even glow. Everything else fades to a light shell.
export const hot = patch(Std({ side: THREE.DoubleSide, emissive: '#ff5a2a', emissiveIntensity: 0.55 }), { rm: true }),
  warm = patch(Std({ side: THREE.DoubleSide, emissive: '#ff5a2a', emissiveIntensity: 0.22 }), { rm: true });
export const traffic = patch(Std({ color: '#7f858d' }), { rm: true, spec: 0.5 }); // other cars stay plain so the Mazda3 stands out
const shellMat = (a, b, p) =>
  new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { c: { value: new C('#fff') }, k: { value: 1 }, uCut: { value: new V2(-99, 99) } },
    vertexShader:
      'varying vec3 n,v,w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; vec4 m=viewMatrix*q; v=-m.xyz; n=normalMatrix*normal; gl_Position=projectionMatrix*m; }',
    fragmentShader: `varying vec3 n,v,w; uniform vec3 c; uniform float k; uniform vec2 uCut; void main(){ if(w.x<uCut.x||w.x>uCut.y) discard; float f=pow(1.-abs(dot(normalize(n),normalize(v))),${p.toFixed(1)}); gl_FragColor=vec4(c,(${a}+${b}*f)*k);
#include <colorspace_fragment>
}`,
  });
export const ghost = shellMat(0.035, 0.42, 2.6),
  dim = shellMat(0.05, 0.5, 1.7);
// faded parts live on layer 1: only their nearest surface is drawn, then everything else goes on top
const dimDepth = dim.clone();
dimDepth.colorWrite = false;
dimDepth.depthWrite = true;
dimDepth.transparent = false;
export const faded = (m, on) => {
  m.layers.set(on ? 1 : 0);
  m.material = on ? dim : m.userData.mat;
};
function draw() {
  camera.layers.set(1);
  scene.overrideMaterial = dimDepth;
  renderer.render(scene, camera);
  scene.overrideMaterial = null;
  renderer.autoClear = false;
  renderer.render(scene, camera);
  renderer.clearDepth();
  camera.layers.set(0);
  renderer.render(scene, camera);
  renderer.autoClear = true;
}

// ---------- environment: a dark studio with one big overhead box, tinted by the page ----------
const pm = new THREE.PMREMGenerator(renderer),
  envScene = new THREE.Scene();
const envMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  uniforms: { lo: { value: new C() }, hi: { value: new C() }, k: { value: 1 } },
  vertexShader:
    'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `varying vec3 d; uniform vec3 lo,hi; uniform float k; float bx(vec2 p,vec2 c,vec2 h,float e){ vec2 q=abs(p-c)-h; return (1.-smoothstep(-e,e,q.x))*(1.-smoothstep(-e,e,q.y)); }
void main(){ vec3 r=normalize(d); vec3 c=mix(lo*.55,hi*.9,smoothstep(-.35,.25,r.y)); c=mix(c,hi*.45,smoothstep(.2,.9,r.y)); if(r.y>.02){ vec2 p=r.xz/r.y; c+=vec3(3.4)*k*bx(p,vec2(0.,0.),vec2(1.5,.55),.10); c+=vec3(1.5)*k*(bx(p,vec2(0.,-2.1),vec2(3.2,.22),.12)+bx(p,vec2(0.,2.1),vec2(3.2,.22),.12)); }
 float s=smoothstep(.0,.16,r.y)*(1.-smoothstep(.16,.42,r.y)); c+=vec3(.75)*k*s*(.35+.65*abs(r.z)); gl_FragColor=vec4(c,1.); }`,
});
envScene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), envMat));
let envRT;
export function setEnv(lo, hi, k = 1) {
  envMat.uniforms.lo.value.set(lo);
  envMat.uniforms.hi.value.set(hi);
  envMat.uniforms.k.value = k;
  const rt = pm.fromScene(envScene, 0, 0.1, 100, { size: 512 });
  scene.environment = rt.texture;
  envRT?.dispose();
  envRT = rt;
}

// ---------- scene graph ----------
export const bodyG = new THREE.Group(),
  wheelsG = new THREE.Group(),
  mechG = new THREE.Group(),
  rigG = new THREE.Group(),
  fxG = new THREE.Group(),
  carG = new THREE.Group();
carG.add(bodyG, wheelsG, mechG, rigG);
scene.add(carG, fxG);
export const node = {},
  part = {},
  ghosts = { shared: [], fb: [], sd: [] },
  wheelAt = [];
const hoodPivot = new THREE.Group();
hoodPivot.position.copy(P(1.13, 0, 0.985));
export const extG = new THREE.Group(),
  cabinG = new THREE.Group(),
  ghostG = new THREE.Group();
bodyG.add(extG, cabinG, ghostG);

export async function load(onBytes) {
  if (!renderer) throw Error('no WebGL');
  const r = await fetch('car.txt');
  if (!r.ok) throw Error('model ' + r.status);
  const rd = r.body.getReader(),
    ch = [];
  let n = 0;
  for (;;) {
    const { done, value } = await rd.read();
    if (done) break;
    ch.push(value);
    n += value.length;
    onBytes(n);
  }
  // artifact hosting serves no .glb, so the model travels as gzip in base64 text
  const s = atob(await new Blob(ch).text()),
    z = new Uint8Array(s.length);
  for (let i = 0; i < z.length; i++) z[i] = s.charCodeAt(i);
  const buf = await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  await MeshoptDecoder.ready;
  const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buf, '');
  const root = Object.fromEntries(g.scene.children.map((c) => [c.name, c]));
  const use = (o, set) =>
    o.traverse((m) => {
      if (m.isMesh) {
        m.material = set[m.material.name] || set.packed;
        if (m.material.transparent) m.renderOrder = 3;
      }
    });
  for (const c of [...root.ext.children]) {
    node[c.name] = c;
    const k = c.name === 'fb' || c.name === 'sd' ? c.name : 'shared';
    if (c.name === 'wheel') {
      use(c, M.shared);
      [
        [1.3625, 0.785],
        [1.3625, -0.785],
        [-1.3625, 0.79],
        [-1.3625, -0.79],
      ].forEach(([x, y]) => {
        const s = new THREE.Group(),
          w = c.clone();
        s.position.copy(P(x, y, 0.3255));
        if (y < 0) s.rotation.y = Math.PI;
        s.add(w);
        wheelsG.add(s);
        wheelAt.push({ s, w, side: Math.sign(y), front: x > 0 });
      });
      continue;
    }
    use(c, M[k]);
    if (c.name !== 'under')
      c.traverse((m) => {
        if (!m.isMesh || m.material === M[k].lens) return;
        const q = new THREE.Mesh(m.geometry, ghost);
        q.matrixAutoUpdate = false;
        q.userData.src = m;
        q.visible = false;
        q.renderOrder = 5;
        ghosts[k].push(q);
        ghostG.add(q);
      });
    if (c.name === 'hood') {
      hoodPivot.add(c);
      c.position.sub(hoodPivot.position);
      extG.add(hoodPivot);
    } else extG.add(c);
  }
  for (const c of [...root.cabin.children]) {
    node[c.name] = c;
    use(c, { packed: mech, trans: mechT });
    if (c.name.startsWith('airbag')) c.visible = false;
    cabinG.add(c);
  }
  for (const c of [...root.mech.children]) {
    part[c.name] = c;
    c.userData.part = c.name;
    c.traverse((m) => {
      if (m.isMesh) {
        m.userData.part = c.name;
        m.userData.mat = m.material.name === 'trans' ? mechT : mech;
        m.material = m.userData.mat;
      }
    });
    mechG.add(c);
  }
  for (const c of [...root.rig.children]) {
    node[c.name] = c;
    use(c, { packed: mech, trans: mechT });
  }
  for (const c of [...root.actors.children]) {
    node[c.name] = c;
    use(c, { packed: mech });
  }
  buildRig();
  scene.updateMatrixWorld(true);
  for (const k in ghosts) for (const q of ghosts[k]) q.matrix.copy(q.userData.src.matrixWorld);
}

// ---------- engine kinematics (same numbers as the model script) ----------
export const E = {
  X: 1.585,
  Z: 0.405,
  CY: [-0.345, -0.2535, -0.162, -0.0705],
  THROW: 0.0456,
  ROD: 0.155,
  COMP: 0.029,
  BORE: 0.04175,
  DECK: 0.6346,
  TI: (18 * Math.PI) / 180,
  fire: [0, 540, 180, 360],
};
const rig = { p: [], r: [], v: [], gas: [] };
export const gasMat = E.CY.map(
  () => new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.5, depthWrite: false }),
);
function buildRig() {
  const camZ = 0.768;
  node.crank.position.copy(P(E.X, 0, E.Z));
  node.cam_in.position.copy(P(E.X + 0.058, 0, camZ));
  node.cam_ex.position.copy(P(E.X - 0.058, 0, camZ));
  rigG.add(node.crank, node.cam_in, node.cam_ex);
  E.CY.forEach((y, i) => {
    const p = node.piston.clone(),
      r = node.rod.clone();
    rig.p.push(p);
    rig.r.push(r);
    rigG.add(p, r);
    const g = new THREE.Mesh(new THREE.CylinderGeometry(E.BORE * 0.97, E.BORE * 0.97, 1, 36), gasMat[i]);
    g.renderOrder = 4;
    rig.gas.push(g);
    rigG.add(g);
    for (const [s, n, peak] of [
      [1, 'valve_in', 470],
      [-1, 'valve_ex', 250],
    ])
      for (const o of [-0.0185, 0.0185]) {
        const v = node[n].clone(),
          sp = node.valve_spring.clone(),
          base = P(E.X + s * 0.019, y + o, E.DECK + 0.0095),
          ax = new V3(Math.sin(s * E.TI), Math.cos(E.TI), 0);
        v.rotation.z = sp.rotation.z = -s * E.TI;
        sp.position.copy(base);
        rigG.add(v, sp);
        rig.v.push({ v, base, ax, peak, i });
      }
  });
}
export const wrap = (a, m = 720) => ((a % m) + m) % m;
export const pistonZ = (a) => E.THROW * Math.cos(a) + Math.sqrt(E.ROD ** 2 - (E.THROW * Math.sin(a)) ** 2);
export function setCrank(deg) {
  const th = (deg * Math.PI) / 180;
  node.crank.rotation.z = -th;
  node.cam_in.rotation.z = node.cam_ex.rotation.z = -th / 2;
  E.CY.forEach((y, i) => {
    const a = th + (i === 1 || i === 2 ? Math.PI : 0),
      z = E.Z + pistonZ(a);
    rig.p[i].position.copy(P(E.X, y, z));
    rig.r[i].position.copy(P(E.X, y, z));
    rig.r[i].rotation.z = Math.asin((E.THROW * Math.sin(a)) / E.ROD);
    const f = wrap(deg - E.fire[i]),
      top = E.DECK + 0.01,
      bot = z + E.COMP - 0.002,
      g = rig.gas[i],
      m = gasMat[i];
    g.scale.y = Math.max(0.004, top - bot);
    g.position.copy(P(E.X, y, (top + bot) / 2));
    // stroke colors: burning, exhaust, fresh charge, squeezed charge
    const s = Math.floor(f / 180),
      t = (f % 180) / 180;
    m.color.set(['#ff8b2b', '#8c8178', '#5fa8ff', '#5fa8ff'][s]);
    if (s === 0) m.color.lerp(new C('#a2563a'), t);
    if (s === 3) m.color.lerp(new C('#c48bff'), t);
    m.opacity = [mix(0.95, 0.4, t), mix(0.4, 0.16, t), mix(0.12, 0.34, t), mix(0.34, 0.78, t)][s];
  });
  for (const q of rig.v) {
    let d = wrap(deg - E.fire[q.i] - q.peak);
    if (d > 360) d -= 720;
    const l = Math.max(0, 0.0092 * Math.exp(-((((d / 2) * Math.PI) / 180 / 0.62) ** 2)) - 0.0004);
    q.v.position.copy(q.base).addScaledVector(q.ax, -l);
  }
  invalidate();
}

// ---------- body, paint, X-ray ----------
export const look = { body: 'sd', scan: 1, split: null, hood: 0, wheels: true, onExt: null };
export function setBody(b) {
  look.body = b;
  look.split = null;
  applyExt();
}
// split: 0 = all sedan, 1 = all fastback; the seam travels along the car
export function setSplit(t) {
  look.split = t;
  applyExt();
}
export function applyExt() {
  const X0 = -2.45,
    X1 = 2.35,
    s = look.scan,
    xs = mix(X1 + 0.05, X0 - 0.05, s); // painted body from xs forward, shell behind it
  const solid = s > 0.001,
    shell = s < 0.999,
    both = look.split != null,
    xm = both ? mix(X0, 0.95, look.split) : 0,
    on = {
      shared: true,
      fb: both ? look.split > 0.001 : look.body === 'fb',
      sd: both ? look.split < 0.999 : look.body === 'sd',
    };
  cuts.shared.value.set(xs, 99);
  cuts.fb.value.set(xs, on.sd ? xm : 99); // nothing else draws the nose once the sedan is gone
  cuts.sd.value.set(both ? Math.max(xm, xs) : xs, 99);
  for (const n of ['shared', 'hood', 'fb', 'sd']) node[n].visible = solid && on[n === 'hood' ? 'shared' : n];
  for (const q of wheelAt) q.s.visible = look.wheels || q.s.position.x > xs; // they leave with the paint, not before it
  node.under.visible = solid;
  ghost.uniforms.uCut.value.set(-99, solid ? xs : 99);
  for (const k in ghosts)
    for (const q of ghosts[k])
      q.visible = shell && on[k] && !(look.hood > 0.01 && q.userData.src.parent && inside(q.userData.src, node.hood));
  hoodPivot.rotation.z = look.hood * 0.92;
  part.muffler_fb.visible = look.body === 'fb' && part.muffler_fb.userData.on;
  part.muffler_sd.visible = look.body === 'sd' && part.muffler_sd.userData.on;
  if (ground.userData.fb) ground.material.alphaMap = ground.userData[look.body];
  look.onExt?.(both ? xm : null);
  invalidate();
}
const inside = (o, r) => {
  for (; o; o = o.parent) if (o === r) return true;
  return false;
};
export function setPaint(p) {
  for (const m of paintMat) {
    m.color.setRGB(...p.c);
    m.metalness = p.metal;
    m.roughness = p.rough;
  }
  U.uFlake.value = p.flake || 0;
  ghost.uniforms.c.value.set(p.ghost);
  dim.uniforms.c.value.set(p.ghost);
  U.uGlow.value.set(p.seam || p.ghost); // must stand out from the paint
  setEnv(p.env[0], p.env[1], p.env[2] || 1);
  ground.material.color.set(p.shadow);
  ground.material.opacity = p.shadowA ?? 0.85;
  invalidate();
}
export function setTrim(body, w) {
  const bright = body === 'sd';
  for (const k in M) {
    M[k].wing.color.set(bright ? '#d5d8dc' : '#08090a');
    M[k].wing.metalness = bright ? 1 : 0;
    M[k].wing.roughness = bright ? 0.12 : 0.08;
    M[k].grille.color.set(bright ? '#3b3d41' : '#0a0b0c');
    M[k].grille.roughness = bright ? 0.38 : 0.16;
    M[k].dlotrim.color.set(bright ? '#cfd2d6' : '#08090a');
    M[k].dlotrim.metalness = bright ? 1 : 0;
  }
  M.shared.alloy.color.set(w[0]);
  M.shared.alloy.metalness = w[1];
  M.shared.alloy.roughness = w[2];
  invalidate();
}
// ---------- ground shadow ----------
export const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(6.4, 3.4),
  new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, color: '#000', opacity: 0 }),
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = 0.001;
ground.renderOrder = -1;
scene.add(ground);
const tl = new THREE.TextureLoader();
for (const k of ['fb', 'sd'])
  tl.load(`ground-${k}.webp`, (t) => {
    ground.userData[k] = t;
    if (k === look.body) {
      ground.material.alphaMap = t;
      ground.material.needsUpdate = true;
      invalidate();
    }
  });

// ---------- camera: each view says what must fit; the free area beside or above the text decides distance ----------
export const cam = {
  cur: null,
  goal: { az: 35, el: 9, t: new V3(0, 0.62, 0), w: 5, h: 1.9, fov: 24 },
  drag: { az: 0, el: 0, z: 1 },
  lim: [-4, 88],
  look: null,
};
const free = { l: 0, t: 0, r: 0, b: 0 };
export function setFree(f) {
  Object.assign(free, f);
  invalidate();
}
// little room beside or above the text, as on a phone: part names would cover the car
export const small = () => (stageEl.clientWidth - free.l - free.r) * (stageEl.clientHeight - free.t - free.b) < 200000;
export function view(v, snap) {
  cam.goal = { az: v.az, el: v.el, t: P(...v.t), w: v.w, h: v.h, fov: v.fov || 24, eye: v.eye ? P(...v.eye) : null };
  cam.lim = v.lim || [-4, 88];
  cam.drag.az = cam.drag.el = 0;
  cam.drag.z = 1;
  if (snap || calm) cam.cur = null;
  else if (cam.cur) {
    while (cam.goal.az - cam.cur.az > 180) cam.cur.az += 360;
    while (cam.goal.az - cam.cur.az < -180) cam.cur.az -= 360;
  }
  invalidate();
}
function place(dt) {
  const g = cam.goal,
    W = stageEl.clientWidth,
    H = stageEl.clientHeight,
    fw = Math.max(0.2, 1 - (free.l + free.r) / W),
    fh = Math.max(0.2, 1 - (free.t + free.b) / H),
    asp = W / H;
  const T = (f) => Math.tan((f * Math.PI) / 360),
    dist = g.eye ? 0 : Math.max(g.h / 2 / (T(g.fov) * fh), g.w / 2 / (T(g.fov) * asp * fw)) * cam.drag.z,
    fov = g.eye ? clamp(g.fov * (asp < 1 ? 1.25 : 1) * cam.drag.z, 24, 88) : g.fov;
  const want = {
    az: g.az + cam.drag.az,
    el: clamp(g.el + cam.drag.el, ...cam.lim),
    d: dist,
    fov,
    x: g.t.x,
    y: g.t.y,
    z: g.t.z,
    cx: (free.l - free.r) / 2,
    cy: (free.t - free.b) / 2,
    eye: g.eye ? 1 : 0,
  };
  if (!cam.cur || cam.cur.eye !== want.eye) cam.cur = { ...want };
  let moving = 0;
  const k = 1 - Math.exp(-dt * 5.2);
  for (const q in want) {
    const d = want[q] - cam.cur[q];
    if (Math.abs(d) > 1e-4 * (q === 'cx' || q === 'cy' ? 1e3 : 1)) {
      cam.cur[q] += d * k;
      moving = 1;
    } else cam.cur[q] = want[q];
  }
  const c = cam.cur,
    a = (c.az * Math.PI) / 180,
    e = (c.el * Math.PI) / 180,
    dir = new V3(Math.cos(e) * Math.cos(a), Math.sin(e), -Math.cos(e) * Math.sin(a)),
    t = new V3(c.x, c.y, c.z);
  if (g.eye) {
    camera.position.copy(g.eye);
    camera.lookAt(g.eye.clone().sub(dir));
  } else {
    camera.position.copy(t).addScaledVector(dir, c.d);
    if (c.el > -3.9) camera.position.y = Math.max(camera.position.y, 0.06);
    camera.lookAt(t);
  }
  camera.fov = c.fov;
  camera.aspect = asp;
  camera.near = g.eye ? 0.03 : Math.max(0.05, c.d - 9);
  camera.far = c.d + 60;
  camera.setViewOffset(W, H, -c.cx, -c.cy, W, H);
  camera.updateProjectionMatrix();
  flashlight.position.copy(camera.position);
  flashlight.target.position.copy(t);
  ground.visible = camera.position.y > 0 && look.wheels;
  return moving;
}

// ---------- labels ----------
const tags = [];
const tmp = new V3();
export function label(list) {
  labelsEl.replaceChildren();
  tags.length = 0;
  for (const q of list || []) {
    const e = document.createElement(q.go ? 'button' : 'span');
    e.className = 'tag' + (q.cls ? ' ' + q.cls : '');
    e.textContent = q.text;
    if (q.name) e.setAttribute('aria-label', q.name);
    if (q.go) {
      e.type = 'button';
      e.onclick = q.go;
    }
    const dot = document.createElement('i');
    labelsEl.append(dot, e);
    tags.push({ e, dot, p: P(...q.at), dy: q.dy ?? -34, dx: q.dx ?? 0, back: q.back });
  }
  invalidate();
}
function placeTags() {
  const W = stageEl.clientWidth,
    H = stageEl.clientHeight,
    used = [];
  for (const q of tags) {
    tmp.copy(q.p).applyMatrix4(carG.matrixWorld).project(camera);
    const x = ((tmp.x + 1) / 2) * W,
      y = ((1 - tmp.y) / 2) * H,
      off = tmp.z > 1 || x < free.l - 8 || x > W - free.r + 8 || y < 0 || y > H;
    q.e.hidden = q.dot.hidden = off;
    if (off) continue;
    const w = q.e.offsetWidth || 90,
      h = q.e.offsetHeight || 26,
      lx = clamp(x + q.dx - w / 2, free.l + 6, W - free.r - w - 6),
      wish = clamp(y + q.dy - h / 2, free.t + 4, H - free.b - h - 4),
      fits = (t) =>
        t >= free.t && t + h <= H - free.b && !used.some((r) => lx < r[2] && lx + w > r[0] && t < r[3] && t + h > r[1]),
      // the nearest gap next to another label; labels above their point go up if they can, those below it go down
      cost = (t) => Math.abs(t - wish) + ((t - wish) * (q.dy > 0 ? -1 : 1) > 0 ? H : 0),
      gaps = [wish, ...used.flatMap((r) => [r[1] - h - 3, r[3] + 3])].filter(fits),
      ly = gaps.sort((a, b) => cost(a) - cost(b))[0];
    // no room left on a small screen: the text names this part too
    if (ly === undefined) {
      q.e.hidden = q.dot.hidden = true;
      continue;
    }
    used.push([lx, ly, lx + w, ly + h]);
    q.e.style.transform = `translate(${lx.toFixed(1)}px,${ly.toFixed(1)}px)`;
    const bx = clamp(x, lx + 8, lx + w - 8),
      by = ly + h / 2 < y ? ly + h : ly,
      L = Math.hypot(x - bx, y - by),
      an = Math.atan2(y - by, x - bx);
    q.dot.style.cssText = `transform:translate(${bx.toFixed(1)}px,${by.toFixed(1)}px) rotate(${an}rad);width:${L.toFixed(1)}px`;
  }
}

// ---------- pointer and keys ----------
const ptr = new Map();
let moved = 0,
  onPick = null,
  pinch = 0;
const ray = new THREE.Raycaster();
ray.layers.enableAll(); // faded parts can be tapped too
export const setPick = (f) => {
  onPick = f;
  canvas.classList.toggle('pick', !!f);
};
const turn = (dx, dy) => {
  const s = cam.goal.eye ? -0.16 : 0.32;
  cam.drag.az -= dx * s;
  cam.drag.el += dy * s * (cam.goal.eye ? -1 : 1) * 0.8;
  cam.drag.el = clamp(cam.goal.el + cam.drag.el, ...cam.lim) - cam.goal.el;
  invalidate();
};
canvas.addEventListener('pointerdown', (e) => {
  ptr.set(e.pointerId, [e.clientX, e.clientY]);
  moved = ptr.size > 1 ? 99 : 0;
  pinch = 0;
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', (e) => {
  const p = ptr.get(e.pointerId);
  if (!p) return;
  const dx = e.clientX - p[0],
    dy = e.clientY - p[1];
  moved += Math.abs(dx) + Math.abs(dy);
  ptr.set(e.pointerId, [e.clientX, e.clientY]);
  if (ptr.size === 2) {
    const [a, b] = [...ptr.values()],
      d = Math.hypot(a[0] - b[0], a[1] - b[1]);
    if (pinch) zoom(pinch / d);
    pinch = d;
  } else turn(dx, dy);
});
for (const n of ['pointerup', 'pointercancel'])
  canvas.addEventListener(n, (e) => {
    ptr.delete(e.pointerId);
    if (n === 'pointerup' && moved < 6 && onPick) onPick(hitTest(e.clientX, e.clientY));
  });
export const zoom = (f) => {
  cam.drag.z = clamp(cam.drag.z * f, 0.22, 1.7);
  invalidate();
};
canvas.addEventListener(
  'wheel',
  (e) => {
    if (e.ctrlKey) {
      e.preventDefault();
      zoom(Math.exp(e.deltaY * 0.01));
    }
  },
  { passive: false },
);
canvas.addEventListener('keydown', (e) => {
  const k = { ArrowLeft: [-40, 0], ArrowRight: [40, 0], ArrowUp: [0, 30], ArrowDown: [0, -30] }[e.key];
  if (k) {
    turn(...k);
    e.preventDefault();
  } else if (e.key === '+' || e.key === '=') zoom(0.85);
  else if (e.key === '-') zoom(1.18);
});
export function hitTest(cx, cy) {
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new V2(((cx - r.left) / r.width) * 2 - 1, 1 - ((cy - r.top) / r.height) * 2), camera);
  const hits = ray.intersectObjects(
      Object.values(part).filter((p) => p.visible),
      true,
    ),
    h = hits.find((q) => q.object.layers.isEnabled(0)) || hits[0]; // a lit part wins over the faded ones around it
  return h ? { part: h.object.userData.part, point: h.point } : null;
}

// ---------- loop: draws only when something changed ----------
export const ticks = new Set();
let need = 2,
  last = 0,
  dt = 0,
  slow = 0;
export const invalidate = () => {
  need = Math.max(need, 2);
};
let anims = [];
export function tween(ms, fn, done) {
  if (calm || ms <= 0) {
    fn(1);
    done?.();
    return;
  }
  const a = { t0: performance.now(), ms, fn, done };
  anims.push(a);
  return a;
}
export const stop = (a) => {
  anims = anims.filter((q) => q !== a);
};
function size() {
  if (!renderer) return;
  const w = stageEl.clientWidth,
    h = stageEl.clientHeight;
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  invalidate();
}
new ResizeObserver(size).observe(stageEl);
export let frames = 0;
function frame(now) {
  requestAnimationFrame(frame);
  // at most twice the step before: the car does not jump after a single hiccup, and a slow device still keeps time
  dt = Math.min(0.5, Math.max(0.05, dt * 2), (now - last) / 1000 || 0.016);
  last = now;
  if (document.hidden) return;
  for (const a of anims.slice()) {
    const t = clamp((now - a.t0) / a.ms);
    a.fn(t);
    invalidate();
    if (t >= 1) {
      stop(a);
      a.done?.();
    }
  }
  for (const f of ticks) if (f(dt, now) !== false) invalidate();
  if (!need) return;
  need--;
  if (place(dt)) invalidate();
  draw();
  placeTags();
  frames++;
  // shortcut: one-way quality drop after 40 slow frames, raise it again if someone complains about blur
  if (dt > 0.034 && ratio > 1.01) {
    if (++slow > 40) {
      ratio = Math.max(1, ratio * 0.75);
      slow = 0;
      size();
    }
  } else slow = Math.max(0, slow - 0.5);
}
export const start = () => {
  size();
  requestAnimationFrame(frame);
};
