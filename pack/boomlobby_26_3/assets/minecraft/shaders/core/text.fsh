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
vec3 menuCity(int i) {
    return i == 0 ? vec3(.424, .765, .286) : i == 1 ? vec3(.306, .608, 1.) : i == 2 ? vec3(1., .769, .169) : i == 3 ? vec3(1., .475, .102) : vec3(.918, .231, .306);
}
vec3 menuHex(int c) { return vec3(float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)) / 255.0; }
float menuOut(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - p * p * p; }
float menuBack(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 2.4 * p * p * p + 1.4 * p * p; }
bool menuIn(vec2 q, vec2 a, vec2 size) { return all(greaterThanEqual(q, a)) && all(lessThan(q, a + size)); }
// The pictures are 256 x 256 in pack/, but most of that is empty. tools/pack_small.py makes them smaller in the finished pack: the rows from the top until the last one with
// something in it, and the last two rows, pixel after pixel in a square of n x n. text.vsh says where that is in the texture. p: the place in the 256 x 256.
vec4 menuTexel(ivec2 p) {
    int n = menuBox.z;
    if (n == 256) return texelFetch(Sampler0, p, 0);
    int i = p.y * 256 + p.x;
    if (i >= 65024) i += n * n - 65536;
    else if (i >= n * n) return vec4(0.0);
    int y = int((float(i) + 0.5) / float(n));
    return texelFetch(Sampler0, menuBox.xy + ivec2(i - y * n, y), 0);
}
// Letters and signs: size pixels of the texture from its pixel from, with o as the corner on the page and z on the page for one pixel. Both snap to the pixels of the
// screen, so every line of a letter is equally wide. 1 on a letter, 2 on the shadow of one, which is one pixel to the right and lower, 0 beside it.
float menuPixels = 1.0; // pixels of the screen for 1 on the page
float menuSnap(float z) { return max(1.0, floor(z * menuPixels + 0.49)) / menuPixels; }
bool menuArt(vec2 q, ivec2 from, ivec2 size) {
    ivec2 t = ivec2(floor(q));
    return all(greaterThanEqual(t, ivec2(0))) && all(lessThan(t, size)) && menuTexel(from + t).a > 0.05;
}
int menuText(vec2 q, vec2 o, float z, ivec2 from, ivec2 size) {
    q = (q - floor(o * menuPixels + 0.49) / menuPixels) / menuSnap(z);
    return menuArt(q, from, size) ? 1 : menuArt(q - 1.0, from, size) ? 2 : 0;
}
// ----- The cities. A picture is no picture but a whole city of 160 x 160 cells, see city.py for what each pixel means. A ray walks through it for every pixel on
// the screen, in every frame again, so it is sharp in every window and turns as smoothly as the game runs. -----
ivec4 menuData(int i) { return ivec4(menuTexel(ivec2(i & 255, i >> 8)) * 255.0 + 0.5); }
int menuBrick(ivec3 c) { // the number of the brick in this place, 0 is air
    ivec4 column = menuData(c.z * 40 + c.x);
    if (c.y >= column.b) return 0;
    int k = column.r + 256 * column.g + c.y;
    ivec4 two = menuData(1600 + (k >> 1));
    return (k & 1) == 0 ? two.r + 256 * two.g : two.b + 256 * two.a;
}
bool menuSolid(ivec3 c, int start, int high) {
    if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, ivec3(160, high * 4, 160)))) return false;
    int n = menuBrick(c >> 2);
    return n > 0 && menuData(start + n * 16 - 16 + (c.y & 3) * 4 + (c.z & 3))[c.x & 3] > 0;
}
// axis: through which side the ray came, 0 x, 1 y, 2 z. It starts at o and d has a length of 1.
bool menuRay(vec3 o, vec3 d, int start, int high, out float dist, out int axis, out int colour) {
    d = mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5)));
    vec3 inv = 1.0 / d, size = vec3(160.0, float(high * 4), 160.0), a = -o * inv, b = (size - o) * inv, near = min(a, b), far = max(a, b);
    dist = max(max(near.x, near.y), max(near.z, 0.0));
    float end = min(far.x, min(far.y, far.z));
    axis = near.x == dist ? 0 : near.y == dist ? 1 : 2;
    colour = 0;
    if (dist >= end) return false;
    ivec3 way = ivec3(sign(d)), c = clamp(ivec3(floor((o + d * (dist + 1e-3)) * 0.25)), ivec3(0), ivec3(39, high - 1, 39));
    vec3 one = abs(inv), next = (vec3(c + max(way, ivec3(0))) * 4.0 - o) * inv;
    for (int i = 0; i < 110; i++) {
        int n = menuBrick(c);
        if (n > 0) {
            n = start + n * 16 - 16;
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
// What one ray sees. edge: whether the border of a cell runs through a pixel that is this wide.
// near: how far the ray beside it went, through which side, how much sun and how open it was there. What is close to that has the same light, so it is only looked up once.
vec4 menuSee(vec3 o, vec3 d, int city, int start, int high, float wide, inout vec4 near, out bool edge) {
    float dist, unused;
    int axis, colour, x1, x2;
    edge = false;
    if (!menuRay(o, d, start, high, dist, axis, colour)) return vec4(0.0);
    if (abs(dist - near.x) > 2.0 || float(axis) != near.y) {
        vec3 n = vec3(0.0), p = o + d * dist;
        n[axis] = -sign(d[axis]);
        ivec3 c = ivec3(floor(p - n * 0.01)), out1 = c + ivec3(n), u = axis == 0 ? ivec3(0, 1, 0) : ivec3(1, 0, 0), w = axis == 2 ? ivec3(0, 1, 0) : ivec3(0, 0, 1);
        vec2 at = vec2(dot(p - vec3(c), vec3(u)), dot(p - vec3(c), vec3(w)));
        float foot = wide * dist * 0.5 / max(abs(d[axis]), 0.15);
        edge = any(lessThan(at, vec2(foot))) || any(greaterThan(at, vec2(1.0 - foot)));
        // Corners and the foot of a wall are darker. Only the side of the cell that is closest is looked at.
        vec2 much = abs(at - 0.5) + 0.5;
        float open = mix(0.72, 1.0, clamp(p.y / 26.0 + 0.25, 0.0, 1.0));
        if (menuSolid(out1 + (at.x < 0.5 ? -u : u), start, high)) open *= 1.0 - 0.42 * much.x;
        if (menuSolid(out1 + (at.y < 0.5 ? -w : w), start, high)) open *= 1.0 - 0.42 * much.y;
        vec3 sun = normalize(vec3(0.62, 0.78, 0.38));
        float light = max(dot(n, sun), 0.0);
        if (light > 0.0 && menuRay(p + n * 0.02, sun, start, high, unused, x1, x2)) light = 0.0;
        near = vec4(dist, float(axis), light, open * (n.y > 0.5 ? 0.85 : axis == 0 ? 0.62 : 0.52));
    }
    vec3 warm = city < 2 ? vec3(1.0, 0.93, 0.80) : city == 2 ? vec3(1.0, 0.80, 0.55) : city == 3 ? vec3(1.0, 0.78, 0.62) : vec3(1.0, 0.74, 0.55);
    vec3 cool = city < 2 ? vec3(0.62, 0.76, 1.0) : city == 2 ? vec3(0.78, 0.70, 0.90) : city == 3 ? vec3(0.58, 0.55, 0.95) : vec3(0.52, 0.42, 0.72);
    vec3 base = pow(menuTexel(ivec2(colour, 254)).rgb, vec3(2.2)), lit = base * (warm * near.z * 2.3 + cool * near.w);
    return vec4(pow(lit / (1.0 + lit * 0.35) * 1.18, vec3(1.0 / 2.2)), 1.0);
}
// at: where on the picture, from -1 to 1 in x, y up. step1: how much of that one pixel on the screen is. angle: how far it is turned.
vec4 menuCityAt(vec2 at, vec2 step1, int city, float angle) {
    ivec3 head = ivec3(menuTexel(ivec2(0, 254)).rgb * 255.0 + 0.5);
    int start = head.r + 256 * head.g;
    float cell = city == 0 ? 1.0 : city == 1 ? 1.5 : float(city), aim = city == 0 ? 47.0 : city == 1 ? 26.0 : city == 2 ? 17.0 : city == 3 ? 11.0 : 8.0;
    vec3 eye = vec3(cos(angle) * 312.0, 163.0 + 25.0 / cell, sin(angle) * 312.0), front = normalize(vec3(0.0, aim, 0.0) - eye), right = normalize(vec3(-front.z, 0.0, front.x)), up = cross(right, front);
    const float K = 0.3541186; // tan of half of 39 degrees
    eye += vec3(80.0, 0.0, 80.0);
    bool edge, no;
    vec4 near = vec4(-9.0), sum = menuSee(eye, normalize(front + (right * at.x + up * at.y) * K), city, start, head.b, step1.x * K, near, edge);
    if (!edge && sum.a > 0.0) return sum;
    // The border of a cell: three more rays, so it is smooth.
    vec2 j = step1 * 0.37;
    sum += menuSee(eye, normalize(front + (right * (at.x + j.x * 0.35) + up * (at.y + j.y)) * K), city, start, head.b, 0.0, near, no);
    sum += menuSee(eye, normalize(front + (right * (at.x - j.x) + up * (at.y - j.y * 0.35)) * K), city, start, head.b, 0.0, near, no);
    sum += menuSee(eye, normalize(front + (right * (at.x + j.x * 0.75) + up * (at.y - j.y * 0.75)) * K), city, start, head.b, 0.0, near, no);
    return sum.a > 0.0 ? vec4(sum.rgb / sum.a, sum.a * 0.25) : vec4(0.0);
}
// How deep a button is pressed, from 0 to 1.
float menuPress(float s, bool me) {
    if (!me || s > 0.28) return 0.0;
    return s < 0.06 ? s / 0.06 : s < 0.14 ? 1.0 : 1.0 - menuOut((s - 0.14) / 0.14);
}
// The Bedrock button: dark line, light edge, flat face, thick lower edge that goes away when it is pressed.
vec4 menuButton(vec2 q, vec2 size, vec3 face, vec3 light, vec3 low, float down) {
    q.y -= down;
    size.y -= down;
    if (!menuIn(q, vec2(0.0), size)) return vec4(0.0);
    if (!menuIn(q, vec2(1.0), size - 2.0)) return vec4(LINE, 1.0);
    float face_h = size.y - 2.0 - 3.0 + down;
    if (q.y >= 1.0 + face_h) return vec4(low, 1.0);
    return vec4(menuIn(q, vec2(2.0), vec2(size.x - 4.0, face_h - 2.0)) ? face : light, 1.0);
}
vec3 menuSky(int i, vec2 at, vec2 size, float t) {
    float h = floor(clamp(at.y / size.y, 0.0, 0.999) * 14.0) / 13.0;
    vec3 c = i == 0 ? mix(menuHex(0x7CC4F5), menuHex(0xD8F1FF), h) : i == 1 ? mix(menuHex(0x3E8FE0), menuHex(0xA5D8FA), h) : i == 2 ? mix(menuHex(0xF08A3E), menuHex(0xFFE09A), h)
            : i == 3 ? mix(menuHex(0x5A3A8A), menuHex(0xFF9A62), h) : mix(menuHex(0x3A0A1C), menuHex(0xE0432E), h);
    if (size.x < 90.0) return c;
    if (i < 3) { // square clouds that drift
        for (int k = 0; k < 5; k++) {
            float w = 26.0 + float((k * 7) % 19);
            vec2 o = vec2(mod(float(k * 83) + t * float(4 + k), size.x + 70.0) - 50.0, 9.0 + mod(float(k * 37), size.y * 0.4));
            if (menuIn(at, o, vec2(w, 5.0)) || menuIn(at, o + vec2(6.0, -4.0), vec2(floor(w * 0.5), 4.0))) c = mix(c, vec3(1.0), 0.55 * clamp(floor((at.x - 90.0) / 8.0) / 5.0, 0.0, 1.0)); // not behind the name
        }
    } else for (int k = 0; k < 24; k++) { // stars, or sparks that rise
        float fk = float(k);
        vec2 o = i == 4 ? vec2(mod(fk * 61.0 + t * 6.0, size.x), size.y - mod(fk * 29.0 + t * (9.0 + mod(fk, 5.0)), size.y)) : vec2(mod(fk * 61.0 + t * 2.0, size.x), mod(fk * 31.0, size.y * 0.6));
        if (menuIn(at, o, vec2(1.5))) c = mix(c, i == 4 ? vec3(1.0, 0.7, 0.25) : vec3(1.0), 0.3 + 0.6 * abs(sin(t * 1.5 + fk)));
    }
    return c;
}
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
        color = menuButton(p, size, menuHex(on ? 0xD0D1D4 : 0x48494A), menuHex(on ? 0xECEDEE : 0x6D6D6E), menuHex(on ? 0x58585A : 0x313233), down);
        float w = float(wide.b) * menuSnap(1.0), x = 29.5 - (w + 8.0) * 0.5;
        int ink = menuText(p, vec2(x + 8.0, 5.0 + down), 1.0, ivec2(0), ivec2(wide.b, 5));
        if (ink == 1) color.rgb = on ? LINE : vec3(1.0);
        else if (ink == 2 && !on) color.rgb = vec3(0.12);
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
        return vec4(shopLight(menuTexel(ivec2(colour, 254)).rgb, light, open, tint * max(dot(n, back), 0.0) * 1.1), 1.0);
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
// ----- SKILLS: the skill tree, /skills. From tools/skills/skills.glsl. Its kinds are 60 to 64, the pictures come from pieces.py beside it, and SkillPage.java in BoomVoxels puts it
// on the page. Every hexagon is the same picture in another place. Its color says which one it is and how it looks:
//   green = 8 * which one + 4 when there is a way to it + how many ranks the player has. 24 is the one in the middle, 25 and 26 are a big and a small Skill Point
//   blue % 16 = 8 when it is chosen + 4 when it can be bought now + 1 the page opens, 2 it was just bought or opened, 3 it was just chosen
const vec2 SKILL_AT[25] = vec2[25](vec2(165.0, 69.5), vec2(119.0, 69.5), vec2(96.0, 109.5), vec2(73.0, 69.5), vec2(50.0, 109.5), vec2(27.0, 69.5), vec2(234.0, 29.5), vec2(257.0, 69.5), vec2(188.0, 29.5), vec2(303.0, 69.5), vec2(280.0, 29.5), vec2(142.0, 29.5), vec2(188.0, 109.5), vec2(142.0, 109.5), vec2(165.0, 149.5), vec2(119.0, 149.5), vec2(73.0, 149.5), vec2(27.0, 149.5), vec2(234.0, 109.5), vec2(211.0, 149.5), vec2(280.0, 109.5), vec2(326.0, 109.5), vec2(349.0, 69.5), vec2(372.0, 109.5), vec2(211.0, 69.5));
const float SKILL_R = 25.4;
vec3 skillTint(int b, int which) { // light middle, color, dark edge, glow
    if (b == 0) return which == 0 ? menuHex(0xFF6A55) : which == 1 ? menuHex(0xE01F24) : which == 2 ? menuHex(0x8F0714) : vec3(1.0, 0.27, 0.23);
    if (b == 1) return which == 0 ? menuHex(0x5CC4FF) : which == 1 ? menuHex(0x1680DC) : which == 2 ? menuHex(0x0A3F8E) : vec3(0.24, 0.65, 1.0);
    if (b == 2) return which == 0 ? menuHex(0x5FE07A) : which == 1 ? menuHex(0x14A843) : which == 2 ? menuHex(0x055A26) : vec3(0.24, 0.90, 0.43);
    if (b == 3) return which == 0 ? menuHex(0xDC6CFF) : which == 1 ? menuHex(0xA31FD0) : which == 2 ? menuHex(0x560A7E) : vec3(0.80, 0.31, 1.0);
    return which == 0 ? menuHex(0xFFE27A) : which == 1 ? menuHex(0xF0A21A) : which == 2 ? menuHex(0x9A5208) : vec3(1.0, 0.75, 0.24);
}
// How far from the edge of a hexagon with its tip up. Below 0 is inside.
float skillHex(vec2 p, float r) { p = abs(p); return max(p.x, p.x * 0.5 + p.y * 0.8660254) - r * 0.8660254; }
vec4 skillIcon(vec2 p, int i) { // p in 24 pixels
    ivec2 t = ivec2(floor(p));
    return any(lessThan(t, ivec2(0))) || any(greaterThan(t, ivec2(23))) ? vec4(0.0) : menuTexel(ivec2(i % 10, i / 10) * 24 + t);
}
// Smooth letters, see smooth.py: how far a point is from the edge of a letter, in pixels of the picture. More than 0 is inside.
float skillEdge(vec2 q, int part, ivec2 low, ivec2 high) {
    q -= 0.5;
    ivec2 t = ivec2(floor(q));
    vec2 f = q - vec2(t);
    float a = menuTexel(clamp(t, low, high))[part], b = menuTexel(clamp(t + ivec2(1, 0), low, high))[part];
    float c = menuTexel(clamp(t + ivec2(0, 1), low, high))[part], d = menuTexel(clamp(t + 1, low, high))[part];
    return (mix(mix(a, b, f.x), mix(c, d, f.x), f.y) * 255.0 - 128.0) / 32.0;
}
// A word with a dark edge, so it can be read on top of an icon. middle: of its capitals. z: how big. one: pixels of the screen for 1 on the page
void skillText(inout vec3 c, vec2 p, vec2 middle, float z, int word, vec3 ink, float one) {
    ivec4 at = menuData(248 * 256 + word);
    if (at.b == 0) return;
    vec2 q = (p - middle) * 2.5 / z + vec2(float(at.b) * 0.5, 11.75);
    if (q.x < 0.0 || q.y < 0.0 || q.x > float(at.b) || q.y > 26.0) return;
    float d = skillEdge(q + vec2(at.rg), menuData(249 * 256 + word).r, at.rg, at.rg + ivec2(at.b, 26) - 1) / 2.5 * z * one;
    c = mix(c, vec3(0.03, 0.03, 0.05), 0.92 * clamp(0.5 + d + 0.85 * one, 0.0, 1.0));
    c = mix(c, ink, clamp(0.5 + d, 0.0, 1.0));
}
const float SKILL_SIZE[4] = float[4](2.00, 1.00, 0.80, 0.75);
const vec3 SKILL_INK[7] = vec3[7](vec3(1.0), vec3(0.816, 0.820, 0.831), vec3(0.608, 0.620, 0.659), vec3(1.0, 0.824, 0.243), vec3(0.608, 0.910, 0.416), vec3(1.0, 0.706, 0.353), vec3(0.467, 0.471, 0.494));
// The glass of a hexagon.
vec3 skillFace(vec2 p, int b, float r) {
    vec3 hi = skillTint(b, 0), mid = skillTint(b, 1), deep = skillTint(b, 2);
    float far = clamp(length(p + vec2(0.0, r * 0.12)) / (r * 1.02), 0.0, 1.0);
    vec3 c = far < 0.5 ? mix(hi, mid, far * 2.0) : mix(mid, deep, far * 2.0 - 1.0);
    float y = (p.y + r) / (2.0 * r);
    c = mix(c, vec3(1.0), y < 0.42 ? mix(0.34, 0.03, y / 0.42) : 0.03 * max(0.0, 1.0 - (y - 0.42) / 0.18));
    c = mix(c, vec3(0.0), 0.34 * clamp((y - 0.6) / 0.4, 0.0, 1.0));
    if (length((p + vec2(0.0, r * 1.05)) / vec2(r * 1.35, r * 0.92)) < 1.0) c = mix(c, vec3(1.0), 0.13);
    return c;
}
bool skillDraw(vec2 at1, float unit, ivec3 what, ivec3 wide, vec2 step1, ivec3 data, float s, float t, out vec4 color) {
    color = vec4(0.0);
    vec2 q = at1 * unit;
    float px = 1.0 / menuPixels;
    int i = min(data.g >> 3, 26), have = data.g & 3, clicked = data.b & 15, event = clicked & 3;
    bool open = (data.g & 4) != 0, sel = (clicked & 8) != 0, can = (clicked & 4) != 0;
    int b = i < 24 ? i / 6 : 4;
    vec2 at = SKILL_AT[min(i, 24)];
    float late = length(at - SKILL_AT[24]) * 0.0022, come = event == 1 && i < 25 ? clamp(menuBack((s - 0.05 - late) / 0.34), 0.0, 1.2) : 1.0;
    if (what.r == 65) { // a letter. red - 100: which one, green: its size and color, blue: how much further to the right it is, in 12ths
        int which = clamp(data.r - 100, 0, 93);
        float size = SKILL_SIZE[data.g >> 5 & 3];
        vec2 p = (q - vec2(3.0 + float(clicked) / 12.0, floor(21.0 * menuPixels + 0.5) / menuPixels)) / size * 3.0 + vec2(4.0, 25.0);
        if (p.x < 0.0 || p.y < 0.0 || p.x > 32.0 || p.y > 32.0) return true;
        ivec2 cell = ivec2(which % 8, which / 8 % 7) * 32;
        float d = skillEdge(p + vec2(cell), which / 56, cell, cell + 31) * size / 3.0 * menuPixels, ink = clamp(0.5 + d, 0.0, 1.0);
        color = vec4(mix(vec3(0.03, 0.03, 0.05), SKILL_INK[min(data.g & 31, 6)], ink), max(ink, 0.55 * clamp(0.5 + d + 0.6 * menuPixels, 0.0, 1.0)));
        return true;
    }
    if (what.r == 61) { // the light behind a hexagon
        vec2 p = q - unit * 0.5;
        float d = skillHex(p, SKILL_R * come);
        if (come < 0.05) return true;
        float breath = can ? 0.72 + 0.20 * sin(t * 3.1415927 - late * 9.0) : 0.34, a = exp(-max(d, 0.0) / (can || sel ? 6.0 : 4.0)) * breath;
        vec3 c = skillTint(b, 3);
        if (sel) { c = mix(c, vec3(1.0), 0.55); a = exp(-max(d, 0.0) / 6.5) * (0.92 + 0.08 * sin(t * 6.2831853)); }
        if (event == 2 && s < 1.2) { // a ring that runs away from it
            float ring = s * 60.0 * (1.0 - s * 0.28), w = 1.5 + 2.5 * s;
            c = mix(c, vec3(1.0, 0.9, 0.55), 0.6 * (1.0 - s / 1.2));
            a = max(a, (1.0 - smoothstep(w, w + 1.5, abs(d - ring))) * (1.0 - s / 1.2));
        }
        a *= 1.0 - smoothstep(18.0, 26.0, d);                    // nothing is left at the edge of the picture
        // and nothing at the edge of the page, where the game cuts everything off
        vec2 page = at + p, edge = min(page, vec2(400.0, 179.0) - page);
        a *= smoothstep(0.0, 4.0, edge.x) * smoothstep(0.0, 4.0, edge.y);
        color = vec4(c, clamp(a, 0.0, 1.0));
        return true;
    }
    if (what.r == 64) { // the whole screen gets dark, so the tree stands out everywhere. This one hangs on the title of the dialog, which the game does not cut off
        color = vec4(0.012, 0.016, 0.03, 0.70 * (event == 1 ? menuOut(s / 0.25) : 1.0));
        return true;
    }
    if (what.r == 62) { // the glass behind the tree, and the X. q 12, 12 is the corner of the page
        // The game draws a white line around the text after every click, until the next page comes. This frame lies on top of it. Where it is depends on the size:
        // green says where it ends below, and blue where it starts above.
        vec2 p = q - 12.0, from = vec2(0.0, -4.0 - float(clicked) / 16.0), to = vec2(400.0, 170.0 + float(data.g) / 8.0), edge = min(p - from, to - p);
        float d = min(edge.x, edge.y);
        if (d < -px * 0.5) return true;
        color = vec4(0.09, 0.11, 0.17, 0.30);
        if (d < 1.4) {
            float along = p.x + p.y, run = max(0.0, 1.0 - abs(fract(along / 420.0 - t * 0.10) - 0.5) * 14.0);
            color = vec4(mix(vec3(0.17, 0.19, 0.25), vec3(0.62, 0.68, 0.80), run), 1.0);
        }
        vec2 x = (p - vec2(390.0, 11.0)), y = x - 0.9;
        float far = min(abs(x.x - x.y), abs(x.x + x.y)) * 0.7071, shade = min(abs(y.x - y.y), abs(y.x + y.y)) * 0.7071;
        if (max(abs(x.x), abs(x.y)) < 5.0 && far < 1.1) color = vec4(1.0);
        else if (max(abs(y.x), abs(y.y)) < 5.0 && shade < 1.1) color = vec4(0.0, 0.0, 0.0, 0.75);
        return true;
    }
    if (what.r == 63) { // the card of the chosen one. green: its color. q 2, 2 is its corner
        vec2 p = q - 2.0, size = vec2(float(wide.r + 256 * wide.g) - 4.0, 38.0);
        float in1 = event == 1 ? menuOut((s - 0.25) / 0.3) : event == 3 ? menuOut(s / 0.18) : 1.0;
        p.y -= (1.0 - in1) * 8.0;
        if (!menuIn(p, vec2(0.0), size)) return true;
        int k = data.g & 3;
        color = vec4(mix(skillTint(k, 1) * 0.58, skillTint(k, 2) * 0.42, p.y / size.y), 1.0);
        float slide = p.x + p.y - mod(t * 0.22, 2.0) * 220.0 + 40.0;
        if (slide > 0.0 && slide < 16.0) color.rgb += 0.05;
        if (!menuIn(p, vec2(1.0), size - 2.0)) color.rgb = vec3(1.0);
        else if (p.y < 2.0) color.rgb = mix(color.rgb, vec3(1.0), 0.18);
        if (event == 2) color.rgb = mix(color.rgb, vec3(1.0), 0.45 * exp(-s * 6.0));
        color.a = in1;
        return true;
    }
    // ----- a hexagon. 0, 0 is its middle -----
    vec2 p = q - unit * 0.5;
    if (i >= 25) { // only a Skill Point, 24 or 8 wide
        float one = i == 25 ? 1.0 : 1.0 / 3.0;
        if (event == 1 && i == 25) one *= max(menuBack((s - 0.25) / 0.35), 0.01);
        if (event == 2 && i == 25) one *= 1.0 + 0.35 * exp(-s * 6.0) * cos(s * 18.0);
        vec2 o = i == 25 ? vec2(0.0, -12.5) : vec2(0.0, 13.5);
        color = skillIcon((p - o) / one + 12.0, 25);
        if (color.a > 0.0 && i == 25) { float x = p.x + p.y + 12.5 - (mod(t, 4.0) * 60.0 - 30.0); if (x > 0.0 && x < 5.0) color.rgb = mix(color.rgb, vec3(1.0), 0.45); }
        return true;
    }
    if (come < 0.05) return true;
    bool middle = i == 24;
    ivec4 know = menuData(250 * 256 + i);
    int ranks = max(know.r, 1);
    bool full = !middle && have >= ranks, lock = !open && !middle;
    float grow = come;
    if (sel && event == 3) grow *= 1.0 + 0.07 * exp(-s * 9.0) * cos(s * 24.0);
    if (event == 2) grow *= 1.0 + 0.10 * exp(-s * 6.0) * cos(s * 16.0);
    p /= grow;
    px /= grow;
    float r = SKILL_R + (sel ? 0.9 : 0.0), d = skillHex(p, r), inside = clamp(0.5 - d / px, 0.0, 1.0);
    if (inside <= 0.0) return true;
    vec3 c = skillFace(p, b, SKILL_R);
    float dim = lock ? 0.66 : middle || have > 0 ? 0.0 : 0.10;
    if (event == 2 && have == 0 && open) dim = mix(0.66, dim, smoothstep(0.1, 0.6, s));      // there is a way to it now
    c = mix(c, vec3(0.035, 0.04, 0.06), dim);
    // A light goes over the whole tree now and then.
    if (!lock) {
        vec2 page = at + p;
        float shine = page.x + page.y * 0.6 - mod(t, 7.0) * 260.0 + 60.0;
        if (shine > 0.0 && shine < 26.0) c = mix(c, vec3(1.0), 0.16 * (1.0 - abs(shine - 13.0) / 13.0));
    }
    // the edge: white, and gold for the part of the ranks that they have, clockwise from the top
    float thick = lock ? 0.9 : sel ? 2.7 : have > 0 ? 2.3 : 1.7, e = clamp(0.5 - (-d - thick) / px, 0.0, 1.0);
    float turn = fract(atan(p.x, -p.y) / 6.2831853 + 1.0), part = float(have) / float(ranks);
    if (event == 2 && have > 0) part = mix(float(have - 1) / float(ranks), part, menuOut(s / 0.45));
    vec3 line = lock ? mix(c, vec3(1.0), 0.28) : !middle && turn < part ? vec3(1.0, 0.824, 0.243) : vec3(1.0);
    if (sel) { float in2 = clamp(0.5 - (abs(-d - thick - 0.7) - 0.7) / px, 0.0, 1.0); c = mix(c, skillTint(b, 2) * 0.35, 0.85 * in2); }
    vec4 pic = skillIcon((p + vec2(0.0, 4.0)) + 12.0, i);
    float beat = can && !sel ? 0.10 * (0.5 + 0.5 * sin(t * 3.1415927 - late * 9.0)) : 0.0;
    c = mix(c, vec3(1.0), beat);
    c = mix(c, lock ? pic.rgb * 0.50 : pic.rgb, pic.a);
    c = mix(c, line, e);
    vec3 gold = vec3(1.0, 0.824, 0.243), ink = lock ? menuHex(0xA3A6B0) : vec3(1.0);
    if (!middle) {
        int k = (ranks == 1 ? 0 : ranks == 2 ? 2 : 5) + min(have, ranks);
        float one = 1.0 / px;
        skillText(c, p, vec2(0.0, -16.2), 0.72, 48 + k, lock ? menuHex(0xA3A6B0) : have > 0 ? gold : vec3(1.0), one);
        bool two = menuData(248 * 256 + i).b > 0;
        skillText(c, p, vec2(0.0, 4.3), 0.75, i, ink, one);
        skillText(c, p, vec2(0.0, two ? 10.9 : 8.4), 0.75, 24 + i, ink, one);
        if (full) skillText(c, p, vec2(0.0, 17.0), 0.7, 60, gold, one);
        else {
            vec4 point = skillIcon((p - vec2(-3.5, 17.2)) * 3.0 + 12.0, 25);
            c = mix(c, lock ? point.rgb * 0.55 : point.rgb, point.a);
            skillText(c, p, vec2(3.8, 17.1), 0.72, 56 + know.g, lock ? menuHex(0xA08A4C) : gold, one);
        }
    }
    if (event == 2 && have > 0) c = mix(c, vec3(1.0, 0.97, 0.85), 0.85 * exp(-s * 5.5));
    color = vec4(c, inside);
    return true;
}
// ----- end of SKILLS -----
// ===== CARD: "WELL DONE!", see tools/card. vertexColor: red = age in ticks, blue = pixels of the screen for one of the interface =====
// The letters W E L D O N ! are 9 squares high. Each number is a row of one, its first bit is on the left.
const int CARD_ABC[63] = int[63](455, 455, 471, 471, 511, 511, 511, 495, 198, 63, 63, 7, 31, 31, 7, 7, 63, 63, 7, 7, 7, 7, 7, 7, 7, 63, 63, 31, 63, 119, 119, 119, 119, 119, 63, 31, 62, 127, 119, 119, 119, 119, 119, 127, 62, 231, 239, 239, 255, 255, 247, 247, 231, 231, 7, 7, 7, 7, 7, 2, 0, 7, 7);
const int CARD_WIDE[7] = int[7](9, 6, 6, 7, 7, 8, 3), CARD_AT[10] = int[10](0, 10, 17, 24, 0, 34, 42, 50, 59, 66);     // how wide they are, and where each one of the words starts
const float CARD_ALL = 69.0;
const int CARD_WORD[10] = int[10](0, 1, 2, 2, -1, 3, 4, 5, 1, 6);
float cardHash(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.547); }
float cardOut(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - p * p * p; }
float cardBack(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 3.2 * p * p * p + 2.2 * p * p; }
void cardOver(inout vec4 under, vec3 c, float a) { float all = a + under.a * (1.0 - a); under = vec4(all > 0.0 ? (c * a + under.rgb * under.a * (1.0 - a)) / all : vec3(0.0), all); }
bool cardBit(int l, vec2 p) {
    ivec2 c = ivec2(floor(p));
    return c.x >= 0 && c.x < 9 && c.y >= 0 && c.y < 9 && ((CARD_ABC[l * 9 + c.y] >> c.x) & 1) == 1;
}
// 0 nothing, 1 the thick dark line around, 2 the side under it, 3 the face
int cardLetter(int l, vec2 p) {
    if (cardBit(l, p)) return 3;
    if (cardBit(l, p - vec2(0.0, 0.5)) || cardBit(l, p - vec2(0.0, 1.0))) return 2;
    for (int i = 0; i < 4; i++) {
        vec2 o = vec2(i < 2 ? -0.75 : 0.75, (i & 1) == 0 ? -0.75 : 0.75);
        if (cardBit(l, p + o) || cardBit(l, p + o - vec2(0.0, 1.0))) return 1;
    }
    return 0;
}
// How letter i stands at this moment. x and y = moved by, z = how big, w = how clear
vec4 cardPose(int i, float t) {
    float p = (t - 2.0) / 7.0;                      // thrown out of the middle
    float shake = 3.0 * exp(-max(t - 3.0, 0.0) * 0.22);
    return vec4((CARD_ALL * 0.5 - float(CARD_AT[i] + 3)) * 4.0 * (1.0 - cardBack(p)) + shake * (cardHash(floor(t * 1.5)) - 0.5) * 2.0, shake * (cardHash(floor(t * 1.5) + 9.0) - 0.5) * 2.0,
        0.25 + 0.75 * cardBack(p) + 0.25 * sin(clamp((t - 7.0) / 5.0, 0.0, 1.0) * 3.14159), clamp(p * 5.0, 0.0, 1.0));
}
// Squares that fly out of a place and fall. All fall equally fast, so every one stays in its own slice of a circle, and only one slice has to be looked at.
void cardBits(inout vec4 c, vec2 q, vec2 from, float slices, float lo, float hi, float speed, float t, float seed) {
    if (t <= 0.0) return;
    vec2 p = q - from - vec2(0.0, 0.055 * t * t);
    float a = atan(p.y, p.x) / 6.2831853 * slices, n = floor(a);
    float turn = (n + 0.5) / slices * 6.2831853;
    if (turn < lo || turn > hi) return;
    float h = cardHash(n + seed), far = speed * (0.35 + 0.65 * h) * 9.0 * (1.0 - exp(-t / 9.0));
    turn += (cardHash(n + seed + 31.0) - 0.5) * 0.5 / slices * 6.2831853;
    vec2 d = p - vec2(cos(turn), sin(turn)) * far;
    float m = cardHash(n + seed + 55.0);
    float roll = t * (0.25 + 0.4 * h) + h * 6.0, s = 1.5 + 2.5 * cardHash(n + seed + 7.0);
    vec2 e = vec2(d.x * cos(roll) + d.y * sin(roll), d.y * cos(roll) - d.x * sin(roll));
    if (max(abs(e.x), abs(e.y)) > s) return;
    vec3 k = m < 0.35 ? vec3(1.0, 0.62, 0.16) : m < 0.6 ? vec3(0.45, 0.43, 0.44) : m < 0.8 ? vec3(0.28, 0.26, 0.27) : vec3(0.62, 0.30, 0.20);
    if (e.y < -s * 0.3) k *= 1.3;
    cardOver(c, k, clamp((46.0 - t) / 12.0, 0.0, 1.0));
}
bool cardDraw(out vec4 color) {
    float t = vertexColor.r, left = clamp((72.0 - t) / 8.0, 0.0, 1.0);
    vec2 q = texCoord0, p = floor(q) + 0.5;         // p stands on the pixels of the interface
    vec4 c = vec4(0.0);
    const float CY = -2.0;
    // ---- what is behind the letters ----
    float far = length((p - vec2(0.0, 2.0)) * vec2(1.0, 1.15)), a = atan(p.y, p.x), rough = 6.0 * cardHash(floor(a * 7.0) + floor(far / 9.0) * 17.0);
    float smoke = clamp(1.0 - (abs(p.x) + rough) / (160.0 * cardOut(t / 9.0) + 1.0), 0.0, 1.0) * clamp((48.0 + rough - abs(p.y - 12.0)) / 14.0, 0.0, 1.0);
    cardOver(c, vec3(0.05, 0.035, 0.035), min(smoke * 1.6, 0.74));
    float ball = 110.0 * cardOut(t / 8.0), hot = (ball - far - rough * 2.0) / 30.0 - t * 0.16;
    if (far < ball && hot > -0.9 && t < 13.0) cardOver(c, hot > 0.5 ? vec3(1.0, 0.98, 0.85) : hot > 0.0 ? vec3(1.0, 0.80, 0.25) : hot > -0.5 ? vec3(1.0, 0.48, 0.10) : vec3(0.72, 0.18, 0.06), clamp((13.0 - t) / 6.0, 0.0, 1.0));
    float ring = abs(far - 15.0 * t);
    if (ring < 4.0) cardOver(c, vec3(1.0, 0.9, 0.7), clamp(1.0 - t / 11.0, 0.0, 1.0) * 0.9);
    cardBits(c, p, vec2(0.0), 40.0, -3.15, 3.15, 26.0, t - 1.0, 0.0);
    cardBits(c, p, vec2(0.0), 54.0, -3.15, 3.15, 20.0, t - 1.0, 400.0);
    cardBits(c, p, vec2(0.0), 28.0, -3.15, 0.0, 15.0, t - 2.0, 800.0);
    // Sparks rise from the ground.
    float lane = floor(p.x / 9.0), h = cardHash(lane + 60.0), up = fract(h * 7.0 + t * (0.012 + 0.014 * h));
    vec2 s = abs(p - vec2(lane * 9.0 + 2.0 + 5.0 * h + 2.0 * sin(t * 0.3 + h * 9.0), 52.0 - 100.0 * up));
    if (t > 10.0 && max(s.x, s.y) < 1.0 && abs(p.x) < 140.0) cardOver(c, mix(vec3(1.0, 0.85, 0.35), vec3(1.0, 0.35, 0.10), up), 1.0 - up);
    // ---- the letters. They are 4 pixels for each square ----
    const float U = 4.0;
    for (int j = 0; j < 10; j++) {
        int l = CARD_WORD[j];
        if (l < 0) continue;
        float half1 = float(CARD_WIDE[l]) * 0.5, start = float(CARD_AT[j]);
        vec4 pose = cardPose(j, t);
        if (pose.w <= 0.0) continue;
        vec2 o = (q - vec2((start + half1 - CARD_ALL * 0.5) * U + pose.x, CY + pose.y)) / (U * pose.z) + vec2(half1, 4.5);
        if (o.x < -0.8 || o.x > half1 * 2.0 + 0.8 || o.y < -0.8 || o.y > 10.8) continue;
        int part = cardLetter(l, o);
        if (part == 0) continue;
        float y = clamp(o.y / 9.0, 0.0, 1.0);
        float lick = y + 0.10 * sin(o.x * 2.1 + t * 0.9 + float(j)) + 0.06 * sin(o.x * 4.7 - t * 1.4);
        vec3 face = lick < 0.28 ? vec3(1.0, 0.97, 0.72) : lick < 0.55 ? vec3(1.0, 0.83, 0.25) : lick < 0.80 ? vec3(1.0, 0.56, 0.10) : vec3(0.93, 0.30, 0.07);
        face = mix(face, vec3(1.0), clamp(1.0 - (t - 5.0) / 6.0, 0.0, 1.0));
        cardOver(c, part == 3 ? face : part == 2 ? vec3(0.42, 0.07, 0.03) : vec3(0.06, 0.03, 0.03), pose.w);
    }
    color = vec4(c.rgb, c.a * left);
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
    int ink;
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
            ink = menuText(g1, vec2(160.0 - w * menuSnap(1.3) * 0.5, 4.5), 1.3, ivec2(0), ivec2(wide.b, 5));
            if (ink > 0) color.rgb = vec3(ink == 1 ? 1.0 : 0.25);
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
        vec3 c = menuSky(slide * size.x > (way > 0.0 ? size.x - p.x : p.x) ? sel : old, floor(p * 2.0) / 2.0, size, t);
        float n = opens || clicked < 5 ? menuOut((s - (opens ? 0.2 : 0.05)) / 0.3) : 1.0, m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        ink = menuText(p, vec2(9.0 - (1.0 - n) * 24.0, 10.0), 4.0, ivec2(0, sel * 8), ivec2(48, 5));
        if (ink > 0) c = mix(c, vec3(ink == 1 ? 1.0 : 0.25), n);
        vec2 o = p - vec2(8.0 - (1.0 - m) * 24.0, 39.0);
        if (menuIn(o, vec2(0.0), vec2(112.0, 37.0))) {
            c = mix(c, o.x < 3.0 ? menuCity(sel) : LINE, (o.x < 3.0 ? 1.0 : 0.82) * m);
            for (int k = 0; k < 5; k++) if (menuText(o, vec2(8.0 + 8.0 * float(k), 5.0), 1.0, ivec2(50, 0), ivec2(5, 6)) == 1) c = mix(c, k <= sel ? menuCity(sel) : vec3(1.0), (k <= sel ? 1.0 : 0.2) * m);
        }
        if (p.x < 1.0 || p.y < 1.0) c = mix(c, vec3(1.0), 0.35);
        color = vec4(c, come);
        return true;
    }
    if (what.r == 3) { // the words in the box: the prize on the right, and big under it the crowns, houses and blocks
        float m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        ink = menuText(q, vec2(98.0 - float(wide.b) * menuSnap(1.0), 4.0), 1.0, ivec2(0), ivec2(wide.b, 8));
        vec3 c = vec3(1.0);
        if (ink == 0) {
            ink = menuText(q, vec2(98.0 - float(what.b) * menuSnap(1.5), 19.0), 1.5, ivec2(0, 24), ivec2(what.b, 8));
            c = vec3(1.0, 0.82, 0.24);
        }
        if (ink == 0) {
            bool upper = q.y < 25.0;
            ink = menuText(q, vec2(0.0, upper ? 15.0 : 26.0), 1.0, ivec2(0, upper ? 8 : 16), ivec2(98, 8));
            c = vec3(upper ? 1.0 : 0.72);
        }
        if (ink > 0) color = vec4(c * (ink == 1 ? 1.0 : 0.25), m * m);
        return true;
    }
    if (what.r == 4) { // a tab. q 1, 3 is its corner
        come = opens ? menuOut((s - 0.16 - 0.03 * float(i)) / 0.25) : 1.0;
        float on = i == sel ? e : i == old ? 1.0 - e : 0.0, down = floor(menuPress(s, clicked == i) * 3.0 + 0.5);
        vec2 p = q - vec2(1.0, 3.0 - floor(on * 2.0 + 0.5));
        bool lit = on > 0.5;
        color = menuButton(p, vec2(59.0, 34.0), menuHex(lit ? 0xD0D1D4 : 0x48494A), menuHex(lit ? 0xECEDEE : 0x6D6D6E), menuHex(lit ? 0x58585A : 0x313233), down);
        vec2 w = p - vec2(3.0, 3.0 + down);
        if (menuIn(w, vec2(0.0), vec2(53.0, 16.0))) color = vec4(menuSky(i, w, vec2(53.0, 16.0), t), 1.0);
        else if (menuIn(w, vec2(0.0, 16.0), vec2(53.0, 1.0))) color = vec4(LINE, 1.0);
        ink = menuText(p, vec2(29.5 - float(wide.b) * menuSnap(1.3) * 0.5, 21.0 + down), 1.3, ivec2(0), ivec2(wide.b, 5));
        if (ink == 1) color.rgb = lit ? LINE : vec3(1.0);
        else if (ink == 2 && !lit) color.rgb = vec3(0.12);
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
        color = menuCityAt(at, step1 * 2.0 / w, i, mod(ticks, 600.0) / 600.0 * 6.2831853 + float(i));
        color.a *= a * come;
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
            ink = menuText(p, vec2(56.0 - 10.0 * menuSnap(2.5), 4.0 + down), 2.5, ivec2(0), ivec2(20, 5));
            if (ink > 0) color.rgb = ink == 1 ? vec3(1.0) : menuHex(0x143A0C);
        } else if (menuIn(p, vec2(2.0, 2.0 + down), vec2(size.x - 4.0, 17.0))) {
            float j = me ? (1.0 - menuOut((s - 0.03) / 0.2)) * 14.0 : 0.0;
            vec2 o = vec2(6.0, 4.0 + down + j);
            if (menuText(p, o, 1.3, ivec2(0), ivec2(75, 5)) == 1) color.rgb = LINE;
            else if (menuText(p, o + vec2(0.0, 8.5), 1.0, ivec2(0, 8), ivec2(96, 5)) == 1) color.rgb = menuHex(0x4A4B4D);
            for (int k = 0; k < what.b; k++) if (menuText(p, vec2(size.x - 11.0 - 6.0 * float(k), o.y), 1.0, ivec2(0, 16), ivec2(5, 7)) == 1) color.rgb = LINE;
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
