// Interactive ATARIA AT-SM23 for the guide: the real model on a stone podium by a fluted wall.
// Clear bowl, attachments, planetary motion, speed dial, timer, tilting head, camera close-ups.
// Build: sh guide/tools/3d/viewer/build.sh  ->  guide/3d/viewer.js. API at the bottom: mount(host).
import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const AXIS = new T.Vector3(-0.108, 0.285, 0);     // ось чаши под головой
const DIAL = new T.Vector3(0.1303, 0.0985, 0);    // центр ручки скоростей
const ORBIT = 0.024;                              // вынос насадки от оси: планетарное вращение
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

const STEP = 36.6 * Math.PI / 180;                // one dial step, measured on the real dial photo
const SEAM = 0.216, HINGE = new T.Vector3(0.196, SEAM, 0), TILT = -44 * Math.PI / 180; // tilt line of the head
// camera targets: point, distance, azimuth, elevation
const VIEWS = {
  full: [[-0.012, 0.2, 0], 1.16, -0.32, 0.17], run: [[-0.024, 0.198, 0], 1.06, -0.36, 0.24], up: [[0.01, 0.29, 0], 1.5, -0.34, 0.14],
  dial: [[0.124, 0.1, 0.09], 0.42, 0.12, 0.1], lever: [[0.12, 0.165, 0.09], 0.42, 0.16, 0.1], display: [[0.134, 0.3, 0.09], 0.38, 0.1, 0.06],
  lid: [[-0.12, 0.27, 0], 0.66, -0.5, 0.42], port: [[-0.17, 0.33, 0], 0.62, -1.12, 0.2],
};

function studio(renderer) {
  const s = new T.Scene(), box = (c, i, w, h, p) => {
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(i), side: T.DoubleSide }));
    m.position.set(...p); m.lookAt(0, 0, 0); s.add(m);
  };
  s.background = new T.Color("#1b1310");
  box("#fff1dc", 9, 5, 2.2, [0, 6, 1]);        // top softbox
  box("#ffe3c4", 9, 0.9, 5, [-6, 1.5, -2]);
  box("#ffe8d0", 7, 0.7, 5, [6, 2, -3]);
  box("#fbf4ec", 5, 1.6, 4, [4.5, 1.6, 5]);
  box("#fff6ea", 3.6, 1.3, 5, [-3.5, 1.5, 6]);
  box("#e2dad1", 1.15, 9, 5, [0, 1, 8]);        // broad soft front, keeps the steel from going black
  box("#ffe6c4", 2.2, 0.5, 5, [1.6, 1.5, 7]);
  box("#b3a597", 1.05, 9, 3, [0, -3.2, 6]);    // podium bounce in the lower half of the bowl
  box("#2a1d17", 1, 14, 14, [0, -5, 0]);
  const p = new T.PMREMGenerator(renderer), t = p.fromScene(s, 0.02).texture; p.dispose(); return t;
}

// Set: fluted wall, floor and round stone podium, as on the studio photo
function makeSet(scene) {
  const PITCH = Math.PI * 2 / 150, R = 1.5, seg = 12, n = 90, H = 2.2, pos = [], idx = [];
  for (let i = 0; i <= n * seg; i++) {
    const a = (i / seg - n / 2) * PITCH, u = (i % seg) / seg, rib = Math.sqrt(Math.max(0, 1 - (2 * u - 1) ** 2)), r = R - rib * 0.026;
    for (const y of [-0.05, H]) pos.push(Math.sin(a) * r, y, -Math.cos(a) * r);
    if (i) { const k = i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
  }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  const wall = new T.Mesh(g, new T.MeshStandardMaterial({ color: "#54463c", roughness: 0.88, envMapIntensity: 0.12, side: T.DoubleSide })); scene.add(wall);
  const floor = new T.Mesh(new T.CircleGeometry(3, 64), new T.MeshStandardMaterial({ color: "#4d423a", roughness: 0.96, envMapIntensity: 0.12 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.052; floor.receiveShadow = true; scene.add(floor);
  // speckled stone
  const c = document.createElement("canvas"); c.width = c.height = 256; const x = c.getContext("2d"); x.fillStyle = "#79685c"; x.fillRect(0, 0, 256, 256);
  let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 2600; i++) { x.fillStyle = rnd() > 0.5 ? "rgba(255,235,215,.10)" : "rgba(40,22,12,.12)"; const q = rnd() * 2.2; x.fillRect(rnd() * 256, rnd() * 256, q, q); }
  const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.wrapS = tex.wrapT = T.RepeatWrapping; tex.repeat.set(3, 3);
  const prof = [[0, 0], [0.352, 0], [0.358, -0.002], [0.36, -0.008], [0.36, -0.052]].map((p) => new T.Vector2(...p)).reverse();
  const pod = new T.Mesh(new T.LatheGeometry(prof, 120), new T.MeshStandardMaterial({ map: tex, roughness: 0.92, envMapIntensity: 0.16 })); pod.position.y = -0.0012; pod.receiveShadow = true; scene.add(pod);
  // the wall stays behind the machine: it turns with the camera in whole ribs, so the ribs look fixed
  return (az) => { wall.rotation.y = -Math.round(-az / PITCH) * PITCH; };
}

const tube = (pts, r, seg = 60, closed = false) => new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => new T.Vector3(...p)), closed, "centripetal"), seg, r, 12, closed);
function attachments() {
  const cast = new T.MeshStandardMaterial({ color: "#c9ccd2", metalness: 1, roughness: 0.32 });
  const wire = new T.MeshStandardMaterial({ color: "#eef0f4", metalness: 1, roughness: 0.14 });
  const head = (g, m) => {
    const c = new T.Mesh(new T.CylinderGeometry(0.0085, 0.0085, 0.05, 28), m); c.position.y = -0.02; g.add(c);
  };
  const hook = new T.Group(); head(hook, cast);
  const plate = new T.Mesh(new T.CylinderGeometry(0.031, 0.034, 0.004, 48), cast); plate.position.y = -0.05; hook.add(plate);
  hook.add(new T.Mesh(tube([[0, -0.045, 0], [0.006, -0.07, 0], [0.034, -0.095, 0.006], [0.043, -0.128, 0.01], [0.026, -0.16, 0.006], [-0.008, -0.178, 0], [-0.036, -0.168, -0.006], [-0.044, -0.148, -0.008]], 0.0072, 90), cast));

  const beater = new T.Group(); head(beater, cast);
  const flat = new T.Group(); flat.scale.z = 0.62; beater.add(flat);
  flat.add(new T.Mesh(tube([[0, -0.045, 0], [0.034, -0.062, 0], [0.053, -0.1, 0], [0.05, -0.145, 0], [0.026, -0.178, 0], [0, -0.184, 0], [-0.026, -0.178, 0], [-0.05, -0.145, 0], [-0.053, -0.1, 0], [-0.034, -0.062, 0]], 0.0058, 120, true), cast));
  for (const [a, b] of [[[0, -0.045, 0], [0, -0.184, 0]], [[0, -0.105, 0], [0.047, -0.075, 0]], [[0, -0.15, 0], [0.053, -0.112, 0]], [[0, -0.128, 0], [-0.052, -0.092, 0]]])
    flat.add(new T.Mesh(tube([a, b.map((v, i) => (v + a[i]) / 2), b], 0.0048, 12), cast));

  const whisk = new T.Group(); head(whisk, cast);
  const cup = new T.Mesh(new T.CylinderGeometry(0.0125, 0.0165, 0.024, 32), cast); cup.position.y = -0.052; whisk.add(cup);
  for (let i = 0; i < 6; i++) {
    const w = 0.052 - (i % 2) * 0.004, d = -0.184 + (i % 3) * 0.003;
    const m = new T.Mesh(tube([[0.011, -0.06, 0], [0.03, -0.088, 0], [w, -0.128, 0], [w * 0.8, d + 0.018, 0], [0, d, 0], [-w * 0.8, d + 0.018, 0], [-w, -0.128, 0], [-0.03, -0.088, 0], [-0.011, -0.06, 0]], 0.00125, 72), wire);
    m.rotation.y = i * Math.PI / 6; whisk.add(m);
  }
  return { hook, beater, whisk };
}

// Содержимое чаши: у крюка — ком теста, у лопатки — густая масса, у венчика — пена
function makeMix() {
  const g = new T.SphereGeometry(1, 72, 48), base = g.attributes.position.clone();
  const m = new T.Mesh(g, new T.MeshPhysicalMaterial({ color: "#ead7b2", roughness: 0.62, sheen: 0.5, sheenColor: new T.Color("#fff1d6") }));
  m.position.set(AXIS.x, 0, 0);
  const look = { hook: { c: "#e6d0a4", r: 0.074, h: 0.036, y: 0.102, k: 0.16, rough: 0.66 }, beater: { c: "#d9b98a", r: 0.103, h: 0.03, y: 0.1, k: 0.05, rough: 0.42 }, whisk: { c: "#fbf6ea", r: 0.106, h: 0.032, y: 0.104, k: 0.09, rough: 0.5 } };
  const cur = { r: 0.074, h: 0.036, y: 0.102, k: 0.16 };
  return { mesh: m, look, step(kind, dt, spin, orbit) {
    const L = look[kind], p = g.attributes.position;
    for (const q of ["r", "h", "y", "k"]) cur[q] = damp(cur[q], L[q], 4, dt);
    m.material.color.lerp(new T.Color(L.c), 1 - Math.exp(-4 * dt)); m.material.roughness = damp(m.material.roughness, L.rough, 4, dt);
    m.position.y = cur.y;
    for (let i = 0; i < p.count; i++) {
      const x = base.getX(i), y = base.getY(i), z = base.getZ(i), a = Math.atan2(z, x), rr = Math.hypot(x, z);
      const swirl = Math.sin(a * 3 + rr * 7 - spin * 0.5) * 0.6 + Math.sin(a * 5 - rr * 4 + spin * 0.33) * 0.4;
      // след насадки: масса отступает там, где она проходит
      const ax = Math.cos(orbit) * 0.32, az = -Math.sin(orbit) * 0.32, d = Math.hypot(x - ax, z - az), up = T.MathUtils.smoothstep(y, 0, 0.4), dent = Math.exp(-d * d * 14) * 0.55;
      const k = 1 + swirl * cur.k * (0.35 + 0.65 * rr);
      p.setXYZ(i, x * cur.r * k, (y + up * (swirl * cur.k * 1.6 - dent)) * cur.h, z * cur.r * k);
    }
    p.needsUpdate = true; g.computeVertexNormals();
    const N = g.attributes.normal; // сшить шов сферы
    for (let j = 0; j <= 48; j++) { const a = j * 73, b = a + 72, v = [N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)], l = Math.hypot(...v) || 1; N.setXYZ(a, v[0] / l, v[1] / l, v[2] / l); N.setXYZ(b, v[0] / l, v[1] / l, v[2] / l); }
  } };
}

function makeDisplay() {
  const c = document.createElement("canvas"); c.width = 320; c.height = 150; const x = c.getContext("2d");
  const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace;
  const SEG = { 0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg" };
  const L = { a: [0, 0, 1, 0], b: [1, 0, 1, 1], c: [1, 1, 1, 2], d: [0, 2, 1, 2], e: [0, 1, 0, 2], f: [0, 0, 0, 1], g: [0, 1, 1, 1] };
  let last = "";
  return { tex, set(sec) {
    const s = String(Math.floor(sec / 60)).padStart(2, "0") + String(Math.floor(sec % 60)).padStart(2, "0"); if (s === last) return false; last = s;
    x.fillStyle = "#02030a"; x.fillRect(0, 0, 320, 150); x.save(); x.transform(1, 0, -0.1, 1, 22, 0);
    x.lineCap = "round"; x.lineWidth = 9; x.strokeStyle = "#7fa0ff"; x.shadowColor = "#2f55ff"; x.shadowBlur = 16;
    [...s].forEach((ch, i) => { const ox = 14 + i * 66 + (i > 1 ? 24 : 0) + 4; for (const q of SEG[ch]) { const [a, b, d, e] = L[q]; x.beginPath(); x.moveTo(ox + a * 38 + (d - a) * 6, 30 + b * 45 + (e - b) * 6); x.lineTo(ox + d * 38 - (d - a) * 6, 30 + e * 45 - (e - b) * 6); x.stroke(); } });
    x.fillStyle = "#7fa0ff"; for (const y of [56, 94]) { x.beginPath(); x.arc(148, y, 6, 0, 7); x.fill(); } x.restore(); tex.needsUpdate = true; return true;
  } };
}

const tex8 = (t) => { t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; };

export async function mount(host, { onReady } = {}) {
  const r = new T.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  r.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.1; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.localClippingEnabled = true;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(27, 1, 0.05, 10); scene.environment = studio(r); scene.background = new T.Color("#1d1512"); const turnWall = makeSet(scene);
  const key = new T.SpotLight("#fff1e0", 6.4, 0, 0.62, 0.85, 2); key.position.set(-0.75, 1.7, 1.15); key.target.position.set(0, 0.12, 0); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); key.shadow.camera.near = 0.8; key.shadow.camera.far = 3.6; key.shadow.radius = 7; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.004; scene.add(key, key.target);
  const wash = new T.SpotLight("#ffdcba", 3.4, 0, 0.7, 1, 2); scene.add(wash, wash.target);   // warm pool on the wall
  const rimL = new T.DirectionalLight("#ffc88e", 1.5); rimL.position.set(-1.4, 0.7, -1.1); scene.add(rimL);
  const rimR = new T.DirectionalLight("#ffd3a2", 0.9); rimR.position.set(1.3, 0.9, -1.2); scene.add(rimR);

  const { scene: model } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync("/3d/sm23.glb?v=1");
  scene.add(model); const n = {}; model.traverse(o => { if (o.name) n[o.name] = o; });
  const mats = {}; model.traverse(o => { if (o.isMesh) mats[o.material.name] = o.material; });
  mats.graphite.color.set("#3b3a39"); mats.graphite.metalness = 0.1; mats.graphite.roughness = 0.56; mats.graphite.envMapIntensity = 0.75;
  for (const k of ["logo", "icons", "lock"]) if (mats[k] && mats[k].map) { mats[k].map.anisotropy = r.capabilities.getMaxAnisotropy(); mats[k].map.needsUpdate = true; }
  // прозрачность без transmission: быстро и на недорогих телефонах
  const glass = o => new T.MeshPhysicalMaterial({ color: "#efe6da", metalness: 0, roughness: 0.05, transparent: true, opacity: o, depthWrite: false, side: T.DoubleSide, envMapIntensity: 1.6 });
  if (n.lid) n.lid.material = glass(0.13); if (n.chute) n.chute.material = glass(0.16);
  const lids = [n.lid, n.chute].filter(Boolean).map((o) => { o.userData.y = o.position.y; return [o, o.material.opacity]; });
  const steel = [], clear = [];
  for (const k of ["bowl", "bowl_dome"]) if (n[k]) {
    const s = n[k].material = n[k].material.clone(); s.transparent = true; s.roughness = 0.13; steel.push(s);
    const g = new T.Mesh(n[k].geometry, glass(0)); n[k].getWorldPosition(g.position); n[k].getWorldQuaternion(g.quaternion); n[k].getWorldScale(g.scale); g.renderOrder = 3; scene.add(g); clear.push([g, n[k], s]);
  }
  for (const k of ["shaft", "shaft_pin"]) if (n[k]) n[k].visible = false;

  // the head tilts: the one-piece body is drawn twice and clipped along its tilt seam
  const hinge = new T.Group(); hinge.position.copy(HINGE); scene.add(hinge);
  const lowP = new T.Plane(new T.Vector3(0, -1, 0), SEAM), upP = new T.Plane(), upL = new T.Plane(new T.Vector3(0, 1, 0), 0);
  model.updateMatrixWorld(true);
  const bodies = []; n.body.traverse((o) => o.isMesh && bodies.push(o));
  for (const o of bodies) {
    const up = new T.Mesh(o.geometry, o.material.clone()); up.name = "body_up"; o.getWorldPosition(up.position); o.getWorldQuaternion(up.quaternion); o.getWorldScale(up.scale); scene.add(up);
    up.material.clippingPlanes = [upP]; o.material = o.material.clone(); o.material.clippingPlanes = [lowP]; up.castShadow = true; hinge.attach(up);
  }
  const cap = new T.Shape(), cx0 = 0.037, cx1 = 0.191, cz = 0.0885, cr = 0.02;
  cap.moveTo(cx0 + cr, -cz); cap.lineTo(cx1 - cr, -cz); cap.quadraticCurveTo(cx1, -cz, cx1, -cz + cr); cap.lineTo(cx1, cz - cr); cap.quadraticCurveTo(cx1, cz, cx1 - cr, cz); cap.lineTo(cx0 + cr, cz); cap.quadraticCurveTo(cx0, cz, cx0, cz - cr); cap.lineTo(cx0, -cz + cr); cap.quadraticCurveTo(cx0, -cz, cx0 + cr, -cz);
  const capM = new T.MeshStandardMaterial({ color: "#141211", roughness: 0.7, side: T.DoubleSide }), caps = [0, 1].map((i) => { const m = new T.Mesh(new T.ShapeGeometry(cap), capM); m.rotation.x = -Math.PI / 2; m.position.y = SEAM + (i ? 0.0004 : -0.0004); m.visible = false; scene.add(m); return m; });
  hinge.attach(caps[1]);
  for (const k of Object.keys(n)) if (/^(seam_cap|seam_rear|seam_port|hub|shaft|port|display|logo|icons)/.test(k) && n[k].isMesh) hinge.attach(n[k]);

  const orbit = new T.Group(), arm = new T.Group(), tools = attachments(); orbit.position.copy(AXIS); arm.position.x = ORBIT; orbit.add(arm); hinge.attach(orbit);
  for (const k in tools) { arm.add(tools[k]); tools[k].visible = false; }
  const mix = makeMix(); scene.add(mix.mesh);
  const disp = makeDisplay();
  if (n.display) { const b = new T.Box3().setFromObject(n.display), s = b.getSize(new T.Vector3()), c = b.getCenter(new T.Vector3());
    const pl = new T.Mesh(new T.PlaneGeometry(s.x * 0.93, s.x * 0.93 * 150 / 320), new T.MeshBasicMaterial({ map: disp.tex, toneMapped: false })); pl.position.set(c.x, c.y + s.y * 0.14, b.max.z + 0.0006); pl.name = "timer"; hinge.attach(pl); }
  const lever = new T.Group(); lever.position.set(0.1045, 0.174, 0.095); scene.add(lever); if (n.lever_arm) lever.attach(n.lever_arm);
  const knob = new T.Group(); knob.position.copy(DIAL); scene.add(knob); for (const k of ["dial_knurl", "dial_cap", "dial_face"]) if (n[k]) knob.attach(n[k]);
  // crisp scale P 0 1-6, angles taken from the photo of the real dial
  { const c = document.createElement("canvas"); c.width = c.height = 768; const x = c.getContext("2d"), g = x.createConicGradient(0.4, 384, 384);
    [[0, "#d9d2c8"], [0.12, "#a79d92"], [0.25, "#efe9e0"], [0.42, "#b1a79b"], [0.55, "#e6dfd5"], [0.72, "#a0968b"], [0.86, "#f3eee6"], [1, "#d9d2c8"]].forEach(([o, q]) => g.addColorStop(o, q)); x.fillStyle = g; x.fillRect(0, 0, 768, 768);
    x.strokeStyle = x.fillStyle = "#1a1512"; x.lineWidth = 4; x.textAlign = "center"; x.textBaseline = "middle"; x.font = "600 46px Montserrat, Arial, sans-serif";
    const at = (d, r = 343) => { const a = (d - 90) * Math.PI / 180; return [384 + Math.cos(a) * r, 384 + Math.sin(a) * r]; };
    x.beginPath(); x.arc(384, 384, 343, (42 - 90) * Math.PI / 180, (214 - 90) * Math.PI / 180); x.stroke();
    [["P", -33], ["0", 0], ...[1, 2, 3, 4, 5, 6].map((k) => [String(k), k * 36.6])].forEach(([t, d]) => { const [px, py] = at(d); x.save(); x.fillStyle = "#e9e2d8"; x.beginPath(); x.arc(px, py, 32, 0, 7); x.fill(); x.stroke(); x.restore(); x.fillText(t, px, py + 3); });
    const tx = new T.CanvasTexture(c); tex8(tx); const ring = new T.Mesh(new T.RingGeometry(0.026, 0.0382, 96), new T.MeshStandardMaterial({ map: tx, metalness: 0.35, roughness: 0.32, envMapIntensity: 0.7 }));
    const u = ring.geometry.attributes.uv, q = ring.geometry.attributes.position; for (let i = 0; i < u.count; i++) u.setXY(i, 0.5 + q.getX(i) / 0.0764, 0.5 + q.getY(i) / 0.0764);
    ring.position.set(DIAL.x, DIAL.y, 0.1012); scene.add(ring); }
  const halo = new T.Mesh(new T.RingGeometry(0.0384, 0.0432, 96), new T.MeshBasicMaterial({ color: "#4a74ff", transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, toneMapped: false })); halo.position.set(DIAL.x, DIAL.y, 0.1006); scene.add(halo);

  const sc = document.createElement("canvas"); sc.width = sc.height = 128; const sx = sc.getContext("2d"), gr = sx.createRadialGradient(64, 64, 8, 64, 64, 64); gr.addColorStop(0, "rgba(18,8,3,.8)"); gr.addColorStop(0.55, "rgba(18,8,3,.42)"); gr.addColorStop(1, "rgba(18,8,3,0)"); sx.fillStyle = gr; sx.fillRect(0, 0, 128, 128);
  const floor = new T.Mesh(new T.PlaneGeometry(0.62, 0.36), new T.MeshBasicMaterial({ map: new T.CanvasTexture(sc), transparent: true, depthWrite: false })); floor.rotation.x = -Math.PI / 2; floor.position.y = 0.0002; scene.add(floor);
  model.traverse((o) => { if (o.isMesh && !/lid|chute|cover|logo|icons|lock/.test(o.name)) o.castShadow = true; if (o.isMesh && /base|seat|body/.test(o.name)) o.receiveShadow = true; });

  const st = { tool: "hook", speed: 0, open: 1, time: 600, head: 0, lid: 1, load: 1, hang: 1, view: "full", ext: false, x: 0, y: 0, z: 0, d: 1.16, az: -0.32, el: 0.17 };
  const aim = (v) => { const [p, d, az, el] = VIEWS[v] || VIEWS.full; Object.assign(st, { x: p[0], y: p[1], z: p[2], d, az, el }); }; aim("full");
  const EASE = { open: 5, head: 3.2, lid: 5, load: 4, hang: 4, x: 4, y: 4, z: 4, d: 4, az: 5, el: 5 };
  const now = { rpm: 0, dial: 0, swap: 1, shown: "hook" }; for (const k in EASE) now[k] = st[k]; now.az = -0.8; now.d = 1.32;
  let spin = 0, orb = 0, raf = 0, prev = 0, visible = true, drag = null, still = 0, onTime = null, simple = matchMedia("(prefers-reduced-motion: reduce)").matches;
  tools.hook.visible = true; const m3 = new T.Matrix4();

  function frame(t) {
    raf = 0; const dt = Math.min(0.05, prev ? (t - prev) / 1000 : 0.016); prev = t;
    now.rpm = damp(now.rpm, st.speed ? (1.1 + st.speed * 1.45) * (simple ? 0.35 : 1) : 0, 3, dt);
    for (const k in EASE) now[k] = damp(now[k], st[k], EASE[k], dt);
    now.dial = damp(now.dial, -st.speed * STEP, 9, dt); knob.rotation.z = now.dial;
    orb += now.rpm * dt * 1.25; spin += now.rpm * dt * 3.4;
    orbit.rotation.y = orb; arm.rotation.y = -spin;
    // head
    lever.rotation.z = -0.6 * Math.min(1, now.head * 2); hinge.rotation.z = TILT * now.head; hinge.updateMatrixWorld(true);
    upP.copy(upL).applyMatrix4(m3.copy(hinge.matrixWorld)); caps.forEach((c) => (c.visible = now.head > 0.004));
    // attachment swap: the old one drops away, the new one rises onto the shaft
    if (now.shown !== st.tool) { now.swap = Math.max(0, now.swap - dt * 5); if (!now.swap) { tools[now.shown].visible = false; now.shown = st.tool; tools[now.shown].visible = true; } } else now.swap = Math.min(1, now.swap + dt * 4);
    const e = now.swap * now.swap * (3 - 2 * now.swap) * now.hang; arm.scale.setScalar(0.6 + 0.4 * e); arm.position.y = (1 - e) * -0.05; arm.visible = now.hang > 0.04;
    if (now.load > 0.02) mix.step(now.shown, dt, spin, orb);
    mix.mesh.visible = now.open > 0.03 && now.load > 0.02; mix.mesh.scale.setScalar(Math.max(0.01, now.load));
    for (const [g, o, s] of clear) { s.opacity = 1 - now.open; o.visible = s.opacity > 0.02; s.depthWrite = s.opacity > 0.95; g.material.opacity = 0.17 * now.open; g.visible = now.open > 0.02; }
    for (const [o, base] of lids) { o.material.opacity = base * now.lid; o.visible = now.lid > 0.02; o.position.y = o.userData.y + (1 - now.lid) * 0.06; }
    halo.material.opacity = damp(halo.material.opacity, st.speed ? 0.38 : 0, 5, dt);
    if (!st.ext && st.speed && st.time > 0) { st.time = Math.max(0, st.time - dt); if (!st.time) { st.speed = 0; onTime && onTime(); } }
    disp.set(st.time);
    const fit = Math.max(1, 1.12 / cam.aspect), d = now.d * fit, cy = Math.max(now.y + Math.sin(now.el) * d, 0.02);
    cam.position.set(now.x + Math.sin(now.az) * Math.cos(now.el) * d, cy, now.z + Math.cos(now.az) * Math.cos(now.el) * d); cam.lookAt(now.x, now.y, now.z);
    turnWall(now.az); wash.position.set(-Math.sin(now.az) * 0.5 - 0.5 * Math.cos(now.az), 1.5, -Math.cos(now.az) * 0.5); wash.target.position.set(-Math.sin(now.az) * 1.5, 0.5, -Math.cos(now.az) * 1.5);
    r.render(scene, cam);
    const moving = st.speed || now.rpm > 0.01 || drag || now.swap < 1 || Object.keys(EASE).some((k) => Math.abs(now[k] - st[k]) > 0.001) || Math.abs(now.dial + st.speed * STEP) > 0.002;
    still = moving ? 0 : still + 1; if (still < 20) go(); else prev = 0;
  }
  const go = () => { if (!raf && visible) raf = requestAnimationFrame(frame); };
  const kick = () => { still = 0; go(); };
  new ResizeObserver(() => { const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return; r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); kick(); }).observe(host);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting && !document.hidden; if (visible) kick(); else { cancelAnimationFrame(raf); raf = 0; prev = 0; } }).observe(host);
  document.addEventListener("visibilitychange", () => { visible = !document.hidden; prev = 0; if (visible) kick(); });
  const el = r.domElement; el.style.cssText = "width:100%;height:100%;display:block;touch-action:pan-y;cursor:grab"; host.append(el);
  el.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, az: st.az, el: st.el }; el.setPointerCapture(e.pointerId); el.style.cursor = "grabbing"; kick(); });
  el.addEventListener("pointermove", e => { if (!drag) return; st.az = drag.az - (e.clientX - drag.x) * 0.0095; if (e.pointerType === "mouse") st.el = Math.min(0.75, Math.max(0.02, drag.el + (e.clientY - drag.y) * 0.006)); kick(); });
  for (const v of ["pointerup", "pointercancel"]) el.addEventListener(v, () => { drag = null; el.style.cursor = "grab"; kick(); });
  await r.compileAsync(scene, cam); kick(); onReady && onReady();
  return {
    // tool, speed 0-6, time (s), open (clear bowl), head (0 closed, 1 raised), lid, load (food), hang (attachment on the shaft), view (see VIEWS), ext (timer is driven from outside)
    set(o) {
      const ran = !!st.speed; Object.assign(st, o); if (!st.ext && "speed" in o && st.speed && !st.time) st.time = 600;
      if (o.view) aim(o.view); else if ("speed" in o && ran !== !!st.speed) { const { az, el } = st; aim(st.speed ? "run" : "full"); if (ran) Object.assign(st, { az, el }); }
      kick();
    },
    turn(d) { st.az += d; kick(); }, get state() { return { ...st }; }, onTime(f) { onTime = f; },
    dispose() { visible = false; cancelAnimationFrame(raf); r.dispose(); r.forceContextLoss(); el.remove(); },
  };
}
