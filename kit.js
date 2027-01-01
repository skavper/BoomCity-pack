// Shapes in the style of the logo: smooth blocks with a bevel, white stone, red, gold and charcoal.
window.Kit = (() => {
  const T = THREE, C = { white: 0xf4f1f2, stone: 0xc9c9d3, red: 0xe5262b, hot: 0xff6a4d, gold: 0xf0a52e, lite: 0xffe08a, dark: 0x343742, ink: 0x17181d };
  // a soft studio around everything, so gold and enamel have something to reflect
  function studio(gl) {
    const s = new T.Scene(), add = (c, k, x, y, z, w, h) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    s.background = new T.Color(0x2a2a34); add(0xffffff, 5, 0, 9, 2, 9, 9); add(0xffffff, 3, -9, 3, 6, 5, 9); add(0xff4a3a, 4, 9, 1, -5, 6, 9); add(0xffd9b0, 2, 4, 3, 9, 8, 4);
    const p = new T.PMREMGenerator(gl), t = p.fromScene(s, .04).texture; p.dispose(); return t;
  }
  function bevel(shape, depth, b, seg = 2) { const g = new T.ExtrudeGeometry(shape, { depth: depth - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: seg, curveSegments: 20 }); g.translate(0, 0, -(depth - 2 * b) / 2); return g; }
  function block(w, h, d, b = .06, seg = 1) { const s = new T.Shape(); s.moveTo(-w / 2, -h / 2); s.lineTo(w / 2, -h / 2); s.lineTo(w / 2, h / 2); s.lineTo(-w / 2, h / 2); s.closePath(); return bevel(s, d, b, seg); }
  // several geometries into one, each with its own colour
  function join(list) {
    const pos = [], nor = [], col = [], c = new T.Color();
    for (const [g0, color, at, rot] of list) {
      const g = (g0.index ? g0.toNonIndexed() : g0.clone()); if (rot) g.applyMatrix4(new T.Matrix4().makeRotationFromEuler(new T.Euler(...rot))); if (at) g.translate(...at);
      pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); c.set(color).convertSRGBToLinear(); for (let i = 0; i < g.attributes.position.count; i++) col.push(c.r, c.g, c.b);
    }
    const o = new T.BufferGeometry(); o.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); o.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); o.setAttribute('color', new T.Float32BufferAttribute(col, 3)); return o;
  }
  const mat = (o = {}) => new T.MeshStandardMaterial({ vertexColors: true, roughness: .62, metalness: 0, envMapIntensity: .55, ...o });
  // the building block of the logo: a white frame around a dark window, 1 x 1 x 1
  function windowBlock() { const l = [[new T.BoxGeometry(.8, .8, .8), 0x4a4650]]; for (const y of [-.41, .41]) l.push([new T.BoxGeometry(1, .18, 1), 0xffffff, [0, y, 0]]); for (const x of [-.4, .4]) for (const z of [-.4, .4]) l.push([new T.BoxGeometry(.2, .66, .2), 0xffffff, [x, 0, z]]); return join(l); }
  // the letter B as on the logo
  function letterB(s) { const p = [[-.5, -.62], [.42, -.62], [.5, -.5], [.5, -.06], [.36, .04], [.44, .14], [.44, .5], [.34, .62], [-.5, .62]], q = new T.Shape(p.map(a => new T.Vector2(a[0] * s, a[1] * s))); for (const [y0, y1, x1] of [[-.36, -.12, .2], [.16, .38, .16]]) q.holes.push(new T.Path([[-.18, y0], [-.18, y1], [x1, y1], [x1, y0]].map(a => new T.Vector2(a[0] * s, a[1] * s)))); return q; }
  // credit coin, radius 1, facing +z
  function coin() {
    const oct = r => { const s = new T.Shape(); for (let i = 0; i < 8; i++) { const a = (i + .5) * Math.PI / 4; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } s.closePath(); return s; }, ring = oct(1.06); ring.holes.push(oct(.84));
    const g = new T.Group(), gold = join([[bevel(ring, .36, .05), C.gold]]), face = join([[bevel(oct(.88), .22, .02), C.red]]), b = join([[bevel(letterB(.82), .34, .035), C.white]]);
    return { gold, face, b, mats: [mat({ metalness: .85, roughness: .28, envMapIntensity: 1 }), mat({ roughness: .5, envMapIntensity: .3 }), mat({ roughness: .4 })] };
  }
  function coins(list, size) { const c = coin(), g = new T.Group(), o = new T.Object3D();[c.gold, c.face, c.b].forEach((geo, k) => { const m = new T.InstancedMesh(geo, c.mats[k], list.length); list.forEach((q, i) => { o.position.set(...q.p); o.rotation.set(...q.r); o.scale.setScalar(size); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.castShadow = m.receiveShadow = true; g.add(m); }); return g; }
  // boxes of a game model with one colour a side
  function boxes(bs, o = {}) {
    const S = { north: [[1,1,0],[0,1,0],[0,0,0],[1,0,0],[0,0,-1]], south: [[0,1,1],[1,1,1],[1,0,1],[0,0,1],[0,0,1]], west: [[0,1,0],[0,1,1],[0,0,1],[0,0,0],[-1,0,0]], east: [[1,1,1],[1,1,0],[1,0,0],[1,0,1],[1,0,0]], up: [[0,1,0],[1,1,0],[1,1,1],[0,1,1],[0,1,0]], down: [[0,0,1],[1,0,1],[1,0,0],[0,0,0],[0,-1,0]] };
    const pos = [], nor = [], col = [], idx = [], v = new T.Vector3(), m = new T.Matrix4(), e = new T.Euler(), c = new T.Color();
    for (const b of bs) { const r = (b.r || [0, 0, 0]).map(a => a * Math.PI / 180), p = b.p || [0, 0, 0]; m.makeRotationFromEuler(e.set(r[0], r[1], r[2], 'ZYX'));
      for (const k in b.c) { const s = S[k], n = pos.length / 3; c.set('#' + b.c[k]).convertSRGBToLinear(); for (let i = 0; i < 4; i++) { v.set(...s[i].map((t, j) => (t ? b.t[j] : b.f[j]) - p[j])).applyMatrix4(m); pos.push(v.x + p[0], v.y + p[1], v.z + p[2]); v.set(...s[4]).applyMatrix4(m); nor.push(v.x, v.y, v.z); col.push(c.r, c.g, c.b); } idx.push(n, n + 2, n + 1, n, n + 3, n + 2); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new T.Float32BufferAttribute(col, 3)); g.setIndex(idx);
    const q = new T.Mesh(g, mat({ roughness: .5, metalness: .25, side: 2, ...o })); q.castShadow = q.receiveShadow = true; return q;
  }
  return { C, studio, bevel, block, join, mat, windowBlock, coins, boxes };
})();
