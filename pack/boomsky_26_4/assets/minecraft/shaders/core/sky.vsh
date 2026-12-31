#version 330
#extension GL_ARB_separate_shader_objects : require
// Made by tools/sky/make.py from tools/sky/sky.glsl
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>

layout(location = 0) in vec3 Position;

layout(location = 0) out vec3 direction;
layout(location = 1) flat out int kind;
layout(location = 2) flat out float light;

bool is(vec3 c) { return all(lessThan(abs(ColorModulator.rgb * 255.0 - c), vec3(1.5))); }

void main() {
    // The game's sky is a flat plate that ends above the horizon. Its edge goes down here, so it is a big tent.
    vec3 at = Position;
    if (at.y > 0.0 && dot(at.xz, at.xz) > 1.0) at.y = -60.0;
    gl_Position = ProjMat * ModelViewMat * vec4(at, 1.0);
    direction = at;
    kind = 0;
    if (is(vec3(63, 143, 232))) kind = 1;
    if (is(vec3(90, 106, 168))) kind = 2;
    if (is(vec3(74, 165, 255))) kind = 3;
    if (is(vec3(10, 18, 48))) kind = 4;
    if (is(vec3(58, 44, 44))) kind = 5;
    if (is(vec3(58, 42, 120))) kind = 6;
    // A world without one of the skies gets this one, and it gets dark there with the time of the game.
    light = kind == 0 ? min(ColorModulator.b, 1.0) : 1.0;
    if (kind == 0) kind = 1;
    if (Position.y <= 0.0) kind = 0;           // 0 = the dark plate under the world
}
