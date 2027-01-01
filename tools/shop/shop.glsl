// ----- SHOP: the weapons, the quests and the store, /menu. From tools/shop/shop.glsl. Its kinds are 40 to 51, and the other pages are in menu.glsl and changelog.glsl.
// The green of the colour means something else for every kind, see below and ShopPage.java. clicked: 0 a tab, 1 a weapon, 2 bought, 3 equipped, 4 to 6 an upgrade,
// 7 the first click on Buy, 8 not possible, 9 a part of a page, 10 a paid quest, 14 nothing, 15 it opens. Next to the secret pixel, fourth from the right: how big it is -----
const vec2 SHOP = vec2(400.0, 179.0);
vec3 shopTint(int i) { return i == 0 ? vec3(1., .475, .102) : i == 1 ? vec3(.918, .231, .306) : i == 2 ? vec3(.69, .42, 1.) : i == 3 ? vec3(1., .769, .169) : i == 4 ? vec3(.306, .608, 1.) : vec3(.424, .765, .286); }
float shopHash(float n) { return fract(sin(n * 12.9898) * 43758.547); }
bool shopStripe(float along) { return mod(along, 10.0) < 5.0; }                    // yellow and black, as around the building sites of the city
const vec3 SHOP_YELLOW = vec3(1.0, 0.76, 0.16), SHOP_BLACK = vec3(0.09, 0.09, 0.10);
// ----- Things that turn. Such a picture holds the thing as small cells, see gear.py, fine and with cells twice as big -----
int shopColumns, shopLists, shopBricks;
ivec3 shopSize;
void shopLoad(int level) {
    ivec3 a = menuData(65280 + 3 * level).rgb, b = menuData(65281 + 3 * level).rgb, c = menuData(65282 + 3 * level).rgb;
    shopColumns = a.r + 256 * a.g; shopLists = b.r + 256 * b.g; shopBricks = c.r + 256 * c.g; shopSize = ivec3(a.b, b.b, c.b);
}
int shopBrick(ivec3 c) {
    ivec4 column = menuData(shopColumns + c.z * shopSize.x + c.x);
    if (c.y >= column.b) return 0;
    int k = column.r + 256 * column.g + c.y;
    ivec4 two = menuData(shopLists + (k >> 1));
    return (k & 1) == 0 ? two.r + 256 * two.g : two.b + 256 * two.a;
}
bool shopSolid(ivec3 c) {
    if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, shopSize * 4))) return false;
    int n = shopBrick(c >> 2);
    return n > 0 && menuData(shopBricks + n * 16 - 16 + (c.y & 3) * 4 + (c.z & 3))[c.x & 3] > 0;
}
// The same walk as menuRay of the cities.
bool shopRay(vec3 o, vec3 d, out float dist, out int axis, out int colour) {
    d = mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5)));
    vec3 inv = 1.0 / d, size = vec3(shopSize * 4), a = -o * inv, b = (size - o) * inv, near = min(a, b), far = max(a, b);
    dist = max(max(near.x, near.y), max(near.z, 0.0));
    float end = min(far.x, min(far.y, far.z));
    axis = near.x == dist ? 0 : near.y == dist ? 1 : 2;
    colour = 0;
    if (dist >= end) return false;
    ivec3 way = ivec3(sign(d)), c = clamp(ivec3(floor((o + d * (dist + 1e-3)) * 0.25)), ivec3(0), shopSize - 1);
    vec3 one = abs(inv), next = (vec3(c + max(way, ivec3(0))) * 4.0 - o) * inv;
    for (int i = 0; i < 96; i++) {
        int n = shopBrick(c);
        if (n > 0) {
            n = shopBricks + n * 16 - 16;
            ivec3 v = clamp(ivec3(floor(o + d * (dist + 1e-3))) - c * 4, ivec3(0), ivec3(3));
            vec3 then = (vec3(c * 4 + v + max(way, ivec3(0))) - o) * inv;
            float t = dist;
            int side = axis;
            for (int k = 0; k < 10; k++) {
                colour = menuData(n + v.y * 4 + v.z)[v.x];
                if (colour > 0) { dist = t; axis = side; return true; }
                side = then.x < then.y ? (then.x < then.z ? 0 : 2) : (then.y < then.z ? 1 : 2);
                t = then[side];
                then[side] += one[side];
                v[side] += way[side];
                if (v[side] < 0 || v[side] > 3) break;
            }
        }
        axis = next.x < next.y ? (next.x < next.z ? 0 : 2) : (next.y < next.z ? 1 : 2);
        dist = next[axis];
        if (dist >= end - 1e-3) return false;
        next[axis] += one[axis] * 4.0;
        c[axis] += way[axis];
    }
    return false;
}
// How the thing stands: turned around by the first two, then leaned to the side by the other two. lift: how far it is over its middle.
struct Pose { float c, s, lc, ls, lift, zoom; };
vec3 shopIn(vec3 v, Pose p) { v = vec3(v.x * p.c - v.z * p.s, v.y, v.x * p.s + v.z * p.c); return vec3(v.x * p.lc + v.y * p.ls, v.y * p.lc - v.x * p.ls, v.z); }
const vec3 SHOP_SUN = vec3(-0.46, 0.76, 0.46);
vec3 shopLight(vec3 base, float sun, float sky, vec3 more) {
    vec3 lit = pow(base, vec3(2.2)) * (vec3(1.0, 0.92, 0.80) * sun * 2.5 + vec3(0.72, 0.80, 1.0) * sky + more);
    return pow(lit / (1.0 + lit * 0.30) * 1.12, vec3(1.0 / 2.2));
}
bool shopHidden = false;      // only the shadow of the thing, with a bit of light on its edge
// One ray. The thing has its middle in 0, 0, 0 and cells of size 1. floor1: where the turntable is, 0 for none. wide: a pixel in cells.
vec4 shopSee(vec3 o, vec3 d, Pose p, float floor1, float round1, vec3 tint, float wide, bool shade, out bool edge) {
    edge = false;
    vec3 half1 = vec3(shopSize) * 2.0, a = shopIn(o - vec3(0.0, p.lift, 0.0), p) * p.zoom + half1, b = shopIn(d, p), sun = shopIn(SHOP_SUN, p), back = shopIn(vec3(0.75, 0.25, -0.6), p);
    float dist, no;
    int axis, colour, x1, x2;
    if (shopRay(a, b, dist, axis, colour)) {
        vec3 n = vec3(0.0), at = a + b * dist;
        n[axis] = -sign(b[axis]);
        float light = max(dot(n, sun), 0.0), open = 0.62 + 0.26 * dot(n, shopIn(vec3(0.0, 1.0, 0.0), p));
        if (shade) {
            ivec3 c = ivec3(floor(at - n * 0.01)), out1 = c + ivec3(n), u = axis == 0 ? ivec3(0, 1, 0) : ivec3(1, 0, 0), w = axis == 2 ? ivec3(0, 1, 0) : ivec3(0, 0, 1);
            vec2 in1 = vec2(dot(at - vec3(c), vec3(u)), dot(at - vec3(c), vec3(w))), much = abs(in1 - 0.5) + 0.5;
            float foot = wide * 0.5 / max(abs(b[axis]), 0.15);
            edge = any(lessThan(in1, vec2(foot))) || any(greaterThan(in1, vec2(1.0 - foot)));
            if (shopSolid(out1 + (in1.x < 0.5 ? -u : u))) open *= 1.0 - 0.40 * much.x;
            if (shopSolid(out1 + (in1.y < 0.5 ? -w : w))) open *= 1.0 - 0.40 * much.y;
            if (light > 0.0 && shopRay(at + n * 0.02, sun, no, x1, x2)) light = 0.0;
        }
        if (shopHidden) return vec4(shopLight(vec3(0.10, 0.11, 0.14), light * 0.10, open * 0.35, tint * max(dot(n, back), 0.0) * 0.30), 1.0);
        return vec4(shopLight(texelFetch(Sampler0, ivec2(colour, 254), 0).rgb, light, open, tint * max(dot(n, back), 0.0) * 1.1), 1.0);
    }
    if (floor1 >= 0.0) return vec4(0.0);
    // The turntable: a round plate of steel with a yellow and black edge.
    float t = (floor1 - o.y) / d.y;
    vec3 at = o + d * t;
    float r = length(at.xz), light = 1.0;
    vec3 c;
    if (t > 0.0 && r < round1) {
        vec2 g = vec2(at.x * p.c - at.z * p.s, at.x * p.s + at.z * p.c);
        float turn = atan(g.y, g.x) / 6.2831853 * 28.0;
        edge = abs(r - round1) < wide * 3.0 || abs(r - round1 * 0.86) < wide * 3.0 || abs(r - round1 * 0.80) < wide * 3.0;
        c = r > round1 * 0.86 ? (fract(turn + r * 0.03) < 0.5 ? SHOP_YELLOW : SHOP_BLACK) : r > round1 * 0.80 ? tint * 1.25 : mix(vec3(0.25, 0.26, 0.29), vec3(0.31, 0.32, 0.35), step(1.0, mod(floor(g.x / 14.0) + floor(g.y / 14.0), 2.0)));
        vec3 from = shopIn(at - vec3(0.0, p.lift, 0.0), p) * p.zoom + half1;
        if (shopRay(from, sun, no, x1, x2)) light = 0.0;
        if (r > round1 * 0.80 && r < round1 * 0.86) return vec4(min(c, vec3(1.0)), 1.0);
        return vec4(shopLight(c, light * 0.70, 0.55 - 0.25 * (1.0 - smoothstep(0.0, round1 * 0.8, r)), vec3(0.0)), 1.0);
    }
    // Its side.
    float A = dot(d.xz, d.xz), B = dot(o.xz, d.xz), C = dot(o.xz, o.xz) - round1 * round1, D = B * B - A * C;
    if (D <= 0.0) return vec4(0.0);
    t = (-B - sqrt(D)) / A;
    at = o + d * t;
    if (at.y > floor1 || at.y < floor1 - 9.0) return vec4(0.0);
    edge = at.y < floor1 - 9.0 + wide * 2.0;
    return vec4(shopLight(vec3(0.20, 0.21, 0.24), 0.35 * max(dot(vec3(at.x, 0.0, at.z) / round1, SHOP_SUN), 0.0) * 2.0, 0.5, vec3(0.0)), 1.0);
}
// at: cells from the middle, y up. pix: how many cells a pixel of the screen is.
vec4 shopThing(vec2 at, float pix, Pose p, float down, float floor1, float round1, vec3 tint, bool fine) {
    shopLoad(fine ? 0 : 1);
    if (!fine) p.zoom *= 0.5;
    const float FAR = 520.0;
    vec3 front = vec3(0.0, -sin(down), -cos(down)), up = vec3(0.0, cos(down), -sin(down)), eye = -front * FAR;
    bool edge, no;
    vec4 sum = vec4(0.0), one;
    if (fine) {
        one = shopSee(eye, normalize(front * FAR + vec3(at.x, 0.0, 0.0) + up * at.y), p, floor1, round1, tint, pix, true, edge);
        if (!edge && one.a > 0.0) return one;
        sum = one;
        for (int i = 0; i < 3; i++) {
            vec2 j = at + (i == 0 ? vec2(0.13, 0.37) : i == 1 ? vec2(-0.37, -0.13) : vec2(0.28, -0.28)) * pix;
            sum += shopSee(eye, normalize(front * FAR + vec3(j.x, 0.0, 0.0) + up * j.y), p, floor1, round1, tint, pix, true, no);
        }
    } else for (int i = 0; i < 4; i++) {
        if (i == 2 && (sum.a == 0.0 || sum.a == 2.0)) return sum * 0.5;       // no edge here, two rays are enough
        vec2 j = at + (i == 0 ? vec2(-0.125, 0.375) : i == 1 ? vec2(0.125, -0.375) : i == 2 ? vec2(0.375, 0.125) : vec2(-0.375, -0.125)) * pix;
        sum += shopSee(eye, normalize(front * FAR + vec3(j.x, 0.0, 0.0) + up * j.y), p, 0.0, 0.0, tint, pix, false, no);
    }
    return sum.a > 0.0 ? vec4(sum.rgb / sum.a, sum.a * 0.25) : vec4(0.0);
}
Pose shopPose(float turn, float lift) {
    float lean = radians(float(menuData(65286).b - 128));
    return Pose(cos(turn), sin(turn), cos(lean), sin(lean), lift, 1.0);
}
// ----- The city behind the big weapon: a sky in the colour of the page, and two rows of houses, some of them broken -----
vec3 shopCity(vec2 at, vec2 size, int i, float t) {
    vec3 low = i == 0 ? menuHex(0xFFB35C) : i == 1 ? menuHex(0xF2705A) : i == 2 ? menuHex(0xD9A8FF) : i == 3 ? menuHex(0xFFD27A) : i == 4 ? menuHex(0x9ED4FF) : menuHex(0xA8E08A);
    vec3 top = i == 0 ? menuHex(0x7A3F6E) : i == 1 ? menuHex(0x4A2150) : i == 2 ? menuHex(0x33246E) : i == 3 ? menuHex(0xB8663A) : i == 4 ? menuHex(0x2E62B8) : menuHex(0x2D7C74);
    float ground = size.y - 13.0;
    vec3 c = mix(top, low, floor(clamp(at.y / ground, 0.0, 1.0) * 12.0) / 12.0);
    vec2 p = floor(at);
    for (int row = 0; row < 2; row++) {
        float x = p.x + float(row) * 57.0 + 200.0, wide = row == 0 ? 15.0 : 21.0, n = floor(x / wide), in1 = x - n * wide, h = shopHash(n + float(row) * 31.0);
        float high = floor((row == 0 ? 0.42 : 0.16) * ground + h * (row == 0 ? 0.40 : 0.30) * ground);
        if (h > 0.55) high -= floor(shopHash(floor(in1 / 3.0) + n * 7.0) * 7.0);       // a broken roof
        if (in1 >= wide - (row == 0 ? 1.0 : 2.0)) high = 0.0;
        if (p.y >= ground - high) {
            c = mix(top * 0.55, low, row == 0 ? 0.38 : 0.12);
            vec2 w = vec2(mod(in1, 4.0), mod(ground - p.y, 5.0));
            float lit = shopHash(floor(in1 / 4.0) + 13.0 * floor((ground - p.y) / 5.0) + n * 3.7);
            if (w.x >= 1.0 && w.x < 3.0 && w.y >= 1.0 && w.y < 3.0 && in1 < wide - 3.0) c = lit > 0.62 ? mix(c, vec3(1.0, 0.86, 0.5), row == 0 ? 0.35 : 0.75) : c * 0.82;
        }
    }
    if (p.y >= ground) c = mix(menuHex(0x3A3B40), menuHex(0x2A2B2F), floor((p.y - ground) / 13.0 * 4.0) / 4.0);
    if (p.y == ground) c = menuHex(0x55565C);
    return c;
}
bool shopSpark(vec2 p, vec2 from, float s, out vec3 c) { // bits that fly after something good
    c = vec3(0.0);
    for (int k = 0; k < 22; k++) {
        float a = shopHash(float(k)) * 6.2831853, v = 30.0 + 70.0 * shopHash(float(k) + 40.0);
        vec2 at = from + vec2(cos(a), sin(a) * 0.6 - 0.5) * v * s + vec2(0.0, 90.0 * s * s);
        if (menuIn(floor(p), floor(at), vec2(k % 3 == 0 ? 3.0 : 2.0))) { c = k % 3 == 0 ? vec3(1.0) : k % 3 == 1 ? SHOP_YELLOW : vec3(0.45, 0.85, 0.32); return true; }
    }
    return false;
}
const vec2 SHOP_CARD[6] = vec2[6](vec2(39.0, 41.0), vec2(100.0, 62.0), vec2(203.0, 62.0), vec2(39.0, 62.0), vec2(49.0, 62.0), vec2(49.0, 41.0));
const vec2 SHOP_STAGE[4] = vec2[4](vec2(178.0, 64.0), vec2(281.0, 62.0), vec2(281.0, 127.0), vec2(178.0, 64.0)); // the last one is for the garage

bool shopDraw(vec2 at1, float unit, ivec3 what, ivec3 wide, vec2 step1, int green, int clicked, float s, float t, out vec4 color) {
    color = vec4(0.0);
    vec2 q = at1 * unit;
    bool opens = clicked == 15;
    ivec3 much = menuData(65532).rgb;
    vec2 size = vec2(float(much.r + 256 * much.g), float(much.b));
    int i = what.g, ink;
    if (what.r == 40) { // the page and its frame. q 12, 12 is the corner of the page. green: tab + 6 * tab before + 36 with money
        int now = green % 6, old = (green / 6) % 6;
        bool money = green >= 36;
        vec3 tint = mix(shopTint(old), shopTint(now), old == now ? 1.0 : smoothstep(0.0, 0.4, s));
        vec2 p = floor(q - 12.0) + 0.5, half1 = SHOP * 0.5, r = abs(p - half1) - half1;
        float d = max(r.x, r.y), round1 = 2.0 * (SHOP.x + SHOP.y), along = r.y > r.x ? (p.y < half1.y ? p.x : 2.0 * SHOP.x + SHOP.y - p.x) : (p.x > half1.x ? SHOP.x + p.y : round1 - p.y);
        along = floor(along / 2.0) * 2.0 / round1;
        float run = max(1.0 - fract(t * 0.14 - along) * 5.0, 0.0) + max(1.0 - fract(t * 0.14 - along + 0.5) * 5.0, 0.0);
        run = floor(run * 6.0) / 6.0;
        float hit = clicked != 14 ? exp(-s * 5.0) : 0.0;
        if (d < 0.0) {
            color = vec4(p.y < 15.0 ? menuHex(0x48494A) : p.y < 16.0 ? menuHex(0x6D6D6E) : p.y < 17.0 ? LINE : menuHex(0x313233), 1.0);
            vec2 g1 = q - 12.0;
            ink = menuText(g1, vec2(half1.x - float(wide.b) * menuSnap(1.5) * 0.5, 4.0), 1.5, ivec2(0), ivec2(wide.b, 5));
            if (ink > 0) color.rgb = vec3(ink == 1 ? 1.0 : 0.25);
            vec2 x = floor(g1 - vec2(384.0, 4.0));
            if (menuIn(x, vec2(0.0), vec2(8.0, 7.0)) && (x.x == x.y || x.x == x.y + 1.0 || x.x == 6.0 - x.y || x.x == 7.0 - x.y)) color.rgb = vec3(1.0);
            x = floor(g1 - vec2(302.0, 2.0));
            if (money && menuIn(x, vec2(0.0), vec2(76.0, 12.0))) {
                color.rgb = menuIn(x, vec2(1.0), vec2(74.0, 10.0)) ? menuHex(0x242526) : LINE;
                vec2 o = x - vec2(3.0, 2.0);
                if (menuIn(o, vec2(0.0), vec2(8.0)) && !((o.x == 0.0 || o.x == 7.0) && (o.y == 0.0 || o.y == 7.0)))
                    color.rgb = o.x == 0.0 || o.y == 7.0 || o.x == 7.0 ? menuHex(0xB4740F) : o.x >= 3.0 && o.x < 5.0 && o.y >= 2.0 && o.y < 6.0 ? menuHex(0xB4740F) : o.y == 0.0 || o.x == 1.0 ? menuHex(0xFFE58C) : menuHex(0xFFC42B);
            }
        } else if (d < 5.0) {
            vec3 c = d < 1.0 || d >= 4.0 ? LINE : mix(menuHex(0x48494A), tint, 0.25 + 0.75 * run);
            if (d > 1.0 && d < 2.0 && (p.y < 0.0 || p.x < 0.0)) c += 0.12;
            color = r.x > 3.0 && r.y > 3.0 ? vec4(0.0) : vec4(mix(c, vec3(1.0), hit * 0.5), 1.0);
        } else if (d < 12.0) color = vec4(mix(tint, vec3(1.0), 0.2), floor((13.0 - d) / 2.0) / 4.0 * (0.12 + 0.5 * run + 0.5 * hit));
        return true;
    }
    if (what.r == 41) { // a tab. green: 1 on, 2 was on. q 1, 3 is its corner
        bool on = (green & 1) == 1, was = (green & 2) == 2;
        float e = clicked == 0 ? menuOut(s / 0.25) : 1.0, m = on ? e : was ? 1.0 - e : 0.0;
        vec2 p = q - vec2(1.0, 3.0 - floor(m * 2.0 + 0.5));
        bool lit = m > 0.5;
        color = menuButton(p, size, menuHex(lit ? 0xD0D1D4 : 0x48494A), menuHex(lit ? 0xECEDEE : 0x6D6D6E), menuHex(lit ? 0x58585A : 0x313233), on && clicked == 0 ? floor(menuPress(s, true) * 3.0 + 0.5) : 0.0);
        float z = menuSnap(1.334);                       // make.py makes the tabs as wide as this needs
        if (z > 1.34) z = max(1.0, z * menuPixels - 1.0) / menuPixels;
        float from = size.x - 3.7 - float(wide.b) * (1.334 + z) * 0.5;
        ink = menuText(p, vec2(from, 6.0), z, ivec2(0), ivec2(wide.b, 5));
        if (ink == 1) color.rgb = lit ? LINE : vec3(1.0);
        else if (ink == 2 && !lit) color.rgb = vec3(0.12);
        if (m > 0.05 && menuIn(p, vec2(size.x * 0.5 * (1.0 - m), size.y), vec2(size.x * m, 2.0))) color = vec4(shopTint(i), 1.0);
        return true;
    }
    if (what.r == 42) { // a dark box. q 1, 1 is its corner
        color = logInset(q - 1.0, size);
        return true;
    }
    if (what.r == 43) { // the city behind something big. green: which colour. q 1, 1 is its corner
        vec2 p = q - 1.0;
        if (!menuIn(p, vec2(0.0), size)) return true;
        color = vec4(menuIn(p, vec2(1.0), size - 2.0) ? shopCity(p, size, green % 6, t) : LINE, 1.0);
        return true;
    }
    if (what.r == 44) { // an upgrade. green: level + 6 * most + 36 * button: 0 none, 1 it can be bought, 2 too expensive, 3 not here. q 1, 1 is its corner
        int level = green % 6, most = (green / 6) % 6, can = green / 36;
        bool me = clicked == 4 + i;
        vec2 p = q - 1.0;
        color = logInset(p, vec2(size.x - 48.0, size.y));
        for (int k = 0; k < most; k++) {
            vec2 o = floor(p - vec2(46.0 + 5.0 * float(k), 3.0));
            if (!menuIn(o, vec2(0.0), vec2(4.0, 6.0))) continue;
            bool lit = k < level;
            color.rgb = lit ? (o.y < 1.0 ? menuHex(0xFFE58C) : o.y > 4.0 ? menuHex(0xC98F14) : menuHex(0xFFC42B)) : menuHex(o.y < 1.0 ? 0x1A1B1C : 0x3A3B3D);
            if (k == level && can == 1) color.rgb = mix(color.rgb, vec3(0.40, 0.75, 0.30), 0.45 + 0.45 * sin(t * 4.0));
            if (k == level - 1 && me) color.rgb = mix(color.rgb, vec3(1.0), exp(-s * 5.0));
        }
        vec2 b = p - vec2(size.x - 46.0, 0.0), big = vec2(46.0, size.y);
        if (menuIn(b, vec2(0.0), big)) {
            float down = floor(menuPress(s, me) * 2.0 + 0.5);
            if (can == 0 || can == 3) color = logInset(b, big);
            else {
                vec3 face = menuHex(can == 1 ? 0x3C8527 : 0x48494A), light = menuHex(can == 1 ? 0x639D52 : 0x6D6D6E), low = menuHex(can == 1 ? 0x1D4D13 : 0x313233);
                color = vec4(!menuIn(b, vec2(1.0), big - 2.0) ? LINE : b.y >= big.y - 2.0 ? low : b.y < 2.0 || b.x < 2.0 || b.x >= big.x - 2.0 ? light : face, 1.0);
                if (me) color.rgb = mix(color.rgb, vec3(1.0), 0.6 * exp(-s * 7.0));
            }
        }
        if (clicked == 8 && s < 0.4 && can == 2) color.rgb = mix(color.rgb, vec3(0.92, 0.23, 0.25), 0.35 * (1.0 - s / 0.4));
        return true;
    }
    if (what.r == 45) { // a big button. green: 0 dark, 1 green, 2 yellow, 3 sure?, 4 red + 8 when it was clicked. q 1, 1 is its corner
        int look = green & 7;
        bool me = green >= 8;
        vec2 p = q - 1.0;
        float down = floor(menuPress(s, me) * 2.0 + 0.5);
        if (look == 0) color = menuButton(p, size, menuHex(0x3A3B3D), menuHex(0x48494A), menuHex(0x242526), 0.0);
        else if (look == 1) color = menuButton(p, size, menuHex(0x3C8527), menuHex(0x639D52), menuHex(0x1D4D13), down);
        else if (look == 4) color = menuButton(p, size, menuHex(0xC33B34), menuHex(0xE0695F), menuHex(0x7A1F1B), down);
        else color = menuButton(p, size, menuHex(0xFFC42B), menuHex(0xFFE58C), menuHex(0xB4740F), down);
        if (color.a <= 0.0) return true;
        bool face = menuIn(p, vec2(2.0, 2.0 + down), vec2(size.x - 4.0, size.y - 7.0));
        if (look == 3 && menuIn(p, vec2(2.0), vec2(size.x - 4.0, size.y - 6.0)) && (p.x < 26.0 || p.x >= size.x - 26.0) && shopStripe(floor(p.x) + floor(p.y) - floor(t * 14.0))) color.rgb = SHOP_BLACK;
        if (look == 1 && face) {
            float x = p.x + floor((p.y - 2.0) / 2.0) * 2.0 - floor(mod(t * 0.45, 2.4) * 220.0 / 4.0) * 4.0 + 40.0;
            if (x > 0.0 && x < 14.0) color.rgb = mix(color.rgb, vec3(1.0), 0.22);
        }
        if (me) color.rgb = mix(color.rgb, vec3(1.0), 0.45 * exp(-s * 6.0));
        return true;
    }
    if (what.r == 46) { // a part of a page, on the left. green: 1 on, 2 was on. q 1, 1 is its corner
        bool on = (green & 1) == 1, was = (green & 2) == 2;
        float e = clicked == 9 ? menuOut(s / 0.25) : 1.0, m = on ? e : was ? 1.0 - e : 0.0;
        vec2 p = q - 1.0;
        color = menuButton(p, size, menuHex(on ? 0xD0D1D4 : 0x48494A), menuHex(on ? 0xECEDEE : 0x6D6D6E), menuHex(on ? 0x58585A : 0x313233), on && clicked == 9 ? floor(menuPress(s, true) * 3.0 + 0.5) : 0.0);
        if (menuIn(p, vec2(2.0, 2.0), vec2(3.0, (size.y - 7.0) * m))) color.rgb = shopTint(i);
        return true;
    }
    if (what.r == 47) { // a quest. green: how far of 40 + 41 * (0 open, 1 ready, 2 paid). wide.b: its colour. q 1, 1 is its corner
        int state = green / 41;
        float far = float(green % 41) / 40.0, m = opens || clicked == 0 || clicked == 9 ? menuOut((s - 0.10 - 0.06 * float(i)) / 0.5) : 1.0;
        vec3 c = wide.b == 0 ? menuHex(0xE8503F) : wide.b == 1 ? menuHex(0x2FBFB0) : wide.b == 2 ? menuHex(0x4E9BFF) : menuHex(0xFFC42B);
        vec2 p = q - 1.0;
        color = logInset(p, size);
        if (color.a <= 0.0) return true;
        if (state == 1 && !menuIn(p, vec2(1.0), size - 2.0)) color.rgb = mix(SHOP_YELLOW, vec3(1.0), 0.3 + 0.3 * sin(t * 4.0));
        if (menuIn(p, vec2(2.0), vec2(34.0, size.y - 4.0))) color.rgb = mix(c * 0.85, c * 0.40, floor((p.y - 2.0) / (size.y - 4.0) * 6.0) / 6.0);
        vec2 b = floor(p - vec2(42.0, 16.0));
        if (menuIn(b, vec2(0.0), vec2(160.0, 10.0))) {
            color.rgb = menuIn(b, vec2(1.0), vec2(158.0, 8.0)) ? menuHex(0x3A3B3D) : LINE;
            if (menuIn(b, vec2(1.0), vec2(158.0 * far * m, 8.0))) {
                vec3 f = state == 0 ? c * 0.85 : menuHex(0x479A2E);
                float shine = b.x + b.y - floor(mod(t * 0.4, 2.6) * 40.0) * 4.0;
                color.rgb = b.y < 2.0 ? mix(f, vec3(1.0), 0.35) : b.y > 7.0 ? f * 0.72 : f;
                if (shine > 0.0 && shine < 10.0) color.rgb = mix(color.rgb, vec3(1.0), 0.25);
            }
        }
        b = p - vec2(size.x - 66.0, 3.0);
        vec4 btn = state == 1 ? menuButton(b, vec2(62.0, size.y - 6.0), menuHex(0x3C8527), menuHex(0x639D52), menuHex(0x1D4D13), 0.0) : vec4(0.0);
        if (btn.a > 0.0) color = btn;
        return true;
    }
    if (what.r == 48) { // something in the store. wide.b: its colour. green: 1 clicked. q 1, 1 is its corner
        vec3 c = wide.b == 0 ? menuHex(0xFFB52E) : wide.b == 1 ? menuHex(0xB06BFF) : menuHex(0x4AA3FF);
        vec2 p = q - 1.0;
        color = menuButton(p, size, menuHex(0x48494A), menuHex(0x6D6D6E), menuHex(0x313233), 0.0);
        if (color.a <= 0.0) return true;
        vec2 w = p - 3.0, in1 = vec2(size.x - 6.0, size.y - 22.0);
        if (menuIn(w, vec2(0.0), in1)) {
            vec2 o = floor(w / 2.0) * 2.0 - in1 * vec2(0.5, 0.55);
            float ray = fract(atan(o.y, o.x) / 6.2831853 * 12.0 + t * 0.10);
            color.rgb = mix(mix(c * 0.95, c * 0.38, clamp(floor(length(o) / 6.0) * 6.0 / 46.0, 0.0, 1.0)), vec3(1.0), ray < 0.5 ? 0.10 : 0.0);
            if (w.y < 1.0 || w.x < 1.0) color.rgb = mix(color.rgb, LINE, 0.8);
        }
        return true;
    }
    if (what.r == 49) { // the first page of all, only a sign with one button. Its colour is white, so it knows nothing. q 2, 2 is its corner
        vec2 p = q - 2.0, r = abs(p - size * 0.5) - size * 0.5;
        float d = max(r.x, r.y);
        if (d >= 0.0) { color = d < 2.0 && !(r.x > 1.0 && r.y > 1.0) ? vec4(shopTint(0), 1.0) : vec4(0.0); return true; }
        color = vec4(d >= -1.0 ? LINE : menuHex(0x313233), 1.0);
        if (p.y >= size.y - 7.0 && d < -1.0) color.rgb = shopStripe(floor(p.x) + floor(p.y) + floor(t * 6.0)) ? SHOP_YELLOW : SHOP_BLACK;
        ink = menuText(p, vec2(12.0, 8.0), 3.0, ivec2(0), ivec2(wide.b, 5));
        if (ink > 0) color.rgb = vec3(ink == 1 ? 1.0 : 0.12);
        if (menuText(p, vec2(12.0, 28.0), 1.0, ivec2(0, 8), ivec2(120, 5)) == 1) color.rgb = vec3(0.79);
        vec2 b = p - vec2(160.0, 8.0);
        vec4 face = menuButton(b, vec2(130.0, 26.0), menuHex(0x3C8527), menuHex(0x639D52), menuHex(0x1D4D13), 0.0);
        if (face.a > 0.0) {
            color = face;
            float x = b.x + floor((b.y - 2.0) / 2.0) * 2.0 - floor(mod(t * 0.45, 2.4) * 170.0 / 4.0) * 4.0 + 40.0;
            if (x > 0.0 && x < 14.0 && menuIn(b, vec2(2.0), vec2(126.0, 19.0))) color.rgb = mix(color.rgb, vec3(1.0), 0.22);
            ink = menuText(b, vec2(65.0 - 9.5 * menuSnap(2.5), 5.0), 2.5, ivec2(0, 16), ivec2(20, 5));
            if (ink > 0) color.rgb = ink == 1 ? vec3(1.0) : menuHex(0x143A0C);
        }
        return true;
    }
    if (what.r == 51) { // how good something is, in the garage. green: 0 to 10. q 1, 1 is its corner
        vec2 p = q - 1.0;
        color = logInset(p, size);
        float far = float(green) * (opens || clicked <= 1 ? menuOut((s - 0.08 - 0.06 * float(i)) / 0.45) : 1.0);
        for (int k = 0; k < 10; k++) {
            vec2 o = floor(p - vec2(65.0 + 11.0 * float(k), 3.0));
            if (menuIn(o, vec2(0.0), vec2(9.0, 6.0))) color.rgb = float(k) + 0.5 < far ? (o.y < 1.0 ? menuHex(0xFFE58C) : o.y > 4.0 ? menuHex(0xC98F14) : menuHex(0xFFC42B)) : menuHex(o.y < 1.0 ? 0x1A1B1C : 0x3A3B3D);
        }
        return true;
    }
    if (what.r != 50) return true;
    // ----- Something that turns. green: 1 a weapon in the list, 2 on the stage, 3 a small one alone, 0 the light one behind it. The rest is said there -----
    int mode = green & 3;
    vec2 reach = vec2(menuData(65286).rg);
    float px = step1.x / 256.0;                      // a pixel of the screen, for a picture of size 1
    if (mode == 0) { // a weapon in the list. green: 4 on, 8 was on, 16 * (0 for sale, 1 bought, 2 in use, 3 locked), 64 too expensive, 128 only its shadow. wide.b: the shape. q 1, 1 is its corner
        bool on = (green & 4) != 0, was = (green & 8) != 0, poor = (green & 64) != 0;
        int state = (green >> 4) & 3;
        size = SHOP_CARD[wide.b];
        unit = max(size.x, size.y) + 4.0;
        q = at1 * unit;
        menuPixels = floor(256.0 / step1.x + 0.5) / unit;
        float e = clicked == 1 ? menuOut(s / 0.2) : 1.0, m = on ? e : was && clicked == 1 ? 1.0 - e : 0.0;
        float come = opens || clicked == 0 ? menuBack((s - 0.05 - 0.025 * float(i)) / 0.35) : 1.0;
        vec2 p = q - 2.0;
        if (!menuIn(p, vec2(-2.0), size + 4.0)) return true;
        vec3 mark = mix(shopTint(what.b), vec3(1.0), 0.15);
        if (!menuIn(p, vec2(0.0), size)) { color = vec4(mark, m); return true; }
        color = menuButton(p, size, menuHex(0x48494A), menuHex(0x6D6D6E), menuHex(0x313233), 0.0);
        if (m > 0.5) color = menuButton(p, size, menuHex(0xD0D1D4), menuHex(0xECEDEE), menuHex(0x58585A), 0.0);
        vec2 w = floor(p - 3.0), in1 = vec2(size.x - 6.0, size.y - (wide.b == 0 || wide.b == 5 ? 17.0 : wide.b == 3 || wide.b == 4 ? 25.0 : 19.0));
        if (menuIn(p - 3.0, vec2(0.0), in1)) {
            shopHidden = (green & 128) != 0;
            vec3 hi = shopHidden ? menuHex(0x5A5E68) : state == 3 ? menuHex(0x2B2C2F) : state == 2 ? menuHex(0x6BBF4B) : state == 1 ? menuHex(0x5E7F96) : menuHex(0x6E7480), lo = shopHidden ? menuHex(0x34373F) : state == 3 ? menuHex(0x1D1E20) : state == 2 ? menuHex(0x2F6A22) : state == 1 ? menuHex(0x2E4454) : menuHex(0x383C45);
            color.rgb = mix(hi, lo, floor(w.y / in1.y * 6.0) / 6.0);
            if (w.y < 1.0 || w.x < 1.0) color.rgb *= 0.6;
            float zoom = min((in1.x * 0.5 - 1.0) / reach.x, (in1.y * 0.5 - 1.0) / (reach.y + reach.x * 0.22)) * (wide.b == 1 ? 1.12 : wide.b == 2 ? 0.92 : 1.0) * max(come, 0.0);
            // The one that is chosen turns all the way round, the others only a bit from side to side.
            float turn = m > 0.5 ? 0.9 + 1.5707963 + t * 1.2566371 : 0.9 + 1.5707963 + 0.35 * sin(t * 0.6283185 * 2.0 + float(i) * 0.7);
            vec2 a = (p - 3.0 - in1 * vec2(0.5, 0.5)) * vec2(1.0, -1.0) / max(zoom, 0.01);
            vec4 thing = zoom <= 0.01 ? vec4(0.0) : shopThing(a, px * unit / zoom, shopPose(turn, 0.0), 0.38, 0.0, 0.0, vec3(0.25), false);
            if (state == 3 && !shopHidden) thing.rgb = mix(thing.rgb * 0.30, vec3(0.10, 0.11, 0.13), 0.35);
            color.rgb = mix(color.rgb, thing.rgb, thing.a);
        }
        if (state == 3 && (green & 128) != 0) { // a crown before how many it needs
            ivec2 o = ivec2(floor(p - (size.x < 50.0 ? vec2(7.0, size.y - 12.0) : vec2(6.0))));
            if (o.x >= 0 && o.x < 9 && o.y >= 0 && o.y < 6) {
                int k = abs(o.x - 4);
                if (o.y > 3 ? k < 4 : o.y > 1 || (o.y == 1 ? k != 2 : k == 0 || k == 4)) color.rgb = o.y < 2 ? menuHex(0xFFE58C) : o.y > 4 ? menuHex(0xC98F14) : SHOP_YELLOW;
            }
        } else if (state == 3) { // a lock before the level
            vec2 o = floor(p - (size.x < 50.0 ? vec2(4.0, size.y - 13.0) : vec2(6.0)));
            if (menuIn(o, vec2(0.0), vec2(7.0, 8.0))) {
                bool bow = o.y < 4.0 && o.x >= 1.0 && o.x < 6.0 && (o.y < 1.0 ? o.x >= 2.0 && o.x < 5.0 : o.x == 1.0 || o.x == 5.0);
                if (o.y >= 4.0 || (o.y == 3.0 && (o.x == 1.0 || o.x == 5.0))) color.rgb = o.x == 3.0 && o.y >= 5.0 && o.y < 7.0 ? menuHex(0x7A4A08) : SHOP_YELLOW;
                else if (bow) color.rgb = menuHex(m > 0.5 ? 0x6D6D6E : 0xC9CAD0);
            }
        }
        if (on && (clicked == 2 || clicked == 3)) color.rgb = mix(color.rgb, vec3(1.0), 0.5 * exp(-s * 5.0));
        return true;
    }
    if (mode == 1) { // on the stage. green: 4 it leaves, 8 * shape, 32 locked, 64 the next one comes from the left, 128 only its shadow. q 1, 1 is the corner of the stage
        bool old = (green & 4) != 0, locked = (green & 32) != 0;
        int shape = (green >> 3) & 3;
        size = SHOP_STAGE[shape];
        unit = size.x + 2.0;
        vec2 p = at1 * unit - 1.0;
        if (!menuIn(p, vec2(1.0), size - 2.0) || (old && s > 0.28)) return true;
        vec2 mid = shape == 0 ? vec2(100.0, 34.0) : shape == 1 ? vec2(200.0, 30.0) : shape == 2 ? vec2(180.0, 68.0) : vec2(122.0, 31.0), room = shape == 3 ? vec2(52.0, 27.0) : shape == 0 ? vec2(62.0, 21.0) : shape == 1 ? vec2(66.0, 24.0) : vec2(92.0, 40.0);
        float zoom = min(room.x / reach.x, room.y / (reach.y + reach.x * 0.10)), late = s - (opens || clicked == 0 ? 0.15 : 0.04), lift = 5.0 + 2.0 * sin(t * 1.5707963), more = 0.0;
        bool comes = opens || clicked <= 1 || clicked == 9;
        float drop1 = clicked == 0 || clicked == 1 || clicked == 9 || opens ? clamp(late / 0.30, 0.0, 1.0) : 1.0, way = (green & 64) != 0 ? -1.0 : 1.0;
        if (old) { mid.x -= way * s * s * 2600.0; more = -s * 6.0; }
        else if (comes) { mid.x += way * (1.0 - menuOut(late / 0.32)) * size.x * 0.8; more = way * (1.0 - menuOut(late / 0.6)) * 3.0; }
        if (clicked == 2 || clicked == 3) { lift += 26.0 * exp(-s * 3.5) * abs(sin(s * 7.0)); more = (1.0 - menuOut(s / 0.9)) * -6.2831853; }
        float turn = t * 0.6283185, pit = shape == 1 ? 0.20 : 0.27;
        turn += 0.35 * sin(2.0 * turn) + 0.4 + more;
        vec2 a = (p - mid) * vec2(1.0, -1.0) / zoom;
        shopHidden = (green & 128) != 0;
        vec4 thing = shopThing(a, px * unit / zoom, shopPose(turn, lift), pit, -reach.y - 5.0, max(reach.x * 1.02, 58.0), shopTint(shape == 0 || shape == 3 ? what.b : 5), true);
        if (locked && !shopHidden) thing.rgb = mix(vec3(dot(thing.rgb, vec3(0.3, 0.6, 0.1))), thing.rgb, 0.25) * 0.55;
        color = thing;
        vec3 bit;
        if (clicked == 2 && !old && s < 0.9 && shopSpark(p, mid, s, bit)) color = vec4(bit, 1.0);
        return true;
    }
    // A small one alone, for the tabs, the quests and the store. green: 4 it is chosen, 8 it is far, 16 it turns all the way round, 64 nothing is there, so only its shadow
    vec2 a = (at1 - 0.5) * vec2(2.0, -2.0);
    float zoom = min(0.94 / reach.x, 0.84 / (reach.y + reach.x * 0.22)), turn = 0.9 + ((green & 32) != 0 ? 0.0 : 1.5707963) + ((green & 16) != 0 ? t * 1.2566371 : 0.35 * sin(t * 1.2566371 + reach.x));
    if ((green & 4) != 0 && clicked == 0) turn += (1.0 - menuOut(s / 0.6)) * -6.2831853;
    if (opens || (clicked == 9 && (green & 8) == 0)) zoom *= max(menuBack((s - 0.1) / 0.35), 0.01);
    if (any(greaterThan(abs(a), vec2(1.0)))) return true;
    color = shopThing(a / zoom, px * 2.0 / zoom, shopPose(turn, 0.0), 0.38, 0.0, 0.0, vec3(0.25), false);
    if ((green & 64) != 0) color.rgb = vec3(dot(color.rgb, vec3(0.3, 0.6, 0.1))) * 0.35;
    return true;
}
// ----- end of SHOP -----
