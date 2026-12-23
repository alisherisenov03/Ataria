// Interactive ATARIA AT-SM23 for the guide: the real model on a stone podium by a fluted wall.
// Clear bowl, attachments, planetary motion, speed dial, timer, tilting head, camera close-ups.
// Build: sh guide/tools/3d/viewer/build.sh  ->  guide/3d/viewer.js. API at the bottom: mount(host).
import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const AXIS = new T.Vector3(-0.107, 0.284, 0);     // bowl axis, height of the attachment sockets
const DIAL = new T.Vector3(0.13, 0.106, 0);       // centre of the speed dial
const PORT = 0.362;                               // height of the side port axis
const ORBIT = 0.024;                              // planetary offset of the attachment
const BOWL = ["hook", "beater", "whisk"];
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

const ANG = [3, 40, 75, 111, 147, 182, 218].map((d) => d * Math.PI / 180); // dial scale 0-6 as printed on the machine
const SEAM = 0.2, HINGE = new T.Vector3(0.19, SEAM, 0), TILT = -44 * Math.PI / 180; // tilt line of the head
// camera targets: point, distance, azimuth, elevation
const VIEWS = {
  full: [[-0.016, 0.2, 0], 1.2, -0.42, 0.2], run: [[-0.03, 0.196, 0], 1.08, -0.42, 0.25], up: [[0.01, 0.285, 0], 1.55, -0.36, 0.14],
  side: [[-0.1, 0.215, 0], 1.5, -0.5, 0.17], tall: [[-0.085, 0.285, 0], 1.62, -0.5, 0.17], top: [[0.0, 0.305, 0], 1.75, -0.36, 0.16],
  dial: [[0.124, 0.108, 0.09], 0.42, 0.12, 0.1], lever: [[0.12, 0.172, 0.09], 0.42, 0.16, 0.1], display: [[0.134, 0.3, 0.09], 0.38, 0.1, 0.06],
  lid: [[-0.12, 0.27, 0], 0.7, -0.5, 0.42], port: [[-0.17, 0.34, 0], 0.62, -1.12, 0.2],
};
const viewOf = (tool, on) => (BOWL.includes(tool) ? (on ? "run" : "full") : tool === "blender" ? "top" : tool === "grinder" || tool === "slicer" ? "tall" : "side");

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
  box("#ece5dd", 1.5, 9, 5, [0, 1, 8]);        // broad soft front, keeps the steel from going black
  box("#ffe6c4", 2.2, 0.5, 5, [1.6, 1.5, 7]);
  box("#c9bbad", 1.7, 9, 3, [0, -3.2, 6]);    // podium bounce in the lower half of the bowl
  box("#a08873", 1.15, 14, 14, [0, -5, 0]);
  const p = new T.PMREMGenerator(renderer), t = p.fromScene(s, 0.02).texture; p.dispose(); return t;
}

const THEMES = {
  taupe: { wall: "#54463c", floor: "#4d423a", stone: "#79685c", back: "#1d1512", wash: "#ffdcba" },
  navy: { wall: "#22304f", floor: "#18223c", stone: "#3d4a68", back: "#0a1122", wash: "#ffd9a6" },   // sales site
};
// Set: fluted wall, floor and round stone podium, as on the studio photo
function makeSet(scene, C) {
  const PITCH = Math.PI * 2 / 150, R = 1.5, seg = 12, n = 90, H = 2.2, pos = [], idx = [];
  for (let i = 0; i <= n * seg; i++) {
    const a = (i / seg - n / 2) * PITCH, u = (i % seg) / seg, rib = Math.sqrt(Math.max(0, 1 - (2 * u - 1) ** 2)), r = R - rib * 0.026;
    for (const y of [-0.05, H]) pos.push(Math.sin(a) * r, y, -Math.cos(a) * r);
    if (i) { const k = i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
  }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  const wall = new T.Mesh(g, new T.MeshStandardMaterial({ color: C.wall, roughness: 0.88, envMapIntensity: 0.12, side: T.DoubleSide })); scene.add(wall);
  const floor = new T.Mesh(new T.CircleGeometry(3, 64), new T.MeshStandardMaterial({ color: C.floor, roughness: 0.96, envMapIntensity: 0.12 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.052; floor.receiveShadow = true; scene.add(floor);
  // speckled stone
  const c = document.createElement("canvas"); c.width = c.height = 256; const x = c.getContext("2d"); x.fillStyle = C.stone; x.fillRect(0, 0, 256, 256);
  let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 2600; i++) { x.fillStyle = rnd() > 0.5 ? "rgba(255,235,215,.10)" : "rgba(40,22,12,.12)"; const q = rnd() * 2.2; x.fillRect(rnd() * 256, rnd() * 256, q, q); }
  const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.wrapS = tex.wrapT = T.RepeatWrapping; tex.repeat.set(3, 3);
  const prof = [[0, 0], [0.352, 0], [0.358, -0.002], [0.36, -0.008], [0.36, -0.052]].map((p) => new T.Vector2(...p)).reverse();
  const pod = new T.Mesh(new T.LatheGeometry(prof, 120), new T.MeshStandardMaterial({ map: tex, roughness: 0.92, envMapIntensity: 0.16 })); pod.position.y = -0.0012; pod.receiveShadow = true; scene.add(pod);
  // the wall stays behind the machine: it turns with the camera in whole ribs, so the ribs look fixed
  return (az) => { wall.rotation.y = -Math.round(-az / PITCH) * PITCH; };
}

// Kitchen: a real room around the machine (Poly Haven "studio_country_hall" and "oak_veneer_01", CC0), an oak table and a few baking things.
// kitchen-back.jpg is the room as a camera sees it out of focus; kitchen-light.jpg holds its light, (v / 40)^(1/4). Both come from tools/3d/kitchen/bake.py
const ROOM = 0.545, LENS = 2.1;                   // part of the panorama behind the machine at the usual angle (kitchen shelf and window); how much more of the room is seen than through the main lens
async function makeKitchen(scene, r) {
  const tl = new T.TextureLoader(), [back, light, oak, oakR] = await Promise.all(["kitchen-back", "kitchen-light", "oak", "oak-rough"].map((n) => tl.loadAsync(`/3d/${n}.jpg?v=1`)));
  // light and reflections
  const W = light.image.width, H = light.image.height, c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(light.image, 0, 0);
  const px = x.getImageData(0, 0, W, H).data, f = new Uint16Array(W * H * 4), lut = Float32Array.from({ length: 256 }, (_, i) => (i / 255) ** 4 * 40), one = T.DataUtils.toHalfFloat(1), ss = T.MathUtils.smoothstep;
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const k = (j * W + i) * 4, o = ((H - 1 - j) * W + i) * 4, u = i / W, v = j / H;
    // two more windows on the photographer's side, so the steel and the front are lit
    const a = ss(u, 0.115, 0.125) * ss(-u, -0.205, -0.195) * ss(v, 0.27, 0.285) * ss(-v, -0.5, -0.485) * (Math.abs(u - 0.16) < 0.0035 || Math.abs(v - 0.385) < 0.006 ? 0.15 : 1), b = ss(u, 0.93, 0.945) * ss(-u, -0.985, -0.97) * ss(v, 0.3, 0.32) * ss(-v, -0.48, -0.46);
    for (let q = 0; q < 3; q++) f[o + q] = T.DataUtils.toHalfFloat(lut[px[k + q]] + a * [7.4, 7.2, 6.8][q] + b * [3.4, 3.1, 2.7][q]);
    f[o + 3] = one;
  }
  const d = new T.DataTexture(f, W, H, T.RGBAFormat, T.HalfFloatType); d.mapping = T.EquirectangularReflectionMapping; d.magFilter = d.minFilter = T.LinearFilter; d.needsUpdate = true;
  const p = new T.PMREMGenerator(r); scene.environment = p.fromEquirectangular(d).texture; p.dispose(); d.dispose();
  scene.environmentIntensity = 0.62; scene.environmentRotation.y = (ROOM - 0.317) * Math.PI * 2;
  back.colorSpace = T.SRGBColorSpace; back.wrapS = T.RepeatWrapping; back.generateMipmaps = false; back.minFilter = T.LinearFilter; back.anisotropy = 1;
  const view = { map: { value: back }, uYaw: { value: 0 }, uPitch: { value: 0 }, uTan: { value: new T.Vector2() } };
  const room = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ uniforms: view, depthTest: false, depthWrite: false, toneMapped: false,
    vertexShader: "varying vec2 vP; void main() { vP = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }",
    fragmentShader: `uniform sampler2D map; uniform float uYaw, uPitch; uniform vec2 uTan; varying vec2 vP;
      void main() { vec2 q = vec2(vP.x * uTan.x, vP.y * uTan.y + uPitch) * ${LENS.toFixed(1)}; float a = atan(q.x), e = atan(q.y * cos(a));
        vec3 c = texture2D(map, vec2(uYaw + a / 6.2831853, clamp((e / 3.1415927 + 0.3) / 0.6, 0.002, 0.998))).rgb;
        float l = dot(c, vec3(0.3, 0.6, 0.1)); c = pow(c, vec3(1.32)) * mix(vec3(0.40, 0.31, 0.235), vec3(0.98, 0.83, 0.64), smoothstep(0.45, 1.0, l)); // evening: lamps and windows glow, the rest is quiet
        gl_FragColor = vec4(c * (1.0 - 0.3 * smoothstep(0.5, 1.5, length(vP))), 1.0);
        #include <colorspace_fragment>
      }` }));
  room.frustumCulled = false; room.renderOrder = -10; scene.add(room);
  // oak table
  oak.colorSpace = T.SRGBColorSpace; for (const t of [oak, oakR]) { t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; }
  const slab = (w, h, t, rad, tile, turn, mat) => { // rounded board, wood grain laid flat on it
    const s = new T.Shape(), a = w / 2, b = h / 2; s.moveTo(-a + rad, -b); s.lineTo(a - rad, -b); s.absarc(a - rad, -b + rad, rad, -Math.PI / 2, 0); s.lineTo(a, b - rad); s.absarc(a - rad, b - rad, rad, 0, Math.PI / 2); s.lineTo(-a + rad, b); s.absarc(-a + rad, b - rad, rad, Math.PI / 2, Math.PI); s.lineTo(-a, -b + rad); s.absarc(-a + rad, -b + rad, rad, Math.PI, Math.PI * 1.5);
    const e = Math.min(0.004, t / 3), g = new T.ExtrudeGeometry(s, { depth: t - e * 2, bevelThickness: e, bevelSize: e, bevelOffset: -e, bevelSegments: 3, curveSegments: 10 }); g.rotateX(-Math.PI / 2); g.translate(0, -t + e, 0);
    const q = g.attributes.position, uv = g.attributes.uv, n = g.attributes.normal; for (let i = 0; i < q.count; i++) { const X = q.getX(i), Y = q.getY(i), Z = q.getZ(i), up = Math.abs(n.getY(i)) > 0.5, U = (up ? Z : Z + Y) / tile, V = (Math.abs(n.getX(i)) > 0.7 ? Y : X) / tile; uv.setXY(i, turn ? V : U, turn ? U : V); }
    const m = new T.Mesh(g, mat); m.castShadow = m.receiveShadow = true; return m;
  };
  const wood = (color, k = 1) => new T.MeshStandardMaterial({ map: oak, roughnessMap: oakR, bumpMap: oakR, bumpScale: 0.06, color, roughness: k, envMapIntensity: 0.5 });
  const table = slab(1.9, 1.06, 0.045, 0.05, 0.5, false, wood("#78624f", 1.0)); table.position.set(0, -0.0012, -0.06); scene.add(table);
  // things on the table
  const put = (o, px, py, pz, ry = 0) => { o.position.set(px, py, pz); o.rotation.y = ry; o.traverse((m) => { if (m.isMesh) m.castShadow = m.receiveShadow = true; }); scene.add(o); return o; };
  const lathe = (pts, m, n = 72) => new T.Mesh(new T.LatheGeometry(new T.SplineCurve(pts.map((q) => new T.Vector2(...q))).getPoints(60), n), m);
  const clay = new T.MeshPhysicalMaterial({ color: "#efe7db", roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.25, side: T.DoubleSide }), shell = ["#d9a983", "#e6c3a2", "#cf9a72", "#ecd2b8"].map((q) => new T.MeshPhysicalMaterial({ color: q, roughness: 0.55, sheen: 0.3, sheenColor: new T.Color("#ffe6d0") }));
  const eggG = new T.SphereGeometry(0.0215, 40, 28); { const q = eggG.attributes.position; for (let i = 0; i < q.count; i++) { const y = q.getY(i), k = 1 - 0.13 * (y / 0.0215); q.setXYZ(i, q.getX(i) * k, y * 1.3, q.getZ(i) * k); } eggG.computeVertexNormals(); }
  const egg = (i, rx, rz) => { const e = new T.Mesh(eggG, shell[i % 4]); e.rotation.set(rx, 0, rz); return e; };
  const bowl = new T.Group(); bowl.add(lathe([[0, 0.004], [0.03, 0.004], [0.034, 0], [0.04, 0.004], [0.066, 0.026], [0.084, 0.058], [0.0875, 0.071], [0.085, 0.0725], [0.081, 0.062], [0.062, 0.03], [0.036, 0.0125], [0, 0.011]], clay));
  [[-0.026, 0.046, 0.016, 0, 1.4, 0.3], [0.03, 0.047, 0.01, 1, 0.4, 1.5], [0.0, 0.049, -0.033, 2, 1.2, 1.1], [0.002, 0.075, 0.004, 3, 1.5, -0.5]].forEach(([a, b, q, i, rx, rz]) => { const e = egg(i, rx, rz); e.position.set(a, b, q); bowl.add(e); });
  put(bowl, 0.43, 0, -0.2);
  put(egg(1, 1.5, 0.4), 0.36, 0.0195, -0.02, 0.6); put(egg(2, 1.5, -0.7), 0.415, 0.0195, 0.025, -0.5);
  const board = put(slab(0.34, 0.2, 0.018, 0.022, 0.3, true, wood("#b08c68", 0.9)), -0.5, 0.0178, -0.2, 0.35);
  const pin = new T.Group(), pinM = wood("#f3dcc0", 0.85); { const g = new T.LatheGeometry([[0, -0.2], [0.008, -0.199], [0.0115, -0.19], [0.0115, -0.165], [0.008, -0.142], [0.0085, -0.132], [0.0225, -0.128], [0.0245, -0.122], [0.0245, 0.122], [0.0225, 0.128], [0.0085, 0.132], [0.008, 0.142], [0.0115, 0.165], [0.0115, 0.19], [0.008, 0.199], [0, 0.2]].map((q) => new T.Vector2(...q)), 40); pin.add(new T.Mesh(g, pinM)); pin.rotation.z = Math.PI / 2; const h = new T.Group(); h.add(pin); put(h, -0.5, 0.0425, -0.19, 0.55); }
  // a dusting of flour
  let sd = 11; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647, gs = () => (rnd() + rnd() + rnd() - 1.5) / 1.5;
  const fc = document.createElement("canvas"); fc.width = fc.height = 512; const y = fc.getContext("2d");
  for (let i = 0; i < 26; i++) { const a = 256 + gs() * 150, b = 256 + gs() * 150, R = 30 + rnd() * 70, g = y.createRadialGradient(a, b, 0, a, b, R); g.addColorStop(0, "rgba(255,252,246,.17)"); g.addColorStop(1, "rgba(255,252,246,0)"); y.fillStyle = g; y.fillRect(0, 0, 512, 512); }
  for (let i = 0; i < 5200; i++) { y.fillStyle = `rgba(255,253,248,${0.25 + rnd() * 0.6})`; const q = 0.5 + rnd() * rnd() * 2.6; y.beginPath(); y.arc(256 + gs() * 250, 256 + gs() * 250, q, 0, 7); y.fill(); }
  const ft = new T.CanvasTexture(fc); ft.colorSpace = T.SRGBColorSpace; ft.anisotropy = 8;
  for (const [X, Z, w, Y, a, o] of [[-0.4, 0.02, 0.42, 0.0004, 0.4, 0.9], [-0.5, -0.2, 0.24, 0.0182, 1.4, 0.8]]) { const m = new T.Mesh(new T.PlaneGeometry(w, w * 0.72), new T.MeshStandardMaterial({ map: ft, transparent: true, opacity: o, roughness: 1, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 })); m.rotation.set(-Math.PI / 2, 0, a); m.position.set(X, Y, Z); m.receiveShadow = true; scene.add(m); }
  return (cam, az, el) => { const t = Math.tan(cam.fov * Math.PI / 360); view.uTan.value.set(t * cam.aspect, t); view.uYaw.value = ROOM - (az + 0.42) / (Math.PI * 2); view.uPitch.value = -Math.tan(el); };
}

// Bowl content: a ball of dough for the hook, a thick mass for the beater, foam for the whisk
function makeMix() {
  const g = new T.SphereGeometry(1, 72, 48), base = g.attributes.position.clone();
  const m = new T.Mesh(g, new T.MeshPhysicalMaterial({ color: "#ead7b2", roughness: 0.62, sheen: 0.5, sheenColor: new T.Color("#fff1d6") }));
  m.position.set(AXIS.x, 0, 0);
  const look = { hook: { c: "#f0d3ac", r: 0.074, h: 0.036, y: 0.102, k: 0.16, rough: 0.66 }, beater: { c: "#d9b98a", r: 0.103, h: 0.03, y: 0.1, k: 0.05, rough: 0.42 }, whisk: { c: "#fbf6ea", r: 0.106, h: 0.032, y: 0.104, k: 0.09, rough: 0.5 } };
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

// Timer as on the lit machine: white digits on a blue panel, TIME + - below
function makeDisplay() {
  const c = document.createElement("canvas"); c.width = 560; c.height = 404; const x = c.getContext("2d");
  const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 8;
  const SEG = { 0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg" };
  const L = { a: [0, 0, 1, 0], b: [1, 0, 1, 1], c: [1, 1, 1, 2], d: [0, 2, 1, 2], e: [0, 1, 0, 2], f: [0, 0, 0, 1], g: [0, 1, 1, 1] };
  let last = "";
  return { tex, set(sec) {
    const s = String(Math.floor(sec / 60)).padStart(2, "0") + String(Math.floor(sec % 60)).padStart(2, "0"); if (s === last) return false; last = s;
    x.fillStyle = "#020205"; x.fillRect(0, 0, 560, 404); x.fillStyle = "#2417d6"; x.beginPath(); x.roundRect(46, 34, 468, 190, 6); x.fill();
    x.save(); x.transform(1, 0, -0.1, 1, 14, 0); x.lineCap = "round"; x.lineWidth = 13; x.strokeStyle = x.fillStyle = "#eef6ff"; x.shadowColor = "#a9b8ff"; x.shadowBlur = 10;
    [...s].forEach((ch, i) => { const ox = 84 + i * 100 + (i > 1 ? 36 : 0); for (const q of SEG[ch]) { const [a, b, d, e] = L[q]; x.beginPath(); x.moveTo(ox + a * 58 + (d - a) * 9, 66 + b * 62 + (e - b) * 9); x.lineTo(ox + d * 58 - (d - a) * 9, 66 + e * 62 - (e - b) * 9); x.stroke(); } });
    for (const y of [104, 154]) { x.beginPath(); x.arc(281, y, 7.5, 0, 7); x.fill(); } x.restore();
    x.strokeStyle = x.fillStyle = "#c9d2ff"; x.lineWidth = 3.4; x.textAlign = "center"; x.textBaseline = "middle"; x.font = "600 25px Montserrat, Arial, sans-serif";
    [160, 280, 400].forEach((cx, i) => { x.beginPath(); x.arc(cx, 318, 41, 0, 7); x.stroke(); if (!i) x.fillText("TIME", cx, 320); else { x.fillRect(cx - 15, 316, 30, 4); if (i === 1) x.fillRect(cx - 2, 303, 4, 30); } });
    tex.needsUpdate = true; return true;
  } };
}

export async function mount(host, { onReady, theme = "kitchen" } = {}) {
  const r = new T.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  r.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.1; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.localClippingEnabled = true;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(27, 1, 0.05, 10); const home = theme === "kitchen", C = THEMES[theme] || THEMES.taupe; let turnWall;
  let room; if (home) room = await makeKitchen(scene, r); else { scene.environment = studio(r); scene.background = new T.Color(C.back); turnWall = makeSet(scene, C); }
  const key = new T.SpotLight("#fff1e0", 6.4, 0, 0.62, 0.85, 2); key.position.set(-0.75, 1.7, 1.15); key.target.position.set(0, 0.12, 0); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); key.shadow.camera.near = 0.8; key.shadow.camera.far = 3.6; key.shadow.radius = 7; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.004; scene.add(key, key.target);
  const wash = new T.SpotLight(C.wash, 3.4, 0, 0.7, 1, 2); scene.add(wash, wash.target);   // warm pool on the wall
  const rimL = new T.DirectionalLight("#ffc88e", 1.5); rimL.position.set(-1.4, 0.7, -1.1); scene.add(rimL);
  const rimR = new T.DirectionalLight("#ffd3a2", 0.9); rimR.position.set(1.3, 0.9, -1.2); scene.add(rimR);
  if (home) { r.toneMappingExposure = 1; key.color.set("#ffe2bf"); key.intensity = 10; key.shadow.radius = 5; key.shadow.mapSize.set(2048, 2048); key.position.set(1.05, 1.5, 0.95); key.angle = 0.75; wash.intensity = 0; rimL.color.set("#ffb978"); rimL.intensity = 1.5; rimR.color.set("#ffc890"); rimR.intensity = 1.5; rimR.position.set(0.6, 0.9, -1.4); }

  const { scene: model } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync("/3d/sm23-v2.glb?v=1");
  scene.add(model); model.updateMatrixWorld(true);
  // parts are named "group__material" in tools/3d/model4/export_web.py
  const parts = {}, all = []; model.traverse((o) => { if (o.isMesh) { const nm = (/__/.test(o.name) ? o : o.parent).name, [g, m] = nm.split("__"); o.userData = { g, m }; (parts[g] ||= []).push(o); all.push(o); } });
  const std = (color, metalness, roughness, x = {}) => new T.MeshStandardMaterial({ color, metalness, roughness, ...x });
  const glass = (o, tint = "#efe9e0", rough = 0.05) => new T.MeshPhysicalMaterial({ color: tint, metalness: 0, roughness: rough, transparent: true, opacity: o, depthWrite: false, side: T.DoubleSide, envMapIntensity: 1.7 });
  const graphite = (rest) => { // matte graphite with the real joints of the body drawn as thin dark lines
    const m = std(home ? "#53514f" : "#3d3c3b", 0.22, 0.5, { envMapIntensity: home ? 1.1 : 0.85 });
    m.onBeforeCompile = (q) => {
      q.uniforms.uRest = { value: rest };
      q.vertexShader = "uniform mat4 uRest; varying vec3 vRest;\n" + q.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n vRest = (uRest * vec4(position, 1.0)).xyz;");
      q.fragmentShader = "varying vec3 vRest;\n" + q.fragmentShader.replace("#include <color_fragment>", `#include <color_fragment>
        { float px = length(fwidth(vRest)) * 0.7;
          float a = (1.0 - smoothstep(0.00045, 0.00045 + px, abs(vRest.y - ${SEAM}))) * step(0.02, vRest.x);
          float b = 1.0 - smoothstep(0.0004, 0.0004 + px, abs(vRest.y - 0.4052));
          float c = (1.0 - smoothstep(0.0003, 0.0003 + px, abs(vRest.x - 0.012))) * step(0.4056, vRest.y);
          diffuseColor.rgb *= 1.0 - 0.82 * max(a, max(b, c)); }`);
    };
    return m;
  };
  const M = {
    chrome: std("#eeeeef", 1, 0.09), ringchrome: std("#dedcd8", 1, 0.26), cap: std("#d5d4d2", 1, 0.3), mk: std("#1c1a19", 0, 0.5), satin: std("#c4c4c6", 1, 0.36), glassblk: std("#050506", 0.1, 0.08),
    steel: std("#e4e3e1", 1, 0.11), steel_in: std("#d2d0cd", 1, 0.3, { side: T.DoubleSide }), wire: std("#e9e9ea", 1, 0.16), polish: std("#e6e6e8", 1, 0.17, { side: T.DoubleSide }), alu: std("#cfd0d3", 1, 0.34),
    dark: std("#171514", 0.1, 0.5), blk: std("#141312", 0.1, 0.42), capm: std("#121110", 0, 0.8, { side: T.DoubleSide }), groove: std("#0d0c0b", 0, 0.9), holes: std("#1d1b1a", 0.4, 0.5), clip: glass(0.55, "#dfe3ea", 0.3),
    acrylic: glass(home ? 0.36 : 0.2, home ? "#d5dde2" : "#eef1f4"), glassjar: glass(home ? 0.36 : 0.2, home ? "#d3dedd" : "#eef4f2"), dough: std(home ? "#ecd9ab" : "#e9cf93", 0, 0.72, { side: T.DoubleSide }), meat: std("#74362f", 0, 0.5), veg: std("#ef7a1c", 0, 0.5), smoothie: std("#9c3560", 0, 0.45, { side: T.DoubleSide }),
    m_glow: new T.MeshBasicMaterial({ color: "#20242c" }), clear: glass(0.19), clear_edge: glass(0.34),
  };
  Object.assign(M, { dark2: std("#141312", 0.1, 0.45), shaftm: std("#dcdcdd", 1, 0.2) });
  for (const k in M) M[k].side = T.DoubleSide; // some turned parts are open surfaces
  for (const o of all) {
    const { g, m } = o.userData;
    if (/^m_(logo|icons|lock|scale)$/.test(m)) { const t = o.material.map; t.anisotropy = r.capabilities.getMaxAnisotropy(); o.material = new T.MeshStandardMaterial({ map: t, color: m === "m_scale" ? "#0d0b0a" : "#dedbd6", transparent: true, roughness: 0.5, polygonOffset: true, polygonOffsetFactor: -2 }); o.renderOrder = 1; }
    else o.material = m === "graphite" ? graphite(o.matrixWorld.clone()) : M[m] || M.dark;
    const clearM = o.material.transparent; o.castShadow = !clearM; o.receiveShadow = m === "graphite"; if (clearM && !o.renderOrder) o.renderOrder = 4;
  }
  const near0 = (x) => (Array.isArray(x) ? x : []);
  // the head tilts: the one-piece body is drawn twice and clipped along its tilt seam
  const hinge = new T.Group(); hinge.position.copy(HINGE); scene.add(hinge); hinge.updateMatrixWorld(true);
  const lowP = new T.Plane(new T.Vector3(0, -1, 0), SEAM), upP = new T.Plane(), upL = new T.Plane(new T.Vector3(0, 1, 0), 0);
  for (const o of parts.body) {
    const up = new T.Mesh(o.geometry, graphite(o.matrixWorld.clone())); o.matrixWorld.decompose(up.position, up.quaternion, up.scale); up.castShadow = up.receiveShadow = true; scene.add(up);
    up.material.clippingPlanes = [upP]; o.material.clippingPlanes = [lowP]; hinge.attach(up);
  }
  const capLow = parts.cap[0], capUp = capLow.clone(); scene.add(capUp); capLow.matrixWorld.decompose(capUp.position, capUp.quaternion, capUp.scale); capUp.position.y += 0.0004; capLow.position.y -= 0.0004; hinge.attach(capUp); const caps = [capLow, capUp];
  for (const g of ["head", "portlines", "lid"]) for (const o of near0(parts[g])) hinge.attach(o);
  const lids = parts.lid.map((o) => { o.material = o.material.clone(); return [o, o.material.opacity]; });

  // attachments: hook, beater and whisk turn around the bowl; the others sit on the side port or on top of the head
  const orbit = new T.Group(), arm = new T.Group(), tools = {}, food = {}, extra = {}; orbit.position.copy(AXIS); arm.position.x = ORBIT; orbit.add(arm); scene.add(orbit); scene.updateMatrixWorld(true);
  const spinX = new T.Group(); spinX.position.set(-0.27, PORT, 0); scene.add(spinX);          // slicer drum
  const spinY = new T.Group(); spinY.position.set(0.102, 0.42, 0); scene.add(spinY);          // smoothie in the jar
  for (const k of ["hook", "beater", "whisk", "grinder", "slicer", "roller", "noodle", "blender"]) {
    const G = (tools[k] = new T.Group()); scene.add(G); if (BOWL.includes(k)) { G.position.copy(AXIS); }
    scene.updateMatrixWorld(true); for (const o of parts["att_" + k]) G.attach(o);
    if (BOWL.includes(k)) { arm.add(G); G.position.set(0, 0, 0); } else { extra[k] = G; food[k] = near0(parts[`att_${k}_food`]); for (const o of food[k]) G.attach(o); }
    G.visible = false;
  }
  tools.slicer.add(spinX); for (const o of parts.att_slicer) if (/polish|holes/.test(o.userData.m)) spinX.attach(o);
  tools.blender.add(spinY); for (const o of food.blender) spinY.attach(o);
  hinge.attach(orbit); for (const k in extra) { hinge.attach(extra[k]); extra[k].userData.at = extra[k].position.clone(); }
  // food appears from the attachment downwards while the machine works; grated carrot keeps falling
  const foodP = new T.Plane(new T.Vector3(0, 1, 0), 0), time = { value: 0 }, FALL = 0.34;
  for (const k of ["grinder", "slicer", "roller", "noodle"]) for (const o of food[k]) {
    o.material = o.material.clone(); o.material.clippingPlanes = [foodP]; o.castShadow = true;
    if (k === "roller" || k === "noodle") o.material.onBeforeCompile = (q) => { q.uniforms.uT = time; q.vertexShader = "uniform float uT;\n" + q.vertexShader.replace("#include <project_vertex>", `vec4 wp0 = modelMatrix * vec4(transformed, 1.0); float hang = smoothstep(0.34, 0.1, wp0.y) * smoothstep(0.0, 0.05, wp0.y);
      wp0.x += sin(uT * 1.7 + wp0.y * 14.0) * 0.0035 * hang; wp0.z += sin(uT * 2.1 + wp0.y * 11.0 + wp0.x * 9.0) * 0.004 * hang; vec4 mvPosition = viewMatrix * wp0; gl_Position = projectionMatrix * mvPosition;`); };
  }
  const veg2 = food.slicer[0].clone(); veg2.material = food.slicer[0].material; tools.slicer.add(veg2); const vegY = food.slicer[0].position.y;
  food.slicer[0].material.clippingPlanes = [foodP, new T.Plane(new T.Vector3(0, -1, 0), PORT - 0.038)];

  const bowlSet = [...parts.bowl, ...parts.bowl_in, ...parts.bowlparts], steel = [], clear = [];
  for (const o of [...parts.bowl, ...parts.bowl_in]) {
    const s = (o.material = o.material.clone()); s.transparent = true; steel.push(s);
    if (o.userData.g === "bowl") { const g = new T.Mesh(o.geometry, glass(0)); o.matrixWorld.decompose(g.position, g.quaternion, g.scale); g.renderOrder = 3; scene.add(g); clear.push([g, o, s]); } else clear.push([null, o, s]);
  }
  const mix = makeMix(); scene.add(mix.mesh);
  const disp = makeDisplay(), gb = new T.Box3().setFromObject(parts.head.find((o) => o.userData.m === "glassblk"));
  const pl = new T.Mesh(new T.PlaneGeometry(0.057, 0.0411), new T.MeshBasicMaterial({ map: disp.tex, toneMapped: false })); pl.position.set(0.1345, 0.271, gb.max.z + 0.0004); scene.add(pl); hinge.attach(pl);
  const lever = new T.Group(); lever.position.set(0.099, 0.1745, 0.085); scene.add(lever); for (const o of parts.lever) lever.attach(o);
  const knob = new T.Group(); knob.position.copy(DIAL); scene.add(knob); for (const o of parts.knob) knob.attach(o);
  { // brushed end of the dial: a fan of reflections, like on the photo
    const c = document.createElement("canvas"); c.width = c.height = 512; const x = c.getContext("2d"), g = x.createConicGradient(0.35, 256, 256);
    [[0, "#8f8b86"], [0.07, "#f4f1ec"], [0.13, "#a7a29b"], [0.24, "#d9d5cf"], [0.33, "#97928b"], [0.45, "#c9c4bd"], [0.56, "#fbf9f5"], [0.63, "#9d9891"], [0.75, "#cfcac3"], [0.86, "#8d8882"], [0.94, "#d5d0c9"], [1, "#8f8b86"]].forEach(([o, q]) => g.addColorStop(o, q)); x.fillStyle = g; x.fillRect(0, 0, 512, 512);
    x.globalAlpha = 0.12; for (let i = 6; i < 256; i += 3) { x.strokeStyle = i % 2 ? "#fff" : "#4a4641"; x.beginPath(); x.arc(256, 256, i, 0, 7); x.stroke(); }
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8;
    const kb = new T.Box3().setFromObject(knob), d = new T.Mesh(new T.CircleGeometry(0.0278, 72), new T.MeshStandardMaterial({ map: t, metalness: 0.55, roughness: 0.38, envMapIntensity: 0.9 })); d.position.set(DIAL.x, DIAL.y, kb.max.z + 0.0001); scene.add(d); knob.attach(d);
    const mk = new T.Mesh(new T.CircleGeometry(0.0046, 4), M.mk); mk.scale.x = 0.36; mk.position.set(DIAL.x, DIAL.y + 0.021, kb.max.z + 0.0003); scene.add(mk); knob.attach(mk); }
  const glow = parts.glow[0].material, off = new T.Color("#23262e"), lit = new T.Color("#5d74ff");

  const sc = document.createElement("canvas"); sc.width = sc.height = 128; const sx = sc.getContext("2d"), gr = sx.createRadialGradient(64, 64, 8, 64, 64, 64); gr.addColorStop(0, "rgba(18,8,3,.8)"); gr.addColorStop(0.55, "rgba(18,8,3,.42)"); gr.addColorStop(1, "rgba(18,8,3,0)"); sx.fillStyle = gr; sx.fillRect(0, 0, 128, 128);
  const floor = new T.Mesh(new T.PlaneGeometry(home ? 0.56 : 0.6, home ? 0.31 : 0.34), new T.MeshBasicMaterial({ map: new T.CanvasTexture(sc), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); floor.rotation.x = -Math.PI / 2; floor.position.y = 0.0002; scene.add(floor);

  const st = { tool: "hook", speed: 0, open: 1, time: 600, head: 0, lid: 1, load: 1, hang: 1, view: "full", ext: false, x: 0, y: 0, z: 0, d: 1.16, az: -0.32, el: 0.17 };
  const aim = (v) => { const [p, d, az, el] = VIEWS[v] || VIEWS.full; Object.assign(st, { x: p[0], y: p[1], z: p[2], d, az, el }); }; aim("full");
  const EASE = { open: 5, head: 3.2, lid: 5, load: 4, hang: 4, x: 4, y: 4, z: 4, d: 4, az: 5, el: 5 };
  const now = { rpm: 0, dial: -ANG[0], swap: 1, shown: "hook", grow: 0 }; for (const k in EASE) now[k] = st[k]; now.az = -0.8; now.d = 1.36;
  let seen = "full", turned = false, spin = 0, orb = 0, raf = 0, prev = 0, visible = true, drag = null, still = 0, onTime = null, simple = matchMedia("(prefers-reduced-motion: reduce)").matches;
  tools.hook.visible = true; const m3 = new T.Matrix4();

  function frame(t) {
    raf = 0; const dt = Math.min(0.05, prev ? (t - prev) / 1000 : 0.016); prev = t;
    now.rpm = damp(now.rpm, st.speed ? (1.1 + st.speed * 1.45) * (simple ? 0.35 : 1) : 0, 3, dt);
    for (const k in EASE) now[k] = damp(now[k], st[k], EASE[k], dt);
    now.dial = damp(now.dial, -ANG[st.speed], 9, dt); knob.rotation.z = now.dial;
    orb += now.rpm * dt * 1.25; spin += now.rpm * dt * 3.4;
    orbit.rotation.y = orb; arm.rotation.y = -spin;
    // head
    lever.rotation.z = -0.6 * Math.min(1, now.head * 2); hinge.rotation.z = TILT * now.head; hinge.updateMatrixWorld(true);
    upP.copy(upL).applyMatrix4(m3.copy(hinge.matrixWorld)); caps.forEach((c) => (c.visible = now.head > 0.004));
    // attachment swap: the old one drops away, the new one rises into place
    const swapTo = (k) => { tools[now.shown].visible = false; now.shown = k; tools[k].visible = true; now.grow = 0; };
    if (now.shown !== st.tool) { now.swap = Math.max(0, now.swap - dt * 5); if (!now.swap) swapTo(st.tool); } else now.swap = Math.min(1, now.swap + dt * 4);
    const inBowl = BOWL.includes(now.shown), e = now.swap * now.swap * (3 - 2 * now.swap) * now.hang; arm.scale.setScalar(0.6 + 0.4 * e); arm.position.y = (1 - e) * -0.05; arm.visible = inBowl && now.hang > 0.04;
    if (!inBowl) { const G = tools[now.shown], out = 1 - now.swap * now.swap * (3 - 2 * now.swap); G.position.copy(G.userData.at); G.position[now.shown === "blender" ? "y" : "x"] += now.shown === "blender" ? 0.07 * out : -0.07 * out; G.visible = now.swap > 0.02; }
    for (const o of parts.portlines) o.visible = inBowl || now.shown === "blender";
    for (const o of bowlSet) o.visible = inBowl; for (const [o, base] of lids) { o.material.opacity = base * now.lid; o.visible = inBowl && now.lid > 0.02; }
    if (inBowl && now.load > 0.02) mix.step(now.shown, dt, spin, orb);
    mix.mesh.visible = inBowl && now.open > 0.03 && now.load > 0.02; mix.mesh.scale.setScalar(Math.max(0.01, now.load));
    for (const [g, o, s] of clear) { s.opacity = 1 - now.open; o.visible = inBowl && s.opacity > 0.02; s.depthWrite = s.opacity > 0.95; if (g) { g.material.opacity = 0.17 * now.open; g.visible = inBowl && now.open > 0.02; } }
    if (!inBowl) {
      now.grow = Math.min(1, now.grow + now.rpm * dt * (now.shown === "grinder" ? 0.2 : 0.13)); time.value += dt * Math.min(1, now.rpm * 0.4);
      const top = now.shown === "roller" || now.shown === "noodle" ? 0.455 : now.shown === "grinder" ? 0.4 : 0.33; foodP.constant = -(top - (top + 0.01) * now.grow); for (const o of food[now.shown]) o.visible = now.shown === "blender" || now.grow > 0.01;
      if (now.shown === "slicer") { spinX.rotation.x += now.rpm * dt * 1.6; const f = (time.value * 0.55) % FALL; food.slicer[0].position.y = vegY - f; veg2.position.y = vegY - f + FALL; veg2.visible = food.slicer[0].visible = now.rpm > 0.05 && now.grow > 0.01; }
      if (now.shown === "blender") spinY.rotation.y -= now.rpm * dt * 2.6;
    }
    glow.color.lerpColors(off, lit, T.MathUtils.clamp(now.rpm / 1.5, 0, 1));
    if (!st.ext && st.speed && st.time > 0) { st.time = Math.max(0, st.time - dt); if (!st.time) { st.speed = 0; onTime && onTime(); } }
    disp.set(st.time);
    const fit = Math.max(1, 1.12 / cam.aspect), d = now.d * fit, cy = Math.max(now.y + Math.sin(now.el) * d, 0.02);
    cam.position.set(now.x + Math.sin(now.az) * Math.cos(now.el) * d, cy, now.z + Math.cos(now.az) * Math.cos(now.el) * d); cam.lookAt(now.x, now.y, now.z);
    if (home) room(cam, now.az, Math.asin((cy - now.y) / d)); else turnWall(now.az); wash.position.set(-Math.sin(now.az) * 0.5 - 0.5 * Math.cos(now.az), 1.5, -Math.cos(now.az) * 0.5); wash.target.position.set(-Math.sin(now.az) * 1.5, 0.5, -Math.cos(now.az) * 1.5);
    r.render(scene, cam);
    const moving = st.speed || now.rpm > 0.01 || drag || now.swap < 1 || Object.keys(EASE).some((k) => Math.abs(now[k] - st[k]) > 0.001) || Math.abs(now.dial + ANG[st.speed]) > 0.002;
    still = moving ? 0 : still + 1; if (still < 20) go(); else prev = 0;
  }
  const go = () => { if (!raf && visible) raf = requestAnimationFrame(frame); };
  const kick = () => { still = 0; go(); };
  new ResizeObserver(() => { const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return; r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); kick(); }).observe(host);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting && !document.hidden; if (visible) kick(); else { cancelAnimationFrame(raf); raf = 0; prev = 0; } }).observe(host);
  document.addEventListener("visibilitychange", () => { visible = !document.hidden; prev = 0; if (visible) kick(); });
  const el = r.domElement; el.style.cssText = "width:100%;height:100%;display:block;touch-action:pan-y;cursor:grab"; host.append(el);
  el.addEventListener("pointerdown", e => { turned = true; drag = { x: e.clientX, y: e.clientY, az: st.az, el: st.el }; el.setPointerCapture(e.pointerId); el.style.cursor = "grabbing"; kick(); });
  el.addEventListener("pointermove", e => { if (!drag) return; st.az = drag.az - (e.clientX - drag.x) * 0.0095; if (e.pointerType === "mouse") st.el = Math.min(0.75, Math.max(0.02, drag.el + (e.clientY - drag.y) * 0.006)); kick(); });
  for (const v of ["pointerup", "pointercancel"]) el.addEventListener(v, () => { drag = null; el.style.cursor = "grab"; kick(); });
  await r.compileAsync(scene, cam); kick(); onReady && onReady();
  return {
    // tool, speed 0-6, time (s), open (clear bowl), head (0 closed, 1 raised), lid, load (food), hang (attachment on the shaft), view (see VIEWS), ext (timer is driven from outside)
    set(o) {
      const ran = !!st.speed; Object.assign(st, o); if (!st.ext && "speed" in o && st.speed && !st.time) st.time = 600;
      const v = viewOf(st.tool, !!st.speed); if (o.view) { aim(o.view); seen = o.view; } else if (v !== seen) { const { az, el } = st, keep = drag || turned; aim(v); seen = v; if (keep) Object.assign(st, { az, el }); }
      kick();
    },
    turn(d) { st.az += d; kick(); }, get state() { return { ...st }; }, onTime(f) { onTime = f; },
    dispose() { visible = false; cancelAnimationFrame(raf); r.dispose(); r.forceContextLoss(); el.remove(); },
  };
}
