#version 330
#extension GL_ARB_separate_shader_objects : require

#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
#define AFFECTED_BY_FOG_AND_LIGHT
#endif
#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
#include <minecraft:fog.glsl>
#endif

#include <minecraft:dynamictransforms.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
#endif

layout(location = 2) in vec4 vertexColor;
layout(location = 3) in vec2 texCoord0;

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

vec4 calculateFinalColor(vec4 color) {
    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    #endif

    #if !defined(IS_SEE_THROUGH) && !defined(IS_GUI)

    #ifdef OIT_ACCUMULATE
    vec4 fogColor = vec4(FogColor.rgb * color.a, FogColor.a);
    #else
    vec4 fogColor = FogColor;
    #endif

    color = apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, fogColor);
    #endif

    return color;
}

#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
#include <minecraft:globals.glsl>
layout(location = 4) flat in ivec3 menuBox;
#endif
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
// ----- CHANGELOG: the list of updates, /changelog. From tools/changelog/changelog.glsl. The frame around it is that of the city menu (kind 1).
// Here the green of the colour means something else for every kind, see below. clicked: 0 a filter, 1 an update, 2 the list turned, 3 the text turned, 14 nothing, 15 it opens -----
vec3 logKind(int i) { return i == 0 ? vec3(.424, .765, .286) : i == 1 ? vec3(1., .769, .169) : i == 2 ? vec3(.306, .608, 1.) : i == 3 ? vec3(.918, .231, .306) : vec3(1., .475, .102); }
const vec2 LOG_LEFT = vec2(8.0, 42.0), LOG_LEFT_SIZE = vec2(105.0, 133.0), LOG_RIGHT = vec2(116.0, 42.0), LOG_RIGHT_SIZE = vec2(196.0, 133.0);
vec4 logInset(vec2 q, vec2 size) { // a box that lies deeper than the page
    if (!menuIn(q, vec2(0.0), size)) return vec4(0.0);
    if (!menuIn(q, vec2(1.0), size - 2.0)) return vec4(q.y >= size.y - 1.0 || q.x >= size.x - 1.0 ? menuHex(0x48494A) : LINE, 1.0);
    return vec4(menuHex(0x242526), 1.0);
}
bool logDraw(vec2 q, ivec3 what, ivec3 wide, int green, int clicked, float s, float t, out vec4 color) {
    color = vec4(0.0);
    bool opens = clicked == 15;
    float come = opens ? menuOut((s - 0.12) / 0.25) : 1.0;
    if (what.r == 20) { // the two boxes. q 0, 0 is the corner of the page
        color = logInset(q - LOG_LEFT, LOG_LEFT_SIZE);
        if (color.a <= 0.0) color = logInset(q - LOG_RIGHT, LOG_RIGHT_SIZE);
        color.a *= come;
        return true;
    }
    if (what.r == 21) { // a filter: i is which, 4 for all of them. green: 1 on, 2 was on. q 1, 1 is its corner
        bool on = (green & 1) == 1, was = (green & 2) == 2, me = on && clicked == 0;
        float down = floor(menuPress(s, me) * 3.0 + 0.5), e = me ? menuOut(s / 0.25) : 1.0, m = on ? e : was && clicked == 0 ? 1.0 - menuOut(s / 0.25) : 0.0;
        vec2 p = q - 1.0, size = vec2(59.0, 18.0);
        color = menuButton(p, size, (on ? menuHex(0xD0D1D4) : menuHex(0x48494A)), (on ? menuHex(0xECEDEE) : menuHex(0x6D6D6E)), (on ? menuHex(0x58585A) : menuHex(0x313233)), down);
        float w = float(wide.b) * menuSnap(1.0), x = 29.5 - (w + 8.0) * 0.5;
        ask(p, vec2(x + 8.0, 5.0 + down), 1.0, ivec2(0), ivec2(wide.b, 5), vec4(on ? LINE : vec3(1.0), 1.0), vec4(vec3(0.12), on ? 0.0 : 1.0));
        vec2 o = p - vec2(floor(x), 5.0 + down);
        if (menuIn(o, vec2(0.0), vec2(5.0))) color.rgb = menuIn(o, vec2(1.0), vec2(3.0)) ? logKind(what.g) : LINE;
        if (menuIn(p, vec2(29.5 - 27.5 * m, 13.0 + down), vec2(55.0 * m, 1.0))) color.rgb = logKind(what.g);
        color.a *= opens ? menuOut((s - 0.12 - 0.03 * float(what.g == 4 ? 0 : what.g + 1)) / 0.25) : 1.0;
        return true;
    }
    if (what.r == 22) { // an update in the list. green: 1 on, 2 was on, + 4 * place. q 0, 0 is its corner, wide.b / 8 is how high it is
        bool on = (green & 1) == 1, was = (green & 2) == 2;
        vec2 size = vec2(101.0, float(wide.b) / 8.0);
        float m = on ? (clicked == 1 || opens ? menuOut((s - (opens ? 0.3 : 0.0)) / 0.22) : 1.0) : was && clicked == 1 ? 1.0 - menuOut(s / 0.22) : 0.0;
        if (!menuIn(q, vec2(0.0), size)) return true;
        if (q.y > size.y - 1.0) color = vec4(1.0, 1.0, 1.0, 0.07); // a thin line between two updates
        if (q.x < size.x * m) color = vec4(q.x < 2.0 ? logKind(4) : mix(menuHex(0x5A5B5E), menuHex(0x3A3B3D), clamp(floor(q.x / 4.0) * 4.0 / size.x, 0.0, 1.0)), 1.0);
        if (on && m < 1.0 && abs(q.x - size.x * m) < 3.0) color = vec4(1.0, 1.0, 1.0, 0.55);
        if (on && clicked == 1) color = mix(color, vec4(1.0), 0.35 * exp(-s * 9.0));
        return true;
    }
    if (what.r == 23) { // the head of Added, Changed, Fixed or Removed. green: which + 4 * how many are above it
        vec2 size = vec2(188.0, float(wide.b) / 8.0);
        float m = clicked == 2 || clicked == 14 ? 1.0 : menuOut((s - (opens ? 0.25 : 0.04) - 0.05 * float(green >> 2)) / 0.3);
        if (!menuIn(q, vec2(0.0), vec2(size.x * m, size.y))) return true;
        vec3 c = logKind(green & 3);
        float x = floor(q.x / 4.0) * 4.0 / size.x, shine = floor(mod(t * 0.35, 3.0) * 62.0) * 4.0 - q.x - floor(q.y / 2.0) * 2.0;
        color = q.x < 2.0 ? vec4(c, 1.0) : vec4(c, 0.42 * (1.0 - x) + 0.05);
        if (q.x >= 2.0 && shine > 0.0 && shine < 12.0) color.a += 0.12;
        return true;
    }
    if (what.r == 24) { // an arrow. i: 0 up, 1 down, 2 left, 3 right. green: 1 it works, 2 clicked. q 1, 1 is its corner
        bool can = (green & 1) == 1;
        float down = floor(menuPress(s, (green & 2) == 2) * 2.0 + 0.5);
        vec2 p = q - 1.0;
        color = can ? menuButton(p, vec2(17.0, 13.0), menuHex(0xD0D1D4), menuHex(0xECEDEE), menuHex(0x58585A), down) : menuButton(p, vec2(17.0, 13.0), menuHex(0x313233), menuHex(0x3C3D3E), menuHex(0x2A2B2C), 0.0);
        vec2 a = floor(p - vec2(5.0, 2.0 + down)); // 7 x 7
        if (menuIn(a, vec2(0.0), vec2(7.0))) {
            float along = what.g == 0 ? a.y - 2.0 : what.g == 1 ? 4.0 - a.y : what.g == 2 ? a.x - 2.0 : 4.0 - a.x, side = abs((what.g < 2 ? a.x : a.y) - 3.0);
            if (along >= 0.0 && along < 3.0 && (side == along || side == along + 1.0) && side <= 3.0) color.rgb = can ? LINE : menuHex(0x58585A);
        }
        color.a *= come;
        return true;
    }
    if (what.r == 25) { // lies over the words, and goes away line by line after a click. q 0, 0 is the corner of the page
        vec2 l = q - LOG_LEFT - 1.0, r = q - LOG_RIGHT - 1.0;
        bool left = (opens || clicked == 0 || clicked == 2) && menuIn(l, vec2(0.0), LOG_LEFT_SIZE - 2.0), right = (opens || clicked == 0 || clicked == 1 || clicked == 3) && menuIn(r, vec2(0.0), LOG_RIGHT_SIZE - 2.0);
        if (!left && !right) return true;
        vec2 p = left ? l : r;
        float late = s - (opens ? 0.2 : 0.0) - floor(p.y / 11.0) * 0.022 - floor(p.x / 8.0) * 8.0 * 0.0006;
        color = vec4(menuHex(0x242526), (1.0 - menuOut(late / 0.22)) * come);
        return true;
    }
    return true;
}
// ----- SHOP: the weapons, the quests and the store, /menu. From tools/shop/shop.glsl. Its kinds are 40 to 51, and the other pages are in menu.glsl and changelog.glsl.
// The green of the colour means something else for every kind, see below and ShopPage.java. clicked: 0 a tab, 1 a weapon, 2 bought, 3 equipped, 4 to 6 an upgrade,
// 7 the first click on Buy, 8 not possible, 9 a part of a page, 10 a paid quest, 14 nothing, 15 it opens. Next to the secret pixel, fourth from the right: how big it is -----
const vec2 SHOP = vec2(400.0, 179.0);
vec3 shopTint(int i) { return i == 0 ? vec3(1., .475, .102) : i == 1 ? vec3(.918, .231, .306) : i == 2 ? vec3(.69, .42, 1.) : i == 3 ? vec3(1., .769, .169) : i == 4 ? vec3(.306, .608, 1.) : vec3(.424, .765, .286); }
float shopHash(float n) { return fract(sin(n * 12.9898) * 43758.547); }
bool shopStripe(float along) { return mod(along, 10.0) < 5.0; }                    // yellow and black, as around the building sites of the city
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
    for (int row = 0; row < menuMany(2); row++) {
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
    for (int k = 0; k < menuMany(22); k++) {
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
    int i = what.g;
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
            ask(g1, vec2(half1.x - float(wide.b) * menuSnap(1.5) * 0.5, 4.0), 1.5, ivec2(0), ivec2(wide.b, 5), vec4(1.0), vec4(vec3(0.25), 1.0));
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
        color = menuButton(p, size, (lit ? menuHex(0xD0D1D4) : menuHex(0x48494A)), (lit ? menuHex(0xECEDEE) : menuHex(0x6D6D6E)), (lit ? menuHex(0x58585A) : menuHex(0x313233)), on && clicked == 0 ? floor(menuPress(s, true) * 3.0 + 0.5) : 0.0);
        float z = menuSnap(1.334);                       // make.py makes the tabs as wide as this needs
        if (z > 1.34) z = max(1.0, z * menuPixels - 1.0) / menuPixels;
        float from = size.x - 3.7 - float(wide.b) * (1.334 + z) * 0.5;
        ask(p, vec2(from, 6.0), z, ivec2(0), ivec2(wide.b, 5), vec4(lit ? LINE : vec3(1.0), 1.0), vec4(vec3(0.12), lit ? 0.0 : 1.0));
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
            color.rgb = lit ? (o.y < 1.0 ? menuHex(0xFFE58C) : o.y > 4.0 ? menuHex(0xC98F14) : menuHex(0xFFC42B)) : (o.y < 1.0 ? menuHex(0x1A1B1C) : menuHex(0x3A3B3D));
            if (k == level && can == 1) color.rgb = mix(color.rgb, vec3(0.40, 0.75, 0.30), 0.45 + 0.45 * sin(t * 4.0));
            if (k == level - 1 && me) color.rgb = mix(color.rgb, vec3(1.0), exp(-s * 5.0));
        }
        vec2 b = p - vec2(size.x - 46.0, 0.0), big = vec2(46.0, size.y);
        if (menuIn(b, vec2(0.0), big)) {
            float down = floor(menuPress(s, me) * 2.0 + 0.5);
            if (can == 0 || can == 3) color = logInset(b, big);
            else {
                vec3 face = (can == 1 ? menuHex(0x3C8527) : menuHex(0x48494A)), light = (can == 1 ? menuHex(0x639D52) : menuHex(0x6D6D6E)), low = (can == 1 ? menuHex(0x1D4D13) : menuHex(0x313233));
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
        color = menuButton(p, size, (look == 0 ? menuHex(0x3A3B3D) : (look == 1 ? menuHex(0x3C8527) : (look == 4 ? menuHex(0xC33B34) : menuHex(0xFFC42B)))), (look == 0 ? menuHex(0x48494A) : (look == 1 ? menuHex(0x639D52) : (look == 4 ? menuHex(0xE0695F) : menuHex(0xFFE58C)))),
                (look == 0 ? menuHex(0x242526) : (look == 1 ? menuHex(0x1D4D13) : (look == 4 ? menuHex(0x7A1F1B) : menuHex(0xB4740F)))), look == 0 ? 0.0 : down);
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
        color = menuButton(p, size, (on ? menuHex(0xD0D1D4) : menuHex(0x48494A)), (on ? menuHex(0xECEDEE) : menuHex(0x6D6D6E)), (on ? menuHex(0x58585A) : menuHex(0x313233)), on && clicked == 9 ? floor(menuPress(s, true) * 3.0 + 0.5) : 0.0);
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
        ask(p, vec2(12.0, 28.0), 1.0, ivec2(0, 8), ivec2(120, 5), vec4(vec3(0.79), 1.0), vec4(0.0));
        ask(p, vec2(12.0, 8.0), 3.0, ivec2(0), ivec2(wide.b, 5), vec4(1.0), vec4(vec3(0.12), 1.0));
        vec2 b = p - vec2(160.0, 8.0);
        vec4 face = menuButton(b, vec2(130.0, 26.0), menuHex(0x3C8527), menuHex(0x639D52), menuHex(0x1D4D13), 0.0);
        if (face.a > 0.0) {
            color = face;
            float x = b.x + floor((b.y - 2.0) / 2.0) * 2.0 - floor(mod(t * 0.45, 2.4) * 170.0 / 4.0) * 4.0 + 40.0;
            if (x > 0.0 && x < 14.0 && menuIn(b, vec2(2.0), vec2(126.0, 19.0))) color.rgb = mix(color.rgb, vec3(1.0), 0.22);
            ask(b, vec2(65.0 - 9.5 * menuSnap(2.5), 5.0), 2.5, ivec2(0, 16), ivec2(20, 5), vec4(1.0), vec4(menuHex(0x143A0C), 1.0));
        }
        return true;
    }
    if (what.r == 51) { // how good something is, in the garage. green: 0 to 10. q 1, 1 is its corner
        vec2 p = q - 1.0;
        color = logInset(p, size);
        float far = float(green) * (opens || clicked <= 1 ? menuOut((s - 0.08 - 0.06 * float(i)) / 0.45) : 1.0);
        for (int k = 0; k < menuMany(10); k++) {
            vec2 o = floor(p - vec2(65.0 + 11.0 * float(k), 3.0));
            if (menuIn(o, vec2(0.0), vec2(9.0, 6.0))) color.rgb = float(k) + 0.5 < far ? (o.y < 1.0 ? menuHex(0xFFE58C) : o.y > 4.0 ? menuHex(0xC98F14) : menuHex(0xFFC42B)) : (o.y < 1.0 ? menuHex(0x1A1B1C) : menuHex(0x3A3B3D));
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
        color = menuButton(p, size, (m > 0.5 ? menuHex(0xD0D1D4) : menuHex(0x48494A)), (m > 0.5 ? menuHex(0xECEDEE) : menuHex(0x6D6D6E)), (m > 0.5 ? menuHex(0x58585A) : menuHex(0x313233)), 0.0);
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
            if (zoom > 0.01) sceneThing(a, px * unit / zoom, shopPose(turn, 0.0), 0.38, 0.0, 0.0, vec3(0.25), false);
            sceneLook = state == 3 && !shopHidden ? 2 : 1;
        }
        if (state == 3 && (green & 128) != 0) { // a crown before how many it needs
            ivec2 o = ivec2(floor(p - (size.x < 50.0 ? vec2(7.0, size.y - 12.0) : vec2(6.0))));
            if (o.x >= 0 && o.x < 9 && o.y >= 0 && o.y < 6) {
                int k = abs(o.x - 4);
                if (o.y > 3 ? k < 4 : o.y > 1 || (o.y == 1 ? k != 2 : k == 0 || k == 4)) menuOver = vec4(o.y < 2 ? menuHex(0xFFE58C) : o.y > 4 ? menuHex(0xC98F14) : SHOP_YELLOW, 1.0);
            }
        } else if (state == 3) { // a lock before the level
            vec2 o = floor(p - (size.x < 50.0 ? vec2(4.0, size.y - 13.0) : vec2(6.0)));
            if (menuIn(o, vec2(0.0), vec2(7.0, 8.0))) {
                bool bow = o.y < 4.0 && o.x >= 1.0 && o.x < 6.0 && (o.y < 1.0 ? o.x >= 2.0 && o.x < 5.0 : o.x == 1.0 || o.x == 5.0);
                if (o.y >= 4.0 || (o.y == 3.0 && (o.x == 1.0 || o.x == 5.0))) menuOver = vec4(o.x == 3.0 && o.y >= 5.0 && o.y < 7.0 ? menuHex(0x7A4A08) : SHOP_YELLOW, 1.0);
                else if (bow) menuOver = vec4((m > 0.5 ? menuHex(0x6D6D6E) : menuHex(0xC9CAD0)), 1.0);
            }
        }
        if (on && (clicked == 2 || clicked == 3)) menuFlash = 0.5 * exp(-s * 5.0);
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
        sceneThing(a, px * unit / zoom, shopPose(turn, lift), pit, -reach.y - 5.0, max(reach.x * 1.02, 58.0), shopTint(shape == 0 || shape == 3 ? what.b : 5), true);
        if (locked && !shopHidden) sceneLook = 3;
        vec3 bit;
        if (clicked == 2 && !old && s < 0.9 && shopSpark(p, mid, s, bit)) { sceneKind = 0; color = vec4(bit, 1.0); }
        return true;
    }
    // A small one alone, for the tabs, the quests and the store. green: 4 it is chosen, 8 it is far, 16 it turns all the way round, 64 nothing is there, so only its shadow
    vec2 a = (at1 - 0.5) * vec2(2.0, -2.0);
    float zoom = min(0.94 / reach.x, 0.84 / (reach.y + reach.x * 0.22)), turn = 0.9 + ((green & 32) != 0 ? 0.0 : 1.5707963) + ((green & 16) != 0 ? t * 1.2566371 : 0.35 * sin(t * 1.2566371 + reach.x));
    if ((green & 4) != 0 && clicked == 0) turn += (1.0 - menuOut(s / 0.6)) * -6.2831853;
    if (opens || (clicked == 9 && (green & 8) == 0)) zoom *= max(menuBack((s - 0.1) / 0.35), 0.01);
    if (any(greaterThan(abs(a), vec2(1.0)))) return true;
    sceneThing(a / zoom, px * 2.0 / zoom, shopPose(turn, 0.0), 0.38, 0.0, 0.0, vec3(0.25), false);
    if ((green & 64) != 0) sceneLook = 4;
    return true;
}
// ----- end of SHOP -----
// ----- SKILLS: the cards of /skills. From tools/skills/skills.glsl. Its kinds are 60 to 65, the pictures come from pieces.py beside it, and SkillPage.java in BoomVoxels puts it
// on the page. The color of a card or a tile says which skill it is and how it looks:
//   green = 8 * which one + how many ranks the player has. A tile has 4 more when it is a big one
//   blue % 4 = 1 the page opens, 2 something was just picked. Of a card blue / 4 % 4 is its place, of a tile it is 1 when it is the one that was picked
vec3 skillTint(int b, int which) { // light, color, dark edge
    if (b == 0) return which == 0 ? menuHex(0xFF5546) : which == 1 ? menuHex(0xC9201F) : menuHex(0x7D0F16);
    if (b == 1) return which == 0 ? menuHex(0x3FB0FF) : which == 1 ? menuHex(0x1B6FD6) : menuHex(0x0F3F8C);
    if (b == 2) return which == 0 ? menuHex(0x4BE07A) : which == 1 ? menuHex(0x17A34A) : menuHex(0x0B5F31);
    return which == 0 ? menuHex(0xC977FF) : which == 1 ? menuHex(0x8B2FE0) : menuHex(0x501A8A);
}
// How far from the edge of a box with round corners. Below 0 is inside.
float skillBox(vec2 p, vec2 half1, float r) { vec2 a = abs(p) - half1 + r; return length(max(a, 0.0)) + min(max(a.x, a.y), 0.0) - r; }
vec4 skillIcon(vec2 p, int i) { // p in 24 pixels
    ivec2 t = ivec2(floor(p));
    return any(lessThan(t, ivec2(0))) || any(greaterThan(t, ivec2(23))) ? vec4(0.0) : menuTexel(ivec2(i % 10, i / 10) * 24 + t);
}
void skillPut(inout vec3 c, vec3 ink, float d, float px) { c = mix(c, ink, clamp(0.5 - d / px, 0.0, 1.0)); }
// Smooth letters, see smooth.py: how far a point is from the edge of a letter, in pixels of the picture. More than 0 is inside.
float skillEdge(vec2 q, int part, ivec2 low, ivec2 high) {
    q -= 0.5;
    ivec2 t = ivec2(floor(q));
    vec2 f = q - vec2(t);
    float a = menuTexel(clamp(t, low, high))[part], b = menuTexel(clamp(t + ivec2(1, 0), low, high))[part];
    float c = menuTexel(clamp(t + ivec2(0, 1), low, high))[part], d = menuTexel(clamp(t + 1, low, high))[part];
    return (mix(mix(a, b, f.x), mix(c, d, f.x), f.y) * 255.0 - 128.0) / 32.0;
}
const float SKILL_SIZE[4] = float[4](2.00, 1.50, 1.00, 0.75);
const vec3 SKILL_INK[7] = vec3[7](vec3(1.0), vec3(0.816, 0.820, 0.831), vec3(0.608, 0.620, 0.659), vec3(1.0, 0.824, 0.243), vec3(1.0, 0.953, 0.627), vec3(0.97, 0.97, 1.0), vec3(0.467, 0.471, 0.494));
// The three ranks. next: how bright the one is that comes next, 0 to 1
void skillRanks(inout vec3 c, vec2 p, vec2 size, float gap, int have, float next, float dark, float px) {
    for (int k = 0; k < 3; k++) {
        float d = skillBox(p - vec2(float(k - 1) * (size.x + gap), 0.0), size * 0.5, size.y * 0.3);
        vec3 gold = vec3(1.0, 0.824, 0.243), none = mix(c, vec3(1.0), 0.24 * dark);
        skillPut(c, k < have ? gold : k == have ? mix(none, vec3(1.0, 0.93, 0.65), next) : none, d, px);
    }
}
bool skillDraw(vec2 at1, float unit, ivec3 what, ivec3 wide, vec2 step1, ivec3 data, float s, float t, out vec4 color) {
    color = vec4(0.0);
    vec2 q = at1 * unit;
    float px = 1.0 / menuPixels;
    int i = min(data.g >> 3, 11), have = data.g & 3, event = data.b & 3, place = data.b >> 2 & 3, b = i / 3;
    if (what.r == 65) { // a letter. red - 100: which one, green: its size and color, blue: how much further to the right it is, in 12ths
        int which = clamp(data.r - 100, 0, 93);
        float size = SKILL_SIZE[data.g >> 5 & 3];
        vec2 p = (q - vec2(3.0 + float(data.b & 15) / 12.0, floor(21.0 * menuPixels + 0.5) / menuPixels)) / size * 3.0 + vec2(4.0, 25.0);
        if (p.x < 0.0 || p.y < 0.0 || p.x > 32.0 || p.y > 32.0) return true;
        ivec2 cell = ivec2(which % 8, which / 8 % 7) * 32;
        float d = skillEdge(p + vec2(cell), which / 56, cell, cell + 31) * size / 3.0 * menuPixels, ink = clamp(0.5 + d, 0.0, 1.0);
        color = vec4(mix(vec3(0.03, 0.03, 0.05), SKILL_INK[min(data.g & 31, 6)], ink), max(ink, 0.55 * clamp(0.5 + d + 0.6 * menuPixels, 0.0, 1.0)));
        return true;
    }
    if (what.r == 64) { // the whole screen gets dark. This one hangs on the title of the dialog, which the game does not cut off
        color = vec4(0.012, 0.016, 0.03, 0.74 * (event == 1 ? menuOut(s / 0.25) : 1.0));
        return true;
    }
    if (what.r == 62) { // the X. q 12, 12 is the corner of the page
        vec2 p = q - 12.0;
        vec2 x = (p - vec2(390.0, 9.0)), y = x - vec2(0.0, 1.2);
        float far = min(abs(x.x - x.y), abs(x.x + x.y)) * 0.7071, shade = min(abs(y.x - y.y), abs(y.x + y.y)) * 0.7071;
        if (max(abs(x.x), abs(x.y)) < 5.0 && far < 1.2) color = vec4(1.0);
        else if (max(abs(y.x), abs(y.y)) < 5.0 && shade < 1.2) color = vec4(0.0, 0.0, 0.0, 0.75);
        return true;
    }
    vec2 p = q - unit * 0.5;
    vec3 hi = skillTint(b, 0), mid = skillTint(b, 1), deep = skillTint(b, 2);
    if (what.r == 63) { // a card to pick, 104 x 116. The words on it stand still, so it does too, and only its light and its picture move
        vec2 size = vec2(52.0, 58.0);
        float d = skillBox(p, size, 7.0), wait = s - 0.10 * float(place), breath = 0.5 + 0.5 * sin(t * 2.5 - float(place) * 1.3);
        float flash = event > 0 ? exp(-max(wait, 0.0) * 5.0) : 0.0;
        float a = exp(-max(d, 0.0) / (3.6 + 1.4 * breath + 6.0 * flash)) * (0.55 + 0.2 * breath + 0.25 * flash) * (1.0 - smoothstep(16.0, 21.0, d));
        color = vec4(mix(hi, vec3(1.0), 0.15 + 0.5 * flash), a);
        float in1 = clamp(0.5 - d / px, 0.0, 1.0);
        if (in1 <= 0.0) return true;
        float y = p.y / size.y * 0.5 + 0.5;
        vec3 c = y < 0.45 ? mix(hi, mid, y / 0.45) : mix(mid, deep, (y - 0.45) / 0.55);
        float ray = atan(p.x, -(p.y + 27.0)), far = length(p + vec2(0.0, 27.0));
        c = mix(c, vec3(1.0), 0.07 * step(0.5, fract(ray * 2.5464791 + t * 0.04)) * (1.0 - smoothstep(18.0, 46.0, far)));     // light around the picture
        c = mix(c, vec3(1.0), 0.20 * (1.0 - smoothstep(6.0, 30.0, far)));
        float shine = p.x + p.y * 0.6 - mod(t + 0.35 * float(place), 5.0) * 190.0 + 150.0;
        if (shine > 0.0 && shine < 16.0) c = mix(c, vec3(1.0), 0.14);
        float pop = event > 0 ? max(menuBack((wait + 0.02) / 0.30), 0.02) : 1.0, hang = sin(t * 2.0 - float(place)) * 0.7;
        vec2 o = (p + vec2(0.0, 29.0 + floor(hang * menuPixels + 0.5) / menuPixels)) / (pop * 2.0);
        vec4 under = skillIcon(o + 12.0 - vec2(0.0, 1.2), i), pic = skillIcon(o + 12.0, i);
        c = mix(c, c * 0.45, under.a);
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 47.0), vec2(15.0, 4.0), 3.5, have, 0.35 + 0.35 * sin(t * 4.0), 1.0, px);
        c = mix(c, vec3(1.0), clamp(0.5 - (-d - 1.5) / px, 0.0, 1.0) * (0.55 + 0.25 * breath));
        color = vec4(mix(c, vec3(1.0), 0.75 * flash), 1.0);
        if (in1 < 1.0) color = mix(vec4(hi, a), color, in1);
        return true;
    }
    // ----- a tile with a skill of the player: 20 x 20, or 60 x 58 with its name on it -----
    bool big = (data.g & 4) != 0, mine = place == 1;
    vec2 size = big ? vec2(30.0, 29.0) : vec2(10.0);
    float flash = event == 2 && mine ? exp(-s * 3.0) : 0.0;
    float d = skillBox(p, size, big ? 5.0 : 3.0), in1 = clamp(0.5 - d / px, 0.0, 1.0), a = flash * exp(-max(d, 0.0) / 3.0) * (1.0 - smoothstep(3.0, 6.0, d));
    color = vec4(mix(hi, vec3(1.0), 0.6), a);
    if (in1 <= 0.0) return true;
    float y = p.y / size.y * 0.5 + 0.5;
    vec3 c = have > 0 ? mix(hi, deep, y) : mix(vec3(0.165, 0.18, 0.22), vec3(0.10, 0.11, 0.145), y);
    if (big) {
        vec4 pic = skillIcon((p + vec2(0.0, 11.0)) / 1.3333333 + 12.0, i);
        if (have == 0) pic.rgb = vec3(dot(pic.rgb, vec3(0.30, 0.59, 0.11))) * 0.5;
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 22.5), vec2(11.0, 3.0), 2.5, have, 0.0, have > 0 ? 1.0 : 0.5, px);
    } else {
        vec4 pic = skillIcon((p + vec2(0.0, 1.6)) / 0.6666667 + 12.0, i);
        if (have == 0) pic.rgb = vec3(dot(pic.rgb, vec3(0.30, 0.59, 0.11))) * 0.45;
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 7.6), vec2(4.3, 1.7), 1.0, have, 0.0, have > 0 ? 1.0 : 0.5, px);
    }
    c = mix(c, have == 3 ? vec3(1.0, 0.824, 0.243) : mix(c, vec3(1.0), have > 0 ? 0.35 : 0.10), clamp(0.5 - (-d - (big ? 1.2 : 0.7)) / px, 0.0, 1.0));
    color = vec4(mix(c, vec3(1.0, 0.97, 0.85), 0.85 * flash), in1);
    if (flash > 0.01) color.a = max(color.a, a);
    return true;
}
// ----- end of SKILLS -----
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
// ===== CARD: the ticket when the building of the objective is gone, see tools/card. vertexColor: red = age in ticks, green = which piece, alpha = 22, or 24 for the house =====
// texCoord0 is the place on the ticket, 0 to 306 and 0 to 122. The same numbers are in card.vsh.glsl.
const float CARD_W = 306.0, CARD_H = 122.0, CARD_S = 210.0;
const int CARD_HOUSE[64] = int[64](0,855311,2494224,2365724,3416080,2631209,3548701,2502951,3289391,4796955,2964024,3748922,7283231,5521192,3885383,2961273,5065283,6769704,5337382,8867097,7030587,4936790,10499116,8280884,6774089,6069534,6053727,8869451,7827523,4874630,12608020,9987134,8023641,10909477,7171181,9529430,9079120,7370879,10972509,8945514,6191775,11511091,11698773,8684931,10325612,7114171,9278357,14922036,11641207,11115921,10594216,9939656,13350794,11718291,11973549,8237036,12566205,14273188,13814465,11389415,15852203,13948373,15329764,16382452);
float cardHash(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.547); }
float cardIn(vec2 q, vec4 box) { return q.x > box.x && q.y > box.y && q.x < box.x + box.z && q.y < box.y + box.w ? 1.0 : 0.0; }
float cardPop(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 2.7 * p * p * p + 1.7 * p * p; }
// Whether there is paper here. The corners are round, there is half a hole at each end of the line between the two parts, and that line is rough when it is torn.
bool cardPaper(vec2 q, bool stub, float t) {
    vec2 edge = min(q, vec2(CARD_W, CARD_H) - q);
    if (edge.x < 0.0 || edge.y < 0.0 || edge.x + edge.y < 3.0) return false;
    float tear = CARD_S + (t > 132.0 ? floor(cardHash(floor(q.y / 2.0)) * 3.0) - 1.0 : 0.0);
    if (stub != (q.x > tear)) return false;
    return length(q - vec2(CARD_S, 0.0)) > 7.0 && length(q - vec2(CARD_S, CARD_H)) > 7.0;
}
vec3 cardPrint(vec2 q, float t) {
    vec3 c = vec3(0.953, 0.914, 0.824);
    vec2 i = floor(q);
    if (q.y < 17.0 || min(q.x, CARD_W - q.x) < 5.0) c = vec3(0.878, 0.314, 0.227);
    else if (abs(q.x - CARD_S) < 1.0) { if (mod(i.y - 9.0, 5.0) < 3.0 && i.x == CARD_S) c = vec3(0.718, 0.663, 0.533); }
    else if (cardIn(q, vec4(11.0, 22.0, 66.0, 62.0)) > 0.5) c = vec3(0.902, 0.847, 0.722);
    else if (i.y == 55.0 && q.x > 90.0 && q.x < CARD_S - 6.0 && mod(i.x, 2.0) < 1.0) c = vec3(0.718, 0.663, 0.533);
    else if (q.y > 98.0 && q.y < 112.0 && q.x > CARD_S + 13.0 && q.x < CARD_S + 77.0) {
        float n = floor((i.x - CARD_S - 13.0) / 2.0);
        if (mod(i.x - CARD_S - 13.0, 2.0) < 1.0 || mod(n * 7.0, 3.0) < 0.5) c = vec3(0.227, 0.173, 0.149);
    }
    return c;
}
float cardStroke(vec2 q, vec2 a, vec2 b, float done, float seed) {
    vec2 d = b - a;
    float all = length(d), f = dot(q - a, d) / (all * all), side = (q.x - a.x) * d.y / all - (q.y - a.y) * d.x / all;
    if (f < 0.0 || f > done) return 0.0;
    side += 1.2 * sin(f * 9.0 + seed) + 0.6 * sin(f * 23.0 + seed * 3.0);
    return abs(side) < 1.5 + 1.1 * sin(3.14 * min(1.0, f * 1.15)) + 0.6 * cardHash(floor(f * 40.0) + seed) ? 1.0 : 0.0;
}
bool cardDraw(out vec4 color) {
    if (vertexColor.a > 23.0) {     // the house
        ivec3 b = ivec3(vertexColor.rgb + 0.5);
        int all = b.r << 16 | b.g << 8 | b.b, n = (all >> (18 - 6 * int(clamp(texCoord0.x, 0.0, 3.99)))) & 63;
        if (n == 0) discard;
        vec3 c = vec3(float(CARD_HOUSE[n] >> 16), float((CARD_HOUSE[n] >> 8) & 255), float(CARD_HOUSE[n] & 255)) / 255.0;
        color = vec4(mix(c, vec3(dot(c, vec3(0.25)) + 0.118), texCoord0.y), 1.0);
        return true;
    }
    float t = vertexColor.r;
    int piece = int(vertexColor.g + 0.5);
    vec2 q = floor(texCoord0) + 0.5;
    color = vec4(0.0);
    if (piece < 2) {
        if (cardPaper(q, piece == 1, t)) {
            color = vec4(cardPrint(q, t), 1.0);
            // The pictures of the blocks are in another font, which may be drawn before this one. So they lie in holes with a dark edge.
            for (int i = 0; i < 3; i++) {
                float big = 9.0 * cardPop((t - 14.0 - float(i) * 3.0) / 6.0), far = max(abs(texCoord0.x - 94.5), abs(texCoord0.y - 24.5 - 11.0 * float(i)));
                if (t < 14.0 + float(i) * 3.0 || float(i) >= vertexColor.b || far > big * 0.5 + 1.0) continue;
                if (far < big * 0.5 - 0.25) discard;
                color.rgb = vec3(0.10, 0.086, 0.078);
            }
        } else if (cardPaper(q - vec2(2.0, 4.0), piece == 1, t)) color = vec4(0.0, 0.0, 0.0, 0.35);
    } else if (piece == 2) {
        float done = (t - 84.0) / 5.5, first = clamp(done, 0.0, 1.0), second = clamp(done - 1.0, 0.0, 1.0);
        first = 1.0 - pow(1.0 - first, 3.0); second = 1.0 - pow(1.0 - second, 3.0);
        if (cardStroke(q, vec2(15.0, 27.0), vec2(73.0, 79.0), first, 1.0) + cardStroke(q, vec2(73.0, 26.0), vec2(15.0, 80.0), second, 4.0) > 0.0) color = vec4(0.847, 0.149, 0.173, 1.0);
    } else if (piece == 3) {
        vec2 edge = vec2(32.0, 10.0) - abs(q);
        if (min(edge.x, edge.y) < 2.0 && edge.x + edge.y > 1.5) color = vec4(0.173, 0.373, 0.722, 0.92);
    } else {
        // Dust under the stamp. All of it falls equally fast, so every bit stays in its own slice of a circle.
        float s = t - 98.0, a = atan(texCoord0.y - 0.05 * s * s, texCoord0.x) / 6.2831853 * 26.0, n = floor(a), turn = (n + 0.5) / 26.0 * 6.2831853;
        vec2 d = texCoord0 - vec2(0.0, 0.05 * s * s) - vec2(cos(turn), sin(turn) * 0.8) * (26.0 + 46.0 * cardHash(n + 7.0)) * (1.0 - exp(-s / 5.0));
        if (max(abs(d.x), abs(d.y)) < 0.8 + cardHash(n) * 1.2) color = vec4(mix(vec3(0.769, 0.694, 0.518), vec3(0.953, 0.914, 0.824), cardHash(n + 3.0)), clamp((16.0 - s) / 6.0, 0.0, 1.0));
    }
    return true;
}
// ===== end of CARD =====
// ===== CITY MAP: the pieces of the minimap, see tools/map. text.vsh puts them in their place and says here with an alpha of 2 and more what each is:
// red = the colour, green = how much light, blue = which way the arrow looks, alpha = 2 + kind =====
bool mapDraw(out vec4 color) {
    color = vec4(0.0);
    if (vertexColor.a < 1.5) return false;
    if (vertexColor.a > 20.0) return cardDraw(color);
    int all = int(floor(vertexColor.r + 0.5)), kind = int(floor(vertexColor.a - 1.5));
    float light = vertexColor.g, pixel = 1.0;
    vec2 at = vec2(0.0);
    if (light >= 1.0) { // the minimap: 80 x 80
        pixel = floor(light);
        at = vec2(gl_FragCoord.x, ScreenSize.y - gl_FragCoord.y) / pixel - vec2(floor(ScreenSize.x / pixel + 0.01) - 44.0, 44.0);
        light = fract(light);
        if ((kind == 7 || kind == 14) && max(abs(at.x), abs(at.y)) > 40.0) discard;
    }
    vec3 c = vec3(float(all >> 12), float((all >> 6) & 63), float(all & 63)) / 63.0;
    vec2 q = texCoord0, step1 = max(fwidth(q), vec2(1e-5));
    float seed = vertexColor.b;
    color = vec4(c * light, 1.0);
    if (kind == 4) { // the arrow of the player, turned here so that its pixels stay on the grid. It points down when they face south
        vec2 p = (floor(at * 2.0) + 0.5) * 0.5; // half pixels, or a slow turn would go in visible steps
        p = vec2(abs(p.x * cos(seed) + p.y * sin(seed)), p.y * cos(seed) - p.x * sin(seed));
        float inside = min(5.4 - p.y - p.x * 2.0, p.y + 4.6 - max(0.0, 2.2 - p.x) * 0.9);
        if (inside < 0.0) discard;
        color.rgb = inside < 1.3 ? vec3(0.05) : vec3(1.0);
    } else if (kind == 15) { // the arrow of the objective: two sides, one in the light. It points up when the goal is straight ahead
        vec2 p = (floor(q * 2.0) + 0.5) * 0.5;
        p = vec2(p.x * cos(seed) + p.y * sin(seed), p.y * cos(seed) - p.x * sin(seed));
        float x = abs(p.x), inside = min((p.y + 11.0) * 0.406 - x * 0.914, (4.5 + x * 0.5 - p.y) * 0.894);
        if (inside < 0.0) discard;
        color.rgb = inside < 1.3 ? vec3(0.07, 0.04, 0.04) : p.x < 0.0 ? mix(c, vec3(1.0), 0.18) : c * 0.74;
    } else if (kind == 12 || kind == 13) { // somebody else, or a place, 8 x 8 pixels
        vec2 p = abs(floor(q) + 0.5);
        float d = kind == 12 ? length(p) : p.x + p.y;
        if (d > (kind == 12 ? 3.85 : 4.1)) discard;
        color.rgb = d > (kind == 12 ? 2.95 : 3.1) ? vec3(0.05) : c;
    }
    if (kind == 11) {
        float m = max(abs(q.x), abs(q.y));
        if (m < 40.0 || (abs(q.x) > 40.9 && abs(q.y) > 40.9)) discard;
        color = m < 41.0 ? vec4(0.19, 0.195, 0.205, 1.0) : vec4(0.045, 0.045, 0.05, 1.0);
    }
    if (kind == 14) { // a house on the minimap, with a thin dark line
        vec2 e = min(q, 1.0 - q) / step1;
        if (min(e.x, e.y) < pixel) color.rgb *= 0.62;
    }
    return true;
}
// ===== end of CITY MAP =====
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

void main() {
    #ifdef IS_GRAYSCALE
    vec4 texColor = texture(Sampler0, texCoord0).rrrr;
    #else
    vec4 texColor = texture(Sampler0, texCoord0);
    #endif

    vec4 color = texColor * vertexColor * ColorModulator;

    #if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
    vec4 drawn;
    if (mapDraw(drawn) || menuDraw(drawn)) {
        color = drawn * ColorModulator;
        if (color.a < 0.004) discard;
    } else
#endif
    if (color.a < 0.1) {
        discard;
    }

    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    fragColor = calculateFinalColor(color);
    #endif
}
