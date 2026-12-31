#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>
#include <minecraft:globals.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

#ifdef GLINT
uniform sampler2D GlintSampler;
#endif

#ifndef OIT_ALPHA_ONLY
layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
#endif
layout(location = 2) in vec4 vertexColor;
#ifndef OIT_ALPHA_ONLY
layout(location = 3) in vec4 lightMapColor;
layout(location = 4) in vec4 overlayColor;
#endif
layout(location = 5) in vec2 texCoord0;
#ifdef GLINT
layout(location = 6) in vec2 texCoordGlint;
#endif

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

#ifndef OIT_ALPHA_ONLY
vec4 calculateFinalColor(vec4 color) {
    color.rgb = mix(overlayColor.rgb, color.rgb, overlayColor.a);
    color *= lightMapColor;

    #ifdef GLINT
    vec4 glintColor = GlintAlpha * texture(GlintSampler, texCoordGlint);// Glint color modulator?
    // Matches BlendFuntion.GLINT
    color.rgb += glintColor.rgb * glintColor.rgb;
    #endif

    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    vec4 fogColor = vec4(FogColor.rgb * color.a, FogColor.a);
    #else
    vec4 fogColor = FogColor;
    #endif

    return apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, fogColor);
}
#endif

// ===== METAL AND BUMPS: made by tools/hub/shader.py in BoomCity-pack, change it there (item_pbr.glsl) =====
// The picture of such a model has three parts beside each other, see tools/hub/pbr.py: the colour, the bumps, and what it is made of.
// The last two bits of each colour say which part it is, so every other item looks like it always does.
const ivec3 PBR_A = ivec3(1, 2, 1), PBR_B = ivec3(2, 3, 1), PBR_C = ivec3(3, 1, 2);
const int PBR_SIDE = 1024;

bool pbrPart(ivec3 c, ivec3 sign) { return (c & 3) == sign; }
ivec3 pbrRead(ivec2 at) { return ivec3(texelFetch(Sampler0, at, 0).rgb * 255.0 + 0.5); }
vec3 pbrValue(ivec3 c) { return vec3(c >> 2) / 63.0; }

// What a mirror sees in this direction: sky above, a bright line of haze, the ground. A rough one sees all of it mixed.
vec3 pbrAround(vec3 d, float rough) {
    vec3 haze = mix(pow(FogColor.rgb, vec3(2.2)), vec3(0.75, 0.8, 0.88), 0.35);
    vec3 sky = haze * vec3(0.32, 0.5, 0.95), ground = haze * vec3(0.24, 0.22, 0.19);
    float soft = 0.06 + 0.9 * rough;
    vec3 c = mix(ground, haze, smoothstep(-soft, soft * 0.25, d.y));
    return mix(c, sky, smoothstep(0.0, 0.35 + soft, d.y));
}

bool pbrLight(ivec2 at, vec4 colour, out vec4 seen) {
    vec3 lit;
    seen = vec4(0.0);
    ivec2 size = textureSize(Sampler0, 0);
    if (at.x + 2 * PBR_SIDE >= size.x || !pbrPart(pbrRead(at), PBR_A)) return false;
    ivec3 b = pbrRead(at + ivec2(PBR_SIDE, 0)), c = pbrRead(at + ivec2(2 * PBR_SIDE, 0));
    if (!pbrPart(b, PBR_B) || !pbrPart(c, PBR_C)) return false;
    vec3 made = pbrValue(c), shape = pbrValue(b);

    // Where this pixel is, seen from the eye. The depth is not needed for that.
    float far = 1.0 / gl_FragCoord.w;
    vec2 ndc = gl_FragCoord.xy / ScreenSize * 2.0 - 1.0;
    vec3 ray = vec3((ndc.x + ProjMat[2][0]) / ProjMat[0][0], (ndc.y + ProjMat[2][1]) / ProjMat[1][1], -1.0), p = ray * far;
    vec3 dx = dFdx(p), dy = dFdy(p), v = normalize(-ray), n = cross(dx, dy);
    // At the edge of a side the card also works out pixels beside it, and those may not know where they are. Then n is nothing, which gave black dots
    // along all edges. The distance that the game hands over is known there too.
    float area = dot(n, n), len = length(ray);
#ifdef OIT_ALPHA_ONLY
    // Since 26.3 glass has passes that only ask how clear it is. They get no distance.
    if (!(area > 0.0) || isinf(area)) n = v;
#else
    float slopeX = dFdx(sphericalVertexDistance), slopeY = dFdy(sphericalVertexDistance);
    if (!(area > 0.0) || isinf(area)) {
        vec3 rx = vec3(2.0 / ScreenSize.x / ProjMat[0][0], 0.0, 0.0), ry = vec3(0.0, 2.0 / ScreenSize.y / ProjMat[1][1], 0.0);
        dx = rx * far + ray * (slopeX - far * dot(ray, rx) / len) / len;
        dy = ry * far + ray * (slopeY - far * dot(ray, ry) / len) / len;
        n = cross(dx, dy);
    }
#endif
    n = normalize(n);
    if (dot(n, v) < 0.0) n = -n;
    vec2 ux = dFdx(texCoord0) * vec2(size), uy = dFdy(texCoord0) * vec2(size);
    float turn = ux.x * uy.y - ux.y * uy.x;
    // Far away many pixels of the picture are in one of the screen. Then the bumps would only flicker.
    float many = max(length(ux), length(uy)), fine = 1.0 - smoothstep(1.0, 3.5, many);
    if (abs(turn) > 1e-9) {
        vec3 t = (dx * uy.y - dy * ux.y) / turn, s = (dy * ux.x - dx * uy.x) / turn;
        vec2 bump = (vec2(b.xy >> 2) - 31.0) / 31.0 * fine;
        n = normalize(n * sqrt(max(0.05, 1.0 - dot(bump, bump))) + normalize(t) * bump.x + normalize(s) * bump.y);
    }
    // From the eye to the world, where the sun and the sky are.
    mat3 world = transpose(mat3(ModelViewMat));
    n = world * n;
    v = world * v;

    float rough = clamp(mix(max(made.x, 0.45), made.x, fine), 0.06, 1.0), metal = made.y, hole = mix(1.0, shape.z, fine);
    vec3 base = pow(colour.rgb, vec3(2.2)), f0 = mix(vec3(0.045), base, metal), sun = normalize(vec3(0.42, 0.78, -0.46));
    vec3 diffuse = base * (1.0 - metal);
    float nv = max(dot(n, v), 0.02), nl = max(dot(n, sun), 0.0);
    vec3 h = normalize(sun + v);
    float a = rough * rough, a2 = a * a, nh = max(dot(n, h), 0.0), d = nh * nh * (a2 - 1.0) + 1.0;
    float spread = a2 / (3.14159 * d * d), k = (rough + 1.0) * (rough + 1.0) / 8.0;
    float hidden = 0.25 / ((nv * (1.0 - k) + k) * (nl * (1.0 - k) + k));
    vec3 fresnel = f0 + (1.0 - f0) * pow(1.0 - max(dot(h, v), 0.0), 5.0);
    vec3 warm = vec3(1.0, 0.94, 0.84);
    lit = warm * nl * (diffuse * 0.62 + min(spread * hidden, 12.0) * fresnel * 1.7);
    // The light from all around.
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float e = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec2 env = vec2(-1.04, 1.04) * e + r.zw;
    vec3 all = mix(vec3(0.30, 0.28, 0.27), vec3(0.52, 0.56, 0.64), n.y * 0.5 + 0.5);
    lit += hole * (diffuse * all + pbrAround(reflect(-v, n), rough) * (f0 * env.x + env.y));
    lit = mix(lit, base * 1.7, made.z);
    // Glass is as clear as its picture says, and less so where it mirrors.
    float mirrors = colour.a > 0.9 ? 1.0 : clamp(max(0.04 + 0.96 * pow(1.0 - nv, 4.0), dot(lit, vec3(0.45))), 0.0, 1.0);
    lit = pow(lit / (1.0 + max(lit - 0.75, 0.0)), vec3(1.0 / 2.2));
    seen = vec4(lit, colour.a > 0.9 ? colour.a : mix(colour.a, 1.0, mirrors));
    return true;
}

void main() {
    vec4 color = texture(Sampler0, texCoord0);
    #ifdef ALPHA_CUTOUT
    if (color.a < ALPHA_CUTOUT) {
        discard;
    }
    #endif

    vec4 pbr;
    if (pbrLight(ivec2(floor(texCoord0 * vec2(textureSize(Sampler0, 0)))), color, pbr)) {
        color = vec4(pbr.rgb, pbr.a * vertexColor.a) * ColorModulator;
    } else {
        color *= vertexColor * ColorModulator;
    }

    #ifdef GLINT
    color.a = max(color.a, GlintAlpha);
    #endif

    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    fragColor = calculateFinalColor(color);
    #endif
}
