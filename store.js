// The cart, and the planes that you can turn around. Cart calls are PayNow's own: /cart/add, /cart/set, /cart/checkout.
{
const $ = id => document.getElementById(id), S = window.SHOP, fmt = new Intl.NumberFormat('en-GB', { style: 'currency', currency: S.currency }), money = n => fmt.format(n / 100);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const cart = S.cart; let off;
const toast = t => { $('toast').textContent = t; $('toast').classList.add('on'); clearTimeout(off); off = setTimeout(() => $('toast').classList.remove('on'), 2600); };
const signIn = () => location.href = '/auth/sign-in?return_url=' + encodeURIComponent(location.pathname);

function show() {
  const box = $('lines'); box.textContent = ''; let sum = 0, n = 0;
  for (const g of cart) {
    sum += g.price * g.n; n += g.n;
    const step = (sign, d, label) => { const b = el('button', { className: 'plain', textContent: sign, onclick: () => set(g, g.n + d, label) }); b.ariaLabel = label; b.dataset.k = g.key + label; return b; };
    box.append(el('div', { className: 'line' }, el('img', { src: g.image, alt: '' }), el('div', {}, el('b', { textContent: g.name }), money(g.price)),
      el('div', { className: 'qty' }, step('-', -1, 'One less'), String(g.n), ...(g.sub ? [] : [step('+', 1, 'One more')]))));
  }
  if (!cart.length) box.append(el('div', { className: 'empty' }, el('img', { src: S.art.handful, alt: '' }), el('p', { textContent: 'Nothing in here yet.' })));
  $('total').textContent = money(sum); $('count').textContent = n; $('checkout').hidden = !n; $('cartNote').textContent = '';
}
function drawer(open) { $('cart').classList.toggle('open', open); $('cart').inert = !open; $('shade').hidden = !open; if (open) $('closeCart').focus(); else $('openCart').focus({ preventScroll: true }); }

// PayNow answers with a page. When something went wrong, that page's address holds ?err=
async function call(url, options = {}) {
  const r = await fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' }, ...options }), err = new URL(r.url).searchParams.get('err');
  if (err) throw Error(err); if (!r.ok) throw Error('That did not work. Please try again.');
}
let busy = false;
async function set(g, n, label) {
  if (busy) return; busy = true;
  try {
    if (n < 1) { await call(`/cart/set/${g.slug}?quantity=0`); cart.splice(cart.indexOf(g), 1); }
    else { const body = new FormData(); body.append('quantity', n); await call('/cart/set/' + g.slug, { method: 'POST', body }); g.n = n; }
    show(); (document.querySelector(`[data-k="${CSS.escape(g.key + label)}"]`) || $('closeCart')).focus();
  } catch (e) { $('cartNote').textContent = e.message; } finally { busy = false; }
}
async function add(b, url, plain) {
  if (!S.signedIn) return signIn();
  if (busy) return; busy = true;
  const { name, price, image } = b.dataset, slug = b.dataset.add || b.dataset.buy;
  try {
    await call(url);
    if (!plain) { location.href = '/cart'; return; }      // with choices or a subscription, PayNow's own cart page knows best
    const g = cart.find(g => g.slug == slug && !g.sub); if (g) g.n++; else cart.push({ key: slug, slug, name, price: +price, n: 1, image });
    show(); drawer(true);
  } catch (e) { toast(e.message); } finally { busy = false; }
}
document.addEventListener('click', e => { const b = e.target.closest('[data-add]'); if (b) { e.preventDefault(); add(b, '/cart/add/' + b.dataset.add, true); } });
document.querySelector('[data-buy]')?.addEventListener('submit', e => {
  e.preventDefault(); const q = new URLSearchParams(new FormData(e.target)); if (e.submitter?.name) q.set(e.submitter.name, e.submitter.value);
  add(e.target, '/cart/add/' + e.target.dataset.buy + (q.size ? '?' + q : ''), !q.size);
});
$('openCart').onclick = e => { e.preventDefault(); drawer(true); }; $('closeCart').onclick = $('shade').onclick = () => drawer(false);
addEventListener('keydown', e => e.key == 'Escape' && $('cart').classList.contains('open') && drawer(false));
$('ip').onclick = () => { const ip = $('ip').dataset.ip; navigator.clipboard ? navigator.clipboard.writeText(ip).then(() => toast('Server address copied'), () => toast(ip)) : toast(ip); };
$('nameForm')?.addEventListener('submit', e => { const i = $('username'); i.value = i.value.trim(); if (!/^\.?\w{3,16}$/.test(i.value)) { e.preventDefault(); $('nameErr').textContent = 'Use 3 to 16 letters, numbers or _'; i.focus(); } });
show();

// who blows up 80% of the city gets a code for 10% off. PayNow takes it once from each player, and it is typed in at the checkout.
if (S.code) {
  const box = $('prize'), key = 'boomcity-code', has = () => { try { return localStorage.getItem(key) == S.code; } catch { return false; } };
  const mine = () => document.querySelectorAll('[data-code]').forEach(e => e.hidden = false);
  const copy = () => navigator.clipboard ? navigator.clipboard.writeText(S.code).then(() => true, () => false) : Promise.resolve(false);
  if (has()) mine();
  document.addEventListener('wrecked', () => {
    if (has()) { toast('City destroyed! Your code is ' + S.code); return; }
    try { localStorage.setItem(key, S.code); } catch {}
    mine(); if (!box.open) box.showModal();
  });
  document.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { const ok = await copy(), t = b.querySelector('small') || b; t.textContent = ok ? 'Copied!' : 'Write it down: ' + S.code; });
  $('prizeGo').onclick = () => box.close();
  box.onclick = e => { if (e.target == box) box.close(); };
}

// the hangar: the planes have the shapes of the ones in the game, in the colours of the logo
(() => {
  const picks = [...document.querySelectorAll('[data-plane]')], infos = [...document.querySelectorAll('[data-info]')]; if (!picks.length) return;
  let show3d = () => {};
  const pick = id => { picks.forEach(b => b.setAttribute('aria-pressed', b.dataset.plane == id)); infos.forEach(d => d.hidden = d.dataset.info != id); $('still').src = picks.find(b => b.dataset.plane == id).querySelector('img').src; $('doors').hidden = id != 'b2'; show3d(id); };
  picks.forEach(b => b.onclick = () => pick(b.dataset.plane));
  if (!window.PLANES || !window.THREE) return;
  const box = $('viewer'), cv = $('planeview'), T = THREE, d = PLANES.b2; let gl;
  try { gl = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true }); } catch { return; }   // the picture stays
  gl.outputEncoding = T.sRGBEncoding; gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFSoftShadowMap; gl.toneMapping = T.ACESFilmicToneMapping;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(30, 1, 1, 500), jet = new T.Group(), turn = new T.Group(); scene.environment = Kit.studio(gl);
  const look = { metalness: .35, roughness: .42 }, hinge = (part, x) => { const m = Kit.boxes(part, look), g = new T.Group(); m.position.set(-x, -6.5, 0); g.position.set(x, 6.5, 0); g.add(m); jet.add(g); return g; };
  jet.add(Kit.boxes(d.body, look)); const L = hinge(d.door_l, 5.5), R = hinge(d.door_r, 10.5); jet.position.set(-8, -8.5, -6); scene.add(turn);
  const made = { b2: jet }, fix = { jet: [1.25, -8, -9.5, -5], nukejet: [1.12, -8, -10, -6] }; let now = 'b2'; turn.add(jet);
  show3d = id => { if (!made[id]) { const g = new T.Group(), m = Kit.boxes(PLANES[id], look), [s, ...at] = fix[id]; m.position.set(...at); g.scale.setScalar(s); g.add(m); made[id] = g; turn.add(g); } for (const k in made) made[k].visible = k == id; if (now != id) { now = id; yaw += 1.1; toYaw = near(VIEW.front[0]); toPitch = VIEW.front[1]; idle = -60; if (toOpen) $('doors').click(); } };
  const sun = new T.DirectionalLight(0xfff2e6, 1.9), rim = new T.DirectionalLight(0xff6a4a, 2), low = new T.DirectionalLight(0xffb0a0, .8); sun.position.set(-18, 34, 26); rim.position.set(24, 4, -26); low.position.set(6, -30, 14); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -28, right: 28, top: 28, bottom: -28, near: 1, far: 100 }); sun.shadow.bias = -.0008; sun.shadow.normalBias = .05; scene.add(sun, rim, low);
  // two hot engines
  const hot = [[0xfff0dc, .5], [0xff7a4a, .8]].map(([c, s]) => [-1, 1].map(k => { const m = new T.Mesh(new T.ConeGeometry(.42 * s, 3.4 * s, 4), new T.MeshBasicMaterial({ color: c, toneMapped: false, transparent: true, opacity: .9 })); m.rotation.x = Math.PI / 2; m.position.set(8 + k * 4.2, 9.2, 11.2 + s); jet.add(m); return m; })).flat();
  // blocks that float around it
  const bits = new T.Group(); for (let i = 0; i < 16; i++) { const a = i / 16 * 6.28, r = 17 + i * 7 % 9, m = new T.Mesh(i % 3 ? Kit.windowBlock() : Kit.block(1, 1, 1, .06), i % 3 ? Kit.mat() : new T.MeshStandardMaterial({ color: 0xc4161c, roughness: .5 })); m.scale.setScalar(.7 + i % 4 * .3); m.position.set(Math.cos(a) * r, (i * 5 % 11 - 5) * 1.5, Math.sin(a) * r); m.rotation.set(i, i * 2, i * 3); bits.add(m); } scene.add(bits);
  const VIEW = { front: [Math.PI + .55, .32], top: [Math.PI + .3, 1.2], below: [Math.PI + .5, -.6] };
  let [yaw, pitch] = VIEW.front, toYaw = yaw, toPitch = pitch, drag = null, idle = 0, open = 0, toOpen = 0, seen = true, t = 0;
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, near = a => a + Math.round((toYaw - a) / (2 * Math.PI)) * 2 * Math.PI;
  cv.onpointerdown = e => { drag = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); };
  cv.onpointermove = e => { if (!drag) return; toYaw -= (e.clientX - drag[0]) * .01; toPitch = Math.max(-1.1, Math.min(1.35, toPitch + (e.clientY - drag[1]) * .008)); drag = [e.clientX, e.clientY]; idle = -240; };
  cv.onpointerup = cv.onpointercancel = () => drag = null;
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => { const v = VIEW[b.dataset.view]; toYaw = near(v[0]); toPitch = v[1]; idle = -300; });
  $('doors').onclick = () => { toOpen = 1 - toOpen; $('doors').setAttribute('aria-pressed', !!toOpen); $('doors').textContent = toOpen ? 'Close bomb doors' : 'Open bomb doors'; if (toOpen) { toYaw = near(VIEW.below[0]); toPitch = VIEW.below[1]; idle = -400; } };
  pick((picks.find(b => '#' + b.dataset.plane == location.hash) || picks[0]).dataset.plane);
  const fit = () => { const w = box.clientWidth, h = box.clientHeight; gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); };
  const ro = new ResizeObserver(fit); ro.observe(box); fit(); const io = new IntersectionObserver(e => seen = e[0].isIntersecting); io.observe(box); box.classList.add('live');
  (function frame() {
    requestAnimationFrame(frame); if (!seen || document.hidden) return; t++; idle++;
    if (idle > 0 && !drag && !calm) toYaw += .003;
    yaw += (toYaw - yaw) * .1; pitch += (toPitch - pitch) * .1; open += (toOpen - open) * .08; L.rotation.z = -open * 1.4; R.rotation.z = open * 1.4;
    if (!calm) { turn.position.y = Math.sin(t / 50) * .6; turn.rotation.z = Math.sin(t / 70) * .04; bits.rotation.y = t * .0012; bits.children.forEach((m, i) => { m.rotation.x += .004 + i % 3 * .002; m.rotation.y += .005; }); hot.forEach((m, i) => m.scale.y = .8 + Math.sin(t * .9 + i) * .2); }
    const D = Math.max(74, 108 / cam.aspect); cam.position.set(Math.sin(yaw) * Math.cos(pitch) * D, Math.sin(pitch) * D, Math.cos(yaw) * Math.cos(pitch) * D); cam.lookAt(0, 0, 0); gl.render(scene, cam);
  })();
})();
}
