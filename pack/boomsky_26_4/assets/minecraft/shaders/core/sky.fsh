#version 330
#extension GL_ARB_separate_shader_objects : require
// Made by tools/sky/make.py from tools/sky/sky.glsl
#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:globals.glsl>

layout(location = 0) in vec3 direction;
layout(location = 1) flat in int kind;
layout(location = 2) flat in float light;

layout(location = 0) out vec4 fragColor;

// The sky of BoomCity. tools/sky/make.py puts this file in sky.fsh of every version, so change it here and run make.py.
// Cheap on purpose: no textures and no ray marching, at most about 8 noise reads for a pixel, and nothing below the horizon.
// The horizon is always FogColor, because far blocks fade into that colour.

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
    vec2 i = floor(p), f = p - i;
    f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    vec4 w = mod(vec4(i, i + 1.0), 64.0);
    return mix(mix(hash(w.xy), hash(w.zy), f.x), mix(hash(w.xw), hash(w.zw), f.x), f.y);
}

// Turns every octave, but keeps whole numbers whole. So the noise still repeats every 64 and the wind has no jump when GameTime starts again.
const mat2 TURN = mat2(2.0, 1.0, -1.0, 2.0);

float fbm(vec2 p, int octaves) {
    float sum = 0.0, size = 0.5;
    for (int i = 0; i < octaves; i++) { sum += noise(p) * size; p = TURN * p; size *= 0.52; }
    return sum;
}

vec2 plane(vec3 d, float bend) { return d.xz / (max(d.y, 0.0) + bend); }

// Soft clouds with a bright side to the sun. x = how thick, y = how bright
vec2 clouds(vec2 p, vec2 sun, float from, float to) {
    float big = fbm(p, 2), d = big + fbm(TURN * (TURN * p), 3) * 0.2704;      // the same as fbm(p, 5), but the big part is used twice
    float thick = smoothstep(from, to, d);
    if (thick <= 0.0) return vec2(0.0);
    float shade = fbm(p + sun * 0.22, 3) - big * 0.93;
    return vec2(thick, clamp(0.62 - shade * 2.6 - (d - from) * 0.75, 0.0, 1.0));
}

float stars(vec3 d, float grid, float few) {
    vec3 a = abs(d);
    vec2 p = a.x > a.y && a.x > a.z ? d.yz / d.x + 3.0 * sign(d.x) : a.y > a.z ? d.xz / d.y + 9.0 : d.xy / d.z + 15.0 + 3.0 * sign(d.z);
    p *= grid;
    vec2 cell = floor(p);
    float h = hash(cell);
    if (h < few) return 0.0;
    vec2 at = fract(p) - 0.5 - 0.3 * (vec2(hash(cell + 17.0), hash(cell + 41.0)) * 2.0 - 1.0);
    float twinkle = 0.75 + 0.25 * sin(GameTime * 6283.1853 * floor(2.0 + 5.0 * fract(h * 91.0)));
    return smoothstep(0.16, 0.02, length(at)) * (h - few) / (1.0 - few) * twinkle;
}

vec3 day(vec3 d) {
    const vec3 sun = vec3(0.6838, 0.4851, 0.5450);
    float s = max(dot(d, sun), 0.0), up = max(d.y, 0.0);
    vec3 c = mix(FogColor.rgb, vec3(0.10, 0.34, 0.80), 1.0 - exp(-up * 3.4));
    c += vec3(1.0, 0.86, 0.60) * (0.10 * pow(s, 6.0) + 0.30 * pow(s, 90.0));
    c = mix(c, vec3(1.0, 0.98, 0.90), smoothstep(0.9988, 0.9993, s));
    vec2 p = plane(d, 0.16) * 1.5 + vec2(GameTime * 64.0, 0.0);
    vec2 k = clouds(p, sun.xz, 0.46, 0.62);
    vec3 cloud = mix(vec3(0.60, 0.70, 0.84), vec3(1.0), smoothstep(0.1, 0.75, k.y)) + vec3(0.25, 0.20, 0.10) * pow(s, 10.0);
    return mix(c, cloud, k.x * 0.96 * smoothstep(0.02, 0.22, d.y));
}

vec3 sunset(vec3 d) {
    const vec3 sun = vec3(0.9191, 0.1201, 0.3752);
    float s = max(dot(d, sun), 0.0), up = max(d.y, 0.0), side = 0.5 + 0.5 * dot(normalize(d.xz), normalize(sun.xz));
    vec3 c = mix(FogColor.rgb, mix(vec3(0.66, 0.36, 0.52), vec3(1.0, 0.50, 0.26), side), smoothstep(0.0, 0.16, up));
    c = mix(c, vec3(0.17, 0.17, 0.42), 1.0 - exp(-max(up - 0.04, 0.0) * 3.2));
    c += vec3(1.0, 0.50, 0.16) * (0.28 * pow(s, 5.0) + 0.55 * pow(s, 60.0));
    c = mix(c, vec3(1.0, 0.93, 0.70), smoothstep(0.9968, 0.9976, s));
    vec2 p = plane(d, 0.13) * vec2(0.8, 1.25) + vec2(GameTime * 64.0, 0.0);
    vec2 k = clouds(p, sun.xz, 0.40, 0.68);
    vec3 cloud = mix(vec3(0.33, 0.20, 0.40), mix(vec3(0.96, 0.46, 0.48), vec3(1.0, 0.66, 0.34), side), smoothstep(0.15, 0.8, k.y));
    cloud += vec3(0.9, 0.45, 0.12) * pow(s, 8.0) * (1.0 - 0.6 * k.x);
    return mix(c, cloud, k.x * 0.92 * smoothstep(0.02, 0.17, d.y));
}

vec3 voxel(vec3 d) {
    const vec3 sun = vec3(0.6838, 0.4851, 0.5450);
    float up = floor(max(d.y, 0.0) * 28.0 + hash(floor(plane(d, 0.35) * 24.0)) * 0.9) / 28.0;
    vec3 c = mix(FogColor.rgb, vec3(0.13, 0.46, 0.95), 1.0 - exp(-up * 3.0));
    vec3 right = normalize(vec3(sun.z, 0.0, -sun.x)), top = cross(sun, right);
    float ahead = dot(d, sun);
    if (ahead > 0.0) {
        vec2 q = abs(floor(vec2(dot(d, right), dot(d, top)) / ahead * 60.0) + 0.5);
        float box = max(q.x, q.y);
        c = box < 5.0 ? vec3(1.0, 0.97, 0.72) : c + vec3(0.30, 0.24, 0.08) * max(0.0, 1.0 - (box - 5.0) / 9.0);
    }
    if (d.y < 0.03) return c;
    // five thin slices of block clouds: the lowest one in the way is the one you see
    vec2 wind = vec2(GameTime * 512.0, 0.0);
    for (int i = 0; i < 5; i++) {
        float h = float(i);
        vec2 cell = floor(d.xz / d.y * (15.0 + h * 0.8) + wind);
        float n = noise(cell / 8.0) * 0.72 + noise(cell / 4.0 + 31.0) * 0.28;
        if (n > 0.56 + 0.035 * abs(h - 1.0)) {
            vec3 cloud = mix(vec3(0.70, 0.80, 0.93), vec3(1.0), h * 0.25) - 0.03 * hash(cell);
            return mix(c, cloud, 0.97 * smoothstep(0.05, 0.20, d.y));
        }
    }
    return c;
}

vec3 night(vec3 d) {
    const vec3 moon = vec3(0.6117, 0.4588, 0.6446);
    float up = max(d.y, 0.0), s = dot(d, moon);
    vec3 c = mix(FogColor.rgb, vec3(0.018, 0.030, 0.095), 1.0 - exp(-up * 4.0));
    float band = dot(d, normalize(vec3(0.55, 0.35, -0.76)));
    float dust = exp(-band * band * 14.0) * noise(d.xz * 5.0 + d.y * 4.0 + 60.0);
    c += vec3(0.17, 0.15, 0.30) * dust;
    c += vec3(0.95, 0.97, 1.0) * (stars(d, 38.0, 0.90) + stars(d, 80.0, 0.90 - 0.18 * dust) * 0.6) * smoothstep(0.02, 0.25, up);
    c += vec3(0.30, 0.40, 0.62) * (0.35 * pow(max(s, 0.0), 40.0) + 0.5 * pow(max(s, 0.0), 500.0));
    if (s > 0.9975) {
        vec3 right = normalize(vec3(moon.z, 0.0, -moon.x));
        vec2 q = vec2(dot(d, right), dot(d, cross(moon, right))) * 60.0;
        c = mix(c, vec3(0.93, 0.95, 1.0) * (0.72 + 0.32 * smoothstep(0.30, 0.55, noise(q * 1.3 + 90.0))), smoothstep(0.9975, 0.9978, s));
    }
    // northern lights: two waving curtains
    vec2 p = plane(d, 0.18);
    for (int i = 0; i < 2; i++) {
        float k = float(i);
        vec2 q = p * 0.55 + vec2(GameTime * 64.0, k * 37.0);
        float wave = p.y + 1.6 + k * 1.5 + (noise(q) - 0.5) * 2.6;
        float light = exp(-abs(wave) * (wave > 0.0 ? 7.0 : 1.5));
        light *= 0.45 + 0.55 * noise(vec2(p.x * 7.0 + GameTime * 256.0, k * 11.0));
        c += mix(vec3(0.10, 0.95, 0.50), vec3(0.45, 0.22, 0.95), clamp(-wave * 0.9, 0.0, 1.0)) * light * 0.62 * smoothstep(0.03, 0.25, up);
    }
    return c;
}

vec3 war(vec3 d) {
    const vec3 sun = vec3(0.9268, 0.1301, 0.3522);
    float s = max(dot(d, sun), 0.0), up = max(d.y, 0.0);
    vec3 c = mix(FogColor.rgb, vec3(0.13, 0.11, 0.12), 1.0 - exp(-up * 3.6));
    c += vec3(0.85, 0.26, 0.05) * (0.40 * pow(s, 4.0) + 0.5 * pow(s, 40.0));
    vec2 p = plane(d, 0.20) * 1.15 + vec2(GameTime * 128.0, 0.0);
    vec2 k = clouds(p, sun.xz, 0.26, 0.56);
    vec3 cloud = mix(vec3(0.075, 0.068, 0.075), vec3(0.40, 0.33, 0.31), k.y);
    float under = exp(-up * 4.5);
    cloud += vec3(0.80, 0.25, 0.05) * under * (0.25 + 0.75 * pow(s, 2.0)) * (0.25 + k.y);
    // soft lightning inside the clouds, one place every five seconds at most
    float t = GameTime * 240.0, turn = floor(t), age = fract(t) * 5.0;
    if (hash(vec2(turn, 5.0)) > 0.45 && age < 0.9) {
        float a = hash(vec2(turn, 9.0)) * 6.2832;
        float near = max(dot(d, normalize(vec3(cos(a), 0.45, sin(a)))), 0.0);
        cloud += vec3(0.55, 0.62, 0.85) * pow(near, 14.0) * smoothstep(0.9, 0.0, age) * smoothstep(0.0, 0.08, age) * (0.3 + k.y);
    }
    return mix(c, cloud, k.x * 0.97 * smoothstep(0.0, 0.16, d.y));
}

vec3 planet(vec3 d) {
    const vec3 sun = vec3(0.8729, 0.2182, -0.4364), at = vec3(0.6838, 0.4851, 0.5450);
    float s = max(dot(d, sun), 0.0), up = max(d.y, 0.0);
    vec3 c = mix(FogColor.rgb, vec3(0.42, 0.24, 0.66), smoothstep(0.0, 0.30, up));
    c = mix(c, vec3(0.075, 0.055, 0.23), smoothstep(0.12, 0.85, up));
    c += vec3(0.9, 0.98, 1.0) * stars(d, 44.0, 0.90) * smoothstep(0.15, 0.6, up);
    c += vec3(1.0, 0.62, 0.52) * (0.30 * pow(s, 8.0) + pow(s, 700.0));
    float ahead = dot(d, at);
    if (ahead > 0.6) {
        vec3 right = normalize(vec3(at.z, 0.0, -at.x)), top = cross(at, right);
        vec2 q = vec2(dot(d, right), dot(d, top)) / ahead / 0.25;                       // the planet has size 1 here
        float r = length(q);
        vec2 e = mat2(0.94, 0.34, -0.34, 0.94) * q;
        float ring = length(vec2(e.x, e.y * 4.2));
        float seen = smoothstep(1.32, 1.36, ring) * smoothstep(2.15, 2.08, ring) * (0.45 + 0.55 * noise(vec2(ring * 16.0, 3.0)));
        c += vec3(0.30, 0.22, 0.45) * exp(-max(r - 1.0, 0.0) * 5.0) * 0.5;
        if (r < 1.01) {
            vec3 n = vec3(q, sqrt(max(1.0 - r * r, 0.0)));
            float light = smoothstep(-0.15, 0.9, dot(n, normalize(vec3(0.75, 0.35, 0.55))));
            float stripe = noise(vec2(e.x * 1.4 + GameTime * 64.0, e.y * 7.0 + noise(e * 5.0) * 0.8));
            vec3 ball = mix(vec3(0.86, 0.47, 0.44), vec3(1.0, 0.83, 0.64), stripe) * (0.10 + light) + vec3(0.45, 0.35, 0.75) * pow(r, 6.0) * 0.45 * light;
            c = mix(c, ball + c * 0.22, smoothstep(1.01, 0.995, r));
        }
        if (r > 1.0 || e.y < 0.0) c = mix(c, vec3(0.98, 0.82, 0.78), seen * 0.8);
    }
    vec2 k = clouds(plane(d, 0.13) * vec2(0.7, 1.4) + vec2(GameTime * 64.0, 0.0), sun.xz, 0.48, 0.80);
    vec3 cloud = mix(vec3(0.45, 0.28, 0.62), vec3(1.0, 0.70, 0.72), k.y);
    return mix(c, cloud, k.x * 0.70 * smoothstep(0.02, 0.17, d.y));
}

vec3 sky(vec3 d, int kind, float light) {
    if (d.y < -0.01) return FogColor.rgb;
    vec3 c = kind == 2 ? sunset(d) : kind == 3 ? voxel(d) : kind == 4 ? night(d) : kind == 5 ? war(d) : kind == 6 ? planet(d) : day(d);
    c = mix(FogColor.rgb, c * light, smoothstep(-0.01, 0.07, d.y));
    c += (hash(gl_FragCoord.xy) - 0.5) / 255.0;                                         // no stripes in the soft colours
    return mix(c, FogColor.rgb, smoothstep(0.6, 1.0, 16.0 / max(FogSkyEnd, 0.001)));     // blindness and under water, like the game
}

void main() {
    if (kind == 0) {
        fragColor = vec4(FogColor.rgb, 1.0);      // mist under the city and not a black hole
        return;
    }
    fragColor = vec4(sky(normalize(direction), kind, light), 1.0);
}
