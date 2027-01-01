// The city behind the logo. It is built from the same window blocks as the logo, and it falls apart when something explodes.
{
const box = document.getElementById('hero'), cv = document.getElementById('city'), text = document.getElementById('wreckText'), bar = document.getElementById('wreckBar');
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, T = THREE;
let gl; try { gl = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true }); } catch { document.querySelector('.wreck').hidden = true; }
if (gl) {
  gl.outputEncoding = T.sRGBEncoding; gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFSoftShadowMap; gl.toneMapping = T.ACESFilmicToneMapping;
  const S = new T.Scene(), cam = new T.PerspectiveCamera(34, 1, .5, 260); S.environment = Kit.studio(gl); S.fog = new T.Fog(0x4a1d28, 46, 105);
  const sun = new T.DirectionalLight(0xfff0e6, 1.7), rim = new T.DirectionalLight(0xff3a2a, 2.4), flash = new T.PointLight(0xffa060, 0, 34, 1.6);
  sun.position.set(-26, 38, 30); rim.position.set(10, 12, -40); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -44, right: 44, top: 34, bottom: -30, near: 1, far: 120 }); sun.shadow.normalBias = .06; sun.shadow.bias = -.0005; S.add(sun, rim, flash);
  // ground that fades into the page
  { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 20, 64, 64, 64); g.addColorStop(0, '#26242fff'); g.addColorStop(.6, '#22202be0'); g.addColorStop(1, '#22202b00'); x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    const t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; const f = new T.Mesh(new T.PlaneGeometry(170, 110), new T.MeshLambertMaterial({ map: t, color: 0x8c848c, transparent: true, fog: false })); f.rotation.x = -Math.PI / 2; f.position.z = -8; f.receiveShadow = true; S.add(f); }

  let seed = 21; const R = () => (seed = seed * 16807 % 2147483647) / 2147483647, U = 1.5;    // U is the size of a block
  const TONE = [0xffffff, 0xffffff, 0xd9d6de, 0x8f91a2, 0x5b5e70, 0xe5262b];
  const blocks = [], plain = [], homes = [];
  function house(x, z, w, d, h, tone) {
    const floors = []; for (let y = 0; y < h; y++) { const f = []; for (let i = 0; i < w; i++) for (let k = 0; k < d; k++) if (!i || !k || i == w - 1 || k == d - 1) { const b = { x: x + (i - (w - 1) / 2) * U, y: (y + .5) * U, z: z + (k - (d - 1) / 2) * U, c: R() < .05 ? 0xff6a4d : tone }; blocks.push(b); f.push(b); } floors.push(f); }
    const r = { x, y: h * U + .2, z, c: tone == 0xe5262b ? 0xffffff : R() < .3 ? 0xe5262b : tone, s: [w * U + .35, .42, d * U + .35] }; plain.push(r); const top = [r];
    if (R() < .6) { const q = { x: x + (R() - .5) * (w - 1) * U * .6, y: h * U + .9, z, c: R() < .5 ? 0xe5262b : 0x5b5e70, s: [1.1, 1, 1.1] }; plain.push(q); top.push(q); }
    floors.push(top); homes.push(floors);
  }
  for (const [z, from, n, lo, hi] of [[1, 15, 4, 3, 6], [-7, 11, 5, 5, 9], [-16, 2, 8, 6, 11]]) for (const s of [-1, 1]) { let x = from; for (let i = 0; i < n; i++) { const w = 2 + R() * 2.4 | 0; x += w * U / 2; house(s * x, z + (R() - .5) * 2, w, 2 + (R() < .4), lo + R() * (hi - lo) | 0, TONE[R() * TONE.length | 0]); x += w * U / 2 + .9 + R() * 1.2; } }
  // a phone is narrow: low houses stand in front, under the logo
  if (box.clientWidth < 700) for (const [z, n, h] of [[9, 5, 3], [3, 6, 5]]) { let x = -n * 2.6; for (let i = 0; i < n; i++) { const w = 2 + R() * 2 | 0; house(x + w * U / 2, z, w, 2, h - 1 + R() * 2.4 | 0, TONE[R() * TONE.length | 0]); x += w * U + .8 + R() * .8; } }
  const all = [...blocks, ...plain], dummy = new T.Object3D(), col = new T.Color();
  const mesh = (geo, l, m) => { const i = new T.InstancedMesh(geo, Kit.mat(m), l.length); i.castShadow = i.receiveShadow = true; i.frustumCulled = false; l.forEach((b, k) => i.setColorAt(k, col.set(b.c).convertSRGBToLinear())); S.add(i); return i; };
  const WIN = mesh(Kit.windowBlock(), blocks), SOL = mesh(Kit.join([[new T.BoxGeometry(1, 1, 1), 0xffffff]]), plain);
  for (const b of all) Object.assign(b, { s: b.s || [U, U, U], px: b.x, py: b.y, pz: b.z, rx: 0, ry: 0, rz: 0, vx: 0, vy: 0, vz: 0, a: 0, b: 0, state: 0, t: 0, k: 1 });   // state: 0 stands, 1 flies, 2 gone, 3 comes back
  const put = (m, l) => { for (let i = 0; i < l.length; i++) { const b = l[i]; dummy.position.set(b.px, b.py, b.pz); dummy.rotation.set(b.rx, b.ry, b.rz); dummy.scale.set(b.s[0] * b.k, b.s[1] * b.k, b.s[2] * b.k); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); } m.instanceMatrix.needsUpdate = true; };
  let dirty = true;

  // small bright cubes, credits and the star of the blast
  const SP = 220, sparks = [...Array(SP)].map(() => ({ t: 0 })), SPK = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshBasicMaterial({ toneMapped: false }), SP); SPK.frustumCulled = false; for (let i = 0; i < SP; i++) SPK.setColorAt(i, col.set([0xfff0dc, 0xff6a4d, 0xe5262b, 0xffc24a][i & 3]).convertSRGBToLinear()); S.add(SPK);
  const money = Kit.coins([...Array(24)].map(() => ({ p: [0, -50, 0], r: [0, 0, 0] })), 1), cash = [...Array(24)].map(() => ({ t: 0 })); money.children.forEach(m => m.frustumCulled = false); S.add(money);
  let nextS = 0, nextC = 0; const stars = [], cone = new T.ConeGeometry(.5, 1, 4);
  const starMat = [0xfff0dc, 0xff7a5a, 0xe5262b].map(c => new T.MeshBasicMaterial({ color: new T.Color(c).convertSRGBToLinear(), toneMapped: false, fog: false }));
  function star(p) { const g = new T.Group(); for (let i = 0; i < 15; i++) { const v = new T.Vector3(Math.random() - .5, Math.random() * .9 - .2, Math.random() - .5).normalize(), L = 2.5 + Math.random() * 3.6, m = new T.Mesh(cone, starMat[i % 3]); m.scale.set(.9 + Math.random(), L, .9 + Math.random()); m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), v); m.position.copy(v).multiplyScalar(L / 2); g.add(m); } g.position.copy(p); g.t = 0; S.add(g); stars.push(g); }
  const kick = (b, x, y, z) => { if (b.state != 0 && b.state != 3) return; b.state = 1; b.k = 1; b.t = 200 + Math.random() * 120; b.vx = x; b.vy = y; b.vz = z; b.a = (Math.random() - .5) * .2; b.b = (Math.random() - .5) * .2; };
  let shake = 0, quiet = 0, won = false, back = 0, clicks = 0;
  const prize = window.SHOP.code ? ' for 10% off' : '', start = prize ? 'Blow up the city for 10% off' : 'Click the city to blow it up'; text.textContent = start;
  function boom(p, r) {
    star(p); flash.position.copy(p); flash.intensity = 9; shake = 1; quiet = 0; dirty = true;
    for (const b of all) { if (b.state) continue; const x = b.px - p.x, y = b.py - p.y, z = b.pz - p.z, d = Math.hypot(x, y, z); if (d < r) { const f = .16 + (1 - d / r) * .3, n = d || 1; kick(b, x / n * f + (Math.random() - .5) * .12, Math.abs(y / n) * f * .6 + .12 + Math.random() * .2, z / n * f + .06 + (Math.random() - .5) * .12); } }
    for (const h of homes) { let gone = false; for (const f of h) { const up = f.filter(b => b.state == 0); if (gone) up.forEach(b => kick(b, (Math.random() - .5) * .05, -Math.random() * .03, (Math.random() - .5) * .05)); else if (up.length < f.length * .5) { gone = true; up.forEach(b => kick(b, 0, 0, 0)); } } }
    for (let i = 0; i < 34; i++) Object.assign(sparks[nextS++ % SP], { x: p.x, y: p.y, z: p.z, vx: (Math.random() - .5) * .7, vy: Math.random() * .6, vz: (Math.random() - .3) * .6, t: 40 + Math.random() * 40, s: .15 + Math.random() * .4 });
    for (let i = 0; i < 4; i++) Object.assign(cash[nextC++ % 24], { x: p.x, y: p.y, z: p.z, vx: (Math.random() - .5) * .35, vy: .3 + Math.random() * .25, vz: .05 + Math.random() * .25, t: 130, r: Math.random() * 6 });
  }

  // the B-2 flies past and drops bombs
  const jet = new T.Group(), bombs = []; let fly = 200; jet.visible = false; S.add(jet);
  const fleet = window.PLANES ? [[[...PLANES.b2.body, ...PLANES.b2.door_l, ...PLANES.b2.door_r], .42, [-8, -8.5, -6]], [PLANES.jet, .4, [-8, -9, -5]], [PLANES.nukejet, .46, [-8, -9, -6]]].map(([d, size, at], i) => { const m = Kit.boxes(d), g = new T.Group(); m.position.set(...at); g.add(m); g.scale.setScalar(size); g.rotation.y = -Math.PI / 2; g.visible = !i; jet.add(g); return g; }) : [];
  jet.ok = fleet.length > 0;
  const shell = Kit.join([[new T.CylinderGeometry(.3, .3, 1, 8), 0x2b2d38], [new T.ConeGeometry(.3, .5, 8), 0xe5262b, [0, -.75, 0], [Math.PI, 0, 0]], [new T.BoxGeometry(.9, .3, .1), 0xf0a52e, [0, .5, 0]], [new T.BoxGeometry(.1, .3, .9), 0xf0a52e, [0, .5, 0]]]), shellMat = Kit.mat();
  function flight() {
    if (!jet.ok || calm) return; const t = (++fly % 1000) / 420; if (fly % 1000 == 0) { const now = fly / 1000 % fleet.length; fleet.forEach((g, i) => g.visible = i == now); } const wide = half * 1.5; jet.visible = t < 1; if (t >= 1) return;
    jet.position.set(-wide + t * wide * 2, 15.5 + Math.sin(t * Math.PI) * 2, 3); jet.rotation.set(.85 + Math.sin(t * 9) * .1, -.3, .16 - t * .2);
    if (fly % 1000 % 44 == 20 && Math.abs(jet.position.x) > half * .28 && Math.abs(jet.position.x) < half) { const m = new T.Mesh(shell, shellMat); m.castShadow = true; m.position.copy(jet.position); m.position.y -= .8; m.v = 0; m.goal = Math.random() < .5 ? -6 : 1; S.add(m); bombs.push(m); }
  }
  function step() {
    flight(); let live = false;
    for (let i = bombs.length; i--;) { const m = bombs[i]; m.v += .012; m.position.y -= m.v; m.position.x += .05; m.position.z += (m.goal - m.position.z) * .03; const p = m.position; if (p.y < .6 || blocks.some(b => b.state == 0 && Math.abs(b.px - p.x) < 1 && Math.abs(b.py - p.y) < 1 && Math.abs(b.pz - p.z) < 1.4)) { S.remove(m); bombs.splice(i, 1); boom(p.clone(), 4.2); } }
    for (const b of all) {
      if (b.state == 1) { live = true; b.vy -= .014; b.px += b.vx; b.py += b.vy; b.pz += b.vz; b.rx += b.a; b.rz += b.b; const g = b.s[1] * .42; if (b.py < g) { b.py = g; b.vy = b.vy < -.1 ? b.vy * -.32 : 0; b.vx *= .72; b.vz *= .72; b.a *= .6; b.b *= .6; } if (--b.t < 26) b.k = Math.max(0, b.t / 26); if (b.t <= 0) b.state = 2; }
      else if (b.state == 3) { live = true; if (--b.t < 30) { const u = 1 - Math.max(0, b.t) / 30, e = 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2; b.k = Math.max(0, e); } if (b.t <= 0) { b.k = 1; b.state = 0; } }
    }
    if (live) dirty = true;
    sparks.forEach((p, i) => { if (p.t > 0) { p.t--; p.vy -= .014; p.x += p.vx; p.y = Math.max(.1, p.y + p.vy); p.z += p.vz; p.vx *= .97; } dummy.position.set(p.x || 0, p.t > 0 ? p.y : -60, p.z || 0); dummy.rotation.set(p.t * .1, p.t * .13, 0); dummy.scale.setScalar(p.t > 0 ? p.s * Math.min(1, p.t / 20) : 0); dummy.updateMatrix(); SPK.setMatrixAt(i, dummy.matrix); }); SPK.instanceMatrix.needsUpdate = true;
    cash.forEach((p, i) => { if (p.t > 0) { p.t--; p.vy -= .013; p.x += p.vx; p.y += p.vy; p.z += p.vz; if (p.y < .9) { p.y = .9; p.vy *= -.5; p.vx *= .8; p.vz *= .8; } } dummy.position.set(p.x || 0, p.t > 0 ? p.y : -60, p.z || 0); dummy.rotation.set(0, (p.r || 0) + p.t * .12, 0); dummy.scale.setScalar(.85 * Math.min(1, Math.max(0, p.t) / 20)); dummy.updateMatrix(); money.children.forEach(m => m.setMatrixAt(i, dummy.matrix)); }); money.children.forEach(m => m.instanceMatrix.needsUpdate = true);
    for (let i = stars.length; i--;) { const g = stars[i], u = ++g.t / 18; g.scale.setScalar(u < .35 ? u / .35 : Math.max(.01, 1 - (u - .35) / .65)); g.rotation.y += .02; if (u >= 1) { S.remove(g); stars.splice(i, 1); } }
    flash.intensity *= .86; shake *= .88; quiet++;
    if (quiet > (won ? 220 : 840) && all.some(b => b.state == 2)) { quiet = 0; won = false; clicks = 0; for (const b of all) if (b.state == 2) { Object.assign(b, { state: 3, px: b.x, py: b.y, pz: b.z, rx: 0, ry: 0, rz: 0, k: 0, t: 30 + b.y * 9 + Math.random() * 20 }); } }
  }
  let aims = all, half = 30, ease = 0, aim = 0, shown = -1, W = 0;
  function fit() { const w = box.clientWidth, h = box.clientHeight; W = w; gl.setPixelRatio(Math.min(devicePixelRatio, w < 700 ? 1.75 : 1.5)); gl.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); half = Math.tan(17 * Math.PI / 180) * 46 * cam.aspect;
    // only what stands on the screen counts, or nobody with a narrow window could get to 80%
    const narrow = w < 700; cam.position.set(0, narrow ? 13 : 9, narrow ? 58 : 44); cam.lookAt(0, narrow ? 15 : 9.5, -4); cam.updateMatrixWorld(); aims = all.filter(b => Math.abs(dummy.position.set(b.x, b.y, b.z).project(cam).x) < .96); }
  const ro = new ResizeObserver(fit); ro.observe(box); fit();
  let seen = true; const io = new IntersectionObserver(e => seen = e[0].isIntersecting); io.observe(box);
  addEventListener('pointermove', e => aim = (e.clientX / innerWidth - .5) * 2, { passive: true });
  const ray = new T.Raycaster(), floor = new T.Plane(new T.Vector3(0, 1, 0), 0), at = new T.Vector2();
  cv.addEventListener('click', e => { const r = cv.getBoundingClientRect(); at.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(at, cam); WIN.boundingSphere = SOL.boundingSphere = null; const hit = ray.intersectObjects([WIN, SOL])[0], p = hit ? hit.point.clone() : ray.ray.intersectPlane(floor, new T.Vector3()); if (p && p.z > -60) { clicks++; boom(p, 4.6); } });
  let last = 0, late = 0, n = 0;
  (function frame(now) {
    requestAnimationFrame(frame); if (!seen || document.hidden) { last = now; return; }
    late = Math.min(late + now - last, 60); last = now; let did = false; while (late >= 16.6) { late -= 16.6; step(); did = true; } if (!did && n) return;
    if (dirty) { put(WIN, blocks); put(SOL, plain); dirty = false; }
    // narrow screens step aside, so houses stay in view beside and below the logo
    const narrow = W < 700; ease += ((calm ? 0 : aim) - ease) * .04; cam.position.set(ease * 2.4 + (Math.random() - .5) * shake * .7, (narrow ? 13 : 9) + (Math.random() - .5) * shake * .7, narrow ? 58 : 44); cam.lookAt(ease * .6, narrow ? 15 : 9.5, -4);
    gl.render(S, cam);
    if (n++ % 12 == 0) { const gone = aims.filter(b => b.state == 1 || b.state == 2).length, p = Math.round(gone / aims.length * 100); if (p != shown) { shown = p; if (p >= 80 && !won) { won = true; if (clicks > 2) setTimeout(() => document.dispatchEvent(new Event('wrecked')), 900); } bar.style.width = Math.min(100, p / .8) + '%'; text.textContent = won ? 'City destroyed! Building a new one' : p ? p + '% destroyed. Get to 80%' + prize : start; } }
  })(0);
}
}
