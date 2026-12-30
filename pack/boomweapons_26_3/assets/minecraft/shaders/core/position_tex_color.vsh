#version 330
#extension GL_ARB_separate_shader_objects : require
// BoomWeapons: the game's own file, plus one rule: the item pictures of the hotbar are not drawn.
// Only a picture with all four corners exactly on a hotbar slot is hidden, so every other menu stays as it is.

#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec2 UV0;
layout(location = 2) in vec4 Color;

layout(location = 0) out vec2 texCoord0;
layout(location = 1) out vec4 vertexColor;

bool hotbarItem(vec2 p) {
    vec2 screen = ceil(2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1])) - 0.01);
    float y = p.y - (screen.y - 7.0);                      // the game grows a new item from this line
    float grow = y < 0.0 ? y / -12.0 : y / 4.0;            // 1.0 = at rest, up to 1.5 when the item is new
    if (grow < 0.99 || grow > 1.51) return false;
    float x = p.x - (floor(screen.x / 2.0) - 90.0);        // slots are 20 wide, the item centre is at 10
    if (x < 0.0 || x > 180.0) return false;
    return abs(abs(mod(x, 20.0) - 10.0) - 8.0 / (2.0 * grow - 1.0)) < 0.1;
}

void main() {
    vec4 at = ModelViewMat * vec4(Position, 1.0);
    gl_Position = ProjMat * at;

    texCoord0 = UV0;
    vertexColor = ProjMat[3][3] == 1.0 && hotbarItem(at.xy) ? vec4(0.0) : Color;
}
