// ===== CITY MENU: the menu at the squares of the lobby. Made by tools/citymenu/make.py in BoomCity-pack, change it there (menu.glsl) =====
// A picture with a secret pixel in its last corner is not drawn as a picture. This draws it, in every frame again.
// Next to that pixel stand what it is, which city or button, how many people, and how wide it is on the page.
// The colour of the text is no colour. It says what happened last, see CityPage.java in BoomVoxels:
//   red + 240 * (blue / 16) = when, in ticks of the world modulo 2400.   green = city + 5 * city before, + 25 for the small pictures
//   blue % 16 = what was clicked: 0 to 4 a city, 5 how hard, 6 how many, 7 play, 14 nothing, 15 the menu opens
#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
const vec3 LINE = vec3(0.118, 0.118, 0.122);
const vec3 SHOP_YELLOW = vec3(1.0, 0.76, 0.16), SHOP_BLACK = vec3(0.09, 0.09, 0.10);
vec3 menuCity(int i) {
    return i == 0 ? vec3(.424, .765, .286) : i == 1 ? vec3(.306, .608, 1.) : i == 2 ? vec3(1., .769, .169) : i == 3 ? vec3(1., .475, .102) : vec3(.918, .231, .306);
}
vec3 menuHex(int c) { return vec3(float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)) / 255.0; }
float menuOut(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - p * p * p; }
float menuBack(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 2.4 * p * p * p + 1.4 * p * p; }
bool menuIn(vec2 q, vec2 a, vec2 size) { return all(greaterThanEqual(q, a)) && all(lessThan(q, a + size)); }
// The pictures are 256 x 256 in pack/, but most of that is empty. tools/pack_small.py makes them smaller in the finished pack: the rows from the top until the last one with
// something in it, and the last two rows, pixel after pixel in a square of n x n. text.vsh says where that is in the texture. p: the place in the 256 x 256.
// QUICK TO BUILD: whenever this shader changes, the game of every player stands still until the graphics card has built it again. Card drivers write out every function at every
// place that calls it, and every loop as often as it runs. So: call what is big from ONE place (menuText, sceneRay, sceneDraw), and write loops with menuMany(),
// which is the number itself, but the driver cannot know that. tools/citymenu/shader_check.py says how big the shader gets, and if the pages still look the same.
int menuMany(int n) { return n + min(menuBox.z, 0); }
vec4 menuTexel(ivec2 p) {
    int n = menuBox.z, all = n * n, i = p.y * 256 + p.x;
    bool none = i < 65024 && i >= all;
    if (i >= 65024) i += all - 65536;
    int y = int((float(i) + 0.5) / float(n));
    vec4 c = texelFetch(Sampler0, menuBox.xy + ivec2(i - y * n, y), 0);
    return none ? vec4(0.0) : c;
}
// Letters and signs: size pixels of the texture from its pixel from, with o as the corner on the page and z on the page for one pixel. Both snap to the pixels of the
// screen, so every line of a letter is equally wide. 1 on a letter, 2 on the shadow of one, which is one pixel to the right and lower, 0 beside it.
float menuPixels = 1.0; // pixels of the screen for 1 on the page
float menuSnap(float z) { return max(1.0, floor(z * menuPixels + 0.49)) / menuPixels; }
int menuText(vec2 q, vec2 o, float z, ivec2 from, ivec2 size) {
    q = (q - floor(o * menuPixels + 0.49) / menuPixels) / menuSnap(z);
    for (int k = 1; k <= menuMany(2); k++) {
        ivec2 t = ivec2(floor(q));
        if (all(greaterThanEqual(t, ivec2(0))) && all(lessThan(t, size)) && menuTexel(from + t).a > 0.05) return k;
        q -= 1.0;
    }
    return 0;
}
// A page does not draw its words itself, it only says what they are. menuDraw looks at the picture for all of them in one place, see QUICK TO BUILD.
// The words that come first win. ink1 is the colour of the letters and ink2 that of the shadow, both with how much of it. The last words can come again more often, each askStep further.
bool wordsOnly = false; // nothing is there beside the words
int asks = 0, askMore = 0;
vec2 askQ[3], askO[3], askStep = vec2(0.0);
float askZ[3];
ivec4 askBox[3]; // from and size
vec4 askInk1[3], askInk2[3];
void ask(vec2 q, vec2 o, float z, ivec2 from, ivec2 size, vec4 ink1, vec4 ink2) {
    askQ[asks] = q; askO[asks] = o; askZ[asks] = z; askBox[asks] = ivec4(from, size); askInk1[asks] = ink1; askInk2[asks] = ink2;
    asks++;
}
vec4 askDraw() {
    for (int k = 0; k < menuMany(asks + askMore); k++) {
        int i = min(k, asks - 1), ink = menuText(askQ[i], askO[i] + askStep * float(k - i), askZ[i], askBox[i].xy, askBox[i].zw);
        vec4 c = ink == 1 ? askInk1[i] : askInk2[i];
        if (ink > 0 && c.a > 0.0) return c;
    }
    return vec4(0.0);
}
// ----- The cities, and the things that turn in the shop. Such a picture is no picture but many small blocks, a city of 160 x 160 cells or a weapon, see city.py and
// tools/shop/gear.py for what each pixel means. A ray walks through it for every pixel on the screen, in every frame again, so it is sharp in every window and turns as
// smoothly as the game runs. A page calls sceneCity or sceneThing, which only write down what there is to see, and menuDraw draws it with sceneDraw. -----
ivec4 menuData(int i) { return ivec4(menuTexel(ivec2(i & 255, i >> 8)) * 255.0 + 0.5); }
int sceneColumns, sceneLists, sceneBricks; // where in the picture what stands
ivec3 sceneSize;                           // in bricks of 4 x 4 x 4 cells
int sceneBrick(ivec3 c) { // the number of the brick in this place, 0 is air
    ivec4 column = menuData(sceneColumns + c.z * sceneSize.x + c.x);
    if (c.y >= column.b) return 0;
    int k = column.r + 256 * column.g + c.y;
    ivec4 two = menuData(sceneLists + (k >> 1));
    return (k & 1) == 0 ? two.r + 256 * two.g : two.b + 256 * two.a;
}
bool sceneSolid(ivec3 c) {
    if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, sceneSize * 4))) return false;
    int n = sceneBrick(c >> 2);
    return n > 0 && menuData(sceneBricks + n * 16 - 16 + (c.y & 3) * 4 + (c.z & 3))[c.x & 3] > 0;
}
int sceneSide(vec3 v) { return v.x < v.y ? (v.x < v.z ? 0 : 2) : (v.y < v.z ? 1 : 2); }
// axis: through which side the ray came, 0 x, 1 y, 2 z. It starts at o and d has a length of 1.
bool sceneRay(vec3 o, vec3 d, out float dist, out int axis, out int colour) {
    d = mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5)));
    vec3 inv = 1.0 / d, size = vec3(sceneSize * 4), a = -o * inv, b = (size - o) * inv, near = min(a, b), far = max(a, b);
    dist = max(max(near.x, near.y), max(near.z, 0.0));
    float end = min(far.x, min(far.y, far.z));
    axis = near.x == dist ? 0 : near.y == dist ? 1 : 2;
    colour = 0;
    if (dist >= end) return false;
    ivec3 way = ivec3(sign(d)), c = clamp(ivec3(floor((o + d * (dist + 1e-3)) * 0.25)), ivec3(0), sceneSize - 1);
    vec3 one = abs(inv), next = (vec3(c + max(way, ivec3(0))) * 4.0 - o) * inv;
    for (int i = 0; i < menuMany(110); i++) {
        int n = sceneBrick(c);
        if (n > 0) {
            n = sceneBricks + n * 16 - 16;
            ivec3 v = clamp(ivec3(floor(o + d * (dist + 1e-3))) - c * 4, ivec3(0), ivec3(3));
            vec3 then = (vec3(c * 4 + v + max(way, ivec3(0))) - o) * inv;
            float t = dist;
            int side = axis;
            for (int k = 0; k < menuMany(10); k++) {
                colour = menuData(n + v.y * 4 + v.z)[v.x];
                if (colour > 0) { dist = t; axis = side; return true; }
                side = sceneSide(then);
                vec3 along = vec3(equal(ivec3(side), ivec3(0, 1, 2)));
                t = dot(then, along);
                then += one * along;
                v += way * ivec3(along);
                if (any(notEqual(v, v & 3))) break;
            }
        }
        axis = sceneSide(next);
        vec3 along = vec3(equal(ivec3(axis), ivec3(0, 1, 2)));
        dist = dot(next, along);
        if (dist >= end - 1e-3) return false;
        next += one * along * 4.0;
        c += way * ivec3(along);
    }
    return false;
}
// How the thing stands: turned around by the first two, then leaned to the side by the other two. lift: how far it is over its middle.
struct Pose { float c, s, lc, ls, lift, zoom; };
vec3 shopIn(vec3 v, Pose p) { v = vec3(v.x * p.c - v.z * p.s, v.y, v.x * p.s + v.z * p.c); return vec3(v.x * p.lc + v.y * p.ls, v.y * p.lc - v.x * p.ls, v.z); }
const vec3 SHOP_SUN = vec3(-0.46, 0.76, 0.46);
int sceneKind = 0;            // 0 nothing to see, 1 a city, 2 a small thing, without shadows, 3 a big one
int sceneLook = 0;            // 0 as it is, 1 over what is already there, 2 the same but dark, 3 a dark one on the stage, 4 grey
float sceneAlpha = 1.0;
bool shopHidden = false;      // only the shadow of the thing, with a bit of light on its edge
Pose scenePose;
int sceneTown;
vec2 sceneAt, scenePix;       // where this pixel is, and how big it is
vec3 sceneEye, sceneFront, sceneRight, sceneUp, sceneTint; // sceneFront is as long as the way to the picture
float sceneFloor, sceneRound, sceneWide;
// at: where on the picture, from -1 to 1 in x, y up. step1: how much of that one pixel on the screen is. angle: how far it is turned.
void sceneCity(vec2 at, vec2 step1, int city, float angle) {
    ivec3 head = menuData(65024).rgb;
    sceneKind = 1; sceneTown = city;
    sceneColumns = 0; sceneLists = 1600; sceneBricks = head.r + 256 * head.g; sceneSize = ivec3(40, head.b, 40);
    float cell = city == 0 ? 1.0 : city == 1 ? 1.5 : float(city), aim = city == 0 ? 47.0 : city == 1 ? 26.0 : city == 2 ? 17.0 : city == 3 ? 11.0 : 8.0;
    vec3 eye = vec3(cos(angle) * 312.0, 163.0 + 25.0 / cell, sin(angle) * 312.0), front = normalize(vec3(0.0, aim, 0.0) - eye), right = normalize(vec3(-front.z, 0.0, front.x));
    const float K = 0.3541186; // tan of half of 39 degrees
    sceneEye = eye; sceneFront = front; sceneRight = right; sceneUp = cross(right, front);
    sceneAt = at * K; scenePix = step1 * K; sceneWide = step1.x * K;
    scenePose = Pose(1.0, 0.0, 1.0, 0.0, float(head.b * 2), 1.0);
    sceneFloor = 0.0; sceneRound = 0.0; sceneTint = vec3(0.0);
}
// at: cells from the middle, y up. pix: how many cells a pixel of the screen is. floor1: where the turntable is, 0 for none. fine: with shadows, or a small one in bigger cells
void sceneThing(vec2 at, float pix, Pose p, float down, float floor1, float round1, vec3 tint, bool fine) {
    int level = fine ? 65280 : 65283;
    ivec3 a = menuData(level).rgb, b = menuData(level + 1).rgb, c = menuData(level + 2).rgb;
    sceneKind = fine ? 3 : 2;
    sceneColumns = a.r + 256 * a.g; sceneLists = b.r + 256 * b.g; sceneBricks = c.r + 256 * c.g; sceneSize = ivec3(a.b, b.b, c.b);
    if (!fine) p.zoom *= 0.5;
    sceneFront = vec3(0.0, -sin(down), -cos(down)) * 520.0; sceneRight = vec3(1.0, 0.0, 0.0); sceneUp = vec3(0.0, cos(down), -sin(down)); sceneEye = -sceneFront;
    sceneAt = at; scenePix = vec2(pix); sceneWide = pix;
    scenePose = p; sceneFloor = floor1; sceneRound = round1; sceneTint = tint;
}
// near: how far the last ray through this pixel went in a city, through which side, how much sun and how open it was there. What is close to that has the same light.
vec4 sceneNear = vec4(-9.0);
// One ray. The thing has its middle in 0, 0, 0 and cells of size 1. edge: whether the border of a cell runs through this pixel.
vec4 sceneSee(vec3 o, vec3 d, out bool edge) {
    edge = false;
    Pose p = scenePose;
    bool city = sceneKind == 1, plate = false, dark = false;
    vec3 half1 = vec3(sceneSize) * 2.0, a = shopIn(o - vec3(0.0, p.lift, 0.0), p) * p.zoom + half1, b = shopIn(d, p), sun = city ? normalize(vec3(0.62, 0.78, 0.38)) : shopIn(SHOP_SUN, p);
    vec3 c = vec3(0.0);
    float light = 0.0, open = 0.0, back = 0.0, r = 0.0;
    // The first time it looks what is there, the second time from there to the sun
    for (int i = 0; i < menuMany(2); i++) {
        float dist;
        int axis, colour;
        bool hit = sceneRay(a, b, dist, axis, colour);
        if (i == 1) { if (hit) light = 0.0; break; }
        if (hit) {
            dark = shopHidden;
            c = dark ? vec3(0.10, 0.11, 0.14) : menuTexel(ivec2(colour, 254)).rgb;
            if (city && abs(dist - sceneNear.x) <= 2.0 && float(axis) == sceneNear.y) { light = sceneNear.z; open = sceneNear.w; break; }
            sceneNear.xy = vec2(dist, float(axis));
            vec3 n = -sign(b) * vec3(equal(ivec3(axis), ivec3(0, 1, 2))), at = a + b * dist;
            light = max(dot(n, sun), 0.0);
            open = city ? mix(0.72, 1.0, clamp(at.y / 26.0 + 0.25, 0.0, 1.0)) * (n.y > 0.5 ? 0.85 : axis == 0 ? 0.62 : 0.52) : 0.62 + 0.26 * dot(n, shopIn(vec3(0.0, 1.0, 0.0), p));
            back = max(dot(n, shopIn(vec3(0.75, 0.25, -0.6), p)), 0.0);
            if (sceneKind == 2) break;
            ivec3 cell = ivec3(floor(at - n * 0.01)), u = axis == 0 ? ivec3(0, 1, 0) : ivec3(1, 0, 0), w = axis == 2 ? ivec3(0, 1, 0) : ivec3(0, 0, 1);
            vec2 in1 = vec2(dot(at - vec3(cell), vec3(u)), dot(at - vec3(cell), vec3(w)));
            float foot = sceneWide * (city ? dist : 1.0) * 0.5 / max(dot(abs(b), abs(n)), 0.15);
            edge = any(lessThan(in1, vec2(foot))) || any(greaterThan(in1, vec2(1.0 - foot)));
            // Corners and the foot of a wall are darker. Only the side of the cell that is closest is looked at.
            for (int k = 0; k < menuMany(2); k++) {
                float where = k == 0 ? in1.x : in1.y;
                if (sceneSolid(cell + ivec3(n) + (k == 0 ? u : w) * (where < 0.5 ? -1 : 1))) open *= 1.0 - (city ? 0.42 : 0.40) * (abs(where - 0.5) + 0.5);
            }
            if (light <= 0.0) break;
            a = at + n * 0.02;
        } else {
            if (sceneFloor >= 0.0) return vec4(0.0);
            // The turntable: a round plate of steel with a yellow and black edge.
            float t = (sceneFloor - o.y) / d.y, wide = sceneWide;
            vec3 at = o + d * t;
            r = length(at.xz);
            light = 1.0;
            if (t <= 0.0 || r >= sceneRound) {
                // Its side.
                float A = dot(d.xz, d.xz), B = dot(o.xz, d.xz), C = dot(o.xz, o.xz) - sceneRound * sceneRound, D = B * B - A * C;
                if (D <= 0.0) return vec4(0.0);
                at = o + d * ((-B - sqrt(D)) / A);
                if (at.y > sceneFloor || at.y < sceneFloor - 9.0) return vec4(0.0);
                edge = at.y < sceneFloor - 9.0 + wide * 2.0;
                c = vec3(0.20, 0.21, 0.24); light = 0.35 * max(dot(vec3(at.x, 0.0, at.z) / sceneRound, SHOP_SUN), 0.0) * 2.0; open = 0.5;
                break;
            }
            plate = true;
            vec2 g = vec2(at.x * p.c - at.z * p.s, at.x * p.s + at.z * p.c);
            float turn = atan(g.y, g.x) / 6.2831853 * 28.0;
            edge = abs(r - sceneRound) < wide * 3.0 || abs(r - sceneRound * 0.86) < wide * 3.0 || abs(r - sceneRound * 0.80) < wide * 3.0;
            c = r > sceneRound * 0.86 ? (fract(turn + r * 0.03) < 0.5 ? SHOP_YELLOW : SHOP_BLACK) : r > sceneRound * 0.80 ? sceneTint * 1.25 : mix(vec3(0.25, 0.26, 0.29), vec3(0.31, 0.32, 0.35), step(1.0, mod(floor(g.x / 14.0) + floor(g.y / 14.0), 2.0)));
            if (r > sceneRound * 0.80 && r < sceneRound * 0.86) return vec4(min(c, vec3(1.0)), 1.0);
            open = 0.55 - 0.25 * (1.0 - smoothstep(0.0, sceneRound * 0.8, r));
            a = shopIn(at - vec3(0.0, p.lift, 0.0), p) * p.zoom + half1;
        }
        b = sun;
    }
    if (plate) light *= 0.70;
    sceneNear.zw = vec2(light, open);
    vec3 warm = vec3(1.0, 0.92, 0.80) * 2.5, cool = vec3(0.72, 0.80, 1.0), more = sceneTint * back * 1.1;
    if (dark) { light *= 0.10; open *= 0.35; more = sceneTint * back * 0.30; }
    if (city) {
        warm = (sceneTown < 2 ? vec3(1.0, 0.93, 0.80) : sceneTown == 2 ? vec3(1.0, 0.80, 0.55) : sceneTown == 3 ? vec3(1.0, 0.78, 0.62) : vec3(1.0, 0.74, 0.55)) * 2.3;
        cool = sceneTown < 2 ? vec3(0.62, 0.76, 1.0) : sceneTown == 2 ? vec3(0.78, 0.70, 0.90) : sceneTown == 3 ? vec3(0.58, 0.55, 0.95) : vec3(0.52, 0.42, 0.72);
    }
    vec3 lit = pow(c, vec3(2.2)) * (warm * light + cool * open + more);
    return vec4(pow(lit / (1.0 + lit * (city ? 0.35 : 0.30)) * (city ? 1.18 : 1.12), vec3(1.0 / 2.2)), 1.0);
}
const vec2 SCENE_RAYS[12] = vec2[12](vec2(0.0), vec2(0.1295, 0.37), vec2(-0.37, -0.1295), vec2(0.2775, -0.2775), vec2(-0.125, 0.375), vec2(0.125, -0.375), vec2(0.375, 0.125), vec2(-0.375, -0.125),
        vec2(0.0), vec2(0.13, 0.37), vec2(-0.37, -0.13), vec2(0.28, -0.28));
vec4 sceneDraw() {
    bool small = sceneKind == 2, edge;
    vec4 sum = vec4(0.0);
    for (int i = 0; i < menuMany(4); i++) {
        if (small && i == 2 && (sum.a == 0.0 || sum.a == 2.0)) return sum * 0.5;       // no edge here, two rays are enough
        vec2 j = sceneAt + SCENE_RAYS[sceneKind * 4 - 4 + i] * scenePix;
        vec4 one = sceneSee(sceneEye, normalize(sceneFront + sceneRight * j.x + sceneUp * j.y), edge);
        if (!small && i == 0 && !edge && one.a > 0.0) return one;
        sum += one;      // the border of a cell: three more rays, so it is smooth
    }
    return sum.a > 0.0 ? vec4(sum.rgb / sum.a, sum.a * 0.25) : vec4(0.0);
}
vec4 menuOver = vec4(0.0); // lies over the sky or the thing, with how much of it
float menuFlash = 0.0;     // how white all of it is
// How deep a button is pressed, from 0 to 1.
float menuPress(float s, bool me) {
    if (!me || s > 0.28) return 0.0;
    return s < 0.06 ? s / 0.06 : s < 0.14 ? 1.0 : 1.0 - menuOut((s - 0.14) / 0.14);
}
// The Bedrock button: dark line, light edge, flat face, thick lower edge that goes away when it is pressed.
vec4 menuButton(vec2 q, vec2 size, vec3 face, vec3 light, vec3 low, float down) {
    q.y -= down;
    vec2 to = size - vec2(0.0, down) - q; // to the other two edges
    float edge = min(min(q.x, q.y), min(to.x, to.y));
    vec3 c = edge < 1.0 ? LINE : to.y <= 4.0 - down ? low : min(min(q.x, q.y), min(to.x, to.y - 3.0 + down)) < 2.0 ? light : face;
    return edge < 0.0 ? vec4(0.0) : vec4(c, 1.0);
}
vec3 menuSky(int i, vec2 at, vec2 size, float t) {
    float h = floor(clamp(at.y / size.y, 0.0, 0.999) * 14.0) / 13.0;
    vec3 c = i == 0 ? mix(menuHex(0x7CC4F5), menuHex(0xD8F1FF), h) : i == 1 ? mix(menuHex(0x3E8FE0), menuHex(0xA5D8FA), h) : i == 2 ? mix(menuHex(0xF08A3E), menuHex(0xFFE09A), h)
            : i == 3 ? mix(menuHex(0x5A3A8A), menuHex(0xFF9A62), h) : mix(menuHex(0x3A0A1C), menuHex(0xE0432E), h);
    if (size.x < 90.0) return c;
    if (i < 3) { // square clouds that drift
        for (int k = 0; k < menuMany(5); k++) {
            float w = 26.0 + float((k * 7) % 19);
            vec2 o = vec2(mod(float(k * 83) + t * float(4 + k), size.x + 70.0) - 50.0, 9.0 + mod(float(k * 37), size.y * 0.4));
            if (menuIn(at, o, vec2(w, 5.0)) || menuIn(at, o + vec2(6.0, -4.0), vec2(floor(w * 0.5), 4.0))) c = mix(c, vec3(1.0), 0.55 * clamp(floor((at.x - 90.0) / 8.0) / 5.0, 0.0, 1.0)); // not behind the name
        }
    } else for (int k = 0; k < menuMany(24); k++) { // stars, or sparks that rise
        float fk = float(k);
        vec2 o = i == 4 ? vec2(mod(fk * 61.0 + t * 6.0, size.x), size.y - mod(fk * 29.0 + t * (9.0 + mod(fk, 5.0)), size.y)) : vec2(mod(fk * 61.0 + t * 2.0, size.x), mod(fk * 31.0, size.y * 0.6));
        if (menuIn(at, o, vec2(1.5))) c = mix(c, i == 4 ? vec3(1.0, 0.7, 0.25) : vec3(1.0), 0.3 + 0.6 * abs(sin(t * 1.5 + fk)));
    }
    return c;
}
int skyKind = -1; // 0 and more: menuDraw puts the sky of this city in the place of the colour
vec2 skyAt, skySize;
float skyTime;
vec2 menuFrom(int what) { // the middle of what was clicked
    return what < 5 ? vec2(37.5 + 61.25 * float(what), 126.0) : what == 5 ? vec2(57.0, 162.0) : what == 6 ? vec2(153.0, 162.0) : vec2(256.0, 162.0);
}
//CHANGELOG
//SHOP
//SKILLS
bool menuPage(out vec4 color) {
    color = vec4(0.0);
    if (menuBox.z == 0) return false;
    vec2 all1 = (0.01 + (texCoord0 * 256.0 - vec2(menuBox.xy) - 0.01) / (float(menuBox.z) - 0.02) * 255.98) / 256.0;    // from 0 to 1 on the picture. The game leaves out 0.01 pixels at every edge
    ivec3 what = ivec3(round(menuTexel(ivec2(254, 255)).rgb * 255.0));
    ivec3 wide = ivec3(round(menuTexel(ivec2(253, 255)).rgb * 255.0));
    ivec3 data = ivec3(round(vertexColor.rgb * 255.0));
    vec2 texel = all1 * 256.0, step1 = fwidth(texel);
    float unit = float(wide.r + 256 * wide.g);
    vec2 q = all1 * unit;
    menuPixels = floor(256.0 / step1.x + 0.5) / unit; // the picture is a whole number of pixels wide. Without this step it would differ a tiny bit from pixel to pixel
    float ticks = GameTime * 24000.0, age = mod(ticks - float(data.r + 240 * (data.b >> 4)), 2400.0);
    if (age > 2300.0) age = 0.0; // the clock of the player is a little behind
    float s = age / 20.0, t = mod(ticks, 12000.0) / 20.0;
    int clicked = data.b & 15, both = data.g % 25, sel = both % 5, old = both / 5, i = what.g;
    bool small = data.g >= 25, opens = clicked == 15;
    float e = old == sel ? 1.0 : 1.0 - exp(-s * 16.0);
    vec3 tint = mix(menuCity(old), menuCity(sel), old == sel ? 1.0 : smoothstep(0.0, 0.4, s));
    if (what.r >= 60) return skillDraw(all1, unit, what, wide, step1, data, s, t, color); // the skill tree, see tools/skills
    if (what.r >= 40) return shopDraw(all1, unit, what, wide, step1, data.g, clicked, s, t, color); // the weapons, quests and store, see tools/shop
    if (what.r >= 20) return logDraw(q, what, wide, data.g, clicked, s, t, color); // the changelog, see tools/changelog
    // Everything on the page comes a little later than the page.
    float come = 1.0;

    if (what.r == 1) { // the page and its frame. q 12, 12 is the corner of the page
        float grow = opens ? menuBack(s / 0.32) : 1.0;
        vec2 p = floor(q - 12.0) + 0.5, mid = vec2(160.0, 89.5), half1 = floor(mid * max(grow, 0.02)), r = abs(p - mid) - half1;
        float d = max(r.x, r.y);
        vec2 f = p - mid + half1, whole = 2.0 * half1;
        float round1 = 2.0 * (whole.x + whole.y), along = r.y > r.x ? (f.y < half1.y ? f.x : whole.x + whole.y + whole.x - f.x) : (f.x > half1.x ? whole.x + f.y : 2.0 * whole.x + whole.y + whole.y - f.y);
        along = floor(along / 2.0) * 2.0 / round1;
        float run = max(1.0 - fract(t * 0.16 - along) * 5.0, 0.0) + max(1.0 - fract(t * 0.16 - along + 0.5) * 5.0, 0.0);
        run = floor(run * 6.0) / 6.0;
        float hit = clicked < 14 ? exp(-s * 5.0) : 0.0;
        if (d < 0.0) {
            vec2 g = (p - mid) / max(grow, 0.02) + mid;
            color = vec4(g.y < 15.0 ? menuHex(0x48494A) : g.y < 16.0 ? menuHex(0x6D6D6E) : g.y < 17.0 ? LINE : menuHex(0x313233), 1.0);
            vec2 g1 = (q - 12.0 - mid) / max(grow, 0.02) + mid;
            float w = float(wide.b);
            ask(g1, vec2(160.0 - w * menuSnap(1.3) * 0.5, 4.5), 1.3, ivec2(0), ivec2(wide.b, 5), vec4(1.0), vec4(vec3(0.25), 1.0));
            vec2 x = floor(g1 - vec2(304.0, 4.0));
            if (menuIn(x, vec2(0.0), vec2(8.0, 7.0)) && (x.x == x.y || x.x == x.y + 1.0 || x.x == 6.0 - x.y || x.x == 7.0 - x.y)) color.rgb = vec3(1.0);
        } else if (d < 5.0) {
            vec3 c = d < 1.0 || d >= 4.0 ? LINE : mix(menuHex(0x48494A), tint, 0.25 + 0.75 * run);
            if (d > 1.0 && d < 2.0 && (p.y < mid.y - half1.y || p.x < mid.x - half1.x)) c += 0.12;
            color = r.x > 3.0 && r.y > 3.0 ? vec4(0.0) : vec4(mix(c, vec3(1.0), hit * 0.6), 1.0);
        } else if (d < 12.0) color = vec4(mix(tint, vec3(1.0), 0.2), floor((13.0 - d) / 2.0) / 4.0 * (0.12 + 0.5 * run + 0.5 * hit));
        return true;
    }
    if (what.r == 2) { // the big window: sky, name and skulls. q 1, 1 is its corner
        vec2 p = q - 1.0, size = vec2(304.0, 84.0);
        come = opens ? menuOut((s - 0.12) / 0.28) : 1.0;
        if (!menuIn(p, vec2(-1.0), size + 2.0)) return true;
        if (!menuIn(p, vec2(0.0), size)) { color = vec4(LINE, come); return true; }
        float slide = old == sel ? 1.0 : smoothstep(0.0, 0.4, s), way = sel > old ? 1.0 : -1.0;
        skyKind = slide * size.x > (way > 0.0 ? size.x - p.x : p.x) ? sel : old; skyAt = floor(p * 2.0) / 2.0; skySize = size; skyTime = t;
        vec4 over = vec4(0.0); // what lies over the sky
        float n = opens || clicked < 5 ? menuOut((s - (opens ? 0.2 : 0.05)) / 0.3) : 1.0, m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        ask(p, vec2(9.0 - (1.0 - n) * 24.0, 10.0), 4.0, ivec2(0, sel * 8), ivec2(48, 5), vec4(vec3(1.0), n), vec4(vec3(0.25), n));
        vec2 o = p - vec2(8.0 - (1.0 - m) * 24.0, 39.0);
        if (menuIn(o, vec2(0.0), vec2(112.0, 37.0))) {
            over = vec4(o.x < 3.0 ? menuCity(sel) : LINE, (o.x < 3.0 ? 1.0 : 0.82) * m);
            float k = clamp(floor((o.x - 7.25) / 8.0), 0.0, 4.0); // the skulls
            asks = 0;
            ask(o, vec2(8.0 + 8.0 * k, 5.0), 1.0, ivec2(50, 0), ivec2(5, 6), int(k) <= sel ? vec4(menuCity(sel), m) : vec4(vec3(1.0), 0.2 * m), vec4(0.0));
        }
        if (p.x < 1.0 || p.y < 1.0) over = vec4(1.0, 1.0, 1.0, 0.35);
        color = vec4(0.0, 0.0, 0.0, come);
        menuOver = over;
        return true;
    }
    if (what.r == 3) { // the words in the box: the prize on the right, and big under it the crowns, houses and blocks
        float m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        bool upper = q.y < 25.0;
        ask(q, vec2(98.0 - float(wide.b) * menuSnap(1.0), 4.0), 1.0, ivec2(0), ivec2(wide.b, 8), vec4(1.0), vec4(vec3(0.25), 1.0));
        ask(q, vec2(98.0 - float(what.b) * menuSnap(1.5), 19.0), 1.5, ivec2(0, 24), ivec2(what.b, 8), vec4(1.0, 0.82, 0.24, 1.0), vec4(0.25, 0.205, 0.06, 1.0));
        ask(q, vec2(0.0, upper ? 15.0 : 26.0), 1.0, ivec2(0, upper ? 8 : 16), ivec2(98, 8), vec4(vec3(upper ? 1.0 : 0.72), 1.0), vec4(vec3(upper ? 0.25 : 0.18), 1.0));
        color.a = m * m;
        wordsOnly = true;
        return true;
    }
    if (what.r == 4) { // a tab. q 1, 3 is its corner
        come = opens ? menuOut((s - 0.16 - 0.03 * float(i)) / 0.25) : 1.0;
        float on = i == sel ? e : i == old ? 1.0 - e : 0.0, down = floor(menuPress(s, clicked == i) * 3.0 + 0.5);
        vec2 p = q - vec2(1.0, 3.0 - floor(on * 2.0 + 0.5));
        bool lit = on > 0.5;
        color = menuButton(p, vec2(59.0, 34.0), (lit ? menuHex(0xD0D1D4) : menuHex(0x48494A)), (lit ? menuHex(0xECEDEE) : menuHex(0x6D6D6E)), (lit ? menuHex(0x58585A) : menuHex(0x313233)), down);
        vec2 w = p - vec2(3.0, 3.0 + down);
        if (menuIn(w, vec2(0.0), vec2(53.0, 16.0))) { skyKind = i; skyAt = w; skySize = vec2(53.0, 16.0); skyTime = t; color.a = 1.0; }
        else if (menuIn(w, vec2(0.0, 16.0), vec2(53.0, 1.0))) color = vec4(LINE, 1.0);
        ask(p, vec2(29.5 - float(wide.b) * menuSnap(1.3) * 0.5, 21.0 + down), 1.3, ivec2(0), ivec2(wide.b, 5), vec4(lit ? LINE : vec3(1.0), 1.0), vec4(vec3(0.12), lit ? 0.0 : 1.0));
        if (on > 0.05 && menuIn(p, vec2(29.5 - 29.5 * on, 34.0), vec2(59.0 * on, 2.0))) color = vec4(menuCity(i), 1.0);
        color.a *= come;
        return true;
    }
    if (what.r == 5) { // a city that turns
        float a = 1.0, w = small ? 58.0 : 176.0; // how wide the picture is. The middle of the city is the middle of it
        vec2 at, mid;
        if (small) { // q 0, 0 is 0.5 right of and 13.5 above the corner of the tab
            float on = i == sel ? e : i == old ? 1.0 - e : 0.0, down = floor(menuPress(s, clicked == i) * 3.0 + 0.5), lift = floor(on * 2.0 + 0.5);
            at = q * 58.0 / unit + vec2(0.5, -13.5);
            step1 *= 58.0 / 256.0;
            if (!menuIn(at - vec2(3.0, 3.0 + down - lift), vec2(0.0), vec2(53.0, 16.0))) return true;
            come = opens ? menuOut((s - 0.16 - 0.03 * float(i)) / 0.25) : 1.0;
            w = 50.0 + 6.0 * on;
            mid = vec2(29.5, 11.0 + down - lift);
        } else { // q 0, 0 is 112, 5 on the page
            at = q + vec2(112.0, 5.0);
            step1 *= unit / 256.0;
            if (!menuIn(at, vec2(8.0, 21.0), vec2(304.0, 84.0)) || (i != sel && (i != old || s > 0.3))) return true;
            float up = sin(t * 1.6) * 1.0;
            if (i == sel && (opens || old != sel)) { float late = s - (opens ? 0.15 : 0.05), b = menuBack(late / 0.5); w *= mix(0.6, 1.0, b); up += (1.0 - b) * 60.0; a = clamp(late / 0.12, 0.0, 1.0); }
            else if (i != sel) { float b = s / 0.3; w *= mix(1.0, 0.72, b); up += b * b * 90.0; a = 1.0 - b; }
            mid = vec2(212.0, 67.0 + up);
        }
        at = (at - mid) * vec2(2.0, -2.0) / w;
        if (a * come <= 0.0 || any(greaterThan(abs(at), vec2(1.0)))) return true;
        sceneCity(at, step1 * 2.0 / w, i, mod(ticks, 600.0) / 600.0 * 6.2831853 + float(i));
        sceneAlpha = a * come;
        return true;
    }
    if (what.r == 6 || what.r == 7) { // 6 the grey buttons for how hard and how many, 7 play. q 1, 1 is the corner
        bool play = what.r == 7;
        come = opens ? menuOut((s - (play ? 0.36 : 0.3)) / 0.25) : 1.0;
        bool me = clicked == i;
        float down = floor(menuPress(s, me) * 3.0 + 0.5);
        vec2 p = q - 1.0, size = vec2(float(wide.b), 24.0);
        color = play ? menuButton(p, size, menuHex(0x3C8527), menuHex(0x639D52), menuHex(0x1D4D13), down) : menuButton(p, size, menuHex(0xD0D1D4), menuHex(0xECEDEE), menuHex(0x58585A), down);
        if (color.a <= 0.0) return true;
        if (play) {
            if (menuIn(p, vec2(2.0, 2.0 + down), vec2(size.x - 4.0, 17.0))) {
                float x = p.x + floor((p.y - 2.0) / 2.0) * 2.0 - floor(mod(t * 0.45, 2.4) * 170.0 / 4.0) * 4.0 + 40.0;
                if (x > 0.0 && x < 14.0) color.rgb = mix(color.rgb, vec3(1.0), 0.22);
            }
            ask(p, vec2(56.0 - 10.0 * menuSnap(2.5), 4.0 + down), 2.5, ivec2(0), ivec2(20, 5), vec4(1.0), vec4(menuHex(0x143A0C), 1.0));
        } else if (menuIn(p, vec2(2.0, 2.0 + down), vec2(size.x - 4.0, 17.0))) {
            float j = me ? (1.0 - menuOut((s - 0.03) / 0.2)) * 14.0 : 0.0;
            vec2 o = vec2(6.0, 4.0 + down + j);
            ask(p, o, 1.3, ivec2(0), ivec2(75, 5), vec4(LINE, 1.0), vec4(0.0));
            ask(p, o + vec2(0.0, 8.5), 1.0, ivec2(0, 8), ivec2(96, 5), vec4(menuHex(0x4A4B4D), 1.0), vec4(0.0));
            if (what.b > 0) { // skulls
                ask(p, vec2(size.x - 11.0, o.y), 1.0, ivec2(0, 16), ivec2(5, 7), vec4(LINE, 1.0), vec4(0.0));
                askMore = what.b - 1;
                askStep = vec2(-6.0, 0.0);
            }
        }
        color.a *= come;
        return true;
    }
    if (what.r == 8 && clicked < 14 && s < 0.6) { // the wave after a click, over everything on the page. q 0, 0 is the corner of the page
        if (q.y >= 179.0) return true;
        vec2 r = abs(floor(q) + 0.5 - menuFrom(clicked));
        float w = floor(s * 300.0 / 4.0) * 4.0, m = max(r.x, r.y), ring = m > w - 6.0 && m < w ? 1.0 : m > w - 14.0 && m < w - 10.0 ? 0.4 : 0.0;
        color = vec4(mix(tint, vec3(1.0), 0.6), ring * (1.0 - s / 0.6) * 0.3);
    }
    return true;
}
bool menuDraw(out vec4 color) {
    if (!menuPage(color)) return false;
    if (skyKind >= 0) color.rgb = menuSky(skyKind, skyAt, skySize, skyTime);
    if (sceneKind > 0) {
        vec4 thing = sceneDraw();
        float grey = dot(thing.rgb, vec3(0.3, 0.6, 0.1));
        if (sceneLook == 2) thing.rgb = mix(thing.rgb * 0.30, vec3(0.10, 0.11, 0.13), 0.35);
        if (sceneLook == 3) thing.rgb = mix(vec3(grey), thing.rgb, 0.25) * 0.55;
        if (sceneLook == 4) thing.rgb = vec3(grey) * 0.35;
        color = sceneLook == 1 || sceneLook == 2 ? vec4(mix(color.rgb, thing.rgb, thing.a), color.a) : vec4(thing.rgb, thing.a * sceneAlpha);
    }
    color.rgb = mix(color.rgb, menuOver.rgb, menuOver.a);
    color.rgb = mix(color.rgb, vec3(1.0), menuFlash);
    if (asks > 0) {
        vec4 word = askDraw();
        if (wordsOnly && word.a <= 0.0) color.a = 0.0;
        color.rgb = mix(color.rgb, word.rgb, word.a);
    }
    return true;
}
#endif
// ===== end of CITY MENU =====
