// How each weapon sits in a hand. Units are sixteenths of a block, as in a Minecraft model file.

/** Where the fist closes, seen from the middle of the held item. Vanilla tools are held at the same spots. */
const FIST = { thirdperson_righthand: [0, -1.9, 1.5], firstperson_righthand: [1.1, -1.3, -0.5] };
/** Where the middle of a carried thing goes: on the hand instead of inside it. Vanilla blocks are held here too. */
const PALM = { thirdperson_righthand: [0, 3, 0.5], firstperson_righthand: [0, 2, 0] };
const BLOCK = 16, SLOT = 15, MIDDLE = 8, FARTHEST = 80;

const round = (n) => Math.round(n * 1000) / 1000;

/** Minecraft turns around z first, then y, then x. */
function turn([x, y, z], degrees) {
  const [a, b, c] = degrees.map((d) => (d * Math.PI) / 180);
  [x, y] = [x * Math.cos(c) - y * Math.sin(c), x * Math.sin(c) + y * Math.cos(c)];
  [x, z] = [x * Math.cos(b) + z * Math.sin(b), z * Math.cos(b) - x * Math.sin(b)];
  [y, z] = [y * Math.cos(a) - z * Math.sin(a), y * Math.sin(a) + z * Math.cos(a)];
  return [x, y, z];
}

/** The transform that puts one point of the model at `target` */
function place(point, target, rotation, scale) {
  const turned = turn(point.map((n) => (n - MIDDLE) * scale), rotation);
  return {
    rotation,
    translation: target.map((n, i) => round(Math.max(-FARTHEST, Math.min(FARTHEST, n - turned[i])))),
    scale: [scale, scale, scale],
  };
}

function bounds(parts) {
  const side = (pick, key) => [0, 1, 2].map((i) => pick(...parts.map((part) => part[key][i])));
  return { min: side(Math.min, "from"), max: side(Math.max, "to") };
}

/** The muzzle to the right */
const FROM_THE_SIDE = [15, -65, 0];
const FROM_THE_FRONT = [20, 205, 0];

const middle = ({ min, max }) => min.map((n, i) => (n + max[i]) / 2);

function around(spec, slotTurn) {
  const box = bounds(spec.parts), center = middle(box);
  const fit = Math.min(1, BLOCK / Math.max(...box.max.map((n, i) => n - box.min[i])));
  return {
    gui: inSlot(spec, slotTurn),
    ground: place([center[0], box.min[1], center[2]], [0, -4, 0], [0, 0, 0], round(0.6 * fit)),
    fixed: place(center, [0, 0, 0], [0, 90, 0], round(fit)),
  };
}

/** Turned like this, as large as an inventory slot allows */
function inSlot({ parts }, rotation) {
  const corners = parts.flatMap(({ from, to }) => Array.from({ length: 8 }, (_, bits) => turn(from.map((n, i) => (bits & (1 << i) ? to[i] : n) - MIDDLE), rotation)));
  const [x, y] = [0, 1].map((i) => corners.map((corner) => corner[i]));
  const [left, right, low, high] = [Math.min(...x), Math.max(...x), Math.min(...y), Math.max(...y)];
  const scale = round(SLOT / Math.max(right - left, high - low));
  return { rotation, translation: [round((-scale * (left + right)) / 2), round((-scale * (low + high)) / 2), 0], scale: [scale, scale, scale] };
}

/** Without other turns, a model that points north points straight ahead, level with the ground. */
const held = (point, spot, { third, first, thirdTurn = [75, 0, 0], firstTurn = [0, 3, 0] }) => ({
  thirdperson_righthand: place(point, spot.thirdperson_righthand, thirdTurn, third),
  firstperson_righthand: place(point, spot.firstperson_righthand, firstTurn, first),
});

/** Held by the group "Grip" */
const gripped = (sizes) => (spec) => {
  const grip = spec.parts.filter(({ group }) => group === "Grip");
  if (!grip.length) throw new Error(`${spec.name} has no Grip`);
  return { ...held(middle(bounds(grip)), FIST, sizes), ...around(spec, sizes.slotTurn ?? FROM_THE_SIDE) };
};

/** Lies on the hand */
const carried = (sizes) => (spec) => ({ ...held(middle(bounds(spec.parts)), PALM, sizes), ...around(spec, sizes.slotTurn ?? FROM_THE_SIDE) });

/** Its front to the player who holds it */
const SHOWN = [0, 195, 0];
const small = carried({ third: 0.45, first: 0.42, firstTurn: SHOWN, slotTurn: FROM_THE_FRONT });

export const POSES = {
  pistol: gripped({ third: 0.6, first: 0.6 }),
  rifle: gripped({ third: 0.65, first: 0.55 }),
  smg: gripped({ third: 0.65, first: 0.55 }),
  shotgun: gripped({ third: 0.65, first: 0.55 }),
  sniper: gripped({ third: 0.65, first: 0.42 }),
  minigun: gripped({ third: 0.7, first: 0.45 }),
  flamethrower: gripped({ third: 0.7, first: 0.55 }),
  rocket_launcher: gripped({ third: 0.7, first: 0.5 }),
  cannon: gripped({ third: 0.7, first: 0.5 }),
  sledgehammer: gripped({ third: 0.62, first: 0.38, thirdTurn: [0, -90, 10], firstTurn: [0, -90, -15], slotTurn: [10, 20, -45] }),
  grenade: small,
  molotov: small,
  dynamite: small,
  c4: small,
  landmine: small,
  bomb: small,
  // Stands upright by itself, but is fired nose first with its window up.
  missile: carried({ third: 0.7, first: 0.45, thirdTurn: [-15, 180, 0], firstTurn: [-90, 180, 0], slotTurn: [10, 205, 40] }),
  nuke: carried({ third: 0.7, first: 0.5 }),
};
