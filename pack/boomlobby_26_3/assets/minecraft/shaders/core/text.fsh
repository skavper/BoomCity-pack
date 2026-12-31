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
#endif
// ===== CITY MENU: the menu at the squares of the lobby. Made by tools/citymenu/make.py in BoomCity-pack, change it there (menu.glsl) =====
// A picture of 256 x 256 with a secret pixel in its last corner is not drawn as a picture. This draws it, in every frame again.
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
// Letters and signs: size pixels of the texture from its pixel from, with o as the corner on the page and z on the page for one pixel. Both snap to the pixels of the
// screen, so every line of a letter is equally wide. 1 on a letter, 2 on the shadow of one, which is one pixel to the right and lower, 0 beside it.
float menuPixels = 1.0; // pixels of the screen for 1 on the page
float menuSnap(float z) { return max(1.0, floor(z * menuPixels + 0.49)) / menuPixels; }
bool menuArt(vec2 q, ivec2 from, ivec2 size) {
    ivec2 t = ivec2(floor(q));
    return all(greaterThanEqual(t, ivec2(0))) && all(lessThan(t, size)) && texelFetch(Sampler0, from + t, 0).a > 0.5;
}
int menuText(vec2 q, vec2 o, float z, ivec2 from, ivec2 size) {
    q = (q - floor(o * menuPixels + 0.49) / menuPixels) / menuSnap(z);
    return menuArt(q, from, size) ? 1 : menuArt(q - 1.0, from, size) ? 2 : 0;
}
// ----- The cities. A picture is no picture but a whole city of 160 x 160 cells, see city.py for what each pixel means. A ray walks through it for every pixel on
// the screen, in every frame again, so it is sharp in every window and turns as smoothly as the game runs. -----
ivec4 menuData(int i) { return ivec4(texelFetch(Sampler0, ivec2(i & 255, i >> 8), 0) * 255.0 + 0.5); }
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
    vec3 base = pow(texelFetch(Sampler0, ivec2(colour, 254), 0).rgb, vec3(2.2)), lit = base * (warm * near.z * 2.3 + cool * near.w);
    return vec4(pow(lit / (1.0 + lit * 0.35) * 1.18, vec3(1.0 / 2.2)), 1.0);
}
// at: where on the picture, from -1 to 1 in x, y up. step1: how much of that one pixel on the screen is. angle: how far it is turned.
vec4 menuCityAt(vec2 at, vec2 step1, int city, float angle) {
    ivec3 head = ivec3(texelFetch(Sampler0, ivec2(0, 254), 0).rgb * 255.0 + 0.5);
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
// ===== CITY MAP: the pieces of the minimap and the big map, see tools/map. text.vsh puts them in their place and says here with an alpha of 2 and more what each is:
// red = the colour, green = how much light, blue = the look and what kind of windows, alpha = 2 + kind =====
float mapHash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
bool mapDraw(out vec4 color) {
    color = vec4(0.0);
    if (vertexColor.a < 1.5) return false;
    int all = int(floor(vertexColor.r + 0.5)), kind = int(floor(vertexColor.a - 1.5));
    float light = vertexColor.g;
    if (kind >= 32) { // the big map: only inside of its window
        float middle = float(kind / 32), wide = floor(light);
        kind = kind % 32;
        light = fract(light);
        if (kind != 9 && (abs(gl_FragCoord.x - ScreenSize.x * 0.5) > wide || abs(gl_FragCoord.y - middle) > wide * 77.0 / 152.0)) discard;
    }
    else if (light >= 1.0) { // the minimap: 80 x 80, or round
        vec2 at = vec2(gl_FragCoord.x - ScreenSize.x, ScreenSize.y - gl_FragCoord.y) / floor(light) + vec2(44.0, -44.0);
        light = fract(light);
        if ((kind == 7 || kind == 14) && (vertexColor.b > 1.5 ? length(at) > 39.0 : max(abs(at.x), abs(at.y)) > 40.0)) discard;
    }
    vec3 c = vec3(float(all >> 12), float((all >> 6) & 63), float(all & 63)) / 63.0;
    vec2 q = texCoord0, step1 = max(fwidth(q), vec2(1e-5));
    int look = int(floor(vertexColor.b));
    float seed = fract(vertexColor.b);
    color = vec4(c * light, 1.0);
    if (kind == 1) { // a wall. q in blocks
        vec2 w = q / vec2(3.0, 4.0), f = fract(w), cell = floor(w);
        float there = f.x > 0.22 && f.x < 0.78 && f.y > 0.28 && f.y < 0.78 && q.y > 2.0 ? 1.0 : 0.0;
        float far = clamp(1.6 - max(step1.x / 3.0, step1.y / 4.0) * 3.0, 0.0, 1.0);    // too small to see: one even colour
        bool lit = mapHash(cell + seed * 91.0) > (look == 2 ? 0.45 : 0.86);
        vec3 glass = look == 2 ? (lit ? vec3(1.0, 0.78, 0.42) : vec3(0.05, 0.06, 0.12)) : lit ? vec3(1.0, 0.86, 0.55) * 0.9 : color.rgb * 0.45;
        vec3 even = mix(color.rgb, look == 2 ? vec3(0.50, 0.38, 0.27) : color.rgb * 0.5, look == 2 ? 0.30 : 0.28);
        color.rgb = mix(even, mix(color.rgb, glass, there), far);
        color.rgb *= mix(0.62, 1.0, clamp(q.y / 26.0, 0.0, 1.0));
    } else if (kind == 2) { // a roof with a light edge
        vec2 e = min(q, 1.0 - q) / step1;
        float edge = 1.0 - clamp(min(e.x, e.y) - 0.6, 0.0, 1.0);
        color.rgb = mix(color.rgb, look == 2 ? c + 0.28 : mix(c, vec3(1.0), 0.45), edge * (look == 2 ? 0.8 : 0.5));
    } else if (kind == 3) { // somebody else
        float r = length(q) * 4.0;
        if (r > 3.4) discard;
        color.rgb = r > 2.4 ? vec3(0.05) : c;
    } else if (kind == 4) { // the arrow of the player. It points down when they look south
        vec2 p = vec2(abs(q.x) * 6.0, q.y * 6.0);
        float inside = min(4.4 - p.y - p.x * 1.9, p.y + 3.6 - (3.0 - p.x) * 0.9 * step(p.x, 3.0));
        inside = min(4.6 - p.y - p.x * 2.0, p.y + 4.2 - max(0.0, 2.2 - p.x) * 0.9);
        if (inside < 0.0) discard;
        color.rgb = inside < 1.1 ? vec3(0.05) : vec3(1.0);
    } else if (kind == 5 || kind == 6) { // a pin
        vec2 p = kind == 6 ? vec2(q.x * 6.0, q.y * 8.0) : q * 5.0;
        float d = kind == 6 ? max(length(p + vec2(0.0, 2.5)) - 4.6, -99.0) : abs(p.x) + abs(p.y) - 4.4;
        if (kind == 6 && p.y > 0.0) d = min(d, abs(p.x) + (p.y - 7.0) * 0.55);
        if (d > 0.0) discard;
        color.rgb = d > -1.2 ? vec3(0.05) : kind == 6 && length(p + vec2(0.0, 2.5)) < 1.6 ? vec3(0.05) : c;
    } else if (kind == 9) { // a box of the page: 0 the window of the map, 1 dark and see-through, 2 a button
        int style = int(floor(vertexColor.b + 0.5));
        color = style == 0 ? vec4(0.075, 0.08, 0.095, 1.0) : style == 1 ? vec4(0.0, 0.0, 0.0, 0.62) : vec4(0.0, 0.0, 0.0, 0.62);
        if (style == 2) color = vec4(1.0, 1.0, 1.0, 0.10);
        if (style >= 3) { // buttons: 3 turn left, 4 turn right, 5 further away, 6 closer. 16 x 16
            color = q.x < 1.0 || q.y < 1.0 || q.x > 15.0 || q.y > 15.0 ? vec4(0.12, 0.12, 0.125, 1.0) : q.y > 13.0 ? vec4(0.19, 0.19, 0.20, 1.0) : q.x < 2.0 || q.y < 2.0 || q.x > 14.0 ? vec4(0.43, 0.43, 0.432, 1.0) : vec4(0.283, 0.287, 0.29, 1.0);
            vec2 p = floor(q - vec2(4.0, 3.0));  // 8 x 9
            if (style == 3) p.x = 7.0 - p.x;
            bool on;
            if (style >= 5) on = (p.y == 3.0 || p.y == 4.0) && p.x >= 0.0 && p.x < 8.0 || style == 6 && (p.x == 3.0 || p.x == 4.0) && p.y >= 0.0 && p.y < 8.0;
            else on = p.x >= 0.0 && p.x < 8.0 && p.y >= 0.0 && p.y < 8.0 && (p.y == 2.0 && p.x < 7.0 && p.x > 0.0 || p.x == 0.0 && p.y > 2.0 && p.y < 7.0 || p.y == 7.0 && p.x > 0.0 && p.x < 5.0 || p.x == 5.0 && (p.y == 1.0 || p.y == 3.0) || p.x == 4.0 && (p.y == 0.0 || p.y == 4.0));
            if (on) color = vec4(1.0);
        }
    }
    if (kind >= 10) {
        float r = length(q);
        if (kind == 11) {
            float m = max(abs(q.x), abs(q.y));
            if (m < 40.0 || (abs(q.x) > 40.9 && abs(q.y) > 40.9)) discard;
            color = m < 41.0 ? vec4(0.19, 0.195, 0.205, 1.0) : vec4(0.045, 0.045, 0.05, 1.0);
        }
        if (kind == 14) { // a house on the minimap, with a thin dark line
            vec2 e = min(q, 1.0 - q) / step1;
            if (min(e.x, e.y) < 1.0) color.rgb *= 0.62;
        }
        if (kind == 13) {
            if (r < 38.6 || r > 41.5) discard;
            color = r < 40.4 ? vec4(0.23, 0.24, 0.26, 1.0) : vec4(0.045, 0.045, 0.05, 1.0);
        }
    }
    return true;
}
// ===== end of CITY MAP =====
bool menuDraw(out vec4 color) {
    color = vec4(0.0);
    if (textureSize(Sampler0, 0) != ivec2(256) || ivec4(round(texelFetch(Sampler0, ivec2(255), 0) * 255.0)) != ivec4(78, 29, 176, 255)) return false;
    ivec3 what = ivec3(round(texelFetch(Sampler0, ivec2(254, 255), 0).rgb * 255.0));
    ivec3 wide = ivec3(round(texelFetch(Sampler0, ivec2(253, 255), 0).rgb * 255.0));
    ivec3 data = ivec3(round(vertexColor.rgb * 255.0));
    vec2 texel = texCoord0 * 256.0, step1 = fwidth(texel);
    float unit = float(wide.r + 256 * wide.g);
    vec2 q = texCoord0 * unit;
    menuPixels = floor(256.0 / step1.x + 0.5) / unit; // the picture is a whole number of pixels wide. Without this step it would differ a tiny bit from pixel to pixel
    int ink;
    float ticks = GameTime * 24000.0, age = mod(ticks - float(data.r + 240 * (data.b >> 4)), 2400.0);
    if (age > 2300.0) age = 0.0; // the clock of the player is a little behind
    float s = age / 20.0, t = mod(ticks, 12000.0) / 20.0;
    int clicked = data.b & 15, both = data.g % 25, sel = both % 5, old = both / 5, i = what.g;
    bool small = data.g >= 25, opens = clicked == 15;
    float e = old == sel ? 1.0 : 1.0 - exp(-s * 16.0);
    vec3 tint = mix(menuCity(old), menuCity(sel), old == sel ? 1.0 : smoothstep(0.0, 0.4, s));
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
    if (what.r == 3) { // the words in the box: the prize on the right, houses and blocks
        float m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        ink = menuText(q, vec2(98.0 - float(wide.b) * menuSnap(1.0), 4.0), 1.0, ivec2(0), ivec2(wide.b, 8));
        vec3 c = vec3(1.0, 0.88, 0.34);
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
