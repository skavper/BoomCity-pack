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
// Next to that pixel stand what it is, which city or button, which picture of the turning city, and how wide it is on the page.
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
// Pictures of pixels: size big, z on the page for one pixel, from its corner in the texture.
bool menuArt(vec2 q, float z, ivec2 from, ivec2 size) {
    ivec2 t = ivec2(floor(q / z));
    return all(greaterThanEqual(t, ivec2(0))) && all(lessThan(t, size)) && texelFetch(Sampler0, from + t, 0).a > 0.5;
}
// Smooth, also when it is small on the screen. Only between the pixels of high rows.
vec4 menuSoft(vec2 t, float high) {
    if (t.x < 0.5 || t.y < 0.5 || t.x > 255.5 || t.y > high - 0.5) return vec4(0.0);
    t -= 0.5;
    ivec2 a = ivec2(floor(t)), most = ivec2(255, int(high) - 1);
    vec2 f = t - vec2(a);
    vec4 c0 = texelFetch(Sampler0, a, 0), c1 = texelFetch(Sampler0, min(a + ivec2(1, 0), most), 0);
    vec4 c2 = texelFetch(Sampler0, min(a + ivec2(0, 1), most), 0), c3 = texelFetch(Sampler0, min(a + ivec2(1, 1), most), 0);
    c0.rgb *= c0.a; c1.rgb *= c1.a; c2.rgb *= c2.a; c3.rgb *= c3.a;
    return mix(mix(c0, c1, f.x), mix(c2, c3, f.x), f.y);
}
vec4 menuPicture(vec2 t, float high, vec2 step1) {
    vec4 sum = vec4(0.0);
    for (int i = 0; i < 4; i++) sum += menuSoft(t + step1 * (vec2(float(i & 1), float(i >> 1)) - 0.5) * 0.5, high);
    return sum * 0.25;
}
// Turns a picture of a city a little further, with how far away everything in it is. Looks for the place in the picture that comes to this place.
float menuFar(vec2 at) { // how far away, from the half sized map below the picture
    ivec2 g = ivec2(clamp(at * vec2(112.0, 93.0) / vec2(256.0, 213.0), vec2(0.0), vec2(111.0, 92.0)));
    int n = g.y * 112 + g.x;
    return 1.3 + texelFetch(Sampler0, ivec2(n & 255, 213 + (n >> 8)), 0).r * 1.85;
}
vec3 menuTurn(vec2 to, int city, float pictures) { // z: how sure it is, from 0 to 1. At the edge of a house the place behind it may be in no picture
    float high = city == 0 ? 0.85125 : city == 1 ? 0.94917 : city == 2 ? 0.99188 : city == 3 ? 1.00958 : 1.01219; // TALL
    vec2 tilt = normalize(vec2(1.95, high)); // cos and sin of how far the camera looks down
    float a = -pictures * 0.1308997, ca = cos(a), sa = sin(a);
    const float K = 0.3541186; // tan of half of 39 degrees
    vec2 aim = vec2(to.x / 128.0 - 1.0, (106.5 - to.y) / 128.0) * K, from = aim, move;
    for (int k = 0; k < 3; k++) {
        float d = menuFar(vec2(from.x / K + 1.0, 0.83203125 - from.y / K) * 128.0);
        vec3 p = vec3(d * from.x, high + d * (from.y * tilt.x - tilt.y), d * (tilt.x + from.y * tilt.y) - 1.95);
        vec2 v = vec2(p.y - high, p.z * ca - p.x * sa + 1.95);
        move = aim - vec2(p.x * ca + p.z * sa, v.x * tilt.x + v.y * tilt.y) / (v.y * tilt.x - v.x * tilt.y);
        from += move;
    }
    return vec3(vec2(from.x / K + 1.0, 0.83203125 - from.y / K) * 128.0, clamp(3.0 - length(move) * 42.0 / K, 0.0, 1.0));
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
            if (menuIn(at, o, vec2(w, 5.0)) || menuIn(at, o + vec2(6.0, -4.0), vec2(floor(w * 0.5), 4.0))) c = mix(c, vec3(1.0), 0.55);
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
bool menuDraw(out vec4 color) {
    color = vec4(0.0);
    if (textureSize(Sampler0, 0) != ivec2(256) || ivec4(round(texelFetch(Sampler0, ivec2(255), 0) * 255.0)) != ivec4(78, 29, 176, 255)) return false;
    ivec3 what = ivec3(round(texelFetch(Sampler0, ivec2(254, 255), 0).rgb * 255.0));
    ivec3 wide = ivec3(round(texelFetch(Sampler0, ivec2(253, 255), 0).rgb * 255.0));
    ivec3 data = ivec3(round(vertexColor.rgb * 255.0));
    vec2 texel = texCoord0 * 256.0, step1 = fwidth(texel);
    float unit = float(wide.r + 256 * wide.g);
    vec2 q = texCoord0 * unit;
    float ticks = GameTime * 24000.0, age = mod(ticks - float(data.r + 240 * (data.b >> 4)), 2400.0);
    if (age > 2300.0) age = 0.0; // the clock of the player is a little behind
    float s = age / 20.0, t = mod(ticks, 12000.0) / 20.0;
    int clicked = data.b & 15, both = data.g % 25, sel = both % 5, old = both / 5, i = what.g;
    bool small = data.g >= 25, opens = clicked == 15;
    float e = old == sel ? 1.0 : 1.0 - exp(-s * 16.0);
    vec3 tint = mix(menuCity(old), menuCity(sel), old == sel ? 1.0 : smoothstep(0.0, 0.4, s));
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
            vec2 o = vec2(floor(160.0 - w * 0.5), 4.0);
            if (menuArt(g1 - o, 1.0, ivec2(0), ivec2(wide.b, 7))) color.rgb = vec3(1.0);
            else if (menuArt(g1 - o - 1.0, 1.0, ivec2(0), ivec2(wide.b, 7))) color.rgb *= 0.6;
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
        vec2 o = p - vec2(9.0 - (1.0 - n) * 24.0, 10.0);
        ivec2 from = ivec2(0, sel * 8), area = ivec2(48, 7);
        if (menuArt(o, 3.0, from, area)) c = mix(c, vec3(1.0), n);
        else if (menuArt(o - 3.0, 3.0, from, area)) c *= 1.0 - 0.55 * n;
        o = p - vec2(8.0 - (1.0 - m) * 24.0, 39.0);
        if (menuIn(o, vec2(0.0), vec2(112.0, 37.0))) {
            c = mix(c, o.x < 3.0 ? menuCity(sel) : LINE, (o.x < 3.0 ? 1.0 : 0.82) * m);
            for (int k = 0; k < 5; k++) if (menuArt(o - vec2(8.0 + 8.0 * float(k), 4.0), 1.2, ivec2(50, 0), ivec2(5, 6))) c = mix(c, k <= sel ? menuCity(sel) : vec3(1.0), (k <= sel ? 1.0 : 0.2) * m);
        }
        if (p.x < 1.0 || p.y < 1.0) c = mix(c, vec3(1.0), 0.35);
        color = vec4(c, come);
        return true;
    }
    if (what.r == 3) { // the words in the box: houses, blocks and the prize
        float m = opens || clicked < 5 ? menuOut((s - (opens ? 0.3 : 0.14)) / 0.3) : 1.0;
        vec4 c = menuPicture(texel, 128.0, step1);
        color = vec4(c.a > 0.0 ? c.rgb / c.a : vec3(1.0), smoothstep(0.15, 0.75, c.a) * m * m);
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
        vec2 o = p - vec2(floor(29.5 - float(wide.b) * 0.5), 22.0 + down);
        if (menuArt(o, 1.0, ivec2(0), ivec2(wide.b, 7))) color.rgb = lit ? LINE : vec3(1.0);
        else if (!lit && menuArt(o - 1.0, 1.0, ivec2(0), ivec2(wide.b, 7))) color.rgb *= 0.65;
        if (on > 0.05 && menuIn(p, vec2(29.5 - 29.5 * on, 34.0), vec2(59.0 * on, 2.0))) color = vec4(menuCity(i), 1.0);
        color.a *= come;
        return true;
    }
    if (what.r == 5) { // one of 48 pictures of a turning city. Two are seen: this one, and the next one that slowly comes
        float n = float(what.b), a = 1.0, turn;
        vec2 at;
        if (small) { // one picture that swings a little. q 0, 0 is 0.5 right of and 13.5 above the corner of the tab
            if (texel.y > 213.0) return true;
            float on = i == sel ? e : i == old ? 1.0 - e : 0.0, down = floor(menuPress(s, clicked == i) * 3.0 + 0.5), lift = floor(on * 2.0 + 0.5);
            at = q * 58.0 / 152.0 + vec2(0.5, -13.5); // the picture is one of the big ones, so it says 152
            if (!menuIn(at - vec2(3.0, 3.0 + down - lift), vec2(0.0), vec2(53.0, 16.0))) return true;
            come = opens ? menuOut((s - 0.16 - 0.03 * float(i)) / 0.25) : 1.0;
            float w = 50.0 + 6.0 * on;
            texel = (at - vec2(29.5, 10.0 + down - lift)) * 256.0 / w + vec2(128.0, 106.5);
            step1 *= 58.0 / w;
            turn = 0.5 * sin(t * 0.8 + float(i));
        } else { // q 0, 0 is 124, -17 seen from the corner of the big window, which counts as 8, 28 here
            float now = mod(ticks, 240.0) / 5.0;
            turn = now - n;
            if (turn < -24.0) turn += 48.0;
            if (turn < -1.0 || turn >= 1.0 || (i != sel && (i != old || s > 0.3))) return true;
            a = turn < 0.0 ? clamp((0.75 + turn) * 3.0, 0.0, 1.0) : clamp((0.92 - turn) * 3.6, 0.0, 1.0); // one of both is always whole
            at = q + vec2(132.0, 11.0);
            if (!menuIn(at, vec2(8.0, 28.0), vec2(304.0, 84.0))) return true;
            float w = 152.0, up = sin(t * 1.6) * 1.5;
            if (i == sel && (opens || old != sel)) { float late = s - (opens ? 0.15 : 0.05), b = menuBack(late / 0.5); w = mix(90.0, 152.0, b); up += (1.0 - b) * 60.0; a *= clamp(late / 0.12, 0.0, 1.0); }
            else if (i != sel) { float b = s / 0.3; w = mix(152.0, 110.0, b); up += b * b * 90.0; a *= 1.0 - b; }
            texel = (at - vec2(208.0, 74.0 + up)) * 256.0 / w + vec2(128.0, 106.5);
            step1 *= 152.0 / w;
        }
        if (texel.x < 0.0 || texel.y < 0.0 || texel.x > 256.0 || texel.y > 213.0) return true;
        vec3 from = menuTurn(texel, i, turn);
        vec4 c = menuPicture(from.xy, 213.0, step1);
        if (c.a > 0.0) color = vec4(c.rgb / c.a, smoothstep(0.3, 0.7, c.a) * a * come * (small ? 1.0 : from.z));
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
            vec2 o = p - vec2(33.0, 4.0 + down);
            if (menuArt(o, 2.0, ivec2(0), ivec2(23, 7))) color.rgb = vec3(1.0);
            else if (menuArt(o - 2.0, 2.0, ivec2(0), ivec2(23, 7)) && p.y < 19.0 + down) color.rgb = menuHex(0x1D4D13);
        } else if (menuIn(p, vec2(2.0, 2.0 + down), vec2(size.x - 4.0, 17.0))) {
            float j = me ? (1.0 - menuOut((s - 0.03) / 0.2)) * 14.0 : 0.0;
            vec4 c = menuPicture(texel - vec2(0.0, down + j) * 256.0 / unit, 128.0, step1);
            if (c.a > 0.0) color.rgb = mix(color.rgb, c.rgb / c.a, smoothstep(0.15, 0.75, c.a));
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
    if (menuDraw(drawn)) {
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
