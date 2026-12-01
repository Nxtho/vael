// Vael: the 3D cartoon valley, the sword and everything that moves.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {mergeVertices, mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {ShaderPass} from 'three/addons/postprocessing/ShaderPass.js';
import {HorizontalTiltShiftShader} from 'three/addons/shaders/HorizontalTiltShiftShader.js';
import {VerticalTiltShiftShader} from 'three/addons/shaders/VerticalTiltShiftShader.js';
import {sfx} from './audio.js';

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const SNAP = location.search.includes('snap');   // testing: no camera easing
const $ = s => document.querySelector(s);
const root = document.documentElement;
const narrowQ = () => innerWidth < 700;
let seed = 21; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const R = (a, b) => a + (b - a) * rnd();

/* ---------------- smooth scroll + reveals + title boil ---------------- */
let lenis = null;
if (!reduce && window.Lenis) lenis = new Lenis({lerp: .085, smoothWheel: true});
document.querySelectorAll('[data-to]').forEach(a => a.addEventListener('click', e => {
  const t = $(a.dataset.to); if (!t) return; e.preventDefault();
  lenis ? lenis.scrollTo(t, {duration: 1.8}) : t.scrollIntoView({behavior: reduce ? 'auto' : 'smooth'});
}));
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) e.target.classList.add('in'); }), {threshold: .22});
document.querySelectorAll('.rv').forEach(n => io.observe(n));
const boil = $('#boilT'); let bs = 1;
if (!reduce) setInterval(() => { bs = bs % 6 + 1; boil.setAttribute('seed', bs); }, 140);

/* ---------------- renderer ---------------- */
const canvas = $('#gl');
let renderer;
try { renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'}); }
catch (e) { document.body.classList.add('ready'); $('#loader').classList.add('done'); throw e; }
const MAXDPR = Math.min(devicePixelRatio, 1.5); let DPR = MAXDPR;
renderer.setPixelRatio(DPR); renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xffd9a0, 60, 430);
const camera = new THREE.PerspectiveCamera(38, innerWidth / innerHeight, .05, 900);

const hemi = new THREE.HemisphereLight(0xffe0e8, 0x6fae78, 1.15); scene.add(hemi);
const sunL = new THREE.DirectionalLight(0xfff0d0, 2.3); scene.add(sunL); scene.add(sunL.target);
sunL.castShadow = true; sunL.shadow.mapSize.set(1536, 1536);
Object.assign(sunL.shadow.camera, {left: -34, right: 34, top: 34, bottom: -34, near: 1, far: 160});
sunL.shadow.bias = -.0006; sunL.shadow.normalBias = .04;
const rimL = new THREE.DirectionalLight(0xff9fb0, 1.0); rimL.position.set(30, 20, -40); scene.add(rimL);

/* ---------------- shared toon + ink ---------------- */
const grad = new THREE.DataTexture(new Uint8Array([88, 88, 88, 255, 176, 176, 176, 255, 255, 255, 255, 255]), 3, 1);
grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
const U = {uTime: {value: 0}, uRes: {value: new THREE.Vector2(innerWidth * DPR, innerHeight * DPR)}, uW: {value: 2.6 * DPR}};
const SWAY = `
uniform float uTime; uniform float uWind;
vec3 swayIt(vec3 p, vec3 ip){
  float h = max(p.y, 0.0);
  float ph = ip.x*.21 + ip.z*.17;
  float s = sin(uTime*1.5 + ph)*.65 + sin(uTime*2.6 + ph*1.7)*.3 + sin(uTime*.6 + ph*.3)*.4;
  return p + vec3(s, 0., s*.45) * h*h * uWind;
}`;
const toon = (color, opts = {}) => {
  const {wind: w, ...rest} = opts;
  const m = new THREE.MeshToonMaterial({color, gradientMap: grad, ...rest});
  if (w) {
    const wind = {value: w};
    m.onBeforeCompile = sh => {
      sh.uniforms.uTime = U.uTime; sh.uniforms.uWind = wind;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + SWAY)
        .replace('#include <begin_vertex>', `vec3 transformed = vec3(position);
          #ifdef USE_INSTANCING
            transformed = swayIt(transformed, vec3(instanceMatrix[3]));
          #endif`);
    };
  }
  return m;
};
const inkMats = new Map();
const ink = (wind = 0, width = 1) => {
  const key = wind + ':' + width; if (inkMats.has(key)) return inkMats.get(key);
  const m = new THREE.ShaderMaterial({
    uniforms: {uTime: U.uTime, uRes: U.uRes, uW: U.uW, uWind: {value: wind}, uK: {value: width}, uC: {value: new THREE.Color(0x2b1d3a)}},
    side: THREE.BackSide, fog: false,
    vertexShader: `uniform float uW, uK; uniform vec2 uRes; ${SWAY}
      void main(){
        vec3 p = position; vec3 n = normal;
        #ifdef USE_INSTANCING
          p = swayIt(p, vec3(instanceMatrix[3]));
          vec4 wp = instanceMatrix * vec4(p, 1.); n = mat3(instanceMatrix) * n;
        #else
          vec4 wp = vec4(p, 1.);
        #endif
        vec4 c = projectionMatrix * modelViewMatrix * wp;
        vec2 cn = (projectionMatrix * vec4(normalize(normalMatrix * n), 0.)).xy;
        float l = length(cn);
        float k = uK * clamp(22. / max(c.w, 1.), .6, 1.);   // thinner lines far away
        if (l > 1e-5) c.xy += cn / l * uW * k * 2. / uRes * c.w;
        gl_Position = c;
      }`,
    fragmentShader: `uniform vec3 uC; void main(){ gl_FragColor = vec4(uC, 1.); }`
  });
  inkMats.set(key, m); return m;
};
const hullGeo = g => {
  let h = g.clone(); for (const k in h.attributes) if (k !== 'position') h.deleteAttribute(k);
  h = mergeVertices(h, 1e-4); h.computeVertexNormals(); h.clearGroups(); return h;
};
const outline = (mesh, wind = 0, width = 1) => {
  if (mesh.isInstancedMesh) {
    const h = new THREE.InstancedMesh(hullGeo(mesh.geometry), ink(wind, width), mesh.count);
    h.instanceMatrix = mesh.instanceMatrix; h.frustumCulled = false; mesh.add(h); return h;
  }
  const h = new THREE.Mesh(hullGeo(mesh.geometry), ink(wind, width)); mesh.add(h); return h;
};
// convert a loaded glTF's materials to toon and give every mesh an ink hull
const toonify = (obj, {shadows = true, line = 1, skip = /^Tiny/} = {}) => {
  const meshes = []; obj.traverse(o => { if (o.isMesh) meshes.push(o); });
  for (const o of meshes) {
    const conv = m => toon(m.color.clone(), {name: m.name});
    o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material);
    o.castShadow = shadows; o.receiveShadow = true;
    if (!o.morphTargetInfluences && !skip.test(o.name)) outline(o, 0, line);
  }
  return meshes;
};

/* ---------------- sky ---------------- */
const skyU = {top: {value: new THREE.Color()}, mid: {value: new THREE.Color()}, hor: {value: new THREE.Color()}};
const sky = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.ShaderMaterial({
  uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
  vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 top, mid, hor; varying vec3 vP;
    void main(){ float h = vP.y; vec3 c = mix(hor, mid, smoothstep(-.02, .2, h)); c = mix(c, top, smoothstep(.2, .65, h)); gl_FragColor = vec4(c, 1.);
      #include <colorspace_fragment>
    }`
}));
sky.renderOrder = -10; scene.add(sky);
const skyGroup = new THREE.Group(); scene.add(skyGroup);   // follows the camera
const disc = (r, c, z = 0) => { const m = new THREE.Mesh(new THREE.CircleGeometry(r, 64), new THREE.MeshBasicMaterial({color: c, fog: false, depthWrite: false, transparent: true})); m.position.z = z; m.renderOrder = -9; return m; };
const sunG = new THREE.Group();
sunG.add(disc(46, 0xffe27a), disc(34, 0xffd34f, .1), disc(26, 0xfff3a8, .2));
sunG.children[0].material.opacity = .35;
skyGroup.add(sunG);
const moonG = new THREE.Group();
moonG.add(disc(15.5, 0x2b1d3a), disc(14, 0xfff4cf, .1));
[[-4, 3, 3], [5, -4, 4.2], [4.5, 6, 2]].forEach(([x, y, r]) => { const k = disc(r + .6, 0x2b1d3a, .2); k.position.set(x, y, .2); const c = disc(r, 0xf1dfae, .3); c.position.set(x, y, .3); moonG.add(k, c); });
skyGroup.add(moonG);
const placeSky = (g, az, el, d = 520) => { const v = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).multiplyScalar(d); g.position.copy(v); g.lookAt(skyGroup.position); };
// stars
const starPos = [];
for (let i = 0; i < 700; i++) { const az = R(0, 6.283), el = R(.06, 1.4); starPos.push(Math.sin(az) * Math.cos(el) * 500, Math.sin(el) * 500, -Math.cos(az) * Math.cos(el) * 500); }
const starGeo = new THREE.BufferGeometry(); starGeo.setAttribute('position', new THREE.Float32BufferAttribute(starPos, 3));
const starMat = new THREE.PointsMaterial({color: 0xfff4cf, size: 2.4 * DPR, sizeAttenuation: false, transparent: true, opacity: 0, fog: false, depthWrite: false});
const stars = new THREE.Points(starGeo, starMat); stars.renderOrder = -9; skyGroup.add(stars);

/* ---------------- ground + hills ---------------- */
const ground = new THREE.Mesh(new THREE.CircleGeometry(700, 64).rotateX(-Math.PI / 2), toon(0x5cab5a));
ground.receiveShadow = true; scene.add(ground);
const hills = [];
const HILLC = [0x63b15f, 0x58a659, 0x6dba62, 0x4f9e57];
const addHill = (x, z, rx, ry, rz, color, sh = true) => {
  const g = new THREE.SphereGeometry(1, 48, 18, 0, Math.PI * 2, 0, Math.PI / 2);
  const m = new THREE.Mesh(g, toon(color)); m.scale.set(rx, ry, rz); m.position.set(x, 0, z);
  m.receiveShadow = true; m.castShadow = sh; scene.add(m); outline(m, 0, 1.15);
  hills.push({x, z, rx, ry, rz}); return m;
};
const groundY = (x, z) => { let y = 0; for (const h of hills) { if (h.cut !== undefined && (x - h.x) * h.s + (z - h.z) * h.c > h.cut) continue; const q = 1 - ((x - h.x) / h.rx) ** 2 - ((z - h.z) / h.rz) ** 2; if (q > 0) y = Math.max(y, h.ry * Math.sqrt(q)); } return y; };
// the river runs down from the mountains, through the pond, and away to the right
const curveOf = pts => new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'centripetal');
const POND = new THREE.Vector3(-2.3, 0, -8.6);
const riverIn = curveOf([[-95, -80], [-58, -52], [-36, -33], [-22, -20], [-13, -12.5], [-8.5, -9.6], [-5.6, -8.7]]);
const riverOut = curveOf([[1.2, -8.2], [4.6, -6.9], [8.2, -4.1], [12.4, .6], [19, 7.5], [36, 17], [80, 30]]);
const riverPts = [...riverIn.getSpacedPoints(360), ...riverOut.getSpacedPoints(200)];
const distTo = (pts, x, z) => { let d = 1e9; for (let i = 0; i < pts.length; i += 2) { const p = pts[i], e = (p.x - x) ** 2 + (p.z - z) ** 2; if (e < d) d = e; } return Math.sqrt(d); };
const riverDist = (x, z) => distTo(riverPts, x, z);
// the gnomes' burrow: a hill to the right, its flat front turned to face the valley
const BUR = {x: 6.8, z: -16.2, rx: 7, ry: 4.25, rz: 7, cut: 4.05, yaw: -.3, k: 1.25};
BUR.s = Math.sin(BUR.yaw); BUR.c = Math.cos(BUR.yaw);
const burLocal = (lx, ly, lz) => new THREE.Vector3(BUR.x + lx * BUR.c + lz * BUR.s, ly, BUR.z - lx * BUR.s + lz * BUR.c);
const burLZ = (x, z) => (x - BUR.x) * BUR.s + (z - BUR.z) * BUR.c;
const DOOR = burLocal(0, 0, BUR.cut + .75 * BUR.k);
const BRIDGE_U = .14, BRIDGE = riverOut.getPointAt(BRIDGE_U);
const BTAN = riverOut.getTangentAt(BRIDGE_U), BNRM = new THREE.Vector3(-BTAN.z, 0, BTAN.x);
const BA = BRIDGE.clone().addScaledVector(BNRM, 2.9), BB = BRIDGE.clone().addScaledVector(BNRM, -2.9);
const [BNORTH, BSOUTH] = BA.distanceTo(DOOR) < BB.distanceTo(DOOR) ? [BA, BB] : [BB, BA];
// second bridge where the west road to the village crosses the river
let BRIDGE2_U = .85; { let best = 1e9; for (let u = .6; u < .99; u += .002) { const q = riverIn.getPointAt(u), d = Math.hypot(q.x + 11.3, q.z + 11.2); if (d < best) { best = d; BRIDGE2_U = u; } } }
const BRIDGE2 = riverIn.getPointAt(BRIDGE2_U), BTAN2 = riverIn.getTangentAt(BRIDGE2_U), BNRM2 = new THREE.Vector3(-BTAN2.z, 0, BTAN2.x);
const BW1 = BRIDGE2.clone().addScaledVector(BNRM2, 2.9), BW2 = BRIDGE2.clone().addScaledVector(BNRM2, -2.9);
const [BWS, BWN] = Math.hypot(BW1.x + 8.8, BW1.z + 3.4) < Math.hypot(BW2.x + 8.8, BW2.z + 3.4) ? [BW1, BW2] : [BW2, BW1];
const YARD = burLocal(0, 0, BUR.cut + 2.4), FLAGP = burLocal(4.2, 0, BUR.cut + 2.9);
const VC = new THREE.Vector3(-17, 0, -50);                       // the village, off in the distance
const VG = [VC.x + (-8.8 - VC.x) / Math.hypot(-8.8 - VC.x, -3.4 - VC.z) * 9.5, VC.z + (-3.4 - VC.z) / Math.hypot(-8.8 - VC.x, -3.4 - VC.z) * 9.5];   // where the road meets the village ring
const NODES = {D: [YARD.x, YARD.z], FLG: [FLAGP.x, FLAGP.z], M: [12.5, -23.7], V: VG, PN: [-2.2, -13.6], BN: [BNORTH.x, BNORTH.z], BS: [BSOUTH.x, BSOUTH.z], BWS: [BWS.x, BWS.z], BWN: [BWN.x, BWN.z],
  H: [1.4, -2.8], P: [-2.6, -4.1], W: [-8.8, -3.4], FL: [-6.2, 3.3], F: [1.2, 4.5], FR: [6.6, 1.7]};
// one loop round the pond (burrow, bridge, sword meadow, west, village, north road) plus the windmill spur
const EDGES = [['D', 'M', [[9.6, -8.9], [13.6, -10.6], [15.4, -16.8]]], ['D', 'PN'], ['D', 'BN'], ['BN', 'BS'], ['BS', 'H'], ['H', 'P'], ['P', 'W'],
  ['W', 'BWS'], ['BWS', 'BWN'], ['BWN', 'V', [[-14.6, -27]]], ['PN', 'V', [[-5.6, -24], [-11, -35]]]];
const EP = {}, ADJ = {}; let netPts = [];
for (const [a, b, via = []] of EDGES) {
  const A = NODES[a], B = NODES[b], mid = [(A[0] + B[0]) / 2 + R(-.9, .9), (A[1] + B[1]) / 2 + R(-.9, .9)];
  const pts = (a === 'BN' || a === 'BWS' ? [A, B] : [A, ...(via.length ? via : [mid]), B]);
  const c = curveOf(pts), sp = c.getSpacedPoints(Math.max(8, Math.round(c.getLength() * 1.6)));
  EP[a + '>' + b] = sp; EP[b + '>' + a] = [...sp].reverse();
  (ADJ[a] = ADJ[a] || []).push(b); (ADJ[b] = ADJ[b] || []).push(a);
  if (a !== 'BN') netPts = netPts.concat(sp);
}
const pathPts = netPts;
const pathDist = (x, z) => distTo(pathPts, x, z);
const nearBurrow = (x, z) => Math.hypot(x - BUR.x, z - BUR.z) < 7.8;
addHill(0, 0, 7.6, 1.1, 7.6, 0x6dba62);
// the gnomes' hill: a dome with its front sliced off flat so the burrow door can sit in it
{
  const B = BUR;
  const g = new THREE.SphereGeometry(1, 56, 22, 0, Math.PI * 2, 0, Math.PI / 2), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) if (p.getZ(i) * B.rz > B.cut) p.setZ(i, B.cut / B.rz);
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, toon(0x67b45f)); m.scale.set(B.rx, B.ry, B.rz); m.position.set(B.x, 0, B.z); m.rotation.y = B.yaw;
  m.receiveShadow = m.castShadow = true; scene.add(m); outline(m, 0, 1.15); hills.push(B);
}
const PATH_CLEAR = (x, z) => z > 0 && Math.abs(x) < 16;         // keep the camera corridor open
for (let i = 0; i < 26; i++) {
  const a = R(0, 6.283), d = R(19, 52), x = Math.sin(a) * d, z = -Math.cos(a) * d;
  if (PATH_CLEAR(x, z) || (z > 0 && d < 30)) continue;
  const rx0 = R(9, 17); if (riverDist(x, z) < rx0 + 3 || Math.hypot(x - VC.x, z - VC.z) < rx0 + 13) continue;
  addHill(x, z, R(9, 17), R(2.2, 6.5), R(8, 14), HILLC[i % 4]);
}
for (let i = 0; i < 22; i++) {
  const a = R(-1.9, 1.9) + (i % 5 === 0 ? Math.PI : 0), d = R(70, 130);
  if (riverDist(Math.sin(a) * d, -Math.cos(a) * d) < 30) continue;
  addHill(Math.sin(a) * d, -Math.cos(a) * d, R(20, 36), R(7, 15), R(14, 24), i % 2 ? 0x86c486 : 0x7cbd80, false);
}

/* ---------------- Blender scenery kit ---------------- */
let KIT = null; const kitWait = [];
const onKit = f => KIT ? f(KIT) : kitWait.push(f);
const kitParts = name => { const root = KIT.getObjectByName(name); root.updateMatrixWorld(true); const inv = root.matrixWorld.clone().invert(), by = {};
  root.traverse(o => { if (!o.isMesh) return; let g = o.geometry.clone(); for (const k in g.attributes) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
    g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld)); const mm = Array.isArray(o.material) ? o.material[0] : o.material, mn = (mm && mm.name) || 'Default';
    (by[mn] = by[mn] || {g: [], c: mm && mm.color ? mm.color.clone() : new THREE.Color(1, 1, 1)}).g.push(g); });
  return Object.entries(by).map(([n, v]) => ({name: n, color: v.c, geo: v.g.length > 1 ? mergeGeometries(v.g) : v.g[0]})); };
const NOLINE = /^(Dot|Centre|GrassTint|FlowerStem)$/;
const kitInstanced = (name, spots, scaleFn, wind, tints = {}, line = 1, shadow = true) => {
  if (!spots.length) return {};
  const mats = spots.map(p => { const sc = scaleFn(); Q.setFromAxisAngle(Yax, R(0, 6.28)); return new THREE.Matrix4().compose(V.set(p[0], p[1], p[2]), Q, Sv.set(sc, sc * R(.92, 1.1), sc)); });
  const out = {};
  for (const part of kitParts(name)) {
    const tint = tints[part.name], im = new THREE.InstancedMesh(part.geo, toon(tint ? 0xffffff : part.color, {wind}), spots.length);
    mats.forEach((m, i) => { im.setMatrixAt(i, m); if (tint) im.setColorAt(i, tint[i % tint.length]); });
    im.castShadow = shadow; im.receiveShadow = true; scene.add(im);
    if (line && !NOLINE.test(part.name)) outline(im, wind, line * (part.name === 'PetalTint' ? .5 : 1));
    out[part.name] = im;
  }
  return out;
};

/* ---------------- mountains (Blender kit) ---------------- */
const mtnSpots = [];
for (let i = 0; i < 13; i++) { const a = R(-1.3, 1.3), d = R(230, 300), h = R(38, 70), r = h * R(.5, .7); mtnSpots.push({x: Math.sin(a) * d, z: -Math.cos(a) * d, h, r, rot: R(0, 6), v: i % 2}); }
onKit(() => mtnSpots.forEach(m => { const o = KIT.getObjectByName(m.v ? 'Mountain_B' : 'Mountain_A').clone(true);
  const ms = []; o.traverse(q => { if (q.isMesh) ms.push(q); }); ms.forEach(q => { q.material = toon(q.material.color.clone(), {fog: false}); outline(q, 0, 1.4); });
  o.scale.set(m.r / .6, m.h, m.r / .6); o.position.set(m.x, -2, m.z); o.rotation.y = m.rot; scene.add(o); }));

/* ---------------- trees (instanced, swaying) ---------------- */
const blocked = (x, z) => PATH_CLEAR(x, z) || Math.hypot(x - VC.x, z - VC.z) < 15 || Math.hypot(x, z) < 7 || riverDist(x, z) < 2.8 || pathDist(x, z) < 1.3 || nearBurrow(x, z) || Math.hypot(x - POND.x, z - POND.z) < 5 || Math.hypot(x - 13, z + 25) < 6 || Math.hypot(x - 23, z + 22) < 5;
const pickSpots = (n, rMin, rMax, extra = () => false) => {
  const out = []; let guard = 0;
  while (out.length < n && guard++ < n * 40) {
    const a = R(0, 6.283), d = Math.sqrt(R(rMin * rMin, rMax * rMax)), x = Math.sin(a) * d, z = -Math.cos(a) * d;
    if (blocked(x, z) || extra(x, z)) continue; out.push([x, groundY(x, z), z]);
  }
  return out;
};
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), Sv = new THREE.Vector3(), Yax = new THREE.Vector3(0, 1, 0);
const multiInstanced = (parts, spots, scaleFn, wind) => {   // several meshes, one set of matrices
  const ims = parts.map(([geo, mat, line]) => { const im = new THREE.InstancedMesh(geo, mat, spots.length); im.receiveShadow = true; scene.add(im); im.userData.line = line; return im; });
  spots.forEach((p, i) => { const sc = scaleFn(i); Q.setFromAxisAngle(Yax, R(0, 6.28)); M4.compose(V.set(...p), Q, Sv.set(sc, sc, sc)); ims.forEach(im => im.setMatrixAt(i, M4)); });
  ims.forEach(im => { if (im.userData.line) outline(im, wind, im.userData.line); });
  return ims;
};
const instanced = (geo, mat, spots, scaleFn, wind, line = 1, shadow = true) => {
  const im = new THREE.InstancedMesh(geo, mat, spots.length);
  spots.forEach((p, i) => { const s = scaleFn(i); Q.setFromAxisAngle(Yax, R(0, 6.28)); M4.compose(V.set(...p), Q, Sv.set(s, s * R(.9, 1.15), s)); im.setMatrixAt(i, M4); });
  im.castShadow = shadow; im.receiveShadow = true; scene.add(im);
  if (line) outline(im, wind, line);
  return im;
};
// round-crowned trees (Blender kit)
const lolly = pickSpots(70, 9, 70);
const leafCols = [0x4fa35b, 0x5fb65f, 0x44975a, 0x6cbf5c].map(c => new THREE.Color(c));
onKit(() => { kitInstanced('Tree_A', lolly.filter((_, i) => i % 2), () => R(1.2, 2.1), .02, {LeafTint: leafCols}); kitInstanced('Tree_B', lolly.filter((_, i) => !(i % 2)), () => R(1.2, 2.1), .02, {LeafTint: leafCols}); });
// pines
// pines: scattered, plus two thick little forests
const forest = (cx, cz, r, n) => { const o = []; for (let k = 0; k < n * 4 && o.length < n; k++) { const a = R(0, 6.283), d = Math.sqrt(R(0, r * r)), x = cx + Math.sin(a) * d, z = cz + Math.cos(a) * d; if (!blocked(x, z)) o.push([x, groundY(x, z), z]); } return o; };
const pineSpots = [...pickSpots(70, 13, 90), ...forest(-30, -26, 13, 40), ...forest(34, -40, 12, 30), ...forest(-48, 6, 10, 20)];
const pineCols = [0x2f8a5e, 0x27794f, 0x3a9a64, 0x2d8270].map(c => new THREE.Color(c));
onKit(() => { kitInstanced('Pine_A', pineSpots.filter((_, i) => i % 3), () => R(1.3, 2.7), .015, {PineTint: pineCols}); kitInstanced('Pine_B', pineSpots.filter((_, i) => !(i % 3)), () => R(1.3, 2.7), .015, {PineTint: pineCols}); });

/* ---------------- grass + flowers (instanced, swaying) ---------------- */
const grassSpots = [];
const GN = narrowQ() ? 3500 : 6500;
{ let g = 0; while (grassSpots.length < GN && g++ < GN * 12) {
  const near = grassSpots.length < GN * .72, a = R(0, 6.283), d = near ? Math.sqrt(R(4, 900)) : Math.sqrt(R(900, 3200)), x = Math.sin(a) * d, z = -Math.cos(a) * d;
  if (Math.hypot((x - POND.x) / 1.25, z - POND.z) < 3.7 || (z > 7.5 && Math.abs(x) < 8) || riverDist(x, z) < 1.75 || pathDist(x, z) < .8 || Math.hypot(x - DOOR.x, z - DOOR.z) < 2.2) continue; grassSpots.push([x, groundY(x, z), z]); } }
const gCols = [0x3f9a50, 0x4aa857, 0x358a48, 0x57b45c].map(c => new THREE.Color(c));
onKit(() => kitInstanced('Grass', grassSpots, () => R(.85, 1.45), 1.1, {GrassTint: gCols}, 0, false));
const flowerSpots = grassSpots.filter(() => rnd() < .05);
const fCols = [0xffffff, 0xff9fb0, 0xffffff, 0xc9a7ff, 0xffe08a, 0x9fd8ff].map(c => new THREE.Color(c));
onKit(() => kitInstanced('Flower', flowerSpots, () => R(.8, 1.15), .9, {PetalTint: fCols}, .8));
// rocks
/* ---------------- river: sandy banks, ink edge, flowing toon water ---------------- */
const ribbon = (pts, width, lift, mat, both = true) => {
  const pos = [], uv = [], idx = []; let dist = 0;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], q = pts[Math.min(i + 1, pts.length - 1)], o = pts[Math.max(i - 1, 0)];
    const tx = q.x - o.x, tz = q.z - o.z, l = Math.hypot(tx, tz) || 1, nx = -tz / l, nz = tx / l;
    if (i) dist += Math.hypot(p.x - pts[i - 1].x, p.z - pts[i - 1].z);
    for (const s of [-1, 1]) { const x = p.x + nx * width / 2 * s, z = p.z + nz * width / 2 * s; const gy = groundY(x, z), sl = Math.hypot(groundY(x + .2, z) - gy, groundY(x, z + .2) - gy) / .2; pos.push(x, gy + lift + Math.min(.3, sl * sl * .06), z); /* a touch more lift on steep bits (hill rims) so the strip doesn't tear into the slope */ uv.push((s + 1) / 2, dist); }
    if (i < pts.length - 1) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  if (both) mat.side = THREE.DoubleSide;   // strips are built facing down; double-siding makes them show
  const m = new THREE.Mesh(g, mat); m.receiveShadow = true; scene.add(m); return m;
};
const offsetMat = (m, f) => { m.polygonOffset = true; m.polygonOffsetFactor = f; m.polygonOffsetUnits = f; return m; };
// the river: ONE strip that does water in the middle and soft sandy banks that fade into the grass
// (it used to be three stacked strips: sand, ink, water. they fought each other and the whole thing was culled anyway)
const riverU = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {uTime: {value: 0}, uLight: {value: 1}, uPond: {value: new THREE.Vector4(POND.x, POND.z, 3.9, 3.1)}}]);
riverU.uTime = U.uTime;
const riverMat = offsetMat(new THREE.ShaderMaterial({uniforms: riverU, fog: true, transparent: true, depthWrite: false, side: THREE.DoubleSide,
  vertexShader: `varying vec2 vUv; varying vec2 vW;
    #include <fog_pars_vertex>
    void main(){ vUv = uv; vec4 wp = modelMatrix * vec4(position, 1.); vW = wp.xz; vec4 mvPosition = viewMatrix * wp; gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
    }`,
  fragmentShader: `uniform float uTime, uLight; uniform vec4 uPond; varying vec2 vUv; varying vec2 vW;
    #include <fog_pars_fragment>
    float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
    void main(){
      float e = abs(vUv.x - .5) * 2. + (n(vW * .7) - .5) * .16 + (n(vW * 2.3) - .5) * .08;
      // banks: wet sand by the water, dry sand, then grass creeping in
      vec3 sand = mix(vec3(.88, .79, .6), vec3(.8, .7, .5), n(vW * 3.));
      sand = mix(vec3(.62, .53, .4), sand, smoothstep(.56, .7, e));
      sand = mix(sand, vec3(.38, .65, .34), smoothstep(.78, .98, e) * .8);
      // water
      float cen = clamp(1. - e / .54, 0., 1.);
      vec3 w = mix(vec3(.42, .82, .9), vec3(.17, .55, .75), smoothstep(.05, .75, cen));
      float f1 = fract(vUv.y * .32 - uTime * .55 + sin(vUv.x * 7. + vUv.y * .7) * .09);
      float f2 = fract(vUv.y * .21 - uTime * .38 + .5 + cos(vUv.x * 5. - vUv.y * .5) * .1);
      w = mix(w, vec3(.86, .97, 1.), (step(.9, f1) + step(.93, f2) * .7) * smoothstep(.12, .45, cen) * .7);
      float foam = smoothstep(.22, .0, cen) * (.55 + .45 * sin(vUv.y * 2.6 + uTime * 3.));
      w = mix(w, vec3(1.), clamp(foam, 0., 1.) * .8);
      float isW = smoothstep(.56, .5, e);
      vec3 c = mix(sand, w, isW);
      c = mix(c, vec3(.17, .12, .23), smoothstep(.035, 0., abs(e - .545)) * .55);   // a soft toon edge where water meets sand
      float a = smoothstep(1.02, .78, e);
      vec2 q = (vW - uPond.xy) / uPond.zw; a *= smoothstep(.82, 1.08, dot(q, q));      // melt into the pond instead of painting over it
      gl_FragColor = vec4(c * uLight, a);
      #include <fog_fragment>
      #include <colorspace_fragment>
    }`}), -6);
const riverParts = [riverIn.getSpacedPoints(360), riverOut.getSpacedPoints(200)];
for (const pts of riverParts) ribbon(pts, 4.4, .05, riverMat);
// soft dirt for the paths: patchy colour, a few pebbles, edges that wobble and fade into the grass (no ink outline)
const pathU = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {uLight: {value: 1}}]);
const dirtMat = () => offsetMat(new THREE.ShaderMaterial({uniforms: pathU, fog: true, transparent: true, depthWrite: false,
  vertexShader: `varying vec2 vUv; varying vec2 vW;
    #include <fog_pars_vertex>
    void main(){ vUv = uv; vec4 wp = modelMatrix * vec4(position, 1.); vW = wp.xz; vec4 mvPosition = viewMatrix * wp; gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
    }`,
  fragmentShader: `uniform float uLight; varying vec2 vUv; varying vec2 vW;
    #include <fog_pars_fragment>
    float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
    void main(){
      float big = n(vW * .9), mid = n(vW * 3.1), fine = n(vW * 9.);
      float e = abs(vUv.x - .5) * 2. + (big - .5) * .45 + (mid - .5) * .25;
      float a = smoothstep(1.02, .5, e);
      vec3 dirt = mix(vec3(.76, .57, .36), vec3(.62, .44, .27), smoothstep(.3, .8, mid));
      dirt = mix(dirt, vec3(.84, .68, .47), smoothstep(.55, .9, fine) * .45);
      dirt = mix(dirt, vec3(.36, .64, .33), smoothstep(.55, .95, e) * .7);               // grass creeping in at the edges
      float peb = step(.965, h(floor(vW * 7.))) * smoothstep(.75, .3, e);                 // the odd pebble
      dirt = mix(dirt, vec3(.86, .84, .8), peb * .8);
      gl_FragColor = vec4(dirt * uLight, a * .97);
      #include <fog_fragment>
      #include <colorspace_fragment>
    }`}), -5);
// dirt path from the burrow to the sword hill
for (const [a, b] of EDGES) { if (a === 'BN' || a === 'BWS') continue; const sp = EP[a + '>' + b];
  ribbon(sp, 1.45, .04, dirtMat()); }

/* ---------------- bushes and toadstools ---------------- */
const bushSpots = [...pickSpots(40, 8, 55), ...riverPts.filter((_, i) => i % 17 === 5).map(p => { const a = R(0, 6.28); return [p.x + Math.cos(a) * 3.4, 0, p.z + Math.sin(a) * 3.4]; }).filter(([x, , z]) => !blocked(x, z)).map(([x, , z]) => [x, groundY(x, z), z])];
const bCols = [0x4fa35b, 0x5cb85e, 0x3f9255, 0x6cbf5c].map(c => new THREE.Color(c));
onKit(() => kitInstanced('Bush', bushSpots, () => R(.8, 1.4), .02, {BushTint: bCols}));
const toadSpots = [];
for (let k = 0; k < 400 && toadSpots.length < 34; k++) {
  const near = toadSpots.length < 14, a = R(0, 6.28), d = near ? R(1.5, 4.5) : R(9, 40), x = (near ? DOOR.x : 0) + Math.cos(a) * d, z = (near ? DOOR.z + 1.5 : 0) + Math.sin(a) * d;
  if (riverDist(x, z) < 2.2 || pathDist(x, z) < .9 || Math.hypot(x - DOOR.x, z - DOOR.z) < 1.6 || (z > 7.5 && Math.abs(x) < 8) || (nearBurrow(x, z) && burLZ(x, z) < BUR.cut + .2) || Math.hypot((x - POND.x) / 1.25, z - POND.z) < 4.2) continue;
  toadSpots.push([x, groundY(x, z), z]);
}
onKit(() => kitInstanced('Toadstool', toadSpots, () => R(.85, 1.5), 0, {}, .7));

const rocks = pickSpots(16, 8, 50);
onKit(() => { kitInstanced('Rock_A', rocks.filter((_, i) => i % 2), () => R(.6, 1.5), 0); kitInstanced('Rock_B', rocks.filter((_, i) => !(i % 2)), () => R(.6, 1.5), 0); });

/* ---------------- pond with ripples and lily pads ---------------- */
const pond = new THREE.Group(); pond.position.set(POND.x, groundY(POND.x, POND.z) + .03, POND.z); scene.add(pond);
const pondShape = new THREE.Shape(); for (let i = 0; i <= 40; i++) { const a = i / 40 * 6.283, r = 3.1 + Math.sin(a * 3) * .25 + Math.cos(a * 2) * .2; const x = Math.cos(a) * r * 1.25, y = Math.sin(a) * r; i ? pondShape.lineTo(x, y) : pondShape.moveTo(x, y); }
const pondInk = new THREE.Mesh(new THREE.ShapeGeometry(pondShape).rotateX(-Math.PI / 2).scale(1.06, 1, 1.07), new THREE.MeshBasicMaterial({color: 0x2b1d3a}));
const waterU = {uTime: U.uTime, uLight: {value: 1}};
const water = new THREE.Mesh(new THREE.ShapeGeometry(pondShape).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({uniforms: waterU, fog: false,
  vertexShader: `varying vec2 vP; void main(){ vP = position.xz; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform float uTime, uLight; varying vec2 vP;
    void main(){
      float r = length(vP / vec2(3.9, 3.35));
      vec3 deep = vec3(.16, .52, .72), shallow = vec3(.42, .82, .9);
      vec3 c = mix(deep, shallow, smoothstep(.15, .85, r));
      float n = sin(vP.x*2.2 + uTime*.9) * sin(vP.y*2.8 - uTime*.7) + .5*sin((vP.x - vP.y)*3.4 + uTime*1.3);
      c = mix(c, vec3(.85, .97, 1.), step(.86, n*.5 + .5) * .55);
      float foam = smoothstep(.78, .9, r) * (.55 + .45 * sin(atan(vP.y, vP.x)*16. + uTime*2.));
      c = mix(c, vec3(1.), clamp(foam, 0., 1.) * .85);
      gl_FragColor = vec4(c * uLight, 1.);
      #include <colorspace_fragment>
    }`})); water.position.y = .02; water.receiveShadow = true;
pond.add(pondInk, water);
const ripples = [];
for (let i = 0; i < 4; i++) { const r = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({color: 0xd9f6ff, transparent: true})); r.position.set(R(-1.5, 1.5), .05, R(-1, 1)); r.userData.t = i / 4; pond.add(r); ripples.push(r); }
for (let i = 0; i < 4; i++) { const lp = new THREE.Mesh(new THREE.CircleGeometry(.42, 20, .3, 5.8).rotateX(-Math.PI / 2), toon(0x4fa35b)); lp.position.set(R(-2.4, 2.4), .06, R(-1.6, 1.6)); pond.add(lp); outline(lp, 0, .6); }

/* ---------------- little house ---------------- */
{
  const hx = 23, hz = -22, hy = groundY(hx, hz), g = new THREE.Group(); g.position.set(hx, hy - .1, hz); g.rotation.y = .5;
  const add = (geo, c, x, y, z) => { const m = new THREE.Mesh(geo, toon(c)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; g.add(m); outline(m); return m; };
  add(new THREE.BoxGeometry(2.6, 2, 2.2), 0xf2c9a0, 0, 1, 0);
  add(new THREE.ConeGeometry(2.2, 1.6, 4).rotateY(Math.PI / 4), 0xd9606f, 0, 2.8, 0);
  add(new THREE.BoxGeometry(.6, 1.1, .1), 0x7a4bd1, 0, .55, 1.12);
  add(new THREE.BoxGeometry(.55, .5, .1), 0xffe08a, .85, 1.25, 1.12);
  add(new THREE.BoxGeometry(.35, 1, .35), 0xc97b52, .7, 3.1, -.3);
  scene.add(g);
}

/* ---------------- clouds: two-tone puffs ---------------- */
const clouds = [];
const cloudMat = new THREE.MeshToonMaterial({gradientMap: grad, vertexColors: true, fog: false});
const cloudSpots = [];
for (let i = 0; i < 16; i++) { const a = R(-1.5, 1.5) + (i % 5 === 0 ? Math.PI : 0), d = R(140, 260); cloudSpots.push({x: Math.sin(a) * d, y: R(50, 90), z: -Math.cos(a) * d, s: R(1.2, 2.0), v: R(.6, 1.6), k: i % 3}); }
onKit(() => {
  const lav = new THREE.Color(0xb9b5e8), mid = new THREE.Color(0xd9d4f6), cream = new THREE.Color(0xfff1c9), c = new THREE.Color();
  const geos = ['Cloud_A', 'Cloud_B', 'Cloud_C'].map(n => { const g = (kitParts(n).find(p => p.name === 'Cloud') || kitParts(n)[0]).geo, pos = g.attributes.position, col = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) { const y = pos.getY(i); c.copy(cream).lerp(mid, THREE.MathUtils.smoothstep(y, -1.4, .2)).lerp(lav, THREE.MathUtils.smoothstep(y, 1.2, 4.5)); col.set([c.r, c.g, c.b], i * 3); }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3)); return g; });
  for (const cs of cloudSpots) { const m = new THREE.Mesh(geos[cs.k], cloudMat); outline(m, 0, 2.2); m.position.set(cs.x, cs.y, cs.z); m.scale.setScalar(cs.s); m.userData.v = cs.v; scene.add(m); clouds.push(m); }
});

/* ---------------- petals in the wind ---------------- */
const PN = reduce ? 0 : 45;
// leaf shape: pointed oval with a little stem
const leafShape = new THREE.Shape(); leafShape.moveTo(0, -.1); leafShape.quadraticCurveTo(.075, -.02, 0, .11); leafShape.quadraticCurveTo(-.075, -.02, 0, -.1); leafShape.lineTo(.006, -.135); leafShape.lineTo(-.004, -.1);
const petalGeo = new THREE.ShapeGeometry(leafShape, 6);
const petals = new THREE.InstancedMesh(petalGeo, new THREE.MeshBasicMaterial({side: THREE.DoubleSide, fog: false}), Math.max(PN, 1));
petals.frustumCulled = false; petals.count = PN; if (PN) scene.add(petals);
const pData = [];
const pCols = [0x7cb85a, 0xa8c35a, 0x5e9e4a, 0xe0a33c, 0xc9773a, 0xb9c45a].map(c => new THREE.Color(c));
for (let i = 0; i < PN; i++) { pData.push({p: new THREE.Vector3(R(-30, 30), R(1, 12), R(-30, 15)), r: new THREE.Euler(R(0, 6), R(0, 6), R(0, 6)), w: R(.6, 1.4), s: R(1.2, 1.9)}); petals.setColorAt(i, pCols[i % pCols.length]); }

/* ---------------- fireflies ---------------- */
const FN = 50, fPos = new Float32Array(FN * 3), fBase = [];
for (let i = 0; i < FN; i++) { const x = R(-28, 28), z = R(-30, 14); fBase.push([x, groundY(x, z) + R(.4, 3), z, R(0, 6)]); }
const ffGeo = new THREE.BufferGeometry(); ffGeo.setAttribute('position', new THREE.BufferAttribute(fPos, 3));
const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,200,1)'); r.addColorStop(.3, 'rgba(255,240,120,.7)'); r.addColorStop(1, 'rgba(255,240,120,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); return t; })();
const ffMat = new THREE.PointsMaterial({size: .55, map: glowTex, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false});
scene.add(new THREE.Points(ffGeo, ffMat));

/* ---------------- sword ---------------- */
const rig = new THREE.Group(), spin = new THREE.Group(), bob = new THREE.Group();
const SWORD = new THREE.Vector3(0, 3.9, 0);
rig.position.copy(SWORD); scene.add(rig); rig.add(spin); spin.add(bob);
const S = 4.0, MID = .24, SC = S / 3;
const spriteTex = draw => { const c = document.createElement('canvas'); c.width = c.height = 128; draw(c.getContext('2d'), 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
const haloTex = spriteTex((g, s) => { const r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2); r.addColorStop(0, 'rgba(140,255,236,.95)'); r.addColorStop(.35, 'rgba(47,224,198,.45)'); r.addColorStop(1, 'rgba(47,224,198,0)'); g.fillStyle = r; g.fillRect(0, 0, s, s); });
const starTex = spriteTex((g, s) => { const c = s / 2, R0 = s * .46; g.beginPath(); g.moveTo(c, c - R0); g.quadraticCurveTo(c, c, c + R0, c); g.quadraticCurveTo(c, c, c, c + R0); g.quadraticCurveTo(c, c, c - R0, c); g.quadraticCurveTo(c, c, c, c - R0); g.closePath(); g.lineJoin = 'round'; g.lineWidth = s * .07; g.strokeStyle = '#2b1d3a'; g.stroke(); g.fillStyle = '#fff6c4'; g.fill(); });
// engraving decal
const eCan = document.createElement('canvas'); eCan.width = 1024; eCan.height = 128;
const eTex = new THREE.CanvasTexture(eCan); eTex.colorSpace = THREE.SRGBColorSpace; eTex.anisotropy = 8;
const drawName = name => {
  const g = eCan.getContext('2d'); g.clearRect(0, 0, 1024, 128);
  if (name) { let fs = 96; g.font = `800 ${fs}px Gluten, cursive`; while (g.measureText(name).width > 940 && fs > 30) { fs -= 4; g.font = `800 ${fs}px Gluten, cursive`; }
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = 'rgba(255,255,255,.85)'; g.fillText(name, 512, 68); g.fillStyle = '#3a3f86'; g.fillText(name, 512, 63); }
  eTex.needsUpdate = true;
};
const decal = new THREE.Mesh(new THREE.PlaneGeometry(.40, .05), new THREE.MeshBasicMaterial({map: eTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, fog: false}));
decal.rotation.z = Math.PI / 2; decal.position.set(0, .36, .0102);
const gemMats = [], gems = []; let halo = null;
// soft shadow blob under the floating sword
const blob = new THREE.Mesh(new THREE.CircleGeometry(1, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({color: 0x2b1d3a, transparent: true, opacity: .18, depthWrite: false}));
blob.position.set(0, groundY(0, 0) + .04, 0); scene.add(blob);
const pillarTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 256; const g = c.getContext('2d');
  const h = g.createLinearGradient(0, 0, 64, 0); h.addColorStop(0, 'rgba(160,255,240,0)'); h.addColorStop(.5, 'rgba(200,255,246,1)'); h.addColorStop(1, 'rgba(160,255,240,0)');
  g.fillStyle = h; g.fillRect(0, 0, 64, 256); g.globalCompositeOperation = 'destination-in';
  const v = g.createLinearGradient(0, 0, 0, 256); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(.3, 'rgba(0,0,0,1)'); v.addColorStop(.75, 'rgba(0,0,0,1)'); v.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = v; g.fillRect(0, 0, 64, 256); return new THREE.CanvasTexture(c); })();
const pillar = new THREE.Sprite(new THREE.SpriteMaterial({map: pillarTex, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false, opacity: .3}));
pillar.scale.set(1.6, 7.5, 1); pillar.position.set(0, 0, -.25);
const ringTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); const r = g.createRadialGradient(128, 128, 40, 128, 128, 128);
  r.addColorStop(0, 'rgba(47,224,198,0)'); r.addColorStop(.62, 'rgba(120,255,232,.9)'); r.addColorStop(.72, 'rgba(47,224,198,.35)'); r.addColorStop(1, 'rgba(47,224,198,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c); })();
const ring = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({map: ringTex, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false}));
ring.position.set(0, groundY(0, 0) + .06, 0); scene.add(ring);

/* ---------------- sparkles ---------------- */
const sparks = [];
for (let i = 0; i < 30; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: starTex, transparent: true, depthWrite: false, fog: false})); s.userData = {life: 0, dur: 1, size: .1, burst: false, v: new THREE.Vector3()}; s.visible = false; scene.add(s); sparks.push(s); }
const _v = new THREE.Vector3();
const spawn = (pos, burst = false) => { const s = sparks.find(q => !q.visible); if (!s) return; s.visible = true; s.position.copy(pos);
  Object.assign(s.userData, {life: 0, dur: burst ? .9 : 1.1 + Math.random() * .8, size: (burst ? .15 : .09) + Math.random() * .1, burst});
  s.userData.v.set((Math.random() - .5) * 2, Math.random() * 1.6 + .3, (Math.random() - .5)).multiplyScalar(burst ? 1.4 : .12); s.material.rotation = Math.random() * 3; };

/* ---------------- loading ---------------- */
const manager = new THREE.LoadingManager();
manager.onProgress = (u, l, t) => { $('#lbar').style.width = (l / t * 100) + '%'; };
let loaded = false;
manager.onLoad = () => { loaded = true; $('#lbar').style.width = '100%'; $('#ltext').textContent = 'Ready';
  setTimeout(() => { $('#loader').classList.add('done'); document.body.classList.add('ready'); introT = 0; setTimeout(() => { $('#loader').style.display = 'none'; }, 1000); }, 300); };
manager.onError = u => console.error('failed', u);
const loader = new GLTFLoader(manager); loader.setMeshoptDecoder(MeshoptDecoder);
// models ship meshopt-compressed and quantized; turn attributes back into plain floats so the shaders and geometry tools behave
const dequant = root => root.traverse(o => { if (!o.isMesh || o.geometry.userData.deq) return; const g = o.geometry; g.userData.deq = true;
  for (const k of Object.keys(g.attributes)) { const a = g.attributes[k]; if (a.array instanceof Float32Array && !a.normalized && !a.isInterleavedBufferAttribute) continue;
    const n = a.count, sz = a.itemSize, arr = new Float32Array(n * sz), get = [a.getX, a.getY, a.getZ, a.getW];
    for (let i = 0; i < n; i++) for (let c = 0; c < sz; c++) arr[i * sz + c] = get[c].call(a, i);
    g.setAttribute(k, new THREE.BufferAttribute(arr, sz)); } });
const mixers = [];
// The artifact host blocks fetch() of data: URIs, so rebuild each glTF JSON as an in-memory GLB and parse it directly.
const loadModel = (url, onLoad) => {
  manager.itemStart(url);
  const fail = e => { console.error('model failed', url, e); manager.itemError(url); manager.itemEnd(url); };
  fetch(url).then(r => r.json()).then(j => {
    const bin = Uint8Array.from(atob(j.buffers[0].uri.split(',')[1]), c => c.charCodeAt(0)); delete j.buffers[0].uri;
    const enc = new TextEncoder().encode(JSON.stringify(j)), jl = (enc.length + 3) & ~3, bl = (bin.length + 3) & ~3;
    const out = new ArrayBuffer(28 + jl + bl), dv = new DataView(out), u8 = new Uint8Array(out);
    dv.setUint32(0, 0x46546C67, true); dv.setUint32(4, 2, true); dv.setUint32(8, out.byteLength, true);
    dv.setUint32(12, jl, true); dv.setUint32(16, 0x4E4F534A, true); u8.set(enc, 20); u8.fill(0x20, 20 + enc.length, 20 + jl);
    dv.setUint32(20 + jl, bl, true); dv.setUint32(24 + jl, 0x004E4942, true); u8.set(bin, 28 + jl);
    loader.parse(out, '', g => { try { dequant(g.scene); onLoad(g); } catch (e) { console.error(e); } manager.itemEnd(url); }, fail);
  }).catch(fail);
};

loadModel('scenery.json', gltf => { KIT = gltf.scene; KIT.updateMatrixWorld(true); kitWait.splice(0).forEach(f => { try { f(KIT); } catch (e) { console.error(e); } }); });
loadModel('sword.json', gltf => {
  const model = gltf.scene; model.scale.setScalar(S); model.position.y = -MID * S;
  const meshes = []; model.traverse(o => { if (o.isMesh) meshes.push(o); });
  for (const o of meshes) {
    const src = Array.isArray(o.material) ? o.material : [o.material];
    const t = src.map(m => { const g = /Gem/i.test(m.name); const tm = toon(m.color.clone()); if (g) { tm.emissive = new THREE.Color(0x19c9b0); tm.emissiveIntensity = .35; gemMats.push(tm); } return tm; });
    o.material = Array.isArray(o.material) ? t : t[0];
    o.castShadow = true;
    if (/Gem/i.test(src[0].name)) gems.push(o);
    outline(o, 0, 1.75);
  }
  for (const z of [1, -1]) { const h = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 10), new THREE.MeshBasicMaterial({color: 0xffffff, fog: false})); h.scale.set(.0075, .0042, .002); h.position.set(-.011, .011, z * .0318); h.rotation.z = .6; model.add(h); }
  model.add(decal);
  halo = new THREE.Sprite(new THREE.SpriteMaterial({map: haloTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false}));
  halo.scale.setScalar(.75); halo.position.set(0, -MID * S, 0); bob.add(halo);
  bob.add(pillar);
  bob.add(model);
});

// Blender-animated props
const playAll = (obj, clips, speed = 1, offset = 0) => { const mx = new THREE.AnimationMixer(obj); clips.forEach(c => { const a = mx.clipAction(c); a.timeScale = speed; a.play(); a.time = offset * c.duration; }); mixers.push(mx); return mx; };
const birds = [];
const flock = (file, flocks, scale, speed, line = .9) => loadModel(file, gltf => {
  toonify(gltf.scene, {shadows: false, line});
  flocks.forEach(f => { const a0 = R(0, 6.28);
    for (let i = 0; i < f.n; i++) {
      const b = gltf.scene.clone(true); b.scale.setScalar(R(...scale)); scene.add(b); playAll(b, gltf.animations, R(...speed), R(0, 1));
      birds.push({o: b, f, a: a0 - i * .09 * Math.sign(f.w), dx: (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (f.gap || 1.6), dy: R(-.5, .5), ph: R(0, 6)});
    } });
});
flock('bird.json', [{c: [-30, 20, -70], r: 40, w: .06, n: 3, gap: 1}], [.5, .62], [1.2, 1.7], .55);
flock('robin.json', [{c: [18, 11, -30], r: 18, w: -.1, n: 2, gap: 1}], [.5, .62], [1.3, 1.8], .55);
flock('finch.json', [{c: [12, 9, -18], r: 11, w: .2, n: 3, gap: .7}], [.5, .6], [1.8, 2.4], .5);
flock('gull.json', [{c: [-20, 24, -30], r: 42, w: .05, n: 2, gap: 2.2}], [.72, .85], [.6, .8], .7);
let burrowGlass = [];
loadModel('burrow.json', gltf => {
  const b = gltf.scene; b.position.copy(burLocal(0, 0, BUR.cut - .05)); b.rotation.y = BUR.yaw; b.scale.setScalar(BUR.k); burrowMeshes = toonify(b); scene.add(b);
  // small yellow SHOP sign fixed to the hill face, right above the round door
  { const w = .98, h = .4, r = .1, sh = new THREE.Shape(); sh.moveTo(-w / 2 + r, -h / 2); sh.lineTo(w / 2 - r, -h / 2); sh.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r); sh.lineTo(w / 2, h / 2 - r); sh.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2);
    sh.lineTo(-w / 2 + r, h / 2); sh.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r); sh.lineTo(-w / 2, -h / 2 + r); sh.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2);
    const geo = new THREE.ExtrudeGeometry(sh, {depth: .06, bevelEnabled: true, bevelThickness: .015, bevelSize: .015, bevelSegments: 2, curveSegments: 6});
    const sign = new THREE.Mesh(geo, toon(0xf6c445)); sign.position.set(0, 2.25, .03); sign.castShadow = true; b.add(sign); outline(sign, 0, 1.1);
    const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 512; c.height = 208; g.fillStyle = '#2b1d3a'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '800 150px Gluten, cursive'; g.fillText('SHOP', 256, 112);
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
    const txt = new THREE.Mesh(new THREE.PlaneGeometry(.86, .35), new THREE.MeshBasicMaterial({map: tx, transparent: true, depthWrite: false})); txt.position.set(0, 2.25, .115); txt.renderOrder = 2; b.add(txt);
    for (const x of [-.36, .36]) { const nail = new THREE.Mesh(new THREE.SphereGeometry(.025, 8, 6), toon(0x3a2f4a)); nail.position.set(x, 2.38, .11); b.add(nail); }
    burrowMeshes.push(sign, txt); }
  b.traverse(o => { if (o.isMesh && /Glass/.test(o.material.name)) { o.material.emissive = new THREE.Color(0xffb347); o.material.emissiveIntensity = 0; burrowGlass.push(o.material); } });
});
loadModel('bridge.json', gltf => {
  const p = BRIDGE, tg = riverOut.getTangentAt(BRIDGE_U), nx = -tg.z, nz = tg.x;
  const b = gltf.scene; b.position.set(p.x, groundY(p.x, p.z) + .02, p.z); b.rotation.y = Math.atan2(-nz, nx); toonify(b); scene.add(b); addDeck(b);
  bridgeAt.set(p.x, 0, p.z);
});
const bridgeAt = new THREE.Vector3(1e3, 0, 1e3);
// bridge decks: walkers follow the arch instead of the ground (planks run along the model's local X, -2.2..2.2, top ~.4 at the ends to ~1 in the middle)
const decks = [];
const addDeck = o => { const th = o.rotation.y; decks.push({x: o.position.x, z: o.position.z, y: o.position.y, ax: Math.cos(th), az: -Math.sin(th)}); };
const walkY = (x, z) => { let y = groundY(x, z);
  for (const d of decks) { const dx = x - d.x, dz = z - d.z, s = dx * d.ax + dz * d.az, w = -dx * d.az + dz * d.ax; if (Math.abs(w) > .85 || Math.abs(s) > 2.6) continue;
    const u = Math.abs(s), top = u < 2.2 ? .4 + .6 * (1 - (u / 2.2) ** 2) : .4 * (1 - (u - 2.2) / .4); y = Math.max(y, d.y + top); }
  return y; };
// second bridge, where the west road to the village crosses the river (own copy of the model, long axis along its local X)
loadModel('bridge.json', gltf => { const b2 = gltf.scene, ax = BWN.x - BWS.x, az = BWN.z - BWS.z;
  b2.position.set(BRIDGE2.x, groundY(BRIDGE2.x, BRIDGE2.z) + .02, BRIDGE2.z); b2.rotation.y = Math.atan2(-az, ax); toonify(b2); scene.add(b2); addDeck(b2); });
const ducks = [];
loadModel('duck.json', gltf => {
  toonify(gltf.scene, {line: .8});
  for (let i = 0; i < 6; i++) {
    const d = gltf.scene.clone(true); d.scale.setScalar(R(.9, 1.1)); scene.add(d); playAll(d, gltf.animations, R(.8, 1.1), R(0, 1));
    const dm = []; d.traverse(o => { if (o.isMesh) dm.push(o); });
    ducks.push(i < 3 ? {o: d, meshes: dm, hop: 0, pond: true, a: R(0, 6), r: R(1.1, 2.1), w: R(.12, .22) * (i % 2 ? 1 : -1)} : {o: d, meshes: dm, hop: 0, pond: false, u: R(.62, .96), du: R(.003, .006) * (i % 2 ? 1 : -1), off: R(-.5, .5)});
  }
});
// chimney smoke
const smokeTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.beginPath(); g.arc(32, 32, 26, 0, 7); g.fillStyle = '#f4f0fb'; g.fill(); g.lineWidth = 5; g.strokeStyle = 'rgba(43,29,58,.55)'; g.stroke(); return new THREE.CanvasTexture(c); })();
const CHIM = burLocal(1.1 * BUR.k, 4.0 * BUR.k, BUR.cut - 1.55 * BUR.k), smoke = [];
const addSmoke = srcs => srcs.forEach((src, k) => { for (let i = 0; i < 8; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: smokeTex, transparent: true, depthWrite: false})); s.userData = {t: i / 8, src, big: k === 0 && src === CHIM ? 1 : 1.6}; scene.add(s); smoke.push(s); } });
addSmoke([CHIM]);
const lantern = new THREE.Sprite(new THREE.SpriteMaterial({map: glowTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0, fog: false}));
lantern.position.copy(burLocal(-1.25 * BUR.k, 1.22 * BUR.k, BUR.cut + .75 * BUR.k)); lantern.scale.setScalar(1.6); scene.add(lantern);
const villageGlass = []; const smokeSources = [];
loadModel('village2.json', gltf => {
  toonify(gltf.scene, {line: 1.1});
  const T = {}; gltf.scene.traverse(o => { if (/^(Cottage_[A-D]|Well|Lantern|WashLine|Garden|Cart)$/.test(o.name)) T[o.name] = o;
    if (o.isMesh && /^Glass/.test(o.material.name) && !villageGlass.includes(o.material)) { o.material.emissive = new THREE.Color(0xffb347); o.material.emissiveIntensity = 0; villageGlass.push(o.material); } });
  const put = (k, x, z, face, sc = 1) => { const h = T[k].clone(true); h.position.set(x, groundY(x, z), z); h.rotation.set(0, face, 0); h.scale.setScalar(sc); scene.add(h); h.updateMatrixWorld(true); return h; };
  const toPlaza = (x, z) => Math.atan2(VC.x - x, VC.z - z);
  const kinds = ['Cottage_A', 'Cottage_B', 'Cottage_D', 'Cottage_C', 'Cottage_A', 'Cottage_B', 'Cottage_A', 'Cottage_C', 'Cottage_B', 'Cottage_D', 'Cottage_A', 'Cottage_B', 'Cottage_C', 'Cottage_A'];
  kinds.forEach((k, i) => {
    const inner = i < 6, ring = inner ? 7.2 : 13.5, a = (inner ? i / 6 : (i - 6) / 8) * Math.PI * 2 + (inner ? .3 : .1) + R(-.1, .1);
    const x = VC.x + Math.cos(a) * ring, z = VC.z + Math.sin(a) * ring, face = toPlaza(x, z), h = put(k, x, z, face, R(1.1, 1.3));
    if (smokeSources.length < 6) { const c = h.getObjectByName('Chimney'); if (c && k !== 'Cottage_C') smokeSources.push(c.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, .4, 0))); }
    if (inner && i % 2 === 0) { const gx = x + Math.cos(a + .55) * 2.6, gz = z + Math.sin(a + .55) * 2.6; put('Garden', gx, gz, face, 1.1); }
  });
  put('Well', VC.x, VC.z, 0, 1.3);
  for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2 + .7, x = VC.x + Math.cos(a) * 10.3, z = VC.z + Math.sin(a) * 10.3; put('Lantern', x, z, toPlaza(x, z) + Math.PI / 2, 1.2); }
  [[.95, 4.6], [3.9, 4.4]].forEach(([a, r]) => { const x = VC.x + Math.cos(a) * r, z = VC.z + Math.sin(a) * r; put('WashLine', x, z, toPlaza(x, z) + Math.PI / 2, 1.1); });
  [[2.4, 5.2], [5.4, 5.6]].forEach(([a, r]) => { const x = VC.x + Math.cos(a) * r, z = VC.z + Math.sin(a) * r; put('Cart', x, z, a, 1); });
  const ringPts = []; for (let i = 0; i <= 64; i++) { const a = i / 64 * Math.PI * 2; ringPts.push(new THREE.Vector3(VC.x + Math.cos(a) * 9.5, 0, VC.z + Math.sin(a) * 9.5)); }
  ribbon(ringPts, 1.6, .04, dirtMat());
  addSmoke(smokeSources);
  // picket fences around the outer ring, in gaps between houses
  onKit(() => { const sp = []; for (let i = 0; i < 26; i++) { const a = i / 26 * Math.PI * 2; if (i % 3 === 0) continue; sp.push([VC.x + Math.cos(a) * 17.5, 0, VC.z + Math.sin(a) * 17.5, a]); }
    sp.forEach(([x, , z, a]) => { const parts = kitParts('Fence'); parts.forEach(p => { const m = new THREE.Mesh(p.geo, toon(p.color)); m.position.set(x, groundY(x, z), z); m.rotation.y = -a + Math.PI / 2; m.scale.setScalar(1.1); m.castShadow = true; scene.add(m); outline(m, 0, .9); }); }); });
});
loadModel('windmill.json', gltf => {
  const w = gltf.scene, x = 13, z = -25; w.position.set(x, groundY(x, z) - .2, z); w.rotation.y = .35; w.scale.setScalar(1.45);
  toonify(w); scene.add(w); playAll(w, gltf.animations, .8);
});
const gnomes = [];
const GNOME_COLS = [[0x4f86f7, 0xe2475b], [0x3fbf7f, 0xe2475b], [0xf2a33a, 0x4f86f7], [0x9b6cf0, 0xe2475b], [0xe2475b, 0x3fbf7f], [0x4f86f7, 0xf6c445], [0x36c2c9, 0xd9606f], [0xf07fae, 0x7a4bd1], [0x6fae3a, 0xe2475b]];
const inPond = (x, z) => Math.hypot((x - POND.x) / 1.25, z - POND.z) < 3.9;
const wet = (x, z) => inPond(x, z) || (riverDist(x, z) < 1.5 && Math.hypot(x - bridgeAt.x, z - bridgeAt.z) > 1.6 && Math.hypot(x - BRIDGE2.x, z - BRIDGE2.z) > 1.6);
const wander = () => { for (let k = 0; k < 40; k++) { const x = R(-13, 14), z = -R(.6, 14); if (!wet(x, z) && !nearBurrow(x, z) && riverDist(x, z) > 2 && Math.hypot(x, z) > 1.5) return [x, z]; } return [2, -5]; };
const bfs = (from, to) => { const prev = {[from]: null}, q = [from]; while (q.length) { const n = q.shift(); if (n === to) break; for (const m of ADJ[n]) if (!(m in prev)) { prev[m] = n; q.push(m); } }
  const p = []; for (let n = to; n != null; n = prev[n]) p.unshift(n); return p; };
const legs = nodes => { let pts = []; for (let i = 0; i < nodes.length - 1; i++) pts = pts.concat(EP[nodes[i] + '>' + nodes[i + 1]].slice(i ? 1 : 0)); return pts; };
const nextLeg = g => {
  const opts = ADJ[g.at].filter(n => n !== g.prev), to = (opts.length ? opts : ADJ[g.at])[Math.floor(Math.random() * (opts.length || ADJ[g.at].length))];
  g.route = EP[g.at + '>' + to].slice(1); g.ri = 0; g.prev = g.at; g.at = to;
  if (Math.random() < .35) { const a = R(0, 6.28), n = NODES[to], dx = n[0] + Math.cos(a) * R(1.2, 2.6), dz = n[1] + Math.sin(a) * R(1.2, 2.6);   // pop off the path onto the grass for a look
    if (clearSpot(dx, dz) && clearLine(n[0], n[1], dx, dz)) g.route.push(new THREE.Vector3(dx, 0, dz), new THREE.Vector3(n[0], 0, n[1])); }
};

// where a gnome can stand on the grass without walking into a tree, bush, rock, water or a building
let OBST = null;
const obstacles = () => OBST || (OBST = [...lolly.map(p => [p[0], p[2], 1.5]), ...pineSpots.map(p => [p[0], p[2], 1.3]), ...bushSpots.map(p => [p[0], p[2], 1.0]), ...rocks.map(p => [p[0], p[2], 1.0]), ...toadSpots.map(p => [p[0], p[2], .55]),
  [FLAGP.x, FLAGP.z, .8], [13, -25, 5], [VC.x, VC.z, 16]]);
const clearSpot = (x, z) => !wet(x, z) && !nearBurrow(x, z) && riverDist(x, z) > 2.2 && Math.hypot(x - POND.x, z - POND.z) > 5 && obstacles().every(([ox, oz, r]) => Math.hypot(x - ox, z - oz) > r);
const clearLine = (x0, z0, x1, z1) => { for (let i = 1; i <= 6; i++) { const u = i / 6; if (!clearSpot(x0 + (x1 - x0) * u, z0 + (z1 - z0) * u)) return false; } return true; };
// stop on a standing frame instead of freezing mid-stride: let the run cycle finish its step, then hold
const settle = (g, moving, rate) => {
  if (!g.acts) g.acts = gnomeSrc ? gnomeSrc.animations.map(c => g.mx.existingAction(c)).filter(Boolean) : [];
  if (moving || !g.acts.length) { g.mx.timeScale = moving ? rate : 0; return; }
  const a = g.acts[0], half = a.getClip().duration / 2, ph = a.time % half, near = Math.min(ph, half - ph);
  g.mx.timeScale = near < .025 ? 0 : 1.1;
};

/* ---------------- 1 in 10: a poked gnome gets a fright and lets one go ---------------- */
const puffTex = spriteTex((g, s) => { const r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2); r.addColorStop(0, 'rgba(196,224,120,.95)'); r.addColorStop(.55, 'rgba(160,200,90,.6)'); r.addColorStop(1, 'rgba(160,200,90,0)'); g.fillStyle = r; g.fillRect(0, 0, s, s); });
const puffs = [];
for (let i = 0; i < 24; i++) { const p = new THREE.Sprite(new THREE.SpriteMaterial({map: puffTex, transparent: true, depthWrite: false, opacity: 0})); p.visible = false; p.userData = {life: 0, dur: 1, v: new THREE.Vector3(), s0: .2}; scene.add(p); puffs.push(p); }
const SCARED = ['Eep!', 'AAH!', 'Oh no', 'Not the face!', 'Sorry!', '...oops', 'That wasn\'t me'];
const scare = (o, yaw, onRun) => {
  sfx.voice(); setTimeout(() => sfx.fart(), 180);
  const back = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
  setTimeout(() => { for (let k = 0; k < 7; k++) { const p = puffs.find(q => !q.visible); if (!p) break; p.visible = true; p.material.color.set(0xffffff);
    p.position.copy(o.position).addScaledVector(back, .25).add(V.set(R(-.08, .08), .3 + R(0, .1), R(-.08, .08)));
    Object.assign(p.userData, {life: 0, dur: R(1.1, 1.8), s0: R(.18, .3)}); p.userData.v.copy(back).multiplyScalar(R(.2, .55)).add(V.set(R(-.15, .15), R(.15, .4), R(-.15, .15))); } }, 200);
  // run off, away from whoever poked it
  const a = Math.atan2(o.position.x - camera.position.x, o.position.z - camera.position.z) + R(-.6, .6);
  for (let k = 0; k < 6; k++) { const d = R(2.2, 3.6) - k * .25, x = o.position.x + Math.sin(a) * d, z = o.position.z + Math.cos(a) * d; if (clearSpot(x, z)) { onRun(x, z); return; } }
};
const updatePuffs = dt => { for (const p of puffs) if (p.visible) { const u = p.userData; u.life += dt; const q = u.life / u.dur; if (q >= 1) { p.visible = false; continue; }
  p.position.addScaledVector(u.v, dt); u.v.multiplyScalar(1 - dt * .8); const sc = u.s0 * (1 + q * 2.2); p.scale.set(sc, sc, 1); p.material.opacity = .85 * (1 - q) * Math.min(1, q * 8); } };
const bees = [], flies = [];
const nearFlowers = flowerSpots.filter(([x, , z]) => Math.hypot(x, z) < 14 && z < 1);
const pickFlower = () => nearFlowers.length ? nearFlowers[Math.floor(Math.random() * nearFlowers.length)] : [R(-6, 6), 0, R(-6, 2)];
loadModel('bee.json', gltf => {
  toonify(gltf.scene, {shadows: false, line: .45});
  for (let i = 0; i < 6; i++) {
    const b = gltf.scene.clone(true); b.scale.setScalar(R(.38, .48)); scene.add(b);
    const f = pickFlower(); const mx = playAll(b, gltf.animations, R(2.6, 3.4), R(0, 1));
    bees.push({o: b, c: new THREE.Vector3(f[0], f[1] + .55, f[2]), to: new THREE.Vector3(), a: R(0, 6), w: R(1.6, 2.6) * (i % 2 ? 1 : -1), r: R(.35, .9), t: R(0, 4), prev: new THREE.Vector3()});
  }
});
loadModel('butterfly.json', gltf => {
  toonify(gltf.scene, {shadows: false, line: .6});
  const cols = [0xff9fd2, 0x9fd8ff, 0xffe08a, 0xc9a7ff, 0xffb38a, 0xa8f0c0];
  for (let i = 0; i < 5; i++) {
    const b = gltf.scene.clone(true);
    b.traverse(o => { if (o.isMesh && /FlyWing/.test(o.material.name)) { o.material = o.material.clone(); o.material.color.set(cols[i % cols.length]); } });
    b.scale.setScalar(R(.55, .75)); scene.add(b); playAll(b, gltf.animations, R(.9, 1.3), R(0, 1));
    flies.push({o: b, ph: R(0, 6), x: R(-10, 10), z: R(-11, -1), tx: R(-10, 10), tz: R(-11, -1), prev: new THREE.Vector3()});
  }
});
loadModel('gnome2.json', gltf => {
  toonify(gltf.scene, {line: .8}); gnomeSrc = gltf;
  GNOME_COLS.forEach(([, hat], i) => {
    const g = gltf.scene.clone(true); dress(g, randomOutfit(hat));
    g.scale.setScalar(R(.62, .8)); scene.add(g); g.visible = false;
    const mx = playAll(g, gltf.animations, 1.5, R(0, 1)), meshes = []; g.traverse(o => { if (o.isMesh) meshes.push(o); });
    const gn = {o: g, mx, meshes, x: DOOR.x, z: DOOR.z, yaw: 0, speed: R(1.2, 2.0), hop: 0, look: 0, spinT: 0, idle: 0, off: R(-.3, .3),
      state: 'inside', timer: 2.4 + i * .9, home: R(30, 70), route: [], ri: 0, at: 'D', prev: null};
    gnomes.push(gn);
  });
  growValley();
});
loadModel('flag.json', gltf => {
  const fp = burLocal(4.2, 0, BUR.cut + 1.2), f = gltf.scene, x = fp.x, z = fp.z; f.position.set(x, groundY(x, z) - .1, z); f.rotation.y = -.5; f.scale.setScalar(.9);
  toonify(f, {line: .8}); scene.add(f); playAll(f, gltf.animations, 1.3);
});

// Brody the moose (with Paul the eagle on his antlers) ambles round the front yard
const moose = {o: null, meshes: [], hop: 0, x: YARD.x + 2.5, z: YARD.z + 1.2, yaw: 0, tx: 0, tz: 0, wait: 2, walk: [], idle: [], moving: false};
loadModel('moose.json', gltf => {
  const m = gltf.scene; m.scale.setScalar(.62); toonify(m, {line: .9}); scene.add(m);
  const mx = new THREE.AnimationMixer(m); mixers.push(mx);
  for (const c of gltf.animations) {
    const w = mx.clipAction(THREE.AnimationUtils.subclip(c, c.name + '_walk', 0, 24, 24)), id = mx.clipAction(THREE.AnimationUtils.subclip(c, c.name + '_idle', 25, 72, 24));
    w.play(); id.play(); w.setEffectiveWeight(0); id.setEffectiveWeight(1); moose.walk.push(w); moose.idle.push(id);
  }
  m.traverse(o => { if (o.isMesh) moose.meshes.push(o); }); moose.o = m; moose.tx = moose.x; moose.tz = moose.z;
});
const MOOSE_SAYS = ["G'day! The shop's just in there.", 'Have a look round the burrow.', 'That bird on my head? That\'s Paul.', 'Paul: SKRAAA!', 'Every order plants a gnome.', 'Nice fit.'];
let mooseBlend = 0;
const updateMoose = dt => {
  if (!moose.o) return;
  const dx = moose.tx - moose.x, dz = moose.tz - moose.z, d = Math.hypot(dx, dz);
  if (moose.wait > 0) { moose.wait -= dt; moose.moving = false;
    if (moose.wait <= 0) { for (let k = 0; k < 20; k++) { const a = R(0, 6.28), r = R(1.5, 4), x = YARD.x + Math.cos(a) * r, z = YARD.z + 1.6 + Math.sin(a) * r * .7;
      if (!wet(x, z) && !(nearBurrow(x, z) && burLZ(x, z) < BUR.cut + .6) && pathDist(x, z) > .2) { moose.tx = x; moose.tz = z; break; } } } }
  else if (d < .15) { moose.wait = R(3, 7); moose.moving = false; }
  else { moose.moving = true; const st = Math.min(d, dt * 1.1); moose.x += dx / d * st; moose.z += dz / d * st;
    const ty = Math.atan2(dx, dz); moose.yaw += Math.atan2(Math.sin(ty - moose.yaw), Math.cos(ty - moose.yaw)) * Math.min(1, dt * 4); }
  mooseBlend += ((moose.moving ? 1 : 0) - mooseBlend) * Math.min(1, dt * 5);
  moose.walk.forEach(a => { a.setEffectiveWeight(mooseBlend); a.timeScale = .9; }); moose.idle.forEach(a => a.setEffectiveWeight(1 - mooseBlend));
  moose.hop = Math.max(0, moose.hop - dt * 2.5);
  moose.o.position.set(moose.x, groundY(moose.x, moose.z) + Math.sin(moose.hop * Math.PI) * .35, moose.z); moose.o.rotation.y = moose.yaw;
};


/* ---------------- poke the gem ---------------- */
let pokes = 0, pokeT = 0;
const poke = () => { pokes++; pokeT = 1; sfx.chime(74 + (pokes % 5) * 2); if (pokes % 2) cheer(); $('#pokes') && ($('#pokes').textContent = 'Pokes so far: ' + pokes + (pokes >= 10 ? '. Pip is delighted.' : pokes >= 5 ? '. Pip is warming up to you.' : ''));
  if (!halo) return; halo.getWorldPosition(_v); for (let i = 0; i < 14; i++) spawn(_v, true); };
$('#poke')?.addEventListener('click', poke);
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(-9, -9);
let hoverGem = false, mx = 0, my = 0;
addEventListener('pointermove', e => { ptr.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); mx = ptr.x; my = ptr.y; });
const SAYS = ['Oi!', 'Hehe!', 'Not the hat!', 'Wheee!', 'Hullo!', 'Busy, busy!', 'Mind the beard!', 'Hup!', 'Tee hee', 'Who goes there?', 'I was here first', 'Ooh, sparkly'];
const bubble = $('#gbub'); let bubbleG = null, bubbleT = 0, hoverGnome = null, hoverBurrow = false;
const gnomeAt = () => { ray.setFromCamera(ptr, camera); let best = null, bd = 1e9; for (const g of gnomes) { if (!g.o.visible) continue; const h = ray.intersectObjects(g.meshes, false)[0]; if (h && h.distance < bd) { bd = h.distance; best = g; } } return best; };
addEventListener('click', e => {
  if (e.target.closest('a,button,input,.card,nav,#denui,#pview,#cartui,#checkout,#sizeui')) return;
  if (mode === 'den') { if (pviewOpen) return; if (denHover) openHot(denHover); else if (denOpen) closeCard(); return; }
  if (mode !== 'valley') return;
  // aim at where the click/tap actually landed (a phone tap never sends a pointermove first, so ptr could be stale)
  ptr.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(ptr, camera);
  // exact hits first; failing that, the nearest critter on screen within a finger's width
  let hit = null; { const d = duckAt(); if (d) hit = {k: 'd', r: d}; }
  if (!hit && moose.o && ray.intersectObjects(moose.meshes, false).length) hit = {k: 'm'};
  if (!hit) { const r = plantedAt(); if (r) hit = {k: 'p', r}; }
  if (!hit) { const g = gnomeAt(); if (g) hit = {k: 'g', r: g}; }
  if (!hit) hit = tapPick(e.clientX, e.clientY, (e.pointerType === 'touch' || matchMedia('(pointer: coarse)').matches) ? 46 : 20);
  ray.setFromCamera(ptr, camera);
  { const d = hit && hit.k === 'd' ? hit.r : null; if (d) { d.hop = 1; sfx.quack(); bubble.textContent = DUCK_SAYS[Math.floor(Math.random() * DUCK_SAYS.length)]; bubbleG = d; bubbleT = 1.5; bubble.classList.add('on'); return; } }
  if (hit && hit.k === 'm' && Math.random() < 1 / 6) { sneezeMoose(); return; }
  if (hit && hit.k === 'm') { moose.hop = 1; sfx.voice(); bubble.textContent = MOOSE_SAYS[Math.floor(Math.random() * MOOSE_SAYS.length)]; bubbleG = {o: moose.o}; bubbleT = 2.6; bubble.classList.add('on'); return; }
  if (hit && hit.k === 'p') { pokePlanted(hit.r); return; }
  const g = hit && hit.k === 'g' ? hit.r : null;
  if (g && Math.random() < .1) { g.hop = 1; g.look = 0; g.idle = 0; bubble.textContent = SCARED[Math.floor(Math.random() * SCARED.length)]; bubbleG = g; bubbleT = 1.8; bubble.classList.add('on');
    scare(g.o, g.yaw, (x, z) => { g.route.splice(g.ri, 0, new THREE.Vector3(x, 0, z)); g.fleeT = 1.6; }); return; }
  if (g) { g.hop = 1; g.spinT = 1; g.look = 1.2; sfx.voice(); bubble.textContent = SAYS[Math.floor(Math.random() * SAYS.length)]; bubbleG = g; bubbleT = 1.8; bubble.classList.add('on');
    g.o.getWorldPosition(_v); _v.y += .4; for (let i = 0; i < 5; i++) spawn(_v, true); return; }
  if (hoverBurrow || (burrowMeshes.length && ray.intersectObjects(burrowMeshes, false).length)) { enterDen(); return; }
  if (hoverGem || (gems.length && ray.intersectObjects(gems, false).length)) poke();
});
const tapV = new THREE.Vector3();
const tapPick = (cx, cy, rad) => { let best = null, bd = rad;
  const test = (o, up, k, r) => { o.getWorldPosition(tapV); tapV.y += up; tapV.project(camera); if (tapV.z > 1) return;
    const d = Math.hypot((tapV.x * .5 + .5) * innerWidth - cx, (-tapV.y * .5 + .5) * innerHeight - cy); if (d < bd) { bd = d; best = {k, r}; } };
  for (const g of gnomes) if (g.o.visible) test(g.o, .35, 'g', g);
  for (const r of planted) test(r.o, .35, 'p', r);
  for (const d of ducks) test(d.o, .15, 'd', d);
  if (moose.o) test(moose.o, .9, 'm', null);
  return best; };


/* ---------------- silly bits: trips, duck pokes, moose sneezes, gnome party ---------------- */
const DUCK_SAYS = ['Quack.', 'QUACK!', 'Rude.', 'Hmph.', 'Quack quack', 'Do you mind?'];
const TRIP_SAYS = ['Oof', 'Ow!', "I'm ok!", 'Who put that there', 'Nobody saw that'];
// fall flat on the face, lie there a sec, pop back up. tripT runs 1.7 -> 0
const tripPose = (o, tt) => { o.rotation.order = 'YXZ'; if (tt <= 0) { o.rotation.x = 0; return; } const e = 1.7 - tt;
  o.rotation.x = e < .22 ? (e / .22) * 1.45 : tt > .45 ? 1.45 : (tt / .45) * 1.45; };
const dust = o => { for (let k = 0; k < 5; k++) { const p = puffs.find(q => !q.visible); if (!p) break; p.visible = true; p.material.color.set(0xcdb89a);
  p.position.copy(o.position).add(V.set(R(-.25, .25), .08, R(-.25, .25))); Object.assign(p.userData, {life: 0, dur: R(.7, 1.1), s0: R(.12, .2)}); p.userData.v.set(R(-.4, .4), R(.1, .3), R(-.4, .4)); } };
const trip = (g, say = true) => { if (g.tripT > 0) return; g.tripT = 1.7; g.hop = 0; setTimeout(() => { sfx.oof(); dust(g.o); }, 200);
  if (say && Math.random() < .7) { bubble.textContent = TRIP_SAYS[Math.floor(Math.random() * TRIP_SAYS.length)]; bubbleG = g; bubbleT = 1.6; bubble.classList.add('on'); } };
const duckAt = () => { for (const d of ducks) if (ray.intersectObjects(d.meshes, false).length) return d; return null; };
const sneezeMoose = () => { moose.hop = 1; sfx.sneeze(); bubble.textContent = 'Ah... ah...'; bubbleG = {o: moose.o}; bubbleT = 1.2; bubble.classList.add('on');
  setTimeout(() => { bubble.textContent = 'ACHOO!'; bubbleG = {o: moose.o}; bubbleT = 1.6; bubble.classList.add('on'); moose.hop = 1;
    const mp = moose.o.position; for (let k = 0; k < 8; k++) { const p = puffs.find(q => !q.visible); if (!p) break; p.visible = true; p.material.color.set(0xe9f4ff);
      p.position.copy(mp).add(V.set(Math.sin(moose.yaw) * .9, .9, Math.cos(moose.yaw) * .9)); Object.assign(p.userData, {life: 0, dur: R(.6, 1), s0: R(.12, .22)}); p.userData.v.set(Math.sin(moose.yaw) * R(1.5, 2.5) + R(-.4, .4), R(-.1, .3), Math.cos(moose.yaw) * R(1.5, 2.5) + R(-.4, .4)); }
    for (const g of gnomes) if (g.o.visible && Math.hypot(g.x - moose.x, g.z - moose.z) < 7) trip(g, false);
    for (const r of planted) if (Math.hypot(r.x - moose.x, r.z - moose.z) < 7) trip(r, false); }, 680); };
// type "party" anywhere: every gnome hops and spins, confetti, a little tune
let keyBuf = '', partyT = 0;
addEventListener('keydown', e => { if (e.target.closest && e.target.closest('input,textarea')) return; keyBuf = (keyBuf + (e.key || '')).slice(-5).toLowerCase();
  if (keyBuf === 'party' && partyT <= 0) { partyT = 8; keyBuf = ''; sfx.party(); toast('Gnome party!'); } });
const updateFun = dt => {
  if (partyT > 0) { partyT -= dt;
    for (const g of [...gnomes.filter(q => q.o.visible), ...planted]) { if (g.hop <= 0 && Math.random() < dt * 3) { g.hop = 1; if (g.spinT !== undefined) g.spinT = 1; } }
    for (let k = 0; k < 3; k++) if (Math.random() < dt * 9) { camera.getWorldDirection(_v); _v.multiplyScalar(R(3, 6)).add(camera.position).add(V.set(R(-2.5, 2.5), R(-.5, 1.8), R(-1, 1))); spawn(_v, true); }
    if (partyT > 0 && Math.random() < dt * .5) sfx.party(); }
  // now and then a gnome near the camera trips over its own feet
  for (const g of gnomes) { if (g.tripT > 0) g.tripT = Math.max(0, g.tripT - dt); else if (g.o.visible && partyT <= 0 && Math.random() < dt * .004 && g.o.position.distanceTo(camera.position) < 22) trip(g); }
  for (const r of planted) { if (r.tripT > 0) r.tripT = Math.max(0, r.tripT - dt); }
};
/* ---------------- camera journey: one key per section ---------------- */
const HP = Math.PI / 2;
const KEYS = [ // camera position, look target, sword tilt, sword spin (half turns)
  {p: [0, 3.6, 7.0],    t: [-1.25, 3.5, 0],  tilt: -.38, spin: 0},   // hero
  {p: [-2.4, 4.0, 5.6],  t: [1.15, 3.2, 0],   tilt: .2,   spin: 2},   // legend
  {p: [0, 2.42, 1.6],   t: [-.33, 2.36, 0],  tilt: 0,    spin: 3},   // gem
  {p: [2.4, 3.7, 5.6],   t: [-1.2, 3.35, 0],  tilt: -.16, spin: 4},   // stats
  {p: [-10, 24, 30],    t: [3, 2, -14],      tilt: .3,   spin: 5},   // map: fly up over the valley
  {p: [0, 3.75, 5.1],    t: [0, 2.6, 0],      tilt: -HP,  spin: 6},   // engrave
  {p: [-.6, 2.7, 10.5],  t: [1.9, 4.6, 0],    tilt: 0,    spin: 8}    // night
];
const MOB = [{k: 1.95, dy: .1}, {k: 2.4, dy: -2.0}, {k: 3.4, dy: -1.1}, {k: 2.4, dy: -2.0}, {k: 1, dy: 0}, {k: 3.1, dy: -2.6}, {p: [0, 3.6, 13.5], t: [0, 1.2, 0]}];   // phones: pulled back so the sword sits in the scene, subject in the top half above the card
const fit = v => [v[0] * SC, SWORD.y + (v[1] - 3.1) * SC, v[2] * SC];
const keyFor = (i, narrow) => { const k = keyRaw(i, narrow); return i === 4 ? k : {...k, p: fit(k.p), t: fit(k.t)}; };
const keyRaw = (i, narrow) => {
  const K = KEYS[i]; if (!narrow) return K;
  if (i === 4) return K;
  const m = MOB[i]; if (m.p) return {...K, p: m.p, t: m.t};
  const t = [0, K.t[1] + m.dy, K.t[2]];
  const d = [(K.p[0] - K.t[0]) * .5, K.p[1] - K.t[1], K.p[2] - K.t[2]];
  const p = t.map((v, j) => v + d[j] * m.k);
  return {...K, p, t, tilt: i === 0 ? K.tilt * .4 : K.tilt};
};
const ease = t => t * t * (3 - 2 * t);
const secs = [...document.querySelectorAll('[data-k]')];
let anchors = [];
const measure = () => { anchors = secs.map(s => s.offsetTop + s.offsetHeight / 2 - innerHeight / 2); };
const sectionF = y => { if (y <= anchors[0]) return 0; for (let i = 0; i < anchors.length - 1; i++) if (y < anchors[i + 1]) return i + (y - anchors[i]) / (anchors[i + 1] - anchors[i]); return anchors.length - 1; };
const target = {p: new THREE.Vector3(), t: new THREE.Vector3(), tilt: 0, spin: 0};
const sampleKeys = f => {
  const n = KEYS.length - 1; f = Math.min(n - 1e-6, Math.max(0, f)); const i = Math.floor(f), u = ease(f - i), nr = narrowQ();
  const A = keyFor(i, nr), B = keyFor(i + 1, nr);
  target.p.set(...A.p).lerp(V.set(...B.p), u); target.t.set(...A.t).lerp(V.set(...B.t), u);
  // swoop: lift the camera a little mid-transition so moves arc instead of sliding
  target.p.y += Math.sin(u * Math.PI) * (i === 3 || i === 4 ? 0 : .8);
  target.tilt = A.tilt + (B.tilt - A.tilt) * u; target.spin = A.spin + (B.spin - A.spin) * u;
};

/* ---------------- time of day ---------------- */
const SKY = [
  {top: [239, 125, 146], mid: [246, 173, 152], hor: [255, 224, 140]},
  {top: [110, 84, 170],  mid: [214, 120, 160], hor: [255, 168, 128]},
  {top: [14, 18, 52],    mid: [34, 38, 96],     hor: [76, 64, 140]}
];
const C1 = new THREE.Color(), C2 = new THREE.Color();
const mixRGB = (a, b, u, out) => out.setRGB(...a.map((v, i) => (v + (b[i] - v) * u) / 255), THREE.SRGBColorSpace);
const lerp = (a, b, t) => a + (b - a) * t;
const navLinks = [...document.querySelectorAll('nav .pill')];
let night = 0;
const paint = f => {
  const tod = Math.min(2, Math.max(0, (f - 1.6) / 1.7)), i = tod < 1 ? 0 : 1, u = tod < 1 ? tod : tod - 1;
  for (const k of ['top', 'mid', 'hor']) mixRGB(SKY[i][k], SKY[i + 1][k], u, skyU[k].value);
  night = Math.min(1, Math.max(0, tod - 1));
  scene.fog.color.copy(skyU.hor.value).lerp(skyU.mid.value, .35);
  // sun sets, moon rises
  placeSky(sunG, -.32, lerp(.11, -.12, Math.min(1, tod / 1.25)));
  sunG.visible = tod < 1.3;
  placeSky(moonG, .45, lerp(-.1, .32, night)); moonG.visible = night > .01;
  starMat.opacity = night; waterU.uLight.value = 1 - night * .55; pathU.uLight.value = 1 - night * .6;
  ffMat.opacity = night;
  const sd = new THREE.Vector3().subVectors(sunG.position, new THREE.Vector3()).normalize();
  sunL.position.copy(SWORD).addScaledVector(sd.y > .15 ? sd : V.set(-.4, .8, .45).normalize(), 60); sunL.target.position.copy(SWORD);
  hemi.color.setRGB(lerp(1, .5, night), lerp(.86, .55, night), lerp(.9, 1, night));
  hemi.groundColor.setRGB(lerp(.44, .12, night), lerp(.68, .18, night), lerp(.47, .34, night));
  hemi.intensity = lerp(1.15, .55, night);
  sunL.intensity = lerp(2.3, .45, night) * (1 - .25 * Math.max(0, tod - .8));
  sunL.color.setRGB(1, lerp(.94, .8, Math.min(1, tod)), lerp(.82, 1, night));
  rimL.color.setRGB(lerp(1, .5, night), lerp(.62, .6, night), lerp(.69, 1, night));
  root.style.setProperty('--s2', `#${skyU.mid.value.getHexString(THREE.SRGBColorSpace)}`);
  const idx = Math.round(f);
  navLinks.forEach(a => a.classList.toggle('on', a.dataset.to === '#' + secs[idx].id));
};

/* ---------------- post: bloom on the glows, then a filmic finish ---------------- */
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(innerWidth, innerHeight, {type: THREE.HalfFloatType, samples: 4}));
composer.setPixelRatio(DPR);
const renderPass = new RenderPass(scene, camera); composer.addPass(renderPass);
const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .3, .5, .97); composer.addPass(bloom);
{ const bs = bloom.setSize.bind(bloom); bloom.setSize = (w, h) => bs(Math.ceil(w / 2), Math.ceil(h / 2)); }   // bloom is soft anyway: half res is plenty and much cheaper
const tiltH = new ShaderPass(HorizontalTiltShiftShader), tiltV = new ShaderPass(VerticalTiltShiftShader);   // miniature-style depth of field
composer.addPass(tiltH); composer.addPass(tiltV);
composer.addPass(new OutputPass());
const finishPass = new ShaderPass({
  uniforms: {tDiffuse: {value: null}, uTime: {value: 0}, uNight: {value: 0}, uAspect: {value: 1}},
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime, uNight, uAspect; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
    void main(){
      vec2 d = vUv - .5; float r = length(d * vec2(uAspect, 1.));
      float ca = .0011 * r;                                   // whisper of lens fringe at the edges
      vec3 c = vec3(texture2D(tDiffuse, vUv + d*ca).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv - d*ca).b);
      c = mix(c, c * vec3(1.04, 1.0, .95), .6 - uNight * .6);  // warm grade by day
      c = mix(c, c * vec3(.9, .95, 1.12), uNight * .7);         // cool grade at night
      c *= 1. - smoothstep(.55, 1.15, r) * (.38 + uNight * .2); // vignette
      c += (h(vUv * 900. + fract(uTime) * 61.) - .5) * .012;    // film grain (light)
      gl_FragColor = vec4(c, 1.);
    }`
});
composer.addPass(finishPass);
const setDPR = v => {
  DPR = v; renderer.setPixelRatio(v); composer.setPixelRatio(v); composer.setSize(innerWidth, innerHeight);
  U.uRes.value.set(innerWidth * v, innerHeight * v); U.uW.value = 2.6 * v; starMat.size = 2.4 * v;
};

/* ---------------- sword light trail ---------------- */
const TRN = 30, trPos = new Float32Array(TRN * 6), trA = new Float32Array(TRN * 2), trIdx = [];
for (let i = 0; i < TRN - 1; i++) { const a = i * 2; trIdx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
const trGeo = new THREE.BufferGeometry(); trGeo.setAttribute('position', new THREE.BufferAttribute(trPos, 3)); trGeo.setAttribute('a', new THREE.BufferAttribute(trA, 1)); trGeo.setIndex(trIdx);
for (let i = 0; i < TRN; i++) { trA[i * 2] = trA[i * 2 + 1] = (1 - i / (TRN - 1)) ** 1.6; }
const trMat = new THREE.ShaderMaterial({uniforms: {uO: {value: 0}}, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  vertexShader: `attribute float a; varying float vA; void main(){ vA = a; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform float uO; varying float vA; void main(){ vec3 c = vec3(.55, 1., .9) * 1.3; gl_FragColor = vec4(c * vA * uO, vA * uO); }`});
const trail = new THREE.Mesh(trGeo, trMat); trail.frustumCulled = false; scene.add(trail);
const trHist = []; const TIP = new THREE.Vector3(), BASE = new THREE.Vector3();
const pushTrail = () => {
  bob.updateWorldMatrix(true, false);
  TIP.set(0, 1.96, 0).applyMatrix4(bob.matrixWorld); BASE.set(0, 1.05, 0).applyMatrix4(bob.matrixWorld);
  trHist.unshift([TIP.clone(), BASE.clone()]); if (trHist.length > TRN) trHist.pop();
  for (let i = 0; i < TRN; i++) { const h = trHist[Math.min(i, trHist.length - 1)]; trPos.set([h[0].x, h[0].y, h[0].z, h[1].x, h[1].y, h[1].z], i * 6); }
  trGeo.attributes.position.needsUpdate = true;
};

/* ---------------- gnomes cheer when something happens ---------------- */
let lastBoing = 0;
const cheer = () => { for (const g of gnomes) if (Math.hypot(g.x, g.z) < 18) { g.hop = 1; g.look = 2 + Math.random(); } sfx.boing(); };

/* ---------------- sound button + UI sounds ---------------- */
const sndBtn = $('#snd');
const setSound = v => { sfx.setOn(v); sndBtn.setAttribute('aria-pressed', v); sndBtn.classList.toggle('on', v); sndBtn.querySelector('span').textContent = v ? 'Sound on' : 'Sound off'; try { localStorage.setItem('vael-sound', v ? '1' : '0'); } catch {} };
sndBtn.addEventListener('click', () => { setSound(!sfx.isOn()); $('#sndtip')?.remove(); if (sfx.isOn()) sfx.chime(76); });
let wantSound = false; try { wantSound = localStorage.getItem('vael-sound') === '1'; } catch {}
if (wantSound) addEventListener('pointerdown', function first(e) { if (!e.target.closest('#snd') && !sfx.isOn()) setSound(true); removeEventListener('pointerdown', first); }, {once: true});
document.querySelectorAll('.btn, .pill, .places button, .pin').forEach(b => { b.addEventListener('pointerenter', () => sfx.tick()); b.addEventListener('click', () => sfx.pop()); });

/* ---------------- tilting cards + cursor sparkles ---------------- */
if (matchMedia('(pointer: fine)').matches && !reduce) {
  document.querySelectorAll('.card').forEach(c => {
    c.addEventListener('pointermove', e => { if (!c.classList.contains('in')) return; const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      c.style.transition = 'transform .12s'; c.style.transform = `perspective(900px) rotateX(${-y * 5}deg) rotateY(${x * 6}deg) translateY(-3px)`; });
    c.addEventListener('pointerleave', () => { c.style.transition = 'transform .5s cubic-bezier(.3,1.6,.5,1)'; c.style.transform = ''; });
  });
  let lastSpark = 0;
  addEventListener('pointermove', e => { const n = performance.now(); if (n - lastSpark < 45) return; lastSpark = n;
    const d = document.createElement('i'); d.className = 'cs'; d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px'; d.style.setProperty('--dx', (Math.random() - .5) * 30 + 'px');
    document.body.appendChild(d); setTimeout(() => d.remove(), 800); });
}

/* ---------------- Brody's Den: the inside of the burrow ---------------- */
const denScene = new THREE.Scene(); denScene.background = new THREE.Color(0x3a2418);
const denCam = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, .05, 60);
const DEN_EYE = new THREE.Vector3(0, 1.55, -2.9), DEN_LOOK = new THREE.Vector3(0, 1.2, 2);
denCam.position.copy(DEN_EYE); denCam.lookAt(DEN_LOOK);
denScene.add(new THREE.HemisphereLight(0xffe6c8, 0x7a4a2e, 1.35));
const denKey = new THREE.PointLight(0xffd29a, 9, 9, 1.4); denKey.position.set(0, 2.75, .5); denScene.add(denKey);
const fireL = new THREE.PointLight(0xff8a3c, 8, 6.5, 1.5); denScene.add(fireL);
const backL = new THREE.PointLight(0xffc27a, 7, 5, 1.4); denScene.add(backL);
const denHot = [], denMeshes = [], firePos = new THREE.Vector3(); let denRoot = null, arcadeCan = null, arcadeTex = null;
const flameTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 96; const g = c.getContext('2d');
  const drop = (s, col) => { g.beginPath(); g.moveTo(32, 90 - 82 * s); g.bezierCurveTo(32 + 30 * s, 60, 32 + 26 * s, 90, 32, 90); g.bezierCurveTo(32 - 26 * s, 90, 32 - 30 * s, 60, 32, 90 - 82 * s); g.fillStyle = col; g.fill(); };
  g.lineWidth = 5; drop(1, '#ff7a2f'); g.strokeStyle = 'rgba(43,29,58,.7)'; g.stroke(); drop(.7, '#ffc14d'); drop(.4, '#fff3b0');
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
const flames = [0, 1, 2].map(i => { const f = new THREE.Sprite(new THREE.SpriteMaterial({map: flameTex, transparent: true, depthWrite: false})); f.userData.i = i; denScene.add(f); return f; });
const screenPlane = (mesh, can, w, h) => { const t = new THREE.CanvasTexture(can); t.colorSpace = THREE.SRGBColorSpace;
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({map: t, toneMapped: false})); p.position.z = .012; mesh.add(p); return t; };
const deskCanvas = () => { const c = document.createElement('canvas'); c.width = 512; c.height = 296; const g = c.getContext('2d');
  g.fillStyle = '#fff6e6'; g.fillRect(0, 0, 512, 296); g.fillStyle = '#2fe0c6'; g.fillRect(0, 0, 512, 44);
  g.fillStyle = '#2b1d3a'; g.font = '800 26px Gluten, cursive'; g.fillText('Brody', 18, 31); g.font = '700 15px Nunito, sans-serif'; ['Work', 'About', 'Contact'].forEach((w, i) => g.fillText(w, 300 + i * 70, 28));
  g.fillStyle = '#f6ad98'; g.fillRect(18, 60, 300, 120); g.fillStyle = '#2b1d3a'; g.font = '800 30px Gluten, cursive'; g.fillText('Websites with', 34, 110); g.fillText('a bit of magic', 34, 148);
  g.fillStyle = '#ffe08a'; g.fillRect(336, 60, 158, 120); g.fillStyle = '#7a4bd1'; g.beginPath(); g.arc(415, 120, 34, 0, 7); g.fill();
  ['#a9a6d8', '#61b05e', '#ff9fb0'].forEach((col, i) => { g.fillStyle = col; g.fillRect(18 + i * 162, 196, 150, 84); });
  return c; };
const drawArcade = time => { if (!arcadeCan) return; const g = arcadeCan.getContext('2d'), W = 256, H = 176;
  g.fillStyle = '#1d1740'; g.fillRect(0, 0, W, H); g.fillStyle = '#3a2f7a'; for (let i = 0; i < 12; i++) g.fillRect((i * 37 - time * 40) % (W + 40) - 20, 20 + (i * 13) % 50, 3, 3);
  g.fillStyle = '#61b05e'; g.fillRect(0, 140, W, 36);
  const ox = (time * 90) % 340; g.fillStyle = '#ff3b30'; g.fillRect(W - ox, 122, 12, 18); g.fillRect(W - ox + 3, 116, 6, 6);
  const jump = Math.max(0, Math.sin(time * 4.2)) * 38; g.fillStyle = '#4f86f7'; g.fillRect(56, 116 - jump, 18, 22); g.fillStyle = '#ffcfab'; g.fillRect(58, 104 - jump, 14, 12);
  g.fillStyle = '#e2475b'; g.beginPath(); g.moveTo(56, 104 - jump); g.lineTo(65, 84 - jump); g.lineTo(74, 104 - jump); g.fill(); g.fillStyle = '#fff'; g.fillRect(58, 112 - jump, 14, 6);
  g.fillStyle = '#ffe08a'; g.font = '700 14px monospace'; g.fillText('SCORE ' + String(Math.floor(time * 7)).padStart(5, '0'), 10, 18);
  arcadeTex.needsUpdate = true; };
loadModel('shop.json', gltf => {
  denRoot = gltf.scene; denScene.add(denRoot);
  toonify(denRoot, {shadows: false, line: .8, skip: /^(Den|Rug|Tiny|Book|Lantern|Sign)/}); shopDressing(denRoot);
  denRoot.updateMatrixWorld(true);
  denRoot.traverse(o => {
    if (/^Hot_/.test(o.name)) { denHot.push(o); o.userData.base = o.scale.clone(); }
    if (o.isMesh) denMeshes.push(o);
    if (o.name === 'FireSpot') o.getWorldPosition(firePos);
    if (o.name === 'BackLight') o.getWorldPosition(backL.position);
    if (o.isMesh && /WindowGlass|Flame/.test(o.material.name)) { o.material.emissive = new THREE.Color(/Flame/.test(o.material.name) ? 0xffb347 : 0xffd9a0); o.material.emissiveIntensity = /Flame/.test(o.material.name) ? 1.6 : .8; }
    if (o.name === 'DeskScreen') screenPlane(o, deskCanvas(), .86, .5);
    if (o.name === 'ArcadeScreen') { arcadeCan = document.createElement('canvas'); arcadeCan.width = 256; arcadeCan.height = 176; arcadeTex = screenPlane(o, arcadeCan, .72, .48); }
  });
  fireL.position.copy(firePos).add(new THREE.Vector3(.4, .6, 0));
  flames.forEach((f, i) => f.position.copy(firePos).add(new THREE.Vector3(0, .05, (i - 1) * .2)));
});
const LABEL = {Hot_Shirts: 'Tees', Hot_Hoodies: 'Hoodies', Hot_Pants: 'Pants', Hot_Socks: 'Socks', Hot_Counter: 'Checkout'};
const hotOf = o => { while (o && !/^Hot_/.test(o.name)) o = o.parent; return o; };
let denHover = null, denOpen = null; const denFocus = new THREE.Vector3().copy(DEN_LOOK);
const hint = $('#hint3d'), card = $('#dencard');
const openCardOld = h => { const d = DEN_INFO[h.name]; if (!d) return; denOpen = h; h.getWorldPosition(denFocus);
  card.querySelector('.tag').textContent = d.tag; card.querySelector('h3').textContent = d.t; const body = card.querySelector('.body'); body.replaceChildren(...d.b.map(x => { const p = document.createElement('p'); p.textContent = x; return p; }));
  card.classList.add('on'); sfx.chime(79); };
const closeCard = () => { card.classList.remove('on'); denOpen = null; denFocus.copy(DEN_LOOK); };
$('#denclose').addEventListener('click', closeCard);

/* ---------------- walking in and out ---------------- */
let mode = 'valley', modeT = 0;
const wipe = $('#wipe');
const DOOR_EYE = burLocal(0, .95 * BUR.k, BUR.cut + 1.1), DOOR_LOOK = burLocal(0, .85 * BUR.k, BUR.cut - 2);
const enterFrom = new THREE.Vector3(), enterLook = new THREE.Vector3();
let burrowMeshes = [];
const enterDen = () => { if (mode !== 'valley') return; mode = 'entering'; modeT = 0; enterFrom.copy(camera.position); camera.getWorldDirection(enterLook).multiplyScalar(10).add(camera.position);
  lenis && lenis.stop(); hint.classList.remove('on'); sfx.swish(); };
const leaveDen = () => { if (mode !== 'den') return; mode = 'leavingOut'; modeT = 0; closeCard(); wipe.classList.add('closed'); sfx.swish(); };
$('#denexit').addEventListener('click', leaveDen);
document.querySelectorAll('[data-shop]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); enterDen(); }));
addEventListener('keydown', e => { if (e.key === 'Escape') { if ($('#sizeui').classList.contains('on')) { $('#sizeui').classList.remove('on'); return; } if (checkoutOpen) closeCheckout(); else if (cartOpen) closeCart(); else if (pviewOpen) closeProduct(); else if (denOpen) closeCard(); else leaveDen(); } });

/* ---------------- the shop: catalogue, prints, gnome outfits ---------------- */
// Placeholder catalogue. Swap names, prices and art once the real designs are ready.
const COLS = {cream: 0xfff6e6, butter: 0xf6c445, pink: 0xff9fd2, teal: 0x2fe0c6, purple: 0x7a4bd1, blue: 0x4f86f7, green: 0x3fbf7f, orange: 0xf2803a, ink: 0x3a2a55};
const CATS = {
  shirts: {label: 'Tees', item: 'Item_Tee', top: 'Tee'}, hoodies: {label: 'Hoodies', item: 'Item_Hoodie', top: 'Hoodie'},
  pants: {label: 'Pants', item: 'Item_Pants'}, socks: {label: 'Socks', item: 'Item_Socks'}};
const PRODUCTS = [
  {id: 'burrow-tee', cat: 'shirts', name: 'Burrow Tee', price: 45, art: 'burrow', cols: ['cream', 'butter', 'pink', 'teal'], desc: 'Heavy cotton tee with the burrow door on the chest.'},
  {id: 'sword-tee', cat: 'shirts', name: 'Sword Tee', price: 45, art: 'sword', cols: ['ink', 'cream', 'teal'], desc: 'The original Vael sword, small on the chest.'},
  {id: 'moose-hoodie', cat: 'hoodies', name: 'Moose & Paul Hoodie', price: 89, art: 'moose', cols: ['purple', 'pink', 'teal', 'butter'], desc: 'Brushed fleece, big front pocket, Brody and Paul on the chest.'},
  {id: 'gnome-hoodie', cat: 'hoodies', name: 'Gnome Crew Hoodie', price: 89, art: 'gnome', cols: ['butter', 'green', 'ink'], desc: 'For the whole crew. Hood fits over a pointy hat.'},
  {id: 'valley-trackies', cat: 'pants', name: 'Valley Trackies', price: 75, art: null, cols: ['blue', 'green', 'cream', 'ink'], desc: 'Soft trackies with cuffed ankles. Good for long walks round the valley.'},
  {id: 'mushroom-socks', cat: 'socks', name: 'Mushroom Socks', price: 18, art: null, cols: ['butter', 'pink', 'orange'], desc: 'Crew socks with a stripe. Comes as a pair, obviously.'},
  {id: 'pond-socks', cat: 'socks', name: 'Pond Socks', price: 18, art: null, cols: ['teal', 'blue', 'green'], desc: 'Cool blue socks for warm feet.'}];
const SIZES = {socks: ['S', 'M', 'L'], other: ['XS', 'S', 'M', 'L', 'XL', 'XXL']};
const money = n => '$' + n.toFixed(0);
const printCache = {};
const printTex = (art, bg) => {
  const key = art + bg; if (printCache[key]) return printCache[key];
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), ink = '#2b1d3a';
  const light = new THREE.Color(bg).getHSL({}).l < .45, fg = light ? '#fff6e6' : ink;
  g.lineJoin = g.lineCap = 'round'; g.lineWidth = 12; g.strokeStyle = fg;
  if (art === 'burrow') { g.fillStyle = '#3fbf7f'; g.beginPath(); g.arc(128, 150, 92, Math.PI, 0); g.lineTo(220, 196); g.lineTo(36, 196); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#2fe0c6'; g.beginPath(); g.arc(128, 160, 44, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#f6c445'; g.beginPath(); g.arc(150, 162, 7, 0, 7); g.fill(); }
  else if (art === 'sword') { g.fillStyle = '#dfe7ff'; g.beginPath(); g.moveTo(128, 20); g.lineTo(148, 160); g.lineTo(128, 180); g.lineTo(108, 160); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = fg; g.lineWidth = 28; g.beginPath(); g.moveTo(66, 172); g.lineTo(190, 172); g.stroke(); g.strokeStyle = '#f6c445'; g.lineWidth = 12; g.stroke();
    g.fillStyle = '#2fe0c6'; g.strokeStyle = fg; g.lineWidth = 10; g.beginPath(); g.arc(128, 172, 20, 0, 7); g.fill(); g.stroke(); g.lineWidth = 16; g.beginPath(); g.moveTo(128, 196); g.lineTo(128, 236); g.stroke(); }
  else if (art === 'moose') { g.fillStyle = '#efd9a7'; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(128 + s * 70, 70, 50, 30, s * .3, 0, 7); g.fill(); g.stroke(); }
    g.fillStyle = '#8a5a3c'; g.beginPath(); g.ellipse(128, 140, 62, 70, 0, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#a8775a'; g.beginPath(); g.ellipse(128, 186, 46, 34, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = ink; [-24, 24].forEach(x => { g.beginPath(); g.arc(128 + x, 126, 9, 0, 7); g.fill(); }); g.fillStyle = '#3b291f'; g.beginPath(); g.ellipse(190, 38, 18, 24, 0, 0, 7); g.fill(); g.fillStyle = '#d49a4a'; g.beginPath(); g.arc(190, 18, 13, 0, 7); g.fill(); }
  else if (art === 'gnome') { g.fillStyle = '#e2475b'; g.beginPath(); g.moveTo(70, 120); g.lineTo(140, 16); g.lineTo(190, 120); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#ffcfab'; g.beginPath(); g.arc(128, 138, 44, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#fbf7ee'; g.beginPath(); g.moveTo(84, 146); g.quadraticCurveTo(128, 260, 172, 146); g.quadraticCurveTo(128, 170, 84, 146); g.fill(); g.stroke();
    g.fillStyle = '#ff9d8c'; g.beginPath(); g.arc(128, 152, 13, 0, 7); g.fill(); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return (printCache[key] = t);
};
const shade = (hex, k) => new THREE.Color(hex).multiplyScalar(k);
// put clothes on a gnome: {top: 'Tee'|'Hoodie', topCol, art, pantsCol, socksCol, hat, beard}
const dress = (g, o) => {
  g.traverse(m => {
    if (/^OutfitTee/.test(m.name)) m.visible = o.top === 'Tee';
    if (/^OutfitHoodie/.test(m.name)) m.visible = o.top === 'Hoodie';
    if (!m.isMesh || !m.material || !m.material.name) return;
    const n = m.material.name, col = {Tee: o.topCol, Hoodie: o.topCol, HoodieTrim: shade(o.topCol, .8), Pants: o.pantsCol, Socks: o.socksCol, Hat: o.hat, Beard: o.beard}[n];
    if (col !== undefined) { m.material = m.material.clone(); m.material.color.set(col); }
    if (n === 'Print') { m.material = m.material.clone(); if (o.art) { m.material.map = printTex(o.art, o.topCol); m.material.transparent = true; m.material.alphaTest = .4; m.material.color.set(0xffffff); m.visible = true; } else m.visible = false; m.material.needsUpdate = true; }
  });
};
const pick = a => a[Math.floor(rnd() * a.length)];
const randomOutfit = hat => { const top = pick(PRODUCTS.filter(p => p.cat === 'shirts' || p.cat === 'hoodies')), pa = PRODUCTS.find(p => p.cat === 'pants'), so = pick(PRODUCTS.filter(p => p.cat === 'socks'));
  return {top: CATS[top.cat].top, topCol: COLS[pick(top.cols)], art: top.art, pantsCol: COLS[pick(pa.cols)], socksCol: COLS[pick(so.cols)], hat: hat || pick(HATS), beard: pick(BEARDS)}; };
const outfitFromCart = (items, hat, beard) => { const by = c => items.find(i => PRODUCTS.find(p => p.id === i.id).cat === c);
  const top = by('hoodies') || by('shirts'), pa = by('pants'), so = by('socks'), tp = top && PRODUCTS.find(p => p.id === top.id);
  return {top: tp ? CATS[tp.cat].top : 'Tee', topCol: COLS[top ? top.col : 'cream'], art: tp ? tp.art : 'sword', pantsCol: COLS[pa ? pa.col : 'blue'], socksCol: COLS[so ? so.col : 'butter'], hat, beard}; };
const HATS = [0xe2475b, 0x4f86f7, 0xf6c445, 0x3fbf7f, 0x9b6cf0, 0xf07fae, 0x36c2c9, 0xf2803a];
const BEARDS = [0xfbf7ee, 0xc9c2b8, 0x8a5a36, 0xe0803a, 0x3a2a35, 0xf6d48a];
let gnomeSrc = null, clothesSrc = null;
loadModel('clothes.json', gltf => { clothesSrc = gltf; });

/* ---------------- names: keep it friendly ---------------- */
// First line of defence only. Once orders are real, the server checks names again before a gnome goes public.
const LEET = {'0': 'o', '1': 'i', '2': 'z', '3': 'e', '4': 'a', '5': 's', '6': 'g', '7': 't', '8': 'b', '9': 'g', '@': 'a', '$': 's', '!': 'i', '|': 'i', '+': 't'};
const STEMS = ['nigg', 'nigga', 'niger', 'negro', 'chink', 'gook', 'kike', 'wetback', 'raghead', 'towelhead', 'tranny', 'retard', 'boong', 'gyppo', 'fuck', 'shit', 'cunt',
  'bitch', 'pussy', 'whore', 'slut', 'rape', 'nazi', 'hitler', 'porn', 'penis', 'vagina', 'wank', 'twat', 'nonce', 'pedo', 'faggot', 'dildo', 'jizz', 'semen', 'molest'];
const WORDS = ['fag', 'fags', 'coon', 'coons', 'spic', 'spics', 'paki', 'pakis', 'abo', 'abos', 'wog', 'wogs', 'dyke', 'dick', 'cock', 'anal', 'anus', 'cum', 'kkk', 'isis', 'sex', 'tits', 'ass', 'arse'];
const squash = s => s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/./g, ch => LEET[ch] || ch);
const collapse = s => s.replace(/(.)\1+/g, '$1');
const validName = raw => {
  const name = raw.replace(/\s+/g, ' ').trim();
  if (name.length < 2) return [null, 'Give your gnome a name (2 letters or more)'];
  if (name.length > 14) return [null, 'Keep it to 14 characters'];
  if (!/^[\p{L}\p{M}0-9 '\-]+$/u.test(name)) return [null, 'Letters, numbers, spaces, - and \' only'];
  if ((name.match(/\p{L}/gu) || []).length < 2) return [null, 'Needs at least two letters'];
  const sq = squash(name), flat = sq.replace(/[^a-z]/g, ''), col = collapse(flat), tokens = sq.split(/[^a-z]+/).filter(Boolean).map(collapse);
  const bad = STEMS.some(st => flat.includes(st) || (collapse(st).length >= 4 && col.includes(collapse(st)))) || WORDS.some(w => tokens.includes(collapse(w)) || flat === w);
  return bad ? [null, "Let's pick a friendlier name"] : [name, ''];
};

/* ---------------- planted gnomes: one per order, wandering the valley with a name tag ---------------- */
const SUPA = {url: '', key: ''};   // fill in once the shared database exists
const store = {
  hdr: () => ({apikey: SUPA.key, Authorization: 'Bearer ' + SUPA.key, 'Content-Type': 'application/json'}),
  async list() {
    if (SUPA.url) try { const r = await fetch(`${SUPA.url}/rest/v1/gnomes?select=id,name,outfit&order=created_at.desc&limit=80`, {headers: store.hdr()}); if (r.ok) return await r.json(); } catch {}
    try { return JSON.parse(localStorage.getItem('vael-gnomes2') || '[]'); } catch { return []; }
  },
  async add(g) {
    if (SUPA.url) { const r = await fetch(`${SUPA.url}/rest/v1/gnomes`, {method: 'POST', headers: {...store.hdr(), Prefer: 'return=representation'}, body: JSON.stringify(g)});
      if (!r.ok) throw new Error('Could not save your gnome, try again in a sec'); return (await r.json())[0]; }
    const all = await store.list(); const row = {...g, id: 'l' + Date.now()}; all.push(row); try { localStorage.setItem('vael-gnomes2', JSON.stringify(all)); } catch {} return row;
  }
};
const planted = [];
const tagTex = (text, me) => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 256; c.height = 64;
  g.font = '800 34px Gluten, cursive'; const w = Math.min(244, g.measureText(text).width + 34);
  g.fillStyle = '#2b1d3a'; g.beginPath(); g.roundRect((256 - w) / 2, 6, w, 50, 25); g.fill();
  g.fillStyle = me ? '#f6c445' : '#fff6e6'; g.beginPath(); g.roundRect((256 - w) / 2 + 4, 10, w - 8, 42, 21); g.fill();
  g.fillStyle = '#2b1d3a'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 33);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
const hashStr = s => { let h = 2166136261; for (const ch of String(s)) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return (h >>> 0) / 4294967296; };
const homeSpot = id => { let k = hashStr(id); for (let i = 0; i < 40; i++) { const a = k * 6.283, r = 4 + ((k * 7.3) % 1) * 16, x = Math.sin(a) * r, z = -6 - Math.cos(a) * r * .8;
  if (clearSpot(x, z) && groundY(x, z) < 1.2 && !planted.some(p => Math.hypot(p.hx - x, p.hz - z) < 1.6)) return [x, z]; k = hashStr(k + 'x' + i); } return [R(-4, 4), R(-4, 2)]; };
const myIds = (() => { try { return JSON.parse(localStorage.getItem('vael-my-gnomes') || '[]'); } catch { return []; } })();
const plantGnome = (row, fresh) => {
  if (!gnomeSrc) return null;
  const g = gnomeSrc.scene.clone(true), o = row.outfit || randomOutfit(); dress(g, o); g.scale.setScalar(.72); scene.add(g);
  const me = myIds.includes(String(row.id));
  const tag = new THREE.Sprite(new THREE.SpriteMaterial({map: tagTex(row.name, me), transparent: true, depthWrite: false, depthTest: false})); tag.scale.set(1.5, .375, 1); tag.renderOrder = 5; scene.add(tag);
  const mx = playAll(g, gnomeSrc.animations, 1.3, R(0, 1)), meshes = []; g.traverse(q => { if (q.isMesh) meshes.push(q); });
  const [hx, hz] = fresh ? [DOOR.x, DOOR.z + 1.5] : homeSpot(row.id);
  const r = {row, me, o: g, tag, mx, meshes, hx, hz, x: hx, z: hz, tx: hx, tz: hz, yaw: R(0, 6), idle: R(.5, 3), hop: fresh ? 1.6 : 0};
  if (fresh) { [r.hx, r.hz] = homeSpot(row.id); r.idle = 0; r.tx = r.hx; r.tz = r.hz; }
  planted.push(r); updateCount(); return r;
};
const updateCount = () => { const n = gnomes.length + planted.length; document.querySelectorAll('[data-gcount]').forEach(e => e.textContent = n); };
const growValley = async () => { (await store.list()).forEach(row => plantGnome(row, false)); updateCount(); };
const PL_SAYS = n => [`I'm ${n}!`, `${n}, nice to meet you`, 'Like my fit?', 'Fresh from the shop', 'Hehe', 'Lovely day for it'];
const updatePlanted = dt => {
  for (const r of planted) {
    if (r.idle > 0) { r.idle -= dt; if (r.idle <= 0) { r.tx = r.hx; r.tz = r.hz; for (let k = 0; k < 8; k++) { const a = R(0, 6.28), d = R(1, 3.2), x = r.hx + Math.cos(a) * d, z = r.hz + Math.sin(a) * d; if (clearSpot(x, z) && clearLine(r.x, r.z, x, z)) { r.tx = x; r.tz = z; break; } } } }
    const dx = r.tx - r.x, dz = r.tz - r.z, d = Math.hypot(dx, dz), moving = r.idle <= 0 && d > .05 && !(r.tripT > 0);
    r.fleeT = Math.max(0, (r.fleeT || 0) - dt);
    if (moving) { const st = Math.min(d, dt * (r.fleeT > 0 ? 3 : 1.1)); r.x += dx / d * st; r.z += dz / d * st; const ty = Math.atan2(dx, dz); r.yaw += Math.atan2(Math.sin(ty - r.yaw), Math.cos(ty - r.yaw)) * Math.min(1, dt * 6); }
    else if (r.idle <= 0) r.idle = R(2, 6);
    r.hop = Math.max(0, r.hop - dt * 2.2);
    const y = walkY(r.x, r.z) + Math.sin(Math.min(1, r.hop) * Math.PI) * .45;
    r.o.position.set(r.x, y, r.z); r.o.rotation.y = r.yaw + (r.hop > 1 ? (r.hop - 1) * 10 : 0); settle(r, moving, r.fleeT > 0 ? 2.6 : 1.25); tripPose(r.o, r.tripT || 0);
    r.tag.position.set(r.x, y + 1.08, r.z);
    r.tag.material.opacity = THREE.MathUtils.clamp((40 - camera.position.distanceTo(r.o.position)) / 10, 0, 1); r.tag.visible = renderPass.scene === scene;
  }
};
const pokePlanted = r => {
  if (Math.random() < .1) { r.hop = 1; bubble.textContent = SCARED[Math.floor(Math.random() * SCARED.length)]; bubbleG = r; bubbleT = 1.8; bubble.classList.add('on');
    scare(r.o, r.yaw, (x, z) => { r.tx = x; r.tz = z; r.idle = 0; r.fleeT = 1.6; }); return; }
  r.hop = 1; sfx.voice(); const L = PL_SAYS(r.row.name); bubble.textContent = L[Math.floor(Math.random() * L.length)]; bubbleG = r; bubbleT = 2; bubble.classList.add('on'); };
const plantedAt = () => { let best = null, bd = 1e9; for (const r of planted) { const h = ray.intersectObjects(r.meshes, false)[0]; if (h && h.distance < bd) { bd = h.distance; best = r; } } return best; };

/* ---------------- shop dressing: prints on the display clothes, text on the signs ---------------- */
const SIGNS = {Sign_Tees: ['TEES', 1.0], Sign_Hoodies: ['HOODIES', 1.1], Sign_Pants: ['PANTS', .9], Sign_Socks: ['SOCKS', .8], Sign_Checkout: ['CHECKOUT', 1.3], Sign_Open: ['OPEN', .5, '#fff6e6', .045]};
const signTex = (text, col = '#2b1d3a') => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 512; c.height = 128;
  g.fillStyle = col; let f = 84; g.font = `800 ${f}px Gluten, cursive`; while (g.measureText(text).width > 470) { f -= 4; g.font = `800 ${f}px Gluten, cursive`; }
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 256, 70); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const ARTS = ['burrow', 'sword', 'moose', 'gnome'];
const shopDressing = root => {
  root.updateMatrixWorld(true); let k = 0;
  const signs = []; root.traverse(o => { if (SIGNS[o.name]) signs.push(o); });
  for (const o of signs) { const [txt, w, col, dz] = SIGNS[o.name];
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w * .95, w * .95 / 4), new THREE.MeshBasicMaterial({map: signTex(txt, col), transparent: true, depthWrite: false}));
    p.position.set(0, 0, dz || .036); o.add(p); }
  root.traverse(o => { if (o.isMesh && o.material && o.material.name === 'FairyBulb') { o.material.emissive = new THREE.Color(0xffc36a); o.material.emissiveIntensity = 1.5; } });
  root.traverse(o => { if (o.isMesh && o.material && o.material.name === 'Print') {
    const host = o.parent && o.parent.children.find(c => c.isMesh && c.material && /^Disp/.test(c.material.name)), bg = host ? host.material.color.getHex() : 0xffffff;
    o.material = o.material.clone(); o.material.map = printTex(ARTS[k++ % ARTS.length], bg); o.material.transparent = true; o.material.alphaTest = .4; o.material.color.set(0xffffff); o.material.needsUpdate = true; } });
};

/* ---------------- product view: the shop blurred behind, a gnome wearing the piece ---------------- */
let pviewOpen = false, pviewR = null, pScene = null, pCam = null, pGnome = null, pItem = null, pState = {list: [], i: 0, col: '', size: ''}, pendingCat = null, afterLeave = null;
const pview = $('#pview'), pcan = $('#pcan');
const setupProductStage = () => {
  if (pviewR) return;
  pviewR = new THREE.WebGLRenderer({canvas: pcan, alpha: true, antialias: true}); pviewR.setPixelRatio(DPR); pviewR.outputColorSpace = THREE.SRGBColorSpace;
  pScene = new THREE.Scene(); pCam = new THREE.PerspectiveCamera(30, 1, .1, 50);
  pScene.add(new THREE.HemisphereLight(0xfff0e0, 0x8a6a8a, 1.6)); const k = new THREE.DirectionalLight(0xfff0d0, 2.4); k.position.set(3, 5, 6); pScene.add(k);
  const rim = new THREE.DirectionalLight(0xff9fd2, 1.2); rim.position.set(-4, 3, -3); pScene.add(rim);
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.06, .14, 56), toon(0xf2c45a)); disc.position.y = -.07; pScene.add(disc); outline(disc, 0, 1.2);
  const top = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 1.8, .02, 56), toon(0x3fbf7f)); top.position.y = .01; pScene.add(top);
};
const sizeStage = () => { if (!pviewR) return; const w = innerWidth, h = innerHeight; pviewR.setSize(w, h, false); pCam.aspect = w / h;
  const narrow = w < 760, a = w / h, d = narrow ? 17 : 9.2, lx = narrow ? -.25 : -.1 + .3 * Math.tan(Math.PI / 12) * d * a * 1.05;
  pCam.position.set(lx, narrow ? 3.2 : 2.0, d); pCam.lookAt(lx, narrow ? 1.25 : 1.35, 0);
  if (narrow) pCam.setViewOffset(w, h, 0, h * .27, w, h); else pCam.clearViewOffset(); pCam.updateProjectionMatrix(); };
addEventListener('resize', sizeStage);
const showProduct = () => {
  const p = pState.list[pState.i], cat = CATS[p.cat]; pState.col = pState.col && p.cols.includes(pState.col) ? pState.col : p.cols[0];
  const pimg = $('#pimg'); pimg.onerror = () => { setMode('3d'); }; pimg.src = `img/${p.id}-${pState.col}.jpg`; pimg.alt = `${p.name} in ${pState.col}, placeholder photo`;
  $('#pcat').textContent = cat.label; $('#pname').textContent = p.name; $('#pprice').textContent = money(p.price) + ' AUD'; $('#pdesc').textContent = p.desc;
  $('#pidx').textContent = `${pState.i + 1} of ${pState.list.length}`; $('#pnavw').style.display = pState.list.length > 1 ? '' : 'none';
  const cw = $('#pcols'); cw.replaceChildren(...p.cols.map(c => { const b = document.createElement('button'); b.type = 'button'; b.className = 'sw' + (c === pState.col ? ' on' : ''); b.style.background = '#' + COLS[c].toString(16).padStart(6, '0'); b.title = c; b.setAttribute('aria-label', c);
    b.onclick = () => { pState.col = c; showProduct(); sfx.tink(); }; return b; }));
  const sizes = SIZES[p.cat === 'socks' ? 'socks' : 'other']; if (!sizes.includes(pState.size)) pState.size = sizes[Math.min(2, sizes.length - 1)];
  const sw = $('#psizes'); sw.replaceChildren(...sizes.map(z => { const b = document.createElement('button'); b.type = 'button'; b.className = 'sz' + (z === pState.size ? ' on' : ''); b.textContent = z; b.onclick = () => { pState.size = z; showProduct(); sfx.tick(); }; return b; }));
  // stage: gnome wearing it, the piece floating beside
  if (pGnome) pScene.remove(pGnome); if (pItem) pScene.remove(pItem);
  if (gnomeSrc) { pGnome = gnomeSrc.scene.clone(true); const base = randomOutfit(0xe2475b); base.beard = 0xfbf7ee; base.top = 'Tee'; base.topCol = COLS.cream; base.art = null;
    if (cat.top) { base.top = cat.top; base.topCol = COLS[pState.col]; base.art = p.art; } else if (p.cat === 'pants') { base.pantsCol = COLS[pState.col]; base.topCol = COLS.butter; } else { base.socksCol = COLS[pState.col]; base.topCol = COLS.teal; base.pantsCol = COLS.ink; }
    dress(pGnome, base); const lower = p.cat === 'pants' || p.cat === 'socks'; pGnome.scale.setScalar(lower ? 1.55 : 1.25); pGnome.position.set(lower ? -1.05 : -1.15, 0, lower ? .9 : .55); pGnome.userData.lower = lower; pGnome.userData.mx = new THREE.AnimationMixer(pGnome);
    gnomeSrc.animations.forEach(c => { const a = pGnome.userData.mx.clipAction(c); a.play(); a.timeScale = .55; }); pScene.add(pGnome); }
  if (clothesSrc) { const src = clothesSrc.scene.getObjectByName(cat.item); if (src) {
    const SS = 1.3, grp = new THREE.Group(), stand = clothesSrc.scene.getObjectByName('Stand').clone(true); toonify(stand, {shadows: false, line: 1});
    const item = src.clone(true); toonify(item, {shadows: false, line: 1.1});
    item.traverse(m => { if (!m.isMesh) return; const n = m.material.name;
      if (/^Garment/.test(n)) { m.material = m.material.clone(); m.material.color.set(/Trim$/.test(n) ? shade(COLS[pState.col], .8) : COLS[pState.col]); }
      if (n === 'Print') { if (p.art) { m.material = m.material.clone(); m.material.map = printTex(p.art, COLS[pState.col]); m.material.transparent = true; m.material.alphaTest = .4; m.material.needsUpdate = true; } else m.visible = false; } });
    if (p.cat === 'socks') { item.scale.setScalar(1.25); item.position.set(0, -.02, 0); } else if (p.cat === 'pants') { item.scale.setScalar(1.1); item.position.set(0, .02, 0); } else item.scale.setScalar(1.02);
    grp.add(stand, item); grp.userData.item = item; grp.scale.setScalar(SS); grp.position.set(.55, 1.75 * SS, -.1); pItem = grp; pScene.add(grp); } }
};
const openCategory = key => {
  if (mode === 'valley') { pendingCat = key; enterDen(); return; }
  if (mode !== 'den') return;
  const hot = denHot.find(h => h.name === {shirts: 'Hot_Shirts', hoodies: 'Hot_Hoodies', pants: 'Hot_Pants', socks: 'Hot_Socks'}[key]);
  if (hot) { denOpen = hot; hot.getWorldPosition(denFocus); }
  setupProductStage(); sizeStage(); pState.list = PRODUCTS.filter(p => p.cat === key); pState.i = 0; pSpin = 0; pVel = 0; pState.col = ''; showProduct();
  pviewOpen = true; setMode('photo'); pview.classList.add('on'); document.documentElement.classList.add('pv'); sfx.chime(79);
};
const closeProduct = () => { pviewOpen = false; pview.classList.remove('on'); document.documentElement.classList.remove('pv'); closeCard(); };
const openHot = h => { if (h.name === 'Hot_Counter') { openCart(); return; } const key = {Hot_Shirts: 'shirts', Hot_Hoodies: 'hoodies', Hot_Pants: 'pants', Hot_Socks: 'socks'}[h.name]; if (key) openCategory(key); };
$('#pclose').addEventListener('click', closeProduct);
$('#pprev').addEventListener('click', () => { pState.i = (pState.i + pState.list.length - 1) % pState.list.length; showProduct(); sfx.swish(); });
$('#pnext').addEventListener('click', () => { pState.i = (pState.i + 1) % pState.list.length; showProduct(); sfx.swish(); });
const burst = el => { const r = el.getBoundingClientRect(), cols = ['#f6c445', '#ff9fd2', '#2fe0c6', '#fff6e6'];
  for (let i = 0; i < 16; i++) { const d = document.createElement('i'); d.className = 'sparkburst'; const a = i / 16 * 6.283 + Math.random() * .3, dist = 50 + Math.random() * 50;
    d.style.left = (r.left + r.width / 2) + 'px'; d.style.top = (r.top + r.height / 2) + 'px'; d.style.background = cols[i % 4];
    d.style.setProperty('--dx', Math.cos(a) * dist + 'px'); d.style.setProperty('--dy', Math.sin(a) * dist + 'px'); document.body.appendChild(d); setTimeout(() => d.remove(), 800); } };
$('#padd').addEventListener('click', e => { burst(e.currentTarget); });
$('#padd').addEventListener('click', () => { const p = pState.list[pState.i]; addToCart(p.id, pState.col, pState.size); toast(`${p.name} added`); sfx.chime(84);
  if (pGnome) { pGnome.userData.hop = 1; } });
let pSpin = 0, pVel = 0, pDrag = null;
pcan.addEventListener('pointerdown', e => { if (!pview.classList.contains('m3d')) return; pDrag = e.clientX; pcan.setPointerCapture(e.pointerId); });
pcan.addEventListener('pointermove', e => { if (pDrag === null) return; const d = (e.clientX - pDrag) * .012; pSpin += d; pVel = d; pDrag = e.clientX; });
const endDrag = () => { pDrag = null; }; pcan.addEventListener('pointerup', endDrag); pcan.addEventListener('pointercancel', endDrag);
const renderProduct = dt => {
  if (!pviewR || !pview.classList.contains('m3d')) return; const tt = t;
  if (pGnome) { pGnome.userData.mx.update(dt); pGnome.userData.hop = Math.max(0, (pGnome.userData.hop || 0) - dt * 2); pGnome.position.y = Math.sin((pGnome.userData.hop || 0) * Math.PI) * .4; pGnome.rotation.y = (pGnome.userData.lower ? .35 : .75) + Math.sin(tt * .5) * .15; }
  if (pDrag === null) { pSpin += pVel; pVel *= .92; }
  if (pItem) { pItem.rotation.y = -.2 + pSpin + (pDrag === null && Math.abs(pVel) < .002 ? Math.sin(tt * .45) * .32 : 0); const it = pItem.userData.item; if (it) it.rotation.z = Math.sin(tt * 1.3) * .025; }
  pviewR.render(pScene, pCam);
};


/* ---------------- photo / 3D switch and the size guide ---------------- */
const setMode = m => { pview.classList.toggle('m3d', m === '3d'); document.querySelectorAll('.pmode button').forEach(b => b.classList.toggle('on', b.dataset.m === m)); };
document.querySelectorAll('.pmode button').forEach(b => b.addEventListener('click', () => { setMode(b.dataset.m); sfx.tick(); }));
const SG = {
  shirts: {title: 'Tees', note: 'Relaxed unisex fit. Measured with the tee laid flat.', cols: ['Size', 'Chest width', 'Length', 'Sleeve'],
    rows: [['XS', 46, 69, 19], ['S', 49, 71, 20], ['M', 52, 74, 21], ['L', 55, 76, 22], ['XL', 58, 79, 23], ['XXL', 61, 81, 24]],
    how: ['<b>Chest width:</b> straight across, 2.5 cm below the armpits.', '<b>Length:</b> from the highest point of the shoulder down to the hem.', '<b>Sleeve:</b> shoulder seam to the end of the sleeve.']},
  hoodies: {title: 'Hoodies', note: 'Roomy unisex fit. Measured laid flat, not stretched.', cols: ['Size', 'Chest width', 'Length', 'Sleeve'],
    rows: [['XS', 51, 66, 60], ['S', 54, 68, 61], ['M', 57, 71, 62], ['L', 60, 73, 63], ['XL', 63, 76, 64], ['XXL', 66, 78, 65]],
    how: ['<b>Chest width:</b> straight across, 2.5 cm below the armpits.', '<b>Length:</b> from the top of the shoulder (not the hood) to the bottom of the waistband.', '<b>Sleeve:</b> shoulder seam to the end of the cuff.']},
  pants: {title: 'Trackies', note: 'Elastic waist with a drawcord, so there is some give.', cols: ['Size', 'Waist (relaxed)', 'Hip', 'Inseam'],
    rows: [['XS', 66, 96, 74], ['S', 70, 100, 76], ['M', 76, 106, 78], ['L', 82, 112, 79], ['XL', 88, 118, 80], ['XXL', 94, 124, 81]],
    how: ['<b>Waist:</b> across the top of the waistband, doubled, without stretching.', '<b>Hip:</b> across the widest part, doubled.', '<b>Inseam:</b> crotch seam down to the bottom of the cuff.']},
  socks: {title: 'Socks', note: 'Crew length. Pick by your usual shoe size.', cols: ['Size', "AU men's", "AU women's", 'EU'],
    rows: [['S', '3 to 6', '5 to 8', '35 to 39'], ['M', '7 to 10', '9 to 12', '40 to 44'], ['L', '11 to 14', '13+', '45 to 49']],
    how: ['<b>Between sizes?</b> Go up for comfort, down for a snugger fit.']}};
let sgUnit = 'cm', sgCat = 'shirts';
const sgDraw = () => { const g = SG[sgCat], conv = v => typeof v === 'number' ? (sgUnit === 'cm' ? v : (v / 2.54).toFixed(1)) : v;
  $('#sgtitle').textContent = g.title; $('#sgnote').textContent = g.note; document.querySelector('.sgunits').style.display = sgCat === 'socks' ? 'none' : '';
  const t = $('#sgtable'); t.replaceChildren();
  const hr = document.createElement('tr'); g.cols.forEach((c, i) => { const th = document.createElement('th'); th.textContent = c + (i && sgCat !== 'socks' ? ` (${sgUnit})` : ''); hr.appendChild(th); }); t.appendChild(hr);
  g.rows.forEach(r => { const tr = document.createElement('tr'); if (r[0] === pState.size) tr.style.background = 'rgba(47,224,198,.22)'; r.forEach(v => { const td = document.createElement('td'); td.textContent = conv(v); tr.appendChild(td); }); t.appendChild(tr); });
  $('#sgsteps').innerHTML = g.how.map(x => `<p>${x}</p>`).join('');
  const svg = $('#sgsvg'), INK = '#2b1d3a', A = (x1, y1, x2, y2, c) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="4" stroke-linecap="round" marker-start="url(#ah)" marker-end="url(#ah)"/>`;
  const defs = `<defs><marker id="ah" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#e2475b"/></marker></defs>`;
  const shapes = {shirts: '<path d="M70 30l-40 22 16 30 16-8v96h76V74l16 8 16-30-40-22c-6 14-18 20-30 20s-24-6-30-20z" fill="#fff6e6" stroke="' + INK + '" stroke-width="5" stroke-linejoin="round"/>' + A(66, 92, 134, 92, '#e2475b') + A(150, 36, 150, 168, '#e2475b'),
    hoodies: '<path d="M76 36c0-20 48-20 48 0l40 22 12 92h-22l-8-60v80H54V90l-8 60H24l12-92z" fill="#c9a7ff" stroke="' + INK + '" stroke-width="5" stroke-linejoin="round"/>' + A(60, 96, 140, 96, '#e2475b') + A(100, 44, 100, 168, '#e2475b'),
    pants: '<path d="M60 20h80l12 166h-40l-12-110-12 110H48z" fill="#9fc0ff" stroke="' + INK + '" stroke-width="5" stroke-linejoin="round"/>' + A(62, 34, 138, 34, '#e2475b') + A(112, 80, 124, 180, '#e2475b'),
    socks: '<path d="M80 20h40v100l34 22c14 9 8 36-14 36H86c-18 0-24-18-16-30z" fill="#ffe08a" stroke="' + INK + '" stroke-width="5" stroke-linejoin="round"/><path d="M80 40h40" stroke="#e2475b" stroke-width="8"/>'};
  svg.innerHTML = defs + shapes[sgCat]; };
const openSG = () => { sgCat = pState.list.length ? pState.list[pState.i].cat : 'shirts'; sgDraw(); $('#sizeui').classList.add('on'); sfx.pop(); };
$('#psg').addEventListener('click', openSG);
$('#sgclose').addEventListener('click', () => $('#sizeui').classList.remove('on'));
$('#sizeui').addEventListener('click', e => { if (e.target.id === 'sizeui') e.target.classList.remove('on'); });
document.querySelectorAll('.sgunits button').forEach(b => b.addEventListener('click', () => { sgUnit = b.dataset.u; document.querySelectorAll('.sgunits button').forEach(x => x.classList.toggle('on', x === b)); sgDraw(); }));

/* ---------------- cart ---------------- */
let cart = []; try { cart = JSON.parse(localStorage.getItem('vael-cart') || '[]'); } catch {}
let cartOpen = false;
const saveCart = () => { try { localStorage.setItem('vael-cart', JSON.stringify(cart)); } catch {} renderCart(); };
const addToCart = (id, col, size) => { const l = cart.find(c => c.id === id && c.col === col && c.size === size); if (l) l.qty++; else cart.push({id, col, size, qty: 1}); saveCart(); bumpCart(); };
const bumpCart = () => document.querySelectorAll('.cartpill').forEach(b => { b.classList.remove('bump'); void b.offsetWidth; b.classList.add('bump'); });
const cartTotal = () => cart.reduce((a, l) => a + PRODUCTS.find(p => p.id === l.id).price * l.qty, 0);
const renderCart = () => {
  const n = cart.reduce((a, l) => a + l.qty, 0); document.querySelectorAll('[data-ccount]').forEach(e => { e.textContent = n; e.classList.toggle('zero', !n); });
  const ul = $('#clines'); ul.replaceChildren(...cart.map((l, i) => { const p = PRODUCTS.find(q => q.id === l.id), li = document.createElement('li');
    li.innerHTML = `<i style="background:#${COLS[l.col].toString(16).padStart(6, '0')}"></i><div><b></b><span class="small"></span></div><div class="qty"><button type="button" aria-label="One less">−</button><span></span><button type="button" aria-label="One more">+</button></div><strong></strong>`;
    li.querySelector('b').textContent = p.name; li.querySelector('.small').textContent = `${l.col[0].toUpperCase() + l.col.slice(1)} · ${l.size}`; li.querySelector('.qty span').textContent = l.qty; li.querySelector('strong').textContent = money(p.price * l.qty);
    const [m, pl] = li.querySelectorAll('.qty button'); m.onclick = () => { l.qty--; if (l.qty <= 0) cart.splice(i, 1); saveCart(); sfx.tick(); }; pl.onclick = () => { l.qty++; saveCart(); sfx.tick(); };
    return li; }));
  $('#cempty').style.display = cart.length ? 'none' : ''; $('#ctotal').textContent = money(cartTotal()); $('#cgo').disabled = !cart.length;
};
const cartUI = $('#cartui');
const openCart = () => { cartOpen = true; cartUI.classList.add('on'); renderCart(); sfx.pop(); };
const closeCart = () => { cartOpen = false; cartUI.classList.remove('on'); };
document.querySelectorAll('[data-cart]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); openCart(); }));
$('#cclose').addEventListener('click', closeCart);
cartUI.addEventListener('click', e => { if (e.target === cartUI) closeCart(); });
$('#cshop').addEventListener('click', () => { closeCart(); if (mode === 'valley') enterDen(); });
document.querySelectorAll('[data-cat]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); closeCart(); if (pviewOpen) { openCategory(b.dataset.cat); return; } openCategory(b.dataset.cat); }));
const toastEl = $('#toast'); let toastT = 0;
const toast = msg => { toastEl.textContent = msg; toastEl.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove('on'), 1800); };
renderCart();

/* ---------------- checkout: make your gnome, then (placeholder) pay ---------------- */
let checkoutOpen = false; const ck = $('#checkout'), ckName = $('#jname'), ckErr = $('#jerr'), gpick = {hat: 0, beard: 0};
const hex = c => '#' + new THREE.Color(c).getHexString();
const drawPreview = () => { const svg = $('#jprev'), o = outfitFromCart(cart, HATS[gpick.hat], BEARDS[gpick.beard]);
  svg.querySelectorAll('.ph').forEach(e => e.setAttribute('fill', hex(HATS[gpick.hat]))); svg.querySelector('.pt').setAttribute('fill', hex(o.topCol));
  svg.querySelectorAll('.pb').forEach(e => e.setAttribute('fill', hex(BEARDS[gpick.beard]))); svg.querySelectorAll('.pp').forEach(e => e.setAttribute('fill', hex(o.pantsCol)));
  svg.querySelector('.phood').style.display = o.top === 'Hoodie' ? '' : 'none';
  const v = validName(ckName.value); $('#jprevname').textContent = v[0] || 'Your gnome'; };
[['hat', HATS], ['beard', BEARDS]].forEach(([k, list]) => { const row = $('#j' + k);
  list.forEach((c, i) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'sw' + (i === 0 ? ' on' : ''); b.style.background = hex(c); b.setAttribute('aria-label', k + ' colour ' + (i + 1));
    b.addEventListener('click', () => { gpick[k] = i; row.querySelectorAll('.sw').forEach(x => x.classList.toggle('on', x === b)); drawPreview(); sfx.tink(); }); row.appendChild(b); }); });
ckName.addEventListener('input', () => { drawPreview(); ckErr.textContent = ''; });
const step = n => { ck.dataset.step = n; ck.querySelectorAll('[data-s]').forEach(e => e.hidden = e.dataset.s !== String(n)); };
const openCheckout = () => { if (!cart.length) return; closeCart(); checkoutOpen = true; ck.classList.add('on'); step(1); drawPreview();
  $('#ksum').replaceChildren(...cart.map(l => { const p = PRODUCTS.find(q => q.id === l.id), li = document.createElement('li'); li.textContent = `${l.qty} × ${p.name} (${l.col}, ${l.size})`; const s = document.createElement('b'); s.textContent = money(p.price * l.qty); li.appendChild(s); return li; }));
  $('#ktotal').textContent = money(cartTotal()) + ' AUD'; setTimeout(() => ckName.focus(), 60); sfx.pop(); };
const closeCheckout = () => { checkoutOpen = false; ck.classList.remove('on'); };
$('#cgo').addEventListener('click', openCheckout);
$('#kclose').addEventListener('click', closeCheckout);
$('#knext').addEventListener('click', () => { const [n, err] = validName(ckName.value); if (!n) { ckErr.textContent = err; ckName.focus(); sfx.boing(); return; } ckErr.textContent = ''; $('#kgname').textContent = n; step(2); sfx.pop(); });
$('#kback').addEventListener('click', () => step(1));
$('#kplace').addEventListener('click', async () => {
  const [name] = validName(ckName.value); if (!name) { step(1); return; }
  const outfit = outfitFromCart(cart, HATS[gpick.hat], BEARDS[gpick.beard]);
  $('#kplace').disabled = true; $('#kmsg').textContent = 'Planting your gnome...';
  try {
    const row = await store.add({name, outfit}); row.id = String(row.id); myIds.push(row.id); try { localStorage.setItem('vael-my-gnomes', JSON.stringify(myIds)); } catch {}
    cart = []; saveCart(); $('#kmsg').textContent = ''; step(3); sfx.chime(84);
    $('#kdone').onclick = () => { closeCheckout(); closeProduct();
      afterLeave = () => { const r = plantGnome(row, true); cheer(); if (lenis) lenis.scrollTo('#map', {duration: 1.2}); else $('#map').scrollIntoView();
        if (r) setTimeout(() => { bubble.textContent = `Welcome to the valley, ${name}!`; bubbleG = r; bubbleT = 4; bubble.classList.add('on'); r.o.getWorldPosition(_v); _v.y += .6; for (let i = 0; i < 20; i++) spawn(_v, true); }, 1300); };
      if (mode === 'den') leaveDen(); else { const f = afterLeave; afterLeave = null; f(); } };
  } catch (err) { $('#kmsg').textContent = err.message; }
  $('#kplace').disabled = false;
});

/* ---------------- first-dibs list (placeholder: saved on this device until there's a mailing list) ---------------- */
$('#dform')?.addEventListener('submit', e => { e.preventDefault(); const v = $('#demail').value.trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)) { $('#dmsg').textContent = "That email doesn't look right"; return; }
  try { localStorage.setItem('vael-dibs', v); } catch {} $('#dmsg').textContent = "You're on the list. We'll ping you before Season 02 drops."; sfx.chime(84); cheer(); });
const stepMode = dt => {
  modeT += dt;
  if (mode === 'entering') {
    const q = Math.min(1, modeT / 1.5), e = q * q * (3 - 2 * q);
    camera.position.lerpVectors(enterFrom, DOOR_EYE, e); tmp.lerpVectors(enterLook, DOOR_LOOK, Math.min(1, e * 1.6)); camera.lookAt(tmp);
    if (modeT > 1.05) wipe.classList.add('closed');
    if (modeT > 1.6) { mode = 'den'; modeT = 0; renderPass.scene = denScene; renderPass.camera = denCam; document.documentElement.classList.add('den'); sfx.setDen(true);
      denCam.position.copy(DEN_EYE).add(V.set(0, 0, -1.2)); wipe.classList.remove('closed'); if (pendingCat) { const c = pendingCat; pendingCat = null; setTimeout(() => openCategory(c), 700); } }
  } else if (mode === 'leavingOut' && modeT > .55) {
    mode = 'leaving'; modeT = 0; renderPass.scene = scene; renderPass.camera = camera; document.documentElement.classList.remove('den'); sfx.setDen(false); wipe.classList.remove('closed'); lenis && lenis.start(); if (afterLeave) { const f = afterLeave; afterLeave = null; setTimeout(f, 300); }
  } else if (mode === 'leaving') {
    const q = Math.min(1, modeT / 1.4), e = q * q * (3 - 2 * q);
    tmp2.copy(camera.position); camera.position.lerpVectors(DOOR_EYE, tmp2, e); if (q >= 1) mode = 'valley';
  }
};
const denFrame = (dt, time) => {
  // look around with the mouse, lean towards whatever is open
  const yaw = -pmx * .55, pitch = pmy * .14;
  tmp.copy(denFocus).sub(DEN_EYE).normalize();
  const base = Math.atan2(tmp.x, tmp.z) + (denOpen ? 0 : yaw), el = Math.asin(THREE.MathUtils.clamp(tmp.y, -1, 1)) - (denOpen ? 0 : pitch);
  const eye = tmp2.copy(DEN_EYE).add(V.set(0, 0, denOpen ? .55 : 0).applyAxisAngle(Yax, base));
  denCam.position.lerp(eye, Math.min(1, dt * 3));
  const look = V.set(Math.sin(base) * Math.cos(el), Math.sin(el), Math.cos(base) * Math.cos(el)).multiplyScalar(4).add(denCam.position);
  denCam.userData.look = (denCam.userData.look || look.clone()).lerp(look, Math.min(1, dt * 4)); denCam.lookAt(denCam.userData.look);
  // fire, lantern and screens
  const fl = .75 + .25 * Math.sin(time * 9) * Math.sin(time * 5.3 + 1);
  fireL.intensity = 7 + fl * 4; denKey.intensity = 8.5 + Math.sin(time * 2.1) * .4;
  flames.forEach(f => { const i = f.userData.i; f.scale.set(.32 + .05 * Math.sin(time * 11 + i), (.5 + .12 * Math.sin(time * 8 + i * 2)) * (i === 1 ? 1.25 : .9), 1); });
  drawArcade(time);
  // hover + highlight
  if (denRoot) {
    ray.setFromCamera(ptr, denCam); const hit = ray.intersectObjects(denMeshes, false)[0]; const h = hit ? hotOf(hit.object) : null;
    if (h !== denHover) { denHover = h; document.body.classList.toggle('hoverhot', !!h); if (h) { hint.textContent = LABEL[h.name]; hint.classList.add('on'); sfx.tick(); } else hint.classList.remove('on'); }
    for (const o of denHot) { const k = o === denHover || o === denOpen ? 1.035 : 1; o.scale.lerp(V.set(o.userData.base.x * k, o.userData.base.y * k, o.userData.base.z * k), Math.min(1, dt * 10)); }
  }
};
addEventListener('pointermove', e => { hint.style.transform = `translate(${e.clientX + 16}px, ${e.clientY + 14}px)`; });

/* ---------------- loop ---------------- */
const k0 = keyFor(0, narrowQ()); const cur = {p: new THREE.Vector3(...k0.p), t: new THREE.Vector3(...k0.t), tilt: k0.tilt, spin: 0};
let lastQuack = 0, lastSpin = 0, lastIdx = -1, perfT = 0, perfN = 0, perfGood = 0, windTime = 0, t = 0, sparkT = 0, glintT = 0, introT = -1, lastF = 0, wind = 1;
const clock = new THREE.Clock();
const resize = () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); denCam.aspect = camera.aspect; denCam.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight); bloom.resolution.set(innerWidth, innerHeight); finishPass.uniforms.uAspect.value = innerWidth / innerHeight; U.uRes.value.set(innerWidth * DPR, innerHeight * DPR); measure(); };
addEventListener('resize', resize); addEventListener('load', measure); resize(); document.fonts.ready.then(measure);
let pmx = 0, pmy = 0;
const up = new THREE.Vector3(0, 1, 0), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();

const frame = time => {
  lenis && lenis.raf(time);
  const dt = Math.min(clock.getDelta(), .1); t += dt;
  const f = sectionF(lenis && !SNAP ? lenis.scroll : scrollY);
  const scrollV = Math.abs(f - lastF) / Math.max(dt, 1e-3); lastF = f;
  paint(f); sampleKeys(f);
  const k = SNAP ? 1 : 1 - Math.exp(-dt * (reduce ? 12 : 2.8));
  cur.p.lerp(target.p, k); cur.t.lerp(target.t, k);
  cur.tilt += (target.tilt - cur.tilt) * (SNAP ? 1 : 1 - Math.exp(-dt * 4)); cur.spin += (target.spin - cur.spin) * (SNAP ? 1 : 1 - Math.exp(-dt * 3.4));
  pmx += (mx - pmx) * .04; pmy += (my - pmy) * .04;
  // gentle hand-held drift + mouse parallax, scaled by distance
  const dist = cur.p.distanceTo(cur.t), sway = reduce ? 0 : 1;
  camera.position.copy(cur.p).add(tmp.set(Math.sin(t * .31) * .05 * dist * sway + pmx * .06 * dist, Math.sin(t * .23) * .03 * dist * sway + pmy * .04 * dist, 0));
  camera.lookAt(cur.t);
  if (SNAP && window.__cam) { camera.position.set(...window.__cam.p); camera.lookAt(...window.__cam.t); }
  sky.position.copy(camera.position); skyGroup.position.copy(camera.position);

  // sword: drop-in intro, spin, bob
  let drop = 0, introSpin = 0;
  if (introT >= 0 && introT < 1.6) { introT += dt; const q = Math.min(1, introT / 1.4), e = 1 - Math.pow(1 - q, 3); drop = (1 - e) * 9; introSpin = (1 - e) * 4; if (q >= 1 && halo) { halo.getWorldPosition(_v); for (let i = 0; i < 16; i++) spawn(_v, true); introT = 9; sfx.land(); cheer(); } }
  rig.position.set(SWORD.x, SWORD.y + drop, SWORD.z); rig.rotation.z = cur.tilt;
  spin.rotation.y = (cur.spin + introSpin) * Math.PI + (reduce ? 0 : Math.sin(t * .6) * .16 + pmx * .22);
  spin.rotation.x = reduce ? 0 : -pmy * .07;
  bob.position.y = reduce ? 0 : Math.sin(t * 1.4) * .08;
  blob.scale.setScalar((.85 - bob.position.y * 1.2 - Math.min(drop, 3) * .1) * SC);
  blob.material.opacity = (.18 - Math.min(drop, 9) * .015) * (1 - .4 * night);

  // wind gusts drive grass, trees and petals
  wind = 1 + Math.max(0, Math.sin(t * .25)) ** 3 * .55 + Math.min(scrollV * .12, .5);
  windTime += dt * (reduce ? .3 : .75 + wind * .3); U.uTime.value = windTime;

  if (halo) {
    const pulse = .5 + .5 * Math.sin(t * 2.2); pokeT = Math.max(0, pokeT - dt * 1.6);
    gemMats.forEach(m => m.emissiveIntensity = .25 + pulse * .25 + night * .6 + pokeT * .9);
    halo.material.opacity = .32 + pulse * .25 + night * .5 + pokeT * .6;
    halo.scale.setScalar((.6 + pulse * .12 + night * .35 + pokeT * .5) * SC);
    const camNear = THREE.MathUtils.smoothstep(camera.position.distanceTo(rig.position), 2.5, 6);
    pillar.material.opacity = (.14 + pulse * .06 + night * .4 + pokeT * .3) * Math.max(0, 1 - Math.abs(cur.tilt) / .9) * camNear;
    halo.material.opacity *= .35 + .65 * camNear;
    ring.material.opacity = .22 + pulse * .12 + night * .3; ring.scale.setScalar(1 + pulse * .08 + pokeT * .3);
    sparkT -= dt; if (sparkT < 0 && !reduce) { sparkT = 1.4 + Math.random() * 1.4; _v.set((Math.random() - .5) * .5, (Math.random() * 1.9 - .1) - MID * S + .2, .15).applyMatrix4(bob.matrixWorld); spawn(_v); }
    glintT += dt; if (glintT > 8 && !reduce) { glintT = 0; for (let i = 0; i < 3; i++) setTimeout(() => { _v.set(.08, .3 + i * .55 - MID * S + .5, .12).applyMatrix4(bob.matrixWorld); spawn(_v); }, i * 140); }
    if (f > 1.5 && f < 2.5) { ray.setFromCamera(ptr, camera); hoverGem = ray.intersectObjects(gems, false).length > 0; } else hoverGem = false;
    document.body.classList.toggle('hovergem', hoverGem);
  }
  for (const s of sparks) if (s.visible) { const u = s.userData; u.life += dt; const q = u.life / u.dur; if (q >= 1) { s.visible = false; continue; }
    s.position.addScaledVector(u.v, dt); if (u.burst) u.v.y -= dt * 2.2; const sc = u.size * Math.sin(q * Math.PI) * (u.burst ? 1 : 1.2); s.scale.set(sc, sc, 1); s.material.rotation += dt * (u.burst ? 4 : 1.5); }

  // Blender animations
  for (const m of mixers) m.update(dt);
  // birds circle the valley in loose flocks
  for (const b of birds) {
    const {f: fl} = b; b.a += fl.w * dt * (reduce ? .3 : 1);
    const a = b.a, cx = fl.c[0] + Math.sin(a) * fl.r, cz = fl.c[2] + Math.cos(a) * fl.r * .6;
    const tx = Math.cos(a) * Math.sign(fl.w), tz = -Math.sin(a) * .6 * Math.sign(fl.w);
    const len = Math.hypot(tx, tz), nx = -tz / len, nz = tx / len;
    b.o.position.set(cx + nx * b.dx, fl.c[1] + Math.sin(t * .9 + b.ph) * .8 + b.dy + Math.sin(a * 2) * 1.5, cz + nz * b.dx);
    b.o.lookAt(tmp2.set(b.o.position.x + tx, b.o.position.y + Math.cos(t * .9 + b.ph) * .1, b.o.position.z + tz));
    b.o.rotateZ(-Math.sign(fl.w) * .35);
  }
  // bees circle a flower, then zip to another
  for (const b of bees) {
    b.t -= dt; if (b.t < 0) { const f = pickFlower(); b.to.set(f[0], f[1] + .55, f[2]); b.t = R(2.5, 5.5); }
    if (b.to.lengthSq()) b.c.lerp(b.to, Math.min(1, dt * 1.4));
    b.a += b.w * dt; b.prev.copy(b.o.position);
    b.o.position.set(b.c.x + Math.cos(b.a) * b.r, b.c.y + Math.sin(t * 7 + b.a) * .06 + Math.sin(b.a * 2) * .12, b.c.z + Math.sin(b.a) * b.r);
    tmp2.copy(b.o.position).sub(b.prev); if (tmp2.lengthSq() > 1e-7) b.o.lookAt(tmp2.multiplyScalar(5).add(b.o.position));
  }
  // butterflies drift lazily between spots
  for (const b of flies) {
    const dx = b.tx - b.x, dz = b.tz - b.z, d = Math.hypot(dx, dz);
    if (d < .5) { b.tx = R(-11, 11); b.tz = R(-11, -1); }
    b.x += dx / (d || 1) * dt * .9 + Math.sin(t * 1.3 + b.ph) * dt * .6; b.z += dz / (d || 1) * dt * .9 + Math.cos(t * 1.1 + b.ph) * dt * .6;
    b.prev.copy(b.o.position);
    b.o.position.set(b.x, groundY(b.x, b.z) + 1.3 + Math.sin(t * 1.7 + b.ph) * .5, b.z);
    tmp2.copy(b.o.position).sub(b.prev); if (tmp2.lengthSq() > 1e-7) b.o.lookAt(tmp2.multiplyScalar(5).add(b.o.position));
  }
  // gnomes: walk out of the burrow, follow the paths, pop home for a bit, come back out
  for (const g of gnomes) {
    if (g.state === 'inside') { g.timer -= dt; if (g.timer < 0 && loaded) { g.state = 'out'; g.o.visible = true; g.x = DOOR.x; g.z = DOOR.z; g.yaw = BUR.yaw; g.hop = 1; g.home = R(30, 70); g.at = 'D'; g.prev = null; g.route = [YARD.clone()]; g.ri = 0; } continue; }
    g.home -= dt;
    if (g.state === 'out' && g.home < 0 && g.look <= 0) { g.state = 'going'; const nodes = bfs(g.at, 'D'); g.route = (nodes.length > 1 ? legs(nodes) : []).concat([DOOR.clone()]); g.ri = 0; }
    if (g.ri >= g.route.length) {
      if (g.state === 'going') { g.state = 'inside'; g.o.visible = false; g.timer = R(5, 12); if (bubbleG === g) bubbleT = 0; continue; }
      if (Math.random() < .3 && !g.idle) { g.idle = R(1, 3); if (Math.random() < .5 && g.o.position.distanceTo(camera.position) < 10 && t - lastBoing > 1.2) { g.hop = 1; lastBoing = t; sfx.boing(); } }
      if (g.idle <= 0) nextLeg(g);
    }
    g.idle = Math.max(0, g.idle - dt); g.look = Math.max(0, g.look - dt); g.spinT = Math.max(0, g.spinT - dt * 1.4);
    const tgt = g.route[Math.min(g.ri, g.route.length - 1)];
    let dx = 0, dz = 0, d = 0;
    if (tgt) { const nx0 = g.route[Math.min(g.ri + 1, g.route.length - 1)] || tgt, sx = nx0.x - tgt.x, sz = nx0.z - tgt.z, sl = Math.hypot(sx, sz) || 1;
      const ox = g.state === 'going' && g.ri >= g.route.length - 2 ? 0 : -sz / sl * g.off, oz = g.state === 'going' && g.ri >= g.route.length - 2 ? 0 : sx / sl * g.off;
      dx = tgt.x + ox - g.x; dz = tgt.z + oz - g.z; d = Math.hypot(dx, dz); if (d < .3) g.ri++; }
    const moving = d > .05 && g.idle <= 0 && g.look <= 0 && !(g.tripT > 0);
    const want = g.look > 0 ? Math.atan2(camera.position.x - g.x, camera.position.z - g.z) : g.idle > 0 ? g.yaw + Math.sin(t * 2 + g.off * 9) * .02 : Math.atan2(dx, dz);
    let dy = want - g.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); g.yaw += dy * Math.min(1, dt * 6);
    g.fleeT = Math.max(0, (g.fleeT || 0) - dt);
    const sp = (reduce ? .4 : 1) * g.speed * (g.fleeT > 0 ? 2.4 : 1), step = moving ? Math.min(d, sp * dt) : 0;
    if (d > 1e-4) { g.x += dx / d * step; g.z += dz / d * step; }
    g.hop = Math.max(0, g.hop - dt * 1.8);
    g.o.position.set(g.x, walkY(g.x, g.z) + Math.sin(g.hop * Math.PI) * .45, g.z); g.o.rotation.y = g.yaw + (1 - Math.cos(g.spinT * Math.PI)) * Math.PI;
    settle(g, moving, Math.max(.4, step / Math.max(dt, 1e-3) / 1.6)); tripPose(g.o, g.tripT || 0);
  }
  if (bubbleT > 0 && bubbleG) { bubbleT -= dt; _v.copy(bubbleG.o.position); _v.y += 1.15; _v.project(camera);
    bubble.style.transform = `translate(${(_v.x * .5 + .5) * innerWidth}px, ${(-_v.y * .5 + .5) * innerHeight}px) translate(-50%, -100%)`; if (bubbleT <= 0) bubble.classList.remove('on'); }
  if (mode === 'valley' && t % .2 < dt) { const hg = gnomeAt(); hoverGnome = hg; document.body.classList.toggle('hovergnome', !!hg);
    const hb = !hg && burrowMeshes.length && ray.intersectObjects(burrowMeshes, false).length > 0;
    if (hb !== hoverBurrow) { hoverBurrow = hb; document.body.classList.toggle('hoverhot', hb); hint.textContent = 'Step inside the shop'; hint.classList.toggle('on', hb); } }
  // ducks paddle round the pond and drift along the river
  updateMoose(dt); updatePlanted(dt); updatePuffs(dt); updateFun(dt); if (pviewOpen) renderProduct(dt);
  for (const d of ducks) {
    d.hop = Math.max(0, d.hop - dt * 1.6);
    if (d.pond) { d.a += d.w * dt; const x = pond.position.x + Math.cos(d.a) * d.r * 1.2, z = pond.position.z + Math.sin(d.a) * d.r; d.o.position.set(x, pond.position.y + .04, z); d.o.rotation.y = Math.atan2(-Math.sin(d.a) * d.w, Math.cos(d.a) * d.w); d.o.position.y += Math.sin(d.hop * Math.PI) * .4; d.o.rotation.z = Math.sin(d.hop * 18) * d.hop * .3; }
    else { d.u += d.du * dt; if (d.u > .97 || d.u < .6) d.du *= -1; const p = riverIn.getPointAt(d.u), tg = riverIn.getTangentAt(d.u);
      d.o.position.set(p.x - tg.z * d.off, groundY(p.x, p.z) + .07, p.z + tg.x * d.off); d.o.rotation.y = Math.atan2(tg.x * Math.sign(d.du), tg.z * Math.sign(d.du)); d.o.position.y += Math.sin(d.hop * Math.PI) * .4; d.o.rotation.z = Math.sin(d.hop * 18) * d.hop * .3; }
  }
  if (ducks.length && t - lastQuack > 14 && Math.random() < dt * .15 && camera.position.distanceTo(pond.position) < 18) { lastQuack = t; sfx.quack(); }
  // chimney smoke puffs
  for (const s of smoke) { const S0 = s.userData.src; s.userData.t = (s.userData.t + dt * .16) % 1; const q = s.userData.t; s.position.set(S0.x + Math.sin(q * 6 + t * .5) * .25 + q * 1.6 * (wind - .6), S0.y + q * 4.5, S0.z - q * .6);
    s.scale.setScalar((.35 + q * 1.3) * s.userData.big); s.material.opacity = Math.sin(q * Math.PI) * .9; }
  // lights come on in the burrow at night
  burrowGlass.forEach(m => m.emissiveIntensity = night * 1.4); villageGlass.forEach(m => m.emissiveIntensity = night * 1.6);
  lantern.material.opacity = night * (.75 + .15 * Math.sin(t * 7) * Math.sin(t * 3.1));
  riverU.uLight.value = 1 - night * .55;
  // clouds drift
  for (const c of clouds) { c.position.x += c.userData.v * dt * 1.2; if (c.position.x > 260) c.position.x = -260; }
  // pond ripples
  for (const r of ripples) { r.userData.t = (r.userData.t + dt * .28) % 1; const q = r.userData.t; r.scale.setScalar(.2 + q * 1.6); r.material.opacity = (1 - q) * .8; if (q < .01) r.position.set(R(-1.5, 1.5), .05, R(-1, 1)); }
  // petals ride the wind around the camera's focus
  if (PN) {
    const cx = cur.t.x, cz = cur.t.z;
    for (let i = 0; i < PN; i++) { const d = pData[i];
      d.p.x += (.55 * wind + Math.sin(t * .7 + i) * .35) * d.w * dt; d.p.y += (Math.sin(t * 1.1 + i * 1.7) * .18 - .32) * dt; d.p.z += Math.cos(t * .5 + i) * .15 * dt;   // leaves: slow fall, gentle sideways sway
      if (d.p.y < .15 || Math.abs(d.p.x - cx) > 30 || Math.abs(d.p.z - cz) > 28) { d.p.set(cx + R(-24, 22), R(6, 12), cz + R(-22, 12)); }
      d.r.x = Math.sin(t * 1.2 + i) * .9; d.r.z = Math.sin(t * .9 + i * 2.3) * .7; d.r.y += dt * .35 * d.w; Q.setFromEuler(d.r); M4.compose(d.p, Q, Sv.setScalar(d.s)); petals.setMatrixAt(i, M4); }
    petals.instanceMatrix.needsUpdate = true;
  }
  // fireflies
  if (night > .01) { for (let i = 0; i < FN; i++) { const [x, y, z, ph] = fBase[i]; fPos[i * 3] = x + Math.sin(t * .7 + ph) * .8; fPos[i * 3 + 1] = y + Math.sin(t * 1.1 + ph * 2) * .4; fPos[i * 3 + 2] = z + Math.cos(t * .6 + ph) * .8; } ffGeo.attributes.position.needsUpdate = true; ffMat.size = .45 + .15 * Math.sin(t * 3); }

  // light trail while the sword is turning fast
  const spinNow = cur.spin + introSpin, spinV = Math.abs(spinNow - lastSpin) / Math.max(dt, 1e-3); lastSpin = spinNow;
  pushTrail(); trMat.uniforms.uO.value += (Math.min(1, Math.max(0, spinV - .25) * .8) - trMat.uniforms.uO.value) * Math.min(1, dt * 8);
  // section change swish
  const sIdx = Math.round(f); if (sIdx !== lastIdx) { if (lastIdx >= 0) sfx.swish(); lastIdx = sIdx; }
  // mix the soundscape from what's on screen
  let beeNear = 0; for (const b of bees) beeNear = Math.max(beeNear, 1 - b.o.position.distanceTo(camera.position) / 7);
  sfx.update({night, wind, spin: spinV, bee: Math.max(0, beeNear)});
  finishPass.uniforms.uTime.value = t; finishPass.uniforms.uNight.value = night;
  bloom.strength = (.22 + night * .3) * (.45 + .55 * THREE.MathUtils.smoothstep(camera.position.distanceTo(rig.position), 2.5, 6));
  // keep it smooth: drop resolution if frames are slow, raise it back when there's headroom
  perfT += dt; perfN++;
  if (perfT > 1.5) { const avg = perfT / perfN; perfT = perfN = 0;
    if (avg > 1 / 50 && DPR > .75) setDPR(Math.max(.75, DPR - .25));
    else if (avg < 1 / 57 && DPR < MAXDPR) { if (++perfGood > 2) { setDPR(Math.min(MAXDPR, DPR + .25)); perfGood = 0; } } else perfGood = 0; }
  if (mode !== 'valley') stepMode(dt);
  if (mode === 'den' || mode === 'leavingOut') denFrame(dt, t);
  // tilt-shift: keep the sword (or the den) in focus, soften the top and bottom of frame
  const inDen = renderPass.scene === denScene;
  _v.copy(rig.position).project(camera);
  const focus = inDen ? .5 : THREE.MathUtils.clamp(_v.y * .5 + .5, .25, .75), amt = reduce ? 0 : inDen ? 1.1 : 1.7;
  tiltH.uniforms.r.value = tiltV.uniforms.r.value = focus; tiltH.uniforms.h.value = amt / innerWidth; tiltV.uniforms.v.value = amt / innerHeight;
  composer.render();
  requestAnimationFrame(frame);
};
requestAnimationFrame(frame);
if (SNAP) window.__vael = {gnomes, camera, moose, planted, PRODUCTS, cart, openCategory, getMode: () => mode, validName, gnomeScreen: () => { for (const g of [...planted, ...gnomes.filter(q => q.o.visible)]) { g.o.getWorldPosition(tapV); tapV.y += .35; tapV.project(camera); const x = (tapV.x * .5 + .5) * innerWidth, y = (-tapV.y * .5 + .5) * innerHeight; if (tapV.z < 1 && x > 20 && x < innerWidth - 20 && y > 120 && y < innerHeight - 160) return [x, y, tapV.z]; } return [-1, -1, 2]; }, deckTest: () => { const g = gnomes.find(q => q.o.visible) || gnomes[0]; g.o.visible = true; g.x = BRIDGE.x; g.z = BRIDGE.z; g.route = [BRIDGE.clone()]; g.ri = 0; g.idle = 5; return [g.x, g.z, +walkY(g.x, g.z).toFixed(2), +groundY(g.x, g.z).toFixed(2)]; }, bridges: () => [BRIDGE, BRIDGE2, BWS, BWN, BRIDGE2_U].map(v => v.x !== undefined ? [+v.x.toFixed(1), +v.z.toFixed(1)] : v), funTest: k => { if (k === "trip") trip(planted[0]); if (k === "sneeze") sneezeMoose(); if (k === "party") { partyT = 8; toast("Gnome party!"); } if (k === "duck") { const d = ducks[0]; d.hop = 1; } return k; }, scareTest: () => { const r = planted[0]; if (r) { const m = Math.random; Math.random = () => .05; pokePlanted(r); Math.random = m; return [r.x, r.z]; } }, openCart, openCheckout, openSG};
