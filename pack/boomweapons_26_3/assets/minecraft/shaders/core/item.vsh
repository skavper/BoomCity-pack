#version 330
#extension GL_ARB_separate_shader_objects : require

// Minecraft's own item shader, plus the smooth RPG. Made by tools/smooth.py, which also explains how it works.

#include <minecraft:light.glsl>
#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>
#include <minecraft:sample_lightmap.glsl>
#include <minecraft:globals.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec2 UV0;
layout(location = 3) in ivec2 UV1;
layout(location = 4) in ivec2 UV2;
#ifdef GLINT_SPECIAL
layout(location = 5) in vec2 UV3;
#endif
layout(location = 6) in vec3 Normal;

uniform sampler2D Sampler0;
#ifndef OIT_ALPHA_ONLY
uniform sampler2D Sampler1;
uniform sampler2D Sampler2;

layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
#endif
layout(location = 2) out vec4 vertexColor;
#ifndef OIT_ALPHA_ONLY
layout(location = 3) out vec4 lightMapColor;
layout(location = 4) out vec4 overlayColor;
#endif

layout(location = 5) out vec2 texCoord0;
#ifdef GLINT
layout(location = 6) out vec2 texCoordGlint;
#endif

const mat3 WW_HAND = mat3(0.0267729, 0.0000005, -0.0023401, 0.0001016, 0.0268494, 0.0011681, 0.0023379, -0.0011725, 0.0267474);      // from the RPG's own measure to the eye
const vec3 WW_HAND_AT = vec3(0.358610, -0.582193, -0.914077);
const vec3 WW_DOT = vec3(0.359829, -0.260000, -0.900060);        // where the tiny dot is, in front of the eye

ivec3 ww_read(ivec2 at) {
    ivec2 top = textureSize(Sampler0, 0) - 1;
    return ivec3(round(texelFetch(Sampler0, clamp(at, ivec2(0), top), 0).rgb * 255.0));
}

vec3 ww_turn(vec4 q, vec3 v) {
    return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v);
}

float ww_part(int high, int low) {
    return float(high * 256 + low) / 65535.0 * 2.0 - 1.0;
}

void ww_moment(ivec2 sprite, int at, out vec3 p, out vec4 q, out vec3 s) {
    ivec2 o = sprite + ivec2(at % 1024, at / 1024);
    ivec3 c[8];
    for (int i = 0; i < 8; i++) {
        c[i] = ww_read(o + ivec2(i, 0));
    }
    for (int i = 0; i < 3; i++) {
        p[i] = (float(c[i].r * 65536 + c[i].g * 256 + c[i].b) / 16777215.0 * 2.0 - 1.0) * 512.0;
    }
    q = vec4(ww_part(c[3].r, c[3].g), ww_part(c[3].b, c[4].r), ww_part(c[4].g, c[4].b), ww_part(c[5].r, c[5].g));
    s = vec3(c[6].r * 256 + c[6].g, c[6].b * 256 + c[7].r, c[7].g * 256 + c[7].b) / 65535.0 * 32.0;
}

// The first row of the picture says for each animation: where it starts, how many moments, how many parts.
ivec3 ww_clip(ivec2 sprite, int clip) {
    ivec3 a = ww_read(sprite + ivec2(clip * 2, 0)), b = ww_read(sprite + ivec2(clip * 2 + 1, 0));
    return ivec3(a.r * 65536 + a.g * 256 + a.b, b.r * 256 + b.g, b.b);
}

// Where a part is, some seconds into an animation.
void ww_pose(ivec2 sprite, ivec3 clip, int bone, float seconds, out vec3 p, out vec4 q, out vec3 s) {
    float f = clamp(seconds * float(30), 0.0, float(clip.y - 1));
    int i = int(f);
    int j = min(i + 1, clip.y - 1);
    int step = clip.z * 8;
    int start = clip.x + bone * 8;
    vec3 p2, s2;
    vec4 q2;
    ww_moment(sprite, start + i * step, p, q, s);
    ww_moment(sprite, start + j * step, p2, q2, s2);
    if (s.x + s.y + s.z == 0.0 || s2.x + s2.y + s2.z == 0.0) {
        q = normalize(q);
        return;
    }
    f -= float(i);
    p = mix(p, p2, f);
    s = mix(s, s2, f);
    q = normalize(mix(q, dot(q, q2) < 0.0 ? -q2 : q2, f));
}

void main() {
    vec3 seen = (ModelViewMat * vec4(Position, 1.0)).xyz;
    vec3 normal = Normal;
    vec4 color = Color;
    vec2 uv = UV0;
    bool bright = false;

    vec2 size = vec2(textureSize(Sampler0, 0));
    ivec2 at = ivec2(floor(UV0 * size));
    ivec3 sign = ww_read(at);
    bool arm = false, dot = false;
    ivec3 c[9];
    if (sign == ivec3(87, 65, 82)) {
        dot = ww_read(at + ivec2(1, 0)) == ivec3(82, 80, 71);
    } else if (sign == ivec3(65, 82, 77)) {
        c[3] = ww_read(at + ivec2(2, 0));
        dot = arm = (c[3].b & 7) == 5;
    }
    if (dot) {
        c[2] = ww_read(at + ivec2(arm ? 1 : 2, 0));
        ivec2 sprite = at - ivec2(c[2].r * 16 + c[2].g / 16, (c[2].g % 16) * 256 + c[2].b);
        vec3 local, facing;
        vec2 place;
        int bone = 0, flags = 1;
        if (arm) {          // one pixel of an arm, see arm_grid() in smooth.py
            int way = c[3].r & 7;
            vec3 grid = vec3(c[3].g >> 5, c[3].g >> 1 & 15, c[3].b >> 5);
            vec2 more = vec2(c[3].b >> 4 & 1, c[3].b >> 3 & 1) * 0.06 - 0.03;       // a bit bigger, so there are no thin gaps
            grid += way == 4 ? vec3(more.x, 0.0, more.y) : way > 1 ? vec3(0.0, more.y, more.x) : vec3(more, 0.0);
            local = vec3((c[3].g & 1) == 1 ? 1.5 : 2.0, 10.0, 2.0) - grid;
            facing = way == 0 ? vec3(0.0, 0.0, -1.0) : way == 1 ? vec3(0.0, 0.0, 1.0) : way == 2 ? vec3(1.0, 0.0, 0.0) : way == 3 ? vec3(-1.0, 0.0, 0.0) : vec3(0.0, -1.0, 0.0);
            place = vec2(float(1024) - 0.5, 0.5);
        } else {
            for (int i = 3; i < 9; i++) {
                c[i] = ww_read(at + ivec2(i, 0));
            }
            local = vec3(ww_part(c[3].r, c[3].g), ww_part(c[3].b, c[4].r), ww_part(c[4].g, c[4].b)) * 64.0;
            bone = c[5].r;
            flags = c[5].g;
            place = vec2(c[6].r * 256 + c[6].g, c[6].b * 256 + c[7].r) / 32.0;
            facing = vec3(c[8]) / 127.0 - 1.0;
        }

        ivec3 told = ivec3(round(Color.rgb * 255.0));
        int clip = told.r / 16;
        int since = (told.r % 16) * 256 + told.g;
        int extra = told.b;
        bool aims = !arm && (flags & 2) == 0 && (extra & 128) != 0;    // right click is held, so nothing sways or walks
        extra = aims ? extra - 128 : extra;
        float now = GameTime * 24000.0;
        float t = mod(now - float(since), 3000.0);
        t = t > 2900.0 ? 0.0 : t / 20.0;
        bool world = (flags & 2) != 0;
        if (arm) {          // the colour is a pixel of the skin (5, 6 and 5 bits) and a shorter start time
            clip = c[3].r >> 4;
            extra = 0;
            aims = (told.g & 32) != 0;      // the last bit of green, nobody sees that in the skin
            t = mod(now - float(told.b), 250.0);
            t = t > 240.0 ? 0.0 : t / 20.0;
        }
        ivec3 info = ivec3(0);
        if (clip < 11 && world == (clip >= 8)) {
            info = ww_clip(sprite, clip);
        }
        if (info.y == 0) {
            clip = 0;
            t = 0.0;
            info = ww_clip(sprite, 0);
        }
        if (arm) {
            bone = info.z - 2 + (c[3].r >> 3 & 1);      // the arms are the last two parts
        } else if (!world && (flags & 32) != 0 && extra >> 2 <= c[7].g) {
            local = vec3(0.0);                          // this round is gone
        }
        if (!arm && !world && c[7].b > 0) {             // a drum turns by one place for each round
            float a = float(extra >> 2) * 6.2831853 / float(c[7].b);
            mat3 r = mat3(cos(a), sin(a), 0.0, -sin(a), cos(a), 0.0, 0.0, 0.0, 1.0);
            local = r * local;
            facing = r * facing;
        }

        if (!world && (extra & 2) != 0) {
            t = 0.0;        // not in the hands yet: wait at the start
        }

        vec3 p, s;
        vec4 q;
        ww_pose(sprite, info, bone, t, p, q, s);
        if (world && clip == 0) {
            s = vec3(0.0);
        }
        bool own = clip == 6 || clip == 7;
        if ((flags & 4) != 0 && !own && (extra & 1) == 0) {
            s = vec3(0.0);
        }
        vec3 v = p + ww_turn(q, local * s);
        facing = ww_turn(q, facing);

        if (world) {
            float turn = float(extra / 8) * 0.19634954;
            float big = 0.5 + float(extra % 8) * 0.5;
            mat3 r = mat3(cos(turn), 0.0, -sin(turn), 0.0, 1.0, 0.0, sin(turn), 0.0, cos(turn));
            seen = (ModelViewMat * vec4(Position + r * v * big / 16.0, 1.0)).xyz;
            normal = r * facing;
        } else {
            // The RPG always sways a little, also during the other animations. So there is no jump between them.
            ww_pose(sprite, ww_clip(sprite, 1), 0, aims ? 0.0 : mod(now, 60.0) / 20.0, p, q, s);
            v = p + ww_turn(q, v - vec3(0.000, 10.000, 9.000));
            facing = ww_turn(q, facing);
            vec3 hand = seen - WW_DOT;
            // Minecraft dips the hand at each click, far below where walking moves it. Not with this one.
            hand.y = hand.y < -0.1 ? -0.1 * (1.0 - smoothstep(0.1, 0.2, -hand.y)) : hand.y;
            // Walking moves the hand a little. Some games, such as LabyMod, can hold everything far to the side: that is left out.
            hand *= aims ? 0.0 : 1.0 - smoothstep(0.15, 0.3, length(hand));
            seen = WW_HAND * v + WW_HAND_AT + hand;
            normal = transpose(mat3(ModelViewMat)) * normalize(WW_HAND * facing);
        }

        if ((flags & 1) == 0) {
            place.x += float(int(mod(now / 3.0, 4.0)) * 256);
        }
        uv = (vec2(sprite) + place) / size;
        color = vec4(1.0, 1.0, 1.0, Color.a);
        if (arm) {
            color.rgb = vec3(told.r / 8, (told.r % 8) * 4 + told.g / 64, told.g % 32) / 31.0;
        }
        bright = (flags & 8) != 0;
    }

    gl_Position = ProjMat * vec4(seen, 1.0);
    if (ivec3(round(Color.rgb * 255.0)) == ivec3(255, 254, 253) || ww_read(at) == ivec3(254, 251, 253)) {
        gl_Position = vec4(2.0, 2.0, 2.0, 1.0);     // the RPG for games without this shader, see spare() in gennie_rpg.py
    }

    #ifndef OIT_ALPHA_ONLY
    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    #endif
    vertexColor = bright ? color : minecraft_mix_light(Light0_Direction, Light1_Direction, normal, color);
    #ifndef OIT_ALPHA_ONLY
    lightMapColor = bright ? vec4(1.0) : sample_lightmap(Sampler2, UV2);
    overlayColor = texelFetch(Sampler1, UV1, 0);
    #endif

    texCoord0 = uv;
    #ifdef GLINT
    #ifdef GLINT_SPECIAL
    texCoordGlint = (TextureMat * vec4(UV3, 0.0, 1.0)).xy;
    #else
    texCoordGlint = (TextureMat * vec4(uv, 0.0, 1.0)).xy;
    #endif
    #endif
}
